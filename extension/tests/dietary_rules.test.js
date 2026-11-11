// Run with:  node --test extension/tests
const test = require("node:test");
const assert = require("node:assert/strict");
const D = require("../src/shared/dietary_rules.js");

test("an item is trimmed and whitespace collapsed", () => {
  const r = D.addItem([], "  đậu   phộng \t");
  assert.equal(r.ok, true);
  assert.deepEqual(r.list, ["đậu phộng"]);
});

test("blank input is ignored without an error message", () => {
  const r = D.addItem(["tôm"], "   ");
  assert.equal(r.ok, false);
  assert.equal(r.error, "");
  assert.deepEqual(r.list, ["tôm"]);
});

test("duplicates are refused ignoring case, keeping Vietnamese letters intact", () => {
  assert.equal(D.addItem(["Tôm"], "tôm").ok, false);
  assert.equal(D.addItem(["Tôm"], "TÔM").ok, false);
  assert.equal(D.addItem(["tôm"], "tom").ok, true); // different letters, not a duplicate
});

test("length is counted in characters, like the server", () => {
  assert.equal(D.addItem([], "x".repeat(60)).ok, true);
  assert.equal(D.addItem([], "x".repeat(61)).ok, false);
  // 60 astral characters are 120 UTF-16 units but 60 characters.
  assert.equal(D.addItem([], "😀".repeat(60)).ok, true);
  assert.equal(D.addItem([], "😀".repeat(61)).ok, false);
});

test("control characters and line breaks are refused, not silently converted", () => {
  for (const bad of ["a\nb", "a\u0000b", "a b", "a\u0085b", "a\rb"]) {
    assert.equal(D.addItem([], bad).ok, false, JSON.stringify(bad));
  }
});

test("the list is capped at 30 items", () => {
  const full = Array.from({ length: 30 }, (_, i) => "m" + i);
  assert.equal(D.addItem(full, "thêm").ok, false);
  assert.equal(D.addItem(full.slice(1), "thêm").ok, true);
});

test("addItem never mutates the list it was given", () => {
  const list = ["tôm"];
  D.addItem(list, "cua");
  assert.deepEqual(list, ["tôm"]);
});

test("removeItem removes only that item", () => {
  assert.deepEqual(D.removeItem(["a", "b", "c"], "b"), ["a", "c"]);
  assert.deepEqual(D.removeItem(null, "b"), []);
});

test("a patch contains only the lists that changed", () => {
  const snapshot = { allergies: ["tôm"], health_conditions: ["gout"], food_restrictions: [],
                     dietary_preferences: [], disliked_foods: [] };
  const current = { ...snapshot, allergies: ["tôm", "sữa"] };
  assert.deepEqual(D.buildPatch(snapshot, current), { allergies: ["tôm", "sữa"] });
  assert.deepEqual(D.buildPatch(snapshot, snapshot), {});
});

test("emptying a list is a change and is sent as an empty array", () => {
  const snapshot = { allergies: ["tôm"] };
  assert.deepEqual(D.buildPatch(snapshot, { allergies: [] }), { allergies: [] });
});

test("fromServer always returns exactly the five lists of strings", () => {
  const out = D.fromServer({ allergies: ["tôm", 5, null], extra: ["x"] });
  assert.deepEqual(Object.keys(out).sort(), D.keys().sort());
  assert.deepEqual(out.allergies, ["tôm"]);
  assert.deepEqual(out.disliked_foods, []);
  assert.deepEqual(D.fromServer(null).allergies, []);
});

test("the five list keys match the server's field names", () => {
  assert.deepEqual(D.keys(),
    ["allergies", "health_conditions", "food_restrictions", "dietary_preferences", "disliked_foods"]);
});
