import asyncio
import edge_tts

async def test_simple():
    txt = "Thực tế khoa học chứng minh khi rơi tự do trong không khí."
    try:
        c = edge_tts.Communicate(txt, "vi-VN-HoaiMyNeural")
        await c.save("E:/VIDEO AI/studio-web/uploads/test_simple.mp3")
        print("Success simple!")
    except Exception as e:
        print("Failed:", e)

asyncio.run(test_simple())
