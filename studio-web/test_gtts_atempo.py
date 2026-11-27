import subprocess
from pathlib import Path
from pydub import AudioSegment
from gtts import gTTS

# Test gTTS with atempo speedup
txt = "Thực tế khoa học chứng minh khi rơi tự do trong không khí, vận tốc giới hạn của cơ thể người có thể đạt tới 200 ki lô mét trên giờ do lực cản không khí cân bằng với trọng lực. Toàn bộ nội tạng sẽ bị va đập rất mạnh nhé bạn!"

out_dir = Path("E:/VIDEO AI/studio-web/uploads/test_gtts_speed")
out_dir.mkdir(parents=True, exist_ok=True)

raw_gtts = out_dir / "gtts_base.mp3"
tts = gTTS(text=txt, lang="vi")
tts.save(str(raw_gtts))

dur_raw = len(AudioSegment.from_file(raw_gtts)) / 1000.0
print(f"gTTS raw duration (1.0x): {dur_raw:.2f}s")

# Tăng tốc thích ứng lên 1.75x cho câu dài này
fast_gtts = out_dir / "gtts_fast.mp3"
target_speed = 1.75
cmd = [
    "ffmpeg", "-y", "-i", str(raw_gtts),
    "-filter:a", f"atempo={target_speed}",
    "-vn", "-c:a", "libmp3lame", "-b:a", "192k",
    str(fast_gtts)
]
subprocess.run(cmd, capture_output=True)

dur_fast = len(AudioSegment.from_file(fast_gtts)) / 1000.0
print(f"gTTS fast duration ({target_speed}x): {dur_fast:.2f}s (Tiết kiệm được: {dur_raw - dur_fast:.2f}s!)")
