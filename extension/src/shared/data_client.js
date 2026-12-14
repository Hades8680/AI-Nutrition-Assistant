/*
 * The one place the data centre talks to the two backends.
 *
 * Why a single module: every call needs the same things - the bearer token, a
 * decision about what a 401 means, errors the UI can show without parsing
 * strings, a retry for reads that fail for a moment. Writing that once means no
 * screen can forget it, and the whole surface can be tested with a fake fetch.
 *
 * Rules it enforces:
 *   - 401 ends the session (onUnauthorized) and is thrown as kind "auth";
 *   - only GETs are retried, and only for a dropped connection or 502/503/504 -
 *     a write is never repeated, because the first try may have succeeded;
 *   - every failure is a DataError with a stable `kind`, a Vietnamese message
 *     and the server's own detail when it gave one.
 *
 * Pure: fetch, the token source and timers are injected, nothing touches the DOM.
 */
(function (root) {
  "use strict";

  var MESSAGES = {
    auth: "Phiên đăng nhập đã hết hạn. Vui lòng đăng nhập lại.",
    forbidden: "Bạn không có quyền thực hiện thao tác này.",
    notfound: "Không tìm thấy dữ liệu (có thể đã bị xóa).",
    invalid: "Dữ liệu gửi đi không hợp lệ.",
    toolarge: "Tệp quá lớn.",
    ratelimit: "Bạn thao tác quá nhiều lần. Vui lòng thử lại sau.",
    server: "Máy chủ gặp lỗi. Vui lòng thử lại sau.",
    network: "Không kết nối được tới máy chủ.",
    aborted: "Đã hủy."
  };
  var SERVICE_LABEL = { ai: "máy chủ phân tích", macros: "Macros Calculator" };

  class DataError extends Error {
    constructor(kind, status, message, detail, retryAfter) {
      super(message);
      this.name = "DataError";
      this.kind = kind;
      this.status = status || 0;
      this.detail = detail || null;
      this.retryAfter = retryAfter || null;
    }
    /** True when a screen may fall back to its read-only copy. */
    get isOutage() {
      return this.kind === "network" || this.kind === "server";
    }
  }

  function firstValidationMessage(detail) {
    if (typeof detail === "string") return detail;
    if (detail && typeof detail === "object" && !Array.isArray(detail) && typeof detail.message === "string") return detail.message;
    if (Array.isArray(detail) && detail.length) {
      var d = detail[0] || {};
      var where = Array.isArray(d.loc) ? d.loc.filter(function (p) { return p !== "body" && p !== "query"; }).join(".") : "";
      return (where ? where + ": " : "") + (d.msg || "không hợp lệ");
    }
    return null;
  }

  function kindFor(status) {
    if (status === 401) return "auth";
    if (status === 403) return "forbidden";
    if (status === 404) return "notfound";
    if (status === 413) return "toolarge";
    if (status === 429) return "ratelimit";
    if (status >= 500) return "server";
    return "invalid";
  }

  function toQuery(params) {
    if (!params) return "";
    var parts = [];
    Object.keys(params).forEach(function (k) {
      var v = params[k];
      if (v === undefined || v === null || v === "") return;
      parts.push(encodeURIComponent(k) + "=" + encodeURIComponent(String(v)));
    });
    return parts.length ? "?" + parts.join("&") : "";
  }

  function create(options) {
    var aiBase = String(options.aiBase).replace(/\/+$/, "");
    var macrosBase = String(options.macrosBase).replace(/\/+$/, "");
    var getToken = options.getToken || function () { return null; };
    var onUnauthorized = options.onUnauthorized || function () {};
    var fetchImpl = options.fetchImpl || (typeof fetch !== "undefined" ? fetch.bind(root) : null);
    var retries = options.retries == null ? 1 : options.retries;
    var retryDelayMs = options.retryDelayMs == null ? 300 : options.retryDelayMs;
    var sleep = options.sleep || function (ms) { return new Promise(function (r) { setTimeout(r, ms); }); };

    function describe(kind, service, detail, retryAfter) {
      var label = SERVICE_LABEL[service] || "máy chủ";
      if (kind === "network") return "Không kết nối được tới " + label + ".";
      if (kind === "server") return label.charAt(0).toUpperCase() + label.slice(1) + " gặp lỗi. Vui lòng thử lại sau.";
      if (kind === "invalid" && detail) return detail;
      if (kind === "ratelimit" && retryAfter) {
        return "Bạn thao tác quá nhiều lần. Thử lại sau khoảng " + Math.max(1, Math.ceil(retryAfter / 60)) + " phút.";
      }
      if (kind === "notfound" && detail) return detail;
      return MESSAGES[kind] || MESSAGES.invalid;
    }

    async function parse(res, as) {
      if (res.status === 204) return null;
      if (as === "text") return res.text();
      if (as === "blob") return res.blob();
      var type = (res.headers && res.headers.get && res.headers.get("content-type")) || "";
      if (type.indexOf("json") !== -1) {
        try { return await res.json(); } catch (e) { return null; }
      }
      return res.text();
    }

    async function request(service, method, path, opts) {
      opts = opts || {};
      var base = service === "ai" ? aiBase : macrosBase;
      // `root`: the service's root, not its /api prefix (the AI backend's /health lives there).
      if (opts.root) base = base.replace(/\/api$/, "");
      var token = opts.auth === false ? null : await getToken();
      if (opts.auth !== false && !token) {
        throw new DataError("auth", 401, MESSAGES.auth);
      }
      var headers = Object.assign({}, opts.headers);
      if (token) headers.Authorization = "Bearer " + token;
      var body = opts.body;
      if (opts.json !== undefined) {
        headers["Content-Type"] = "application/json";
        body = JSON.stringify(opts.json);
      }
      var url = base + path + toQuery(opts.query);
      var idempotent = method === "GET";
      var attempt = 0;

      for (;;) {
        var res;
        try {
          res = await fetchImpl(url, { method: method, headers: headers, body: body, signal: opts.signal, keepalive: !!opts.keepalive });
        } catch (e) {
          if (e && e.name === "AbortError") throw new DataError("aborted", 0, MESSAGES.aborted);
          if (idempotent && attempt < retries) { attempt++; await sleep(retryDelayMs * attempt); continue; }
          throw new DataError("network", 0, describe("network", service));
        }
        if (idempotent && (res.status === 502 || res.status === 503 || res.status === 504) && attempt < retries) {
          attempt++;
          await sleep(retryDelayMs * attempt);
          continue;
        }
        if (res.ok) return parse(res, opts.as);

        var errBody = null;
        try { errBody = await res.json(); } catch (e) { errBody = null; }
        var detail = firstValidationMessage(errBody && errBody.detail);
        var kind = kindFor(res.status);
        var retryAfter = Number(res.headers && res.headers.get && res.headers.get("retry-after")) || null;
        // A 401 from a call made WITHOUT a token (login, signup) means "wrong credentials", not "session expired".
        if (kind === "auth" && opts.auth !== false) onUnauthorized();
        var err = new DataError(kind, res.status, describe(kind, service, detail, retryAfter), detail, retryAfter);
        // A structured detail ({code, message, ...}) stays available, e.g. 409 CONFIRM_NEEDED from log-meal.
        if (errBody && errBody.detail && typeof errBody.detail === "object" && !Array.isArray(errBody.detail)) err.data = errBody.detail;
        throw err;
      }
    }

    var ai = function (m, p, o) { return request("ai", m, p, o); };
    var mc = function (m, p, o) { return request("macros", m, p, o); };

    return {
      request: request,

      // ---- AI backend: analysis history and "my data"
      ai: {
        health: function () { return ai("GET", "/health", { auth: false, root: true }); },
        profile: {
          get: function () { return ai("GET", "/users/me/profile"); },
          put: function (body) { return ai("PUT", "/users/me/profile", { json: body }); },
          nutrition: function () { return ai("GET", "/users/me/nutrition-profile"); }
        },
        history: {
          list: function (params, signal) { return ai("GET", "/me/history", { query: params, signal: signal }); },
          detail: function (id) { return ai("GET", "/me/history/" + encodeURIComponent(id)); },
          remove: function (id, keepalive) { return ai("DELETE", "/recipes/history/" + encodeURIComponent(id), { keepalive: keepalive }); },
          bulkRemove: function (ids) { return ai("POST", "/recipes/history/bulk-delete", { json: { ids: ids } }); }
        },
        recipes: {
          // body: {servings, meal_type: breakfast|lunch|dinner|snack, date_str: "YYYY-MM-DD"}
          logMeal: function (recipeId, body) { return ai("POST", "/recipes/" + encodeURIComponent(recipeId) + "/log-meal", { json: body }); },
          // Swaps toward the person's goal, each with per-serving deltas and the re-computed score.
          goalSwaps: function (recipeId) { return ai("GET", "/recipes/" + encodeURIComponent(recipeId) + "/goal-swaps"); },
          // Recipes = analyses grouped by page; params {q, tag, favorite, sort, limit, offset}
          list: function (params, signal) { return ai("GET", "/me/recipes", { query: params, signal: signal }); },
          // body {key, favorite?, tags?, note?}; fields left out are unchanged
          saveNote: function (body) { return ai("PUT", "/me/recipes/note", { json: body }); },
          removeMany: function (keys) { return ai("POST", "/me/recipes/delete", { json: { keys: keys } }); }
        },
        // "Đã ăn": recipes sent to Macros as a meal (not every scan). params {q, from, to, limit, offset}
        eaten: {
          list: function (params, signal) { return ai("GET", "/me/eaten", { query: params, signal: signal }); },
          remove: function (id, keepalive) { return ai("DELETE", "/me/eaten/" + encodeURIComponent(id), { keepalive: keepalive }); },
          // The meal was deleted in Macros: forget it here too. 0 matches is fine.
          forgetMacrosMeal: function (mealId, keepalive) {
            return ai("DELETE", "/me/eaten/by-macros-meal/" + encodeURIComponent(mealId), { keepalive: keepalive });
          }
        },
        // "Kế hoạch tuần": planned meals Monday-Sunday. start = any day of the week (YYYY-MM-DD).
        mealPlan: {
          // today: the person's own date (the server runs on UTC).
          week: function (start, today) { return ai("GET", "/me/meal-plan", { query: { start: start, today: today } }); },
          recipes: function (q) { return ai("GET", "/me/meal-plan/recipes", { query: { q: q } }); },
          // body {date, meal_type, recipe_key | history_id, servings}
          add: function (body) { return ai("POST", "/me/meal-plan/entries", { json: body }); },
          update: function (id, body) { return ai("PATCH", "/me/meal-plan/entries/" + encodeURIComponent(id), { json: body }); },
          remove: function (id, keepalive) { return ai("DELETE", "/me/meal-plan/entries/" + encodeURIComponent(id), { keepalive: keepalive }); },
          clearWeek: function (start) { return ai("DELETE", "/me/meal-plan", { query: { start: start } }); },
          // body {start, meal_types[], overwrite}
          generate: function (body) { return ai("POST", "/me/meal-plan/generate", { json: body }); }
        },
        summary: function () { return ai("GET", "/me/data/summary"); },
        exportData: function () { return ai("GET", "/me/data/export"); },
        importData: function (bundle) { return ai("POST", "/me/data/import", { json: bundle }); },
        deleteAll: function (confirm) { return ai("DELETE", "/me/data", { json: { confirm: confirm } }); }
      },

      // ---- Macros Calculator: account, profile, dietary lists, meals, weights
      macros: {
        health: function () { return mc("GET", "/health", { auth: false }); },
        login: function (email, password) { return mc("POST", "/auth/login", { auth: false, json: { email: email, password: password } }); },
        signup: function (email, password) { return mc("POST", "/auth/signup", { auth: false, json: { email: email, password: password } }); },
        me: function () { return mc("GET", "/auth/me"); },
        deleteAccount: function (password) { return mc("DELETE", "/auth/account", { json: { password: password } }); },
        settings: { get: function () { return mc("GET", "/settings"); }, targets: function () { return mc("GET", "/settings/targets"); } },
        dietary: {
          get: function () { return mc("GET", "/settings/dietary"); },
          patch: function (lists) { return mc("PATCH", "/settings/dietary", { json: lists }); }
        },
        meals: {
          list: function (params) { return mc("GET", "/meals", { query: params }); },
          create: function (meal) { return mc("POST", "/meals", { json: meal }); },
          update: function (id, meal) { return mc("PUT", "/meals/" + encodeURIComponent(id), { json: meal }); },
          remove: function (id, keepalive) { return mc("DELETE", "/meals/" + encodeURIComponent(id), { keepalive: keepalive }); }
        },
        weights: {
          list: function (params) { return mc("GET", "/weights", { query: params }); },
          save: function (entry) { return mc("POST", "/weights", { json: entry }); },
          remove: function (id, keepalive) { return mc("DELETE", "/weights/" + encodeURIComponent(id), { keepalive: keepalive }); },
          trend: function (params) { return mc("GET", "/weights/trend", { query: params }); }
        },
        data: {
          exportAll: function () { return mc("GET", "/data/export/all"); },
          exportMealsCsv: function () { return mc("GET", "/data/export", { as: "text" }); },
          importMealsCsv: function (csvText) {
            var form = new FormData();
            form.append("file", new Blob([csvText], { type: "text/csv" }), "meals.csv");
            return mc("POST", "/data/import", { body: form });
          }
        }
      }
    };
  }

  var api = { create: create, DataError: DataError, toQuery: toQuery };
  root.DataClient = api;
  if (typeof module !== "undefined" && module.exports) module.exports = api;
})(typeof self !== "undefined" ? self : globalThis);
