"""
Extended Food Nutrition Database — 200+ Foods
==============================================
Source: Based on USDA FoodData Central & peer-reviewed references.
Basis: All values are per 100g of the food (unless noted).

IMPORTANT RULES:
- All values are REFERENCE ESTIMATES, not guaranteed to be medically exact.
- Source field indicates provenance: "USDA_ref" = based on USDA data, "Internal" = general reference.
- Do NOT label "USDA" unless data was directly retrieved from USDA API.
- Each entry includes 'aliases' for improved food matching.
- Category system enables sanity thresholds per food group.

Maintained by: AI Nutrition Assistant project
Last updated: 2026-09-21
"""

from typing import Dict, Any, List

# ─────────────────────────────────────────────
# Data schema for each food item
# ─────────────────────────────────────────────
# {
#   "id": str,
#   "name": str,
#   "aliases": List[str],        # alternative names for matching
#   "category": str,             # one of CATEGORIES below
#   "calories_per_100g": float,
#   "protein_per_100g": float,
#   "carbs_per_100g": float,
#   "fat_per_100g": float,
#   "fiber_per_100g": float,
#   "source": str,               # "USDA_ref" | "Internal"
#   "notes": str                 # optional clarification (e.g. cooked vs raw)
# }

CATEGORIES = [
    "meat",
    "seafood",
    "poultry",
    "eggs",
    "dairy",
    "grains",
    "flour_baking",
    "vegetables",
    "fruits",
    "oils_fats",
    "sauces_condiments",
    "spices_herbs",
    "vietnamese_foods",
    "desserts_sweets",
    "nuts_seeds",
    "legumes",
    "beverages",
]

FOOD_DATABASE_EXTENDED: List[Dict[str, Any]] = [

    # ──────────────────────────────────
    # CATEGORY: meat
    # ──────────────────────────────────
    {
        "id": "meat_001",
        "name": "beef",
        "aliases": ["beef tenderloin", "thịt bò", "ground beef", "minced beef", "lean beef"],
        "category": "meat",
        "calories_per_100g": 250.0,
        "protein_per_100g": 26.0,
        "carbs_per_100g": 0.0,
        "fat_per_100g": 15.0,
        "fiber_per_100g": 0.0,
        "source": "USDA_ref",
        "notes": "Average for lean beef cuts, raw weight"
    },
    {
        "id": "meat_002",
        "name": "beef tenderloin",
        "aliases": ["filet mignon", "beef fillet", "thăn bò"],
        "category": "meat",
        "calories_per_100g": 215.0,
        "protein_per_100g": 28.0,
        "carbs_per_100g": 0.0,
        "fat_per_100g": 11.0,
        "fiber_per_100g": 0.0,
        "source": "USDA_ref",
        "notes": "Lean tenderloin, raw"
    },
    {
        "id": "meat_003",
        "name": "pork",
        "aliases": ["thịt heo", "thịt lợn", "pork loin", "pork belly", "pork shoulder"],
        "category": "meat",
        "calories_per_100g": 242.0,
        "protein_per_100g": 27.0,
        "carbs_per_100g": 0.0,
        "fat_per_100g": 14.0,
        "fiber_per_100g": 0.0,
        "source": "USDA_ref",
        "notes": "Average lean pork, raw"
    },
    {
        "id": "meat_004",
        "name": "pork belly",
        "aliases": ["ba chỉ heo", "ba rọi"],
        "category": "meat",
        "calories_per_100g": 518.0,
        "protein_per_100g": 9.3,
        "carbs_per_100g": 0.0,
        "fat_per_100g": 53.0,
        "fiber_per_100g": 0.0,
        "source": "USDA_ref",
        "notes": "Raw pork belly, high fat"
    },
    {
        "id": "meat_005",
        "name": "lamb",
        "aliases": ["thịt cừu", "lamb chop", "mutton"],
        "category": "meat",
        "calories_per_100g": 294.0,
        "protein_per_100g": 25.0,
        "carbs_per_100g": 0.0,
        "fat_per_100g": 21.0,
        "fiber_per_100g": 0.0,
        "source": "USDA_ref",
        "notes": "Average lamb cuts, raw"
    },
    {
        "id": "meat_006",
        "name": "bacon",
        "aliases": ["smoked bacon", "thịt xông khói"],
        "category": "meat",
        "calories_per_100g": 541.0,
        "protein_per_100g": 37.0,
        "carbs_per_100g": 1.4,
        "fat_per_100g": 42.0,
        "fiber_per_100g": 0.0,
        "source": "USDA_ref",
        "notes": "Cured smoked bacon, raw"
    },
    {
        "id": "meat_007",
        "name": "ground beef",
        "aliases": ["minced beef", "beef mince", "thịt bò xay"],
        "category": "meat",
        "calories_per_100g": 215.0,
        "protein_per_100g": 26.0,
        "carbs_per_100g": 0.0,
        "fat_per_100g": 12.0,
        "fiber_per_100g": 0.0,
        "source": "USDA_ref",
        "notes": "80/20 ground beef, raw"
    },

    # ──────────────────────────────────
    # CATEGORY: seafood
    # ──────────────────────────────────
    {
        "id": "seafood_001",
        "name": "salmon",
        "aliases": ["cá hồi", "atlantic salmon", "pacific salmon"],
        "category": "seafood",
        "calories_per_100g": 208.0,
        "protein_per_100g": 20.0,
        "carbs_per_100g": 0.0,
        "fat_per_100g": 13.0,
        "fiber_per_100g": 0.0,
        "source": "USDA_ref",
        "notes": "Raw Atlantic salmon"
    },
    {
        "id": "seafood_002",
        "name": "tuna",
        "aliases": ["cá ngừ", "cá thu ngừ", "yellowfin tuna"],
        "category": "seafood",
        "calories_per_100g": 130.0,
        "protein_per_100g": 28.0,
        "carbs_per_100g": 0.0,
        "fat_per_100g": 1.0,
        "fiber_per_100g": 0.0,
        "source": "USDA_ref",
        "notes": "Raw yellowfin tuna"
    },
    {
        "id": "seafood_003",
        "name": "shrimp",
        "aliases": ["tôm", "tôm sú", "prawn", "prawns"],
        "category": "seafood",
        "calories_per_100g": 99.0,
        "protein_per_100g": 24.0,
        "carbs_per_100g": 0.2,
        "fat_per_100g": 0.3,
        "fiber_per_100g": 0.0,
        "source": "USDA_ref",
        "notes": "Raw shrimp"
    },
    {
        "id": "seafood_004",
        "name": "squid",
        "aliases": ["mực", "calamari"],
        "category": "seafood",
        "calories_per_100g": 92.0,
        "protein_per_100g": 15.6,
        "carbs_per_100g": 3.1,
        "fat_per_100g": 1.4,
        "fiber_per_100g": 0.0,
        "source": "USDA_ref",
        "notes": "Raw squid"
    },
    {
        "id": "seafood_005",
        "name": "crab",
        "aliases": ["cua", "cua biển", "blue crab"],
        "category": "seafood",
        "calories_per_100g": 87.0,
        "protein_per_100g": 18.0,
        "carbs_per_100g": 0.0,
        "fat_per_100g": 1.1,
        "fiber_per_100g": 0.0,
        "source": "USDA_ref",
        "notes": "Raw crab meat"
    },
    {
        "id": "seafood_006",
        "name": "fish",
        "aliases": ["cá", "white fish", "tilapia", "cod", "cá tra"],
        "category": "seafood",
        "calories_per_100g": 96.0,
        "protein_per_100g": 20.0,
        "carbs_per_100g": 0.0,
        "fat_per_100g": 1.7,
        "fiber_per_100g": 0.0,
        "source": "Internal",
        "notes": "Generic white fish reference"
    },
    {
        "id": "seafood_007",
        "name": "mackerel",
        "aliases": ["cá thu", "atlantic mackerel"],
        "category": "seafood",
        "calories_per_100g": 205.0,
        "protein_per_100g": 19.0,
        "carbs_per_100g": 0.0,
        "fat_per_100g": 13.9,
        "fiber_per_100g": 0.0,
        "source": "USDA_ref",
        "notes": "Raw atlantic mackerel"
    },

    # ──────────────────────────────────
    # CATEGORY: poultry
    # ──────────────────────────────────
    {
        "id": "poultry_001",
        "name": "chicken breast",
        "aliases": ["ức gà", "chicken fillet", "boneless chicken breast", "chicken white meat"],
        "category": "poultry",
        "calories_per_100g": 165.0,
        "protein_per_100g": 31.0,
        "carbs_per_100g": 0.0,
        "fat_per_100g": 3.6,
        "fiber_per_100g": 0.0,
        "source": "USDA_ref",
        "notes": "Raw skinless chicken breast"
    },
    {
        "id": "poultry_002",
        "name": "chicken",
        "aliases": ["thịt gà", "whole chicken", "chicken meat"],
        "category": "poultry",
        "calories_per_100g": 180.0,
        "protein_per_100g": 28.0,
        "carbs_per_100g": 0.0,
        "fat_per_100g": 7.0,
        "fiber_per_100g": 0.0,
        "source": "USDA_ref",
        "notes": "Average chicken, skin removed, raw"
    },
    {
        "id": "poultry_003",
        "name": "chicken thigh",
        "aliases": ["đùi gà", "chicken leg"],
        "category": "poultry",
        "calories_per_100g": 209.0,
        "protein_per_100g": 26.0,
        "carbs_per_100g": 0.0,
        "fat_per_100g": 11.0,
        "fiber_per_100g": 0.0,
        "source": "USDA_ref",
        "notes": "Raw skinless chicken thigh"
    },
    {
        "id": "poultry_004",
        "name": "duck",
        "aliases": ["vịt", "thịt vịt"],
        "category": "poultry",
        "calories_per_100g": 337.0,
        "protein_per_100g": 19.0,
        "carbs_per_100g": 0.0,
        "fat_per_100g": 28.0,
        "fiber_per_100g": 0.0,
        "source": "USDA_ref",
        "notes": "Raw duck with skin"
    },
    {
        "id": "poultry_005",
        "name": "turkey",
        "aliases": ["gà tây", "turkey breast"],
        "category": "poultry",
        "calories_per_100g": 135.0,
        "protein_per_100g": 30.0,
        "carbs_per_100g": 0.0,
        "fat_per_100g": 1.0,
        "fiber_per_100g": 0.0,
        "source": "USDA_ref",
        "notes": "Raw turkey breast, skinless"
    },

    # ──────────────────────────────────
    # CATEGORY: eggs
    # ──────────────────────────────────
    {
        "id": "eggs_001",
        "name": "egg",
        "aliases": ["eggs", "chicken egg", "trứng", "trứng gà", "whole egg"],
        "category": "eggs",
        "calories_per_100g": 143.0,
        "protein_per_100g": 12.6,
        "carbs_per_100g": 0.7,
        "fat_per_100g": 9.5,
        "fiber_per_100g": 0.0,
        "source": "USDA_ref",
        "notes": "Whole raw chicken egg. 1 large egg ≈ 50g"
    },
    {
        "id": "eggs_002",
        "name": "egg white",
        "aliases": ["lòng trắng trứng", "egg whites"],
        "category": "eggs",
        "calories_per_100g": 52.0,
        "protein_per_100g": 10.9,
        "carbs_per_100g": 0.7,
        "fat_per_100g": 0.2,
        "fiber_per_100g": 0.0,
        "source": "USDA_ref",
        "notes": "Raw egg whites only"
    },
    {
        "id": "eggs_003",
        "name": "egg yolk",
        "aliases": ["lòng đỏ trứng"],
        "category": "eggs",
        "calories_per_100g": 322.0,
        "protein_per_100g": 16.0,
        "carbs_per_100g": 1.8,
        "fat_per_100g": 26.5,
        "fiber_per_100g": 0.0,
        "source": "USDA_ref",
        "notes": "Raw egg yolks only"
    },
    {
        "id": "eggs_004",
        "name": "quail egg",
        "aliases": ["trứng cút", "quail eggs"],
        "category": "eggs",
        "calories_per_100g": 158.0,
        "protein_per_100g": 13.1,
        "carbs_per_100g": 0.4,
        "fat_per_100g": 11.1,
        "fiber_per_100g": 0.0,
        "source": "USDA_ref",
        "notes": "Whole raw quail egg. 1 quail egg ≈ 9–10g"
    },

    # ──────────────────────────────────
    # CATEGORY: dairy
    # ──────────────────────────────────
    {
        "id": "dairy_001",
        "name": "milk",
        "aliases": ["sữa", "whole milk", "cow milk", "sữa tươi"],
        "category": "dairy",
        "calories_per_100g": 61.0,
        "protein_per_100g": 3.2,
        "carbs_per_100g": 4.8,
        "fat_per_100g": 3.3,
        "fiber_per_100g": 0.0,
        "source": "USDA_ref",
        "notes": "Whole cow milk"
    },
    {
        "id": "dairy_002",
        "name": "heavy cream",
        "aliases": ["whipping cream", "heavy whipping cream", "kem tươi", "kem đánh bông"],
        "category": "dairy",
        "calories_per_100g": 340.0,
        "protein_per_100g": 2.0,
        "carbs_per_100g": 2.8,
        "fat_per_100g": 36.0,
        "fiber_per_100g": 0.0,
        "source": "USDA_ref",
        "notes": "Heavy whipping cream (36% fat). 1 tbsp ≈ 15ml ≈ 15.6g"
    },
    {
        "id": "dairy_003",
        "name": "cream cheese",
        "aliases": ["phô mai kem", "Philadelphia cream cheese"],
        "category": "dairy",
        "calories_per_100g": 342.0,
        "protein_per_100g": 6.2,
        "carbs_per_100g": 4.1,
        "fat_per_100g": 34.0,
        "fiber_per_100g": 0.0,
        "source": "USDA_ref",
        "notes": "Regular cream cheese"
    },
    {
        "id": "dairy_004",
        "name": "parmesan cheese",
        "aliases": ["parmigiano", "parmesan"],
        "category": "dairy",
        "calories_per_100g": 431.0,
        "protein_per_100g": 38.0,
        "carbs_per_100g": 4.1,
        "fat_per_100g": 29.0,
        "fiber_per_100g": 0.0,
        "source": "USDA_ref",
        "notes": "Hard grated Parmesan"
    },
    {
        "id": "dairy_005",
        "name": "cheddar cheese",
        "aliases": ["cheddar", "phô mai cheddar"],
        "category": "dairy",
        "calories_per_100g": 403.0,
        "protein_per_100g": 25.0,
        "carbs_per_100g": 1.3,
        "fat_per_100g": 33.0,
        "fiber_per_100g": 0.0,
        "source": "USDA_ref",
        "notes": "Regular cheddar"
    },
    {
        "id": "dairy_006",
        "name": "cheese",
        "aliases": ["phô mai", "fromage"],
        "category": "dairy",
        "calories_per_100g": 350.0,
        "protein_per_100g": 22.0,
        "carbs_per_100g": 2.0,
        "fat_per_100g": 28.0,
        "fiber_per_100g": 0.0,
        "source": "Internal",
        "notes": "Generic cheese average"
    },
    {
        "id": "dairy_007",
        "name": "mozzarella",
        "aliases": ["mozzarella cheese", "phô mai mozzarella"],
        "category": "dairy",
        "calories_per_100g": 280.0,
        "protein_per_100g": 22.0,
        "carbs_per_100g": 2.2,
        "fat_per_100g": 17.0,
        "fiber_per_100g": 0.0,
        "source": "USDA_ref",
        "notes": "Whole milk mozzarella"
    },
    {
        "id": "dairy_008",
        "name": "yogurt",
        "aliases": ["sữa chua", "plain yogurt", "greek yogurt"],
        "category": "dairy",
        "calories_per_100g": 59.0,
        "protein_per_100g": 10.0,
        "carbs_per_100g": 3.6,
        "fat_per_100g": 0.4,
        "fiber_per_100g": 0.0,
        "source": "USDA_ref",
        "notes": "Low-fat plain yogurt"
    },
    {
        "id": "dairy_009",
        "name": "condensed milk",
        "aliases": ["sữa đặc", "sweetened condensed milk"],
        "category": "dairy",
        "calories_per_100g": 321.0,
        "protein_per_100g": 8.0,
        "carbs_per_100g": 54.0,
        "fat_per_100g": 8.7,
        "fiber_per_100g": 0.0,
        "source": "USDA_ref",
        "notes": "Sweetened condensed milk"
    },
    {
        "id": "dairy_010",
        "name": "coconut milk",
        "aliases": ["nước cốt dừa", "coconut cream"],
        "category": "dairy",
        "calories_per_100g": 230.0,
        "protein_per_100g": 2.3,
        "carbs_per_100g": 5.5,
        "fat_per_100g": 23.8,
        "fiber_per_100g": 2.2,
        "source": "USDA_ref",
        "notes": "Canned full-fat coconut milk"
    },

    # ──────────────────────────────────
    # CATEGORY: grains
    # ──────────────────────────────────
    {
        "id": "grains_001",
        "name": "rice",
        "aliases": ["cơm", "cooked rice", "gạo"],
        "category": "grains",
        "calories_per_100g": 130.0,
        "protein_per_100g": 2.7,
        "carbs_per_100g": 28.0,
        "fat_per_100g": 0.3,
        "fiber_per_100g": 0.4,
        "source": "USDA_ref",
        "notes": "Cooked white rice"
    },
    {
        "id": "grains_002",
        "name": "raw rice",
        "aliases": ["gạo sống", "uncooked rice"],
        "category": "grains",
        "calories_per_100g": 365.0,
        "protein_per_100g": 7.1,
        "carbs_per_100g": 80.0,
        "fat_per_100g": 0.7,
        "fiber_per_100g": 1.3,
        "source": "USDA_ref",
        "notes": "Dry uncooked white rice"
    },
    {
        "id": "grains_003",
        "name": "brown rice",
        "aliases": ["gạo lứt"],
        "category": "grains",
        "calories_per_100g": 111.0,
        "protein_per_100g": 2.6,
        "carbs_per_100g": 23.0,
        "fat_per_100g": 0.9,
        "fiber_per_100g": 1.8,
        "source": "USDA_ref",
        "notes": "Cooked brown rice"
    },
    {
        "id": "grains_004",
        "name": "pasta",
        "aliases": ["mì ý", "nui", "mì pasta", "spaghetti", "cooked pasta", "linguine", "fettuccine"],
        "category": "grains",
        "calories_per_100g": 131.0,
        "protein_per_100g": 5.0,
        "carbs_per_100g": 25.0,
        "fat_per_100g": 1.1,
        "fiber_per_100g": 1.8,
        "source": "USDA_ref",
        "notes": "Cooked enriched pasta"
    },
    {
        "id": "grains_005",
        "name": "dry pasta",
        "aliases": ["mì khô", "uncooked pasta", "dry spaghetti"],
        "category": "grains",
        "calories_per_100g": 371.0,
        "protein_per_100g": 13.0,
        "carbs_per_100g": 75.0,
        "fat_per_100g": 1.5,
        "fiber_per_100g": 3.2,
        "source": "USDA_ref",
        "notes": "Dry uncooked pasta"
    },
    {
        "id": "grains_006",
        "name": "bread",
        "aliases": ["bánh mì", "white bread", "sandwich bread"],
        "category": "grains",
        "calories_per_100g": 265.0,
        "protein_per_100g": 9.0,
        "carbs_per_100g": 49.0,
        "fat_per_100g": 3.2,
        "fiber_per_100g": 2.7,
        "source": "USDA_ref",
        "notes": "White enriched bread"
    },
    {
        "id": "grains_007",
        "name": "oats",
        "aliases": ["yến mạch", "rolled oats", "oatmeal"],
        "category": "grains",
        "calories_per_100g": 389.0,
        "protein_per_100g": 16.9,
        "carbs_per_100g": 66.3,
        "fat_per_100g": 6.9,
        "fiber_per_100g": 10.6,
        "source": "USDA_ref",
        "notes": "Dry rolled oats"
    },
    {
        "id": "grains_008",
        "name": "quinoa",
        "aliases": ["hạt quinoa"],
        "category": "grains",
        "calories_per_100g": 120.0,
        "protein_per_100g": 4.4,
        "carbs_per_100g": 21.3,
        "fat_per_100g": 1.9,
        "fiber_per_100g": 2.8,
        "source": "USDA_ref",
        "notes": "Cooked quinoa"
    },
    {
        "id": "grains_009",
        "name": "corn",
        "aliases": ["bắp", "ngô", "sweet corn", "maize"],
        "category": "grains",
        "calories_per_100g": 86.0,
        "protein_per_100g": 3.3,
        "carbs_per_100g": 19.0,
        "fat_per_100g": 1.4,
        "fiber_per_100g": 2.7,
        "source": "USDA_ref",
        "notes": "Sweet corn, cooked"
    },

    # ──────────────────────────────────
    # CATEGORY: flour_baking
    # ──────────────────────────────────
    {
        "id": "baking_001",
        "name": "all-purpose flour",
        "aliases": ["flour", "wheat flour", "plain flour", "bột mì", "bột mỳ"],
        "category": "flour_baking",
        "calories_per_100g": 364.0,
        "protein_per_100g": 10.3,
        "carbs_per_100g": 76.3,
        "fat_per_100g": 1.0,
        "fiber_per_100g": 2.7,
        "source": "USDA_ref",
        "notes": "All-purpose wheat flour. 1 cup flour ≈ 120-130g (not 240g)"
    },
    {
        "id": "baking_002",
        "name": "puff pastry",
        "aliases": ["pastry dough", "pastry shell", "vỏ bánh nướng", "shortcrust pastry"],
        "category": "flour_baking",
        "calories_per_100g": 500.0,
        "protein_per_100g": 6.0,
        "carbs_per_100g": 44.0,
        "fat_per_100g": 33.0,
        "fiber_per_100g": 1.5,
        "source": "Internal",
        "notes": "Commercial puff pastry sheet. High fat due to butter layers. Range 450-550 kcal/100g"
    },
    {
        "id": "baking_003",
        "name": "sugar",
        "aliases": ["white sugar", "granulated sugar", "đường", "đường trắng", "đường kính"],
        "category": "flour_baking",
        "calories_per_100g": 387.0,
        "protein_per_100g": 0.0,
        "carbs_per_100g": 100.0,
        "fat_per_100g": 0.0,
        "fiber_per_100g": 0.0,
        "source": "USDA_ref",
        "notes": "Granulated white sugar"
    },
    {
        "id": "baking_004",
        "name": "brown sugar",
        "aliases": ["đường nâu", "đường vàng"],
        "category": "flour_baking",
        "calories_per_100g": 380.0,
        "protein_per_100g": 0.0,
        "carbs_per_100g": 98.0,
        "fat_per_100g": 0.0,
        "fiber_per_100g": 0.0,
        "source": "USDA_ref",
        "notes": "Packed brown sugar"
    },
    {
        "id": "baking_005",
        "name": "baking powder",
        "aliases": ["bột nở"],
        "category": "flour_baking",
        "calories_per_100g": 53.0,
        "protein_per_100g": 0.0,
        "carbs_per_100g": 28.0,
        "fat_per_100g": 0.0,
        "fiber_per_100g": 0.0,
        "source": "USDA_ref",
        "notes": "Used in small amounts; caloric contribution usually minimal"
    },
    {
        "id": "baking_006",
        "name": "cocoa powder",
        "aliases": ["bột ca cao", "cacao powder", "unsweetened cocoa"],
        "category": "flour_baking",
        "calories_per_100g": 228.0,
        "protein_per_100g": 19.6,
        "carbs_per_100g": 58.0,
        "fat_per_100g": 13.7,
        "fiber_per_100g": 37.0,
        "source": "USDA_ref",
        "notes": "Unsweetened cocoa powder"
    },
    {
        "id": "baking_007",
        "name": "dark chocolate",
        "aliases": ["chocolate", "dark choco", "semi-sweet chocolate", "chocolate chips"],
        "category": "flour_baking",
        "calories_per_100g": 546.0,
        "protein_per_100g": 5.0,
        "carbs_per_100g": 59.0,
        "fat_per_100g": 31.0,
        "fiber_per_100g": 7.0,
        "source": "USDA_ref",
        "notes": "70% dark chocolate"
    },
    {
        "id": "baking_008",
        "name": "honey",
        "aliases": ["mật ong"],
        "category": "flour_baking",
        "calories_per_100g": 304.0,
        "protein_per_100g": 0.3,
        "carbs_per_100g": 82.4,
        "fat_per_100g": 0.0,
        "fiber_per_100g": 0.2,
        "source": "USDA_ref",
        "notes": "Raw honey"
    },
    {
        "id": "baking_009",
        "name": "yeast",
        "aliases": ["men nở", "active dry yeast", "instant yeast"],
        "category": "flour_baking",
        "calories_per_100g": 325.0,
        "protein_per_100g": 40.4,
        "carbs_per_100g": 41.2,
        "fat_per_100g": 7.6,
        "fiber_per_100g": 26.9,
        "source": "USDA_ref",
        "notes": "Active dry yeast; used in tiny amounts"
    },
    {
        "id": "baking_010",
        "name": "breadcrumbs",
        "aliases": ["bột bánh mì", "panko"],
        "category": "flour_baking",
        "calories_per_100g": 395.0,
        "protein_per_100g": 13.0,
        "carbs_per_100g": 73.0,
        "fat_per_100g": 5.3,
        "fiber_per_100g": 3.8,
        "source": "USDA_ref",
        "notes": "Dry breadcrumbs"
    },

    # ──────────────────────────────────
    # CATEGORY: vegetables
    # ──────────────────────────────────
    {
        "id": "veg_001",
        "name": "carrot",
        "aliases": ["cà rốt", "carrots"],
        "category": "vegetables",
        "calories_per_100g": 41.0,
        "protein_per_100g": 0.9,
        "carbs_per_100g": 10.0,
        "fat_per_100g": 0.2,
        "fiber_per_100g": 2.8,
        "source": "USDA_ref",
        "notes": "Raw carrot"
    },
    {
        "id": "veg_002",
        "name": "broccoli",
        "aliases": ["bông cải xanh", "súp lơ xanh"],
        "category": "vegetables",
        "calories_per_100g": 34.0,
        "protein_per_100g": 2.8,
        "carbs_per_100g": 7.0,
        "fat_per_100g": 0.4,
        "fiber_per_100g": 2.6,
        "source": "USDA_ref",
        "notes": "Raw broccoli"
    },
    {
        "id": "veg_003",
        "name": "spinach",
        "aliases": ["rau bina", "cải bó xôi"],
        "category": "vegetables",
        "calories_per_100g": 23.0,
        "protein_per_100g": 2.9,
        "carbs_per_100g": 3.6,
        "fat_per_100g": 0.4,
        "fiber_per_100g": 2.2,
        "source": "USDA_ref",
        "notes": "Raw spinach"
    },
    {
        "id": "veg_004",
        "name": "tomato",
        "aliases": ["cà chua", "tomatoes"],
        "category": "vegetables",
        "calories_per_100g": 18.0,
        "protein_per_100g": 0.9,
        "carbs_per_100g": 3.9,
        "fat_per_100g": 0.2,
        "fiber_per_100g": 1.2,
        "source": "USDA_ref",
        "notes": "Raw tomato"
    },
    {
        "id": "veg_005",
        "name": "onion",
        "aliases": ["hành tây", "onions", "yellow onion", "white onion"],
        "category": "vegetables",
        "calories_per_100g": 40.0,
        "protein_per_100g": 1.1,
        "carbs_per_100g": 9.3,
        "fat_per_100g": 0.1,
        "fiber_per_100g": 1.7,
        "source": "USDA_ref",
        "notes": "Raw onion"
    },
    {
        "id": "veg_006",
        "name": "garlic",
        "aliases": ["tỏi", "garlic cloves", "minced garlic"],
        "category": "vegetables",
        "calories_per_100g": 149.0,
        "protein_per_100g": 6.4,
        "carbs_per_100g": 33.0,
        "fat_per_100g": 0.5,
        "fiber_per_100g": 2.1,
        "source": "USDA_ref",
        "notes": "Raw garlic. 1 clove ≈ 5g"
    },
    {
        "id": "veg_007",
        "name": "bell pepper",
        "aliases": ["ớt chuông", "capsicum", "red pepper", "green pepper", "yellow pepper"],
        "category": "vegetables",
        "calories_per_100g": 20.0,
        "protein_per_100g": 0.9,
        "carbs_per_100g": 4.6,
        "fat_per_100g": 0.2,
        "fiber_per_100g": 1.7,
        "source": "USDA_ref",
        "notes": "Raw bell pepper (red)"
    },
    {
        "id": "veg_008",
        "name": "mushroom",
        "aliases": ["nấm", "button mushroom", "cremini", "portobello"],
        "category": "vegetables",
        "calories_per_100g": 22.0,
        "protein_per_100g": 3.1,
        "carbs_per_100g": 3.3,
        "fat_per_100g": 0.3,
        "fiber_per_100g": 1.0,
        "source": "USDA_ref",
        "notes": "Raw white button mushroom"
    },
    {
        "id": "veg_009",
        "name": "potato",
        "aliases": ["khoai tây", "potatoes"],
        "category": "vegetables",
        "calories_per_100g": 77.0,
        "protein_per_100g": 2.0,
        "carbs_per_100g": 17.0,
        "fat_per_100g": 0.1,
        "fiber_per_100g": 2.2,
        "source": "USDA_ref",
        "notes": "Raw potato"
    },
    {
        "id": "veg_010",
        "name": "sweet potato",
        "aliases": ["khoai lang", "yam"],
        "category": "vegetables",
        "calories_per_100g": 86.0,
        "protein_per_100g": 1.6,
        "carbs_per_100g": 20.0,
        "fat_per_100g": 0.1,
        "fiber_per_100g": 3.0,
        "source": "USDA_ref",
        "notes": "Raw sweet potato"
    },
    {
        "id": "veg_011",
        "name": "eggplant",
        "aliases": ["cà tím", "aubergine"],
        "category": "vegetables",
        "calories_per_100g": 25.0,
        "protein_per_100g": 1.0,
        "carbs_per_100g": 5.9,
        "fat_per_100g": 0.2,
        "fiber_per_100g": 3.0,
        "source": "USDA_ref",
        "notes": "Raw eggplant"
    },
    {
        "id": "veg_012",
        "name": "cabbage",
        "aliases": ["bắp cải", "cải bắp"],
        "category": "vegetables",
        "calories_per_100g": 25.0,
        "protein_per_100g": 1.3,
        "carbs_per_100g": 5.8,
        "fat_per_100g": 0.1,
        "fiber_per_100g": 2.5,
        "source": "USDA_ref",
        "notes": "Raw cabbage"
    },
    {
        "id": "veg_013",
        "name": "green beans",
        "aliases": ["đậu que", "French beans", "string beans"],
        "category": "vegetables",
        "calories_per_100g": 31.0,
        "protein_per_100g": 1.8,
        "carbs_per_100g": 7.0,
        "fat_per_100g": 0.1,
        "fiber_per_100g": 2.7,
        "source": "USDA_ref",
        "notes": "Raw green beans"
    },
    {
        "id": "veg_014",
        "name": "cucumber",
        "aliases": ["dưa chuột", "dưa leo"],
        "category": "vegetables",
        "calories_per_100g": 15.0,
        "protein_per_100g": 0.6,
        "carbs_per_100g": 3.6,
        "fat_per_100g": 0.1,
        "fiber_per_100g": 0.5,
        "source": "USDA_ref",
        "notes": "Raw cucumber"
    },
    {
        "id": "veg_015",
        "name": "zucchini",
        "aliases": ["bí xanh", "courgette"],
        "category": "vegetables",
        "calories_per_100g": 17.0,
        "protein_per_100g": 1.2,
        "carbs_per_100g": 3.1,
        "fat_per_100g": 0.3,
        "fiber_per_100g": 1.0,
        "source": "USDA_ref",
        "notes": "Raw zucchini"
    },
    {
        "id": "veg_016",
        "name": "asparagus",
        "aliases": ["măng tây"],
        "category": "vegetables",
        "calories_per_100g": 20.0,
        "protein_per_100g": 2.2,
        "carbs_per_100g": 3.9,
        "fat_per_100g": 0.1,
        "fiber_per_100g": 2.1,
        "source": "USDA_ref",
        "notes": "Raw asparagus"
    },
    {
        "id": "veg_017",
        "name": "spring onion",
        "aliases": ["hành lá", "green onion", "scallion", "hành xanh"],
        "category": "vegetables",
        "calories_per_100g": 32.0,
        "protein_per_100g": 1.8,
        "carbs_per_100g": 7.3,
        "fat_per_100g": 0.2,
        "fiber_per_100g": 2.6,
        "source": "USDA_ref",
        "notes": "Raw spring onion"
    },
    {
        "id": "veg_018",
        "name": "ginger",
        "aliases": ["gừng", "fresh ginger"],
        "category": "vegetables",
        "calories_per_100g": 80.0,
        "protein_per_100g": 1.8,
        "carbs_per_100g": 18.0,
        "fat_per_100g": 0.8,
        "fiber_per_100g": 2.0,
        "source": "USDA_ref",
        "notes": "Fresh ginger root"
    },
    {
        "id": "veg_019",
        "name": "lemongrass",
        "aliases": ["sả", "sả cây", "lemon grass"],
        "category": "vegetables",
        "calories_per_100g": 99.0,
        "protein_per_100g": 1.8,
        "carbs_per_100g": 25.3,
        "fat_per_100g": 0.5,
        "fiber_per_100g": 0.0,
        "source": "Internal",
        "notes": "Fresh lemongrass; usually used as flavoring, not consumed in full"
    },

    # ──────────────────────────────────
    # CATEGORY: fruits
    # ──────────────────────────────────
    {
        "id": "fruit_001",
        "name": "banana",
        "aliases": ["chuối", "bananas"],
        "category": "fruits",
        "calories_per_100g": 89.0,
        "protein_per_100g": 1.1,
        "carbs_per_100g": 23.0,
        "fat_per_100g": 0.3,
        "fiber_per_100g": 2.6,
        "source": "USDA_ref",
        "notes": "Raw banana"
    },
    {
        "id": "fruit_002",
        "name": "apple",
        "aliases": ["táo"],
        "category": "fruits",
        "calories_per_100g": 52.0,
        "protein_per_100g": 0.3,
        "carbs_per_100g": 14.0,
        "fat_per_100g": 0.2,
        "fiber_per_100g": 2.4,
        "source": "USDA_ref",
        "notes": "Raw apple with skin. 1 medium apple ≈ 182g"
    },
    {
        "id": "fruit_003",
        "name": "mango",
        "aliases": ["xoài"],
        "category": "fruits",
        "calories_per_100g": 60.0,
        "protein_per_100g": 0.8,
        "carbs_per_100g": 15.0,
        "fat_per_100g": 0.4,
        "fiber_per_100g": 1.6,
        "source": "USDA_ref",
        "notes": "Raw mango"
    },
    {
        "id": "fruit_004",
        "name": "lemon",
        "aliases": ["chanh", "lime", "lemon juice"],
        "category": "fruits",
        "calories_per_100g": 29.0,
        "protein_per_100g": 1.1,
        "carbs_per_100g": 9.3,
        "fat_per_100g": 0.3,
        "fiber_per_100g": 2.8,
        "source": "USDA_ref",
        "notes": "Raw lemon. Juice calories minimal per tablespoon"
    },
    {
        "id": "fruit_005",
        "name": "pineapple",
        "aliases": ["dứa", "thơm"],
        "category": "fruits",
        "calories_per_100g": 50.0,
        "protein_per_100g": 0.5,
        "carbs_per_100g": 13.0,
        "fat_per_100g": 0.1,
        "fiber_per_100g": 1.4,
        "source": "USDA_ref",
        "notes": "Raw pineapple"
    },
    {
        "id": "fruit_006",
        "name": "strawberry",
        "aliases": ["dâu tây", "strawberries"],
        "category": "fruits",
        "calories_per_100g": 32.0,
        "protein_per_100g": 0.7,
        "carbs_per_100g": 7.7,
        "fat_per_100g": 0.3,
        "fiber_per_100g": 2.0,
        "source": "USDA_ref",
        "notes": "Raw strawberry"
    },

    # ──────────────────────────────────
    # CATEGORY: oils_fats
    # ──────────────────────────────────
    {
        "id": "oil_001",
        "name": "olive oil",
        "aliases": ["dầu ô liu", "dầu oliu", "extra virgin olive oil", "EVOO"],
        "category": "oils_fats",
        "calories_per_100g": 884.0,
        "protein_per_100g": 0.0,
        "carbs_per_100g": 0.0,
        "fat_per_100g": 100.0,
        "fiber_per_100g": 0.0,
        "source": "USDA_ref",
        "notes": "Olive oil, 100% fat. 1 tbsp = 13.5g. Density 0.91 g/ml"
    },
    {
        "id": "oil_002",
        "name": "vegetable oil",
        "aliases": ["dầu ăn", "cooking oil", "sunflower oil", "canola oil"],
        "category": "oils_fats",
        "calories_per_100g": 884.0,
        "protein_per_100g": 0.0,
        "carbs_per_100g": 0.0,
        "fat_per_100g": 100.0,
        "fiber_per_100g": 0.0,
        "source": "USDA_ref",
        "notes": "Generic vegetable oil. Density ~0.92 g/ml"
    },
    {
        "id": "oil_003",
        "name": "butter",
        "aliases": ["bơ lạt", "unsalted butter", "salted butter"],
        "category": "oils_fats",
        "calories_per_100g": 717.0,
        "protein_per_100g": 0.9,
        "carbs_per_100g": 0.1,
        "fat_per_100g": 81.0,
        "fiber_per_100g": 0.0,
        "source": "USDA_ref",
        "notes": "Unsalted butter. 1 tbsp ≈ 14g"
    },
    {
        "id": "oil_004",
        "name": "sesame oil",
        "aliases": ["dầu mè", "dầu vừng"],
        "category": "oils_fats",
        "calories_per_100g": 884.0,
        "protein_per_100g": 0.0,
        "carbs_per_100g": 0.0,
        "fat_per_100g": 100.0,
        "fiber_per_100g": 0.0,
        "source": "USDA_ref",
        "notes": "Sesame oil, 100% fat"
    },
    {
        "id": "oil_005",
        "name": "coconut oil",
        "aliases": ["dầu dừa"],
        "category": "oils_fats",
        "calories_per_100g": 892.0,
        "protein_per_100g": 0.0,
        "carbs_per_100g": 0.0,
        "fat_per_100g": 99.1,
        "fiber_per_100g": 0.0,
        "source": "USDA_ref",
        "notes": "Refined coconut oil"
    },
    {
        "id": "oil_006",
        "name": "avocado",
        "aliases": ["bơ", "quả bơ"],
        "category": "oils_fats",
        "calories_per_100g": 160.0,
        "protein_per_100g": 2.0,
        "carbs_per_100g": 8.5,
        "fat_per_100g": 14.7,
        "fiber_per_100g": 6.7,
        "source": "USDA_ref",
        "notes": "Raw avocado. 1 medium avocado ≈ 150g"
    },
    {
        "id": "oil_007",
        "name": "lard",
        "aliases": ["mỡ heo", "mỡ lợn"],
        "category": "oils_fats",
        "calories_per_100g": 902.0,
        "protein_per_100g": 0.0,
        "carbs_per_100g": 0.0,
        "fat_per_100g": 100.0,
        "fiber_per_100g": 0.0,
        "source": "USDA_ref",
        "notes": "Rendered pork fat"
    },
    {
        "id": "oil_008",
        "name": "margarine",
        "aliases": ["bơ thực vật"],
        "category": "oils_fats",
        "calories_per_100g": 717.0,
        "protein_per_100g": 0.1,
        "carbs_per_100g": 0.7,
        "fat_per_100g": 80.0,
        "fiber_per_100g": 0.0,
        "source": "Internal",
        "notes": "Regular margarine"
    },

    # ──────────────────────────────────
    # CATEGORY: sauces_condiments
    # ──────────────────────────────────
    {
        "id": "sauce_001",
        "name": "soy sauce",
        "aliases": ["nước tương", "xì dầu", "tamari"],
        "category": "sauces_condiments",
        "calories_per_100g": 60.0,
        "protein_per_100g": 8.1,
        "carbs_per_100g": 5.6,
        "fat_per_100g": 0.1,
        "fiber_per_100g": 0.0,
        "source": "USDA_ref",
        "notes": "Regular soy sauce. 1 tbsp ≈ 16g"
    },
    {
        "id": "sauce_002",
        "name": "fish sauce",
        "aliases": ["nước mắm"],
        "category": "sauces_condiments",
        "calories_per_100g": 35.0,
        "protein_per_100g": 5.1,
        "carbs_per_100g": 3.6,
        "fat_per_100g": 0.0,
        "fiber_per_100g": 0.0,
        "source": "Internal",
        "notes": "Vietnamese fish sauce. High sodium. 1 tbsp ≈ 18g"
    },
    {
        "id": "sauce_003",
        "name": "oyster sauce",
        "aliases": ["dầu hào", "hoisin sauce"],
        "category": "sauces_condiments",
        "calories_per_100g": 87.0,
        "protein_per_100g": 3.0,
        "carbs_per_100g": 17.5,
        "fat_per_100g": 0.3,
        "fiber_per_100g": 0.0,
        "source": "Internal",
        "notes": "Oyster sauce"
    },
    {
        "id": "sauce_004",
        "name": "tomato sauce",
        "aliases": ["sốt cà chua", "tomato paste", "marinara"],
        "category": "sauces_condiments",
        "calories_per_100g": 37.0,
        "protein_per_100g": 1.7,
        "carbs_per_100g": 8.0,
        "fat_per_100g": 0.4,
        "fiber_per_100g": 1.7,
        "source": "USDA_ref",
        "notes": "Canned tomato sauce"
    },
    {
        "id": "sauce_005",
        "name": "vinegar",
        "aliases": ["giấm", "white vinegar", "rice vinegar"],
        "category": "sauces_condiments",
        "calories_per_100g": 18.0,
        "protein_per_100g": 0.0,
        "carbs_per_100g": 0.9,
        "fat_per_100g": 0.0,
        "fiber_per_100g": 0.0,
        "source": "USDA_ref",
        "notes": "White distilled vinegar"
    },
    {
        "id": "sauce_006",
        "name": "mayonnaise",
        "aliases": ["sốt mayo", "mayo"],
        "category": "sauces_condiments",
        "calories_per_100g": 680.0,
        "protein_per_100g": 1.0,
        "carbs_per_100g": 0.6,
        "fat_per_100g": 75.0,
        "fiber_per_100g": 0.0,
        "source": "USDA_ref",
        "notes": "Regular mayonnaise"
    },
    {
        "id": "sauce_007",
        "name": "ketchup",
        "aliases": ["tương cà", "tomato ketchup"],
        "category": "sauces_condiments",
        "calories_per_100g": 101.0,
        "protein_per_100g": 1.3,
        "carbs_per_100g": 27.0,
        "fat_per_100g": 0.1,
        "fiber_per_100g": 0.3,
        "source": "USDA_ref",
        "notes": "Regular ketchup"
    },
    {
        "id": "sauce_008",
        "name": "sriracha",
        "aliases": ["tương ớt", "hot sauce", "chili sauce"],
        "category": "sauces_condiments",
        "calories_per_100g": 93.0,
        "protein_per_100g": 1.4,
        "carbs_per_100g": 19.0,
        "fat_per_100g": 0.4,
        "fiber_per_100g": 0.9,
        "source": "Internal",
        "notes": "Sriracha hot sauce"
    },

    # ──────────────────────────────────
    # CATEGORY: spices_herbs
    # ──────────────────────────────────
    {
        "id": "spice_001",
        "name": "salt",
        "aliases": ["muối", "sea salt", "table salt", "kosher salt"],
        "category": "spices_herbs",
        "calories_per_100g": 0.0,
        "protein_per_100g": 0.0,
        "carbs_per_100g": 0.0,
        "fat_per_100g": 0.0,
        "fiber_per_100g": 0.0,
        "source": "USDA_ref",
        "notes": "Used in small amounts; no caloric contribution"
    },
    {
        "id": "spice_002",
        "name": "black pepper",
        "aliases": ["tiêu đen", "pepper"],
        "category": "spices_herbs",
        "calories_per_100g": 251.0,
        "protein_per_100g": 10.4,
        "carbs_per_100g": 64.0,
        "fat_per_100g": 3.3,
        "fiber_per_100g": 25.3,
        "source": "USDA_ref",
        "notes": "Ground black pepper; used in tiny amounts, contribution minimal"
    },
    {
        "id": "spice_003",
        "name": "chili",
        "aliases": ["ớt", "chili pepper", "fresh chili", "red chili"],
        "category": "spices_herbs",
        "calories_per_100g": 40.0,
        "protein_per_100g": 2.0,
        "carbs_per_100g": 9.0,
        "fat_per_100g": 0.4,
        "fiber_per_100g": 1.5,
        "source": "USDA_ref",
        "notes": "Fresh red chili pepper"
    },
    {
        "id": "spice_004",
        "name": "basil",
        "aliases": ["húng quế", "fresh basil", "Thai basil"],
        "category": "spices_herbs",
        "calories_per_100g": 23.0,
        "protein_per_100g": 3.2,
        "carbs_per_100g": 2.7,
        "fat_per_100g": 0.6,
        "fiber_per_100g": 1.6,
        "source": "USDA_ref",
        "notes": "Fresh basil leaves"
    },
    {
        "id": "spice_005",
        "name": "cilantro",
        "aliases": ["rau mùi", "rau ngò", "coriander", "fresh coriander"],
        "category": "spices_herbs",
        "calories_per_100g": 23.0,
        "protein_per_100g": 2.1,
        "carbs_per_100g": 3.7,
        "fat_per_100g": 0.5,
        "fiber_per_100g": 2.8,
        "source": "USDA_ref",
        "notes": "Fresh cilantro"
    },
    {
        "id": "spice_006",
        "name": "turmeric",
        "aliases": ["nghệ", "ground turmeric"],
        "category": "spices_herbs",
        "calories_per_100g": 312.0,
        "protein_per_100g": 9.7,
        "carbs_per_100g": 68.0,
        "fat_per_100g": 3.3,
        "fiber_per_100g": 21.1,
        "source": "USDA_ref",
        "notes": "Ground turmeric; used in tiny amounts"
    },
    {
        "id": "spice_007",
        "name": "paprika",
        "aliases": ["ớt bột", "smoked paprika"],
        "category": "spices_herbs",
        "calories_per_100g": 282.0,
        "protein_per_100g": 14.1,
        "carbs_per_100g": 54.0,
        "fat_per_100g": 12.9,
        "fiber_per_100g": 34.9,
        "source": "USDA_ref",
        "notes": "Ground paprika; used in small amounts"
    },
    {
        "id": "spice_008",
        "name": "thyme",
        "aliases": ["lá thyme", "fresh thyme", "dried thyme"],
        "category": "spices_herbs",
        "calories_per_100g": 101.0,
        "protein_per_100g": 5.6,
        "carbs_per_100g": 24.0,
        "fat_per_100g": 1.7,
        "fiber_per_100g": 14.0,
        "source": "USDA_ref",
        "notes": "Fresh thyme; used as seasoning"
    },
    {
        "id": "spice_009",
        "name": "rosemary",
        "aliases": ["hương thảo", "fresh rosemary"],
        "category": "spices_herbs",
        "calories_per_100g": 131.0,
        "protein_per_100g": 3.3,
        "carbs_per_100g": 21.0,
        "fat_per_100g": 5.9,
        "fiber_per_100g": 14.1,
        "source": "USDA_ref",
        "notes": "Fresh rosemary; used as seasoning"
    },
    {
        "id": "spice_010",
        "name": "cinnamon",
        "aliases": ["quế", "ground cinnamon"],
        "category": "spices_herbs",
        "calories_per_100g": 247.0,
        "protein_per_100g": 4.0,
        "carbs_per_100g": 81.0,
        "fat_per_100g": 1.2,
        "fiber_per_100g": 53.1,
        "source": "USDA_ref",
        "notes": "Ground cinnamon; used in small amounts"
    },
    {
        "id": "spice_011",
        "name": "star anise",
        "aliases": ["hoa hồi", "anise"],
        "category": "spices_herbs",
        "calories_per_100g": 337.0,
        "protein_per_100g": 17.6,
        "carbs_per_100g": 50.0,
        "fat_per_100g": 16.0,
        "fiber_per_100g": 14.6,
        "source": "Internal",
        "notes": "Star anise spice; used in small amounts for flavoring"
    },

    # ──────────────────────────────────
    # CATEGORY: vietnamese_foods
    # ──────────────────────────────────
    {
        "id": "viet_001",
        "name": "rice noodles",
        "aliases": ["bún", "rice vermicelli", "bún gạo", "bún tươi"],
        "category": "vietnamese_foods",
        "calories_per_100g": 108.0,
        "protein_per_100g": 0.8,
        "carbs_per_100g": 25.0,
        "fat_per_100g": 0.2,
        "fiber_per_100g": 0.9,
        "source": "Internal",
        "notes": "Fresh cooked rice vermicelli"
    },
    {
        "id": "viet_002",
        "name": "pho noodles",
        "aliases": ["bánh phở", "pho", "phở tươi"],
        "category": "vietnamese_foods",
        "calories_per_100g": 105.0,
        "protein_per_100g": 2.0,
        "carbs_per_100g": 24.0,
        "fat_per_100g": 0.2,
        "fiber_per_100g": 0.5,
        "source": "Internal",
        "notes": "Fresh pho rice noodles"
    },
    {
        "id": "viet_003",
        "name": "rice paper",
        "aliases": ["bánh tráng", "spring roll wrapper"],
        "category": "vietnamese_foods",
        "calories_per_100g": 345.0,
        "protein_per_100g": 0.4,
        "carbs_per_100g": 85.0,
        "fat_per_100g": 0.1,
        "fiber_per_100g": 0.0,
        "source": "Internal",
        "notes": "Dry rice paper; when hydrated calories remain similar per 100g dry weight"
    },
    {
        "id": "viet_004",
        "name": "bean sprouts",
        "aliases": ["giá đỗ", "giá", "mung bean sprouts"],
        "category": "vietnamese_foods",
        "calories_per_100g": 30.0,
        "protein_per_100g": 3.2,
        "carbs_per_100g": 5.9,
        "fat_per_100g": 0.2,
        "fiber_per_100g": 1.8,
        "source": "USDA_ref",
        "notes": "Mung bean sprouts, raw"
    },
    {
        "id": "viet_005",
        "name": "water spinach",
        "aliases": ["rau muống"],
        "category": "vietnamese_foods",
        "calories_per_100g": 19.0,
        "protein_per_100g": 2.6,
        "carbs_per_100g": 3.1,
        "fat_per_100g": 0.2,
        "fiber_per_100g": 2.1,
        "source": "Internal",
        "notes": "Morning glory / water spinach, raw"
    },
    {
        "id": "viet_006",
        "name": "tofu",
        "aliases": ["đậu hũ", "đậu phụ", "soft tofu", "firm tofu"],
        "category": "vietnamese_foods",
        "calories_per_100g": 76.0,
        "protein_per_100g": 8.0,
        "carbs_per_100g": 1.9,
        "fat_per_100g": 4.8,
        "fiber_per_100g": 0.3,
        "source": "USDA_ref",
        "notes": "Regular firm tofu"
    },
    {
        "id": "viet_007",
        "name": "fried tofu",
        "aliases": ["đậu phụ chiên", "đậu hũ chiên"],
        "category": "vietnamese_foods",
        "calories_per_100g": 175.0,
        "protein_per_100g": 11.0,
        "carbs_per_100g": 3.8,
        "fat_per_100g": 12.8,
        "fiber_per_100g": 0.4,
        "source": "Internal",
        "notes": "Pan-fried tofu"
    },
    {
        "id": "viet_008",
        "name": "shrimp paste",
        "aliases": ["mắm tôm", "fermented shrimp paste"],
        "category": "vietnamese_foods",
        "calories_per_100g": 90.0,
        "protein_per_100g": 12.0,
        "carbs_per_100g": 3.0,
        "fat_per_100g": 3.0,
        "fiber_per_100g": 0.0,
        "source": "Internal",
        "notes": "Fermented shrimp paste; strong flavor, used in small amounts"
    },
    {
        "id": "viet_009",
        "name": "pork blood pudding",
        "aliases": ["tiết canh", "dồi tiết", "blood sausage"],
        "category": "vietnamese_foods",
        "calories_per_100g": 118.0,
        "protein_per_100g": 14.0,
        "carbs_per_100g": 1.0,
        "fat_per_100g": 6.5,
        "fiber_per_100g": 0.0,
        "source": "Internal",
        "notes": "Cooked pork blood; reference estimate"
    },
    {
        "id": "viet_010",
        "name": "beef pho broth",
        "aliases": ["nước dùng phở bò", "pho broth", "pho stock"],
        "category": "vietnamese_foods",
        "calories_per_100g": 8.0,
        "protein_per_100g": 0.7,
        "carbs_per_100g": 0.8,
        "fat_per_100g": 0.3,
        "fiber_per_100g": 0.0,
        "source": "Internal",
        "notes": "Clear beef broth base; mostly water"
    },
    {
        "id": "viet_011",
        "name": "rice cake",
        "aliases": ["bánh chưng", "bánh tét", "sticky rice cake"],
        "category": "vietnamese_foods",
        "calories_per_100g": 185.0,
        "protein_per_100g": 4.0,
        "carbs_per_100g": 41.0,
        "fat_per_100g": 1.0,
        "fiber_per_100g": 0.6,
        "source": "Internal",
        "notes": "Vietnamese sticky rice cake reference"
    },
    {
        "id": "viet_012",
        "name": "mung bean",
        "aliases": ["đậu xanh", "green mung bean"],
        "category": "vietnamese_foods",
        "calories_per_100g": 105.0,
        "protein_per_100g": 7.0,
        "carbs_per_100g": 19.0,
        "fat_per_100g": 0.4,
        "fiber_per_100g": 7.6,
        "source": "USDA_ref",
        "notes": "Cooked mung beans"
    },

    # ──────────────────────────────────
    # CATEGORY: desserts_sweets
    # ──────────────────────────────────
    {
        "id": "dessert_001",
        "name": "white chocolate",
        "aliases": ["sô cô la trắng", "white choco"],
        "category": "desserts_sweets",
        "calories_per_100g": 539.0,
        "protein_per_100g": 5.9,
        "carbs_per_100g": 59.0,
        "fat_per_100g": 32.0,
        "fiber_per_100g": 0.0,
        "source": "USDA_ref",
        "notes": "White chocolate"
    },
    {
        "id": "dessert_002",
        "name": "milk chocolate",
        "aliases": ["sô cô la sữa", "milk choco"],
        "category": "desserts_sweets",
        "calories_per_100g": 535.0,
        "protein_per_100g": 7.6,
        "carbs_per_100g": 59.0,
        "fat_per_100g": 30.0,
        "fiber_per_100g": 1.0,
        "source": "USDA_ref",
        "notes": "Milk chocolate"
    },
    {
        "id": "dessert_003",
        "name": "ice cream",
        "aliases": ["kem", "vanilla ice cream"],
        "category": "desserts_sweets",
        "calories_per_100g": 207.0,
        "protein_per_100g": 3.5,
        "carbs_per_100g": 24.0,
        "fat_per_100g": 11.0,
        "fiber_per_100g": 0.0,
        "source": "USDA_ref",
        "notes": "Regular vanilla ice cream"
    },
    {
        "id": "dessert_004",
        "name": "cake",
        "aliases": ["bánh ngọt", "bánh bông lan"],
        "category": "desserts_sweets",
        "calories_per_100g": 347.0,
        "protein_per_100g": 5.0,
        "carbs_per_100g": 53.0,
        "fat_per_100g": 13.0,
        "fiber_per_100g": 0.5,
        "source": "Internal",
        "notes": "Generic frosted cake reference"
    },
    {
        "id": "dessert_005",
        "name": "jam",
        "aliases": ["mứt", "strawberry jam", "jam"],
        "category": "desserts_sweets",
        "calories_per_100g": 250.0,
        "protein_per_100g": 0.4,
        "carbs_per_100g": 65.0,
        "fat_per_100g": 0.1,
        "fiber_per_100g": 1.2,
        "source": "USDA_ref",
        "notes": "Fruit jam / preserve"
    },

    # ──────────────────────────────────
    # CATEGORY: nuts_seeds
    # ──────────────────────────────────
    {
        "id": "nuts_001",
        "name": "almond",
        "aliases": ["hạnh nhân", "almonds", "raw almonds"],
        "category": "nuts_seeds",
        "calories_per_100g": 579.0,
        "protein_per_100g": 21.2,
        "carbs_per_100g": 21.6,
        "fat_per_100g": 49.9,
        "fiber_per_100g": 12.5,
        "source": "USDA_ref",
        "notes": "Raw almonds"
    },
    {
        "id": "nuts_002",
        "name": "cashew",
        "aliases": ["hạt điều", "cashews"],
        "category": "nuts_seeds",
        "calories_per_100g": 553.0,
        "protein_per_100g": 18.2,
        "carbs_per_100g": 30.2,
        "fat_per_100g": 43.8,
        "fiber_per_100g": 3.3,
        "source": "USDA_ref",
        "notes": "Raw cashews"
    },
    {
        "id": "nuts_003",
        "name": "peanut",
        "aliases": ["đậu phộng", "lạc", "peanuts", "groundnut"],
        "category": "nuts_seeds",
        "calories_per_100g": 567.0,
        "protein_per_100g": 25.8,
        "carbs_per_100g": 16.1,
        "fat_per_100g": 49.2,
        "fiber_per_100g": 8.5,
        "source": "USDA_ref",
        "notes": "Raw peanuts"
    },
    {
        "id": "nuts_004",
        "name": "sesame seeds",
        "aliases": ["mè", "vừng", "sesame"],
        "category": "nuts_seeds",
        "calories_per_100g": 573.0,
        "protein_per_100g": 17.7,
        "carbs_per_100g": 23.5,
        "fat_per_100g": 49.7,
        "fiber_per_100g": 11.8,
        "source": "USDA_ref",
        "notes": "Whole sesame seeds"
    },
    {
        "id": "nuts_005",
        "name": "walnut",
        "aliases": ["óc chó", "walnuts"],
        "category": "nuts_seeds",
        "calories_per_100g": 654.0,
        "protein_per_100g": 15.2,
        "carbs_per_100g": 13.7,
        "fat_per_100g": 65.2,
        "fiber_per_100g": 6.7,
        "source": "USDA_ref",
        "notes": "Raw walnuts"
    },
    {
        "id": "nuts_006",
        "name": "peanut butter",
        "aliases": ["bơ đậu phộng", "peanut paste"],
        "category": "nuts_seeds",
        "calories_per_100g": 588.0,
        "protein_per_100g": 25.0,
        "carbs_per_100g": 20.0,
        "fat_per_100g": 50.0,
        "fiber_per_100g": 6.0,
        "source": "USDA_ref",
        "notes": "Regular peanut butter"
    },

    # ──────────────────────────────────
    # CATEGORY: legumes
    # ──────────────────────────────────
    {
        "id": "legume_001",
        "name": "black beans",
        "aliases": ["đậu đen", "cooked black beans"],
        "category": "legumes",
        "calories_per_100g": 132.0,
        "protein_per_100g": 8.9,
        "carbs_per_100g": 24.0,
        "fat_per_100g": 0.5,
        "fiber_per_100g": 8.7,
        "source": "USDA_ref",
        "notes": "Cooked black beans"
    },
    {
        "id": "legume_002",
        "name": "chickpeas",
        "aliases": ["đậu gà", "garbanzo beans"],
        "category": "legumes",
        "calories_per_100g": 164.0,
        "protein_per_100g": 8.9,
        "carbs_per_100g": 27.0,
        "fat_per_100g": 2.6,
        "fiber_per_100g": 7.6,
        "source": "USDA_ref",
        "notes": "Cooked chickpeas"
    },
    {
        "id": "legume_003",
        "name": "lentils",
        "aliases": ["đậu lăng"],
        "category": "legumes",
        "calories_per_100g": 116.0,
        "protein_per_100g": 9.0,
        "carbs_per_100g": 20.0,
        "fat_per_100g": 0.4,
        "fiber_per_100g": 7.9,
        "source": "USDA_ref",
        "notes": "Cooked lentils"
    },

    # ──────────────────────────────────
    # CATEGORY: vietnamese_culinary_essentials
    # ──────────────────────────────────
    {
        "id": "fruit_010",
        "name": "orange",
        "aliases": ["cam", "quả cam", "trái cam", "nước cam", "cam tươi", "oranges", "orange juice"],
        "category": "fruits",
        "calories_per_100g": 47.0,
        "protein_per_100g": 0.9,
        "carbs_per_100g": 11.8,
        "fat_per_100g": 0.1,
        "fiber_per_100g": 2.4,
        "source": "USDA_ref",
        "notes": "Fresh orange edible portion"
    },
    {
        "id": "fruit_011",
        "name": "lime",
        "aliases": ["chanh", "quả chanh", "trái chanh", "nước chanh", "lemon", "limes"],
        "category": "fruits",
        "calories_per_100g": 30.0,
        "protein_per_100g": 0.7,
        "carbs_per_100g": 10.5,
        "fat_per_100g": 0.2,
        "fiber_per_100g": 2.8,
        "source": "USDA_ref",
        "notes": "Fresh lime/lemon edible portion"
    },
    {
        "id": "veg_015",
        "name": "shallot",
        "aliases": ["hành tím", "hành khô", "củ hành tím", "shallots", "red shallot", "hành củ", "củ hành"],
        "category": "vegetables",
        "calories_per_100g": 72.0,
        "protein_per_100g": 2.5,
        "carbs_per_100g": 16.8,
        "fat_per_100g": 0.1,
        "fiber_per_100g": 3.2,
        "source": "USDA_ref",
        "notes": "Raw shallot bulb"
    },
    {
        "id": "spice_015",
        "name": "lemongrass",
        "aliases": ["sả", "cây sả", "củ sả", "sả băm", "lemon grass"],
        "category": "spices_herbs",
        "calories_per_100g": 99.0,
        "protein_per_100g": 1.8,
        "carbs_per_100g": 25.3,
        "fat_per_100g": 0.5,
        "fiber_per_100g": 0.0,
        "source": "USDA_ref",
        "notes": "Fresh lemongrass stalk"
    },
    {
        "id": "cond_010",
        "name": "salt",
        "aliases": ["muối", "muối ăn", "muối tinh", "muối hột", "table salt", "sea salt"],
        "category": "sauces_condiments",
        "calories_per_100g": 0.0,
        "protein_per_100g": 0.0,
        "carbs_per_100g": 0.0,
        "fat_per_100g": 0.0,
        "fiber_per_100g": 0.0,
        "source": "Internal",
        "notes": "Standard sodium chloride table salt (zero calories)"
    },
    {
        "id": "bev_010",
        "name": "water",
        "aliases": ["nước lọc", "nước", "nước ấm", "nước sôi", "nước đá", "tap water", "filtered water"],
        "category": "beverages",
        "calories_per_100g": 0.0,
        "protein_per_100g": 0.0,
        "carbs_per_100g": 0.0,
        "fat_per_100g": 0.0,
        "fiber_per_100g": 0.0,
        "source": "Internal",
        "notes": "Drinking water (zero calories)"
    },
    {
        "id": "cond_011",
        "name": "fish sauce",
        "aliases": ["nước mắm", "nuoc mam", "fish sauce"],
        "category": "sauces_condiments",
        "calories_per_100g": 35.0,
        "protein_per_100g": 5.1,
        "carbs_per_100g": 3.6,
        "fat_per_100g": 0.0,
        "fiber_per_100g": 0.0,
        "source": "USDA_ref",
        "notes": "Traditional Vietnamese fish sauce"
    },
    {
        "id": "cond_012",
        "name": "oyster sauce",
        "aliases": ["dầu hào", "dầu hào maggi", "dau hao", "oyster sauce"],
        "category": "sauces_condiments",
        "calories_per_100g": 51.0,
        "protein_per_100g": 1.4,
        "carbs_per_100g": 11.0,
        "fat_per_100g": 0.2,
        "fiber_per_100g": 0.0,
        "source": "USDA_ref",
        "notes": "Commercial oyster sauce"
    },
    {
        "id": "spice_016",
        "name": "black pepper",
        "aliases": ["tiêu", "tiêu xay", "hạt tiêu", "tiêu đen", "tiêu sọ", "pepper", "black pepper ground"],
        "category": "spices_herbs",
        "calories_per_100g": 251.0,
        "protein_per_100g": 10.4,
        "carbs_per_100g": 64.0,
        "fat_per_100g": 3.3,
        "fiber_per_100g": 25.3,
        "source": "USDA_ref",
        "notes": "Ground black pepper"
    },
    {
        "id": "veg_016",
        "name": "chili pepper",
        "aliases": ["ớt", "ớt tươi", "ớt đỏ", "ớt hiểm", "ớt sừng", "red chili", "chili"],
        "category": "vegetables",
        "calories_per_100g": 40.0,
        "protein_per_100g": 1.9,
        "carbs_per_100g": 8.8,
        "fat_per_100g": 0.4,
        "fiber_per_100g": 1.5,
        "source": "USDA_ref",
        "notes": "Fresh red chili pepper"
    },
]


# ─────────────────────────────────────────────
# Build lookup structures for fast access
# ─────────────────────────────────────────────

def _build_lookup() -> Dict[str, Dict[str, Any]]:
    """
    Build a flat lookup dict: name → food_record.
    Includes both canonical names and all aliases.
    """
    lookup: Dict[str, Dict[str, Any]] = {}
    for food in FOOD_DATABASE_EXTENDED:
        canonical = food["name"].lower().strip()
        lookup[canonical] = food
        for alias in food.get("aliases", []):
            alias_lower = alias.lower().strip()
            if alias_lower not in lookup:
                lookup[alias_lower] = food
    return lookup


from app.data.food_additions import FOOD_ADDITIONS, COUNT_ADDITIONS, DRY_WEIGHT_ALIASES  # noqa: E402

FOOD_DATABASE_EXTENDED.extend(FOOD_ADDITIONS)

# Prebuilt lookup (instantiated once at import time)
FOOD_LOOKUP: Dict[str, Dict[str, Any]] = _build_lookup()
for _alias in DRY_WEIGHT_ALIASES:
    FOOD_LOOKUP[_alias] = next(f for f in FOOD_ADDITIONS if _alias in f["aliases"])


def get_food_by_name(name: str) -> Dict[str, Any] | None:
    """
    Look up a food record by canonical name or alias.
    Returns the full food dict or None if not found.
    """
    return FOOD_LOOKUP.get(name.lower().strip())


def get_nutrition_per_100g(name: str) -> Dict[str, float] | None:
    """
    Return {calories, protein, carbs, fat, fiber} per 100g for a given food name.
    Returns None if not found.
    """
    food = get_food_by_name(name)
    if food:
        return {
            "calories": food["calories_per_100g"],
            "protein": food["protein_per_100g"],
            "carbs": food["carbs_per_100g"],
            "fat": food["fat_per_100g"],
            "fiber": food["fiber_per_100g"],
        }
    return None


def get_all_food_names() -> list:
    """Return all canonical food names in the extended database."""
    return [f["name"] for f in FOOD_DATABASE_EXTENDED]


def count_foods() -> int:
    """Return total number of food records."""
    return len(FOOD_DATABASE_EXTENDED)


# ─────────────────────────────────────────────
# Count-to-mass reference table
# (used by UnitConversionService for COUNT units)
# ─────────────────────────────────────────────

COUNT_TO_GRAMS: Dict[str, Dict[str, float]] = {
    # egg
    "egg":          {"default_g": 50.0,  "notes": "1 large chicken egg ≈ 50g"},
    "quail egg":    {"default_g": 9.5,   "notes": "1 quail egg ≈ 9-10g"},

    # garlic
    "clove":        {"default_g": 5.0,   "notes": "1 garlic clove ≈ 5g"},
    "clove of garlic": {"default_g": 5.0, "notes": "1 garlic clove ≈ 5g"},
    "tép":          {"default_g": 5.0,   "notes": "1 tép tỏi ≈ 5g"},
    "tep":          {"default_g": 5.0,   "notes": "1 tép tỏi ≈ 5g"},
    "tép tỏi":      {"default_g": 5.0,   "notes": "1 tép tỏi ≈ 5g"},
    "tỏi":          {"default_g": 5.0,   "notes": "1 tép tỏi ≈ 5g"},
    "garlic":       {"default_g": 5.0,   "notes": "1 garlic clove ≈ 5g"},

    # shallot / onion
    "shallot":      {"default_g": 15.0,  "notes": "1 shallot bulb ≈ 15g"},
    "hành tím":     {"default_g": 15.0,  "notes": "1 củ hành tím ≈ 15g"},
    "củ":           {"default_g": 20.0,  "notes": "1 củ (hành/tỏi nhỏ) ≈ 15-20g"},
    "cu":           {"default_g": 20.0,  "notes": "1 củ (hành/tỏi nhỏ) ≈ 15-20g"},
    "củ hành":      {"default_g": 15.0,  "notes": "1 củ hành tím ≈ 15g"},

    # lemongrass
    "lemongrass":   {"default_g": 15.0,  "notes": "1 lemongrass stalk ≈ 15g"},
    "sả":           {"default_g": 15.0,  "notes": "1 cây sả ≈ 15g"},
    "cây":          {"default_g": 15.0,  "notes": "1 cây (sả/hành) ≈ 15g"},
    "cay":          {"default_g": 15.0,  "notes": "1 cây (sả/hành) ≈ 15g"},
    "cây sả":       {"default_g": 15.0,  "notes": "1 cây sả ≈ 15g"},

    # bread / slice
    "slice":        {"default_g": 30.0,  "notes": "1 bread slice ≈ 25-35g (generic)"},
    "slice of bread": {"default_g": 30.0, "notes": "1 regular bread slice ≈ 30g"},
    "lát":          {"default_g": 20.0,  "notes": "1 lát thịt/củ quả ≈ 20g"},
    "lat":          {"default_g": 20.0,  "notes": "1 lát thịt/củ quả ≈ 20g"},
    "miếng":        {"default_g": 40.0,  "notes": "1 miếng ≈ 30-50g"},
    "mieng":        {"default_g": 40.0,  "notes": "1 miếng ≈ 30-50g"},
    "khúc":         {"default_g": 50.0,  "notes": "1 khúc mía/cá/sả ≈ 30-50g"},

    # can / tin
    "can":          {"default_g": 400.0, "notes": "1 standard 400ml/400g can"},
    "tin":          {"default_g": 400.0, "notes": "1 tin ≈ 400g"},

    # generic piece
    "piece":        {"default_g": 50.0,  "notes": "Generic piece ≈ 50g; food-specific varies widely"},

    # fruits
    "banana":       {"default_g": 120.0, "notes": "1 medium banana ≈ 120g (peeled)"},
    "apple":        {"default_g": 182.0, "notes": "1 medium apple ≈ 182g"},
    "mango":        {"default_g": 200.0, "notes": "1 medium mango ≈ 200g"},
    "orange":       {"default_g": 131.0, "notes": "1 medium orange ≈ 131g"},
    "cam":          {"default_g": 131.0, "notes": "1 quả cam cỡ vừa ≈ 131g"},
    "lemon":        {"default_g": 58.0,  "notes": "1 medium lemon ≈ 58g"},
    "lime":         {"default_g": 58.0,  "notes": "1 medium lime ≈ 58g"},
    "chanh":        {"default_g": 58.0,  "notes": "1 quả chanh ≈ 58g"},
    "chili":        {"default_g": 5.0,   "notes": "1 quả ớt ≈ 5g"},
    "ớt":           {"default_g": 5.0,   "notes": "1 quả ớt ≈ 5g"},
    "quả":          {"default_g": 100.0, "notes": "1 quả cỡ vừa ≈ 100g"},
    "qua":          {"default_g": 100.0, "notes": "1 quả cỡ vừa ≈ 100g"},
    "trái":         {"default_g": 100.0, "notes": "1 trái cỡ vừa ≈ 100g"},
    "trai":         {"default_g": 100.0, "notes": "1 trái cỡ vừa ≈ 100g"},

    # pinch / vague
    "pinch":        {"default_g": 0.5,   "notes": "1 pinch ≈ 0.3-0.5g; negligible"},
    "nhúm":         {"default_g": 1.0,   "notes": "1 nhúm gia vị ≈ 1g"},
    "chút":         {"default_g": 1.0,   "notes": "1 chút gia vị ≈ 1g"},
    "ít":           {"default_g": 1.0,   "notes": "1 ít gia vị ≈ 1g"},

    # drops
    "drop":         {"default_g": 0.05,  "notes": "1 drop ≈ 0.05g; negligible"},
}

for _name, _entry in COUNT_ADDITIONS.items():
    COUNT_TO_GRAMS.setdefault(_name, _entry)
