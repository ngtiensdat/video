import asyncio
import edge_tts
from text_processor import normalize_threads_text

async def test_text():
    raw_txt = "Thực tế khoa học chứng minh khi rơi tự do trong không khí, vận tốc giới hạn của cơ thể người có thể đạt tới 200 km/h do lực cản không khí cân bằng với trọng lực. Toàn bộ nội tạng sẽ bị nghiền nát ngay lập tức nhé bạn!"
    clean = normalize_threads_text(raw_txt)
    print("Clean:", clean)
    try:
        comm = edge_tts.Communicate(clean, "vi-VN-HoaiMyNeural")
        await comm.save("E:/VIDEO AI/studio-web/uploads/test_test.mp3")
        print("Success without rate!")
    except Exception as e:
        print("Error:", e)

asyncio.run(test_text())
