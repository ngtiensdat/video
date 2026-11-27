import asyncio
import edge_tts
from pathlib import Path
from pydub import AudioSegment

async def test_rates():
    long_txt = "Thực tế khoa học chứng minh khi rơi tự do trong không khí, vận tốc giới hạn của cơ thể người có thể đạt tới 200 km/h do lực cản không khí cân bằng với trọng lực. Toàn bộ nội tạng sẽ bị nghiền nát ngay lập tức nhé bạn!"
    
    out_dir = Path("E:/VIDEO AI/studio-web/uploads/test_adaptive_audio")
    out_dir.mkdir(parents=True, exist_ok=True)
    
    for rate in ["+50%", "+75%", "+100%"]:
        out_f = out_dir / f"test_{rate.replace('%', '').replace('+', 'pct')}.mp3"
        comm = edge_tts.Communicate(long_txt, "vi-VN-HoaiMyNeural", rate=rate)
        await comm.save(str(out_f))
        
        aud = AudioSegment.from_file(out_f)
        dur_s = len(aud) / 1000.0
        print(f"Rate: {rate} -> Duration: {dur_s:.2f}s (File size: {out_f.stat().st_size} bytes)")

asyncio.run(test_rates())
