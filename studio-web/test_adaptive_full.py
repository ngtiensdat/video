import re
import subprocess
from pathlib import Path
from pydub import AudioSegment
from gtts import gTTS

def calculate_adaptive_speed(text: str, base_rate_str: str = "+50%") -> float:
    """
    Quy tắc Tốc độ Đọc Thích ứng Thông minh:
    - Text càng dài -> Tăng tốc đọc nhanh hơn để giữ nhịp độ dồn dập (TikTok/Shorts).
    - Base rate: Từ giao diện người dùng (mặc định 1.5x).
    """
    words = [w for w in re.sub(r'[^\w\s]', ' ', text).split() if w.strip()]
    count = len(words)
    
    try:
        raw_num = float(base_rate_str.replace('%', '').replace('+', '').strip())
        base_speed = 1.0 + (raw_num / 100.0)
    except Exception:
        base_speed = 1.5
        
    if count <= 12:
        bonus = 0.0
    elif count <= 25:
        bonus = 0.12
    elif count <= 45:
        bonus = 0.25
    elif count <= 70:
        bonus = 0.38
    else:
        bonus = 0.50
        
    target_speed = min(2.0, max(1.0, base_speed + bonus))
    return round(target_speed, 2)

def accelerate_audio(input_file: Path, output_file: Path, speed_factor: float):
    if abs(speed_factor - 1.0) < 0.03:
        return
    temp_file = input_file.parent / f"temp_{input_file.name}"
    input_file.replace(temp_file)
    cmd = [
        "ffmpeg", "-y", "-i", str(temp_file),
        "-filter:a", f"atempo={speed_factor:.2f}",
        "-vn", "-c:a", "libmp3lame", "-b:a", "192k",
        str(output_file)
    ]
    subprocess.run(cmd, capture_output=True)
    if temp_file.exists():
        temp_file.unlink()

# Test with 3 sample texts
out_dir = Path("E:/VIDEO AI/studio-web/uploads/test_adaptive_full")
out_dir.mkdir(parents=True, exist_ok=True)

samples = [
    ("short", "Cứ cắm đầu xuống 2 mét là ngỏm củ tỏi ngay!"),
    ("medium", "Nếu ở cầu thì tầm 60 mét nhé bạn, tầm này cầu Nhật Tân là cực kỳ chuẩn bài!"),
    ("long", "Góc thắc mắc: Con người rơi từ độ cao bao nhiêu xuống là ch3t ngay lập tức mà không cảm thấy đau đớn vậy ạ? Mình xem phim thấy rơi từ tầng 20 xuống vẫn còn kịp nói lời trăn trối, không biết thực tế có phải vậy không?")
]

for name, txt in samples:
    spd = calculate_adaptive_speed(txt, "+50%")
    f_out = out_dir / f"{name}.mp3"
    tts = gTTS(text=txt, lang="vi")
    tts.save(str(f_out))
    
    dur_before = len(AudioSegment.from_file(f_out)) / 1000.0
    accelerate_audio(f_out, f_out, spd)
    dur_after = len(AudioSegment.from_file(f_out)) / 1000.0
    
    print(f"[{name.upper()}] Words: {len(txt.split())} -> Target speed: {spd}x | Duration: {dur_before:.2f}s -> {dur_after:.2f}s (Tiết kiệm: {dur_before - dur_after:.2f}s)")
