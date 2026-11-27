# compsapi: eBay sold listings API client for Node and TypeScript

eBay sold listings API client for Node and TypeScript: real sold prices, price stats and live listings with up to 3 years of history, accepted Best Offer prices, and 12 more marketplaces (StockX, GOAT, TCGplayer, Reverb, Mercari, Poshmark and others) on the same key. Zero dependencies, typed, ESM and CommonJS.

[Docs](https://compsapi.com/docs) · [OpenAPI](https://api.compsapi.com/openapi.json) · [Pricing](https://compsapi.com/pricing) · [Get a free key](https://compsapi.com)

```bash
npm install compsapi
```

Node 18 or newer (uses the built in `fetch`). The free plan is 100 requests a month with no card.

```bash
export COMPSAPI_API_KEY=sk_live_...
```

## Quickstart

```ts
import { CompsAPI } from "compsapi";

const client = new CompsAPI(); // reads COMPSAPI_API_KEY, or new CompsAPI({ apiKey: "sk_live_..." })

const res = await client.sold({ q: "nintendo switch oled", days: 30, condition: "used", stats: true });
console.log(res.stats?.median, "median from", res.stats?.used_for_stats, "sales");
for (const item of res.items.slice(0, 5)) {
  console.log(item.last_sold, item.price, item.title);
}
```

CommonJS works too: `const { CompsAPI } = require("compsapi");`

## Comps for a card in one call

`/v1/comps` returns price stats over every matching sale in the window plus the 10 newest sales, with junk listings (lots, mystery packs, replicas) left out by default.

```ts
const psa10 = await client.comps({ q: "umbreon vmax 215/203", grader: "PSA", grade: 10 });
const raw = await client.comps({ q: "umbreon vmax 215/203", graded: false });
console.log(psa10.stats?.median, raw.stats?.median);
```

## Every sale across pages

`iterSold` walks pages in order until `next_page` is false. Each page is one request, so set `maxPages`.

```ts
for await (const item of client.iterSold({ q: "omega speedmaster", days: 365 }, { maxPages: 5 })) {
  console.log(item.item_id, item.price);
}

const items = await client.soldAll({ q: "lego 75192", days: 90 }, { maxPages: 3 });
```

Pages per search depend on the plan (free 10, Starter 25, Growth and up 200). For deep history a fixed window is faster than a long page walk:

```ts
const q3 = await client.soldAll(
  { q: "rolex submariner 126610", start: "2025-07-01", end: "2025-09-30" },
  { maxPages: 10 },
);
```

## Accepted Best Offer prices

```ts
await client.sold({ q: "omega speedmaster", days: 30, best_offer: true });     // adds best_offer to each row
await client.sold({ q: "omega speedmaster", days: 30, best_offer: "only" });   // accepted offers only
const checked = await client.sold({ q: "omega speedmaster", days: 30, best_offer: "verify" });
checked.items.forEach((i) => console.log(i.price, i.best_offer_confidence, i.asking_price));
```

`price` is what the buyer paid, so an accepted offer shows the offer price, never the asking price.

## Live listings

```ts
const live = await client.active({ q: "kitchenaid mixer", sort: "price_asc", condition: "used", per_page: 50 });
console.log(live.total_active, "listed now");

for await (const l of client.iterActive({ q: "air jordan 1 chicago", source: "poshmark" }, { maxPages: 2 })) {
  console.log(l.price, l.url);
}
```

## Other marketplaces

Pass `source` to read StockX, GOAT, TCGplayer, Reverb, Grailed, Poshmark, Mercari, Vinted, Goldin, Fanatics Collect, MySlabs, Pristine, PSA auction prices, or `all`:

```ts
await client.sold({ q: "jordan 4 black cat", source: "stockx", item_size: "10", days: 90 });
await client.comps({ q: "fender stratocaster american professional ii", source: "reverb" });
(await client.sources()).sources;
```

## PSA population and certs

```ts
const { results } = await client.lookup({ q: "2018 panini prizm luka doncic 280" });
const pop = await client.population({ spec: results[0].spec_id });
console.log(pop.total_graded, pop.gem_rate);
const cert = await client.cert({ cert: "<PSA cert number>", recent: 5 });
```

## Coming from findCompletedItems

eBay's Finding API (`findCompletedItems`) is gone. The same request with this client:

| findCompletedItems | compsapi |
|---|---|
| `keywords` | `q` |
| `itemFilter SoldItemsOnly=true` | always on: `/v1/sold` returns sales only |
| `itemFilter Condition` | `condition: "new"` (also `open_box`, `refurbished`, `used`, `parts`, or an array) |
| `itemFilter EndTimeFrom` / `EndTimeTo` | `start` / `end` (YYYY-MM-DD or a Date) or `days` |
| `itemFilter MinPrice` / `MaxPrice` | `min_price` / `max_price` |
| `categoryId` | `category` |
| `GLOBAL-ID` (EBAY-GB, EBAY-DE ...) | `site: "UK"`, `"DE"`, `"FR"`, `"IT"`, `"ES"`, `"CA"`, `"AU"` |
| `paginationInput.entriesPerPage` / `pageNumber` | `size` (10 to 240) / `page`, or `iterSold()` |
| `sellingStatus.currentPrice` | `price` (USD, what the buyer paid) |
| `listingInfo.endTime` | `last_sold` |
| `sellingStatus.bidCount` | `bids` |
| `galleryURL` / `viewItemURL` | `image` / `url` |

## Errors and limits

```ts
import { CompsAPIError, QuotaExceededError, RateLimitError } from "compsapi";

try {
  await client.sold({ q: "charizard" });
} catch (e) {
  if (e instanceof QuotaExceededError) { /* monthly quota used, resets with the UTC month */ }
  else if (e instanceof RateLimitError) console.log("retry in", e.retryAfter, "s");
  else if (e instanceof CompsAPIError) console.log(e.status, e.message);
  else throw e;
}
```

| Class | When |
|---|---|
| `BadRequestError` | 400: missing or invalid parameter, page past the plan limit, search too broad |
| `AuthenticationError` | 401: missing or wrong key |
| `PermissionDeniedError` | 403: key expired |
| `RateLimitError` / `QuotaExceededError` | 429: per minute rate (retried for you, honouring `Retry-After`) / monthly quota |
| `ServerError` | 5xx (retried for you) |

Failed searches do not count against your quota. `client.usage()` is free; `client.lastRateLimit` holds the rate headers of the last response.

Keep the key on your server. Do not ship it in a browser or mobile bundle.

## Options

```ts
new CompsAPI({
  apiKey,          // default process.env.COMPSAPI_API_KEY
  baseUrl,         // default https://api.compsapi.com
  timeoutMs,       // default 90000
  maxRetries,      // default 2 (429 rate, 5xx, network)
  fetch,           // custom fetch
  userAgent,       // prepended to the User-Agent
});
```

Parameter names match the [API reference](https://compsapi.com/docs) exactly. Arrays are sent comma separated (`grade: [9, 10]`), booleans become the API's switches (`stats: true`), Dates become `YYYY-MM-DD`. For a parameter newer than this package, call `client.request("/v1/sold", { q, new_param: 1 })`.

## Links

- API reference: https://compsapi.com/docs
- OpenAPI 1.11.0: https://api.compsapi.com/openapi.json
- Python client: `pip install compsapi`
- MCP server for AI agents: https://compsapi.com/docs#mcp

MIT licensed.
