// Offline tests with a fake fetch: encoding, paging, errors, retries, CJS + ESM entry points.
import { test } from "node:test";
import assert from "node:assert/strict";
import { createRequire } from "node:module";
import {
  CompsAPI, toQuery, AuthenticationError, BadRequestError, QuotaExceededError, RateLimitError, ServerError,
} from "../dist/esm/index.js";

function fakeFetch(responses) {
  const calls = [];
  const fn = async (url, init) => {
    calls.push({ url: new URL(url), headers: init.headers });
    const r = responses.shift();
    return new Response(typeof r.body === "string" ? r.body : JSON.stringify(r.body), {
      status: r.status ?? 200,
      headers: r.headers ?? {},
    });
  };
  fn.calls = calls;
  return fn;
}
const page = (n, ids, next, extra = {}) => ({
  body: { ok: true, page: n, next_page: next, items: ids.map((id) => ({ item_id: id, title: id, last_sold: "2026-11-01T00:00:00Z", price: 1 })), ...extra },
});
const client = (responses, opts = {}) => {
  const f = fakeFetch(responses);
  return { c: new CompsAPI({ apiKey: "sk_test", fetch: f, ...opts }), f };
};

test("query encoding", () => {
  const qs = toQuery({
    q: "charizard 4/102", grader: ["PSA", "BGS"], grade: [9, 10], graded: true, first_edition: false,
    stats: true, best_offer: true, cards: false, kids: false, start: new Date("2025-01-01T00:00:00Z"), min_price: undefined,
  });
  assert.equal(qs.toString(), new URLSearchParams({
    q: "charizard 4/102", grader: "PSA,BGS", grade: "9,10", graded: "true", first_edition: "false",
    stats: "1", best_offer: "1", kids: "0", start: "2025-01-01",
  }).toString());
  assert.equal(toQuery({ best_offer: "verify" }).get("best_offer"), "verify");
});

test("sends key, user agent and path", async () => {
  const { c, f } = client([page(1, ["a"], false)]);
  await c.sold({ q: "lego 75192", days: 30 });
  assert.equal(f.calls[0].url.pathname, "/v1/sold");
  assert.equal(f.calls[0].url.searchParams.get("days"), "30");
  assert.equal(f.calls[0].headers["X-API-Key"], "sk_test");
  assert.match(f.calls[0].headers["User-Agent"], /^compsapi-node\//);
});

test("q or product_id required", async () => {
  const { c } = client([page(1, [], false)]);
  assert.throws(() => c.sold({}), TypeError);
  await c.sold({ source: "stockx", product_id: ["a", "b"] });
});

test("iterSold walks pages in order and dedupes", async () => {
  const { c, f } = client([page(1, ["a", "b"], true), page(2, ["b", "c"], true), page(3, ["d"], false)]);
  const ids = [];
  for await (const item of c.iterSold({ q: "x" })) ids.push(item.item_id);
  assert.deepEqual(ids, ["a", "b", "c", "d"]);
  assert.deepEqual(f.calls.map((x) => x.url.searchParams.get("page")), ["1", "2", "3"]);
});

test("soldAll respects maxPages and maxItems", async () => {
  const { c, f } = client([page(1, ["a", "b"], true), page(2, ["c"], true)]);
  assert.equal((await c.soldAll({ q: "x" }, { maxPages: 2 })).length, 3);
  assert.equal(f.calls.length, 2);
  const { c: c2 } = client([page(1, ["a", "b", "c"], true)]);
  assert.equal((await c2.soldAll({ q: "x" }, { maxItems: 2 })).length, 2);
});

test("follows deepen.next_page with match=strict", async () => {
  const { c, f } = client([page(1, ["a"], true, { upstream_pages_read: 3, deepen: { next_page: 4 } }), page(4, ["b"], false)]);
  await c.soldAll({ q: "iphone 13 pro", match: "strict" });
  assert.deepEqual(f.calls.map((x) => x.url.searchParams.get("page")), ["1", "4"]);
});

test("iterActive follows next_cursor", async () => {
  const { c, f } = client([
    { body: { ok: true, items: [{ item_id: "1" }], next_page: true, next_cursor: "abc" } },
    { body: { ok: true, items: [{ item_id: "2" }], next_page: false, next_cursor: null } },
  ]);
  const ids = [];
  for await (const it of c.iterActive({ q: "jordan 1", source: "poshmark" })) ids.push(it.item_id);
  assert.deepEqual(ids, ["1", "2"]);
  assert.equal(f.calls[1].url.searchParams.get("cursor"), "abc");
  assert.equal(f.calls[1].url.searchParams.get("page"), null);
});

test("errors map to classes", async () => {
  let { c } = client([{ status: 401, body: { ok: false, error: "bad key" } }]);
  await assert.rejects(c.usage(), AuthenticationError);
  ({ c } = client([{ status: 400, body: { ok: false, error: "page limit" } }]));
  await assert.rejects(c.sold({ q: "x", page: 11 }), BadRequestError);
});

test("quota is not retried, rate limit is", async () => {
  let { c, f } = client([{ status: 429, body: { ok: false, error: "quota_reached" } }]);
  await assert.rejects(c.sold({ q: "x" }), QuotaExceededError);
  assert.equal(f.calls.length, 1);
  ({ c, f } = client([{ status: 429, body: { ok: false, error: "slow down" }, headers: { "Retry-After": "0" } }, page(1, ["a"], false)]));
  assert.equal((await c.sold({ q: "x" })).items[0].item_id, "a");
  ({ c } = client([{ status: 429, body: { ok: false, error: "slow down" }, headers: { "Retry-After": "0" } }], { maxRetries: 0 }));
  await assert.rejects(c.sold({ q: "x" }), (e) => e instanceof RateLimitError && e.retryAfter === 0);
});

test("5xx retried then thrown, non JSON body handled", async () => {
  const { c, f } = client([{ status: 503, body: "<html>busy</html>", headers: { "Retry-After": "0" } }, { status: 503, body: { ok: false, error: "busy" }, headers: { "Retry-After": "0" } }], { maxRetries: 1 });
  await assert.rejects(c.sold({ q: "x" }), ServerError);
  assert.equal(f.calls.length, 2);
});

test("missing key fails before any request, health needs none", async () => {
  const saved = process.env.COMPSAPI_API_KEY;
  delete process.env.COMPSAPI_API_KEY;
  const f = fakeFetch([{ body: { ok: true } }]);
  const c = new CompsAPI({ fetch: f });
  await assert.rejects(c.sold({ q: "x" }), AuthenticationError);
  assert.equal(f.calls.length, 0);
  assert.deepEqual(await c.health(), { ok: true });
  if (saved !== undefined) process.env.COMPSAPI_API_KEY = saved;
});

test("rate limit headers kept", async () => {
  const { c } = client([{ body: { ok: true }, headers: { "X-RateLimit-Limit": "120", "X-RateLimit-Remaining": "7", "X-Quota-Used": "9" } }]);
  await c.usage();
  assert.deepEqual(c.lastRateLimit, { limit: 120, remaining: 7, quotaUsed: 9 });
});

test("CommonJS entry works", () => {
  const require = createRequire(import.meta.url);
  const cjs = require("../dist/cjs/index.js");
  assert.equal(typeof cjs.CompsAPI, "function");
  assert.equal(cjs.default, cjs.CompsAPI);
});
