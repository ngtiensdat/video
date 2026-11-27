import asyncio
import edge_tts

async def check_char():
    for text in [
        "vận tốc 200 km/h do lực cản",
        "vận tốc 200 km trên giờ do lực cản",
        "Thực tế khoa học chứng minh khi rơi tự do trong không khí",
        "Toàn bộ nội tạng sẽ bị nghiền nát ngay lập tức nhé bạn!"
    ]:
        try:
            comm = edge_tts.Communicate(text, "vi-VN-HoaiMyNeural")
            data = b""
            async for chunk in comm.stream():
                if chunk["type"] == "audio":
                    data += chunk["data"]
            print(f"'{text[:30]}...': Success ({len(data)} bytes)")
        except Exception as e:
            print(f"'{text[:30]}...': Failed ({e})")

asyncio.run(check_char())
