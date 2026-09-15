# AI Personalized Nutrition & Recipe Assistant

Hệ thống trợ lý dinh dưỡng và công thức nấu ăn cá nhân hóa thông minh, kết nối trực tiếp nền tảng theo dõi thể hình & dinh dưỡng mã nguồn mở (**[Macros Calculator](https://github.com/Abdulla1x/Macros-Calculator)**), máy tính dinh dưỡng định lượng khoa học (**Mifflin-St Jeor, TDEE, Calorie Banking**), trí tuệ nhân tạo (**OpenAI GPT / LLM**) và tiện ích mở rộng trình duyệt (**Chrome Extension Manifest V3**).

---

## Sơ Đồ Kiến Trúc Hệ Thống (System Architecture Diagram)

```text
               ┌───────────────────────────────┐
               │       MACROS CALCULATOR       │  (Open-Source Foundation)
               │ • User Biometrics & Goals     │  (Height, Weight, Age, Activity)
               │ • Calorie & Macro Targets     │  (Protein, Carbs, Fat, TDEE)
               │ • Food Library & Meal Logs    │  (Food DB & Log History)
               └───────────────┬───────────────┘
                               │ REST API (Bearer JWT / Session)
                               ▼
 ┌────────────────────────────────────────────────────────┐
 │              AI NUTRITION MIDDLEWARE (FastAPI)         │
 │                                                        │
 │  ┌────────────────────────┐  ┌──────────────────────┐  │
 │  │ MacrosCalculatorClient │  │ Composite Provider   │  │
 │  ├────────────────────────┤  ├──────────────────────┤  │
 │  │ User Profile Service   │  │ Nutrition Engine     │  │
 │  ├────────────────────────┤  ├──────────────────────┤  │
 │  │ Deterministic Calc     │  │ OpenAI AI Service    │  │
 │  ├────────────────────────┤  ├──────────────────────┤  │
 │  │ Compatibility (0-100)  │  │ Export (JSON & CSV)  │  │
 │  └────────────────────────┘  └──────────────────────┘  │
 └──────────────┬───────────────────────────▲─────────────┘
                │                           │
                │ Personalized Analysis     │ Recipe DOM / Schema
                ▼                           │
        ┌────────────────┐                  │
        │Chrome Extension│                  │ (Manifest V3)
        └───────┬────────┘                  │
                │ Web Detection & Overlay   │
                ▼                           │
        ┌────────────────┐                  │
        │ Recipe Website ├──────────────────┘
        └────────────────┘  (Cookpad, AllRecipes, BBC Food...)
```

---

## 1. Project Overview (Tổng Quan Dự Án)
**AI Personalized Nutrition & Recipe Assistant** là một giải pháp toàn trình (End-to-End) được thiết kế để giải quyết bài toán cá nhân hóa dinh dưỡng khi người dùng tìm kiếm công thức nấu ăn trên Internet. Thay vì chỉ hiển thị các thông tin dinh dưỡng tĩnh hoặc chung chung, hệ thống đóng vai trò một **Middleware Dinh dưỡng Trung tâm**: phân tích thành phần công thức, tính toán các chỉ số vĩ mô (Macro) và vi mô chuẩn xác bằng thuật toán tất định, so sánh với hồ sơ sức khỏe và mục tiêu cá nhân của người dùng từ **Macros-Calculator**, từ đó đưa ra điểm số tương thích và những lời khuyên điều chỉnh nguyên liệu thực tế qua trí tuệ nhân tạo.

---

## 2. Problem (Vấn Đề Thực Tiễn)
1. **Thông tin dinh dưỡng thiếu tính cá nhân hóa**: Các website ẩm thực chỉ cung cấp số liệu tổng quát (ví dụ: *"Món ăn này 550 kcal"*), người dùng không thể biết món ăn này có phù hợp với mục tiêu hiện tại của mình hay không (ví dụ: đang giảm cân an toàn, duy trì vóc dáng, hay tăng cơ bắp).
2. **Quy trình thủ công rườm rà**: Người dùng phải tự đọc nguyên liệu, mở ứng dụng theo dõi calo, nhập từng món và tự ước lượng khối lượng, gây tốn thời gian và dễ nản lòng.
3. **AI tạo sinh (LLM) bị ảo giác số liệu (Hallucination)**: Khi yêu cầu ChatGPT hoặc các chatbot thông thường tính calo, AI thường tự bịa ra các con số không nhất quán và sai lệch khoa học.

---

## 3. Solution (Giải Pháp Của Dự Án)
1. **Tự động nhận diện công thức**: Chrome Extension tự động trích xuất thông tin nguyên liệu và hướng dẫn nấu từ trang web qua đa tầng: `JSON-LD Schema.org` ➔ `Microdata` ➔ `Heuristic DOM` ➔ `AI Fallback`.
2. **Kế thừa nguồn dữ liệu từ Macros-Calculator**: Sử dụng nền tảng mã nguồn mở Macros Calculator làm nguồn dữ liệu chuẩn cho hồ sơ người dùng, chỉ số TDEE/Macro mục tiêu và thư viện thực phẩm.
3. **Tính toán dinh dưỡng tất định (Deterministic Calculation)**: Mọi con số calo, protein, carbs, fat đều được tính toán 100% bằng code toán học từ cơ sở dữ liệu thực phẩm chuẩn hóa và USDA FoodData Central.
4. **AI chỉ diễn giải và tư vấn**: OpenAI API chỉ nhận dữ liệu đã được tính toán sẵn và hồ sơ người dùng để sinh ra nhận xét tiếng Việt tự nhiên và gợi ý điều chỉnh nguyên liệu, **tuyệt đối không tự tính số liệu**.
5. **Việt hóa toàn diện mức độ phù hợp**: Thang điểm 0–100 với 5 cấp độ rõ ràng: *Không phù hợp, Ít phù hợp, Khá phù hợp, Phù hợp, Rất phù hợp*.
6. **Xuất báo cáo đa định dạng**: Hỗ trợ xuất JSON chuẩn cấu trúc và CSV mã hóa UTF-8 BOM mở trực tiếp trên Excel/Google Sheets không lỗi font.

---

## 4. Why Macros Calculator (Nền Tảng Mã Nguồn Mở Tích Hợp)
- **Macros Calculator** là dự án mã nguồn mở chuyên sâu về theo dõi dinh dưỡng, cân nặng và calo thông minh (hỗ trợ calorie banking, dynamic macro adjustment, food library).
- Việc tích hợp qua `MacrosCalculatorClient` và `MacrosCalculatorNutritionProvider` giúp:
  - Đồng bộ tức thì chỉ số cơ thể (`age`, `sex`, `height_cm`, `activity_level`, `goal_rate_kg_per_week`).
  - Lấy trực tiếp mục tiêu năng lượng (`calorie_goal`, `protein_goal`, `carbs_goal`, `fat_goal`).
  - Tra cứu nguyên liệu trực tiếp từ cơ sở dữ liệu thực phẩm của Macros Calculator.

---

## 5. Middleware Architecture (Kiến Trúc Middleware Trung Tâm)
Middleware được xây dựng trên nền tảng **FastAPI (Python 3.10+)**, là trái tim kết nối toàn bộ luồng nghiệp vụ:
- `app/services/macros_calculator/`: Client và Provider tích hợp với Macros Calculator API.
- `app/services/nutrition_calculator.py`: Máy tính khoa học BMR, TDEE, Calorie/Macro Targets và Chấm điểm phù hợp.
- `app/services/nutrition_provider.py`: Cung cấp dữ liệu dinh dưỡng nguyên liệu (Composite Provider: Internal DB + Macros Calculator + USDA API).
- `app/services/recipe_extractor.py`: Bộ bóc tách công thức đa tầng (JSON-LD -> DOM Heuristics).
- `app/services/ai_service.py`: Tích hợp OpenAI GPT với prompt ràng buộc dữ liệu chặt chẽ và cơ chế fallback thông minh.
- `app/services/export_service.py`: Xử lý sinh file JSON và CSV UTF-8 BOM chuẩn hóa.

---

## 6. Browser Extension (Tiện Ích Mở Rộng Trình Duyệt)
- Xây dựng theo tiêu chuẩn **Chrome Manifest V3**.
- **Popup UI**: Thiết kế hiện đại (Dark mode cao cấp, Glassmorphism, Macro color cards, Circular Score Gauge).
- **Bộ điều chỉnh Serving trực quan**: Nút `[-]` và `[+]` cho phép người dùng thay đổi số lượng khẩu phần ăn (0.5x, 1x, 1.5x, 2x...), hệ thống tự động tính toán lại dinh dưỡng và mức độ phù hợp tức thì.
- **Drawer Form Profile**: Cho phép người dùng cập nhật nhanh các chỉ số sức khỏe, mức độ vận động và mục tiêu dinh dưỡng ngay trong extension.

---

## 7. User Profile & Nutrition Goals
Hồ sơ hỗ trợ đầy đủ các trường cơ bản và tùy chọn mở rộng:
- **Cơ bản**: `age` (tuổi), `sex` (`male`/`female`), `height_cm` (chiều cao), `weight_kg` (cân nặng).
- **Mức độ vận động**: 5 cấp độ (Sedentary, Lightly Active, Moderately Active, Very Active, Extra Active).
- **Mục tiêu**: 7 mục tiêu chi tiết (Giảm cân nhanh/vừa/chậm, Duy trì, Tăng cân chậm/vừa, Tăng cơ).
- **Mở rộng tùy chọn**:
  - `target_weight`: Cân nặng mục tiêu (kg).
  - `weekly_weight_change_goal`: Tốc độ thay đổi cân nặng mong muốn mỗi tuần (VD: `-0.5` kg/tuần).
  - `meal_frequency`: Số bữa ăn trong ngày (mặc định: 3 bữa).
  - `dietary_preferences`: Chế độ ăn kiêng (Eat clean, Keto, Low carb, Chay...).
  - `allergies` & `food_restrictions`: Dị ứng thực phẩm (hải sản, đậu phộng...) và kiêng kị sở thích.

---

## 8. Nutrition Calculation (Tính Toán Dinh Dưỡng Khoa Học)
Mọi công thức được tính toán hoàn toàn trong Backend:

1. **BMR (Công thức Mifflin-St Jeor)**:
   - Nam: $\text{BMR} = 10 \times \text{weight} (\text{kg}) + 6.25 \times \text{height} (\text{cm}) - 5 \times \text{age} + 5$
   - Nữ: $\text{BMR} = 10 \times \text{weight} (\text{kg}) + 6.25 \times \text{height} (\text{cm}) - 5 \times \text{age} - 161$
2. **TDEE (Tổng năng lượng tiêu hao hàng ngày)**:
   $$\text{TDEE} = \text{BMR} \times \text{Hệ số hoạt động}$$
   - **Ít vận động (Sedentary)**: Hệ số `1.2`
   - **Vận động nhẹ (Lightly Active)**: Hệ số `1.375`
   - **Vận động vừa (Moderately Active)**: Hệ số `1.55`
   - **Vận động nhiều (Very Active)**: Hệ số `1.725`
   - **Vận động rất nhiều (Extra Active)**: Hệ số `1.9`
3. **Mục tiêu Calo và Macro**:
   - **Giảm cân chậm**: Thâm hụt 250 kcal/ngày (~0.25 kg/tuần).
   - **Giảm cân vừa**: Thâm hụt 500 kcal/ngày (~0.5 kg/tuần).
   - **Giảm cân nhanh**: Thâm hụt 750 kcal/ngày (~0.75 kg/tuần).
   - **Duy trì cân nặng**: Nạp bằng TDEE.
   - **Tăng cân chậm / vừa**: Thặng dư 250 - 500 kcal/ngày.
   - **Tăng cơ**: Thặng dư 300 kcal/ngày + Protein cao ($2.0 - 2.2\text{g}/\text{kg}$ thể trọng).

---

## 9. OpenAI Integration & Constraints (Tích Hợp AI & Ràng Buộc)
- **QUY TẮC BẢO MẬT & ĐỘC LẬP**:
  - API Key chỉ lưu trong file `.env` phía backend, không để lộ trên client extension.
  - **AI TUYỆT ĐỐI KHÔNG TỰ TÍNH CALORIES/MACROS**: Toàn bộ số liệu calo, protein, carbs, fat, tỷ lệ % và điểm số đều do Backend tính sẵn và truyền vào prompt.
  - Nhiệm vụ của AI: Chuẩn hóa tên gọi nguyên liệu địa phương, diễn giải số liệu bằng tiếng Việt tự nhiên và đưa ra gợi ý thay thế/gia giảm nguyên liệu thực tế.
  - Có cơ chế **Deterministic Fallback**: Nếu không có API Key hoặc mất kết nối OpenAI, hệ thống vẫn hoạt động trơn tru 100% với lời giải thích cá nhân hóa chuẩn xác theo từng mục tiêu.

---

## 10. Personalized Compatibility (Mức Độ Phù Hợp Cá Nhân Hóa)
Được Việt hóa hoàn toàn theo 5 cấp độ khoa học:
- **86 – 100 điểm**: **Rất phù hợp** (Xanh lục `#10B981`)
- **71 – 85 điểm**: **Phù hợp** (Xanh dương `#3B82F6`)
- **51 – 70 điểm**: **Khá phù hợp** (Vàng hổ phách `#F59E0B`)
- **31 – 50 điểm**: **Ít phù hợp** (Cam `#F97316`)
- **0 – 30 điểm**: **Không phù hợp** (Đỏ `#EF4444`)

> **Tính năng cốt lõi**: Cùng một món ăn, khi User A (mục tiêu Giảm cân) và User B (mục tiêu Tăng cơ) cùng quét, hệ thống sẽ đưa ra **điểm số, tỷ lệ % calo ngày và lời giải thích AI hoàn toàn khác nhau** phù hợp với từng cá nhân!

---

## 11. Export JSON & CSV (Xuất Dữ Liệu)
- **JSON Export**: Xuất toàn bộ công thức, định lượng nguyên liệu, bảng calo/macro và đánh giá cá nhân hóa.
- **CSV Export (Chuẩn UTF-8 BOM cho Excel)**: Được mã hóa `utf-8-sig` (Byte Order Mark), mở trực tiếp trong **Microsoft Excel**, **Google Sheets**, **LibreOffice** hiển thị tiếng Việt hoàn hảo, không bị lỗi font.

---

## 12. API Architecture (Danh Sách Endpoints)

| Method | Endpoint | Mô tả |
| :--- | :--- | :--- |
| `GET` | `/health` | Kiểm tra tình trạng hoạt động của hệ thống |
| `POST` | `/api/auth/register` | Đăng ký tài khoản người dùng mới |
| `POST` | `/api/auth/login` | Đăng nhập và nhận JWT Access Token |
| `GET` | `/api/users/metadata/activity-levels` | Lấy danh mục 5 mức vận động kèm hệ số và mô tả tiếng Việt |
| `GET` | `/api/users/metadata/goals` | Lấy danh mục mục tiêu dinh dưỡng kèm giải thích |
| `GET` | `/api/users/me/profile` | Lấy hồ sơ cá nhân của người dùng hiện tại |
| `PUT` | `/api/users/me/profile` | Cập nhật hồ sơ cá nhân và tự động tính lại mục tiêu |
| `POST` | `/api/users/sync-macros-calculator` | Đồng bộ hồ sơ & mục tiêu dinh dưỡng từ Macros Calculator |
| `GET` | `/api/users/me/nutrition-profile` | Lấy các chỉ số BMR, TDEE và mục tiêu Macro |
| `POST` | `/api/recipes/analyze` | Phân tích công thức món ăn & sinh phân tích cá nhân hóa |
| `GET` | `/api/recipes/me` | Lấy lịch sử các món ăn đã được phân tích |
| `GET` | `/api/recipes/{id}/export?format=json\|csv` | Xuất dữ liệu công thức và đánh giá cá nhân |

---

## 13. Installation & Setup (Hướng Dẫn Cài Đặt)

### Bước 1: Cài đặt và Chạy Backend
```bash
cd backend
python -m venv venv
# Windows:
.\venv\Scripts\activate
# Linux/macOS:
source venv/bin/activate

pip install -r requirements.txt
```

### Bước 2: Cấu hình biến môi trường
Tạo file `.env` trong thư mục `backend/`:
```env
PROJECT_NAME="AI Personalized Nutrition & Recipe Assistant"
API_V1_STR="/api"
SECRET_KEY="your-super-secret-jwt-key"
DATABASE_URL="sqlite:///./nutrition_assistant.db"

# Macros Calculator Open-Source Backend
MACROS_CALCULATOR_BASE_URL="http://localhost:8001/api"
MACROS_CALCULATOR_TOKEN=""

# (Tùy chọn) OpenAI API Key để sinh nhận xét AI trực tiếp
OPENAI_API_KEY="sk-..."
AI_MODEL="gpt-4o-mini"
```

### Bước 3: Khởi chạy máy chủ Backend
```bash
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```
Swagger UI tài liệu API: `http://localhost:8000/docs`.

### Bước 4: Cài đặt Chrome Extension
1. Mở Chrome/Brave/Edge, truy cập `chrome://extensions/`.
2. Bật chế độ **Developer mode**.
3. Bấm **Load unpacked** và chọn thư mục `extension/`.
4. Tiện ích `AI Nutrition` sẽ xuất hiện trên thanh công cụ.

---

## 14. Testing & Verification (Kiểm Thử Tự Động)

Chạy toàn bộ test suite kiểm tra tự động:
```bash
python -m pytest tests/ -v
```

Bộ kiểm thử bao gồm:
- ✅ `test_macros_calculator_integration.py`: Kiểm thử Client Macros Calculator, age/goal mapping, Nutrition Provider và API đồng bộ `/api/users/sync-macros-calculator`.
- ✅ `test_personalization_comparison.py`: Kiểm thử so sánh chéo cá nhân hóa trên dataset 60 Users x 60 Recipes (User Giảm Cân vs User Tăng Cơ).
- ✅ `test_recipe_analysis.py`: Kiểm thử trích xuất Schema.org, tính toán định lượng và kiểm tra 5 cấp độ tiếng Việt.
- ✅ `test_export.py`: Kiểm tra sinh file JSON đúng cấu trúc và file CSV có mã UTF-8 BOM cho Excel.
- ✅ `test_nutrition_calculator.py`: Kiểm thử công thức Mifflin-St Jeor và 5 mức hoạt động.
- ✅ `test_auth_and_profile.py`: Kiểm thử luồng đăng ký, đăng nhập và cập nhật hồ sơ người dùng.
