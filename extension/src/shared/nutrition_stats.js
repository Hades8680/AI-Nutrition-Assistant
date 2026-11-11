/*
 * The arithmetic behind the "Thống kê" tab: meals -> one row per day -> a summary
 * against the person's goals.
 *
 * Decisions worth knowing:
 *   - Every day of the range gets a row, logged or not, so a chart has no gaps that
 *     look like data. A day with no meal is "not logged", never "0 kcal eaten":
 *     averages are taken over logged days only.
 *   - "Đạt mục tiêu" means within ±10% of the calorie goal (TOLERANCE). Above that is
 *     over, below is under. Without a goal no day is classified.
 *   - Carbs and fat are optional on a meal (Macros only requires calories and
 *     protein). A missing value counts as 0 in a day's total, and `carbsKnown` /
 *     `fatKnown` say whether any meal that day had one.
 *   - Dates are ISO "YYYY-MM-DD" strings and are stepped in UTC, so the local time
 *     zone cannot shift a day.
 *   - A day that cannot be a real day of eating (over 3x the calorie goal, at least
 *     OUTLIER_DAY_MIN kcal, or with one meal over OUTLIER_MEAL_KCAL) is "suspicious":
 *     usually test entries or a whole recipe logged as one serving. It is left out of
 *     the averages unless asked for, and does not set the chart's scale, so one bad day
 *     cannot hide every other day. Nothing is deleted: the person decides.
 *
 * Pure: no DOM, no network. options.js and `node --test` both use it.
 */
(function (root) {
  "use strict";

  var TOLERANCE = 0.10;
  var OUTLIER_MEAL_KCAL = 5000;
  var OUTLIER_DAY_MIN = 8000;
  var DAY_MS = 86400000;

  function parse(iso) { return Date.UTC(Number(iso.slice(0, 4)), Number(iso.slice(5, 7)) - 1, Number(iso.slice(8, 10))); }
  function format(ms) { return new Date(ms).toISOString().slice(0, 10); }
  function addDays(iso, n) { return format(parse(iso) + n * DAY_MS); }

  /** The `days` calendar days ending on `endIso`, oldest first. */
  function dayRange(endIso, days) {
    var n = Math.max(1, Math.floor(days));
    var out = [];
    for (var i = n - 1; i >= 0; i--) out.push(addDays(endIso, -i));
    return { start: out[0], end: endIso, days: out };
  }

  function num(v) { var n = Number(v); return v === null || v === undefined || v === "" || !isFinite(n) ? null : n; }

  /** One row per day in `days`; meals outside the range are ignored. */
  function dailyTotals(meals, days) {
    var byDay = {};
    days.forEach(function (d) {
      byDay[d] = { date: d, calories: 0, protein: 0, carbs: 0, fat: 0, count: 0, carbsKnown: false, fatKnown: false, maxMeal: 0 };
    });
    (meals || []).forEach(function (m) {
      var row = m && byDay[m.date];
      if (!row) return;
      row.count += 1;
      row.calories += num(m.calories) || 0;
      row.maxMeal = Math.max(row.maxMeal, num(m.calories) || 0);
      row.protein += num(m.protein) || 0;
      var c = num(m.carbs), f = num(m.fat);
      if (c !== null) { row.carbs += c; row.carbsKnown = true; }
      if (f !== null) { row.fat += f; row.fatKnown = true; }
    });
    return days.map(function (d) { return byDay[d]; });
  }

  /** Where one day's calories sit against the goal: "none" | "under" | "on" | "over" | null (no goal). */
  function classify(calories, goal, count) {
    if (!count) return "none";
    if (!goal || goal <= 0) return null;
    var ratio = calories / goal;
    return ratio > 1 + TOLERANCE ? "over" : ratio < 1 - TOLERANCE ? "under" : "on";
  }

  function avg(values) {
    if (!values.length) return null;
    return values.reduce(function (s, v) { return s + v; }, 0) / values.length;
  }

  /** True when a logged day's calories cannot be a real day of eating (see the header). */
  function isOutlier(day, goal) {
    if (!day || !day.count) return false;
    var limit = Math.max(goal > 0 ? goal * 3 : 0, OUTLIER_DAY_MIN);
    return day.calories > limit || (day.maxMeal || 0) > OUTLIER_MEAL_KCAL;
  }

  /** The suspicious days of `daily`. */
  function outlierDays(daily, goal) {
    return daily.filter(function (d) { return isOutlier(d, goal); });
  }

  function mealKey(m) {
    return m.date + "|" + String(m.name || "").replace(/\s+/g, " ").trim().toLowerCase() + "|" + (num(m.calories) || 0);
  }

  /**
   * Meals worth a second look, as {mealId: [reason, ...]}. Reasons:
   *   "dup"  - same day, name and calories as an earlier meal (the earliest is kept unflagged)
   *   "big"  - one meal over OUTLIER_MEAL_KCAL
   *   "day"  - on a day whose total is suspicious (see isOutlier)
   */
  function flagMeals(meals, goal) {
    var out = {};
    function add(m, why) { (out[m.id] = out[m.id] || []).indexOf(why) === -1 && out[m.id].push(why); }
    var list = (meals || []).filter(function (m) { return m && m.id != null && m.date; })
      .slice().sort(function (a, b) { return a.id - b.id; });
    var seen = {};
    list.forEach(function (m) {
      var k = mealKey(m);
      if (seen[k]) add(m, "dup"); else seen[k] = true;
      if ((num(m.calories) || 0) > OUTLIER_MEAL_KCAL) add(m, "big");
    });
    var days = {};
    list.forEach(function (m) { days[m.date] = true; });
    dailyTotals(list, Object.keys(days)).forEach(function (d) {
      if (isOutlier(d, goal)) list.forEach(function (m) { if (m.date === d.date) add(m, "day"); });
    });
    return out;
  }

  /** Top of the calorie chart: the normal days and the goal decide it, not a suspicious day. */
  function chartMax(daily, goal) {
    var normal = daily.filter(function (d) { return d.count && !isOutlier(d, goal); }).map(function (d) { return d.calories; });
    var all = daily.map(function (d) { return d.calories; });
    var top = Math.max(goal > 0 ? goal * 1.2 : 0, normal.length ? Math.max.apply(null, normal) : 0);
    return top || Math.max.apply(null, all.concat([0])) || 1;
  }

  /**
   * Summary over the rows from dailyTotals. `goals` is
   * {calories, protein, carbs, fat} (any may be missing). Suspicious days are
   * left out unless `opts.includeOutliers`; `outliers` says how many there were.
   */
  function summarize(daily, goals, opts) {
    goals = goals || {};
    var outliers = outlierDays(daily, goals.calories);
    var logged = daily.filter(function (d) { return d.count > 0 && ((opts && opts.includeOutliers) || !isOutlier(d, goals.calories)); });
    var counts = { on: 0, over: 0, under: 0 };
    logged.forEach(function (d) {
      var c = classify(d.calories, goals.calories, d.count);
      if (c && counts[c] !== undefined) counts[c] += 1;
    });
    var withCarbs = logged.filter(function (d) { return d.carbsKnown; });
    var withFat = logged.filter(function (d) { return d.fatKnown; });
    return {
      days: daily.length,
      loggedDays: logged.length,
      mealCount: logged.reduce(function (s, d) { return s + d.count; }, 0),
      avgCalories: avg(logged.map(function (d) { return d.calories; })),
      avgProtein: avg(logged.map(function (d) { return d.protein; })),
      avgCarbs: avg(withCarbs.map(function (d) { return d.carbs; })),
      avgFat: avg(withFat.map(function (d) { return d.fat; })),
      onTarget: counts.on,
      over: counts.over,
      under: counts.under,
      hasGoal: !!(goals.calories && goals.calories > 0),
      outliers: outliers.length,
      outliersIncluded: !!(opts && opts.includeOutliers)
    };
  }

  /** Goals from Macros' GET /settings payload; null fields when absent. */
  function goalsFromSettings(s) {
    s = s || {};
    return {
      calories: num(s.calorie_goal),
      protein: num(s.protein_goal),
      carbs: s.track_carbs === false ? null : num(s.carbs_goal),
      fat: s.track_fat === false ? null : num(s.fat_goal)
    };
  }

  var api = {
    TOLERANCE: TOLERANCE, OUTLIER_MEAL_KCAL: OUTLIER_MEAL_KCAL, OUTLIER_DAY_MIN: OUTLIER_DAY_MIN,
    addDays: addDays, dayRange: dayRange, dailyTotals: dailyTotals, classify: classify, summarize: summarize,
    goalsFromSettings: goalsFromSettings, isOutlier: isOutlier, outlierDays: outlierDays, chartMax: chartMax, flagMeals: flagMeals
  };
  root.NutritionStats = api;
  if (typeof module !== "undefined" && module.exports) module.exports = api;
})(typeof self !== "undefined" ? self : globalThis);
