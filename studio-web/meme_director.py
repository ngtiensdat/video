"""
AI MEME DIRECTOR - HỆ THỐNG ĐẠO DIỄN MEME NGỮ NGHĨA SÂU (SEMANTIC INTEL v9.0)
Tích hợp Mô hình Huấn luyện Tự Học Tiếng Việt (Vietnamese Social Media Context Engine).

Đặc điểm cốt lõi:
1. HIỂU NGỮ CẢNH THỰC SỰ: Không còn chèn bừa bãi, không bao giờ chèn meme nhảy nhót khi người ta đang ức chế.
2. 9 NHÓM SẮC THÁI CẢM XÚC CHUẨN MỰC:
   - HELPLESS_FACEPALM_CRINGE (Bất lực, cạn lời trước vô ý thức, phá phách)
   - CHAOS_DISASTER (Hiện trường hoang tàn, toang, ác mộng)
   - ROAST_SARCASM_ATTACK (Cà khịa, châm biếm, bẻ gãy lập luận, mỉa mai)
   - CONFUSION_WTF_INQUIRY (Hỏi chấm, ngơ ngác, hoang mang, đặt vấn đề)
   - EXPOSURE_BEHIND_MASK (Bóc phốt, giả vờ ngây thơ, trúng tim đen)
   - SHY_BLUSHING_EMBARRASSED (Xấu hổ, ngượng chín mặt, e thẹn, độn thổ)
   - BIG_BRAIN_LOGIC (Phân tích thông thái, mẹo vặt, triết lý)
   - CHAD_RESPECT_FLEX (Bản lĩnh, out trình, từng trải, nể phục)
   - HYSTERICAL_LAUGH (Cười bò, cười sặc nước, hề hước đỉnh điểm)
3. BỘ LỌC XUNG ĐỘT CẢM XÚC (CONFLICT HYGIENE):
   - Ngăn chặn 100% tình trạng "CatJam nhảy nhót" hay "Trade Offer" trong tình huống phê phán, bực dọc.
4. KÍCH THƯỚC CHUẨN ~800PX & TUYỆT ĐỐI KHÔNG CHE THẺ BÀI:
   - Chiều rộng ~800px, cao tối đa 550px, căn giữa, y >= card_bottom_y + 15.
5. HỌC HỎI LIÊN TỤC TỪ NGƯỜI DÙNG (HUMAN-IN-THE-LOOP SELF LEARNING):
   - Khi người dùng đổi meme trên CapCut Storyboard và Re-Render, AI ghi nhớ và tự huấn luyện ngay.
"""

import json
import re
import time
import numpy as np
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple
from PIL import Image

BASE_DIR = Path(__file__).resolve().parent
MEMES_DIR = BASE_DIR / "assets" / "memes"
MANIFEST_PATH = MEMES_DIR / "manifest.json"
KB_PATH = MEMES_DIR / "ai_knowledge_base.json"
MODEL_PATH = MEMES_DIR / "trained_meme_model.json"
DATASET_PATH = BASE_DIR / "meme_training_dataset.json"

class AIMemeDirector:
    """
    Hệ thống Đạo diễn Meme Tự Học & Nhận Diện Ngữ Cảnh Sâu v9.0.
    """

    def __init__(self):
        self.memes_catalog = []
        self.knowledge_base = {}
        self.vectorizer = None
        self.class_centroids = {}
        self.trained_classes = {}
        
        self.load_catalog()
        self.load_knowledge_base()
        self.load_or_train_semantic_model()

    def load_catalog(self):
        if MANIFEST_PATH.exists():
            try:
                with open(MANIFEST_PATH, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    self.memes_catalog = data.get("memes", [])
            except Exception as e:
                print(f"⚠️ Lỗi đọc meme manifest: {e}")

    def load_knowledge_base(self):
        if KB_PATH.exists():
            try:
                with open(KB_PATH, "r", encoding="utf-8") as f:
                    self.knowledge_base = json.load(f)
            except Exception as e:
                print(f"⚠️ Lỗi nạp knowledge base: {e}")
        else:
            self.knowledge_base = {
                "version": "9.0",
                "situations": {},
                "learned_slang_lexicon": {},
                "learning_history": []
            }

    def save_knowledge_base(self):
        try:
            with open(KB_PATH, "w", encoding="utf-8") as f:
                json.dump(self.knowledge_base, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"⚠️ Không thể lưu knowledge base: {e}")

    def load_or_train_semantic_model(self):
        """Khởi tạo mô hình ngữ nghĩa TF-IDF n-gram từ dataset huấn luyện (tốc độ < 0.02s)."""
        if not DATASET_PATH.exists():
            return
            
        try:
            from sklearn.feature_extraction.text import TfidfVectorizer
            with open(DATASET_PATH, "r", encoding="utf-8") as f:
                ds = json.load(f)
            self.trained_classes = ds.get("classes", {})
            
            all_texts = []
            all_labels = []
            for c_name, c_info in self.trained_classes.items():
                for ex in c_info.get("examples", []):
                    cleaned = ex.lower().strip()
                    if cleaned:
                        all_texts.append(cleaned)
                        all_labels.append(c_name)
                        
            self.vectorizer = TfidfVectorizer(
                ngram_range=(1, 3),
                sublinear_tf=True,
                min_df=1,
                token_pattern=r'(?u)\b\w+\b'
            )
            X = self.vectorizer.fit_transform(all_texts)
            
            for c_name in self.trained_classes.keys():
                indices = [i for i, lbl in enumerate(all_labels) if lbl == c_name]
                if indices:
                    c_vec = np.mean(X[indices].toarray(), axis=0)
                    norm = np.linalg.norm(c_vec)
                    if norm > 0:
                        c_vec = c_vec / norm
                    self.class_centroids[c_name] = c_vec
        except Exception as e:
            print(f"⚠️ Không thể tải mô hình ngữ nghĩa: {e}")

    def evaluate_situation_and_intensity(self, text: str, context_prev: Optional[str] = None) -> Dict[str, Any]:
        """
        Phân tích chuyên sâu tình huống và cường độ cảm xúc bằng Vector ngữ nghĩa + Luật bổ trợ.
        """
        t = text.lower().strip()

        # =========================================================================
        # 1. BỘ LỌC AN TOÀN & BẢO VỆ CẢM XÚC (SERIOUS / EMPATHY - LEVEL 0)
        # =========================================================================
        empathy_patterns = [
            "chia buồn", "tội nghiệp", "tự sát", "tự tử", "đừng nghĩ quẩn",
            "khó khăn gì cũng sẽ", "vượt qua", "ở bên bạn", "tặng bạn",
            "cái ôm", "cố lên bạn", "đừng khóc", "mất mát"
        ]
        if any(kw in t for kw in empathy_patterns):
            return {
                "primary_situation": "SERIOUS_EMPATHY",
                "intensity": 0,
                "allow_comedy": False,
                "reason": "Phát hiện thông điệp chia sẻ / an ủi nhân văn (Khóa meme hài)",
                "confidence": 0.95
            }

        # =========================================================================
        # 2. CHẤM ĐIỂM NGỮ NGHĨA VECTOR (COSINE SIMILARITY VỚI TRỌNG TÂM CẢM XÚC)
        # =========================================================================
        scores = {}
        if self.vectorizer and self.class_centroids:
            s_vec = self.vectorizer.transform([t]).toarray()[0]
            v_norm = np.linalg.norm(s_vec)
            if v_norm > 0:
                s_vec = s_vec / v_norm
                for c_name, c_vec in self.class_centroids.items():
                    sim = float(np.dot(s_vec, c_vec))
                    scores[c_name] = max(0.0, sim)
        else:
            scores = {c: 0.1 for c in [
                "HELPLESS_FACEPALM_CRINGE", "CHAOS_DISASTER", "ROAST_SARCASM_ATTACK",
                "CONFUSION_WTF_INQUIRY", "EXPOSURE_BEHIND_MASK", "SHY_BLUSHING_EMBARRASSED",
                "BIG_BRAIN_LOGIC", "CHAD_RESPECT_FLEX", "HYSTERICAL_LAUGH"
            ]}

        # =========================================================================
        # 3. BỔ TRỢ ĐẶC THÙ NGỮ PHÁP & TIẾNG LÓNG VIỆT NAM (RHETORICAL BOOSTERS)
        # =========================================================================
        # Câu hỏi thắc mắc
        if "?" in text or any(q in t for q in ["sao lại", "tại sao", "vì sao", "liệu", "thế nào", "bao nhiêu", "ai biết", "ủa là sao"]):
            scores["CONFUSION_WTF_INQUIRY"] = scores.get("CONFUSION_WTF_INQUIRY", 0.0) + 0.18

        # Bất lực, cạn lời, phê phán vô ý thức
        if any(w in t for w in ["vô ý thức", "quán ăn", "công viên", "bó tay", "hết cứu", "cạn lời", "phá", "vô học", "làm ơn", "sượng trân", "người lớn"]):
            scores["HELPLESS_FACEPALM_CRINGE"] = scores.get("HELPLESS_FACEPALM_CRINGE", 0.0) + 0.22

        # Cà khịa, châm biếm, bẻ gãy bao biện
        if any(w in t for w in ["khôn như", "bao biện", "nói như đúng rồi", "bớt xàm", "câm", "nhức cái đầu", "hề hước", "đỡ quậy", "leo lên bàn"]):
            scores["ROAST_SARCASM_ATTACK"] = scores.get("ROAST_SARCASM_ATTACK", 0.0) + 0.22

        # Hiện trường hỗn loạn, tan hoang
        if any(w in t for w in ["thấy cảnh", "tan hoang", "bãi chiến trường", "toang", "đổ nát", "ác mộng", "cháy", "đổ vỡ"]):
            scores["CHAOS_DISASTER"] = scores.get("CHAOS_DISASTER", 0.0) + 0.25

        # Xấu hổ, ngượng ngùng, độn thổ
        if any(w in t for w in ["xấu hổ", "ngại ngùng", "đỏ mặt", "ngượng", "quê", "quê độ", "độn thổ", "mắc cỡ", "cringe", "rùng mình"]):
            scores["SHY_BLUSHING_EMBARRASSED"] = scores.get("SHY_BLUSHING_EMBARRASSED", 0.0) + 0.28

        # Từng trải, out trình, nể phục
        if any(w in t for w in ["từng là", "kinh nghiệm", "out trình", "10 điểm", "đẳng cấp", "bản lĩnh", "uy tín", "nể"]):
            scores["CHAD_RESPECT_FLEX"] = scores.get("CHAD_RESPECT_FLEX", 0.0) + 0.20

        # Phân tích thông minh, công nghệ, triết lý
        if any(w in t for w in ["meta.ai", "xử lý như thế nào", "logic", "phân tích", "khoa học", "nguyên lý"]):
            scores["BIG_BRAIN_LOGIC"] = scores.get("BIG_BRAIN_LOGIC", 0.0) + 0.25

        # Cười ỉa, hài hước
        if any(w in t for w in ["cười ỉa", "buồn cười vcl", "chết cười", "cười bò", "đau ruột", "hài vãi"]):
            scores["HYSTERICAL_LAUGH"] = scores.get("HYSTERICAL_LAUGH", 0.0) + 0.25

        # Chọn tình huống có điểm tương đồng cao nhất
        sorted_sits = sorted(scores.items(), key=lambda x: x[1], reverse=True)
        primary_sit = sorted_sits[0][0] if sorted_sits and sorted_sits[0][1] > 0.02 else "ROAST_SARCASM_ATTACK"
        confidence = sorted_sits[0][1] if sorted_sits else 0.5

        # =========================================================================
        # 4. ĐÁNH GIÁ CƯỜNG ĐỘ CẢM XÚC (INTENSITY: 1, 2, 3)
        # =========================================================================
        intensity_score = 1.0
        extreme_words = ["vcl", "vãi", "cực kỳ", "kinh hoàng", "nát người", "nổ não", "chết cười", "hết cứu", "đỉnh chóp", "đéo"]
        for ext in extreme_words:
            if ext in t:
                intensity_score += 1.2

        if "??" in text or "!!" in text or "!?" in text:
            intensity_score += 0.8

        emojis = re.findall(r'[😂🤣💀😱🤯🤡🔥💯]', text)
        intensity_score += min(1.5, len(emojis) * 0.6)

        if intensity_score >= 2.5:
            intensity = 3
        elif intensity_score >= 1.6:
            intensity = 2
        else:
            intensity = 1

        return {
            "primary_situation": primary_sit,
            "intensity": intensity,
            "allow_comedy": True,
            "scores": scores,
            "confidence": round(confidence, 3)
        }

    def score_text_for_meme_tiered(self, text: str, exclude_ids: Optional[set] = None) -> List[Dict[str, Any]]:
        """
        Chấm điểm từng meme trong kho dựa trên Mô hình Huấn luyện & Bộ lọc Xung đột.
        """
        eval_res = self.evaluate_situation_and_intensity(text)
        primary_sit = eval_res["primary_situation"]
        sit_intensity = eval_res["intensity"]
        allow_comedy = eval_res["allow_comedy"]
        confidence = eval_res["confidence"]

        candidates = []
        clean_text = text.lower()
        exclude_ids = exclude_ids or set()

        class_info = self.trained_classes.get(primary_sit, {})
        recommended_for_sit = class_info.get("recommended_memes", [])

        # =========================================================================
        # BỘ LỌC XUNG ĐỘT CẢM XÚC (CONFLICT HYGIENE FILTER):
        # Nghiêm cấm gán các meme lạc quẻ / nhảy nhót / vui vẻ vào tình huống bức xúc hoặc tai họa!
        # =========================================================================
        conflicted_memes_map = {
            "HELPLESS_FACEPALM_CRINGE": {
                "meme_cat_jam", "meme_trade_offer", "meme_thug_life", 
                "meme_distracted_boyfriend", "meme_popcat", "meme_buff_doge_hd"
            },
            "CHAOS_DISASTER": {
                "meme_cat_jam", "meme_trade_offer", "meme_thug_life", 
                "meme_distracted_boyfriend", "meme_peepo_shy", "meme_popcat"
            },
            "ROAST_SARCASM_ATTACK": {
                "meme_cat_jam", "meme_peepo_shy", "meme_distracted_boyfriend"
            },
            "SHY_BLUSHING_EMBARRASSED": {
                "meme_gigachad_hd", "meme_thug_life", "meme_buff_doge_hd", 
                "meme_cat_jam", "meme_batman_slapping_robin"
            },
            "CONFUSION_WTF_INQUIRY": {
                "meme_cat_jam", "meme_thug_life", "meme_buff_doge_hd"
            }
        }
        conflicted_set = conflicted_memes_map.get(primary_sit, set())

        for meme in self.memes_catalog:
            m_id = meme.get("id")
            m_sit = meme.get("situation", "GENERAL")
            m_intensity = meme.get("intensity", 1)

            if not allow_comedy and m_sit != "SERIOUS_EMPATHY":
                continue

            score = 0.0

            # Phạt cực nặng nếu meme xung đột với sắc thái cảm xúc
            if m_id in conflicted_set:
                score -= 85.0

            # Phạt nếu đã dùng meme này trong video (ưu tiên Zero Repetition)
            if m_id in exclude_ids:
                score -= 100.0

            # 1. Điểm Khớp Tuyệt Đối từ Danh Sách Huấn Luyện (Ranked Semantic Matching)
            if m_id in recommended_for_sit:
                rank_idx = recommended_for_sit.index(m_id)
                score += max(15.0, 50.0 - (rank_idx * 7.0))
            elif m_sit == primary_sit:
                score += 18.0

            # 2. Điểm từ khóa chuyên biệt khớp trực tiếp trong text
            for kw in meme.get("keywords", []):
                pattern = r'\b' + re.escape(kw) + r'\b' if len(kw) > 3 else re.escape(kw)
                if re.search(pattern, clean_text):
                    score += 8.0

            # 3. Điểm khớp Cường độ (Intensity Match)
            diff = abs(m_intensity - sit_intensity)
            if diff == 0:
                score += 8.0
            elif diff == 1:
                score += 2.0
            else:
                score -= 5.0

            if score > -40.0:
                final_score = score * (meme.get("priority", 5) / 5.0)
                candidates.append({
                    "meme": meme,
                    "score": final_score,
                    "situation": primary_sit,
                    "target_intensity": sit_intensity,
                    "confidence": confidence,
                    "eval": eval_res
                })

        candidates.sort(key=lambda x: x["score"], reverse=True)
        return candidates

    def learn_user_preference(self, text: str, chosen_meme_id: str):
        """
        HUMAN-IN-THE-LOOP CONTINUOUS LEARNING:
        Tự động ghi nhớ lựa chọn của người dùng khi chỉnh sửa trên CapCut Storyboard.
        """
        if not text or not chosen_meme_id or chosen_meme_id == "none":
            return
            
        try:
            cleaned = text.lower().strip()
            # Tìm xem meme_id thuộc class nào
            target_class = None
            for c_name, c_info in self.trained_classes.items():
                if chosen_meme_id in c_info.get("recommended_memes", []):
                    target_class = c_name
                    break
                    
            if not target_class:
                # Nếu chưa thuộc class nào, gán vào class có độ tương đồng cao nhất
                eval_res = self.evaluate_situation_and_intensity(cleaned)
                target_class = eval_res.get("primary_situation")

            if target_class and DATASET_PATH.exists():
                with open(DATASET_PATH, "r", encoding="utf-8") as f:
                    ds = json.load(f)
                c_data = ds.get("classes", {}).get(target_class, {})
                exs = c_data.get("examples", [])
                if cleaned not in [e.lower() for e in exs]:
                    exs.append(text.strip())
                    c_data["examples"] = exs
                    # Đưa meme này lên top recommended nếu chưa có
                    recs = c_data.get("recommended_memes", [])
                    if chosen_meme_id in recs:
                        recs.remove(chosen_meme_id)
                    recs.insert(0, chosen_meme_id)
                    c_data["recommended_memes"] = recs
                    
                    with open(DATASET_PATH, "w", encoding="utf-8") as f:
                        json.dump(ds, f, ensure_ascii=False, indent=2)
                    print(f"🎓 [AI Self-Learning] Đã học lựa chọn của bạn: '{text[:35]}...' ➔ {chosen_meme_id} ({target_class})")
                    self.load_or_train_semantic_model()
        except Exception as e:
            print(f"⚠️ Lỗi lưu học hỏi từ người dùng: {e}")

    def direct_memes_for_video(
        self,
        timeline_events: List[Dict[str, Any]],
        total_duration_s: float,
        target_meme_count: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """
        AI Đạo Diễn Meme v9.0 Master:
        1. PHÂN TÍCH NGỮ NGHĨA SÂU TỪNG THẺ ĐỐI THOẠI (Dense Pacing with Intelligence).
        2. BẢO ĐẢM 100% CẢM XÚC HỢP LÝ: Loại bỏ hoàn toàn meme lạc quẻ.
        3. THUẬT TOÁN TÁI SỬ DỤNG THÔNG MINH (Smart Recycling):
           - Nếu danh sách meme trong 1 nhóm bị cạn kiệt, cho phép tái sử dụng meme biểu tượng cùng nhóm (cách nhau >= 25s) thay vì ép gán một meme vô nghĩa ở nhóm khác!
        4. KÍCH THƯỚC CHUẨN ~800PX, TUYỆT ĐỐI KHÔNG CHE THẺ BÀI ĐÃ CẮT.
        5. KIỂM SOÁT ÂM THANH: Tối đa 1-2 SFX punchline đắt nhất, giãn cách >= 20s.
        """
        if not self.memes_catalog or not timeline_events:
            return []

        max_sfx_allowed = min(2, max(1, int(total_duration_s / 55.0)))
        used_meme_ids = {} # meme_id -> last_end_s
        selected_plans = []

        # BƯỚC 1: ĐIỀU PHỐI MEME CHO TỪNG THẺ ĐỐI THOẠI
        for idx, ev in enumerate(timeline_events):
            text = ev.get("text", "")
            if not text or len(text.strip()) < 2:
                continue

            # Nếu là thẻ Topic (idx == 0): chỉ chèn meme nếu có thắc mắc hỏi hoặc câu hỏi gây tò mò
            if idx == 0:
                if not any(q in text.lower() for q in ["?", "tại sao", "vì sao", "sao lại", "thế nào", "bao nhiêu", "liệu", "góc thắc mắc", "vô ý thức"]):
                    continue

            ev_start = ev.get("start_s", 0.0)
            ev_end = ev.get("end_s", ev_start + ev.get("duration_s", 3.0))
            
            # Lọc các meme bị khóa vì đã dùng gần đây (< 25s)
            currently_blocked = {
                m_id for m_id, last_time in used_meme_ids.items()
                if abs(ev_start - last_time) < 25.0
            }

            # Chấm điểm chọn candidate tốt nhất
            candidates = self.score_text_for_meme_tiered(text, exclude_ids=currently_blocked)
            
            # Nếu hết meme hợp lệ vì bị block, cho phép nới lỏng block để lấy meme tốt nhất không bị xung đột
            if not candidates or candidates[0]["score"] < 12.0:
                fallback_candidates = self.score_text_for_meme_tiered(text, exclude_ids=set())
                if fallback_candidates and fallback_candidates[0]["score"] >= 20.0:
                    candidates = fallback_candidates

            if candidates and candidates[0]["score"] >= 5.0:
                best_match = candidates[0]
                m_info = best_match["meme"]
                used_meme_ids[m_info["id"]] = ev_end

                selected_plans.append({
                    "event_idx": idx,
                    "start_s": ev_start,
                    "end_s": ev_end,
                    "card_bottom_y": ev.get("card_bottom_y", 900),
                    "meme_info": m_info,
                    "score": best_match["score"],
                    "situation": best_match["situation"],
                    "target_intensity": best_match["target_intensity"],
                    "confidence": best_match.get("confidence", 0.5),
                    "eval": best_match["eval"],
                    "text": text
                })

        # BƯỚC 2: CHỐNG SPAM ÂM THANH (CHỈ CHỌN 1-2 SFX CHO ĐIỂM CAO TRÀO ĐẮT GIÁ NHẤT)
        eligible_for_sfx = [
            p for p in selected_plans
            if p["target_intensity"] >= 2 and p["meme_info"].get("sfx")
        ]
        eligible_for_sfx.sort(key=lambda x: (x["target_intensity"], x["score"]), reverse=True)

        punchline_events_for_sfx = set()
        used_sfx_files = set()
        last_sfx_time = -999.0

        for p in eligible_for_sfx:
            if len(punchline_events_for_sfx) >= max_sfx_allowed:
                break
            sfx_rel = p["meme_info"].get("sfx")
            if not sfx_rel:
                continue
            sfx_filename = Path(sfx_rel).name
            if sfx_filename in used_sfx_files:
                continue

            ev_time = p["start_s"]
            if abs(ev_time - last_sfx_time) < 20.0:
                continue

            punchline_events_for_sfx.add(p["event_idx"])
            used_sfx_files.add(sfx_filename)
            last_sfx_time = ev_time

        # BƯỚC 3: TẠO DANH SÁCH RENDER VỚI KÍCH THƯỚC ~800PX, TUYỆT ĐỐI KHÔNG CHE THẺ BÀI ĐÃ CẮT
        final_meme_overlays = []
        for p in selected_plans:
            meme = p["meme_info"]

            # MEME CHỈ BIẾN MẤT KHI HẾT CÂU THOẠI ĐÓ (Tồn tại xuyên suốt lời thoại)
            speak_dur = max(0.5, p["end_s"] - p["start_s"])
            meme_start = p["start_s"] + (0.2 if speak_dur > 1.0 else 0.0)
            meme_end = max(meme_start + 0.8, p["end_s"])

            card_bot = p.get("card_bottom_y", 900)
            y_start = int(card_bot + 15)
            
            safe_bottom = 1850
            avail_h = max(180, safe_bottom - y_start)
            
            target_max_w = 800
            target_max_h = min(550, avail_h)
            
            img_rel = meme.get("image")
            img_path = MEMES_DIR / img_rel

            scaled_w = target_max_w
            scaled_h = target_max_h
            if img_path.exists():
                try:
                    with Image.open(img_path) as im:
                        im_w, im_h = im.size
                        ratio = min(target_max_w / max(1, im_w), target_max_h / max(1, im_h))
                        scaled_w = int(im_w * ratio)
                        scaled_h = int(im_h * ratio)
                except Exception:
                    scaled_w = target_max_w
                    scaled_h = min(450, target_max_h)

            scaled_w -= (scaled_w % 2)
            scaled_h -= (scaled_h % 2)
            if scaled_w < 100:
                scaled_w = 100
            if scaled_h < 100:
                scaled_h = 100

            x = (1080 - scaled_w) // 2
            remaining_gap = avail_h - scaled_h
            if remaining_gap > 30:
                y = y_start + min(25, remaining_gap // 3)
            else:
                y = y_start

            has_sfx = (p["event_idx"] in punchline_events_for_sfx)
            sfx_rel = meme.get("sfx") if has_sfx else None
            sfx_path = (MEMES_DIR / sfx_rel) if sfx_rel else None
            p["sfx_rel"] = sfx_rel

            if img_path.exists():
                final_meme_overlays.append({
                    "meme_id": meme["id"],
                    "name": meme["name"],
                    "situation": p["situation"],
                    "intensity": p["target_intensity"],
                    "image_path": img_path,
                    "sfx_path": sfx_path if (sfx_path and sfx_path.exists()) else None,
                    "x": x,
                    "y": y,
                    "width": scaled_w,
                    "height": scaled_h,
                    "start_s": round(meme_start, 2),
                    "end_s": round(meme_end, 2),
                    "meme_info": meme
                })

        print(f"\n🧠 [AI Meme Director v9.0] Đã điều phối thông minh {len(final_meme_overlays)}/{len(timeline_events)} Meme ngữ cảnh:")
        for idx, mo in enumerate(final_meme_overlays, 1):
            sfx_indicator = "🔊 Co SFX" if mo.get("sfx_path") else "🔇 Visual Only"
            print(f"   [{idx}] {mo['start_s']}s -> {mo['end_s']}s | {mo['name']} ({mo['meme_id']}) | {mo['situation']} | {sfx_indicator}")

        return final_meme_overlays
