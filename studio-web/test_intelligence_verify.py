# -*- coding: utf-8 -*-
import sys
from pathlib import Path

sys.path.append(r"E:\VIDEO AI\studio-web")
from meme_director import AIMemeDirector

d = AIMemeDirector()
events = [
    {"start_s": 0.0, "duration_s": 4.0, "text": "nhân viên vô thấy cảnh phòng tan hoang xới tung đồ lên", "card_bottom_y": 1050},
    {"start_s": 5.0, "duration_s": 4.0, "text": "quán ăn lịch sự chứ có phải công viên đâu trời", "card_bottom_y": 1050},
    {"start_s": 10.0, "duration_s": 4.0, "text": "Trẻ con giờ vô ý thức vậy hả cm oi?", "card_bottom_y": 1050},
    {"start_s": 15.0, "duration_s": 4.0, "text": "meta.ai xử lý ca khó này sao", "card_bottom_y": 1050},
    {"start_s": 20.0, "duration_s": 4.0, "text": "nhìn mà tôi chỉ muốn độn thổ giấu mặt đi", "card_bottom_y": 1050}
]

res = d.direct_memes(events, 25.0)

print("\n=== KẾT QUẢ PHÂN PHỐI MEME THỰC TẾ ===")
for r in res:
    print(f"[{r['start_s']}s - {r['end_s']}s] Meme: {r['name']} | Nhóm cảm xúc: {r['situation']}")
