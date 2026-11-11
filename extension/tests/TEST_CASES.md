# Bộ Test Case – Chrome Extension "AI Personalized Nutrition & Recipe Assistant"

| Mục | Nội dung |
|---|---|
| Đối tượng kiểm thử | Chrome Extension MV3, phiên bản `1.4.0` (thư mục `extension/`) |
| Phạm vi | Popup / Side Panel, Content Script (quét công thức, widget, badge, tô sáng), Service Worker (menu chuột phải), Trang Trung Tâm Dữ Liệu (options – 9 tab), các module dùng chung `src/shared/*` |
| Ngoài phạm vi | Logic bên trong backend AI (:8000) và Macros Calculator (:8001) – chỉ kiểm tra cách extension gọi và xử lý phản hồi |
| Người viết | Tester |
| Ngày | 09/11/2026 |

## 0. Môi trường & dữ liệu chuẩn bị

- Chrome bản mới nhất, nạp extension bằng **Load unpacked** thư mục `extension/`.
- Macros Calculator chạy ở `http://localhost:8001`, AI backend chạy ở `http://localhost:8000` (dùng DB tạm, không dùng DB thật).
- Tài khoản test:
  - **TK-A**: hồ sơ đầy đủ, dị ứng `tôm`, bệnh lý `gout`, kiêng khem `không ăn cay`, mục tiêu giảm cân.
  - **TK-B**: hồ sơ không có dị ứng/bệnh lý/kiêng khem nào.
  - **TK-C**: tài khoản mới, chưa có lịch sử phân tích, bữa ăn, cân nặng.
- Trang mẫu:
  - **P1** – trang 1 công thức có JSON-LD `Recipe` (ví dụ AllRecipes).
  - **P2** – bài viết nhiều món ("Top 5 món…"), tiêu đề H2–H4 đánh số.
  - **P3** – `demo/sample_recipe_page.html`.
  - **P4** – `tests/extract_fixture.html` (8 nguyên liệu, có "củ", "quả", "1 ít").
  - **P5** – `tests/extract_fixture_wrapped.html` (7 dòng, `<p>` ngăn bằng `<br>`).
  - **P6** – trang không phải công thức (ví dụ trang tin tức thường).
  - **P7** – công thức có tôm / sa tế / nội tạng (để kích hoạt cảnh báo dị ứng – bệnh lý).
  - **P8** – `tests/highlight_fixture.html`.

**Quy ước cột:** Ưu tiên `Cao / TB / Thấp` · Loại `CN` = chức năng, `UI` = giao diện, `BM` = bảo mật, `LT` = lỗi/biên, `TC` = tích hợp, `KN` = khả năng truy cập.
Cột **Kết quả thực tế / Trạng thái** để trống cho người chạy điền (Pass / Fail / Blocked).

---

## 1. Cài đặt & Manifest

| ID | Tiêu đề | Tiền điều kiện | Các bước | Kết quả mong đợi | Ưu tiên | Loại |
|---|---|---|---|---|---|---|
| EXT-INS-01 | Nạp extension thành công | Chrome, Developer mode bật | 1. `chrome://extensions` → Load unpacked → chọn `extension/` | Extension hiển thị, phiên bản `1.4.0`, không có lỗi đỏ "Errors" | Cao | CN |
| EXT-INS-02 | Menu chuột phải được tạo khi cài | EXT-INS-01 | 1. Bôi đen 1 đoạn chữ bất kỳ 2. Chuột phải | Có mục "🥗 Phân tích dinh dưỡng với AI Nutrition"; không xuất hiện khi không bôi đen | Cao | CN |
| EXT-INS-03 | Cập nhật / tải lại không nhân đôi menu | EXT-INS-02 | 1. Bấm Reload extension 2 lần 2. Bôi đen, chuột phải | Chỉ có 1 mục menu AI Nutrition; Service worker không ném lỗi chặn | TB | LT |
| EXT-INS-04 | Trang options mở ở tab mới | Đã đăng nhập | 1. Popup → nút **🗂️ Dữ liệu** | Trang Trung Tâm Dữ Liệu mở trong tab mới (`open_in_tab: true`) | Cao | CN |
| EXT-INS-05 | Popup mặc định | — | 1. Bấm icon extension | Mở popup (không tự mở side panel vì `openPanelOnActionClick: false`) | TB | CN |

## 2. Đăng nhập / Đăng ký / Phiên (Popup)

| ID | Tiêu đề | Tiền điều kiện | Các bước | Dữ liệu | Kết quả mong đợi | Ưu tiên | Loại |
|---|---|---|---|---|---|---|---|
| EXT-AUTH-01 | Đăng nhập thành công | Macros chạy | 1. Mở popup 2. Nhập email, mật khẩu 3. Bấm Đăng nhập | TK-A | Hiện "⏳ Đang kết nối Macros Calculator..." → vào màn chính, hiển thị email; token lưu `chrome.storage`; ô mật khẩu bị xóa trắng; tự quét trang hiện tại | Cao | CN |
| EXT-AUTH-02 | Bỏ trống email/mật khẩu | — | 1. Để trống một hoặc cả hai ô 2. Bấm Đăng nhập | "", "" | Thông báo đỏ "Vui lòng nhập email và mật khẩu."; không gửi request | Cao | LT |
| EXT-AUTH-03 | Sai mật khẩu | — | Đăng nhập với mật khẩu sai | TK-A + mật khẩu sai | Thông báo "Email hoặc mật khẩu không chính xác." (401); vẫn ở màn đăng nhập | Cao | LT |
| EXT-AUTH-04 | Email đã tồn tại khi đăng ký | — | Bấm Đăng ký với email của TK-A | — | "Email này đã được đăng ký. Hãy đăng nhập." (409) | Cao | LT |
| EXT-AUTH-05 | Mật khẩu ngắn khi đăng ký | — | Đăng ký với mật khẩu 7 ký tự | `abc1234` | "Mật khẩu cần tối thiểu 8 ký tự." (422) | Cao | LT |
| EXT-AUTH-06 | Email sai định dạng | — | Đăng ký với email không hợp lệ | `abc@` | "Email không hợp lệ." | TB | LT |
| EXT-AUTH-07 | Thử quá nhiều lần | — | Đăng nhập sai liên tục đến khi Macros trả 429 | — | "Quá nhiều lần thử. Vui lòng đợi một phút rồi thử lại." | TB | BM |
| EXT-AUTH-08 | Macros không chạy | Tắt Macros :8001 | Đăng nhập | TK-A | Thông báo "Không kết nối được tới Macros Calculator (http://localhost:8001)…"; nút được bật lại | Cao | LT |
| EXT-AUTH-09 | Khóa nút khi đang gửi | Mạng chậm (DevTools throttling) | Bấm Đăng nhập rồi bấm tiếp nhiều lần | — | Nút Đăng nhập/Đăng ký bị disable trong lúc chờ; chỉ 1 request được gửi | TB | LT |
| EXT-AUTH-10 | Ẩn/hiện mật khẩu | — | Bấm nút con mắt cạnh ô mật khẩu | — | Đổi qua lại `password` ↔ `text` | Thấp | UI |
| EXT-AUTH-11 | Ghi nhớ phiên | Đã đăng nhập | Đóng popup, mở lại | — | Vào thẳng màn chính, không hỏi lại mật khẩu | Cao | CN |
| EXT-AUTH-12 | Danh sách tài khoản đã lưu | Đã đăng nhập TK-A, TK-B | Đăng xuất, xem màn đăng nhập | — | Hiện 2 email đã dùng (không lưu mật khẩu); xóa từng email và "Xóa tất cả" hoạt động | TB | CN |
| EXT-AUTH-13 | Đăng xuất | Đã đăng nhập, có tô sáng trên trang | Bấm Đăng xuất | — | Về màn đăng nhập; token bị xóa; tô sáng dị ứng trên trang bị gỡ; drawer hồ sơ đóng; email cũ và nút "Đăng xuất" không còn hiện | Cao | CN |
| EXT-AUTH-14 | Token hết hạn / bị thu hồi | Đã đăng nhập; đổi mật khẩu TK-A ở Macros | Thao tác bất kỳ cần token (phân tích) | — | Extension nhận 401 → xóa phiên, về màn đăng nhập với thông báo hết phiên | Cao | BM |
| EXT-AUTH-15 | Mật khẩu chỉ gửi tới Macros | DevTools → Network | Đăng nhập | TK-A | Mật khẩu chỉ nằm trong request `POST :8001/api/auth/login`; không có request nào tới :8000 chứa mật khẩu; không lưu mật khẩu vào `chrome.storage` | Cao | BM |
| EXT-AUTH-16 | Sai mật khẩu ở thao tác không có token không bị coi là hết phiên | Trang options, tab Quyền riêng tư | Xóa tài khoản, gõ sai mật khẩu xác nhận | — | Báo sai mật khẩu, **không** đăng xuất người dùng | Cao | LT |

## 3. Quét công thức trên trang (Content Script, Badge, Widget)

| ID | Tiêu đề | Tiền điều kiện | Các bước | Kết quả mong đợi | Ưu tiên | Loại |
|---|---|---|---|---|---|---|
| EXT-SCAN-01 | Phát hiện 1 công thức JSON-LD | Mở P1 | Chờ trang tải xong | Badge icon = `1` (nền xanh); widget nổi góc phải dưới "🥗 AI Nutrition: Phát hiện 1 món ăn" | Cao | CN |
| EXT-SCAN-02 | JSON-LD dạng `@graph` / mảng / nhiều thẻ script | Trang có các dạng trên | Mở trang | Nhận đủ mọi đối tượng `@type` = `Recipe` (kể cả `["Recipe", ...]`) | TB | CN |
| EXT-SCAN-03 | Bài viết nhiều món | Mở P2 | Mở trang, mở popup | Badge = N món; popup hiện banner nhiều món + dropdown "1. Tên món…", mặc định chọn món 1 | Cao | CN |
| EXT-SCAN-04 | Đổi món trong dropdown | EXT-SCAN-03 | Chọn món 3 | Phân tích lại ngay theo món 3; tên món, dinh dưỡng, điểm đổi theo | Cao | CN |
| EXT-SCAN-05 | Quét đủ nguyên liệu có đơn vị tiếng Việt | Mở P4 | Console: `getAllPageRecipes()` | 1 công thức, tên theo bài viết, **đủ 8** dòng nguyên liệu (gồm "Hành tím: 5 củ", "Ớt: 1 quả", "… 1 ít") | Cao | CN |
| EXT-SCAN-06 | Nguyên liệu trong 1 `<p>` ngăn bằng `<br>` | Mở P5 | Console: `getAllPageRecipes()` | 1 công thức, **7** dòng, có dòng "Gia vị: xì dầu, …" không có số lượng | Cao | CN |
| EXT-SCAN-07 | Không nhận câu văn thường là nguyên liệu | Trang có câu "ăn ít dầu mỡ hơn" trong phần hướng dẫn | Quét | Câu này không có trong danh sách nguyên liệu (từ "ít/chút/vừa đủ" chỉ tính khi ở **cuối dòng**) | TB | LT |
| EXT-SCAN-08 | Trang không phải công thức | Mở P6 | Mở popup | Không có badge/widget; popup hiện màn "không phát hiện công thức" với nút quét lại và nút công thức demo | Cao | CN |
| EXT-SCAN-09 | Đóng widget | EXT-SCAN-01 | Bấm ✕ trên widget | Widget biến mất; không mở side panel | Thấp | UI |
| EXT-SCAN-10 | Bấm widget | EXT-SCAN-01 | Bấm vào thân widget | Mở side panel của extension | TB | CN |
| EXT-SCAN-11 | Widget không bị chèn trùng | EXT-SCAN-01 | Gọi quét lại nhiều lần | Chỉ 1 phần tử `#ai-nutrition-floating-widget` | Thấp | LT |
| EXT-SCAN-12 | Tab mở trước khi cài extension | Mở P1, **sau đó** mới nạp extension | Mở popup | Popup tự inject content script (`chrome.scripting`) và quét được công thức | TB | LT |
| EXT-SCAN-13 | Trang hệ thống không cho inject | Mở `chrome://extensions` | Mở popup | Hiện màn không phát hiện công thức, không treo, không lỗi đỏ | TB | LT |
| EXT-SCAN-14 | Nút quét lại | Đang ở trang công thức | Bấm 🔄 Refresh / "Quét lại trang" | Hiện "Đang quét thông tin công thức...", rồi phân tích lại | TB | CN |
| EXT-SCAN-15 | Badge theo từng tab | Tab 1 là P2 (5 món), tab 2 là P6 | Chuyển qua lại 2 tab | Badge tab 1 = 5, tab 2 trống | TB | CN |

## 4. Menu chuột phải (Service Worker)

| ID | Tiêu đề | Các bước | Dữ liệu | Kết quả mong đợi | Ưu tiên | Loại |
|---|---|---|---|---|---|---|
| EXT-CTX-01 | Phân tích đoạn bôi đen | 1. Bôi đen danh sách nguyên liệu 2. Chuột phải → Phân tích dinh dưỡng | "200g ức gà\n1 quả trứng; 100g cơm" | Side panel mở; phân tích món tên "Đoạn văn bản đã chọn" với 3 nguyên liệu (tách theo xuống dòng, `;`, `,`) | Cao | CN |
| EXT-CTX-02 | Giữ nguyên liệu 2 chữ cái, bỏ mảnh không có chữ | Bôi đen rồi dùng menu | "gà, cá, mì, tôm" và "200g gà ⏎ cá ⏎ bí đỏ ⏎ mè" | Giữ đủ "gà", "cá", "mì", "mè" (một số là chất gây dị ứng); mảnh chỉ có số/dấu như "12", "-" bị bỏ | Cao | LT |
| EXT-CTX-03 | Vùng chọn không có mảnh nào dùng được | Bôi đen "12 - 34" | — | Gửi nguyên chuỗi đã trim làm 1 dòng (không gửi danh sách rỗng) | Thấp | LT |
| EXT-CTX-04 | URL nguồn được ghi lại | EXT-CTX-01 | — | `source_url` = URL tab hiện tại | Thấp | CN |

## 5. Phân tích & hiển thị kết quả (Popup / Side Panel)

| ID | Tiêu đề | Tiền điều kiện | Các bước | Kết quả mong đợi | Ưu tiên | Loại |
|---|---|---|---|---|---|---|
| EXT-ANA-01 | Hiển thị kết quả phân tích | Đăng nhập TK-B, mở P1 | Mở popup | Hiện tên món, gauge điểm 0–100, nhãn mức, thẻ macro (kcal, đạm, carb, béo) mỗi phần và % so với mục tiêu ngày, đoạn giải thích AI | Cao | CN |
| EXT-ANA-02 | Nhãn mức theo điểm | Có kết quả | So sánh điểm và nhãn | 0–30 "Không phù hợp" (đỏ), 31–50 "Ít phù hợp" (cam), 51–70 "Khá phù hợp" (vàng), 71–85 "Phù hợp" (xanh dương), 86–100 "Rất phù hợp" (xanh lá) | Cao | UI |
| EXT-ANA-03 | Tăng khẩu phần | EXT-ANA-01, khẩu phần = 1 | Bấm `[+]` 2 lần | Hiển thị 1.5 rồi 2; mỗi lần gửi lại `/recipes/analyze` với `selected_serving` mới; số kcal xấp xỉ gấp đôi so với 1 phần | Cao | CN |
| EXT-ANA-04 | Giảm khẩu phần – biên dưới | Khẩu phần = 1 | Bấm `[-]` 3 lần | Giảm còn 0.5 rồi **dừng ở 0.5**, không gửi request khi đã ở 0.5 | Cao | LT |
| EXT-ANA-05 | Khẩu phần ban đầu theo công thức | Trang có `recipeYield` = 4 | Mở popup | Ô khẩu phần khởi tạo bằng 4 | TB | CN |
| EXT-ANA-06 | Không có nguyên liệu | Trang có công thức nhưng danh sách nguyên liệu rỗng | Mở popup | Thông báo "⚠️ Không tìm thấy danh sách nguyên liệu trên trang này…" | TB | LT |
| EXT-ANA-07 | AI backend tắt | Tắt :8000 | Mở popup trên P1 | "⚠️ Không thể kết nối tới Backend… http://localhost:8000." | Cao | LT |
| EXT-ANA-08 | Macros tắt sau khi đã đăng nhập | Tắt :8001 (đã có token) | Phân tích | Hiện lỗi 503 "Không kết nối được tới Macros Calculator…", **không** đăng xuất người dùng | Cao | LT |
| EXT-ANA-09 | Công thức demo | Ở P6 | Bấm "công thức mẫu demo" | Phân tích món "Mì Ý Ức Gà Địa Trung Hải…" và hiển thị kết quả | Thấp | CN |
| EXT-ANA-10 | Chống XSS từ tên món trên trang | Trang có tên món `<img src=x onerror=alert(1)>` | Mở popup, mở dropdown nhiều món | Hiện nguyên văn chuỗi, **không** chạy script | Cao | BM |
| EXT-ANA-11 | Ghim sang side panel | Popup đang mở | Bấm 📌 Ghim | Side panel mở với cùng giao diện; cuộn/bấm trang web không làm đóng | TB | CN |

## 6. Cảnh báo dị ứng – sức khỏe & tô sáng trên trang

| ID | Tiêu đề | Tiền điều kiện | Các bước | Kết quả mong đợi | Ưu tiên | Loại |
|---|---|---|---|---|---|---|
| EXT-ALG-01 | Dị ứng chắc chắn (CRITICAL/HIGH) | TK-A, trang có "200g tôm sú" | Phân tích | Banner đỏ cảnh báo dị ứng, nêu "tôm"; giải thích mở đầu "⚠️ KHÔNG NÊN ĂN…"; điểm ≤ 20, nhãn "Không phù hợp" | Cao | CN |
| EXT-ALG-02 | Dị ứng "có thể chứa" (LOW) | TK-A, trang có "sa tế" | Phân tích | Mục xung đột có chữ "(chưa chắc chắn)"; giải thích có "⚠️ CẨN TRỌNG…" | Cao | CN |
| EXT-ALG-03 | Xung đột bệnh lý (WARNING) | TK-A (gout), trang có nội tạng | Phân tích | Banner "XUNG ĐỘT VỚI TÌNH TRẠNG SỨC KHỎE"; điểm bị trừ, có dòng "Lưu ý sức khỏe" | Cao | CN |
| EXT-ALG-04 | Kiêng khem / sở thích (NOTICE) | TK-A (không ăn cay), trang có ớt | Phân tích | Banner ℹ️ "LƯU Ý THEO KHẨU VỊ CỦA BẠN"; điểm trừ tối đa 10 | TB | CN |
| EXT-ALG-05 | Không có xung đột | TK-B | Phân tích P7 | Không có banner dị ứng | TB | CN |
| EXT-ALG-06 | Kiểm tra chưa đầy đủ (PARTIAL) | TK-A, backend không có khóa LLM | Phân tích | Có thông báo "Chưa kiểm tra đầy đủ thành phần ẩn…" – **không** được hiển thị như "an toàn" | Cao | BM |
| EXT-ALG-07 | Dòng miễn trừ y tế | Có kết quả kiểm tra dị ứng | Xem banner | Có câu "Thông tin tham khảo, không thay thế tư vấn y tế." | TB | UI |
| EXT-ALG-08 | Tô sáng nguyên liệu trên trang | EXT-ALG-01 | Xem trang web | Dòng "200g tôm sú" được gạch chân/tô màu theo mức, có tooltip lý do; tối đa 3 chỗ mỗi mục, 60 mục | Cao | CN |
| EXT-ALG-09 | Tô sáng không đụng vùng cấm | Mở P8, gọi `AINutHighlight.highlight([...])` | Quan sát | Không tô trong input, textarea, script, đoạn hướng dẫn và widget nổi; vẫn tô được khi nguyên liệu bị tách qua nhiều thẻ (`#split`) | TB | LT |
| EXT-ALG-10 | Gỡ tô sáng trả lại HTML nguyên vẹn | EXT-ALG-09 | `AINutHighlight.clear()` | HTML giống hệt trước khi tô (byte-identical) | TB | LT |

## 7. Hồ sơ dị ứng / ăn kiêng (chip) – Popup & tab "Hồ sơ & Dị ứng"

| ID | Tiêu đề | Các bước | Dữ liệu | Kết quả mong đợi | Ưu tiên | Loại |
|---|---|---|---|---|---|---|
| EXT-DIET-01 | Thêm chip và lưu | Nhập vào ô Dị ứng, Enter, bấm Lưu | "cua" | Chip "cua" xuất hiện; gửi `PATCH /settings/dietary` **chỉ chứa danh sách đã thay đổi**; báo đã lưu | Cao | CN |
| EXT-DIET-02 | Gợi ý nhanh | Bấm chip gợi ý "đậu phộng" | — | Được thêm vào danh sách Dị ứng | Thấp | UI |
| EXT-DIET-03 | Trùng không phân biệt hoa thường | Thêm "Tôm" khi đã có "tôm" | "Tôm" | Không thêm trùng, có thông báo | TB | LT |
| EXT-DIET-04 | Giới hạn 60 ký tự | Thêm mục 61 ký tự | 61 × "a" | Báo lỗi, không thêm; 60 ký tự thì được | TB | LT |
| EXT-DIET-05 | Giới hạn 30 mục mỗi danh sách | Thêm mục thứ 31 | — | Báo lỗi, không thêm | TB | LT |
| EXT-DIET-06 | Ký tự điều khiển | Dán chuỗi có ký tự xuống dòng/điều khiển | "tôm\u0001" | Bị từ chối (tab được đổi thành dấu cách) | Thấp | LT |
| EXT-DIET-07 | Xóa chip | Bấm ✕ trên chip, Lưu | — | Mục bị xóa khỏi Macros | Cao | CN |
| EXT-DIET-08 | Trạng thái chưa lưu | Thêm chip nhưng chưa Lưu | — | Hiện trạng thái "có thay đổi chưa lưu" | TB | UI |
| EXT-DIET-09 | Không ghi đè mục tiêu calo/macro | Ghi nhận mục tiêu calo ở Macros, lưu dị ứng | — | Mục tiêu calo/macro trong Macros **không đổi** | Cao | TC |
| EXT-DIET-10 | Macros tắt khi lưu | Tắt :8001, bấm Lưu | — | "⚠️ Không kết nối được Macros Calculator nên chưa lưu dị ứng/kiêng khem."; không báo thành công giả | Cao | LT |
| EXT-DIET-11 | Lưu dị ứng rồi phân tích lại | Thêm "trứng", Lưu, phân tích công thức có trứng | — | Cảnh báo dị ứng trứng xuất hiện (cache hồ sơ ≤ 30 giây) | Cao | TC |
| EXT-DIET-12 | Hồ sơ cơ thể trong popup: sửa được nhưng chỉ gửi khi có thay đổi (12a–12d) | Mở ⚙️ Hồ sơ; (a) bấm Lưu khi chưa đổi gì; (b) nhập cân nặng 5 kg rồi Lưu; (c) nhập 72 kg, Lưu, bấm Hủy ở hộp xác nhận; (d) như (c) nhưng đồng ý | — | (a) không có request, không có hộp thoại; (b) báo "Cân nặng phải từ 20 đến 300 kg", không có request; (c) hộp xác nhận nói mục tiêu calo/macro sẽ tính lại, không có request; (d) đúng 1 `PUT /users/me/profile` gồm 7 trường, Macros tính lại mục tiêu | Cao | CN |

## 8. Ghi bữa ăn, Thay thế nguyên liệu, Danh sách đi chợ

| ID | Tiêu đề | Tiền điều kiện | Các bước | Kết quả mong đợi | Ưu tiên | Loại |
|---|---|---|---|---|---|---|
| EXT-MEAL-01 | Ghi bữa ăn 1 click | Đã phân tích | Chọn "Bữa tối", bấm Ghi bữa ăn | "⏳ Đang gửi…" → "✅ Đã ghi nhận thành công … kcal vào Bữa tối…"; bữa ăn xuất hiện trong Macros tên "[Bữa tối] Tên món (x phần)" | Cao | TC |
| EXT-MEAL-02 | Ghi khi chưa phân tích | Chưa có kết quả | Bấm Ghi bữa ăn | "⚠️ Chưa có công thức món ăn nào được phân tích." | TB | LT |
| EXT-MEAL-03 | Ghi theo khẩu phần đã chọn | Khẩu phần = 2 | Ghi bữa ăn | Lượng kcal ghi = 2 × kcal mỗi phần | Cao | CN |
| EXT-MEAL-04 | Macros từ chối | Macros trả lỗi | Ghi bữa ăn | Thông báo lỗi đỏ (502), không báo thành công | TB | LT |
| EXT-SUB-01 | Mở gợi ý thay thế | Đã phân tích | Bấm nút Thay thế | Drawer mở, danh sách gợi ý; **không** có gợi ý xung đột với dị ứng (ví dụ không gợi ý sữa đậu nành cho người dị ứng đậu nành) | Cao | CN |
| EXT-SUB-02 | Chạy Agent thay thế | TK-A, công thức có tôm | Bấm "Tìm thay thế" (hoặc nút trên banner dị ứng) | "⏳ Đang tìm…" → danh sách nguyên liệu xung đột kèm phương án; mặc định chọn phương án 1; nút bị khóa trong lúc chạy | Cao | CN |
| EXT-SUB-03 | Agent khi chưa phân tích | — | Bấm chạy Agent | "Hãy phân tích một công thức trước." | Thấp | LT |
| EXT-SUB-04 | Hết lượt Agent trong ngày | Đã chạy 20 lần trong ngày | Chạy lần 21 | "Bạn đã dùng hết lượt gợi ý thay thế hôm nay…" (429) | TB | LT |
| EXT-SUB-05 | Agent khi backend tắt | Tắt :8000 | Chạy Agent | "⚠️ Không kết nối được máy chủ phân tích." | TB | LT |
| EXT-SHOP-01 | Danh sách đi chợ theo khẩu phần | Công thức gốc 4 phần, "800g cá" | Đặt khẩu phần 2 | Hiện "400g cá" (tỉ lệ = khẩu phần chọn / khẩu phần gốc), **không** phải 1600g | Cao | CN |
| EXT-SHOP-02 | Lượng mơ hồ không bị nhân | Dòng "Muối: 1 ít" | Đổi khẩu phần | Hiện "một ít", không ra "0.5 ít" | TB | LT |
| EXT-SHOP-03 | Đơn vị tiếng Anh được Việt hóa | Nguyên liệu `2 tbsp`, `1 cup` | Xem danh sách | "muỗng canh", "chén" | Thấp | UI |
| EXT-SHOP-04 | Sao chép danh sách | — | Bấm Sao chép | Clipboard chứa danh sách; nút đổi thành "✅ Đã sao chép!" trong 2 giây rồi trở lại | TB | CN |

## 9. Lịch sử & Xuất file (Popup)

| ID | Tiêu đề | Các bước | Kết quả mong đợi | Ưu tiên | Loại |
|---|---|---|---|---|---|
| EXT-HIS-01 | Xem lịch sử | Mở drawer Lịch sử | Danh sách mới nhất trước: tên món, điểm, mức, kcal | Cao | CN |
| EXT-HIS-02 | Xem chi tiết từ lịch sử | Bấm 1 mục | Hiện chi tiết công thức và nguyên liệu | TB | CN |
| EXT-HIS-03 | Xóa 1 mục | Bấm xóa trên 1 mục | Mục biến mất; tải lại vẫn không còn | Cao | CN |
| EXT-HIS-04 | Xóa toàn bộ | Bấm "Xóa tất cả" | Có hộp xác nhận; đồng ý thì lịch sử trống | Cao | CN |
| EXT-HIS-05 | Lịch sử rỗng | TK-C mở Lịch sử | Hiện trạng thái trống, không lỗi | Thấp | UI |
| EXT-EXP-01 | Xuất JSON | Bấm Xuất JSON | Tải tệp `<tên>_nutrition.json`, nội dung đúng công thức, dinh dưỡng mỗi phần, điểm | Cao | CN |
| EXT-EXP-02 | Xuất CSV mở được trên Excel | Bấm Xuất CSV, mở bằng Excel | Tiếng Việt có dấu hiển thị đúng (UTF-8 BOM) | Cao | CN |
| EXT-EXP-03 | Tên tệp có ký tự đặc biệt | Món tên "Cá hấp / xì dầu" | Tệp tải được, tên không chứa `/` | Thấp | LT |
| EXT-EXP-04 | Xuất khi chưa phân tích | Bấm Xuất | Có thông báo, không tải tệp rỗng | Thấp | LT |

## 10. Trung Tâm Dữ Liệu – khung chung (options)

| ID | Tiêu đề | Các bước | Kết quả mong đợi | Ưu tiên | Loại |
|---|---|---|---|---|---|
| EXT-DC-01 | Đủ 10 tab | Mở trang | Tổng quan, Hồ sơ & Dị ứng, Công thức, **Đã ăn**, **Lịch sử quét** (trước đây "Lịch sử phân tích"), Bữa ăn, Thống kê, Cân nặng, Sao lưu & Khôi phục, Quyền riêng tư | Cao | UI |
| EXT-DC-02 | Chưa đăng nhập | Đăng xuất rồi mở options | Hiện yêu cầu đăng nhập, không hiện dữ liệu cũ | Cao | BM |
| EXT-DC-03 | Điều hướng bằng bàn phím | Focus thanh tab, bấm ←/→ | Chuyển tab, `aria-selected` cập nhật | TB | KN |
| EXT-DC-04 | Thông báo cho trình đọc màn hình | Thực hiện thao tác lưu | Thông báo nằm trong vùng `aria-live` | Thấp | KN |
| EXT-DC-05 | Ngoại tuyến có bản sao | Mở tab Lịch sử khi online, tắt :8000, tải lại tab | Banner ngoại tuyến "bản sao lúc HH:MM, chưa cập nhật"; dữ liệu chỉ xem; mọi nút sửa/xóa bị khóa | Cao | CN |
| EXT-DC-06 | Ngoại tuyến chưa có bản sao | Xóa bản sao tạm, tắt :8000, mở tab Lịch sử | Báo lỗi rõ ràng (hiện chờ ~15 giây – ghi nhận nếu quá lâu) | TB | LT |
| EXT-DC-07 | Không có hàng đợi ghi khi ngoại tuyến | Ngoại tuyến, thử sửa dị ứng | Không cho sửa; bật lại backend thì không có thay đổi "ngầm" nào được gửi | Cao | BM |
| EXT-DC-08 | Hoàn tác xóa trong 8 giây | Xóa 1 bữa ăn, bấm Hoàn tác trong 8 giây | Bữa ăn quay lại; **không** có request DELETE nào được gửi | Cao | CN |
| EXT-DC-09 | Hết thời gian hoàn tác | Xóa 1 bữa ăn, chờ > 8 giây | Request DELETE được gửi; tải lại không còn mục | Cao | CN |
| EXT-DC-10 | Đóng trang khi đang chờ hoàn tác | Xóa, đóng tab ngay | Lệnh xóa vẫn được gửi (flush) | TB | LT |
| EXT-DC-11 | Lỗi khi xóa trễ | Xóa, tắt backend trước khi hết 8 giây | Toast "Không xóa được “…”: …" | TB | LT |
| EXT-DC-12 | Bị giới hạn tần suất | Xuất dữ liệu 11 lần trong 1 giờ | Lần 11 báo "Bạn thao tác quá nhiều lần…" (429) | TB | LT |
| EXT-DC-13 | Chỉ GET được thử lại | Mô phỏng lỗi mạng tạm thời cho POST/DELETE | GET được thử lại; POST/DELETE **không** tự gửi lại (tránh tạo trùng) | TB | LT |

## 11. Tab Tổng quan

| ID | Tiêu đề | Các bước | Kết quả mong đợi | Ưu tiên | Loại |
|---|---|---|---|---|---|
| EXT-OV-01 | Số liệu tổng | Mở tab với TK-A | Số lần phân tích, số công thức (theo nhóm), lần phân tích cũ/mới nhất, lượt Agent hôm nay / giới hạn | TB | CN |
| EXT-OV-02 | Dung lượng bản sao tạm | Mở tab sau khi tải các tab khác | Hiện dung lượng thật (không còn "0 KB") | Thấp | LT |
| EXT-OV-03 | Tài khoản mới | TK-C | Các số = 0, không lỗi | Thấp | LT |

## 12. Tab Lịch sử phân tích

| ID | Tiêu đề | Các bước | Dữ liệu | Kết quả mong đợi | Ưu tiên | Loại |
|---|---|---|---|---|---|---|
| EXT-HIST-01 | Tìm không phân biệt dấu | Gõ vào ô tìm | "ca hap" | Tìm thấy "Cá hấp xì dầu" | Cao | CN |
| EXT-HIST-02 | Lọc mức dị ứng | Chọn lần lượt Nghiêm trọng / Cảnh báo / Lưu ý / Không cảnh báo | — | Gửi `severity=CRITICAL/WARNING/NOTICE/NONE`; **không** lỗi 422 | Cao | LT |
| EXT-HIST-03 | Tag mức dị ứng | Xem danh sách | — | Mục an toàn: tag xanh "an toàn" (không còn tag đỏ "NONE"); NOTICE tag trung tính; WARNING/CRITICAL tag đỏ | TB | UI |
| EXT-HIST-04 | Lọc điểm | Điểm từ 50 đến 80 | 50, 80 | Chỉ mục có điểm trong [50, 80] | TB | CN |
| EXT-HIST-05 | Điểm min > max | Điểm từ 80 đến 50 | 80, 50 | Thông báo lỗi dễ hiểu, không vỡ giao diện | TB | LT |
| EXT-HIST-06 | Lọc ngày | Từ ngày > đến ngày | — | Thông báo lỗi; ngày hợp lệ thì lọc đúng | TB | LT |
| EXT-HIST-07 | Sắp xếp | Mới nhất / Cũ nhất / Điểm cao / Điểm thấp / Tên A-Z | — | Thứ tự đúng | TB | CN |
| EXT-HIST-08 | Phân trang | Có > 20 mục | Sang trang 2 | Đúng 20 mục/trang, tổng số đúng | TB | CN |
| EXT-HIST-09 | Chi tiết có xung đột dị ứng | Mở mục từng cảnh báo tôm | — | Liệt kê "nguyên liệu → mục hồ sơ", mức, "có thể chứa" khi LOW, lý do; điểm trước khi trừ và từng khoản trừ | Cao | CN |
| EXT-HIST-10 | Chi tiết PARTIAL | Mở mục có status PARTIAL | — | Có cảnh báo "chưa kiểm tra đầy đủ" và miễn trừ y tế | TB | CN |
| EXT-HIST-11 | Ghi vào bữa ăn từ chi tiết | Nhập số phần, bữa, ngày → Ghi | 1.5, Bữa trưa, hôm nay | Toast "Đã ghi “…” vào bữa ăn ngày …"; bữa ăn có trong tab Bữa ăn | Cao | TC |
| EXT-HIST-12 | Biên số phần | Nhập 0.05 / 0.1 / 20 / 20.5 | — | 0.1 và 20 hợp lệ; 0.05 và 20.5 bị chặn | TB | LT |
| EXT-HIST-13 | Ngày tương lai | Chọn ngày mai | — | Bị chặn (`max` = hôm nay) | Thấp | LT |
| EXT-HIST-14 | Bữa gợi ý theo giờ | Mở form lúc 7h / 12h / 19h | — | Gợi ý Bữa sáng / trưa / tối | Thấp | UI |
| EXT-HIST-15 | Link nguồn an toàn | Mục có `source_url` = `javascript:alert(1)` (nhập từ tệp sao lưu) | — | Hiện dạng chữ, **không** thành link bấm được; URL `http(s)` mới thành link | Cao | BM |
| EXT-HIST-16 | Xóa hàng loạt | Chọn nhiều mục → Xóa | — | Toast "Đã xóa N lần phân tích."; tối đa 200 mục mỗi lần | TB | CN |
| EXT-HIST-17 | Tải lịch sử JSON | Bấm tải | — | Tệp `lich-su-phan-tich-YYYY-MM-DD.json` | TB | CN |

## 13. Tab Công thức (yêu thích, tag, ghi chú)

| ID | Tiêu đề | Các bước | Dữ liệu | Kết quả mong đợi | Ưu tiên | Loại |
|---|---|---|---|---|---|---|
| EXT-REC-01 | Gom nhóm theo URL | Phân tích cùng một URL 3 lần, lần lượt kèm `?utm_source=x`, `#top`, `/` cuối | — | Chỉ 1 công thức, "3 lần phân tích" | Cao | CN |
| EXT-REC-02 | Gom nhóm theo tên khi không có URL | Phân tích bằng menu chuột phải 2 lần cùng tên | — | 1 nhóm | TB | CN |
| EXT-REC-03 | Đánh dấu yêu thích | Bấm ★ | — | Ngôi sao sáng; lọc "★ Yêu thích (n)" tăng 1 | TB | CN |
| EXT-REC-04 | Thêm tag | Gõ tag, Enter hoặc dấu phẩy | "giảm cân" | Tag hiện ra, có gợi ý từ tag đã dùng | TB | CN |
| EXT-REC-05 | Giới hạn tag | Thêm tag 11; tag 31 ký tự; "Healthy" khi đã có "healthy" | — | Tối đa 10 tag, mỗi tag ≤ 30 ký tự, bỏ trùng không phân biệt hoa thường | TB | LT |
| EXT-REC-06 | Ghi chú và bộ đếm ký tự | Gõ ghi chú 1000 rồi 1001 ký tự | — | Bộ đếm cập nhật; không vượt 1000 | TB | LT |
| EXT-REC-07 | Tìm trong ghi chú | Tìm từ chỉ có trong ghi chú | "nhà ngoại" | Công thức có ghi chú đó hiện ra (không phân biệt dấu) | TB | CN |
| EXT-REC-08 | Ghi chú giữ nguyên khi phân tích lại | Có ghi chú, phân tích lại cùng URL | — | Ghi chú, tag, ★ vẫn còn | Cao | CN |
| EXT-REC-09 | Xóa hết ghi chú/tag/★ | Bỏ hết 3 trường, Lưu | — | Ghi chú bị xóa; công thức vẫn còn | Thấp | LT |
| EXT-REC-10 | Lọc theo tag rồi xóa công thức cuối của tag | Lọc tag "keto", xóa công thức duy nhất có tag này | — | Bộ lọc tự bỏ, danh sách tải lại (không bị trống khó hiểu) | TB | LT |
| EXT-REC-11 | Xóa hàng loạt cần gõ XOA | Chọn nhiều, Xóa, gõ "xoa" / "XÓA" / "abc" | — | "xoa", "XÓA" được chấp nhận (không phân biệt hoa thường/dấu); "abc" không | Cao | BM |
| EXT-REC-12 | Xem phân tích gần nhất & mở trang gốc | Bấm 2 nút | — | Hiện chi tiết lần gần nhất (có nút ghi bữa ăn); "Mở trang gốc ↗" mở tab mới | Thấp | CN |

## 14. Tab Bữa ăn

| ID | Tiêu đề | Các bước | Dữ liệu | Kết quả mong đợi | Ưu tiên | Loại |
|---|---|---|---|---|---|---|
| EXT-ML-01 | Xem theo tháng | Chọn tháng | 2026-10 | Chỉ bữa ăn tháng 10 | TB | CN |
| EXT-ML-02 | Thêm bữa ăn | Điền ngày, tên, kcal, đạm → Thêm | hôm nay, "Phở", 450, 25 | Toast "Đã thêm bữa ăn."; có trong Macros | Cao | CN |
| EXT-ML-03 | Thiếu trường bắt buộc | Bỏ trống tên hoặc kcal | — | Trình duyệt chặn submit | TB | LT |
| EXT-ML-04 | Số âm | kcal = -10 | — | Bị chặn (`min=0`) | TB | LT |
| EXT-ML-05 | Tên dài | Tên 201 ký tự | — | Chỉ nhập được 200 ký tự | Thấp | LT |
| EXT-ML-06 | Sửa bữa ăn | Sửa kcal → Lưu | — | "Đã cập nhật bữa ăn." | TB | CN |
| EXT-ML-07 | Xóa có hoàn tác | Xóa → Hoàn tác | — | Như EXT-DC-08 | TB | CN |
| EXT-ML-08 | Xuất CSV bữa ăn | Bấm xuất CSV | — | Tệp CSV đúng tháng, mở được tiếng Việt | Thấp | CN |

## 15. Tab Thống kê

| ID | Tiêu đề | Các bước | Kết quả mong đợi | Ưu tiên | Loại |
|---|---|---|---|---|---|
| EXT-ST-01 | Chọn khoảng 7/30/90 ngày | Bấm lần lượt | Dữ liệu và biểu đồ đổi theo khoảng | TB | CN |
| EXT-ST-02 | Trung bình chỉ tính ngày có ghi | 7 ngày, chỉ ghi 2 ngày: 1800 và 2200 kcal | Calo trung bình = 2000 (không chia 7) | Cao | CN |
| EXT-ST-03 | Phân loại đạt/vượt/thiếu | Mục tiêu 2000: ngày 1900, 2200, 1700 | 1900 = đạt (±10%), 2200 = vượt, 1700 = thiếu | Cao | CN |
| EXT-ST-04 | Biên ±10% | Mục tiêu 2000: ngày 1800 và 2200 | Kiểm tra cả hai ngày biên được phân loại nhất quán với quy ước | TB | LT |
| EXT-ST-05 | Biểu đồ cột | Rê chuột lên cột | Màu theo mức; có đường mục tiêu nét đứt, dải ±10%; tooltip số liệu ngày | TB | UI |
| EXT-ST-06 | Nhãn ngày không chồng nhau | 30 ngày | Nhãn ngày cuối không dính nhãn trước (không có "08/1109/11") | Thấp | UI |
| EXT-ST-07 | Không theo dõi carb/béo | Macros không có mục tiêu carb/béo | Chỉ hiện thanh tiến độ đạm | Thấp | CN |
| EXT-ST-08 | Chạm giới hạn 1000 bữa | 90 ngày có > 1000 bữa | Có thông báo dữ liệu bị giới hạn | Thấp | LT |
| EXT-ST-09 | Múi giờ | Đặt múi giờ máy khác UTC, bữa ăn lúc 23h | Bữa ăn nằm đúng ngày, không lệch | TB | LT |
| EXT-ST-10 | Không có dữ liệu | TK-C | Hiện trạng thái trống, không chia cho 0 / NaN | TB | LT |

## 16. Tab Cân nặng

| ID | Tiêu đề | Các bước | Dữ liệu | Kết quả mong đợi | Ưu tiên | Loại |
|---|---|---|---|---|---|---|
| EXT-WT-01 | Thêm cân nặng | Ngày hôm nay, 65.5 → Lưu | 65.5 | Toast lưu thành công; điểm mới trên biểu đồ | Cao | CN |
| EXT-WT-02 | Cập nhật cùng ngày | Thêm lại cùng ngày 66 | 66 | Cập nhật, không tạo 2 bản ghi | TB | CN |
| EXT-WT-03 | Biên giá trị | 0.9 / 1 / 700 / 700.1 | — | 1 và 700 hợp lệ; 0.9 và 700.1 bị chặn | TB | LT |
| EXT-WT-04 | Ngày tương lai | Chọn ngày mai | — | Bị chặn | Thấp | LT |
| EXT-WT-05 | Biểu đồ xu hướng | ≥ 5 lần cân | — | Chấm từng lần cân + đường xu hướng làm mượt từ Macros; ô cân nặng xu hướng, kg/tuần, số lần cân trong 365 ngày | TB | UI |
| EXT-WT-06 | Xóa cân nặng | Xóa 1 mục | — | Có hoàn tác như EXT-DC-08 | Thấp | CN |

## 17. Tab Sao lưu & Khôi phục

| ID | Tiêu đề | Các bước | Kết quả mong đợi | Ưu tiên | Loại |
|---|---|---|---|---|---|
| EXT-BK-01 | Tạo bản sao lưu | Bấm Sao lưu | Tải tệp JSON có hồ sơ dị ứng, bữa ăn, cân nặng, lịch sử, ghi chú công thức | Cao | CN |
| EXT-BK-02 | Không chứa bí mật | Mở tệp sao lưu | Không có email, mật khẩu, token, khóa `password/token/secret/authorization` | Cao | BM |
| EXT-BK-03 | Xem trước trước khi khôi phục | Chọn tệp hợp lệ | Hiện số mục sẽ khôi phục từng loại (kể cả "Ghi chú công thức"), chưa ghi gì | Cao | CN |
| EXT-BK-04 | Khôi phục dạng gộp | Khôi phục vào tài khoản đang có dữ liệu | Dị ứng được **cộng thêm**; cân nặng ngày đã có **giữ nguyên**; bữa ăn/phân tích trùng bị bỏ qua; ghi chú: giữ ★, hợp tag, ghi chú cũ giữ nguyên | Cao | CN |
| EXT-BK-05 | Khôi phục lặp lại | Khôi phục cùng tệp 2 lần | Lần 2 không tạo bản ghi trùng | Cao | LT |
| EXT-BK-06 | Tệp không phải JSON | Chọn `.png` hoặc JSON hỏng | Báo tệp không hợp lệ, không gửi request | TB | LT |
| EXT-BK-07 | Sai định dạng / phiên bản | `format` khác hoặc `schema_version` = 2 | Bị từ chối với thông báo rõ | TB | LT |
| EXT-BK-08 | Một mục hỏng không làm hỏng cả lô | 1 mục lịch sử thiếu `compatibility_tier` | Bản xem trước không đếm mục đó; khôi phục phần còn lại, báo số mục bị từ chối | Cao | LT |
| EXT-BK-09 | Tệp quá lớn | Tệp > 20 MB (client) / > 8 MB phần lịch sử (server) | Báo "Tệp quá lớn…" | TB | LT |
| EXT-BK-10 | Tệp từ tài khoản khác | Sao lưu của TK-A khôi phục vào TK-B | Dữ liệu gán cho TK-B; id/chủ sở hữu trong tệp bị bỏ qua | Cao | BM |
| EXT-BK-11 | Tệp sao lưu cũ không có ghi chú | Tệp không có `recipe_notes` | Vẫn khôi phục được | TB | LT |
| EXT-BK-12 | Nội dung độc hại trong tệp | Tên món chứa `<script>` | Hiển thị như chữ, không chạy | Cao | BM |

## 18. Tab Quyền riêng tư

| ID | Tiêu đề | Các bước | Kết quả mong đợi | Ưu tiên | Loại |
|---|---|---|---|---|---|
| EXT-PV-01 | Xóa bản sao tạm | Bấm "Xóa bản sao tạm" | Toast "Đã xóa N mục."; ngoại tuyến sau đó không còn dữ liệu cũ | TB | CN |
| EXT-PV-02 | Xóa dữ liệu trên máy chủ AI – gõ đúng XOA | Bấm "Xóa toàn bộ dữ liệu trên máy chủ AI", gõ `XOA` | Toast "Đã xóa N lần phân tích."; lịch sử quét, danh sách "Đã ăn", yêu thích/tag/ghi chú, lượt trợ lý trống; bản sao tạm bị xóa | Cao | CN |
| EXT-PV-03 | Xóa lịch sử AI – gõ sai | Gõ "XOAA" / để trống | Không xóa | Cao | BM |
| EXT-PV-04 | Xóa lịch sử AI không ảnh hưởng Macros | Sau EXT-PV-02 | Bữa ăn, cân nặng, dị ứng trong Macros vẫn còn | Cao | TC |
| EXT-PV-05 | Xóa tài khoản – đúng mật khẩu | Nhập mật khẩu → xác nhận | Thứ tự: kiểm tra mật khẩu → xóa dữ liệu AI → xóa tài khoản Macros; đăng xuất; đăng nhập lại thất bại | Cao | CN |
| EXT-PV-06 | Xóa tài khoản – sai mật khẩu | Nhập sai | Báo sai mật khẩu; **không** xóa gì, không đăng xuất | Cao | BM |
| EXT-PV-07 | Giới hạn xóa tất cả | Xóa lịch sử AI 4 lần trong 1 giờ | Lần 4 bị 429 | Thấp | LT |

## 19. Bảo mật & cô lập dữ liệu

| ID | Tiêu đề | Các bước | Kết quả mong đợi | Ưu tiên | Loại |
|---|---|---|---|---|---|
| EXT-SEC-01 | Không có khóa API trong extension | Tìm "API_KEY", "GEMINI", "sk-" trong `extension/` | Không có khóa LLM nào | Cao | BM |
| EXT-SEC-02 | Cô lập giữa người dùng | TK-A phân tích món X; đăng xuất, đăng nhập TK-B | TK-B không thấy lịch sử/công thức/ghi chú của TK-A ở popup lẫn options | Cao | BM |
| EXT-SEC-03 | Bản sao tạm không lộ sang người khác | TK-A dùng options (có cache), đăng xuất, TK-B đăng nhập rồi ngắt mạng | Không hiện dữ liệu của TK-A | Cao | BM |
| EXT-SEC-04 | Truy cập công thức của người khác | Lấy `recipe_id` của TK-A, đăng nhập TK-B, gọi xuất/ghi bữa ăn với id đó | Báo "Không tìm thấy công thức" (404) | Cao | BM |
| EXT-SEC-05 | Token chỉ gửi tới 2 dịch vụ | Network khi dùng extension trên trang bên thứ ba | Header `Authorization` chỉ gửi tới :8000 và :8001 | Cao | BM |
| EXT-SEC-06 | Trang web không giả lệnh được | Trên trang lạ, gọi `chrome.runtime.sendMessage` / `window.postMessage` giả `EXTRACT_RECIPES` | Trang thường không gửi được message tới extension; không có hành vi ngoài ý muốn | TB | BM |

## 20. Tương thích & phi chức năng

| ID | Tiêu đề | Các bước | Kết quả mong đợi | Ưu tiên | Loại |
|---|---|---|---|---|---|
| EXT-NF-01 | Trang thật phổ biến | Thử trên Cookpad, AllRecipes, BBC Food, vietnamnet (món ăn) | Quét được tên và nguyên liệu; ghi lại trang nào thất bại | Cao | TC |
| EXT-NF-02 | Trang có CSP chặt | Mở trang có CSP nghiêm ngặt | Content script vẫn chạy (không tải script ngoài) | TB | LT |
| EXT-NF-03 | Thời gian phản hồi phân tích | Đo từ mở popup đến khi có điểm | Có trạng thái chờ; ghi nhận thời gian (mục tiêu < 10 giây khi có LLM) | TB | LT |
| EXT-NF-04 | Hiệu năng dữ liệu lớn | Tài khoản có ~1000 bữa ăn, ~500 lịch sử | Tab Bữa ăn, Thống kê, Lịch sử vẫn dùng được, không treo trình duyệt | Thấp | LT |
| EXT-NF-05 | Không ảnh hưởng trang web | Duyệt trang bình thường có extension | Không đổi bố cục trang (ngoài widget), không lỗi console do extension | TB | LT |
| EXT-NF-06 | Kích thước popup / side panel | Mở ở popup và side panel hẹp | Không tràn ngang, chữ không bị cắt | Thấp | UI |
| EXT-NF-07 | Không dùng phông ngoài ở options | Network khi mở options | Không có request tới Google Fonts / CDN | Thấp | BM |

---

## 21. Unit test tự động đã có (đối chiếu)

Chạy: `node --test extension/tests/*.test.js` (112 test theo dev log 09/11/2026).

| Module | Tệp test | Test case thủ công liên quan |
|---|---|---|
| `dietary_rules.js` | `dietary_rules.test.js` | EXT-DIET-03 → 06 |
| `ingredient_filter.js` | `ingredient_filter.test.js` | EXT-SCAN-05 → 07 |
| `shopping_quantity.js` | `shopping_quantity.test.js` | EXT-SHOP-01 → 03 |
| `data_client.js` | `data_client.test.js` | EXT-AUTH-14, 16; EXT-DC-13 |
| `local_cache.js` | `local_cache.test.js` | EXT-DC-05, EXT-SEC-03 |
| `undo_queue.js` | `undo_queue.test.js` | EXT-DC-08 → 11 |
| `backup_format.js` | `backup_format.test.js` | EXT-BK-02 → 12 |
| `confirm_dialog.js` | `confirm_dialog.test.js` | EXT-REC-11, EXT-PV-02, 03 |
| `nutrition_stats.js` | `nutrition_stats.test.js` | EXT-ST-02 → 04, 09 |

**Khoảng trống chưa có test tự động:** `popup.js`, `options.js`, `content_script.js`, `service_worker.js` (chỉ kiểm thử tay). Các case Ưu tiên **Cao** ở mục 2, 3, 5, 6 nên được ưu tiên tự động hóa bằng Puppeteer/Playwright với extension đã nạp.

## 23. Case bổ sung cho tính năng ngày 09–10/11 (thêm sau lần chạy 10/11)

| ID | Tiêu đề | Mong đợi |
|---|---|---|
| EXT-EAT-01 | Tab Đã ăn: mặc định 7 ngày | Các ô tổng (số bữa, số ngày, kcal) khớp `GET /me/eaten`, tính trên **mọi** kết quả lọc, không chỉ trang hiện tại |
| EXT-EAT-02 | Lọc "Tất cả" | Tổng ≥ tổng 7 ngày |
| EXT-EAT-03 | Tìm không dấu | "ton rang" tìm ra "Tôm rang" |
| EXT-EAT-04 | Khoảng tùy chọn sai | Từ ngày > Đến ngày → báo lỗi tại chỗ |
| EXT-EAT-05 | Xem phân tích | Mở lần quét gốc (có điểm, nguyên liệu); lần quét đã xóa hiện "phân tích đã xóa" |
| EXT-EAT-06 | Tải CSV | Tệp `da-an-YYYY-MM-DD.csv`, có BOM UTF-8, đủ số dòng |
| EXT-EAT-07 | Xóa rồi Hoàn tác trong 8 giây | Không có request DELETE |
| EXT-EAT-08 | Xóa, để hết 8 giây | Bữa tương ứng trong Macros **và** mục "đã ăn" đều bị xóa |
| EXT-EAT-09 | Xóa một bữa ở tab Bữa ăn | Mục "đã ăn" tương ứng cũng biến mất |
| EXT-EAT-10 | Sao lưu/khôi phục mang theo "Đã ăn" | Bản xem trước có dòng "Món đã ăn"; khôi phục gộp, không trùng |
| EXT-MEAL-05 | Ghi bữa ăn → lưu vào "Đã ăn" | Thông báo nhắc mục "Đã ăn"; `/me/eaten` có đúng 1 mục, đúng số phần |
| EXT-MEAL-06 | Chống bấm đúp | Nút khóa trong lúc đang gửi |
| EXT-MEAL-07 | Món đã ghi trong ngày | 409 → hộp xác nhận "Món này đã được ghi N lần vào ngày …"; Hủy → không ghi, báo "Chưa ghi" |
| EXT-MEAL-08 | Xác nhận ghi thêm | Đồng ý → ghi thêm 1 bữa |
| EXT-MEAL-09 | Một lần ghi > 3.000 kcal | Hộp xác nhận nêu số phần của công thức; Hủy → không ghi |
| EXT-MEAL-10 | Xóa lịch sử quét | Danh sách "Đã ăn" vẫn còn nguyên |
| EXT-HIST-00 | Tên tab và cột | Tab "Lịch sử quét" có cột "Đã ăn?" |
| EXT-HIST-03b | Tag "an toàn" chỉ khi kiểm đủ | Hồ sơ không có dị ứng/bệnh lý (status OK) → "an toàn"; có dị ứng mà AI không chạy (PARTIAL) → "chưa kiểm tra đủ" |
| EXT-REC-13 | Lọc công thức "Đã ăn" / "Chỉ quét, chưa ăn" | Số lượng khớp `GET /me/recipes?eaten=` |
| EXT-ML-09 | Nhãn bữa cần xem lại | Bữa trùng, bữa > 5.000 kcal, bữa thuộc ngày bất thường có nhãn và dòng tóm tắt |
| EXT-ML-10 | Các loại nhãn | "trùng", "> 5.000 kcal" (lớn hơn, bữa đúng 5.000 không bị gắn), "ngày bất thường" |
| EXT-ML-11 | Bộ lọc "Chỉ bữa cần xem lại" | Chỉ hiện các bữa có nhãn |
| EXT-ML-12 | Chọn mọi bữa cần xem lại → Xóa hàng loạt | Hộp xác nhận liệt kê tổng kcal, gõ `XOA`; các bữa bị xóa ở Macros; báo "Đã xóa N bữa."; bản đầu của nhóm trùng được giữ |
| EXT-ST-11 | Thẻ ngày bất thường | Liệt kê ngày, tổng kcal, bữa lớn nhất; các ngày này không vào trung bình |
| EXT-ST-12 | Ô "Vẫn tính các ngày này" | Bật → trung bình tính cả ngày bất thường |
| EXT-ST-13 | Nút "↻ Làm mới" | Có mặt và tải lại số liệu |
| EXT-ST-14 | Thang biểu đồ | Chia theo mục tiêu ×1,2 và ngày bình thường, cột ngày bất thường bị cắt |
| EXT-ST-15 | Nút nhảy sang tab Bữa ăn | Mở đúng tháng chứa ngày bất thường |
| EXT-PV-00 | Mô tả tab Quyền riêng tư | Nêu đúng những gì bị xóa (lịch sử quét, "Đã ăn", yêu thích/tag/ghi chú, lượt trợ lý) và những gì được giữ (Macros) |
| EXT-ALG-11 | "3 tép tỏi" không bị coi là tôm | 0 xung đột với người dị ứng tôm |
| EXT-ALG-12 | "200g tép đồng" vẫn bị báo tôm | CRITICAL/HIGH |
| EXT-CTX-05 | Menu chuột phải bỏ qua mục khác / vùng chọn rỗng | Không lưu gì |
| EXT-PROFILE-01 | Tab Hồ sơ & Dị ứng (options): trùng, quá 60 ký tự, lưu | Lỗi tại chỗ, ô giữ chữ đã gõ; lưu không đổi mục tiêu calo/macro |

> Lưu ý: nhóm case ở mục 23 chạy được trong lần 10/11 với kết quả ✅ (xem TEST_RESULTS.md mục 7). Ba case gốc đang ❌ là EXT-DIET-11 (BUG-15), EXT-CTX-02 (BUG-17), EXT-ML-08 (BUG-16).

## 22. Tổng hợp

| Nhóm | Số case |
|---|---|
| 1. Cài đặt | 5 |
| 2. Đăng nhập / Phiên | 16 |
| 3. Quét công thức | 15 |
| 4. Menu chuột phải | 4 |
| 5. Phân tích | 11 |
| 6. Dị ứng & tô sáng | 10 |
| 7. Hồ sơ dị ứng | 12 |
| 8. Bữa ăn / Thay thế / Đi chợ | 13 |
| 9. Lịch sử & Xuất | 9 |
| 10. Trung Tâm Dữ Liệu chung | 13 |
| 11–18. Các tab options | 75 |
| 19. Bảo mật | 6 |
| 20. Phi chức năng | 7 |
| **Tổng (196 case gốc)** | **196** |
| 23. Case bổ sung (tính năng mới) | 33 |
