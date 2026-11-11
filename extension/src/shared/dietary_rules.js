/*
 * Dietary profile rules shared by the popup and its tests.
 *
 * The limits mirror Macros-Calculator's schema (MAX_DIET_ITEMS = 30,
 * MAX_DIET_ITEM_CHARS = 60, no control characters, case-insensitive
 * de-duplication). They are checked here so the user gets a message instead of
 * a 422, but the server remains the authority: it re-validates everything.
 *
 * Pure functions only - no DOM, no chrome.* - so `node --test` can run them.
 */
(function (root) {
  "use strict";

  var MAX_ITEMS = 30;
  var MAX_CHARS = 60;
  // ASCII + C1 controls and the Unicode line separators; tab is tolerated and
  // collapsed to a space, exactly as on the server.
  var CONTROL = new RegExp(
    "[" + "\u0000-\u0008" + "\u000a-\u001f" + "\u007f-\u009f" +
    String.fromCharCode(0x2028) + String.fromCharCode(0x2029) + "]"
  );

  var LISTS = [
    { key: "allergies", label: "Dị ứng", hint: "Gây phản ứng nguy hiểm. Ví dụ: tôm, đậu phộng",
      suggestions: ["tôm", "cua", "cá", "đậu phộng", "hạt cây", "trứng", "sữa", "gluten", "đậu nành", "mè"] },
    { key: "health_conditions", label: "Bệnh lý", hint: "Ví dụ: gout, tiểu đường, huyết áp cao",
      suggestions: ["gout", "tiểu đường", "huyết áp cao", "dạ dày", "mỡ máu"] },
    { key: "food_restrictions", label: "Kiêng khem", hint: "Ví dụ: không ăn cay, kiêng đường",
      suggestions: ["không ăn cay", "kiêng đường"] },
    { key: "dietary_preferences", label: "Chế độ ăn", hint: "Ví dụ: ăn chay, thuần chay, keto",
      suggestions: ["ăn chay", "thuần chay", "keto", "low_carb"] },
    { key: "disliked_foods", label: "Không thích", hint: "Món bạn muốn tránh. Ví dụ: hành, nấm",
      suggestions: [] }
  ];

  function keys() {
    return LISTS.map(function (l) { return l.key; });
  }

  function codePoints(text) {
    return Array.from(text).length; // the server counts characters, not UTF-16 units
  }

  /** Validate one candidate item against the list it would join. */
  function addItem(list, raw) {
    var current = Array.isArray(list) ? list : [];
    var text = raw == null ? "" : String(raw);
    if (CONTROL.test(text)) {
      return { ok: false, list: current, error: "Không dùng ký tự xuống dòng hoặc ký tự điều khiển." };
    }
    var value = text.replace(/\s+/g, " ").trim();
    if (!value) return { ok: false, list: current, error: "" };
    if (codePoints(value) > MAX_CHARS) {
      return { ok: false, list: current, error: "Tối đa " + MAX_CHARS + " ký tự." };
    }
    var key = value.toLocaleLowerCase("vi");
    var duplicate = current.some(function (x) { return String(x).toLocaleLowerCase("vi") === key; });
    if (duplicate) return { ok: false, list: current, error: "“" + value + "” đã có trong danh sách." };
    if (current.length >= MAX_ITEMS) {
      return { ok: false, list: current, error: "Tối đa " + MAX_ITEMS + " mục mỗi danh sách." };
    }
    return { ok: true, list: current.concat([value]), value: value, error: "" };
  }

  function removeItem(list, value) {
    return (Array.isArray(list) ? list : []).filter(function (x) { return x !== value; });
  }

  function sameList(a, b) {
    a = Array.isArray(a) ? a : [];
    b = Array.isArray(b) ? b : [];
    return a.length === b.length && a.every(function (x, i) { return x === b[i]; });
  }

  /** Only the lists that differ from what was loaded - a PATCH must not touch the rest. */
  function buildPatch(snapshot, current) {
    var patch = {};
    keys().forEach(function (k) {
      if (!sameList(snapshot && snapshot[k], current && current[k])) {
        patch[k] = (current && current[k]) || [];
      }
    });
    return patch;
  }

  /** Normalise a server response into exactly the five lists. */
  function fromServer(data) {
    var out = {};
    keys().forEach(function (k) {
      out[k] = data && Array.isArray(data[k])
        ? data[k].filter(function (x) { return typeof x === "string"; }) : [];
    });
    return out;
  }

  var api = {
    MAX_ITEMS: MAX_ITEMS, MAX_CHARS: MAX_CHARS, LISTS: LISTS,
    keys: keys, addItem: addItem, removeItem: removeItem,
    buildPatch: buildPatch, fromServer: fromServer, sameList: sameList
  };
  root.DietaryRules = api;
  if (typeof module !== "undefined" && module.exports) module.exports = api;
})(typeof self !== "undefined" ? self : globalThis);
