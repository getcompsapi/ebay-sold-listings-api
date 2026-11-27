#!/usr/bin/env bash
# eBay sold listings API with plain curl. Docs: https://compsapi.com/docs
set -euo pipefail
: "${COMPSAPI_API_KEY:?set COMPSAPI_API_KEY}"
H="X-API-Key: $COMPSAPI_API_KEY"

# Free: today's usage and your caps
curl -s -H "$H" https://api.compsapi.com/v1/usage; echo

# Sold listings, newest first, last 30 days, used only, with price stats
curl -s -H "$H" "https://api.compsapi.com/v1/sold?q=nintendo+switch+oled&days=30&condition=used&stats=1&size=10"; echo

# Comps for a graded card: stats over every matching sale plus the 10 newest
curl -s -H "$H" "https://api.compsapi.com/v1/comps?q=umbreon+vmax+215/203&grader=PSA&grade=10"; echo

# Which sales were accepted Best Offers (price is the accepted offer)
curl -s -H "$H" "https://api.compsapi.com/v1/sold?q=omega+speedmaster&days=30&best_offer=1&size=10"; echo

# A fixed historical window instead of a lookback
curl -s -H "$H" "https://api.compsapi.com/v1/sold?q=rolex+submariner+126610&start=2025-07-01&end=2025-09-30&size=10"; echo

# What is listed right now, cheapest first
curl -s -H "$H" "https://api.compsapi.com/v1/active?q=kitchenaid+mixer&sort=price_asc&condition=used&per_page=10"; echo
