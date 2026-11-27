"""
HỆ THỐNG HUẤN LUYỆN TRÍ TUỆ NHẬN DIỆN NGỮ CẢNH & ĐIỀU PHỐI MEME TỰ ĐỘNG
(Context-Aware Semantic Meme Intelligence Training Engine v9.0)

Mục tiêu:
1. Huấn luyện mô hình hiểu sâu ngữ cảnh hội thoại mạng xã hội tiếng Việt (Threads, TikTok, FB, Reddit).
2. Xóa bỏ hoàn toàn tình trạng chèn meme ngẫu nhiên, vớ vẩn hoặc sai lệch cảm xúc.
3. Nhận diện chuẩn xác 9 Sắc thái Ngữ cảnh (Vibes):
   - HELPLESS_FACEPALM_CRINGE (Bất lực, cạn lời trước vô ý thức)
   - CHAOS_DISASTER (Hiện trường hỗn loạn, tan hoang, toang)
   - ROAST_SARCASM_ATTACK (Cà khịa, châm biếm, bẻ gãy lập luận)
   - CONFUSION_WTF_INQUIRY (Hỏi chấm, ngơ ngác, hoang mang)
   - EXPOSURE_BEHIND_MASK (Bóc phốt, giả vờ ngây thơ, trúng tim đen)
   - SHY_BLUSHING_EMBARRASSED (Xấu hổ, ngượng ngùng, e thẹn, độn thổ)
   - BIG_BRAIN_LOGIC (Phân tích thông thái, mẹo vặt, triết lý)
   - CHAD_RESPECT_FLEX (Bản lĩnh, out trình, từng trải, nể phục)
   - HYSTERICAL_LAUGH (Cười bò, cười sặc nước, hề hước đỉnh điểm)
"""

import json
import re
import numpy as np
from pathlib import Path
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

BASE_DIR = Path(__file__).resolve().parent
MEMES_DIR = BASE_DIR / "assets" / "memes"
DATASET_PATH = BASE_DIR / "meme_training_dataset.json"
MANIFEST_PATH = MEMES_DIR / "manifest.json"
MODEL_OUTPUT_PATH = MEMES_DIR / "trained_meme_model.json"
KB_PATH = MEMES_DIR / "ai_knowledge_base.json"

def clean_vietnamese_text(text: str) -> str:
    t = text.lower().strip()
    # Chuẩn hóa khoảng trắng và dấu câu
    t = re.sub(r'[\r\n\t]+', ' ', t)
    t = re.sub(r'\s+', ' ', t)
    return t

def train_meme_classifier():
    print("🚀 Bắt đầu quá trình huấn luyện AI Nhận diện Ngữ cảnh & Đạo diễn Meme...")
    
    if not DATASET_PATH.exists():
        raise FileNotFoundError(f"Không tìm thấy dataset huấn luyện tại: {DATASET_PATH}")
        
    with open(DATASET_PATH, "r", encoding="utf-8") as f:
        dataset = json.load(f)
        
    classes = dataset.get("classes", {})
    all_texts = []
    all_labels = []
    class_names = list(classes.keys())
    
    for c_name, c_info in classes.items():
        for ex in c_info.get("examples", []):
            cleaned = clean_vietnamese_text(ex)
            if cleaned:
                all_texts.append(cleaned)
                all_labels.append(c_name)
                
    print(f"📊 Đã nạp {len(all_texts)} mẫu câu huấn luyện trên {len(class_names)} nhóm ngữ cảnh cảm xúc.")
    
    # 1. Huấn luyện Vectorizer N-gram (1-3) với Sublinear TF
    vectorizer = TfidfVectorizer(
        ngram_range=(1, 3),
        sublinear_tf=True,
        min_df=1,
        token_pattern=r'(?u)\b\w+\b'
    )
    X = vectorizer.fit_transform(all_texts)
    
    # 2. Xây dựng Trọng tâm Ngữ nghĩa (Centroids) cho từng nhóm cảm xúc
    centroids = {}
    for c_name in class_names:
        indices = [i for i, lbl in enumerate(all_labels) if lbl == c_name]
        if indices:
            class_vecs = X[indices].toarray()
            centroid_vec = np.mean(class_vecs, axis=0)
            norm = np.linalg.norm(centroid_vec)
            if norm > 0:
                centroid_vec = centroid_vec / norm
            centroids[c_name] = centroid_vec.tolist()
            
    # 3. Đánh giá kiểm thử chéo độ chính xác nội bộ (Self-Evaluation Accuracy)
    correct = 0
    feature_names = vectorizer.get_feature_names_out()
    
    for i, (text, true_lbl) in enumerate(zip(all_texts, all_labels)):
        vec = vectorizer.transform([text]).toarray()[0]
        v_norm = np.linalg.norm(vec)
        if v_norm > 0:
            vec = vec / v_norm
            
        best_c = None
        best_sim = -1.0
        for c_name, c_vec_list in centroids.items():
            sim = np.dot(vec, np.array(c_vec_list))
            if sim > best_sim:
                best_sim = sim
                best_c = c_name
                
        if best_c == true_lbl:
            correct += 1
            
    acc = (correct / len(all_texts)) * 100.0
    print(f"🎯 Độ chính xác khớp ngữ cảnh trên tập huấn luyện: {acc:.2f}% ({correct}/{len(all_texts)})")
    
    # 4. Xuất trọng số mô hình đã huấn luyện sang trained_meme_model.json
    model_data = {
        "version": "9.0-DeepContext-TFIDF",
        "vocabulary": vectorizer.vocabulary_,
        "idf": vectorizer.idf_.tolist(),
        "classes": class_names,
        "centroids": centroids,
        "class_metadata": {
            c_name: {
                "description": c_info.get("description", ""),
                "recommended_memes": c_info.get("recommended_memes", [])
            }
            for c_name, c_info in classes.items()
        }
    }
    
    with open(MODEL_OUTPUT_PATH, "w", encoding="utf-8") as f:
        json.dump(model_data, f, ensure_ascii=False)
        
    print(f"💾 Đã lưu mô hình huấn luyện sang: {MODEL_OUTPUT_PATH} ({MODEL_OUTPUT_PATH.stat().st_size / 1024:.1f} KB)")
    
    # 5. Đồng bộ cấu trúc tri thức sang ai_knowledge_base.json
    if KB_PATH.exists():
        with open(KB_PATH, "r", encoding="utf-8") as f:
            kb_data = json.load(f)
            
        kb_data["version"] = "9.0 Trained DeepContext Edition"
        kb_data["trained_classes"] = class_names
        
        # Cập nhật danh sách recommended_memes trong situations của KB
        sits = kb_data.get("situations", {})
        for c_name, c_info in classes.items():
            if c_name in sits:
                sits[c_name]["recommended_memes"] = c_info.get("recommended_memes", [])
                sits[c_name]["training_examples_count"] = len(c_info.get("examples", []))
                
        with open(KB_PATH, "w", encoding="utf-8") as f:
            json.dump(kb_data, f, ensure_ascii=False, indent=2)
        print("🧠 Đã đồng bộ tri thức sâu vào ai_knowledge_base.json!")

    # 6. Kiểm thử tự động trên kịch bản thực tế của người dùng
    print("\n🔍 ĐANG CHẠY TEST BENCHMARK TRÊN TOÀN BỘ 14 CÂU HỘI THOẠI CỦA NGƯỜI DÙNG:")
    test_user_script = [
        "Trẻ con giờ vô ý thức v hả cm oi? T...",
        "Phải nói là ng giám hộ vô ý thức...",
        "Người quản là 1, mấy bé dỡn không ý...",
        "do người lớn không lên tiếng nhắc n...",
        "Tui thấy bầy ng mới nhắc qua loa th...",
        "Hay bạn muốn mỗi bé ôm điện thoại c...",
        "Nhưng cũng đell được để con nó phá ...",
        "Cho nó câm điện thoại cho đỡ nhức c...",
        "quán ăn chứ có phải công viên đéo đ...",
        "meta.ai trường hợp này phải xử lý n...",
        "nhân viên vô thấy cảnh...",
        "khó mà tránh khỏi, nó hiếu động á...",
        "Vô ý thức chứ hiếu động gì...",
        "tao từng là nvien trong hoàn cảnh n..."
    ]
    
    for idx, sentence in enumerate(test_user_script, 1):
        s_clean = clean_vietnamese_text(sentence)
        s_vec = vectorizer.transform([s_clean]).toarray()[0]
        v_norm = np.linalg.norm(s_vec)
        if v_norm > 0:
            s_vec = s_vec / v_norm
            
        ranked_sits = []
        for c_name, c_vec_list in centroids.items():
            sim = float(np.dot(s_vec, np.array(c_vec_list)))
            ranked_sits.append((c_name, sim))
            
        ranked_sits.sort(key=lambda x: x[1], reverse=True)
        top_sit, top_sim = ranked_sits[0]
        recs = classes.get(top_sit, {}).get("recommended_memes", [])
        chosen_meme = recs[0] if recs else "none"
        
        print(f"[{idx}] '{sentence}'")
        print(f"    ➔ Ngữ cảnh nhận diện: {top_sit} (Độ tự tin: {top_sim:.3f})")
        print(f"    ➔ Meme xuất sắc: {chosen_meme} (Top đề xuất: {', '.join(recs[:3])})\n")

if __name__ == "__main__":
    train_meme_classifier()
