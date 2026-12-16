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

function harness(fetch) {
  const state = [];
  const build = new Function("useCallback", "useRef", "useState", "authenticatedFetch", "StreamEventSchema", `${compiled}\nreturn useSseStream();`);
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
  );
  return { hook, state };
}

function frame(id) {
  return `id: ${id}\nevent: agent_progress\ndata: ${JSON.stringify({ event_id: id, event_type: "agent_progress", job_id: id.split(":")[0], status: "running", message: "Safe progress", timestamp: "2026-12-16T00:00:00Z", data: {} })}\n\n`;
}

function response(...chunks) {
  let index = 0;
  return { ok: true, body: { getReader: () => ({ read: async () => index < chunks.length
    ? { done: false, value: new TextEncoder().encode(chunks[index++]) }
    : { done: true } }) } };
}

test("same-job reconnect sends cursor and suppresses replay duplicates", async () => {
  const requests = [];
  const replies = [response(frame("job_a:1"), frame("job_a:2")), response(frame("job_a:2"), frame("job_a:3"))];
  const h = harness(async (path, init) => { requests.push({ path, init }); return replies.shift(); });
  await h.hook.startStream("job_a");
  await h.hook.startStream("job_a");
  assert.equal(requests[0].init.headers["Last-Event-ID"], undefined);
  assert.equal(requests[1].init.headers["Last-Event-ID"], "job_a:2");
  assert.deepEqual(h.state[0].map((event) => event.event_id), ["job_a:1", "job_a:2", "job_a:3"]);
});

test("switching jobs clears cursor and event scope", async () => {
  const requests = [];
  const replies = [response(frame("job_a:1")), response(frame("job_b:1"))];
  const h = harness(async (path, init) => { requests.push(init); return replies.shift(); });
  await h.hook.startStream("job_a");
  await h.hook.startStream("job_b");
  assert.equal(requests[1].headers["Last-Event-ID"], undefined);
  assert.deepEqual(h.state[0].map((event) => event.event_id), ["job_b:1"]);
});

test("split frames retain the last accepted cursor after malformed input", async () => {
  const requests = [];
  const full = frame("job_a:1");
  const replies = [response(full.slice(0, 17), full.slice(17), "data: invalid-json\n\n"), response(frame("job_a:2"))];
  const h = harness(async (path, init) => { requests.push(init); return replies.shift(); });
  await h.hook.startStream("job_a");
  assert.equal(typeof h.state[2], "string");
  await h.hook.startStream("job_a");
  assert.equal(requests[1].headers["Last-Event-ID"], "job_a:1");
  assert.deepEqual(h.state[0].map((event) => event.event_id), ["job_a:1", "job_a:2"]);
});

test("stale aborted request cannot overwrite the current stream error state", async () => {
  let rejectFirst;
  let calls = 0;
  const delayed = new Promise((resolve, reject) => { rejectFirst = reject; });
  const h = harness(async () => ++calls === 1 ? delayed : response(frame("job_b:1")));
  const old = h.hook.startStream("job_a");
  await h.hook.startStream("job_b");
  rejectFirst(new Error("SYNTHETIC_STALE_NETWORK_ERROR"));
  await old;
  assert.equal(h.state[2], null);
  assert.deepEqual(h.state[0].map((event) => event.event_id), ["job_b:1"]);
});
