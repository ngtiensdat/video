import asyncio
import edge_tts
import sys
sys.path.append("E:/VIDEO AI/studio-web")
from text_processor import normalize_threads_text

test_strings = [
    "giong cưa đỗ 5 anh (mỗi ngày tao là nam ...)",
    "A & B <tag> \"test\" 100% #threads",
    "...",
    "???",
    "",
    "   ",
    "T là nam mà đọc cmt thấy sợ quá :v",
    "Vl chỉ t :v",
    "Chuyện đê tiện đến thế là cùng =)))"
]

async def run_tests():
    for raw in test_strings:
        norm = normalize_threads_text(raw)
        print(f"\n--- Testing raw: {repr(raw)} -> norm: {repr(norm)} ---")
        if not norm or len(norm.strip()) < 2:
            print("Filtered out as empty/too short!")
            continue
        try:
            comm = edge_tts.Communicate(norm, "vi-VN-NamMinhNeural", rate="+8%")
            await comm.save("E:/VIDEO AI/test_out.mp3")
            print("EDGE-TTS SUCCESS!")
        except Exception as e:
            print(f"EDGE-TTS FAILED: {type(e).__name__}: {e}")
            try:
                from gtts import gTTS
                tts = gTTS(text=norm, lang="vi")
                tts.save("E:/VIDEO AI/test_out.mp3")
                print("gTTS FALLBACK SUCCESS!")
            except Exception as ge:
                print(f"gTTS ALSO FAILED: {ge}")

asyncio.run(run_tests())
