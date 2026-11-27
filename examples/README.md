# Examples

Runnable examples for the eBay sold listings API. Each needs a key in `COMPSAPI_API_KEY` (the free plan is 100 requests a month, no card: https://compsapi.com).

| File | What it does |
|---|---|
| `curl.sh` | The raw HTTP calls: sold, comps, live listings, usage |
| `python/quickstart.py` | Sold listings and stats for a search |
| `python/price_history_pandas.py` | A year of sales into pandas, weekly median price |
| `python/card_comps.py` | PSA 10 vs PSA 9 vs raw for one card |
| `python/findcompleteditems_migration.py` | An old `findCompletedItems` call next to its replacement |
| `node/quickstart.mjs` | Sold listings and stats for a search |
| `node/price-guide.ts` | TypeScript: median, range and count per search for a list of items |
| `node/new-listings-poll.mjs` | Poll live listings and print only new ones |

Full reference: https://compsapi.com/docs
