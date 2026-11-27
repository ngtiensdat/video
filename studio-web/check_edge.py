import asyncio
import edge_tts

async def check():
    for v in ["vi-VN-HoaiMyNeural", "vi-VN-NamMinhNeural", "en-US-JennyNeural"]:
        try:
            comm = edge_tts.Communicate("Hello world", v)
            data = b""
            async for chunk in comm.stream():
                if chunk["type"] == "audio":
                    data += chunk["data"]
            print(f"Voice {v}: Success ({len(data)} bytes)")
        except Exception as e:
            print(f"Voice {v}: Failed ({e})")

asyncio.run(check())
