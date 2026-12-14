"""The Substitution Agent's tools and the pool of foods it may choose from.

Everything the agent can recommend comes from `FOOD_DATABASE_EXTENDED`, a curated
list with known nutrition. The LLM never introduces a food of its own: a name it
proposes is looked up here, and if it is not in the pool or fails the safety
check it is dropped. That keeps "what could a substitute be?" a closed set whose
contents a person can review, which is what makes it safe to let a model choose.

Tools run in the backend on the already-authenticated caller's context. None of
them takes a user id, a token or a file path from the model.
"""
import re
import unicodedata
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

from app.data.food_database_extended import FOOD_DATABASE_EXTENDED
from app.services.macros_calculator.profile import UserContext
from app.services.nutrition_provider import UnitConversionService
from app.services.recipe_extractor import RecipeExtractor
from types import SimpleNamespace

from app.services.safety_validator import check_candidate, groups_for_allergy, normalize

ROLES = ("protein", "starch", "fat", "dairy", "sweetener", "seasoning", "vegetable", "fruit", "nuts")
ROLE_VI = {
    "protein": "đạm chính", "starch": "tinh bột", "fat": "chất béo", "dairy": "sữa/chế phẩm từ sữa",
    "sweetener": "chất tạo ngọt", "seasoning": "gia vị/nước chấm", "vegetable": "rau củ",
    "fruit": "trái cây", "nuts": "hạt",
}
# Roles where leaving the ingredient out is a reasonable answer.
OMITTABLE_ROLES = {"seasoning", "sweetener", "fat", "nuts"}

CATEGORY_ROLE = {
    "meat": "protein", "poultry": "protein", "seafood": "protein", "eggs": "protein", "legumes": "protein",
    "grains": "starch", "flour_baking": "starch", "vietnamese_foods": "starch",
    "oils_fats": "fat", "dairy": "dairy", "sauces_condiments": "seasoning", "spices_herbs": "seasoning",
    "vegetables": "vegetable", "fruits": "fruit", "nuts_seeds": "nuts",
}
# The database labels a few foods by shelf rather than by what they do.
NAME_ROLE = {
    "tofu": "protein", "fried tofu": "protein", "mung bean": "protein",
    "bean sprouts": "vegetable", "water spinach": "vegetable",
    "sugar": "sweetener", "brown sugar": "sweetener", "honey": "sweetener",
    "avocado": "fat",
    "banana": "fruit", "apple": "fruit", "mango": "fruit", "lemon": "fruit", "pineapple": "fruit",
    "strawberry": "fruit", "orange": "fruit", "lime": "fruit",
    "baking powder": None, "yeast": None, "cocoa powder": None, "dark chocolate": None,
    "puff pastry": None, "breadcrumbs": None,
}
# Composite or ambiguous foods the dictionary cannot reason about: never offered.
NEVER_OFFER = {
    "cake", "puff pastry", "ice cream", "white chocolate", "milk chocolate", "jam",
    "pork blood pudding", "beef pho broth", "shrimp paste",
}

# Weight to assume when a quantity cannot be read at all ("1 muỗng", "a pinch"):
# one tablespoon-ish for things used in small amounts, 100 g otherwise. Shown to
# the user as an estimate.
DEFAULT_GRAMS_BY_ROLE = {"seasoning": 15.0, "sweetener": 10.0, "fat": 14.0, "nuts": 30.0}

TOP_OPTIONS = 3
SHORTLIST = 8
MAX_NAME_CHARS = 80


@dataclass(frozen=True)
class Food:
    name: str
    name_vi: str
    category: str
    role: str
    calories: float
    protein: float
    carbs: float
    fat: float
    aliases: Tuple[str, ...] = ()

    def lines(self) -> List[str]:
        """Every way this food is named, for the safety scan."""
        return [self.name, *self.aliases]


def _has_vi_marks(text: str) -> bool:
    return any(unicodedata.category(c) == "Mn" for c in unicodedata.normalize("NFD", text)) or "đ" in text


def _build_pool() -> Tuple[Dict[str, Food], Dict[str, Food]]:
    by_name: Dict[str, Food] = {}
    by_key: Dict[str, Food] = {}
    for raw in FOOD_DATABASE_EXTENDED:
        name = raw["name"]
        if name in by_name or name in NEVER_OFFER:
            continue
        role = NAME_ROLE[name] if name in NAME_ROLE else CATEGORY_ROLE.get(raw.get("category"))
        if role is None:
            continue
        aliases = tuple(raw.get("aliases", []))
        name_vi = next((a for a in aliases if _has_vi_marks(a)), name)
        food = Food(
            name=name, name_vi=name_vi, category=raw.get("category", ""), role=role,
            calories=float(raw["calories_per_100g"]), protein=float(raw["protein_per_100g"]),
            carbs=float(raw["carbs_per_100g"]), fat=float(raw["fat_per_100g"]), aliases=aliases,
        )
        by_name[name] = food
        for key in (name, *aliases):
            by_key.setdefault(normalize(key), food)
    return by_name, by_key


POOL, _POOL_BY_KEY = _build_pool()


def find_food(name: str) -> Optional[Food]:
    """Exact name or alias only. No fuzzy matching: a near-miss is not a food we vouched for."""
    return _POOL_BY_KEY.get(normalize(name or ""))


def infer_role(ingredient_name: str) -> Tuple[str, str]:
    """(role, how) for an ingredient: pool lookup, then keyword; role 'other' if unknown."""
    food = find_food(ingredient_name)
    if food:
        return food.role, "database"
    text = normalize(ingredient_name)
    # Longest keyword first so "bơ lạt" wins over "bơ".
    for word, role in sorted(_KEYWORD_ROLE.items(), key=lambda kv: -len(kv[0])):
        if re.search(rf"(?<!\w){re.escape(word)}(?!\w)", text):
            return role, "keyword"
    for food in POOL.values():
        for key in (food.name, *food.aliases):
            k = normalize(key)
            if len(k) >= 3 and re.search(rf"(?<!\w){re.escape(k)}(?!\w)", text):
                return food.role, "database"
    return "other", "unknown"


_KEYWORD_ROLE = {
    "thịt": "protein", "cá": "protein", "tôm": "protein", "cua": "protein", "mực": "protein",
    "trứng": "protein", "gà": "protein", "heo": "protein", "lợn": "protein", "bò": "protein",
    "đậu hũ": "protein", "đậu phụ": "protein", "sườn": "protein", "gan": "protein",
    "gạo": "starch", "bún": "starch", "phở": "starch", "mì": "starch", "bánh mì": "starch",
    "bột": "starch", "khoai": "starch", "miến": "starch",
    "dầu": "fat", "mỡ": "fat", "bơ lạt": "fat",
    "sữa": "dairy", "phô mai": "dairy", "kem": "dairy",
    "đường": "sweetener", "mật": "sweetener",
    "nước mắm": "seasoning", "nước tương": "seasoning", "xì dầu": "seasoning", "muối": "seasoning",
    "tiêu": "seasoning", "sa tế": "seasoning", "mắm": "seasoning", "tương": "seasoning", "hạt nêm": "seasoning",
    "rau": "vegetable", "cải": "vegetable", "hành": "vegetable", "cà": "vegetable", "nấm": "vegetable",
    "đậu phộng": "nuts", "lạc": "nuts", "hạt": "nuts", "mè": "nuts", "vừng": "nuts",
}


# ------------------------------------------------------------------ safety and ranking

_PROFILE_LISTS = ("allergies", "health_conditions", "food_restrictions", "dietary_preferences", "disliked_foods")

# Allergen groups whose members commonly cross-react: someone allergic to shrimp
# is normally told to avoid crab, lobster and often molluscs too, and a peanut
# allergy often comes with tree-nut allergy. Detection in a recipe stays literal
# (it should not cry wolf), but a SUBSTITUTE we recommend should not gamble on
# the difference.
_SHELLFISH = ("giáp xác", "nhuyễn thể")
_FAMILY_ALIAS = {
    "shrimp": _SHELLFISH, "crab": _SHELLFISH, "lobster": _SHELLFISH, "mollusk": _SHELLFISH,
    "peanut": ("các loại hạt",), "tree_nut": ("các loại hạt",),
}


def expanded_profile(profile):
    """The profile as seen when vetting a substitute: allergies widened to their family."""
    extra: List[str] = []
    for item in getattr(profile, "allergies", None) or []:
        for group in groups_for_allergy(item):
            for alias in _FAMILY_ALIAS.get(group.key, ()):
                if alias not in extra:
                    extra.append(alias)
    if not extra:
        return profile
    data = {c: list(getattr(profile, c, None) or []) for c in _PROFILE_LISTS}
    data["allergies"] += extra
    return SimpleNamespace(**data)


def conflicts_for(food_or_name, profile) -> List[Any]:
    """Rule findings of a food (all of its names) against the profile, with
    cross-reactive allergen families included (see expanded_profile)."""
    profile = expanded_profile(profile)
    lines = food_or_name.lines() if isinstance(food_or_name, Food) else [food_or_name]
    found: List[Any] = []
    for line in lines:
        found += check_candidate(line, profile)
    return found


def is_safe(food: Food, profile) -> bool:
    """Any finding of any severity or confidence blocks a candidate. A substitute
    is worth offering only if nothing in the profile objects to it."""
    return not conflicts_for(food, profile)


def per_amount(food: Food, grams: float) -> Dict[str, float]:
    k = grams / 100.0
    return {"calories": round(food.calories * k, 1), "protein_g": round(food.protein * k, 1),
            "carbs_g": round(food.carbs * k, 1), "fat_g": round(food.fat * k, 1)}


@dataclass
class OriginalIngredient:
    """A recipe ingredient as stored by the analysis."""
    number: int                   # 1-based
    raw_text: str
    name: str
    quantity: float
    unit: str
    calories: float
    protein: float
    carbs: float
    fat: float
    grams: Optional[float] = None
    grams_estimated: bool = False
    role: str = "other"
    category: Optional[str] = None

    def __post_init__(self) -> None:
        found = find_food(self.name)
        self.category = found.category if found else None
        self.role = infer_role(self.name)[0]

        grams, status = self._grams(self.quantity, self.unit)
        if grams is None:
            # The stored quantity is often just "1 serving". The line as written
            # on the page ("200g tôm sú") usually says more, so read it again.
            # (Not for vague lines: "một ít" would otherwise read as half a gram.)
            if not UnitConversionService.is_vague(self.raw_text):
                try:
                    parsed = RecipeExtractor.parse_ingredient_line(self.raw_text)
                    grams, status = self._grams(parsed.quantity, parsed.unit)
                except Exception:
                    grams = None
                if grams is not None and grams < 1:
                    grams = None
        if grams is not None:
            self.grams = grams
        elif self.calories > 0 and found and found.calories > 0:
            # Back out the weight from the calories the analysis already stored.
            self.grams = round(self.calories / found.calories * 100.0, 1)
        else:
            self.grams, self.grams_estimated = DEFAULT_GRAMS_BY_ROLE.get(self.role, 100.0), True
        if status == "estimated":
            self.grams_estimated = True

    def _grams(self, quantity: Any, unit: Any) -> Tuple[Optional[float], str]:
        try:
            grams, status, _ = UnitConversionService.convert(
                quantity=float(quantity), unit=str(unit or ""), food_name=self.name,
                food_category=self.category,
            )
        except (TypeError, ValueError):
            return None, "unit_unknown"
        return (float(grams), status) if grams and grams > 0 else (None, status)


@dataclass
class RankInputs:
    goal: str
    remaining: Dict[str, float]   # calories, protein_g, carbs_g, fat_g still to eat today
    targets: Dict[str, float]     # daily calories, protein_g, carbs_g, fat_g


def rank_candidates(
    original: OriginalIngredient, profile, inputs: RankInputs, role: Optional[str] = None,
    exclude: Tuple[str, ...] = (),
) -> List[Tuple[float, Food, List[str]]]:
    """Safe foods of the same role, best first, each with the reasons it scored.

    Deterministic and explainable on purpose: ties break by name, and every
    point has a sentence attached.
    """
    role = role or original.role
    excluded = {normalize(x) for x in exclude}
    scored: List[Tuple[float, Food, List[str]]] = []
    original_food = find_food(original.name)
    grams = original.grams or 100.0
    orig_cal_per_100 = (original.calories / grams * 100.0) if grams and original.calories else (
        original_food.calories if original_food else 0.0)

    for food in POOL.values():
        if food.role != role or normalize(food.name) in excluded:
            continue
        if original_food and food.name == original_food.name:
            continue
        if not is_safe(food, profile):
            continue
        points, why = 0.0, ["cùng vai trò " + ROLE_VI.get(role, role)]
        if original.category and food.category == original.category:
            points += 3
            why.append("cùng nhóm thực phẩm")
        else:
            points += 1
        if orig_cal_per_100 > 0:
            gap = abs(food.calories - orig_cal_per_100) / orig_cal_per_100
            points -= min(2.0, gap)
            if gap <= 0.3:
                why.append("năng lượng tương đương")
        target_p = max(1.0, inputs.targets.get("protein_g", 120.0))
        need_p = max(0.0, min(1.0, inputs.remaining.get("protein_g", target_p) / target_p))
        if role == "protein":
            points += 2.0 * min(1.0, food.protein / 30.0) * need_p
            if food.protein >= 15 and need_p >= 0.4:
                why.append(f"giàu đạm ({food.protein:g} g/100 g), hôm nay bạn còn thiếu đạm")
        goal = (inputs.goal or "").lower()
        if "loss" in goal and food.calories <= orig_cal_per_100:
            points += 1.0
            why.append("ít calo hơn, hợp mục tiêu giảm cân")
        elif ("gain" in goal or "muscle" in goal) and food.protein > (original_food.protein if original_food else 0):
            points += 1.0
            why.append("nhiều đạm hơn, hợp mục tiêu tăng cơ/tăng cân")
        scored.append((round(points, 3), food, why))

    scored.sort(key=lambda t: (-t[0], t[1].name))
    return scored


# ------------------------------------------------------------------------------ toolbox

TOOL_SPECS = [
    {"name": "get_user_constraints", "args": {},
     "does": "Danh sách dị ứng, bệnh lý, kiêng khem, món không thích của người dùng."},
    {"name": "get_remaining_macros", "args": {},
     "does": "Calo và macro người dùng còn có thể ăn trong hôm nay."},
    {"name": "get_ingredient_role", "args": {"name": "tên nguyên liệu"},
     "does": f"Vai trò ẩm thực của nguyên liệu, một trong: {', '.join(ROLES)}, other."},
    {"name": "search_candidates", "args": {"role": "một vai trò", "ingredient_number": "số thứ tự (tùy chọn)"},
     "does": "Thực phẩm thay thế ĐÃ qua kiểm tra an toàn với hồ sơ, xếp hạng tốt nhất trước."},
    {"name": "check_safety", "args": {"name": "tên thực phẩm"},
     "does": "Kiểm tra một thực phẩm có xung đột với hồ sơ không."},
    {"name": "compute_nutrition", "args": {"ingredient_number": "số thứ tự", "name": "tên thực phẩm", "grams": "số gram (tùy chọn)"},
     "does": "Dinh dưỡng của thực phẩm và chênh lệch so với nguyên liệu gốc."},
]


class ToolError(Exception):
    pass


@dataclass
class ToolBox:
    profile: UserContext
    originals: List[OriginalIngredient]
    inputs: RankInputs
    calls: List[Dict[str, Any]] = field(default_factory=list)

    def _original(self, number: Any) -> OriginalIngredient:
        if not isinstance(number, int) or isinstance(number, bool) or not 1 <= number <= len(self.originals):
            raise ToolError("ingredient_number không hợp lệ")
        return self.originals[number - 1]

    @staticmethod
    def _name(value: Any) -> str:
        if not isinstance(value, str) or not value.strip() or len(value) > MAX_NAME_CHARS:
            raise ToolError("name phải là chuỗi ngắn, không rỗng")
        return value.strip()

    def get_user_constraints(self) -> Dict[str, Any]:
        p = self.profile
        return {"allergies": p.allergies, "health_conditions": p.health_conditions,
                "food_restrictions": p.food_restrictions, "dietary_preferences": p.dietary_preferences,
                "disliked_foods": p.disliked_foods}

    def get_remaining_macros(self) -> Dict[str, Any]:
        return {"remaining": self.inputs.remaining, "daily_targets": self.inputs.targets,
                "goal": self.inputs.goal}

    def get_ingredient_role(self, name: Any) -> Dict[str, Any]:
        role, how = infer_role(self._name(name))
        return {"role": role, "basis": how}

    def search_candidates(self, role: Any, ingredient_number: Any = None) -> Dict[str, Any]:
        if role not in ROLES:
            raise ToolError(f"role phải là một trong {list(ROLES)}")
        original = self._original(ingredient_number) if ingredient_number is not None else None
        if original is None:
            original = OriginalIngredient(0, "", "", 100.0, "g", 0, 0, 0, 0)
        ranked = rank_candidates(original, self.profile, self.inputs, role=role)[:SHORTLIST]
        return {"candidates": [_brief(f, score) for score, f, _ in ranked]}

    def check_safety(self, name: Any) -> Dict[str, Any]:
        text = self._name(name)
        food = find_food(text)
        if food is None:
            # Not a food we hold nutrition for: it can be checked, but never offered.
            found = check_candidate(text, self.profile)
            return {"in_database": False, "safe": False if found else None,
                    "conflicts": [f.reason for f in found][:3],
                    "note": "Không có trong cơ sở dữ liệu nên không thể đề xuất."}
        found = conflicts_for(food, self.profile)
        return {"in_database": True, "safe": not found, "conflicts": [f.reason for f in found][:3]}

    def compute_nutrition(self, ingredient_number: Any, name: Any, grams: Any = None) -> Dict[str, Any]:
        original = self._original(ingredient_number)
        food = find_food(self._name(name))
        if food is None:
            raise ToolError("thực phẩm không có trong cơ sở dữ liệu")
        if grams is None:
            grams = original.grams
        if isinstance(grams, bool) or not isinstance(grams, (int, float)) or not 1 <= grams <= 2000:
            raise ToolError("grams phải trong khoảng 1-2000")
        new = per_amount(food, float(grams))
        return {"amount_g": float(grams), "nutrition": new,
                "delta_vs_original": delta(new, original)}

    def call(self, tool: Any, args: Any) -> Dict[str, Any]:
        """Run one tool. Unknown tools and bad arguments come back as errors the
        model can read; they never raise to the caller."""
        if not isinstance(args, dict):
            args = {}
        allowed = {t["name"] for t in TOOL_SPECS}
        try:
            if tool not in allowed:
                raise ToolError(f"công cụ không tồn tại; dùng một trong {sorted(allowed)}")
            result = getattr(self, tool)(**{k: v for k, v in args.items() if k in
                                            {"name", "role", "ingredient_number", "grams"}})
        except ToolError as e:
            result = {"error": str(e)}
        except TypeError:
            result = {"error": "tham số không đúng"}
        self.calls.append({"tool": tool if isinstance(tool, str) else "?", "result": result})
        return result


def delta(new: Dict[str, float], original: OriginalIngredient) -> Dict[str, float]:
    return {"calories": round(new["calories"] - original.calories, 1),
            "protein_g": round(new["protein_g"] - original.protein, 1),
            "carbs_g": round(new["carbs_g"] - original.carbs, 1),
            "fat_g": round(new["fat_g"] - original.fat, 1)}


def _brief(food: Food, score: float) -> Dict[str, Any]:
    return {"name": food.name, "name_vi": food.name_vi, "calories_per_100g": food.calories,
            "protein_per_100g": food.protein, "carbs_per_100g": food.carbs,
            "fat_per_100g": food.fat, "score": score}
