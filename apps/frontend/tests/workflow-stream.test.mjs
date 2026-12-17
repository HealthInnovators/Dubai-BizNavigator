import assert from "node:assert/strict";
import fs from "node:fs";
import { stripTypeScriptTypes } from "node:module";
import test from "node:test";

// Execute the actual hook using Node's installed TS stripper. React state, schema
// validation and authenticated HTTP are controlled boundaries; no browser or network.
const source = fs.readFileSync(new URL("../hooks/useSseStream.ts", import.meta.url), "utf8");
const compiled = stripTypeScriptTypes(source, { mode: "strip" })
  .replace(/^import[^\n]+;\r?$/gm, "")
  .replace("export function useSseStream", "function useSseStream");

function harness(fetch, { autoBackoff = true } = {}) {
  const state = [];
  const cleanups = [];
  const timers = new Map();
  const delays = [];
  let timerId = 0;
  const setTimer = (fn, ms) => {
    const id = ++timerId;
    timers.set(id, { fn, ms });
    if (ms < 65_000) delays.push(ms);
    if (autoBackoff && ms < 65_000) queueMicrotask(() => {
      if (timers.delete(id)) fn();
    });
    return id;
  };
  const build = new Function("useCallback", "useRef", "useState", "authenticatedFetch", "StreamEventSchema", "useEffect", "setTimeout", "clearTimeout", `${compiled}\nreturn useSseStream();`);
  const hook = build(
    (fn) => fn,
    (value) => ({ current: value }),
    (value) => {
      const index = state.length;
      state.push(value);
      return [value, (next) => { state[index] = typeof next === "function" ? next(state[index]) : next; }];
    },
    fetch,
    { safeParse: (value) => ({ success: true, data: value }) },
    (effect) => { cleanups.push(effect()); },
    setTimer,
    (id) => timers.delete(id),
  );
  return { hook, state, delays, timers, unmount: () => cleanups.forEach((cleanup) => cleanup()) };
}

function frame(id, status = "running") {
  return `id: ${id}\nevent: agent_progress\ndata: ${JSON.stringify({ event_id: id, event_type: "agent_progress", job_id: id.split(":")[0], status, message: "Safe progress", timestamp: "2026-12-16T00:00:00Z", data: {} })}\n\n`;
}

function response(...chunks) {
  const last = chunks.join("").match(/"status":"(completed|failed|cancelled|awaiting_hitl)"[^]*$/)?.[1];
  if (last && chunks.at(-1) !== ": rotation\n\n" && !chunks.at(-1)?.includes('"status":"running"')) chunks.push(`: workflow-drained=${last}\n\n`);
  let index = 0;
  return { ok: true, status: 200, headers: new Headers({ "X-Workflow-Status": "running" }), body: { getReader: () => ({ read: async () => index < chunks.length
    ? { done: false, value: new TextEncoder().encode(chunks[index++]) }
    : { done: true } }) } };
}

test("same-job reconnect sends cursor and suppresses replay duplicates", async () => {
  const requests = [];
  const replies = [response(frame("job_a:1"), frame("job_a:2", "awaiting_hitl")), response(frame("job_a:2", "awaiting_hitl"), frame("job_a:3", "awaiting_hitl"))];
  const h = harness(async (path, init) => { requests.push({ path, init }); return replies.shift(); });
  await h.hook.startStream("job_a");
  await h.hook.startStream("job_a");
  assert.equal(requests[0].init.headers["Last-Event-ID"], undefined);
  assert.equal(requests[1].init.headers["Last-Event-ID"], "job_a:2");
  assert.deepEqual(h.state[0].map((event) => event.event_id), ["job_a:1", "job_a:2", "job_a:3"]);
});

test("switching jobs clears cursor and event scope", async () => {
  const requests = [];
  const replies = [response(frame("job_a:1", "awaiting_hitl")), response(frame("job_b:1", "awaiting_hitl"))];
  const h = harness(async (path, init) => { requests.push(init); return replies.shift(); });
  await h.hook.startStream("job_a");
  await h.hook.startStream("job_b");
  assert.equal(requests[1].headers["Last-Event-ID"], undefined);
  assert.deepEqual(h.state[0].map((event) => event.event_id), ["job_b:1"]);
});

test("split frames retain the last accepted cursor after malformed input", async () => {
  const requests = [];
  const full = frame("job_a:1");
  const replies = [response(full.slice(0, 17), full.slice(17), "data: invalid-json\n\n"), ...Array.from({ length: 4 }, () => ({ ok: false, status: 503 })), response(frame("job_a:2", "awaiting_hitl"))];
  const h = harness(async (path, init) => { requests.push(init); return replies.shift(); });
  await h.hook.startStream("job_a");
  assert.equal(typeof h.state[2], "string");
  await h.hook.startStream("job_a");
  assert.equal(requests.at(-1).headers["Last-Event-ID"], "job_a:1");
  assert.deepEqual(h.state[0].map((event) => event.event_id), ["job_a:1", "job_a:2"]);
});

test("stale aborted request cannot overwrite the current stream error state", async () => {
  let rejectFirst;
  let calls = 0;
  const delayed = new Promise((resolve, reject) => { rejectFirst = reject; });
  const h = harness(async () => ++calls === 1 ? delayed : response(frame("job_b:1", "awaiting_hitl")));
  const old = h.hook.startStream("job_a");
  await h.hook.startStream("job_b");
  rejectFirst(new Error("SYNTHETIC_STALE_NETWORK_ERROR"));
  await old;
  assert.equal(h.state[2], null);
  assert.deepEqual(h.state[0].map((event) => event.event_id), ["job_b:1"]);
});

test("network reconnect preserves cursor and never creates a workflow", async () => {
  const requests = [];
  const replies = [response(frame("job_a:1")), new Error("network"), response(frame("job_a:1"), frame("job_a:2", "completed"))];
  const h = harness(async (path, init) => {
    requests.push({ path, init });
    const next = replies.shift();
    if (next instanceof Error) throw next;
    return next;
  });
  await h.hook.startStream("job_a");
  assert.equal(requests.length, 3);
  assert.equal(requests[1].init.headers["Last-Event-ID"], "job_a:1");
  assert.deepEqual(h.delays, [500, 1000]);
  assert.ok(requests.every((request) => request.path === "/api/v1/workflows/jobs/job_a/stream"));
  assert.deepEqual(h.state[0].map((event) => event.event_id), ["job_a:1", "job_a:2"]);
  assert.equal(h.state[2], null);
});

test("retry exhaustion is bounded and does not mark the workflow failed", async () => {
  let count = 0;
  const h = harness(async () => { count++; throw new Error("SYNTHETIC_PRIVATE_RESPONSE"); });
  await h.hook.startStream("job_a");
  assert.equal(count, 5);
  assert.deepEqual(h.delays, [500, 1000, 2000, 4000]);
  assert.match(h.state[2], /Stream paused/);
  assert.ok(!h.state[2].includes("SYNTHETIC_PRIVATE_RESPONSE"));
  assert.deepEqual(h.state[0], []);
  assert.equal(h.state[1], false);
  assert.equal(h.timers.size, 0);
});

for (const status of [400, 401, 403, 404, 409, 410, 422]) {
  test(`HTTP ${status} is terminal for automatic retry`, async () => {
    let count = 0;
    const h = harness(async () => { count++; return { ok: false, status }; });
    await h.hook.startStream("job_a");
    assert.equal(count, 1);
    assert.deepEqual(h.delays, []);
    assert.match(h.state[2], /access or cursor/);
  });
}

for (const status of ["completed", "failed", "cancelled", "awaiting_hitl"]) {
  test(`${status} event stops automatic reconnect`, async () => {
    let count = 0;
    const h = harness(async () => { count++; return response(frame("job_a:1", status)); });
    await h.hook.startStream("job_a");
    assert.equal(count, 1);
    assert.equal(h.state[2], null);
  });
}

test("already-terminal empty replay uses verified drained marker", async () => {
  let count = 0;
  const h = harness(async () => {
    count++;
    const res = response();
    res.headers.set("X-Workflow-Status", "completed");
    res.body = response(": workflow-drained=completed\n\n").body;
    return res;
  });
  await h.hook.startStream("job_a");
  assert.equal(count, 1);
  assert.equal(h.state[2], null);
});

test("stop cancels pending backoff and retains accepted cursor", async () => {
  let count = 0;
  const h = harness(async () => { count++; throw new Error("network"); }, { autoBackoff: false });
  const run = h.hook.startStream("job_a");
  for (let i = 0; i < 10 && !h.delays.length; i++) await Promise.resolve();
  assert.deepEqual(h.delays, [500]);
  h.hook.stopStream();
  await run;
  assert.equal(count, 1);
  assert.equal(h.timers.size, 0);
  assert.equal(h.state[2], null);
});

test("unmount aborts an active connection and clears timers", async () => {
  let aborted = false;
  const h = harness(async (path, init) => new Promise((resolve, reject) => {
    init.signal.addEventListener("abort", () => { aborted = true; reject(new DOMException("aborted", "AbortError")); });
  }));
  const run = h.hook.startStream("job_a");
  h.unmount();
  await run;
  assert.equal(aborted, true);
  assert.equal(h.timers.size, 0);
});

test("explicit cursor reset never silently discards history", async () => {
  const requests = [];
  const h = harness(async (path, init) => { requests.push(init); return response(frame("job_a:1", "completed")); });
  await h.hook.startStream("job_a");
  await h.hook.startStream("job_a", { resetCursor: true });
  assert.equal(requests[1].headers["Last-Event-ID"], undefined);
  assert.equal(h.state[0].length, 1);
});

test("partial frame on connection rotation replays from last complete event", async () => {
  const requests = [];
  const incomplete = frame("job_a:2");
  const replies = [response(frame("job_a:1"), incomplete.slice(0, 40)), response(frame("job_a:2", "completed"))];
  const h = harness(async (path, init) => { requests.push(init); return replies.shift(); });
  await h.hook.startStream("job_a");
  assert.equal(requests[1].headers["Last-Event-ID"], "job_a:1");
  assert.deepEqual(h.state[0].map((event) => event.event_id), ["job_a:1", "job_a:2"]);
});

test("job switching during backoff prevents old retries", async () => {
  const requests = [];
  const h = harness(async (path) => {
    requests.push(path);
    if (path.includes("job_a")) throw new Error("network");
    return response(frame("job_b:1", "completed"));
  }, { autoBackoff: false });
  const old = h.hook.startStream("job_a");
  for (let i = 0; i < 10 && !h.delays.length; i++) await Promise.resolve();
  await h.hook.startStream("job_b");
  await old;
  assert.equal(requests.length, 2);
  assert.deepEqual(h.state[0].map((event) => event.event_id), ["job_b:1"]);
});

test("connection deadline aborts and retries without a new job", async () => {
  let count = 0;
  const h = harness(async (path, init) => {
    if (++count > 1) return response(frame("job_a:1", "completed"));
    return new Promise((resolve, reject) => init.signal.addEventListener("abort", () => reject(new DOMException("deadline", "AbortError"))));
  });
  const run = h.hook.startStream("job_a");
  const [id, timer] = [...h.timers].find(([, value]) => value.ms === 65_000);
  h.timers.delete(id);
  timer.fn();
  await run;
  assert.equal(count, 2);
  assert.equal(h.state[2], null);
  assert.equal(h.timers.size, 0);
});


test("historical approval pause does not truncate completed replay", async () => {
  const h = harness(async () => response(frame("job_a:1", "awaiting_hitl"), frame("job_a:2", "running"), frame("job_a:3", "completed")));
  await h.hook.startStream("job_a");
  assert.deepEqual(h.state[0].map((event) => event.event_id), ["job_a:1", "job_a:2", "job_a:3"]);
});


test("rotation after historical pause reconnects until journal is drained", async () => {
  const requests = [];
  const replies = [response(frame("job_a:1", "awaiting_hitl"), ": rotation\n\n"), response(frame("job_a:2", "completed"))];
  const h = harness(async (path, init) => { requests.push(init); return replies.shift(); });
  await h.hook.startStream("job_a");
  assert.equal(requests.length, 2);
  assert.equal(requests[1].headers["Last-Event-ID"], "job_a:1");
  assert.deepEqual(h.state[0].map((event) => event.event_id), ["job_a:1", "job_a:2"]);
  assert.equal(h.state[2], null);
});
