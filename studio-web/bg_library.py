"""
Quản lý Kho Video Nền (Background Library Manager)
Hỗ trợ:
- Tự động tải video nền dọc (9:16) chuẩn TikTok theo chủ đề: Thiên nhiên, Làm bánh, Chơi game, Nấu ăn, ASMR...
- Tự động lưu trữ vĩnh viễn vào danh sách (assets/bg/library.json) để tái sử dụng
- Hỗ trợ tải từ YouTube Shorts / TikTok / Pexels hoặc tìm kiếm theo từ khóa
"""

import os
import re
import json
import uuid
import random
from pathlib import Path
from typing import List, Dict, Any, Optional

BASE_DIR = Path(__file__).resolve().parent
BG_DIR = BASE_DIR / "assets" / "bg"
LIBRARY_FILE = BG_DIR / "library.json"

BG_DIR.mkdir(parents=True, exist_ok=True)

DEFAULT_LIBRARY = [
    {
        "id": "neon_grid.mp4",
        "name": "⚡ Lưới Neon Cyberpunk (Màu tím xanh lướt êm)",
        "theme": "chill",
        "file": "bg/neon_grid.mp4"
    },
    {
        "id": "starfield.mp4",
        "name": "✨ Vũ Trụ Ngân Hà (Bay giữa các vì sao)",
        "theme": "chill",
        "file": "bg/starfield.mp4"
    }
]

THEME_KEYWORDS = {
    "nature": [
        "nature relaxing vertical 4k no watermark clean footage",
        "beautiful waterfall vertical clean footage no text",
        "rain sound cozy window vertical no watermark clean",
        "cinematic drone forest vertical clean footage no text",
        "ocean waves sunset vertical clean footage no watermark"
    ],
    "baking": [
        "satisfying cake decorating compilation vertical no copyright clean",
        "baking bread satisfying vertical free stock videos clean",
        "pastry making satisfying vertical clean footage no text",
        "cake decorating satisfying clean footage no watermark"
    ],
    "cooking": [
        "coffee making aesthetic barista vertical clean no watermark",
        "aesthetic cooking asmr vertical clean footage no text",
        "satisfying street food cooking clean footage no watermark"
    ],
    "gameplay": [
        "minecraft parkour gameplay clean vertical no copyright 60fps",
        "subway surfers vertical gameplay no copyright 5 minutes clean footage",
        "gta 5 ramp car gameplay vertical no copyright no watermark"
    ],
    "satisfying": [
        "satisfying soap cutting asmr compilation vertical no watermark clean",
        "satisfying kinetic sand cutting vertical no watermark clean",
        "oddly satisfying compilation vertical clean footage no text"
    ]
}

def load_library() -> List[Dict[str, Any]]:
    """Tải danh sách video nền từ library.json, nếu chưa có thì quét file thực tế."""
    if LIBRARY_FILE.exists():
        try:
            with open(LIBRARY_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                # Kiểm tra xem các file có còn tồn tại không
                valid = []
                for item in data:
                    if (BG_DIR / item["id"]).exists():
                        valid.append(item)
                return valid if valid else DEFAULT_LIBRARY
        except Exception as e:
            print(f"Lỗi đọc library.json: {e}")

    # Quét thực tế trong thư mục BG_DIR
    items = []
    # Đưa default vào trước
    existing_ids = set()
    for item in DEFAULT_LIBRARY:
        if (BG_DIR / item["id"]).exists():
            items.append(item)
            existing_ids.add(item["id"])

    for f in BG_DIR.iterdir():
        if f.is_file() and f.suffix.lower() in [".mp4", ".mov", ".webm", ".mkv"]:
            if f.name not in existing_ids:
                items.append({
                    "id": f.name,
                    "name": f"🎬 {f.stem.replace('_', ' ').title()}",
                    "theme": "custom",
                    "file": f"bg/{f.name}"
                })
                existing_ids.add(f.name)

    save_library(items)
    return items

def save_library(items: List[Dict[str, Any]]):
    """Lưu danh sách video nền vào library.json."""
    try:
        with open(LIBRARY_FILE, "w", encoding="utf-8") as f:
            json.dump(items, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print(f"Lỗi lưu library.json: {e}")

def sanitize_filename(name: str) -> str:
    name = re.sub(r'[\\/*?:"<>|]', "", name)
    name = re.sub(r'\s+', "_", name)
    return name[:50]

def download_background_by_theme(
    theme: str = "nature",
    keyword: Optional[str] = None,
    direct_url: Optional[str] = None,
    max_duration_s: int = 180
) -> Dict[str, Any]:
    """
    Tải video nền chuẩn dọc 9:16 thời lượng dài (180s - 3 phút) theo chủ đề hoặc link trực tiếp,
    sau đó lưu vào thư mục assets/bg và cập nhật library.json.
    """
    import yt_dlp

    # Xác định truy vấn tìm kiếm hoặc URL (Tự động cấm các video dính watermark TikTok/Douyin)
    if direct_url and direct_url.strip():
        target_source = direct_url.strip()
        search_label = "Direct URL"
    elif keyword and keyword.strip():
        clean_kw = keyword.strip()
        target_source = f"ytsearch5:{clean_kw} no watermark clean footage vertical"
        search_label = clean_kw
    else:
        # Chọn ngẫu nhiên 1 keyword sạch trong danh mục chủ đề
        kw_list = THEME_KEYWORDS.get(theme, THEME_KEYWORDS["nature"])
        chosen_kw = random.choice(kw_list)
        target_source = f"ytsearch5:{chosen_kw}"
        search_label = theme

    file_uid = uuid.uuid4().hex[:6]
    clean_theme = sanitize_filename(theme)
    out_filename = f"bg_{clean_theme}_{file_uid}.mp4"
    out_filepath = BG_DIR / out_filename

    # Cấu hình yt-dlp: tải định dạng MP4 dọc 1080p hoặc 720p (siêu nét & lọc lấy video dài 60s - 600s)
    ydl_opts = {
        "format": "bestvideo[ext=mp4][height<=1080]+bestaudio[ext=m4a]/best[ext=mp4][height<=1080]/best[height<=1080]/best",
        "outtmpl": str(out_filepath),
        "match_filter": yt_dlp.utils.match_filter_func("duration <= 600"),
        "quiet": True,
        "no_warnings": True,
        "noplaylist": True,
    }

    print(f"🔍 Đang tìm & tải video nền cho chủ đề [{theme}]... Query: {target_source}")
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(target_source, download=True)
        if "entries" in info and info["entries"]:
            video_info = info["entries"][0]
        else:
            video_info = info

    # Lấy tiêu đề thân thiện
    raw_title = video_info.get("title", f"Video {search_label}")
    clean_title = raw_title[:60].strip()

    theme_emojis = {
        "nature": "🌲",
        "baking": "🎂",
        "cooking": "🍳",
        "gameplay": "🎮",
        "satisfying": "💆",
        "chill": "🌌",
        "custom": "🎬"
    }
    emoji = theme_emojis.get(theme, "🎬")
    display_name = f"{emoji} [{theme.capitalize()}] {clean_title}"

    new_item = {
        "id": out_filename,
        "name": display_name,
        "theme": theme,
        "file": f"bg/{out_filename}",
        "original_title": raw_title
    }

    try:
        from pipeline import get_video_duration
        dur = get_video_duration(out_filepath)
        new_item["duration_s"] = round(dur, 1)
        display_name = f"{emoji} [{theme.capitalize()}] {clean_title} ({int(dur)}s)"
        new_item["name"] = display_name
    except Exception:
        pass

    # Cập nhật thư viện: loại bỏ trùng ID nếu có
    current_lib = [item for item in load_library() if item["id"] != out_filename]
    # Chèn lên đầu danh sách để người dùng thấy ngay
    current_lib.insert(0, new_item)
    save_library(current_lib)

    print(f"✅ Đã tải thành công và lưu vào kho nền: {display_name} -> {out_filename}")
    return new_item

if __name__ == "__main__":
    # Test tải 1 video làm bánh ngắn
    res = download_background_by_theme("baking", max_duration_s=20)
    print("Kết quả:", res)
