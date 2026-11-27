import asyncio
import edge_tts
import subprocess
from pathlib import Path
from pydub import AudioSegment

async def test_atempo():
    out_dir = Path("E:/VIDEO AI/studio-web/uploads/test_atempo_speed")
    out_dir.mkdir(parents=True, exist_ok=True)
    
    txt = "Thực tế khoa học chứng minh khi rơi tự do trong không khí, vận tốc giới hạn của cơ thể người có thể đạt tới 200 km/h do lực cản không khí cân bằng với trọng lực. Toàn bộ nội tạng sẽ bị nghiền nát ngay lập tức nhé bạn!"
    
    raw_mp3 = out_dir / "raw_base.mp3"
    comm = edge_tts.Communicate(txt, "vi-VN-HoaiMyNeural", rate="+15%")
    await comm.save(str(raw_mp3))
    
    dur_raw = len(AudioSegment.from_file(raw_mp3)) / 1000.0
    print(f"Raw Base (+15%): {dur_raw:.2f}s")
    
    # Test atempo speeds: 1.3x, 1.5x, 1.75x, 2.0x
    for spd in [1.3, 1.5, 1.75, 2.0]:
        out_spd = out_dir / f"speed_{spd:.2f}.mp3"
        cmd = [
            "ffmpeg", "-y", "-i", str(raw_mp3),
            "-filter:a", f"atempo={spd}",
            "-vn", "-c:a", "libmp3lame", "-b:a", "192k",
            str(out_spd)
        ]
        res = subprocess.run(cmd, capture_output=True)
        dur_spd = len(AudioSegment.from_file(out_spd)) / 1000.0
        print(f"Speed {spd:.2f}x: {dur_spd:.2f}s (Ratio: {dur_raw / dur_spd:.2f}x)")

asyncio.run(test_atempo())
