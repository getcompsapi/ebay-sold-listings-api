"""Sold listings and price stats for one search. pip install compsapi"""

import sys

from compsapi import CompsAPI

q = " ".join(sys.argv[1:]) or "nintendo switch oled"
client = CompsAPI()  # COMPSAPI_API_KEY

res = client.sold(q, days=30, condition="used", stats=True, size=50)
s = res["stats"]
print(f"{q}: median ${s['median']:,.2f}, middle half ${s['p25']:,.2f} to ${s['p75']:,.2f}, {s['used_for_stats']} sales")
for item in res["items"][:10]:
    print(f"  {item['last_sold'][:10]}  ${item['price']:>9,.2f}  {item['title'][:70]}")
