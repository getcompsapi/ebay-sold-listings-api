"""PSA 10 vs PSA 9 vs raw for one card, each in one call. pip install compsapi"""

from compsapi import CompsAPI

client = CompsAPI()
card = "umbreon vmax 215/203"

rows = [
    ("PSA 10", client.comps(card, grader="PSA", grade=10)),
    ("PSA 9", client.comps(card, grader="PSA", grade=9)),
    ("Raw", client.comps(card, graded=False)),
]
for label, res in rows:
    s = res["stats"]
    if not s.get("used_for_stats"):
        print(f"{label:7} no sales in the window")
        continue
    print(f"{label:7} median ${s['median']:>10,.2f}   n={s['used_for_stats']:<4} newest {s['newest_sale'][:10]}")
