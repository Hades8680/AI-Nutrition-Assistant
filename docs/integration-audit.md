# Báo Cáo Phân Tích Tích Hợp (Integration Audit Report)
## Hệ Thống HealthLog & Mealie cho AI Nutrition Middleware

---

## 1. Tổng Quan Kiến Trúc & Vai Trò Các Hệ Thống

| Hệ Thống | Công Nghệ Chính | Vai Trò Trong Dự Án | Port Mặc Định |
| :--- | :--- | :--- | :--- |
| **HealthLog** | Next.js (App Router), TypeScript, Prisma ORM, PostgreSQL | **Source of User Health Profile**: Cung cấp chiều cao, ngày sinh/tuổi, giới tính, cân nặng đo lường. | `3000` |
| **Mealie** | FastAPI (Python 3.10+), SQLAlchemy, SQLite / PostgreSQL, Vue.js | **Source of Recipe & Ingredients**: Lưu trữ và truy xuất công thức nấu ăn, định lượng nguyên liệu, hướng dẫn. | `9000` (hoặc `9091` khi chạy Docker) |
| **AI Nutrition Middleware** *(Project Chính)* | FastAPI, Pydantic v2, SQLite / PostgreSQL | **Integration & AI Middleware Layer**: Đứng giữa tiếp nhận yêu cầu từ Extension, gọi HealthLog & Mealie API, tính toán dinh dưỡng tất định, gọi OpenAI sinh nhận xét tiếng Việt, export JSON/CSV. | `8000` |
| **Chrome Extension** | Manifest V3, HTML5, Vanilla CSS, JS | **User-Facing Interface**: Tự động nhận diện công thức trên website, hiển thị UI tiếng Việt, tương tác chỉnh khẩu phần (serving), gọi Middleware API. | Trình duyệt Chrome |

---

## 2. Phân Tích Chi Tiết: HealthLog (User Health Profile Source)

### 2.1. Kiến Trúc & Cách Vận Hành
- **Frontend & Backend**: Fullstack Next.js App Router viết bằng TypeScript.
- **Database Layer**: Prisma ORM kết nối cơ sở dữ liệu PostgreSQL.
- **Cơ chế chạy Local**:
  - Node.js / pnpm: `pnpm install` -> `pnpm prisma migrate dev` -> `pnpm dev` (chạy trên port `3000`).
  - Docker Compose: Chạy qua `docker-compose.yml` định nghĩa service web app và postgres.

### 2.2. Cơ Chế Authentication & API Token
- Hỗ trợ Bearer Token (`Authorization: Bearer hlk_<hex_token>`) thông qua module xác thực `src/lib/auth/bearer.ts` và API Tokens (`/api/tokens`).
- Hỗ trợ Session Cookie đối với người dùng đăng nhập trên giao diện web.
- Middleware sẽ sử dụng `HEALTHLOG_API_TOKEN` hoặc forward Bearer token để gọi API của HealthLog.

### 2.3. Các Endpoint API Liên Quan
- **`GET /api/user/profile`**:
  - Trả về thông tin cá nhân: `username`, `displayName`, `email`, `dateOfBirth` (ISO string), `gender` (`MALE` | `FEMALE` | `OTHER` | `null`), `heightCm` (Float | `null`), `timezone`.
- **`GET /api/measurements`**:
  - Truy vấn lịch sử đo lường với query parameter `type=WEIGHT`.
  - Trả về danh sách cân nặng theo thời gian kèm `value` (kg), `recordedAt`. Lấy bản ghi mới nhất làm cân nặng hiện tại (`weight_kg`).
- **`GET /api/tokens`**:
  - Danh sách token quản lý của user.

### 2.4. Khả Năng Cung Cấp Dữ Liệu & Chiến Lược Mapping (`HealthProfileAdapter`)
Theo nguyên tắc **"Không tự bịa - Không tự suy diễn"**:

| Trường Yêu Cầu | Tồn Tại Trong HealthLog? | Cách Xử Lý / Mapping |
| :--- | :---: | :--- |
| `age` | **Có** | Tính toán chính xác từ trường `dateOfBirth` của user. Nếu `dateOfBirth` null -> trả về `null` (đánh dấu `missing`). |
| `sex` | **Có** | Lấy từ `gender`: `"MALE"` -> `"male"`, `"FEMALE"` -> `"female"`, `"OTHER"` -> `"other"`. Nếu null -> trả về `null`. |
| `height_cm` | **Có** | Lấy trực tiếp từ `heightCm`. Nếu null -> trả về `null`. |
| `weight_kg` | **Có** | Lấy từ bản ghi gần nhất của `Measurement` có type `WEIGHT`. Nếu chưa có -> trả về `null`. |
| `activity_level` | **Không** | HealthLog không có trường cấu hình hệ số vận động tĩnh cho dinh dưỡng -> trả về `null` (đánh dấu `missing: ["activity_level"]`). Middleware cho phép user bổ sung qua UI Profile Drawer. |
| `goal` | **Không** | HealthLog không lưu mục tiêu dinh dưỡng cá nhân (`weight_loss`, `maintenance`, `muscle_gain`) -> trả về `null` (đánh dấu `missing: ["goal"]`). |

#### Cấu Trúc Normalized User Profile trả về bởi `HealthProfileAdapter`:
```json
{
  "user_id": "cuid_healthlog_123",
  "username": "lequang",
  "age": 22,
  "sex": "male",
  "height_cm": 175.0,
  "weight_kg": 74.0,
  "activity_level": null,
  "goal": null,
  "missing_fields": ["activity_level", "goal"]
}
```

---

## 3. Phân Tích Chi Tiết: Mealie (Recipe & Ingredients Source)

### 3.1. Kiến Trúc & Cách Vận Hành
- **Backend**: FastAPI (Python 3.10+), SQLAlchemy, Pydantic, Alembic migrations.
- **Frontend**: Single Page Application (Vue.js / Vite).
- **Database Layer**: SQLite (mặc định cho local) hoặc PostgreSQL.
- **Cơ chế chạy Local**:
  - Chạy backend qua Uvicorn hoặc Docker (`docker/docker-compose.yml` expose port `9091:9000`).

### 3.2. Cơ Chế Authentication & API Token
- Hỗ trợ OAuth2 Password Bearer (`POST /api/auth/token`).
- Hỗ trợ API Tokens dài hạn tạo từ User Settings (`/api/users/api-tokens`), gửi qua Header: `Authorization: Bearer <mealie_api_token>`.

### 3.3. Các Endpoint API Liên Quan
- **`GET /api/recipes`**: Tìm kiếm / phân trang danh sách recipe (`query`, `page`, `perPage`).
- **`GET /api/recipes/{slug_or_id}`**: Lấy chi tiết một recipe theo ID hoặc slug.
- **`POST /api/recipes/create-by-url`**: Nhận JSON `{ "url": "https://..." }`, Mealie tự động scrape và lưu trữ recipe vào hệ thống, trả về `recipe_id` hoặc slug.
- **`POST /api/recipes`**: Tạo mới recipe thủ công qua body schema `CreateRecipe`.

### 3.4. Dữ Liệu Trích Xuất & Chiến Lược Mapping (`MealieAdapter`)

Mealie cung cấp đầy đủ thông tin định lượng nguyên liệu:
- `name`: Tên món ăn.
- `slug` & `id`: Định danh duy nhất.
- `recipeYield`: Số lượng khẩu phần (ví dụ: `"4 servings"` -> chuẩn hóa thành `servings: 4`).
- `recipeIngredient`: Danh sách nguyên liệu chi tiết:
  - `note`: Chuỗi gốc (ví dụ: `"200g chicken breast"`).
  - `quantity`: Số lượng định lượng (ví dụ: `200`).
  - `unit`: Đơn vị (ví dụ: `"g"`, `"ml"`, `"tbsp"`).
  - `food`: Tên thực phẩm chuẩn hóa (ví dụ: `"chicken breast"`).
- `recipeInstructions`: Danh sách các bước chế biến.
- `nutrition`: Thông tin dinh dưỡng có sẵn (nếu website nguồn có khai báo).

#### Interface Thống Nhất Của `MealieAdapter`:
```python
class MealieAdapter:
    async def get_recipe(self, recipe_id: str) -> NormalizedRecipe: ...
    async def get_recipe_by_url(self, url: str) -> Optional[NormalizedRecipe]: ...
    async def search_recipes(self, query: str) -> List[NormalizedRecipeSummary]: ...
    async def import_recipe_from_url(self, url: str) -> NormalizedRecipe: ...
    async def get_ingredients(self, recipe_id: str) -> List[NormalizedIngredient]: ...
```

---

## 4. Kiến Trúc AI Nutrition Middleware (Project Của Tôi)

### 4.1. Sơ Đồ Luồng Dữ Liệu Toàn Trình (End-to-End Data Flow)

```text
 ┌────────────────────────┐
 │       HealthLog        │  (User Biometrics: age, sex, height, weight)
 └───────────┬────────────┘
             │ GET /api/user/profile & /api/measurements
             ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                       AI NUTRITION MIDDLEWARE                           │
│                                                                         │
│  ┌────────────────────────┐  ┌───────────────────────────────────────┐  │
│  │   HealthLogClient      │  │           MealieClient                │  │
│  │   HealthProfileAdapter │  │           MealieAdapter               │  │
│  └───────────┬────────────┘  └───────────────────▲───────────────────┘  │
│              │ (Normalized User Profile)         │ (Normalized Recipe)   │
│              ▼                                   │                       │
│  ┌────────────────────────┐  ┌───────────────────┴───────────────────┐  │
│  │  Nutrition Calculator  │  │         Nutrition Provider            │  │
│  │  - BMR (Mifflin-St)    │  │  - Internal DB (USDA FoodData)        │  │
│  │  - TDEE (Katch/Mifflin)│  │  - External Nutrition API             │  │
│  │  - Macro Targets       │  │  - Deterministic Macro Sum            │  │
│  └───────────┬────────────┘  └───────────────────┬───────────────────┘  │
│              │                                   │                      │
│              ▼                                   ▼                      │
│  ┌───────────────────────────────────────────────────────────────────┐  │
│  │                   Personalization Engine                          │  │
│  │  - Deterministic Compatibility Score (0 - 100)                     │  │
│  │  - 5 Cấp độ: Không / Ít / Khá / Phù hợp / Rất phù hợp             │  │
│  └───────────────────────────────────┬───────────────────────────────┘  │
│                                      │ (Safe minimal payload)           │
│                                      ▼                                  │
│  ┌───────────────────────────────────────────────────────────────────┐  │
│  │                         AI Service (OpenAI)                       │  │
│  │  - Nhận định dinh dưỡng & Lời khuyên điều chỉnh (Tiếng Việt)      │  │
│  │  - Không tự tính số liệu, phòng chống Prompt Injection           │  │
│  └───────────────────────────────────┬───────────────────────────────┘  │
│                                      │                                  │
│  ┌───────────────────────────────────┴───────────────────────────────┐  │
│  │                 Export Service & History Store                    │  │
│  │  - Xuất JSON chi tiết & CSV UTF-8 BOM tiếng Việt                  │  │
│  │  - Lưu lịch sử phân tích vào UserRecipeHistory                    │  │
│  └───────────────────────────────────┬───────────────────────────────┘  │
└──────────────────────────────────────┼──────────────────────────────────┘
                                       │ REST API (JSON)
                                       ▼
                             ┌───────────────────┐
                             │ Chrome Extension  │
                             │ (Manifest V3 UI)  │
                             └─────────┬─────────┘
                                       │ Scrape / DOM fallback
                                       ▼
                             ┌───────────────────┐
                             │  Recipe Websites  │
                             └───────────────────┘
```

---

## 5. API Contracts Của Middleware (`/api/*`)

### 5.1. User & Health Profile
- `POST /api/auth/login`: Xác thực và trả về JWT Bearer Token cho Extension.
- `GET /api/users/me`: Trả về thông tin tài khoản user.
- `GET /api/users/me/profile`: Gọi qua `HealthLogClient` -> `HealthProfileAdapter` trả về `NormalizedUserProfile`.
- `PUT /api/users/me/profile`: Cập nhật/bổ sung các trường còn thiếu (`activity_level`, `goal`).
- `GET /api/users/me/nutrition-profile`: Trả về BMR, TDEE, Calorie/Macro Targets đã tính toán khoa học.

### 5.2. Recipe Analysis & Personalization
- `POST /api/recipes/analyze`:
  - **Input**:
    ```json
    {
      "recipe_id": "optional-mealie-id",
      "url": "https://example.com/recipe/chicken-pasta",
      "title": "Chicken Pasta",
      "servings": 1.0,
      "ingredients": [
        "200g chicken breast",
        "100g pasta",
        "1 tbsp olive oil"
      ],
      "instructions": ["Boil pasta", "Cook chicken", "Mix together"]
    }
    ```
  - **Output**:
    ```json
    {
      "recipe": {
        "title": "Chicken Pasta",
        "servings": 1.0,
        "ingredients": [...]
      },
      "nutrition": {
        "calories": 550,
        "protein_g": 42.0,
        "carbs_g": 31.0,
        "fat_g": 22.0
      },
      "user_target": {
        "calories": 2300,
        "protein_g": 160.0,
        "goal": "weight_loss"
      },
      "compatibility": {
        "score": 84,
        "rating_level": "Phù hợp",
        "rating_key": "suitable",
        "calorie_percentage": 23.9,
        "protein_percentage": 26.25,
        "carb_percentage": 13.5,
        "fat_percentage": 30.5
      },
      "ai_recommendation": {
        "summary": "Món ăn này rất phù hợp với mục tiêu giảm cân của bạn nhờ hàm lượng protein dồi dào và lượng calo hợp lý cho một bữa chính.",
        "tips": [
          "Có thể giảm 1/2 muỗng dầu olive để giảm thêm ~60 kcal chất béo.",
          "Bổ sung thêm 100g bông cải xanh luộc để tăng chất xơ và cảm giác no lâu."
        ]
      }
    }
    ```

### 5.3. User Recipe History & Export
- `GET /api/users/me/recipes`: Lịch sử các món ăn đã phân tích của người dùng.
- `POST /api/export/json`: Xuất payload phân tích thành file JSON tải về.
- `POST /api/export/csv`: Xuất báo cáo dinh dưỡng dạng bảng CSV định dạng `UTF-8 BOM` (tương thích 100% tiếng Việt trên Microsoft Excel).

---

## 6. Các Vấn Đề Cần Giải Quyết Khi Tích Hợp & Biện Pháp

1. **Khuyết thiếu dữ liệu sinh trắc học từ HealthLog**:
   - *Vấn đề*: HealthLog chỉ lưu dateOfBirth, gender, heightCm và bảng measurement cho weight; không có mục tiêu dinh dưỡng (`goal`) hay mức độ vận động (`activity_level`).
   - *Giải pháp*: `HealthProfileAdapter` trả về `missing_fields: ["activity_level", "goal"]`. Middleware cung cấp endpoint lưu trữ bổ sung an toàn trong SQLite/DB nội bộ, cho phép người dùng cấu hình trực tiếp từ Extension UI Drawer.

2. **Dịch vụ Mealie hoặc HealthLog tạm thời offline**:
   - *Vấn đề*: Mạng chập chờn hoặc service local chưa bật.
   - *Giải pháp*: Có cơ chế Fallback rõ ràng. Nếu Mealie offline -> Extension tự trích xuất DOM/JSON-LD từ website và gửi thẳng vào Middleware. Nếu HealthLog offline -> sử dụng cache profile hoặc cho phép nhập nhanh trên Extension.

3. **An toàn & Bảo mật Dữ liệu (Privacy & Prompt Injection)**:
   - *Vấn đề*: Website công thức có thể chứa mã độc hại hoặc prompt injection (ví dụ: text trong nguyên liệu cố tình bảo AI bỏ qua hệ thống).
   - *Giải pháp*: Coi nội dung công thức 100% là **DATA**, đưa vào khung JSON thuần túy trong User prompt. Toàn bộ số liệu Calo/Macro do thuật toán tất định tính toán, AI chỉ nhận số đã tính để viết nhận xét, ngăn chặn hoàn toàn ảo giác (hallucination) và injection.
   - *Privacy*: Tuyệt đối không gửi thông tin nhạy cảm (email, password, địa chỉ IP, token) sang OpenAI.

4. **Tiếng Việt & Trải Nghiệm Người Dùng (Localization)**:
   - Thay thế toàn bộ thuật ngữ tiếng Anh bằng nhãn tiếng Việt chuẩn: *"Mức độ phù hợp với bạn"*, *"Rất phù hợp"*, *"Phù hợp"*, *"Khá phù hợp"*, *"Ít phù hợp"*, *"Không phù hợp"*.
   - Đảm bảo file CSV xuất ra có `UTF-8 BOM` (`\ufeff`) để mở trực tiếp trên Excel không bị lỗi font tiếng Việt.

---

## 7. Kế Hoạch Triển Khai (Phase 1 -> 5 Đã Hoàn Thành)

- [x] **Phase 1**: Audit chi tiết cấu trúc, database, auth và API của **HealthLog**.
- [x] **Phase 2**: Audit chi tiết cấu trúc, routing, schema và API của **Mealie**.
- [x] **Phase 3**: Xác định rõ ràng API Contract giữa HealthLog -> Middleware, Mealie -> Middleware, và Middleware -> Chrome Extension.
- [x] **Phase 4**: Đề xuất kiến trúc module hóa (`HealthProfileAdapter`, `MealieAdapter`, `NutritionCalculator`, `AIService`, `ExportService`).
- [x] **Phase 5**: Báo cáo tổng hợp được lưu tại `docs/integration-audit.md`.
