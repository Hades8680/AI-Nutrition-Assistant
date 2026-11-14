/*
 * Decides whether a line of page text looks like a recipe ingredient.
 *
 * Why this is its own file: JavaScript's \b only knows ASCII word characters.
 * Next to "ủ", "ả", "ớ" or "đ" it never finds a boundary, so a pattern such as
 * /\b(củ|quả)\b/ silently fails for the very words this filter exists to
 * recognise. "Hành tím: 5 củ" and "Ớt: 1 quả" were dropped while
 * "Thịt ba chỉ: 500g" (all ASCII at the edges) was kept, and the extension
 * analysed three of eight ingredients. The boundaries below are Unicode-aware.
 *
 * Pure functions, no DOM: content_script.js and `node --test` both use it.
 */
(function (root) {
  "use strict";

  var START = "(?<![\\p{L}\\p{N}])";
  var END = "(?![\\p{L}\\p{N}])";

  function words(list) {
    return new RegExp(START + "(?:" + list + ")" + END, "iu");
  }

  // Vietnamese units first, then English ones (BBC, Taste of Home, Love & Lemons, Simply Recipes ...).
  // Before the English ones were added, every line of an English recipe was dropped when the page
  // had no JSON-LD, so the extension found no recipe at all.
  var UNITS = "g|gr|gram|gam|kg|kilogram|ml|l|lit|lít|muỗng|thìa|tbsp|tsp|tép|củ|trái|quả|lát|miếng|bát|chén|con|cây|nhánh|gói|hộp|lon|bó|lạng|kí|" +
    "cups?|oz|ounces?|lbs?|pounds?|tablespoons?|teaspoons?|cloves?|cans?|pinch|pinches|dash|slices?|sticks?|sprigs?|bunch|bunches|packages?|quarts?|pints?|gallons?|heads?|stalks?|handfuls?";
  // Amounts: "2", "1.5", "1/2", "1 1/2", "1-3/4" (mixed number), "½", "1½", "2-3"; then Vietnamese words.
  var QUANTITY = "\\d+\\s*[-–]\\s*\\d+\\/\\d+|\\d+\\s+\\d+\\/\\d+|\\d+\\/\\d+|\\d*[½⅓⅔¼¾⅛⅜⅝⅞]|\\d+\\s*[-–]\\s*\\d+|\\d+(?:[.,]\\d+)?|một|hai|ba|vài|nửa|ít|chút";
  var UNIT_PATTERN = new RegExp(START + "(?:" + QUANTITY + ")\\s*(?:" + UNITS + ")" + END, "iu");

  // "Kẹo đắng: 1 ít", "Muối: vừa đủ". Only at the END of the line, so prose such as
  // "ít dầu mỡ hơn" is not taken for an ingredient.
  var VAGUE_AT_END = new RegExp(
    START + "(?:\\d+\\s*)?(?:ít|chút|nhúm|tí|vừa đủ|vừa ăn|tùy thích|tuỳ thích)\\s*[.;,]?\\s*$", "iu"
  );

  var FOOD_PATTERN = words([
    "thịt", "bò", "heo", "lợn", "gà", "vịt", "cá", "tôm", "cua", "ghẹ", "trứng", "sữa", "bơ", "dầu", "muối",
    "tiêu", "đường", "nước mắm", "mắm", "hành", "tỏi", "gừng", "sả", "khoai", "khoai tây", "cà rốt", "cà chua",
    "củ cải", "cải", "măng", "rau", "ớt", "nấm", "phô mai", "mì", "gạo", "bún", "bánh", "lá thyme", "lá",
    "rượu vang", "rượu", "sốt", "nước cốt", "nước tương", "xì dầu", "bột", "sườn", "đậu", "mực", "ngao", "nghêu",
    "bạch tuộc", "dừa", "chanh", "giấm", "mật ong", "kẹo", "hạt nêm", "gia vị",
    // Common allergens: a line the filter drops is never checked for allergens.
    "hạt", "điều", "óc chó", "hạnh nhân", "lạc", "mè", "vừng", "tép", "hàu", "sò", "sò điệp", "hến", "ốc",
    "ruốc", "ngũ cốc", "yến mạch", "lúa mì",
    // Other everyday foods
    "dưa", "dưa leo", "chuối", "táo", "cam", "xoài", "dứa", "thơm", "nho", "dâu", "lê", "ngô", "bắp", "bí",
    "mướp", "su su", "súp lơ", "bông cải", "quế", "hồi", "sữa chua", "kem", "tương", "miến", "phở", "nếp", "chả", "giò"
  ].join("|"));

  var NOT_AN_INGREDIENT = ["bước ", "đun sôi", "phi thơm", "trộn đều"];

  // The shapes of an ingredient line, whatever the food is called:
  //   "50g yến mạch", "- 1 quả táo"  (amount first, a short line)
  //   "Dưa leo: 1 quả"               (name, colon, amount at the end)
  // A food word list can never be complete, and a line it misses is never checked
  // for allergens, so the shape alone is enough when the line is this short.
  var AMOUNT = "(?:" + QUANTITY + ")\\s*(?:" + UNITS + ")" + END;
  var AMOUNT_FIRST = new RegExp("^\\s*(?:[-+•*▢☐□◻]\\s*)?" + AMOUNT, "iu");
  var NAME_COLON_AMOUNT = new RegExp("^[^:]{1,40}:\\s*(?:\\d+\\s*-\\s*)?" + AMOUNT + "\\s*[.;,]?\\s*$", "iu");
  var MAX_SHAPE_WORDS = 8;

  function isLikelyIngredient(text) {
    if (!text || typeof text !== "string") return false;
    var lower = text.toLowerCase();
    for (var i = 0; i < NOT_AN_INGREDIENT.length; i++) {
      if (lower.indexOf(NOT_AN_INGREDIENT[i]) !== -1) return false;
    }
    var short = lower.trim().split(/\s+/).length <= MAX_SHAPE_WORDS;
    if (short && (AMOUNT_FIRST.test(lower) || NAME_COLON_AMOUNT.test(lower)) && hasFoodName(lower)) return true;
    return (UNIT_PATTERN.test(lower) || VAGUE_AT_END.test(lower)) && FOOD_PATTERN.test(lower);
  }

  // Something besides the amount: "50g" or "2 quả" alone is not an ingredient.
  function hasFoodName(lower) {
    var rest = lower.replace(new RegExp(START + "(?:" + QUANTITY + ")\\s*(?:" + UNITS + ")" + END, "giu"), " ")
      .replace(/[-+•*:.,;()\d]/g, " ").trim();
    return /\p{L}{2,}/u.test(rest);
  }

  var api = { isLikelyIngredient: isLikelyIngredient };
  root.AINutIngredientFilter = api;
  if (typeof module !== "undefined" && module.exports) module.exports = api;
})(typeof self !== "undefined" ? self : globalThis);
