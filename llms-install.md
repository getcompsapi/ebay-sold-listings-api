# Installing the CompsAPI MCP server

CompsAPI is a hosted (remote) MCP server. Nothing needs to be cloned, built or run locally.

1. Ask the user for their CompsAPI key (it starts with `sk_live_`). If they have none, they can get a free one at https://compsapi.com (100 requests a month, no card).
2. Add this entry to the MCP settings file, replacing `sk_live_YOUR_KEY` with the key:

```json
{
  "mcpServers": {
    "compsapi": {
      "type": "streamableHttp",
      "url": "https://api.compsapi.com/mcp",
      "headers": { "Authorization": "Bearer sk_live_YOUR_KEY" }
    }
  }
}
```

3. Check it works: call `search_sold_listings` with `query` set to `pokemon charizard psa 10`. It returns recent sold listings with prices.

Tools:

- `search_sold_listings`: sold listings with the price actually paid (accepted Best Offer included), from eBay and other resale marketplaces.
- `search_live_listings`: listings that are for sale now.

Docs: https://compsapi.com/docs
