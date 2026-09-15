# TÍCH HỢP NỀN TẢNG MACROS CALCULATOR

> **Repository gốc**: [https://github.com/Abdulla1x/Macros-Calculator](https://github.com/Abdulla1x/Macros-Calculator)  
> **Kiến trúc nguồn**: React + TypeScript (PWA Frontend) / FastAPI + SQLAlchemy (SQLite/PostgreSQL Backend)  
> **Vai trò trong hệ thống**: Open-Source Nutrition & User Data Foundation (Nguồn dữ liệu người dùng, mục tiêu dinh dưỡng và thực phẩm).

---

## 1. CƠ CHẾ XÁC THỰC (AUTHENTICATION)

### 1.1. Luồng hoạt động (Auth Flow)
Macros Calculator sử dụng **JWT (JSON Web Token)** để bảo mật và phân quyền dữ liệu người dùng:
1. **Đăng ký / Đăng nhập**:
   - `POST /api/auth/login`: Nhận `{ "email": "...", "password": "..." }` hoặc OAuth credentials, trả về `{ "access_token": "...", "token_type": "bearer" }`.
   - `POST /api/auth/signup`: Đăng ký tài khoản người dùng mới.
2. **Ủy quyền cho Extension & Services**:
   - Mọi request lấy dữ liệu cá nhân yêu cầu header: `Authorization: Bearer <token>`.
   - Extension lưu token an toàn trong `chrome.storage.local` và gửi token trong các API request.

---

## 2. DANH SÁCH ENDPOINTS & KHẢ NĂNG SỬ DỤNG CỦA EXTENSION

| Nhóm chức năng | Endpoint | Phương thức | Extension có sử dụng? | Mục đích sử dụng |
| :--- | :--- | :---: | :---: | :--- |
| **Auth** | `/api/auth/login` | `POST` | **CÓ** | Đăng nhập người dùng và nhận JWT token |
| **Auth** | `/api/auth/signup` | `POST` | **CÓ** | Đăng ký tài khoản trực tiếp |
| **User Profile** | `/api/users/me` hoặc `/api/profile` | `GET` | **CÓ** | Lấy thông tin sinh trắc học (tuổi, giới tính, chiều cao, cân nặng, activity level) |
| **User Profile** | `/api/users/me/profile` | `PUT` | **CÓ** | Cập nhật hồ sơ dinh dưỡng người dùng |
| **Nutrition Goals** | `/api/goals` hoặc `/api/targets` | `GET` | **CÓ** | Lấy mục tiêu ngày: `daily_calories`, `protein_g`, `carbs_g`, `fat_g` |
| **Food Library** | `/api/foods` hoặc `/api/foods/search` | `GET` | **CÓ** | Tra cứu thông tin dinh dưỡng thực phẩm (Calories, Protein, Carbs, Fat per 100g) |
| **Meal Logging** | `/api/meals` | `GET` / `POST` | **TÙY CHỌN** | Đọc nhật ký bữa ăn hoặc lưu công thức phân tích vào meal log |
| **AI Meal Estimator** | `/api/ai/estimate-meal` | `POST` | **KHÔNG** | Không cần dùng endpoint AI nội bộ của Macros Calc (tránh vấn đề geo-block Gemini API; sử dụng trực tiếp AI Service riêng của Extension) |
| **Announcements** | `/api/announcements` | `GET` | **KHÔNG** | Thông báo nội bộ của dashboard, không phục vụ Extension |

---

## 3. DỮ LIỆU USER PROFILE & NUTRITION TARGETS

### 3.1. Dữ liệu sinh trắc học có thể trích xuất
- `age` (hoặc tính từ `date_of_birth`)
- `sex` (`male` / `female`)
- `height_cm` (chiều cao cm)
- `weight_kg` (cân nặng hiện tại kg)
- `activity_level` (`sedentary`, `lightly_active`, `moderately_active`, `very_active`, `extra_active`)
- `goal` (`weight_loss`, `maintenance`, `muscle_gain`, `weight_gain`)

### 3.2. Dữ liệu mục tiêu dinh dưỡng (Nutrition Targets)
- `daily_calories` (kcal/ngày)
- `protein_target` (g/ngày)
- `carbs_target` (g/ngày)
- `fat_target` (g/ngày)

> **Xử lý trường khuyết thiếu (Missing Field Policy)**:  
> Nếu tài khoản Macros Calculator của người dùng chưa điền đủ các trường (ví dụ chưa thiết lập `goal` hoặc `activity_level`), hệ thống Backend / Extension **TUYỆT ĐỐI KHÔNG tự bịa dữ liệu**. Thay vào đó, hệ thống gắn cờ `missing` và mở giao diện Profile Drawer trên Extension để người dùng nhanh chóng bổ sung.

---

## 4. FOOD LOOKUP & NUTRITION PROVIDER ARCHITECTURE

Hệ thống quản lý dinh dưỡng được thiết kế theo mô hình phân lớp thích ứng (Composite Provider):

```
                   NutritionProvider
                          │
         ┌────────────────┴────────────────┐
         ▼                                 ▼
MacrosCalculatorProvider             USDANutritionProvider
(Tra cứu thư viện món ăn            (Fallback cơ sở dữ liệu
 của Macros Calculator)              USDA FoodData Central)
         │                                 │
         └────────────────┬────────────────┘
                          ▼
            Bảng Tra Cứu Nội Bộ (Local Cache)
```

1. **Ưu tiên 1**: Tìm kiếm trong thư viện thực phẩm của Macros Calculator qua `MacrosCalculatorClient.searchFoods(name)`.
2. **Ưu tiên 2 (Fallback)**: Nếu không có hoặc Macros Calculator offline, tra cứu cơ sở dữ liệu **USDA FoodData Central API**.
3. **Ưu tiên 3 (Local DB Cache)**: Sử dụng bảng chuẩn hóa calo/macro nội bộ lưu trong SQLite/Cache để đảm bảo tốc độ phản hồi dưới 50ms.

---

## 5. CÁC GIỚI HẠN & GIẢI PHÁP ĐẢM BẢO TÍNH ỔN ĐỊNH

1. **Hạn chế mạng & Tình trạng Offline**:
   - *Vấn đề*: Khi server Macros Calculator đang bảo trì hoặc offline.
   - *Giải pháp*: Extension và Middleware sử dụng User Profile đã cache gần nhất, không làm gián đoạn trải nghiệm phân tích công thức nấu ăn của người dùng.
2. **CORS & Bảo mật Token**:
   - Toàn bộ liên lạc giữa Extension và Backend được phân quyền qua Bearer JWT token hợp lệ.
   - Không scrape cookie, không đọc mật khẩu, không can thiệp trái phép vào phiên đăng nhập của bên thứ ba.
