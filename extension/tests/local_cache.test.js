const test = require("node:test");
const assert = require("node:assert/strict");
const { create, describeAge, byteLength } = require("../src/shared/local_cache.js");

function fakeStorage(initial) {
  const data = Object.assign({}, initial);
  return {
    data,
    get: async (keys) => {
      if (keys == null) return JSON.parse(JSON.stringify(data));
      const list = Array.isArray(keys) ? keys : [keys];
      const out = {};
      list.forEach((k) => { if (k in data) out[k] = JSON.parse(JSON.stringify(data[k])); });
      return out;
    },
    set: async (obj) => { Object.assign(data, JSON.parse(JSON.stringify(obj))); },
    remove: async (keys) => { (Array.isArray(keys) ? keys : [keys]).forEach((k) => { delete data[k]; }); }
  };
}

function cacheWith(opts) {
  const storage = fakeStorage(opts && opts.initial);
  let t = 1000;
  const cache = create({ storage, now: () => t, maxBytes: (opts && opts.maxBytes) || 2000 });
  return { cache, storage, tick: (ms) => { t += ms; } };
}

test("what is put can be read back with the time it was saved", async () => {
  const { cache } = cacheWith();
  assert.equal(await cache.put("profile", { age: 30 }), true);
  assert.deepEqual(await cache.get("profile"), { value: { age: 30 }, savedAt: 1000 });
});

test("a missing entry reads as null", async () => {
  assert.equal(await cacheWith().cache.get("nothing"), null);
});

test("entries live under the dc: prefix and nothing else is touched", async () => {
  const { cache, storage } = cacheWith({ initial: { jwt_token: "keep-me", saved_accounts: [] } });
  await cache.put("profile", 1);
  assert.ok("dc:profile" in storage.data);
  await cache.clear();
  assert.deepEqual(Object.keys(storage.data).sort(), ["jwt_token", "saved_accounts"]);
});

test("an entry from another schema version or in a broken shape reads as absent", async () => {
  const { cache } = cacheWith({ initial: {
    "dc:old": { v: 0, savedAt: 1, value: "x" },
    "dc:junk": "not an object",
    "dc:partial": { v: 1, value: "no time" }
  } });
  for (const name of ["old", "junk", "partial"]) assert.equal(await cache.get(name), null, name);
});

test("a value too big for the budget is refused and leaves the old copy alone", async () => {
  const { cache } = cacheWith({ maxBytes: 300 });
  await cache.put("profile", { small: true });
  assert.equal(await cache.put("profile", { big: "x".repeat(1000) }), false);
  assert.deepEqual((await cache.get("profile")).value, { small: true });
});

test("trim shrinks a list until it fits", async () => {
  const { cache } = cacheWith({ maxBytes: 600 });
  const list = Array.from({ length: 100 }, (_, i) => ({ id: i, name: "món số " + i }));
  const ok = await cache.put("history", list, { trim: (v) => v.slice(0, Math.floor(v.length / 2)) });
  assert.equal(ok, true);
  const stored = (await cache.get("history")).value;
  assert.ok(stored.length > 0 && stored.length < 100);
  assert.deepEqual(stored[0], list[0]);                        // the head (newest) is what survives
});

test("past the budget the OLDEST entries go first, never the one just written", async () => {
  const { cache, tick } = cacheWith({ maxBytes: 700 });
  await cache.put("a", "x".repeat(250)); tick(10);
  await cache.put("b", "x".repeat(250)); tick(10);
  await cache.put("c", "x".repeat(250));
  assert.equal(await cache.get("a"), null);
  assert.ok(await cache.get("b"));
  assert.ok(await cache.get("c"));
  assert.ok((await cache.usage()).totalBytes <= 700);
});

test("usage lists each entry with its size", async () => {
  const { cache } = cacheWith();
  await cache.put("profile", { a: 1 });
  await cache.put("history", [1, 2, 3]);
  const u = await cache.usage();
  assert.deepEqual(u.entries.map((e) => e.name).sort(), ["history", "profile"]);
  assert.ok(u.entries.every((e) => e.bytes > 0) && u.totalBytes === u.entries.reduce((s, e) => s + e.bytes, 0));
});

test("clear removes every cached entry and says how many", async () => {
  const { cache } = cacheWith();
  await cache.put("a", 1);
  await cache.put("b", 2);
  assert.equal(await cache.clear(), 2);
  assert.equal(await cache.get("a"), null);
  assert.equal(await cache.clear(), 0);
});

test("size is counted in bytes, not characters", () => {
  assert.equal(byteLength("abc"), 3);
  assert.equal(byteLength("ớ"), 3);                         // one letter, three bytes
});

test("ages are described in Vietnamese", () => {
  const now = 10_000_000;
  assert.equal(describeAge(now - 5_000, now), "vừa xong");
  assert.equal(describeAge(now - 5 * 60_000, now), "5 phút trước");
  assert.equal(describeAge(now - 3 * 3600_000, now), "3 giờ trước");
  assert.equal(describeAge(now - 2 * 86400_000, now), "2 ngày trước");
  assert.equal(describeAge(now + 5_000, now), "vừa xong");   // a clock slightly behind is not "in the future"
});

// ------------------------------------------------------------ owner (account switch)

function jwtFor(sub) {
  const b64 = (o) => Buffer.from(JSON.stringify(o)).toString("base64").replace(/=+$/, "").replace(/\+/g, "-").replace(/\//g, "_");
  return b64({ alg: "HS256", typ: "JWT" }) + "." + b64({ sub: String(sub), exp: 9999999999 }) + ".signature";
}

test("ownerFromToken reads the user id from a JWT and is null for anything else", () => {
  const { ownerFromToken } = require("../src/shared/local_cache.js");
  assert.equal(ownerFromToken(jwtFor(42)), "42");
  assert.equal(ownerFromToken("not-a-jwt"), null);
  assert.equal(ownerFromToken(""), null);
  assert.equal(ownerFromToken(null), null);
});

test("a copy saved for one account is gone when another account claims the cache", async () => {
  const { cache } = cacheWith({ maxBytes: 100000 });
  await cache.claim("1");
  await cache.put("dietary", { allergies: ["tôm"] });
  assert.equal(await cache.claim("1"), false, "same account keeps its copy");
  assert.notEqual(await cache.get("dietary"), null);
  assert.equal(await cache.claim("2"), true);
  assert.equal(await cache.get("dietary"), null, "account 2 must not see account 1's allergies");
});

test("an unknown owner drops the cache instead of trusting it", async () => {
  const { cache } = cacheWith({ maxBytes: 100000 });
  await cache.claim("1");
  await cache.put("dietary", { allergies: ["tôm"] });
  assert.equal(await cache.claim(null), true);
  assert.equal(await cache.get("dietary"), null);
});

test("a cache from before owners existed is dropped on first claim", async () => {
  const { cache } = cacheWith({ maxBytes: 100000 });
  await cache.put("dietary", { allergies: ["tôm"] });
  await cache.claim("2");
  assert.equal(await cache.get("dietary"), null);
});
