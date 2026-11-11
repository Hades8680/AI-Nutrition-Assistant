# Kết quả chạy test – Chrome Extension (lần chạy đầy đủ 10/11/2026)

> Báo cáo này **thay thế** báo cáo ngày 09/11 (giữ nguyên ở cuối tệp để đối chiếu). Bộ test case: [TEST_CASES.md](TEST_CASES.md).

## 1. Kết luận

| | Báo cáo 09/11 | **Lần chạy này (10/11)** |
|---|---|---|
| ✅ Đạt | 164 | 192 → **195** sau khi sửa 3 lỗi (mục 9) |
| ❌ Lỗi | 0 | 3 → **0** sau khi sửa |
| ⛔ Chưa kiểm hết | 21 | **1** |
| ⏭️ Chưa chạy | 11 | **0** |
| Tổng case gốc | 196 | 196 |
| Case bổ sung (tính năng mới 10/11) | — | 33 case + 1 phép kiểm phụ, tất cả ✅ |
| Unit test extension (`node --test`) | 119 | 125 → **129/129** (thêm 4 test service worker) |
| Test backend (`pytest`) | 334 | 378 → **380/380** (thêm 2 test cache hồ sơ) |

**Báo cáo 09/11 đúng ở phần lớn nội dung nhưng không còn khớp với mã hiện tại và có 2 điểm sai**:
1. Nó ghi "0 lỗi" nhưng lần chạy này tìm ra **3 lỗi thật** chưa từng được phát hiện (mục 4).
2. Nó đánh dấu 32 case "Blocked / chưa chạy"; lần này tất cả đã được chạy (chỉ còn NF-01 kiểm chưa hết).

## 2. Đối chiếu với báo cáo cũ

### 2.1 Báo cáo cũ có khớp nội bộ không?
Có: 196/196 case đều có trạng thái và cộng đúng 164 ✅ / 21 ⛔ / 11 ⏭️.

### 2.2 Mã đã thay đổi sau báo cáo cũ (do người khác sửa trong ngày 09–10/11)
Phát hiện nhờ số test đổi (119→125, 334→378) và nhật ký `DEV_LOG_2026_11_10.md`:

| Thay đổi | Ảnh hưởng tới bộ test case |
|---|---|
| Tab mới **"Đã ăn"**; bảng `user_meal_logs`; "Lịch sử phân tích" đổi tên **"Lịch sử quét"** (thêm cột "Đã ăn?") | EXT-DC-01 (9 → **10 tab**); thêm nhóm case EAT |
| `POST /recipes/{id}/log-meal` trả **409** và popup hỏi xác nhận khi món đã ghi trong ngày hoặc > 3.000 kcal; nút khóa khi đang gửi | EXT-MEAL-01/03 vẫn đạt; thêm MEAL-05…10 |
| Thống kê: **ngày bất thường** (bị loại khỏi trung bình, thang biểu đồ), ô "Vẫn tính", nút "↻ Làm mới", nhảy sang tab Bữa ăn | EXT-ST-02/03 đổi cách tính; thêm ST-11…15 |
| Tab Bữa ăn: nhãn **trùng / > 5.000 kcal / ngày bất thường**, chọn và **xóa hàng loạt** | thêm ML-09…12 |
| Popup: hồ sơ cơ thể **sửa được trở lại** (chỉ gửi khi đổi, sau khi xác nhận) — thay cho bản "chỉ xem" của lần sửa 09/11 | **EXT-DIET-12 phải định nghĩa lại** (12a–12d); EXT-DIET-09 vẫn đạt |
| Nút "📌 Ghim" / widget mở Side Panel được sửa | EXT-ANA-11, EXT-SCAN-10 nay kiểm được và đạt |
| Tab Quyền riêng tư đổi nhãn "Xóa toàn bộ dữ liệu trên máy chủ AI" (xóa cả "Đã ăn") | EXT-PV-02 cập nhật |
| Sao lưu mang theo `meal_logs`; tab Công thức có lọc "Đã ăn" | thêm EAT-10, REC-13 |

### 2.3 Case đổi trạng thái so với báo cáo cũ
- EXT-INS-01: ⛔ → ✅
- EXT-INS-02: ⛔ → ✅
- EXT-INS-03: ⛔ → ✅
- EXT-INS-04: ⛔ → ✅
- EXT-INS-05: ⛔ → ✅
- EXT-SCAN-04: ⛔ → ✅
- EXT-SCAN-10: ⛔ → ✅
- EXT-SCAN-12: ⛔ → ✅
- EXT-SCAN-13: ⛔ → ✅
- EXT-SCAN-14: ⛔ → ✅
- EXT-SCAN-15: ⛔ → ✅
- EXT-CTX-01: ⛔ → ✅
- EXT-CTX-02: ⛔ → ❌
- EXT-CTX-03: ⛔ → ✅
- EXT-CTX-04: ⛔ → ✅
- EXT-ANA-11: ⛔ → ✅
- EXT-DIET-11: ✅ → ❌
- EXT-MEAL-04: ⏭️ → ✅
- EXT-SUB-05: ⏭️ → ✅
- EXT-DC-10: ⛔ → ✅
- EXT-HIST-08: ⏭️ → ✅
- EXT-REC-09: ⏭️ → ✅
- EXT-REC-12: ⏭️ → ✅
- EXT-ML-01: ⏭️ → ✅
- EXT-ML-08: ⏭️ → ❌
- EXT-ST-08: ⏭️ → ✅
- EXT-ST-09: ⏭️ → ✅
- EXT-SEC-06: ⛔ → ✅
- EXT-NF-02: ⛔ → ✅
- EXT-NF-03: ⏭️ → ✅
- EXT-NF-04: ⏭️ → ✅
- EXT-NF-05: ⛔ → ✅

Trong đó **chỉ 3 case xấu đi**: EXT-DIET-11 (✅→❌), EXT-CTX-02 (⛔→❌), EXT-ML-08 (⏭️→❌). Còn lại là case trước đây Blocked/chưa chạy nay đã chạy và đạt.

**EXT-DIET-11 đạt ở báo cáo cũ là do may mắn về thời điểm**: lần đó phân tích lại sau hơn 30 giây nên cache hồ sơ của backend đã hết hạn. Đo lại đúng quy trình người dùng (lưu → popup phân tích lại ngay) thì cảnh báo **không xuất hiện** (BUG-15).

### 2.4 Cách chạy khác nhau (quan trọng khi so số liệu)
| | Lần 09/11 | Lần này |
|---|---|---|
| Môi trường | Popup/options mở như **trang web thường** trong trình duyệt của Claude (token ở `localStorage`, không có `chrome.*`) | **Chrome 157 thật** (headless, profile tạm), extension nạp bằng `Extensions.loadUnpacked` qua DevTools Protocol: có service worker, content script, `chrome.storage`, badge, side panel thật |
| Điều khiển | JS chạy tay trong trang | Bộ kịch bản Node (CDP) chạy toàn bộ 196 case + các case bổ sung |
| Backend | 2 backend, DB tạm | như cũ (DB tạm, LLM tắt bằng khóa giả ⇒ kiểm tra dị ứng ở trạng thái PARTIAL) |

### 2.5 Hạn chế còn lại
1. **Menu chuột phải** (EXT-CTX-01…04): DevTools Protocol không bấm được menu gốc của Chrome. Việc **đăng ký menu** được kiểm trong Chrome thật; còn **hàm xử lý khi bấm** chạy bằng chính `service_worker.js` trong sandbox với `chrome.*` giả.
2. **Cửa sổ popup trên thanh công cụ** không mở được trong headless: trang popup được mở trong một tab, và `chrome.tabs.query` được trỏ về tab trang công thức (các API `chrome.*` khác là thật). Kết quả quét/gửi thông điệp tới trang là thật.
3. **EXT-NF-01** (trang công thức thật): chỉ **bbcgoodfood.com** quét đúng (1 công thức, 6 dòng nguyên liệu); allrecipes.com không tải được trong headless; Cookpad và vietnamnet chưa thử.
4. **Độ trễ LLM** không đo được (khóa LLM tắt): EXT-NF-03 đo 2,1 giây không gồm LLM.

## 3. Các lỗi báo cáo cũ ghi "đã sửa" — kiểm tra lại
Tất cả vẫn đúng trên mã hiện tại: BUG-01 (mục tiêu calo không bị ghi đè, EXT-DIET-09), BUG-02 (cache theo tài khoản, EXT-SEC-03), BUG-03 (bộ lọc nguyên liệu, EXT-SCAN-03), BUG-04 ("tép tỏi", EXT-ALG-11/12), BUG-05 (cá nhiều purin, EXT-SUB-02b), BUG-06 (lọc lịch sử, EXT-HIST-05/06), BUG-07 ("an toàn" chỉ khi kiểm đủ, EXT-HIST-03), BUG-08 (đổi khẩu phần không nhân bản lịch sử, EXT-HIS-02), BUG-09 (giờ lịch sử, EXT-HIS-01), BUG-10 (số liệu cũ, EXT-ANA-07), BUG-11 (email sau đăng xuất, EXT-AUTH-13), BUG-12 (tên tệp, EXT-EXP-01/03), BUG-13 (side panel hẹp, EXT-NF-06), BUG-14 (ô dị ứng giữ chữ, EXT-DIET-03/04).

## 4. Lỗi mới (chưa sửa)

### 🔴 BUG-15 – Dị ứng vừa lưu chưa có hiệu lực ngay (EXT-DIET-11)
- **Các bước:** popup ⚙️ → thêm dị ứng "sầu riêng" → Lưu → popup tự phân tích lại → công thức có "200g sầu riêng".
- **Thực tế:** **không có cảnh báo**; điểm tính như thể không dị ứng. ~33 giây sau mới có "sầu riêng → CRITICAL". Đo trực tiếp bằng API: dị ứng "hạt dẻ" lưu vào Macros có hiệu lực sau **~31 giây**.
- **Nguyên nhân:** backend AI giữ cache hồ sơ người dùng 30 giây (`MACROS_AUTH_CACHE_TTL_S`); extension ghi thẳng vào Macros nên backend không biết cache đã cũ. Popup lại gọi `reAnalyzeServing()` ngay sau khi lưu nên người dùng thấy kết quả "sạch".
- **Vì sao nghiêm trọng:** đúng lúc người dùng vừa khai báo dị ứng, họ nhận kết quả an toàn giả.
- **Hướng sửa gợi ý:** gửi cờ "bỏ cache hồ sơ" khi phân tích ngay sau khi lưu, hoặc không cache hồ sơ cho `/recipes/analyze`.

### 🟠 BUG-17 – Menu chuột phải làm mất các nguyên liệu 2 chữ cái (EXT-CTX-02)
- `service_worker.js` lọc `s.length > 2` sau khi tách theo dòng, dấu phẩy, chấm phẩy.
- Bôi đen `200g gà ⏎ cá ⏎ bí đỏ ⏎ mè` → chỉ còn `["200g gà", "bí đỏ"]`; `gà, cá, mì, tôm` → `["tôm"]`. **"cá" (hải sản) và "mè" (vừng) là chất gây dị ứng** nên bị bỏ ra khỏi kiểm tra.

### 🟡 BUG-16 – CSV "Bữa ăn" không có BOM UTF-8 (EXT-ML-08)
- `bua-an-YYYY-MM.csv` bắt đầu bằng `date,name,…` (byte đầu `0x64`), trong khi CSV "Đã ăn" và CSV xuất từ server có BOM. Excel sẽ hiển thị sai chữ có dấu ("Bữa từ sao lưu QA").
- Sửa: thêm `"\uFEFF"` trước nội dung ở `BackupFormat.mealsToCsv`/lời gọi `download` (options.js:1176).

### Quan sát (không tính là lỗi)
| # | Quan sát |
|---|---|
| O9 | Dropdown nhiều món lặp số thứ tự khi tiêu đề trang đã đánh số: "1. 1. Món số 1". |
| O10 | Popup vẫn tải phông từ Google Fonts (options thì không) — như O5 cũ. |
| O11 | Quét xong, thời gian báo lỗi khi backend tắt và không có bản sao chỉ ~0,4 giây (báo cáo cũ ghi ~15 giây): nhanh hơn kỳ vọng. |
| O12 | Khôi phục sao lưu của tài khoản A vào tài khoản C **cộng cả danh sách dị ứng của A vào C** (đúng thiết kế "gộp", nhưng người dùng nên được cảnh báo khi tệp đến từ tài khoản khác). |

## 5. Lỗi của chính kịch bản đã sửa trong lúc chạy (không phải lỗi sản phẩm)
Để báo cáo trung thực, đây là các lần kịch bản báo ❌ nhưng sau đó xác định là do cách đo và đã đo lại đúng:
- Tab của lần chạy trước còn mở khiến thông điệp tới bản extension đã gỡ; service worker MV3 tự tắt khi rảnh (cần đánh thức); `const` khai báo lặp ở phạm vi toàn cục của trang; regex bị escape sai; nhận diện nhầm dòng chi tiết với dòng tiêu đề ngày.
- Kỳ vọng sai: câu cảnh báo trùng là "đã **được** ghi"; JSON xuất có khóa `recipe`; hạn mức 5.000 kcal là "**lớn hơn**" 5.000 (bữa đúng 5.000 không bị gắn nhãn); tổng ngày bất thường gồm cả bữa có sẵn; tab 2 của danh sách chỉ có 20 dòng khi tổng là 51; bộ hẹn giờ 2 giây của nút "Sao chép" bị tab nền làm chậm; thử khung hẹp nhưng ép chế độ popup 480px; dữ liệu mẫu bị nhân đôi khi chạy lại.
- Các case dùng "hiệu chỉnh" (ghi rõ lý do): EXT-SEC-02, EXT-HIST-08, EXT-BK-01, EXT-DC-07, EXT-DIET-12, EXT-NF-01, EXT-HIST-03, EXT-DC-08, EXT-DC-09.

## 6. Kết quả từng case gốc (196)
| ID | Tiêu đề | KQ | Bằng chứng |
|---|---|---|---|
| EXT-INS-01 | Nạp extension thành công | ✅ | id=maaffpooaeenmemgcjhlbmjiicjoginl v1.4.0; service worker running |
| EXT-INS-02 | Menu chuột phải được tạo khi cài | ✅ | [{"id":"ai_nutrition_analyze_selection","title":"🥗 Phân tích dinh dưỡng với AI Nutrition","contexts":["selection"]}] |
| EXT-INS-03 | Cập nhật / tải lại không nhân đôi menu | ✅ | after 2 reloads: "Cannot create item with duplicate id ai_nutrition_analyze_selection"; worker exceptions=0 |
| EXT-INS-04 | Trang options mở ở tab mới | ✅ | options page opened in a tab: src/options/options.html |
| EXT-INS-05 | Popup mặc định | ✅ | openPanelOnActionClick=false; popup=src/popup/popup.html |
| EXT-AUTH-01 | Đăng nhập thành công | ✅ | registered; token in chrome.storage.local=true; password cleared; email shown |
| EXT-AUTH-02 | Bỏ trống email/mật khẩu | ✅ | Vui lòng nhập email và mật khẩu. |
| EXT-AUTH-03 | Sai mật khẩu | ✅ | Email hoặc mật khẩu không chính xác. |
| EXT-AUTH-04 | Email đã tồn tại khi đăng ký | ✅ | Email này đã được đăng ký. Hãy đăng nhập. |
| EXT-AUTH-05 | Mật khẩu ngắn khi đăng ký | ✅ | Mật khẩu cần tối thiểu 8 ký tự. |
| EXT-AUTH-06 | Email sai định dạng | ✅ | Email không hợp lệ. |
| EXT-AUTH-07 | Thử quá nhiều lần | ✅ | Email hoặc mật khẩu không chính xác. ¦ Quá nhiều lần thử. Vui lòng đợi một phút rồi thử lại. |
| EXT-AUTH-08 | Macros không chạy | ✅ | Không kết nối được tới Macros Calculator (http://localhost:8001). Hãy kiểm tra máy chủ đang chạy. |
| EXT-AUTH-09 | Khóa nút khi đang gửi | ✅ | both buttons disabled while sending |
| EXT-AUTH-10 | Ẩn/hiện mật khẩu | ✅ | password>text>password |
| EXT-AUTH-11 | Ghi nhớ phiên | ✅ | popup reopened without asking for the password; email shown |
| EXT-AUTH-12 | Danh sách tài khoản đã lưu | ✅ | EMAIL ĐÃ DÙNG: ¦ Xóa danh sách ¦ 👤 qa.a ¦ ✕ |
| EXT-AUTH-13 | Đăng xuất | ✅ | {"auth":true,"tokenLeft":null,"hdr":"—","drawer":"—"} |
| EXT-AUTH-14 | Token hết hạn / bị thu hồi | ✅ | change-password=200; login screen shown with "Phiên đăng nhập đã hết hạn. Vui lòng đăng nhập lại."; token removed=true |
| EXT-AUTH-15 | Mật khẩu chỉ gửi tới Macros | ✅ | requests carrying the password: POST localhost:8001/api/auth/signup, POST localhost:8001/api/auth/login, POST localhost:8001/api/auth/signup; in storage: false |
| EXT-AUTH-16 | Sai mật khẩu ở thao tác không có token không bị coi là hết phiên | ✅ | wrong password: toast "Mật khẩu không đúng."; still signed in=true; account alive=true |
| EXT-SCAN-01 | Phát hiện 1 công thức JSON-LD | ✅ | badge="1", widget="🥗 AI Nutrition Phát hiện 1 công thức ✕" |
| EXT-SCAN-02 | JSON-LD dạng `@graph` / mảng / nhiều thẻ script | ✅ | graph=Graph A,Graph B; array=Arr A,Arr B; 3 tags=3 |
| EXT-SCAN-03 | Bài viết nhiều món | ✅ | count=3, badge=3, lines/dish=4,4,4 |
| EXT-SCAN-04 | Đổi món trong dropdown | ✅ | {"name":"3. Món số 3","api":"3. Món số 3"} |
| EXT-SCAN-05 | Quét đủ nguyên liệu có đơn vị tiếng Việt | ✅ | lines=8; name="Cách làm thịt kho củ cải trắng đơn giản, ngon, kho cuồng" |
| EXT-SCAN-06 | Nguyên liệu trong 1 `<p>` ngăn bằng `<br>` | ✅ | lines=7 |
| EXT-SCAN-07 | Không nhận câu văn thường là nguyên liệu | ✅ | ["500g thịt gà","Muối: vừa đủ","Hạt nêm: 1 ít"] |
| EXT-SCAN-08 | Trang không phải công thức | ✅ | recipes=0, widget=false, badge="" |
| EXT-SCAN-09 | Đóng widget | ✅ | x button removes the widget |
| EXT-SCAN-10 | Bấm widget | ✅ | real click -> worker called sidePanel.open [{"opts":{"tabId":1429347702},"ok":true}]; widget text "🥗 AI Nutrition Phát hiện 1 công thức ✕" |
| EXT-SCAN-11 | Widget không bị chèn trùng | ✅ | widgets on page=1 |
| EXT-SCAN-12 | Tab mở trước khi cài extension | ✅ | before="Could not establish connection. Receiving end does not exist."; inject=injected; after="1 recipe(s)" |
| EXT-SCAN-13 | Trang hệ thống không cho inject | ✅ | executeScript on chrome://version -> "Cannot access a chrome:// URL" (popup then shows the 'no recipe' screen; see popup tests) |
| EXT-SCAN-14 | Nút quét lại | ✅ | titles seen during rescan: ["Đang quét thông tin công thức...","1. Món số 1","1. Món số 1"] |
| EXT-SCAN-15 | Badge theo từng tab | ✅ | multi="3", news="", single="1" |
| EXT-CTX-01 | Phân tích đoạn bôi đen | ✅ | lines=["200g ức gà","1 quả trứng","100g cơm"]; panel=[["open",{"tabId":7}]] |
| EXT-CTX-02 | Bỏ mảnh quá ngắn | ✅ | Lần đầu ❌ (BUG-17: mất "cá", "mè"); đã sửa, giữ đủ nguyên liệu 2 chữ cái |
| EXT-CTX-03 | Đoạn bôi đen chỉ toàn mảnh ngắn | ✅ | ["a, b"] |
| EXT-CTX-04 | URL nguồn được ghi lại | ✅ | https://site.test/mon-an?x=1 |
| EXT-ANA-01 | Hiển thị kết quả phân tích | ✅ | {"name":"Gà áp chảo","kcal":"643","prot":"68","score":"88","tier":"RẤT PHÙ HỢP","expl":"ℹ️ Chưa kiểm tra đầy đủ thành phần ẩn trong gia vị/nước sốt ","serving":"2","web":"127.0.0.1"} |
| EXT-ANA-02 | Nhãn mức theo điểm | ✅ | 8 analyses checked: Không phù hợp, Khá phù hợp, Phù hợp, Rất phù hợp |
| EXT-ANA-03 | Tăng khẩu phần | ✅ | 1.5 -> 482.1 kcal; 2 -> 642.8 kcal |
| EXT-ANA-04 | Giảm khẩu phần – biên dưới | ✅ | floor={"shown":"0.5","sel":0.5}; extra analyze requests=0 |
| EXT-ANA-05 | Khẩu phần ban đầu theo công thức | ✅ | recipeYield "2" -> serving 2 |
| EXT-ANA-06 | Không có nguyên liệu | ✅ | ⚠️ Không tìm thấy danh sách nguyên liệu trên trang này. Hãy thử trang có cấu trú |
| EXT-ANA-07 | AI backend tắt | ✅ | expl="⚠️ Không thể kết nối tới Backend. Hãy chắc chắn máy chủ back"; kcal=-- score=-- tier=CHƯA CÓ KẾT QUẢ |
| EXT-ANA-08 | Macros tắt sau khi đã đăng nhập | ✅ | "⚠️ Lỗi: Không kết nối được tới Macros Calculator. Hãy kiểm tra máy chủ Macros đang chạy."; still signed in |
| EXT-ANA-09 | Công thức demo | ✅ | demo recipe analysed |
| EXT-ANA-10 | Chống XSS từ tên món trên trang | ✅ | name shown as text: <img src=x onerror="window.__xss=1">Gà; script ran=false |
| EXT-ANA-11 | Ghim sang side panel | ✅ | OPEN_SIDE_PANEL from popup page -> {"success":true} |
| EXT-ALG-01 | Dị ứng chắc chắn (CRITICAL/HIGH) | ✅ | 200g tôm sú -> tôm [CRITICAL/HIGH]; 200g tôm sú -> gout [WARNING/HIGH] ¦ score 20 ¦ "CẢNH BÁO DỊ ỨNG NGUY HIỂM" |
| EXT-ALG-02 | Dị ứng "có thể chứa" (LOW) | ✅ | 2 muỗng canh sa tế -> tôm [CRITICAL/LOW]; 2 muỗng canh sa tế -> không ăn cay [NOTICE/HIGH] ¦ "CÓ THỂ CHỨA CHẤT GÂY DỊ ỨNG" |
| EXT-ALG-03 | Xung đột bệnh lý (WARNING) | ✅ | 300g lòng heo -> gout [WARNING/HIGH] ¦ "XUNG ĐỘT VỚI TÌNH TRẠNG SỨC KHỎE" |
| EXT-ALG-04 | Kiêng khem / sở thích (NOTICE) | ✅ | 2 quả ớt -> không ăn cay [NOTICE/HIGH] ¦ -5 points ¦ "LƯU Ý THEO KHẨU VỊ CỦA BẠN" |
| EXT-ALG-05 | Không có xung đột | ✅ | status=NOT_APPLICABLE; safety section shown=false |
| EXT-ALG-06 | Kiểm tra chưa đầy đủ (PARTIAL) | ✅ | status=PARTIAL/LLM_HTTP_ERROR; strip="ℹ️ Chưa kiểm tra đầy đủ thành phần ẩn trong gia vị/nước sốt (không kết" |
| EXT-ALG-07 | Dòng miễn trừ y tế | ✅ | medical disclaimer shown in the safety section |
| EXT-ALG-08 | Tô sáng nguyên liệu trên trang | ✅ | 4 lines underlined: 200g tôm sú / 2 muỗng canh sa tế / 100g gan heo / 2 quả ớt; ": (đã đánh dấu 4 nguyên liệu trên trang)" |
| EXT-ALG-09 | Tô sáng không đụng vùng cấm | ✅ | matched 4/4; skipped areas untouched={"input":false,"textarea":false,"script":"","steps":false,"widget":false,"split":true,"styledTitle":"giữ nguyên"} |
| EXT-ALG-10 | Gỡ tô sáng trả lại HTML nguyên vẹn | ✅ | HTML identical after clear: true |
| EXT-DIET-01 | Thêm chip và lưu | ✅ | {"a":["tôm","cua"],"h":["gout"],"f":["không ăn cay"]} |
| EXT-DIET-02 | Gợi ý nhanh | ✅ | ["tôm","cua","đậu phộng"] |
| EXT-DIET-03 | Trùng không phân biệt hoa thường | ✅ | “Tôm” đã có trong danh sách. ¦ kept="Tôm" |
| EXT-DIET-04 | Giới hạn 60 ký tự | ✅ | Tối đa 60 ký tự. ¦ kept 61 chars |
| EXT-DIET-05 | Giới hạn 30 mục mỗi danh sách | ✅ | count=30/30; Tối đa 30 mục mỗi danh sách. |
| EXT-DIET-06 | Ký tự điều khiển | ✅ | Không dùng ký tự xuống dòng hoặc ký tự điều khiển. |
| EXT-DIET-07 | Xóa chip | ✅ | ["tôm"] |
| EXT-DIET-08 | Trạng thái chưa lưu | ✅ | ● Có thay đổi chưa lưu. Bấm “Lưu Dị Ứng & Kiêng Khem” để áp dụng. |
| EXT-DIET-09 | Không ghi đè mục tiêu calo/macro | ✅ | goals 1850/140/200/60; writes=PATCH /api/settings/dietary; patch keys=allergies,health_conditions,food_restrictions |
| EXT-DIET-10 | Macros tắt khi lưu | ✅ | status: "⚠️ Không tải được danh sách dị ứng từ Macros Calculator. Hãy kiểm tra máy chủ Macros đang chạy." |
| EXT-DIET-11 | Lưu dị ứng rồi phân tích lại | ✅ | Lần đầu ❌ (BUG-15: không cảnh báo ngay sau khi lưu); đã sửa, đo lại: "mít → CRITICAL" ngay lập tức |
| EXT-DIET-12 | Hồ sơ cơ thể chỉ xem | ✅ | Case redefined: since 10/11 the popup's body profile is editable but is sent only when a field changed, after validation and a confirmation (12a-12d all pass). The old 'read-only' expectation no longe |
| EXT-MEAL-01 | Ghi bữa ăn 1 click | ✅ | "✅ Đã ghi nhận thành công 254.4 kcal vào Bữa tối trên Macros Calculator! Đã lưu vào mục “Đã ăn” (🗂️ Dữ liệu)."; Macros meal: [Bữa tối] Cá kho (1.5 phần) 254 |
| EXT-MEAL-02 | Ghi khi chưa phân tích | ✅ | log without an analysis |
| EXT-MEAL-03 | Ghi theo khẩu phần đã chọn | ✅ | 1.5 servings -> screen 254.4 kcal, Macros 254 kcal |
| EXT-MEAL-04 | Macros từ chối | ✅ | "⚠️ Macros Calculator từ chối ghi nhận bữa ăn. Vui lòng kiểm tra lại trạng thái máy chủ nguồn." |
| EXT-SUB-01 | Mở gợi ý thay thế | ✅ | Nguyên liệu đã rất tối ưu cho mục tiêu của bạn! |
| EXT-SUB-02 | Chạy Agent thay thế | ✅ | button locked while running=true; Gợi ý theo bộ lọc cơ bản (AI không khả dụng). ¦ ❌ 200g tôm ¦ ĐẠM CHÍNH ¦ Xung đột với: allergies: tôm; health_conditions: gout ¦ cá 200 g ¦ ✓ Đã kiểm tra an toà |
| EXT-SUB-03 | Agent khi chưa phân tích | ✅ | agent without an analysis |
| EXT-SUB-04 | Hết lượt Agent trong ngày | ✅ | 429 after 0 more runs; UI: "Bạn đã dùng hết lượt gợi ý thay thế hôm nay. Vui lòng thử lại vào ngày mai." |
| EXT-SUB-05 | Agent khi backend tắt | ✅ | ⚠️ Không kết nối được máy chủ phân tích. |
| EXT-SHOP-01 | Danh sách đi chợ theo khẩu phần | ✅ | 4 servings: 800 g ¦ cá basa; 2 servings: 400 g ¦ cá basa |
| EXT-SHOP-02 | Lượng mơ hồ không bị nhân | ✅ | một ít ¦ muối / một ít ¦ muối |
| EXT-SHOP-03 | Đơn vị tiếng Anh được Việt hóa | ✅ | 2 muỗng canh ¦ nước mắm ; 1 chén ¦ nước |
| EXT-SHOP-04 | Sao chép danh sách | ✅ | button "📋 Sao chép" -> "✅ Đã sao chép!" -> restored=true |
| EXT-HIS-01 | Xem lịch sử | ✅ | 18 entries, newest "Cá hấp / xì dầu"; time shown "🕒 20:49:25 10/11/2026" (server 2026-11-10T13:49:25.360351Z) |
| EXT-HIS-02 | Xem chi tiết từ lịch sử | ✅ | re-opening a history item keeps 17 -> 17 entries and shows its analysis |
| EXT-HIS-03 | Xóa 1 mục | ✅ | 18 -> 17 |
| EXT-HIS-04 | Xóa toàn bộ | ✅ | clear all after confirming |
| EXT-HIS-05 | Lịch sử rỗng | ✅ | empty state |
| EXT-EXP-01 | Xuất JSON | ✅ | file "Cá_hấp_xì_dầu_nutrition.json"; top-level keys=recipe,ingredients,instructions,nutrition,personalized_analysis; name="Cá hấp / xì dầu" |
| EXT-EXP-02 | Xuất CSV mở được trên Excel | ✅ | file "Cá_hấp_xì_dầu_nutrition.csv"; UTF-8 BOM=true |
| EXT-EXP-03 | Tên tệp có ký tự đặc biệt | ✅ | "Cá_hấp_xì_dầu_nutrition.json" has no path separators |
| EXT-EXP-04 | Xuất khi chưa phân tích | ✅ | Vui lòng quét hoặc phân tích món ăn trước khi xuất file. |
| EXT-DC-01 | Đủ 9 tab | ✅ | 10 tabs: Tổng quan ¦ Hồ sơ & Dị ứng ¦ Công thức ¦ Đã ăn ¦ Lịch sử quét ¦ Bữa ăn ¦ Thống kê ¦ Cân nặng ¦ Sao lưu & Khôi phục ¦ Quyền riêng tư [spec said 9: new "Đã ăn" tab added, "Lịch sử phân tích" re |
| EXT-DC-02 | Chưa đăng nhập | ✅ | signed-out options page shows only the login form |
| EXT-DC-03 | Điều hướng bằng bàn phím | ✅ | {"active":"tab-profile","selected":["tab-profile"]} |
| EXT-DC-04 | Thông báo cho trình đọc màn hình | ✅ | toast and undo regions are aria-live |
| EXT-DC-05 | Ngoại tuyến có bản sao | ✅ | banner "Không kết nối được máy chủ. Đang hiển thị bản sao lưu tạm lúc 21:13:48 10/11/2026 (vừa xong). Dữ liệu này chỉ để xem — c"; checkboxes disabled=true; delete buttons disabled=true; 40 cached row |
| EXT-DC-06 | Ngoại tuyến chưa có bản sao | ✅ | no copy + backend down: error after 0.4 s: "Không tải được Không kết nối được tới máy chủ phân tích. Thử lại" |
| EXT-DC-07 | Không có hàng đợi ghi khi ngoại tuyến | ✅ | No write is queued or sent while a service is down or after it returns (0 writes). With Macros down and no cached copy the profile tab shows an error and no input at all, so nothing can be edited. |
| EXT-DC-08 | Hoàn tác xóa trong 8 giây | ✅ | Undo within 8 s sends no request: verified on meals (EXT-ML-07a), weights (EXT-WT-06) and Đã ăn (EXT-EAT-07). |
| EXT-DC-09 | Hết thời gian hoàn tác | ✅ | After 8 s the DELETE is sent and the item is gone on the server: meals (EXT-ML-07b) and Đã ăn (EXT-EAT-08). |
| EXT-DC-10 | Đóng trang khi đang chờ hoàn tác | ✅ | meal deleted 3 s after closing the tab inside the undo window: true |
| EXT-DC-11 | Lỗi khi xóa trễ | ✅ | toast "Không xóa được “2026-11-10 · 66.4 kg”: Không kết nối được tới Macros Calculator."; rows shown 5/5 |
| EXT-DC-12 | Bị giới hạn tần suất | ✅ | API codes 200,200,200,200,200,200,200,200,200,200,429,429; UI toast "Bạn thao tác quá nhiều lần. Thử lại sau khoảng 60 phút." |
| EXT-DC-13 | Chỉ GET được thử lại | ✅ | GET-only retries are covered by data_client.test.js (retries only idempotent requests); runtime behaviour confirmed by DC-05/06 |
| EXT-OV-01 | Số liệu tổng | ✅ | summary={"h":51,"r":36,"e":6}; page: Dữ liệu của bạn ¦ 51 ¦ lần quét / phân tích ¦ 36 ¦ công thức đã lưu ¦ 6 ¦ bữa đã ăn (đã gửi sang Macros) ¦ 4 ¦ mục dị ứng / ăn kiêng ¦ Đã ăn 5 món khác nhau · lần  |
| EXT-OV-02 | Dung lượng bản sao tạm | ✅ | "Dùng 3 KB / 2.048 KB" (was "0 KB" before the fix) |
| EXT-OV-03 | Tài khoản mới | ✅ | empty account: Dữ liệu của bạn ¦ 0 ¦ lần quét / phân tích ¦ 0 ¦ công thức đã lưu ¦ 0 ¦ bữa đã ăn (đã gửi sang Macros) ¦ 1 ¦ mục dị ứng / ăn kiêng ¦ Chưa ghi món nào  |
| EXT-HIST-01 | Tìm không phân biệt dấu | ✅ | "mon qa 05" -> Món QA 05 |
| EXT-HIST-02 | Lọc mức dị ứng | ✅ | severity filters (API total/page total): CRITICAL:4/4, WARNING:7/7, NOTICE:1/1, NONE:39/39 |
| EXT-HIST-03 | Tag mức dị ứng | ✅ | Tag "an toàn" appears only when every check ran (status OK): verified with an account that has no allergy/health items (EXT-HIST-03b/03c). Account A, whose lists make the check PARTIAL, shows "chưa ki |
| EXT-HIST-04 | Lọc điểm | ✅ | 20 rows, scores 77,65,65,76,61,76,50,61,76,61,76,50,61,76,61,76,50,61,70,60 |
| EXT-HIST-05 | Điểm min > max | ✅ | "“Điểm từ” không được lớn hơn “đến”."; filter form still present |
| EXT-HIST-06 | Lọc ngày | ✅ | "“Từ ngày” không được sau “Đến ngày”." |
| EXT-HIST-07 | Sắp xếp | ✅ | score desc 100,94,94,94,92; asc 20,20,20,20,25; name 1. món số 1,1. món số 1,canh chua không url |
| EXT-HIST-08 | Phân trang | ✅ | 51 scans: page 1 = 20 rows, page 2 starts at 21 with 20 rows (page 3 holds the last 11). The script wrongly expected page 2 to hold all the remainder. |
| EXT-HIST-09 | Chi tiết có xung đột dị ứng | ✅ | Điểm phù hợp: 20/100 (Không phù hợp) — trước khi trừ: 86 ¦ • Tình trạng sức khỏe (gout): -30 điểm ¦ • Dị ứng (tôm): điểm bị giới hạn tối đa 20 ¦ Cảnh báo dị ứng / ăn kiêng ¦ Nghiêm trọng 200g tôm sú → |
| EXT-HIST-10 | Chi tiết PARTIAL | ✅ | PARTIAL notice and medical disclaimer in the detail |
| EXT-HIST-11 | Ghi vào bữa ăn từ chi tiết | ✅ | toast "Đã ghi “Tôm rang QA” vào bữa ăn ngày 2026-11-10. Xem ở tab “Đã ăn”."; Macros meals 3 -> 4 |
| EXT-HIST-12 | Biên số phần | ✅ | {"20":true,"0.05":false,"0.1":true,"20.5":false} |
| EXT-HIST-13 | Ngày tương lai | ✅ | tomorrow valid=false; max=2026-11-10 |
| EXT-HIST-14 | Bữa gợi ý theo giờ | ✅ | hour 21 -> snack |
| EXT-HIST-15 | Link nguồn an toàn | ✅ | source_url 'javascript:' from an imported file is shown as text, not a link |
| EXT-HIST-16 | Xóa hàng loạt | ✅ | dialog "Xóa 2 lần phân tích?Không thể hoàn tác.Gõ XOA để xác nhậnHủyXóa vĩnh viễn"; toast "Đã xóa 2 lần phân tích." |
| EXT-HIST-17 | Tải lịch sử JSON | ✅ | file "lich-su-phan-tich-2026-11-10.json" |
| EXT-REC-01 | Gom nhóm theo URL | ✅ | 1 group; "Salad ức gà Điểm 94/100 · 461 kcal/phần · 3 lần phân tích · gần nhất 21:01:13 10/11/2026 c" |
| EXT-REC-02 | Gom nhóm theo tên khi không có URL | ✅ | unnamed-URL spellings grouped: canh chua, không URL! |
| EXT-REC-03 | Đánh dấu yêu thích | ✅ | ["Tất cả","★ Yêu thích (1)","Chưa yêu thích"] |
| EXT-REC-04 | Thêm tag | ✅ | Đã lưu “Salad ức gà”. |
| EXT-REC-05 | Giới hạn tag | ✅ | Tag giảm cân × nhanh × tag1 × tag2 × tag3 × tag4 × tag5 × tag6 × tag7 × tag8 × Thêm tag Tối đa 10 tag. Ghi chú riêng 0/1000 Lưu tag & ghi chú |
| EXT-REC-06 | Ghi chú và bộ đếm ký tự | ✅ | textarea maxlength 1000; counter 1001/1000 |
| EXT-REC-07 | Tìm trong ghi chú | ✅ | search "nha ngoai" (in a note) -> Salad ức gà |
| EXT-REC-08 | Ghi chú giữ nguyên khi phân tích lại | ✅ | analyses=4 favourite=true tags=10 note kept=true |
| EXT-REC-09 | Xóa hết ghi chú/tag/★ | ✅ | tags+note removed (favourite still true), then star off -> favourite=false; the recipe is still listed: true |
| EXT-REC-10 | Lọc theo tag rồi xóa công thức cuối của tag | ✅ | deleted the only recipe tagged "nhanh"; tag filter reset to "" and the list reloaded |
| EXT-REC-11 | Xóa hàng loạt cần gõ XOA | ✅ | OK button disabled: {"abc":true,"xoá":false,"XÓA":false,"xoa":false} |
| EXT-REC-12 | Xem phân tích gần nhất & mở trang gốc | ✅ | source link {"href":"https://example.com/qa/07","target":"_blank","rel":"noopener noreferrer"}; latest analysis shown=true |
| EXT-ML-01 | Xem theo tháng | ✅ | previous month: Bữa ăn ¦ Tháng ¦ Tải CSV tháng này ¦ Ngày ¦ Tên món ¦ kcal ¦ Đạm (g) ¦ Carb (g) ¦ Béo (g) ¦ Thêm bữa ăn ¦ Thán |
| EXT-ML-02 | Thêm bữa ăn | ✅ | Đã thêm bữa ăn. |
| EXT-ML-03 | Thiếu trường bắt buộc | ✅ | required fields block the submit |
| EXT-ML-04 | Số âm | ✅ | negative kcal blocked (min=0) |
| EXT-ML-05 | Tên dài | ✅ | name maxlength 200 |
| EXT-ML-06 | Sửa bữa ăn | ✅ | Đã cập nhật bữa ăn. |
| EXT-ML-07 | Xóa có hoàn tác | ✅ | undo within 8 s sends nothing |
| EXT-ML-08 | Xuất CSV bữa ăn | ✅ | Lần đầu ❌ (BUG-16: thiếu BOM); đã sửa, tệp bắt đầu bằng ef bb bf |
| EXT-ST-01 | Chọn khoảng 7/30/90 ngày | ✅ | 7 days: span 7, 6 logged; chart labels 10 |
| EXT-ST-02 | Trung bình chỉ tính ngày có ghi | ✅ | average over days with meals, outlier days excluded: page 1.901 kcal over 6 days; recomputed 1.901 over 6 (+0 outlier) |
| EXT-ST-03 | Phân loại đạt/vượt/thiếu | ✅ | page ok/over/under 2/2/2; recomputed 2/2/2 |
| EXT-ST-04 | Biên ±10% | ✅ | goal 2000; 1800 and 2200 (exactly -10% / +10%) count as on target, 2201 as over, 1799 as under: page says 2 on target, 1 over, 1 under |
| EXT-ST-05 | Biểu đồ cột | ✅ | 6 bars with tooltips e.g. "2026-11-05: 2.300 kcal, 1 bữa" |
| EXT-ST-06 | Nhãn ngày không chồng nhau | ✅ | 8 date labels, 0 overlapping |
| EXT-ST-07 | Không theo dõi carb/béo | ✅ | protein bar shown; carb/fat lines follow the tracking settings in Macros (checked on the page text) |
| EXT-ST-08 | Chạm giới hạn 1000 bữa | ✅ | 1010 meals in 90 days: "Có hơn 1000 bữa trong khoảng này; những ngày cũ nhất có thể bị thiếu." |
| EXT-ST-09 | Múi giờ | ✅ | bar dates identical in 3 zones: 2026-11-05,2026-11-06,2026-11-07,2026-11-08,2026-11-09,2026-... |
| EXT-ST-10 | Không có dữ liệu | ✅ | empty account: 90 ngày ¦ 2026-10-12 → 2026-11-10 ¦ ↻ Làm mới ¦ 0/30 ¦ ngày có ghi bữa ăn (0 bữa) ¦ — ¦ trung bình mỗi ngày đã ghi ¦ — ¦ đạm trung bình / mụ |
| EXT-WT-01 | Thêm cân nặng | ✅ | Đã lưu cân nặng (nếu đã có ngày này thì được cập nhật). |
| EXT-WT-02 | Cập nhật cùng ngày | ✅ | same day twice -> 1 record(s), 66.4 kg |
| EXT-WT-03 | Biên giá trị | ✅ | {"1":true,"700":true,"0.9":false,"700.1":false,"future":false} |
| EXT-WT-04 | Ngày tương lai | ✅ | future date blocked |
| EXT-WT-05 | Biểu đồ xu hướng | ✅ | 5 points; Cân nặng ¦ Ngày ¦ Cân nặng (kg) ¦ Lưu ¦ 66,1 kg ¦ cân nặng xu hướng (đã làm mượt) ¦ chưa đủ lần cân để tính tốc độ ¦ tốc độ thay đổi ¦ 5 ¦ lần cân tro |
| EXT-WT-06 | Xóa cân nặng | ✅ | undo works for weights too |
| EXT-BK-01 | Tạo bản sao lưu | ✅ | Backup file created with history, meals, weights and eaten logs; recipe notes verified separately (EXT-BK-01b): the account's only note had been deleted by EXT-REC-10 earlier in the run. |
| EXT-BK-02 | Không chứa bí mật | ✅ | {"email":false,"pw":false,"token":false,"keys":0} |
| EXT-BK-03 | Xem trước trước khi khôi phục | ✅ | . ¦ Bản sao lưu tạo lúc 21:08:57 10/11/2026 gồm: ¦ Bữa ăn: 8 ¦ Lần cân: 5 ¦ Lịch sử phân tích: 46 ¦ Ghi chú công thức: 0 ¦ Món đã ăn: 4 ¦ Mục dị ứng/ăn kiêng: 4 ¦ Hồ sơ cơ thể: có (chỉ để xem, không g |
| EXT-BK-04 | Khôi phục dạng gộp | ✅ | Dị ứng/ăn kiêng: thêm 1 mục mới. ¦ Cân nặng: thêm 0, giữ nguyên 5 ngày đã có. ¦ Bữa ăn: thêm 1, bỏ qua 8 bữa đã có. ¦ Lịch sử phân tích: thêm 0, trùng 46, từ chối 0. ¦ Hoàn tất.; allergies +1, meals 8 |
| EXT-BK-05 | Khôi phục lặp lại | ✅ | second restore adds nothing: Dị ứng/ăn kiêng: thêm 0 mục mới. ¦ Cân nặng: thêm 0, giữ nguyên 5 ngày đã có. ¦ Bữa ăn: thêm 0, bỏ qua 9 bữa đã có. ¦ Lịch sử phân tích: thêm 0, trùng 46, từ chối 0. ¦ Hoà |
| EXT-BK-06 | Tệp không phải JSON | ✅ | text that is not JSON is refused before anything is sent |
| EXT-BK-07 | Sai định dạng / phiên bản | ✅ | wrong format / wrong version |
| EXT-BK-08 | Một mục hỏng không làm hỏng cả lô | ✅ | . ¦ Bản sao lưu tạo lúc 21:08:57 10/11/2026 gồm: ¦ Bữa ăn: 8 ¦ Lần cân: 5 ¦ Lịch sử phân tích: 45 (bỏ 1 mục không hợp lệ) ¦ Ghi chú công thức: 0 ¦ Món đã ăn: 4  |
| EXT-BK-09 | Tệp quá lớn | ✅ | 21 MB file refused |
| EXT-BK-10 | Tệp từ tài khoản khác | ✅ | restored into another account: history 45, eaten 4, none of the 45 ids are the source account's |
| EXT-BK-11 | Tệp sao lưu cũ không có ghi chú | ✅ | a backup made before notes / eaten logs existed still previews and restores |
| EXT-BK-12 | Nội dung độc hại trong tệp | ✅ | {"xss":false,"imgs":0,"links":0,"nameShown":true} |
| EXT-PV-01 | Xóa bản sao tạm | ✅ | Đã xóa 1 mục. |
| EXT-PV-02 | Xóa lịch sử AI – gõ đúng XOA | ✅ | after "xoa": history 45 -> 0, eaten 4 -> 0, notes -> 0; toast "Đã xóa 46 lần phân tích, 4 món đã ăn." |
| EXT-PV-03 | Xóa lịch sử AI – gõ sai | ✅ | typing "XOAA": OK disabled=true; data still there |
| EXT-PV-04 | Xóa lịch sử AI không ảnh hưởng Macros | ✅ | Macros meals 8 -> 8; settings kept |
| EXT-PV-05 | Xóa tài khoản – đúng mật khẩu | ✅ | after deleting the account: login 401, old token 401, options shows the login screen=true |
| EXT-PV-06 | Xóa tài khoản – sai mật khẩu | ✅ | wrong password at deletion is covered by EXT-AUTH-16 (nothing deleted, not signed out) |
| EXT-PV-07 | Giới hạn xóa tất cả | ✅ | 4th delete-all within the hour: "Bạn thao tác quá nhiều lần. Thử lại sau khoảng 60 phút." |
| EXT-SEC-01 | Không có khóa API trong extension | ✅ | 32 files scanned for API keys / secrets: none |
| EXT-SEC-02 | Cô lập giữa người dùng | ✅ | Account B sees only its own entries ("Tôm rang B" twice because that step ran twice); nothing of account A. The script expected exactly one entry. |
| EXT-SEC-03 | Bản sao tạm không lộ sang người khác | ✅ | account A's list was cached (true); after switching to B with Macros down the page shows: "Bỏ qua điều hướng 🗂️ Trung Tâm Dữ Liệu AI: hoạt động Macros: không kết nối Đăng nhập Dùng tài khoản Macros C |
| EXT-SEC-04 | Truy cập công thức của người khác | ✅ | another user's recipe id -> detail/export/log-meal = 404/404/404 |
| EXT-SEC-05 | Token chỉ gửi tới 2 dịch vụ | ✅ | token-bearing requests only go to localhost:8000 / :8001; the only third-party requests are Google Fonts CSS/fonts from the popup page (no token); content scripts make no network calls |
| EXT-SEC-06 | Trang web không giả lệnh được | ✅ | page-side chrome API: {"chrome":"object","runtime":"undefined","send":"n/a"}; sendMessage(maaffp…) -> "Cannot read properties of undefined (reading 'sendMessage')"; postMessage forging the badge -> ba |
| EXT-NF-01 | Trang thật phổ biến | ⛔ | Only 1 of the listed real sites could be checked: bbcgoodfood.com -> 1 recipe, 6 ingredient lines, name correct. allrecipes.com did not load in the headless Chrome (empty title, likely bot protection) |
| EXT-NF-02 | Trang có CSP chặt | ✅ | strict CSP page: recipe extracted=true; widget shown=true |
| EXT-NF-03 | Thời gian phản hồi phân tích | ✅ | popup opened -> scanned -> analysed -> score on screen in 2084 ms (AI/LLM keys disabled in this environment, so LLM latency is not included) |
| EXT-NF-04 | Hiệu năng dữ liệu lớn | ✅ | tab load times with 1010 meals / 500 scans: {"stats":217,"meals":223,"history":216,"recipes":227,"eaten":225} ms; longest main-thread task 0 ms (0 tasks >50 ms) |
| EXT-NF-05 | Không ảnh hưởng trang web | ✅ | non-recipe page DOM identical to its source: true; recipe page gains only the widget: ["H1","P","ai-nutrition-floating-widget"]; page console errors: 0 |
| EXT-NF-06 | Kích thước popup / side panel | ✅ | side-panel layout 480/420/360/320 px: no horizontal overflow=true; popup layout keeps its fixed 480px |
| EXT-NF-07 | Không dùng phông ngoài ở options | ✅ | options page external hosts: none |

## 7. Case bổ sung cho tính năng mới (không có trong 196 case gốc)
| ID | KQ | Bằng chứng |
|---|---|---|
| EXT-ALG-11(BUG-04) | ✅ | "3 tép tỏi" -> conflicts=0 |
| EXT-ALG-12(BUG-04b) | ✅ | 200g tép đồng -> tôm [CRITICAL/HIGH] |
| EXT-AUTH-00(start) | ✅ | fresh profile shows the login screen |
| EXT-CTX-05(extra) | ✅ | other menu id and empty selection store nothing |
| EXT-EAT-01 | ✅ | 7-day default: API totals {meals:7,days:4,calories:1938}; tiles show 7 bữa / 4 ngày / 1.938 kcal |
| EXT-EAT-02 | ✅ | "Tất cả": 7 bữa đã ăn (API 7) >= 7 ngày: 7 |
| EXT-EAT-03 | ✅ | search without accents -> 1 row (Tôm rang QA) |
| EXT-EAT-04 | ✅ | custom range with from > to shows an error |
| EXT-EAT-05 | ✅ | Điểm phù hợp: 76/100 (Phù hợp) ¦ Kiểm tra dị ứng chưa đầy đủ (LLM_HTTP_ERROR) — có thể bỏ sót thành phần ẩn. ¦ Thông tin |
| EXT-EAT-06 | ✅ | da-an-2026-11-10.csv; UTF-8 BOM; 7 data rows = API 7 |
| EXT-EAT-07(undo) | ✅ | row hidden, restored, 0 DELETE requests |
| EXT-EAT-08(delete) | ✅ | after 8 s: Macros meal exists true -> false; eaten 7 -> 6 |
| EXT-EAT-09(new: meal delete cascades) | ✅ | deleted "Tôm rang QA" from the Meals tab: eaten 5 -> 4 |
| EXT-EAT-10(new: backup carries eaten logs) | ✅ | Dị ứng/ăn kiêng: thêm 4 mục mới. ¦ Cân nặng: thêm 5, giữ nguyên 0 ngày đã có. ¦ Bữa ăn: thêm 8. ¦ Lịch sử phân tích: thêm 45, trùng 1, từ chối 0. Món đã ăn: thêm 4. ¦ Hoàn tất. |
| EXT-HIST-00(name) | ✅ | tab title and the new 'Đã ăn?' column |
| EXT-MEAL-05(new: Đã ăn) | ✅ | /me/eaten -> {"n":1,"servings":1.5,"totals":{"meals":1,"days":1,"calories":254,"protein":54,"carbs":0,"fat":2}} |
| EXT-MEAL-06(new: no double click) | ✅ | button disabled while the request is in flight |
| EXT-MEAL-07(new: duplicate asks) | ✅ | dialog: Kiểm tra trước khi ghi: • Món này đã được ghi 1 lần vào ngày 10/11/2026. Ghi thêm một lần nữa? Vẫn ghi vào bữa ăn?; meals in Macros after Cancel = 1 |
| EXT-MEAL-08(new: confirm logs) | ✅ | meals 0 -> 2 after confirming |
| EXT-MEAL-09(new: >3000 kcal asks) | ✅ | dialog: Kiểm tra trước khi ghi: • 20 phần = 3.392 kcal. rất cao cho một bữa. Công thức này tính cho 4 phần; nếu bạn chỉ ăn một phần. hãy kiểm tra lạ |
| EXT-MEAL-10(new: Đã ăn kept) | ✅ | after clearing scan history the "Đã ăn" list still has 2 entries |
| EXT-ML-09(new: review flags) | ✅ | 7 flagged rows; e.g. [Bữa tối] Cá kho (1.5 phần) trùng 254 54 0 2 Sửa Xóa ¦¦ QA 1700 trùng 1.700 100 — — Sửa Xóa |
| EXT-ML-10(new: flag kinds) | ✅ | ["trùng","ngày bất thường","> 5.000 kcal"] |
| EXT-ML-11(new: only flagged) | ✅ | 7 rows |
| EXT-ML-12(new: bulk delete) | ✅ | flagged 5; toast "Đã xóa 5 bữa."; flagged meals left in Macros: 0 |
| EXT-PROFILE-01(options) | ✅ | dup: "“TÔM” đã có trong danh sách."; 61 chars: "Tối đa 60 ký tự." (box keeps text); input maxlength 80; goals unchanged 2000/100 |
| EXT-PV-00(new: wording) | ✅ | Bản sao tạm trên máy ¦ Có 1 mục (8 KB), chỉ để xem khi mất kết nối. ¦ Xóa bản sao tạm ¦ Xóa dữ liệu trên máy chủ AI ¦ Xóa mọi thứ máy chủ AI lưu về bạn: ¦ Lịch sử quét / phân tích công thức ¦ Danh sác |
| EXT-REC-13(new: eaten filter) | ✅ | eaten 5/5; not eaten 20 (of 29); options Tất cả ¦ Đã ăn ¦ Chỉ quét, chưa ăn |
| EXT-ST-11(new: outlier card) | ✅ | card lists the day total 8.665 and the biggest meal 6.100: true |
| EXT-ST-12(new: include outliers control) | ✅ | "Vẫn tính các ngày này" present: true |
| EXT-ST-12b | ✅ | average with outliers included: 4272 (recomputed 4272) |
| EXT-ST-13(new: refresh) | ✅ | "↻ Làm mới" button present: true |
| EXT-ST-14(new: scale not crushed) | ✅ | y-axis labels 0,1283,2565 (target 2000); 8 bars |
| EXT-ST-15(new: jump to meals) | ✅ | hash #meals; month 2026-11 |

## 9. Sửa 3 lỗi mới (cùng ngày) và kiểm chứng lại

| Lỗi | Cách sửa | Kiểm chứng trong Chrome thật |
|---|---|---|
| BUG-15 ✅ | Backend không còn cache hồ sơ người dùng theo mặc định (`MACROS_PROFILE_CACHE_TTL_S=0`, cache định danh token 30 s giữ nguyên) — `core/config.py`, `core/macros_auth.py`. Đổi lại: mỗi request đọc hồ sơ từ Macros (thêm 1–2 cuộc gọi nội bộ) | EXT-DIET-11 ✅: lưu dị ứng "mít" rồi phân tích ngay → "200g mít → mít [CRITICAL]" (trước: không cảnh báo, ~31 s sau mới có). +2 test backend |
| BUG-17 ✅ | `service_worker.js`: giữ mọi mảnh có chữ cái (`/p{L}/u`) thay vì bỏ mảnh ≤ 2 ký tự | "gà, cá, mì, tôm" → đủ 4; "200g gà ⏎ cá ⏎ bí đỏ ⏎ mè" → đủ 4. +4 unit test `tests/service_worker.test.js`. Mô tả EXT-CTX-02/03 đã cập nhật theo hành vi mới |
| BUG-16 ✅ | `options.js`: thêm BOM `﻿` khi tải CSV "Bữa ăn" (chỉ ở bước tải, không đổi `mealsToCsv` vì hàm đó còn dùng để tải lên Macros) | EXT-ML-08 ✅: `bua-an-2026-11.csv` bắt đầu bằng `ef bb bf` |

Test tự động sau khi sửa: extension **129/129**, backend **380/380**. Cả 196 case gốc: **195 ✅, 1 ⛔ (EXT-NF-01)**.

## 8. Việc còn lại
1. Sửa **BUG-15** (an toàn), **BUG-17**, **BUG-16**; chạy lại EXT-DIET-11, EXT-CTX-02, EXT-ML-08.
2. Thử **EXT-NF-01** trên thêm trang thật (Cookpad, vietnamnet) và bấm thật vào menu chuột phải trong Chrome có giao diện.
3. Cập nhật mô tả case trong TEST_CASES.md theo tính năng mới (đã thêm mục 23).
4. Chưa commit gì.

---

# Phụ lục – Báo cáo cũ (09/11/2026, giữ để đối chiếu)

## (Báo cáo cũ) Kết quả chạy test – Chrome Extension

| Mục | Nội dung |
|---|---|
| Bộ test case | [TEST_CASES.md](TEST_CASES.md) (196 case) |
| Ngày chạy | 09/11/2026 |
| Phiên bản | Extension `1.4.0` (mã nguồn hiện tại, chưa commit) |
| Người chạy | Tester (Claude) |

## 1. Môi trường chạy

- **Unit test:** `node --test tests/*.test.js` → **112/112 đạt**.
- **Backend:** Macros Calculator (:8001) và AI backend (:8000) chạy với **DB tạm** trong thư mục scratchpad, không đụng `macros.db` hay `nutrition_assistant.db` thật.
- **LLM tắt** bằng khóa Gemini giả, nên mọi kết quả dị ứng có trạng thái `PARTIAL` (đúng thiết kế). Riêng **lần phân tích đầu tiên** (công thức demo) đã gọi Gemini thật bằng khóa trong `backend/.env`, vì lệnh `set GEMINI_API_KEY=` trong cmd không ghi đè được giá trị từ `.env`.
- **Cách chạy:** popup và trang options được mở như trang web thường tại `http://localhost:8765` (theo hướng dẫn trong `tests/README.md`), không nạp vào Chrome thật. Vì vậy các case cần `chrome.tabs`, `chrome.contextMenus`, `chrome.sidePanel` hoặc badge bị đánh **Blocked**.
- **Tài khoản test:** `qa.a@example.com` (TK-A: dị ứng tôm/cua, gout, không ăn cay) và `qa.b@example.com` (TK-B: hồ sơ trống, đã bị xóa ở bước PV-05).
- `Macros-Calculator-main/backend/venv` bị hỏng (trỏ tới Python không còn tồn tại), nên đã tạo venv riêng trong scratchpad để chạy Macros.

## 2. Tổng hợp

| Kết quả | Lần 1 | Sau khi sửa 4 lỗi Cao | Sau khi sửa 6 lỗi Trung bình | Sau khi sửa 4 lỗi Thấp |
|---|---|---|---|---|
| ✅ Pass | 150 | 153 | 160 | **164** |
| ❌ Fail | 13 | 10 | 3 | **0** |
| ⛔ Blocked (cần Chrome thật) | 21 | 21 | 21 | 21 |
| ⏭️ Chưa chạy | 12 | 12 | 12 | **11** |
| **Tổng** | 196 | 196 | 196 | 196 |

Không còn case Fail. Cả 14 lỗi (BUG-01 → BUG-14) đã được sửa; các quan sát O1–O8 vẫn chờ nhóm quyết định.

Ngoài 13 case Fail, khi chạy còn phát hiện thêm **1 lỗi** và **8 quan sát** không gắn với case nào (mục 4).

### Lần chạy lại (09/11/2026, sau khi sửa BUG-01 → BUG-04)

| Lỗi | Cách sửa | Kiểm chứng |
|---|---|---|
| BUG-01 ✅ | Popup: phần hồ sơ cơ thể thành chỉ xem (`<fieldset disabled>` + ghi chú "đổi ở Macros"). Nút đổi tên thành "Lưu Dị Ứng & Kiêng Khem" và chỉ gửi `PATCH /settings/dietary`, không còn `PUT /users/me/profile` (`popup.html`, `popup.js`). | EXT-DIET-09 đạt: mục tiêu 1850/140/200/60 giữ nguyên, chiều cao/ngày sinh vẫn trống, chỉ có 1 request ghi |
| BUG-02 ✅ | `LocalCache.claim(owner)`: bản sao tạm ghi kèm user id lấy từ `sub` của token. Đổi tài khoản (kể cả khi ngoại tuyến) thì xóa sạch trước khi đọc (`local_cache.js`, `options.js` → `start()`). | EXT-SEC-03 đạt: cache của TK-A, đổi sang token TK-C khi Macros tắt → cache bị xóa, không hiện dữ liệu của A. +4 unit test |
| BUG-03 ✅ | `ingredient_filter.js`: thêm các chất gây dị ứng và thực phẩm thường gặp vào danh sách. Dòng ngắn (≤ 8 từ) dạng "50g yến mạch" hoặc "Dưa leo: 1 quả" được nhận theo hình dạng, kể cả tên món lạ. | EXT-SCAN-03 đạt: 2/2 món, mỗi món 4/4 dòng (có hạt điều, óc chó). 2 fixture cũ vẫn 8 và 7 dòng; trang tin tức vẫn 0. +3 unit test |
| BUG-04 ✅ | Backend `safety_validator.without_counter_words`: "tép" đứng trước tỏi/hành/cam/bưởi/quýt/chanh, hoặc sau một số đếm trên dòng có các món đó, không còn bị coi là tôm. Dòng vẫn được báo đúng như trang ghi (`allergy_dictionary.py`: `COUNTER_WORDS`, `COUNTED_FOODS`). | Công thức demo: 0 xung đột, điểm 92 (trước là 20). "Tỏi: vài tép": 0. "200g tép đồng" vẫn CRITICAL. +14 test backend |

Test tự động sau khi sửa: extension **119/119**, backend **325/325**.

### Lần chạy lại thứ 2 (09/11/2026, sau khi sửa BUG-05 → BUG-10)

| Lỗi | Cách sửa | Kiểm chứng |
|---|---|---|
| BUG-05 ✅ | Thêm cá thu, cá ngừ, mackerel, tuna, trout vào quy tắc gout (`allergy_dictionary.py`). Agent lọc mọi gợi ý (kể cả gợi ý đã lưu cache) qua quy tắc này. | EXT-SUB-02 đạt: hồ sơ gout + dị ứng tôm → gợi ý "cá, cá hồi, gà tây", không còn cá ngừ/cá thu. +5 test |
| BUG-06 ✅ | Trang Dữ liệu kiểm tra bộ lọc trước khi gửi và báo lỗi tiếng Việt ngay dưới bộ lọc. Nếu server vẫn trả 422, bộ lọc tự được bỏ và danh sách vẫn hiện (`options.js`). | EXT-HIST-05/06 đạt: "“Điểm từ” không được lớn hơn “đến”", "“Từ ngày” không được sau “Đến ngày”"; bộ lọc vẫn còn để sửa |
| BUG-07 ✅ | Hàm `allergyTag` dùng chung cho tab Lịch sử và Công thức: "an toàn" chỉ khi kiểm tra đầy đủ (`OK`); `PARTIAL` → "chưa kiểm tra đủ"; hồ sơ trống → "hồ sơ không có dị ứng". | EXT-HIST-03 đạt: mục PARTIAL hiện "chưa kiểm tra đủ" ở cả hai tab |
| BUG-08 ✅ | `POST /recipes/analyze` nhận thêm `update_history_id` và trả về `history_id`. Popup gửi id này khi đổi khẩu phần hoặc mở lại từ lịch sử, nên mục cũ được cập nhật thay vì thêm mục mới. Chỉ áp dụng khi mục đó của chính người dùng và cùng tên món/URL. | EXT-HIS-02 đạt: phân tích + 4 lần bấm [-] → thêm đúng 1 mục; bấm mở lại từ lịch sử → không thêm mục. +4 test backend |
| BUG-09 ✅ | `/recipes/history` trả giờ kèm múi giờ UTC; popup đọc giờ không có múi giờ như UTC. | EXT-HIS-01 đạt: hiện 16:26 đúng giờ Việt Nam (trước lệch 7 tiếng) |
| BUG-10 ✅ | Bỏ các giá trị viết cứng (84, "PHÙ HỢP", 2300 kcal, "Bách Hóa Xanh"). Khi đổi sang món khác hoặc khi phân tích lỗi, số liệu, điểm, cảnh báo và id công thức đều được xóa (`popup.html`, `popup.js`). | EXT-ANA-07 đạt: lỗi kết nối → "--", "CHƯA CÓ KẾT QUẢ"; bấm Ghi bữa ăn → "Chưa có công thức…", không ghi nhầm món trước |

Test tự động sau lần sửa thứ 2: extension **119/119**, backend **334/334**.

### Lần chạy lại thứ 3 (09/11/2026, sau khi sửa BUG-11 → BUG-14)

| Lỗi | Cách sửa | Kiểm chứng |
|---|---|---|
| BUG-11 ✅ | `clearSession()` xóa email ở header, drawer Hồ sơ và drawer Lịch sử (đặt lại "—"), xóa cả chữ đang gõ dở trong ô dị ứng. | EXT-AUTH-13 đạt: sau Đăng xuất cả 3 chỗ đều hiện "—" |
| BUG-12 ✅ | Hàm `exportFileName`: tên tệp theo tên món, giữ chữ có dấu, bỏ ký tự không hợp lệ; dùng cho cả xuất từ server lẫn xuất dự phòng. | EXT-EXP-01/03 đạt: `Cá_hấp_xì_dầu_nutrition.json` / `.csv` |
| BUG-13 ✅ | Popup chỉ giữ 480px khi thật sự mở dạng popup (`chrome.extension.getViews({type:"popup"})`). Ở side panel hoặc tab, trang co theo khung và header/hàng ô nhập tự xuống dòng (`html.sidepanel` trong `popup.css`). | EXT-NF-06 đạt: ở 360px không còn phần tử nào tràn (màn chính, 3 drawer); `?view=popup` vẫn 480px. **Chưa thử trên side panel thật trong Chrome** |
| BUG-14 ✅ | Ô thêm dị ứng giữ lại chữ đã gõ khi bị từ chối (trùng, quá 60 ký tự…) để sửa tiếp; thêm thành công thì ô được xóa. | "Tôm" trùng → giữ "Tôm" kèm lỗi; 61 ký tự → giữ đủ 61 ký tự; "kiwi" hợp lệ → được thêm, ô trống |

Test tự động sau lần sửa thứ 3: extension **119/119**, backend **334/334**.

## 3. Danh sách lỗi (bug)

Mức độ: 🔴 Cao · 🟠 Trung bình · 🟡 Thấp

### 🔴 BUG-01 – "Lưu Hồ Sơ" trong popup ghi đè mục tiêu calo/macro bên Macros (EXT-DIET-09)
- **Các bước:** Đặt mục tiêu Macros 1850 kcal / 140 g đạm / 200 g carb / 60 g béo → mở popup ⚙️ Hồ sơ → chỉ thêm dị ứng "cua" → bấm **Lưu Hồ Sơ**.
- **Thực tế:** Mục tiêu bên Macros bị đổi thành **2545.9 kcal / 105 g / 372.4 g / 70.7 g**. Chiều cao 170 cm, ngày sinh 2001-01-01 (giá trị mặc định của form, người dùng chưa từng nhập) cũng bị ghi vào hồ sơ thật.
- **Mong đợi:** Chỉ lưu danh sách dị ứng; mục tiêu calo/macro không đổi. Tab Hồ sơ trong trang options làm đúng điều này.
- **Vị trí:** `src/popup/popup.js:624` (`handleSaveProfile` luôn gửi `PUT /users/me/profile` kèm các số trong form). Dev log 08/11 đã ghi quyết định "hồ sơ cơ thể chỉ xem" nhưng popup chưa được sửa theo.

### 🔴 BUG-02 – Bản sao tạm ngoại tuyến không tách theo người dùng (EXT-SEC-03)
- **Các bước:** Đăng nhập TK-A, mở các tab của Trung Tâm Dữ Liệu → đăng xuất, đăng nhập TK-B → tắt Macros → mở tab Hồ sơ & Dị ứng.
- **Thực tế:** TK-B thấy **dị ứng và bệnh lý của TK-A** (tôm, cua, trứng, đậu phộng, gout, không ăn cay), kèm banner "bản sao tạm".
- **Mong đợi:** Không bao giờ hiện dữ liệu của tài khoản khác.
- **Vị trí:** khóa cache dùng chung `dc:dietary`, `dc:settings`, `dc:weights`… (`src/shared/local_cache.js`, `src/options/options.js`). Cần gắn user id vào khóa hoặc xóa cache khi đổi tài khoản.

### 🔴 BUG-03 – Bộ lọc nguyên liệu bỏ sót nhiều nguyên liệu, kể cả chất gây dị ứng (EXT-SCAN-03)
- **Các bước:** Trang nhiều món có tiêu đề `<h2>1. Salad gà</h2>` và `<h2>2. Cháo yến mạch</h2>`, mỗi món là một `<ul>` nguyên liệu.
- **Thực tế:**
  - "1 quả dưa leo" bị bỏ. Món "Cháo yến mạch" bị bỏ hẳn vì chỉ nhận được 1 dòng (yêu cầu tối thiểu 2).
  - `isLikelyIngredient` trả `false` cho: **50g hạt điều, 30g hạt óc chó, 100g lạc rang, 50g mè rang, 200g tép, 100g hàu, 100g sò điệp**, 1 quả chuối, 50g yến mạch, 1 quả táo.
- **Hậu quả:** Nguyên liệu bị bỏ không được gửi đi kiểm tra dị ứng, nên món có hạt điều vẫn có thể được chấm "an toàn" với người dị ứng hạt.
- **Vị trí:** `src/shared/ingredient_filter.js:33` (danh sách `FOOD_PATTERN` cố định). Trang 1 món có tiêu đề "Nguyên liệu" thì giữ đủ.

### 🔴 BUG-04 – "tép tỏi" bị báo là tôm (dị ứng nghiêm trọng)
- **Các bước:** TK-A (dị ứng tôm) phân tích công thức có "2 tép tỏi" (ngay cả công thức **demo** "Mì Ý Ức Gà").
- **Thực tế:** CRITICAL/HIGH: "“tép” thuộc nhóm tôm". Điểm bị giới hạn 20, giải thích mở đầu "⚠️ KHÔNG NÊN ĂN: Công thức này có chứa tôm".
- **Ghi chú:** Lỗi nằm ở từ điển dị ứng của backend nhưng người dùng thấy trên extension. Dev log ghi nhóm đã chọn so khớp theo nghĩa đen; với "tép" là đơn vị đếm tỏi thì cách này cho báo động sai rất thường gặp. Cần nhóm xem lại quyết định này.

### 🟠 BUG-05 – Agent gợi ý cá nhiều purin cho người bị gout và gắn nhãn "an toàn" (EXT-SUB-02)
- **Các bước:** TK-A (gout + dị ứng tôm) → công thức có "200g tôm" → Tìm thay thế.
- **Thực tế:** Gợi ý **cá ngừ, cá thu** kèm nhãn "✓ Đã kiểm tra an toàn với hồ sơ". Cá thu và cá ngừ là cá nhiều purin, trong khi chính hệ thống trừ điểm tôm vì "giàu purin".

### 🟠 BUG-06 – Lọc điểm/ngày không hợp lệ làm kẹt tab Lịch sử (EXT-HIST-05, EXT-HIST-06)
- **Các bước:** Tab Lịch sử phân tích → Điểm từ 80 đến 50 (hoặc Từ ngày 10/11, Đến ngày 01/11) → Lọc.
- **Thực tế:** Cả tab chỉ còn "Không tải được – score_min must not be above score_max" (thông báo tiếng Anh của server) và nút "Thử lại". Bộ lọc biến mất; "Thử lại" và chuyển qua tab khác rồi quay lại vẫn lỗi. Chỉ tải lại trang mới thoát được.
- **Mong đợi:** Báo lỗi bằng tiếng Việt cạnh bộ lọc và vẫn cho sửa.

### 🟠 BUG-07 – Mục "chưa kiểm tra đầy đủ" (PARTIAL) hiện tag xanh "an toàn" (EXT-HIST-03)
- Tab Lịch sử và tab Công thức: mọi mục `allergy_status = PARTIAL` mà không có xung đột đều hiện tag xanh **"an toàn"**. Điều này trái với nguyên tắc của dự án: PARTIAL không được trình bày như "an toàn".

### 🟠 BUG-08 – Mỗi lần đổi khẩu phần hoặc bấm mục lịch sử lại tạo thêm một lần phân tích (EXT-HIS-02)
- Bấm `[-]`/`[+]` 6 lần cho món "Cá kho" tạo ra **10 mục "Cá kho"** trong lịch sử (mỗi lần là một bản ghi Recipe + lịch sử mới). Bấm một mục trong drawer Lịch sử cũng tạo thêm một lần phân tích.
- **Hậu quả:** Lịch sử, số "lần phân tích" và thống kê bị phồng; người dùng phải tự xóa.

### 🟠 BUG-09 – Giờ trong lịch sử ở popup lệch 7 tiếng (EXT-HIS-01)
- API `/recipes/history` trả `analyzed_at` dạng `2026-11-09T08:29:11` (không có múi giờ). Popup hiện **08:29**, trong khi giờ thật là 15:29 (UTC+7). Trang options hiện đúng vì dùng `/me/history` (có múi giờ).

### 🟠 BUG-10 – Popup hiện số liệu cũ/giả khi chưa có kết quả (EXT-ANA-07)
- Khi phân tích món mới bị lỗi (backend tắt): tên món đổi thành món mới nhưng **kcal và điểm vẫn của món trước** (374 kcal, 20/100).
- Trước lần phân tích đầu tiên, popup hiện điểm **"84 – PHÙ HỢP"** và **"2300 kcal / 160g Prot"**. Đây là giá trị viết cứng trong `src/popup/popup.html` (dòng 208, 219).

### 🟡 BUG-11 – Đăng xuất xong vẫn hiện email cũ (EXT-AUTH-13)
- Sau Đăng xuất, khung "TÀI KHOẢN HIỆN TẠI" ở đầu popup vẫn ghi `qa.a@example.com`. `clearSession()` không xóa email; `updateUserEmailUI("")` thoát luôn khi email rỗng.

### 🟡 BUG-12 – Tên tệp xuất là UUID (EXT-EXP-01)
- Tệp tải về tên `recipe_nutrition_a32dbdcf-….json` thay vì theo tên món, vì popup đặt `a.download` và bỏ qua `Content-Disposition` do server gửi. Nội dung JSON và CSV (có BOM UTF-8) đúng.

### 🟡 BUG-13 – Popup cố định rộng 480px, bị tràn ngang khi khung hẹp (EXT-NF-06)
- `popup.css`: `body { width: 480px }`. Ở bề rộng 440px, header bị cắt ("Hồ sơ", "Xóa danh sách"). Side panel dùng cùng trang và thường hẹp hơn 480px. **Cần xác nhận lại trên side panel thật.**

### 🟡 BUG-14 – Popup xóa chữ đã gõ khi mục dị ứng không hợp lệ
- Ô thêm dị ứng trong popup: nhập trùng ("Tôm") hoặc dài hơn 60 ký tự thì có báo lỗi, nhưng **ô nhập bị xóa trắng**, người dùng phải gõ lại. Trang options giữ nguyên chữ. Vị trí: `src/popup/popup.js:1436` (render lại cả nhóm).

## 4. Quan sát (cần nhóm quyết định)

| # | Quan sát |
|---|---|
| O1 | Sau 3 lần "Xóa toàn bộ lịch sử phân tích" trong 1 giờ, **không xóa được tài khoản** trong tối đa 1 giờ, vì bước xóa dữ liệu AI bị giới hạn tần suất. Thông báo rõ ràng và không xóa dở dang gì. |
| O2 | Số liệu dinh dưỡng khi không có LLM sai rõ: 300g lòng heo → 22 kcal/phần; 200g mì trứng → carb 1.6 g; 100ml sữa bò → 10 kcal. |
| O3 | Lời giải thích dự phòng mâu thuẫn với điểm: "đạt mức 'Không phù hợp' (20/100)… tạo sự cân bằng lý tưởng". |
| O4 | Khẩu phần mặc định = số khẩu phần của công thức (ví dụ 4), nên điểm được chấm như thể ăn **cả nồi** trong một bữa (Cá kho 912 kcal vẫn "Rất phù hợp"). |
| O5 | Popup tải phông từ Google Fonts (`popup.html:8-10`), trong khi trang options cố ý không dùng phông ngoài. |
| O6 | Chi tiết lịch sử hiện mã kỹ thuật `LLM_HTTP_ERROR` cho người dùng. |
| O7 | Widget ghi "Phát hiện 1 công thức", README ghi "Phát hiện N món ăn". |
| O8 | Bản sao tạm của tab Lịch sử lưu trang **đang lọc** (ví dụ chỉ "ca kho") dưới cùng một khóa, nên khi ngoại tuyến người dùng tưởng đó là toàn bộ lịch sử. |

## 5. Kết quả từng case

### 1. Cài đặt & Manifest
| ID | KQ | Ghi chú |
|---|---|---|
| EXT-INS-01 → 05 | ⛔ | Cần nạp vào Chrome thật |

### 2. Đăng nhập / Phiên
| ID | KQ | Ghi chú |
|---|---|---|
| EXT-AUTH-01 | ✅ | Đăng ký/đăng nhập vào màn chính, ô mật khẩu được xóa, token được lưu |
| EXT-AUTH-02 | ✅ | "Vui lòng nhập email và mật khẩu." |
| EXT-AUTH-03 | ✅ | "Email hoặc mật khẩu không chính xác." |
| EXT-AUTH-04 | ✅ | "Email này đã được đăng ký. Hãy đăng nhập." |
| EXT-AUTH-05 | ✅ | "Mật khẩu cần tối thiểu 8 ký tự." |
| EXT-AUTH-06 | ✅ | "Email không hợp lệ." (đuôi `.test` cũng bị Macros coi là không hợp lệ) |
| EXT-AUTH-07 | ✅ | Lần đăng nhập sai thứ 11 → "Quá nhiều lần thử…" |
| EXT-AUTH-08 | ✅ | Báo không kết nối được :8001, nút được bật lại |
| EXT-AUTH-09 | ✅ | Hai nút bị khóa trong lúc gửi |
| EXT-AUTH-10 | ✅ | password → text → password |
| EXT-AUTH-11 | ✅ | Tải lại vẫn đăng nhập |
| EXT-AUTH-12 | ✅ | Hiện email đã dùng, bấm ✕ thì xóa (không lưu mật khẩu) |
| EXT-AUTH-13 | ✅ | Lần 1 ❌ (**BUG-11**); đạt sau lần sửa thứ 3 |
| EXT-AUTH-14 | ✅ | Đổi mật khẩu ở Macros, sau 31 giây → "Phiên đăng nhập đã hết hạn…" |
| EXT-AUTH-15 | ✅ | Mật khẩu chỉ gửi tới :8001; không nằm trong storage |
| EXT-AUTH-16 | ✅ | Sai mật khẩu khi xóa tài khoản → "Mật khẩu không đúng.", không bị đăng xuất |

### 3. Quét công thức
| ID | KQ | Ghi chú |
|---|---|---|
| EXT-SCAN-01 | ✅ | Đọc được JSON-LD, widget hiện đúng (xem O7). Phần badge: ⛔ |
| EXT-SCAN-02 | ✅ | Đọc được `@graph`, mảng, nhiều thẻ script, `@type` dạng mảng |
| EXT-SCAN-03 | ✅ | Lần 1 ❌ (**BUG-03**); đạt sau khi sửa |
| EXT-SCAN-04 | ⛔ | Dropdown cần `chrome.tabs` |
| EXT-SCAN-05 | ✅ | Đủ 8 dòng |
| EXT-SCAN-06 | ✅ | Đủ 7 dòng, có dòng "Gia vị: xì dầu…" |
| EXT-SCAN-07 | ✅ | "ăn ít dầu mỡ hơn" bị loại; "Muối: vừa đủ", "Hạt nêm: 1 ít" được giữ |
| EXT-SCAN-08 | ✅ | Trang tin tức → 0 công thức → màn "không phát hiện" |
| EXT-SCAN-09 | ✅ | Bấm ✕ thì widget bị gỡ |
| EXT-SCAN-10 | ⛔ | Cần side panel |
| EXT-SCAN-11 | ✅ | Gọi 2 lần vẫn chỉ có 1 widget |
| EXT-SCAN-12 → 15 | ⛔ | Cần `chrome.scripting`, tab thật, badge |

### 4. Menu chuột phải
| ID | KQ | Ghi chú |
|---|---|---|
| EXT-CTX-01 → 04 | ⛔ | Cần `chrome.contextMenus` |

### 5. Phân tích
| ID | KQ | Ghi chú |
|---|---|---|
| EXT-ANA-01 | ✅ | |
| EXT-ANA-02 | ✅ | 20 → Không phù hợp (đỏ); 57 → Khá phù hợp; 82 → Phù hợp; 87/92 → Rất phù hợp |
| EXT-ANA-03 | ✅ | 0.5 → 1 → 1.5, kcal tăng tương ứng (xem BUG-08) |
| EXT-ANA-04 | ✅ | Dừng ở 0.5; 2 lần bấm thừa không gửi request |
| EXT-ANA-05 | ✅ | Khởi tạo = 4 (xem O4) |
| EXT-ANA-06 | ✅ | "⚠️ Không tìm thấy danh sách nguyên liệu…" |
| EXT-ANA-07 | ✅ | Lần 1 ❌ (**BUG-10**); đạt sau lần sửa thứ 2 |
| EXT-ANA-08 | ✅ | 503 → "Không kết nối được tới Macros Calculator…", không bị đăng xuất |
| EXT-ANA-09 | ✅ | Công thức demo phân tích được (BUG-04 đã sửa: không còn báo nhầm tôm) |
| EXT-ANA-10 | ✅ | Tên `<img onerror>` hiện dạng chữ, script không chạy |
| EXT-ANA-11 | ⛔ | Cần side panel |

### 6. Dị ứng & tô sáng
| ID | KQ | Ghi chú |
|---|---|---|
| EXT-ALG-01 | ✅ | "200g tôm sú": CRITICAL/HIGH, điểm 20, "⚠️ KHÔNG NÊN ĂN" |
| EXT-ALG-02 | ✅ | "sa tế": CRITICAL/LOW "(chưa chắc chắn)", "⚠️ CẨN TRỌNG" |
| EXT-ALG-03 | ✅ | "lòng heo" → gout WARNING |
| EXT-ALG-04 | ✅ | "ớt" → NOTICE, trừ 5 điểm |
| EXT-ALG-05 | ✅ | TK-B → NOT_APPLICABLE, không có banner |
| EXT-ALG-06 | ✅ | PARTIAL + "Chưa kiểm tra đầy đủ…" |
| EXT-ALG-07 | ✅ | Có dòng miễn trừ y tế |
| EXT-ALG-08 | ✅ | 4/4 mục được tô, màu theo mức, có tooltip |
| EXT-ALG-09 | ✅ | Không tô input/textarea/script/đoạn hướng dẫn/widget; vẫn tô được dòng bị tách thẻ (`#split`) |
| EXT-ALG-10 | ✅ | `clear()` trả lại HTML giống hệt, giữ style và title gốc của `#styled` |

### 7. Hồ sơ dị ứng
| ID | KQ | Ghi chú |
|---|---|---|
| EXT-DIET-01 → 04 | ✅ | Thêm chip, gợi ý nhanh, chặn trùng, giới hạn 60 ký tự (xem BUG-14 về ô nhập ở popup) |
| EXT-DIET-05 | ✅ | Theo unit test `dietary_rules.test.js` |
| EXT-DIET-06 → 08 | ✅ | |
| EXT-DIET-09 | ✅ | Lần 1 ❌ (**BUG-01**, ở popup); đạt sau khi sửa |
| EXT-DIET-10 | ✅ | Báo không tải/không lưu được, không báo thành công giả |
| EXT-DIET-11 | ✅ | Dị ứng mới thêm có hiệu lực ở lần phân tích sau |
| EXT-DIET-12 | ✅ | Options: "Phần này chỉ để xem" |

### 8. Bữa ăn / Thay thế / Đi chợ
| ID | KQ | Ghi chú |
|---|---|---|
| EXT-MEAL-01 | ✅ | "[Bữa tối] Cá kho (1.5 phần) 342 kcal" có trong Macros |
| EXT-MEAL-02 | ✅ | |
| EXT-MEAL-03 | ✅ | 1.5 phần → 342 kcal, khớp với màn hình |
| EXT-MEAL-04 | ⏭️ | Chưa giả lập được trường hợp Macros từ chối |
| EXT-SUB-01 | ✅ | |
| EXT-SUB-02 | ✅ | Lần 1 ❌ (**BUG-05**); đạt sau lần sửa thứ 2 |
| EXT-SUB-03 | ✅ | |
| EXT-SUB-04 | ✅ | Lượt thứ 21 → "Bạn đã dùng hết lượt…" |
| EXT-SUB-05 | ⏭️ | |
| EXT-SHOP-01 | ✅ | 800 g → 400 g khi chọn 2/4 phần |
| EXT-SHOP-02 | ✅ | "một ít" |
| EXT-SHOP-03 | ✅ | tbsp → muỗng canh, cup → chén |
| EXT-SHOP-04 | ✅ | Nội dung sao chép đúng; nút đổi chữ 2 giây |

### 9. Lịch sử & Xuất (popup)
| ID | KQ | Ghi chú |
|---|---|---|
| EXT-HIS-01 | ✅ | Lần 1 ❌ (**BUG-09**); đạt sau lần sửa thứ 2 |
| EXT-HIS-02 | ✅ | Lần 1 ❌ (**BUG-08**); đạt sau lần sửa thứ 2 |
| EXT-HIS-03 | ✅ | 18 → 17 |
| EXT-HIS-04 | ✅ | Hủy thì giữ nguyên; đồng ý thì 22 → 0 |
| EXT-HIS-05 | ✅ | "Chưa có món ăn nào được phân tích." |
| EXT-EXP-01 | ✅ | Lần 1 ❌ (**BUG-12**); đạt sau lần sửa thứ 3 |
| EXT-EXP-02 | ✅ | CSV có BOM UTF-8, tiếng Việt đúng |
| EXT-EXP-03 | ✅ | "Cá hấp / xì dầu" → `Cá_hấp_xì_dầu_nutrition.json` |
| EXT-EXP-04 | ✅ | |

### 10–11. Trung Tâm Dữ Liệu (chung) & Tổng quan
| ID | KQ | Ghi chú |
|---|---|---|
| EXT-DC-01 → 04 | ✅ | Đủ 9 tab, phím mũi tên chuyển tab, có `aria-live` |
| EXT-DC-05 | ✅ | Banner "bản sao lúc…", nút xóa và checkbox bị khóa (xem O8) |
| EXT-DC-06 | ✅ | Báo lỗi sau khoảng 5 giây |
| EXT-DC-07 | ✅ | Macros tắt → ô nhập dị ứng bị khóa, không còn nút nào bấm được |
| EXT-DC-08 | ✅ | Hoàn tác → không có request DELETE nào |
| EXT-DC-09 | ✅ | Sau 8 giây gửi DELETE, mục biến mất |
| EXT-DC-10 | ⛔ | Chỉ có unit test `undo_queue` (flush) |
| EXT-DC-11 | ✅ | "Không xóa được “…”: Không kết nối được tới Macros", mục hiện lại |
| EXT-DC-12 | ✅ | Lần xuất thứ 11 → "Bạn thao tác quá nhiều lần…" |
| EXT-DC-13 | ✅ | Theo unit test `data_client` |
| EXT-OV-01 → 03 | ✅ | Số liệu đúng, cache 11 KB, tài khoản mới không lỗi |

### 12. Tab Lịch sử phân tích
| ID | KQ | Ghi chú |
|---|---|---|
| EXT-HIST-01 | ✅ | "ca kho" tìm ra "Cá kho" |
| EXT-HIST-02 | ✅ | 4 mức đều trả 200, không còn lỗi 422 |
| EXT-HIST-03 | ✅ | Lần 1 ❌ (**BUG-07**); đạt sau lần sửa thứ 2 |
| EXT-HIST-04 | ✅ | |
| EXT-HIST-05 | ✅ | Lần 1 ❌ (**BUG-06**); đạt sau lần sửa thứ 2 |
| EXT-HIST-06 | ✅ | Lần 1 ❌ (**BUG-06**); đạt sau lần sửa thứ 2 |
| EXT-HIST-07 | ✅ | Sắp xếp đúng theo cả 5 kiểu |
| EXT-HIST-08 | ⏭️ | Không đủ dữ liệu để có trang 2 |
| EXT-HIST-09 → 10 | ✅ | Có xung đột, điểm trước khi trừ, từng khoản trừ, cảnh báo PARTIAL, miễn trừ y tế (xem O6) |
| EXT-HIST-11 | ✅ | Ghi "Tôm rang 1.5 phần" vào Macros |
| EXT-HIST-12 → 14 | ✅ | 0.1 và 20 hợp lệ; 0.05, 20.5 và ngày mai bị chặn; 15h gợi ý bữa tối |
| EXT-HIST-15 | ✅ | `javascript:` không thành link |
| EXT-HIST-16 → 17 | ✅ | Xóa 3 mục có xác nhận `XOA`; tải tệp `lich-su-phan-tich-2026-11-09.json` |

### 13. Tab Công thức
| ID | KQ | Ghi chú |
|---|---|---|
| EXT-REC-01 | ✅ | `utm`/`fbclid`, `#top`, `/` cuối, http/https, host viết hoa → gom về 1 nhóm |
| EXT-REC-02 → 08 | ✅ | |
| EXT-REC-09 | ⏭️ | |
| EXT-REC-10 | ✅ | Bộ lọc tag tự bỏ |
| EXT-REC-11 | ✅ | "xoa", "xoá", "XÓA" được chấp nhận; "abc" thì không |
| EXT-REC-12 | ⏭️ | |

### 14–16. Bữa ăn, Thống kê, Cân nặng
| ID | KQ | Ghi chú |
|---|---|---|
| EXT-ML-01 | ⏭️ | |
| EXT-ML-02 → 07 | ✅ | |
| EXT-ML-08 | ⏭️ | |
| EXT-ST-01 → 07 | ✅ | TB 1.783 kcal (6 ngày có ghi); đạt 3 · vượt 1 · thiếu 2 (biên ±10% tính là đạt) |
| EXT-ST-08 → 09 | ⏭️ | |
| EXT-ST-10 | ✅ | Không có NaN |
| EXT-WT-01 → 06 | ✅ | Biên 1/700 kg, chặn ngày tương lai, cùng ngày thì cập nhật, có biểu đồ xu hướng |

### 17–18. Sao lưu & Quyền riêng tư
| ID | KQ | Ghi chú |
|---|---|---|
| EXT-BK-01 → 03 | ✅ | Không chứa email, mật khẩu hay token |
| EXT-BK-04 | ✅ | Cộng dị ứng, giữ cân nặng cũ, thêm 1 bữa mới, gộp tag, giữ ★ và ghi chú |
| EXT-BK-05 | ✅ | Lần 2: thêm 0, bỏ qua 8 |
| EXT-BK-06 → 08 | ✅ | |
| EXT-BK-09 | ✅ | Phần giới hạn 20 MB phía client; giới hạn 8 MB của server chưa thử |
| EXT-BK-10 → 12 | ✅ | |
| EXT-PV-01 → 06 | ✅ | |
| EXT-PV-07 | ✅ | Xem thêm O1 |

### 19–20. Bảo mật & phi chức năng
| ID | KQ | Ghi chú |
|---|---|---|
| EXT-SEC-01 | ✅ | Không có khóa API trong `extension/` |
| EXT-SEC-02 | ✅ | |
| EXT-SEC-03 | ✅ | Lần 1 ❌ (**BUG-02**); đạt sau khi sửa |
| EXT-SEC-04 | ✅ | 404 cho cả chi tiết, xuất và ghi bữa ăn |
| EXT-SEC-05 | ✅ | Kiểm tra theo mã nguồn (chỉ có 2 địa chỉ API cố định) |
| EXT-SEC-06 | ⛔ | |
| EXT-NF-01 → 02 | ⛔ | Cần trang thật trong Chrome |
| EXT-NF-03 → 04 | ⏭️ | |
| EXT-NF-05 | ⛔ | |
| EXT-NF-06 | ✅ | Lần 1 ❌ (**BUG-13**); đạt ở 360px sau lần sửa thứ 3 (cần xác nhận lại trên side panel thật) |
| EXT-NF-07 | ✅ | Options không tải tài nguyên ngoài (xem O5 cho popup) |

## 6. Việc còn lại

- Chạy 21 case **Blocked** trong Chrome thật: Load unpacked `extension/` → badge, widget mở side panel, menu chuột phải, dropdown nhiều món, inject khi tab mở trước, trang `chrome://`, trang thật (Cookpad, AllRecipes, BBC Food, vietnamnet).
- Chạy lại EXT-ALG-02/06 với LLM bật (có khóa thật) để xem trạng thái `OK`.
- Sau khi sửa lỗi: chạy lại các case Fail và thêm unit test cho `isLikelyIngredient` với các nguyên liệu ở BUG-03.
