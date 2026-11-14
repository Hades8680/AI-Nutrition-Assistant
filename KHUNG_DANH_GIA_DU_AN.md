# Đánh Giá Extension — AI Personalized Nutrition & Recipe Assistant

Phần đánh giá gồm 2 phần:
1. **Các số đo** — kiểm tra extension chạy đúng và đủ nhanh trên trang công thức thật.
2. **So sánh với sản phẩm thực tế** — đặt dự án cạnh các ứng dụng đang có trên thị trường.

Phạm vi: chỉ đo extension. Backend và độ chính xác calo không nằm trong bộ đo này.

---

## 1. Các số đo

| # | Tiêu chí | Cách đo | Mục tiêu | Kết quả |
|---|---|---|---|---|
| 1 | Kiểm thử extension (unit) | `node --test tests/*.test.js` | 100% đạt | **146/146** ✅ |
| 2 | Kiểm thử chức năng thủ công | Chạy theo `extension/tests/TEST_CASES.md` | 0 lỗi | **195 đạt / 0 lỗi** (lần chạy 10/11 trên Chrome thật, đã sửa 3 lỗi tìm ra; 1 case EXT-NF-01 kiểm chưa hết) ✅ |
| 3 | Trang thật tải được | `evaluation/eval_live.py`: Chromium có nạp extension mở 29 URL thật | — | **29/29 (100%)** |
| 4 | Extension nhận ra công thức | content script quét 29 trang thật (BBC Good Food, Taste of Home, Simply Recipes, Love & Lemons, Cookpad VN, Điện Máy Xanh) | ≥ 85% | **29/29 (100%)** ✅ |
| 5 | Bóc đủ tên + nguyên liệu | tổng nguyên liệu bóc được ≥ 90% so với đáp án và có tên | ≥ 85% | **29/29 (100%)** ✅ |
| 6 | Tên món đúng / khẩu phần đúng | so với đáp án từ Schema.org của trang | — | **96,6% / 96,4%** |
| 7 | Widget nổi được chèn vào trang | kiểm DOM sau khi quét | — | **100%** |
| 8 | Thời gian quét của extension | từ lúc gửi yêu cầu tới lúc có kết quả | — | **p50 0,006 s, p95 khoảng 0,05–0,2 s** |
| 9 | Độ phủ unit test | `node --test --experimental-test-coverage` (11 module trong `src/shared`) | — | **dòng 95,1% · nhánh 88,4% · hàm 84,2%** |
| 10 | Ổn định | Quét 3 lần liên tiếp phải cho cùng kết quả | 100% | **29/29 (100%)** ✅ |
| 11 | Lỗi JavaScript của extension | Bắt lỗi console phát sinh từ extension trên 29 trang | 0 | **0 lỗi** ✅ |
| 12 | Độ bền khi trang không có Schema.org | Gỡ JSON-LD khỏi trang rồi quét (buộc đọc từ DOM) | ≥ 85% | **29/29 (100%)** ✅ (lần đo đầu 22/29: hỏng trên Taste of Home, Simply Recipes, Love & Lemons; đã sửa 14/11) |
| 13 | Thời gian ghi 1 món vào nhật ký ăn uống | Bấm giờ: nhập tay vào Macros Calculator vs dùng extension | Nhanh hơn rõ rệt | Chưa đo, cần người thử (đã có mẫu ở `evaluation/user_timing/`) |

> Chạy bằng `python evaluation/run_all.py`. Chi tiết từng trang: `evaluation/results/live_extension.csv`. Báo cáo số liệu và bảng script: `BAO_CAO_TIEU_CHI_DANH_GIA.md`.

Hai chỉ số 96% ở dòng 6 không phải do extension sai: `reference.json` ghi nhầm khẩu phần cho toh-01 (đúng là 16), và tên dài của trang dmx-01 không khớp tên các món được tách ra.

**Lỗi tìm ra nhờ đo trên trang thật (đã sửa):** trang Taste of Home ghi "2 potpies (8 servings each)", extension từng đọc thành 2 khẩu phần thay vì 16. Đã sửa bằng `extension/src/shared/yield_parser.js` và có test.

---

## 2. So sánh với sản phẩm trên thị trường

| Tính năng | **Dự án** | MyFitnessPal | Cronometer | Samsung Food | ChatGPT |
|---|---|---|---|---|---|
| Lấy công thức trực tiếp từ trang web | ✓ (extension, cả bài nhiều món) | ✓ (nhập bằng URL) | ~ | ✓ | ~ (phải dán nội dung) |
| Tính dinh dưỡng theo khẩu phần | ✓ | ✓ | ✓ | ✓ | ~ (ước lượng, dễ sai) |
| So với mục tiêu calo/macro cá nhân | ✓ (điểm 0–100) | ✓ | ✓ | ~ | ✗ |
| Đánh giá món có phù hợp mục tiêu không | ✓ (5 mức tiếng Việt) | ✗ | ✗ | ~ | ~ |
| Cảnh báo dị ứng theo hồ sơ | ✓ | ✗ | ✗ | ~ | ~ |
| Gợi ý thay thế nguyên liệu giữ mục tiêu | ✓ | ✗ | ✗ | ~ | ✓ (không kiểm chứng số liệu) |
| Số liệu tất định, không bịa | ✓ | ✓ | ✓ | ✓ | ✗ |
| Ghi bữa ăn vào nhật ký 1 thao tác | ✓ (sang Macros Calculator) | ✓ | ✓ | ~ | ✗ |
| Hỗ trợ tiếng Việt (giao diện, nguyên liệu, đơn vị) | ✓ | ~ | ✗ | ~ | ✓ |
| Miễn phí, mã nguồn mở | ✓ | ✗ (freemium) | ✗ (freemium) | ✗ (freemium) | ✗ (freemium) |

✓ có · ~ có một phần / cần bản trả phí · ✗ không có

> Cột sản phẩm thị trường cần kiểm tra lại trên phiên bản hiện tại trước khi đưa vào báo cáo.

**Nhận xét:**
- **Điểm mạnh:** dự án gộp các bước "đọc công thức → tính dinh dưỡng → so với mục tiêu → cảnh báo dị ứng → gợi ý thay thế → ghi nhật ký" vào một chỗ ngay trên trang web. Extension nhận ra công thức trên 29/29 trang thật, quét dưới 0,2 giây.
- **Điểm yếu:** cơ sở dữ liệu thực phẩm nhỏ hơn nhiều so với MyFitnessPal/Cronometer. Chưa có app di động. Mới chạy ở môi trường local, chưa triển khai thật.

---

## 3. Hạn chế và hướng phát triển

- "Đáp án" lấy từ Schema.org mà extension cũng đọc ở nhánh `json-ld`, nên chỉ số bóc nguyên liệu không độc lập hoàn toàn. Khi gỡ Schema.org, extension đọc được 29/29 trang đo (sau khi sửa bộ lọc tiếng Anh và thêm bộ chọn cho 2 plugin công thức), nhưng chỉ có 6 nguồn được thử; trang thuộc nguồn khác không có Schema.org vẫn có thể không đọc được.
- Chưa có số tham chiếu cho món Việt (phần lớn trang có đáp án là món Âu).
- Test thủ công trên trang công thức thật mới kiểm bbcgoodfood.com (EXT-NF-01); `eval_live.py` đã bù 29 URL.
- Extension đang cố định địa chỉ `localhost:8000`, chưa triển khai lên server.
- Thêm phiên bản di động.
