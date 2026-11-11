const test = require("node:test");
const assert = require("node:assert/strict");
const { isLikelyIngredient } = require("../src/shared/ingredient_filter.js");

// The ingredient list of a real article (vietnamnet.vn, "thịt kho củ cải"). The old filter kept
// three of these eight lines, so the extension analysed - and checked for allergens - only those.
const REAL_PAGE = [
  "Thịt ba chỉ: 500g",
  "Củ cải trắng: 3 củ",
  "Hành tím: 5 củ",
  "Ớt: 1 quả",
  "Dầu ăn: 3 muỗng canh",
  "Nước mắm: 2 muỗng canh",
  "Kẹo đắng: 1 ít"
];

test("every ingredient with a quantity on that page is recognised", () => {
  for (const line of REAL_PAGE) {
    assert.equal(isLikelyIngredient(line), true, line);
  }
});

test("units and food words that start or end with Vietnamese letters are matched", () => {
  // \b in JavaScript is ASCII-only, so each of these used to fail.
  for (const line of ["5 củ hành", "1 quả ớt", "2 quả đậu bắp", "1 lát đường", "3 củ cải"]) {
    assert.equal(isLikelyIngredient(line), true, line);
  }
});

test("ordinary ingredient lines from other sites still work", () => {
  for (const line of ["200g ức gà", "1 tbsp olive oil dầu", "2 tép tỏi", "100 ml sữa tươi", "1,5 kg thịt bò", "một nhánh gừng", "500 g tôm"]) {
    assert.equal(isLikelyIngredient(line), true, line);
  }
});

test("instructions and prose are not mistaken for ingredients", () => {
  for (const line of [
    "Bước 1: sơ chế 500g thịt", "Đun sôi nước rồi cho 2 củ hành vào", "Phi thơm tỏi với 1 muỗng dầu",
    "Trộn đều 3 muỗng đường", "Cách làm thịt kho củ cải trắng đơn giản", "", null, undefined, 42
  ]) {
    assert.equal(isLikelyIngredient(line), false, String(line));
  }
});

test("a number alone, or a food word alone, is not enough", () => {
  assert.equal(isLikelyIngredient("500g"), false);
  assert.equal(isLikelyIngredient("thịt ba chỉ"), false);
});

test("a food word inside another word does not count", () => {
  // "cà" in "cà phê" is a food word by itself, but "bò" must not match inside "bóng",
  // and a unit must not match inside a longer word.
  assert.equal(isLikelyIngredient("3 quảng cáo bóng đá"), false);
  assert.equal(isLikelyIngredient("2 conversations about bóng"), false);
});

test("a vague amount at the end of the line counts, but not when it starts a sentence", () => {
  assert.equal(isLikelyIngredient("Muối: vừa đủ"), true);
  assert.equal(isLikelyIngredient("Tiêu xay: một chút"), true);
  assert.equal(isLikelyIngredient("Nấu món này ít dầu mỡ hơn và nhiều rau"), false);
  // trailing space, full stop and a number before the word
  assert.equal(isLikelyIngredient("Kẹo đắng: 1 ít  "), true);
  assert.equal(isLikelyIngredient("Muối: vừa đủ."), true);
  assert.equal(isLikelyIngredient("Hạt nêm: 2 chút;"), true);
});

test("the lines of the second real article (cá hấp xì dầu) with their wording are recognised", () => {
  // "Gia vị: xì dầu, ..." has no quantity at all, so it is kept by position (see content_script),
  // not by this filter; the rest must pass here.
  for (const line of ["Cá: 800g", "Gừng: 1 nhánh", "Rau mùi, hành lá: 1 ít", "Ớt: 2-3 quả",
                      "Hành khô, tỏi: vài nhánh", "Rượu hoặc giấm trắng: 1 ít"]) {
    assert.equal(isLikelyIngredient(line), true, line);
  }
});

test("'vài' (a few) counts as a quantity", () => {
  assert.equal(isLikelyIngredient("Tỏi: vài tép"), true);
  assert.equal(isLikelyIngredient("vài củ hành"), true);
});


test("common allergens are recognised: a dropped line is never checked for allergens", () => {
  for (const line of ["50g hạt điều", "30g hạt óc chó", "100g lạc rang", "50g mè rang", "200g tép",
                      "100g hàu", "100g sò điệp", "Hạt điều rang: 50g", "2 muỗng canh mè"]) {
    assert.equal(isLikelyIngredient(line), true, line);
  }
});

test("a short amount-first or name-colon-amount line counts even for a food the list does not know", () => {
  for (const line of ["1 quả dưa leo", "1 quả chuối", "50g yến mạch", "1 quả táo", "Dưa leo: 1 quả",
                      "- 2 quả kiwi", "200g quinoa", "Hạt chia: 2 muỗng", "Kiwi: 2-3 quả"]) {
    assert.equal(isLikelyIngredient(line), true, line);
  }
});

test("the shape rule still rejects amounts alone, long prose and non-food units", () => {
  for (const line of ["2 quả", "500g", "1 muỗng:", "Thời gian nấu: 30 phút", "Khẩu phần: 4 người",
                      "2 quả bóng đá được bán ở cửa hàng gần nhà tôi với giá rất rẻ", "Calo: 300 kcal"]) {
    assert.equal(isLikelyIngredient(line), false, line);
  }
});
