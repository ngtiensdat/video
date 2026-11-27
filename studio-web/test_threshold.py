import asyncio
import edge_tts

async def check_rate(r):
    try:
        comm = edge_tts.Communicate("Xin chào bạn nhé", "vi-VN-HoaiMyNeural", rate=r)
        data = b""
        async for chunk in comm.stream():
            if chunk["type"] == "audio":
                data += chunk["data"]
        print(f"Rate '{r}': Success ({len(data)} bytes)")
    except Exception as e:
        print(f"Rate '{r}': Failed")

async def main():
    for r in ["+10%", "+15%", "+20%", "+25%", "+30%", "+35%"]:
        await check_rate(r)
        await asyncio.sleep(0.3)

asyncio.run(main())
