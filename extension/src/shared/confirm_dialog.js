/*
 * The "are you sure" box for actions that cannot be undone.
 *
 * Two kinds of guard, chosen by the caller:
 *   requireText: "XOA"   - the person must type the word (bulk deletes)
 *   password: true       - the person must type their password (account deletion);
 *                          it is handed to the caller once and kept nowhere
 *
 * isConfirmed() is pure and tested; ask() builds a native <dialog> (focus is
 * trapped and Esc cancels for free) using textContent only, so nothing the caller
 * passes in is ever parsed as HTML.
 */
(function (root) {
  "use strict";

  /** "xoa", " XOA ", "Xoa" all count; "xóa" (with accent) does too, since it is what a Vietnamese keyboard produces. */
  function normalise(text) {
    return String(text == null ? "" : text).trim().normalize("NFD").replace(/[̀-ͯ]/g, "").replace(/đ/gi, "d").toUpperCase();
  }

  function isConfirmed(input, word) {
    return normalise(input) === normalise(word) && normalise(word) !== "";
  }

  function el(tag, props, children) {
    var node = document.createElement(tag);
    Object.keys(props || {}).forEach(function (k) {
      if (k === "text") node.textContent = props[k];
      else if (k === "class") node.className = props[k];
      else node.setAttribute(k, props[k]);
    });
    (children || []).forEach(function (c) { node.appendChild(c); });
    return node;
  }

  /**
   * Resolves { ok: true, value } or { ok: false }.
   * options: { title, message, details[], confirmLabel, cancelLabel, danger, requireText, password }
   */
  function ask(options) {
    return new Promise(function (resolve) {
      var dialog = el("dialog", { class: "confirm", "aria-labelledby": "confirm-title" });
      var form = el("form", { method: "dialog" });
      var title = el("h2", { id: "confirm-title", text: options.title || "Xác nhận" });
      form.appendChild(title);
      if (options.message) form.appendChild(el("p", { text: options.message }));
      if (options.details && options.details.length) {
        var list = el("ul");
        options.details.forEach(function (d) { list.appendChild(el("li", { text: d })); });
        form.appendChild(list);
      }

      var input = null;
      if (options.requireText || options.password) {
        var label = el("label", { for: "confirm-input", text: options.requireText
          ? "Gõ " + options.requireText + " để xác nhận" : "Nhập mật khẩu để xác nhận" });
        input = el("input", { id: "confirm-input", type: options.password ? "password" : "text",
          autocomplete: options.password ? "current-password" : "off", spellcheck: "false" });
        form.appendChild(label);
        form.appendChild(input);
      }

      var cancel = el("button", { type: "button", class: "btn", text: options.cancelLabel || "Hủy" });
      var confirm = el("button", { type: "submit", class: "btn " + (options.danger ? "btn-danger" : "btn-primary"),
        text: options.confirmLabel || "Đồng ý" });
      form.appendChild(el("div", { class: "confirm-actions" }, [cancel, confirm]));
      dialog.appendChild(form);
      document.body.appendChild(dialog);

      function ready() {
        if (!input) return true;
        return options.requireText ? isConfirmed(input.value, options.requireText) : input.value.length > 0;
      }
      function sync() { confirm.disabled = !ready(); }
      if (input) { input.addEventListener("input", sync); sync(); }

      var finished = false;
      function finish(result) {
        if (finished) return;
        finished = true;
        if (input) input.value = "";
        dialog.close();
        dialog.remove();
        resolve(result);
      }
      cancel.addEventListener("click", function () { finish({ ok: false }); });
      dialog.addEventListener("cancel", function (e) { e.preventDefault(); finish({ ok: false }); });
      form.addEventListener("submit", function (e) {
        e.preventDefault();
        if (!ready()) return;
        finish({ ok: true, value: input ? input.value : undefined });
      });

      var opener = document.activeElement;
      dialog.addEventListener("close", function () { if (opener && opener.focus) opener.focus(); });
      dialog.showModal();
      (input || cancel).focus(); // the safe choice is focused by default
    });
  }

  var api = { isConfirmed: isConfirmed, normalise: normalise, ask: ask };
  root.ConfirmDialog = api;
  if (typeof module !== "undefined" && module.exports) module.exports = api;
})(typeof self !== "undefined" ? self : globalThis);
