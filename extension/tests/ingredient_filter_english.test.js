const test = require("node:test");
const assert = require("node:assert/strict");
const { isLikelyIngredient } = require("../src/shared/ingredient_filter.js");

// Real lines from the 7 English pages (Taste of Home, Love & Lemons, Simply Recipes) the extension
// could not read once their Schema.org was removed: the filter only knew Vietnamese units.
test("English ingredient lines with cups, fractions and tick-box glyphs are recognised", () => {
  for (const line of [
    "2 cups diced peeled potatoes",
    "1-3/4 cups sliced carrots",
    "1 cup butter, cubed",
    "½ cup olive oil",
    "1/2 teaspoon salt",
    "1 1/2 tablespoons soy sauce",
    "▢ 1½ cups cooked chickpeas, drained and rinsed",
    "2 lbs chicken thighs",
    "8 oz cream cheese"
  ]) {
    assert.equal(isLikelyIngredient(line), true, line);
  }
});

test("English cooking instructions are still not ingredients", () => {
  for (const line of [
    "Preheat the oven to 350 degrees",
    "Stir in the 2 cups flour and mix until smooth",
    "Bake for 25 minutes or until golden brown",
    "Step 2: add the cups to the shelf"
  ]) {
    assert.equal(isLikelyIngredient(line), false, line);
  }
});

test("an English unit inside a longer word does not count", () => {
  assert.equal(isLikelyIngredient("3 cupboards and a chair"), false);
  assert.equal(isLikelyIngredient("2 cancellations this week"), false);
});
