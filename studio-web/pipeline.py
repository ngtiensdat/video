"""
Pipeline Module for Threads TikTok Video Studio
Tự động hóa toàn bộ quy trình: Bo góc thẻ, Che tên người dùng (ẩn danh),
Tạo giọng đối đáp chuẩn TikTok (Nam/Nữ), Lồng tiếng Ding chuông, Nhạc Lofi & Render FFmpeg 9:16
Hỗ trợ cấu trúc CÂY HỘI THOẠI (Comment cha -> Các nhánh Reply con).
"""

import re
import os
import sys
import uuid
import json
import math
import shutil
import asyncio
import subprocess
from pathlib import Path
from typing import List, Dict, Any, Tuple, Optional, Callable

from PIL import Image, ImageDraw, ImageFilter
from pydub import AudioSegment
import edge_tts

from text_processor import normalize_threads_text

ROOT_PROJECT_DIR = Path("E:/VIDEO AI") if Path("E:/VIDEO AI").exists() else Path(__file__).resolve().parent.parent
OUTPUT_FINAL_DIR = ROOT_PROJECT_DIR / "VIDEO_HOAN_THANH"

def beautify_card(
    img_path: Path,
    out_path: Path,
    target_width: int = 860,
    max_height: Optional[int] = None,
    radius: int = 28,
    pad: int = 20,
    mask_user: bool = True
) -> Tuple[int, int]:
    """
    Bo tròn 4 góc, thêm đổ bóng mềm mại và tự động co giãn thích ứng:
    - GIỮ 100% NGUYÊN VẸN KHUNG ẢNH GỐC, TUYỆT ĐỐI KHÔNG CẮT XÉN (NO CROPPING).
    - Hiển thị trọn vẹn toàn bộ ảnh đính kèm trong đoạn văn bản (full xe, biển số, tòa nhà...).
    - Co giãn đồng dạng (proportional fit) theo target_width và max_height để vừa vặn hoàn hảo trong tầm nhìn TikTok.
    """
    im = Image.open(img_path).convert("RGBA")
    orig_w, orig_h = im.size
    
    scale = target_width / float(orig_w)
    if max_height and (orig_h * scale) > max_height:
        scale = max_height / float(orig_h)
        
    final_w = max(100, int(orig_w * scale))
    final_h = max(60, int(orig_h * scale))
    im = im.resize((final_w, final_h), Image.Resampling.LANCZOS)
    
    # Nếu ảnh đã được OCR ẩn danh chính xác theo từng bounding box thì không cần vẽ đè
    if any(tag in str(img_path) for tag in ["_clean", "_parent", "_reply", "_anon"]):
        mask_user = False

    # Che tên người dùng nếu được yêu cầu (tự động nhận diện màu nền Dark/Light và vị trí header)
    if mask_user:
        # Lấy mẫu màu nền card tại vùng trống phía trên
        sample_x = min(int(final_w * 0.4), final_w - 10)
        sample_y = min(15, final_h - 5)
        bg_sample = im.getpixel((sample_x, sample_y))
        
        # Nếu RGBA thì lấy RGB
        mask_fill = (bg_sample[0], bg_sample[1], bg_sample[2], 255)
            
        draw_mask = ImageDraw.Draw(im)
        # Vị trí username & timestamp: ngay bên phải avatar (y: 8..52 px)
        header_y1 = max(4, int(final_h * 0.03))
        header_y2 = min(56, int(final_h * 0.22))
        draw_mask.rounded_rectangle((int(final_w * 0.1), header_y1, int(final_w * 0.52), header_y2), radius=8, fill=mask_fill)
    
    # Tạo mặt nạ bo góc
    mask = Image.new("L", (final_w, final_h), 0)
    draw = ImageDraw.Draw(mask)
    draw.rounded_rectangle((0, 0, final_w, final_h), radius=radius, fill=255)
    
    card_rounded = Image.new("RGBA", (final_w, final_h), (0, 0, 0, 0))
    card_rounded.paste(im, (0, 0), mask=mask)
    
    # Tạo vùng đổ bóng mềm
    shadow_w = final_w + pad * 2
    shadow_h = final_h + pad * 2
    shadow_img = Image.new("RGBA", (shadow_w, shadow_h), (0, 0, 0, 0))
    shadow_draw = ImageDraw.Draw(shadow_img)
    shadow_draw.rounded_rectangle(
        (pad, pad + 10, pad + final_w, pad + 10 + final_h),
        radius=radius,
        fill=(0, 0, 0, 160)
    )
    shadow_img = shadow_img.filter(ImageFilter.GaussianBlur(16))
    shadow_img.paste(card_rounded, (pad, pad), mask=card_rounded)
    shadow_img.save(out_path)
    return shadow_img.size[0], shadow_img.size[1]

def calculate_adaptive_speed(text: str, base_rate_str: str = "+50%") -> float:
    """
    DẠY AI QUY TẮC ĐỘ DÀI: TEXT CÀNG DÀI THÌ ĐỌC CÀNG NHANH, KHÔNG ĐỂ LÊ THÊ!
    - Văn bản ngắn (<= 12 từ): Đọc rõ ràng, tròn vành rõ chữ ở tốc độ cơ bản (vd: 1.50x).
    - Văn bản vừa (13 - 25 từ): Tăng tốc nhẹ (+8% ~ 1.62x) để duy trì sự mượt mà.
    - Văn bản dài (26 - 45 từ): Tăng tốc vừa (+16% ~ 1.74x) tạo nhịp điệu cuốn hút.
    - Văn bản rất dài (46 - 70 từ): Tăng tốc mạnh (+25% ~ 1.88x) giải thích dứt khoát.
    - Văn bản cực dài (> 70 từ): Tăng tốc siêu tốc (+33% ~ 2.00x), kết thúc nhanh gọn.
    Capped an toàn ở tối đa 2.0x để giọng luôn tự nhiên, không bị vấp hoặc méo tiếng.
    """
    base_factor = 1.50
    if base_rate_str:
        m = re.search(r"([+-]?\d+)", str(base_rate_str))
        if m:
            pct = float(m.group(1))
            base_factor = max(0.8, min(2.0, 1.0 + (pct / 100.0)))
    
    clean = normalize_threads_text(text)
    words = len(re.findall(r"\w+", clean))
    
    if words <= 12:
        speed_bonus = 0.00   # <= 12 từ: Giữ tốc độ gốc
    elif words <= 25:
        speed_bonus = 0.08   # 13-25 từ: +8%
    elif words <= 45:
        speed_bonus = 0.16   # 26-45 từ: +16%
    elif words <= 70:
        speed_bonus = 0.25   # 46-70 từ: +25%
    else:
        speed_bonus = 0.33   # > 70 từ: +33%
        
    target_speed = base_factor * (1.0 + speed_bonus)
    return round(min(2.0, max(1.0, target_speed)), 2)

def accelerate_audio_file(audio_path: Path, speed_factor: float) -> bool:
    """
    Tăng tốc file âm thanh bằng FFmpeg atempo (bảo toàn cao độ pitch hoàn hảo).
    speed_factor nằm trong khoảng [1.0, 2.0].
    """
    if speed_factor <= 1.02:
        return True
    
    speed_factor = min(2.0, max(0.5, speed_factor))
    tmp_path = audio_path.with_suffix(".tempo_tmp.mp3")
    cmd = [
        "ffmpeg", "-y", "-v", "error",
        "-i", str(audio_path),
        "-filter:a", f"atempo={speed_factor:.3f}",
        "-q:a", "2",
        str(tmp_path)
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode == 0 and tmp_path.exists() and tmp_path.stat().st_size > 500:
        try:
            audio_path.unlink()
        except OSError:
            pass
        tmp_path.replace(audio_path)
        return True
    else:
        if tmp_path.exists():
            try:
                tmp_path.unlink()
            except OSError:
                pass
        return False

async def gen_voice(
    text: str,
    out_path: Path,
    voice: str = "vi-VN-NamMinhNeural",
    rate: str = "+50%",
    retries: int = 3
) -> bool:
    """
    Tạo audio TTS siêu ổn định với Adaptive Pacing AI:
    - Tự động nhận diện độ dài văn bản (word count) để tăng tốc độ đọc lũy tiến.
    - Văn bản càng dài -> đọc càng nhanh (lên tới 2.0x) để clip luôn gãy gọn, cuốn hút, không lê thê.
    - Sinh âm thanh gốc ở tốc độ chuẩn ổn định (tránh lỗi Azure rate limit), sau đó tăng tốc bằng FFmpeg atempo (bảo toàn cao độ).
    - Hỗ trợ đầy đủ fallback gTTS nếu Edge-TTS bị chặn, đảm bảo fallback cũng được tăng tốc đồng bộ.
    """
    clean_text = normalize_threads_text(text)
    if not clean_text or len(clean_text.strip()) < 2:
        return False

    # Tính toán tốc độ tối ưu dựa trên độ dài văn bản
    target_speed = calculate_adaptive_speed(clean_text, rate)
    word_count = len(re.findall(r"\w+", clean_text))
    print(f"🎙️ [Adaptive TTS] '{clean_text[:35]}...' ({word_count} từ) -> Tốc độ: {target_speed:.2f}x")

    alt_voice = "vi-VN-HoaiMyNeural" if "NamMinh" in voice else "vi-VN-NamMinhNeural"
    voice_attempts = [voice, alt_voice, voice]
    
    # Để Edge-TTS hoạt động 100% không bị server Microsoft ngắt kết nối (NoAudioReceived),
    # Edge-TTS luôn được sinh ở rate='+0%' (hoặc '+5%'), sau đó FFmpeg atempo sẽ kéo tốc độ lên target_speed chính xác.
    edge_rates = ["+0%", "+5%", "+0%"]
    
    generated_ok = False

    # 1. Thử Edge-TTS
    for attempt in range(retries):
        cur_voice = voice_attempts[attempt]
        cur_rate = edge_rates[attempt]
        try:
            if out_path.exists():
                try:
                    out_path.unlink()
                except OSError:
                    pass
            comm = edge_tts.Communicate(clean_text, cur_voice, rate=cur_rate)
            await asyncio.wait_for(comm.save(str(out_path)), timeout=7.0)
            if out_path.exists() and out_path.stat().st_size > 500:
                generated_ok = True
                await asyncio.sleep(0.1)
                break
        except Exception:
            await asyncio.sleep(0.3)
            
    # 2. Fallback sang Google Text-to-Speech (gTTS) nếu Edge-TTS bị Azure block
    if not generated_ok:
        try:
            from gtts import gTTS
            print(f"🔄 Đang kích hoạt gTTS Fallback cho đoạn: '{clean_text[:40]}...'")
            tts = gTTS(text=clean_text, lang="vi")
            tts.save(str(out_path))
            if out_path.exists() and out_path.stat().st_size > 500:
                generated_ok = True
        except Exception as e:
            print(f"⚠️ gTTS fallback cũng thất bại: {e}")

    # 3. Fallback sang âm thanh im lặng nếu tất cả đều thất bại
    if not generated_ok:
        try:
            from pydub import AudioSegment
            print(f"⚠️ Tạo audio im lặng dự phòng cho đoạn: '{clean_text[:40]}...'")
            AudioSegment.silent(duration=2000).export(str(out_path), format="mp3")
            return True
        except Exception:
            return False

    # 4. Áp dụng Adaptive Pacing Acceleration (Tăng tốc lũy tiến theo độ dài chữ)
    if generated_ok and target_speed > 1.01:
        accelerate_audio_file(out_path, target_speed)

    return True

def get_video_duration(path: Path) -> float:
    """Đo thời lượng video bằng ffprobe."""
    try:
        cmd = [
            "ffprobe", "-v", "error",
            "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1",
            str(path)
        ]
        res = subprocess.run(cmd, capture_output=True, text=True)
        return float(res.stdout.strip())
    except Exception:
        return 0.0

def prepare_stitched_background(
    bg_video_path: Path,
    target_duration_s: float,
    work_dir: Path,
    log_func: Optional[Callable[[int, str], None]] = None
) -> Path:
    """
    Tự động chuẩn bị & ghép nối video nền theo yêu cầu:
    - Nếu là ảnh tĩnh: Trả về ảnh tĩnh để xử lý loop.
    - Nếu video nền đã dài hơn thời lượng video (>= target_duration_s): Sử dụng trực tiếp.
    - NẾU VIDEO NỀN NGẮN (< target_duration_s):
      Tự động tìm kiếm các video CÙNG LOẠI/CHỦ ĐỀ (baking, gameplay, nature, satisfying...)
      trong kho assets/bg và thư viện library.json, ghép nối lần lượt (stitch/concat)
      chuẩn 1080x1920 30fps liền mạch, chuyển cảnh đa dạng cho tới khi đủ thời lượng video!
    """
    if not bg_video_path or not Path(bg_video_path).exists():
        return bg_video_path

    # Nếu là ảnh tĩnh, không cần ghép
    if Path(bg_video_path).suffix.lower() in [".jpg", ".jpeg", ".png", ".webp"]:
        return bg_video_path

    main_dur = get_video_duration(bg_video_path)
    if main_dur >= target_duration_s:
        return bg_video_path

    # Video ngắn hơn thời lượng video -> Kích hoạt cơ chế ghép video cùng loại
    if log_func:
        log_func(65, f"🎬 Video nền ({main_dur:.1f}s) ngắn hơn kịch bản ({target_duration_s:.1f}s). Đang tự động ghép các video cùng loại...")

    bg_dir = Path(bg_video_path).parent
    lib_file = bg_dir / "library.json"
    
    # 1. Nhận diện chủ đề (Theme) của video nền
    detected_theme = None
    if lib_file.exists():
        try:
            with open(lib_file, "r", encoding="utf-8") as f:
                lib_data = json.load(f)
            for it in lib_data:
                if it.get("id") == bg_video_path.name or bg_video_path.name in it.get("file", ""):
                    detected_theme = it.get("theme")
                    break
        except Exception:
            pass

    if not detected_theme:
        name_lower = bg_video_path.stem.lower()
        for candidate_theme in ["baking", "nature", "gameplay", "satisfying", "cooking", "chill"]:
            if candidate_theme in name_lower:
                detected_theme = candidate_theme
                break

    # 2. Tìm tất cả các video cùng chủ đề trong kho
    same_theme_videos = [bg_video_path]
    if bg_dir.exists():
        for f in sorted(bg_dir.iterdir()):
            if f.is_file() and f.suffix.lower() == ".mp4" and f != bg_video_path and not f.name.endswith(".part") and not f.name.startswith("raw_"):
                if detected_theme and (detected_theme in f.name.lower()):
                    same_theme_videos.append(f)

    # Lọc các video có độ dài hợp lệ (> 1s)
    valid_videos = []
    seen = set()
    for v in same_theme_videos:
        if v.name not in seen and v.exists():
            d = get_video_duration(v)
            if d > 1.0:
                valid_videos.append((v, d))
                seen.add(v.name)

    if not valid_videos:
        return bg_video_path

    # 3. Tính toán chuỗi video cần ghép nối
    sum_dur = sum(d for _, d in valid_videos)
    repeats = int(math.ceil(target_duration_s / max(1.0, sum_dur))) + 1
    extended_list = valid_videos * repeats

    selected_clips = []
    accum_dur = 0.0
    for v, d in extended_list:
        selected_clips.append(v)
        accum_dur += d
        if accum_dur >= target_duration_s + 2.0:
            break

    stitched_output = work_dir / f"stitched_bg_{uuid.uuid4().hex[:6]}.mp4"
    inputs = []
    filter_parts = []
    for idx, clip in enumerate(selected_clips):
        inputs.extend(["-i", str(clip)])
        filter_parts.append(f"[{idx}:v]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,setsar=1,fps=30[v{idx}]")

    v_tags = "".join(f"[v{i}]" for i in range(len(selected_clips)))
    filter_parts.append(f"{v_tags}concat=n={len(selected_clips)}:v=1:a=0[vcat]")
    filter_parts.append(f"[vcat]trim=duration={target_duration_s + 1.0:.2f},setpts=PTS-STARTPTS[outv]")

    cmd_concat = [
        "ffmpeg", "-y",
        *inputs,
        "-filter_complex", ";".join(filter_parts),
        "-map", "[outv]",
        "-c:v", "libx264",
        "-preset", "veryfast",
        "-crf", "22",
        "-an",
        str(stitched_output)
    ]

    try:
        res = subprocess.run(cmd_concat, capture_output=True, text=True, timeout=45)
        if stitched_output.exists() and stitched_output.stat().st_size > 1000:
            print(f"✨ [Smart BG Stitcher] Đã ghép thành công {len(selected_clips)} video cùng loại [{detected_theme or 'clip'}] -> {stitched_output.name} ({get_video_duration(stitched_output):.1f}s)")
            return stitched_output
    except Exception as e:
        print(f"⚠️ Lỗi khi ghép video nền: {e}")

    return bg_video_path

def compose_tree_video(
    job_id: str,
    work_dir: Path,
    topic_img: Path,
    topic_text: str,
    tree_comments: List[Dict[str, Any]], 
    voice_name: str = "vi-VN-HoaiMyNeural",
    voice_rate: str = "+50%",
    bg_video_path: Path = None,
    bgm_path: Path = None,
    sfx_path: Path = None,
    reply_sfx_path: Path = None,
    bgm_volume_db: int = -22,
    mask_user: bool = True,
    enable_memes: bool = True,
    topic_video_path: Optional[Path] = None,
    topic_video_duration_s: float = 3.0,
    custom_memes_map: Optional[Dict[str, Any]] = None,
    cancel_check: Optional[Callable[[], bool]] = None,
    proc_tracker: Optional[Callable[[Optional[subprocess.Popen]], None]] = None,
    progress_callback: Callable[[int, str], None] = None
) -> Tuple[Path, Dict[str, Any]]:
    """
    Xử lý tạo video chuẩn Cây Hội Thoại (Topic -> Comment cha -> Các Reply con).
    Tự động kết nối đối thoại: Giọng Nam/Nữ đối lập, chuông Ding, Comment cha neo giữ
    khi Reply xuất hiện bên dưới. Hỗ trợ hủy tiến trình thời gian thực.
    """
    def log(pct: int, msg: str):
        if cancel_check and cancel_check():
            raise InterruptedError("Tiến trình đã bị người dùng hủy bỏ")
        if progress_callback:
            progress_callback(pct, msg)
        print(f"[{pct}%] {msg}")

    # 0. Đảm bảo 100% tài nguyên tồn tại (Bulletproof Asset Guard & AI Situation Auto-Director)
    assets_dir = Path(__file__).resolve().parent / "assets"
    
    # Nếu chưa có bg_video hoặc bgm, AI tự động phân tích tình huống văn bản để đề xuất
    if not bg_video_path or not Path(bg_video_path).exists() or not bgm_path or not Path(bgm_path).exists():
        try:
            from situation_director import VideoSituationDirector
            from bg_library import load_library
            all_c_texts = [c.get("comment_text", "") for c in tree_comments]
            for c in tree_comments:
                for r in c.get("replies", []):
                    all_c_texts.append(r.get("reply_text", ""))
            sit_director = VideoSituationDirector(load_library())
            rec = sit_director.analyze_situation(topic_text=topic_text, comments=all_c_texts)
            if not bg_video_path or not Path(bg_video_path).exists():
                rec_bg_file = assets_dir / "bg" / rec["recommended_bg"]
                if rec_bg_file.exists():
                    bg_video_path = rec_bg_file
            if not bgm_path or not Path(bgm_path).exists():
                rec_bgm_file = assets_dir / "music" / rec["recommended_bgm"]
                if rec_bgm_file.exists():
                    bgm_path = rec_bgm_file
        except Exception as sit_err:
            print(f"⚠️ Lỗi AI Situation Director fallback: {sit_err}")

    if not bg_video_path or not Path(bg_video_path).exists():
        fallback_bg = assets_dir / "bg" / "neon_grid.mp4"
        if fallback_bg.exists():
            bg_video_path = fallback_bg
        else:
            generated_bg = work_dir / "safe_bg.mp4"
            if not generated_bg.exists():
                cmd_bg = [
                    "ffmpeg", "-y", "-f", "lavfi",
                    "-i", "color=c=0x0a0a14:s=1080x1920:d=30",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", str(generated_bg)
                ]
                subprocess.run(cmd_bg, capture_output=True)
            bg_video_path = generated_bg
            
    if not sfx_path or not Path(sfx_path).exists():
        for candidate in ["pop.mp3", "card_pop.wav"]:
            if (assets_dir / "sfx" / candidate).exists():
                sfx_path = assets_dir / "sfx" / candidate
                break
        
    if not reply_sfx_path or not Path(reply_sfx_path).exists():
        for candidate in ["reply_ding.mp3", "reply_ding.wav", "pop.mp3"]:
            if (assets_dir / "sfx" / candidate).exists():
                reply_sfx_path = assets_dir / "sfx" / candidate
                break
        
    if not bgm_path or not Path(bgm_path).exists():
        fb_bgm = assets_dir / "music" / "lofi_chill.mp3"
        bgm_path = fb_bgm if fb_bgm.exists() else None

    log(5, "🎨 Đang xử lý bo góc, đổ bóng và che tên tài khoản (ẩn danh bảo mật)...")
    
    # 1. Beautify topic card (Căn chỉnh chuẩn Vùng an toàn TikTok - Safe Zone)
    # Chủ đề ở trên cùng: GIỮ 100% NGUYÊN VẸN KHUNG ẢNH GỐC, KHÔNG CẮT XÉN, rộng tối đa 840, cao tối đa 520
    topic_card_path = work_dir / "beautified_topic.png"
    topic_w, topic_h = beautify_card(topic_img, topic_card_path, target_width=840, max_height=520, mask_user=False)
    topic_x = (1080 - topic_w) // 2
    topic_y = 130  # Vừa vặn bên dưới thanh tìm kiếm TikTok
    avail_top = topic_y + topic_h + 20
    avail_bottom = 1600  # Vùng an toàn trên đĩa nhạc và caption TikTok (1600..1920px)
    avail_h = max(300, avail_bottom - avail_top)
    
    # 2. Beautify comment cards: HIỂN THỊ TRỌN VẸN 100% ẢNH NỘI DUNG (KHÔNG CẮT XÉN, TO RÕ TRONG BÀI)
    for c_idx, c in enumerate(tree_comments):
        c_path = work_dir / f"beautified_c_{c_idx+1:02d}.png"
        replies = c.get("replies", [])
        if not replies:
            # Thẻ đơn: Hiển thị trọn vẹn 100% khung ảnh gốc, to full ảnh trong bài viết, không bị cắt cụt
            if enable_memes:
                # Khi có Meme: Đặt thẻ comment ở vị trí thoáng đẹp ngay dưới topic (avail_top + 15),
                # giới hạn chiều cao vừa vặn (max 560px) để toàn bộ không gian bên dưới (từ y ~ 850 đến 1850)
                # rộng thênh thang cho meme ~800px hiển thị sống động mà KHÔNG BAO GIỜ bị che thẻ bài!
                single_max_h = min(560, avail_h - 20)
                cw, ch = beautify_card(c["comment_img"], c_path, target_width=860, max_height=single_max_h, mask_user=mask_user)
                c["card_path"] = c_path
                c["card_size"] = (cw, ch)
                c["x"] = (1080 - cw) // 2
                c["y"] = avail_top + 15
            else:
                single_max_h = min(860, avail_h - 20)
                cw, ch = beautify_card(c["comment_img"], c_path, target_width=860, max_height=single_max_h, mask_user=mask_user)
                c["card_path"] = c_path
                c["card_size"] = (cw, ch)
                c["x"] = (1080 - cw) // 2
                c["y"] = avail_top + (avail_h - ch) // 2
            
            # Thẻ hé lộ 1/5 (Peek Card): Khóa cùng tọa độ X, Y để khi bung ảnh mở rộng mượt mà không bị giật
            if c.get("peek_img") and Path(c["peek_img"]).exists():
                c_peek_path = work_dir / f"beautified_c_{c_idx+1:02d}_peek.png"
                cpw, cph = beautify_card(c["peek_img"], c_peek_path, target_width=860, max_height=single_max_h, mask_user=mask_user)
                c["peek_card_path"] = c_peek_path
                c["peek_size"] = (cpw, cph)
                c["peek_x"] = c["x"]
                c["peek_y"] = c["y"]
            else:
                c["peek_card_path"] = None
        else:
            # Thẻ có reply: Căn chỉnh 2 thẻ cha và con cân đối, cao tối đa 440px mỗi thẻ, không cắt xén
            max_each = min(440, int((avail_h - 30) * 0.48))
            cw, ch = beautify_card(c["comment_img"], c_path, target_width=840, max_height=max_each, mask_user=mask_user)
            c["card_path"] = c_path
            c["card_size"] = (cw, ch)
            c["x"] = (1080 - cw) // 2
            c["y"] = avail_top
            
            if c.get("peek_img") and Path(c["peek_img"]).exists():
                c_peek_path = work_dir / f"beautified_c_{c_idx+1:02d}_peek.png"
                cpw, cph = beautify_card(c["peek_img"], c_peek_path, target_width=840, max_height=max_each, mask_user=mask_user)
                c["peek_card_path"] = c_peek_path
                c["peek_size"] = (cpw, cph)
                c["peek_x"] = c["x"]
                c["peek_y"] = c["y"]
            else:
                c["peek_card_path"] = None
            
            for r_idx, r in enumerate(replies):
                if r.get("reply_img"):
                    r_path = work_dir / f"beautified_r_{c_idx+1:02d}_{r_idx+1:02d}.png"
                    rw, rh = beautify_card(r["reply_img"], r_path, target_width=840, max_height=max_each, radius=24, mask_user=mask_user)
                    r["card_path"] = r_path
                    r["card_size"] = (rw, rh)
                    r["x"] = (1080 - rw) // 2
                    r["y"] = c["y"] + ch + 20
                    
                    if r.get("peek_img") and Path(r["peek_img"]).exists():
                        r_peek_path = work_dir / f"beautified_r_{c_idx+1:02d}_{r_idx+1:02d}_peek.png"
                        rpw, rph = beautify_card(r["peek_img"], r_peek_path, target_width=840, max_height=max_each, radius=24, mask_user=mask_user)
                        r["peek_card_path"] = r_peek_path
                        r["peek_size"] = (rpw, rph)
                        r["peek_x"] = r["x"]
                        r["peek_y"] = r["y"]
                    else:
                        r["peek_card_path"] = None
                else:
                    r["card_path"] = None
                    r["peek_card_path"] = None
                    r["card_size"] = (0, 0)
                    r["x"] = 0
                    r["y"] = 0
                
    log(20, "🧠 Đang lọc sạch icon, teencode và chuẩn hóa từ viết tắt chính xác...")
    clean_topic_text = normalize_threads_text(topic_text)
    
    log(30, f"🎙️ Đang tạo giọng đọc đối thoại AI ({voice_name}, tốc độ {voice_rate})...")
    opposite_voice = "vi-VN-HoaiMyNeural" if "NamMinh" in voice_name else "vi-VN-NamMinhNeural"
    
    # 2. Sinh giọng TTS theo thứ tự & ĐẢM BẢO 100% TẤT CẢ CÁC THẺ ĐƯỢC GIỮ LẠI (KHÔNG ĂN BỚT ẢNH NÀO)
    async def make_all_voices():
        v_topic = work_dir / "voice_topic.mp3"
        topic_ok = await gen_voice(clean_topic_text, v_topic, voice_name, voice_rate)
        if not topic_ok:
            await gen_voice("Chủ đề trên Threads", v_topic, voice_name, voice_rate)
        if not v_topic.exists() or v_topic.stat().st_size < 500:
            AudioSegment.silent(duration=1500).export(str(v_topic), format="mp3")
            
        for c_idx, c in enumerate(tree_comments):
            v_c = work_dir / f"voice_c_{c_idx+1:02d}.mp3"
            raw_text = c.get("comment_text", "").strip()
            c_text = raw_text if (raw_text and len(raw_text) >= 2) else f"Bình luận thứ {c_idx+1}"
            c_ok = await gen_voice(c_text, v_c, voice_name, voice_rate)
            
            # ĐẢM BẢO 100% THẺ ĐƯỢC DÙNG: KHÔNG BAO GIỜ BỎ QUA THẺ!
            if not c_ok or not v_c.exists() or v_c.stat().st_size < 500:
                print(f"⚠️ Tạo giọng đọc mặc định cho Comment #{c_idx+1} để đảm bảo 100% ảnh hiển thị...")
                await gen_voice(f"Bình luận thứ {c_idx+1}", v_c, voice_name, voice_rate)
                if not v_c.exists() or v_c.stat().st_size < 500:
                    AudioSegment.silent(duration=2500).export(str(v_c), format="mp3")
                
            c["voice_path"] = v_c
            
            for r_idx, r in enumerate(c.get("replies", [])):
                v_r = work_dir / f"voice_r_{c_idx+1:02d}_{r_idx+1:02d}.mp3"
                alt_r_voice = opposite_voice if (r_idx % 2 == 0) else voice_name
                r_voice = r.get("voice") or alt_r_voice
                r_raw_text = r.get("reply_text", "").strip()
                r_text = r_raw_text if (r_raw_text and len(r_raw_text) >= 2) else f"Phản hồi thứ {r_idx+1}"
                r_ok = await gen_voice(r_text, v_r, r_voice, voice_rate)
                
                # ĐẢM BẢO 100% CÁC THẺ REPLY ĐƯỢC DÙNG: KHÔNG BAO GIỜ BỎ QUA!
                if not r_ok or not v_r.exists() or v_r.stat().st_size < 500:
                    print(f"⚠️ Tạo giọng đọc mặc định cho Reply #{r_idx+1}...")
                    await gen_voice(f"Phản hồi thứ {r_idx+1}", v_r, r_voice, voice_rate)
                    if not v_r.exists() or v_r.stat().st_size < 500:
                        AudioSegment.silent(duration=2500).export(str(v_r), format="mp3")
                        
                r["voice_path"] = v_r
            
        return v_topic
        
    v_topic_path = asyncio.run(make_all_voices())
    
    log(50, "🎵 Đang phối khí âm thanh: Pop SFX + Chuông Ding Reply + Nhạc Lofi Ducking...")
    
    # 3. Audio Assembly bằng Pydub
    aud_topic = AudioSegment.from_file(v_topic_path)
    sfx = AudioSegment.from_file(sfx_path) if sfx_path and sfx_path.exists() else None
    reply_sfx = AudioSegment.from_file(reply_sfx_path) if reply_sfx_path and reply_sfx_path.exists() else sfx
    bgm = AudioSegment.from_file(bgm_path) if bgm_path and bgm_path.exists() else None
    
    pause_topic = 350
    current_ms = len(aud_topic) + pause_topic
    full_voice = aud_topic + AudioSegment.silent(duration=pause_topic)
    
    sfx_events = [] # [(ms, sfx_audio)]
    visual_elements = [] # [{"path": Path, "x": int, "y": int, "start_s": float, "end_s": float}]
    timeline_events = [{
        "segment_id": "topic",
        "text": topic_text,
        "start_s": 0.0,
        "end_s": len(aud_topic) / 1000.0,
        "card_bottom_y": topic_y + topic_h
    }]

    # XỬ LÝ VIDEO MINH HỌA SAU TOPIC (Hiển thị ~3s ngay sau khi đọc xong Topic, rồi mới đến Comment)
    if topic_video_path and Path(topic_video_path).exists():
        actual_vid_dur = get_video_duration(Path(topic_video_path))
        if actual_vid_dur > 0:
            if topic_video_duration_s <= 0:
                eff_dur = min(15.0, max(1.5, actual_vid_dur))
            else:
                eff_dur = min(float(topic_video_duration_s), max(1.0, actual_vid_dur))

            # Đo kích thước video gốc
            orig_w, orig_h = 840, 480
            try:
                probe_cmd = [
                    "ffprobe", "-v", "error", "-select_streams", "v:0",
                    "-show_entries", "stream=width,height", "-of", "csv=s=x:p=0", str(topic_video_path)
                ]
                p_res = subprocess.run(probe_cmd, capture_output=True, text=True)
                dim_parts = p_res.stdout.strip().split("x")
                if len(dim_parts) >= 2:
                    orig_w, orig_h = int(dim_parts[0]), int(dim_parts[1])
            except Exception:
                pass

            # Căn chỉnh kích thước hiển thị vừa vặn khung hình (Rộng tối đa 860, Cao tối đa 620)
            ratio = min(860 / max(1, orig_w), 620 / max(1, orig_h))
            vid_disp_w = int(orig_w * ratio)
            vid_disp_h = int(orig_h * ratio)
            vid_disp_w -= (vid_disp_w % 2)
            vid_disp_h -= (vid_disp_h % 2)
            vid_disp_x = (1080 - vid_disp_w) // 2
            vid_disp_y = avail_top + max(0, (avail_h - vid_disp_h) // 2)

            # Cắt và định dạng đoạn video 3s
            topic_vid_formatted = work_dir / "formatted_topic_video.mp4"
            cmd_fmt = [
                "ffmpeg", "-y", "-ss", "0", "-i", str(topic_video_path),
                "-t", f"{eff_dur:.2f}",
                "-vf", f"scale={vid_disp_w}:{vid_disp_h}:force_original_aspect_ratio=decrease,setsar=1,fps=30",
                "-c:v", "libx264", "-preset", "fast", "-crf", "20", "-an", str(topic_vid_formatted)
            ]
            subprocess.run(cmd_fmt, capture_output=True)

            # Trích xuất âm thanh gốc của video minh họa nếu có
            topic_vid_audio_path = work_dir / "topic_vid_audio.wav"
            cmd_aud = [
                "ffmpeg", "-y", "-ss", "0", "-i", str(topic_video_path),
                "-t", f"{eff_dur:.2f}", "-vn", "-ac", "2", "-ar", "44100", str(topic_vid_audio_path)
            ]
            subprocess.run(cmd_aud, capture_output=True)

            if topic_vid_audio_path.exists() and topic_vid_audio_path.stat().st_size > 1000:
                try:
                    t_aud = AudioSegment.from_file(topic_vid_audio_path) - 4
                except Exception:
                    t_aud = AudioSegment.silent(duration=int(eff_dur * 1000))
            else:
                t_aud = AudioSegment.silent(duration=int(eff_dur * 1000))

            t_vid_start_s = round((len(aud_topic) + 200) / 1000.0, 2)
            t_vid_end_s = round(t_vid_start_s + eff_dur, 2)

            visual_elements.append({
                "path": topic_vid_formatted,
                "is_video": True,
                "x": vid_disp_x,
                "y": vid_disp_y,
                "width": vid_disp_w,
                "height": vid_disp_h,
                "start_s": t_vid_start_s,
                "end_s": t_vid_end_s
            })

            # Tự động đẩy lùi thời gian bắt đầu của các comment phía sau
            full_voice = aud_topic + AudioSegment.silent(duration=200) + t_aud + AudioSegment.silent(duration=350)
            current_ms = len(full_voice)
            print(f"🎬 [Topic Video] Đã chèn video minh họa ({eff_dur:.1f}s, từ {t_vid_start_s}s -> {t_vid_end_s}s). Các bình luận sẽ bắt đầu từ {current_ms/1000.0:.1f}s.")
    
    for c_idx, c in enumerate(tree_comments):
        c_start_ms = current_ms
        if sfx:
            sfx_events.append((c_start_ms, sfx))
            
        aud_c = AudioSegment.from_file(c["voice_path"])
        full_voice += aud_c
        current_ms += len(aud_c)
        c_end_ms = current_ms
        
        c_seg_id = f"c_{c_idx}"
        timeline_events.append({
            "segment_id": c_seg_id,
            "text": c.get("comment_text", ""),
            "start_s": c_start_ms / 1000.0,
            "end_s": c_end_ms / 1000.0,
            "card_bottom_y": c["y"] + c["card_size"][1]
        })
        
        replies = c.get("replies", [])
        if not replies:
            # Comment đơn: Hỗ trợ tính năng Suspense Hook (Hé lộ 1/5 ảnh khi đọc -> đọc xong mới bung full ảnh)
            has_peek = bool(c.get("peek_card_path"))
            if has_peek:
                # GIAI ĐOẠN 1: Khi giọng đọc đang phát -> Chỉ hé lộ 1/5 ảnh để kích thích tò mò
                visual_elements.append({
                    "path": c["peek_card_path"],
                    "x": c["peek_x"],
                    "y": c["peek_y"],
                    "start_s": c_start_ms / 1000.0,
                    "end_s": c_end_ms / 1000.0
                })
                # GIAI ĐOẠN 2: Khi giọng đọc vừa dứt -> Pop SFX & Bung mở 100% toàn bộ bức ảnh
                if sfx:
                    sfx_events.append((c_end_ms, sfx))
                dwell_ms = 1800 # 1.8 giây tĩnh để người xem xem trọn vẹn punchline
                full_voice += AudioSegment.silent(duration=dwell_ms)
                current_ms += dwell_ms
                visual_elements.append({
                    "path": c["card_path"],
                    "x": c["x"],
                    "y": c["y"],
                    "start_s": c_end_ms / 1000.0,
                    "end_s": current_ms / 1000.0
                })
            else:
                visual_elements.append({
                    "path": c["card_path"],
                    "x": c["x"],
                    "y": c["y"],
                    "start_s": c_start_ms / 1000.0,
                    "end_s": c_end_ms / 1000.0
                })
            full_voice += AudioSegment.silent(duration=400)
            current_ms += 400
        else:
            # Comment có các nhánh Reply con:
            # Comment cha neo tại c["y"], các reply xuất hiện lần lượt tại r["y"]
            has_parent_peek = bool(c.get("peek_card_path"))
            if has_parent_peek:
                visual_elements.append({
                    "path": c["peek_card_path"],
                    "x": c["peek_x"],
                    "y": c["peek_y"],
                    "start_s": c_start_ms / 1000.0,
                    "end_s": c_end_ms / 1000.0
                })
                if sfx:
                    sfx_events.append((c_end_ms, sfx))
                dwell_parent_ms = 1500
                full_voice += AudioSegment.silent(duration=dwell_parent_ms)
                current_ms += dwell_parent_ms
                parent_full_start_ms = c_end_ms
            else:
                parent_full_start_ms = c_start_ms
                
            for r_idx, r in enumerate(replies):
                full_voice += AudioSegment.silent(duration=250)
                current_ms += 250
                r_start_ms = current_ms
                
                if reply_sfx:
                    sfx_events.append((r_start_ms, reply_sfx))
                    
                aud_r = AudioSegment.from_file(r["voice_path"])
                full_voice += aud_r
                current_ms += len(aud_r)
                r_end_ms = current_ms
                
                r_seg_id = f"r_{c_idx}_{r_idx}"
                timeline_events.append({
                    "segment_id": r_seg_id,
                    "text": r.get("reply_text", ""),
                    "start_s": r_start_ms / 1000.0,
                    "end_s": r_end_ms / 1000.0,
                    "card_bottom_y": r["y"] + r["card_size"][1]
                })
                
                has_r_peek = bool(r.get("peek_card_path"))
                if has_r_peek and r.get("card_path"):
                    visual_elements.append({
                        "path": r["peek_card_path"],
                        "x": r["peek_x"],
                        "y": r["peek_y"],
                        "start_s": r_start_ms / 1000.0,
                        "end_s": r_end_ms / 1000.0
                    })
                    if reply_sfx:
                        sfx_events.append((r_end_ms, reply_sfx))
                    r_dwell_ms = 1800
                    full_voice += AudioSegment.silent(duration=r_dwell_ms)
                    current_ms += r_dwell_ms
                    visual_elements.append({
                        "path": r["card_path"],
                        "x": r["x"],
                        "y": r["y"],
                        "start_s": r_end_ms / 1000.0,
                        "end_s": current_ms / 1000.0
                    })
                elif r.get("card_path"):
                    visual_elements.append({
                        "path": r["card_path"],
                        "x": r["x"],
                        "y": r["y"],
                        "start_s": r_start_ms / 1000.0,
                        "end_s": r_end_ms / 1000.0
                    })
                    
            thread_end_ms = current_ms
            # Thẻ comment cha hiển thị xuyên suốt từ lúc bung full đến khi reply cuối cùng kết thúc
            visual_elements.append({
                "path": c["card_path"],
                "x": c["x"],
                "y": c["y"],
                "start_s": parent_full_start_ms / 1000.0,
                "end_s": thread_end_ms / 1000.0
            })
            full_voice += AudioSegment.silent(duration=450)
            current_ms += 450
            
    total_duration_ms = current_ms + 800
    full_voice += AudioSegment.silent(duration=800)
    total_duration_s = total_duration_ms / 1000.0
    
    # 3.5. AI MEME DIRECTOR & CUSTOM MEME MAPPING (HỖ TRỢ CAPCUT STORYBOARD EDITOR)
    assigned_memes_record = {} # segment_id -> meme_info_dict
    if enable_memes:
        try:
            from meme_director import AIMemeDirector
            director = AIMemeDirector()
            memes_base_dir = (Path(__file__).resolve().parent / "assets" / "memes")
            catalog_by_id = {m["id"]: m for m in director.memes_catalog}
            
            if custom_memes_map is not None:
                print(f"🎬 [CapCut Editor] Áp dụng {len(custom_memes_map)} meme tùy chỉnh từ người dùng...")
                for ev in timeline_events:
                    seg_id = ev.get("segment_id")
                    chosen_m_id = custom_memes_map.get(seg_id)
                    
                    if not chosen_m_id or chosen_m_id == "none":
                        # Người dùng chọn tắt meme cho phân cảnh này
                        continue
                        
                    m_info = catalog_by_id.get(chosen_m_id)
                    if m_info:
                        m_img_path = memes_base_dir / m_info["image"]
                        if m_img_path.exists():
                            m_w = m_info.get("width", 800)
                            m_max_h = m_info.get("max_height", 550)
                            m_dur = m_info.get("duration_s", 1.8)
                            
                            m_x = (1080 - m_w) // 2
                            card_bottom = ev.get("card_bottom_y", 900)
                            safe_min_y = card_bottom + 25
                            m_y = max(safe_min_y, min(1600 - m_max_h, safe_min_y + 15))
                            
                            # MEME CHỈ BIẾN MẤT KHI HẾT CÂU THOẠI ĐÓ (Tồn tại xuyên suốt lời thoại)
                            speak_dur = max(0.5, ev["end_s"] - ev["start_s"])
                            m_start = ev["start_s"] + (0.2 if speak_dur > 1.0 else 0.0)
                            m_end = max(m_start + 0.8, ev["end_s"])
                                
                            visual_elements.append({
                                "path": m_img_path,
                                "x": m_x,
                                "y": m_y,
                                "width": m_w,
                                "height": m_max_h,
                                "start_s": m_start,
                                "end_s": m_end
                            })
                            assigned_memes_record[seg_id] = {
                                "id": m_info["id"],
                                "name": m_info["name"],
                                "image_url": f"/assets/memes/{m_info['image']}",
                                "category": m_info.get("category", "")
                            }
                            if m_info.get("sfx"):
                                sfx_full = memes_base_dir / m_info["sfx"]
                                if sfx_full.exists():
                                    try:
                                        sfx_clip = AudioSegment.from_file(str(sfx_full)) - 3
                                        sfx_events.append((int(m_start * 1000), sfx_clip))
                                    except Exception:
                                        pass
            else:
                # Tự động AI Meme Director phân tích kịch bản
                planned_memes = director.direct_memes_for_video(timeline_events, total_duration_s)
                for m in planned_memes:
                    ev_idx = m.get("event_idx", 0)
                    seg_id = timeline_events[ev_idx].get("segment_id") if ev_idx < len(timeline_events) else None
                    visual_elements.append({
                        "path": m["image_path"],
                        "x": m["x"],
                        "y": m["y"],
                        "width": m.get("width", 800),
                        "height": m.get("height", 550),
                        "start_s": m["start_s"],
                        "end_s": m["end_s"]
                    })
                    if seg_id and m.get("meme_info"):
                        minfo = m["meme_info"]
                        assigned_memes_record[seg_id] = {
                            "id": minfo["id"],
                            "name": minfo["name"],
                            "image_url": f"/assets/memes/{minfo['image']}",
                            "category": minfo.get("category", "")
                        }
                    if m.get("sfx_path") and Path(m["sfx_path"]).exists():
                        try:
                            sfx_clip = AudioSegment.from_file(str(m["sfx_path"])) - 3
                            sfx_events.append((int(m["start_s"] * 1000), sfx_clip))
                        except Exception as s_err:
                            print(f"Lỗi nạp SFX meme {m['sfx_path']}: {s_err}")
        except Exception as e:
            print(f"⚠️ Lỗi AI Meme Director: {e}")
            
    # Hòa âm tất cả SFX
    mixed_audio = full_voice
    for pos, sfx_obj in sfx_events:
        mixed_audio = mixed_audio.overlay(sfx_obj, position=pos)
        
    # Hòa âm BGM ducked
    if bgm:
        repeats = int(total_duration_ms / len(bgm)) + 2
        bgm_looped = (bgm * repeats)[:total_duration_ms] + bgm_volume_db
        bgm_looped = bgm_looped.fade_out(1500)
        mixed_audio = mixed_audio.overlay(bgm_looped)
        
    master_audio_path = work_dir / "master_audio.wav"
    mixed_audio.export(str(master_audio_path), format="wav")
    
    log(70, f"🎬 Đang render video 1080x1920 (Thời lượng: {total_duration_s:.1f}s)...")
    
    # 4. FFmpeg Video Compositing
    # Tự động ghép nối các video cùng loại nếu nền ngắn hơn thời lượng kịch bản video
    bg_video_path = prepare_stitched_background(
        bg_video_path=bg_video_path,
        target_duration_s=total_duration_s,
        work_dir=work_dir,
        log_func=log
    )
    
    # Tự động lặp lại nền (Loop) vô tận cho đến hết video, bất kể video nền dài hay ngắn (kể cả chỉ 2-3s hoặc ảnh tĩnh)
    is_img_bg = Path(bg_video_path).suffix.lower() in [".jpg", ".jpeg", ".png", ".webp"]
    if is_img_bg:
        bg_input_args = ["-loop", "1", "-i", str(bg_video_path)]
    else:
        bg_input_args = ["-stream_loop", "-1", "-i", str(bg_video_path)]
        
    inputs = [
        *bg_input_args,
        "-loop", "1", "-i", str(topic_card_path)
    ]
    for elem in visual_elements:
        if elem.get("is_video"):
            inputs.extend(["-i", str(elem["path"])])
        else:
            inputs.extend(["-loop", "1", "-i", str(elem["path"])])
    inputs.extend(["-i", str(master_audio_path)])
    
    filter_parts = []
    # Tự động lặp lại và co giãn chuẩn dọc 1080x1920 (TikTok 9:16) cho bất kỳ video nền nào (ngang 16:9, vuông 1:1, video ngắn 2-3s hay ảnh)
    filter_parts.append(
        f"[0:v]scale=1140:2028:force_original_aspect_ratio=increase,crop=1080:1920,trim=duration={total_duration_s:.2f},setpts=PTS-STARTPTS[bg]"
    )
    filter_parts.append(f"[bg][1:v]overlay=x={topic_x}:y={topic_y}:enable='between(t,0,{total_duration_s:.2f})'[v1]")
    
    curr_v = "v1"
    for idx, elem in enumerate(visual_elements):
        input_card_idx = 2 + idx
        next_v = f"v{2 + idx}" if idx < len(visual_elements) - 1 else "vout"
        
        if elem.get("is_video"):
            scale_tag = f"v_elem_{idx}"
            filter_parts.append(f"[{input_card_idx}:v]setpts=PTS-STARTPTS+{elem['start_s']:.2f}/TB[{scale_tag}]")
            src_overlay = f"[{scale_tag}]"
            overlay_extra = ":eof_action=pass"
        elif elem.get("width") and elem.get("height"):
            scale_tag = f"s_elem_{idx}"
            filter_parts.append(f"[{input_card_idx}:v]scale={elem['width']}:{elem['height']}:flags=bilinear[{scale_tag}]")
            src_overlay = f"[{scale_tag}]"
            overlay_extra = ""
        elif elem.get("width"):
            scale_tag = f"s_elem_{idx}"
            filter_parts.append(f"[{input_card_idx}:v]scale={elem['width']}:-1:flags=bilinear[{scale_tag}]")
            src_overlay = f"[{scale_tag}]"
            overlay_extra = ""
        else:
            src_overlay = f"[{input_card_idx}:v]"
            overlay_extra = ""
            
        filter_parts.append(
            f"[{curr_v}]{src_overlay}overlay=x={elem['x']}:y={elem['y']}:enable='between(t,{elem['start_s']:.2f},{elem['end_s']:.2f})'{overlay_extra}[{next_v}]"
        )
        curr_v = next_v
        
    audio_idx = 2 + len(visual_elements)
    out_video_path = work_dir / f"threads_{job_id}.mp4"
    
    cmd = [
        "ffmpeg", "-y",
        *inputs,
        "-filter_complex", ";".join(filter_parts),
        "-map", f"[{curr_v}]",
        "-map", f"{audio_idx}:a",
        "-t", f"{total_duration_s:.2f}",
        "-c:v", "libx264",
        "-preset", "veryfast",
        "-threads", "0",
        "-pix_fmt", "yuv420p",
        "-c:a", "aac",
        "-b:a", "192k",
        str(out_video_path)
    ]
    
    if cancel_check and cancel_check():
        raise InterruptedError("Tiến trình đã bị người dùng hủy bỏ")
        
    ffmpeg_log_path = work_dir / "ffmpeg_render.log"
    with open(ffmpeg_log_path, "w", encoding="utf-8", errors="replace") as f_err:
        proc = subprocess.Popen(
            cmd,
            stdout=subprocess.DEVNULL,
            stderr=f_err
        )
        if proc_tracker:
            proc_tracker(proc)
            
        try:
            import time
            import re
            last_pct = 70
            while True:
                ret = proc.poll()
                if ret is not None:
                    if ret != 0:
                        if cancel_check and cancel_check():
                            raise InterruptedError("Tiến trình đã bị người dùng hủy bỏ")
                        try:
                            err_content = ffmpeg_log_path.read_text(encoding="utf-8", errors="replace")[-2000:]
                        except Exception:
                            err_content = "Không đọc được file log"
                        raise RuntimeError(f"FFmpeg render lỗi (exit code {ret}): {err_content}")
                    break
                if cancel_check and cancel_check():
                    try:
                        proc.kill()
                    except Exception:
                        pass
                    raise InterruptedError("Tiến trình đã bị người dùng hủy bỏ")
                
                # Cập nhật tiến độ render thời gian thực theo frame time của FFmpeg
                try:
                    if ffmpeg_log_path.exists():
                        f_size = ffmpeg_log_path.stat().st_size
                        if f_size > 0:
                            with open(ffmpeg_log_path, "r", encoding="utf-8", errors="replace") as f_r:
                                f_r.seek(max(0, f_size - 1024))
                                tail = f_r.read()
                                matches = re.findall(r"time=(\d{2}):(\d{2}):(\d{2}\.\d{2})", tail)
                                if matches:
                                    h, m, s = matches[-1]
                                    curr_dur = int(h) * 3600 + int(m) * 60 + float(s)
                                    if total_duration_s > 0:
                                        render_pct = min(98, 70 + int((curr_dur / total_duration_s) * 28))
                                        if render_pct > last_pct:
                                            last_pct = render_pct
                                            log(last_pct, f"🎬 Đang nén & xuất video {last_pct}% ({curr_dur:.1f}s / {total_duration_s:.1f}s)...")
                except Exception:
                    pass
                
                time.sleep(0.4)
        finally:
            if proc_tracker:
                proc_tracker(None)
        
    OUTPUT_FINAL_DIR.mkdir(parents=True, exist_ok=True)
    final_dest = OUTPUT_FINAL_DIR / f"threads_{job_id}.mp4"
    shutil.copy(out_video_path, final_dest)
    
    # 5. Xây dựng Storyboard phân cảnh chuẩn CapCut Timeline
    storyboard = {
        "job_id": job_id,
        "total_duration_s": round(total_duration_s, 2),
        "voice_name": voice_name,
        "voice_rate": voice_rate,
        "segments": [
            {
                "segment_id": "topic",
                "type": "topic",
                "title": "Chủ đề chính (Topic)",
                "text": topic_text,
                "card_thumb": f"/api/card-asset/{job_id}/beautified_topic.png",
                "voice": voice_name,
                "start_s": 0.0,
                "end_s": round(len(aud_topic) / 1000.0, 2),
                "meme": assigned_memes_record.get("topic")
            }
        ]
    }
    for c_idx, c in enumerate(tree_comments):
        c_seg_id = f"c_{c_idx}"
        c_ev = next((ev for ev in timeline_events if ev.get("segment_id") == c_seg_id), None)
        storyboard["segments"].append({
            "segment_id": c_seg_id,
            "type": "comment",
            "index": c_idx + 1,
            "title": f"Bình luận #{c_idx+1}",
            "text": c.get("comment_text", ""),
            "card_thumb": f"/api/card-asset/{job_id}/beautified_c_{c_idx+1:02d}.png",
            "voice": voice_name,
            "start_s": round(c_ev["start_s"], 2) if c_ev else 0.0,
            "end_s": round(c_ev["end_s"], 2) if c_ev else 0.0,
            "meme": assigned_memes_record.get(c_seg_id)
        })
        for r_idx, r in enumerate(c.get("replies", [])):
            r_seg_id = f"r_{c_idx}_{r_idx}"
            r_ev = next((ev for ev in timeline_events if ev.get("segment_id") == r_seg_id), None)
            alt_r_voice = opposite_voice if (r_idx % 2 == 0) else voice_name
            storyboard["segments"].append({
                "segment_id": r_seg_id,
                "type": "reply",
                "parent_index": c_idx + 1,
                "reply_index": r_idx + 1,
                "title": f"Phản hồi #{c_idx+1}.{r_idx+1}",
                "text": r.get("reply_text", ""),
                "card_thumb": f"/api/card-asset/{job_id}/beautified_r_{c_idx+1:02d}_{r_idx+1:02d}.png",
                "voice": r.get("voice") or alt_r_voice,
                "start_s": round(r_ev["start_s"], 2) if r_ev else 0.0,
                "end_s": round(r_ev["end_s"], 2) if r_ev else 0.0,
                "meme": assigned_memes_record.get(r_seg_id)
            })

    # Lưu storyboard.json vào thư mục công việc
    try:
        sb_path = work_dir / "storyboard.json"
        with open(sb_path, "w", encoding="utf-8") as f:
            json.dump(storyboard, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print(f"⚠️ Lỗi lưu storyboard.json: {e}")

    log(100, f"✨ Hoàn tất! Video đã được lưu tại: {final_dest}")
    return out_video_path, storyboard

def compose_project_video(
    job_id: str,
    work_dir: Path,
    topic_img: Path,
    topic_text: str,
    comments: List[Dict[str, Any]], 
    voice_name: str = "vi-VN-HoaiMyNeural",
    voice_rate: str = "+50%",
    bg_video_path: Path = None,
    bgm_path: Path = None,
    sfx_path: Path = None,
    reply_sfx_path: Path = None,
    bgm_volume_db: int = -22,
    mask_user: bool = True,
    enable_memes: bool = True,
    topic_video_path: Optional[Path] = None,
    topic_video_duration_s: float = 3.0,
    progress_callback: Callable[[int, str], None] = None
) -> Path:
    """Wrapper tương thích ngược tự động chuyển comments phẳng sang Tree Comments."""
    tree_comments = []
    for c in comments:
        replies = []
        if c.get("replies"):
            replies = c["replies"]
        elif c.get("reply_text"):
            replies.append({
                "reply_img": c.get("reply_image"),
                "reply_text": c.get("reply_text"),
                "voice": c.get("reply_voice")
            })
        tree_comments.append({
            "comment_img": c.get("comment_img") or c.get("image"),
            "comment_text": c.get("comment_text") or c.get("text", ""),
            "replies": replies
        })
        
    res = compose_tree_video(
        job_id=job_id,
        work_dir=work_dir,
        topic_img=topic_img,
        topic_text=topic_text,
        tree_comments=tree_comments,
        voice_name=voice_name,
        voice_rate=voice_rate,
        bg_video_path=bg_video_path,
        bgm_path=bgm_path,
        sfx_path=sfx_path,
        reply_sfx_path=reply_sfx_path,
        bgm_volume_db=bgm_volume_db,
        mask_user=mask_user,
        enable_memes=enable_memes,
        topic_video_path=topic_video_path,
        topic_video_duration_s=topic_video_duration_s,
        progress_callback=progress_callback
    )
    return res[0] if isinstance(res, tuple) else res
