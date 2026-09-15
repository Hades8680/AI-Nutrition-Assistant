# 🚀 HƯỚNG DẪN KHỞI CHẠY DỰ ÁN CHI TIẾT (STEP-BY-STEP STARTUP GUIDE)

Tài liệu này hướng dẫn chi tiết từ A đến Z cách cài đặt, khởi chạy và vận hành toàn bộ hệ sinh thái **AI Personalized Nutrition & Recipe Assistant** cùng nền tảng nguồn **Macros-Calculator**.

---

## 🏛️ SƠ ĐỒ CÁC THÀNH PHẦN KHI VẬN HÀNH

```text
┌───────────────────────────────────────────────────────────────────────────────┐
│                           TRÌNH DUYỆT CHROME / EDGE                           │
│                                                                               │
│   [Trang Công Thức Ẩm Thực]  ◄──── (Bóc tách DOM) ────►  [Chrome Extension]   │
│   (Bách Hóa Xanh, Á Âu...)                               (Popup UI Dinh Dưỡng)│
└──────────────────────────────────────┬────────────────────────────────────────┘
                                       │ RESTful API (Port 8000)
                                       ▼
┌───────────────────────────────────────────────────────────────────────────────┐
│             THÀNH PHẦN 1: AI NUTRITION ASSISTANT (MIDDLEWARE & AI)            │
│                       Chạy tại: http://localhost:8000                         │
│   - Tính toán dinh dưỡng cá nhân hóa (BMR, TDEE, Calorie/Macro Target)       │
│   - Lập luận AI đa tác vụ (AI Explanation & Recommendations)                 │
│   - Quản lý User Profile, Lịch sử quét món ăn & Xuất JSON/CSV                 │
└──────────────────────────────────────┬────────────────────────────────────────┘
                                       │ RESTful API Đồng bộ 2 chiều (Port 8001)
                                       ▼
┌───────────────────────────────────────────────────────────────────────────────┐
│               THÀNH PHẦN 2: MACROS-CALCULATOR PLATFORM (NỀN TẢNG NGUỒN)       │
│                       Chạy tại: http://localhost:8001                         │
│   - Quản lý hồ sơ thể trạng người dùng gốc (Chiều cao, cân nặng, mục tiêu)    │
│   - Xác thực & Tính toán chuẩn vận động BMR/TDEE                              │
└───────────────────────────────────────────────────────────────────────────────┘
```

---

## ⚡ CÁCH 1: KHỞI CHẠY SIÊU TỐC BẰNG FILE TỰ ĐỘNG (KHUYÊN DÙNG)

Trong thư mục dự án đã có sẵn file script khởi chạy tự động:
1. Nhấp đúp chuột vào file:
   ```text
   d:\Desktop\Năm 5-kì 1\Công nghệ phát triển ứng dụng doanh nghiệp\AI-Nutrition-Assistant\start_all.bat
   ```
2. Hệ thống sẽ tự động bật 2 cửa sổ Terminal chạy song song cả 2 Server:
   * **Cửa sổ 1**: Nền tảng `Macros-Calculator` (Cổng 8001)
   * **Cửa sổ 2**: Hệ thống `AI-Nutrition-Assistant Backend` (Cổng 8000)

---

## 🛠️ CÁCH 2: KHỞI CHẠY THỦ CÔNG BẰNG DÒNG LỆNH (TERMINAL)

Nếu bạn muốn tự kiểm soát và quan sát chi tiết log xử lý, hãy làm theo 3 bước sau:

### BƯỚC 1: Khởi Chạy Nền Tảng Macros-Calculator (Cổng 8001)

1. Mở một cửa sổ **Terminal / PowerShell mới** (Terminal 1).
2. Di chuyển vào thư mục backend của Macros-Calculator:
   ```powershell
   cd "d:\Desktop\Năm 5-kì 1\Công nghệ phát triển ứng dụng doanh nghiệp\Macros-Calculator-main\backend"
   ```
3. Khởi chạy Server trên cổng **8001**:
   ```powershell
   python -m uvicorn app.main:app --host 0.0.0.0 --port 8001 --reload
   ```
4. **Kiểm tra hoạt động**:
   * Mở trình duyệt vào: `http://localhost:8001/docs`
   * Nếu hiển thị trang **Swagger UI của Macros Calculator API** ➔ **Thành công!**

---

### BƯỚC 2: Khởi Chạy AI Nutrition Assistant Backend (Cổng 8000)

1. Mở một cửa sổ **Terminal / PowerShell thứ hai** (Terminal 2).
2. Di chuyển vào thư mục backend của AI Nutrition Assistant:
   ```powershell
   cd "d:\Desktop\Năm 5-kì 1\Công nghệ phát triển ứng dụng doanh nghiệp\AI-Nutrition-Assistant\backend"
   ```
3. Khởi chạy Server trên cổng **8000**:
   ```powershell
   python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
   ```
4. **Kiểm tra hoạt động**:
   * Mở trình duyệt vào: `http://localhost:8000/docs`
   * Nếu hiển thị trang **Swagger UI của AI Personalized Nutrition & Recipe Assistant** ➔ **Thành công!**

---

### BƯỚC 3: Cài Đặt Tiện Ích Lên Trình Duyệt Chrome / Edge

1. Mở trình duyệt Chrome hoặc Microsoft Edge.
2. Truy cập vào trang quản lý tiện ích:
   * Chrome: `chrome://extensions/`
   * Edge: `edge://extensions/`
3. Bật công tắc **Chế độ dành cho nhà phát triển (Developer mode)** ở góc trên bên phải.
4. Bấm nút **Tải tiện ích đã giải nén (Load unpacked)** ở góc trên bên trái.
5. Chọn đúng thư mục `extension`:
   ```text
   d:\Desktop\Năm 5-kì 1\Công nghệ phát triển ứng dụng doanh nghiệp\AI-Nutrition-Assistant\extension
   ```
6. Bấm vào biểu tượng **Mảnh ghép (Extensions)** trên thanh công cụ của trình duyệt và **Ghim (Pin 📌)** tiện ích **AI Personalized Nutrition & Recipe Assistant** lên thanh duyệt.

---

## 🎯 HƯỚNG DẪN TRẢI NGHIỆM & DEMO TOÀN DIỆN

### 1. Tài khoản thử nghiệm có sẵn
Hệ thống đã chuẩn bị sẵn các tài khoản với mục tiêu thể trạng khác nhau (Mật khẩu chung: `secretpassword123`):
* `demouser@example.com`: Mục tiêu duy trì cân nặng (Maintenance)
* `user_cut@example.com`: Mục tiêu giảm mỡ/giảm cân (Weight Loss)
* `user_bulk@example.com`: Mục tiêu tăng cơ bắp (Muscle Gain)
* `lequangthinh@gmail.com`: Tài khoản thực tế của bạn

*(💡 Mẹo: Ở màn hình đăng nhập, chỉ cần bấm vào các nút chip `👤 demouser`, `👤 user_cut` để điền nhanh tài khoản và mật khẩu mà không cần gõ phím).*

---

### 2. Các trang web công thức mẫu để thử nghiệm quét
Bạn hãy mở tab mới và truy cập vào bất kỳ bài báo ẩm thực nào sau đây:
* **Hướng Nghiệp Á Âu**: [Cách Làm Bò Beefsteak Ngon](https://huongnghiepaau.com/beefsteak)
* **Bách Hóa XANH**: Các bài hướng dẫn nấu ăn tại `bachhoaxanh.com/kinh-nghiem-hay` (Ví dụ: Thịt kho tàu, Canh chua cá lóc...)
* **Cookpad**: [cookpad.com/vn](https://cookpad.com/vn)

**Cách quét**:
* Bấm vào biểu tượng Extension **AI Dinh Dưỡng** trên thanh trình duyệt.
* Hệ thống sẽ tự động bóc tách tên món, danh sách nguyên liệu định lượng, tính toán Calo/Protein/Carbs/Fat, chấm điểm tương thích thể trạng và đưa ra lời khuyên từ AI!
* Bấm các nút tăng/giảm khẩu phần `+ / −` để xem chỉ số tự động co giãn theo tỷ lệ thực tế.

---

### 3. Thử nghiệm tính năng cảnh báo trang không phải ẩm thực
* Mở một tab không liên quan đến nấu ăn (Ví dụ: `youtube.com`, `google.com`, `dantri.com.vn`).
* Bấm mở Extension ➔ Hệ thống sẽ hiển thị thẻ cảnh báo:
  > **🔍🍽️ Không Phát Hiện Công Thức Nấu Ăn**
  > Trang web này không chứa danh sách nguyên liệu hoặc không phải bài viết ẩm thực.
* Người dùng có thể bấm nút **`🧪 Xem Món Mẫu (Demo)`** để xem thử món mẫu ngay cả khi không ở trang nấu ăn.

---

### 4. Quản lý Lịch sử & Xuất Dữ Liệu
* **Xem lịch sử**: Bấm nút **`📜 Lịch sử`** ở góc trên bên phải để xem toàn bộ danh sách các món ăn đã từng quét của tài khoản đó. Bấm vào bất kỳ món nào để xem lại chi tiết phân tích.
* **Xóa lịch sử**: Bấm icon **`🗑️`** trên từng món để xóa lẻ, hoặc bấm **`🗑️ Xóa hết`** để dọn sạch lịch sử.
* **Xuất file**: Bấm nút **`📥 Xuất JSON`** (dành cho tích hợp phần mềm) hoặc **`📥 Xuất CSV`** (mở trực tiếp bằng Microsoft Excel / Google Sheets).

---

### 5. Đồng bộ 2 chiều với Macros-Calculator
* Bấm nút **`⚙️ Hồ sơ`** ở góc trên bên phải.
* Chỉnh sửa cân nặng, chiều cao, hoặc mục tiêu cá nhân rồi bấm **`Lưu Hồ Sơ`** ➔ Dữ liệu sẽ tự động đẩy sang cập nhật trên nền tảng Macros-Calculator (`PUT /api/settings`).
* Bấm nút **`🔄 Đồng bộ từ Macros-Calculator`** để kéo dữ liệu mới nhất từ nền tảng về Extension.

---

## 🔍 HƯỚNG DẪN KIỂM THỬ TỰ ĐỘNG (AUTOMATED TESTING)

Để đảm bảo toàn bộ hệ sinh thái hoạt động ổn định 100%, bạn có thể chạy bộ kiểm thử tự động gồm 19 kịch bản test:

1. Mở Terminal tại thư mục `backend`:
   ```powershell
   cd "d:\Desktop\Năm 5-kì 1\Công nghệ phát triển ứng dụng doanh nghiệp\AI-Nutrition-Assistant\backend"
   ```
2. Chạy lệnh:
   ```powershell
   python -m pytest tests/ -v
   ```
3. Kết quả kỳ vọng: **`19 passed, 100% SUCCESS`**.

---

## ❓ XỬ LÝ SỰ CỐ THƯỜNG GẶP (TROUBLESHOOTING)

| Hiện tượng | Nguyên nhân | Cách khắc phục |
| :--- | :--- | :--- |
| **Lỗi `Address already in use`** | Đã có một tiến trình Python đang chiếm cổng 8000 hoặc 8001. | Mở Task Manager tắt bớt tiến trình Python đang chạy ngầm, hoặc chạy lệnh `Stop-Process -Name python -Force` trong PowerShell rồi bật lại. |
| **Extension hiển thị `Lỗi kết nối Server`** | Backend trên cổng 8000 chưa được khởi chạy. | Kiểm tra lại Terminal 2 và đảm bảo lệnh `uvicorn app.main:app --port 8000` đang chạy bình thường. |
| **Bấm Đồng bộ báo `Không thể kết nối`** | Macros-Calculator trên cổng 8001 chưa được bật. | Kiểm tra lại Terminal 1 và đảm bảo server cổng 8001 đang chạy. |
| **Giao diện Extension chưa cập nhật thay đổi mới** | Trình duyệt đang lưu cache của phiên bản cũ. | Vào `chrome://extensions/`, bấm nút **Tải lại (Reload 🔄)** tại tiện ích rồi mở lại popup. |
