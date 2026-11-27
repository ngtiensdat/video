import urllib.request, json, io, os, sys
from pathlib import Path
from PIL import Image, ImageSequence

BASE_DIR = Path("E:/VIDEO AI/studio-web/assets/memes")
IMG_DIR = BASE_DIR / "images"
IMG_DIR.mkdir(parents=True, exist_ok=True)
MANIFEST_PATH = BASE_DIR / "manifest.json"

def search_7tv(query, limit=10):
    query_str = "query($q: String!, $limit: Int) { emotes(query: $q, limit: $limit) { items { id name animated } } }"
    payload = json.dumps({"query": query_str, "variables": {"q": query, "limit": limit}}).encode("utf-8")
    req = urllib.request.Request("https://7tv.io/v3/gql", data=payload, headers={"User-Agent": "Mozilla/5.0", "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            return data.get("data", {}).get("emotes", {}).get("items", [])
    except Exception as e:
        print(f"Error searching '{query}': {e}")
        return []

def get_composite_emote(emote_id):
    # Try 4x webp
    url = f"https://cdn.7tv.app/emote/{emote_id}/4x.webp"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req) as r:
        im = Image.open(io.BytesIO(r.read()))
        canvas = Image.new("RGBA", im.size, (0, 0, 0, 0))
        for frame in ImageSequence.Iterator(im):
            canvas.alpha_composite(frame.convert("RGBA"))
            bbox = canvas.getbbox()
            if bbox and (bbox[2] - bbox[0]) > im.width * 0.5:
                break
        return canvas

CHARACTER_TARGETS = [
    {
        "id": "meme_mr_bean",
        "name": "Mr. Bean nháy mắt ranh mãnh",
        "search": "bean",
        "category": "character_comedy",
        "situation": "DEBATE_ROAST",
        "intensity": 2,
        "keywords": ["biết ngay", "ranh mãnh", "nháy mắt", "troll", "khôn lỏi", "chiêu trò", "hợp lý", "vip đấy", "lý thuyết"],
        "context": "Mr. Bean với ánh mắt ranh mãnh hoặc biểu cảm hài hước kinh điển, chuyên dùng cho các pha mỉa mai, mẹo vặt khôn lỏi hoặc troll đối phương."
    },
    {
        "id": "meme_dicaprio_laugh",
        "name": "Leonardo DiCaprio cười nham hiểm ly rượu",
        "search": "laugh",
        "category": "character_comedy",
        "situation": "HYSTERICAL_LAUGH",
        "intensity": 3,
        "keywords": ["cười ẻ", "buồn cười", "haha", "bcuoi", "vcl", "nham hiểm", "đắc thắng", "bó tay", "hài"],
        "context": "DiCaprio trong Django Unchained vừa cầm ly rượu vừa cười thỏa mãn, biểu tượng đỉnh cao của sự châm chọc đắc thắng và cười nhạo tình huống."
    },
    {
        "id": "meme_the_rock_eyebrow",
        "name": "The Rock nhướng mày nghi ngờ (The Rock Eyebrow)",
        "search": "TheRock",
        "category": "character_comedy",
        "situation": "DEBATE_ROAST",
        "intensity": 2,
        "keywords": ["thật không", "nghi ngờ", "ảo ma", "điêu", "xạo", "chắc chưa", "khả nghi", "nhướng mày", "nói phét"],
        "context": "The Rock nhướng 1 bên lông mày đặc trưng, dùng khi phát hiện ai đó đang chém gió, nói điêu hoặc một hành vi cực kỳ mờ ám."
    },
    {
        "id": "meme_snoop_dogg",
        "name": "Snoop Dogg chill nhảy lắc lư",
        "search": "snoop",
        "category": "character_comedy",
        "situation": "WINNER_CHAD",
        "intensity": 2,
        "keywords": ["chill", "thư giãn", "kệ đời", "lắc lư", "nhảy", "quẩy", "phê", "đẳng cấp", "ung dung"],
        "context": "Snoop Dogg với thần thái chill bất biến giữa dòng đời, cực hợp khi nhân vật thong thả, không quan tâm sự đời hoặc tận hưởng niềm vui."
    },
    {
        "id": "meme_steve_harvey",
        "name": "Steve Harvey há hốc sốc (Steve Harvey Shock)",
        "search": "steve harvey",
        "category": "character_comedy",
        "situation": "SHOCK_PARADOX",
        "intensity": 3,
        "keywords": ["sốc", "há hốc", "không thể tin", "trời ơi", "cạn lời", "kinh hoàng", "chết lặng", "ngỡ ngàng"],
        "context": "Steve Harvey tròn mắt há hốc mồm đứng hình trước câu trả lời bá đạo của thí sinh, dùng khi gặp phát ngôn gây sốc tột độ."
    },
    {
        "id": "meme_walter_white",
        "name": "Walter White suy sụp ngã quỵ",
        "search": "walter white",
        "category": "character_comedy",
        "situation": "FEAR_HELPLESS",
        "intensity": 3,
        "keywords": ["ngã quỵ", "suy sụp", "tuyệt vọng", "hết cứu", "toang", "ngỏm", "chết thật", "bất lực"],
        "context": "Walter White ngã quỵ trong sa mạc, meme kinh điển diễn tả sự sụp đổ hoàn toàn về tâm lý hoặc khi nhận ra hậu quả không thể cứu vãn."
    },
    {
        "id": "meme_patrick_bateman",
        "name": "Patrick Bateman Sigma Face (American Psycho)",
        "search": "sigma",
        "category": "character_comedy",
        "situation": "WINNER_CHAD",
        "intensity": 3,
        "keywords": ["sigma", "lạnh lùng", "đẳng cấp", "bản lĩnh", "đỉnh cao", "chuẩn men", "dứt khoát", "vip"],
        "context": "Patrick Bateman chu môi gật đầu phong thái Sigma Male, dùng khi nhân vật thể hiện độ ngầu lạnh lùng, quyết đoán hoặc phản dame cực chất."
    },
    {
        "id": "meme_shaq_pog",
        "name": "Shaq kinh ngạc mắt sáng rực (Shaquille O'Neal)",
        "search": "shaq",
        "category": "character_comedy",
        "situation": "HYSTERICAL_LAUGH",
        "intensity": 2,
        "keywords": ["kinh ngạc", "khoái chí", "mắt sáng", "quá đã", "thích thú", "bất ngờ", "shaq"],
        "context": "Shaq với biểu cảm há mồm phấn khích mắt mở to, dùng khi nhân vật tìm thấy một ý tưởng táo bạo hoặc cười đắc chí."
    },
    {
        "id": "meme_drake_hotline",
        "name": "Drake chỉ tay gật đầu tán thành",
        "search": "drake",
        "category": "character_comedy",
        "situation": "WINNER_CHAD",
        "intensity": 2,
        "keywords": ["chuẩn luôn", "hợp lý", "tán thành", "chính xác", "duyệt", "ok", "đúng đấy", "ưng"],
        "context": "Drake trong meme Hotline Bling chỉ tay đồng ý, dùng khi hoàn toàn nhất trí với một luận điểm chuẩn chỉnh hoặc giải pháp tối ưu."
    },
    {
        "id": "meme_hasbulla",
        "name": "Hasbulla cười khẩy thách thức",
        "search": "hasbulla",
        "category": "character_comedy",
        "situation": "DEBATE_ROAST",
        "intensity": 2,
        "keywords": ["hasbulla", "thách thức", "cà khịa", "cười khẩy", "tí hon", "đấm nhau", "ngon nhào vô"],
        "context": "Hasbulla 'chiến thần tí hon' với biểu cảm thách thức đanh đá, cực kỳ thích hợp cho các pha phản pháo đanh thép, muốn ăn thua đủ."
    },
    {
        "id": "meme_ishowspeed",
        "name": "IShowSpeed gào thét cuồng nộ",
        "search": "ishowspeed",
        "category": "character_comedy",
        "situation": "ANGER_RAGE",
        "intensity": 3,
        "keywords": ["gào thét", "điên máu", "cay cú", "tức tối", "speed", "nổi điên", "chửi", "phát rồ"],
        "context": "IShowSpeed trợn mắt gào thét cuồng nộ, phù hợp hoàn hảo khi nhân vật nổi trận lôi đình, cay cú hoặc bức xúc tột độ."
    },
    {
        "id": "meme_wojak_despair",
        "name": "Wojak khóc thầm suy sụp (Doomer)",
        "search": "wojak",
        "category": "character_comedy",
        "situation": "FEAR_HELPLESS",
        "intensity": 2,
        "keywords": ["trầm cảm", "bất lực", "khóc thầm", "đau khổ", "chán chường", "tổn thương", "ám ảnh", "hậu quả"],
        "context": "Wojak đầu hói đen trắng với ánh mắt vô hồn đau đớn, thể hiện sự đồng cảm u uất hoặc sự tuyệt vọng của người gánh chịu hậu quả."
    }
]

def main():
    print("🚀 Bắt đầu tải và đăng ký các Meme Nhân Vật Hài Hước Kinh Điển...")
    
    # Load manifest
    manifest_data = {}
    if MANIFEST_PATH.exists():
        with open(MANIFEST_PATH, "r", encoding="utf-8") as f:
            manifest_data = json.load(f)
            
    existing_memes = manifest_data.get("memes", [])
    existing_ids = {m["id"] for m in existing_memes}
    
    # Cập nhật tất cả meme cũ thành width 2000px
    for m in existing_memes:
        m["width"] = 2000
        
    downloaded_count = 0
    for target in CHARACTER_TARGETS:
        tid = target["id"]
        img_filename = f"{tid}.png"
        img_dest = IMG_DIR / img_filename
        
        # Nếu chưa có ảnh thì tìm trên 7TV và tải
        if not img_dest.exists():
            items = search_7tv(target["search"])
            success = False
            for it in items:
                try:
                    im = get_composite_emote(it["id"])
                    corners = [im.getpixel((0,0)), im.getpixel((im.width-1, 0)), im.getpixel((0, im.height-1)), im.getpixel((im.width-1, im.height-1))]
                    # Kiểm tra độ trong suốt
                    if any(c[3] == 0 for c in corners):
                        bbox = im.getbbox()
                        if bbox and (bbox[2] - bbox[0]) > im.width * 0.4:
                            im.save(str(img_dest), "PNG")
                            print(f"✅ Tải thành công {target['name']}: {it['name']} ({it['id']}) -> {img_dest.name} ({im.size})")
                            success = True
                            downloaded_count += 1
                            break
                except Exception as e:
                    pass
            if not success:
                print(f"⚠️ Không tìm thấy emote đạt chuẩn cho {target['name']}")
                continue
        else:
            print(f"ℹ️ Đã tồn tại ảnh {img_dest.name}")
            
        # Thêm hoặc cập nhật vào manifest
        meme_entry = {
            "id": target["id"],
            "name": target["name"],
            "category": target["category"],
            "keywords": target["keywords"],
            "image": f"images/{img_filename}",
            "sfx": None, # Mặc định visual only để chống spam âm thanh, giữ sạch sẽ
            "duration_s": 1.8,
            "width": 2000,
            "priority": 10,
            "origin": "Internet Meme Culture / 7TV",
            "context": target["context"],
            "usage_rule": "Sử dụng ngay sau comment hoặc reply có cảm xúc và tình huống tương ứng.",
            "situation": target["situation"],
            "intensity": target["intensity"]
        }
        
        if tid in existing_ids:
            for idx, em in enumerate(existing_memes):
                if em["id"] == tid:
                    existing_memes[idx] = meme_entry
                    break
        else:
            existing_memes.append(meme_entry)
            existing_ids.add(tid)
            
    manifest_data["version"] = "7.0 Master Character Edition"
    manifest_data["memes"] = existing_memes
    
    with open(MANIFEST_PATH, "w", encoding="utf-8") as f:
        json.dump(manifest_data, f, ensure_ascii=False, indent=2)
        
    print(f"\n🎉 HOÀN THÀNH: Tổng số memes trong manifest hiện tại: {len(existing_memes)}")
    print(f"📁 Lưu tại: {MANIFEST_PATH}")

if __name__ == "__main__":
    main()
