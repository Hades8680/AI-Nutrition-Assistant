/*
 * "Undo" for deletes, done on the client.
 *
 * A delete the person has just clicked is removed from the screen at once, but
 * the request is held back for a few seconds. If they press Undo in that time,
 * nothing was ever sent. This needs no soft-delete on the server, at the price
 * that closing the page inside the window must still send what was promised -
 * `flush()` exists for that.
 *
 * Pure: timers are injected so tests need no waiting.
 */
(function (root) {
  "use strict";

  function create(options) {
    options = options || {};
    var delayMs = options.delayMs == null ? 8000 : options.delayMs;
    var setTimer = options.setTimer || function (fn, ms) { return setTimeout(fn, ms); };
    var clearTimer = options.clearTimer || function (t) { clearTimeout(t); };
    var now = options.now || Date.now;
    var onChange = options.onChange || function () {};
    var onError = options.onError || function () {};
    var onCommitted = options.onCommitted || function () {};

    var items = {}; // id -> { id, label, commit, timer, expiresAt }

    function list() {
      return Object.keys(items).map(function (id) {
        var it = items[id];
        return { id: it.id, label: it.label, expiresAt: it.expiresAt };
      });
    }

    async function run(it) {
      try {
        await it.commit();
        onCommitted(it.id);
      } catch (err) {
        onError({ id: it.id, label: it.label }, err);
      }
    }

    /** Schedule a delete. False if that id is already waiting. */
    function enqueue(item) {
      if (items[item.id]) return false;
      var entry = { id: item.id, label: item.label || "", commit: item.commit, expiresAt: now() + delayMs, timer: null };
      entry.timer = setTimer(function () {
        delete items[entry.id];
        onChange(list());
        run(entry);
      }, delayMs);
      items[entry.id] = entry;
      onChange(list());
      return true;
    }

    /** Cancel a waiting delete. True if it was still waiting, so nothing was sent. */
    function undo(id) {
      var it = items[id];
      if (!it) return false;
      clearTimer(it.timer);
      delete items[id];
      onChange(list());
      return true;
    }

    /** Send everything still waiting, now. Used when the page is closing or leaving the tab. */
    async function flush() {
      var waiting = Object.keys(items).map(function (id) { return items[id]; });
      waiting.forEach(function (it) { clearTimer(it.timer); delete items[it.id]; });
      if (waiting.length) onChange(list());
      await Promise.all(waiting.map(run));
      return waiting.length;
    }

    return { enqueue: enqueue, undo: undo, flush: flush, pending: list, has: function (id) { return !!items[id]; } };
  }

  var api = { create: create };
  root.UndoQueue = api;
  if (typeof module !== "undefined" && module.exports) module.exports = api;
})(typeof self !== "undefined" ? self : globalThis);
