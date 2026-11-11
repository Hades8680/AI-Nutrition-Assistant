/*
 * How a quantity is shown in the shopping list.
 *
 * Quantities from the analysis are the ones written on the page, for `baseServings`
 * (the serving count the recipe was first analysed at). The list shows them as
 * written at that count and scales them by selectedServing / baseServings when the
 * user changes the number of servings.
 * (They used to be multiplied by the selected serving alone, so asking for 2
 * servings doubled even a recipe that already listed enough for four.)
 *
 * Amounts that are not really amounts ("một ít", an unspecified "1 phần") are shown
 * as words or left blank instead of being scaled into "0.3 ít".
 *
 * Pure functions, no DOM: popup.js and `node --test` both use it.
 */
(function (root) {
  "use strict";

  // Units the analysis can return in English (the provider fallback) -> what a shopper reads.
  var UNIT_LABEL = {
    tbsp: "muỗng canh", tablespoon: "muỗng canh", tablespoons: "muỗng canh",
    tsp: "muỗng cà phê", teaspoon: "muỗng cà phê", teaspoons: "muỗng cà phê",
    cup: "chén", cups: "chén", clove: "tép", cloves: "tép",
    slice: "lát", slices: "lát", piece: "miếng", pieces: "miếng", can: "lon", tin: "lon",
    oz: "oz", lb: "lb", lbs: "lb"
  };
  var VAGUE_WORDS = { pinch: "một ít", "một ít": "một ít", ít: "một ít", chút: "một ít" };
  var UNSPECIFIED = { serving: 1, servings: 1, "phần": 1, "": 1 };

  function number(value) {
    var rounded = Math.round(value * 10) / 10;
    return String(rounded).replace(/\.0$/, "");
  }

  /**
   * item: { quantity, unit } as returned in ingredients_detail.
   * Returns "" when there is no amount worth showing.
   */
  function format(item, selectedServing, recipeServings) {
    if (!item || typeof item !== "object") return "";
    var unit = String(item.unit == null ? "" : item.unit).trim().toLowerCase();
    var quantity = Number(item.quantity);

    if (Object.prototype.hasOwnProperty.call(VAGUE_WORDS, unit)) return VAGUE_WORDS[unit];
    if (!isFinite(quantity) || quantity <= 0) return "";
    if (Object.prototype.hasOwnProperty.call(UNSPECIFIED, unit) && quantity === 1) return "";

    var selected = Number(selectedServing) > 0 ? Number(selectedServing) : 1;
    var servings = Number(recipeServings) >= 1 ? Number(recipeServings) : 1;
    var scaled = quantity * selected / servings;
    var label = UNIT_LABEL[unit] || (item.unit == null ? "" : String(item.unit).trim());
    return (number(scaled) + " " + label).trim();
  }

  var api = { format: format };
  root.ShoppingQuantity = api;
  if (typeof module !== "undefined" && module.exports) module.exports = api;
})(typeof self !== "undefined" ? self : globalThis);
