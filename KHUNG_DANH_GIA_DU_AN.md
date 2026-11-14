# Đánh Giá Dự Án — AI Personalized Nutrition & Recipe Assistant

Phần đánh giá gồm 2 phần:
1. **Các số đo** — kiểm tra hệ thống chạy đúng, chính xác và đủ nhanh.
2. **So sánh với sản phẩm thực tế** — đặt dự án cạnh các ứng dụng đang có trên thị trường.

---

## 1. Các số đo

| # | Tiêu chí | Cách đo | Mục tiêu | Kết quả |
|---|---|---|---|---|
| 1 | Kiểm thử backend | `pytest tests/` | 100% đạt | **405/405** ✅ |
| 2 | Kiểm thử extension (unit) | `node --test tests/*.test.js` | 100% đạt | **143/143** ✅ |
| 3 | Kiểm thử chức năng thủ công | Chạy theo `extension/tests/TEST_CASES.md` | 0 lỗi | **195 đạt / 0 lỗi** (lần chạy 10/11 trên Chrome thật, đã sửa 3 lỗi tìm ra; 1 case EXT-NF-01 kiểm chưa hết) ✅ |
| 4 | Độ chính xác calo | So calo/khẩu phần với số do trang công bố, trên 20 công thức BBC Good Food / Taste of Home / Simply Recipes; sai số trung bình (MAPE) | ≤ 15% | **MAPE 21,4%**, trung vị 13,1%, 13/20 món sai ≤ 20% ⚠️ (gần đạt) |
| 5 | Tỷ lệ bóc công thức thành công | 29 trang thật (BBC, Taste of Home, Simply Recipes, Love & Lemons, Cookpad VN, Điện Máy Xanh) | ≥ 85% | **29/29 (100%)** bóc đủ tên + nguyên liệu ✅<br>Tra được dinh dưỡng: **98,2%** nguyên liệu |
| 6 | Cá nhân hóa | Cùng 1 món, phân tích với nhiều hồ sơ khác nhau (bộ 60 user × 60 món) | Điểm khác nhau, đúng hướng mục tiêu | Đạt ✅ |
| 7 | Số liệu không do AI bịa | Calo tính bằng bảng thực phẩm; lặp lại cùng input → cùng số liệu | 100% giống nhau | Đạt ✅. Chỉ 24/333 dòng (7,2%) không tra được bảng và được chuyển sang AI / bộ ước lượng, trong đó có cả muối, nước vốn 0 kcal |
| 8 | Thời gian phân tích 1 món | `POST /recipes/analyze` trên 29 trang × 3 lần | ≤ 3 s | **p50 0,10 s, p95 0,23 s** ✅ |
| 9 | Thời gian ghi 1 món vào nhật ký ăn uống | Bấm giờ: nhập tay vào Macros Calculator vs dùng extension | Nhanh hơn rõ rệt | Chưa đo, cần người thử (đã có mẫu ở `evaluation/user_timing/`) |

| 10 | Trang thật + extension thật | `evaluation/eval_live.py`: nạp extension vào Chromium, mở 29 URL thật, content script tự quét, đưa vào endpoint phân tích | Nhận ra ≥ 85% | **29/29 (100%)** tải được, nhận ra công thức, bóc đủ nguyên liệu; quét p95 0,22 s; MAPE calo 21,4% ✅ (đo lần đầu tìm ra lỗi đọc khẩu phần "2 potpies (8 servings each)" → đã sửa) |

> Đo lại ngày 11/11/2026 bằng `evaluation/eval_analysis.py` (không dùng LLM) và `evaluation/eval_live.py`. Chi tiết từng món: `evaluation/results/analysis_deterministic.csv`, `live_extension.csv`. Báo cáo số liệu và bảng script: `BAO_CAO_TIEU_CHI_DANH_GIA.md`.

### Trước và sau khi sửa

Lần đo đầu cho kết quả rất sai, nên nhóm đã sửa bộ đọc nguyên liệu và cách tính rồi đo lại trên cùng 29 trang.

| Chỉ số | Trước sửa (không AI) | Trước sửa (có Gemini) | **Sau sửa** |
|---|---|---|---|
| Sai số calo trung bình (MAPE) | 123% | 32,5% | **21,4%** |
| Sai số trung vị | 48% | 24% | **13,1%** |
| Số món sai ≤ 20% | 1/20 | 7/16 | **13/20** |
| Nguyên liệu tra được dinh dưỡng | 57% | 98% | **98,2%** |
| Thời gian phân tích (p95) | 0,18 s | 17 s | **0,23 s** |

Những gì đã sửa:
- **Đọc nguyên liệu tiếng Anh:** "2 large eggs" từng bị hiểu là "2 lít", "3 garlic cloves" là "3 g"; hỗn số `1-3/4 cups`; dạng `2 x 400g cans`; khối lượng trong ngoặc `(320g)`, `(about 125-150g each)`; "heaped", "6 to 7 cups"; các dòng "to serve / optional" không tính (giống trang web).
- **Số khẩu phần:** đọc đúng "Makes 12", "2 potpies (8 servings each)" = 16.
- **So khớp thực phẩm:** chọn cụm từ dài nhất và khớp nguyên từ, hiểu số nhiều. Trước đó "chicken stock" bị khớp thành thịt gà, "ground cumin" thành thịt bò, "frozen peas" thành đậu gà, "thịt ba chỉ" thành thịt bò.
- **Khối lượng theo cái/quả:** 1 onion = 150 g, 1 chicken breast = 170 g, 1 quả trứng = 50 g (trước là 0 g hoặc 100 g).
- **Bổ sung ~60 thực phẩm** hay gặp (stock, đậu đóng hộp, pasta, gia vị, sốt, phô mai mềm, thịt ba chỉ, nước dừa…).
- **Luồng tính:** bảng thực phẩm tính trước, AI chỉ ước lượng nguyên liệu không tra được. Trước đây có khóa Gemini thì AI tính toàn bộ calo (12–17 s/món, không tất định); hết quota thì rơi về bộ đoán tiếng Việt, cho món tiếng Anh chỉ 15–90 kcal.

Món còn sai nhiều: bbc-06 (+77%, đùi gà tính theo loại có da), bbc-08 (+78%), bbc-02 (+54%), bbc-12 (+48%). Các món này lệch do giả định khối lượng/loại nguyên liệu, khác với cách trang web tính.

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
- **Điểm mạnh:** dự án gộp các bước "đọc công thức → tính dinh dưỡng → so với mục tiêu → cảnh báo dị ứng → gợi ý thay thế → ghi nhật ký" vào một chỗ ngay trên trang web. Bóc được 29/29 trang công thức thật, phân tích dưới 0,2 giây.
- **Điểm yếu:** sai số calo trung bình 21%, chưa đạt mục tiêu 15%. Cơ sở dữ liệu thực phẩm (~200 món) nhỏ hơn nhiều so với MyFitnessPal/Cronometer. Chưa có app di động. Mới chạy ở môi trường local, chưa triển khai thật.

---

## 3. Hạn chế và hướng phát triển

- Sai số calo trung bình 21,4%, chưa đạt 15%. Cần thêm khối lượng chuẩn theo loại nguyên liệu (đùi gà có/không da…) và mở rộng cơ sở dữ liệu, hoặc nối USDA bằng khóa API thật.
- Bộ đo mới có 20 món có số tham chiếu, toàn món Âu. Chưa có số tham chiếu cho món Việt.
- Chưa đo được phần AI sau khi sửa vì khóa Gemini đã hết quota.
- Test thủ công trên trang công thức thật mới kiểm bbcgoodfood.com (EXT-NF-01); `eval_live.py` đã bù 29 URL nhưng đều có Schema.org, chưa đo nhánh đọc DOM trên trang không có cấu trúc.
- Extension đang cố định địa chỉ `localhost:8000`, chưa triển khai lên server.
- Thêm phiên bản di động.
