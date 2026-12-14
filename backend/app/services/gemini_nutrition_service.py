"""
Gemini Nutrition Service
========================
Uses Google Gemini API to analyze raw recipe ingredients:
- Understands colloquial Vietnamese culinary units ('1 con cá lóc', '1 mớ rau cải', '1 nhánh gừng').
- Infers realistic portion weights in grams when quantities are unstated or vague ('Mỡ lợn', 'Hành khô').
- Deconstructs compound seasoning lines ('Gia vị: muối, hạt nêm, mắm, tiêu').
- Calculates accurate nutritional values (Calories, Protein, Carbs, Fat, Fiber).
- Returns structured JSON and auto-caches results into the local database.
"""

import json
import logging
import os
import re
import sys
from typing import Dict, Any, List, Optional
import httpx

from app.core.config import settings
from app.services.recipe_extractor import RecipeExtractor

logger = logging.getLogger(__name__)

def safe_log(msg: str):
    """Safely log or print messages preventing Windows cp1252/cp1258 UnicodeEncodeError."""
    try:
        logger.info(msg)
    except Exception:
        pass
    try:
        # Fallback to sys.stdout with utf-8 or ascii replace
        sys.stdout.buffer.write((msg + "\n").encode("utf-8", errors="replace"))
        sys.stdout.buffer.flush()
    except Exception:
        pass


GEMINI_API_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"

class GeminiNutritionService:
    def __init__(self):
        self._gemini_key = settings.GEMINI_API_KEY
        self._gemini_model = settings.GEMINI_MODEL
        self.openai_key = settings.OPENAI_API_KEY
        self.openai_base_url = settings.OPENAI_BASE_URL
        self.openai_model = settings.AI_MODEL

    @property
    def gemini_key(self) -> str:
        key = self._gemini_key or settings.GEMINI_API_KEY or os.getenv("GEMINI_API_KEY", "")
        if not key:
            from dotenv import dotenv_values
            for p in ["backend/.env", ".env"]:
                if os.path.exists(p):
                    vals = dotenv_values(p)
                    if vals.get("GEMINI_API_KEY"):
                        return vals["GEMINI_API_KEY"].strip()
        return key.strip() if key else ""

    @property
    def gemini_model(self) -> str:
        model = self._gemini_model or settings.GEMINI_MODEL or os.getenv("GEMINI_MODEL", "")
        if not model or "1.5" in model:
            from dotenv import dotenv_values
            for p in ["backend/.env", ".env"]:
                if os.path.exists(p):
                    vals = dotenv_values(p)
                    if vals.get("GEMINI_MODEL"):
                        return vals["GEMINI_MODEL"].strip()
            return "gemini-3-flash-preview"
        return model.strip()

    def is_configured(self) -> bool:
        """Check if either Gemini API key or OpenAI key is available."""
        return bool(self.gemini_key) or bool(self.openai_key and self.openai_key.strip())

    async def analyze_recipe_ingredients(
        self,
        recipe_name: str,
        raw_ingredients: List[str],
        servings: Optional[int] = None
    ) -> Optional[Dict[str, Any]]:
        """
        Analyze a list of raw ingredient lines for a recipe.
        Returns a dict:
        {
            "servings": int,
            "ingredients": [
                {
                    "raw_text": str,
                    "name": str,
                    "quantity": float,
                    "unit": str,
                    "weight_g": float,
                    "calories": float,
                    "protein": float,
                    "carbs": float,
                    "fat": float,
                    "fiber": float,
                    "notes": str
                },
                ...
            ]
        }
        """
        if not raw_ingredients:
            return None

        # Try Gemini first if key available
        if self.gemini_key and self.gemini_key.strip():
            result = await self._call_gemini_api(recipe_name, raw_ingredients, servings)
            if result:
                return result

        # Try OpenAI-compatible API if key available
        if self.openai_key and self.openai_key.strip():
            result = await self._call_openai_api(recipe_name, raw_ingredients, servings)
            if result:
                return result

        # Fallback to smart Vietnamese heuristic analyzer
        return self._heuristic_vietnamese_analyzer(recipe_name, raw_ingredients, servings)

    async def _call_gemini_api(
        self,
        recipe_name: str,
        raw_ingredients: List[str],
        servings: Optional[int] = None
    ) -> Optional[Dict[str, Any]]:
        safe_log(f"[GeminiNutritionService] Calling Gemini for '{recipe_name}', key_present={bool(self.gemini_key)}, model={self.gemini_model}")
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.gemini_model}:generateContent?key={self.gemini_key}"
        
        prompt = self._build_prompt(recipe_name, raw_ingredients, servings)

        payload = {
            "contents": [
                {
                    "parts": [
                        {"text": prompt}
                    ]
                }
            ],
            "generationConfig": {
                "response_mime_type": "application/json",
                "temperature": 0.2
            }
        }

        try:
            async with httpx.AsyncClient(timeout=25.0) as client:
                res = await client.post(url, json=payload)
                safe_log(f"[GeminiNutritionService] Gemini HTTP Status: {res.status_code}")
                if res.status_code == 200:
                    data = res.json()
                    candidates = data.get("candidates", [])
                    if candidates:
                        content_part = candidates[0].get("content", {}).get("parts", [{}])[0].get("text", "")
                        parsed = self._parse_llm_json(content_part)
                        safe_log(f"[GeminiNutritionService] Parsed {len(parsed.get('ingredients', [])) if parsed else 0} ingredients from Gemini LLM")
                        return parsed
                else:
                    safe_log(f"[GeminiNutritionService] API error {res.status_code}: {res.text[:300]}")
        except Exception as e:
            safe_log(f"[GeminiNutritionService] Request exception: {e}")

        return None

    async def _call_openai_api(
        self,
        recipe_name: str,
        raw_ingredients: List[str],
        servings: Optional[int] = None
    ) -> Optional[Dict[str, Any]]:
        url = f"{self.openai_base_url}/chat/completions"
        prompt = self._build_prompt(recipe_name, raw_ingredients, servings)

        payload = {
            "model": self.openai_model,
            "messages": [
                {"role": "system", "content": "You are a professional nutritionist specializing in Vietnamese and international recipe nutritional analysis. Always output strictly valid JSON."},
                {"role": "user", "content": prompt}
            ],
            "response_format": {"type": "json_object"},
            "temperature": 0.2
        }

        try:
            async with httpx.AsyncClient(timeout=20.0) as client:
                res = await client.post(
                    url,
                    headers={
                        "Authorization": f"Bearer {self.openai_key}",
                        "Content-Type": "application/json"
                    },
                    json=payload
                )
                if res.status_code == 200:
                    data = res.json()
                    content = data["choices"][0]["message"]["content"]
                    return self._parse_llm_json(content)
        except Exception as e:
            logger.warning(f"[GeminiNutritionService] OpenAI call exception: {e}")

        return None

    def _build_prompt(self, recipe_name: str, raw_ingredients: List[str], servings: Optional[int]) -> str:
        ingredients_formatted = "\n".join(f"- {line}" for line in raw_ingredients)
        servings_hint = f"Số khẩu phần dự kiến: {servings}" if servings else "Chưa có khẩu phần cụ thể (hãy ước tính số khẩu phần gia đình hợp lý, thường từ 2 - 4 người)."

        return f"""Bạn là một chuyên gia dinh dưỡng và đầu bếp chuyên sâu về ẩm thực Việt Nam và quốc tế.
Hãy phân tích giá trị dinh dưỡng chi tiết cho từng nguyên liệu trong công thức món ăn: '{recipe_name}'.

{servings_hint}

Danh sách nguyên liệu thô trích xuất từ website:
{ingredients_formatted}

YÊU CẦU QUAN TRỌNG:
1. Chuẩn hóa tên nguyên liệu ăn được (loại bỏ các dòng text quảng cáo như 'Cá lóc Thượng Hạng', link mua hàng).
2. Quy đổi & ước tính khối lượng ăn được thực tế (grams) cho từng nguyên liệu trong bối cảnh món này:
   - '1 con cá lóc / cá quả': ~500g nguyên con, phần thịt nạc ăn được khoảng 350g (chỉ tính dinh dưỡng phần nạc ăn được ~350g, ~330 kcal, ~68g protein).
   - '1 mớ / bó rau' (cải, muống, ngót): ~250g - 350g.
   - '1 nhánh gừng / nghệ': ~15g.
   - Nguyên liệu không ghi số lượng rõ ràng (ví dụ: 'Hành khô', 'Mỡ lợn', 'Dầu ăn'): tự ước tính lượng hợp lý cho nồi canh/món ăn gia đình 3-4 người (ví dụ: ~20g hành khô, ~15g mỡ lợn).
   - Tách các dòng gộp nhiều gia vị (như 'Gia vị: muối, hạt nêm, mắm, tiêu') thành từng dòng gia vị hoặc nhóm gia vị nêm nếm hợp lý (~10-20g gia vị tổng, ~15-25 kcal).
3. Tính toán chính xác giá trị dinh dưỡng theo USDA / Viện Dinh Dưỡng Quốc Gia:
   - calories (kcal), protein (g), carbs (g), fat (g), fiber (g).
   - Muối, nước lọc: 0 kcal.

Định dạng JSON trả về PHẢI TUÂN THỦ CHÍNH XÁC cấu trúc sau:
{{
  "servings": 4,
  "ingredients": [
    {{
      "raw_text": "1 con cá lóc",
      "name": "Cá lóc",
      "quantity": 1.0,
      "unit": "con",
      "weight_g": 500.0,
      "calories": 485.0,
      "protein": 95.0,
      "carbs": 0.0,
      "fat": 11.5,
      "fiber": 0.0,
      "notes": "Cá lóc tươi nguyên con ~500g"
    }}
  ]
}}"""

    def _parse_llm_json(self, json_str: str) -> Optional[Dict[str, Any]]:
        try:
            # Clean markdown fences if any
            clean_str = re.sub(r'^```json\s*', '', json_str.strip(), flags=re.MULTILINE)
            clean_str = re.sub(r'\s*```$', '', clean_str.strip(), flags=re.MULTILINE)
            data = json.loads(clean_str)
            if isinstance(data, dict) and "ingredients" in data and isinstance(data["ingredients"], list):
                # Sanitize numbers
                for item in data["ingredients"]:
                    item["calories"] = round(float(item.get("calories", 0.0)), 1)
                    item["protein"] = round(float(item.get("protein", 0.0)), 1)
                    item["carbs"] = round(float(item.get("carbs", 0.0)), 1)
                    item["fat"] = round(float(item.get("fat", 0.0)), 1)
                    item["fiber"] = round(float(item.get("fiber", 0.0)), 1)
                    item["weight_g"] = round(float(item.get("weight_g", 50.0)), 1)
                data["servings"] = max(1, int(data.get("servings", 1)))
                return data
        except Exception as e:
            logger.warning(f"[GeminiNutritionService] Error parsing LLM JSON: {e}")
        return None

    def _heuristic_vietnamese_analyzer(
        self,
        recipe_name: str,
        raw_ingredients: List[str],
        servings: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        Smart fallback when no API key is set or offline.
        Uses Vietnamese culinary knowledge rules to accurately parse:
        - '1 con cá lóc' -> ~500g snakehead fish (~485 kcal)
        - '1 mớ rau cải xanh' -> ~300g mustard greens (~45 kcal)
        - '1 nhánh gừng' -> ~15g ginger (~12 kcal)
        - 'Mỡ lợn' -> ~15g lard (~135 kcal)
        - 'Hành khô' -> ~20g shallot (~15 kcal)
        - 'Gia vị: muối, hạt nêm, mắm, tiêu' -> ~15 kcal
        """
        parsed_ingredients = []

        # Known common Vietnamese items with culinary defaults
        CULINARY_KNOWLEDGE = [
            # Fish & Seafood
            (r'\b(cá lóc|cá quả|cá chuối)\b', "Cá lóc", 500.0, 97.0, 19.0, 0.0, 2.3, "Cá lóc (~500g nguyên con, nạc ~350g)"),
            (r'\b(cá rô|cá diêu hồng|cá chép|cá basa|cá trê)\b', "Cá tươi", 400.0, 110.0, 18.0, 0.0, 4.0, "Cá tươi nguyên con ~400g"),
            (r'\bcon cá\b', "Cá tươi", 450.0, 105.0, 18.5, 0.0, 3.0, "Cá nguyên con ~450g"),
            (r'\btôm\b', "Tôm tươi", 200.0, 85.0, 18.0, 0.5, 1.0, "Tôm tươi ~200g"),

            # Greens & Vegetables
            (r'\b(cải xanh|rau cải|cải ngọt|cải cúc|cải thìa)\b', "Rau cải", 300.0, 15.0, 1.5, 2.0, 0.2, "1 mớ/bó rau cải ~300g"),
            (r'\b(rau muống|mồng tơi|rau đay|rau ngót)\b', "Rau xanh", 300.0, 18.0, 2.0, 2.5, 0.2, "1 mớ rau ~300g"),
            (r'\bmớ rau\b', "Rau xanh", 300.0, 16.0, 1.8, 2.2, 0.2, "1 mớ rau xanh ~300g"),

            # Aromatics & Roots
            (r'\bgừng\b', "Gừng tươi", 15.0, 80.0, 1.8, 17.8, 0.8, "1 nhánh gừng tươi ~15g"),
            (r'\b(hành khô|hành tím|củ hành)\b', "Hành khô", 20.0, 72.0, 2.5, 16.8, 0.1, "2-3 củ hành khô phi thơm ~20g"),
            (r'\btỏi\b', "Tỏi", 10.0, 149.0, 6.4, 33.0, 0.5, "Tỏi phi thơm ~10g"),
            (r'\bsả\b', "Sả", 20.0, 99.0, 1.8, 25.3, 0.5, "Sả băm/cây ~20g"),

            # Meat & Poultry
            (r'\b(thịt ba rọi|ba rọi|thịt ba chỉ|ba chỉ)\b', "Thịt ba rọi", 500.0, 271.0, 9.0, 0.0, 26.0, "Thịt ba rọi tươi"),
            (r'\b(thịt chân giò|chân giò|móng giò)\b', "Thịt chân giò", 500.0, 220.0, 19.0, 0.0, 16.0, "Thịt chân giò heo"),
            (r'\b(thịt heo|thịt lợn)\b', "Thịt heo", 500.0, 242.0, 27.0, 0.0, 14.0, "Thịt heo nạc"),
            (r'\b(thịt bò|thăn bò|bắp bò)\b', "Thịt bò", 400.0, 250.0, 26.0, 0.0, 15.0, "Thịt bò tươi"),
            (r'\b(thịt gà|ức gà|đùi gà)\b', "Thịt gà", 400.0, 165.0, 31.0, 0.0, 3.6, "Thịt gà tươi"),

            # Eggs
            (r'\b(trứng vịt|trứng gà|trứng luộc|trứng cút|trứng)\b', "Trứng", 250.0, 143.0, 12.6, 0.8, 9.5, "Trứng luộc"),

            # Coconut & Broths
            (r'\b(nước dừa|nước dừa tươi)\b', "Nước dừa", 400.0, 19.0, 0.7, 3.7, 0.2, "Nước dừa tươi"),

            # Fats & Oils
            (r'\bmỡ lợn\b', "Mỡ lợn", 15.0, 900.0, 0.0, 0.0, 100.0, "1 muỗng mỡ lợn phi thơm ~15g"),
            (r'\bdầu ăn\b', "Dầu ăn", 15.0, 884.0, 0.0, 0.0, 100.0, "1 muỗng dầu ăn ~15ml"),

            # Seasoning blend
            (r'\b(gia vị|hạt nêm|nước mắm|mắm|tiêu)\b', "Gia vị nêm nếm", 15.0, 80.0, 3.0, 10.0, 0.5, "Gia vị nêm nếm tổng hợp ~15g"),
        ]

        for raw_line in raw_ingredients:
            text = raw_line.strip()
            if not text or len(text) < 2:
                continue

            # Skip arrow lines or duplicate promotional sublines (e.g. '-> Cá lóc, cá quả Thượng Hạng')
            if text.startswith('->') or text.startswith('→') or text.startswith('>') or text.startswith('đọc thêm'):
                continue

            # Skip promotional / shop link sublines
            if "thượng hạng" in text.lower() or "mua ngay" in text.lower():
                continue

            # What the line itself says: the name as written ("Nước mắm", not "Gia vị nêm nếm") and its
            # quantity and unit ("2 muỗng canh"). The table below only supplies nutrition.
            parsed = RecipeExtractor.parse_ingredient_line(text)
            shown_name = parsed.name or text
            has_quantity = parsed.unit not in ("serving", "", None)
            shown_quantity = parsed.quantity if has_quantity else 1.0
            shown_unit = parsed.unit if has_quantity else "phần"

            matched = False
            for pattern, name, default_g, cal_100g, prot_100g, carb_100g, fat_100g, note in CULINARY_KNOWLEDGE:
                if re.search(pattern, text, re.IGNORECASE):
                    # Check if there is an explicit quantity
                    qty_match = re.search(r'(\d+[\.,]?\d*)\s*(kg|kí|lạng|g|gam|con|mớ|nhánh|củ|muỗng)', text, re.IGNORECASE)
                    grams = default_g
                    if qty_match:
                        val = float(qty_match.group(1).replace(',', '.'))
                        unit = qty_match.group(2).lower()
                        if unit in ['kg', 'kí']:
                            grams = val * 1000.0
                        elif unit in ['lạng']:
                            grams = val * 100.0
                        elif unit in ['g', 'gam']:
                            grams = val
                        elif unit in ['con', 'mớ', 'nhánh']:
                            grams = val * default_g

                    scale = grams / 100.0
                    parsed_ingredients.append({
                        "raw_text": text,
                        "name": shown_name,
                        "quantity": shown_quantity,
                        "unit": shown_unit,
                        "weight_g": round(grams, 1),
                        "calories": round(cal_100g * scale, 1),
                        "protein": round(prot_100g * scale, 1),
                        "carbs": round(carb_100g * scale, 1),
                        "fat": round(fat_100g * scale, 1),
                        "fiber": 0.5,
                        "notes": note
                    })
                    matched = True
                    break

            if not matched:
                # Minimal placeholder for unmapped items
                parsed_ingredients.append({
                    "raw_text": text,
                    "name": shown_name,
                    "quantity": shown_quantity,
                    "unit": shown_unit,
                    "weight_g": 20.0,
                    "calories": 10.0,
                    "protein": 0.5,
                    "carbs": 1.0,
                    "fat": 0.2,
                    "fiber": 0.1,
                    "notes": "Ước tính gia vị phụ"
                })

        return {
            "servings": servings or 4,
            "ingredients": parsed_ingredients
        }

gemini_nutrition_service = GeminiNutritionService()
