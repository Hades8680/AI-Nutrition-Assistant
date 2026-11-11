/*
 * The backup file: how it is built, and how a file someone hands us is checked.
 *
 * A backup is one JSON file holding the Macros-Calculator export (profile,
 * allergies, meals, weights, ...) and the analysis history from this service.
 *
 * Reading one is reading UNTRUSTED input - it may be hand-edited, from another
 * version, or hostile. So validate() never trusts the file's own claims: it
 * builds a fresh "clean" object out of the pieces it can verify (right types,
 * sane ranges, whitelisted fields), counts what it had to drop, and refuses
 * files that are too big. Nothing in the original is mutated or passed on.
 *
 * Restoring from it is "merge, don't overwrite" by default: allergies are
 * unioned, existing weigh-in dates are kept, meals and analyses that already
 * exist are skipped by the servers. The pieces that decide how are here as pure
 * functions so they can be tested without a browser.
 */
(function (root) {
  "use strict";

  var DietaryRules = root.DietaryRules || (typeof require !== "undefined" ? require("./dietary_rules.js") : null);

  var FORMAT = "ai-nutrition-backup";
  var VERSION = 1;
  var LIMITS = { meals: 20000, weights: 5000, history: 1000, recipeNotes: 1000, mealLogs: 20000 };
  var MEAL_TYPES = ["breakfast", "lunch", "dinner", "snack"];
  var MAX_FILE_BYTES = 20 * 1024 * 1024;
  var ACTIVITY_LEVELS = ["sedentary", "light", "moderate", "active", "very_active"];
  var SECRET_KEY = /password|passwd|token|secret|authorization/i;

  function clone(value) { return value === undefined ? undefined : JSON.parse(JSON.stringify(value)); }

  /** Deep copy without any key that looks like a credential. */
  function scrub(value) {
    if (Array.isArray(value)) return value.map(scrub);
    if (value && typeof value === "object") {
      var out = {};
      Object.keys(value).forEach(function (k) { if (!SECRET_KEY.test(k)) out[k] = scrub(value[k]); });
      return out;
    }
    return value;
  }

  function isPlain(v) { return v !== null && typeof v === "object" && !Array.isArray(v); }

  function isIsoDate(s) {
    if (typeof s !== "string" || !/^\d{4}-\d{2}-\d{2}$/.test(s)) return false;
    var d = new Date(s + "T00:00:00Z");
    return !isNaN(d.getTime()) && d.toISOString().slice(0, 10) === s;
  }

  function num(v, min, max) {
    return typeof v === "number" && isFinite(v) && v >= min && v <= max;
  }

  // ------------------------------------------------------------------ build

  /**
   * macrosExport: GET /api/data/export/all.  analysisExport: GET /api/me/data/export.
   * The account e-mail is dropped (a backup is shared and filed away; the account
   * it came from is not part of what is being kept), and so is anything that
   * looks like a credential.
   */
  function build(input) {
    var macros = scrub(clone(input.macrosExport || {}));
    if (macros.user) macros.user = { created_at: macros.user.created_at || null };
    return {
      format: FORMAT,
      schema_version: VERSION,
      created_at: new Date(input.now == null ? Date.now() : input.now).toISOString(),
      app: { extension: input.extensionVersion || null },
      macros: macros,
      analysis: scrub(clone(input.analysisExport || { history: [] }))
    };
  }

  // --------------------------------------------------------------- validate

  function cleanMeal(m) {
    if (!isPlain(m) || !isIsoDate(m.date) || typeof m.name !== "string") return null;
    var name = m.name.trim();
    if (!name || name.length > 200) return null;
    if (!num(m.calories, 0, 100000) || !num(m.protein, 0, 100000)) return null;
    var carbs = m.carbs == null ? null : m.carbs;
    var fat = m.fat == null ? null : m.fat;
    if ((carbs !== null && !num(carbs, 0, 100000)) || (fat !== null && !num(fat, 0, 100000))) return null;
    return { date: m.date, name: name, calories: m.calories, protein: m.protein, carbs: carbs, fat: fat };
  }

  function cleanWeight(w) {
    if (!isPlain(w) || !isIsoDate(w.date) || !num(w.weight_kg, 1, 700)) return null;
    return { date: w.date, weight_kg: w.weight_kg };
  }

  var HISTORY_FIELDS = ["analyzed_at", "servings_analyzed", "compatibility_score", "compatibility_tier",
    "personalized_metrics", "ai_explanation", "recipe"];

  function cleanHistory(h) {
    if (!isPlain(h) || !isPlain(h.recipe) || typeof h.recipe.name !== "string" || !h.recipe.name.trim()) return null;
    if (typeof h.analyzed_at !== "string" || isNaN(Date.parse(h.analyzed_at))) return null;
    if (!num(h.compatibility_score, 0, 100)) return null;
    // the server requires a tier too; checking here keeps the preview's count honest
    if (typeof h.compatibility_tier !== "string" || !h.compatibility_tier.trim() || h.compatibility_tier.length > 50) return null;
    var out = {};
    HISTORY_FIELDS.forEach(function (k) { if (h[k] !== undefined) out[k] = clone(h[k]); });
    return out; // the server validates the rest, field by field
  }

  /** A favourite/tags/note on a recipe. The server re-checks it and drops notes for recipes the person does not have. */
  function cleanNote(n) {
    if (!isPlain(n) || typeof n.key !== "string" || !n.key || n.key.length > 1100) return null;
    var tags = Array.isArray(n.tags) ? n.tags.filter(function (t) { return typeof t === "string" && t.trim(); }).slice(0, 50) : [];
    var note = typeof n.note === "string" ? n.note.slice(0, 1000) : null;
    var favorite = n.favorite === true;
    if (!favorite && !tags.length && !(note && note.trim())) return null;
    return { key: n.key, favorite: favorite, tags: tags, note: note };
  }

  /** A "đã ăn" entry: a recipe that was sent to Macros as a meal. The server re-checks it. */
  function cleanMealLog(m) {
    if (!isPlain(m) || typeof m.recipe_name !== "string" || !m.recipe_name.trim() || m.recipe_name.length > 255) return null;
    if (!isIsoDate(m.meal_date) || typeof m.logged_at !== "string" || isNaN(Date.parse(m.logged_at))) return null;
    if (!num(m.servings, 0.001, 100)) return null;
    var nums = ["calories", "protein", "carbs", "fat"];
    for (var i = 0; i < nums.length; i++) if (m[nums[i]] != null && !num(m[nums[i]], 0, 100000)) return null;
    return {
      recipe_name: m.recipe_name.trim(), recipe_key: typeof m.recipe_key === "string" ? m.recipe_key.slice(0, 1100) : null,
      source_url: typeof m.source_url === "string" ? m.source_url.slice(0, 1024) : null,
      meal_date: m.meal_date, meal_type: MEAL_TYPES.indexOf(m.meal_type) !== -1 ? m.meal_type : "lunch",
      servings: m.servings, calories: m.calories || 0, protein: m.protein || 0, carbs: m.carbs || 0, fat: m.fat || 0,
      logged_at: m.logged_at
    };
  }

  function cleanProfile(s) {
    var p = {};
    if (!isPlain(s)) return p;
    if (num(s.height_cm, 50, 250)) p.height_cm = s.height_cm;
    if (isIsoDate(s.birth_date)) p.birth_date = s.birth_date;
    if (s.sex === "male" || s.sex === "female") p.sex = s.sex;
    if (ACTIVITY_LEVELS.indexOf(s.activity_level) !== -1) p.activity_level = s.activity_level;
    if (num(s.goal_rate_kg_per_week, -2.5, 2.5)) p.goal_rate_kg_per_week = s.goal_rate_kg_per_week;
    return p;
  }

  function cleanDietary(s) {
    var out = {};
    DietaryRules.keys().forEach(function (k) {
      var list = [];
      var raw = isPlain(s) && Array.isArray(s[k]) ? s[k] : [];
      raw.forEach(function (item) {
        if (typeof item !== "string") return;
        var r = DietaryRules.addItem(list, item);
        if (r.ok) list = r.list;
      });
      out[k] = list;
    });
    return out;
  }

  function section(raw, key, limit, cleaner, errors, label) {
    if (raw === undefined || raw === null) return { items: [], valid: 0, invalid: 0 };
    if (!Array.isArray(raw)) { errors.push(label + " không đúng định dạng."); return { items: [], valid: 0, invalid: 0 }; }
    if (raw.length > limit) {
      errors.push("Tệp có quá nhiều " + label.toLowerCase() + " (" + raw.length + ", tối đa " + limit + ").");
      return { items: [], valid: 0, invalid: 0 };
    }
    var items = [];
    raw.forEach(function (x) { var c = cleaner(x); if (c) items.push(c); });
    return { items: items, valid: items.length, invalid: raw.length - items.length };
  }

  /**
   * Returns { ok, errors, clean, summary }. `clean` holds only what passed; `summary` counts
   * what was found and what was dropped, for the preview the person sees before restoring.
   */
  function validate(raw) {
    var errors = [];
    if (!isPlain(raw)) return { ok: false, errors: ["Tệp không phải là bản sao lưu hợp lệ."], clean: null, summary: null };
    if (raw.format !== FORMAT) return { ok: false, errors: ["Đây không phải tệp sao lưu của tiện ích này."], clean: null, summary: null };
    if (raw.schema_version !== VERSION) {
      return { ok: false, errors: ["Phiên bản tệp (" + String(raw.schema_version) + ") chưa được hỗ trợ."], clean: null, summary: null };
    }

    var macros = isPlain(raw.macros) ? raw.macros : {};
    var analysis = isPlain(raw.analysis) ? raw.analysis : {};
    var meals = section(macros.meals, "meals", LIMITS.meals, cleanMeal, errors, "Bữa ăn");
    var weights = section(macros.weights, "weights", LIMITS.weights, cleanWeight, errors, "Lần cân");
    var history = section(analysis.history, "history", LIMITS.history, cleanHistory, errors, "Lịch sử phân tích");
    var notes = section(analysis.recipe_notes, "recipe_notes", LIMITS.recipeNotes, cleanNote, errors, "Ghi chú công thức");
    var mealLogs = section(analysis.meal_logs, "meal_logs", LIMITS.mealLogs, cleanMealLog, errors, "Món đã ăn");
    var profile = cleanProfile(macros.settings);
    var dietary = cleanDietary(macros.settings);

    var dietaryCount = DietaryRules.keys().reduce(function (n, k) { return n + dietary[k].length; }, 0);
    var summary = {
      meals: { valid: meals.valid, invalid: meals.invalid },
      weights: { valid: weights.valid, invalid: weights.invalid },
      history: { valid: history.valid, invalid: history.invalid },
      recipeNotes: { valid: notes.valid, invalid: notes.invalid },
      mealLogs: { valid: mealLogs.valid, invalid: mealLogs.invalid },
      dietaryItems: dietaryCount,
      hasProfile: Object.keys(profile).length > 0,
      createdAt: typeof raw.created_at === "string" ? raw.created_at : null
    };
    if (!errors.length && !meals.valid && !weights.valid && !history.valid && !mealLogs.valid && !dietaryCount && !summary.hasProfile) {
      errors.push("Tệp không có dữ liệu nào để khôi phục.");
    }
    return {
      ok: errors.length === 0,
      errors: errors,
      clean: errors.length ? null : {
        profile: profile, dietary: dietary, meals: meals.items, weights: weights.items, history: history.items,
        recipeNotes: notes.items, mealLogs: mealLogs.items
      },
      summary: summary
    };
  }

  // ---------------------------------------------------------------- restore

  /** Union of the saved lists into the current ones. Never removes anything the person already has. */
  function mergeDietary(current, incoming) {
    var lists = {};
    var added = {};
    var ignored = {};
    DietaryRules.keys().forEach(function (k) {
      var list = (current && Array.isArray(current[k])) ? current[k].slice() : [];
      added[k] = 0;
      ignored[k] = 0;
      ((incoming && incoming[k]) || []).forEach(function (item) {
        var r = DietaryRules.addItem(list, item);
        if (r.ok) { list = r.list; added[k]++; } else { ignored[k]++; }
      });
      lists[k] = list;
    });
    return { lists: lists, added: added, ignored: ignored };
  }

  /** Weigh-ins to send. Merging keeps the dates already recorded; overwriting replaces them. */
  function weightsToSave(existingDates, weights, overwrite) {
    var have = {};
    (existingDates || []).forEach(function (d) { have[d] = true; });
    return weights.filter(function (w) { return overwrite || !have[w.date]; });
  }

  function csvCell(value) {
    if (value === null || value === undefined) return "";
    var s = String(value);
    return /[",\r\n]/.test(s) ? '"' + s.replace(/"/g, '""') + '"' : s;
  }

  var CSV_HEADER = "date,name,calories,protein,carbs,fat";

  function csvRow(m) {
    return [m.date, m.name, m.calories, m.protein, m.carbs, m.fat].map(csvCell).join(",");
  }

  /** Meals as the CSV Macros-Calculator imports (it skips ones the account already has). */
  function mealsToCsv(meals) {
    return [CSV_HEADER].concat(meals.map(csvRow)).join("\n") + "\n";
  }

  function byteLength(text) { return new TextEncoder().encode(text).length; }

  /** Split into several CSVs, each under Macros' 1 MB upload limit, each with its own header. */
  function splitCsv(meals, maxBytes) {
    maxBytes = maxBytes || 900000;
    var chunks = [];
    var rows = [];
    var size = byteLength(CSV_HEADER) + 1;
    meals.forEach(function (m) {
      var row = csvRow(m);
      var rowSize = byteLength(row) + 1;
      if (rows.length && size + rowSize > maxBytes) {
        chunks.push(CSV_HEADER + "\n" + rows.join("\n") + "\n");
        rows = [];
        size = byteLength(CSV_HEADER) + 1;
      }
      rows.push(row);
      size += rowSize;
    });
    if (rows.length) chunks.push(CSV_HEADER + "\n" + rows.join("\n") + "\n");
    return chunks;
  }

  var api = {
    FORMAT: FORMAT, VERSION: VERSION, LIMITS: LIMITS, MAX_FILE_BYTES: MAX_FILE_BYTES,
    build: build, validate: validate, scrub: scrub,
    mergeDietary: mergeDietary, weightsToSave: weightsToSave, mealsToCsv: mealsToCsv, splitCsv: splitCsv
  };
  root.BackupFormat = api;
  if (typeof module !== "undefined" && module.exports) module.exports = api;
})(typeof self !== "undefined" ? self : globalThis);
