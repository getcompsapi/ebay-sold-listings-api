# compsapi: eBay sold listings API client for Python

eBay sold listings API client for Python: real sold prices, price stats and live listings as JSON or a pandas DataFrame, with up to 3 years of history, accepted Best Offer prices, and 12 more marketplaces (StockX, GOAT, TCGplayer, Reverb, Mercari, Poshmark and others) on the same key.

[Docs](https://compsapi.com/docs) · [OpenAPI](https://api.compsapi.com/openapi.json) · [Pricing](https://compsapi.com/pricing) · [Get a free key](https://compsapi.com)

```bash
pip install compsapi            # requests only
pip install "compsapi[pandas]"  # adds DataFrame output
```

The free plan is 100 requests a month with no card. Set your key once:

```bash
export COMPSAPI_API_KEY=sk_live_...
```

## Quickstart

```python
from compsapi import CompsAPI

client = CompsAPI()  # reads COMPSAPI_API_KEY, or CompsAPI("sk_live_...")

# Sold listings, newest sale first
res = client.sold("nintendo switch oled", days=30, condition="used", stats=True)
print(res["stats"]["median"], "median from", res["stats"]["used_for_stats"], "sales")
for item in res["items"][:5]:
    print(item["last_sold"], item["price"], item["title"])
```

## Comps for a card in one call

`/v1/comps` returns price stats over every matching sale in the window plus the 10 newest sales, with junk listings (lots, mystery packs, replicas) left out by default.

```python
res = client.comps("umbreon vmax 215/203", grader="PSA", grade=10)
s = res["stats"]
print(f"PSA 10 median ${s['median']:,.2f} (p25 {s['p25']}, p75 {s['p75']}, n={s['used_for_stats']})")

raw = client.comps("umbreon vmax 215/203", graded=False)   # the raw card market
```

## Every sale across pages

`iter_sold` walks pages in order until `next_page` is false. Each page is one request, so set `max_pages`.

```python
for item in client.iter_sold("omega speedmaster", days=365, max_pages=5):
    print(item["item_id"], item["price"])

items = client.sold_all("lego 75192", days=90, max_pages=3)
```

Pages per search depend on the plan (free 10, Starter 25, Growth and up 200). For deep history a fixed window is faster than a long page walk:

```python
from datetime import date

q3 = client.sold_all("rolex submariner 126610", start=date(2025, 7, 1), end=date(2025, 9, 30), max_pages=10)
```

## pandas

```python
df = client.sold_df("canon eos r5", days=90, max_pages=2)       # one row per sale
df.set_index("last_sold").resample("W")["price"].median()     # weekly median

from compsapi import to_dataframe
df = to_dataframe(client.sold("umbreon vmax 215/203", grader="PSA", grade=9))  # nested card.* -> card_*
```

`last_sold` comes back as a UTC datetime column; nested objects are flattened (`card_grade`, `signals_days_on_market`).

## Accepted Best Offer prices

```python
res = client.sold("omega speedmaster", days=30, best_offer=True)       # adds best_offer to each row
offers = client.sold("omega speedmaster", days=30, best_offer="only")  # accepted offers only
checked = client.sold("omega speedmaster", days=30, best_offer="verify")
for i in checked["items"]:
    print(i["price"], i.get("best_offer_confidence"), i.get("asking_price"))
```

`price` is what the buyer paid, so an accepted offer shows the offer price, never the asking price.

## Live listings

```python
live = client.active("kitchenaid mixer", sort="price_asc", condition="used", per_page=50)
print(live["total_active"], "listed now")

for listing in client.iter_active("air jordan 1 chicago", source="poshmark", max_pages=2):
    print(listing["price"], listing["url"])
```

## Other marketplaces

Pass `source=` to read StockX, GOAT, TCGplayer, Reverb, Grailed, Poshmark, Mercari, Vinted, Goldin, Fanatics Collect, MySlabs, Pristine, PSA auction prices, or `all`:

```python
client.sold("jordan 4 black cat", source="stockx", item_size="10", days=90)
client.comps("fender stratocaster american professional ii", source="reverb")
client.sources()["sources"]
```

## PSA population and certs

```python
spec = client.lookup("2018 panini prizm luka doncic 280")["results"][0]["spec_id"]
pop = client.population(spec=spec)
print(pop["total_graded"], pop["gem_rate"])
cert = client.cert("<PSA cert number>", recent=5)   # the number on the slab label
print(cert["found"], cert.get("grade"))
```

## Coming from findCompletedItems

eBay's Finding API (`findCompletedItems`) is gone. The same request with this client:

| findCompletedItems | compsapi |
|---|---|
| `keywords` | `q` |
| `itemFilter SoldItemsOnly=true` | always on: `/v1/sold` returns sales only |
| `itemFilter Condition` | `condition="new"` (also `open_box`, `refurbished`, `used`, `parts`, comma list) |
| `itemFilter EndTimeFrom` / `EndTimeTo` | `start` / `end` (YYYY-MM-DD) or `days` |
| `itemFilter MinPrice` / `MaxPrice` | `min_price` / `max_price` |
| `categoryId` | `category` |
| `GLOBAL-ID` (EBAY-GB, EBAY-DE ...) | `site="UK"`, `"DE"`, `"FR"`, `"IT"`, `"ES"`, `"CA"`, `"AU"` |
| `paginationInput.entriesPerPage` / `pageNumber` | `size` (10 to 240) / `page`, or `iter_sold()` |
| `sellingStatus.currentPrice` | `price` (USD, what the buyer paid) |
| `listingInfo.endTime` | `last_sold` |
| `sellingStatus.bidCount` | `bids` |
| `galleryURL` / `viewItemURL` | `image` / `url` |

## Errors and limits

```python
from compsapi import CompsAPIError, QuotaExceededError, RateLimitError

try:
    client.sold("charizard")
except QuotaExceededError:
    ...  # monthly quota used; resets with the UTC month
except RateLimitError as e:
    print("retry in", e.retry_after)
except CompsAPIError as e:
    print(e.status, e.message)
```

| Class | When |
|---|---|
| `BadRequestError` | 400: missing or invalid parameter, page past the plan limit, search too broad |
| `AuthenticationError` | 401: missing or wrong key |
| `PermissionDeniedError` | 403: key expired |
| `RateLimitError` / `QuotaExceededError` | 429: per minute rate (retried for you, honouring `Retry-After`) / monthly quota |
| `ServerError` | 5xx (retried for you) |

Failed searches do not count against your quota. `client.usage()` is free and shows today's use and your caps; `client.last_rate_limit` holds the rate headers of the last response.

## Options

`CompsAPI(api_key=None, base_url="https://api.compsapi.com", timeout=90, max_retries=2, session=None, user_agent=None)`

Every endpoint parameter in the [reference](https://compsapi.com/docs) is a keyword argument. Lists are sent comma separated (`grade=[9, 10]`), booleans become the API's switches (`stats=True`), dates become `YYYY-MM-DD`. Responses are plain dicts with `TypedDict` hints (`compsapi.types`), so new fields come through untouched.

## Links

- API reference: https://compsapi.com/docs
- OpenAPI 1.11.0: https://api.compsapi.com/openapi.json
- Node client: `npm install compsapi`
- MCP server for AI agents: https://compsapi.com/docs#mcp

MIT licensed.
