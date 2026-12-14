"""English recipe lines from real pages (see evaluation/), and how they are priced.

Measured on 20 BBC Good Food / Taste of Home pages, these lines produced calorie
totals off by 100%+: "2 large eggs" read as 2 litres, "1-3/4 cups" as 1 serving,
"chicken stock" priced as chicken, counted vegetables as 0 g.
"""
import pytest

from app.main import app  # noqa: F401  creates the tables the autouse fixtures clean
from app.services.nutrition_provider import InternalDBNutritionProvider
from app.services.recipe_extractor import RecipeExtractor, _servings_from_yield


@pytest.mark.parametrize("line,quantity,unit,name", [
    ("2 large eggs", 2.0, "serving", "eggs"),                       # not "2 l" + "arge eggs"
    ("3 garlic cloves crushed", 3.0, "serving", "garlic cloves"),    # not "3 g" + "arlic"
    ("1 green chilli finely chopped", 1.0, "serving", "green chilli"),
    ("1-3/4 cups sliced carrots", 1.75, "cups", "carrots"),
    ("1 1/2 cups whole milk", 1.5, "cups", "milk"),
    ("2 x 400g cans chopped tomatoes", 800.0, "g", "canned tomatoes"),
    ("½ x 250g block halloumi sliced", 125.0, "g", "halloumi"),
    ("2 onions (320g), finely chopped", 320.0, "g", "onions"),
    ("4 cod fillets (about 125-150g each)", 550.0, "g", "cod fillets"),
    ("1 heaped tsp ground coriander", 1.0, "tsp", "ground coriander"),
    ("6 to 7 cups thinly sliced peeled tart apples", 7.0, "cups", "tart apples"),
    ("knob of butter", 1.0, "knob", "butter"),
    ("vegetable oil for frying", 1.0, "pinch", "vegetable oil"),
    ("lemon wedges to serve (optional)", 1.0, "pinch", "lemon wedges"),
])
def test_english_lines_give_the_amount_written_on_the_page(line, quantity, unit, name):
    item = RecipeExtractor.parse_ingredient_line(line)
    assert (item.quantity, item.unit, item.name) == (quantity, unit, name)
    assert item.raw_text == line


@pytest.mark.parametrize("raw,servings", [
    ("Makes 12", 12), ("Serves 4-6", 4), ("2 potpies (8 servings each)", 16),
    (["10", "1 loaf"], 10), (["12", "12 muffins"], 12), ("4 người", 4), (None, 1),
])
def test_servings_are_read_from_recipe_yield(raw, servings):
    assert _servings_from_yield(raw) == servings


@pytest.mark.parametrize("name,food", [
    ("chicken stock", "stock"),            # was: chicken (900 kcal for 500 ml)
    ("peas", "peas"),                      # was: chickpeas
    ("ground cumin", "cumin"),             # was: beef
    ("curry powder", "curry powder"),      # was: baking powder
    ("butter beans", "canned beans"),      # was: butter
    ("red chilli", "fresh chilli"),        # was: pesto
    ("onions", "onion"),
    ("penne", "dried pasta shapes"),
    ("thịt ba chỉ", "fatty pork belly"),   # was: beef
])
def test_foods_match_the_longest_whole_word_name(name, food):
    assert InternalDBNutritionProvider().find_food_match(name).matched_food_name == food


@pytest.mark.asyncio
async def test_counted_items_use_the_food_weight():
    provider = InternalDBNutritionProvider()
    onion = await provider.get_ingredient_nutrition("onion", 1, "serving")     # 150 g
    assert onion["calories"] == pytest.approx(60, abs=1)
    eggs = await provider.get_ingredient_nutrition("trứng", 10, "trái")         # 10 x 50 g, not 10 x 100 g
    assert eggs["calories"] == pytest.approx(715, abs=1)
