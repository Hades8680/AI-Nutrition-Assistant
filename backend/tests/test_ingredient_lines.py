"""Splitting "Tên: số lượng đơn vị" lines into a name, a quantity and a unit.

Vietnamese recipe pages write ingredients as "Thịt ba chỉ: 500g". The shopping list
showed the whole line as the name and "1 phần" as the amount.
"""
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.services.gemini_nutrition_service import GeminiNutritionService, gemini_nutrition_service
from app.services.recipe_extractor import RecipeExtractor

client = TestClient(app)

PAGE_LINES = [
    "Thịt ba chỉ: 500g",
    "Củ cải trắng: 3 củ",
    "Hành tím: 5 củ",
    "Ớt: 1 quả",
    "Dầu ăn: 3 muỗng canh",
    "Nước mắm: 2 muỗng canh",
    "Kẹo đắng: 1 ít",
    "Gia vị thông dụng: Muối, đường, bột ngọt, tiêu xay",
]


@pytest.mark.parametrize("line,name,quantity,unit", [
    ("Thịt ba chỉ: 500g", "Thịt ba chỉ", 500.0, "g"),
    ("Củ cải trắng: 3 củ", "Củ cải trắng", 3.0, "củ"),
    ("Ớt: 1 quả", "Ớt", 1.0, "quả"),
    ("Dầu ăn: 3 muỗng canh", "Dầu ăn", 3.0, "muỗng canh"),
    ("Nước mắm: 2 muỗng canh", "Nước mắm", 2.0, "muỗng canh"),
    ("Kẹo đắng: 1 ít", "Kẹo đắng", 1.0, "pinch"),
    ("Muối: vừa đủ", "Muối", 1.0, "pinch"),
    ("500g thịt ba chỉ", "thịt ba chỉ", 500.0, "g"),
    ("2 muỗng canh nước mắm", "nước mắm", 2.0, "muỗng canh"),
    # the second real article (cá hấp xì dầu)
    ("Cá: 800g", "Cá", 800.0, "g"),
    ("Gừng: 1 nhánh", "Gừng", 1.0, "nhánh"),
    ("Rau mùi, hành lá: 1 ít", "Rau mùi, hành lá", 1.0, "pinch"),
    ("Ớt: 2-3 quả", "Ớt", 3.0, "quả"),                       # a range: buy enough for the larger figure
    ("Ớt: 2–3 quả", "Ớt", 3.0, "quả"),                       # written with an en dash
    ("Hành khô, tỏi: vài nhánh", "Hành khô, tỏi", 3.0, "nhánh"),   # "vài" = a few = 3
    ("Rượu hoặc giấm trắng: 1 ít", "Rượu hoặc giấm trắng", 1.0, "pinch"),
    ("Thịt: 300 - 400g", "Thịt", 400.0, "g"),
    ("Tỏi: 3-4 tép", "Tỏi", 4.0, "tép"),
    ("Hành: một vài củ", "Hành", 3.0, "củ"),
    ("Tiêu: nửa muỗng", "Tiêu", 0.5, "muỗng"),
    ("Cà chua: hai quả", "Cà chua", 2.0, "quả"),
])
def test_the_parser_gives_a_clean_name_with_its_quantity(line, name, quantity, unit):
    item = RecipeExtractor.parse_ingredient_line(line)
    assert (item.name, item.quantity, item.unit) == (name, quantity, unit)


def test_a_line_with_no_quantity_keeps_its_whole_text_as_the_name():
    item = RecipeExtractor.parse_ingredient_line(PAGE_LINES[-1])
    assert item.name == PAGE_LINES[-1] and item.unit == "serving"


def test_the_names_never_end_in_a_colon():
    for line in PAGE_LINES[:-1]:
        assert not RecipeExtractor.parse_ingredient_line(line).name.endswith(":")


def test_the_keyword_fallback_keeps_the_name_and_quantity_written_on_the_page():
    result = GeminiNutritionService()._heuristic_vietnamese_analyzer("Thịt kho củ cải", PAGE_LINES, None)
    got = {i["raw_text"]: (i["name"], i["quantity"], i["unit"]) for i in result["ingredients"]}
    assert len(got) == len(PAGE_LINES)                       # nothing dropped
    assert got["Thịt ba chỉ: 500g"] == ("Thịt ba chỉ", 500.0, "g")
    # It used to be renamed to the table's "Gia vị nêm nếm" with "1 phần".
    assert got["Nước mắm: 2 muỗng canh"] == ("Nước mắm", 2.0, "muỗng canh")
    assert got["Hành tím: 5 củ"] == ("Hành tím", 5.0, "củ")
    assert got["Ớt: 1 quả"] == ("Ớt", 1.0, "quả")
    assert got["Kẹo đắng: 1 ít"] == ("Kẹo đắng", 1.0, "pinch")
    # No quantity on the page: an honest placeholder, not an invented amount.
    assert got[PAGE_LINES[-1]][1:] == (1.0, "phần")


def test_the_nutrition_still_comes_from_the_table_not_from_the_parsed_amount():
    result = GeminiNutritionService()._heuristic_vietnamese_analyzer("x", ["Thịt ba chỉ: 500g"], None)
    item = result["ingredients"][0]
    assert item["weight_g"] == 500.0 and item["calories"] == 1355.0


def test_the_analysis_response_carries_the_quantities(fake_macros, monkeypatch):
    async def use_the_keyword_fallback(recipe_name, raw_ingredients, servings=None):
        return GeminiNutritionService()._heuristic_vietnamese_analyzer(recipe_name, raw_ingredients, servings)
    monkeypatch.setattr(gemini_nutrition_service, "analyze_recipe_ingredients", use_the_keyword_fallback)

    token = fake_macros.create_user("a@example.com")
    res = client.post("/api/recipes/analyze", headers={"Authorization": f"Bearer {token}"},
                      json={"name": "Thịt kho củ cải", "servings": 4, "raw_ingredients_text": PAGE_LINES})
    assert res.status_code == 200
    detail = {i["raw_text"]: i for i in res.json()["nutrition"]["ingredients_detail"]}
    assert detail["Củ cải trắng: 3 củ"]["name"] == "Củ cải trắng"
    assert (detail["Củ cải trắng: 3 củ"]["quantity"], detail["Củ cải trắng: 3 củ"]["unit"]) == (3.0, "củ")
    assert (detail["Thịt ba chỉ: 500g"]["quantity"], detail["Thịt ba chỉ: 500g"]["unit"]) == (500.0, "g")
    assert len(detail) == len(PAGE_LINES)


def test_number_words_are_only_read_as_numbers_when_a_unit_follows():
    # "ba" in a name and "Năm" (year) are not quantities.
    assert RecipeExtractor.parse_ingredient_line("ba chỉ: 500g").name == "ba chỉ"
    item = RecipeExtractor.parse_ingredient_line("Năm nay thịt rẻ")
    assert (item.name, item.unit) == ("Năm nay thịt rẻ", "serving")


SECOND_PAGE = [
    "Cá: 800g", "Gừng: 1 nhánh", "Rau mùi, hành lá: 1 ít", "Ớt: 2-3 quả",
    "Hành khô, tỏi: vài nhánh", "Rượu hoặc giấm trắng: 1 ít",
    "Gia vị: xì dầu, dầu hào, dầu ăn, mắm, hạt nêm, mì chính, tiêu",
]


def test_the_keyword_fallback_splits_every_line_of_the_second_page():
    result = GeminiNutritionService()._heuristic_vietnamese_analyzer("Cá hấp xì dầu", SECOND_PAGE, None)
    got = {i["raw_text"]: (i["name"], i["quantity"], i["unit"]) for i in result["ingredients"]}
    assert len(got) == len(SECOND_PAGE)
    assert got["Ớt: 2-3 quả"] == ("Ớt", 3.0, "quả")
    assert got["Hành khô, tỏi: vài nhánh"] == ("Hành khô, tỏi", 3.0, "nhánh")
    assert got["Cá: 800g"] == ("Cá", 800.0, "g")
    # a name must never still carry its own quantity
    for name, quantity, unit in got.values():
        assert ":" not in name or name.startswith("Gia vị")

