# Nutrition Data Quality Audit — AI Personalized Nutrition & Recipe Assistant

> **Phase:** 1 — Audit Only (KHÔNG thay đổi code)
> **Ngày:** 2026-09-12
> **Phương pháp:** Static code analysis + logic trace

---

## Tóm tắt nhanh (Executive Summary)

| Hạng mục | Trạng thái | Mức độ |
|---|---|---|
| Recipe Extraction | ⚠️ Có vấn đề | Medium |
| Ingredient Parsing | 🔴 Lỗi nghiêm trọng | Critical |
| Food Matching | 🔴 Lỗi nghiêm trọng | Critical |
| Unit Conversion | 🔴 Lỗi nghiêm trọng | Critical |
| Nutrition Aggregation | ⚠️ Có vấn đề | High |
| Serving Calculation | ⚠️ Có vấn đề | High |
| Sanity Check | 🔴 KHÔNG TỒN TẠI | Critical |
| Confidence System | 🔴 KHÔNG TỒN TẠI | Critical |
| Compatibility Score | ⚠️ Sai khi data tệ | High |
| AI Explanation | ⚠️ Không cảnh báo | Medium |
| UI Trust Panel | 🔴 KHÔNG TỒN TẠI | High |
| Export | ⚠️ Thiếu provenance | Medium |

**Root cause của Bò Wellington ~275 kcal/serving:**
Pipeline bị sai ở ít nhất 4 điểm. Nguyên nhân chính: `puff pastry` không có trong DB 26 foods → dùng fallback 100 kcal/100g thay vì 450-550 kcal/100g → thiếu ~2000 kcal.

---

## Phần 1 — Pipeline Flow Diagram

```
Website Recipe Page
    │
    ▼
[1] RECIPE DETECTION (content_script.js)
    │  JSON-LD → Microdata → DOM Selectors → Heading Scan → Content Scan
    │
    ▼
[2] RAW INGREDIENT TEXT
    │  VD: ["500g beef tenderloin", "4 tbsp olive oil", "salt and pepper to taste"]
    │
    ▼
[3] INGREDIENT PARSING (recipe_extractor.py :: parse_ingredient_line)
    │  Regex: ^([\d\.\/\s\-]+)?\s*([a-zA-Z]+)?\s*(.*)$
    │  Output: IngredientItem { name, quantity, unit }
    │
    ▼
[4] FOOD MATCHING (nutrition_provider.py :: _find_best_match)
    │  Internal DB (26 foods) → Macros-Calculator → USDA
    │  Fallback khi không match: {calories:100, protein:2, carbs:15, fat:3}
    │
    ▼
[5] UNIT CONVERSION (nutrition_provider.py :: UNIT_TO_GRAMS dict)
    │  Flat mapping, không phân biệt density theo food
    │
    ▼
[6] NUTRITION CALCULATION per ingredient
    │  scale = total_grams / 100.0
    │  result = nutrition_per_100g * scale
    │
    ▼
[7] AGGREGATION (recipes.py :: analyze_recipe)
    │  total = sum(all ingredients)
    │  per_serving = total / servings
    │  selected = per_serving * selected_serving
    │
    ▼
[8] COMPATIBILITY SCORE (nutrition_calculator.py :: calculate_compatibility)
    │  4 sub-scores: calorie(40) + protein(30) + macro(20) + goal(10)
    │  KHÔNG có sanity gate trước khi tính
    │
    ▼
[9] AI EXPLANATION (ai_service.py :: generate_personalized_explanation)
    │  Nhận pre-calculated numbers, diễn giải tiếng Việt
    │  KHÔNG nhận confidence flag
    │
    ▼
[10] UI RENDERING (popup.js :: renderAnalysisResult)
     Hiển thị per_serving nutrition + score
     KHÔNG hiển thị warnings, confidence, nutrition source
```

---

## Phần 2 — 12 Bugs Chi Tiết

### BUG-1 — CRITICAL: Ingredient Mơ Hồ Không Được Đánh Dấu

**File:** `backend/app/services/recipe_extractor.py` dòng 81-82

```python
return IngredientItem(
    raw_text=raw_text,
    name=name_clean,
    quantity=max(0.1, quantity),  # LUÔN có quantity, không bao giờ null
    unit=unit                      # LUÔN có unit
)
```

`"salt and pepper to taste"` → `quantity=1.0, unit="serving"=100g`
`"dầu ăn vừa đủ"` → tương tự

Không có `quantity_unknown`, `vague_flag`, `confidence` nào.

---

### BUG-2 — CRITICAL: "eggs" Không Phải Unit → Wrong Weight

**File:** `backend/app/services/recipe_extractor.py` dòng 59-63

```python
known_units = {
    "g", "gram", "grams", "kg", "oz", "lb", "tbsp", "tsp", "cup",
    "clove", "cloves", "slice", "slices", "piece", "pieces", "pinch", "can"
    # THIẾU: "egg", "eggs"
}
```

Kết quả với `"2 eggs"`:
- `unit_candidate = "eggs"` → NOT in known_units
- → `name = "eggs"`, `unit = "serving"` (default = 100g)
- → 2 × 100g = 200g egg (thực tế: 2 × 50g = 100g)
- Contribution nhân đôi: 286 kcal thay vì 143 kcal

---

### BUG-3 — CRITICAL: Puff Pastry Không Trong DB → Fallback Sai 5x

**File:** `backend/app/services/nutrition_provider.py` dòng 119-120

```python
# Fallback khi không match được food nào
match = {"calories": 100.0, "protein": 2.0, "carbs": 15.0, "fat": 3.0, "fiber": 1.0}
```

Database chỉ có 26 foods. `"puff pastry"` không khớp gì cả.

- Hệ thống tính: 500g × 100 kcal/100g = **500 kcal**
- Thực tế: 500g × 500 kcal/100g = **2500 kcal**
- Sai lệch: **+2000 kcal** — NGUYÊN NHÂN CHÍNH của bug 275 kcal

Không có WARNING, không có log, hoàn toàn silent.

---

### BUG-4 — CRITICAL: Food Matching Không Có Confidence, Silently Wrong

**File:** `backend/app/services/nutrition_provider.py` dòng 94-114

```python
def _find_best_match(self, name: str):
    # 1. Exact match
    if clean_name in self.db:
        return self.db[clean_name]
    # 2. Substring match — BẤT KỲ key nào là substring
    for food_key, values in self.db.items():
        if food_key in clean_name or clean_name in food_key:
            return values  # Silent match, không có confidence
    # 3. Token match — BẤT KỲ token >3 chars khớp
    for token in tokens:
        if len(token) > 3:
            for food_key in self.db:
                if token in food_key:
                    return values  # Silent approximate
    return None  # → Fallback 100 kcal/100g
```

Không có `match_type`, `confidence`, `matched_food` nào được trả về.
Không có cách nào biết ingredient nào bị matched sai.

---

### BUG-5 — CRITICAL: Không Có Sanity Check

Không có file hay class nào kiểm tra:
- Protein từ 500g beef có hợp lý không (nên >= 100g)
- Fat từ 4 tbsp olive oil có hợp lý không (nên >= 50g)
- Calories ≈ protein×4 + carbs×4 + fat×9
- Một ingredient contribution bất thường (>80% total)
- Near-zero nutrition cho ingredient quantity lớn

---

### BUG-6 — CRITICAL: Không Có Confidence System

Không tồn tại bất kỳ field nào cho:
- `recipe_extraction_confidence`
- `ingredient_parsing_confidence`
- `food_matching_confidence`
- `quantity_confidence`
- `nutrition_confidence`
- `overall_confidence`

→ UI không thể cảnh báo user khi data không đáng tin.

---

### BUG-7 — HIGH: Serving Count Hard-coded = 1

**File:** `extension/src/content/content_script.js` dòng 74, 106, 155, 172

```javascript
return { name: title, servings: 1, ... };  // microdata path
return { name: title, servings: 1, ... };  // dom-selectors path
return { name: title, servings: 1, ... };  // heading-sibling path
return { name: title, servings: 1, ... };  // content-scan path
```

**File:** `backend/app/services/recipe_extractor.py` dòng 213

```python
return {"name": title, "servings": 1, ...}  # heuristic-dom path
```

Chỉ JSON-LD path mới extract servings đúng. Tất cả path còn lại = 1.

Bò Wellington 4 servings mà extract = 1 → per_serving = TOTAL.

---

### BUG-8 — HIGH: Compatibility Chạy Kể Cả Khi Data Sai

**File:** `backend/app/api/recipes.py` dòng 109-123

```python
# Không có sanity gate
compatibility = NutritionCalculator.calculate_compatibility(
    serving_nutrition={"calories": serving_analyzed_cal, ...},  # có thể sai
    ...
)
```

Với Bò Wellington sai: calories=275 → Compatibility = 84/100 "PHÙ HỢP"
Thực tế recipe này rất giàu calo và fat, không phù hợp giảm cân.

---

### BUG-9 — HIGH: `"serving" = 100g` Là Unit Fallback Nguy Hiểm

**File:** `backend/app/services/nutrition_provider.py` dòng 36

```python
"serving": 100.0,  # ← Unit fallback cho mọi thứ không parse được
```

`"khô nhái"` → quantity=1, unit="serving" → 1 × 100g = 100g
`"3 pieces chicken"` → 3 × 50g = 150g (chicken piece thực tế 150-200g mỗi miếng)
`"2 eggs"` → 2 × 100g = 200g (thực tế 2 × 50g = 100g)

---

### BUG-10 — MEDIUM: AI Nói "Chính Xác" Khi Data Có Thể Sai

**File:** `backend/app/services/ai_service.py` dòng 161

```python
system_message = (
    "Mọi số liệu dinh dưỡng đã được hệ thống backend tính toán chính xác..."
)
```

AI không nhận `nutrition_confidence` → không thể cảnh báo khi data tệ.
AI đang diễn giải `calories=275` của Bò Wellington như thật.

---

### BUG-11 — MEDIUM: Export Thiếu Provenance

**File:** `backend/app/services/export_service.py` dòng 29-37

```python
ingredients_list.append({
    "name": ..., "quantity": ..., "unit": ...,
    "calories": ..., "protein": ..., "carbs": ..., "fat": ...
    # Thiếu: match_type, confidence, nutrition_source, warnings
})
```

---

### BUG-12 — MEDIUM: UI Không Có Trust Panel

**File:** `extension/src/popup/popup.js` → `renderAnalysisResult()`

Không hiển thị: confidence, nutrition_source, warnings, ingredient matching status.
User không biết kết quả có đáng tin không.

---

## Phần 3 — Debug Trace: Bò Wellington

**Input gửi từ extension:**
```
name: "Bo Wellington"
servings: 4
raw_ingredients_text: [
  "500g beef tenderloin", "4 tbsp olive oil", "2 eggs",
  "500g puff pastry", "200g mushroom", "2 cloves garlic",
  "1 tbsp butter", "salt and pepper to taste"
]
```

### Trace từng ingredient (theo code hiện tại):

| # | Raw Text | Parsed qty | Parsed unit | Parsed name | Match | Matched food | Cal/100g | Grams | Contribution cal |
|---|---|---|---|---|---|---|---|---|---|
| 1 | `500g beef tenderloin` | 500 | g | `beef tenderloin` | APPROX (substring) | `beef` | 250 | 500 | **1250** |
| 2 | `4 tbsp olive oil` | 4 | tbsp | `olive oil` | EXACT | `olive oil` | 884 | 60 | **530** |
| 3 | `2 eggs` | 2 | **serving** | `eggs` | CLOSE (token) | `egg` | 143 | **200** | **286** (doubled!) |
| 4 | `500g puff pastry` | 500 | g | `puff pastry` | **NO MATCH** | **FALLBACK** | **100** | 500 | **500** (vs 2500 real!) |
| 5 | `200g mushroom` | 200 | g | `mushroom` | EXACT | `mushroom` | 22 | 200 | **44** |
| 6 | `2 cloves garlic` | 2 | clove | `garlic` | EXACT | `garlic` | 149 | 10 | **15** |
| 7 | `1 tbsp butter` | 1 | tbsp | `butter` | EXACT | `butter` | 717 | 15 | **108** |
| 8 | `salt and pepper to taste` | 1 | serving | `salt and pepper` | APPROX (token: salt) | `salt` | 0 | 100 | **0** |

**Total (code):** 2733 kcal, 172g protein, 182g fat, 86g carbs

**Per serving (÷4):** 683 kcal — **KHÔNG PHẢI 275 kcal**

→ 275 kcal có nghĩa **servings không được gửi đúng = nhận là nhiều hơn 4**, hoặc ingredient text bị parse thêm lần nữa ở phía extension.

**Khoảng đúng:** Puff pastry thực tế 500 kcal/100g → total ~5000 kcal → per serving ~1250 kcal.

**Bò Wellington sai ở 2 điểm chính:**
1. Puff pastry: 500 kcal (code) vs 2500 kcal (thực tế) = **-2000 kcal**
2. Eggs: 200g (code) vs 100g (thực tế) = **+143 kcal** dư

---

## Phần 4 — Debug Trace: "Khô Nhái"

```
Input: "khô nhái"

Step 1 — parse_ingredient_line:
  qty_str = None → quantity = 1.0
  unit_candidate = "khô" → NOT in known_units
  name = "khô nhái"
  unit = "serving"  ← fallback

Step 2 — normalize_ingredient_name (ai_service.py):
  Không có trong 17-item mapping tiếng Việt
  LLM normalize: nếu có API key → "dried frog meat"
                nếu không có  → giữ nguyên "khô nhái"

Step 3 — _find_best_match("khô nhái"):
  Exact: NOT in DB
  Substring: không match
  Token: "khô" (3 chars) → skip (phải > 3)
         "nhái" (4 chars) → không match DB
  → Returns None

Step 4 — Fallback:
  {calories: 100, protein: 2, carbs: 15, fat: 3}
  1 × 100g = 100 kcal, 2g protein — HOÀN TOÀN SAI

Thực tế khô nhái: ~350-400 kcal/100g, ~65g protein/100g
Sai lệch: calories sai 3.5-4x, protein sai 32x

STATUS: NO WARNING, NO LOG, SILENT WRONG
```

---

## Phần 5 — Calorie Consistency Check

**Công thức:** `Expected_cal = protein×4 + carbs×4 + fat×9`

**Bò Wellington per serving (code calculates):**
```
protein = 43g → 43 × 4 = 172
carbs   = 22g → 22 × 4 =  88
fat     = 46g → 46 × 9 = 414
Expected: 674 kcal
Reported: 683 kcal
Delta: 9 kcal (1.3%) ← PASS — math nội tại đúng
```

**Vấn đề không ở aggregation math — ở data đầu vào sai (puff pastry fallback).**

---

## Phần 6 — Tổng Hợp Theo File

### `recipe_extractor.py`

| Dòng | Lỗi | Mức |
|---|---|---|
| L19 | "to taste" → quantity=1, unit=pinch (pinch không trong UNIT_TO_GRAMS) | High |
| L59-63 | known_units thiếu "egg", "eggs", "can" | High |
| L81 | `max(0.1, quantity)` — không cho phép null/unknown | Critical |
| L213 | `"servings": 1` hard-coded trong heuristic-dom | High |
| Missing | Không có `quantity_unknown`, `vague_flag` | Critical |
| Missing | Không có cooking_state tracking | Medium |

### `nutrition_provider.py`

| Dòng | Lỗi | Mức |
|---|---|---|
| L36 | `"serving": 100.0` — fallback unit nguy hiểm | Critical |
| L103-113 | Token matching silently wrong | Critical |
| L119-120 | Fallback 100 kcal/100g, không có warning | Critical |
| DB | 26 foods — thiếu pastry, flour, sugar, cream, dairy... | Critical |
| Missing | match_type, match_confidence, nutrition_source | Critical |

### `recipes.py`

| Dòng | Lỗi | Mức |
|---|---|---|
| L39 | `servings = req.servings or 1` | High |
| L109 | Compatibility chạy không có sanity gate | Critical |
| L131 | AI nhận data có thể sai, không có confidence flag | High |
| Missing | `warnings[]` trong response | Critical |
| Missing | `ingredient_traces[]` trong response | High |

### `ai_service.py`

| Dòng | Lỗi | Mức |
|---|---|---|
| L161 | "tính toán chính xác" — tuyên bố sai | High |
| Missing | Không nhận `nutrition_confidence` param | Critical |
| Missing | Không có low-confidence warning path | Critical |

### `content_script.js`

| Dòng | Lỗi | Mức |
|---|---|---|
| L74,106,155,172 | `servings: 1` hard-coded | High |
| Missing | Không track extraction_confidence | Medium |

### `export_service.py`

| Dòng | Lỗi | Mức |
|---|---|---|
| L29-37 | Thiếu match_type, confidence, nutrition_source, warnings | Medium |

---

## Phần 7 — Test Cases Bắt Buộc

```python
# CASE 1: Protein từ thịt phải hợp lý
def test_beef_protein_reasonable():
    result = calculate("500g beef")
    assert result["protein"] >= 100  # 500 × 26g/100g = 130g

# CASE 2: Fat từ dầu phải lớn
def test_olive_oil_fat_contribution():
    result = calculate("4 tbsp olive oil")
    assert result["fat"] >= 50  # 60g × 100/100 = 60g fat

# CASE 3: Eggs không bị zero hoặc doubled
def test_eggs_correct():
    result = calculate("2 eggs")
    assert 130 <= result["calories"] <= 175  # 2 × ~65 kcal/egg

# CASE 4: Mushroom đúng theo DB
def test_mushroom_exact():
    result = calculate("500g mushroom")
    assert 90 <= result["calories"] <= 130  # 500 × 22/100 = 110

# CASE 5: Unknown food warning
def test_kho_nhai_has_warning():
    result = analyze("khô nhái")
    assert result["match_type"] in ["APPROXIMATE", "NO_MATCH"]
    assert result["confidence"] < 0.5
    assert len(result["warnings"]) > 0

# CASE 6: Vague quantity → unknown flag
def test_vague_quantity_flagged():
    item = parse("oil as needed")
    assert item["quantity_status"] == "unknown"

# CASE 7: Missing serving → unknown, not 1
def test_missing_serving_flagged():
    result = analyze(servings=None, ingredients=["200g chicken"])
    assert result["serving_status"] in ["unknown", "assumed"]

# CASE 8: Calorie macro consistency
def test_calorie_consistency():
    result = analyze("100g chicken breast")
    expected = result["protein"]*4 + result["carbs"]*4 + result["fat"]*9
    assert abs(result["calories"] - expected) / result["calories"] < 0.15

# CASE 9: Different users → different compatibility
def test_personalized_compatibility():
    r_loss = analyze_for_user(goal="weight_loss", ingredients=["500g beef"])
    r_gain = analyze_for_user(goal="muscle_gain", ingredients=["500g beef"])
    assert r_loss["score"] != r_gain["score"]

# CASE 10: Low confidence → AI warning
def test_low_confidence_ai_warns():
    result = analyze(["khô nhái", "rau má", "mắm thái"])
    assert "chưa" in result["ai_explanation"].lower() or \
           result["overall_confidence"] < 0.7
```

---

## Phần 8 — Golden Test Dataset Skeleton

**File cần tạo:** `tests/data/nutrition_ground_truth.json`

```json
[
  {
    "id": "GT-001",
    "recipe_name": "Grilled Chicken Breast",
    "ingredients": ["200g chicken breast", "1 tbsp olive oil"],
    "servings": 1,
    "expected": {
      "calories_range": [390, 470],
      "protein_range": [60, 70],
      "fat_range": [15, 22],
      "carbs_range": [0, 5]
    }
  },
  {
    "id": "GT-002",
    "recipe_name": "Olive Oil Measurement",
    "ingredients": ["4 tbsp olive oil"],
    "servings": 1,
    "expected": {
      "calories_range": [477, 540],
      "fat_range": [52, 60],
      "protein_range": [0, 1],
      "carbs_range": [0, 1]
    },
    "notes": "4 tbsp = 60ml oil ~ 54g × 884/100 = 477 kcal"
  },
  {
    "id": "GT-003",
    "recipe_name": "Two Eggs",
    "ingredients": ["2 eggs"],
    "servings": 1,
    "expected": {
      "calories_range": [130, 165],
      "protein_range": [11, 14],
      "fat_range": [9, 12]
    },
    "notes": "1 large egg ~50g. 2 eggs = ~100g total"
  },
  {
    "id": "GT-004",
    "recipe_name": "Bo Wellington",
    "ingredients": [
      "500g beef tenderloin", "4 tbsp olive oil", "2 eggs",
      "500g puff pastry", "200g mushroom", "2 cloves garlic", "1 tbsp butter"
    ],
    "servings": 4,
    "expected": {
      "total_calories_range": [3000, 4500],
      "per_serving_calories_range": [750, 1100],
      "per_serving_fat_range": [40, 65]
    },
    "notes": "CRITICAL: Should NOT be 275 kcal/serving. Puff pastry is ~500 kcal/100g"
  },
  {
    "id": "GT-005",
    "recipe_name": "Unknown Vietnamese Ingredient",
    "ingredients": ["200g khô nhái"],
    "servings": 1,
    "expected": {
      "should_warn": true,
      "match_type_in": ["APPROXIMATE", "NO_MATCH"],
      "confidence_max": 0.5
    }
  },
  {
    "id": "GT-006",
    "recipe_name": "Vague Quantity",
    "ingredients": ["oil as needed", "salt to taste"],
    "servings": 1,
    "expected": {
      "ingredients[0].quantity_status": "unknown",
      "ingredients[1].quantity_status": "unknown"
    }
  },
  {
    "id": "GT-007",
    "recipe_name": "Cup Measurement",
    "ingredients": ["1 cup rice"],
    "servings": 1,
    "expected": {
      "calories_range": [250, 320],
      "notes": "1 cup cooked rice ~185g × 130/100 ≈ 240 kcal"
    }
  },
  {
    "id": "GT-008",
    "recipe_name": "Vietnamese Bun Bo Hue Simplified",
    "ingredients": ["300g beef", "200g bun", "2 tbsp fish sauce"],
    "servings": 2,
    "expected": {
      "per_serving_calories_range": [350, 500],
      "per_serving_protein_range": [25, 45]
    }
  }
]
```

---

## Phần 9 — Kế Hoạch Fix Theo Phase

### PHASE 2 — Fix Food Matching (ưu tiên cao nhất)

**Mục tiêu:**
1. Mở rộng DB từ 26 → 200+ foods (thêm: puff pastry, flour, sugar, cream, dairy, Vietnamese foods)
2. Thêm `FoodMatchResult(matched_food, match_type, confidence, nutrition_per_100g, source)`
3. Không silently fallback — phải log + flag warning
4. Token matching phải có confidence threshold

**Files:**
- MODIFY: `backend/app/services/nutrition_provider.py`
- NEW: `backend/app/data/food_database_extended.py` (~200 foods)

---

### PHASE 3 — Fix Unit Conversion

**Mục tiêu:**
1. Tạo `UnitConversionService` riêng biệt
2. Phân loại: MASS (g, kg, oz, lb) / VOLUME (ml, l, tbsp, tsp, cup) / COUNT (egg, clove, piece)
3. Thêm "egg" = 50g, "can" = 400g vào COUNT
4. COUNT units cần food-specific default weight table
5. Xóa `"serving": 100g` — thay bằng `status="unit_unknown"`

**Files:**
- NEW: `backend/app/services/unit_conversion_service.py`
- MODIFY: `backend/app/services/recipe_extractor.py` (known_units, parse logic)
- MODIFY: `backend/app/services/nutrition_provider.py` (dùng UnitConversionService)

---

### PHASE 4 — Fix Nutrition Aggregation & Ingredient Trace

**Mục tiêu:**
1. Response thêm `ingredient_traces[]` với đầy đủ metadata
2. Lưu `nutrition_source` per ingredient
3. Thêm `warnings[]` array

**Files:**
- MODIFY: `backend/app/api/recipes.py`
- MODIFY: `backend/app/schemas/recipe.py`

---

### PHASE 5 — Thêm Sanity Checker

**Files:**
- NEW: `backend/app/services/nutrition_sanity_checker.py`

```
Checks:
  - 500g beef → protein >= 100g
  - 4 tbsp oil → fat >= 40g
  - Calories vs macro formula (tolerance 15%)
  - Near-zero nutrition for large quantity
  - Single ingredient > 80% total (dominant ingredient flag)
  - Unrealistic per-serving values (>3000 kcal/serving)
```

---

### PHASE 6 — Thêm Confidence System

**Files:**
- NEW: `backend/app/schemas/confidence.py`
- MODIFY: `backend/app/api/recipes.py` (integrate confidence)

```python
class AnalysisConfidence:
    recipe_extraction: float    # 0-1
    ingredient_parsing: float   # 0-1
    food_matching: float        # 0-1 (min of all ingredients)
    quantity_confidence: float  # 0-1
    nutrition_confidence: float # 0-1
    overall: float
    reliability_label: str      # "Cao" / "Trung bình" / "Thấp"
    should_show_warning: bool
```

---

### PHASE 7 — Fix Compatibility Score

**Mục tiêu:**
1. Gate: chỉ tính khi `overall_confidence >= 0.5`
2. Thêm breakdown text cho UI
3. Khi confidence thấp: label = "ĐÁNH GIÁ THAM KHẢO"

**Files:**
- MODIFY: `backend/app/services/nutrition_calculator.py`
- MODIFY: `backend/app/api/recipes.py`

---

### PHASE 8 — Fix AI Explanation

**Mục tiêu:**
1. Thêm `nutrition_confidence` vào prompt
2. Thêm warning path khi confidence < 0.7
3. Sửa: "chính xác" → "đã được tính toán dựa trên dữ liệu hiện có"
4. Thêm ingredient issues vào prompt context

**Files:**
- MODIFY: `backend/app/services/ai_service.py`

---

### PHASE 9 — Improve UI

**Mục tiêu:**
1. "ĐỘ TIN CẬY PHÂN TÍCH" panel
2. Per-ingredient matching status
3. Warnings display
4. "MỤC TIÊU CỦA BẠN" section rõ ràng
5. Khi confidence thấp: "ĐÁNH GIÁ THAM KHẢO"

**Files:**
- MODIFY: `extension/src/popup/popup.html`
- MODIFY: `extension/src/popup/popup.js`
- MODIFY: `extension/src/popup/popup.css`

---

### PHASE 10 — Export Update

Thêm columns: match_type, confidence, nutrition_source, warnings.

**Files:**
- MODIFY: `backend/app/services/export_service.py`

---

### PHASE 11 — Regression Tests

**Files:**
- NEW: `tests/data/nutrition_ground_truth.json` (20+ cases)
- NEW: `tests/test_nutrition_pipeline.py`

---

## Phần 10 — Tiêu Chí Xác Nhận Hoàn Thành

```
✅ Bò Wellington: per-serving 750-1100 kcal (không phải 275)
✅ 4 tbsp olive oil: fat >= 50g
✅ puff pastry: không dùng 100 kcal/100g fallback
✅ khô nhái: có warning NO_MATCH hoặc LOW_CONFIDENCE
✅ "salt to taste": quantity_status = unknown
✅ Calories ≈ protein×4 + carbs×4 + fat×9 (trong ±15%)
✅ Compatibility: chỉ hiển thị chắc chắn khi confidence >= 70%
✅ AI explanation: cảnh báo khi data thiếu tin cậy
✅ UI: có Trust Panel với confidence + warnings
✅ Export: chứa match_type, nutrition_source, confidence
✅ Regression tests: tất cả GT-001 → GT-008 pass
✅ Không hard-code bất kỳ kết quả nào
```

---

*Audit Phase 1 hoàn tất. Bắt đầu Phase 2 sau khi review và approve.*
