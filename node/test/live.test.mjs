// Live tests against https://api.compsapi.com. Skipped unless COMPSAPI_TEST_KEY is set.
// Use an INTERNAL test key only, never a customer's key (usage is logged per key). About 9 requests per run.
import { test } from "node:test";
import assert from "node:assert/strict";
import { CompsAPI, AuthenticationError, BadRequestError } from "../dist/esm/index.js";

const KEY = process.env.COMPSAPI_TEST_KEY;
const BASE = process.env.COMPSAPI_TEST_BASE_URL ?? "https://api.compsapi.com";
const skip = KEY ? false : "COMPSAPI_TEST_KEY not set";
const c = new CompsAPI({ apiKey: KEY, baseUrl: BASE, userAgent: "compsapi-sdk-livetest" });
const pace = () => new Promise((r) => setTimeout(r, 1500));

test("health and sources", { skip }, async () => {
  assert.equal((await c.health()).ok, true);
  assert.ok((await c.sources()).sources.includes("ebay"));
  await pace();
});

test("usage", { skip }, async () => {
  const u = await c.usage();
  assert.equal(u.ok, true);
  assert.ok(u.day_utc);
  await pace();
});

test("sold shape", { skip }, async () => {
  const res = await c.sold({ q: "nintendo switch oled", days: 30, size: 10, stats: true });
  assert.equal(res.ok, true);
  assert.equal(typeof res.next_page, "boolean");
  assert.ok(res.items.length > 0);
  for (const f of ["item_id", "title", "last_sold", "price", "url"]) assert.ok(f in res.items[0], f);
  assert.equal(typeof res.stats?.median, "number");
  await pace();
});

test("two pages", { skip }, async () => {
  const items = await c.soldAll({ q: "lego millennium falcon 75192", days: 90, size: 10 }, { maxPages: 2 });
  assert.ok(items.length >= 10);
  assert.equal(new Set(items.map((i) => i.item_id)).size, items.length);
  await pace();
});

test("comps for a card", { skip }, async () => {
  const res = await c.comps({ q: "umbreon vmax 215/203", grader: "PSA", grade: 10 });
  assert.equal(res.ok, true);
  assert.equal(typeof res.stats?.median, "number");
  assert.ok(res.items.every((i) => i.card));
  await pace();
});

test("active", { skip }, async () => {
  const res = await c.active({ q: "kitchenaid mixer", sort: "price_asc", condition: "used", per_page: 10 });
  assert.equal(res.ok, true);
  assert.equal(typeof res.total_active, "number");
  await pace();
});

test("bad key is 401", { skip }, async () => {
  const bad = new CompsAPI({ apiKey: "sk_live_not_a_real_key", baseUrl: BASE, maxRetries: 0 });
  await assert.rejects(bad.usage(), AuthenticationError);
  await pace();
});

test("missing q is 400", { skip }, async () => {
  await assert.rejects(c.request("/v1/sold", { days: 30 }), BadRequestError);
});
