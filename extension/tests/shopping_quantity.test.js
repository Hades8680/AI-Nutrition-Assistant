const test = require("node:test");
const assert = require("node:assert/strict");
const { format } = require("../src/shared/shopping_quantity.js");

test("an amount written on the page is shown as written when the serving matches the recipe", () => {
  assert.equal(format({ quantity: 500, unit: "g" }, 4, 4), "500 g");
  assert.equal(format({ quantity: 3, unit: "củ" }, 1, 1), "3 củ");
  assert.equal(format({ quantity: 2, unit: "muỗng canh" }, 2, 2), "2 muỗng canh");
});

test("the amount scales with selected servings over recipe servings, not by selected servings alone", () => {
  // A recipe for 4 people listing 500 g: one portion is 125 g, eight people need 1000 g.
  assert.equal(format({ quantity: 500, unit: "g" }, 1, 4), "125 g");
  assert.equal(format({ quantity: 500, unit: "g" }, 8, 4), "1000 g");
  assert.equal(format({ quantity: 3, unit: "củ" }, 2, 4), "1.5 củ");
});

test("numbers are rounded to one decimal and never show a trailing .0", () => {
  assert.equal(format({ quantity: 1, unit: "g" }, 1, 3), "0.3 g");
  assert.equal(format({ quantity: 4, unit: "quả" }, 1, 2), "2 quả");
});

test("vague amounts are words, not numbers", () => {
  assert.equal(format({ quantity: 1, unit: "pinch" }, 1, 4), "một ít");
  assert.equal(format({ quantity: 1, unit: "pinch" }, 8, 1), "một ít");
});

test("an unspecified single portion shows nothing", () => {
  assert.equal(format({ quantity: 1, unit: "phần" }, 1, 4), "");
  assert.equal(format({ quantity: 1, unit: "serving" }, 2, 4), "");
});

test("English units are translated for the shopper", () => {
  assert.equal(format({ quantity: 2, unit: "tbsp" }, 2, 2), "2 muỗng canh");
  assert.equal(format({ quantity: 3, unit: "cloves" }, 1, 1), "3 tép");
});

test("missing or broken input degrades to an empty string, never NaN", () => {
  assert.equal(format(null, 1, 1), "");
  assert.equal(format({}, 1, 1), "");
  assert.equal(format({ quantity: "abc", unit: "g" }, 1, 1), "");
  assert.equal(format({ quantity: 0, unit: "g" }, 1, 1), "");
  // bad servings fall back to 1 instead of dividing by zero
  assert.equal(format({ quantity: 100, unit: "g" }, 0, 0), "100 g");
  assert.equal(format({ quantity: 100, unit: "g" }, undefined, undefined), "100 g");
});

test("a real quantity with the generic portion unit is kept (it is an amount, e.g. 2 phần)", () => {
  assert.equal(format({ quantity: 2, unit: "phần" }, 1, 1), "2 phần");
});
