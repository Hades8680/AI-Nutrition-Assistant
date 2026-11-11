/*
 * Number of servings from a Schema.org recipeYield.
 *
 * Why this is its own file: the content script used to take the first number it
 * found, so "2 potpies (8 servings each)" became 2 servings instead of 16 and the
 * per-serving calories came out about eight times too high (3,729 kcal instead of
 * 475 on the Taste of Home chicken potpie). This mirrors _servings_from_yield in
 * backend/app/services/recipe_extractor.py so both paths agree.
 *
 * Handles "4", ["10", "1 loaf"], "Serves 4-6", "Makes 12" and "2 potpies (8 servings each)".
 */
(function (root) {
  "use strict";

  function servingsFromYield(raw) {
    var values = Array.isArray(raw) ? raw : [raw];
    var texts = values.filter(function (v) { return v !== null && v !== undefined && v !== ""; })
      .map(String);
    if (!texts.length) return 1;
    // Prefer an entry that talks about servings, then a bare number.
    function rank(t) {
      if (/serv|người|phần/i.test(t)) return 0;
      if (/^\s*\d+\s*$/.test(t)) return 1;
      return 2;
    }
    var text = texts.map(function (t, i) { return { t: t, i: i }; })
      .sort(function (a, b) { return rank(a.t) - rank(b.t) || a.i - b.i; })[0].t;

    var each = text.match(/(\d+)\D+?\(?\s*(\d+)\s*servings?\s+each/i);
    if (each) return Math.max(1, parseInt(each[1], 10) * parseInt(each[2], 10));
    var near = text.match(/(\d+)\s*(?:servings?|người|phần)/i);
    if (near) return Math.max(1, parseInt(near[1], 10));
    var any = text.match(/\d+/);
    return any ? Math.max(1, parseInt(any[0], 10)) : 1;
  }

  var api = { servingsFromYield: servingsFromYield };
  root.AINutYieldParser = api;
  if (typeof module !== "undefined" && module.exports) module.exports = api;
})(typeof self !== "undefined" ? self : globalThis);
