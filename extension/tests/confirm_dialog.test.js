const test = require("node:test");
const assert = require("node:assert/strict");
const { isConfirmed, normalise } = require("../src/shared/confirm_dialog.js");

test("the confirmation word is accepted in any case, with spaces, with or without accents", () => {
  for (const ok of ["XOA", "xoa", " Xoa ", "XÓA", "xóa"]) assert.equal(isConfirmed(ok, "XOA"), true, ok);
});

test("anything else is not a confirmation", () => {
  for (const bad of ["", " ", "XO", "XOAA", "xoá hết", "delete", null, undefined]) assert.equal(isConfirmed(bad, "XOA"), false, String(bad));
});

test("an empty required word never matches an empty answer", () => {
  assert.equal(isConfirmed("", ""), false);
});

test("normalise folds đ and accents", () => {
  assert.equal(normalise("Đã xóa"), "DA XOA");
});
