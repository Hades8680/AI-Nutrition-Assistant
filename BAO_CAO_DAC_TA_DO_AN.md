# BÁO CÁO ĐẶC TẢ KỸ THUẬT & KIẾN TRÚC ĐỒ ÁN
## HỌC PHẦN: CÔNG NGHỆ PHÁT TRIỂN ỨNG DỤNG DOANH NGHIỆP

---

### ĐỀ TÀI:
# HỆ THỐNG TRỢ LÝ DINH DƯỠNG CÁ NHÂN HÓA VÀ ĐÁNH GIÁ CÔNG THỨC MÓN ĂN THỜI GIAN THỰC
### (AI PERSONALIZED NUTRITION & RECIPE ASSISTANT)

> **Tập trung**: Kiến trúc Chrome Extension Manifest V3, Động cơ bóc tách công thức thời gian thực, Tích hợp liên thông nền tảng nguồn mở Macros-Calculator và Trí tuệ nhân tạo cá nhân hóa thực đơn.

| Thành phần | Công nghệ / Nền tảng | Cổng dịch vụ | Vai trò chính |
| :--- | :--- | :--- | :--- |
| **Nền tảng Nguồn** | **Macros-Calculator** (FastAPI / SQLite) | `http://localhost:8001` | Quản lý thể trạng gốc, BMR/TDEE & Xác thực |
| **Tầng Middleware & AI** | **AI-Nutrition-Assistant** (FastAPI / Uvicorn) | `http://localhost:8000` | Tính toán dinh dưỡng, AI reasoning, Đồng bộ 2 chiều, Lịch sử, Xuất file |
| **Client Frontend** | **Chrome Extension** (Manifest V3 / JS / CSS) | Trình duyệt Client | Bóc tách DOM trang web ẩm thực, UI dinh dưỡng, Quản lý tài khoản |

---

## CHƯƠNG 1: TỔNG QUAN DỰ ÁN VÀ BỐI CẢNH ỨNG DỤNG DOANH NGHIỆP

### 1.1. Đặt vấn đề và Tính cấp thiết
Trong bối cảnh chuyển đổi số y tế và chăm sóc sức khỏe chủ động, người tiêu dùng ngày càng chú trọng đến chế độ ăn uống khoa học phù hợp với từng cá nhân (*Personalized Nutrition*). Khi duyệt các bài viết hướng dẫn nấu ăn trên mạng (như *Bách Hóa XANH, Cookpad, Hướng Nghiệp Á Âu...*), người dùng thường gặp phải một bất cập lớn: **công thức chỉ ghi cách nấu chung chung mà không cho biết món ăn đó có phù hợp với mục tiêu cân nặng (giảm mỡ, tăng cơ, duy trì) và chỉ số thể trạng riêng của họ hay không**.

Đối với môn học **Công nghệ phát triển ứng dụng doanh nghiệp**, bài toán đặt ra không phải là xây dựng một ứng dụng đóng kín đơn lẻ từ đầu, mà là:
1. **Khai thác và mở rộng nền tảng sẵn có (Platform Integration)**: Tận dụng mã nguồn mở *Macros-Calculator* để quản trị dữ liệu người dùng.
2. **Xây dựng cầu nối trung gian (Enterprise Middleware)**: Đóng vai trò là trung tâm tích hợp và tính toán logic nghiệp vụ.
3. **Phát triển ứng dụng biên thông minh (Smart Edge Client)**: Chrome Extension có khả năng tương tác trực tiếp với môi trường web bên ngoài, biến mọi trang web ẩm thực thành một giao diện đánh giá sức khỏe tức thì.

---

## CHƯƠNG 2: KIẾN TRÚC HỆ THỐNG VÀ PHÂN ĐỊNH VAI TRÒ CÁC THÀNH PHẦN

### 2.1. Mô hình Kiến trúc 3 tầng (3-Tier Enterprise Architecture)

```text
┌──────────────────────────────────────────────────────────────────────────────────┐
│                             TẦNG 1: CLIENT FRONTEND                              │
│                [CHROME EXTENSION - TIỆN ÍCH TRÌNH DUYỆT (MANIFEST V3)]            │
│  - Bóc tách DOM tự động từ website ẩm thực (Hướng Nghiệp Á Âu, Bách Hóa Xanh...) │
│  - Giao diện bảng điều khiển dinh dưỡng thời gian thực (Real-time Popup UI)      │
│  - Điều chỉnh khẩu phần tương tác (+ / − 0.5 portion)                            │
│  - Quản trị đa tài khoản & Ngăn kéo lịch sử sử dụng độc lập                      │
└────────────────────────────────────────┬─────────────────────────────────────────┘
                                         │ RESTful API (JSON / Bearer Token)
                                         ▼
┌──────────────────────────────────────────────────────────────────────────────────┐
│                       TẦNG 2: MIDDLEWARE & AI ENGINE (CỔNG 8000)                 │
│                      [AI-NUTRITION-ASSISTANT FASTAPI BACKEND]                    │
│  - Deterministic Nutrition Engine: Chuẩn hóa nguyên liệu, tính toán Calo/Macro   │
│  - Compatibility Scoring Algorithm: Chấm điểm độ phù hợp thể trạng (Thang 0-100) │
│  - AI Reasoning Service: Lập luận giải thích thực đơn và đề xuất vi chất dinh dưỡng│
│  - Two-Way Sync Handler: Đẩy/kéo dữ liệu đồng bộ với nền tảng nguồn              │
│  - Data Export Engine: Xuất báo cáo chuẩn định dạng .JSON và .CSV (UTF-8 BOM)    │
└────────────────────────────────────────┬─────────────────────────────────────────┘
                                         │ RESTful API Đồng bộ 2 chiều (Cổng 8001)
                                         ▼
┌──────────────────────────────────────────────────────────────────────────────────┐
│                   TẦNG 3: NỀN TẢNG NGUỒN MỞ MACROS-CALCULATOR (CỔNG 8001)        │
│                       [MACROS-CALCULATOR OPEN PLATFORM]                          │
│  - User Profile & Nutrition Goals Storage (SQLite: macros.db)                    │
│  - Công thức tính toán chuyển hóa cơ bản BMR & Tổng tiêu hao TDEE gốc             │
│  - Dịch vụ xác thực tài khoản & Cấu hình mục tiêu năng lượng nền tảng            │
└──────────────────────────────────────────────────────────────────────────────────┘
```

### 2.2. Phân định rõ ràng phạm vi của nền tảng nguồn Macros-Calculator
Để tuân thủ nguyên tắc **Separation of Concerns (Phân tách trách nhiệm)** trong kiến trúc phần mềm doanh nghiệp:
* **Vai trò của Macros-Calculator**: Được giới hạn chuẩn xác làm **Nguồn dữ liệu User Profile + Nutrition Goals + Xác thực thể trạng gốc**.
* **Vai trò của AI Nutrition Assistant (Extension + Middleware)**: Chịu trách nhiệm toàn bộ các nghiệp vụ giá trị gia tăng mới:
  * Đọc và phân rã nguyên liệu từ trang web bất kỳ.
  * AI hiểu ngữ nghĩa và tính năng lượng khẩu phần.
  * So sánh với hồ sơ thể trạng và tính điểm tương thích.
  * AI giải thích và đề xuất thay thế nguyên liệu trực tiếp trên bài báo.

### 2.3. Cơ chế đồng bộ dữ liệu hai chiều (Two-Way Synchronization)
* **Chiều Kéo (Pull Sync)**: Bấm *"Đồng bộ từ Macros-Calculator"* ➔ Middleware gọi `GET /api/settings` và `GET /api/users/me` của cổng 8001 để cập nhật chỉ số thể trạng mới nhất về Extension.
* **Chiều Đẩy (Push Sync)**: Khi người dùng chỉnh sửa hồ sơ trên Extension và bấm *"Lưu Hồ Sơ"*, Middleware tự động gọi `PUT /api/settings` trên cổng 8001 để cập nhật đồng bộ các chỉ số `height_cm`, `weight_kg`, `activity_level`, `goal_rate_kg_per_week` sang CSDL của Macros-Calculator.

---

## CHƯƠNG 3: ĐẶC TẢ CHI TIẾT TIỆN ÍCH TRÌNH DUYỆT (CHROME EXTENSION)

### 3.1. Cấu trúc nội tại Manifest V3
Tiện ích được thiết kế theo tiêu chuẩn Manifest V3 hiện đại nhất của Google:
* `manifest.json`: Khai báo quyền hạn tối thiểu gồm `activeTab`, `storage`, `scripting`.
* `content_script.js`: Chạy độc lập trong ngữ cảnh trang web, chịu trách nhiệm bóc tách dữ liệu DOM.
* `popup.html`, `popup.css`, `popup.css`: Giao diện người dùng thời gian thực với bảng màu Dark Mode cao cấp, thiết kế mượt mà (glassmorphism, micro-animations).

### 3.2. Thuật toán bóc tách công thức đa tầng (Smart Recipe DOM Extractor)
Hệ thống giải quyết triệt để vấn đề phân mảnh cấu trúc web tại Việt Nam:
1. **Tầng 1 (JSON-LD Schema)**: Tự động trích xuất các thẻ `<script type="application/ld+json">` chuẩn Schema Recipe quốc tế.
2. **Tầng 2 (Microdata)**: Tìm kiếm thuộc tính `[itemprop="recipeIngredient"]` hoặc `[itemprop="ingredients"]`.
3. **Tầng 3 (Smart Heading Navigation)**: Tối ưu hóa cho các trang ẩm thực Việt Nam (như *Hướng Nghiệp Á Âu `huongnghiepaau.com`, Bách Hóa XANH, Cookpad, Eva Ẩm Thực*):
   * Quét tiêu đề chứa từ khóa: `Nguyên liệu`, `Thành phần`, `Chuẩn bị`.
   * Tự động thu thập các thẻ danh sách `ul/ol li` hoặc các dòng văn bản `p` có định lượng (`500g thịt bò`, `2 củ khoai tây`, `1 muỗng dầu olive`...) nằm sau tiêu đề đó cho đến khi gặp tiêu đề `Cách làm` hoặc `Các bước`.
4. **Cơ chế nạp tự động (Dynamic Script Injection)**: Sử dụng `chrome.scripting.executeScript` nạp script ngay lập tức trên các tab mở sẵn mà người dùng không cần phải tải lại trang.

### 3.3. Cơ chế cảnh báo trang phi ẩm thực (Non-Culinary Detection)
Khi người dùng mở Extension trên một trang web không phải bài viết ẩm thực (ví dụ: Google, YouTube, Báo Dân Trí):
* Hệ thống hiển thị thẻ cảnh báo chuyên nghiệp: **`🔍🍽️ Không Phát Hiện Công Thức Nấu Ăn`**.
* Nêu rõ lý do trang web không chứa danh sách nguyên liệu định lượng.
* Gợi ý danh sách các trang web ẩm thực trải nghiệm tốt nhất.
* Cung cấp nút bấm **`🧪 Xem Món Mẫu (Demo)`** để người dùng hoặc ban giám khảo có thể trải nghiệm giao diện phân tích món ăn mẫu ngay lập tức.

### 3.4. Hệ thống tính toán và giao diện người dùng
1. **Thanh trạng thái cầu nối (Bridge Bar)**:
   * Minh bạch tài khoản hiện tại (`👤 lequangthinh@gmail.com`).
   * Nền tảng sức khỏe tích hợp (`🎯 Macros Calculator Platform`).
   * Tên miền trang web công thức đang xem (`🌐 huongnghiepaau.com`).
2. **Bộ nhớ đa tài khoản & Chuyển đổi nhanh**:
   * Lưu trữ danh sách tài khoản đã dùng, hiển thị dạng thẻ chip (`👤 demouser`, `👤 user_cut`).
   * Hỗ trợ nút **`✕`** xóa từng tài khoản lẻ và nút **`Xóa danh sách`** dọn dẹp sạch sẽ.
   * Nút ẩn/hiện mật khẩu trực quan (`👁️ / 🙈`).
3. **Ngăn kéo Lịch sử (History Drawer)**:
   * Lưu lại toàn bộ các lần quét món ăn theo từng tài khoản.
   * Hiển thị đầy đủ: Tên món, Điểm tương thích & Phân hạng (màu sắc trực quan), Calo, Đạm, Khẩu phần và Ngày giờ quét chuẩn Việt Nam.
   * **Chạm để xem lại (One-Click Replay)**: Bấm vào thẻ bất kỳ trong lịch sử để nạp lại toàn bộ chi tiết phân tích trên màn hình chính.
   * **Quản lý xóa**: Hỗ trợ nút thùng rác **`🗑️`** xóa lẻ từng món và nút **`🗑️ Xóa hết`** dọn sạch lịch sử.
4. **Xuất dữ liệu chuẩn công nghiệp**:
   * **JSON**: Định dạng cấu trúc RESTful phục vụ tích hợp với các hệ thống quản lý thực đơn khác.
   * **CSV (UTF-8 BOM)**: Tương thích hoàn hảo với Microsoft Excel và Google Sheets, phục vụ chuyên gia dinh dưỡng và lập danh sách đi chợ.

### 3.5. ĐẶC TẢ CHI TIẾT CÁC YÊU CẦU ĐẶC THÙ TỪ GIẢNG VIÊN VỪA TRIỂN KHAI

Nhằm trả lời thấu đáo các câu hỏi vấn đáp và tiêu chí đánh giá khắt khe của Giảng viên hướng dẫn môn học, nhóm đã giải quyết trọn vẹn 3 bài toán kiến trúc then chốt:

#### A. Bài toán Lưu Trữ Dữ Liệu Người Dùng (Data Persistence Architecture)
* **Câu hỏi của Giảng viên**: *"Thông tin người dùng được lưu ở đâu? Khi thay đổi tài khoản thì dữ liệu được quản lý thế nào để không bị ghi đè hay mất thông tin?"*
* **Giải pháp kiến trúc 3 tầng phân định rạch ròi**:
  1. **CSDL Nền tảng Nguồn (Macros-Calculator)**: Lưu trong SQLite (`macros.db`), gồm bảng `users` và `settings`. Chịu trách nhiệm lưu trữ các thông số nhân trắc học gốc: chiều cao, cân nặng, ngày sinh/tuổi, giới tính, mức vận động, mục tiêu calo/macro cơ sở.
  2. **CSDL Tầng Trung Gian (AI Nutrition Assistant Backend)**: Lưu trong SQLite (`nutrition_assistant.db`), gồm bảng `users`, `user_profiles`, `nutrition_profiles` và `user_recipe_history`. Lưu các trường mở rộng phục vụ nghiệp vụ ăn uống cá nhân hóa: ngân sách calo thực tế, khẩu phần ăn, sở thích dinh dưỡng, dị ứng và bảng tính toán chuyển hóa BMR/TDEE.
  3. **Bộ nhớ Biên Trình Duyệt (Chrome Storage Local)**: Lưu trên `chrome.storage.local` của client: `jwt_token` phiên làm việc, danh sách `saved_accounts` (hỗ trợ chuyển đổi nhanh) và `cached_user_profile` (tăng tốc độ tải giao diện).
* **Cơ chế Cô lập Đa Tài khoản (Multi-Account Isolation)**:
  * Khi người dùng đăng xuất (`handleLogout`), toàn bộ cache của tài khoản cũ bị dọn dẹp sạch sẽ.
  * Khi đăng nhập tài khoản mới, hệ thống nạp đúng hồ sơ của tài khoản đó. Nếu tài khoản mới chưa có hồ sơ, Middleware tự động khởi tạo hồ sơ tiêu chuẩn (*Default Profile*) thay vì trả về lỗi 404.
  * Khi sửa đổi hồ sơ trên Extension, cơ chế **Two-Way Sync** tự động kích hoạt `PUT /api/settings` đẩy ngược dữ liệu sang Macros-Calculator, bảo toàn dữ liệu gốc.

#### B. Bài toán Lưu Vết Lịch Sử Quét Bài Báo (Recipe Audit Trail & History Management)
* **Yêu cầu của Giảng viên**: *"Cần có lịch sử lưu vết những lần sử dụng Extension của từng tài khoản để chứng minh tính ứng dụng và khả năng theo dõi tiến trình dinh dưỡng"*.
* **Giải pháp triển khai trọn vẹn**:
  1. **Mô hình Dữ liệu Lịch sử (`UserRecipeHistory`)**: Mỗi lần Extension quét bài báo và phân tích thành công, một bản ghi được lưu tự động gồm: `user_id` (tài khoản), `recipe_id` (mã công thức), `servings_analyzed` (khẩu phần), `compatibility_score` (điểm 0-100), `compatibility_tier` (xếp loại), `personalized_metrics` (calo/macro chi tiết) và `analyzed_at` (thời gian quét UTC).
  2. **Giao diện Ngăn Kéo Lịch Sử Trực Quan (`History Drawer`)**: Bấm nút **`📜 Lịch sử`** trên Header để mở danh sách bài báo đã quét, phân tách biệt lập theo tài khoản hiện hành. Thẻ món ăn hiển thị rõ: tên món, thời gian quét chuẩn Việt Nam (`vi-VN`), huy hiệu điểm số màu sắc trực quan (xanh lá/vàng cam/đỏ) và chỉ số Calo/Protein/Khẩu phần.
  3. **Tính năng Chạm Để Xem Lại (One-Click Replay)**: Bấm vào bất kỳ thẻ món ăn nào trong lịch sử, Extension sẽ tự động nạp lại toàn bộ chi tiết phân tích, biểu đồ và lời khuyên AI của món ăn đó lên màn hình chính.
  4. **Xóa Chọn Lọc và Dọn Sạch (Granular & Bulk Deletion)**: Hỗ trợ nút thùng rác **`🗑️`** trên từng thẻ món để xóa lẻ (`DELETE /api/recipes/history/{id}`) và nút **`🗑️ Xóa hết`** trên thanh tiêu đề để dọn dẹp toàn bộ lịch sử tài khoản.

#### C. Minh Bạch Vai Trò Cầu Nối Trung Gian (Integration Bridge Visibility)
* **Yêu cầu của Giảng viên**: *"Phải thể hiện rõ ràng cho người xem thấy Extension đang làm trung gian giữa website nào và nền tảng nào"*.
* **Giải pháp**: Xây dựng **Thanh Trạng Thái Cầu Nối (Bridge Bar)** ghim cố định ngay đầu Extension hiển thị trực quan 3 thành phần liên thông:
  1. `👤 TÀI KHOẢN HIỆN TẠI`: `lequangthinh@gmail.com`
  2. `🎯 NỀN TẢNG SỨC KHỎE`: `Macros Calculator Platform` *(đã loại bỏ số cổng 8001 để đảm bảo thẩm mỹ chuyên nghiệp)*
  3. `🌐 TRANG CÔNG THỨC`: Bóc tách trực tiếp hostname bài báo đang duyệt *(ví dụ: `huongnghiepaau.com`, `bachhoaxanh.com`...)*.

---

## CHƯƠNG 4: KẾT QUẢ TRIỂN KHAI VÀ KIỂM THỬ HỆ THỐNG


### 4.1. Minh chứng Cá nhân hóa Chéo (Cross-User Verification)
Hệ thống chứng minh rõ ràng tính cá nhân hóa thực tế: Cùng 1 món ăn trên mạng, khi quét bằng các tài khoản khác nhau sẽ cho ra kết quả hoàn toàn khác biệt:

| Tài khoản | Mục tiêu thể trạng | Ngân sách Calo | Điểm tương thích | Đánh giá & Khuyến nghị của AI |
| :--- | :--- | :--- | :--- | :--- |
| **`user_cut`** | Giảm mỡ nhanh | 1,600 kcal | **45/100 (Ít phù hợp)** | Món ăn có lượng calo và chất béo cao so với mức thâm hụt năng lượng. Khuyên giảm dầu bơ và tăng thêm rau xanh. |
| **`demouser`** | Duy trì cân nặng | 2,150 kcal | **78/100 (Phù hợp)** | Năng lượng lý tưởng cho bữa chính, tỷ lệ đạm và tinh bột cân đối. |
| **`user_bulk`** | Tăng cơ bắp | 2,850 kcal | **92/100 (Rất phù hợp)** | Dồi dào Protein chất lượng cao, cung cấp calo dồi dào hỗ trợ phát triển cơ bắp. |

### 4.2. Kết quả kiểm thử tự động
Bộ kiểm thử tự động 19 kịch bản test bằng `pytest` đạt kết quả:
* **Tỷ lệ vượt qua: 19/19 tests (100% Passed)**.
* **Thời gian thực thi: 20.85s**.
* Bao phủ: Xác thực JWT, Tích hợp API Macros-Calculator, Thuật toán BMR/TDEE Mifflin-St Jeor, Bóc tách công thức, Lưu/Xóa lịch sử và Xuất dữ liệu JSON/CSV.

---

## CHƯƠNG 5: KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN
* **Kết quả đạt được**: Xây dựng thành công hệ sinh thái tích hợp hoàn chỉnh giữa Nền tảng nguồn mở, Tầng Middleware AI và Tiện ích Chrome Extension.
* **Tính ứng dụng**: Tiện ích hoạt động mượt mà trên môi trường thực tế, đáp ứng đầy đủ tiêu chí của môn học Công nghệ phát triển ứng dụng doanh nghiệp.
* **Hướng phát triển**: Mở rộng nhận diện hình ảnh món ăn qua mô hình Multimodal AI và triển khai tiện ích trên nền tảng di động.
