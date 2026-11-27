import json

manifest_path = "E:/VIDEO AI/studio-web/assets/memes/manifest.json"

with open(manifest_path, "r", encoding="utf-8") as f:
    data = json.load(f)

# Know Your Meme context dictionary
meme_encyclopedia = {
    # 1. QUESTION & CONFUSION
    "meme_question_3d": {
        "origin": "Microsoft 3D Fluent Emojis",
        "context": "Biểu tượng dấu hỏi 3D nổi bật, dùng mở đầu video khi đặt câu hỏi chủ đề gây tò mò hoặc khi gặp tình huống phi lý.",
        "usage_rule": "Chỉ dùng ở câu hỏi tiêu đề hoặc khi người nói thực sự hoang mang, thắc mắc.",
        "sfx": "audio/sfx_huh.mp3"
    },
    "meme_huh_cat": {
        "origin": "Huh Cat (TikTok / Know Your Meme)",
        "context": "Chú mèo biểu cảm ngơ ngác kèm tiếng 'Huh?', đại diện cho sự hoang mang tột cùng trước phát ngôn ngớ ngẩn.",
        "usage_rule": "Dùng khi xuất hiện một phát ngôn khó hiểu, phi logic hoặc phản ứng ngây ngô.",
        "sfx": "audio/sfx_huh.mp3"
    },
    "meme_thinking_face": {
        "origin": "Unicode / Fluent 3D Emoji",
        "context": "Khuôn mặt chống cằm suy ngẫm, thể hiện sự trầm tư hoặc mỉa mai một giả thuyết.",
        "usage_rule": "Dùng ở câu nói phân tích, suy đoán 'chắc là', 'có thể là'.",
        "sfx": None
    },
    "meme_nerd_face": {
        "origin": "Nerd Face / 'Actually...' Meme",
        "context": "Biểu tượng mọt sách kính cận răng thỏ, ám chỉ người thích giải thích số liệu, dẫn chứng khoa học hoặc tỏ vẻ uyên bác.",
        "usage_rule": "Dùng khi trích dẫn số liệu cụ thể (mét, tầng, km, nghiên cứu, khoa học).",
        "sfx": None
    },
    "meme_face_monocle": {
        "origin": "Monocle Emoji (Thám tử / Soi xét)",
        "context": "Mặt đeo kính một tròng kiểu quý tộc soi mói, điều tra chi tiết nhỏ.",
        "usage_rule": "Dùng khi bắt bẻ chi tiết nhỏ, lùng sục bằng chứng.",
        "sfx": None
    },
    "meme_raised_eyebrow": {
        "origin": "The Rock Eyebrow Raise (Dwayne Johnson)",
        "context": "Nhướng một bên mày đầy nghi ngờ, phán xét hành vi đáng ngờ.",
        "usage_rule": "Dùng khi bắt gặp hành vi mờ ám, đáng ngờ hoặc phản ứng hoài nghi.",
        "sfx": "audio/sfx_vine_boom.mp3"
    },
    "meme_side_eye": {
        "origin": "Bombastic Side Eye (TikTok Meme)",
        "context": "Ánh mắt liếc ngang thể hiện sự phán xét tột cùng trước hành động khó đỡ.",
        "usage_rule": "Dùng cho tình huống phán xét, 'liếc nhìn khinh bỉ'.",
        "sfx": None
    },
    "meme_sus_among_us": {
        "origin": "Among Us 'Sus' Meme (Innersloth)",
        "context": "Nhân vật phi hành gia Among Us biểu trưng cho sự nghi ngờ có kẻ phản bội hoặc chiêu trò mờ ám.",
        "usage_rule": "Dùng khi nghi vấn bị lừa đảo, giả tạo, mờ ám.",
        "sfx": None
    },
    "meme_shushing_face": {
        "origin": "Mewing / Shush Meme",
        "context": "Mặt ra dấu suỵt giữ im lặng hoặc phong trào mewing giữ bí mật.",
        "usage_rule": "Dùng khi nói về bí mật, điều không nên tiết lộ.",
        "sfx": None
    },

    # 2. FUNNY, TROLL & LAUGH
    "meme_trollface": {
        "origin": "Trollface (Carlos Ramirez, 2008)",
        "context": "Khuôn mặt nụ cười gian xảo huyền thoại của văn hóa Internet, dùng khi chơi khăm, cà khịa hoặc lừa ai đó.",
        "usage_rule": "Dùng khi câu nói mang tính chất trêu chọc, bẫy hoặc đắc ý vì troll thành công.",
        "sfx": "audio/sfx_laugh_quack.mp3"
    },
    "meme_kekw": {
        "origin": "KEKW / El Risitas (Juan Joya Borja)",
        "context": "Hình ảnh danh hài người Tây Ban Nha cười không nhặt được mồm, biểu thị tiếng cười sặc sụa tột độ.",
        "usage_rule": "Dùng cho đỉnh điểm của sự hài hước, trò đùa quá đỗi lố bịch.",
        "sfx": "audio/sfx_laugh_quack.mp3"
    },
    "meme_pepe_laugh": {
        "origin": "PepeLaugh (Twitch Emote / Matt Furie)",
        "context": "Ếch Pepe ôm mồm cố nín cười trước sự ngây thơ hoặc sai lầm của người khác.",
        "usage_rule": "Dùng khi chuẩn bị thấy đối phương 'quê' hoặc nhận kết cục buồn cười.",
        "sfx": None
    },
    "meme_cat_laugh": {
        "origin": "Laughing Cat Emote",
        "context": "Mèo nhe răng cười khoái trá, thích thú trước trò đùa.",
        "usage_rule": "Dùng cho sự hớn hở, cười đắc thắng.",
        "sfx": None
    },
    "meme_rolling_laugh": {
        "origin": "ROFL 3D Emoji",
        "context": "Mặt nghiêng cười lăn lộn trên sàn, cười nghiêng ngả.",
        "usage_rule": "Dùng khi câu nói quá buồn cười, cười vỡ bụng.",
        "sfx": "audio/sfx_laugh_quack.mp3"
    },
    "meme_tears_of_joy": {
        "origin": "Tears of Joy 3D Emoji",
        "context": "Cười chảy nước mắt vì quá hài hước.",
        "usage_rule": "Dùng cho các mẩu chuyện hóm hỉnh đời thường.",
        "sfx": None
    },
    "meme_skull_dead": {
        "origin": "I'm Dead / Skull Emoji Meme",
        "context": "Đầu lâu biểu thị 'Cười chết mất' (I'm dead / dying from laughter) hoặc nghĩa đen 'ngỏm củ tỏi'.",
        "usage_rule": "Dùng ở câu chốt hài hước hoặc câu nói về sự 'hẹo/ngỏm'.",
        "sfx": None
    },

    # 3. SHOCK & PLOT TWIST
    "meme_pikachu_shocked": {
        "origin": "Surprised Pikachu (Pokémon Anime)",
        "context": "Pikachu há hốc mồm trước một kết quả hiển nhiên mà người làm vẫn bất ngờ.",
        "usage_rule": "Dùng khi tự rước họa vào thân rồi tỏ ra ngạc nhiên.",
        "sfx": "audio/sfx_vine_boom.mp3"
    },
    "meme_screaming_fear": {
        "origin": "The Scream (Edvard Munch / 3D Emoji)",
        "context": "Khuôn mặt ôm má thét lên kinh hoàng, hoảng sợ cực độ.",
        "usage_rule": "Dùng khi miêu tả cảnh tượng kinh dị, chấn động, thảm họa.",
        "sfx": "audio/sfx_vine_boom.mp3"
    },
    "meme_exploding_head": {
        "origin": "Mind Blown 3D Emoji",
        "context": "Đầu nổ tung như núi lửa phun trào vì tiếp nhận sự thật quá bất ngờ hoặc logic quá ảo.",
        "usage_rule": "Dùng cho cú quay xe (plot twist), sự thật làm người xem nổ não.",
        "sfx": "audio/sfx_vine_boom.mp3"
    },
    "meme_eyes_shocked": {
        "origin": "Eyes Emoji (Mắt chữ A mồm chữ O)",
        "context": "Đôi mắt mở to trân trối, hóng drama hoặc sửng sốt.",
        "usage_rule": "Dùng khi phát hiện điều khó tin hoặc tin tức sốt dẻo.",
        "sfx": None
    },
    "meme_ghost": {
        "origin": "Ghost 3D Emoji",
        "context": "Con ma trắng thè lưỡi, liên tưởng đến rùng rợn, chết chóc hoặc sự biến mất đột ngột.",
        "usage_rule": "Dùng cho yếu tố tâm linh, rùng mình, lạnh sống lưng.",
        "sfx": None
    },

    # 4. SPEECHLESS & FACEPALM
    "meme_facepalm": {
        "origin": "Facepalm Meme (Star Trek / Internet Classic)",
        "context": "Đưa tay ôm mặt biểu thị sự bất lực, thất vọng trước sự ngớ ngẩn không thể cứu vãn.",
        "usage_rule": "Dùng khi gặp lập luận quá ngớ ngẩn, 'chán chẳng buồn nói'.",
        "sfx": "audio/sfx_bruh.mp3"
    },
    "meme_khaby_lame": {
        "origin": "Khaby Lame (TikTok)",
        "context": "Động tác xòe hai tay và ánh mắt ngao ngán, chỉ ra cách giải quyết đơn giản thay vì phức tạp hóa vấn đề.",
        "usage_rule": "Dùng khi mỉa mai người thích làm màu hoặc vẽ chuyện không cần thiết.",
        "sfx": "audio/sfx_bruh.mp3"
    },
    "meme_cheems": {
        "origin": "Cheems Doge (Balltze / Ironic Doge)",
        "context": "Chú chó Cheems ngồi buồn rười rượi, biểu tượng cho sự yếu đuối, bất lực, tội nghiệp.",
        "usage_rule": "Dùng khi bị chèn ép, tủi thân, cạn lời.",
        "sfx": "audio/sfx_crickets.mp3"
    },
    "meme_clown": {
        "origin": "Clown Emoji / 'You Clown' Meme",
        "context": "Mặt chú hề, biểu tượng cho kẻ hề hước làm trò hề cho thiên hạ hoặc tự biến mình thành trò cười.",
        "usage_rule": "Dùng khi phát hiện người khác tự bóp hoặc làm chuyện ngớ ngẩn.",
        "sfx": "audio/sfx_crickets.mp3"
    },
    "meme_melting_face": {
        "origin": "Melting Face 3D Emoji",
        "context": "Khuôn mặt tan chảy thể hiện sự ngượng ngùng, xấu hổ, 'quê độ' muốn độn thổ.",
        "usage_rule": "Dùng khi bị bóc phốt, ngượng đỏ mặt, xấu hổ.",
        "sfx": "audio/sfx_crickets.mp3"
    },

    # 5. COOL & GIGACHAD
    "meme_gigachad": {
        "origin": "GigaChad (Ernest Khalimov / Berlin.1969)",
        "context": "Biểu tượng nam tính đỉnh cao, phong thái tự tin, điềm đạm, không quan tâm miệng lưỡi thế gian.",
        "usage_rule": "Dùng khi thể hiện bản lĩnh vững vàng, phát ngôn cực chất, đỉnh cao.",
        "sfx": "audio/sfx_vine_boom.mp3"
    },
    "meme_thug_life": {
        "origin": "Thug Life Sunglasses Meme",
        "context": "Cặp kính đen pixel rơi xuống đi kèm phong cách sống bất cần, phản đòn cực gắt.",
        "usage_rule": "Dùng sau câu phản bác cực ngầu, 'vả mặt' đối phương.",
        "sfx": "audio/sfx_vine_boom.mp3"
    },
    "meme_buff_doge": {
        "origin": "Buff Doge (Swole Doge vs Cheems)",
        "context": "Chú chó Doge cơ bắp cuồn cuộn, đại diện cho sức mạnh, sự gánh vác kiên cường.",
        "usage_rule": "Dùng khi khoe sức chịu đựng, sức mạnh thể chất hoặc gánh team.",
        "sfx": None
    },
    "meme_sunglasses_cool": {
        "origin": "Cool Sunglasses 3D Emoji",
        "context": "Mặt đeo kính râm cười nửa miệng, biểu thị sự tự tin, thảnh thơi.",
        "usage_rule": "Dùng khi mọi việc êm đẹp, tự tin làm chủ tình thế.",
        "sfx": None
    },
    "meme_saluting_face": {
        "origin": "Saluting Face 3D Emoji",
        "context": "Khuôn mặt giơ tay chào nghiêm kính cẩn, biểu thị sự tôn trọng, bái phục.",
        "usage_rule": "Dùng để tỏ lòng tôn trọng người tài hoặc tiễn đưa ai đó.",
        "sfx": None
    },
    "meme_fire": {
        "origin": "Fire 3D Emoji",
        "context": "Ngọn lửa rực cháy, biểu tượng của sự cháy hết mình, xuất sắc, nhiệt huyết.",
        "usage_rule": "Dùng khi khen ngợi 'quá cháy', phong độ đỉnh chóp.",
        "sfx": None
    },
    "meme_100_points": {
        "origin": "100 Points 3D Emoji",
        "context": "Điểm 100 tuyệt đối gạch chân đỏ, biểu thị sự hoàn hảo 10/10.",
        "usage_rule": "Dùng khi hoàn toàn đồng ý hoặc khen thưởng 100% chuẩn xác.",
        "sfx": None
    },
    "meme_money_mouth": {
        "origin": "Money-Mouth 3D Emoji",
        "context": "Mắt hình đô la và lè lưỡi tiền xanh, biểu trưng cho sự giàu có, tiền tài.",
        "usage_rule": "Dùng khi nói về tiền bạc, tỷ phú, bồi thường, lợi nhuận.",
        "sfx": None
    },

    # 6. WHOLESOME & CUTE
    "meme_popcat": {
        "origin": "Pop Cat Meme (Oatmeal the Cat)",
        "context": "Chú mèo há mồm chữ O nhóp nhép tạo tiếng pop vui tai, mang lại năng lượng tích cực.",
        "usage_rule": "Dùng khi bắt gặp câu chuyện dễ thương, ngộ nghĩnh.",
        "sfx": None
    },
    "meme_cat_jam": {
        "origin": "CatJam / Vibing Cat",
        "context": "Chú mèo trắng gật gù liên tục theo điệu nhạc, biểu trưng cho sự thư thái (vibing).",
        "usage_rule": "Dùng khi nói về âm nhạc, thư giãn, chill, gật gù thích thú.",
        "sfx": None
    },
    "meme_sparkles": {
        "origin": "Sparkles 3D Emoji",
        "context": "Những ngôi sao vàng lấp lánh kỳ diệu, làm sáng bừng không gian.",
        "usage_rule": "Dùng cho điều kỳ diệu, tỏa sáng, đổi mới tích cực.",
        "sfx": None
    },
    "meme_crying_cat": {
        "origin": "Crying Cat / Thumbs Up Cat",
        "context": "Chú mèo rưng rưng nước mắt nhưng vẫn giơ ngón tay cái 'like', thể hiện sự kiên cường trong nghịch cảnh.",
        "usage_rule": "Dùng khi động viên người khác 'cố lên dù khó khăn', an ủi chân thành.",
        "sfx": None
    },
    "meme_heart_hands": {
        "origin": "Heart Hands 3D Emoji",
        "context": "Hai bàn tay chụm lại tạo thành hình trái tim, trao gửi tình yêu thương.",
        "usage_rule": "Dùng cho thông điệp nhân văn, lan tỏa tình thương.",
        "sfx": None
    },
    "meme_partying_face": {
        "origin": "Partying Face 3D Emoji",
        "context": "Mặt đội nón tiệc thổi kèn và pháo giấy tung bay, ăn mừng thắng lợi.",
        "usage_rule": "Dùng cho tiệc tùng, ăn mừng, chúc mừng sự kiện.",
        "sfx": None
    },
    "meme_cat_kiss": {
        "origin": "Cat Kiss Emote",
        "context": "Mèo chu môi gửi nụ hôn ấm áp, bày tỏ tình cảm quý mến.",
        "usage_rule": "Dùng cho lời cảm ơn ngọt ngào, khen ngợi đáng yêu.",
        "sfx": None
    }
}

# Update all memes in catalog
for meme in data["memes"]:
    m_id = meme["id"]
    # Standardize width to 360px (exactly 1/3 of 1080p frame)
    meme["width"] = 360
    
    # Enrich with Know Your Meme encyclopedia metadata
    if m_id in meme_encyclopedia:
        meta = meme_encyclopedia[m_id]
        meme["origin"] = meta["origin"]
        meme["context"] = meta["context"]
        meme["usage_rule"] = meta["usage_rule"]
        meme["sfx"] = meta["sfx"]

data["version"] = "4.0 Master"
data["sizing_standard"] = "1/3 Frame (360px on 1080p)"
data["audio_policy"] = "Strict anti-spam: max 1-2 key audio cues per video, min 20s spacing, zero repetition"

with open(manifest_path, "w", encoding="utf-8") as f:
    json.dump(data, f, ensure_ascii=False, indent=2)

print(f"✅ Successfully updated manifest.json to v4.0 Master with 1/3 frame width (360px) and Know Your Meme context!")
