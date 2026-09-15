import json
import re
from typing import Dict, Any, List, Optional
from bs4 import BeautifulSoup
from recipe_scrapers import scrape_html
from app.schemas.recipe import IngredientItem

class RecipeExtractor:
    
    @staticmethod
    def parse_ingredient_line(raw_text: str) -> IngredientItem:
        """
        Extract quantity, unit, and food name from raw text line:
        Examples:
        - "200g chicken breast" -> quantity=200, unit='g', name='chicken breast'
        - "2 tbsp olive oil" -> quantity=2, unit='tbsp', name='olive oil'
        - "3 cloves garlic, minced" -> quantity=3, unit='clove', name='garlic'
        - "1 cup cooked pasta" -> quantity=1, unit='cup', name='pasta'
        - "salt and pepper to taste" -> quantity=1, unit='pinch', name='salt and pepper'
        """
        text = raw_text.strip()
        
        # Match pattern: [quantity] [unit] [ingredient_name]
        # Supports numbers like 1, 2.5, 1/2, 3/4
        pattern = r'^([\d\.\/\s\-½⅓¼¾⅔]+)?\s*([a-zA-Z]+)?\s*(.*)$'
        match = re.match(pattern, text)
        
        quantity = 1.0
        unit = "serving"
        name = text
        
        if match:
            qty_str, unit_candidate, name_candidate = match.groups()
            
            # Parse quantity
            if qty_str:
                qty_str = qty_str.strip()
                # Handle unicode fractions
                fraction_map = {"½": 0.5, "⅓": 0.33, "¼": 0.25, "¾": 0.75, "⅔": 0.67}
                for f_char, f_val in fraction_map.items():
                    if f_char in qty_str:
                        qty_str = qty_str.replace(f_char, "").strip()
                        quantity = f_val + (float(qty_str) if qty_str else 0.0)
                        break
                else:
                    if "/" in qty_str:
                        parts = qty_str.split("/")
                        try:
                            quantity = float(parts[0]) / float(parts[1])
                        except Exception:
                            quantity = 1.0
                    else:
                        try:
                            quantity = float(qty_str)
                        except Exception:
                            quantity = 1.0
                            
            # Known unit keywords
            known_units = {
                "g", "gram", "grams", "kg", "kilogram", "oz", "ounce", "ounces",
                "lb", "lbs", "pound", "tbsp", "tablespoon", "tablespoons",
                "tsp", "teaspoon", "teaspoons", "cup", "cups", "ml", "l",
                "clove", "cloves", "slice", "slices", "piece", "pieces", "pinch", "can"
            }
            
            if unit_candidate and unit_candidate.lower() in known_units:
                unit = unit_candidate.lower().rstrip("s")
                name = name_candidate.strip() if name_candidate else name
            elif unit_candidate:
                # If unit_candidate is part of ingredient name (e.g., "chicken breast")
                name = f"{unit_candidate} {name_candidate}".strip()
                
        # Clean extra notes like "minced", "chopped", "diced"
        name_clean = re.sub(r'[,;]\s*(minced|chopped|diced|sliced|cooked|boneless|skinless|to taste).*', '', name, flags=re.IGNORECASE).strip()
        if not name_clean:
            name_clean = name
            
        return IngredientItem(
            raw_text=raw_text,
            name=name_clean,
            quantity=max(0.1, quantity),
            unit=unit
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
                    servings_raw = recipe.get("recipeYield", 1)
                    if isinstance(servings_raw, list) and servings_raw:
                        servings_raw = servings_raw[0]
                    servings_match = re.search(r'\d+', str(servings_raw))
                    servings = int(servings_match.group()) if servings_match else 1
                    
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
