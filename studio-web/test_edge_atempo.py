import asyncio
import edge_tts
import subprocess
from pathlib import Path
from pydub import AudioSegment

async def test_edge_atempo():
    txt = "Thực tế khoa học chứng minh khi rơi tự do trong không khí, vận tốc giới hạn của cơ thể người có thể đạt tới 200 ki lô mét trên giờ do lực cản không khí. Toàn bộ va đập sẽ diễn ra rất nhanh nhé bạn!"
    out_dir = Path("E:/VIDEO AI/studio-web/uploads/test_edge_atempo")
    out_dir.mkdir(parents=True, exist_ok=True)
    
    base_mp3 = out_dir / "edge_base_20.mp3"
    comm = edge_tts.Communicate(txt, "vi-VN-HoaiMyNeural", rate="+20%")
    await comm.save(str(base_mp3))
    
    dur_base = len(AudioSegment.from_file(base_mp3)) / 1000.0
    print(f"Edge-TTS base (+20%): {dur_base:.2f}s")
    
    # Target 1.8x
    target_speed = 1.80
    atempo_val = target_speed / 1.20
    fast_edge = out_dir / "edge_fast_180.mp3"
    
    cmd = [
        "ffmpeg", "-y", "-i", str(base_mp3),
        "-filter:a", f"atempo={atempo_val:.3f}",
        "-vn", "-c:a", "libmp3lame", "-b:a", "192k",
        str(fast_edge)
    ]
    subprocess.run(cmd, capture_output=True)
    
    dur_fast = len(AudioSegment.from_file(fast_edge)) / 1000.0
    print(f"Edge-TTS fast ({target_speed:.2f}x): {dur_fast:.2f}s (Tiết kiệm được: {dur_base - dur_fast:.2f}s)")

asyncio.run(test_edge_atempo())
