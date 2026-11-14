# Hướng dẫn demo đánh giá cho thầy (5 phút)

Mở terminal ở thư mục `AI-Nutrition-Assistant` (không phải `evaluation`). Cần máy có Internet.

Lưu ý PowerShell: đường dẫn tương đối phải có `.\` ở đầu, ví dụ `.\backend\.venv\Scripts\python.exe ...`
và `.\evaluation\chay_danh_gia.bat`. Trong cmd thì không cần `.\`. Lỗi "The module 'backend' could not be
loaded" nghĩa là thiếu `.\` hoặc đang đứng sai thư mục.

## 1. Nói trước: "đánh giá" gồm những gì

| Loại | File | Đo gì |
|---|---|---|
| Test đơn vị extension | `extension/tests/*.test.js` (146 test) | Logic từng module chạy đúng |
| Đo trên trang thật | `evaluation/eval_live.py` | Extension thật mở 29 trang công thức thật: có nhận ra công thức, bóc đủ nguyên liệu, tên, khẩu phần, widget, thời gian quét |
| Chạy tất cả + báo cáo | `evaluation/run_all.py` (hoặc `chay_danh_gia.bat`) | Gộp hai phần trên, so với mục tiêu |
| Dữ liệu vào | `evaluation/data/recipe_urls.json` (29 URL), `reference.json` (đáp án từ Schema.org của trang) | |

## 2. Demo nhanh (~20 giây): có cửa sổ trình duyệt hiện ra

```bash
backend\.venv\Scripts\python.exe evaluation\eval_live.py --headed --ids bbc-01,toh-01,dmx-01 --delay 1
```

Thầy sẽ thấy Chromium tự mở 3 trang thật, extension quét, rồi in bảng tổng hợp. Nhược điểm:
lệnh này **ghi đè** `results/` bằng kết quả 3 trang; sau demo hãy chạy lại bước 3 để có đủ 29 trang.

## 3. Chạy đầy đủ (~2 phút)

```bash
evaluation\chay_danh_gia.bat
```

Đợi đến dòng "Press any key". Mở `evaluation\results\BAO_CAO_TU_DONG.md` để cho thầy xem bảng tổng hợp.
Không có mạng: thêm `--skip-live` (chỉ chạy 146 test đơn vị).

## 4. Kết quả đã có sẵn (nếu thầy không muốn đợi)

- `evaluation/results/BAO_CAO_TU_DONG.md`: bảng tổng hợp so với mục tiêu.
- `evaluation/results/live_extension.csv`: từng trang một (tên món, số nguyên liệu, nguồn bóc, thời gian quét).
- `BAO_CAO_TIEU_CHI_DANH_GIA.md`: báo cáo số liệu đầy đủ, kèm bảng "số liệu nào do script nào ra".

## 5. Số liệu để trả lời

| Chỉ số | Mục tiêu | Kết quả |
|---|---|---|
| Test extension | 100% | 146/146 |
| Nhận ra công thức trên 29 trang thật | ≥ 85% | 29/29 (100%) |
| Bóc đủ tên + nguyên liệu | ≥ 85% | 29/29 (100%) |
| Tên món đúng / khẩu phần đúng | — | 96,6% / 96,4% |
| Widget nổi được chèn | — | 100% |
| Thời gian quét của extension p95 | — | ~0,05–0,3 s |
| Độ phủ unit test (dòng / nhánh / hàm) | — | 95,1% / 88,4% / 84,2% |
| Ổn định (3 lần quét giống nhau) | 100% | 29/29 |
| Lỗi JavaScript của extension | 0 | 0 |
| Đọc được khi gỡ Schema.org (buộc đọc DOM) | ≥ 85% | 29/29 (lần đo đầu 22/29, đã sửa) |

## 6. Thầy có thể hỏi

- **"Đáp án lấy ở đâu?"** Từ dữ liệu Schema.org của chính trang. Hạn chế: extension cũng đọc Schema.org ở nhánh `json-ld`, nên chỉ số này không chứng minh đọc được trang không có cấu trúc (đã ghi trong báo cáo).
- **"Đã tìm ra lỗi gì nhờ đo trên trang thật?"** Món Taste of Home "2 potpies (8 servings each)" bị đọc thành 2 khẩu phần (đúng là 16); đã sửa (`yield_parser.js`) và có test.
- **"Còn gì chưa đo?"** Test thủ công trong Chrome (196 case, `extension/tests/TEST_RESULTS.md`), thời gian ghi nhật ký với người thật. Lỗi đã tìm ra và sửa nhờ gỡ Schema.org: extension từng chỉ đọc được 22/29 trang (Taste of Home, Simply Recipes, Love & Lemons) vì bộ lọc chỉ biết đơn vị tiếng Việt; nay đọc được 29/29, nhưng mới thử trên 6 nguồn.
- **Lỗi "No module named playwright":** chạy `backend\.venv\Scripts\python.exe -m pip install -r evaluation\requirements-eval.txt` rồi `... -m playwright install chromium`.
