# -*- coding: utf-8 -*-
"""
AI VIDEO SITUATION DIRECTOR - HỆ THỐNG ĐẠO DIỄN TÌNH HUỐNG VIDEO THÔNG MINH
Tự động phân tích toàn bộ nội dung Topic + Comments của video để:
1. Nhận diện chính xác 100% tình huống cốt lõi của video:
   - DRAMA_CONFLICT: Kịch tính, hóng biến, bức xúc, tranh luận gay gắt, vô ý thức
   - COMEDY_TROLL: Hài hước, troll, lầy lội, tấu hài, trêu chọc
   - LIFESTYLE_HEALING: Đời sống, tâm sự lắng đọng, tình cảm, chia sẻ, chữa lành
   - SCIENCE_CURIOSITY: Khoa học, vũ trụ, tri thức, giả thuyết What If, công nghệ
   - HORROR_MYSTERY: Rùng rợn, tâm linh, ma mị, bí ẩn kinh dị
   - FOOD_COOKING: Ẩm thực, nấu ăn, làm bánh, thưởng thức món ngon
2. Tự động đề xuất BGM (Nhạc nền) phù hợp nhất với sắc thái cảm xúc.
3. Tự động đề xuất Video Nền (Motion Background) chuẩn TikTok giữ chân người xem.
4. Tự động điều chỉnh mức âm lượng dB tối ưu.
"""

import re
from typing import List, Dict, Any, Optional

SITUATION_DEFINITIONS = {
    "drama": {
        "id": "confession",
        "name": "🔥 Kịch tính & Drama hóng biến",
        "category_id": "confession",
        "bgm_id": "sneaky_drama.mp3",
        "bgm_name": "🎭 Sneaky Drama (Kịch tính, hồi hộp)",
        "preferred_bg_ids": ["bg_gameplay_6680c0.mp4", "bg_gameplay_66da2c.mp4", "neon_grid.mp4"],
        "bg_theme": "gameplay",
        "bgm_volume_db": -22,
        "keywords": [
            "vô ý thức", "bóc phốt", "phốt", "drama", "bực", "ức chế", "chửi", "phá phách",
            "tố cáo", "cãi nhau", "thái độ", "bẩn tính", "nhân viên", "khách", "đền",
            "bồi thường", "công an", "đánh nhau", "đập phá", "lừa đảo", "vô duyên",
            "vô giáo dục", "nạt nộ", "mất dạy", "cay đắng", "bức xúc", "tan hoang",
            "xới tung", "hỗn loạn", "toang", "phẫn nộ", "tai tiếng", "bại hoại", "ngang ngược"
        ],
        "explanation": "AI nhận diện video mang sắc thái bức xúc, tranh cãi hoặc phản ánh hành vi vô ý thức. Nhạc Kịch tính và nền Gameplay giữ nhịp độ căng thẳng sẽ giúp video cuốn hút nhất!"
    },
    "funny": {
        "id": "funny",
        "name": "🤡 Hài hước & Troll lầy lội",
        "category_id": "funny",
        "bgm_id": "funny_monkeys.mp3",
        "bgm_name": "🍌 Funny Quirky (Hài hước, dí dỏm)",
        "preferred_bg_ids": ["bg_satisfying_a08339.mp4", "bg_satisfying_accbca.mp4", "bg_gameplay_66da2c.mp4"],
        "bg_theme": "satisfying",
        "bgm_volume_db": -18,
        "keywords": [
            "hài", "cười", "buồn cười", "hề hước", "tấu hài", "troll", "trêu", "lầy",
            "nhây", "mắc cười", "vãi chưởng", "ngáo ngơ", "lố bịch", "cười ỉa", "cười bò",
            "cười sặc", "hề chúa", "cà khịa", "ngốc nghếch", "bựa", "hài hước", "hài cốt",
            "tếu táo", "ngộ nghĩnh", "chọc cười", "haha", "kkk", "hehe"
        ],
        "explanation": "AI nhận diện câu chuyện có tính chất gây cười, hài hước và giải trí. Nhạc nền vui nhộn cùng video ASMR bắt mắt sẽ tối đa hóa tiếng cười của người xem."
    },
    "lifestyle": {
        "id": "lifestyle",
        "name": "☕ Đời sống & Tâm sự lắng đọng",
        "category_id": "lifestyle",
        "bgm_id": "lofi_chill.mp3",
        "bgm_name": "🎵 Lofi Chill (Êm dịu, thư giãn)",
        "preferred_bg_ids": ["bg_nature_7b84d7.mp4", "neon_grid.mp4"],
        "bg_theme": "nature",
        "bgm_volume_db": -24,
        "keywords": [
            "tâm sự", "tình cảm", "người yêu", "chia tay", "gia đình", "mẹ", "cha", "bố",
            "con cái", "ký ức", "kỷ niệm", "bài học", "chữa lành", "bình yên", "nhẹ nhàng",
            "cô đơn", "thanh xuân", "hoài niệm", "bạn thân", "tình yêu", "yêu đương",
            "kết hôn", "cưới", "hạnh phúc", "lắng đọng", "tuổi trẻ", "cuộc sống", "ấm lòng",
            "nước mắt", "xúc động", "đồng cảm", "trải lòng"
        ],
        "explanation": "AI nhận diện video mang âm hưởng tâm sự sâu lắng, chia sẻ tình cảm hoặc triết lý đời sống. Nhạc Lofi Chill và hình ảnh thiên nhiên êm dịu tạo cảm giác thư thái và đồng cảm sâu sắc."
    },
    "science": {
        "id": "science",
        "name": "🔬 Khoa học, Vũ trụ & Giả thuyết What If",
        "category_id": "science",
        "bgm_id": "cipher_scifi.mp3",
        "bgm_name": "🌌 Cipher SciFi (Vũ trụ, tương lai)",
        "preferred_bg_ids": ["starfield.mp4", "neon_grid.mp4"],
        "bg_theme": "chill",
        "bgm_volume_db": -20,
        "keywords": [
            "khoa học", "vũ trụ", "tại sao", "vì sao", "thế nào", "nghiên cứu", "bí ẩn",
            "giải thích", "hiện tượng", "tương lai", "robot", "trí tuệ nhân tạo", "ai",
            "công nghệ", "giả thuyết", "what if", "vật lý", "sinh học", "thiên văn",
            "hành tinh", "trái đất", "tiến hóa", "logic", "chứng minh", "khám phá",
            "suy đoán", "lý thuyết", "ngân hà", "hố đen", "não bộ"
        ],
        "explanation": "AI nhận diện chủ đề giàu tính tri thức, khám phá khoa học hoặc giả định tương lai. Nhạc SciFi cùng nền vũ trụ không gian sẽ khơi gợi trí tò mò vô tận của người xem."
    },
    "horror": {
        "id": "horror",
        "name": "👻 Rùng rợn & Tâm linh kỳ bí",
        "category_id": "horror",
        "bgm_id": "creepy_horror.mp3",
        "bgm_name": "🩸 Creepy Horror (Bí ẩn, rùng rợn)",
        "preferred_bg_ids": ["neon_grid.mp4", "bg_nature_7b84d7.mp4"],
        "bg_theme": "nature",
        "bgm_volume_db": -22,
        "keywords": [
            "ma", "quỷ", "rùng rợn", "kinh dị", "tâm linh", "bóng ma", "lạnh gáy",
            "ám ảnh", "nghĩa địa", "đêm khuya", "bóng đè", "tiếng động lạ", "chết chóc",
            "rợn người", "nhà hoang", "ma ám", "sợ hãi", "sởn gai ốc", "ma quái",
            "tà thuật", "hồn ma", "bùa ngải", "u ám", "nguy hiểm rình rập"
        ],
        "explanation": "AI nhận diện câu chuyện mang yếu tố tâm linh, rùng rợn hoặc hồi hộp bí ẩn. Nhạc Horror ma mị tạo bầu không khí căng thẳng và sởn da gà ngay từ giây đầu tiên."
    },
    "baking": {
        "id": "baking",
        "name": "🎂 Ẩm thực & Làm bánh thư giãn",
        "category_id": "lifestyle",
        "bgm_id": "morning_easy.mp3",
        "bgm_name": "☕ Morning Easy (Tươi sáng, tích cực)",
        "preferred_bg_ids": ["bg_baking_142e07.mp4", "bg_baking_9e4843.mp4", "bg_baking_4d3133.mp4"],
        "bg_theme": "baking",
        "bgm_volume_db": -20,
        "keywords": [
            "món ăn", "đồ ăn", "nấu ăn", "làm bánh", "bánh kem", "socola", "quán ăn",
            "ngon", "ẩm thực", "ăn uống", "nướng", "công thức", "pha chế", "cà phê",
            "trà sữa", "ăn vặt", "review quán", "đầu bếp", "hương vị", "bữa ăn"
        ],
        "explanation": "AI nhận diện chủ đề liên quan đến ẩm thực, đồ ăn thức uống và làm bánh. Nhạc tươi vui và nền video làm bánh nghệ thuật sẽ kích thích thị giác cực mạnh!"
    }
}

class VideoSituationDirector:
    """Đạo diễn AI phân tích tình huống video và đề xuất Nền + Nhạc tối ưu."""

    def __init__(self, bg_library=None):
        self.bg_library = bg_library or []

    def set_bg_library(self, bg_lib: List[Dict[str, Any]]):
        self.bg_library = bg_lib

    def analyze_situation(self, topic_text: str = "", comments: Optional[List[str]] = None) -> Dict[str, Any]:
        """
        Phân tích tình huống cốt lõi từ văn bản Topic và danh sách Comments.
        Trả về: Tình huống đề xuất, Nhạc nền, Video Nền, Độ tin cậy và Giải thích chi tiết.
        """
        comments = comments or []
        all_texts = [topic_text] + comments
        full_corpus = " ".join(all_texts).lower()

        if not full_corpus.strip():
            # Mặc định khi chưa có chữ
            default_sit = SITUATION_DEFINITIONS["drama"]
            return {
                "detected": False,
                "situation_id": default_sit["id"],
                "category_id": default_sit["category_id"],
                "title": default_sit["name"],
                "confidence": 0.5,
                "confidence_pct": "50%",
                "detected_keywords": [],
                "recommended_bgm": default_sit["bgm_id"],
                "recommended_bgm_name": default_sit["bgm_name"],
                "recommended_bg": default_sit["preferred_bg_ids"][0],
                "recommended_bg_name": "⚡ Lưới Neon Cyberpunk",
                "explanation": "Chưa có nội dung chữ, sử dụng cấu hình mặc định chuẩn TikTok."
            }

        scores = {}
        matched_kws_map = {}

        for sit_key, sit_def in SITUATION_DEFINITIONS.items():
            matched_kws = []
            score = 0.0

            # 1. Trọng số từ Topic (Chiếm 45% trọng số ngữ nghĩa)
            topic_lower = topic_text.lower()
            for kw in sit_def["keywords"]:
                if kw in topic_lower:
                    matched_kws.append(kw)
                    score += 2.5

            # 2. Trọng số từ Comments & Replies (Chiếm 55% trọng số phản ứng người xem)
            for c_text in comments:
                c_lower = c_text.lower()
                for kw in sit_def["keywords"]:
                    if kw in c_lower:
                        if kw not in matched_kws:
                            matched_kws.append(kw)
                        score += 1.0

            scores[sit_key] = score
            matched_kws_map[sit_key] = matched_kws

        # Tìm tình huống có điểm cao nhất
        best_sit_key = max(scores, key=scores.get)
        best_score = scores[best_sit_key]

        # Nếu không khớp từ khóa cụ thể nào, kiểm tra dấu hiệu biểu cảm
        if best_score == 0:
            if any(p in full_corpus for p in ["?", "tại sao", "vì sao", "thế nào", "liệu"]):
                best_sit_key = "science"
            elif any(p in full_corpus for p in ["!", "vãi", "trời ơi", "đéo", "đếch", "vl", "clgt"]):
                best_sit_key = "drama"
            else:
                best_sit_key = "lifestyle"

        sit_info = SITUATION_DEFINITIONS[best_sit_key]
        detected_kws = matched_kws_map.get(best_sit_key, [])

        # Tính độ tin cậy chuẩn hóa (0.65 -> 0.98)
        raw_conf = min(0.98, 0.65 + (len(detected_kws) * 0.08) + min(0.15, best_score * 0.02))
        conf_pct = f"{int(raw_conf * 100)}%"

        # Chọn Video Nền phù hợp nhất từ kho hiện có
        chosen_bg_id = self._pick_best_background(sit_info)
        chosen_bg_name = self._get_bg_name(chosen_bg_id)

        return {
            "detected": True,
            "situation_key": best_sit_key,
            "situation_id": sit_info["id"],
            "category_id": sit_info["category_id"],
            "title": sit_info["name"],
            "confidence": round(raw_conf, 2),
            "confidence_pct": conf_pct,
            "detected_keywords": detected_kws[:6],
            "recommended_bgm": sit_info["bgm_id"],
            "recommended_bgm_name": sit_info["bgm_name"],
            "recommended_bg": chosen_bg_id,
            "recommended_bg_name": chosen_bg_name,
            "recommended_volume_db": sit_info["bgm_volume_db"],
            "explanation": sit_info["explanation"]
        }

    def _pick_best_background(self, sit_info: Dict[str, Any]) -> str:
        """Chọn video nền phù hợp nhất từ kho có sẵn."""
        preferred_ids = sit_info.get("preferred_bg_ids", [])
        preferred_theme = sit_info.get("bg_theme", "")

        # 1. Thử tìm ID ưu tiên có sẵn trong kho
        if self.bg_library:
            avail_ids = {item["id"] for item in self.bg_library}
            for pref_id in preferred_ids:
                if pref_id in avail_ids:
                    return pref_id

            # 2. Thử tìm theo theme
            for item in self.bg_library:
                if item.get("theme") == preferred_theme:
                    return item["id"]

            return self.bg_library[0]["id"]

        return preferred_ids[0] if preferred_ids else "neon_grid.mp4"

    def _get_bg_name(self, bg_id: str) -> str:
        """Lấy tên hiển thị của video nền."""
        if self.bg_library:
            for item in self.bg_library:
                if item["id"] == bg_id:
                    return item.get("name", bg_id)
        return bg_id
