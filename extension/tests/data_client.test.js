const test = require("node:test");
const assert = require("node:assert/strict");
const { create, DataError, toQuery } = require("../src/shared/data_client.js");

function json(status, body, headers) {
  return new Response(JSON.stringify(body), { status, headers: Object.assign({ "content-type": "application/json" }, headers) });
}

function harness(responses, options) {
  const calls = [];
  let i = 0;
  const fetchImpl = async (url, init) => {
    calls.push({ url, init });
    const next = responses[Math.min(i++, responses.length - 1)];
    if (next instanceof Error) throw next;
    return typeof next === "function" ? next(url, init) : next;
  };
  const unauthorized = { count: 0 };
  const client = create(Object.assign({
    aiBase: "http://ai/api", macrosBase: "http://mc/api", fetchImpl, retryDelayMs: 0,
    getToken: async () => "tok", onUnauthorized: () => { unauthorized.count++; }, sleep: async () => {}
  }, options));
  return { client, calls, unauthorized };
}

test("the token is sent and the right base is used for each service", async () => {
  const { client, calls } = harness([json(200, {}), json(200, {})]);
  await client.ai.summary();
  await client.macros.dietary.get();
  assert.equal(calls[0].url, "http://ai/api/me/data/summary");
  assert.equal(calls[1].url, "http://mc/api/settings/dietary");
  assert.equal(calls[0].init.headers.Authorization, "Bearer tok");
});

test("no token means no request: it fails as an auth error straight away", async () => {
  const { client, calls } = harness([json(200, {})], { getToken: async () => null });
  await assert.rejects(client.ai.summary(), (e) => e instanceof DataError && e.kind === "auth");
  assert.equal(calls.length, 0);
});

test("login does not need a token and does not send one", async () => {
  const { client, calls } = harness([json(200, { access_token: "x" })], { getToken: async () => null });
  await client.macros.login("a@b.c", "pw");
  assert.equal(calls[0].init.headers.Authorization, undefined);
  assert.deepEqual(JSON.parse(calls[0].init.body), { email: "a@b.c", password: "pw" });
});

test("a wrong password is reported to the caller and does NOT log the person out", async () => {
  const { client, unauthorized } = harness([json(401, { detail: "Invalid credentials" })]);
  await assert.rejects(client.macros.login("a@b.c", "bad"), (e) => e.kind === "auth");
  assert.equal(unauthorized.count, 0);
});

test("an expired session on a normal call does log the person out", async () => {
  const { client, unauthorized } = harness([json(401, { detail: "expired" })]);
  await assert.rejects(client.ai.summary(), (e) => e.kind === "auth");
  assert.equal(unauthorized.count, 1);
});

test("query parameters are encoded and empty ones left out", () => {
  assert.equal(toQuery({ q: "cá hấp", limit: 20, from: "", to: null, x: undefined }), "?q=c%C3%A1%20h%E1%BA%A5p&limit=20");
  assert.equal(toQuery({}), "");
  assert.equal(toQuery(null), "");
  assert.equal(toQuery({ a: 0 }), "?a=0");                       // zero is a value, not "missing"
});

test("a 401 ends the session once and is reported as auth", async () => {
  const { client, unauthorized } = harness([json(401, { detail: "Not authenticated" })]);
  await assert.rejects(client.ai.history.list({}), (e) => e.kind === "auth" && e.status === 401);
  assert.equal(unauthorized.count, 1);
});

test("status codes map to stable kinds", async () => {
  const cases = [[403, "forbidden"], [404, "notfound"], [413, "toolarge"], [422, "invalid"], [400, "invalid"],
    [429, "ratelimit"], [500, "server"], [503, "server"]];
  for (const [status, kind] of cases) {
    const { client } = harness([json(status, { detail: "x" })], { retries: 0 });
    await assert.rejects(client.ai.summary(), (e) => e.kind === kind && e.status === status, String(status));
  }
});

test("the server's detail is kept, and validation errors are flattened to one message", async () => {
  let h = harness([json(400, { detail: "Gõ XOA để xác nhận xóa dữ liệu." })]);
  await assert.rejects(h.client.ai.deleteAll("no"), (e) => e.detail === "Gõ XOA để xác nhận xóa dữ liệu." && e.message === e.detail);
  h = harness([json(422, { detail: [{ loc: ["body", "ids"], msg: "List should have at least 1 item" }] })]);
  await assert.rejects(h.client.ai.history.bulkRemove([]), (e) => e.kind === "invalid" && e.detail === "ids: List should have at least 1 item");
});

test("a rate limit tells the person roughly how long to wait", async () => {
  const { client } = harness([json(429, { detail: "x" }, { "retry-after": "1500" })]);
  await assert.rejects(client.ai.exportData(), (e) => e.kind === "ratelimit" && e.retryAfter === 1500 && /25 phút/.test(e.message));
});

test("a dropped connection is a network error naming the service", async () => {
  let h = harness([new TypeError("Failed to fetch")], { retries: 0 });
  await assert.rejects(h.client.ai.summary(), (e) => e.kind === "network" && /máy chủ phân tích/.test(e.message) && e.isOutage);
  h = harness([new TypeError("Failed to fetch")], { retries: 0 });
  await assert.rejects(h.client.macros.meals.list({}), (e) => /Macros Calculator/.test(e.message));
});

test("a 5xx counts as an outage; 4xx does not", async () => {
  const outage = harness([json(502, {})], { retries: 0 });
  await assert.rejects(outage.client.ai.summary(), (e) => e.isOutage === true);
  const refused = harness([json(404, {})], { retries: 0 });
  await assert.rejects(refused.client.ai.summary(), (e) => e.isOutage === false);
});

test("a read is retried after a dropped connection, and then succeeds", async () => {
  const { client, calls } = harness([new TypeError("Failed to fetch"), json(200, { history_count: 3 })], { retries: 1 });
  assert.deepEqual(await client.ai.summary(), { history_count: 3 });
  assert.equal(calls.length, 2);
});

test("a read is retried on 502/503/504 but not on 500 or 4xx", async () => {
  for (const status of [502, 503, 504]) {
    const { client, calls } = harness([json(status, {}), json(200, { ok: 1 })], { retries: 1 });
    assert.deepEqual(await client.ai.summary(), { ok: 1 });
    assert.equal(calls.length, 2, String(status));
  }
  for (const status of [500, 404]) {
    const { client, calls } = harness([json(status, {}), json(200, {})], { retries: 1 });
    await assert.rejects(client.ai.summary());
    assert.equal(calls.length, 1, String(status));
  }
});

test("retries are limited", async () => {
  const { client, calls } = harness([json(503, {})], { retries: 2 });
  await assert.rejects(client.ai.summary());
  assert.equal(calls.length, 3);
});

test("a write is NEVER retried, however it fails", async () => {
  for (const reply of [new TypeError("Failed to fetch"), json(503, {}), json(502, {})]) {
    const { client, calls } = harness([reply, json(200, {})], { retries: 3 });
    await assert.rejects(client.ai.history.bulkRemove(["a"]));
    assert.equal(calls.length, 1);
  }
  const { client, calls } = harness([new TypeError("x"), json(200, {})], { retries: 3 });
  await assert.rejects(client.macros.dietary.patch({ allergies: ["tôm"] }));
  assert.equal(calls.length, 1);
});

test("a 204 gives null and a text export is returned as text", async () => {
  const h = harness([new Response(null, { status: 204 }), new Response("date,name\n", { status: 200, headers: { "content-type": "text/csv" } })]);
  assert.equal(await h.client.macros.meals.remove(5), null);
  assert.equal(await h.client.macros.data.exportMealsCsv(), "date,name\n");
});

test("ids are put in the path encoded", async () => {
  const { client, calls } = harness([json(200, {})]);
  await client.ai.history.detail("a/b c");
  assert.equal(calls[0].url, "http://ai/api/me/history/a%2Fb%20c");
});

test("the AI health check goes to the service root, without a token", async () => {
  const { client, calls } = harness([json(200, { status: "healthy" })], { getToken: async () => null });
  await client.ai.health();
  assert.equal(calls[0].url, "http://ai/health");
  assert.equal(calls[0].init.headers.Authorization, undefined);
});

test("DELETE with a body sends JSON (erase my data, delete account)", async () => {
  const { client, calls } = harness([json(200, {}), new Response(null, { status: 204 })]);
  await client.ai.deleteAll("XOA");
  await client.macros.deleteAccount("secret");
  assert.equal(calls[0].init.method, "DELETE");
  assert.deepEqual(JSON.parse(calls[0].init.body), { confirm: "XOA" });
  assert.deepEqual(JSON.parse(calls[1].init.body), { password: "secret" });
  assert.equal(calls[1].init.headers["Content-Type"], "application/json");
});

test("an aborted request is reported as aborted, not as a network failure", async () => {
  const abort = Object.assign(new Error("aborted"), { name: "AbortError" });
  const { client } = harness([abort], { retries: 3 });
  await assert.rejects(client.ai.history.list({}, new AbortController().signal), (e) => e.kind === "aborted" && !e.isOutage);
});

test("keepalive is passed through for deletes that must survive a closing page", async () => {
  const { client, calls } = harness([json(200, {})]);
  await client.ai.history.remove("x", true);
  assert.equal(calls[0].init.keepalive, true);
});

test("the CSV import is sent as multipart form data with a file part", async () => {
  const { client, calls } = harness([json(200, { inserted: 1, skipped_duplicates: 0, skipped_invalid: 0 })]);
  const result = await client.macros.data.importMealsCsv("date,name,calories,protein\n2026-11-01,a,1,1\n");
  assert.equal(result.inserted, 1);
  assert.ok(calls[0].init.body instanceof FormData);
  assert.equal(calls[0].init.headers["Content-Type"], undefined);   // the browser sets the boundary
  assert.equal(calls[0].init.body.get("file").name, "meals.csv");
});

test("a structured 409 keeps its code and warnings, and its message is shown", async () => {
  const detail = { code: "CONFIRM_NEEDED", message: "Món này đã được ghi 1 lần.", warnings: [{ code: "DUPLICATE", message: "Món này đã được ghi 1 lần." }] };
  const { client, calls } = harness([json(409, { detail })]);
  await assert.rejects(client.ai.recipes.logMeal("r1", { servings: 1 }), (e) =>
    e.status === 409 && e.message === "Món này đã được ghi 1 lần." && e.data.code === "CONFIRM_NEEDED" && e.data.warnings[0].code === "DUPLICATE");
  assert.equal(calls.length, 1); // a POST is never retried
});

test("meal plan and goal swaps call the right endpoints", async () => {
  const { client, calls } = harness([json(200, {})]);
  await client.ai.mealPlan.week("2026-11-12");
  await client.ai.mealPlan.add({ date: "2026-11-12", meal_type: "lunch", recipe_key: "url:x", servings: 1 });
  await client.ai.mealPlan.update("e/1", { servings: 2 });
  await client.ai.mealPlan.remove("e1");
  await client.ai.mealPlan.clearWeek("2026-11-10");
  await client.ai.mealPlan.generate({ start: "2026-11-10", meal_types: ["lunch"], overwrite: false });
  await client.ai.recipes.goalSwaps("r1");
  assert.deepEqual(calls.map((c) => c.init.method + " " + c.url), [
    "GET http://ai/api/me/meal-plan?start=2026-11-12",
    "POST http://ai/api/me/meal-plan/entries",
    "PATCH http://ai/api/me/meal-plan/entries/e%2F1",
    "DELETE http://ai/api/me/meal-plan/entries/e1",
    "DELETE http://ai/api/me/meal-plan?start=2026-11-10",
    "POST http://ai/api/me/meal-plan/generate",
    "GET http://ai/api/recipes/r1/goal-swaps"
  ]);
});
