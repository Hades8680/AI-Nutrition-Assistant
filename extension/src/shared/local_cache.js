/*
 * The read-only copy the data centre falls back to when a backend is down.
 *
 * What it is NOT: a second source of truth. Nothing is ever written to a backend
 * from here, and the UI that shows it says so ("bản sao lúc 14:05, chưa cập
 * nhật"). A change made while offline would have to be queued, and a queued
 * allergy edit that the person believes is saved is a safety problem, so there
 * is no queue.
 *
 * Entries carry a schema version and a timestamp. A copy from another version,
 * or one that does not parse, reads as absent. The whole cache is held under a
 * byte budget: past it, the oldest entries are dropped first.
 *
 * Pure: the storage is injected (chrome.storage.local in the extension, a plain
 * object in tests).
 */
(function (root) {
  "use strict";

  var DEFAULTS = { prefix: "dc:", version: 1, maxBytes: 2 * 1024 * 1024 };

  function byteLength(text) {
    if (typeof TextEncoder !== "undefined") return new TextEncoder().encode(text).length;
    return unescape(encodeURIComponent(text)).length;
  }

  function create(options) {
    var storage = options.storage;
    var now = options.now || Date.now;
    var prefix = options.prefix || DEFAULTS.prefix;
    var version = options.version || DEFAULTS.version;
    var maxBytes = options.maxBytes || DEFAULTS.maxBytes;

    function key(name) { return prefix + name; }

    function valid(entry) {
      return entry && typeof entry === "object" && entry.v === version
        && typeof entry.savedAt === "number" && Object.prototype.hasOwnProperty.call(entry, "value");
    }

    async function all() {
      var everything = (await storage.get(null)) || {};
      var out = [];
      Object.keys(everything).forEach(function (k) {
        if (k.indexOf(prefix) !== 0) return;
        var entry = everything[k];
        var bytes = byteLength(JSON.stringify(entry === undefined ? null : entry)) + byteLength(k);
        out.push({ name: k.slice(prefix.length), bytes: bytes, savedAt: valid(entry) ? entry.savedAt : 0, valid: valid(entry) });
      });
      return out;
    }

    /**
     * Store `value`. If it does not fit in the budget and `trim` is given, `trim`
     * is applied repeatedly (e.g. drop the oldest half of a list) until it does.
     * Returns true if stored, false if it could not be made to fit.
     */
    async function put(name, value, extra) {
      var trim = extra && extra.trim;
      var entry = { v: version, savedAt: now(), value: value };
      var size = byteLength(JSON.stringify(entry));
      var guard = 0;
      while (size > maxBytes && trim && guard++ < 30) {
        entry.value = trim(entry.value);
        size = byteLength(JSON.stringify(entry));
      }
      if (size > maxBytes) return false;

      var record = {};
      record[key(name)] = entry;
      await storage.set(record);

      // Keep the whole cache inside the budget: oldest first, never the one just written.
      var entries = await all();
      var total = entries.reduce(function (sum, e) { return sum + e.bytes; }, 0);
      if (total > maxBytes) {
        var oldestFirst = entries
          .filter(function (e) { return e.name !== name; })
          .sort(function (a, b) { return a.savedAt - b.savedAt; });
        for (var i = 0; i < oldestFirst.length && total > maxBytes; i++) {
          total -= oldestFirst[i].bytes;
          await storage.remove(key(oldestFirst[i].name));
        }
      }
      return true;
    }

    /** {value, savedAt} or null when absent, from another version, or unreadable. */
    async function get(name) {
      var got = (await storage.get(key(name))) || {};
      var entry = got[key(name)];
      if (!valid(entry)) return null;
      return { value: entry.value, savedAt: entry.savedAt };
    }

    async function remove(name) { await storage.remove(key(name)); }

    async function clear() {
      var names = (await all()).map(function (e) { return key(e.name); });
      if (names.length) await storage.remove(names);
      return names.length;
    }

    async function usage() {
      var entries = await all();
      return { entries: entries, totalBytes: entries.reduce(function (sum, e) { return sum + e.bytes; }, 0), maxBytes: maxBytes };
    }

    /**
     * Make the cache belong to `owner` (a user id). The storage is shared by every
     * account used in this browser, so a copy saved for one person must never be
     * shown to the next: if the stored owner differs, or either is unknown, the
     * whole cache is dropped first. Works offline, because the owner comes from
     * the token, not from a server call. Returns true if the cache was cleared.
     */
    async function claim(owner) {
      var current = await get(OWNER_ENTRY);
      var same = owner != null && current && current.value === String(owner);
      if (same) return false;
      await clear();
      if (owner != null) await put(OWNER_ENTRY, String(owner));
      return true;
    }

    return { put: put, get: get, remove: remove, clear: clear, usage: usage, claim: claim };
  }

  var OWNER_ENTRY = "__owner";

  /**
   * The user id (`sub`) inside a JWT, read WITHOUT checking the signature. Only
   * good for deciding whose cache this is; never for authorisation.
   */
  function ownerFromToken(token) {
    try {
      var part = String(token || "").split(".")[1];
      if (!part) return null;
      var b64 = part.replace(/-/g, "+").replace(/_/g, "/");
      while (b64.length % 4) b64 += "=";
      var json = typeof atob === "function" ? atob(b64) : Buffer.from(b64, "base64").toString("binary");
      var sub = JSON.parse(json).sub;
      return sub == null || sub === "" ? null : String(sub);
    } catch (e) {
      return null;
    }
  }

  /** "vừa xong", "5 phút trước", "2 giờ trước", "3 ngày trước" */
  function describeAge(savedAt, nowMs) {
    var seconds = Math.max(0, Math.round(((nowMs == null ? Date.now() : nowMs) - savedAt) / 1000));
    if (seconds < 60) return "vừa xong";
    var minutes = Math.floor(seconds / 60);
    if (minutes < 60) return minutes + " phút trước";
    var hours = Math.floor(minutes / 60);
    if (hours < 24) return hours + " giờ trước";
    return Math.floor(hours / 24) + " ngày trước";
  }

  var api = { create: create, describeAge: describeAge, byteLength: byteLength, ownerFromToken: ownerFromToken };
  root.LocalCache = api;
  if (typeof module !== "undefined" && module.exports) module.exports = api;
})(typeof self !== "undefined" ? self : globalThis);
