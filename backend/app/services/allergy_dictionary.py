"""Reference data for the deterministic allergy / health check.

This is the SAFETY FLOOR, not the whole check: it must be small enough to review
line by line, and it must keep working when the LLM does not. Terms are
lower-case with Vietnamese diacritics (matching is diacritic-sensitive on
purpose: "cá" is fish, "cà" is tomato/eggplant).

Each allergen group has:
  aliases      what a user might type to mean this group ("hải sản", "lạc")
  includes     child groups ("hải sản" covers fish, crustaceans, molluscs)
  direct       terms that name the allergen itself        -> HIGH, DIRECT
  hidden_high  compounds that essentially always contain it -> HIGH, HIDDEN
  hidden_low   compounds that often, not always, contain it -> LOW,  HIDDEN
  exclude      phrases that contain a direct term but are NOT the allergen
               (soy milk is not dairy). Removed before matching that group.

Reviewing this list is a clinical-content task, not a coding one: adding a term
here changes who gets warned. See tests/test_allergy_dictionary.py for the
invariants a reviewer can rely on.
"""
from dataclasses import dataclass
from typing import Dict, Tuple


@dataclass(frozen=True)
class AllergenGroup:
    key: str
    label_vi: str
    aliases: Tuple[str, ...]
    includes: Tuple[str, ...] = ()
    direct: Tuple[str, ...] = ()
    hidden_high: Tuple[str, ...] = ()
    hidden_low: Tuple[str, ...] = ()
    exclude: Tuple[str, ...] = ()


def _g(**kw) -> AllergenGroup:
    return AllergenGroup(**kw)


ALLERGEN_GROUPS: Dict[str, AllergenGroup] = {g.key: g for g in [
    _g(key="seafood", label_vi="hải sản",
       aliases=("hải sản", "đồ biển", "seafood", "sea food"),
       includes=("fish", "crustacean", "mollusk")),
    _g(key="crustacean", label_vi="giáp xác",
       aliases=("giáp xác", "crustacean", "crustaceans", "shellfish", "động vật có vỏ"),
       includes=("shrimp", "crab", "lobster")),
    _g(key="shrimp", label_vi="tôm",
       aliases=("tôm", "tép", "shrimp", "prawn"),
       # "ruốc" alone is also pork floss (ruốc thịt), so only "mắm ruốc" counts.
       direct=("tôm", "tép", "shrimp", "prawn"),
       hidden_high=("mắm tôm", "mắm ruốc", "bột tôm", "dầu tôm", "belacan", "shrimp paste"),
       hidden_low=("sa tế", "satay", "tom yum", "tôm yum", "nước dùng hải sản")),
    # NOTE "tép" is also the counting word for cloves and segments ("3 tép tỏi",
    # "Tỏi: vài tép", "tép bưởi"). Those uses are taken out before matching, see
    # COUNTER_WORDS below and safety_validator.without_counter_words.
    _g(key="crab", label_vi="cua/ghẹ",
       aliases=("cua", "ghẹ", "crab"),
       direct=("cua", "ghẹ", "crab", "crabmeat"),
       hidden_low=("bún riêu", "surimi", "thanh cua")),
    _g(key="lobster", label_vi="tôm hùm/tôm càng",
       aliases=("tôm hùm", "tôm càng", "lobster", "crayfish", "crawfish"),
       direct=("tôm hùm", "tôm càng", "lobster", "crayfish", "crawfish", "langoustine")),
    _g(key="mollusk", label_vi="nhuyễn thể",
       aliases=("nhuyễn thể", "mollusk", "mollusc", "mollusks", "sò", "ốc", "mực", "hàu", "nghêu"),
       direct=("sò", "ốc", "hàu", "nghêu", "ngao", "hến", "mực", "bạch tuộc", "điệp", "sò điệp",
               "clam", "oyster", "mussel", "scallop", "squid", "calamari", "octopus", "abalone",
               "bào ngư"),
       hidden_high=("sốt hàu", "dầu hào", "oyster sauce")),
    _g(key="fish", label_vi="cá",
       aliases=("cá", "fish"),
       direct=("cá", "fish", "salmon", "tuna", "cod", "anchovy", "anchovies", "sardine", "sardines",
               "mackerel", "trout", "tilapia", "cá hồi", "cá ngừ", "cá cơm", "cá mòi", "cá thu"),
       hidden_high=("nước mắm", "fish sauce", "mắm cá", "mắm nêm", "worcestershire", "bột cá"),
       hidden_low=("nước dùng hải sản", "caesar", "nước lèo", "mắm")),
    _g(key="peanut", label_vi="đậu phộng",
       aliases=("đậu phộng", "đậu phụng", "lạc", "peanut", "peanuts", "groundnut", "groundnuts"),
       direct=("đậu phộng", "đậu phụng", "lạc", "peanut", "groundnut", "bơ đậu phộng", "peanut butter"),
       hidden_low=("sa tế", "satay", "sốt satay", "tương hoisin", "hoisin", "pad thai", "gỏi cuốn")),
    _g(key="tree_nut", label_vi="hạt cây",
       aliases=("hạt cây", "tree nut", "tree nuts"),
       direct=("hạt điều", "óc chó", "hạnh nhân", "hạt dẻ", "hạt phỉ", "mắc ca", "macadamia",
               "cashew", "almond", "walnut", "pistachio", "pecan", "hazelnut", "brazil nut", "pine nut",
               "hạt thông"),
       hidden_low=("nutella", "praline", "marzipan", "pesto"),
       exclude=("sữa hạnh nhân", "almond milk")),
    _g(key="nuts", label_vi="các loại hạt",
       aliases=("các loại hạt", "nuts"),
       includes=("peanut", "tree_nut")),
    _g(key="egg", label_vi="trứng",
       aliases=("trứng", "egg", "eggs", "lòng trắng trứng"),
       direct=("trứng", "egg", "eggs", "lòng đỏ", "lòng trắng", "yolk", "egg white", "egg yolk", "flan",
               "custard"),
       hidden_high=("mayonnaise", "mayo", "sốt mayonnaise", "aioli", "meringue", "sốt trứng"),
       hidden_low=("bánh ngọt", "bánh quy", "tempura", "bột chiên giòn", "hollandaise", "carbonara")),
    _g(key="milk", label_vi="sữa",
       aliases=("sữa", "sữa bò", "dairy", "milk", "lactose", "chế phẩm từ sữa"),
       direct=("sữa", "milk", "phô mai", "pho mai", "pho mát", "cheese", "butter", "bơ lạt", "bơ nhạt",
               "kem tươi", "whipping cream", "heavy cream", "cream", "sữa chua", "yogurt", "yoghurt",
               "whey", "casein", "lactose", "sữa đặc", "ghee", "parmesan", "mozzarella"),
       hidden_low=("chocolate", "sô cô la", "socola", "bánh mì", "kem", "caramel"),
       exclude=("sữa đậu nành", "sữa dừa", "sữa hạnh nhân", "sữa yến mạch", "sữa gạo", "soy milk",
                "coconut milk", "coconut cream", "almond milk", "oat milk", "rice milk", "nước cốt dừa",
                "dừa")),
    _g(key="wheat", label_vi="gluten/lúa mì",
       aliases=("gluten", "lúa mì", "wheat", "bột mì", "celiac", "bệnh celiac"),
       direct=("lúa mì", "wheat", "bột mì", "flour", "bánh mì", "bread", "breadcrumb", "breadcrumbs",
               "bột chiên xù", "panko", "mì", "mì ý", "mì ống", "pasta", "spaghetti", "macaroni",
               "couscous", "semolina", "seitan", "lúa mạch", "barley", "lúa mạch đen", "rye", "malt",
               "bột nở", "bánh tráng cuốn", "bánh bao", "pizza", "tortilla"),
       hidden_high=("bột chiên giòn", "bột phủ"),
       hidden_low=("xì dầu", "nước tương", "soy sauce", "tương hoisin", "hoisin", "bia", "beer",
                   "nước sốt đóng chai"),
       exclude=("mì chính", "rice flour", "bột gạo", "almond flour", "coconut flour", "tapioca flour",
                "bột năng", "bột sắn", "bột bắp", "corn flour", "cornflour", "rice noodle", "rice noodles",
                "bún", "phở", "miến", "hủ tiếu")),
    _g(key="soy", label_vi="đậu nành",
       aliases=("đậu nành", "đậu tương", "soy", "soya", "soybean"),
       direct=("đậu nành", "đậu tương", "soy", "soya", "tofu", "đậu hũ", "đậu phụ", "tàu hũ", "miso",
               "tempeh", "edamame", "natto", "sữa đậu nành", "nước tương", "xì dầu", "tương đậu",
               "tương hột", "tương hạt"),
       hidden_low=("tương hoisin", "hoisin", "bột ngọt", "chả chay", "giò chay")),
    _g(key="sesame", label_vi="mè/vừng",
       aliases=("mè", "vừng", "sesame", "tahini"),
       direct=("mè", "vừng", "sesame", "tahini", "dầu mè", "dầu vừng", "mè đen", "mè trắng", "muối mè"),
       hidden_low=("hummus", "bánh mì", "gomashio")),
]}


@dataclass(frozen=True)
class RuleSet:
    """A health condition or diet and the ingredients that conflict with it."""

    key: str
    label_vi: str
    aliases: Tuple[str, ...]
    terms: Tuple[str, ...]
    reason_vi: str
    exclude: Tuple[str, ...] = ()


HEALTH_RULES: Dict[str, RuleSet] = {r.key: r for r in [
    RuleSet(
        key="gout", label_vi="gout",
        aliases=("gout", "gút", "bệnh gút", "bệnh gout", "tăng acid uric", "acid uric"),
        terms=("nội tạng", "gan", "thận heo", "thận bò", "cật", "óc", "tim heo", "bầu dục", "lòng heo",
               "lòng bò", "lòng non", "dạ dày", "mề", "tiết canh", "cá mòi", "cá cơm", "cá trích",
               "sardine", "anchovy", "herring",
               # Oily fish high in purines; the Substitution Agent offered these to
               # gout patients as "safe" before they were listed here.
               "cá thu", "cá ngừ", "mackerel", "tuna", "trout", "tôm", "sò", "hến", "nghêu", "hàu", "bia", "beer",
               "nước hầm xương", "nước xương", "bone broth", "thịt đỏ", "thịt bò", "thịt cừu"),
        reason_vi="giàu purin, có thể làm tăng acid uric",
    ),
    RuleSet(
        key="diabetes", label_vi="tiểu đường",
        aliases=("tiểu đường", "đái tháo đường", "diabetes", "tiểu đường type 2", "tiểu đường type 1",
                 "tiểu đường tuýp 2", "tiểu đường tuýp 1", "type 2", "type 1"),
        terms=("đường", "đường cát", "đường nâu", "sugar", "brown sugar", "sữa đặc", "condensed milk",
               "siro", "syrup", "mật ong", "honey", "mật mía", "nước ngọt", "soda", "coca", "kẹo",
               "bánh ngọt", "mứt", "chocolate", "sô cô la", "kem", "nước cốt dừa"),
        reason_vi="nhiều đường, có thể làm tăng đường huyết nhanh",
        exclude=("đường ray",),
    ),
    RuleSet(
        key="hypertension", label_vi="huyết áp cao",
        aliases=("huyết áp cao", "cao huyết áp", "tăng huyết áp", "hypertension", "high blood pressure"),
        terms=("nước mắm", "mắm", "nước tương", "xì dầu", "soy sauce", "hạt nêm", "bột ngọt", "mì chính",
               "dưa muối", "cà muối", "cá khô", "thịt muối", "lạp xưởng", "xúc xích", "giăm bông",
               "thịt hộp", "mì gói", "bacon", "ham", "sausage", "muối"),
        reason_vi="nhiều natri (muối), không tốt cho huyết áp",
    ),
    RuleSet(
        key="stomach", label_vi="dạ dày",
        aliases=("dạ dày", "viêm dạ dày", "đau dạ dày", "trào ngược", "trào ngược dạ dày", "gerd",
                 "loét dạ dày"),
        terms=("ớt", "chili", "sa tế", "tiêu", "cà phê", "coffee", "rượu", "bia", "giấm", "dấm", "chanh",
               "tỏi sống", "hành sống", "đồ chiên", "chiên giòn"),
        reason_vi="cay, chua hoặc kích thích, dễ làm đau/trào ngược dạ dày",
        exclude=("hạt tiêu sọ",),
    ),
    RuleSet(
        key="cholesterol", label_vi="mỡ máu",
        aliases=("mỡ máu", "mỡ máu cao", "cholesterol", "máu nhiễm mỡ", "rối loạn mỡ máu"),
        terms=("mỡ lợn", "mỡ heo", "mỡ chài", "da heo", "da gà", "nội tạng", "gan", "óc", "lòng đỏ",
               "bơ lạt", "butter", "bacon", "kem tươi", "nước cốt dừa", "chiên giòn"),
        reason_vi="nhiều chất béo bão hòa / cholesterol",
    ),
]}

_MEAT = ("thịt", "gà", "vịt", "heo", "lợn", "bò", "dê", "cừu", "ngan", "bacon", "ham", "sausage",
         "lạp xưởng", "xúc xích", "chicken", "pork", "beef", "lamb", "duck", "mỡ", "giò", "chả")
_FISH_SEAFOOD = ("cá", "tôm", "cua", "ghẹ", "mực", "sò", "ốc", "hàu", "nghêu", "hến", "bạch tuộc",
                 "nước mắm", "mắm tôm", "mắm ruốc", "mắm", "dầu hào", "fish", "shrimp", "crab",
                 "squid", "oyster", "fish sauce", "anchovy", "seafood", "hải sản")
_ANIMAL_OTHER = ("trứng", "egg", "sữa", "milk", "phô mai", "cheese", "bơ lạt", "butter", "mật ong",
                 "honey", "kem tươi", "sữa chua", "yogurt", "gelatin")

DIET_RULES: Dict[str, RuleSet] = {r.key: r for r in [
    RuleSet(
        key="vegetarian", label_vi="ăn chay",
        aliases=("ăn chay", "chay", "vegetarian", "ăn chay trường", "ăn chay có trứng sữa"),
        terms=_MEAT + _FISH_SEAFOOD,
        reason_vi="có nguồn gốc động vật, không hợp chế độ ăn chay",
        exclude=("chả chay", "giò chay", "thịt chay", "gà chay", "cá chay", "tôm chay", "bò chay",
                 "nước mắm chay", "mắm chay", "dầu hào chay", "gà tây chay", "ốc chay", "cá cảnh",
                 "cà chua", "cà phê", "cà rốt", "cà pháo", "cà tím"),
    ),
    RuleSet(
        key="vegan", label_vi="thuần chay",
        aliases=("thuần chay", "vegan", "ăn thuần chay"),
        terms=_MEAT + _FISH_SEAFOOD + _ANIMAL_OTHER,
        reason_vi="có nguồn gốc động vật, không hợp chế độ thuần chay",
        exclude=("chả chay", "giò chay", "thịt chay", "gà chay", "cá chay", "tôm chay", "bò chay",
                 "nước mắm chay", "mắm chay", "dầu hào chay", "ốc chay", "sữa đậu nành", "sữa dừa",
                 "sữa hạnh nhân", "sữa yến mạch", "soy milk", "coconut milk", "almond milk", "oat milk",
                 "bơ đậu phộng", "cà chua", "cà phê", "cà rốt", "cà pháo", "cà tím"),
    ),
    RuleSet(
        key="no_spicy", label_vi="không ăn cay",
        aliases=("không ăn cay", "không cay", "kiêng cay", "không ăn được cay", "tránh cay", "no spicy"),
        terms=("ớt", "sa tế", "chili", "cayenne", "tiêu", "wasabi", "mù tạt", "mustard", "tương ớt",
               "sriracha", "kim chi", "cay"),
        reason_vi="có đồ cay",
        exclude=("hạt tiêu sọ", "ớt chuông", "bell pepper"),
    ),
    RuleSet(
        key="no_sugar", label_vi="kiêng đường",
        aliases=("kiêng đường", "không đường", "không ăn đường", "ít đường", "đường tinh luyện",
                 "kiêng đường tinh luyện", "no sugar"),
        terms=("đường", "đường cát", "đường nâu", "sugar", "siro", "syrup", "mật ong", "honey", "mật mía",
               "sữa đặc", "condensed milk", "kẹo", "mứt"),
        reason_vi="có đường",
        exclude=("đường ray",),
    ),
]}


# Counting words that are also the name of an allergen. "tép" is a small shrimp,
# and also how cloves of garlic or segments of citrus are counted. It is treated
# as a counting word (and ignored) only when it sits next to one of these foods
# ("3 tép tỏi") or after a bare count in a line that names one ("Tỏi: vài tép").
# "100g tép khô" or "tép rang" are still shrimp.
COUNTER_WORDS: Tuple[str, ...] = ("tép",)
COUNTED_FOODS: Tuple[str, ...] = (
    "tỏi", "hành", "hành tím", "hành khô", "hành ta", "cam", "bưởi", "quýt", "chanh",
)
