"""Common Western recipe ingredients missing from the original table.

Added after measuring the analyser on 20 real recipe pages (evaluation/):
stock, pulses, pasta shapes, spices, pastes, soft cheeses and the like were
not found, or were matched to the wrong food ("chicken stock" -> chicken,
"ground cumin" -> beef), which made the calorie totals far off.

Values are per 100 g, rounded from USDA FoodData Central (SR Legacy /
Foundation) or UK CoFID where the item is British. They are reference
estimates, like the rest of the table.
"""
from typing import Any, Dict, List, Tuple

# (id, name, category, kcal, protein, carbs, fat, fiber, aliases)
_ROWS: List[Tuple[str, str, str, float, float, float, float, float, List[str]]] = [
    # stock & seasonings
    ("add_001", "stock", "sauces_condiments", 6, 0.9, 0.5, 0.2, 0,
     ["chicken stock", "beef stock", "vegetable stock", "fish stock", "chicken broth", "beef broth",
      "vegetable broth", "broth", "low-sodium chicken broth", "reduced-sodium chicken broth"]),
    ("add_002", "stock cube", "sauces_condiments", 250, 10, 25, 12, 0,
     ["stock cubes", "bouillon cube", "bouillon powder", "vegetable bouillon powder",
      "vegan bouillon powder", "stock powder", "chicken bouillon", "stock pot"]),
    ("add_003", "cumin", "spices_herbs", 375, 18, 44, 22, 11, ["ground cumin", "cumin seeds", "cumin seed"]),
    ("add_004", "ground coriander", "spices_herbs", 298, 12, 55, 18, 42, ["coriander seeds", "coriander seed"]),
    ("add_005", "curry powder", "spices_herbs", 325, 14, 58, 14, 53,
     ["medium curry powder", "mild curry powder", "hot curry powder", "madras curry powder"]),
    ("add_006", "garam masala", "spices_herbs", 379, 15, 45, 15, 15, []),
    ("add_007", "chilli flakes", "spices_herbs", 282, 12, 50, 14, 35,
     ["chili flakes", "red pepper flakes", "crushed red pepper", "chilli powder", "chili powder",
      "cayenne pepper", "cayenne", "kashmiri chilli powder"]),
    ("add_008", "dried herbs", "spices_herbs", 270, 9, 60, 4, 40,
     ["oregano", "dried oregano", "mixed herbs", "dried mixed herbs", "italian seasoning", "dried basil",
      "dried thyme", "bay leaves", "bay leaf", "sage", "dried sage", "dried parsley"]),
    ("add_009", "spice mix", "spices_herbs", 300, 10, 55, 8, 20,
     ["cajun seasoning", "fajita seasoning", "taco seasoning", "jerk seasoning", "ras el hanout",
      "chinese five-spice", "five-spice", "mixed spice", "allspice", "ground ginger", "nutmeg",
      "ground nutmeg", "ground cloves", "cardamom", "cardamom pods", "smoked paprika",
      "sweet paprika", "poultry seasoning"]),
    ("add_010", "curry paste", "sauces_condiments", 300, 4, 12, 26, 4,
     ["korma paste", "tikka masala paste", "tikka paste", "balti paste", "rogan josh paste",
      "thai red curry paste", "thai green curry paste", "red curry paste", "green curry paste", "harissa"]),
    ("add_011", "pesto", "sauces_condiments", 450, 5, 5, 45, 2,
     ["basil pesto", "green pesto", "red pesto", "red chilli pesto", "sundried tomato pesto"]),
    ("add_012", "barbecue sauce", "sauces_condiments", 172, 0.8, 41, 0.6, 0.9, ["bbq sauce"]),
    ("add_013", "mustard", "sauces_condiments", 66, 4, 6, 4, 3,
     ["dijon mustard", "wholegrain mustard", "english mustard", "yellow mustard", "mustard powder"]),
    ("add_014", "worcestershire sauce", "sauces_condiments", 78, 0, 19, 0, 0, []),
    ("add_015", "sweet chilli sauce", "sauces_condiments", 220, 0.5, 54, 0.3, 1, ["sweet chili sauce"]),
    ("add_016", "tomato purée", "sauces_condiments", 82, 4.3, 19, 0.5, 4, ["tomato puree", "tomato paste"]),
    ("add_017", "lemon juice", "fruits", 22, 0.4, 7, 0.2, 0.3, ["lime juice", "juice of lemon", "juice of lime"]),
    ("add_018", "vanilla extract", "flour_baking", 288, 0.1, 13, 0.1, 0, ["vanilla", "vanilla essence", "vanilla bean paste"]),
    ("add_019", "baking soda", "flour_baking", 0, 0, 0, 0, 0, ["bicarbonate of soda", "bicarb", "baking soda"]),
    ("add_020", "maple syrup", "flour_baking", 260, 0, 67, 0.1, 0, ["golden syrup", "agave syrup"]),
    ("add_021", "wine", "beverages", 83, 0.1, 2.6, 0, 0, ["white wine", "red wine", "dry white wine", "dry red wine"]),
    ("add_022", "caster sugar", "flour_baking", 400, 0, 100, 0, 0,
     ["icing sugar", "powdered sugar", "confectioners sugar", "golden caster sugar", "superfine sugar"]),
    ("add_023", "self-raising flour", "flour_baking", 340, 9, 72, 1.2, 3,
     ["self raising flour", "self-rising flour", "wholemeal flour", "whole wheat flour", "bread flour",
      "strong white flour", "cornflour", "cornstarch", "corn starch"]),
    # vegetables & pulses
    ("add_030", "peas", "vegetables", 81, 5.4, 14.5, 0.4, 5.1, ["garden peas", "green peas", "petits pois", "đậu hà lan"]),
    ("add_031", "leek", "vegetables", 61, 1.5, 14, 0.3, 1.8, ["tỏi tây"]),
    ("add_032", "kale", "vegetables", 49, 4.3, 8.8, 0.9, 3.6, ["cavolo nero", "cải xoăn"]),
    ("add_033", "celery", "vegetables", 16, 0.7, 3, 0.2, 1.6, ["celery stick", "celery sticks", "cần tây"]),
    ("add_034", "cauliflower", "vegetables", 25, 1.9, 5, 0.3, 2, ["súp lơ trắng", "bông cải trắng"]),
    ("add_035", "butternut squash", "vegetables", 45, 1, 12, 0.1, 2, ["squash", "pumpkin", "bí đỏ"]),
    # Per 100 g of can contents as sold (beans + liquid): a 400 g can drains to ~240 g.
    ("add_036", "canned beans", "legumes", 65, 4.2, 9.8, 0.4, 3.6,
     ["mixed beans", "kidney beans", "red kidney beans", "butter beans", "cannellini beans",
      "borlotti beans", "pinto beans", "haricot beans", "white beans", "lima beans", "beans"]),
    ("add_075", "canned chickpeas", "legumes", 84, 4.5, 13.5, 1.4, 4, ["canned chickpea", "canned garbanzo beans"]),
    ("add_076", "canned lentils", "legumes", 65, 5, 11, 0.3, 4.5, []),
    ("add_037", "baked beans", "legumes", 78, 4.8, 13, 0.4, 4, []),
    ("add_038", "sweetcorn", "vegetables", 86, 3.3, 19, 1.4, 2, ["sweet corn kernels", "corn kernels"]),
    ("add_039", "parsley", "spices_herbs", 36, 3, 6, 0.8, 3.3, ["flat-leaf parsley", "curly parsley", "mùi tây"]),
    ("add_040", "chives", "spices_herbs", 30, 3.3, 4.4, 0.7, 2.5, []),
    ("add_041", "mint", "spices_herbs", 70, 3.8, 15, 0.9, 8, ["mint leaves", "fresh mint", "bạc hà"]),
    # grains & bakery
    ("add_050", "dried pasta shapes", "grains", 371, 13, 75, 1.5, 3.2,
     ["penne", "tagliatelle", "fusilli", "rigatoni", "macaroni", "orzo", "farfalle", "conchiglie",
      "lasagne sheets", "lasagna noodles", "egg noodles", "spaghetti", "linguine", "fettuccine",
      "pappardelle", "long pasta", "pasta shapes"]),
    ("add_051", "uncooked white rice", "grains", 360, 6.7, 79, 0.6, 1.3,
     ["long grain rice", "long-grain rice", "basmati rice", "jasmine rice", "risotto rice",
      "arborio rice", "paella rice", "white rice"]),
    ("add_052", "gnocchi", "grains", 150, 3.5, 32, 0.5, 2, []),
    ("add_053", "tortilla", "grains", 310, 8, 52, 7.5, 3,
     ["tortillas", "flour tortilla", "flour tortillas", "wraps", "tortilla wraps"]),
    ("add_054", "naan", "grains", 290, 9, 50, 6, 2, ["naan bread", "pitta", "pitta bread", "pita bread"]),
    ("add_055", "pie crust", "flour_baking", 440, 5, 48, 26, 1.5,
     ["refrigerated pie crust", "dough", "pastry", "shortcrust pastry", "pie pastry", "pie dough", "pastry for double-crust pie"]),
    # meat, dairy
    ("add_060", "sausage", "meat", 300, 12, 3, 27, 0,
     ["sausages", "pork sausage", "pork sausages", "chipolatas", "xúc xích"]),
    ("add_061", "chorizo", "meat", 455, 24, 1.9, 38, 0, []),
    ("add_062", "double cream", "dairy", 445, 1.7, 2.7, 48, 0, ["clotted cream"]),
    ("add_063", "single cream", "dairy", 193, 2.6, 3.9, 19, 0, ["light cream", "half-and-half", "cooking cream"]),
    ("add_064", "sour cream", "dairy", 198, 2.4, 4.6, 19, 0, ["soured cream"]),
    ("add_065", "crème fraîche", "dairy", 340, 2.4, 2.8, 36, 0, ["creme fraiche", "half-fat crème fraîche"]),
    ("add_066", "mascarpone", "dairy", 429, 4.8, 4.6, 44, 0, []),
    ("add_067", "halloumi", "dairy", 321, 21, 2.2, 25, 0, []),
    ("add_068", "feta", "dairy", 264, 14, 4, 21, 0, ["feta cheese"]),
    ("add_069", "ricotta", "dairy", 174, 11, 3, 13, 0, ["ricotta cheese"]),
    ("add_070", "rapeseed oil", "oils_fats", 884, 0, 0, 100, 0, ["groundnut oil", "peanut oil", "light olive oil"]),
    ("add_072", "fresh chilli", "vegetables", 40, 1.9, 8.8, 0.4, 1.5,
     ["chilli", "chillies", "red chilli", "red chillies", "green chilli", "green chillies",
      "bird's eye chilli", "jalapeño", "jalapeno", "jalapeños", "jalapenos", "scotch bonnet"]),
    ("add_073", "raisins", "fruits", 299, 3.1, 79, 0.5, 3.7, ["sultanas", "dried cranberries", "currants", "nho khô"]),
    ("add_074", "fish fillet", "seafood", 82, 18, 0, 0.7, 0,
     ["cod", "cod fillet", "cod fillets", "haddock", "pollock", "hake", "white fish", "white fish fillets", "basa"]),
    ("add_077", "coconut water", "beverages", 19, 0.7, 3.7, 0.2, 1.1, ["nước dừa", "nước dừa tươi"]),
    ("add_078", "fatty pork belly", "meat", 518, 9.3, 0, 53, 0,
     ["thịt ba chỉ", "ba chỉ", "thịt ba rọi", "ba rọi", "thịt ba chỉ heo", "streaky pork"]),
    ("add_079", "lean pork", "meat", 143, 21, 0, 6, 0,
     ["thịt nạc", "thịt nạc heo", "nạc dăm", "thịt nạc dăm", "thịt heo nạc", "thịt lợn nạc",
      "pork tenderloin", "pork fillet", "thịt nạc heo rừng"]),
    ("add_080", "tahini", "nuts_seeds", 595, 17, 21, 54, 9, ["sesame paste", "smooth tahini"]),
    ("add_081", "pine nuts", "nuts_seeds", 673, 14, 13, 68, 3.7, ["pine nut", "hạt thông"]),
    ("add_082", "artichoke", "vegetables", 47, 3.3, 10.5, 0.2, 5.4, ["artichokes", "artichoke hearts", "baby artichokes"]),
    ("add_071", "whole milk", "dairy", 61, 3.2, 4.8, 3.3, 0, ["full-fat milk"]),
]


def build() -> List[Dict[str, Any]]:
    return [
        {
            "id": i, "name": n, "aliases": a, "category": c,
            "calories_per_100g": float(k), "protein_per_100g": float(p),
            "carbs_per_100g": float(cb), "fat_per_100g": float(f), "fiber_per_100g": float(fb),
            "source": "USDA_ref", "notes": "Added from evaluation (evaluation/README.md)",
        }
        for i, n, c, k, p, cb, f, fb, a in _ROWS
    ]


FOOD_ADDITIONS: List[Dict[str, Any]] = build()

# Typical weight of one item, keyed by canonical food name. Used when a recipe
# counts items ("1 onion", "4 chicken breasts") instead of weighing them.
COUNT_ADDITIONS: Dict[str, Dict[str, Any]] = {
    "onion":          {"default_g": 150.0, "notes": "1 medium onion ≈ 150g"},
    "bell pepper":    {"default_g": 150.0, "notes": "1 pepper ≈ 150g"},
    "chicken breast": {"default_g": 170.0, "notes": "1 skinless breast ≈ 170g"},
    "chicken thigh":  {"default_g": 100.0, "notes": "1 boneless thigh ≈ 100g"},
    "sausage":        {"default_g": 60.0,  "notes": "1 pork sausage ≈ 60g"},
    "leek":           {"default_g": 150.0, "notes": "1 leek (trimmed) ≈ 150g"},
    "eggplant":       {"default_g": 300.0, "notes": "1 aubergine ≈ 300g"},
    "potato":         {"default_g": 170.0, "notes": "1 medium potato ≈ 170g"},
    "sweet potato":   {"default_g": 200.0, "notes": "1 sweet potato ≈ 200g"},
    "carrot":         {"default_g": 70.0,  "notes": "1 medium carrot ≈ 70g"},
    "tomato":         {"default_g": 120.0, "notes": "1 medium tomato ≈ 120g"},
    "cucumber":       {"default_g": 300.0, "notes": "1 cucumber ≈ 300g"},
    "zucchini":       {"default_g": 200.0, "notes": "1 courgette ≈ 200g"},
    "avocado":        {"default_g": 150.0, "notes": "1 avocado flesh ≈ 150g"},
    "chili pepper":   {"default_g": 10.0,  "notes": "1 fresh chilli ≈ 10g"},
    "ginger":         {"default_g": 15.0,  "notes": "1 thumb-sized piece ≈ 15g"},
    "celery":         {"default_g": 40.0,  "notes": "1 stick ≈ 40g"},
    "mushroom":       {"default_g": 18.0,  "notes": "1 mushroom ≈ 18g"},
    "spring onion":   {"default_g": 15.0,  "notes": "1 spring onion ≈ 15g"},
    "salmon":         {"default_g": 140.0, "notes": "1 fillet ≈ 140g"},
    "tortilla":       {"default_g": 45.0,  "notes": "1 flour tortilla ≈ 45g"},
    "naan":           {"default_g": 90.0,  "notes": "1 naan ≈ 90g"},
    "pie crust":      {"default_g": 200.0, "notes": "1 refrigerated crust ≈ 200g"},
    "stock cube":     {"default_g": 10.0,  "notes": "1 stock cube ≈ 10g"},
    "fresh chilli":   {"default_g": 10.0,  "notes": "1 fresh chilli ≈ 10g"},
    "egg white":      {"default_g": 33.0,  "notes": "1 large egg white ≈ 33g"},
    "egg yolk":       {"default_g": 17.0,  "notes": "1 large egg yolk ≈ 17g"},
    "bacon":          {"default_g": 25.0,  "notes": "1 rasher ≈ 25g"},
    "fish fillet":    {"default_g": 140.0, "notes": "1 fillet ≈ 140g"},
    "butternut squash": {"default_g": 900.0, "notes": "1 squash ≈ 900g"},
    "lemon juice":    {"default_g": 15.0,  "notes": "juice of 1 lemon ≈ 15g"},
    # loose amounts written as words
    "knob":           {"default_g": 10.0,  "notes": "a knob (of butter) ≈ 10g"},
    "handful":        {"default_g": 30.0,  "notes": "a handful ≈ 30g"},
    "bunch":          {"default_g": 25.0,  "notes": "a small bunch of herbs ≈ 25g"},
    "sprig":          {"default_g": 1.0,   "notes": "a sprig ≈ 1g"},
    "dash":           {"default_g": 2.0,   "notes": "a dash ≈ 2g"},
    "splash":         {"default_g": 10.0,  "notes": "a splash ≈ 10ml"},
    "drizzle":        {"default_g": 5.0,   "notes": "a drizzle ≈ 5ml"},
    "thumb-sized piece": {"default_g": 15.0, "notes": "thumb-sized piece ≈ 15g"},
}

# Recipes give these in dry weight ("300g spaghetti"); the old table read them as cooked.
DRY_WEIGHT_ALIASES = ("spaghetti", "linguine", "fettuccine")
