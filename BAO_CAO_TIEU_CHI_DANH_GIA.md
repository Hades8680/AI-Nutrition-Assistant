# Báo cáo tiêu chí đánh giá — Chrome Extension "AI Nutrition Assistant"

Phạm vi: chỉ đánh giá extension (backend và độ chính xác calo không nằm trong bộ đo). Số liệu đo lại ngày 14/11/2026, trừ mục 1 dòng 3 lấy từ báo cáo test thủ công 10/11.

## 1. Tổng hợp

| # | Nhóm | Tiêu chí | Mục tiêu | Kết quả | Đánh giá |
|---|---|---|---|---|---|
| 1 | Đúng chức năng | Unit test extension (`node --test`) | 100% đạt | **143/143** (~0,4 s) | Đạt |
| 2 | Đúng chức năng | Test thủ công trên Chrome (196 case gốc + 33 case mới) | 0 lỗi | **195 đạt, 0 lỗi**, 1 case kiểm chưa hết (EXT-NF-01); đã sửa 3 lỗi tìm ra ngày 10/11 | Đạt (còn 1 case) |
| 3 | Trang thật | Trang tải được (29 URL) | — | **29/29 (100%)** | Tốt |
| 4 | Trang thật | Extension nhận ra công thức | ≥ 85% | **29/29 (100%)** | Đạt |
| 5 | Trang thật | Bóc đủ tên + nguyên liệu (tổng ≥ 90% so với đáp án) | ≥ 85% | **29/29 (100%)** | Đạt |
| 6 | Trang thật | Tên món đúng | — | **96,6%** | Tốt |
| 7 | Trang thật | Khẩu phần đúng | — | **96,4%** | Tốt (xem lưu ý) |
| 8 | Trang thật | Widget nổi được chèn vào trang | — | **100%** | Tốt |
| 9 | Hiệu năng | Thời gian quét của extension | — | **p50 0,006 s · p95 khoảng 0,05–0,3 s** | Tốt |
| 10 | Đúng chức năng | Độ phủ của unit test (chỉ 11 module trong `src/shared`, không gồm `content_script.js`, `popup.js`) | — | **dòng 95,1% · nhánh 88,4% · hàm 84,2%** | Tốt |
| 11 | Tin cậy | Ổn định: quét 3 lần liên tiếp phải cho cùng tên, khẩu phần, nguyên liệu | 100% | **29/29 (100%)** | Đạt |
| 12 | Tin cậy | Lỗi JavaScript phát sinh từ extension trên 29 trang | 0 | **0 lỗi** | Đạt |
| 13 | Độ bền | Nhận ra và bóc đủ khi **gỡ Schema.org** khỏi trang (buộc đọc từ DOM) | — | **22/29 (75,9%)**: BBC 16/16, Cookpad 5/5, Điện Máy Xanh 1/1; **Taste of Home 0/3, Simply Recipes 0/1, Love & Lemons 0/3** | Chưa tốt |
| 14 | Hiệu quả | Thời gian ghi 1 món vào nhật ký (extension so với nhập tay) | Nhanh hơn rõ rệt | **Chưa đo** — cần người thử | Chưa có số |

Lưu ý hai chỉ số 96%: `reference.json` ghi nhầm khẩu phần của toh-01 là 2 (đúng là 16, extension đọc đúng), và tên món của dmx-01 (trang "2 cách làm sa tế ớt") sau khi tách thành 2 món không khớp tiêu đề dài của trang. Cả hai là lỗi của đáp án chứ không phải của extension.

## 2. Dữ liệu vào

- **29 URL trang công thức thật** (`evaluation/data/recipe_urls.json`): 16 BBC Good Food, 3 Taste of Home, 3 Love & Lemons, 1 Simply Recipes, 5 Cookpad VN, 1 Điện Máy Xanh. Mỗi lần chạy, extension mở trực tiếp các URL này trên Internet.
- **"Đáp án"** (`evaluation/data/reference.json`): lấy từ Schema.org của chính trang bằng `fetch_pages.py` (tên món, số nguyên liệu, khẩu phần).
- **Test đơn vị:** dữ liệu mẫu viết tay trong `extension/tests/*.test.js`.

## 3. Lỗi tìm ra nhờ đo trên trang thật

1. **Khẩu phần bị đọc sai (đã sửa 11/11):** trang Taste of Home ghi "2 potpies (8 servings each)", content script lấy số đầu tiên → 2 khẩu phần thay vì 16. Đã sửa bằng `extension/src/shared/yield_parser.js` kèm 4 unit test. Chạy lại trên trang thật: toh-01 đọc đúng 16 khẩu phần.
2. **Bộ đo coi 1 trang = 1 công thức (đã sửa 14/11):** extension thêm cơ chế tách trang nhiều món (`multi_recipe.js`). Trang dmx-01 ("2 cách làm sa tế ớt") được tách đúng thành 2 món (6 + 14 = 20 nguyên liệu) trong khi Schema.org gộp thành 1 món 20 nguyên liệu. `eval_live.py` đã được sửa để so tổng nguyên liệu của các món tách ra với đáp án.

## 4. Hạn chế cần nêu

- "Đáp án" lấy từ Schema.org mà extension cũng đọc ở nhánh `json-ld`, nên các chỉ số 4–5 không độc lập hoàn toàn. Chỉ số 13 bù lại bằng cách gỡ Schema.org khỏi trang rồi đo lại, và cho thấy nhánh đọc DOM **không đọc được** các trang Taste of Home, Simply Recipes, Love & Lemons (7/29 trang). Nếu gặp trang cùng kiểu mà không có Schema.org thì extension sẽ không nhận ra công thức. Đây là điểm yếu chưa sửa.
- Độ phủ test (chỉ số 10) chỉ tính các module trong `src/shared`; `content_script.js` và `popup.js` (phần lớn code) không nằm trong số đo.
- Chưa có số tham chiếu cho món Việt.
- Test thủ công trên trang công thức thật mới kiểm bbcgoodfood.com (EXT-NF-01).
- Phép đo chạy bằng Chromium của Playwright, không phải Chrome cài sẵn (Chrome chính thức từ v137 không còn nhận `--load-extension`).
- Chưa đo thời gian ghi nhật ký với người thật.

## 5. Script đã dùng để ra số liệu

Chạy từ thư mục `AI-Nutrition-Assistant/`. Cài một lần: `pip install -r evaluation/requirements-eval.txt` và `playwright install chromium`.

**Chạy tất cả bằng một lệnh:** `python evaluation/run_all.py` (Windows: `evaluation\chay_danh_gia.bat`), ra `evaluation/results/BAO_CAO_TU_DONG.md`.

| Số liệu | Script / lệnh | Đầu ra |
|---|---|---|
| Mục 1 dòng 1 (143 test extension) | `cd extension && node --test tests/*.test.js` | màn hình |
| Mục 1 dòng 2 (test thủ công Chrome) | kịch bản CDP của lần chạy 10/11 (không có trong repo), danh sách case `extension/tests/TEST_CASES.md` | `extension/tests/TEST_RESULTS.md` |
| "Đáp án" | `python evaluation/fetch_pages.py` (đọc `data/recipe_urls.json`) | `data/pages/`, `data/reference.json` |
| Mục 1 dòng 3–9 (trang thật + extension thật) | `python evaluation/eval_live.py` (thêm `--ids`, `--headed`, `--delay`) | `results/live_extension.csv/json` |
| Thời gian ghi nhật ký (chưa đo) | `evaluation/user_timing/` + `tong_hop_thoi_gian.py` | `ket_qua_do_thoi_gian.csv` |

Chi tiết từng trang: `evaluation/results/live_extension.csv`. Hướng dẫn demo cho giảng viên: `evaluation/HUONG_DAN_DEMO.md`.
