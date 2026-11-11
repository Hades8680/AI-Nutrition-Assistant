const test = require("node:test");
const assert = require("node:assert/strict");
const B = require("../src/shared/backup_format.js");

const MACROS = {
  exported_at: "2026-11-08T10:00:00Z",
  user: { email: "secret@example.com", created_at: "2026-01-01T00:00:00Z" },
  settings: {
    calorie_goal: 2000, height_cm: 175, birth_date: "1995-05-04", sex: "male", activity_level: "moderate",
    goal_rate_kg_per_week: -0.35, allergies: ["tôm", "đậu phộng"], health_conditions: ["gout"],
    food_restrictions: [], dietary_preferences: [], disliked_foods: ["hành"]
  },
  meals: [
    { date: "2026-11-01", created_at: "x", name: "Phở bò", calories: 450, protein: 25, carbs: 60, fat: 10 },
    { date: "2026-11-02", name: "Cơm gà", calories: 600, protein: 40, carbs: null, fat: null }
  ],
  weights: [{ date: "2026-11-01", weight_kg: 70.5 }, { date: "2026-11-05", weight_kg: 70.1 }],
  foods: [{ name: "x" }]
};
const HISTORY = {
  format: "ai-nutrition-analysis", schema_version: 1,
  history: [{
    analyzed_at: "2026-11-03T08:00:00Z", servings_analyzed: 1, compatibility_score: 72, compatibility_tier: "Phù hợp",
    personalized_metrics: { calories: { value: 500 } }, ai_explanation: "ok",
    recipe: { name: "Cá hấp", ingredients: [{ raw_text: "800g cá" }] }
  }]
};

function bundle(overrides) {
  return Object.assign(B.build({ macrosExport: MACROS, analysisExport: HISTORY, extensionVersion: "1.4.0", now: 0 }), overrides);
}

// --------------------------------------------------------------- build

test("a built backup says what it is and which version", () => {
  const b = bundle();
  assert.equal(b.format, "ai-nutrition-backup");
  assert.equal(b.schema_version, 1);
  assert.equal(b.created_at, "1970-01-01T00:00:00.000Z");
  assert.equal(b.app.extension, "1.4.0");
});

test("the account e-mail is not in the file", () => {
  const text = JSON.stringify(bundle());
  assert.ok(!text.includes("secret@example.com"));
  assert.deepEqual(bundle().macros.user, { created_at: "2026-01-01T00:00:00Z" });
});

test("anything that looks like a credential is stripped, at any depth", () => {
  const dirty = { user: {}, settings: { token: "t", nested: { Password: "p", authorization: "a", keep: 1 } }, meals: [{ name: "x", secret_note: "s" }] };
  const b = B.build({ macrosExport: dirty, analysisExport: { history: [] } });
  const text = JSON.stringify(b);
  for (const word of ['"t"', '"p"', '"a"', "secret_note"]) assert.ok(!text.includes(word), word);
  assert.equal(b.macros.settings.nested.keep, 1);
});

test("building does not modify what it was given", () => {
  const before = JSON.stringify(MACROS);
  B.build({ macrosExport: MACROS, analysisExport: HISTORY });
  assert.equal(JSON.stringify(MACROS), before);
});

// ------------------------------------------------------------ validate

test("a good backup validates and reports what it holds", () => {
  const r = B.validate(JSON.parse(JSON.stringify(bundle())));
  assert.equal(r.ok, true);
  assert.deepEqual(r.summary.meals, { valid: 2, invalid: 0 });
  assert.deepEqual(r.summary.weights, { valid: 2, invalid: 0 });
  assert.deepEqual(r.summary.history, { valid: 1, invalid: 0 });
  assert.equal(r.summary.dietaryItems, 4);
  assert.equal(r.summary.hasProfile, true);
  assert.deepEqual(r.clean.dietary.allergies, ["tôm", "đậu phộng"]);
  assert.deepEqual(r.clean.profile, { height_cm: 175, birth_date: "1995-05-04", sex: "male", activity_level: "moderate", goal_rate_kg_per_week: -0.35 });
});

test("things that are not backups are refused with a reason", () => {
  for (const [input, fragment] of [
    [null, "hợp lệ"], [[], "hợp lệ"], ["text", "hợp lệ"], [42, "hợp lệ"],
    [{}, "không phải tệp sao lưu"], [{ format: "other", schema_version: 1 }, "không phải tệp sao lưu"],
    [{ format: "ai-nutrition-backup", schema_version: 2 }, "chưa được hỗ trợ"],
    [{ format: "ai-nutrition-backup" }, "chưa được hỗ trợ"]
  ]) {
    const r = B.validate(input);
    assert.equal(r.ok, false);
    assert.ok(r.errors[0].includes(fragment), JSON.stringify(input) + " -> " + r.errors[0]);
    assert.equal(r.clean, null);
  }
});

test("an empty backup is refused: there is nothing to restore", () => {
  const r = B.validate({ format: "ai-nutrition-backup", schema_version: 1, macros: {}, analysis: {} });
  assert.equal(r.ok, false);
  assert.match(r.errors[0], /không có dữ liệu/);
});

test("bad meals are dropped and counted, good ones kept", () => {
  const b = bundle();
  b.macros.meals = [
    ...MACROS.meals,
    { date: "2026-13-45", name: "ngày sai", calories: 1, protein: 1 },
    { date: "2026-11-02", name: "", calories: 1, protein: 1 },
    { date: "2026-11-02", name: "x".repeat(201), calories: 1, protein: 1 },
    { date: "2026-11-02", name: "âm", calories: -5, protein: 1 },
    { date: "2026-11-02", name: "vô cực", calories: Infinity, protein: 1 },
    { date: "2026-11-02", name: "chuỗi", calories: "500", protein: 1 },
    { date: "2026-11-02", name: "carb sai", calories: 1, protein: 1, carbs: -1 },
    { date: "2026-02-30", name: "30/2", calories: 1, protein: 1 },
    "not an object", null, 7
  ];
  const r = B.validate(JSON.parse(JSON.stringify(b)));
  assert.equal(r.ok, true);
  assert.deepEqual(r.summary.meals, { valid: 2, invalid: 11 });
  assert.deepEqual(r.clean.meals.map((m) => m.name), ["Phở bò", "Cơm gà"]);
});

test("a meal keeps only its six fields, whatever else the file claims", () => {
  const b = bundle();
  b.macros.meals = [{ date: "2026-11-01", name: " Bánh mì ", calories: 300, protein: 12, user_id: 99, id: 7, __proto__x: 1, extra: "<img>" }];
  const r = B.validate(JSON.parse(JSON.stringify(b)));
  assert.deepEqual(r.clean.meals[0], { date: "2026-11-01", name: "Bánh mì", calories: 300, protein: 12, carbs: null, fat: null });
});

test("weights are checked for date and a believable value", () => {
  const b = bundle();
  b.macros.weights = [{ date: "2026-11-01", weight_kg: 70 }, { date: "bad", weight_kg: 70 }, { date: "2026-11-02", weight_kg: 0 },
    { date: "2026-11-03", weight_kg: 5000 }, { date: "2026-11-04", weight_kg: "70" }];
  const r = B.validate(JSON.parse(JSON.stringify(b)));
  assert.deepEqual(r.summary.weights, { valid: 1, invalid: 4 });
});

test("too many entries is an error, not a silent truncation", () => {
  const b = bundle();
  b.macros.meals = Array.from({ length: B.LIMITS.meals + 1 }, () => ({ date: "2026-11-01", name: "x", calories: 1, protein: 1 }));
  const r = B.validate(JSON.parse(JSON.stringify(b)));
  assert.equal(r.ok, false);
  assert.match(r.errors.join(" "), /quá nhiều bữa ăn/i);
});

test("a section of the wrong type is an error", () => {
  const b = bundle();
  b.macros.meals = "nope";
  assert.equal(B.validate(JSON.parse(JSON.stringify(b))).ok, false);
});

test("allergy lists are cleaned with the same rules as the chips", () => {
  const b = bundle();
  b.macros.settings.allergies = ["tôm", "TÔM", "  cua  ", "", 5, null, "x".repeat(61), "a\nb", ...Array.from({ length: 40 }, (_, i) => "m" + i)];
  const r = B.validate(JSON.parse(JSON.stringify(b)));
  assert.equal(r.clean.dietary.allergies.length, 30);
  assert.deepEqual(r.clean.dietary.allergies.slice(0, 2), ["tôm", "cua"]);
});

test("profile fields out of range are left out rather than applied", () => {
  const b = bundle();
  b.macros.settings = { height_cm: 9999, birth_date: "yesterday", sex: "other", activity_level: "extreme", goal_rate_kg_per_week: 50, allergies: ["tôm"] };
  const r = B.validate(JSON.parse(JSON.stringify(b)));
  assert.deepEqual(r.clean.profile, {});
  assert.equal(r.summary.hasProfile, false);
});

test("history entries need a recipe name, a date and a score; extra fields are not passed on", () => {
  const b = bundle();
  const good = JSON.parse(JSON.stringify(HISTORY.history[0]));
  b.analysis.history = [
    Object.assign({ macros_user_id: 5, id: "forced", legacy_user_id: "x" }, good),
    Object.assign({}, good, { recipe: { name: "" } }),
    Object.assign({}, good, { analyzed_at: "not a date" }),
    Object.assign({}, good, { compatibility_score: 101 }),
    { analyzed_at: good.analyzed_at, compatibility_score: 50 },
    Object.assign({}, good, { compatibility_tier: "" }),
    "junk"
  ];
  const r = B.validate(JSON.parse(JSON.stringify(b)));
  assert.deepEqual(r.summary.history, { valid: 1, invalid: 6 });
  assert.deepEqual(Object.keys(r.clean.history[0]).sort(),
    ["ai_explanation", "analyzed_at", "compatibility_score", "compatibility_tier", "personalized_metrics", "recipe", "servings_analyzed"]);
});

test("validating never modifies the original", () => {
  const b = JSON.parse(JSON.stringify(bundle()));
  b.macros.meals.push({ date: "bad", name: "x" });
  const before = JSON.stringify(b);
  B.validate(b);
  assert.equal(JSON.stringify(b), before);
});

test("a hostile file with prototype keys does not pollute anything", () => {
  const hostile = JSON.parse('{"format":"ai-nutrition-backup","schema_version":1,"__proto__":{"polluted":true},"macros":{"settings":{"__proto__":{"polluted":true},"allergies":["tôm"]},"meals":[{"__proto__":{"polluted":true},"date":"2026-11-01","name":"x","calories":1,"protein":1}]}}');
  const r = B.validate(hostile);
  assert.equal(r.ok, true);
  assert.equal({}.polluted, undefined);
  assert.equal(r.clean.meals[0].polluted, undefined);
});

// -------------------------------------------------------------- restore

test("merging allergies keeps everything the person has and adds only what is new", () => {
  const out = B.mergeDietary(
    { allergies: ["tôm"], health_conditions: ["gout"], food_restrictions: [], dietary_preferences: [], disliked_foods: [] },
    { allergies: ["TÔM", "cua"], health_conditions: [], disliked_foods: ["hành"] });
  assert.deepEqual(out.lists.allergies, ["tôm", "cua"]);
  assert.deepEqual(out.lists.health_conditions, ["gout"]);        // not emptied by the file's empty list
  assert.deepEqual(out.lists.disliked_foods, ["hành"]);
  assert.equal(out.added.allergies, 1);
  assert.equal(out.ignored.allergies, 1);
});

test("merging respects the 30 item cap and reports what did not fit", () => {
  const current = { allergies: Array.from({ length: 29 }, (_, i) => "a" + i) };
  const out = B.mergeDietary(current, { allergies: ["x", "y", "z"] });
  assert.equal(out.lists.allergies.length, 30);
  assert.equal(out.added.allergies, 1);
  assert.equal(out.ignored.allergies, 2);
});

test("merging never mutates the current lists", () => {
  const current = { allergies: ["tôm"] };
  B.mergeDietary(current, { allergies: ["cua"] });
  assert.deepEqual(current.allergies, ["tôm"]);
});

test("merging weigh-ins keeps existing dates; overwriting replaces them", () => {
  const weights = [{ date: "2026-11-01", weight_kg: 70 }, { date: "2026-11-02", weight_kg: 71 }];
  assert.deepEqual(B.weightsToSave(["2026-11-01"], weights, false).map((w) => w.date), ["2026-11-02"]);
  assert.deepEqual(B.weightsToSave(["2026-11-01"], weights, true).map((w) => w.date), ["2026-11-01", "2026-11-02"]);
  assert.deepEqual(B.weightsToSave([], weights, false).length, 2);
});

// ----------------------------------------------------------------- CSV

test("meals become the CSV Macros imports, with quoting", () => {
  const csv = B.mealsToCsv([
    { date: "2026-11-01", name: "Phở, bò \"tái\"", calories: 450, protein: 25, carbs: 60, fat: 10 },
    { date: "2026-11-02", name: "Cơm", calories: 600, protein: 40, carbs: null, fat: null }
  ]);
  assert.equal(csv, 'date,name,calories,protein,carbs,fat\n2026-11-01,"Phở, bò ""tái""",450,25,60,10\n2026-11-02,Cơm,600,40,,\n');
});

test("a name with a line break stays one cell", () => {
  const csv = B.mealsToCsv([{ date: "2026-11-01", name: "a\nb", calories: 1, protein: 1, carbs: null, fat: null }]);
  assert.ok(csv.includes('"a\nb"'));
});

test("a big list is split into uploads under the size limit, each with a header and no row lost", () => {
  const meals = Array.from({ length: 500 }, (_, i) => ({ date: "2026-11-01", name: "Món số " + i + " " + "x".repeat(40), calories: i, protein: 1, carbs: null, fat: null }));
  const chunks = B.splitCsv(meals, 5000);
  assert.ok(chunks.length > 1);
  let rows = 0;
  for (const c of chunks) {
    assert.ok(new TextEncoder().encode(c).length <= 5000, "chunk too big");
    assert.ok(c.startsWith("date,name,calories,protein,carbs,fat\n"));
    rows += c.trim().split("\n").length - 1;
  }
  assert.equal(rows, 500);
  assert.deepEqual(B.splitCsv([], 5000), []);
});

test("one chunk is enough when everything fits", () => {
  assert.equal(B.splitCsv([{ date: "2026-11-01", name: "a", calories: 1, protein: 1, carbs: null, fat: null }]).length, 1);
});

test("recipe notes are carried through; empty or malformed ones are dropped", () => {
  const b = bundle();
  b.analysis.recipe_notes = [
    { key: "url:https://example.com/ca-hap", favorite: true, tags: ["Tối", "", 5], note: "ít muối", extra: "x" },
    { key: "name:cơm", favorite: false, tags: [], note: "   " },
    { key: "", favorite: true },
    { key: "x".repeat(1101), favorite: true },
    "junk"
  ];
  const r = B.validate(JSON.parse(JSON.stringify(b)));
  assert.deepEqual(r.summary.recipeNotes, { valid: 1, invalid: 4 });
  assert.deepEqual(r.clean.recipeNotes, [{ key: "url:https://example.com/ca-hap", favorite: true, tags: ["Tối"], note: "ít muối" }]);
});

test("a backup made before recipe notes existed restores with none", () => {
  const r = B.validate(JSON.parse(JSON.stringify(bundle())));
  assert.equal(r.ok, true);
  assert.deepEqual(r.clean.recipeNotes, []);
  assert.deepEqual(r.summary.recipeNotes, { valid: 0, invalid: 0 });
});

test("'đã ăn' entries are carried through; malformed ones are dropped", () => {
  const b = bundle();
  b.analysis.meal_logs = [
    { recipe_name: " Phở bò ", recipe_key: "url:https://example.com/pho", meal_date: "2026-11-04", meal_type: "dinner",
      servings: 1, calories: 400, protein: 20, carbs: 45, fat: 9, logged_at: "2026-11-04T12:00:00Z", macros_meal_id: 7 },
    { recipe_name: "Bún", meal_date: "2026-11-31", servings: 1, logged_at: "2026-11-04T12:00:00Z" },
    { recipe_name: "Cơm", meal_date: "2026-11-04", servings: 1, calories: -5, logged_at: "2026-11-04T12:00:00Z" },
    { recipe_name: "", meal_date: "2026-11-04", servings: 1, logged_at: "2026-11-04T12:00:00Z" },
    { recipe_name: "Gỏi", meal_date: "2026-11-04", meal_type: "brunch", servings: 2, logged_at: "2026-11-05T01:00:00Z" }
  ];
  const r = B.validate(JSON.parse(JSON.stringify(b)));
  assert.equal(r.ok, true);
  assert.deepEqual(r.summary.mealLogs, { valid: 2, invalid: 3 });
  assert.equal(r.clean.mealLogs[0].recipe_name, "Phở bò");
  assert.equal(r.clean.mealLogs[0].macros_meal_id, undefined); // ids from a file are not sent back
  assert.equal(r.clean.mealLogs[1].meal_type, "lunch"); // unknown meal type falls back
});

test("a backup with only 'đã ăn' entries is still restorable", () => {
  const b = { format: "ai-nutrition-backup", schema_version: 1, macros: {}, analysis: { history: [], meal_logs: [
    { recipe_name: "Phở", meal_date: "2026-11-04", servings: 1, logged_at: "2026-11-04T12:00:00Z" }] } };
  const r = B.validate(b);
  assert.equal(r.ok, true);
  assert.equal(r.clean.mealLogs.length, 1);
});
