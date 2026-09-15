# BÁO CÁO MIGRATION TOÀN DIỆN: CHUYỂN ĐỔI SANG MACROS CALCULATOR

> **Ngày thực hiện**: 2026-09-02  
> **Đơn vị / Dự án**: AI Nutrition Assistant (Chrome Extension + AI Personalization Middleware)  
> **Nền tảng mã nguồn mở thay thế (Open-Source Foundation)**: [Macros-Calculator (by Abdulla1x)](https://github.com/Abdulla1x/Macros-Calculator)  

---

## 1. TỔNG QUAN VÀ MỤC TIÊU KIẾN TRÚC MỚI

### 1.1. Mục tiêu cốt lõi
1. **Loại bỏ hoàn toàn** các phụ thuộc vào **HealthLog** và **Mealie** (bao gồm server local, DB, API, tokens, biến môi trường và adapter modules).
2. **Kế thừa và tích hợp nền tảng mã nguồn mở Macros Calculator** làm nguồn dữ liệu chuẩn duy nhất (Single Source of Truth) cho:
   - Hồ sơ người dùng (User Profile & Biometrics: tuổi, giới tính, chiều cao, cân nặng, mức độ vận động).
   - Mục tiêu dinh dưỡng & thể hình (Nutrition Goals, TDEE, Calorie/Macro Targets: Protein, Carbs, Fat).
   - Thư viện thực phẩm và nhật ký bữa ăn (Food Data & Meal Logs).
3. **Trọng tâm phát triển**: **Chrome Extension Manifest V3** là sản phẩm chính do nhóm tự phát triển, đóng vai trò trợ lý dinh dưỡng thông minh khi duyệt web:
   - Nhận diện công thức món ăn trực tiếp từ website (`JSON-LD / Schema.org` -> `Microdata` -> `DOM Heuristic` -> `AI Fallback`).
   - Chuẩn hóa nguyên liệu và tính toán dinh dưỡng tất định (Deterministic Nutrition Calculation).
   - Đánh giá mức độ tương thích cá nhân hóa (Compatibility Score 0–100 với 5 cấp độ tiếng Việt).
   - Tạo giải thích & khuyến nghị dinh dưỡng thông minh qua OpenAI (sau khi đã tính toán xong số liệu).
   - Xuất dữ liệu đa định dạng (JSON & CSV UTF-8 with BOM).

---

## 2. AUDIT KIẾN TRÚC CŨ & CÁC PHỤ THUỘC CẦN LOẠI BỎ

### 2.1. Kiến trúc cũ (Deprecated Architecture)
```
  HealthLog (Next.js/Prisma)       Mealie (Recipe Manager)
              │                               │
              ▼                               ▼
    [HealthLogClient]                  [MealieClient]
              └───────────────┬───────────────┘
                              ▼
                  AI Nutrition Middleware (FastAPI)
                              │
                    OpenAI GPT / Nutrition
                              │
                              ▼
                       Chrome Extension
```

### 2.2. Danh sách References & Phụ thuộc HealthLog / Mealie trong Project

| Loại phụ thuộc | Tên / Đường dẫn file | Nội dung & Tình trạng | Kế hoạch xử lý |
| :--- | :--- | :--- | :--- |
| **Thư mục Integration** | `backend/app/services/healthlog/` | Toàn bộ Client, Service, Mapper, Models của HealthLog | **Xóa bỏ hoàn toàn** |
| **Thư mục Integration** | `backend/app/services/mealie/` | Toàn bộ Client, Service, Mapper, Models của Mealie | **Xóa bỏ hoàn toàn** |
| **API Endpoints** | `backend/app/api/recipes.py` | Sử dụng `mealie_slug`, `mealie_service.fetch_and_extract_recipe` | **Loại bỏ Mealie param**, chỉ trích xuất trực tiếp từ web |
| **API Endpoints** | `backend/app/api/users.py` | Import / Sync gián tiếp từ HealthLog profile | **Refactor** sang `MacrosCalculatorClient` |
| **Schemas** | `backend/app/schemas/recipe.py` | Field `mealie_slug: Optional[str]` | **Xóa bỏ field `mealie_slug`** |
| **Root Repositories** | `HealthLog/`, `Mealie/` | Source code clone ngoài thư mục `AI-Nutrition-Assistant` | **Không sử dụng / Cô lập hoàn toàn** |
| **Biến môi trường** | `HEALTHLOG_BASE_URL`, `MEALIE_BASE_URL`, `HEALTHLOG_API_TOKEN`, `MEALIE_API_TOKEN` | Cấu hình kết nối cũ | **Loại bỏ / Thay bằng `MACROS_CALCULATOR_BASE_URL`** |
| **Tài liệu** | `README.md`, `docs/integration-audit.md` | Tài liệu mô tả HealthLog & Mealie | **Cập nhật toàn diện sang kiến trúc mới** |

---

## 3. THIẾT KẾ KIẾN TRÚC MỚI (TARGET ARCHITECTURE)

```
                    MACROS CALCULATOR
               ┌──────────────────────┐
               │                      │
               │ User Profile         │
               │ Goals (Cut/Bulk/Maint│
               │ Weight & Biometrics  │
               │ Daily Calories       │
               │ Protein/Carbs/Fat    │
               │ Food & Meal Data     │
               └──────────┬───────────┘
                          │
                          │ REST API (Bearer JWT / Session)
                          ▼
               ┌──────────────────────┐
               │  CHROME EXTENSION    │
               │                      │
               │ Recipe Detection     │
               │ Ingredient Extract   │
               │ AI Normalization     │
               │ Nutrition Analysis   │
               │ Personal Compat (0-100)
               │ AI Recommendations   │
               │ Export JSON & CSV    │
               └──────────┬───────────┘
                          │
                          ▼
                    RECIPE WEBSITE
          (Cookpad, AllRecipes, BBC Food...)
```

---

## 4. TỔNG HỢP TÍNH NĂNG (FEATURE MATRIX)

| Phân hệ | Tính năng cần loại bỏ (Remove) | Tính năng giữ lại & Nâng cấp (Preserve) | Tính năng mới bổ sung (Add) |
| :--- | :--- | :--- | :--- |
| **User Profile & Auth** | - HealthLog client/models<br>- Phụ thuộc cookie session HealthLog | - Xác thực JWT an toàn<br>- Cache User Profile<br>- Metadata 5 Activity Levels & Goals | - `MacrosCalculatorClient`<br>- Đồng bộ profile, goals, macro targets từ Macros Calculator<br>- Fallback đánh dấu `missing` trường thiếu |
| **Recipe Extraction** | - Mealie slug parsing<br>- Mealie API import | - `extractJsonLdRecipe()`<br>- `extractDomRecipe()`<br>- `parse_ingredient_line()` | - Multi-layer Recipe Pipeline: JSON-LD -> Microdata -> Heuristic DOM -> AI Fallback |
| **Nutrition Data** | - Mealie nutrition parsing | - `USDANutritionProvider`<br>- Bảng thực phẩm chuẩn hóa nội bộ | - `MacrosCalculatorNutritionProvider`<br>- `CompositeNutritionProvider` (Macros Calculator lookup -> USDA fallback) |
| **Personalization Engine**| - Tự tính BMI/BMR trùng lặp nếu Macros Calc đã có | - Thuật toán tính điểm 0–100 tất định<br>- Công thức Mifflin-St Jeor dự phòng | - Hiển thị 5 mức độ phù hợp tiếng Việt chuẩn: *Không phù hợp, Ít phù hợp, Khá phù hợp, Phù hợp, Rất phù hợp* |
| **AI Integration** | - Gửi toàn bộ trang HTML thừa sang OpenAI | - `AIService` (OpenAI GPT-4o-mini)<br>- Diễn giải dinh dưỡng & gợi ý điều chỉnh | - AI Ingredient Normalization JSON format chuẩn<br>- AI Explanation chỉ nhận structured data đã tính |
| **Export Service** | - Không có | - Export JSON chuẩn cấu trúc<br>- Export CSV chuẩn UTF-8 BOM | - Fix lỗi download & kiểm tra tính tương thích Microsoft Excel, Google Sheets |
| **Extension UI** | - Tiếng Anh rời rạc | - Mini-dashboard panel gọn gàng<br>- Điều chỉnh khẩu phân (serving scale) | - 100% Việt hóa giao diện: "MỨC ĐỘ PHÙ HỢP VỚI BẠN", "HỒ SƠ CỦA BẠN", "AI GỢI Ý" |

---

## 5. KẾ HOẠCH MIGRATION THEO TỪNG BƯỚC (STEP-BY-STEP PLAN)

### Bước 1: Audit & Khóa phụ thuộc cũ (Hoàn tất)
- Tạo tài liệu audit `docs/migration-to-macros-calculator.md` và `docs/macros-calculator-integration.md`.

### Bước 2: Tích hợp `MacrosCalculatorClient`
- Xây dựng `MacrosCalculatorClient` trong `backend/app/services/macros_calculator/` hỗ trợ: `login()`, `getCurrentUser()`, `getUserProfile()`, `getNutritionTargets()`, `getMeals()`, `getFoods()`, `searchFoods()`.
- Xây dựng Provider dinh dưỡng `MacrosCalculatorProvider`.

### Bước 3: Loại bỏ HealthLog & Mealie Modules
- Xóa `backend/app/services/healthlog/` và `backend/app/services/mealie/`.
- Cập nhật `backend/app/api/recipes.py` và `backend/app/schemas/recipe.py` để loại bỏ `mealie_slug`.

### Bước 4: Hoàn thiện Pipeline Recipe & AI Extraction
- Đảm bảo pipeline hoạt động độc lập trên Extension: JSON-LD -> DOM Heuristics -> Backend AI normalizer.
- OpenAI chỉ đóng vai trò: (1) Extraction Fallback, (2) Ingredient Normalizer, (3) Diễn giải nhận xét tiếng Việt.

### Bước 5: Kiểm thử và Dữ liệu Synthetic
- Tạo bộ dữ liệu `tests/data/users.json` (50–100 profile mẫu) và `tests/data/recipes.json` (50–100 công thức).
- Viết test case so sánh chéo đa người dùng (User A Giảm Cân vs User B Tăng Cơ).
- Kiểm tra xuất JSON và CSV UTF-8 BOM.

### Bước 6: Cập nhật README và Tài liệu Thuyết minh
- Hoàn thiện tài liệu kiến trúc, luồng hoạt động và thuyết minh đóng góp đề tài.
