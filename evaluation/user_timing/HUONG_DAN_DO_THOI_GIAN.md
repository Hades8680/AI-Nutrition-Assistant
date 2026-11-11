# Đo thời gian ghi 1 món vào nhật ký ăn uống

Mục tiêu: so sánh **tự làm tay** với **dùng extension** khi muốn ghi một món thấy trên web vào nhật ký calo.

## Chuẩn bị
- 3–5 người thử, mỗi người làm 2 món (chọn từ `../data/recipe_urls.json`, ví dụ `bbc-04`, `cp-03`).
- Chạy Macros Calculator (:8001 / :5173), AI backend (:8000), nạp extension vào Chrome, tạo sẵn tài khoản.
- Mỗi người làm **cả hai cách** với cùng một món, đổi thứ tự giữa các người (người 1 làm A trước, người 2 làm B trước…) để bớt thiên lệch.

## Hai cách cần bấm giờ
Bấm giờ từ lúc **đang đứng ở trang công thức** đến lúc **món đã xuất hiện trong nhật ký hôm nay** của Macros Calculator.

| Cách | Thao tác |
|---|---|
| **A – Tay** | Mở Macros Calculator → Ghi bữa ăn → tự tra calo/protein/carb/fat từng nguyên liệu (Google, thư viện thức ăn) → cộng lại, chia khẩu phần → nhập số → Lưu |
| **B – Extension** | Mở popup extension → chọn món (nếu trang có nhiều món) → chỉnh khẩu phần → bấm "Ghi vào bữa ăn" |

Ghi thêm số lần bấm chuột/gõ phím (đếm thô) và ghi chú nếu người thử bị kẹt.

## Ghi kết quả
Điền vào `ket_qua_do_thoi_gian.csv` (mỗi dòng = 1 người × 1 món × 1 cách), rồi chạy:

```bash
python evaluation/user_timing/tong_hop_thoi_gian.py
```

Script in ra thời gian trung bình mỗi cách và % thời gian tiết kiệm được.
