# Báo cáo tiêu chí đánh giá — Chrome Extension "AI Nutrition Assistant"

Ngày đo: 11/11/2026. Các số dưới đây được **chạy lại trong ngày** (không chép từ báo cáo cũ), trừ mục 3 lấy từ báo cáo test thủ công 10/11.

## 1. Tổng hợp

| # | Nhóm | Tiêu chí | Mục tiêu | Kết quả | Đánh giá |
|---|---|---|---|---|---|
| 1 | Đúng chức năng | Test backend (`pytest`) | 100% đạt | **405/405** (39,9 s) | Đạt |
| 2 | Đúng chức năng | Unit test extension (`node --test`) | 100% đạt | **143/143** (0,4 s) | Đạt |
| 3 | Đúng chức năng | Test thủ công trên Chrome (196 case gốc + 33 case mới) | 0 lỗi | **195 đạt, 0 lỗi**, 1 case kiểm chưa hết (EXT-NF-01); đã sửa 3 lỗi tìm ra ngày 10/11 | Đạt (còn 1 case) |
| 4 | Trích xuất | Tỷ lệ bóc công thức (29 trang thật, 6 nguồn) | ≥ 85% | **29/29 = 100%** | Đạt |
| 5 | Trích xuất | Tỷ lệ nguyên liệu nhận diện được dinh dưỡng | — | **327/333 = 98,2%** | Tốt |
| 6 | Chính xác | Sai số calo trung bình MAPE (20 món có số tham chiếu) | ≤ 15% | **21,4%** | Chưa đạt |
| 7 | Chính xác | Sai số calo trung vị | — | **13,1%** | Đạt mức mục tiêu |
| 8 | Chính xác | Số món sai ≤ 10% / ≤ 15% / ≤ 20% / ≤ 30% | — | **9 / 13 / 13 / 16 trên 20** (45% / 65% / 65% / 80%) | Trung bình |
| 9 | Tin cậy | Số liệu tất định (không do AI bịa) | 100% | Đạt: calo tra bảng thực phẩm, chạy lặp ra cùng kết quả | Đạt |
| 10 | Hiệu năng | Thời gian phân tích 1 món (`POST /recipes/analyze`, 29 trang × 3 lần = 87 lượt) | ≤ 3 s | **trung bình 0,119 s · p50 0,101 s · p95 0,228 s** | Đạt (nhanh gấp ~13 lần mục tiêu) |
| 11 | Hiệu quả | Thời gian ghi 1 món vào nhật ký (extension so với nhập tay) | Nhanh hơn rõ rệt | **Chưa đo** — cần người thử | Chưa có số |

## 2. Chi tiết độ chính xác calo

- **Phương pháp:** so calo/khẩu phần do hệ thống tính với số calo trang web công bố (Schema.org). Sai số = |tính − tham chiếu| / tham chiếu.
- **Phân tích theo nguồn:** BBC Good Food (16 món) MAPE **24,4%**; Taste of Home + Simply Recipes (4 món) MAPE **9,5%**.
- **Thiên lệch:** hệ thống có xu hướng **tính cao hơn** trang gốc, lệch trung bình **+16,8%**, 15/20 món cao hơn tham chiếu.
- **Ảnh hưởng của ngoại lệ:** 3 món sai > 50% là bbc-06 (+76,8%), bbc-08 (+77,7%), bbc-02 (+54,3%); bbc-12 sai +48%. Bỏ 3 món này thì MAPE còn **12,9%** (17 món), tức đạt mục tiêu 15%.
- **Nguyên nhân chính của các món sai nhiều:** giả định khối lượng/loại nguyên liệu khác trang gốc (ví dụ đùi gà tính theo loại có da).
- **Giới hạn:** "đáp án" cũng chỉ là ước tính của trang web; 9 trang không có số tham chiếu (Love & Lemons, Cookpad, Điện Máy Xanh) nên không đo được sai số; cả 20 món có tham chiếu đều là món Âu.

## 3. Cải thiện sau khi sửa (cùng 29 trang)

| Chỉ số | Trước sửa (không AI) | Trước sửa (có Gemini) | Sau sửa |
|---|---|---|---|
| MAPE calo | 123% | 32,5% | **21,4%** |
| Sai số trung vị | 48% | 24% | **13,1%** |
| Số món sai ≤ 20% | 1/20 | 7/16 | **13/20** |
| Nguyên liệu tra được | 57% | 98% | **98,2%** |
| Thời gian p95 | 0,18 s | 17 s | **0,23 s** |

MAPE giảm từ 123% xuống 21,4% (giảm ~83%). Thời gian p95 lần này là 0,228 s (báo cáo 09/11 ghi 0,14 s; chênh do máy/lần chạy, vẫn nhỏ hơn mục tiêu rất nhiều).

## 4. Kết luận

- **Đạt:** độ đúng chức năng (405 + 143 unit test và 195 case thủ công, 0 lỗi), tỷ lệ bóc công thức 100%, nhận diện nguyên liệu 98,2%, tốc độ (p95 0,23 s so với mục tiêu 3 s), số liệu tất định.
- **Chưa đạt:** sai số calo trung bình 21,4% so với mục tiêu 15%.
- **Chưa đo:** thời gian ghi nhật ký với người thật; phần AI (Gemini) sau khi sửa vì hết quota.

## 4b. Đánh giá trên trang thật bằng extension thật

Script `evaluation/eval_live.py` nạp extension vào Chromium, mở **29 URL thật trên Internet** (cả 29 trang tải được, HTTP 200), để content script của extension tự quét, rồi đưa đúng dữ liệu đó vào endpoint phân tích. Khác với mục 1 (HTML đã lưu, đưa thẳng vào backend), phép đo này kiểm cả phần trình duyệt.

| Chỉ số | Kết quả |
|---|---|
| Trang tải được | **29/29 (100%)** |
| Extension nhận ra công thức | **29/29 (100%)** |
| Bóc đủ nguyên liệu (≥ 90% so với đáp án) và có tên | **29/29 (100%)** |
| Tên món đúng | **100%** |
| Widget nổi được chèn vào trang | **100%** |
| Thời gian quét của content script | **p50 0,006 s · p95 0,219 s** |
| Thời gian phân tích | **p50 0,024 s · p95 0,066 s** |
| Nguyên liệu nhận diện được dinh dưỡng | **98,2%** |
| MAPE calo (20 món) | **21,4%** (trùng đường HTML ở mục 1) |
| Sai số trung vị | **13,1%** |
| Số món sai ≤ 20% | **13/20** |

**Lỗi thật tìm ra nhờ đo trên trang thật (đã sửa 11/11):** trên Taste of Home "Chicken Potpie" (toh-01), trang ghi "2 potpies (8 servings each)". Content script của extension lấy số đầu tiên → **2 khẩu phần**, trong khi đúng là 16 (đường HTML của backend đọc đúng). Kết quả lúc đó: **3.729 kcal/khẩu phần thay vì 475** (sai 685%, MAPE toàn bộ 55,6%). Cách sửa: tách logic đọc khẩu phần thành `extension/src/shared/yield_parser.js` (cùng quy tắc với `_servings_from_yield` của backend), nối vào `content_script.js`, `manifest.json` và chỗ popup tự chèn script, kèm 4 unit test mới (`yield_parser.test.js`; tổng test extension khi đó 133/133). Chạy lại trên trang thật: toh-01 = 16 khẩu phần, 466 kcal (sai 1,9%).

**Cập nhật 14/11:** extension thêm cơ chế tách một trang thành nhiều công thức (`multi_recipe.js`). Trang dmx-01 ("2 cách làm sa tế ớt") có 2 khối nguyên liệu, extension tách đúng thành 2 món (6 + 14 = 20 nguyên liệu) trong khi Schema.org của trang gộp thành 1 món 20 nguyên liệu. `eval_live.py` được sửa để so **tổng** nguyên liệu của mọi món tách ra với đáp án; kết quả vẫn 29/29, chạy lại ngày 14/11: test backend 405/405, extension 143/143, MAPE 21,4%, p95 phân tích 0,18 s. (Lần chạy đầu cùng ngày báo 28/29 là do bộ đo coi 1 trang = 1 công thức, không phải lỗi của extension.)

Lưu ý khi diễn giải: ô "khẩu phần đúng" ra 96,4% (không phải 100%) chính vì `reference.json` ghi nhầm 2 khẩu phần cho toh-01; số đúng là 16 như extension đang đọc, nên 1 "sai" đó là lỗi của đáp án chứ không của extension. Cả 29 trang đều có Schema.org nên content script đi nhánh `json-ld` — nhánh đọc DOM thuần (trang không có cấu trúc) chưa được đo trên trang thật. Phép đo dùng Chromium của Playwright (Chrome chính thức từ v137 không còn nhận `--load-extension`), user-agent Chrome thông thường, nghỉ 2 s giữa các trang.

## 5. Hạn chế cần nêu trong báo cáo

- Bộ đo tham chiếu nhỏ (20 món) và chỉ có món Âu; chưa có tham chiếu món Việt.
- Cả 29 trang đều có Schema.org nên tỷ lệ trích xuất 100% chỉ phản ánh backend trên trang có cấu trúc, chưa đo content script trong trình duyệt hay trang không có cấu trúc.
- Test thủ công trên trang công thức thật mới kiểm bbcgoodfood.com (EXT-NF-01).
- Phép đo chạy với DB tạm và Macros Calculator giả lập, chưa phải môi trường triển khai thật (extension đang cố định `localhost:8000`).

## 6. Script đã dùng để ra số liệu

Chạy từ thư mục `AI-Nutrition-Assistant/`, dùng Python đã cài `backend/requirements.txt` (và `pytest`; riêng `eval_live.py` cần thêm `playwright==1.53.0` và `playwright install chromium`).

**Chạy lại tất cả bằng một lệnh:** `python evaluation/run_all.py` (Windows: `evaluation\chay_danh_gia.bat`), ra `evaluation/results/BAO_CAO_TU_DONG.md`. Bảng dưới là từng bước riêng lẻ.

| Số liệu | Script / lệnh | Đầu ra |
|---|---|---|
| Mục 1 dòng 1 (405 test backend) | `cd backend && python -m pytest tests -q` | màn hình |
| Mục 1 dòng 2 (143 test extension) | `cd extension && node --test tests/*.test.js` | màn hình |
| Mục 1 dòng 3 (test thủ công Chrome) | bộ kịch bản CDP của lần chạy 10/11, mô tả trong `extension/tests/TEST_RESULTS.md`; danh sách case `TEST_CASES.md` | `TEST_RESULTS.md` |
| "Đáp án" (calo, số nguyên liệu, khẩu phần) | `python evaluation/fetch_pages.py` (đọc `data/recipe_urls.json`) | `data/pages/`, `data/reference.json` |
| Mục 1 dòng 4–10 (trích xuất, calo, thời gian) trên HTML đã lưu | `python evaluation/eval_analysis.py --repeat 3` | `results/analysis_deterministic.csv/json` |
| Mục 4b (trang thật + extension thật) | `python evaluation/eval_live.py` (thêm `--ids`, `--headed`, `--delay`) | `results/live_extension.csv/json`, `live_extension_log.txt` |
| Thời gian ghi nhật ký (chưa đo) | `evaluation/user_timing/` + `tong_hop_thoi_gian.py` | `ket_qua_do_thoi_gian.csv` |

Chi tiết từng món: `evaluation/results/analysis_deterministic.csv` và `live_extension.csv`. Khung đánh giá đầy đủ và so sánh với sản phẩm thị trường: `KHUNG_DANH_GIA_DU_AN.md`.
