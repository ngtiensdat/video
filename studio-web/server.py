"""
FastAPI Server for Threads TikTok Video Studio Local Web App
Hỗ trợ Tree Structure (Comment cha -> Các nhánh Reply con),
Tự động OCR nhận diện chữ, Tự động bỏ qua các ô Reply rỗng,
Tự động kết nối đối thoại Nam - Nữ & hòa âm render video TikTok.
"""

import os
import sys
import uuid
import json
import shutil
import asyncio
import threading
import subprocess
from pathlib import Path
from typing import List, Optional, Dict, Any

from fastapi import FastAPI, UploadFile, File, Form, HTTPException, BackgroundTasks, Request
from fastapi.responses import HTMLResponse, FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
import uvicorn

from pipeline import compose_tree_video, compose_project_video, gen_voice
from text_processor import normalize_threads_text
from ocr_reader import extract_threads_content
from bg_library import load_library, download_background_by_theme

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"
ASSETS_DIR = BASE_DIR / "assets"
UPLOADS_DIR = BASE_DIR / "uploads"
OUTPUTS_DIR = BASE_DIR / "outputs"

UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
OUTPUTS_DIR.mkdir(parents=True, exist_ok=True)

app = FastAPI(title="Threads TikTok Video Studio Pro")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# In-memory job tracker
jobs = {}

# Mount static and assets
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
app.mount("/assets", StaticFiles(directory=str(ASSETS_DIR)), name="assets")

CATEGORIES = [
    {
        "id": "lifestyle",
        "name": "☕ Đời sống & Tâm sự",
        "description": "Nhẹ nhàng, thư giãn, chia sẻ kinh nghiệm sống",
        "recommended_bgm": "lofi_chill.mp3",
        "recommended_bg": "neon_grid.mp4"
    },
    {
        "id": "confession",
        "name": "🌙 Drama & Hóng hớt",
        "description": "Kịch tính, tò mò, bí ẩn từ các drama mạng xã hội",
        "recommended_bgm": "sneaky_drama.mp3",
        "recommended_bg": "neon_grid.mp4"
    },
    {
        "id": "science",
        "name": "🔬 Khoa học & Vũ trụ",
        "description": "Khám phá, tri thức, giả thuyết What If",
        "recommended_bgm": "cipher_scifi.mp3",
        "recommended_bg": "starfield.mp4"
    },
    {
        "id": "funny",
        "name": "🤡 Hài hước & Troll",
        "description": "Vui nhộn, lầy lội, meme giải trí cực mạnh",
        "recommended_bgm": "funny_monkeys.mp3",
        "recommended_bg": "neon_grid.mp4"
    },
    {
        "id": "horror",
        "name": "👻 Rùng rợn & Tâm linh",
        "description": "Hồi hộp, ám ảnh, chuyện kinh dị rùng mình",
        "recommended_bgm": "creepy_horror.mp3",
        "recommended_bg": "neon_grid.mp4"
    }
]

MUSIC_TRACKS = [
    {"id": "lofi_chill.mp3", "name": "🎵 Lofi Chill (Êm dịu, thư giãn)", "file": "music/lofi_chill.mp3"},
    {"id": "morning_easy.mp3", "name": "☕ Morning Easy (Tươi sáng, tích cực)", "file": "music/morning_easy.mp3"},
    {"id": "sneaky_drama.mp3", "name": "🎭 Sneaky Drama (Kịch tính, hồi hộp)", "file": "music/sneaky_drama.mp3"},
    {"id": "cipher_scifi.mp3", "name": "🌌 Cipher SciFi (Vũ trụ, tương lai)", "file": "music/cipher_scifi.mp3"},
    {"id": "funny_monkeys.mp3", "name": "🍌 Funny Quirky (Hài hước, dí dỏm)", "file": "music/funny_monkeys.mp3"},
    {"id": "creepy_horror.mp3", "name": "🩸 Creepy Horror (Bí ẩn, rùng rợn)", "file": "music/creepy_horror.mp3"}
]

BG_MOTIONS = [
    {"id": "neon_grid.mp4", "name": "⚡ Lưới Neon Cyberpunk (Màu tím xanh lướt êm)", "file": "bg/neon_grid.mp4"},
    {"id": "starfield.mp4", "name": "✨ Vũ Trụ Ngân Hà (Bay giữa các vì sao)", "file": "bg/starfield.mp4"}
]

@app.get("/")
async def root():
    index_file = STATIC_DIR / "index.html"
    return FileResponse(index_file)

@app.get("/health")
async def health_check():
    return {"status": "ok"}

@app.get("/api/presets")
async def get_presets():
    return {
        "categories": CATEGORIES,
        "music": MUSIC_TRACKS,
        "backgrounds": load_library()
    }

@app.post("/api/analyze-situation")
async def analyze_situation_endpoint(request: Request):
    """Phân tích tình huống cốt lõi của video từ nội dung văn bản và tự động gợi ý Nhạc nền + Video nền phù hợp."""
    try:
        payload = await request.json()
    except Exception:
        payload = {}
    
    topic_text = payload.get("topic_text", "")
    comments = payload.get("comments", [])
    
    from situation_director import VideoSituationDirector
    from bg_library import load_library
    director = VideoSituationDirector(load_library())
    result = director.analyze_situation(topic_text=topic_text, comments=comments)
    return result

@app.post("/api/backgrounds/download")
async def download_background_endpoint(request: Request):
    """Tải video nền chuẩn dọc 9:16 theo chủ đề hoặc link và lưu vĩnh viễn vào kho."""
    try:
        payload = await request.json()
    except Exception:
        payload = {}
    theme = payload.get("theme", "nature")
    keyword = payload.get("keyword")
    direct_url = payload.get("url")
    
    try:
        new_bg = download_background_by_theme(
            theme=theme,
            keyword=keyword,
            direct_url=direct_url
        )
        return {
            "success": True,
            "new_bg": new_bg,
            "all_backgrounds": load_library()
        }
    except Exception as e:
        print(f"Lỗi tải video nền: {e}")
        raise HTTPException(status_code=500, detail=f"Không thể tải video nền: {str(e)}")

@app.post("/api/normalize-text")
async def normalize_text_endpoint(payload: dict):
    raw_text = payload.get("text", "")
    clean = normalize_threads_text(raw_text)
    return {"cleaned_text": clean}

@app.post("/api/auto-ocr")
async def auto_ocr_endpoint(image: UploadFile = File(...), kind: str = Form("comment")):
    """Tự động trích xuất nội dung & TỰ ĐỘNG CẮT ẢNH THREADS nếu có cả comment và reply."""
    temp_id = uuid.uuid4().hex[:8]
    temp_ext = Path(image.filename).suffix or ".png"
    temp_path = UPLOADS_DIR / f"temp_ocr_{temp_id}{temp_ext}"
    crops_dir = STATIC_DIR / "crops"
    crops_dir.mkdir(parents=True, exist_ok=True)
    
    try:
        with open(temp_path, "wb") as f:
            f.write(await image.read())
        res = extract_threads_content(temp_path, out_dir=crops_dir)
        
        # Thêm URL xem trước ảnh cắt nếu có
        if res.get("parent_img") and Path(res["parent_img"]).exists():
            res["parent_thumb"] = f"/static/crops/{Path(res['parent_img']).name}"
            res["parent_crop_path"] = str(res["parent_img"])
            
        formatted_replies = []
        for r_idx, r in enumerate(res.get("replies", [])):
            r_thumb = ""
            r_crop = ""
            if r.get("reply_img") and Path(r["reply_img"]).exists():
                r_thumb = f"/static/crops/{Path(r['reply_img']).name}"
                r_crop = str(r["reply_img"])
            formatted_replies.append({
                "key": f"r_0_{r_idx}",
                "reply_index": r.get("reply_index", r_idx + 1),
                "reply_img": r_crop,
                "reply_thumb": r_thumb,
                "text": r.get("reply_text", "")
            })
            
        res["formatted_replies"] = formatted_replies
        res["filename"] = image.filename
        return res
    finally:
        if temp_path.exists():
            try:
                temp_path.unlink()
            except OSError:
                pass

@app.post("/api/auto-ocr-batch")
async def auto_ocr_batch_endpoint(images: List[UploadFile] = File(...)):
    """
    Tự động quét & phân tích HÀNG LOẠT ảnh comment/reply một lúc:
    - Nhận danh sách nhiều file ảnh.
    - Tự động nhận diện header, che tên ẩn danh.
    - Tự động phân loại: Thẻ đơn hay Tự động cắt tách thành Comment cha + các Reply con.
    """
    crops_dir = STATIC_DIR / "crops"
    crops_dir.mkdir(parents=True, exist_ok=True)
    batch_results = []
    
    for idx, img_file in enumerate(images):
        temp_id = uuid.uuid4().hex[:8]
        temp_ext = Path(img_file.filename).suffix or ".png"
        temp_path = UPLOADS_DIR / f"batch_ocr_{temp_id}{temp_ext}"
        try:
            with open(temp_path, "wb") as f:
                f.write(await img_file.read())
            res = extract_threads_content(temp_path, out_dir=crops_dir)
            
            # Format preview thumbnails
            if res.get("parent_img") and Path(res["parent_img"]).exists():
                res["parent_thumb"] = f"/static/crops/{Path(res['parent_img']).name}"
                res["parent_crop_path"] = str(res["parent_img"])
                
            formatted_replies = []
            for r_idx, r in enumerate(res.get("replies", [])):
                r_thumb = ""
                r_crop = ""
                if r.get("reply_img") and Path(r["reply_img"]).exists():
                    r_thumb = f"/static/crops/{Path(r['reply_img']).name}"
                    r_crop = str(r["reply_img"])
                formatted_replies.append({
                    "key": f"r_{idx}_{r_idx}",
                    "reply_index": r.get("reply_index", r_idx + 1),
                    "reply_img": r_crop,
                    "reply_thumb": r_thumb,
                    "text": r.get("reply_text", "")
                })
                
            res["key"] = f"c_{idx}"
            res["filename"] = img_file.filename
            res["formatted_replies"] = formatted_replies
            batch_results.append(res)
        finally:
            if temp_path.exists():
                try:
                    temp_path.unlink()
                except OSError:
                    pass
                    
    return {"results": batch_results}

@app.post("/api/preview-voice")
async def preview_voice_endpoint(payload: dict):
    raw_text = payload.get("text", "").strip()
    voice = payload.get("voice", "vi-VN-HoaiMyNeural")
    rate = payload.get("rate", "+50%")
    text = normalize_threads_text(raw_text)
    if not text:
        raise HTTPException(status_code=400, detail="Văn bản rỗng")
        
    preview_id = f"preview_{uuid.uuid4().hex[:8]}.mp3"
    out_file = UPLOADS_DIR / preview_id
    try:
        await gen_voice(text, out_file, voice=voice, rate=rate)
        return {"audio_url": f"/api/audio/{preview_id}"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/audio/{filename}")
async def get_audio(filename: str):
    file_path = UPLOADS_DIR / filename
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="File audio không tồn tại")
    return FileResponse(file_path, media_type="audio/mpeg")

ACTIVE_PROCESSES: Dict[str, subprocess.Popen] = {}

def register_process(job_id: str, proc: subprocess.Popen):
    ACTIVE_PROCESSES[job_id] = proc

def unregister_process(job_id: str):
    ACTIVE_PROCESSES.pop(job_id, None)

def kill_process(job_id: str):
    proc = ACTIVE_PROCESSES.pop(job_id, None)
    if proc:
        try:
            proc.kill()
            print(f"🛑 [Cancel] Đã dừng tiến trình subprocess của job {job_id}")
        except Exception as e:
            print(f"⚠️ Lỗi khi kill process: {e}")

def run_render_tree_task(job_id: str, job_dir: Path, params: dict):
    def update_progress(pct: int, msg: str):
        if jobs.get(job_id, {}).get("status") == "cancelled":
            raise InterruptedError("Tiến trình đã bị người dùng hủy bỏ")
        jobs[job_id]["progress"] = pct
        jobs[job_id]["status_message"] = msg

    def check_cancelled() -> bool:
        return jobs.get(job_id, {}).get("status") == "cancelled"

    def track_proc(proc):
        if proc:
            register_process(job_id, proc)
        else:
            unregister_process(job_id)

    try:
        jobs[job_id]["status"] = "processing"
        video_path, storyboard = compose_tree_video(
            job_id=job_id,
            work_dir=job_dir,
            topic_img=params["topic_img"],
            topic_text=params["topic_text"],
            tree_comments=params["tree_comments"],
            voice_name=params["voice_name"],
            voice_rate=params["voice_rate"],
            bg_video_path=params["bg_video_path"],
            bgm_path=params["bgm_path"],
            sfx_path=ASSETS_DIR / "sfx/pop.mp3",
            reply_sfx_path=ASSETS_DIR / "sfx/reply_ding.mp3",
            bgm_volume_db=params["bgm_volume_db"],
            mask_user=params.get("mask_user", True),
            topic_video_path=params.get("topic_video_path"),
            topic_video_duration_s=params.get("topic_video_duration_s", 3.0),
            custom_memes_map=params.get("custom_memes_map"),
            cancel_check=check_cancelled,
            proc_tracker=track_proc,
            progress_callback=update_progress
        )
        if check_cancelled():
            return

        jobs[job_id]["status"] = "completed"
        jobs[job_id]["progress"] = 100
        jobs[job_id]["status_message"] = "Render hoàn tất!"
        jobs[job_id]["video_path"] = str(video_path)
        jobs[job_id]["video_url"] = f"/api/video/{job_id}"
        jobs[job_id]["storyboard"] = storyboard

        # Tự động sao lưu bản xuất sang VIDEO_HOAN_THANH
        try:
            out_base = Path("E:/VIDEO AI/VIDEO_HOAN_THANH") if Path("E:/VIDEO AI/VIDEO_HOAN_THANH").exists() else (Path(__file__).resolve().parent.parent / "VIDEO_HOAN_THANH")
            out_base.mkdir(parents=True, exist_ok=True)
            export_final = out_base / f"threads_web_{job_id}.mp4"
            shutil.copy2(str(video_path), str(export_final))
            jobs[job_id]["exported_to"] = str(export_final)
            print(f"✨ Đã sao lưu video hoàn thiện sang: {export_final}")
        except Exception as copy_err:
            print(f"⚠️ Không thể sao lưu sang VIDEO_HOAN_THANH: {copy_err}")
    except InterruptedError:
        print(f"🛑 [Cancel] Job {job_id} đã bị hủy theo yêu cầu.")
        jobs[job_id]["status"] = "cancelled"
        jobs[job_id]["status_message"] = "Tiến trình đã được hủy thành công."
    except Exception as e:
        if check_cancelled():
            print(f"🛑 [Cancel] Job {job_id} đã bị hủy.")
            jobs[job_id]["status"] = "cancelled"
            jobs[job_id]["status_message"] = "Tiến trình đã được hủy thành công."
        else:
            import traceback
            traceback.print_exc()
            jobs[job_id]["status"] = "failed"
            jobs[job_id]["status_message"] = f"Lỗi: {str(e)}"
    finally:
        unregister_process(job_id)

@app.post("/api/render-tree")
async def create_video_tree(
    request: Request,
    background_tasks: BackgroundTasks
):
    """
    Endpoint chuẩn CÂY HỘI THOẠI (Tree Hierarchy).
    Người dùng chỉ việc thả ảnh, để trống ô reply nào thì AI tự động bỏ qua.
    Tự động OCR ngầm nếu chữ rỗng.
    """
    form = await request.form()
    
    topic_file = form.get("topic_image")
    if not topic_file or not hasattr(topic_file, "filename") or not topic_file.filename:
        raise HTTPException(status_code=400, detail="Vui lòng thả ảnh Chủ đề chính (Topic)")
        
    job_id = uuid.uuid4().hex[:10]
    job_dir = UPLOADS_DIR / job_id
    job_dir.mkdir(parents=True, exist_ok=True)
    
    # Lưu ảnh Topic
    topic_ext = Path(topic_file.filename).suffix or ".png"
    topic_img_path = job_dir / f"topic{topic_ext}"
    with open(topic_img_path, "wb") as f:
        f.write(await topic_file.read())

    # Video minh họa Topic (nếu có)
    topic_video_file = form.get("topic_video")
    topic_video_path = None
    topic_video_duration_s = 3.0
    if topic_video_file and hasattr(topic_video_file, "filename") and topic_video_file.filename:
        t_vid_ext = Path(topic_video_file.filename).suffix or ".mp4"
        topic_video_path = job_dir / f"topic_illustration{t_vid_ext}"
        with open(topic_video_path, "wb") as f:
            f.write(await topic_video_file.read())
        try:
            dur_raw = form.get("topic_video_duration", "3.0")
            if dur_raw == "custom":
                topic_video_duration_s = -1.0
            else:
                topic_video_duration_s = float(dur_raw)
        except Exception:
            topic_video_duration_s = 3.0
        
    # Auto OCR Topic nếu chưa có text & Anonymize
    topic_text = str(form.get("topic_text", "")).strip()
    ocr_topic = extract_threads_content(topic_img_path, out_dir=job_dir)
    if not topic_text:
        topic_text = ocr_topic.get("main_text", "")
    if ocr_topic.get("parent_img") and Path(ocr_topic["parent_img"]).exists():
        topic_img_path = Path(ocr_topic["parent_img"])
        
    # Đọc manifest dạng cây
    manifest_raw = form.get("tree_manifest", "[]")
    try:
        manifest = json.loads(manifest_raw)
    except Exception:
        manifest = []
        
    tree_comments = []
    
    for c_idx, c_item in enumerate(manifest):
        c_key = c_item.get("key", f"c_{c_idx}")
        c_file = form.get(c_key)
        
        c_path = None
        if c_file and hasattr(c_file, "filename") and c_file.filename:
            c_ext = Path(c_file.filename).suffix or ".png"
            c_path = job_dir / f"comment_{c_idx+1:02d}{c_ext}"
            with open(c_path, "wb") as f:
                f.write(await c_file.read())
        elif c_item.get("parent_crop_path") and Path(c_item["parent_crop_path"]).exists():
            c_path = Path(c_item["parent_crop_path"])
        elif c_item.get("parent_img") and Path(c_item["parent_img"]).exists():
            c_path = Path(c_item["parent_img"])
            
        # Nếu không có ảnh comment chính: AI tự bỏ qua!
        if not c_path or not c_path.exists():
            continue
            
        c_text = c_item.get("text", "").strip()
        ocr_c = None
        if not c_text:
            ocr_c = extract_threads_content(c_path)
            c_text = ocr_c.get("main_text", "")
            
        # Duyệt qua các reply của comment này nếu người dùng thả ảnh riêng hoặc đã có danh sách replies
        valid_replies = []
        for r_idx, r_item in enumerate(c_item.get("replies", [])):
            r_key = r_item.get("key", f"r_{c_idx}_{r_idx}")
            r_file = form.get(r_key)
            r_path = None
            if r_file and hasattr(r_file, "filename") and r_file.filename:
                r_ext = Path(r_file.filename).suffix or ".png"
                r_path = job_dir / f"reply_{c_idx+1:02d}_{r_idx+1:02d}{r_ext}"
                with open(r_path, "wb") as f:
                    f.write(await r_file.read())
            elif r_item.get("reply_img") and Path(r_item["reply_img"]).exists():
                r_path = Path(r_item["reply_img"])
                
            # Nếu người dùng để trống ô reply: AI TỰ ĐỘNG BỎ QUA!
            if not r_path or not r_path.exists():
                continue
                
            r_text = r_item.get("text", "").strip()
            if not r_text:
                ocr_r = extract_threads_content(r_path)
                r_text = ocr_r.get("main_text", "")
                
            valid_replies.append({
                "reply_img": r_path,
                "reply_text": r_text,
                "voice": r_item.get("voice")
            })
            
        comment_img_to_use = c_path
        peek_img_to_use = None
        has_photo_card = False
        
        # NẾU NGƯỜI DÙNG KHÔNG THẢ ẢNH REPLY RIÊNG:
        # AI TỰ ĐỘNG PHÁT HIỆN & CẮT ĐA TẦNG NẾU ẢNH CHỨA CẢ COMMENT VÀ CÁC REPLY!
        if not valid_replies:
            ocr_c = extract_threads_content(c_path, out_dir=job_dir)
            if not c_text:
                c_text = ocr_c.get("main_text", "")
            if ocr_c.get("parent_img") and Path(ocr_c["parent_img"]).exists():
                comment_img_to_use = Path(ocr_c["parent_img"])
            if ocr_c.get("peek_img") and Path(ocr_c["peek_img"]).exists():
                peek_img_to_use = Path(ocr_c["peek_img"])
            has_photo_card = ocr_c.get("has_attached_image", False)
            
            if ocr_c.get("has_reply") and ocr_c.get("replies"):
                for r_sub in ocr_c.get("replies", []):
                    if r_sub.get("reply_img") and Path(r_sub["reply_img"]).exists():
                        valid_replies.append({
                            "reply_img": Path(r_sub["reply_img"]),
                            "peek_img": Path(r_sub["peek_img"]) if r_sub.get("peek_img") else None,
                            "has_attached_image": r_sub.get("has_attached_image", False),
                            "reply_text": r_sub.get("reply_text", ""),
                            "voice": None
                        })
        elif not c_text or not comment_img_to_use:
            ocr_c = extract_threads_content(c_path, out_dir=job_dir)
            if not c_text:
                c_text = ocr_c.get("main_text", "")
            if ocr_c.get("parent_img") and Path(ocr_c["parent_img"]).exists():
                comment_img_to_use = Path(ocr_c["parent_img"])
            if ocr_c.get("peek_img") and Path(ocr_c["peek_img"]).exists():
                peek_img_to_use = Path(ocr_c["peek_img"])
            has_photo_card = ocr_c.get("has_attached_image", False)
            
        tree_comments.append({
            "comment_img": comment_img_to_use,
            "peek_img": peek_img_to_use,
            "has_attached_image": has_photo_card,
            "comment_text": c_text,
            "replies": valid_replies
        })
        
    if not tree_comments:
        raise HTTPException(status_code=400, detail="Vui lòng thả ít nhất 1 ảnh Bình luận (Comment)")
        
    # Tùy chọn video
    voice_name = form.get("voice_name", "vi-VN-HoaiMyNeural")
    voice_rate = form.get("voice_rate", "+50%")
    bg_choice = form.get("bg_choice", "neon_grid.mp4")
    bgm_choice = form.get("bgm_choice", "lofi_chill.mp3")
    bgm_volume_db = int(form.get("bgm_volume_db", -22))
    mask_user = str(form.get("mask_user", "true")).lower() in ("true", "1", "yes")
    
    # File background
    custom_bg = form.get("custom_bg")
    if custom_bg and hasattr(custom_bg, "filename") and custom_bg.filename:
        bg_video_path = job_dir / f"custom_bg_{custom_bg.filename}"
        with open(bg_video_path, "wb") as f:
            f.write(await custom_bg.read())
    else:
        bg_video_path = ASSETS_DIR / "bg" / bg_choice
        if not bg_video_path.exists():
            bg_video_path = ASSETS_DIR / "bg" / "neon_grid.mp4"
            
    # File BGM
    custom_bgm = form.get("custom_bgm")
    if custom_bgm and hasattr(custom_bgm, "filename") and custom_bgm.filename:
        bgm_path = job_dir / f"custom_bgm_{custom_bgm.filename}"
        with open(bgm_path, "wb") as f:
            f.write(await custom_bgm.read())
    else:
        bgm_path = ASSETS_DIR / "music" / bgm_choice
        if not bgm_path.exists():
            bgm_path = ASSETS_DIR / "music" / "lofi_chill.mp3"
            
    params = {
        "topic_img": topic_img_path,
        "topic_text": topic_text,
        "topic_video_path": topic_video_path,
        "topic_video_duration_s": topic_video_duration_s,
        "tree_comments": tree_comments,
        "voice_name": voice_name,
        "voice_rate": voice_rate,
        "bg_video_path": bg_video_path,
        "bgm_path": bgm_path,
        "bgm_volume_db": bgm_volume_db,
        "mask_user": mask_user
    }
    
    # Lưu params.json vào job_dir để phục vụ tính năng CapCut Re-Render
    try:
        serializable_params = {
            "job_id": job_id,
            "topic_img": str(Path(topic_img_path).resolve()),
            "topic_text": topic_text,
            "topic_video_path": str(Path(topic_video_path).resolve()) if topic_video_path else None,
            "topic_video_duration_s": topic_video_duration_s,
            "tree_comments": [
                {
                    "comment_img": str(Path(c["comment_img"]).resolve()),
                    "peek_img": str(Path(c["peek_img"]).resolve()) if c.get("peek_img") else None,
                    "comment_text": c["comment_text"],
                    "voice": c.get("voice"),
                    "replies": [
                        {
                            "reply_img": str(Path(r["reply_img"]).resolve()),
                            "peek_img": str(Path(r["peek_img"]).resolve()) if r.get("peek_img") else None,
                            "reply_text": r["reply_text"],
                            "voice": r.get("voice")
                        } for r in c.get("replies", [])
                    ]
                } for c in tree_comments
            ],
            "voice_name": voice_name,
            "voice_rate": voice_rate,
            "bg_video_path": str(Path(bg_video_path).resolve()),
            "bgm_path": str(Path(bgm_path).resolve()) if bgm_path else None,
            "bgm_volume_db": bgm_volume_db,
            "mask_user": mask_user,
            "enable_memes": True
        }
        with open(job_dir / "params.json", "w", encoding="utf-8") as f:
            json.dump(serializable_params, f, ensure_ascii=False, indent=2)
    except Exception as pe:
        print(f"⚠️ Lỗi lưu params.json: {pe}")
    
    jobs[job_id] = {
        "id": job_id,
        "status": "queued",
        "progress": 0,
        "status_message": "Đang khởi động hệ thống AI..."
    }
    
    background_tasks.add_task(run_render_tree_task, job_id, job_dir, params)
    return {"job_id": job_id}

@app.get("/api/status/{job_id}")
async def get_job_status(job_id: str):
    if job_id not in jobs:
        # Kiểm tra nếu job_dir tồn tại và có storyboard.json
        job_dir = UPLOADS_DIR / job_id
        sb_file = job_dir / "storyboard.json"
        vid_file = job_dir / f"threads_{job_id}.mp4"
        if vid_file.exists() and sb_file.exists():
            with open(sb_file, "r", encoding="utf-8") as f:
                sb_data = json.load(f)
            return {
                "status": "completed",
                "progress": 100,
                "status_message": "Render hoàn tất!",
                "video_url": f"/api/video/{job_id}",
                "storyboard": sb_data
            }
        raise HTTPException(status_code=404, detail="Không tìm thấy tiến trình")
    return jobs[job_id]

@app.post("/api/cancel/{job_id}")
async def cancel_job_task(job_id: str):
    """Hủy tiến trình đang tạo dở video ngay lập tức."""
    if job_id in jobs:
        jobs[job_id]["status"] = "cancelled"
        jobs[job_id]["status_message"] = "Tiến trình đã bị người dùng hủy bỏ."
    
    kill_process(job_id)
    return {"status": "cancelled", "job_id": job_id, "message": "Đã hủy tiến trình thành công"}

@app.get("/api/card-asset/{job_id}/{filename}")
async def get_card_asset(job_id: str, filename: str):
    """Cung cấp ảnh khung hình thẻ bài sắc nét cho CapCut Storyboard Timeline."""
    file_path = UPLOADS_DIR / job_id / filename
    if not file_path.exists() or not file_path.is_file():
        raise HTTPException(status_code=404, detail="Ảnh phân cảnh không tồn tại")
    media_type = "image/png"
    if filename.endswith(".jpg") or filename.endswith(".jpeg"):
        media_type = "image/jpeg"
    elif filename.endswith(".mp4"):
        media_type = "video/mp4"
    return FileResponse(file_path, media_type=media_type)

@app.get("/api/memes-catalog")
async def get_memes_catalog():
    """Trả về toàn bộ danh mục meme chất lượng cao phân loại theo tình huống phục vụ Mini Show."""
    manifest_path = ASSETS_DIR / "memes" / "manifest.json"
    if not manifest_path.exists():
        return {"memes": [], "categories": []}
    try:
        with open(manifest_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        raw_list = data.get("memes", [])
        
        CAT_META = {
            "speechless_facepalm": {"label": "🤦 Bất lực / Cạn lời", "order": 1},
            "chaos_disaster": {"label": "🔥 Tan hoang / Toang", "order": 2},
            "roast_sarcasm": {"label": "😏 Cà khịa / Bóc phốt", "order": 3},
            "question_confusion": {"label": "❓ Hỏi chấm / Lú não", "order": 4},
            "shy_embarrassed": {"label": "😳 Xấu hổ / Độn thổ", "order": 5},
            "fact_science": {"label": "🧠 Não to / Mẹo vặt", "order": 6},
            "cool_gigachad": {"label": "😎 Chad / Đẳng cấp", "order": 7},
            "funny_troll_laugh": {"label": "🤣 Cười bò / Troll", "order": 8},
            "shock_plot_twist": {"label": "⚡ Bất ngờ / Bẻ lái", "order": 9},
            "wholesome_cute": {"label": "🥰 Đáng yêu / Vui vẻ", "order": 10}
        }
        
        category_counts = {}
        formatted = [{
            "id": "none",
            "name": "❌ Tắt Meme (Không chèn meme)",
            "category_key": "none",
            "category": "Không dùng",
            "image_url": "",
            "situation": "NONE"
        }]
        
        for m in raw_list:
            c_key = m.get("category", "speechless_facepalm")
            c_info = CAT_META.get(c_key, {"label": "Meme nổi bật", "order": 99})
            category_counts[c_key] = category_counts.get(c_key, 0) + 1
            
            formatted.append({
                "id": m["id"],
                "name": m["name"],
                "category_key": c_key,
                "category": c_info["label"],
                "image_url": f"/assets/memes/{m['image']}",
                "width": m.get("width", 800),
                "max_height": m.get("max_height", 550),
                "situation": m.get("situation", "")
            })
            
        cats_list = [
            {"key": "all", "label": f"🌟 Tất cả ({len(raw_list)})", "count": len(raw_list)}
        ]
        sorted_keys = sorted(category_counts.keys(), key=lambda k: CAT_META.get(k, {}).get("order", 99))
        for k in sorted_keys:
            cnt = category_counts[k]
            label = CAT_META.get(k, {}).get("label", k)
            cats_list.append({"key": k, "label": f"{label} ({cnt})", "count": cnt})
            
        return {
            "total": len(raw_list),
            "categories": cats_list,
            "memes": formatted
        }
    except Exception as e:
        return {"memes": [], "categories": [], "error": str(e)}

@app.get("/api/storyboard/{job_id}")
async def get_storyboard_data(job_id: str):
    """Lấy dữ liệu phân cảnh Storyboard của video đã tạo."""
    if job_id in jobs and "storyboard" in jobs[job_id]:
        return jobs[job_id]["storyboard"]
    job_dir = UPLOADS_DIR / job_id
    sb_file = job_dir / "storyboard.json"
    if sb_file.exists():
        with open(sb_file, "r", encoding="utf-8") as f:
            return json.load(f)
    raise HTTPException(status_code=404, detail="Storyboard chưa sẵn sàng")

@app.post("/api/re-render")
async def re_render_storyboard(request: Request, background_tasks: BackgroundTasks):
    """
    Tạo lại video theo phân cảnh đã chỉnh sửa (CapCut Re-Render Engine).
    Sử dụng lại toàn bộ ảnh thẻ bài đã beautified sẵn, chỉ render lại audio & ghép nối
    với text/meme mới -> Tốc độ siêu nhanh, không cần upload lại ảnh!
    """
    data = await request.json()
    job_id = data.get("job_id")
    if not job_id:
        raise HTTPException(status_code=400, detail="Thiếu job_id")
        
    orig_dir = UPLOADS_DIR / job_id
    params_file = orig_dir / "params.json"
    if not params_file.exists():
        raise HTTPException(status_code=404, detail="Không tìm thấy cấu hình gốc của video này")
        
    with open(params_file, "r", encoding="utf-8") as f:
        saved_params = json.load(f)
        
    segments = data.get("segments", [])
    segments_by_id = {s["segment_id"]: s for s in segments}
    custom_memes_map = {}
    
    # 1. Cập nhật topic text, voice, meme nếu người dùng có sửa
    if "topic" in segments_by_id:
        topic_seg = segments_by_id["topic"]
        saved_params["topic_text"] = topic_seg.get("text", saved_params["topic_text"])
        if topic_seg.get("voice"):
            saved_params["voice_name"] = topic_seg["voice"]
        if "meme_id" in topic_seg:
            custom_memes_map["topic"] = topic_seg["meme_id"]
            
    # 2. Cập nhật comment & reply
    tree_comments = saved_params.get("tree_comments", [])
    for c_idx, c in enumerate(tree_comments):
        c_seg_id = f"c_{c_idx}"
        if c_seg_id in segments_by_id:
            c_seg = segments_by_id[c_seg_id]
            c["comment_text"] = c_seg.get("text", c["comment_text"])
            if c_seg.get("voice"):
                c["voice"] = c_seg["voice"]
            if "meme_id" in c_seg:
                custom_memes_map[c_seg_id] = c_seg["meme_id"]
                
        for r_idx, r in enumerate(c.get("replies", [])):
            r_seg_id = f"r_{c_idx}_{r_idx}"
            if r_seg_id in segments_by_id:
                r_seg = segments_by_id[r_seg_id]
                r["reply_text"] = r_seg.get("text", r["reply_text"])
                if r_seg.get("voice"):
                    r["voice"] = r_seg["voice"]
                if "meme_id" in r_seg:
                    custom_memes_map[r_seg_id] = r_seg["meme_id"]

    if data.get("voice_rate"):
        saved_params["voice_rate"] = data["voice_rate"]

    # Học hỏi lựa chọn của người dùng để liên tục huấn luyện AI Meme Director
    try:
        from meme_director import AIMemeDirector
        director = AIMemeDirector()
        for seg_id, chosen_m_id in custom_memes_map.items():
            if chosen_m_id and chosen_m_id != "none":
                seg_info = segments_by_id.get(seg_id, {})
                seg_text = seg_info.get("text", "")
                if seg_text:
                    director.learn_user_preference(seg_text, chosen_m_id)
    except Exception as learn_err:
        print(f"⚠️ Lỗi học hỏi tùy chỉnh meme: {learn_err}")

    re_job_id = f"{job_id[:8]}_{uuid.uuid4().hex[:4]}"
    re_dir = UPLOADS_DIR / re_job_id
    re_dir.mkdir(parents=True, exist_ok=True)

    # Tái sử dụng các ảnh thẻ bài đã bo góc đẹp mắt để render siêu tốc
    for img_file in orig_dir.glob("beautified_*.png"):
        try:
            shutil.copy2(str(img_file), str(re_dir / img_file.name))
        except Exception:
            pass

    # Lưu lại params.json cho re_job_id
    saved_params["job_id"] = re_job_id
    with open(re_dir / "params.json", "w", encoding="utf-8") as f:
        json.dump(saved_params, f, ensure_ascii=False, indent=2)

    params_to_run = {
        "topic_img": Path(saved_params["topic_img"]),
        "topic_text": saved_params["topic_text"],
        "topic_video_path": Path(saved_params["topic_video_path"]) if saved_params.get("topic_video_path") else None,
        "topic_video_duration_s": float(saved_params.get("topic_video_duration_s", 3.0)),
        "tree_comments": [
            {
                "comment_img": Path(c["comment_img"]),
                "peek_img": Path(c["peek_img"]) if c.get("peek_img") else None,
                "comment_text": c["comment_text"],
                "voice": c.get("voice"),
                "replies": [
                    {
                        "reply_img": Path(r["reply_img"]),
                        "peek_img": Path(r["peek_img"]) if r.get("peek_img") else None,
                        "reply_text": r["reply_text"],
                        "voice": r.get("voice")
                    } for r in c.get("replies", [])
                ]
            } for c in tree_comments
        ],
        "voice_name": saved_params.get("voice_name", "vi-VN-HoaiMyNeural"),
        "voice_rate": saved_params.get("voice_rate", "+50%"),
        "bg_video_path": Path(saved_params["bg_video_path"]),
        "bgm_path": Path(saved_params["bgm_path"]) if saved_params.get("bgm_path") else None,
        "bgm_volume_db": int(saved_params.get("bgm_volume_db", -22)),
        "mask_user": bool(saved_params.get("mask_user", True)),
        "custom_memes_map": custom_memes_map
    }

    jobs[re_job_id] = {
        "id": re_job_id,
        "status": "queued",
        "progress": 0,
        "status_message": "Khởi động tạo lại video theo chỉnh sửa CapCut..."
    }
    background_tasks.add_task(run_render_tree_task, re_job_id, re_dir, params_to_run)
    return {"job_id": re_job_id}

@app.get("/api/video/{job_id}")
async def get_video(job_id: str):
    if job_id not in jobs or "video_path" not in jobs[job_id]:
        raise HTTPException(status_code=404, detail="Video chưa sẵn sàng")
    video_path = Path(jobs[job_id]["video_path"])
    if not video_path.exists():
        raise HTTPException(status_code=404, detail="File video đã bị di chuyển")
    return FileResponse(video_path, media_type="video/mp4")

@app.post("/api/train-memes")
async def trigger_train_memes():
    """Kích hoạt huấn luyện lại AI Nhận diện Ngữ cảnh & Đạo diễn Meme từ dataset."""
    try:
        from train_meme_intelligence import train_meme_classifier
        train_meme_classifier()
        return {"status": "success", "message": "Đã huấn luyện thành công AI Meme Intelligence v9.0!"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Lỗi huấn luyện: {e}")

@app.get("/api/training-status")
async def get_training_status():
    """Lấy thông tin trạng thái mô hình huấn luyện meme."""
    dataset_file = BASE_DIR / "meme_training_dataset.json"
    if not dataset_file.exists():
        return {"trained": False, "total_classes": 0, "total_examples": 0}
    try:
        with open(dataset_file, "r", encoding="utf-8") as f:
            ds = json.load(f)
        classes = ds.get("classes", {})
        total_exs = sum(len(c.get("examples", [])) for c in classes.values())
        return {
            "trained": True,
            "version": ds.get("version", "9.0"),
            "total_classes": len(classes),
            "total_examples": total_exs,
            "classes": list(classes.keys())
        }
    except Exception as e:
        return {"trained": False, "error": str(e)}

def _start_auto_cleanup_if_configured():
    max_hours_str = os.environ.get("AUTO_CLEANUP_HOURS", "0").strip()
    try:
        max_hours = float(max_hours_str)
    except ValueError:
        max_hours = 0.0
    if max_hours <= 0:
        return

    import time
    def _cleanup_loop():
        while True:
            try:
                cutoff = time.time() - max_hours * 3600.0
                for d in [UPLOADS_DIR, OUTPUTS_DIR, STATIC_DIR / "crops"]:
                    if not d.exists():
                        continue
                    for item in d.iterdir():
                        try:
                            if item.stat().st_mtime < cutoff:
                                if item.is_dir():
                                    shutil.rmtree(item, ignore_errors=True)
                                else:
                                    item.unlink(missing_ok=True)
                        except Exception:
                            pass
                out_final = Path("E:/VIDEO AI/VIDEO_HOAN_THANH") if Path("E:/VIDEO AI/VIDEO_HOAN_THANH").exists() else (BASE_DIR.parent / "VIDEO_HOAN_THANH")
                if out_final.exists():
                    for item in out_final.iterdir():
                        try:
                            if item.is_file() and item.stat().st_mtime < cutoff:
                                item.unlink(missing_ok=True)
                        except Exception:
                            pass
            except Exception:
                pass
            time.sleep(1800)

    t = threading.Thread(target=_cleanup_loop, daemon=True)
    t.start()

@app.on_event("startup")
async def on_startup():
    _start_auto_cleanup_if_configured()

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8000))
    uvicorn.run("server:app", host="0.0.0.0", port=port, reload=False)
