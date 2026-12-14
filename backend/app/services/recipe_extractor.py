import json
import re
from typing import Dict, Any, List, Optional
from bs4 import BeautifulSoup
from recipe_scrapers import scrape_html
from app.schemas.recipe import IngredientItem

# Units that may follow a number written as a word (kept in step with the unit list in the parser).
_UNIT_WORDS = (
    "muỗng cà phê|muỗng canh|muỗng|thìa|chén|bát|ly|cốc|tép|củ|cây|quả|trái|lát|miếng|khúc|búp|nhánh|nhành|"
    "con|hộp|lon|gói|bó|nắm|kg|kí|ký|lạng|gam|gram|gr|g|ml|lít|lit|l"
)
_NUMBER_WORDS = {
    "một vài": "3", "vài": "3", "mấy": "3", "một": "1", "hai": "2", "ba": "3", "bốn": "4", "nửa": "0.5",
}

# Units that only count items; a weight written in brackets is more exact than these.
_COUNTLIKE_UNITS = {"serving", "piece", "pieces", "củ", "quả", "trái", "con", "miếng", "can", "tin"}

# Lines that recipe sites leave out of their own nutrition figures.
_NOT_COUNTED = re.compile(
    r"\b(to serve|for serving|to garnish|for garnish|for frying|for greasing|for dusting|"
    r"optional|to taste)\b", re.IGNORECASE)

# English preparation / size words. Leading ones are dropped; the name is cut at the first
# one that follows the food word ("onion finely chopped" -> "onion").
_PREP_WORDS = (
    "chopped|sliced|diced|crushed|grated|minced|peeled|deseeded|seeded|halved|drained|rinsed|"
    "beaten|softened|melted|cubed|trimmed|cut|roughly|finely|thinly|coarsely|juiced|zested|"
    "torn|shredded|quartered|removed|plus|for|to|at|into|separated|picked|washed|warmed|"
    "lightly|freshly|squeezed|mashed|crumbled|bashed|pitted|stoned|cored|sifted|room"
)
_LEADING_WORDS = (
    "large|small|medium|heaped|level|rounded|generous|good|handful|of|fresh|dried|frozen|"
    "ripe|skinless|boneless|skin-on|bone-in|extra|whole|thick|thin|" + _PREP_WORDS
)
_LEADING_RE = re.compile(rf"^(?:(?:{_LEADING_WORDS})\b[\s,-]*)+", re.IGNORECASE)
_CUT_RE = re.compile(rf"[\s,]+(?:{_PREP_WORDS})\b.*$", re.IGNORECASE)
_PACKAGING_RE = re.compile(
    r"^(?:cans?|tins?|pouch(?:es)?|block|packs?|packets?|jars?|bags?|tubs?|cartons?|bunch(?:es)?|sheets?)\s+(?:of\s+)?",
    re.IGNORECASE)


def _clean_english_name(name: str, unit: str) -> str:
    """Drop English size/preparation words so the food can be matched.

    Only ASCII names are touched; Vietnamese names keep their wording.
    """
    if not name or not name.isascii():
        return name
    cleaned = _LEADING_RE.sub("", name).strip()
    canned = bool(re.match(r"^(?:cans?|tins?)\s", cleaned, re.IGNORECASE))
    cleaned = _PACKAGING_RE.sub("", cleaned).strip()
    cleaned = _LEADING_RE.sub("", cleaned).strip()
    cleaned = _CUT_RE.sub("", cleaned).strip(" ,-")
    if canned and cleaned:
        # A can's weight includes its liquid; "canned ..." foods are valued as sold.
        cleaned = "canned " + cleaned
    return cleaned or name


def _servings_from_yield(raw: Any) -> int:
    """Number of servings from Schema.org recipeYield.

    Handles "4", ["10", "1 loaf"], "Serves 4-6", "Makes 12" and
    "2 potpies (8 servings each)" (= 16).
    """
    values = raw if isinstance(raw, list) else [raw]
    texts = [str(v) for v in values if v not in (None, "")]
    if not texts:
        return 1
    # Prefer an entry that talks about servings, then a bare number.
    texts.sort(key=lambda t: (0 if re.search(r"serv|người|phần", t, re.I) else
                              1 if re.fullmatch(r"\s*\d+\s*", t) else 2))
    text = texts[0]
    each = re.search(r"(\d+)\D+?\(?\s*(\d+)\s*servings?\s+each", text, re.I)
    if each:
        return max(1, int(each.group(1)) * int(each.group(2)))
    near = re.search(r"(\d+)\s*(?:servings?|người|phần)", text, re.I)
    m = near or re.search(r"\d+", text)
    return max(1, int(m.group(1) if near else m.group())) if m else 1


class RecipeExtractor:
    
    @staticmethod
    def parse_ingredient_line(raw_text: str) -> IngredientItem:
        """Parse one ingredient line (see _parse_ingredient_line_impl), then tidy the name.

        Vietnamese pages often write "Thịt ba chỉ: 500g". The quantity is found correctly,
        but the colon used to stay on the name ("Thịt ba chỉ:").
        """
        # Checkbox / bullet glyphs some recipe plugins put in front ("▢ 1½ cups ...").
        text = re.sub(r"^[^\w½¼¾⅓⅔⅛(]+", "", raw_text or "")
        # "1 heaped tsp", "6 to 7 cups", "4 spoonfuls": tidy before parsing.
        text = re.sub(r'^(\s*[\d½¼¾⅓⅔./-]+)\s+(?:heaped|level|rounded|generous|scant)\s+', r'\1 ', text, flags=re.I)
        text = re.sub(r'(?<=\d)\s+to\s+(?=\d)', '-', text)
        text = re.sub(r'\b(?:dessert)?spoonfuls?\b', 'tbsp', text, flags=re.I)
        # "a pinch of salt", "knob of butter", "handful frozen peas", "small bunch parsley"
        m_amount = re.match(r'^\s*(?:an?\s+)?(?:small\s+|large\s+|big\s+)?'
                            r'(pinch|knob|handful|bunch|sprig|dash|splash|drizzle|thumb-sized piece|little)'
                            r'(?:es|s)?\s+(?:of\s+)?(.+)$', text, re.I)
        if m_amount and not re.match(r'^\s*\d', text):
            unit_word = m_amount.group(1).lower()
            item = IngredientItem(raw_text=raw_text, name=m_amount.group(2).strip(), quantity=1.0,
                                  unit="pinch" if unit_word == "little" else unit_word)
            if _NOT_COUNTED.search(raw_text or ""):
                item.unit = "pinch"
            item.name = _clean_english_name(item.name, item.unit)
            return item
        # "2 x 400g cans tomatoes" / "½ x 250g block halloumi": the real amount is N × M.
        m_mult = re.match(
            r'^\s*(\d+(?:\.\d+)?|[½¼¾⅓⅔])\s*[x×]\s*(\d+(?:\.\d+)?)\s*(g|kg|ml|l|oz)(?![^\W\d_])\s*(.*)$',
            text, re.IGNORECASE)
        if m_mult:
            frac = {"½": 0.5, "¼": 0.25, "¾": 0.75, "⅓": 0.33, "⅔": 0.67}
            n = frac.get(m_mult.group(1)) or float(m_mult.group(1))
            text = f"{n * float(m_mult.group(2)):g}{m_mult.group(3)} {m_mult.group(4)}"

        item = RecipeExtractor._parse_ingredient_line_impl(text)
        item.raw_text = raw_text
        item.name = re.sub(r"\s*[:：]+\s*$", "", item.name or "").strip()

        # "2 onions (320g), finely chopped": the weight in brackets beats a count estimate.
        if item.unit in _COUNTLIKE_UNITS:
            m_paren = re.search(
                r'\((?:about|approx\.?|around|roughly|khoảng)?\s*(\d+(?:\.\d+)?)(?:\s*-\s*(\d+(?:\.\d+)?))?'
                r'\s*(g|kg|ml)\b([^)]*)\)', raw_text or "", re.IGNORECASE)
            if m_paren:
                low = float(m_paren.group(1))
                high = float(m_paren.group(2)) if m_paren.group(2) else low
                weight = (low + high) / 2 * (1000.0 if m_paren.group(3).lower() == "kg" else 1.0)
                if re.search(r'\beach\b|\bmỗi\b', m_paren.group(4) or "", re.I):
                    weight *= item.quantity
                item.quantity = weight
                item.unit = "ml" if m_paren.group(3).lower() == "ml" else "g"

        # Garnishes and "to serve" extras are not counted (recipe sites leave them out too).
        if _NOT_COUNTED.search(raw_text or ""):
            item.quantity, item.unit = 1.0, "pinch"

        item.name = _clean_english_name(item.name, item.unit)
        # "Dough for double-crust pie" is two crusts.
        if item.unit == "serving" and re.search(r"double[- ]crust", raw_text or "", re.IGNORECASE):
            item.quantity *= 2
        return item

    @staticmethod
    def _parse_ingredient_line_impl(raw_text: str) -> IngredientItem:
        """
        Bilingual ingredient parser supporting both English and Vietnamese formats:
        - English: [quantity] [unit] [ingredient_name] (e.g. '200g chicken breast', '2 tbsp sugar')
        - Vietnamese: [ingredient_name] [quantity] [unit] (e.g. 'Thịt heo 1 kg', 'Tỏi 5 tép', 'Cam 1 quả')
        - Vietnamese vague quantities: 'Muối ăn 1 ít', 'Nước lọc 1 ít', 'Tiêu vừa đủ'
        """
        text = re.sub(r'\s+', ' ', raw_text).strip()
        if not text:
            return IngredientItem(raw_text=raw_text, name="", quantity=1.0, unit="serving")

        # 1. Strip leading bullet points & numbered list prefixes
        text = re.sub(r'^[•\-\+\*#]+\s*', '', text)
        text = re.sub(r'^\d+[\.\/]\s+(?=[^\d])', '', text).strip()

        # 2. Extract note in parenthesis: "(cốt lếch/sườn mỡ/thịt nạc dăm)", "(lấy nước)"
        text = re.sub(r'\(.*?\)', '', text).strip()

        # 3. Clean common trailing culinary notes
        text = re.sub(r'[,;]\s*(minced|chopped|diced|sliced|cooked|rửa sạch|thái mỏng|băm nhỏ|đập dập|to taste).*', '', text, flags=re.IGNORECASE).strip()

        # 4. Check for vague phrases in Vietnamese/English
        vague_phrases = [
            "1 ít", "một ít", "ít", "chút", "chút xíu", "vừa đủ", "nêm nếm", "tùy thích", "tuỳ thích",
            "to taste", "as needed", "optional"
        ]
        for vague in vague_phrases:
            pattern_suffix = rf'^(.*?)\s+{re.escape(vague)}$'
            m_suf = re.match(pattern_suffix, text, re.IGNORECASE)
            if m_suf:
                name_cand = m_suf.group(1).strip()
                if name_cand:
                    return IngredientItem(raw_text=raw_text, name=name_cand, quantity=1.0, unit="pinch")
            pattern_prefix = rf'^{re.escape(vague)}\s+(.*?)$'
            m_pre = re.match(pattern_prefix, text, re.IGNORECASE)
            if m_pre:
                name_cand = m_pre.group(1).strip()
                if name_cand:
                    return IngredientItem(raw_text=raw_text, name=name_cand, quantity=1.0, unit="pinch")

        # 4b. Numbers as Vietnamese words, and ranges written with a dash.
        #     "vài nhánh" -> "3 nhánh", "một củ" -> "1 củ", "2–3 quả" -> "2-3 quả".
        #     Words are only replaced when a unit follows, so "năm" (year) and "ba" in a name are safe.
        text = re.sub(r'(?<=\d)\s*[–—]\s*(?=\d)', '-', text)
        text = re.sub(
            rf'(?<!\w)(một\s+vài|vài|mấy|một|hai|ba|bốn|nửa)\s+(?=(?:{_UNIT_WORDS})(?!\w))',
            lambda m: _NUMBER_WORDS[re.sub(r'\s+', ' ', m.group(1).lower())] + ' ',
            text, flags=re.IGNORECASE,
        )

        # 5. Unit list for matching
        vn_units = [
            # Multi-word units first
            "muỗng cà phê", "muỗng cafe", "thìa cà phê", "thìa cafe",
            "muỗng canh", "thìa canh", "muỗng ăn",
            "clove of garlic", "tablespoon", "tablespoons", "teaspoon", "teaspoons",
            # Single-word units
            "muỗng", "thìa", "chén", "bát", "ly", "cốc",
            "tép", "củ", "cây", "quả", "trái", "lát", "miếng", "khúc", "búp", "nhánh", "nhành",
            "con", "hộp", "lon", "gói", "bó", "nắm",
            "kg", "kí", "ký", "lạng", "gam", "gram", "grams", "gr", "g",
            "ml", "lít", "lit", "l",
            "oz", "ounce", "ounces", "lb", "lbs", "pound", "tbsp", "tsp", "cup", "cups",
            "clove", "cloves", "slice", "slices", "piece", "pieces", "pinch", "can", "tin"
        ]
        units_sorted = sorted(vn_units, key=len, reverse=True)
        units_regex = "|".join(re.escape(u) for u in units_sorted)
        num_pattern = r'[\d\.\,\/\s\-½⅓¼¾⅔]+'

        def parse_num(s: str) -> float:
            s_clean = s.strip().replace(",", ".")
            # Mixed numbers: "1-3/4", "1 1/2" (US style).
            mixed = re.fullmatch(r'(\d+)[\s-]+(\d+)\s*/\s*(\d+)', s_clean)
            if mixed:
                return float(mixed.group(1)) + float(mixed.group(2)) / float(mixed.group(3))
            # "2-3" / "300 - 400": buy enough for the larger figure.
            span = re.fullmatch(r'(\d+(?:\.\d+)?)\s*-\s*(\d+(?:\.\d+)?)', s_clean)
            if span:
                return max(float(span.group(1)), float(span.group(2)))
            fraction_map = {"½": 0.5, "⅓": 0.33, "¼": 0.25, "¾": 0.75, "⅔": 0.67}
            for f_char, f_val in fraction_map.items():
                if f_char in s_clean:
                    s_rem = s_clean.replace(f_char, "").strip()
                    return f_val + (float(s_rem) if s_rem else 0.0)
            if "/" in s_clean:
                parts = s_clean.split("/")
                return float(parts[0]) / float(parts[1])
            return float(s_clean)

        # 6. Pattern 1 (Vietnamese style): [Ingredient Name] [Quantity] [Unit]
        # E.g. "Thịt heo 1 kg", "Tỏi 5 tép", "Đường 1 muỗng canh", "Cam 1 quả"
        vn_pattern = rf'^(.*?)\s+({num_pattern})\s*({units_regex})$'
        m_vn = re.match(vn_pattern, text, re.IGNORECASE)
        if m_vn:
            name_cand, qty_cand, unit_cand = m_vn.groups()
            name_cand = name_cand.strip()
            if name_cand:
                try:
                    qty = parse_num(qty_cand)
                    return IngredientItem(
                        raw_text=raw_text,
                        name=name_cand,
                        quantity=max(0.01, qty),
                        unit=unit_cand.strip().lower()
                    )
                except Exception:
                    pass

        # 7. Pattern 2 (Western / Mixed style): [Quantity] [Unit] [Ingredient Name]
        # E.g. "200g chicken breast", "2 tbsp olive oil", "5 tép tỏi", "1 kg thịt heo"
        # The unit must end the word: "2 large eggs" is not "2 l" + "arge eggs".
        en_pattern = rf'^({num_pattern})\s*(?:({units_regex})(?![^\W\d_]))?\s*(.*)$'
        m_en = re.match(en_pattern, text, re.IGNORECASE)
        if m_en:
            qty_cand, unit_cand, name_cand = m_en.groups()
            if name_cand and name_cand.strip():
                try:
                    qty = parse_num(qty_cand) if qty_cand else 1.0
                    unit = unit_cand.strip().lower() if unit_cand else "serving"
                    return IngredientItem(
                        raw_text=raw_text,
                        name=name_cand.strip(),
                        quantity=max(0.01, qty),
                        unit=unit
                    )
                except Exception:
                    pass

        # 8. Fallback
        return IngredientItem(
            raw_text=raw_text,
            name=text,
            quantity=1.0,
            unit="serving"
        )

    @staticmethod
    def extract_from_json_ld(html_content: str) -> Optional[Dict[str, Any]]:
        """Layer 1: Schema.org Recipe JSON-LD extraction"""
        soup = BeautifulSoup(html_content, 'html.parser')
        scripts = soup.find_all('script', type='application/ld+json')
        
        for script in scripts:
            try:
                if not script.string:
                    continue
                data = json.loads(script.string)
                
                # Check graph format
                candidates = []
                if isinstance(data, dict):
                    if data.get("@type") == "Recipe" or "Recipe" in str(data.get("@type")):
                        candidates.append(data)
                    elif "@graph" in data:
                        candidates.extend([item for item in data["@graph"] if item.get("@type") == "Recipe" or "Recipe" in str(item.get("@type"))])
                elif isinstance(data, list):
                    candidates.extend([item for item in data if isinstance(item, dict) and (item.get("@type") == "Recipe" or "Recipe" in str(item.get("@type")))])
                    
                if candidates:
                    recipe = candidates[0]
                    # Extract servings
                    servings = _servings_from_yield(recipe.get("recipeYield", 1))
                    
                    # Extract ingredients
                    raw_ingredients = recipe.get("recipeIngredient", [])
                    parsed_ingredients = [RecipeExtractor.parse_ingredient_line(line) for line in raw_ingredients if line]
                    
                    # Extract instructions
                    raw_instructions = recipe.get("recipeInstructions", [])
                    instructions = []
                    for inst in raw_instructions:
                        if isinstance(inst, dict):
                            instructions.append(inst.get("text", ""))
                        elif isinstance(inst, str):
                            instructions.append(inst)
                            
                    return {
                        "name": recipe.get("name", "Untitled Recipe"),
                        "servings": max(1, servings),
                        "ingredients": parsed_ingredients,
                        "instructions": instructions,
                        "image_url": recipe.get("image", None) if isinstance(recipe.get("image"), str) else (recipe.get("image", {}).get("url") if isinstance(recipe.get("image"), dict) else None),
                        "source": "json-ld"
                    }
            except Exception:
                continue
                
        return None

    @staticmethod
    def extract_from_html(html_content: str, url: Optional[str] = "https://example.com/recipe") -> Dict[str, Any]:
        """Multi-layer extraction: JSON-LD -> recipe-scrapers -> Heuristic DOM parser"""
        # 1. Try JSON-LD
        jsonld_res = RecipeExtractor.extract_from_json_ld(html_content)
        if jsonld_res and jsonld_res.get("ingredients"):
            return jsonld_res
            
        # 2. Try open-source recipe-scrapers
        try:
            scraper = scrape_html(html=html_content, org_url=url)
            title = scraper.title()
            yields = scraper.yields()
            servings_match = re.search(r'\d+', str(yields))
            servings = int(servings_match.group()) if servings_match else 1
            ingredients = scraper.ingredients()
            instructions = scraper.instructions_list()
            
            if ingredients:
                return {
                    "name": title or "Scraped Recipe",
                    "servings": max(1, servings),
                    "ingredients": [RecipeExtractor.parse_ingredient_line(i) for i in ingredients],
                    "instructions": instructions or [],
                    "image_url": scraper.image() if hasattr(scraper, 'image') else None,
                    "source": "recipe-scrapers"
                }
        except Exception:
            pass
            
        # 3. Layer 2: Heuristic DOM parser
        soup = BeautifulSoup(html_content, 'html.parser')
        
        # Find title
        title_el = soup.find('h1')
        title = title_el.get_text(strip=True) if title_el else "Detected Recipe"
        
        # Find ingredients list
        ingredients = []
        
        # 3.1 Try itemprop recipeIngredient
        itemprop_items = soup.find_all(attrs={"itemprop": re.compile(r"ingredient", re.I)})
        if itemprop_items:
            for item in itemprop_items:
                text = item.get_text(strip=True)
                if text:
                    ingredients.append(RecipeExtractor.parse_ingredient_line(text))
                    
        # 3.2 Try common recipe CSS classes / IDs
        if not ingredients:
            common_items = soup.select('.ingredient-item, .ingredient__details, [data-ingredient], ol#recipe-ingredients li, ul#recipe-ingredients li, div#ingredients li')
            for item in common_items:
                text = item.get_text(strip=True)
                if text:
                    ingredients.append(RecipeExtractor.parse_ingredient_line(text))

        # 3.3 Heuristic search for ul/ol in containers mentioning 'ingredient' or 'nguyên liệu'
        if not ingredients:
            for ul in soup.find_all(['ul', 'ol']):
                parent_text = ul.parent.get_text(strip=True).lower() if ul.parent else ""
                if "ingredient" in parent_text or "nguyên liệu" in parent_text:
                    for li in ul.find_all('li'):
                        text = li.get_text(strip=True)
                        if text:
                            ingredients.append(RecipeExtractor.parse_ingredient_line(text))
                    if ingredients:
                        break
                    
        return {
            "name": title,
            "servings": 1,
            "ingredients": ingredients,
            "instructions": [],
            "source": "heuristic-dom"
        }
