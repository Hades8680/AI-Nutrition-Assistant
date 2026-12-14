# Kịch bản demo Extension – AI Nutrition Assistant v1.4.0

Chỉ thao tác và kết quả cần thấy. Không giải thích. Tổng ~6 phút.
Chỉ gồm chức năng đã đạt trong `extension/tests/TEST_RESULTS.md` (195/195 case đạt sau khi sửa lỗi).

## Chuẩn bị (trước giờ demo)
1. Chạy `start_all.bat` (Macros :8001, Macros FE :5173, AI :8000). Kiểm tra `http://localhost:8000/health`.
2. `chrome://extensions` → Load unpacked → `extension/` → ghim icon.
3. Đăng ký sẵn **TK-A** (dị ứng tôm/cua, gout, không ăn cay, mục tiêu giảm cân) và **TK-B** (hồ sơ trống). **Lưu hồ sơ xong trước khi demo ≥ 1 phút** (cache hồ sơ backend ~30 giây).
4. Mở sẵn tab: `demo/sample_recipe_page.html` (P3), một trang công thức có tôm/sa tế (P7), `localhost:5173` (đã đăng nhập TK-A).
5. Extension ở trạng thái đã đăng xuất.

## Các bước

| # | Thao tác | Kết quả cần thấy |
|---|---|---|
| 1 | Bấm icon → nhập TK-A → **Đăng Nhập** | Vào màn chính, hiện email |
| 2 | Bấm **⚙️ Hồ sơ** → đóng ✕ | Hồ sơ đầy đủ, mục tiêu giảm cân |
| 3 | Sang tab P3 → mở popup | Tên món, nguyên liệu, khẩu phần; badge trên icon |
| 4 | Bấm **+** ở khẩu phần | Calo/macro đổi theo |
| 5 | Chỉ vào gauge điểm | Điểm 0–100 + nhãn mức |
| 6 | Cuộn xuống | Macro cards, % calo ngày, đoạn AI giải thích tiếng Việt |
| 7 | Sang tab P7 → mở popup | Banner cảnh báo; nguyên liệu nguy hiểm được tô sáng trên trang |
| 8 | Bấm **💡 Xem giải pháp thay thế an toàn** → **🔎 Tìm nguyên liệu thay thế** | Danh sách nguyên liệu thay thế + danh sách đi chợ |
| 9 | Bấm **📋 Sao chép** | Báo đã sao chép (dán vào Notepad để chứng minh) |
| 10 | Chọn bữa (Trưa) → ghi bữa ăn | Thông báo thành công |
| 11 | Sang `localhost:5173` → Dashboard | Bữa ăn vừa ghi xuất hiện |
| 12 | Quay lại popup → **📜 Lịch sử** | Danh sách món đã phân tích |
| 13 | **🗂️ Dữ liệu** → xuất **JSON** hoặc **CSV** từ Lịch sử | Tải file; mở CSV, tiếng Việt không lỗi |
| 14 | Bôi đen đoạn nguyên liệu → chuột phải → **🥗 Phân tích dinh dưỡng với AI Nutrition** | Mở side panel với kết quả |
| 15 | **⚙️ Hồ sơ → Đăng Xuất**, đăng nhập **TK-B**, mở lại P7 | Không còn cảnh báo / tô sáng |

## Bản 3 phút
Bước 1, 3, 5, 7, 8, 10, 11.

## Tránh khi demo
- Không xuất CSV mục **Bữa ăn** (BUG-16: thiếu BOM UTF-8, Excel có thể lỗi chữ). Xuất từ **Lịch sử**.
- Không sửa dị ứng rồi phân tích ngay trên màn chiếu; thiết lập hồ sơ từ trước.
- Không thử trang web lạ chưa kiểm; chỉ dùng P3, P7 và `bbcgoodfood.com` (đã quét đúng).

## Dự phòng
- Nhấn **🔄 Thử Quét Lại** hoặc **🧪 Xem Món Mẫu (Demo)** nếu không nhận diện được công thức.
- AI/Gemini lỗi: vẫn có bản giải thích dự phòng, số liệu không đổi.
- Hỏng hẳn: `python demo/demo_scenario.py` hoặc video quay sẵn.
