"""
Công cụ dòng lệnh Tải Nền Tự Động Theo Chủ Đề (Background Downloader CLI)
Sử dụng:
  python fetch_bg.py --theme nature      (Tải cảnh thiên nhiên)
  python fetch_bg.py --theme baking      (Tải cảnh làm bánh)
  python fetch_bg.py --theme gameplay    (Tải clip Minecraft / Subway)
  python fetch_bg.py --theme cooking     (Tải cảnh nấu ăn)
  python fetch_bg.py --keyword "xe đua"  (Tự tìm theo từ khóa)
  python fetch_bg.py --url "<link>"      (Tải từ link Shorts / TikTok)
"""

import sys
import argparse
from pathlib import Path

STUDIO_DIR = Path("E:/VIDEO AI/studio-web")
if str(STUDIO_DIR) not in sys.path:
    sys.path.append(str(STUDIO_DIR))

from bg_library import download_background_by_theme, load_library

def main():
    parser = argparse.ArgumentParser(description="Tải video nền TikTok 9:16 theo chủ đề và lưu vào kho")
    parser.add_argument("--theme", choices=["nature", "baking", "cooking", "gameplay", "satisfying", "custom"], default="nature", help="Chủ đề nền")
    parser.add_argument("--keyword", type=str, default=None, help="Từ khóa tìm kiếm tùy thích")
    parser.add_argument("--url", type=str, default=None, help="Link trực tiếp (YouTube Shorts, TikTok)")
    parser.add_argument("--duration", type=int, default=30, help="Thời lượng cắt tối đa (giây)")

    args = parser.parse_args()

    print("=" * 60)
    print(f"📥 Đang bắt đầu tải video nền theo yêu cầu: [{args.theme}]")
    if args.keyword:
        print(f"🔍 Từ khóa: {args.keyword}")
    if args.url:
        print(f"🔗 Link: {args.url}")
    print("=" * 60)

    try:
        res = download_background_by_theme(
            theme=args.theme,
            keyword=args.keyword,
            direct_url=args.url,
            max_duration_s=args.duration
        )
        print("\n🎉 THÀNH CÔNG!")
        print(f"🎬 Tên hiển thị: {res['name']}")
        print(f"💾 Tên file: {res['id']}")
        print(f"📁 Đã lưu vĩnh viễn vào kho nền Web Studio & auto_folder.")
    except Exception as e:
        print(f"\n❌ Thất bại: {e}")

if __name__ == "__main__":
    main()
