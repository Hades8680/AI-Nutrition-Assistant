/*
 * One storage interface for the extension and for a plain web page.
 *
 * Inside the extension this is chrome.storage.local. In a normal page (how the
 * data centre was exercised against real backends, and how its tests run) it
 * falls back to localStorage, behind the same get/set/remove shape.
 */
(function (root) {
  "use strict";

  function chromeLocal() {
    return typeof chrome !== "undefined" && chrome.storage && chrome.storage.local ? chrome.storage.local : null;
  }

  function webStorage() {
    function readAll() {
      var out = {};
      try {
        for (var i = 0; i < localStorage.length; i++) {
          var k = localStorage.key(i);
          try { out[k] = JSON.parse(localStorage.getItem(k)); } catch (e) { out[k] = localStorage.getItem(k); }
        }
      } catch (e) { /* storage blocked */ }
      return out;
    }
    return {
      get: async function (keys) {
        var all = readAll();
        if (keys == null) return all;
        var list = Array.isArray(keys) ? keys : [keys];
        var out = {};
        list.forEach(function (k) { if (Object.prototype.hasOwnProperty.call(all, k)) out[k] = all[k]; });
        return out;
      },
      set: async function (obj) {
        Object.keys(obj).forEach(function (k) { localStorage.setItem(k, JSON.stringify(obj[k])); });
      },
      remove: async function (keys) {
        (Array.isArray(keys) ? keys : [keys]).forEach(function (k) { localStorage.removeItem(k); });
      }
    };
  }

  function create() {
    var real = chromeLocal();
    return real || webStorage();
  }

  var api = { create: create, isExtension: function () { return !!chromeLocal(); } };
  root.StorageAdapter = api;
  if (typeof module !== "undefined" && module.exports) module.exports = api;
})(typeof self !== "undefined" ? self : globalThis);
