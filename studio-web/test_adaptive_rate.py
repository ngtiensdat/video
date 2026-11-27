import re

def get_adaptive_voice_rate(text: str, base_rate_str: str = "+50%") -> str:
    """
    Quy tắc Tốc độ Thích ứng Thông minh (Adaptive Speech Rate):
    Text càng dài -> Đọc càng nhanh để giữ nhịp độ dồn dập (pacing) cho video ngắn TikTok/Shorts.
    
    Công thức:
    - Base rate: Thiết lập từ người dùng (mặc định +50% = 1.5x).
    - Đo độ dài từ (word count).
    - Từ ngắn (<= 12 từ): Giữ base rate (đọc rõ ràng, dứt khoát).
    - Từ vừa (13 - 25 từ): Tăng +12% so với base rate.
    - Từ dài (26 - 45 từ): Tăng +25% so với base rate.
    - Từ rất dài (46 - 70 từ): Tăng +38% so với base rate.
    - Đoạn văn dài (> 70 từ): Tăng +50% (chạm trần +100% = 2.0x).
    """
    clean = re.sub(r'[^\w\s]', ' ', text or '')
    words = [w for w in clean.split() if w.strip()]
    count = len(words)
    
    try:
        raw_num = float(base_rate_str.replace('%', '').replace('+', '').strip())
        base_pct = int(raw_num)
    except Exception:
        base_pct = 50
        
    if count <= 12:
        bonus = 0
    elif count <= 25:
        bonus = 12
    elif count <= 45:
        bonus = 25
    elif count <= 70:
        bonus = 38
    else:
        bonus = 50
        
    final_pct = min(100, max(base_pct, base_pct + bonus))
    return f"+{final_pct}%"

# Kiểm tra với các mẫu văn bản thực tế
sample_texts = [
    ("Thẻ ngắn (6 từ)", "Cứ cắm đầu xuống 2m cũng chết"),
    ("Thẻ vừa (17 từ)", "Nếu ở cầu thì tầm 60 mét nhé bạn Tầm này cầu nhật tân rất hợp lý"),
    ("Thẻ dài (38 từ)", "Góc thắc mắc: Con người rơi từ độ cao bao nhiêu xuống là ch3t ngay lập tức mà không cảm thấy đau đớn vậy ạ? Mình xem phim thấy rơi từ tầng 20 xuống vẫn còn kịp nói lời trăn trối."),
    ("Thẻ cực dài (74 từ)", "Thực tế khoa học chứng minh khi rơi tự do trong không khí, vận tốc giới hạn của cơ thể người có thể đạt tới 200 km/h do lực cản không khí cân bằng với trọng lực. Nếu chạm đất ở tốc độ này thì áp lực va đập sẽ tương đương hàng tấn đè lên từng centimet vuông, toàn bộ xương khớp và nội tạng sẽ bị nghiền nát trong vòng một phần nghìn giây, não bộ chưa kịp truyền tín hiệu đau thì đã mất ý thức hoàn toàn rồi nhé bạn!")
]

for label, txt in sample_texts:
    rate = get_adaptive_voice_rate(txt, "+50%")
    w_count = len(txt.split())
    multiplier = 1.0 + int(rate.replace('%', '').replace('+', '')) / 100.0
    print(f"{label} ({w_count} từ): Base +50% -> Adaptive: {rate} ({multiplier:.2f}x)")
