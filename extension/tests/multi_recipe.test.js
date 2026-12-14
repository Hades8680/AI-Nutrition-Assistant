const test = require("node:test");
const assert = require("node:assert/strict");
const M = require("../src/shared/multi_recipe.js");

// The Điện máy XANH "ếch rang muối" page: two methods, one merged JSON-LD Recipe.
const METHOD_1 = ["Ếch 400 g", "Tỏi 1 củ", "Ớt sừng không cay 1 trái", "Muối 1/4 muỗng cà phê", "Giấm ăn 1 thìa", "Bột bắp 150 g", "Bột muối rang 50 g"];
const METHOD_2 = ["Thịt ếch 300 gr", "Tôm khô 100 gr", "Hạt điều 100 gr", "Chà bông 100 gr", "Bột ngọt 1/2 muỗng", "Ớt bột 1 muỗng",
  "Đường 2 muỗng", "Hạt nêm 1/2 muỗng", "Ngũ vị hương 1 ít", "Bột chiên xù 1 chén", "Dầu ăn 200 ml"];
const MERGED_LD = [{ name: "Cách làm ếch rang muối giòn rụm", servings: 2, raw_ingredients_text: METHOD_1.concat(METHOD_2) }];
const DMX_SECTIONS = [
  { lines: METHOD_1, title: M.numberedTitle("1. ếch rang muối"), headingText: "Nguyên liệu làm ếch rang muối Cho 2 người", servings: M.servingsFromText("Nguyên liệu làm ếch rang muối Cho 2 người") },
  { lines: METHOD_2, title: M.numberedTitle("2. Ếch rang muối (Công thức được chia sẻ từ Tiktok Vào bếp cùng Điện máy XANH)"),
    headingText: "Nguyên liệu làm Ếch rang muối (Công thức được chia sẻ từ Tiktok Vào bếp cùng Điện máy XANH Cho 2 người",
    servings: M.servingsFromText("Nguyên liệu làm Ếch rang muối (Công thức … Cho 2 người") }
];

test("a merged JSON-LD Recipe is split into the page's own recipes", () => {
  const r = M.splitSections(MERGED_LD, DMX_SECTIONS, "Cách làm ếch rang muối");
  assert.ok(r.recipes, r.reason);
  assert.equal(r.recipes.length, 2);
  assert.deepEqual(r.recipes.map((x) => x.raw_ingredients_text.length), [7, 11]);
  assert.deepEqual(r.recipes.map((x) => x.servings), [2, 2]);
  assert.equal(r.recipes[0].name, "Ếch rang muối");
  assert.match(r.recipes[1].name, /^Ếch rang muối \(Công thức được chia sẻ từ Tiktok/);
});

test("two blocks with the same dish name are numbered so the list can tell them apart", () => {
  const sections = DMX_SECTIONS.map((s) => Object.assign({}, s, { title: "Ếch rang muối" }));
  const r = M.splitSections(MERGED_LD, sections, "x");
  assert.deepEqual(r.recipes.map((x) => x.name), ["Cách 1: Ếch rang muối", "Cách 2: Ếch rang muối"]);
});

test("parts of one dish stay one recipe", () => {
  const sections = [
    { lines: ["500g thịt heo", "2 muỗng nước mắm"], title: null, headingText: "Nguyên liệu làm thịt", servings: null },
    { lines: ["1 muỗng đường", "2 muỗng giấm"], title: null, headingText: "Nguyên liệu làm nước sốt", servings: null }
  ];
  const ld = [{ name: "Thịt sốt", servings: 4, raw_ingredients_text: sections[0].lines.concat(sections[1].lines) }];
  assert.equal(M.splitSections(ld, sections, "Thịt sốt").recipes, null);
  assert.equal(M.splitSections([], sections, "Thịt sốt").recipes, null);
});

test("JSON-LD that is not the blocks merged is kept", () => {
  const ld = [{ name: "Other", servings: 2, raw_ingredients_text: ["1 quả trứng", "100 g bột mì", "50 ml sữa"] }];
  assert.equal(M.splitSections(ld, DMX_SECTIONS, "x").recipes, null);
  // JSON-LD listing only one of the methods: it is a correct single recipe, not a merge.
  const one = [{ name: "Ếch", servings: 2, raw_ingredients_text: METHOD_2 }];
  assert.equal(M.splitSections(one, DMX_SECTIONS, "x").recipes, null);
});

test("several JSON-LD recipes are already separate", () => {
  assert.equal(M.splitSections([MERGED_LD[0], MERGED_LD[0]], DMX_SECTIONS, "x").recipes, null);
});

test("without JSON-LD, numbered dishes with their own ingredient blocks are split", () => {
  const sections = [
    { lines: ["300g cá basa", "1 muỗng nước mắm"], title: M.numberedTitle("1. Cá kho tộ"), headingText: "Nguyên liệu", servings: null },
    { lines: ["200g bí đỏ", "100g thịt băm"], title: M.numberedTitle("Món 2: Canh bí đỏ"), headingText: "Nguyên liệu", servings: null }
  ];
  const r = M.splitSections([], sections, "2 món ngon");
  assert.deepEqual(r.recipes.map((x) => x.name), ["Cá kho tộ", "Canh bí đỏ"]);
  assert.deepEqual(r.recipes.map((x) => x.servings), [1, 1]);
});

test("one block, or blocks with fewer than 2 lines, change nothing", () => {
  assert.equal(M.splitSections([], [DMX_SECTIONS[0]], "x").recipes, null);
  assert.equal(M.splitSections([], [DMX_SECTIONS[0], { lines: ["x"], title: "B", servings: 2 }], "x").recipes, null);
});

test("servings, titles and dish names from headings", () => {
  assert.equal(M.servingsFromText("Nguyên liệu làm ếch rang muối Cho 2 người"), 2);
  assert.equal(M.servingsFromText("Khẩu phần: 4"), 4);
  assert.equal(M.servingsFromText("2-3 người ăn"), 2);
  assert.equal(M.servingsFromText("Nguyên liệu"), null);
  assert.equal(M.numberedTitle("1. ếch rang muối"), "Ếch rang muối");
  assert.equal(M.numberedTitle("1 Cá hồi sốt chanh bơ tỏi"), "Cá hồi sốt chanh bơ tỏi");
  assert.equal(M.numberedTitle("2Cá hồi áp chảo sốt chanh bơ tỏi"), "Cá hồi áp chảo sốt chanh bơ tỏi");
  assert.equal(M.numberedTitle("Cách 3 - Gà nướng mật ong"), "Gà nướng mật ong");
  assert.equal(M.numberedTitle("2. Cách làm ếch rang muối"), null);
  assert.equal(M.numberedTitle("2 cách làm món cá hồi sốt chanh bơ tỏi, thơm ngon bổ dưỡng"), null);
  assert.equal(M.numberedTitle("1. Nguyên liệu làm thịt kho"), null);
  assert.equal(M.numberedTitle("Chuẩn bị"), null);
  assert.equal(M.dishFromIngredientHeading("Nguyên liệu làm ếch rang muối Cho 2 người"), "Ếch rang muối");
  assert.equal(M.dishFromIngredientHeading("Nguyên liệu làm món cá hồi sốt chanh bơ tỏi"), "Cá hồi sốt chanh bơ tỏi");
  assert.equal(M.dishFromIngredientHeading("Nguyên liệu làm món cá hồi áp chảo sốt chanh bơ tỏi"), "Cá hồi áp chảo sốt chanh bơ tỏi");
  assert.equal(M.dishFromIngredientHeading("Nguyên liệu làm Ếch rang muối (Công thức được chia sẻ từ Tiktok Cho 2 người"), "Ếch rang muối");
  assert.equal(M.dishFromIngredientHeading("Nguyên liệu"), "");
  assert.ok(M.isIngredientHeading("Nguyên liệu làm ếch"));
  assert.ok(M.isIngredientHeading("1. Nguyên liệu làm thịt kho"));
  assert.ok(!M.isIngredientHeading("Cách chọn nguyên liệu"));
});

test("Bách hóa XANH multi-recipe page without dots or 'Cho N người' names each dish accurately", () => {
  const pageTitle = "2 cách làm món cá hồi sốt chanh bơ tỏi, thơm ngon bổ dưỡng";
  // Case 1: with space-numbered h2 headings ("1 Cá hồi...", "2 Cá hồi...")
  const sectionsWithNumberedH2 = [
    {
      lines: ["250g cá hồi", "20g bơ lạt", "1 trái chanh", "3 tép tỏi"],
      title: M.numberedTitle("1 Cá hồi sốt chanh bơ tỏi"),
      headingText: "Nguyên liệu làm món cá hồi sốt chanh bơ tỏi",
      servings: M.servingsFromText("Nguyên liệu làm món cá hồi sốt chanh bơ tỏi")
    },
    {
      lines: ["200g phi lê cá hồi", "1 muỗng canh bơ", "1/2 quả chanh", "1 muỗng tỏi băm"],
      title: M.numberedTitle("2 Cá hồi áp chảo sốt chanh bơ tỏi"),
      headingText: "Nguyên liệu làm món cá hồi áp chảo sốt chanh bơ tỏi",
      servings: M.servingsFromText("Nguyên liệu làm món cá hồi áp chảo sốt chanh bơ tỏi")
    }
  ];
  const r1 = M.splitSections([], sectionsWithNumberedH2, pageTitle);
  assert.ok(r1.recipes, r1.reason);
  assert.deepEqual(r1.recipes.map((x) => x.name), [
    "Cá hồi sốt chanh bơ tỏi",
    "Cá hồi áp chảo sốt chanh bơ tỏi"
  ]);

  // Case 2: even when preceding h2 has no number (title: null) and no servings, the "Nguyên liệu làm món ..." heading names each dish
  const sectionsFromIngredientHeadingOnly = sectionsWithNumberedH2.map((s) => Object.assign({}, s, { title: null }));
  const r2 = M.splitSections([], sectionsFromIngredientHeadingOnly, pageTitle);
  assert.ok(r2.recipes, r2.reason);
  assert.deepEqual(r2.recipes.map((x) => x.name), [
    "Cá hồi sốt chanh bơ tỏi",
    "Cá hồi áp chảo sốt chanh bơ tỏi"
  ]);
});

test("notes in brackets join the ingredient above them (Điện máy XANH 'sa tế' page)", () => {
  assert.deepEqual(M.mergeNotes(["Ớt hiểm chín đỏ 10 trái", "(cắt và băm nhuyễn)", "Tỏi   băm 10 gr", "( băm nhuyễn)"]),
    ["Ớt hiểm chín đỏ 10 trái (cắt và băm nhuyễn)", "Tỏi băm 10 gr ( băm nhuyễn)"]);
  // A block line with a note still matches the JSON-LD line without it.
  const ld = [{ name: "2 cách làm sa tế", servings: 4, raw_ingredients_text: ["Ớt trái tươi 300 gr", "Tỏi   lớn 2 củ", "Ớt hiểm chín đỏ 10 trái", "Tỏi băm 10 gr", "Sả băm 1/2 chén"] }];
  const sections = [
    { lines: ["Ớt trái tươi 300 gr", "Tỏi lớn 2 củ"], title: "Sa tế ớt xào", servings: 4, headingText: "" },
    { lines: M.mergeNotes(["Ớt hiểm chín đỏ 10 trái", "(cắt và băm nhuyễn)", "Tỏi băm 10 gr", "Sả băm 1/2 chén"]), title: "Ớt sa tế tôm", servings: 4, headingText: "" }
  ];
  const r = M.splitSections(ld, sections, "x");
  assert.deepEqual(r.recipes.map((x) => x.name), ["Sa tế ớt xào", "Ớt sa tế tôm"]);
});
