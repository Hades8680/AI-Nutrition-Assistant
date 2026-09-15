# ĐẶC TẢ YÊU CẦU HỆ THỐNG
## SOFTWARE REQUIREMENTS SPECIFICATION (SRS)

**Tên đề tài:** Tích hợp AI vào tiện ích trình duyệt để phân tích dinh dưỡng và đánh giá mức độ phù hợp của công thức món ăn đối với từng người dùng  
**Tên tiếng Anh:** AI Personalized Nutrition & Recipe Assistant  
**Phiên bản tài liệu:** 1.0  
**Trạng thái:** Hoàn thành đặc tả yêu cầu  

---

## MỤC LỤC
1. [Chương 1 — Giới thiệu](#chương-1--giới-thiệu)
2. [Chương 2 — Mô tả bài toán](#chương-2--mô-tả-bài-toán)
3. [Chương 3 — Phạm vi đề tài](#chương-3--phạm-vi-đề-tài)
4. [Chương 4 — Các tác nhân của hệ thống](#chương-4--các-tác-nhân-của-hệ-thống)
5. [Chương 5 — Mô tả quy trình nghiệp vụ](#chương-5--mô-tả-quy-trình-nghiệp-vụ)
6. [Chương 6 — Yêu cầu chức năng (Functional Requirements)](#chương-6--yêu-cầu-chức-năng-functional-requirements)
7. [Chương 7 — Chi tiết cá nhân hóa (Personalization)](#chương-7--chi-tiết-cá-nhân-hóa-personalization)
8. [Chương 8 — Yêu cầu trí tuệ nhân tạo (AI Requirements)](#chương-8--yêu-cầu-trí-tuệ-nhân-tạo-ai-requirements)
9. [Chương 9 — Yêu cầu dữ liệu](#chương-9--yêu-cầu-dữ-liệu)
10. [Chương 10 — Yêu cầu phi chức năng (Non-Functional Requirements)](#chương-10--yêu-cầu-phi-chức-năng-non-functional-requirements)
11. [Chương 11 — Ca sử dụng (Use Cases)](#chương-11--ca-sử-dụng-use-cases)
12. [Chương 12 — Đặc tả dữ liệu vào / ra (Input / Output)](#chương-12--đặc-tả-dữ-liệu-vào--ra-input--output)
13. [Chương 13 — Kiến trúc khái niệm](#chương-13--kiến-trúc-khái-niệm)

---

# CHƯƠNG 1 — GIỚI THIỆU

### 1.1. Tên đề tài
- **Tiếng Việt:** Tích hợp AI vào tiện ích trình duyệt để phân tích dinh dưỡng và đánh giá mức độ phù hợp của công thức món ăn đối với từng người dùng.
- **Tiếng Anh:** AI Personalized Nutrition & Recipe Assistant.

### 1.2. Bối cảnh
Trong thời đại số hóa, nhu cầu quản lý sức khỏe, chế độ ăn uống khoa học và kiểm soát dinh dưỡng cá nhân ngày càng gia tăng. Người dùng thường xuyên tìm kiếm các công thức nấu ăn trên Internet thông qua các trang blog ẩm thực, website dạy nấu ăn và mạng xã hội. 

Tuy nhiên, hầu hết các nền tảng công thức hiện nay chỉ tập trung vào hương vị và cách chế biến mà thiếu thông tin định lượng dinh dưỡng chính xác. Ngay cả khi có sẵn bảng thành phần, các chỉ số dinh dưỡng thường mang tính chất chung cho một khẩu phần quy chuẩn, hoàn toàn tách rời khỏi đặc điểm sinh học (chiều cao, cân nặng, độ tuổi, giới tính) và mục tiêu thể chất (giảm mỡ, tăng cơ, duy trì cân nặng) của từng cá nhân.

Đề tài được xây dựng dựa trên việc kết hợp nền tảng tính toán dinh dưỡng mã nguồn mở (*Macros Calculator*) với công nghệ tiện ích mở rộng trình duyệt (Browser Extension) và trí tuệ nhân tạo (AI) nhằm tạo ra trợ lý dinh dưỡng tự động hóa ngay trong quá trình lướt web.

### 1.3. Lý do thực hiện
- **Sự gián đoạn trải nghiệm người dùng:** Hiện tại, nếu muốn biết một món ăn trên mạng có phù hợp với chế độ ăn kiêng hay không, người dùng phải sao chép từng nguyên liệu, chuyển qua ứng dụng tra cứu calo, nhập trọng lượng ước tính rồi tự so sánh với chỉ số TDEE/Macro cá nhân. Quy trình này tốn nhiều thời gian và gây nản lòng.
- **Tính phi cấu trúc của dữ liệu công thức:** Mỗi trang web hiển thị công thức theo một cấu trúc HTML khác nhau, sử dụng nhiều đơn vị đo lường địa phương (muỗng canh, chén, quả, lát, gram, ounce) và cách diễn đạt phi quy chuẩn. Trí tuệ nhân tạo là công cụ phù hợp để trích xuất và chuẩn hóa dạng dữ liệu này.
- **Khoảng cách giữa thông tin dinh dưỡng tổng quát và nhu cầu cá nhân:** Một món ăn chứa 600 kcal và 50g Carbs có thể rất tốt cho người đang trong giai đoạn tăng cân tập luyện, nhưng lại hoàn toàn không phù hợp với người đang ăn kiêng Low-Carb để giảm cân. Việc cá nhân hóa đánh giá dinh dưỡng theo ngữ cảnh thời gian thực là yêu cầu cấp thiết.

### 1.4. Vấn đề cần giải quyết
Hệ thống giải quyết câu hỏi trung tâm:  
*“Làm thế nào để tự động trích xuất, phân tích và lượng hóa giá trị dinh dưỡng của một công thức món ăn bất kỳ trên trình duyệt web, từ đó đối soát với hồ sơ dinh dưỡng của người dùng cụ thể để đưa ra điểm số tương thích và khuyến nghị điều chỉnh phù hợp?”*

Cụ thể hóa qua 4 vấn đề kỹ thuật và nghiệp vụ:
1. Tự động nhận diện và trích xuất nguyên liệu từ trang web phi cấu trúc.
2. Chuẩn hóa tên thực phẩm và định lượng về đơn vị cơ sở để tra cứu cơ sở dữ liệu dinh dưỡng chính thống.
3. Tính toán chính xác các giá trị năng lượng (Calories) và dưỡng chất đa lượng (Protein, Carbohydrates, Fat).
4. Xây dựng thuật toán so sánh khách quan và ứng dụng AI để sinh lời giải thích, gợi ý thay thế nguyên liệu theo phong cách cá nhân hóa.

### 1.5. Mục tiêu hệ thống
- Xây dựng một tiện ích trình duyệt (Chromium-based Extension) có khả năng kích hoạt tức thời tại trang web công thức.
- Tự động hóa quy trình phân tích dinh dưỡng món ăn mà không đòi hỏi người dùng phải nhập liệu thủ công phức tạp.
- Kết nối thông suốt với nền tảng hồ sơ người dùng (*Macros Calculator*) để lấy mục tiêu Macro/Calorie hàng ngày.
- Đưa ra thang điểm tương thích (Personal Compatibility Score) minh bạch, dựa trên thuật toán xác định.
- Cung cấp khuyến nghị và giải thích thông minh từ AI giúp người dùng đưa ra quyết định ăn uống lành mạnh.

### 1.6. Đối tượng sử dụng
- **Người thực hiện chế độ ăn kiểm soát cân nặng:** Những cá nhân đang trong quá trình giảm mỡ (cut), tăng cơ (bulk) hoặc duy trì trọng lượng (maintain).
- **Người tập luyện thể thao, gym/fitness:** Cần theo dõi tỷ lệ phân bổ dưỡng chất đa lượng (Macro ratio), đặc biệt là hàm lượng Protein.
- **Người có thói quen tự nấu ăn tại nhà:** Thường xuyên tham khảo công thức trên Internet nhưng quan tâm đến yếu tố lành mạnh của món ăn.
- **Người dùng phổ thông:** Muốn hình thành thói quen nhận biết giá trị năng lượng của các món ăn hàng ngày một cách trực quan, tiện lợi.

### 1.7. Phạm vi hệ thống
Hệ thống tập trung vào các chức năng cốt lõi:
- Tiện ích mở rộng tương thích với trình duyệt chuẩn Chromium (Google Chrome, Microsoft Edge, Brave,...).
- Đồng bộ hồ sơ dinh dưỡng người dùng từ hệ thống quản lý hồ sơ Macros Calculator.
- Nhận diện, bóc tách và chuẩn hóa nguyên liệu từ các website công thức bằng cả phương pháp cấu trúc (DOM/Schema.org) và AI fallback.
- Tính toán năng lượng và chất dinh dưỡng đa lượng dựa trên cơ sở dữ liệu thành phần thực phẩm tiêu chuẩn.
- Đánh giá mức độ phù hợp và tạo đề xuất thích ứng cho công thức món ăn.
- Lưu trữ lịch sử và cho phép trích xuất kết quả dưới dạng dữ liệu tiêu chuẩn (JSON, CSV).

### 1.8. Giới hạn hệ thống
- Hệ thống chỉ đóng vai trò **trợ lý thông tin và gợi ý dinh dưỡng tổng quát**, không phục vụ mục đích y tế.
- Khả năng nhận diện nguyên liệu phụ thuộc vào ngôn ngữ văn bản được hỗ trợ của mô hình ngôn ngữ và định dạng công thức trên website.
- Không nhận dạng món ăn qua hình ảnh camera thời gian thực hay văn bản menu chụp từ bên ngoài trong phạm vi phiên bản này.

---

# CHƯƠNG 2 — MÔ TẢ BÀI TOÁN

### 2.1. Quy trình tiếp cận thực tế của người dùng
Thông thường, hành trình tiếp cận một công thức nấu ăn trực tuyến diễn ra như sau:
1. Người dùng tìm kiếm hoặc vô tình đọc được một công thức hấp dẫn trên một trang blog hoặc cổng thông tin ẩm thực.
2. Đọc danh sách nguyên liệu và hướng dẫn chế biến.
3. Cân nhắc xem món ăn này có "lành mạnh" không dựa trên cảm tính hoặc kiến thức chủ quan.
4. Bắt đầu nấu hoặc bỏ qua vì không biết chắc liệu món ăn có làm phá vỡ kế hoạch ăn kiêng của bản thân hay không.

### 2.2. Các trở ngại và hạn chế hiện tại
- **Thiếu hụt dữ liệu Calories và Macros:** Hơn 70% các bài viết công thức cá nhân/blog nấu ăn không cung cấp bảng phân tích dinh dưỡng chi tiết.
- **Định dạng phi chuẩn:** Danh sách nguyên liệu thường được viết tự do (ví dụ: *"một nhúm muối"*, *"2 miếng ức gà to"*, *"1 cup dầu oliu"*), gây khó khăn cho việc tra cứu cơ học.
- **Tách rời khỏi mục tiêu cá nhân:** Cho dù một công thức có ghi rõ *"400 Calories/khẩu phần"*, con số này vẫn là vô nghĩa nếu không đặt trong tương quan với hạn mức calo còn lại trong ngày của người dùng.
- **Khó khăn trong việc thay thế nguyên liệu:** Khi một món ăn có lượng chất béo hoặc tinh bột quá cao so với mục tiêu, người dùng không biết phải thay đổi liều lượng hay thay thế nguyên liệu nào để món ăn vừa giữ được phong vị, vừa đáp ứng mục tiêu dinh dưỡng.

### 2.3. Phát biểu bài toán tổng quát
Bài toán đặt ra cho hệ thống là:  
*Xây dựng cơ chế tích hợp mượt mà (seamless integration) trên trình duyệt, có khả năng chuyển hóa một trang văn bản công thức nấu ăn phi cấu trúc thành dữ liệu dinh dưỡng định lượng có cấu trúc, đồng thời ánh xạ dữ liệu đó vào mô hình mục tiêu của người dùng để trả về phân tích cá nhân hóa trong thời gian thực.*

---

# CHƯƠNG 3 — PHẠM VI ĐỀ TÀI

### 3.1. Trong phạm vi (In-Scope - MVP)
Hệ thống hoàn chỉnh phải bao gồm các năng lực sau:
- **Tiện ích mở rộng trình duyệt (Browser Extension):** Xây dựng trên chuẩn Manifest V3 cho trình duyệt Chromium, cung cấp giao diện hiển thị Popup hoặc Side Panel trực tiếp trên tab hiện hành.
- **Xác thực và Hồ sơ người dùng:** Cho phép đăng nhập và đồng bộ các chỉ số sinh học, mục tiêu calo, tỷ lệ Carbs/Protein/Fat từ nền tảng Macros Calculator.
- **Phát hiện và Trích xuất công thức:**
  - Nhận diện vùng nội dung chứa công thức trên trang web.
  - Bóc tách tên món, khẩu phần (servings), danh sách nguyên liệu gồm: tên nguyên liệu, định lượng số học, đơn vị đo.
- **Chuẩn hóa nguyên liệu (Ingredient Normalization):**
  - Chuyển đổi tên gọi thông dụng về danh pháp thực phẩm chuẩn.
  - Chuyển đổi các đơn vị đo thể tích/thông dụng (cup, tbsp, tsp, piece) sang khối lượng chuẩn (gram).
- **Tính toán dinh dưỡng xác định:**
  - Truy vấn cơ sở dữ liệu thực phẩm để lấy chỉ số dinh dưỡng chính quy.
  - Tính tổng năng lượng (Calories) và 3 dưỡng chất đa lượng cốt lõi: Đạm (Protein), Tinh bột (Carbohydrates), Chất béo (Fat).
  - Quy đổi linh hoạt theo số lượng khẩu phần (Serving adjustment).
- **Đánh giá cá nhân hóa (Personalized Evaluation):**
  - Tính tỷ lệ phần trăm đóng góp của món ăn so với tổng chỉ tiêu trong ngày của người dùng.
  - Tính điểm tương thích cá nhân (Compatibility Score) theo thang điểm 100 bằng thuật toán xác định.
- **Tạo khuyến nghị thông minh bằng AI:**
  - Diễn giải lý do món ăn phù hợp hoặc chưa phù hợp với người dùng.
  - Đưa ra lời khuyên thực tế (ví dụ: giảm lượng dầu, thay đường tinh luyện bằng chất tạo ngọt, tăng lượng rau củ).
- **Lưu trữ và Xuất dữ liệu:** Cho phép người dùng lưu lại công thức đã phân tích vào lịch sử và xuất dữ liệu phân tích ra định dạng JSON hoặc CSV.

### 3.2. Ngoài phạm vi (Out-of-Scope - Không thuộc MVP)
Để đảm bảo tính khả thi và an toàn của đề tài, các khía cạnh sau được loại trừ:
- **Không chẩn đoán hay điều trị y khoa:** Hệ thống không đưa ra chẩn đoán, phác đồ điều trị bệnh lý (tiểu đường, suy thận, gout, v.v.) hay kê đơn chế độ ăn bệnh viện.
- **Không cam kết hỗ trợ 100% mọi website trên Internet:** Không hỗ trợ các website chặn truy cập bằng tường lửa phức tạp, website mã hóa nội dung bằng Canvas/Flash hoặc các trang web không có nội dung văn bản.
- **Không nhận diện qua Camera hay Thị giác máy tính thời gian thực:** Không xử lý video trực tiếp từ webcam hoặc ảnh chụp từ điện thoại di động trong phiên bản này.
- **Không OCR ảnh menu phức tạp:** Không bao gồm chức năng quét hóa đơn hay menu nhà hàng dạng ảnh chụp nghiêng, mờ.
- **Không trợ lý giọng nói (Voice Assistant):** Không tích hợp tương tác âm thanh hay xử lý giọng nói.
- **Không huấn luyện lại mô hình ngôn ngữ lớn (LLM) từ đầu:** Hệ thống sử dụng các mô hình nền tảng có sẵn thông qua kỹ thuật Prompt Engineering và Structured Output, không pre-train LLM.

---

# CHƯƠNG 4 — CÁC TÁC NHÂN CỦA HỆ THỐNG

Hệ thống được vận hành và tương tác bởi 5 tác nhân chính:

```
┌────────────────────────────────────────────────────────────────────────┐
│                          HỆ THỐNG TỔNG THỂ                             │
│                                                                        │
│   [Actor 1: Người dùng] ◄──► [Actor 2: Browser Extension]             │
│                                    │           ▲                       │
│                                    ▼           │                       │
│                      [Actor 3: Macros Calculator Platform]             │
│                                    │                                   │
│                                    ▼                                   │
│                      [Actor 4: Nutrition Data Provider]                │
│                                    │                                   │
│                                    ▼                                   │
│                      [Actor 5: AI Service Engine]                      │
└────────────────────────────────────────────────────────────────────────┘
```

### 4.1. Actor 1: Người dùng (User)
- **Vai trò:** Là người thụ hưởng trực tiếp, thực hiện duyệt web tìm công thức món ăn.
- **Hành vi tương tác:**
  - Thực hiện xác thực vào tài khoản hệ thống.
  - Xem thông tin hồ sơ và chỉ tiêu dinh dưỡng cá nhân.
  - Mở trang web chứa công thức và gửi yêu cầu phân tích thông qua giao diện tiện ích.
  - Điều chỉnh số lượng khẩu phần ăn mong muốn.
  - Đọc báo cáo dinh dưỡng, điểm số tương thích và khuyến nghị từ AI.
  - Lưu trữ món ăn yêu thích và trích xuất dữ liệu khi cần.

### 4.2. Actor 2: Browser Extension (Tiện ích mở rộng trình duyệt)
- **Vai trò:** Đóng vai trò cầu nối trung gian, cung cấp giao diện người dùng (UI) tại chỗ và thu thập dữ liệu thô từ trang web hiện hành.
- **Nhiệm vụ:**
  - Lắng nghe sự kiện người dùng và trạng thái nạp trang.
  - Kiểm tra và phát hiện sự hiện diện của công thức trong cấu trúc trang (DOM).
  - Thu thập đoạn văn bản chứa công thức gửi về hệ thống xử lý.
  - Nhận kết quả đã phân tích và hiển thị trực quan lên giao diện Popup hoặc thanh điều khiển bên cạnh (Side Panel).

### 4.3. Actor 3: Open-source Nutrition Platform (Macros Calculator)
- **Vai trò:** Nền tảng quản lý hồ sơ và mục tiêu dinh dưỡng nền tảng mở.
- **Nhiệm vụ:**
  - Cung cấp dịch vụ xác thực tài khoản.
  - Lưu trữ và cung cấp hồ sơ thể chất người dùng: Tuổi, giới tính, chiều cao, cân nặng, cường độ vận động.
  - Tính toán và cung cấp chỉ tiêu dinh dưỡng hàng ngày (Target Calories, Target Protein, Target Carbs, Target Fat) đã được thiết lập theo các công thức khoa học (Mifflin-St Jeor / Harris-Benedict).

### 4.4. Actor 4: Nutrition Data Provider (Nhà cung cấp dữ liệu dinh dưỡng)
- **Vai trò:** Cơ sở dữ liệu hoặc API chuyên trách cung cấp dữ liệu dinh dưỡng tiêu chuẩn của thực phẩm.
- **Nhiệm vụ:**
  - Tiếp nhận truy vấn tên nguyên liệu đã được chuẩn hóa.
  - Trả về thông số dinh dưỡng định lượng trên một đơn vị khối lượng chuẩn (thường là trên 100g): Calories, Protein, Carbohydrates, Total Fat.

### 4.5. Actor 5: AI Service (Dịch vụ trí tuệ nhân tạo)
- **Vai trò:** Động cơ ngôn ngữ hỗ trợ xử lý ngôn ngữ tự nhiên và tổng hợp tri thức dinh dưỡng cá nhân hóa.
- **Nhiệm vụ:**
  - Trích xuất thông tin công thức từ văn bản thô khi cấu trúc web không có dữ liệu có cấu trúc (Fallback Extraction).
  - Chuẩn hóa tên nguyên liệu không phổ biến hoặc pha tạp về danh pháp thực phẩm cơ sở.
  - Chuyển hóa các đơn vị đo ước lượng mờ thành định lượng khối lượng hợp lý.
  - Tiếp nhận kết quả so sánh dinh dưỡng để sinh lời giải thích (Explanation) và khuyến nghị (Recommendation) mang tính xây dựng cho người dùng.
- **Ràng buộc:** AI tuyệt đối không tự tính toán hay "sáng tác" ra các số liệu dinh dưỡng cốt lõi (Calories/Macros).

---

# CHƯƠNG 5 — MÔ TẢ QUY TRÌNH NGHIỆP VỤ

Quy trình hoạt động tuần tự từ lúc người dùng bắt đầu duyệt web cho đến khi nhận được kết quả cá nhân hóa diễn ra theo các bước sau:

```
[Bước 1] Người dùng đăng nhập qua Browser Extension
   │
[Bước 2] Tiện ích đồng bộ hồ sơ dinh dưỡng từ Macros Calculator
   │
[Bước 3] Người dùng duyệt và mở một trang web chứa công thức nấu ăn
   │
[Bước 4] Extension nhận diện sự hiện diện của công thức trên trang
   │
[Bước 5] Trích xuất dữ liệu công thức (Tên món, khẩu phần, danh sách nguyên liệu)
   │
[Bước 6] AI Service hỗ trợ chuẩn hóa nguyên liệu và quy đổi đơn vị đo lường
   │
[Bước 7] Truy vấn Nutrition Data Provider để lấy thông số dinh dưỡng thành phần
   │
[Bước 8] Hệ thống tính toán tổng năng lượng và Macros của toàn bộ công thức
   │
[Bước 9] Quy đổi giá trị dinh dưỡng theo 1 khẩu phần (hoặc số khẩu phần tùy chọn)
   │
[Bước 10] Thuật toán đối soát dữ liệu món ăn với Hồ sơ dinh dưỡng người dùng
   │
[Bước 11] Tính điểm mức độ tương thích cá nhân (Compatibility Score: 0 - 100)
   │
[Bước 12] AI Service tiếp nhận ngữ cảnh để sinh giải thích và khuyến nghị cá nhân hóa
   │
[Bước 13] Hiển thị báo cáo kết quả tổng hợp lên giao diện Browser Extension
   │
[Bước 14] Người dùng xem xét, có thể thay đổi serving, lưu trữ hoặc xuất dữ liệu
```

### Chi tiết các bước nghiệp vụ:
1. **Xác thực tài khoản:** Người dùng mở Extension, tiến hành xác thực tài khoản thông qua nền tảng Macros Calculator. Phiên làm việc được thiết lập an toàn.
2. **Đồng bộ hồ sơ dinh dưỡng:** Hệ thống tải về các mục tiêu dinh dưỡng hiện hành của người dùng gồm: Calorie Target, Protein Target, Carb Target, Fat Target và mục tiêu thể chất tổng thể.
3. **Phát hiện nội dung công thức:** Khi người dùng truy cập một trang web ẩm thực, Extension quét trang để tìm kiếm dấu hiệu của một công thức nấu ăn (nhận diện qua Schema.org/Recipe hoặc phân tích khối văn bản chứa từ khóa nguyên liệu).
4. **Trích xuất thông tin:** Hệ thống thu thập tên công thức, số lượng khẩu phần mặc định và danh sách các chuỗi nguyên liệu thô. Nếu trang web dùng cấu trúc tự do, AI sẽ trích xuất danh sách nguyên liệu có cấu trúc.
5. **Chuẩn hóa nguyên liệu và đơn vị:** Mỗi dòng nguyên liệu được phân rã thành: Tên thực phẩm, Số lượng (Quantity), Đơn vị tính (Unit). Tên thực phẩm được quy về danh từ chuẩn; đơn vị đo lường được quy về hệ mét (gram/ml).
6. **Tra cứu chỉ số dinh dưỡng:** Hệ thống gửi danh sách nguyên liệu đã chuẩn hóa tới Nutrition Data Provider để lấy thông tin năng lượng và dưỡng chất chi tiết trên 100g của từng loại.
7. **Tính toán dinh dưỡng tổng và theo khẩu phần:** Bằng phép tính nhân chia xác định, hệ thống tổng hợp toàn bộ Calo, Protein, Carbs, Fat của công thức; sau đó chia cho số lượng khẩu phần ăn để có giá trị của 1 suất ăn.
8. **Đánh giá mức độ phù hợp (Compatibility Assessment):** Hệ thống so sánh giá trị một khẩu phần với định mức một bữa ăn chuẩn hoặc tổng chỉ tiêu ngày của người dùng. Thuật toán xác định tính toán ra điểm số từ 0 đến 100.
9. **Sinh giải thích và khuyến nghị bằng AI:** Đưa dữ liệu định lượng đã tính toán cùng mục tiêu của người dùng vào AI Service để tạo ra đoạn nhận xét tự nhiên, chỉ rõ ưu/nhược điểm của món ăn đối với người dùng đó và gợi ý cách tinh chỉnh.
10. **Trình bày và tương tác:** Kết quả được hiển thị trực tiếp trên giao diện Extension. Người dùng có thể trượt thanh điều chỉnh số khẩu phần, chọn lưu vào thư viện yêu thích hoặc xuất báo cáo.

---

# CHƯƠNG 6 — YÊU CẦU CHỨC NĂNG (FUNCTIONAL REQUIREMENTS)

| Mã YC | Tên yêu cầu chức năng |
| :--- | :--- |
| **FR-01** | Đăng nhập và xác thực người dùng |
| **FR-02** | Xem và đồng bộ hồ sơ dinh dưỡng |
| **FR-03** | Tự động phát hiện công thức món ăn trên trang web |
| **FR-04** | Trích xuất thông tin công thức món ăn |
| **FR-05** | Chuẩn hóa danh mục nguyên liệu và đơn vị đo |
| **FR-06** | Tra cứu dữ liệu dinh dưỡng từ nguồn chuẩn |
| **FR-07** | Tính toán tổng giá trị dinh dưỡng của công thức |
| **FR-08** | Tính toán giá trị dinh dưỡng theo từng khẩu phần |
| **FR-09** | Truy xuất chỉ tiêu dinh dưỡng cá nhân |
| **FR-10** | Đối chiếu giá trị công thức với chỉ tiêu cá nhân |
| **FR-11** | Tính toán điểm số tương thích cá nhân (Personal Compatibility) |
| **FR-12** | Sinh lời giải thích kết quả dinh dưỡng bằng AI |
| **FR-13** | Sinh khuyến nghị điều chỉnh nguyên liệu bằng AI |
| **FR-14** | Hiển thị kết quả trực quan trên giao diện tiện ích |
| **FR-15** | Lưu trữ công thức đã phân tích vào danh sách cá nhân |
| **FR-16** | Xem lại lịch sử các công thức đã phân tích |
| **FR-17** | Xuất dữ liệu phân tích ra định dạng JSON |
| **FR-18** | Xuất dữ liệu phân tích ra định dạng CSV |
| **FR-19** | Cập nhật động phân tích khi thay đổi số lượng khẩu phần |
| **FR-20** | Quản lý và xử lý thông báo lỗi hệ thống |

---

### Chi tiết từng yêu cầu chức năng:

#### FR-01 — Đăng nhập và xác thực người dùng
- **Mục đích:** Đảm bảo hệ thống nhận dạng đúng người dùng để gắn kết với hồ sơ dinh dưỡng tương ứng.
- **Mô tả:** Cung cấp cơ chế cho phép người dùng nhập thông tin xác thực hoặc sử dụng token liên kết với nền tảng Macros Calculator.
- **Đầu vào (Input):** Tên đăng nhập/Email và Mật khẩu (hoặc Auth Token).
- **Xử lý nghiệp vụ:** Kiểm tra tính hợp lệ của thông tin xác thực qua API của nền tảng quản lý hồ sơ; lưu phiên làm việc (Session/Token) an toàn trên bộ lưu trữ của Extension.
- **Đầu ra (Output):** Trạng thái đăng nhập thành công kèm định danh người dùng (User ID), hoặc thông báo lỗi nếu thất bại.
- **Điều kiện ngoại lệ:** Sai mật khẩu, tài khoản không tồn tại, mất kết nối mạng.

#### FR-02 — Xem và đồng bộ hồ sơ dinh dưỡng
- **Mục đích:** Cho phép người dùng theo dõi các thông số thể chất và mục tiêu đang áp dụng cho việc đánh giá.
- **Mô tả:** Lấy dữ liệu hồ sơ từ Macros Calculator và hiển thị trên màn hình cấu hình của Extension.
- **Đầu vào:** Phiên đăng nhập hợp lệ.
- **Xử lý nghiệp vụ:** Gửi yêu cầu truy xuất dữ liệu hồ sơ; phân tích dữ liệu trả về gồm: Chiều cao, cân nặng, độ tuổi, giới tính, hệ số vận động, mục tiêu thể chất.
- **Đầu ra:** Bảng tóm tắt hồ sơ hiển thị đầy đủ các chỉ số của người dùng.
- **Điều kiện ngoại lệ:** Dữ liệu hồ sơ chưa được thiết lập trên nền tảng gốc; yêu cầu người dùng hoàn thiện hồ sơ.

#### FR-03 — Tự động phát hiện công thức món ăn trên trang web
- **Mục đích:** Nhận biết người dùng có đang truy cập một trang chứa công thức nấu ăn hay không để kích hoạt tiện ích.
- **Mô tả:** Extension quét cấu trúc trang web hiện tại để phát hiện các thẻ siêu dữ liệu hoặc các khối văn bản mang đặc trưng công thức.
- **Đầu vào:** Mã nguồn DOM và thẻ siêu dữ liệu của tab trình duyệt đang hoạt động.
- **Xử lý nghiệp vụ:** 
  1. Kiểm tra cấu trúc Schema.org (`itemtype="http://schema.org/Recipe"` hoặc JSON-LD tương đương).
  2. Nếu không có, quét cây phân cấp DOM tìm các từ khóa nhận diện như "Ingredients", "Nguyên liệu", "Công thức", "Hướng dẫn".
- **Đầu ra:** Cờ đánh dấu trang có công thức (`hasRecipe: true/false`) và phần tử DOM chứa công thức.
- **Điều kiện ngoại lệ:** Trang web dạng bài viết thuần túy không có công thức món ăn; Extension hiển thị trạng thái chờ hoặc cho phép quét thủ công.

#### FR-04 — Trích xuất thông tin công thức món ăn
- **Mục đích:** Thu thập đầy đủ các thành phần dữ liệu của công thức từ trang web.
- **Mô tả:** Bóc tách các trường thông tin cần thiết từ khối nội dung đã phát hiện.
- **Đầu vào:** Cấu trúc DOM hoặc khối văn bản chứa công thức.
- **Xử lý nghiệp vụ:** Trích xuất có cấu trúc: Tên món ăn, số khẩu phần mặc định (servings), danh sách chuỗi mô tả nguyên liệu thô, các bước hướng dẫn nấu (nếu có). Trường hợp cấu trúc web tùy biến phức tạp, gửi văn bản thô tới dịch vụ AI để bóc tách (Fallback).
- **Đầu ra:** Đối tượng dữ liệu công thức thô gồm: Tên món, Servings, Danh sách chuỗi nguyên liệu.
- **Điều kiện ngoại lệ:** Thiếu thông tin số lượng khẩu phần (mặc định gán bằng 1); nguyên liệu bị che bởi quảng cáo hoặc tường bảo vệ.

#### FR-05 — Chuẩn hóa danh mục nguyên liệu và đơn vị đo
- **Mục đích:** Chuyển đổi ngôn ngữ nguyên liệu tự do thành dạng định lượng có thể tra cứu được trong cơ sở dữ liệu dinh dưỡng.
- **Mô tả:** Phân tích từng chuỗi nguyên liệu thô để tách bạch: Tên thực phẩm, Số lượng, Đơn vị đo, đồng thời quy đổi đơn vị về gram/ml.
- **Đầu vào:** Danh sách chuỗi nguyên liệu thô (ví dụ: *"2 muỗng canh dầu ô liu"*, *"300g ức gà không da"*).
- **Xử lý nghiệp vụ:**
  1. Sử dụng biểu thức quy tắc kết hợp AI Service để phân rã số lượng và đơn vị.
  2. Chuẩn hóa tên thực phẩm về danh từ gốc tiếng Anh/Việt tương ứng với từ khóa trong cơ sở dữ liệu thực phẩm.
  3. Áp dụng bảng hệ số chuyển đổi đơn vị đo (tablespoon, teaspoon, cup, ounce -> gram).
- **Đầu ra:** Danh sách các đối tượng nguyên liệu có cấu trúc: `{ food_name, quantity, unit, weight_in_grams }`.
- **Điều kiện ngoại lệ:** Không xác định được số lượng (ví dụ: *"muối tiêu tùy thích"* -> gán định lượng gia vị tối thiểu hoặc bỏ qua khi tính calo chính).

#### FR-06 — Tra cứu dữ liệu dinh dưỡng từ nguồn chuẩn
- **Mục đích:** Lấy thông số dinh dưỡng khách quan cho từng nguyên liệu trong công thức.
- **Mô tả:** Truy vấn các nguyên liệu đã chuẩn hóa vào cơ sở dữ liệu dinh dưỡng đáng tin cậy.
- **Đầu vào:** Danh sách tên thực phẩm chuẩn và khối lượng tính bằng gram.
- **Xử lý nghiệp vụ:** Gửi truy vấn tìm kiếm tới Nutrition Data Provider; nhận về các chỉ số trên 100g gồm: Năng lượng (kcal), Chất đạm (Protein), Tinh bột (Carbohydrates), Chất béo (Fat).
- **Đầu ra:** Dữ liệu dinh dưỡng định lượng cho từng nguyên liệu thành phần tương ứng với khối lượng sử dụng trong món ăn.
- **Điều kiện ngoại lệ:** Không tìm thấy nguyên liệu trong cơ sở dữ liệu -> Sử dụng nguyên liệu tương đương gần nhất hoặc đánh dấu nguyên liệu chưa có dữ liệu và ghi chú rõ ràng.

#### FR-07 — Tính toán tổng giá trị dinh dưỡng của công thức
- **Mục đích:** Xác định tổng lượng năng lượng và dưỡng chất của toàn bộ món ăn được nấu ra.
- **Mô tả:** Cộng dồn các chỉ số dinh dưỡng từ tất cả nguyên liệu thành phần.
- **Đầu vào:** Bảng dữ liệu dinh dưỡng của tất cả nguyên liệu đã được tính theo khối lượng thực tế.
- **Xử lý nghiệp vụ:** Thực hiện phép cộng số học xác định:
  - $\text{Total Calories} = \sum \text{Calories}_i$
  - $\text{Total Protein} = \sum \text{Protein}_i$
  - $\text{Total Carbs} = \sum \text{Carbs}_i$
  - $\text{Total Fat} = \sum \text{Fat}_i$
- **Đầu ra:** Bộ 4 chỉ số tổng quát: `total_calories`, `total_protein`, `total_carbs`, `total_fat`.
- **Điều kiện ngoại lệ:** Một số nguyên liệu thiếu dữ liệu sẽ được hệ thống cảnh báo kèm tỷ lệ phần trăm dữ liệu đã bao quát.

#### FR-08 — Tính toán giá trị dinh dưỡng theo từng khẩu phần
- **Mục đích:** Cung cấp thông tin dinh dưỡng của một phần ăn tiêu chuẩn để người dùng dễ dàng theo dõi.
- **Mô tả:** Chia tổng giá trị dinh dưỡng của món ăn cho tổng số khẩu phần đã định nghĩa.
- **Đầu vào:** Bộ 4 chỉ số tổng (`total_calories`, `total_protein`, `total_carbs`, `total_fat`) và số lượng khẩu phần (`servings`).
- **Xử lý nghiệp vụ:**
  - $\text{Calories per Serving} = \text{Total Calories} / \text{Servings}$
  - $\text{Protein per Serving} = \text{Total Protein} / \text{Servings}$
  - $\text{Carbs per Serving} = \text{Total Carbs} / \text{Servings}$
  - $\text{Fat per Serving} = \text{Total Fat} / \text{Servings}$
- **Đầu ra:** Bộ chỉ số dinh dưỡng cho một khẩu phần ăn duy nhất.
- **Điều kiện ngoại lệ:** Khẩu phần bằng 0 hoặc không hợp lệ -> Mặc định gán khẩu phần bằng 1.

#### FR-09 — Truy xuất chỉ tiêu dinh dưỡng cá nhân
- **Mục đích:** Cung cấp cơ sở đối chuẩn để đánh giá mức độ phù hợp của món ăn.
- **Mô tả:** Lấy thông tin định mức dinh dưỡng mục tiêu của người dùng đang đăng nhập từ hệ thống lưu trữ/Macros Calculator.
- **Đầu vào:** Mã định danh người dùng (User ID).
- **Xử lý nghiệp vụ:** Truy xuất các trường: `target_calories`, `target_protein`, `target_carbs`, `target_fat` (định mức ngày hoặc định mức cho một bữa ăn chính, thông thường bữa chính chiếm khoảng 30% - 35% định mức ngày).
- **Đầu ra:** Đối tượng chỉ tiêu dinh dưỡng mục tiêu của người dùng.
- **Điều kiện ngoại lệ:** Người dùng chưa nhập mục tiêu dinh dưỡng -> Chuyển hướng người dùng cài đặt mục tiêu trên hệ thống.

#### FR-10 — Đối chiếu giá trị công thức với chỉ tiêu cá nhân
- **Mục đích:** Xác định tỷ trọng đóng góp của khẩu phần ăn đối với tổng nhu cầu cả ngày của người dùng.
- **Mô tả:** So sánh các chỉ số dinh dưỡng của 1 khẩu phần với chỉ tiêu ngày của người dùng.
- **Đầu vào:** Dinh dưỡng 1 khẩu phần và Bộ chỉ tiêu cá nhân.
- **Xử lý nghiệp vụ:** Tính tỷ lệ phần trăm đóng góp:
  - $\% \text{Calorie Ratio} = (\text{Serving Calories} / \text{Target Calories}) \times 100\%$
  - $\% \text{Protein Ratio} = (\text{Serving Protein} / \text{Target Protein}) \times 100\%$
  - $\% \text{Carb Ratio} = (\text{Serving Carbs} / \text{Target Carbs}) \times 100\%$
  - $\% \text{Fat Ratio} = (\text{Serving Fat} / \text{Target Fat}) \times 100\%$
- **Đầu ra:** Bảng tỷ lệ phần trăm đóng góp của món ăn đối với ngân sách dinh dưỡng trong ngày.
- **Điều kiện ngoại lệ:** Định mức dinh dưỡng bằng 0; xử lý ngoại lệ chia cho 0 an toàn.

#### FR-11 — Tính toán điểm số tương thích cá nhân (Personal Compatibility)
- **Mục đích:** Cung cấp một con số trực quan duy nhất phản ánh mức độ phù hợp của món ăn với mục tiêu của người dùng.
- **Mô tả:** Sử dụng thuật toán trừ điểm độ lệch xác định để tính điểm tương thích từ 0 đến 100.
- **Đầu vào:** Dinh dưỡng một khẩu phần món ăn và Bộ chỉ tiêu cá nhân của người dùng.
- **Xử lý nghiệp vụ:** 
  - Đánh giá độ lệch giữa tỷ lệ thực tế của món ăn và tỷ lệ mong muốn cho một bữa ăn hợp lý.
  - Phạt điểm đối với năng lượng dư thừa (vượt mức calo cho phép của một bữa).
  - Phạt điểm đối với sự mất cân đối về Macros so với mục tiêu (ví dụ: thiếu protein trong mục tiêu tăng cơ, hoặc thừa carb/fat trong mục tiêu giảm mỡ).
  - Chốt điểm số nằm trong đoạn $[0, 100]$ và xếp loại vào 5 mức định lượng.
- **Đầu ra:** Điểm số tương thích nguyên vẹn (0 - 100) và nhãn mức độ tương thích.
- **Điều kiện ngoại lệ:** Thuật toán tính toán hoàn toàn bằng số học xác định, không phụ thuộc vào kết quả sinh ngẫu nhiên của AI.

#### FR-12 — Sinh lời giải thích kết quả dinh dưỡng bằng AI
- **Mục đích:** Giúp người dùng hiểu rõ tại sao món ăn nhận được điểm số tương thích như vậy bằng ngôn ngữ tự nhiên.
- **Mô tả:** AI Service tiếp nhận các số liệu định lượng đã tính toán và viết đoạn tóm tắt giải thích khách quan.
- **Đầu vào:** Tên món ăn, dinh dưỡng 1 khẩu phần, tỷ lệ phần trăm đóng góp, điểm số tương thích, mục tiêu người dùng.
- **Xử lý nghiệp vụ:** Sinh văn bản phân tích tập trung vào các điểm mạnh (ví dụ: giàu protein, ít chất béo bão hòa) và điểm cần lưu ý (ví dụ: lượng calo chiếm hơn 50% nhu cầu cả ngày).
- **Đầu ra:** Đoạn văn bản tiếng Việt súc tích (khoảng 3 - 5 câu) giải thích cội nguồn điểm số.
- **Điều kiện ngoại lệ:** Mất kết nối tới AI Service -> Hiển thị thông báo giải thích mẫu dựa trên quy tắc logic cố định có sẵn.

#### FR-13 — Sinh khuyến nghị điều chỉnh nguyên liệu bằng AI
- **Mục đích:** Cung cấp giải pháp hành động cụ thể để tối ưu hóa công thức món ăn cho người dùng.
- **Mô tả:** AI đề xuất các điều chỉnh khả thi về mặt ẩm thực để công thức phù hợp hơn với mục tiêu người dùng.
- **Đầu vào:** Danh sách nguyên liệu chi tiết, các chỉ số dinh dưỡng bị mất cân đối, mục tiêu cá nhân.
- **Xử lý nghiệp vụ:** Phân tích công thức để chỉ ra nguyên liệu gây mất cân bằng (ví dụ: quá nhiều dầu mỡ, quá nhiều đường) và gợi ý giải pháp (ví dụ: giảm một nửa lượng bơ, thay thế nước tương ngọt bằng gia vị thảo mộc).
- **Đầu ra:** Danh sách 2 - 4 gạch đầu dòng khuyến nghị hành động cụ thể, thiết thực.
- **Điều kiện ngoại lệ:** Công thức đã hoàn toàn phù hợp -> Đưa ra lời khuyên về cách kết hợp món phụ kèm theo.

#### FR-14 — Hiển thị kết quả trực quan trên giao diện tiện ích
- **Mục đích:** Truyền tải toàn bộ thông tin đã phân tích tới người dùng một cách rõ ràng, hấp dẫn.
- **Mô tả:** Render giao diện người dùng trực tiếp trên trình duyệt web tại trang hiện hành.
- **Đầu vào:** Dữ liệu phân tích hoàn chỉnh (Dinh dưỡng, Điểm tương thích, Giải thích, Khuyến nghị).
- **Xử lý nghiệp vụ:** Hiển thị thẻ tóm tắt gồm: Huy hiệu điểm số có màu sắc tương ứng, biểu đồ tròn/cột phân bổ năng lượng và các chất đạm/béo/bột đường, khối văn bản AI khuyến nghị.
- **Đầu ra:** Giao diện đồ họa hiển thị đầy đủ, không làm vỡ cấu trúc của trang web đang mở.
- **Điều kiện ngoại lệ:** Màn hình nhỏ hoặc giao diện bị trang web can thiệp -> Cung cấp tùy chọn mở dưới dạng Popup độc lập hoặc Side Panel.

#### FR-15 — Lưu trữ công thức đã phân tích vào danh sách cá nhân
- **Mục đích:** Giúp người dùng ghi nhớ và tra cứu lại các công thức nấu ăn đã từng tìm hiểu.
- **Mô tả:** Lưu thông tin công thức và kết quả phân tích vào bộ nhớ lưu trữ cá nhân.
- **Đầu vào:** Thao tác nhấp nút "Lưu công thức" từ người dùng.
- **Xử lý nghiệp vụ:** Đóng gói thông tin gồm: Tên món, URL bài viết gốc, thời điểm phân tích, giá trị dinh dưỡng, điểm số tương thích; gửi yêu cầu lưu vào cơ sở dữ liệu lưu trữ người dùng.
- **Đầu ra:** Thông báo lưu trữ thành công; món ăn xuất hiện trong danh mục đã lưu.
- **Điều kiện ngoại lệ:** Món ăn đã tồn tại trong danh sách -> Hiển thị tùy chọn cập nhật lại kết quả hoặc ghi đè.

#### FR-16 — Xem lại lịch sử các công thức đã phân tích
- **Mục đích:** Cho phép người dùng kiểm tra lại các hoạt động tìm kiếm dinh dưỡng gần đây.
- **Mô tả:** Hiển thị danh sách các món ăn đã được phân tích theo trình tự thời gian.
- **Đầu vào:** Thao tác mở tab "Lịch sử" của người dùng.
- **Xử lý nghiệp vụ:** Truy xuất và sắp xếp danh sách các bản ghi phân tích theo thứ tự mới nhất; hỗ trợ tìm kiếm theo tên món.
- **Đầu ra:** Danh sách trực quan các công thức kèm tóm tắt điểm số tương thích và thời gian thực hiện.
- **Điều kiện ngoại lệ:** Lịch sử trống -> Hiển thị màn hình thông báo hướng dẫn người dùng thực hiện phân tích công thức đầu tiên.

#### FR-17 — Xuất dữ liệu phân tích ra định dạng JSON
- **Mục đích:** Phục vụ mục đích sao lưu dữ liệu hoặc tích hợp với các hệ thống quản lý dữ liệu khác của người dùng.
- **Mô tả:** Chuyển đổi dữ liệu phân tích của công thức thành tệp tin có cấu trúc chuẩn JSON.
- **Đầu vào:** Thao tác chọn "Xuất JSON" tại món ăn cụ thể hoặc toàn bộ lịch sử.
- **Xử lý nghiệp vụ:** Tuần tự hóa đối tượng công thức, dinh dưỡng và khuyến nghị thành chuỗi JSON tiêu chuẩn; tạo tệp tin tải về trên trình duyệt.
- **Đầu ra:** Tệp tin định dạng `.json` được lưu vào máy tính người dùng.
- **Điều kiện ngoại lệ:** Trình duyệt chặn quyền tải tệp tin; yêu cầu cấp quyền hợp lệ.

#### FR-18 — Xuất dữ liệu phân tích ra định dạng CSV
- **Mục đích:** Hỗ trợ người dùng mở bảng dữ liệu dinh dưỡng trên các ứng dụng bảng tính như Microsoft Excel hoặc Google Sheets.
- **Mô tả:** Chuyển đổi danh sách nguyên liệu và các chỉ số dinh dưỡng thành tệp bảng phẳng phân tách bằng dấu phẩy.
- **Đầu vào:** Thao tác chọn "Xuất CSV" từ người dùng.
- **Xử lý nghiệp vụ:** Định dạng bảng gồm các cột: Tên nguyên liệu, Khối lượng (g), Calories, Protein (g), Carbs (g), Fat (g); mã hóa UTF-8 có BOM để hiển thị tiếng Việt không bị lỗi font.
- **Đầu ra:** Tệp tin định dạng `.csv` được tải về máy tính.
- **Điều kiện ngoại lệ:** Tên nguyên liệu chứa dấu phẩy -> Đóng gói trong dấu ngoặc kép an toàn.

#### FR-19 — Cập nhật động phân tích khi thay đổi số lượng khẩu phần
- **Mục đích:** Cho phép người dùng linh hoạt tính toán khi nấu cho số người ăn khác với công thức gốc.
- **Mô tả:** Khi người dùng thay đổi số lượng khẩu phần (ví dụ từ 2 lên 4 khẩu phần), hệ thống tự động cập nhật lại các chỉ số.
- **Đầu vào:** Giá trị khẩu phần mới được người dùng nhập hoặc chọn qua bộ điều khiển (Stepper/Slider).
- **Xử lý nghiệp vụ:**
  1. Cập nhật tỷ lệ khối lượng nguyên liệu: $\text{Factor} = \text{New Servings} / \text{Original Servings}$.
  2. Tính lại tổng dinh dưỡng tương ứng với toàn bộ mẻ nấu mới.
  3. Giá trị dinh dưỡng trên 1 khẩu phần giữ nguyên hoặc cập nhật tương ứng nếu người dùng chia lại suất ăn.
  4. Cập nhật lại các biểu đồ và phần trăm đóng góp.
- **Đầu ra:** Giao diện hiển thị các con số mới ngay lập tức mà không cần phân tích lại từ đầu.
- **Điều kiện ngoại lệ:** Người dùng nhập số âm hoặc số 0 -> Cảnh báo giá trị không hợp lệ (tối thiểu là 0.5 khẩu phần).

#### FR-20 — Quản lý và xử lý thông báo lỗi hệ thống
- **Mục đích:** Đảm bảo trải nghiệm người dùng luôn thông suốt, không bị treo hoặc gặp lỗi không rõ nguyên nhân.
- **Mô tả:** Xử lý và hiển thị thông báo lỗi thân thiện khi gặp sự cố kỹ thuật tại bất kỳ khâu nào trong chuỗi xử lý.
- **Đầu vào:** Mã lỗi và ngoại lệ phát sinh từ các tác vụ mạng, phân tích cú pháp hoặc API.
- **Xử lý nghiệp vụ:** Bắt các mã lỗi cụ thể (ví dụ: `NETWORK_DISCONNECTED`, `RECIPE_NOT_FOUND`, `AI_SERVICE_UNAVAILABLE`, `RATE_LIMIT_EXCEEDED`); chuyển đổi thành thông điệp tiếng Việt dễ hiểu kèm nút hành động khắc phục (Thử lại, Bỏ qua, Đăng nhập lại).
- **Đầu ra:** Hộp thoại hoặc thanh thông báo trực quan trên giao diện tiện ích.
- **Điều kiện ngoại lệ:** Lỗi nghiêm trọng không xác định -> Ghi nhận log ẩn và hiển thị thông báo hệ thống đang bảo trì tạm thời.

---

# CHƯƠNG 7 — CHI TIẾT CÁ NHÂN HÓA (PERSONALIZATION)

### 7.1. Nguyên lý vận hành cốt lõi
Tính năng cá nhân hóa là linh hồn của hệ thống, dựa trên nguyên lý kết hợp giữa:
$$\text{Dinh dưỡng của công thức (Recipe Nutrition)} + \text{Mục tiêu dinh dưỡng cá nhân (User Nutrition Target)} = \text{Báo cáo cá nhân hóa (Personalized Analysis)}$$

Một món ăn không thể được xem là "tốt" hay "xấu" một cách trừu tượng; nó chỉ "phù hợp" hay "chưa phù hợp" khi đặt vào hoàn cảnh cụ thể của một cá thể với mục tiêu cụ thể.

```
┌──────────────────────────────┐       ┌──────────────────────────────┐
│       RECIPE NUTRITION       │       │    USER NUTRITION TARGET     │
│  (Tính cho 1 khẩu phần)      │       │     (Chỉ tiêu mỗi ngày)      │
│  - Calories: 550 kcal        │   +   │  - Target Calories: 2300 kcal│
│  - Protein:  42 g            │       │  - Target Protein:  160 g    │
│  - Carbs:    31 g            │       │  - Target Carbs:    230 g    │
│  - Fat:      22 g            │       │  - Target Fat:      60 g     │
│                              │       │  - Mục tiêu: Giảm cân/Giảm mỡ│
└──────────────┬───────────────┘       └──────────────┬───────────────┘
               │                                      │
               └───────────────────┬──────────────────┘
                                   │
                                   ▼
              ┌─────────────────────────────────────────┐
              │       THUẬT TOÁN ĐỐI SOÁT XÁC ĐỊNH      │
              │  - Tỷ lệ đóng góp năng lượng: 23.9%     │
              │  - Tỷ lệ Protein đáp ứng:     26.3%     │
              │  - Điểm tương thích số học:   82/100    │
              │  - Phân loại: "Phù hợp"                 │
              └────────────────────┬────────────────────┘
                                   │
                                   ▼
              ┌─────────────────────────────────────────┐
              │           AI REASONING ENGINE           │
              │  - Sinh lời giải thích vì sao phù hợp   │
              │  - Khuyến nghị tinh chỉnh nguyên liệu   │
              └─────────────────────────────────────────┘
```

### 7.2. Tiêu chí phân chia ngân sách bữa ăn chuẩn
Trong sinh lý học dinh dưỡng, một bữa ăn chính thông thường của người trưởng thành được khuyến nghị chiếm khoảng **30% đến 35%** tổng ngân sách năng lượng và các dưỡng chất trong ngày. Đây là mốc cơ sở chuẩn ($B_{\text{target}}$) để đối chiếu một khẩu phần của món ăn:
$$C_{\text{meal\_target}} = 0.30 \times \text{Target Calories}$$
$$P_{\text{meal\_target}} = 0.30 \times \text{Target Protein}$$
$$F_{\text{meal\_target}} = 0.30 \times \text{Target Fat}$$
$$Carb_{\text{meal\_target}} = 0.30 \times \text{Target Carbs}$$

### 7.3. Thuật toán tính điểm tương thích xác định (Compatibility Score)
Để đảm bảo tính khách quan và khoa học, điểm số tương thích **bắt buộc phải do thuật toán toán học xác định của hệ thống tính toán**, hoàn toàn không giao phó cho AI tự suy đoán ngẫu nhiên.

Điểm tương thích xuất phát từ điểm chuẩn tối đa là 100 điểm:
$$\text{Score} = 100 - (\text{Penalty}_{\text{Calo}} + \text{Penalty}_{\text{Protein}} + \text{Penalty}_{\text{Fat}} + \text{Penalty}_{\text{Carb}})$$

Trong đó:
1. **Phạt lệch Calo ($\text{Penalty}_{\text{Calo}}$):**
   - Đánh giá sự chênh lệch giữa lượng calo của khẩu phần so với ngân sách một bữa ăn ($C_{\text{meal\_target}}$).
   - Nếu món ăn vượt quá ngân sách calo, điểm phạt tỷ lệ thuận với tỷ lệ vượt mức.
2. **Phạt thiếu hụt hoặc dư thừa Macro theo mục tiêu ($\text{Penalty}_{\text{Macro}}$):**
   - **Người có mục tiêu Tăng cơ (Muscle Gain):** Món ăn có tỷ lệ Protein trên Calo cao sẽ được bảo toàn điểm; nếu lượng Protein quá thấp so với định mức bữa ăn, sẽ bị áp mức phạt nặng.
   - **Người có mục tiêu Giảm cân (Fat Loss / Weight Loss):** Món ăn có lượng Fat hoặc Carb vượt quá định mức bữa ăn sẽ chịu hệ số phạt cao hơn nhằm cảnh báo nguy cơ dư thừa năng lượng tích mỡ.
   - **Người có mục tiêu Duy trì (Maintenance):** Phạt dựa trên độ phân tán lệch chuẩn so với tỷ lệ Macro cân bằng truyền thống (40-30-30 hoặc 50-25-25).
3. **Giới hạn cận:** Điểm số cuối cùng được làm tròn đến số nguyên và khóa chặt trong khoảng $[0, 100]$.

### 7.4. Thang đánh giá mức độ phù hợp bằng tiếng Việt
Hệ thống quy định 5 mức đánh giá rõ ràng, dễ hiểu đối với người dùng:

| Khoảng điểm | Nhãn hiển thị | Màu sắc đại diện | Ý nghĩa nghiệp vụ |
| :---: | :--- | :---: | :--- |
| **0 – 30** | **Không phù hợp** | Đỏ đậm (`#E53E3E`) | Món ăn có giá trị dinh dưỡng mâu thuẫn nghiêm trọng với mục tiêu (quá nhiều calo/chất béo hoặc hoàn toàn thiếu hụt dưỡng chất cần thiết). |
| **31 – 50** | **Ít phù hợp** | Cam đậm (`#ED8936`) | Món ăn có sự chênh lệch lớn về một hoặc nhiều chỉ số; chỉ nên ăn với lượng rất nhỏ hoặc cần thay đổi lớn trong nguyên liệu. |
| **51 – 70** | **Khá phù hợp** | Vàng chanh (`#ECC94B`) | Món ăn có thể chấp nhận được cho một bữa ăn bình thường, nhưng chưa tối ưu cho mục tiêu cá nhân hiện tại. |
| **71 – 85** | **Phù hợp** | Xanh lá nhạt (`#48BB78`) | Món ăn đáp ứng tốt tỷ lệ dinh dưỡng của bữa ăn chuẩn; hàm lượng calo và macros nằm trong vùng an toàn cho phép. |
| **86 – 100** | **Rất phù hợp** | Xanh lục bảo (`#38A169`)| Món ăn lý tưởng, phân bổ dưỡng chất hài hòa hoàn hảo với mục tiêu và ngân sách năng lượng của người dùng. |

### 7.5. Phân định vai trò giữa Thuật toán và AI trong Cá nhân hóa
- **Thuật toán hệ thống chịu trách nhiệm:**
  - Tính toán số liệu định lượng: Khối lượng, Calories, Protein, Carbs, Fat.
  - Tính toán tỷ lệ đóng góp phần trăm.
  - Tính toán điểm số tương thích (0 - 100) và xác định nhãn mức độ phù hợp.
- **AI Service chịu trách nhiệm:**
  - Chuyển tải các con số khô khan thành thông điệp ngữ nghĩa tự nhiên dễ hiểu.
  - Giải thích nguyên nhân vì sao điểm cao/thấp dựa trên đặc thù món ăn và thể chất người dùng.
  - Gợi ý cách thay đổi kỹ thuật nấu hoặc hoán đổi nguyên liệu mà thuật toán cơ học không có khả năng nhận biết về mặt ẩm thực.

---

# CHƯƠNG 8 — YÊU CẦU TRÍ TUỆ NHÂN TẠO (AI REQUIREMENTS)

Hệ thống phân tách rành mạch các tác vụ có sự tham gia của AI. Các yêu cầu AI được chuẩn hóa dưới mã định danh **AI-xx**:

```
┌────────────────────────────────────────────────────────────────────────┐
│                          CÁC TÁC VỤ CỦA AI                             │
│                                                                        │
│   [AI-01: Recipe Fallback]       ──► Bóc tách công thức phi cấu trúc   │
│   [AI-02: Ingredient Extraction] ──► Phân tích chuỗi nguyên liệu thô   │
│   [AI-03: Normalization]         ──► Chuẩn hóa tên thực phẩm & đơn vị  │
│   [AI-04: Explanation]           ──► Sinh lời giải thích cá nhân hóa   │
│   [AI-05: Recommendation]        ──► Đưa ra khuyến nghị điều chỉnh món │
│                                                                        │
│   NGUYÊN TẮC BẤT BIẾN:                                                 │
│   AI KHÔNG TỰ QUYẾT ĐỊNH GIÁ TRỊ CALORIES VÀ DƯỠNG CHẤT ĐA LƯỢNG!     │
└────────────────────────────────────────────────────────────────────────┘
```

### 8.1. Danh mục yêu cầu AI

#### AI-01 — Recipe Extraction Fallback (Bóc tách công thức dự phòng)
- **Mục tiêu:** Trích xuất thông tin công thức khi trang web không sử dụng cấu trúc vi dữ liệu chuẩn (như Schema.org).
- **Mô tả:** Tiếp nhận đoạn văn bản thô được trích xuất từ vùng nội dung chính của trang web; sử dụng mô hình ngôn ngữ để lọc bỏ các nội dung phụ (quảng cáo, chuyện bên lề, bình luận) và trích xuất đúng các khối: Tên món ăn, số khẩu phần và danh sách nguyên liệu.
- **Ràng buộc kết quả:** Đầu ra phải tuân thủ nghiêm ngặt định dạng JSON cấu trúc.

#### AI-02 — Ingredient Extraction (Phân rã thành phần nguyên liệu)
- **Mục tiêu:** Chuyển đổi chuỗi văn bản mô tả tự do thành các trường dữ liệu rời rạc.
- **Mô tả:** Với mỗi câu mô tả nguyên liệu (ví dụ: *"2 1/2 cups organic raw almond milk, chilled"*), AI phân tích cú pháp để tách:
  - `amount`: 2.5
  - `unit`: "cup"
  - `raw_ingredient`: "organic raw almond milk"
  - `notes`: "chilled"

#### AI-03 — Ingredient Normalization (Chuẩn hóa danh pháp và đơn vị)
- **Mục tiêu:** Ánh xạ tên gọi thực phẩm tự do về danh mục thực phẩm cơ bản trong cơ sở dữ liệu dinh dưỡng.
- **Mô tả:** 
  - Loại bỏ các tính từ thương mại hoặc trạng thái không ảnh hưởng đáng kể đến calo (như "tươi", "hữu cơ", "loại ngon").
  - Chuyển đổi tên gọi địa phương hoặc biệt ngữ về danh pháp chuẩn (ví dụ: *"hạt tiêu xay"* -> *"tiêu đen"*; *"ức gà phi lê không da"* -> *"ức gà, nạc"*).
  - Ước lượng trọng lượng hợp lý đối với các đơn vị định tính khi cần thiết (ví dụ: *"1 quả chuối vừa"* -> tương đương 118g).

#### AI-04 — Personalized Explanation (Sinh lời giải thích cá nhân hóa)
- **Mục tiêu:** Giúp người dùng hiểu được ý nghĩa của các con số dinh dưỡng dưới góc nhìn cá nhân của họ.
- **Mô tả:** Dựa trên điểm số tương thích đã được thuật toán tính sẵn, kết hợp với mục tiêu của người dùng (giảm cân, giữ dáng, tăng cơ), AI sinh một đoạn văn bản ngắn giải thích:
  - Món ăn đóng góp tốt ở điểm nào đối với mục tiêu.
  - Những điểm nguy cơ cần lưu ý (ví dụ: lượng natri cao, calo chiếm phần lớn ngân sách ngày, ít đạm).

#### AI-05 — Personalized Recommendation (Đưa ra khuyến nghị điều chỉnh thực tế)
- **Mục tiêu:** Cung cấp giải pháp thiết thực để người dùng có thể áp dụng ngay trong bếp.
- **Mô tả:** AI phân tích bảng thành phần nguyên liệu và đề xuất các phương án tối ưu hóa:
  - Đề xuất thay thế nguyên liệu (ví dụ: thay sốt Mayonnaise bằng sữa chua Hy Lạp để giảm chất béo và tăng đạm).
  - Đề xuất gia giảm tỷ lệ (ví dụ: giảm một nửa lượng dầu rán hoặc đường kính).
  - Đề xuất kết hợp thêm (ví dụ: bổ sung một đĩa salad rau xanh để bù đắp lượng chất xơ còn thiếu).

### 8.2. Ràng buộc bất biến về mặt kỹ thuật của AI
1. **Tính độc lập của dữ liệu số:** AI không bao giờ được phép tự bịa đặt hay đoán mò các con số năng lượng (kcal) hoặc khối lượng dưỡng chất (g Protein/Fat/Carb). Mọi giá trị này bắt buộc phải bắt nguồn từ cơ sở dữ liệu dinh dưỡng chính thống (Nutrition Data Provider) và được tính toán bởi thuật toán số học xác định.
2. **Tính cấu trúc:** Phản hồi từ AI trong các tác vụ trích xuất (AI-01, AI-02, AI-03) bắt buộc phải theo cấu trúc JSON định sẵn (Schema Enforcement/Structured Output) để tránh gây lỗi cho hệ thống xử lý tiếp theo.
3. **An toàn nội dung:** Lời khuyên của AI luôn đi kèm ngữ cảnh mang tính chất gợi ý thói quen ăn uống lành mạnh, không sử dụng các thuật ngữ kê đơn thuốc hoặc cam kết điều trị y học.

---

# CHƯƠNG 9 — YÊU CẦU DỮ LIỆU

Hệ thống xử lý và quản lý 5 nhóm dữ liệu thành phần chính:

### 9.1. Dữ liệu người dùng (User Data)
Lưu trữ thông tin định danh và các chỉ số nhân trắc học cơ bản:
- `user_id`: Định danh duy nhất của người dùng trong hệ sinh thái.
- `username` / `email`: Thông tin tài khoản định danh.
- `age`: Tuổi của người dùng (năm).
- `sex`: Giới tính sinh học (Nam / Nữ) - dùng trong công thức chuyển hóa cơ bản BMR.
- `height`: Chiều cao (cm).
- `weight`: Cân nặng hiện tại (kg).
- `activity_level`: Mức độ vận động (Sedentary, Lightly Active, Moderately Active, Very Active, Extra Active).
- `goal`: Mục tiêu thể chất (Weight Loss, Maintenance, Muscle Gain).

### 9.2. Dữ liệu mục tiêu dinh dưỡng (Nutrition Target)
Chỉ tiêu định lượng cần nạp hàng ngày được đồng bộ từ Macros Calculator:
- `target_calories`: Tổng năng lượng mục tiêu trong ngày (kcal/day).
- `target_protein`: Lượng chất đạm mục tiêu (g/day).
- `target_carbs`: Lượng tinh bột mục tiêu (g/day).
- `target_fat`: Lượng chất béo mục tiêu (g/day).
- `target_protein_ratio`: Tỷ lệ phần trăm calo từ Protein (%).
- `target_carb_ratio`: Tỷ lệ phần trăm calo từ Carbs (%).
- `target_fat_ratio`: Tỷ lệ phần trăm calo từ Fat (%).

### 9.3. Dữ liệu công thức món ăn (Recipe Data)
Thông tin công thức được trích xuất từ trang web:
- `recipe_id`: Định danh tạm thời hoặc lưu trữ của công thức.
- `recipe_name`: Tên món ăn (chuỗi văn bản).
- `source_url`: Địa chỉ liên kết trang web gốc chứa công thức.
- `servings`: Số lượng khẩu phần mà công thức hướng tới (mặc định $\ge 1$).
- `ingredients_raw`: Danh sách mảng các chuỗi nguyên liệu nguyên bản trên website.
- `ingredients_structured`: Danh sách nguyên liệu sau khi trích xuất gồm tên, số lượng, đơn vị, khối lượng quy đổi (gram).
- `instructions`: Các bước chế biến (nếu thu thập được).

### 9.4. Dữ liệu dinh dưỡng thực phẩm (Nutrition Data)
Dữ liệu chuẩn thu thập từ nhà cung cấp thông tin thực phẩm:
- `food_id`: Mã nhận dạng thực phẩm chuẩn.
- `food_name`: Tên thực phẩm được chuẩn hóa.
- `calories_per_100g`: Năng lượng trên 100 gram thực phẩm (kcal).
- `protein_per_100g`: Lượng đạm trên 100 gram thực phẩm (g).
- `carbs_per_100g`: Lượng tinh bột trên 100 gram thực phẩm (g).
- `fat_per_100g`: Lượng chất béo trên 100 gram thực phẩm (g).

### 9.5. Dữ liệu phân tích và đánh giá (Analysis Data)
Kết quả do hệ thống tổng hợp và đánh giá:
- `serving_calories`: Calo trong một khẩu phần (kcal).
- `serving_protein`: Lượng đạm trong một khẩu phần (g).
- `serving_carbs`: Lượng tinh bột trong một khẩu phần (g).
- `serving_fat`: Lượng chất béo trong một khẩu phần (g).
- `percentage_daily_calories`: Tỷ lệ đóng góp so với hạn mức calo ngày (%).
- `percentage_daily_macros`: Tỷ lệ đóng góp so với từng hạn mức chất đa lượng (%).
- `compatibility_score`: Điểm số tương thích số học (0 - 100).
- `compatibility_level`: Mức độ đánh giá (Không phù hợp -> Rất phù hợp).
- `ai_explanation`: Đoạn giải thích ngữ nghĩa từ AI.
- `ai_recommendations`: Danh sách các khuyến nghị điều chỉnh từ AI.

### 9.6. Bảng tổng hợp dòng dữ liệu trong hệ thống

| Nhóm dữ liệu | Nguồn cung cấp (Source) | Mục đích sử dụng (Purpose) | Đầu ra đại diện (Representative Output) |
| :--- | :--- | :--- | :--- |
| **User Data** | Nền tảng Macros Calculator | Định danh và xác lập thể trạng người dùng | Hồ sơ thể chất cá nhân |
| **Nutrition Target** | Nền tảng Macros Calculator | Cung cấp chuẩn tham chiếu để so sánh | Ngân sách Calo và Macros ngày |
| **Recipe Data** | Website công thức (qua Extension + AI) | Thu thập thành phần món ăn thực tế | Đối tượng công thức có cấu trúc |
| **Nutrition Data** | Nutrition Data Provider | Cung cấp thông số dinh dưỡng chuẩn của thực phẩm | Bảng calo/macros của từng nguyên liệu |
| **Analysis Data** | Hệ thống tính toán xác định + AI Service | Đưa ra đánh giá toàn diện cho người dùng | Báo cáo dinh dưỡng, Điểm tương thích, Khuyến nghị |

---

# CHƯƠNG 10 — YÊU CẦU PHI CHỨC NĂNG (NON-FUNCTIONAL REQUIREMENTS)

Các yêu cầu phi chức năng quy định các tiêu chuẩn về chất lượng, độ tin cậy và trải nghiệm vận hành của hệ thống:

| Mã YC | Tên yêu cầu phi chức năng | Mô tả chi tiết tiêu chuẩn |
| :--- | :--- | :--- |
| **NFR-01** | **Hiệu năng (Performance)** | - Thời gian trích xuất cấu trúc công thức trên trang web $\le 1.5$ giây.<br>- Toàn bộ chu trình từ lúc nhấn "Phân tích" đến khi hiển thị kết quả (bao gồm tra cứu dinh dưỡng và nhận phản hồi từ AI) không vượt quá **5 giây** trong điều kiện mạng bình thường.<br>- Tiện ích không gây giảm tốc độ tải trang hoặc giật lag cuộn trang của trình duyệt. |
| **NFR-02** | **Bảo mật (Security)** | - Mọi giao tiếp dữ liệu giữa Extension, máy chủ trung gian, Macros Calculator và các API bên thứ ba bắt buộc sử dụng giao thức bảo mật HTTPS/WSS mã hóa TLS 1.3.<br>- Khóa phiên làm việc (Tokens) và khóa API của dịch vụ AI phải được lưu trữ an toàn, không để lộ trên mã nguồn client-side công khai. |
| **NFR-03** | **Riêng tư dữ liệu (Privacy)** | - Tuân thủ nguyên tắc tối thiểu hóa dữ liệu: Hệ thống chỉ đọc nội dung văn bản trong tab người dùng chủ động yêu cầu phân tích.<br>- Tuyệt đối không theo dõi, ghi nhận lịch sử duyệt web ở các tab khác ngoài phạm vi chức năng.<br>- Dữ liệu sức khỏe cá nhân của người dùng được bảo vệ, không chia sẻ cho bên thứ ba ngoài mục đích phân tích theo yêu cầu. |
| **NFR-04** | **Khả năng tương thích (Compatibility)** | - Tiện ích tương thích hoàn toàn với nền tảng trình duyệt Chromium (Google Chrome, Microsoft Edge, Brave, Opera) phiên bản 110 trở lên.<br>- Giao diện người dùng thích ứng tốt (Responsive) với các kích thước màn hình phổ biến của máy tính để bàn và máy tính xách tay. |
| **NFR-05** | **Độ tin cậy & Tính sẵn sàng (Reliability)** | - Hệ thống duy trì thời gian hoạt động ổn định (Uptime) $\ge 99.0\%$.<br>- Tính toán dinh dưỡng dựa trên phép tính xác định đảm bảo độ chính xác toán học $100\%$ đối với các nguyên liệu đã được khớp danh mục. |
| **NFR-06** | **Khả năng mở rộng (Scalability)** | - Kiến trúc dịch vụ trung gian (Backend Service) thiết kế theo mô hình Stateless, cho phép mở rộng ngang (Horizontal Scaling) khi số lượng người dùng gửi yêu cầu đồng thời tăng cao.<br>- Cơ chế bộ nhớ đệm (Caching) cho các nguyên liệu phổ biến giúp giảm tải số lượt gọi tới Nutrition Provider. |
| **NFR-07** | **Khả năng sử dụng (Usability)** | - Giao diện thân thiện, trực quan, hỗ trợ tiếng Việt hoàn chỉnh.<br>- Người dùng có thể nhận được kết quả chỉ với **1 đến 2 lần nhấp chuột** kể từ khi mở trang web công thức.<br>- Màu sắc và biểu tượng trực quan, hỗ trợ người dùng có thị lực kém nhận diện được mức độ tương thích. |
| **NFR-08** | **Khả năng bảo trì (Maintainability)** | - Mã nguồn tiện ích tuân thủ cấu trúc mô-đun rõ ràng, tách biệt giữa tầng thu thập dữ liệu (Content Script), tầng xử lý nền (Background Service Worker) và tầng giao diện (Popup/Side Panel UI).<br>- Tách biệt tầng logic gọi AI, cho phép dễ dàng hoán đổi nhà cung cấp mô hình ngôn ngữ (LLM Provider) mà không làm ảnh hưởng đến các tầng khác. |
| **NFR-09** | **Khả năng phục hồi khi lỗi (Fault Tolerance)** | - Trường hợp dịch vụ AI gặp sự cố gián đoạn hoặc bị giới hạn lượt gọi (Rate Limit), hệ thống vẫn hiển thị đầy đủ bảng tính dinh dưỡng và điểm tương thích xác định, chỉ hiển thị thông báo tạm ẩn phần lời văn gợi ý.<br>- Tự động kích hoạt cơ chế thử lại (Retry with Exponential Backoff) khi gặp lỗi gián đoạn mạng tạm thời. |
| **NFR-10** | **Khả năng kiểm thử (Testability)** | - Mọi hàm tính toán số học (tính tổng dinh dưỡng, chia khẩu phần, tính điểm tương thích) có độ bao phủ kiểm thử đơn vị (Unit Test Coverage) đạt tối thiểu $90\%$.<br>- Có môi trường giả lập (Mocking) dữ liệu website công thức và API dinh dưỡng để phục vụ kiểm thử tích hợp tự động. |

---

# CHƯƠNG 11 — CA SỬ DỤNG (USE CASES)

```
                       HỆ THỐNG USE CASE CHÍNH
                  
                    ┌────────────────────────┐
                    │ UC-01: Đăng nhập       │
                    └───────────▲────────────┘
                                │
                    ┌───────────┴────────────┐
                    │ UC-02: Xem hồ sơ       │
                    └───────────▲────────────┘
                                │
   [Người dùng] ────┼───► ┌─────┴──────────────────┐
                    ├───► │ UC-03: Phân tích món ăn│
                    │     └─────┬──────────────────┘
                    │           ├──► UC-04: Xem Nutrition
                    │           ├──► UC-05: Xem Compatibility
                    │           └──► UC-06: Nhận AI Recommendation
                    ├───► ┌────────────────────────┐
                    │     │ UC-07: Lưu recipe      │
                    │     └────────────────────────┘
                    ├───► ┌────────────────────────┐
                    │     │ UC-08: Xem lịch sử     │
                    │     └────────────────────────┘
                    └───► ┌────────────────────────┐
                          │ UC-09: Export dữ liệu  │
                          └────────────────────────┘
```

---

### UC-01 — Đăng nhập hệ thống
- **Tác nhân chính (Actor):** Người dùng.
- **Mục tiêu:** Xác thực phiên làm việc để liên kết Extension với tài khoản Macros Calculator.
- **Điều kiện tiên quyết:** Người dùng đã cài đặt tiện ích và đã có tài khoản trên nền tảng Macros Calculator.
- **Luồng sự kiện chính (Main Flow):**
  1. Người dùng nhấp vào biểu tượng Extension trên thanh công cụ trình duyệt.
  2. Giao diện hiển thị màn hình yêu cầu đăng nhập.
  3. Người dùng nhập thông tin xác thực (Email/Mật khẩu hoặc Auth Token) và nhấn "Đăng nhập".
  4. Hệ thống gửi yêu cầu xác thực tới nền tảng Macros Calculator.
  5. Nền tảng phản hồi xác thực thành công và trả về Token truy cập.
  6. Extension lưu trữ Token và chuyển sang màn hình chính hiển thị tên người dùng.
- **Luồng thay thế (Alternative Flow):**
  - Tại bước 5: Nếu người dùng đã đăng nhập sẵn trên trang web Macros Calculator cùng trình duyệt, Extension tự động đồng bộ phiên mà không cần nhập lại mật khẩu.
- **Luồng ngoại lệ (Exception Flow):**
  - Tại bước 5: Thông tin xác thực không chính xác. Hệ thống hiển thị thông báo lỗi "Tài khoản hoặc mật khẩu không đúng" và cho phép nhập lại.
- **Kết quả thành công:** Người dùng ở trạng thái đã đăng nhập, sẵn sàng thực hiện các tác vụ cá nhân hóa.

---

### UC-02 — Xem và kiểm tra hồ sơ dinh dưỡng
- **Tác nhân chính:** Người dùng.
- **Mục tiêu:** Kiểm tra các chỉ số mục tiêu dinh dưỡng hiện tại đang được dùng để đánh giá.
- **Điều kiện tiên quyết:** Người dùng đã đăng nhập thành công (UC-01).
- **Luồng sự kiện chính:**
  1. Người dùng mở tiện ích và chọn tab "Hồ sơ cá nhân".
  2. Hệ thống gọi dữ liệu hồ sơ từ Macros Calculator.
  3. Giao diện hiển thị bảng thông tin thể chất: Cân nặng, Chiều cao, TDEE, Calorie Target, Macro Targets (Protein, Carb, Fat).
  4. Người dùng xem thông tin và xác nhận mục tiêu đang áp dụng.
- **Luồng thay thế:**
  - Người dùng bấm nút "Cập nhật từ hệ thống" nếu vừa thay đổi chỉ số thể chất trên trang Macros Calculator.
- **Luồng ngoại lệ:**
  - Không thể nạp dữ liệu hồ sơ do sự cố mạng; hệ thống hiển thị dữ liệu đã lưu trong bộ nhớ đệm (cache) gần nhất kèm ghi chú thời gian.
- **Kết quả:** Người dùng nắm rõ căn cứ dinh dưỡng mà hệ thống sẽ sử dụng để so sánh món ăn.

---

### UC-03 — Phân tích công thức món ăn trên trang web
- **Tác nhân chính:** Người dùng, Trình duyệt web.
- **Mục tiêu:** Bóc tách và phân tích toàn bộ một công thức đang xem trên trình duyệt.
- **Điều kiện tiên quyết:** Người dùng đang mở một tab web có nội dung công thức món ăn.
- **Luồng sự kiện chính:**
  1. Người dùng duyệt đến một trang web công thức nấu ăn bất kỳ.
  2. Người dùng nhấp vào nút "Phân tích công thức này" trên giao diện tiện ích.
  3. Hệ thống quét cấu trúc trang để trích xuất tên món, số khẩu phần và danh sách nguyên liệu.
  4. Hệ thống chuẩn hóa danh mục nguyên liệu (kết hợp AI-02, AI-03).
  5. Hệ thống tra cứu cơ sở dữ liệu dinh dưỡng để lấy thành phần chi tiết của từng nguyên liệu.
  6. Hệ thống thực hiện tính toán tổng dinh dưỡng và dinh dưỡng cho 1 khẩu phần.
  7. Hệ thống tự động kích hoạt các ca sử dụng con: UC-04, UC-05, UC-06.
  8. Hiển thị báo cáo kết quả hoàn chỉnh trên màn hình tiện ích.
- **Luồng thay thế:**
  - Tại bước 3: Trang web không có cấu trúc Schema chuẩn. Hệ thống kích hoạt AI-01 (Fallback) để bóc tách văn bản công thức tự động.
- **Luồng ngoại lệ:**
  - Trang web không chứa nội dung công thức món ăn. Hệ thống hiển thị thông báo: "Không tìm thấy công thức nấu ăn trên trang này. Vui lòng kiểm tra lại nội dung bài viết."
- **Kết quả:** Công thức được trích xuất thành công và hiển thị đầy đủ các phân tích dinh dưỡng.

---

### UC-04 — Xem giá trị dinh dưỡng chi tiết
- **Tác nhân chính:** Người dùng.
- **Mục tiêu:** Nắm bắt chính xác lượng Calo và các chất đa lượng của món ăn.
- **Điều kiện tiên quyết:** Công thức đã được phân tích thành công (UC-03).
- **Luồng sự kiện chính:**
  1. Hệ thống hiển thị thẻ tổng quan dinh dưỡng của một khẩu phần: Năng lượng (kcal), Protein (g), Carbohydrates (g), Chất béo (g).
  2. Người dùng xem tỷ lệ phần trăm phân bổ năng lượng giữa 3 chất đa lượng qua biểu đồ tròn trực quan.
  3. Người dùng nhấp vào mục "Xem chi tiết từng nguyên liệu".
  4. Hệ thống mở rộng bảng liệt kê từng thành phần thực phẩm kèm khối lượng quy đổi và lượng calo tương ứng.
- **Luồng thay thế:**
  - Người dùng thay đổi số lượng khẩu phần ăn (UC-19 nghiệp vụ). Hệ thống lập tức tính toán lại bảng số liệu dinh dưỡng hiển thị tương ứng.
- **Luồng ngoại lệ:** Không có.
- **Kết quả:** Người dùng hiểu rõ thành phần năng lượng và chất dinh dưỡng của món ăn.

---

### UC-05 — Xem đánh giá mức độ phù hợp cá nhân (Personal Compatibility)
- **Tác nhân chính:** Người dùng.
- **Mục tiêu:** Biết được món ăn có tương thích với mục tiêu thể chất của bản thân hay không.
- **Điều kiện tiên quyết:** Đã có số liệu dinh dưỡng món ăn (UC-04) và hồ sơ mục tiêu người dùng (UC-02).
- **Luồng sự kiện chính:**
  1. Thuật toán hệ thống đối soát dữ liệu khẩu phần với mục tiêu ngày của người dùng.
  2. Hệ thống tính toán điểm số từ 0 đến 100 và xác định nhãn mức độ phù hợp.
  3. Giao diện hiển thị huy hiệu mức độ phù hợp (ví dụ: "82/100 — Phù hợp" với màu xanh lá).
  4. Hệ thống hiển thị thanh tiến độ biểu diễn tỷ trọng đóng góp của món ăn đối với ngân sách dinh dưỡng trong ngày (ví dụ: Calo chiếm 25% ngân sách ngày; Protein chiếm 35% ngân sách ngày).
  5. Người dùng tiếp nhận đánh giá để đưa ra quyết định ăn uống.
- **Luồng thay thế:**
  - Nếu người dùng chưa đăng nhập, hệ thống hiển thị thông báo: "Vui lòng đăng nhập để xem đánh giá mức độ phù hợp dành riêng cho bạn".
- **Luồng ngoại lệ:** Không có.
- **Kết quả:** Người dùng nắm được mức độ phù hợp định lượng của món ăn đối với kế hoạch ăn kiêng của bản thân.

---

### UC-06 — Nhận giải thích và khuyến nghị từ AI
- **Tác nhân chính:** Người dùng, AI Service.
- **Mục tiêu:** Nhận các gợi ý hành động thiết thực từ AI để tối ưu hóa món ăn.
- **Điều kiện tiên quyết:** Đã hoàn thành tính điểm tương thích (UC-05).
- **Luồng sự kiện chính:**
  1. Hệ thống chuyển gói dữ liệu ngữ cảnh (Tên món, dinh dưỡng khẩu phần, điểm số, mục tiêu người dùng) tới AI Service.
  2. AI Service tạo đoạn phân tích giải thích lý do món ăn đạt điểm số đó (AI-04).
  3. AI Service phân tích bảng nguyên liệu để tạo danh sách các giải pháp thay thế, gia giảm liều lượng (AI-05).
  4. Tiện ích hiển thị phần nhận xét và các gạch đầu dòng khuyến nghị dưới dạng hộp hội thoại trực quan.
  5. Người dùng đọc khuyến nghị và có thể ghi chú lại cách chế biến mới.
- **Luồng thay thế:**
  - Người dùng bấm nút "Tạo khuyến nghị khác" nếu muốn nhận thêm gợi ý phong phú hơn.
- **Luồng ngoại lệ:**
  - Kết nối tới AI Service bị lỗi hoặc hết hạn ngạch gọi API. Hệ thống hiển thị thông điệp dự phòng tổng quát và vẫn giữ nguyên các con số dinh dưỡng khách quan.
- **Kết quả:** Người dùng có được kiến thức cụ thể để tùy biến món ăn cho lành mạnh hơn.

---

### UC-07 — Lưu trữ công thức đã phân tích
- **Tác nhân chính:** Người dùng.
- **Mục tiêu:** Lưu công thức và kết quả phân tích vào danh sách yêu thích để xem lại sau này.
- **Điều kiện tiên quyết:** Đã có kết quả phân tích công thức trên màn hình (UC-03).
- **Luồng sự kiện chính:**
  1. Người dùng nhấn vào nút biểu tượng "Lưu món ăn" (Bookmark/Save).
  2. Hệ thống thu thập toàn bộ dữ liệu gồm: Tên món, URL bài viết, thời gian lưu, số liệu dinh dưỡng và khuyến nghị.
  3. Hệ thống lưu bản ghi vào cơ sở dữ liệu lưu trữ cá nhân của người dùng.
  4. Nút bấm chuyển sang trạng thái "Đã lưu" và hiển thị thông báo xác nhận thành công.
- **Luồng thay thế:**
  - Người dùng nhấn lại vào nút "Đã lưu" để hủy lưu công thức khỏi danh sách.
- **Luồng ngoại lệ:**
  - Bộ nhớ lưu trữ đầy hoặc lỗi kết nối; hệ thống thông báo "Không thể lưu món ăn, vui lòng thử lại sau".
- **Kết quả:** Công thức được đưa vào danh sách quản lý cá nhân của người dùng.

---

### UC-08 — Xem lại lịch sử các công thức đã phân tích
- **Tác nhân chính:** Người dùng.
- **Mục tiêu:** Tra cứu lại các món ăn đã từng được tiện ích phân tích trước đây.
- **Điều kiện tiên quyết:** Người dùng đã đăng nhập hệ thống.
- **Luồng sự kiện chính:**
  1. Người dùng chuyển sang tab "Lịch sử & Đã lưu" trên giao diện tiện ích.
  2. Hệ thống tải danh sách các công thức đã phân tích, sắp xếp từ mới nhất đến cũ nhất.
  3. Mỗi mục hiển thị tóm tắt: Tên món ăn, ngày phân tích, điểm tương thích và mức calo/khẩu phần.
  4. Người dùng nhấp vào một món ăn cụ thể để xem lại toàn bộ báo cáo chi tiết.
- **Luồng thay thế:**
  - Người dùng sử dụng thanh tìm kiếm để lọc nhanh món ăn theo từ khóa tên món.
  - Người dùng chọn thao tác "Xóa lịch sử" để xóa một hoặc tất cả các bản ghi.
- **Luồng ngoại lệ:** Danh sách trống; hệ thống hiển thị thông báo chưa có dữ liệu lịch sử.
- **Kết quả:** Người dùng xem lại được thông tin phân tích cũ mà không cần duyệt lại trang web gốc.

---

### UC-09 — Xuất dữ liệu dinh dưỡng (JSON / CSV)
- **Tác nhân chính:** Người dùng.
- **Mục tiêu:** Tải dữ liệu phân tích về máy tính cá nhân dưới dạng tệp tin chuẩn.
- **Điều kiện tiên quyết:** Người dùng đang ở trang chi tiết công thức hoặc màn hình lịch sử.
- **Luồng sự kiện chính:**
  1. Người dùng nhấn nút "Xuất dữ liệu" (Export).
  2. Hệ thống hiển thị hai tùy chọn định dạng: "Xuất file JSON" và "Xuất file CSV".
  3. Người dùng lựa chọn định dạng mong muốn (ví dụ: CSV để mở trong Excel).
  4. Hệ thống tạo cấu trúc tệp dữ liệu theo chuẩn đã định dạng (đảm bảo bảng mã UTF-8 tiếng Việt).
  5. Trình duyệt thực hiện tải tệp tin về thư mục Downloads của người dùng.
- **Luồng thay thế:** Người dùng chọn xuất toàn bộ lịch sử phân tích thành một tệp CSV tổng hợp duy nhất.
- **Luồng ngoại lệ:** Trình duyệt chặn hành động tự động tải tệp; hiển thị hướng dẫn cấp quyền tải file cho tiện ích.
- **Kết quả:** Người dùng sở hữu tệp tin dữ liệu (.json hoặc .csv) trên bộ nhớ máy tính.

---

# CHƯƠNG 12 — ĐẶC TẢ DỮ LIỆU VÀO / RA (INPUT / OUTPUT)

Chương này đặc tả chi tiết cấu trúc dữ liệu trao đổi giữa các thành phần của hệ thống. Dữ liệu được minh họa bằng lược đồ cấu trúc chuẩn (JSON minh họa), phục vụ mục đích hiểu rõ nghiệp vụ dữ liệu.

### 12.1. Dữ liệu đầu vào từ trang web công thức (Input from Recipe Website)
Là các thông tin thô do Extension trích xuất từ nội dung trang web mà người dùng đang mở:

```json
{
  "source_url": "https://example-recipes.com/healthy-grilled-chicken",
  "page_title": "Ức gà nướng thảo mộc mềm mọng nước",
  "raw_servings": "4 servings",
  "raw_ingredients": [
    "500g ức gà phi lê, làm sạch",
    "2 muỗng canh dầu ô liu nguyên chất",
    "1 muỗng cà phê bột tỏi",
    "1/2 muỗng cà phê muối biển",
    "1 muỗng cà phê lá hương thảo khô"
  ],
  "raw_instructions": [
    "Ướp gà với các loại gia vị trong 30 phút.",
    "Nướng trên chảo nướng hoặc nồi chiên không dầu ở 180 độ C trong 15 phút."
  ]
}
```

### 12.2. Dữ liệu đầu vào từ nền tảng người dùng (Input from User Profile - Macros Calculator)
Là hồ sơ thể chất và định mức dinh dưỡng mục tiêu của người dùng:

```json
{
  "user_profile": {
    "user_id": "usr_mc_98231",
    "username": "nguyen_van_a",
    "age": 28,
    "sex": "male",
    "height_cm": 175,
    "weight_kg": 74.5,
    "activity_level": "moderately_active",
    "fitness_goal": "fat_loss"
  },
  "daily_nutrition_target": {
    "target_calories": 2100,
    "target_protein_g": 160,
    "target_carbs_g": 210,
    "target_fat_g": 58
  }
}
```

### 12.3. Dữ liệu đầu vào từ nhà cung cấp dinh dưỡng (Input from Nutrition Data Provider)
Thông tin tra cứu định lượng trên mỗi 100g thực phẩm chuẩn:

```json
{
  "matched_foods": [
    {
      "query_name": "ức gà",
      "matched_name": "Chicken breast, skinless, raw",
      "serving_size_g": 100,
      "calories_kcal": 120,
      "protein_g": 22.5,
      "carbs_g": 0.0,
      "fat_g": 2.6
    },
    {
      "query_name": "dầu ô liu",
      "matched_name": "Olive oil, extra virgin",
      "serving_size_g": 100,
      "calories_kcal": 884,
      "protein_g": 0.0,
      "carbs_g": 0.0,
      "fat_g": 100.0
    }
  ]
}
```

### 12.4. Dữ liệu đầu ra tổng hợp của hệ thống (System Output Analysis)
Kết quả hoàn chỉnh sau khi kết hợp tính toán xác định và sinh khuyến nghị bằng AI:

```json
{
  "recipe_summary": {
    "recipe_name": "Ức gà nướng thảo mộc mềm mọng nước",
    "servings": 4,
    "per_serving_nutrition": {
      "calories": 215,
      "protein_g": 28.5,
      "carbs_g": 0.8,
      "fat_g": 7.2
    }
  },
  "personal_evaluation": {
    "target_comparison": {
      "daily_calorie_percentage": 10.2,
      "daily_protein_percentage": 17.8,
      "daily_carbs_percentage": 0.4,
      "daily_fat_percentage": 12.4
    },
    "compatibility_score": 88,
    "compatibility_level": "Rất phù hợp",
    "is_recommended": true
  },
  "ai_insights": {
    "explanation": "Món ăn này rất lý tưởng cho mục tiêu giảm mỡ của bạn. Món cung cấp tới 28.5g protein chất lượng cao trong khi chỉ chứa 215 kcal và gần như không có carbs tinh chế, giúp duy trì khối cơ nạc và tạo cảm giác no lâu.",
    "recommendations": [
      "Bạn có thể kết hợp thêm 150g khoai lang luộc hoặc cơm gạo lứt cùng một phần rau xanh luộc để bổ sung nguồn carb phức hợp và chất xơ cho bữa ăn chính hoàn chỉnh.",
      "Lượng dầu ô liu (2 muỗng canh) trong công thức là chất béo tốt, tuy nhiên nếu muốn thâm hụt calo sâu hơn, bạn có thể giảm xuống 1 muỗng canh và dùng bình xịt dầu ăn."
    ]
  }
}
```

---

# CHƯƠNG 13 — KIẾN TRÚC KHÁI NIỆM

Hệ thống được thiết kế theo mô hình kiến trúc phân tầng chuẩn doanh nghiệp (*Enterprise Layered Architecture*), phân định ranh giới trách nhiệm rõ ràng giữa lớp giao diện trình duyệt, lớp ứng dụng điều phối, dịch vụ AI / API mở rộng và nền tảng dữ liệu cốt lõi Macros Calculator:

### 13.1. Sơ đồ phân tầng kiến trúc tổng quát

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

### 13.2. Phân định vai trò & trách nhiệm các phân tầng

| Tầng kiến trúc (Layer) | Thành phần (Component) | Trách nhiệm cốt lõi (Key Responsibilities) |
| :--- | :--- | :--- |
| **Presentation Layer** | Chrome Browser Extension | • **Recipe detection:** Quét DOM/Schema.org phát hiện công thức nấu ăn.<br>• **Nutrition panel:** Hiển thị bảng dinh dưỡng, % ngân sách và điểm số phù hợp.<br>• **User interaction:** Tương tác người dùng (điều chỉnh khẩu phần, xem gợi ý AI, lưu/xuất). |
| **Application Layer** | Backend Orchestrator | • **Recipe Analysis:** Điều phối luồng xử lý và tiền xử lý công thức.<br>• **Nutrition Analysis:** Tính toán số học xác định 100% Calo/Macros theo khẩu phần.<br>• **Personal Compatibility:** Đối soát hồ sơ người dùng & chấm điểm phù hợp (0-100).<br>• **Export:** Xuất báo cáo dinh dưỡng (JSON/CSV) và đồng bộ nhật ký bữa ăn. |
| **AI Service** | LLM Reasoning Engine | • **Ingredient extraction:** Bóc tách thực thể nguyên liệu phi cấu trúc (AI fallback).<br>• **Normalization:** Chuẩn hóa tên thực phẩm về danh mục chuẩn, quy đổi đơn vị sang hệ mét.<br>• **Recommendation:** Diễn giải ý nghĩa dinh dưỡng và sinh đề xuất thay thế nguyên liệu. |
| **Nutrition API** | Food Data Provider | • **Food data:** Tra cứu cơ sở dữ liệu thực phẩm tiêu chuẩn (USDA FoodData Central).<br>• **Calories, Protein, Carbs, Fat:** Cung cấp định lượng vi chất & đa lượng chuẩn trên 100g. |
| **Macros Calculator** | Open-Source Core Platform | • **User Profile:** Quản lý hồ sơ cá nhân (tuổi, giới tính, chiều cao, cân nặng, tỷ lệ mỡ).<br>• **Goals:** Thiết lập mục tiêu thể chất (tăng cơ, giảm mỡ, giữ cân).<br>• **Macro Targets:** Tính toán BMR/TDEE và tỷ lệ macros theo công thức khoa học.<br>• **Meal data:** Lưu trữ lịch sử dinh dưỡng và nhật ký bữa ăn hàng ngày. |

### 13.3. Sơ đồ xử lý tương tác chi tiết giữa các Engine dịch vụ
Kiến trúc khái niệm mô tả mối liên hệ tương hỗ và phân tách trách nhiệm giữa các thành phần logic trong hệ sinh thái:

```
                      ┌─────────────────────────────────┐
                      │    Macros Calculator Platform   │
                      │    (Open-Source Core System)    │
                      └────────────────┬────────────────┘
                                       │
                                       │ 1. User Profile & Target APIs
                                       ▼
 ┌────────────────────────────────────────────────────────────────────────┐
 │                     BROWSER EXTENSION (CLIENT-SIDE)                    │
 │                                                                        │
 │  ┌───────────────────────┐             ┌────────────────────────────┐  │
 │  │      Popup / UI       │             │   Content Script Engine    │  │
 │  │  - Hiển thị kết quả   │             │   - Quét cấu trúc DOM      │  │
 │  │  - Xem khuyến nghị AI │             │   - Bóc tách văn bản       │  │
 │  │  - Lưu / Xuất dữ liệu │             │   - Phát hiện Recipe       │  │
 │  └───────────▲───────────┘             └─────────────┬──────────────┘  │
 │              │                                       │                 │
 │              └───────────────────┬───────────────────┘                 │
 │                                  │ 2. Extracted Data                   │
 └──────────────────────────────────┼─────────────────────────────────────┘
                                    │
                                    ▼
 ┌────────────────────────────────────────────────────────────────────────┐
 │                 SYSTEM INTEGRATION & SERVICE LAYER                     │
 │                                                                        │
 │   ┌───────────────────────────┐     ┌──────────────────────────────┐   │
 │   │  Recipe Parsing Engine    │     │  Deterministic Calculator    │   │
 │   │  - Chuẩn hóa nguyên liệu  │────►│  - Tính tổng Calo & Macros   │   │
 │   │  - Quy đổi đơn vị (g/ml)  │     │  - Tính dinh dưỡng khẩu phần │   │
 │   └─────────────┬─────────────┘     └──────────────┬───────────────┘   │
 │                 │                                  │                   │
 │                 │                                  ▼                   │
 │                 │                   ┌──────────────────────────────┐   │
 │                 │                   │  Compatibility Engine        │   │
 │                 │                   │  - Đối soát Profile người dùng│  │
 │                 │                   │  - Thang điểm 0 - 100        │   │
 │                 │                   └──────────────┬───────────────┘   │
 │                 ▼                                  │                   │
 │   ┌───────────────────────────┐                    │                   │
 │   │  Nutrition Data Provider  │                    │                   │
 │   │  - Tra cứu dữ liệu chuẩn  │                    │                   │
 │   └───────────────────────────┘                    │                   │
 │                                                    ▼                   │
 │                                     ┌──────────────────────────────┐   │
 │                                     │  AI Reasoning Service        │   │
 │                                     │  - Giải thích ngữ nghĩa      │   │
 │                                     │  - Đề xuất khuyến nghị món ăn│   │
 │                                     └──────────────────────────────┘   │
 └────────────────────────────────────────────────────────────────────────┘
```

### 13.2. Mô tả các khối chức năng chính

1. **Nền tảng quản lý dinh dưỡng mở (Macros Calculator Platform):**
   - Đóng vai trò là hệ thống lõi cung cấp dữ liệu người dùng.
   - Chịu trách nhiệm quản lý tài khoản, lưu trữ thông số thể chất và tính toán các chỉ số trao đổi chất (BMR, TDEE) cùng tỷ lệ phân bổ Macros mục tiêu dựa trên các mô hình khoa học uy tín.

2. **Tiện ích trình duyệt (Browser Extension Client):**
   - Tương tác trực tiếp với người dùng và bề mặt trang web.
   - **Content Script:** Nhúng vào trang web để nhận diện và thu thập nội dung công thức mà không gây ảnh hưởng đến trang web đang duyệt.
   - **Giao diện người dùng (Popup/Side Panel):** Cung cấp trải nghiệm thị giác hiện đại, gọn gàng, hiển thị thông tin dinh dưỡng và khuyến nghị của AI một cách trực quan.

3. **Bộ xử lý phân tích và chuẩn hóa công thức (Recipe Parsing Engine):**
   - Chuyển đổi ngôn ngữ tự nhiên thành dữ liệu có cấu trúc.
   - Áp dụng các thuật toán chuẩn hóa danh pháp thực phẩm và hệ số quy đổi đơn vị đo lường thông dụng sang đơn vị khối lượng chuẩn (gram).

4. **Động cơ tính toán dinh dưỡng xác định (Deterministic Nutrition Calculator):**
   - Thực thi các phép tính cộng gộp và chia tỷ lệ hoàn toàn theo số học chính xác.
   - Loại trừ hoàn toàn yếu tố phỏng đoán hoặc sinh số liệu ngẫu nhiên, đảm bảo tính khoa học và có thể kiểm chứng được.

5. **Bộ đối soát và chấm điểm tương thích (Compatibility Engine):**
   - Tiếp nhận dữ liệu khẩu phần và hồ sơ mục tiêu người dùng để thực hiện phép trừ phạt độ lệch.
   - Cho ra điểm số khách quan từ 0 đến 100 và phân loại vào 5 cấp độ phù hợp bằng tiếng Việt.

6. **Dịch vụ trí tuệ nhân tạo (AI Reasoning Service):**
   - Đóng vai trò "bộ não giao tiếp" và "chuyên gia tư vấn ẩm thực".
   - Tiếp nhận kết quả định lượng đã tính toán để tổng hợp thành lời giải thích thân thiện, mạch lạc và đưa ra các mẹo hoán đổi nguyên liệu, cân đối bữa ăn trong thực tế.

---

### KẾT LUẬN
Tài liệu Đặc tả Yêu cầu Hệ thống (SRS) này đã xác định đầy đủ, toàn diện và chặt chẽ bài toán xây dựng trợ lý dinh dưỡng cá nhân hóa tích hợp trên trình duyệt web. Bản đặc tả phân định rõ ràng ranh giới giữa tính toán số học xác định và ứng dụng ngôn ngữ của trí tuệ nhân tạo, thiết lập nền tảng vững chắc cho các giai đoạn thiết kế kiến trúc, phát triển phần mềm và kiểm thử nghiệm thu tiếp theo của đề tài.
