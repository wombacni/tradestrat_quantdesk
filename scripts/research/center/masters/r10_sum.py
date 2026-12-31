"""masters-r10: adds the bill of config/research/ma_pool_house.yaml. Arithmetic, no curve."""

import pandas as pd
import yaml

c = yaml.safe_load(open("config/research/ma_pool_house.yaml"))
inside = 1 / (1 + c["coins_in_pool"])
short = 1 - inside
for calm in (False, True):
    print("\nfunding of a calm year" if calm else "\nfunding as it was")
    for i, reading in enumerate(("bad", "middle", "good")):
        out = {}
        for k, q in enumerate(c["quarters"]):
            size = c["pool_size"].get(q, c["pool_size"]["other"])[i]
            trade = c["trade_fee"] * c["volume"][k]
            seen = c["fees_published"][k]
            if seen is None:  # same relation as in 2024
                seen = (
                    trade * sum(c["fees_published"][1:]) / (c["trade_fee"] * sum(c["volume"][1:]))
                )
            fees = c["pool_part"] * (trade + c["borrowing_kept"][i] * (seen - trade)) / size * 100
            fair = c["traders_gain"][k] + c["impact"][k]
            lost = {0: -(fair + c["impact_error"][k]), 1: -fair, 2: -c["traders_gain"][k]}[i]
            lost = lost / size * 100
            pay = c["funding_calm"] if calm else c["funding"][k]
            pool = fees + lost + c["mix"][i] / 4
            row = dict(
                fees=fees,
                traders=lost,
                mix=c["mix"][i] / 4,
                pool_on_money=pool * inside,
                short=pay * short,
                costs=-c["costs"][i] / 4,
                bills=-c["bills"],
            )
            row["above_bills"] = sum(row[x] for x in ("pool_on_money", "short", "costs", "bills"))
            row["after_loss"] = row["above_bills"] - c["total_loss"] / 4
            row["plain_funding"] = pay / 2 - 0.05 - c["bills"]
            out[q] = row
        t = pd.DataFrame(out)
        t["2024"] = t[[q for q in c["quarters"] if q != "2023Q4"]].sum(axis=1)
        print(reading, "(% ; quarters, last column the year 2024)\n", t.round(1).to_string())

print("\nJLP, 2024, traders' gain beyond the hedge unknown and left out")
j, out = c["jlp"], {}
for i, reading in enumerate(("bad", "middle", "good")):
    part = 1 / (1 + j["short"][i])
    row = dict(
        fees=j["fees"][i],
        pool_on_money=j["fees"][i] * part,
        short=j["funding"][i] * (1 - part),
        costs=-j["costs"][i],
        bills=-5.2,
    )
    row["above_bills"] = sum(row[x] for x in ("pool_on_money", "short", "costs", "bills"))
    row["after_loss"] = row["above_bills"] - c["total_loss"]
    row["traders_may_win"] = (row["after_loss"] - c["line"]) / part
    out[reading] = row
print(pd.DataFrame(out).round(1).to_string())
