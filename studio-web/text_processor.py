"""
Context-Aware Vietnamese Text Normalizer & Slang Decoder for Threads
Giải mã từ viết tắt, tiếng lóng mạng xã hội tiếng Việt dựa trên ngữ cảnh và chuẩn hóa phát âm cho AI Voice.

QUY TẮC CỐT LÕI:
1. Giải mã chính xác các từ viết tắt phổ biến theo ngữ cảnh.
2. Làm sạch các ký tự icon cảm xúc gây lỗi đọc (=))), :))), <3, @@, vv).
3. NẾU KHÔNG THỂ DỊCH CHẮC CHẮN 100% -> PHẢI GIỮ NGUYÊN NỘI DUNG GỐC, TUYỆT ĐỐI KHÔNG TỰ BỊA ĐẶT NỘI DUNG.
"""

import re
from typing import Dict, Tuple

# Từ điển viết tắt cố định (xác suất chính xác 100% trong văn cảnh Threads)
EXACT_REPLACEMENTS = {
    # Đại từ & xưng hô
    r"\bmn\b": "mọi người",
    r"\bae\b": "anh em",
    r"\bny\b": "người yêu",
    r"\bchủ thớt\b": "chủ thớt",
    r"\bthớt\b": "chủ thớt",
    
    # Phó từ & liên từ
    r"\bđc\b": "được",
    r"\bdc\b": "được",
    r"\bko\b": "không",
    r"\bk\b": "không",
    r"\bkhum\b": "không",
    r"\bhông\b": "không",
    r"\bhem\b": "không",
    r"\bhong\b": "không",
    r"\bkp\b": "không phải",
    r"\bkhong phai\b": "không phải",
    r"\bhong phai\b": "không phải",
    r"\bnhg\b": "nhưng",
    r"\bnhma\b": "nhưng mà",
    r"\bcx\b": "cũng",
    r"\bvs\b": "với",
    r"\bv/s\b": "với",
    r"\br\b": "rồi",
    r"\brùi\b": "rồi",
    r"\bròi\b": "rồi",
    r"\bth\b": "thôi",
    r"\bthui\b": "thôi",
    r"\bthoai\b": "thôi",
    r"\bđag\b": "đang",
    r"\bdang\b": "đang",
    r"\bj\b": "gì",
    r"\bji\b": "gì",
    r"\bz\b": "vậy",
    r"\bzậy\b": "vậy",
    r"\bzay\b": "vậy",
    r"\bvậy nè\b": "vậy nè",
    r"\bhqua\b": "hôm qua",
    r"\bhnay\b": "hôm nay",
    r"\bngmai\b": "ngày mai",
    r"\btl\b": "trả lời",
    r"\btlời\b": "trả lời",
    r"\bqtam\b": "quan tâm",
    r"\bch\b": "chưa",
    r"\bbh\b": "bây giờ",
    r"\bbjo\b": "bây giờ",
    r"\bnow\b": "bây giờ",
    r"\bcty\b": "công ty",
    r"\bđt\b": "điện thoại",
    r"\bđthoai\b": "điện thoại",
    r"\bsđt\b": "số điện thoại",
    r"\bbs\b": "bác sĩ",
    r"\bnv\b": "nhân viên",
    r"\btp\b": "thành phố",
    r"\bhn\b": "Hà Nội",
    r"\bhcm\b": "Hồ Chí Minh",
    r"\bsg\b": "Sài Gòn",
    r"\bok\b": "ô kê",
    r"\boke\b": "ô kê",
    r"\bokela\b": "ô kê la",
}

def clean_emoticons(text: str) -> str:
    """Loại bỏ các ký hiệu cảm xúc, dấu ngoặc và chuẩn hóa số teencode (5OOk -> 500k)."""
    # Chuyển đổi số teencode chứa chữ O hoa/thường: 5OOk -> 500k, 1OOk -> 100k
    text = re.sub(r"\b(\d+)[oO]{2}[kK]\b", r"\g<1>00k", text)
    text = re.sub(r"\b(\d+)[oO][kK]\b", r"\g<1>0k", text)
    
    # Xóa =))), :))), :((, ^^, @@, :v, :D, vv.
    text = re.sub(r"[:=;xX][\)\(\]\[\}\{DdoOpP/\\]+", "", text)
    text = re.sub(r"[\)\(]{2,}", "", text) # loại bỏ ngoặc đơn lặp lại
    text = re.sub(r"\^{2,}", "", text)     # loại bỏ ^^
    text = re.sub(r"@{2,}", "", text)     # loại bỏ @@
    # Xóa ký hiệu trái tim và icon
    text = re.sub(r"<3+", "", text)       # loại bỏ <3
    
    # Chuẩn hóa đơn vị đo lường và vận tốc trước khi xóa ký tự gạch chéo
    text = re.sub(r"\b(\d+)\s*km/h\b", r"\g<1> ki-lô-mét trên giờ", text, flags=re.IGNORECASE)
    text = re.sub(r"\b(\d+)\s*km/g\b", r"\g<1> ki-lô-mét trên giờ", text, flags=re.IGNORECASE)
    text = re.sub(r"\bkm/h\b", "ki-lô-mét trên giờ", text, flags=re.IGNORECASE)
    text = re.sub(r"\b(\d+)\s*m/s\b", r"\g<1> mét trên giây", text, flags=re.IGNORECASE)
    text = re.sub(r"\bm/s\b", "mét trên giây", text, flags=re.IGNORECASE)
    text = re.sub(r"\b(\d+)\s*km\b", r"\g<1> ki-lô-mét", text, flags=re.IGNORECASE)
    text = re.sub(r"\b(\d+)\s*cm\b", r"\g<1> xăng-ti-mét", text, flags=re.IGNORECASE)
    text = re.sub(r"\b(\d+)\s*mm\b", r"\g<1> mi-li-mét", text, flags=re.IGNORECASE)
    text = re.sub(r"\b(\d+)\s*kg\b", r"\g<1> ki-lô-gam", text, flags=re.IGNORECASE)

    # Loại bỏ dấu ngoặc đơn, ngoặc vuông và các ký tự SSML/XML phá vỡ Edge-TTS
    text = re.sub(r"[\(\)\[\]\{\}]", " ", text)
    text = text.replace("&", " và ")
    text = text.replace("<", " ").replace(">", " ")
    text = text.replace('"', ' ').replace("'", ' ').replace("`", " ")
    text = text.replace("|", " ").replace("~", " ").replace("*", " ")
    
    # Xử lý gạch chéo giữa 2 từ (thích/ghét -> thích hoặc ghét)
    text = re.sub(r"(\w+)/(\w+)", r"\1 hoặc \2", text)
    text = text.replace("/", " ")
    
    # Xóa ký hiệu phân trang Threads như 1/2, 2/2, 1/3
    text = re.sub(r"\b\d+/\d+\b", "", text)

    # Xóa nút và nhãn giao diện rác nếu còn sót
    text = re.sub(r"\b(Tác giả|Author|Hiển thị câu trả lời|Xem bản dịch|Xem thêm)\b", "", text, flags=re.IGNORECASE)
    
    # Xóa thời gian giờ:phút (đồng hồ điện thoại chụp lại: 22:39, 20:55)
    text = re.sub(r"\b\d{1,2}:\d{2}\b", "", text)
    
    # Xóa các định dạng thời gian Threads còn sót ở đầu hoặc cuối câu (e.g. '6 giờ', '21/2/26')
    text = re.sub(r"^[a-zA-Z0-9._]+\s+\d+\s*(giờ|phút|ngày|thg|tháng|h|m|d)\b", "", text, flags=re.IGNORECASE)
    text = re.sub(r"\b\d+\s*(giờ|phút|giây|thg\s*\d+|tháng\s*\d+)\b", "", text, flags=re.IGNORECASE)
    text = re.sub(r"\b\d{1,2}/\d{1,2}(/\d{2,4})?\b", "", text)
    
    # Xóa số đếm like/share đơn độc ở cuối câu (e.g. '330', '11,3K', 'Q 3')
    text = re.sub(r"\s+[qQcCbBgG@]?\s*\d+[,.]?\d*[kKmM]?$", "", text)
    
    # Xóa dấu chấm than hoặc hỏi thừa: ví dụ "???" -> "?"
    text = re.sub(r"\?{2,}", "?", text)
    text = re.sub(r"!{2,}", "!", text)
    text = re.sub(r"\.{4,}", "...", text)
    
    # Làm gọn khoảng trắng
    text = re.sub(r"\s+", " ", text).strip()
    return text

def resolve_contextual_pronouns(text: str) -> str:
    """Xử lý từ 'b', 'm', 't' dựa theo ngữ cảnh cụ thể."""
    
    # 1. Xử lý từ 'b':
    # Hầu hết trên Threads 'b' là 'bạn'. Ví dụ: "của b", "cho b", "b nào", "mấy b", "b có"
    text = re.sub(r"\bcủa b\b", "của bạn", text, flags=re.IGNORECASE)
    text = re.sub(r"\bcho b\b", "cho bạn", text, flags=re.IGNORECASE)
    text = re.sub(r"\bvới b\b", "với bạn", text, flags=re.IGNORECASE)
    text = re.sub(r"\bmấy b\b", "mấy bạn", text, flags=re.IGNORECASE)
    text = re.sub(r"\bcác b\b", "các bạn", text, flags=re.IGNORECASE)
    text = re.sub(r"\bb nào\b", "bạn nào", text, flags=re.IGNORECASE)
    text = re.sub(r"\bb có\b", "bạn có", text, flags=re.IGNORECASE)
    text = re.sub(r"\bb nên\b", "bạn nên", text, flags=re.IGNORECASE)
    text = re.sub(r"\bb ơi\b", "bạn ơi", text, flags=re.IGNORECASE)
    text = re.sub(r"\bb đi\b", "bạn đi", text, flags=re.IGNORECASE)
    text = re.sub(r"\bb làm\b", "bạn làm", text, flags=re.IGNORECASE)
    text = re.sub(r"\bb\b", "bạn", text, flags=re.IGNORECASE) # nếu đứng riêng một mình
    
    # 2. Xử lý từ 'm' (mày hay mình):
    # Nếu trong câu có 'tao', 'mày' -> 'm' chắc chắn là 'mày'
    has_tao = bool(re.search(r"\b(tao|t|chúng tao)\b", text, re.IGNORECASE))
    if has_tao:
        text = re.sub(r"\bm\b", "mày", text, flags=re.IGNORECASE)
        text = re.sub(r"\bt\b", "tao", text, flags=re.IGNORECASE)
    else:
        # Nếu là câu độc thoại / tâm sự: ví dụ "m cảm thấy", "m nghĩ"
        text = re.sub(r"\bm nghĩ\b", "mình nghĩ", text, flags=re.IGNORECASE)
        text = re.sub(r"\bm thấy\b", "mình thấy", text, flags=re.IGNORECASE)
        text = re.sub(r"\bm tự\b", "mình tự", text, flags=re.IGNORECASE)
        text = re.sub(r"\bvới m\b", "với mình", text, flags=re.IGNORECASE)
        text = re.sub(r"\bcủa m\b", "của mình", text, flags=re.IGNORECASE)
        # Nếu chưa rõ hẳn thì giữ nguyên hoặc dịch mày nếu có từ ngữ thân mật
        text = re.sub(r"\bm\b", "mình", text, flags=re.IGNORECASE)

    return text

def expand_units_and_symbols(text: str) -> str:
    """Chuẩn hóa các đơn vị đo lường, vận tốc và ký hiệu trước khi xử lý viết tắt/đại từ."""
    text = re.sub(r"\b(\d+)\s*km/h\b", r"\g<1> ki-lô-mét trên giờ", text, flags=re.IGNORECASE)
    text = re.sub(r"\b(\d+)\s*km/g\b", r"\g<1> ki-lô-mét trên giờ", text, flags=re.IGNORECASE)
    text = re.sub(r"\bkm/h\b", "ki-lô-mét trên giờ", text, flags=re.IGNORECASE)
    text = re.sub(r"\b(\d+)\s*m/s\b", r"\g<1> mét trên giây", text, flags=re.IGNORECASE)
    text = re.sub(r"\bm/s\b", "mét trên giây", text, flags=re.IGNORECASE)
    text = re.sub(r"\b(\d+)\s*km\b", r"\g<1> ki-lô-mét", text, flags=re.IGNORECASE)
    text = re.sub(r"\b(\d+)\s*cm\b", r"\g<1> xăng-ti-mét", text, flags=re.IGNORECASE)
    text = re.sub(r"\b(\d+)\s*mm\b", r"\g<1> mi-li-mét", text, flags=re.IGNORECASE)
    text = re.sub(r"\b(\d+)\s*kg\b", r"\g<1> ki-lô-gam", text, flags=re.IGNORECASE)
    text = re.sub(r"\b(\d+)\s*m\b", r"\g<1> mét", text, flags=re.IGNORECASE)
    return text

def normalize_threads_text(raw_text: str) -> str:
    """
    Hàm chuẩn hóa tổng thể:
    - Chuẩn hóa đơn vị đo lường, vận tốc (km/h, m/s, m, kg...)
    - Xử lý đại từ theo ngữ cảnh
    - Thay thế các từ viết tắt phổ biến
    - Loại bỏ emoticon & dọn dẹp ký tự thừa
    """
    if not raw_text:
        return ""
        
    text = raw_text.strip()
    
    # Bước 1: Chuẩn hóa đơn vị đo lường & vận tốc trước để tránh bị đại từ 'm' (mày/mình) bắt nhầm
    text = expand_units_and_symbols(text)
    
    # Bước 2: Xử lý đại từ ngữ cảnh
    text = resolve_contextual_pronouns(text)
    
    # Bước 3: Thay thế từ viết tắt cố định
    for pattern, replacement in EXACT_REPLACEMENTS.items():
        text = re.sub(pattern, replacement, text, flags=re.IGNORECASE)
        
    # Bước 4: Dọn dẹp emoticon & icon thừa
    text = clean_emoticons(text)
    
    # Bước 4: Chuẩn hóa khoảng trắng & dấu câu
    text = re.sub(r"\s+", " ", text)
    text = re.sub(r"\s+([,.\?!;:])", r"\1", text).strip()
    
    # Bước 5: Kiểm tra xem có chứa chữ cái hoặc chữ số để phát âm không
    if not re.search(r"[\w\d]", text):
        return ""
    
    return text

if __name__ == "__main__":
    test_cases = [
        "Topic: những kiến thức nhỏ giúp cuộc sống của b tốt lên 1 chút or nhiều chút 1/2 =)))",
        "mn ơi, nếu các mom bị say xe thì k nên nhìn đt nha, vs lại nên nhìn ra ngoài đường @@",
        "tao bảo m rùi mà m ko nghe, bh thì khổ chưa :(((",
        "bác sĩ bảo cty bh nghỉ hn và hcm rùi nha ae",
        "Mã chuyến bay VJ123 lúc 9h sáng k đổi nha b"
    ]
    print("KIỂM TRA CHUẨN HÓA:")
    for tc in test_cases:
        res = normalize_threads_text(tc)
        print(f"GỐC : {tc}")
        print(f"DỊCH: {res}")
        print("-" * 50)
