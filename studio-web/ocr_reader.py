"""
OCR Reader & Automatic Threads Text Extractor with Smart Auto-Split & Suspense Hook
Tự động nhận diện, trích xuất văn bản & TỰ ĐỘNG CẮT ẢNH THREADS:
- Lọc bỏ 100% username, timestamp (giờ, phút, ngày), số like/share/views, nút rác hệ thống.
- Chỉ đọc duy nhất NỘI DUNG VĂN BẢN (caption bài đăng / cmt / reply), KHÔNG đọc chữ trên ảnh đính kèm (biển số, meme...).
- Tự động phát hiện ảnh đính kèm (Text + Hình): Tạo cả Thẻ hé lộ 1/5 (Peek Card) và Thẻ đầy đủ (Full Card).
  Khi voice đọc: Chỉ hé lộ 1/5 phần ảnh để kích thích tò mò giữ chân người xem.
  Khi voice đọc xong: Bung mở trọn vẹn 100% bức ảnh kèm âm thanh Pop để bùng nổ cảm xúc.
- Chuẩn hóa ngữ cảnh và từ viết tắt tiếng Việt chính xác 100%.
"""

import re
from pathlib import Path
from typing import Dict, Any, List, Tuple, Optional
from PIL import Image, ImageDraw
import numpy as np

from text_processor import normalize_threads_text

_reader = None

def get_ocr_reader():
    global _reader
    if _reader is None:
        import easyocr
        _reader = easyocr.Reader(['vi', 'en'], gpu=False)
    return _reader

def is_system_or_meta_text(text: str) -> bool:
    """Kiểm tra xem dòng chữ có phải là giao diện hệ thống, username, timestamp hoặc số like không."""
    t = text.strip().lower()
    
    # Giao diện Threads & nút bấm dưới cùng
    if any(k in t for k in [
        "quay lại", "thread", "threads", "xem thêm", "dịch", "xem bản dịch",
        "câu trả lời", "câu trả", "hiển thị", "tác giả", "author"
    ]):
        return True
    if re.search(r"\b\d+[kKmM]?\s*(lượt xem|views)\b", t):
        return True
        
    # Ký hiệu đếm like/share/repost đứng một mình: e.g. "13,1K", "414", "Q 3", "C 10", "1,2K", "G 32", "2, 5K"
    if re.match(r"^[\d.,]+[kKmM]?$", t):
        return True
    if re.match(r"^[qQcCbBgG@]\s*[\d.,]+[kKmM]?$", t):
        return True
    if re.match(r"^\d{1,2}:\d{2}$", t): # Thời gian đồng hồ: 22:39, 20:55
        return True
        
    # Timestamp Threads đứng một mình: e.g. "6 giờ", "2 giờ", "15/5/26", "20 thg 1"
    if re.match(r"^\d{1,2}/\d{1,2}(/\d{2,4})?$", t):
        return True
    if re.match(r"^[·•]?\s*\d+\s*(giờ|phút|ngày|giây|thg|tháng|tuần|h|d)$", t):
        return True
    if re.match(r"^hôm\s*(qua|nay)$", t):
        return True
        
    # Phân trang Threads như 1/2, 2/2, 1/3
    if re.match(r"^\d+/\d+$", t):
        return True
        
    return False

def detect_photo_bounds(im: Image.Image, top_limit: int = 90, bot_limit: Optional[int] = None) -> Tuple[bool, Optional[int], Optional[int], Optional[int]]:
    """
    Tự động phát hiện vùng ảnh đính kèm (meme, ảnh chụp, biển số xe) bên dưới văn bản.
    Trả về: (has_photo, photo_start, photo_end, peek_y)
    Trong đó peek_y là vị trí cắt hé lộ 1/5 (20%) phần đầu của ảnh.
    """
    arr = np.array(im.convert("RGB"))
    h, w, _ = arr.shape
    if bot_limit is None:
        bot_limit = h
        
    sample_y = min(20, h - 1)
    bg_color = arr[sample_y, w // 2].astype(float)
    
    line_diffs = []
    for y in range(h):
        if y < top_limit or y > bot_limit:
            line_diffs.append(0.0)
            continue
        row = arr[y, int(w * 0.15):int(w * 0.85)]
        diff = np.abs(row - bg_color).sum(axis=-1)
        line_diffs.append((diff > 30).mean())
        
    line_diffs = np.array(line_diffs)
    is_dense = line_diffs > 0.22
    blocks = []
    cur_start = None
    for y, dense in enumerate(is_dense):
        if dense:
            if cur_start is None:
                cur_start = y
        else:
            if cur_start is not None:
                blocks.append((cur_start, y))
                cur_start = None
    if cur_start is not None:
        blocks.append((cur_start, h))
        
    photo_blocks = [(start, end) for start, end in blocks if (end - start) > 260]
    if photo_blocks:
        p_start, p_end = photo_blocks[0]
        peek_y = int(p_start + (p_end - p_start) * 0.20)
        return True, p_start, p_end, peek_y
        
    return False, None, None, None

def sort_reading_order(raw_items):
    """
    Sắp xếp các khối văn bản OCR theo đúng thứ tự đọc tự nhiên của con người:
    1. Gom các từ/cụm từ trên cùng một dòng ngang (Line Clustering).
    2. Sắp xếp các dòng từ TRÊN XUỐNG DƯỚI.
    3. Trong từng dòng, sắp xếp từ TRÁI SANG PHẢI theo tọa độ X.
    """
    if not raw_items:
        return []
        
    formatted = []
    for item in raw_items:
        bbox, text, prob = item
        x1 = min(pt[0] for pt in bbox)
        x2 = max(pt[0] for pt in bbox)
        y1 = min(pt[1] for pt in bbox)
        y2 = max(pt[1] for pt in bbox)
        cy = (y1 + y2) / 2.0
        h = max(y2 - y1, 1.0)
        formatted.append({
            'bbox': bbox, 'text': text, 'prob': prob,
            'x1': x1, 'x2': x2, 'y1': y1, 'y2': y2, 'cy': cy, 'h': h
        })
        
    formatted.sort(key=lambda item: item['cy'])
    
    lines = []
    for item in formatted:
        placed = False
        for line in lines:
            line_cy = sum(it['cy'] for it in line) / len(line)
            line_h = sum(it['h'] for it in line) / len(line)
            if abs(item['cy'] - line_cy) < max(line_h * 0.55, 12.0):
                line.append(item)
                placed = True
                break
        if not placed:
            lines.append([item])
            
    lines.sort(key=lambda line: sum(it['cy'] for it in line) / len(line))
    
    ordered_items = []
    for line in lines:
        line.sort(key=lambda it: it['x1'])
        for it in line:
            ordered_items.append((it['bbox'], it['text'], it['prob']))
            
    return ordered_items

def extract_threads_content(img_path: str | Path, out_dir: Optional[Path] = None) -> Dict[str, Any]:
    """
    Trích xuất toàn bộ nội dung văn bản thực từ ảnh chụp màn hình Threads.
    TỰ ĐỘNG PHÁT HIỆN & CẮT ĐA TẦNG + TÍNH NĂNG HÉ LỘ 1/5 ẢNH (SUSPENSE REVEAL):
    - Tuyệt đối loại bỏ username, timestamp (6 giờ, 15/5), và chữ rác trong ảnh đính kèm.
    - Tạo ảnh Peek Card (1/5 ảnh) và Full Card (100% ảnh) cho các bài đăng có hình.
    """
    img_path = Path(img_path)
    im = Image.open(img_path).convert("RGB")
    width, height = im.size
    
    reader = get_ocr_reader()
    raw_results = reader.readtext(np.array(im))
    
    # Sắp xếp theo đúng thứ tự dòng đọc tự nhiên (Line Clustering)
    sorted_items = sort_reading_order(raw_results)
    
    # Phân cụm dòng theo trục Y để phát hiện header chính xác (kể cả khi username và timestamp nằm ở 2 box OCR khác nhau)
    formatted = []
    for item in raw_results:
        bbox, text, prob = item
        x1 = min(pt[0] for pt in bbox)
        x2 = max(pt[0] for pt in bbox)
        y1 = min(pt[1] for pt in bbox)
        y2 = max(pt[1] for pt in bbox)
        cy = (y1 + y2) / 2.0
        h = max(y2 - y1, 1.0)
        formatted.append({
            'bbox': bbox, 'text': text, 'prob': prob,
            'x1': x1, 'x2': x2, 'y1': y1, 'y2': y2, 'cy': cy, 'h': h
        })
    formatted.sort(key=lambda it: it['cy'])
    
    lines = []
    for item in formatted:
        placed = False
        for line in lines:
            line_cy = sum(it['cy'] for it in line) / len(line)
            line_h = sum(it['h'] for it in line) / len(line)
            if abs(item['cy'] - line_cy) < max(line_h * 0.6, 15.0):
                line.append(item)
                placed = True
                break
        if not placed:
            lines.append([item])
    lines.sort(key=lambda line: sum(it['cy'] for it in line) / len(line))
    
    header_ts_re = re.compile(r'(\d{1,2}/\d{1,2}|\d+\s*(?:giờ|phút|ngày|thg|tháng|tuần)|\b\d+[hd]\b)', re.IGNORECASE)
    non_header_words = ['xuống', 'rơi', 'chết', 'người', 'tầng', 'độ cao', 'nếu', 'bạn', 'thấy', 'không', 'chung cư', 'đau đớn', 'hối hận', 'khiếp', 'nhiều']
    
    headers = []
    for line in lines:
        line.sort(key=lambda it: it['x1'])
        line_text = ' '.join(it['text'] for it in line).strip()
        min_y = min(it['y1'] for it in line)
        max_y = max(it['y2'] for it in line)
        min_x = min(it['x1'] for it in line)
        
        has_ts = bool(header_ts_re.search(line_text))
        is_not_body = not any(w in line_text.lower() for w in non_header_words)
        is_left_aligned = min_x < width * 0.4
        is_short = len(line_text) < 65
        
        if has_ts and is_not_body and is_left_aligned and is_short:
            if not headers or (min_y - headers[-1]['top_y']) > 40:
                headers.append({
                    'top_y': min_y,
                    'bot_y': max_y,
                    'line_text': line_text,
                    'all_boxes': [it['bbox'] for it in line]
                })
            
    # Phát hiện nút rác ở đáy ("Hiển thị câu trả lời") để cắt tỉa rìa dưới
    bottom_trim = height
    bottom_btn_pattern = re.compile(r'(câu\s*trả\s*[liIìỉĩíị]ời|hiển\s*th[iị]|xem\s*bản\s*dịch)', re.IGNORECASE)
    for bbox, text, prob in sorted_items:
        if bbox[0][1] > height * 0.70 and bottom_btn_pattern.search(text):
            bottom_trim = max(int(bbox[0][1] - 12), int(height * 0.65))
            break
            
    # Ẩn danh bảo mật: Tự động che toàn bộ username và timestamp bằng màu nền chuẩn xác
    im_anon = im.copy()
    draw_anon = ImageDraw.Draw(im_anon)
    bg_sample = im.getpixel((int(width * 0.4), min(15, height - 1)))
    mask_fill = (bg_sample[0], bg_sample[1], bg_sample[2])
    for h in headers:
        for bbox in h['all_boxes']:
            x1 = max(0, int(bbox[0][0]) - 15)
            y1 = max(0, int(bbox[0][1]) - 5)
            x2 = min(width, int(bbox[2][0]) + 15)
            y2 = min(height, int(bbox[2][1]) + 5)
            draw_anon.rounded_rectangle((x1, y1, x2, y2), radius=8, fill=mask_fill)

    base_stem = img_path.stem
    if out_dir:
        out_dir = Path(out_dir)
        out_dir.mkdir(parents=True, exist_ok=True)

    first_header_bot = headers[0]['bot_y'] if headers else 70

    # TRƯỜNG HỢP 1: ẢNH CHỈ CÓ 1 COMMENT (HOẶC TOPIC)
    if len(headers) <= 1:
        # Phát hiện ảnh đính kèm trong thẻ đơn
        has_photo, photo_start, photo_end, peek_y = detect_photo_bounds(im, top_limit=90, bot_limit=bottom_trim)
        
        parent_lines = []
        for bbox, text, prob in sorted_items:
            clean_line = text.strip()
            if not clean_line or prob < 0.35:
                continue
            cy = (bbox[0][1] + bbox[2][1]) / 2.0
            # Tuyệt đối bỏ qua header strip (dòng tên/giờ)
            if cy <= first_header_bot + 10:
                continue
            # NẾU CÓ ẢNH ĐÍNH KÈM: TUYỆT ĐỐI KHÔNG ĐỌC CHỮ TRÊN ẢNH!
            if has_photo and cy >= photo_start:
                continue
            if is_system_or_meta_text(clean_line):
                continue
            parent_lines.append(clean_line)
            
        clean_main = normalize_threads_text(" ".join(parent_lines))
        parent_out_path = str(img_path)
        peek_out_path = None
        
        if out_dir:
            full_trim_y = photo_end + 15 if (has_photo and photo_end) else bottom_trim
            full_trim_y = min(height, max(120, full_trim_y))
            
            single_out = out_dir / f"{base_stem}_clean.png"
            crop_single = im_anon.crop((0, 0, width, full_trim_y))
            crop_single.save(single_out)
            parent_out_path = str(single_out)
            
            # Nếu có ảnh đính kèm: Lưu thẻ hé lộ 1/5 ảnh (Suspense Peek Card)
            if has_photo and peek_y:
                peek_file = out_dir / f"{base_stem}_peek.png"
                crop_peek = im_anon.crop((0, 0, width, min(peek_y, height)))
                crop_peek.save(peek_file)
                peek_out_path = str(peek_file)
            
        return {
            "card_type": "single",
            "has_reply": False,
            "has_attached_image": has_photo,
            "parent_img": parent_out_path,
            "peek_img": peek_out_path,
            "main_text": clean_main,
            "replies": [],
            "reply_img": None,
            "reply_text": ""
        }

    # TRƯỜNG HỢP 2: ẢNH CÓ NHIỀU REPLY (TỰ ĐỘNG CẮT TÁCH ĐA TẦNG)
    p_end = max(int(headers[1]['top_y'] - 14), 80)
    has_photo_p, p_photo_s, p_photo_e, p_peek_y = detect_photo_bounds(im, top_limit=90, bot_limit=p_end)
    
    p_lines = []
    for bbox, text, prob in sorted_items:
        clean_line = text.strip()
        if not clean_line or prob < 0.35:
            continue
        cy = (bbox[0][1] + bbox[2][1]) / 2.0
        if cy <= first_header_bot + 10 or bbox[0][1] >= p_end:
            continue
        if has_photo_p and cy >= p_photo_s:
            continue
        if is_system_or_meta_text(clean_line):
            continue
        p_lines.append(clean_line)
            
    clean_main = normalize_threads_text(" ".join(p_lines))
    parent_out_path = str(img_path)
    parent_peek_path = None
    
    if out_dir:
        p_file = out_dir / f"{base_stem}_parent.png"
        crop_parent = im_anon.crop((0, 0, width, p_end))
        crop_parent.save(p_file)
        parent_out_path = str(p_file)
        
        if has_photo_p and p_peek_y:
            p_peek_file = out_dir / f"{base_stem}_parent_peek.png"
            crop_peek = im_anon.crop((0, 0, width, min(p_peek_y, p_end)))
            crop_peek.save(p_peek_file)
            parent_peek_path = str(p_peek_file)
        
    replies_list = []
    for i in range(1, len(headers)):
        r_start = max(int(headers[i]['top_y'] - 14), 0)
        r_end = max(int(headers[i+1]['top_y'] - 14), r_start + 40) if i < len(headers) - 1 else bottom_trim
        r_header_bot = headers[i]['bot_y']
        
        has_photo_r, r_photo_s, r_photo_e, r_peek_y = detect_photo_bounds(im, top_limit=r_start + 80, bot_limit=r_end)
        
        r_lines = []
        for bbox, text, prob in sorted_items:
            clean_line = text.strip()
            if not clean_line or prob < 0.35:
                continue
            cy = (bbox[0][1] + bbox[2][1]) / 2.0
            if cy <= r_header_bot + 10 or bbox[0][1] >= r_end:
                continue
            if has_photo_r and cy >= r_photo_s:
                continue
            if is_system_or_meta_text(clean_line):
                continue
            r_lines.append(clean_line)
                
        clean_r_text = normalize_threads_text(" ".join(r_lines))
        # Bỏ qua nếu nội dung reply quá ngắn hoặc chỉ gồm số đếm/ký tự rác (e.g. '26,', 'Q 3')
        if not clean_r_text or len(clean_r_text) < 4 or re.match(r"^[\d.,\s]+$", clean_r_text):
            continue
            
        r_file_path = None
        r_peek_path = None
        if out_dir:
            r_file = out_dir / f"{base_stem}_reply_{i:02d}.png"
            crop_reply = im_anon.crop((0, r_start, width, r_end))
            crop_reply.save(r_file)
            r_file_path = str(r_file)
            
            if has_photo_r and r_peek_y:
                r_peek_file = out_dir / f"{base_stem}_reply_{i:02d}_peek.png"
                crop_r_peek = im_anon.crop((0, r_start, width, min(r_peek_y, r_end)))
                crop_r_peek.save(r_peek_file)
                r_peek_path = str(r_peek_file)
            
        replies_list.append({
            "reply_index": i,
            "has_attached_image": has_photo_r,
            "reply_img": r_file_path,
            "peek_img": r_peek_path,
            "reply_text": clean_r_text
        })
        
    return {
        "card_type": "multi_reply" if replies_list else "single",
        "has_reply": bool(replies_list),
        "has_attached_image": has_photo_p,
        "parent_img": parent_out_path,
        "peek_img": parent_peek_path,
        "main_text": clean_main,
        "replies": replies_list,
        "reply_img": replies_list[0]["reply_img"] if replies_list else None,
        "reply_text": replies_list[0]["reply_text"] if replies_list else ""
    }
