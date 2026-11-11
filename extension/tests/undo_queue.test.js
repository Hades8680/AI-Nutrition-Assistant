const test = require("node:test");
const assert = require("node:assert/strict");
const { create } = require("../src/shared/undo_queue.js");

// A manual clock: timers fire only when the test says so.
function harness(options) {
  const timers = new Map();
  let nextId = 1;
  let t = 0;
  const events = { changes: [], errors: [], committed: [] };
  const queue = create(Object.assign({
    delayMs: 8000,
    now: () => t,
    setTimer: (fn, ms) => { const id = nextId++; timers.set(id, { fn, at: t + ms }); return id; },
    clearTimer: (id) => { timers.delete(id); },
    onChange: (list) => events.changes.push(list.map((i) => i.id)),
    onError: (item, err) => events.errors.push([item.id, err.message]),
    onCommitted: (id) => events.committed.push(id)
  }, options));
  const advance = async (ms) => {
    t += ms;
    for (const [id, tm] of [...timers]) {
      if (tm.at <= t) { timers.delete(id); tm.fn(); }
    }
    await new Promise((r) => setImmediate(r));
  };
  return { queue, events, advance, timers: () => timers.size };
}

test("nothing is sent until the delay has passed", async () => {
  const h = harness();
  let sent = 0;
  h.queue.enqueue({ id: "a", label: "Món A", commit: async () => { sent++; } });
  await h.advance(7999);
  assert.equal(sent, 0);
  assert.deepEqual(h.queue.pending().map((p) => p.id), ["a"]);
  await h.advance(1);
  assert.equal(sent, 1);
  assert.deepEqual(h.queue.pending(), []);
  assert.deepEqual(h.events.committed, ["a"]);
});

test("undo inside the window means the request is never made", async () => {
  const h = harness();
  let sent = 0;
  h.queue.enqueue({ id: "a", commit: async () => { sent++; } });
  await h.advance(3000);
  assert.equal(h.queue.undo("a"), true);
  await h.advance(60_000);
  assert.equal(sent, 0);
  assert.equal(h.timers(), 0);
});

test("undo after the request went out is refused, so the UI can say it is too late", async () => {
  const h = harness();
  h.queue.enqueue({ id: "a", commit: async () => {} });
  await h.advance(8000);
  assert.equal(h.queue.undo("a"), false);
});

test("the same id cannot be queued twice", () => {
  const h = harness();
  assert.equal(h.queue.enqueue({ id: "a", commit: async () => {} }), true);
  assert.equal(h.queue.enqueue({ id: "a", commit: async () => {} }), false);
  assert.equal(h.queue.pending().length, 1);
});

test("several deletes are independent", async () => {
  const h = harness();
  const sent = [];
  h.queue.enqueue({ id: "a", commit: async () => { sent.push("a"); } });
  await h.advance(4000);
  h.queue.enqueue({ id: "b", commit: async () => { sent.push("b"); } });
  h.queue.enqueue({ id: "c", commit: async () => { sent.push("c"); } });
  h.queue.undo("c");
  await h.advance(4000);
  assert.deepEqual(sent, ["a"]);
  await h.advance(4000);
  assert.deepEqual(sent, ["a", "b"]);
});

test("a failed request is reported so the row can come back", async () => {
  const h = harness();
  h.queue.enqueue({ id: "a", label: "Món A", commit: async () => { throw new Error("mạng lỗi"); } });
  await h.advance(8000);
  assert.deepEqual(h.events.errors, [["a", "mạng lỗi"]]);
  assert.deepEqual(h.events.committed, []);
});

test("flush sends everything waiting at once (page closing) and returns how many", async () => {
  const h = harness();
  const sent = [];
  h.queue.enqueue({ id: "a", commit: async () => { sent.push("a"); } });
  h.queue.enqueue({ id: "b", commit: async () => { sent.push("b"); } });
  assert.equal(await h.queue.flush(), 2);
  assert.deepEqual(sent.sort(), ["a", "b"]);
  assert.equal(h.timers(), 0);
  assert.equal(await h.queue.flush(), 0);
  await h.advance(60_000);
  assert.deepEqual(sent.sort(), ["a", "b"]);              // the cancelled timers did not send them again
});

test("a failure during flush is reported, not thrown", async () => {
  const h = harness();
  h.queue.enqueue({ id: "a", commit: async () => { throw new Error("x"); } });
  await h.queue.flush();
  assert.equal(h.events.errors.length, 1);
});

test("onChange reports the waiting list every time it changes", async () => {
  const h = harness();
  h.queue.enqueue({ id: "a", commit: async () => {} });
  h.queue.enqueue({ id: "b", commit: async () => {} });
  h.queue.undo("a");
  await h.advance(8000);
  assert.deepEqual(h.events.changes, [["a"], ["a", "b"], ["b"], []]);
});

test("pending entries say when they expire, for a countdown", () => {
  const h = harness({ delayMs: 5000 });
  h.queue.enqueue({ id: "a", label: "Món A", commit: async () => {} });
  assert.deepEqual(h.queue.pending(), [{ id: "a", label: "Món A", expiresAt: 5000 }]);
});

test("a delete can be queued again after it was undone", async () => {
  const h = harness();
  let sent = 0;
  h.queue.enqueue({ id: "a", commit: async () => { sent++; } });
  h.queue.undo("a");
  assert.equal(h.queue.enqueue({ id: "a", commit: async () => { sent++; } }), true);
  await h.advance(8000);
  assert.equal(sent, 1);
});
