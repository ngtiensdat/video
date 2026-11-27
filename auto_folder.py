r"""
Auto Folder Video Generator for Threads TikTok Studio
Quy trình tự động hóa 100% từ Folder ảnh:
1. Bạn chỉ việc tạo 1 folder trong E:\VIDEO AI\INPUT_THREADS\<tên_folder>
2. Ném các ảnh vào: 1 ảnh chứa chữ 'topic' (hoặc ảnh đầu tiên) là chủ đề, các ảnh còn lại là comment/reply.
3. Chạy script: python auto_folder.py <tên_folder>
AI sẽ tự động gom dòng đọc chuẩn xác, bo góc, ẩn danh, cắt đa tầng và xuất video vào E:\VIDEO AI\VIDEO_HOAN_THANH!
"""

import sys
import os
import shutil
from pathlib import Path

# Thêm studio-web vào sys.path
STUDIO_DIR = Path("E:/VIDEO AI/studio-web")
if str(STUDIO_DIR) not in sys.path:
    sys.path.append(str(STUDIO_DIR))

from ocr_reader import extract_threads_content
from pipeline import compose_tree_video

INPUT_BASE = Path("E:/VIDEO AI/INPUT_THREADS")
OUTPUT_BASE = Path("E:/VIDEO AI/VIDEO_HOAN_THANH")
INPUT_BASE.mkdir(parents=True, exist_ok=True)
OUTPUT_BASE.mkdir(parents=True, exist_ok=True)

IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".jfif", ".webp"}

def process_folder(folder_name_or_path: str, voice_name: str = "vi-VN-HoaiMyNeural", voice_rate: str = "+50%", bg_choice: str = "neon_grid.mp4"):
    target_dir = Path(folder_name_or_path)
    if not target_dir.is_dir():
        target_dir = INPUT_BASE / folder_name_or_path
        
    if not target_dir.is_dir():
        print(f"❌ Không tìm thấy thư mục: {target_dir}")
        return None
        
    print(f"\n🚀 Đang xử lý thư mục dự án: {target_dir.name}")
    # Tự động nhận diện nếu có file nền riêng (video/ảnh), nhạc nền riêng hoặc video minh họa topic
    custom_bg_file = None
    custom_bgm_file = None
    topic_video_file = None
    for f in target_dir.iterdir():
        if f.is_file():
            s_low = f.stem.lower()
            ext_low = f.suffix.lower()
            if any(k in s_low for k in ["bg", "nen", "nền", "background"]):
                if ext_low in {".mp4", ".mov", ".webm", ".mkv", ".png", ".jpg", ".jpeg"}:
                    custom_bg_file = f
            elif any(k in s_low for k in ["bgm", "music", "nhac", "nhạc", "sound"]):
                if ext_low in {".mp3", ".wav", ".m4a"}:
                    custom_bgm_file = f
            elif any(k in s_low for k in ["topic_video", "clip", "minh_hoa", "minhhoa", "video"]):
                if ext_low in {".mp4", ".mov", ".webm", ".mkv"}:
                    topic_video_file = f

    all_images = sorted([
        f for f in target_dir.iterdir()
        if f.is_file() and f.suffix.lower() in IMAGE_EXTS and f != custom_bg_file
    ], key=lambda x: x.name.lower())
    
    if not all_images:
        print(f"⚠️ Thư mục không có file ảnh nào ({', '.join(IMAGE_EXTS)})")
        return None
        
    # 1. Tìm ảnh Topic (ảnh có tên 'topic', 'ques', 'question', 'tieude' hoặc ảnh đầu tiên)
    topic_img = None
    for img in all_images:
        s_low = img.stem.lower()
        if any(k in s_low for k in ["topic", "ques", "tieu_de", "tieude", "cauhoi", "question"]):
            topic_img = img
            break
    if not topic_img:
        topic_img = all_images[0]
        
    remaining_images = [img for img in all_images if img != topic_img]
    if not remaining_images:
        print("⚠️ Cần ít nhất 1 ảnh Bình luận (Comment) bên cạnh ảnh Topic!")
        return None
        
    # Nhận diện nếu có file reply riêng theo tên (vd: reply_cmt1 hoặc reply_1)
    import re
    reply_files = {} # { cmt_num: [reply_file, ...] }
    comment_files = []
    
    for img in remaining_images:
        m = re.search(r'reply[_\s]*(?:cmt|c)?(\d+)', img.stem, re.IGNORECASE)
        if m:
            num = int(m.group(1))
            reply_files.setdefault(num, []).append(img)
        else:
            comment_files.append(img)
            
    # Natural sort cho comment_files (đưa 'ảnh cuối', 'cuoi', 'end' về cuối cùng)
    def natural_key(p: Path):
        name = p.stem.lower()
        if any(k in name for k in ['cuoi', 'cuối', 'end', 'ket', 'kết']):
            priority = 999999
        else:
            priority = 0
        tokens = [int(t) if t.isdigit() else t for t in re.split(r'(\d+)', name)]
        return (priority, tokens)
        
    comment_files.sort(key=natural_key)
    
    # Đảm bảo các reply file không bị sót nếu không khớp số
    all_assigned_replies = set()
    for r_list in reply_files.values():
        all_assigned_replies.update(r_list)
    unassigned = [img for img in remaining_images if img not in comment_files and img not in all_assigned_replies]
    comment_files.extend(unassigned)
        
    print(f"📌 Ảnh Topic: {topic_img.name}")
    print(f"💬 Số lượng ảnh bình luận còn lại: {len(comment_files)} (Kèm {len(all_assigned_replies)} ảnh reply riêng)")
    
    # Tạo work_dir tạm
    work_dir = target_dir / "_temp_render"
    if work_dir.exists():
        shutil.rmtree(work_dir)
    work_dir.mkdir(parents=True, exist_ok=True)
    
    # 2. Quét OCR Topic
    ocr_topic = extract_threads_content(topic_img, out_dir=work_dir)
    top_clean_img = Path(ocr_topic["parent_img"])
    top_text = ocr_topic["main_text"]
    print(f"  -> Topic text: '{top_text[:60]}...'")
    
    # 3. Quét & Tự động cắt tách đa tầng các ảnh comment
    tree = []
    for c_idx, c_file in enumerate(comment_files):
        print(f"  -> Đang phân tích ảnh #{c_idx+1}: {c_file.name}...")
        m_num = re.search(r'\d+', c_file.stem)
        c_num = int(m_num.group(0)) if m_num else (c_idx + 1)
        
        ocr_c = extract_threads_content(c_file, out_dir=work_dir)
        c_parent_img = Path(ocr_c["parent_img"])
        c_main_text = ocr_c["main_text"]
        
        replies = []
        # A. Nếu ảnh tự chứa reply bên trong (multi_reply)
        for r in ocr_c.get("replies", []):
            if r.get("reply_img") and Path(r["reply_img"]).exists():
                replies.append({
                    "reply_img": Path(r["reply_img"]),
                    "peek_img": Path(r["peek_img"]) if r.get("peek_img") else None,
                    "has_attached_image": r.get("has_attached_image", False),
                    "reply_text": r.get("reply_text", ""),
                    "voice": None
                })
                
        # B. Nếu có file reply riêng được đặt tên đi kèm (vd: reply_cmt1.jfif)
        if c_num in reply_files:
            for r_file in reply_files[c_num]:
                print(f"     🔗 Tự động kết nối file reply riêng: {r_file.name} -> {c_file.name}")
                ocr_r = extract_threads_content(r_file, out_dir=work_dir)
                r_img = Path(ocr_r["parent_img"]) if ocr_r.get("parent_img") else r_file
                replies.append({
                    "reply_img": r_img,
                    "peek_img": Path(ocr_r["peek_img"]) if ocr_r.get("peek_img") else None,
                    "has_attached_image": ocr_r.get("has_attached_image", False),
                    "reply_text": ocr_r.get("main_text", ""),
                    "voice": None
                })
                
        tree.append({
            "comment_img": c_parent_img,
            "peek_img": Path(ocr_c["peek_img"]) if ocr_c.get("peek_img") else None,
            "has_attached_image": ocr_c.get("has_attached_image", False),
            "comment_text": c_main_text,
            "replies": replies
        })
        
        if replies:
            print(f"     ✂️ Tự động chia nhỏ: 1 Comment cha + {len(replies)} Reply con")
        else:
            print(f"     📌 Thẻ đơn")
            
    # 4. Render Video
    if custom_bg_file:
        print(f"🎬 Phát hiện Video/Ảnh nền riêng trong thư mục: {custom_bg_file.name}")
        bg_video = custom_bg_file
    else:
        from bg_library import load_library
        lib = load_library()
        if bg_choice in ["random", "auto"] or not (STUDIO_DIR / "assets" / "bg" / bg_choice).exists():
            import random
            chosen = random.choice(lib)
            bg_video = STUDIO_DIR / "assets" / chosen["file"]
            print(f"🎲 Tự động bốc ngẫu nhiên nền từ kho: {chosen['name']}")
        else:
            bg_video = STUDIO_DIR / "assets" / "bg" / bg_choice
        
    if custom_bgm_file:
        print(f"🎵 Phát hiện Nhạc nền riêng trong thư mục: {custom_bgm_file.name}")
        bgm_music = custom_bgm_file
    else:
        bgm_music = STUDIO_DIR / "assets" / "music" / "lofi_chill.mp3"
    
    clean_job_id = target_dir.name.replace(" ", "_").lower()
    
    out_video = compose_tree_video(
        job_id=clean_job_id,
        work_dir=work_dir,
        topic_img=top_clean_img,
        topic_text=top_text,
        tree_comments=tree,
        voice_name=voice_name,
        voice_rate=voice_rate,
        bg_video_path=bg_video,
        bgm_path=bgm_music,
        topic_video_path=topic_video_file,
        topic_video_duration_s=3.0
    )
    
    final_output = OUTPUT_BASE / f"threads_{clean_job_id}.mp4"
    if out_video.exists():
        shutil.copy2(out_video, final_output)
        print(f"\n✨ XUẤT VIDEO THÀNH CÔNG 100%!")
        print(f"📁 Video lưu tại: {final_output}")
        return final_output
    return None

if __name__ == "__main__":
    if len(sys.argv) > 1:
        folder_arg = sys.argv[1]
        process_folder(folder_arg)
    else:
        # Nếu không truyền tham số, tìm thư mục con mới nhất trong INPUT_THREADS
        subdirs = [d for d in INPUT_BASE.iterdir() if d.is_dir() and not d.name.startswith("_")]
        if subdirs:
            latest_dir = max(subdirs, key=lambda x: x.stat().st_mtime)
            print(f"🔍 Tự động phát hiện thư mục mới nhất: {latest_dir.name}")
            process_folder(latest_dir)
        else:
            print("💡 Hướng dẫn sử dụng:")
            print(f"  1. Tạo thư mục ảnh trong: {INPUT_BASE}")
            print(f"  2. Chạy: python auto_folder.py <tên_thư_mục>")
