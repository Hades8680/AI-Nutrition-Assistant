/*
 * In-page highlighting of ingredients that conflict with the user's profile.
 *
 * Runs inside arbitrary web pages, so it is deliberately careful:
 *  - it only ever sets text through DOM APIs (no innerHTML) and styles through
 *    the CSSOM (el.style.setProperty), which page CSP does not block the way an
 *    injected <style> or a style="" attribute can be;
 *  - everything it adds is recorded so clear() puts the page back exactly as it
 *    was (wrapper spans unwrapped, inline styles and titles restored);
 *  - it never touches inputs, scripts or its own floating widget.
 */
(function () {
  "use strict";
  if (window.AINutHighlight) return;

  var ATTR = "data-ainut-hl";
  var PREV = "data-ainut-prev";
  var MAX_PER_ITEM = 3;
  var MAX_ITEMS = 60;
  var SKIP_TAGS = { SCRIPT: 1, STYLE: 1, NOSCRIPT: 1, TEXTAREA: 1, INPUT: 1, SELECT: 1, OPTION: 1, IFRAME: 1, SVG: 1 };
  var WIDGET_ID = "ai-nutrition-floating-widget";

  var LOOK = {
    CRITICAL: { color: "#DC2626", bg: "#FEF2F2", line: "#DC2626" },
    WARNING: { color: "#B45309", bg: "#FFFBEB", line: "#D97706" },
    NOTICE: { color: "#1D4ED8", bg: "#EFF6FF", line: "#3B82F6" }
  };
  var RANK = { CRITICAL: 3, WARNING: 2, NOTICE: 1 };

  // Zero-width characters (ZWSP, ZWNJ, ZWJ, BOM) written as code points so they stay visible in source.
  var ZERO_WIDTH = new RegExp("[" + String.fromCharCode(0x200B, 0x200C, 0x200D, 0xFEFF) + "]", "g");

  function norm(text) {
    return String(text == null ? "" : text).replace(ZERO_WIDTH, "").replace(/\s+/g, " ").trim().toLowerCase();
  }

  function escapeRe(s) {
    return s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  }

  function needleRegex(text) {
    var words = String(text).trim().split(/\s+/).filter(Boolean).map(escapeRe);
    return words.length ? new RegExp(words.join("\\s+"), "i") : null;
  }

  function tooltip(item) {
    var reason = item.reason ? " " + item.reason : "";
    if (item.severity === "CRITICAL") {
      return "⚠️ Chứa chất gây dị ứng theo hồ sơ cá nhân của bạn (" + (item.item || "") + ")." + reason;
    }
    if (item.severity === "WARNING") {
      return "⚠️ Không phù hợp với tình trạng sức khỏe của bạn (" + (item.item || "") + ")." + reason;
    }
    return "ℹ️ Trái với ghi chú ăn uống của bạn (" + (item.item || "") + ")." + reason;
  }

  function paint(el, item) {
    var look = LOOK[item.severity] || LOOK.NOTICE;
    var prev = {
      "text-decoration": el.style.getPropertyValue("text-decoration"),
      "background-color": el.style.getPropertyValue("background-color"),
      "title": el.getAttribute("title")
    };
    if (!el.hasAttribute(PREV)) el.setAttribute(PREV, JSON.stringify(prev));
    el.style.setProperty("text-decoration", "underline dashed " + look.line, "important");
    el.style.setProperty("text-underline-offset", "3px", "important");
    el.style.setProperty("background-color", look.bg, "important");
    el.style.setProperty("color", look.color, "important");
    el.setAttribute("title", tooltip(item));
  }

  function inSkippedArea(node) {
    for (var el = node.parentElement; el; el = el.parentElement) {
      if (SKIP_TAGS[el.tagName.toUpperCase()] || el.id === WIDGET_ID || el.isContentEditable) return true;
    }
    return false;
  }

  function textNodes() {
    var out = [];
    var walker = document.createTreeWalker(document.body || document.documentElement, NodeFilter.SHOW_TEXT, null);
    for (var n = walker.nextNode(); n; n = walker.nextNode()) {
      if (n.nodeValue && n.nodeValue.trim() && !inSkippedArea(n)) out.push(n);
    }
    return out;
  }

  // The ingredient is normally one text node ("200g tôm sú"): wrap just that text.
  function wrapInTextNodes(re, item) {
    var done = 0;
    var nodes = textNodes();
    for (var i = 0; i < nodes.length && done < MAX_PER_ITEM; i++) {
      var node = nodes[i];
      var m = re.exec(node.nodeValue);
      if (!m || !m[0]) continue;
      var range = document.createRange();
      range.setStart(node, m.index);
      range.setEnd(node, m.index + m[0].length);
      var span = document.createElement("span");
      span.setAttribute(ATTR, "span");
      paint(span, item);
      try {
        range.surroundContents(span);
        done++;
      } catch (e) { /* range crosses an element boundary: leave it to the fallback */ }
    }
    return done;
  }

  // ...but sites often split it across tags ("<b>200g</b> tôm sú"): then style the
  // smallest element whose whole text is the ingredient.
  function styleElement(needle, item) {
    var wanted = norm(needle);
    if (!wanted) return 0;
    var best = null;
    var candidates = document.querySelectorAll("li, p, td, dd, dt, label, span, div, a, strong, em, b");
    for (var i = 0; i < candidates.length; i++) {
      var el = candidates[i];
      if (el.id === WIDGET_ID || el.closest("[" + ATTR + "]") || inSkippedArea(el.firstChild || el)) continue;
      var text = norm(el.textContent);
      if (text.length < wanted.length || text.length > wanted.length + 12 || text.indexOf(wanted) === -1) continue;
      if (!best || text.length < norm(best.textContent).length) best = el;
    }
    if (!best) return 0;
    best.setAttribute(ATTR, "element");
    paint(best, item);
    return 1;
  }

  function clear() {
    var marked = document.querySelectorAll("[" + ATTR + "]");
    for (var i = 0; i < marked.length; i++) {
      var el = marked[i];
      if (el.getAttribute(ATTR) === "span") {
        var parent = el.parentNode;
        if (!parent) continue;
        while (el.firstChild) parent.insertBefore(el.firstChild, el);
        parent.removeChild(el);
        parent.normalize();
      } else {
        var prev = {};
        try { prev = JSON.parse(el.getAttribute(PREV) || "{}"); } catch (e) { prev = {}; }
        ["text-decoration", "text-underline-offset", "background-color", "color"].forEach(function (p) {
          el.style.removeProperty(p);
        });
        if (prev["text-decoration"]) el.style.setProperty("text-decoration", prev["text-decoration"]);
        if (prev["background-color"]) el.style.setProperty("background-color", prev["background-color"]);
        if (!el.getAttribute("style")) el.removeAttribute("style"); // do not leave style="" behind
        if (prev.title == null) el.removeAttribute("title"); else el.setAttribute("title", prev.title);
        el.removeAttribute(PREV);
        el.removeAttribute(ATTR);
      }
    }
  }

  /**
   * items: [{ text, severity: CRITICAL|WARNING|NOTICE, item, reason }]
   * Returns how many were found on the page.
   */
  function highlight(items) {
    clear();
    if (!Array.isArray(items)) return { matched: 0, total: 0 };
    var list = items.filter(function (x) { return x && typeof x.text === "string" && x.text.trim().length >= 3; })
      .slice(0, MAX_ITEMS)
      .sort(function (a, b) { return (RANK[b.severity] || 0) - (RANK[a.severity] || 0); });
    var seen = {};
    var matched = 0;
    var total = 0;
    list.forEach(function (item) {
      var key = norm(item.text);
      if (seen[key]) return; // most severe wins; the list is already sorted that way
      seen[key] = true;
      total++;
      var re = needleRegex(item.text);
      var found = re ? wrapInTextNodes(re, item) : 0;
      if (!found) found = styleElement(item.text, item);
      if (found) matched++;
    });
    return { matched: matched, total: total };
  }

  window.AINutHighlight = { highlight: highlight, clear: clear };
})();
