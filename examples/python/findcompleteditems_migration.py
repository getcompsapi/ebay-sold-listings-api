"""Replacing eBay's findCompletedItems (Finding API, now shut down).

Before (ebaysdk, no longer works):

    from ebaysdk.finding import Connection
    api = Connection(appid="YOUR_APP_ID", config_file=None)
    r = api.execute("findCompletedItems", {
        "keywords": "nikon d850",
        "categoryId": "31388",
        "itemFilter": [
            {"name": "SoldItemsOnly", "value": "true"},
            {"name": "Condition", "value": "Used"},
            {"name": "MinPrice", "value": "500"},
            {"name": "EndTimeFrom", "value": "2025-10-01T00:00:00.000Z"},
        ],
        "paginationInput": {"entriesPerPage": 100, "pageNumber": 1},
    })

After (pip install compsapi):
"""

from compsapi import CompsAPI

client = CompsAPI()
res = client.sold(
    "nikon d850",          # keywords
    category=31388,        # categoryId
    condition="used",      # itemFilter Condition
    min_price=500,         # itemFilter MinPrice
    start="2025-10-01",    # itemFilter EndTimeFrom (SoldItemsOnly is always on)
    size=100,              # entriesPerPage
    page=1,                # pageNumber
)
for item in res["items"][:10]:
    # sellingStatus.currentPrice -> price, listingInfo.endTime -> last_sold, viewItemURL -> url
    print(item["last_sold"], item["price"], item["url"])
print("more pages:", res["next_page"])
