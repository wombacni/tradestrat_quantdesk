# ruff: noqa  (research check; no key, no network)
"""Which print of the stored Alpaca auctions is the official one? Databento crosses for the Nasdaq-100 (to 2021-12-31); for NYSE names the
largest minute of 9:30 to 9:44 (data_build.py's day.parquet). Counts and shares only. Writes ext/alpaca_auctions/check.csv."""
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(REPO))
STORE = Path(os.environ.get("QUANTDESK_STORE", "/Users/wombacni/Documents/tradestrat_quantdesk/data/store"))
END = pd.Timestamp("2021-12-31")


def compare(prints, ref, price, side):
    """Per (exchange, condition) of one side: how often the print is the reference price."""
    q = prints[prints.side == side].merge(ref[["label", "date", price]].dropna(), on=["label", "date"])
    n_days = q[["label", "date"]].drop_duplicates().shape[0]
    rows = []
    for (x, c), g in q.groupby(["x", "c"], dropna=False):
        g = g.drop_duplicates(["label", "date"])            # one print of a kind a day
        e = (g.p / g[price] - 1).abs() * 1e4
        rows.append({"side": side, "x": x, "c": c, "days": len(g), "share of days %": round(len(g) / n_days * 100, 1),
                     "equal %": round((e < .5).mean() * 100, 1), "within 5bp %": round((e <= 5).mean() * 100, 1),
                     "median bp": round(e.median(), 2), "median size": g.s.median()})
    return pd.DataFrame(rows).sort_values(["equal %", "days"], ascending=False) if rows else pd.DataFrame()


def main():
    from quantdesk import minute_store as ms

    out = STORE / "ext/alpaca_auctions"
    files = sorted((out / "raw").glob("*.parquet"))
    if not files:
        print("Abgebrochen, weil noch keine Auktionen geladen sind.")
        return 1
    p = pd.concat([pd.read_parquet(f, columns=["label", "date", "side", "x", "p", "s", "c"]) for f in files], ignore_index=True)
    p["date"] = pd.to_datetime(p.date)
    assert p.date.max() <= END
    c = ms.read_crosses(start="2018-05-01", end=END, adjusted=False, official_only=True, store=STORE)
    assert c.date.max() <= END
    c["label"] = c.ticker.replace({"MYL": "VTRS"})
    day = pd.read_parquet(STORE / "nl_results/center/ef_r01/day.parquet", columns=["date", "label", "big_vwap"], filters=[("date", "<=", END)])
    ex = pd.read_csv(STORE / "nl_results/center/ef_r01/exchange.csv", index_col=0).iloc[:, 0]
    nyse = day[day.label.map(ex) == "NYSE"]
    res = []
    for name, ref, col, side in (("Nasdaq-100 opening cross", c, "open_cross", "o"), ("Nasdaq-100 closing cross", c, "close_cross", "c"),
                                 ("NYSE, largest minute 9:30-9:44", nyse, "big_vwap", "o")):
        t = compare(p, ref, col, side)
        if len(t):
            res.append(t.assign(reference=name))
            print("\n##", name)
            print(t.head(12).to_string(index=False))
    if res:
        pd.concat(res).to_csv(out / "check.csv", index=False)
    print("\nFertig: Vergleich gespeichert." if res else "\nAbgebrochen, weil es keine gemeinsamen Tage gibt.")
    return 0 if res else 1


if __name__ == "__main__":
    sys.exit(main())
