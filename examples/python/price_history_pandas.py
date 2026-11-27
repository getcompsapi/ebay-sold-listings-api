"""A year of sold prices into pandas, then the weekly median. pip install "compsapi[pandas]"

Each page is one request. A year of a busy search can be thousands of sales, so this reads
one fixed window per quarter (a few pages each) instead of one deep page walk.
"""

from datetime import date

import pandas as pd

from compsapi import CompsAPI, to_dataframe

client = CompsAPI()
q = "apple watch ultra 2"
quarters = [
    (date(2025, 1, 1), date(2025, 3, 31)),
    (date(2025, 4, 1), date(2025, 6, 30)),
    (date(2025, 7, 1), date(2025, 9, 30)),
    (date(2025, 10, 1), date(2025, 12, 31)),
]

frames = []
for start, end in quarters:
    items = client.sold_all(q, start=start, end=end, exclude="junk", max_pages=2)
    frames.append(to_dataframe(items))

df = pd.concat(frames, ignore_index=True).drop_duplicates("item_id")
weekly = df.set_index("last_sold").resample("W")["price"].agg(["median", "count"])
print(weekly.tail(20).to_string())
df.to_csv("sold.csv", index=False)
print(f"saved {len(df)} sales to sold.csv")
