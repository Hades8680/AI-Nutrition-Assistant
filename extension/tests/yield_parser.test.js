const test = require("node:test");
const assert = require("node:assert/strict");
const { servingsFromYield } = require("../src/shared/yield_parser.js");

test("'2 potpies (8 servings each)' is 16 servings, not 2 (Taste of Home chicken potpie)", () => {
  assert.equal(servingsFromYield("2 potpies (8 servings each)"), 16);
  assert.equal(servingsFromYield(["2 potpies (8 servings each)"]), 16);
});

test("plain numbers and numeric values", () => {
  assert.equal(servingsFromYield("4"), 4);
  assert.equal(servingsFromYield(6), 6);
  assert.equal(servingsFromYield(["12"]), 12);
});

test("an entry that talks about servings wins over a bare number or a unit", () => {
  assert.equal(servingsFromYield(["1 loaf", "8 servings"]), 8);
  assert.equal(servingsFromYield(["10", "1 loaf"]), 10);
  assert.equal(servingsFromYield("Serves 4-6"), 4);
  assert.equal(servingsFromYield("Makes 12"), 12);
  assert.equal(servingsFromYield("4 người ăn"), 4);
});

test("missing or unreadable yield falls back to 1, never 0", () => {
  assert.equal(servingsFromYield(undefined), 1);
  assert.equal(servingsFromYield(""), 1);
  assert.equal(servingsFromYield("a few"), 1);
  assert.equal(servingsFromYield("0"), 1);
});
