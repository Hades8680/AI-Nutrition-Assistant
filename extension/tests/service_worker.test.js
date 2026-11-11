const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

const SRC = fs.readFileSync(path.join(__dirname, "../src/background/service_worker.js"), "utf8");

// Runs the real service worker with a recording chrome.* mock and clicks the context menu on `text`.
async function clickMenu(text, tab = { id: 7, url: "https://example.com/r" }) {
  let stored = null;
  const handlers = {};
  const ev = (n) => ({ addListener: (f) => { handlers[n] = f; } });
  const chrome = {
    runtime: { onInstalled: ev("installed"), onMessage: ev("message") },
    contextMenus: { create() {}, onClicked: ev("clicked") },
    sidePanel: { setPanelBehavior: async () => {}, open: async () => {} },
    storage: { local: { set: async (o) => { stored = o.quick_analyze_payload; } } },
    action: {}, tabs: {},
  };
  vm.runInContext(SRC, vm.createContext({ chrome, console: { log() {}, warn() {} }, Date }));
  await handlers.clicked({ menuItemId: "ai_nutrition_analyze_selection", selectionText: text }, tab);
  return stored && { ...stored, raw_ingredients_text: Array.from(stored.raw_ingredients_text) }; // copy out of the vm realm
}

test("a selection is split on lines, commas and semicolons", async () => {
  const p = await clickMenu("200g ức gà\n1 quả trứng; 100g cơm");
  assert.deepEqual(p.raw_ingredients_text, ["200g ức gà", "1 quả trứng", "100g cơm"]);
  assert.equal(p.source_url, "https://example.com/r");
});

test("two-letter foods are kept: some of them are allergens (cá, mè)", async () => {
  assert.deepEqual((await clickMenu("gà, cá, mì, tôm")).raw_ingredients_text, ["gà", "cá", "mì", "tôm"]);
  assert.deepEqual((await clickMenu("200g gà\ncá\nbí đỏ\nmè")).raw_ingredients_text, ["200g gà", "cá", "bí đỏ", "mè"]);
});

test("pieces without any letter (numbers, punctuation) are dropped", async () => {
  assert.deepEqual((await clickMenu("200g gà, 12, -, 1 quả trứng")).raw_ingredients_text, ["200g gà", "1 quả trứng"]);
});

test("a selection with nothing usable is sent whole instead of as an empty list", async () => {
  assert.deepEqual((await clickMenu("  12 - 34  ")).raw_ingredients_text, ["12 - 34"]);
});
