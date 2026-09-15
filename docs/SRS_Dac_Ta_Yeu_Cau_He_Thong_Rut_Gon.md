# ĐẶC TẢ YÊU CẦU HỆ THỐNG PHẦN MỀM (SRS) — BẢN RÚT GỌN (EXECUTIVE EDITION)

**Tên đề tài:** Tích hợp AI vào tiện ích trình duyệt để phân tích dinh dưỡng và đánh giá mức độ phù hợp của công thức món ăn đối với từng người dùng  
**Tên tiếng Anh:** AI Personalized Nutrition & Recipe Assistant  
**Học phần:** Công nghệ phát triển ứng dụng doanh nghiệp  
**Phiên bản:** 1.0 (Compact Edition ~ 12–13 trang)  

---

## BẢNG THÔNG TIN TỔNG QUAN

| Tiêu chí | Nội dung đặc tả |
| :--- | :--- |
| **Loại tài liệu** | Software Requirements Specification (SRS) — Bản Rút Gọn Súc Tích |
| **Nền tảng mã nguồn mở (Core)** | Macros Calculator (Quản lý hồ sơ thể chất & Chỉ tiêu dinh dưỡng BMR/TDEE) |
| **Thành phần tiện ích (Extension)** | Browser Extension Manifest V3 trên nền tảng Chromium (Chrome, Edge) |
| **Thành phần Trí tuệ nhân tạo (AI)** | LLM Service hỗ trợ bóc tách fallback, chuẩn hóa nguyên liệu & sinh khuyến nghị |
| **Phạm vi tài liệu** | Toàn diện 13 chương, 20 chức năng (FR), 5 yêu cầu AI, 10 phi chức năng & 9 Use Cases |

---

## MỤC LỤC 13 CHƯƠNG

- **Chương 1:** Giới thiệu đề tài
- **Chương 2:** Mô tả bài toán
- **Chương 3:** Phạm vi đề tài (In-Scope & Out-of-Scope)
- **Chương 4:** Các tác nhân của hệ thống (Actors)
- **Chương 5:** Quy trình nghiệp vụ tổng thể (14 bước)
- **Chương 6:** Yêu cầu chức năng (FR-01 đến FR-20)
- **Chương 7:** Chi tiết cá nhân hóa (Personalization & Compatibility)
- **Chương 8:** Yêu cầu Trí tuệ nhân tạo (AI-01 đến AI-05)
- **Chương 9:** Yêu cầu dữ liệu & Ma trận luân chuyển thông tin
- **Chương 10:** Yêu cầu phi chức năng (NFR-01 đến NFR-10)
- **Chương 11:** Đặc tả Ca sử dụng (UC-01 đến UC-09)
- **Chương 12:** Đặc tả dữ liệu Vào / Ra (JSON Schemas)
- **Chương 13:** Kiến trúc khái niệm hệ thống & Kết luận

---

# CHƯƠNG 1 — GIỚI THIỆU ĐỀ TÀI

- **1.1. Tên đề tài:** Tích hợp AI vào tiện ích trình duyệt để phân tích dinh dưỡng và đánh giá mức độ phù hợp của công thức món ăn đối với từng người dùng (*AI Personalized Nutrition & Recipe Assistant*).
- **1.2. Bối cảnh:** Internet là kho công thức nấu ăn vô tận, tuy nhiên đa phần các bài viết chỉ hướng dẫn cách nấu mà thiếu hụt thông tin định lượng dinh dưỡng chính xác, hoặc tách rời khỏi đặc điểm sinh học và mục tiêu thể chất của người đọc. Đề tài kết hợp nền tảng tính toán dinh dưỡng mã nguồn mở *Macros Calculator* với *Browser Extension* và *AI* để giải quyết triệt để vấn đề này.
- **1.3. Lý do thực hiện:** Loại bỏ việc nhập liệu thủ công tốn thời gian; chuẩn hóa sự phong phú về tên gọi và đơn vị đo lường ẩm thực địa phương; mang lại góc nhìn cá nhân hóa: một món ăn có thể tốt cho người này nhưng không phù hợp với mục tiêu giảm mỡ của người khác.
- **1.4. Mục tiêu cốt lõi:** Tự động phát hiện và bóc tách công thức trên trang web; chuẩn hóa nguyên liệu; tính toán chuẩn xác Calo/Macros bằng thuật toán xác định; chấm điểm tương thích cá nhân (0 - 100); cung cấp giải thích và khuyến nghị ẩm thực bằng AI.
- **1.5. Đối tượng sử dụng:** Người ăn kiêng kiểm soát cân nặng (giảm cân, tăng cân, duy trì), người tập gym/fitness theo dõi Macros, người nấu ăn gia đình chú trọng sức khỏe và người dùng phổ thông.
- **1.6. Giới hạn hệ thống:** Đóng vai trò trợ lý thông tin dinh dưỡng tổng quát; không chẩn đoán hay kê đơn y khoa; không nhận diện món ăn từ camera thời gian thực.

---

# CHƯƠNG 2 — MÔ TẢ BÀI TOÁN

### 2.1. Quy trình thực tế của người dùng
Người dùng lướt web tìm công thức -> Đọc nguyên liệu -> Băn khoăn về lượng Calo/Macros -> Phải sao chép thủ công từng nguyên liệu để tra cứu bên ngoài -> Không biết món có làm vượt calo của bản thân hay không -> Nản lòng bỏ qua.

### 2.2. Các trở ngại chính
1. **Không biết chính xác Calories & Macros:** Đa số các trang blog không có bảng phân tích thành phần.
2. **Tên nguyên liệu & đơn vị phi chuẩn:** Dùng đơn vị ước lượng mờ (muỗng, chén, quả, lát) hoặc từ ngữ tiếp thị.
3. **Cấu trúc web phân tán:** Mỗi website có cấu trúc HTML riêng biệt, gây khó khăn cho việc tra cứu cơ học.
4. **Thiếu tương quan cá nhân:** Một món ăn 600 kcal có thể tốt cho người xả cơ nhưng làm phá vỡ kế hoạch giảm mỡ.

> **Bài toán trung tâm:** *“Làm thế nào để hệ thống tự động hiểu một công thức trực tuyến và đánh giá nó dựa trên nhu cầu dinh dưỡng cá nhân của từng người dùng?”*

---

# CHƯƠNG 3 — PHẠM VI ĐỀ TÀI

| Trong phạm vi (In-Scope — MVP) | Ngoài phạm vi (Out-of-Scope) |
| :--- | :--- |
| • Tiện ích mở rộng Chromium (Manifest V3) | • Chẩn đoán, kê đơn hoặc điều trị y tế |
| • Xác thực & đồng bộ hồ sơ Macros Calculator | • Cam kết hỗ trợ 100% mọi website chặn bot gắt gao |
| • Phát hiện recipe (DOM Schema & AI Fallback) | • Nhận diện món ăn qua Camera thời gian thực |
| • Chuẩn hóa tên thực phẩm & đơn vị sang hệ mét | • OCR thực đơn / hóa đơn nhà hàng chụp nghiêng mờ |
| • Tính toán xác định: Calories, Protein, Carbs, Fat | • Trợ lý giọng nói (Voice Assistant) |
| • Chấm điểm tương thích cá nhân (0 - 100) theo mục tiêu | • Tự huấn luyện mô hình ngôn ngữ lớn từ đầu |
| • AI sinh giải thích & đề xuất thay thế nguyên liệu | • Tự động đặt mua nguyên liệu trực tuyến |

---

# CHƯƠNG 4 — CÁC TÁC NHÂN CỦA HỆ THỐNG (ACTORS)

| Tác nhân (Actor) | Bản chất / Vai trò | Trách nhiệm chính |
| :--- | :--- | :--- |
| **Actor 1: Người dùng** | Con người / Thụ hưởng | Đăng nhập, mở web recipe, yêu cầu phân tích, xem dinh dưỡng, điểm phù hợp, khuyến nghị AI, lưu và xuất dữ liệu. |
| **Actor 2: Browser Extension** | Client-side UI & Agent | Nhúng vào trang web hiện hành, quét DOM phát hiện recipe, trích xuất dữ liệu thô và hiển thị giao diện báo cáo tại chỗ. |
| **Actor 3: Macros Calculator** | Open-source Core Platform | Quản lý tài khoản, lưu trữ thông số thể chất sinh học và chỉ tiêu mục tiêu (Calories, Protein, Carbs, Fat). |
| **Actor 4: Nutrition Provider** | Cơ sở dữ liệu bên ngoài | Cung cấp số liệu năng lượng và dưỡng chất định lượng chuẩn trên 100g thực phẩm. |
| **Actor 5: AI Service Engine** | Dịch vụ AI / Middleware | Hỗ trợ bóc tách fallback, chuẩn hóa nguyên liệu và sinh giải thích / khuyến nghị cá nhân hóa (Không phải là người dùng). |

---

# CHƯƠNG 5 — MÔ TẢ QUY TRÌNH NGHIỆP VỤ TỔNG THỂ

| Bước | Thao tác nghiệp vụ | Chi tiết xử lý & Thành phần tham gia |
| :---: | :--- | :--- |
| **01** | Đăng nhập tiện ích | Người dùng đăng nhập trên Browser Extension; xác thực qua API Macros Calculator. |
| **02** | Đồng bộ hồ sơ dinh dưỡng | Tiện ích nạp mục tiêu cá nhân: Calorie target và tỷ lệ Macro (Protein, Carbs, Fat). |
| **03** | Mở trang web công thức | Người dùng truy cập vào một trang bài viết nấu ăn bất kỳ trên trình duyệt web. |
| **04** | Phát hiện công thức | Extension tự động kiểm tra Schema.org Recipe hoặc cấu trúc từ khóa trong cây DOM. |
| **05** | Trích xuất recipe thô | Bóc tách tên món, số khẩu phần và danh sách nguyên liệu (kết hợp AI fallback nếu cần). |
| **06** | Chuẩn hóa nguyên liệu | AI Service phân rã định lượng, chuẩn hóa tên thực phẩm và quy đổi đơn vị về gram/ml. |
| **07** | Tra cứu dinh dưỡng chuẩn | Truy vấn database thực phẩm để lấy Calo, Protein, Carbs, Fat trên 100g cho từng nguyên liệu. |
| **08** | Tính toán dinh dưỡng tổng | Cộng dồn năng lượng và macros của toàn bộ món ăn bằng công thức số học xác định. |
| **09** | Quy đổi theo khẩu phần | Chia đều các chỉ số dinh dưỡng tổng cho số lượng khẩu phần ăn (servings). |
| **10** | Đối soát với chỉ tiêu cá nhân| Tính tỷ trọng % đóng góp của một khẩu phần so với ngân sách dinh dưỡng ngày của người dùng. |
| **11** | Tính điểm tương thích | Thuật toán tính điểm số (0 - 100) và xếp loại (từ Không phù hợp đến Rất phù hợp). |
| **12** | Sinh giải thích & khuyến nghị | AI Service diễn giải lý do điểm số và gợi ý cách gia giảm, thay thế nguyên liệu thực tế. |
| **13** | Hiển thị kết quả trên UI | Render báo cáo trực quan lên giao diện Extension tại tab hiện hành. |
| **14** | Lưu trữ / Xuất dữ liệu | Người dùng có thể lưu công thức vào danh mục cá nhân hoặc xuất ra file JSON/CSV. |

---

# CHƯƠNG 6 — YÊU CẦU CHỨC NĂNG (FUNCTIONAL REQUIREMENTS)

### 6.1. Bảng đặc tả yêu cầu chức năng FR-01 đến FR-10

| Mã YC | Tên chức năng | Mục đích | Đầu vào | Xử lý nghiệp vụ | Đầu ra | Ngoại lệ |
| :---: | :--- | :--- | :--- | :--- | :--- | :--- |
| **FR-01** | Đăng nhập người dùng | Xác thực phiên làm việc | Tên đăng nhập, Mật khẩu / Token | Xác thực qua Macros Calculator API | Token phiên hợp lệ | Sai thông tin -> Cảnh báo |
| **FR-02** | Xem hồ sơ dinh dưỡng | Kiểm tra chỉ tiêu áp dụng | User ID, Session Token | Lấy BMR/TDEE, Macros target từ database | Bảng chỉ tiêu cá nhân | Chưa có -> Yêu cầu cài đặt |
| **FR-03** | Phát hiện recipe | Nhận diện công thức tự động | DOM trang web hiện tại | Quét thẻ Schema.org hoặc từ khóa DOM | Cờ hasRecipe (True/False) | Không có recipe -> Báo trang tin |
| **FR-04** | Trích xuất recipe | Thu thập dữ liệu bài viết | Vùng DOM công thức | Bóc tách Tên, Khẩu phần, Nguyên liệu thô | Dữ liệu recipe thô | Cấu trúc lạ -> Dùng AI Fallback |
| **FR-05** | Chuẩn hóa nguyên liệu | Quy đổi về chuẩn cơ sở | Chuỗi nguyên liệu thô | Tách tên, định lượng, đổi đơn vị sang gram | Danh mục nguyên liệu chuẩn | Gia vị mờ -> Ước lượng tối thiểu |
| **FR-06** | Tra cứu nutrition | Lấy chỉ số dinh dưỡng chuẩn | Tên thực phẩm, Khối lượng | Truy vấn database dinh dưỡng tiêu chuẩn | Chỉ số Calo/Macros trên 100g | Không thấy -> Tìm loại tương đương |
| **FR-07** | Tính nutrition tổng | Xác định tổng calo món ăn | Bảng dinh dưỡng nguyên liệu | Cộng dồn số học: Tổng Calo, P, C, F | Bộ 4 chỉ số dinh dưỡng tổng | Thiếu số liệu -> Cảnh báo rõ |
| **FR-08** | Tính nutrition theo serving | Định lượng cho 1 suất ăn | Dinh dưỡng tổng, Số serving | Phép chia: Nutrition / Servings | Dinh dưỡng 1 khẩu phần | Serving = 0 -> Mặc định gán = 1 |
| **FR-09** | Lấy nutrition profile | Lấy chỉ tiêu đối chiếu | User ID | Lấy ngân sách calo & macro bữa ăn | Đối tượng mục tiêu người dùng | Mất kết nối -> Lấy cache gần nhất |
| **FR-10** | Đối chiếu công thức - target | Xác định tỷ trọng dinh dưỡng | Dinh dưỡng khẩu phần, Target | Tính % Calorie, % Protein, % Carb, % Fat | Tỷ lệ phần trăm đóng góp | Target = 0 -> Xử lý an toàn |

### 6.2. Bảng đặc tả yêu cầu chức năng FR-11 đến FR-20

| Mã YC | Tên chức năng | Mục đích | Đầu vào | Xử lý nghiệp vụ | Đầu ra | Ngoại lệ |
| :---: | :--- | :--- | :--- | :--- | :--- | :--- |
| **FR-11** | Tính Compatibility | Lượng hóa mức độ phù hợp | Khẩu phần & User target | Thuật toán trừ điểm phạt xác định (0-100) | Điểm tương thích & Nhãn | Thuật toán thuần toán học 100% |
| **FR-12** | AI giải thích kết quả | Diễn giải ngữ nghĩa dễ hiểu | Dinh dưỡng, Điểm số, Target | AI sinh văn bản giải thích lý do điểm số | Đoạn văn tóm tắt tiếng Việt | AI lỗi -> Dùng câu mẫu logic |
| **FR-13** | AI đưa khuyến nghị | Đề xuất tối ưu món ăn | Nguyên liệu, macros lệch | AI gợi ý thay thế, giảm bớt liều lượng | Danh sách 2-4 lời khuyên | Đã tối ưu -> Gợi ý món phụ |
| **FR-14** | Hiển thị kết quả trên UI | Truyền tải thông tin trực quan | Dữ liệu phân tích hoàn chỉnh | Render giao diện popup/panel tại chỗ | Giao diện đồ họa tiện ích | Lỗi màn hình -> Thu gọn tối giản |
| **FR-15** | Lưu recipe | Lưu trữ món ăn yêu thích | Thao tác người dùng | Lưu tên món, URL, dinh dưỡng, điểm số | Trạng thái 'Đã lưu' thành công | Đã lưu -> Cho phép cập nhật |
| **FR-16** | Xem lịch sử | Tra cứu lại món đã phân tích | Lệnh mở tab Lịch sử | Truy xuất danh sách sắp xếp theo ngày | Bảng danh sách lịch sử | Lịch sử rỗng -> Hiện hướng dẫn |
| **FR-17** | Export JSON | Sao lưu dữ liệu phân tích | Lựa chọn Export JSON | Tuần tự hóa đối tượng thành chuỗi JSON | Tệp .json tải về máy | Chặn tải file -> Yêu cầu quyền |
| **FR-18** | Export CSV | Xuất bảng mở trên Excel | Lựa chọn Export CSV | Định dạng bảng phân tách phẩy (UTF-8 BOM) | Tệp .csv tải về máy | Dấu phẩy trong tên -> Đóng ngoặc |
| **FR-19** | Thay đổi serving | Linh hoạt tính theo số người | Số khẩu phần mới | Nhân hệ số tỷ lệ và cập nhật lại số liệu | Số liệu dinh dưỡng mới | Nhập âm/0 -> Giới hạn min 0.5 |
| **FR-20** | Xử lý lỗi hệ thống | Đảm bảo trải nghiệm liên tục | Mã lỗi mạng/API/DOM | Bắt lỗi và chuyển thành thông báo thân thiện | Hộp thoại hướng dẫn xử lý | Lỗi nặng -> Thông báo bảo trì |

---

# CHƯƠNG 7 — CHI TIẾT CÁ NHÂN HÓA (PERSONALIZATION)

- **Nguyên lý cốt lõi:** $\text{Recipe Nutrition} + \text{User Nutrition Target} = \text{Personalized Analysis}$.
- Mốc chuẩn tham chiếu: Một bữa ăn chuẩn chiếm **30% đến 35%** tổng ngân sách dinh dưỡng trong ngày của người dùng.

### 7.1. Ví dụ đối soát thực tế
- **Hồ sơ User (Giảm mỡ):** Calo mục tiêu: 2300 kcal/ngày | Protein: 160g | Carbs: 230g | Fat: 60g.
- **Món ăn đang xem:** 1 Khẩu phần: 550 kcal | Protein: 42g | Carbs: 31g | Fat: 22g.
- **Kết quả đánh giá:**
  - Năng lượng chiếm 23.9% ngân sách ngày (an toàn trong mức cho phép 30%).
  - Cung cấp 26.3% nhu cầu Protein cả ngày với lượng carb rất thấp (31g) -> Rất có lợi cho duy trì cơ.
  - Điểm tương thích số học: **82/100** -> Phân loại **"Phù hợp"**.

### 7.2. Thang đánh giá mức độ phù hợp với người dùng

| Khoảng điểm | Mức độ phù hợp | Định hướng ý nghĩa dinh dưỡng |
| :---: | :--- | :--- |
| **0 – 30** | **Không phù hợp** | Món ăn lệch nghiêm trọng với mục tiêu (quá nhiều calo/chất béo hoặc thiếu hụt hoàn toàn dinh dưỡng). |
| **31 – 50** | **Ít phù hợp** | Có sự chênh lệch lớn về tỷ lệ macro; chỉ nên ăn lượng nhỏ hoặc cần thay đổi lớn trong nguyên liệu. |
| **51 – 70** | **Khá phù hợp** | Món ăn chấp nhận được cho bữa ăn thông thường nhưng chưa thực sự tối ưu cho mục tiêu cá nhân. |
| **71 – 85** | **Phù hợp** | Đáp ứng tốt tỷ lệ dinh dưỡng bữa ăn chuẩn; calo và macros nằm trong vùng kiểm soát tốt. |
| **86 – 100** | **Rất phù hợp** | Món ăn lý tưởng, cân bằng năng lượng và dưỡng chất hoàn hảo với mục tiêu của người dùng. |

> **Quy tắc phân định:** Điểm số tương thích do thuật toán số học xác định của hệ thống tính toán dựa trên độ lệch định lượng. AI chỉ tiếp nhận kết quả để viết lời giải thích và khuyến nghị ẩm thực, không tự suy đoán điểm số.

---

# CHƯƠNG 8 — YÊU CẦU TRÍ TUỆ NHÂN TẠO (AI REQUIREMENTS)

| Mã AI | Tác vụ AI | Mục tiêu và Phạm vi ứng dụng cụ thể |
| :---: | :--- | :--- |
| **AI-01** | Recipe extraction fallback | Bóc tách công thức khi website không có Schema.org; lọc bỏ quảng cáo và trả về JSON chuẩn. |
| **AI-02** | Ingredient extraction | Phân rã chuỗi tự do thành các trường rời rạc: Số lượng, Đơn vị, Tên thực phẩm, Ghi chú. |
| **AI-03** | Ingredient normalization | Loại bỏ từ ngữ tiếp thị, chuẩn hóa danh pháp thực phẩm và quy đổi đơn vị đo lường sang gram/ml. |
| **AI-04** | Personalized explanation | Dựa trên điểm số xác định và mục tiêu người dùng, sinh đoạn văn giải thích lý do phù hợp/chưa. |
| **AI-05** | Personalized recommendation | Chỉ ra nguyên liệu gây mất cân đối; gợi ý thay thế nguyên liệu lành mạnh hơn hoặc giảm gia vị. |

> **Ràng buộc bất biến:** AI KHÔNG tự quyết định hay suy đoán các giá trị Calories, Protein, Carbs và Fat. Các giá trị này bắt buộc phải lấy từ cơ sở dữ liệu dinh dưỡng tiêu chuẩn thông qua các phép tính số học xác định.

---

# CHƯƠNG 9 — YÊU CẦU DỮ LIỆU & MA TRẬN LUÂN CHUYỂN

| Nhóm dữ liệu | Nguồn cung cấp | Mục đích sử dụng | Đầu ra đại diện |
| :--- | :--- | :--- | :--- |
| **User Data** | Macros Calculator | Định danh và xác định thể trạng sinh học | Hồ sơ thể chất cá nhân |
| **Nutrition Target** | Macros Calculator | Cung cấp chuẩn tham chiếu để đối soát | Ngân sách Calo & Macro ngày |
| **Recipe Data** | Website (DOM/AI) | Thu thập cấu trúc nguyên liệu món ăn | Đối tượng công thức chuẩn |
| **Nutrition Data** | Nutrition Provider | Cung cấp chỉ số dinh dưỡng khách quan | Bảng tra cứu Calo/Macro thành phần |
| **Analysis Data** | Hệ thống xác định + AI | Cung cấp báo cáo toàn diện cho người dùng | Báo cáo dinh dưỡng & Khuyến nghị |

---

# CHƯƠNG 10 — YÊU CẦU PHI CHỨC NĂNG (NON-FUNCTIONAL REQUIREMENTS)

| Mã NFR | Tiêu chuẩn chất lượng | Chỉ số cam kết cụ thể |
| :---: | :--- | :--- |
| **NFR-01** | Hiệu năng (Performance) | Trích xuất DOM $\le 1.5$s; Toàn bộ chu trình phân tích $\le 5.0$s trong điều kiện mạng bình thường. |
| **NFR-02** | Bảo mật (Security) | Giao thức truyền dữ liệu mã hóa HTTPS/TLS 1.3; Khóa API và Token được bảo vệ an toàn. |
| **NFR-03** | Riêng tư dữ liệu (Privacy) | Chỉ đọc dữ liệu tại tab mà người dùng chủ động yêu cầu phân tích; không theo dõi tab khác. |
| **NFR-04** | Khả năng tương thích | Tương thích hoàn toàn với trình duyệt Chromium (Chrome, Edge, Brave) từ bản 110 trở lên. |
| **NFR-05** | Độ tin cậy & Sẵn sàng | Thời gian khả dụng Uptime $\ge 99.0\%$; Độ chính xác toán học dinh dưỡng đạt $100\%$. |
| **NFR-06** | Khả năng mở rộng | Kiến trúc máy chủ Stateless, hỗ trợ mở rộng ngang; Cơ chế Cache giảm thiểu gọi API ngoài. |
| **NFR-07** | Khả năng sử dụng | Giao diện tiếng Việt trực quan, phản hồi sau 1-2 click; Thiết kế màu sắc tương phản rõ ràng. |
| **NFR-08** | Khả năng bảo trì | Kiến trúc mô-đun tách biệt (Content Script, Service Worker, UI); Dễ hoán đổi mô hình LLM. |
| **NFR-09** | Khả năng phục hồi khi lỗi | Khi AI Service lỗi/hết quota, hệ thống vẫn hiển thị đầy đủ bảng calo và điểm số xác định. |
| **NFR-10** | Khả năng kiểm thử | Mọi hàm tính toán số học đạt độ bao phủ kiểm thử (Unit Test Coverage) $\ge 90\%$. |

---

# CHƯƠNG 11 — ĐẶC TẢ CA SỬ DỤNG (USE CASES)

- **UC-01: Đăng nhập** — *Actor: Người dùng*  
  - Luồng chính: Mở tiện ích -> Nhập tài khoản/mật khẩu -> Xác thực qua API -> Lưu Token và chuyển màn hình chính. (Luồng phụ: Tự đồng bộ nếu đã đăng nhập trên web).
- **UC-02: Xem hồ sơ dinh dưỡng** — *Actor: Người dùng*  
  - Luồng chính: Vào tab Hồ sơ -> Gọi API Macros Calculator -> Hiển thị BMR/TDEE và mục tiêu Calo/Macros.
- **UC-03: Phân tích công thức** — *Actor: Người dùng, Extension*  
  - Luồng chính: Mở trang công thức -> Bấm 'Phân tích' -> Quét DOM -> Chuẩn hóa nguyên liệu -> Tra cứu dinh dưỡng -> Trả kết quả. (Luồng phụ: Kích hoạt AI Fallback nếu thiếu Schema).
- **UC-04: Xem nutrition** — *Actor: Người dùng*  
  - Luồng chính: Xem thẻ tổng quan Calo, Protein, Carbs, Fat của 1 khẩu phần -> Xem biểu đồ phân bổ -> Xem bảng từng nguyên liệu.
- **UC-05: Xem mức độ phù hợp** — *Actor: Người dùng*  
  - Luồng chính: Hệ thống đối chiếu dinh dưỡng với chỉ tiêu -> Tính điểm (0-100) -> Hiển thị huy hiệu điểm số & % đóng góp trong ngày.
- **UC-06: Nhận AI recommendation** — *Actor: Người dùng, AI Service*  
  - Luồng chính: Gửi ngữ cảnh sang AI Service -> AI tạo lời giải thích và gợi ý gia giảm nguyên liệu -> Hiển thị trên UI.
- **UC-07: Lưu recipe** — *Actor: Người dùng*  
  - Luồng chính: Nhấn 'Lưu món ăn' -> Đóng gói dữ liệu -> Lưu vào database cá nhân -> Nút chuyển sang 'Đã lưu'.
- **UC-08: Xem lịch sử** — *Actor: Người dùng*  
  - Luồng chính: Mở tab Lịch sử -> Hiển thị danh sách sắp xếp theo ngày -> Chọn một món để xem lại toàn bộ báo cáo.
- **UC-09: Export dữ liệu** — *Actor: Người dùng*  
  - Luồng chính: Bấm 'Xuất dữ liệu' -> Chọn JSON hoặc CSV -> Hệ thống tạo file chuẩn UTF-8 -> Trình duyệt tải về máy.

---

# CHƯƠNG 12 — ĐẶC TẢ DỮ LIỆU VÀO / RA (INPUT / OUTPUT)

### 12.1. Input từ Website & Macros Calculator
```json
// [INPUT 1: Website Recipe DOM]
{
  "source_url": "https://recipes.org/grilled-chicken",
  "page_title": "Ức gà nướng thảo mộc mềm mọng",
  "raw_servings": "4 servings",
  "raw_ingredients": ["500g ức gà phi lê", "2 muỗng canh dầu ô liu", "1 thìa cà phê bột tỏi"]
}

// [INPUT 2: User Profile từ Macros Calculator]
{
  "user_profile": {"user_id": "usr_982", "fitness_goal": "fat_loss"},
  "daily_target": {"target_calories": 2100, "target_protein_g": 160, "target_carbs_g": 210, "target_fat_g": 58}
}
```

### 12.2. Output tổng hợp của hệ thống
```json
{
  "recipe_summary": {
    "recipe_name": "Ức gà nướng thảo mộc mềm mọng",
    "servings": 4,
    "per_serving": {"calories": 215, "protein_g": 28.5, "carbs_g": 0.8, "fat_g": 7.2}
  },
  "personal_evaluation": {
    "daily_percentage": {"calorie": 10.2, "protein": 17.8, "carbs": 0.4, "fat": 12.4},
    "compatibility_score": 88,
    "compatibility_level": "Rất phù hợp"
  },
  "ai_insights": {
    "explanation": "Món ăn giàu protein nạc và kiểm soát chất béo tốt, rất lý tưởng cho mục tiêu giảm mỡ của bạn.",
    "recommendations": [
      "Kết hợp thêm 150g khoai lang luộc cùng rau xanh để bổ sung tinh bột tốt và chất xơ cho bữa chính.",
      "Có thể giảm bớt 1 muỗng dầu ô liu và dùng bình xịt nếu muốn tiết kiệm calo chất béo sâu hơn."
    ]
  }
}
```

---

# CHƯƠNG 13 — KIẾN TRÚC KHÁI NIỆM HỆ THỐNG

Hệ thống được thiết kế theo mô hình kiến trúc phân tầng chuẩn doanh nghiệp (*Enterprise Layered Architecture*), phân định ranh giới trách nhiệm rõ ràng giữa lớp giao diện trình duyệt, lớp ứng dụng điều phối, dịch vụ AI / API mở rộng và nền tảng dữ liệu cốt lõi Macros Calculator:

```
┌─────────────────────────────────────┐
│        PRESENTATION LAYER           │
│                                     │
│       Chrome Browser Extension      │
│  - Recipe detection                 │
│  - Nutrition panel                  │
│  - User interaction                 │
└──────────────────┬──────────────────┘
                   │
                   ▼
┌─────────────────────────────────────┐
│          APPLICATION LAYER          │
│                                     │
│   Recipe Analysis                   │
│   Nutrition Analysis                │
│   Personal Compatibility            │
│   Export                            │
└─────────────┬──────────────┬────────┘
              │              │
              ▼              ▼
┌───────────────────┐   ┌──────────────────┐
│    AI SERVICE     │   │  NUTRITION API   │
│                   │   │                  │
│ Ingredient        │   │ Food data        │
│ extraction        │   │ Calories         │
│ Normalization     │   │ Protein          │
│ Recommendation    │   │ Carbs/Fat        │
└───────────────────┘   └────────┬─────────┘
                                 │
                                 ▼
                        ┌──────────────────┐
                        │ MACROS CALCULATOR│
                        │                  │
                        │ User Profile     │
                        │ Goals            │
                        │ Macro Targets    │
                        │ Meal data        │
                        └──────────────────┘
```

### 13.1. Phân định vai trò & trách nhiệm các phân tầng

| Tầng kiến trúc (Layer) | Thành phần (Component) | Trách nhiệm cốt lõi (Key Responsibilities) |
| :--- | :--- | :--- |
| **Presentation Layer** | Chrome Browser Extension | • **Recipe detection:** Quét DOM/Schema.org phát hiện công thức nấu ăn.<br>• **Nutrition panel:** Hiển thị bảng dinh dưỡng, % ngân sách và điểm số phù hợp.<br>• **User interaction:** Tương tác người dùng (điều chỉnh khẩu phần, xem gợi ý AI, lưu/xuất). |
| **Application Layer** | Backend Orchestrator | • **Recipe Analysis:** Điều phối luồng xử lý và tiền xử lý công thức.<br>• **Nutrition Analysis:** Tính toán số học xác định 100% Calo/Macros theo khẩu phần.<br>• **Personal Compatibility:** Đối soát hồ sơ người dùng & chấm điểm phù hợp (0-100).<br>• **Export:** Xuất báo cáo dinh dưỡng (JSON/CSV) và đồng bộ nhật ký bữa ăn. |
| **AI Service** | LLM Reasoning Engine | • **Ingredient extraction:** Bóc tách thực thể nguyên liệu phi cấu trúc (AI fallback).<br>• **Normalization:** Chuẩn hóa tên thực phẩm về danh mục chuẩn, quy đổi đơn vị sang hệ mét.<br>• **Recommendation:** Diễn giải ý nghĩa dinh dưỡng và sinh đề xuất thay thế nguyên liệu. |
| **Nutrition API** | Food Data Provider | • **Food data:** Tra cứu cơ sở dữ liệu thực phẩm tiêu chuẩn (USDA FoodData Central).<br>• **Calories, Protein, Carbs, Fat:** Cung cấp định lượng vi chất & đa lượng chuẩn trên 100g. |
| **Macros Calculator** | Open-Source Core Platform | • **User Profile:** Quản lý hồ sơ cá nhân (tuổi, giới tính, chiều cao, cân nặng, tỷ lệ mỡ).<br>• **Goals:** Thiết lập mục tiêu thể chất (tăng cơ, giảm mỡ, giữ cân).<br>• **Macro Targets:** Tính toán BMR/TDEE và tỷ lệ macros theo công thức khoa học.<br>• **Meal data:** Lưu trữ lịch sử dinh dưỡng và nhật ký bữa ăn hàng ngày. |

### 13.2. Luồng dữ liệu và tương tác liên tầng (5 bước)
1. **Bước 1 (Đồng bộ Profile & Goals):** Extension / Backend đọc User Profile, mục tiêu calo và tỷ lệ phân bổ macros từ Macros Calculator Platform.
2. **Bước 2 (Trích xuất & Chuẩn hóa):** Presentation Layer quét DOM trang web để bóc tách Recipe. Dữ liệu thô chuyển về Application Layer; nếu bài viết phi cấu trúc, AI Service sẽ trích xuất (*Ingredient extraction*) và chuẩn hóa (*Normalization*).
3. **Bước 3 (Định lượng dinh dưỡng):** Application Layer tra cứu Nutrition API để lấy định lượng chuẩn trên 100g, sau đó tính toán số học xác định 100% tổng Calo/Protein/Carbs/Fat theo khẩu phần (*Nutrition Analysis*).
4. **Bước 4 (Đánh giá tương thích & AI):** Application Layer đối chiếu với mục tiêu cá nhân để chấm điểm (0-100) qua Personal Compatibility, đồng thời AI Service sinh phân tích ngữ nghĩa và gợi ý tối ưu món ăn (*Recommendation*).
5. **Bước 5 (Trình diễn & Ghi nhận Meal Log):** Kết quả phân tích trực quan được trả về hiển thị trên Nutrition panel của Extension; người dùng có thể Export báo cáo hoặc đồng bộ trực tiếp vào Meal data của Macros Calculator.

---

### KẾT LUẬN & NGHIỆM THU
Bản Đặc tả Yêu cầu Hệ thống Rút gọn (*Executive Edition*) này cô đọng toàn bộ 13 chương trọng tâm, phân định rõ ràng giữa logic số học xác định và trí tuệ nhân tạo, thiết lập bản tham chiếu kỹ thuật chuẩn mực phục vụ bảo vệ và nghiệm thu đề tài.
