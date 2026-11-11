const test = require("node:test");
const assert = require("node:assert/strict");
const S = require("../src/shared/nutrition_stats.js");

test("dayRange lists every calendar day ending on the given day, oldest first", () => {
  const r = S.dayRange("2026-03-02", 4);
  assert.deepEqual(r.days, ["2026-02-27", "2026-02-28", "2026-03-01", "2026-03-02"]);
  assert.equal(r.start, "2026-02-27");
  assert.equal(r.end, "2026-03-02");
});

test("dayRange crosses a leap day and a year boundary", () => {
  assert.deepEqual(S.dayRange("2028-03-01", 2).days, ["2028-02-29", "2028-03-01"]);
  assert.deepEqual(S.dayRange("2027-01-01", 2).days, ["2026-12-31", "2027-01-01"]);
});

test("dailyTotals gives one row per day, sums meals, ignores meals outside the range", () => {
  const days = ["2026-05-01", "2026-05-02", "2026-05-03"];
  const rows = S.dailyTotals([
    { date: "2026-05-01", calories: 500, protein: 30, carbs: 60, fat: 10 },
    { date: "2026-05-01", calories: 700, protein: 40 },
    { date: "2026-05-03", calories: 300, protein: 10, fat: 5 },
    { date: "2026-04-30", calories: 9999, protein: 999 }
  ], days);
  assert.equal(rows.length, 3);
  assert.deepEqual(rows.map((r) => r.calories), [1200, 0, 300]);
  assert.deepEqual(rows.map((r) => r.count), [2, 0, 1]);
  assert.equal(rows[0].carbs, 60);
  assert.equal(rows[0].carbsKnown, true);
  assert.equal(rows[2].carbsKnown, false);
  assert.equal(rows[2].fatKnown, true);
});

test("classify uses a ±10% band around the calorie goal; an unlogged day is 'none'", () => {
  assert.equal(S.classify(2000, 2000, 1), "on");
  assert.equal(S.classify(2200, 2000, 1), "on");
  assert.equal(S.classify(2201, 2000, 1), "over");
  assert.equal(S.classify(1800, 2000, 1), "on");
  assert.equal(S.classify(1799, 2000, 1), "under");
  assert.equal(S.classify(0, 2000, 0), "none");
  assert.equal(S.classify(1500, null, 1), null);
});

test("summarize averages over logged days only, so an unlogged day is not '0 kcal'", () => {
  const days = S.dayRange("2026-05-04", 4).days;
  const rows = S.dailyTotals([
    { date: "2026-05-01", calories: 2000, protein: 100, carbs: 200 },
    { date: "2026-05-02", calories: 2500, protein: 120 },
    { date: "2026-05-04", calories: 1500, protein: 80, carbs: 100 }
  ], days);
  const s = S.summarize(rows, { calories: 2000, protein: 100 });
  assert.equal(s.days, 4);
  assert.equal(s.loggedDays, 3);
  assert.equal(s.mealCount, 3);
  assert.equal(s.avgCalories, 2000);
  assert.equal(s.avgProtein, 100);
  assert.equal(s.avgCarbs, 150); // only the two days that recorded carbs
  assert.equal(s.avgFat, null);
  assert.deepEqual([s.onTarget, s.over, s.under], [1, 1, 1]);
  assert.equal(s.hasGoal, true);
});

test("summarize with no meals and no goal reports nothing rather than zeros", () => {
  const s = S.summarize(S.dailyTotals([], ["2026-05-01"]), {});
  assert.equal(s.loggedDays, 0);
  assert.equal(s.avgCalories, null);
  assert.equal(s.hasGoal, false);
});

test("goalsFromSettings drops carbs/fat goals the person does not track", () => {
  assert.deepEqual(
    S.goalsFromSettings({ calorie_goal: 2100, protein_goal: 120, carbs_goal: 250, fat_goal: 70, track_carbs: false, track_fat: true }),
    { calories: 2100, protein: 120, carbs: null, fat: 70 });
  assert.deepEqual(S.goalsFromSettings(null), { calories: null, protein: null, carbs: null, fat: null });
});

test("a day of test entries is flagged, left out of averages and does not set the chart scale", () => {
  const days = S.dayRange("2026-11-10", 7).days;
  const meals = [
    { date: "2026-11-07", calories: 16653, protein: 318 },
    { date: "2026-11-07", calories: 13291, protein: 245 },
    { date: "2026-11-10", calories: 818, protein: 161 }
  ];
  const daily = S.dailyTotals(meals, days);
  const goals = { calories: 2846, protein: 140 };
  assert.deepEqual(S.outlierDays(daily, goals.calories).map((d) => d.date), ["2026-11-07"]);

  const s = S.summarize(daily, goals);
  assert.equal(s.loggedDays, 1);
  assert.equal(s.avgCalories, 818);
  assert.equal(s.outliers, 1);
  assert.equal(s.under, 1);

  const all = S.summarize(daily, goals, { includeOutliers: true });
  assert.equal(all.loggedDays, 2);
  assert.equal(all.outliersIncluded, true);

  // Scale from the goal (×1.2) and the normal days, not the 29,944 kcal day.
  assert.equal(S.chartMax(daily, goals.calories), 2846 * 1.2);
});

test("a big but plausible day is not an outlier", () => {
  const daily = S.dailyTotals([{ date: "2026-11-01", calories: 2500 }, { date: "2026-11-01", calories: 2000 }], ["2026-11-01"]);
  assert.equal(S.isOutlier(daily[0], 2000), false);
  assert.equal(S.isOutlier(daily[0], null), false);
  // One meal over 5000 kcal is flagged even when the day total is under the limit.
  const one = S.dailyTotals([{ date: "2026-11-01", calories: 5200 }], ["2026-11-01"]);
  assert.equal(S.isOutlier(one[0], 2000), true);
  // Without any normal day the chart falls back to the largest value.
  assert.equal(S.chartMax(one, null), 5200);
});

test("flagMeals marks later duplicates, huge meals and meals on an implausible day", () => {
  const meals = [
    { id: 1, date: "2026-11-07", name: "Salad  rau", calories: 808 },
    { id: 2, date: "2026-11-07", name: "salad rau", calories: 808 },
    { id: 3, date: "2026-11-07", name: "Salad rau", calories: 792 },
    { id: 4, date: "2026-11-06", name: "Thịt kho", calories: 16653 },
    { id: 5, date: "2026-11-06", name: "Cơm", calories: 300 },
    { id: 6, date: "2026-11-10", name: "Phở", calories: 818 },
    { id: 7, date: "2026-11-11", name: "Salad rau", calories: 808 }
  ];
  const f = S.flagMeals(meals, 2000);
  assert.deepEqual(f[2], ["dup"]);          // the first copy (id 1) is kept
  assert.equal(f[1], undefined);
  assert.equal(f[3], undefined);            // different calories: not a duplicate
  assert.equal(f[7], undefined);            // another day: not a duplicate
  assert.deepEqual(f[4], ["big", "day"]);
  assert.deepEqual(f[5], ["day"]);          // shares the implausible day
  assert.equal(f[6], undefined);
  assert.deepEqual(S.flagMeals([], 2000), {});
});
