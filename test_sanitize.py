import re
import asyncio
import edge_tts

def sanitize_for_tts(text: str) -> str:
    # 1. Clean XML / SSML breaking characters
    text = text.replace("<", " ").replace(">", " ").replace("&", " và ")
    # 2. Clean strange quotes
    text = text.replace('"', ' ').replace("'", ' ')
    # 3. Clean lone punctuation
    text = re.sub(r"^[^\w\s]+$", "", text.strip())
    # 4. Check if there is at least one alphanumeric character
    if not re.search(r"[\w\d]", text):
        return ""
    return text.strip()

print("Sanitized 'A & B <tag> \"test\" 100%':", repr(sanitize_for_tts('A & B <tag> "test" 100%')))
print("Sanitized '...':", repr(sanitize_for_tts('...')))

async def test():
    t1 = sanitize_for_tts('A & B <tag> "test" 100%')
    try:
        comm = edge_tts.Communicate(t1, "vi-VN-NamMinhNeural")
        await comm.save("E:/VIDEO AI/test_sanitized.mp3")
        print("SUCCESS T1 WITH EDGE-TTS!")
    except Exception as e:
        print("FAILED T1:", e)

asyncio.run(test())
