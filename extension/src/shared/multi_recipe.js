/*
 * Pages with several recipes ("1. Ếch rang muối", "2. Ếch rang muối kiểu Tiktok").
 *
 * Why this is its own file: Điện máy XANH and similar sites put every method of a
 * page into ONE Schema.org Recipe (18 ingredients = 7 of method 1 + 11 of method 2,
 * recipeYield 2). The content script trusted JSON-LD first, so it analysed a dish
 * that does not exist: both methods summed, 4,163 kcal "for 2 people".
 *
 * The page itself is clearer than its JSON-LD: each method has its own
 * "Nguyên liệu làm … — Cho 2 người" block. The DOM part (finding those blocks) lives
 * in content_script.js; the decisions are here, pure and unit-tested:
 *   - what each block is called and how many people it serves;
 *   - whether the blocks are separate dishes, or parts of ONE dish
 *     ("Nguyên liệu làm nước sốt" + "Nguyên liệu làm thịt" stay one recipe);
 *   - whether they explain the JSON-LD list (then the JSON-LD was a merge, and the
 *     blocks win) or not (then JSON-LD stays).
 */
(function (root) {
  "use strict";

  var INGREDIENT_HEADING = /^\s*(?:(?:phần|mục)\s*\d{1,2}\s*[.:)\-–/]?\s*|\d{1,2}\s*[.:)\-–/]\s*)?(nguyên\s*liệu|thành\s*phần|chuẩn\s*bị\s*nguyên\s*liệu|ingredients?\b)/i;
  // "1. ếch rang muối", "1 Cá hồi sốt chanh bơ tỏi", "Món 2: Canh chua", "Cách 3 - …", "Công thức 1: …"
  var NUMBERED_PUNCT = /^\s*(?:(?:món|cách|công\s*thức|bài)\s*(?:số\s*)?)?(\d{1,2})\s*[.:)\-–/]\s*(\S.*)$/i;
  var NUMBERED_SPACE = /^\s*(?:(?:món|cách|công\s*thức|bài)\s*(?:số\s*)?)?(\d{1,2})(?:\s+(\S.*)|([A-ZÀÁẠẢÃÂẦẤẬẨẪĂẰẮẶẲẴÈÉẸẺẼÊỀẾỆỂỄÌÍỊỈĨÒÓỌỎÕÔỒỐỘỔỖƠỜỚỢỞỠÙÚỤỦŨƯỪỨỰỬỮỲÝỴỶỸĐ]\S.*))$/i;
  var PROCEDURE = /^(cách\s*(làm|nấu|chế\s*biến|chọn|sơ\s*chế|bảo\s*quản)|(?:\d+\s*)?(?:cách|món\s+(?:ngon|ăn|canh|chay|mặn)|công\s*thức|bước|mẹo|lưu\s*ý|bí\s*quyết|lợi\s*ích|tác\s*dụng|sai\s*lầm)(?=\s|$|[.:,\-–)])|hướng\s*dẫn|các\s*bước|thực\s*hiện|bước\s*\d|lưu\s*ý|mẹo|thưởng\s*thức|thành\s*phẩm|yêu\s*cầu)/i;
  var NON_DISH_REST = /^(?:[-–]\s*\d+\s*)?(?:g|gr|gram|kg|ml|l|lít|muỗng|thìa|chén|bát|củ|quả|trái|người|phần|suất|khẩu\s*phần|servings?|portions?|phút|giờ|ngày|tuần)(?=\s|$|[.,;)])/i;
  var SUBPART = /^(phần|nước\s*(sốt|xốt|chấm|dùng|lèo|mắm|cốt|đường|hầm)|sốt|xốt|nhân|vỏ|bột|gia\s*vị|đồ\s*chua|rau|ăn\s*kèm|trang\s*trí|ướp|topping)(?=\s|$|[.:,\-–)])/i;

  function squash(text) {
    return String(text == null ? "" : text).replace(/\s+/g, " ").trim();
  }

  function isIngredientHeading(text) {
    return INGREDIENT_HEADING.test(squash(text));
  }

  /** "Cho 2 người", "Khẩu phần: 4", "2-3 người ăn", "Serves 4" -> 2 / 4 / 2 / 4; null when nothing says so. */
  function servingsFromText(text) {
    var t = squash(text);
    var m = t.match(/(\d{1,2})\s*(?:[-–]\s*\d{1,2})?\s*(?:người|phần|suất|khẩu\s*phần|servings?|portions?)\b/i)
      || t.match(/(?:khẩu\s*phần|serves|servings?)\s*[:\s]\s*(\d{1,2})/i);
    if (!m) return null;
    var n = parseInt(m[1], 10);
    return n > 0 && n <= 50 ? n : null;
  }

  /** The dish named by a numbered heading ("1. ếch rang muối" or "1 Cá hồi sốt chanh bơ tỏi" -> dish name), or null. */
  function numberedTitle(text) {
    var t = squash(text);
    if (t.length > 160) return null;
    var m = t.match(NUMBERED_PUNCT) || t.match(NUMBERED_SPACE);
    if (!m) return null;
    var rest = (m[2] || m[3] || "").trim();
    if (!rest || NON_DISH_REST.test(rest) || PROCEDURE.test(rest) || isIngredientHeading(rest)) return null;
    return capitalise(rest);
  }

  /** "Nguyên liệu làm ếch rang muối Cho 2 người" -> "Ếch rang muối"; "" when the heading names no dish. */
  function dishFromIngredientHeading(text) {
    var t = squash(text)
      .replace(/\b(cho|dành\s*cho)\s*\d{1,2}\s*(?:[-–]\s*\d{1,2})?\s*(người|phần|suất)(\s*ăn)?/ig, "")
      .replace(INGREDIENT_HEADING, "")
      .replace(/^\s*(?:cần\s*(?:có|chuẩn\s*bị)\s*)?(?:để\s*)?(?:(?:làm|nấu|chế\s*biến|cho|của)\s+)?(?:món\s+)?[:\-–]?\s*/i, "")
      .trim();
    // An unclosed "(Công thức được chia sẻ từ …" is the site cutting the heading short.
    t = t.replace(/\s*\([^)]*$/, "").replace(/[:\-–]+$/, "").trim();
    return t.length >= 3 ? capitalise(t) : "";
  }

  function isDishIngredientHeading(text) {
    var dish = dishFromIngredientHeading(text);
    if (!dish || SUBPART.test(dish)) return false;
    return /(?:^|\s)món\s+\S+/i.test(squash(text)) || dish.split(/\s+/).length >= 2;
  }

  function capitalise(t) {
    return t ? t.charAt(0).toUpperCase() + t.slice(1) : t;
  }

  /** "(cắt và băm nhuyễn)" on its own line is a note on the ingredient above it, not an ingredient. */
  function mergeNotes(lines) {
    var out = [];
    (lines || []).forEach(function (raw) {
      var line = squash(raw);
      if (!line) return;
      if (/^\(.*\)?$/.test(line) && out.length) out[out.length - 1] += " " + line;
      else out.push(line);
    });
    return out;
  }

  // A block's line may carry a note the JSON-LD line does not ("Ớt hiểm 10 trái (băm nhuyễn)").
  function lineKey(line) {
    return squash(line).replace(/\s*\([^)]*\)?\s*$/, "").toLowerCase().normalize("NFC");
  }

  /**
   * Decide what the page's recipes are.
   *   jsonLd:   recipes from Schema.org (each {name, servings, raw_ingredients_text, ...})
   *   sections: one per "Nguyên liệu" block, in page order:
   *             {lines: [...], title: numbered heading's dish or null, headingText, servings: n|null}
   *   pageTitle: the article's title, for blocks that name no dish
   * Returns {recipes, reason} where recipes are plain objects ready for the popup
   * (source_url is added by the caller), or {recipes: null} to keep the old behaviour.
   */
  function splitSections(jsonLd, sections, pageTitle) {
    var usable = (sections || []).filter(function (s) { return s && s.lines && s.lines.length >= 2; });
    if (usable.length < 2) return { recipes: null, reason: "fewer than two ingredient blocks" };

    // Separate dishes, not parts of one: each block carries its own dish marker, a
    // numbered heading before it, its own dish-naming heading, or its own "Cho N người".
    // A recipe with "Nguyên liệu làm nước sốt" + "Nguyên liệu làm thịt" has none of these and stays whole.
    var anchored = usable.filter(function (s) {
      return s.title || s.servings || isDishIngredientHeading(s.headingText);
    });
    if (anchored.length < usable.length) return { recipes: null, reason: "blocks look like parts of one dish" };

    var ld = jsonLd || [];
    if (ld.length > 1) return { recipes: null, reason: "JSON-LD already lists the recipes separately" };
    if (ld.length === 1) {
      // Only override JSON-LD when it is the blocks merged: (nearly) every line it lists
      // is in one of the blocks, and it has more lines than any single block.
      var ldLines = (ld[0].raw_ingredients_text || []).map(lineKey).filter(Boolean);
      var inBlocks = {};
      usable.forEach(function (s) { s.lines.forEach(function (l) { inBlocks[lineKey(l)] = true; }); });
      var found = ldLines.filter(function (l) { return inBlocks[l]; }).length;
      var biggest = Math.max.apply(null, usable.map(function (s) { return s.lines.length; }));
      if (!ldLines.length || found / ldLines.length < 0.8 || ldLines.length <= biggest) {
        return { recipes: null, reason: "JSON-LD is not the blocks merged" };
      }
    }

    var fallbackServings = ld.length === 1 ? (ld[0].servings || 1) : 1;
    var seen = {};
    var recipes = usable.map(function (s, i) {
      var name = s.title || dishFromIngredientHeading(s.headingText) || squash(pageTitle) || "Công thức món ăn";
      // Two blocks for the same dish name ("Ếch rang muối" twice): number them so they can be told apart.
      var key = name.toLowerCase();
      seen[key] = (seen[key] || 0) + 1;
      return {
        name: name,
        servings: s.servings || fallbackServings,
        raw_ingredients_text: s.lines.slice(),
        instructions: [],
        _index: i
      };
    });
    recipes.forEach(function (r) {
      if (seen[r.name.toLowerCase()] > 1) r.name = "Cách " + (r._index + 1) + ": " + r.name;
      delete r._index;
    });
    return { recipes: recipes, reason: ld.length === 1 ? "JSON-LD merged several recipes" : "several dishes on the page" };
  }

  var api = {
    isIngredientHeading: isIngredientHeading,
    isDishIngredientHeading: isDishIngredientHeading,
    servingsFromText: servingsFromText,
    mergeNotes: mergeNotes,
    numberedTitle: numberedTitle,
    dishFromIngredientHeading: dishFromIngredientHeading,
    splitSections: splitSections
  };
  root.AINutMultiRecipe = api;
  if (typeof module !== "undefined" && module.exports) module.exports = api;
})(typeof self !== "undefined" ? self : globalThis);
