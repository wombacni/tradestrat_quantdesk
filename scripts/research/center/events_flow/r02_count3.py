# ruff: noqa: E501
"""Third count for events_flow-r02: sales by holders of more than a tenth (funds that hand back money), cases and scatter. No mean return is printed."""
import os
from pathlib import Path

import numpy as np
import pandas as pd
from r02_count import END, Windows, show

from quantdesk import us_panel

EXT = Path(os.environ["QUANTDESK_STORE"]) / "ext"
COLS = ["accession_number", "superseded_by", "knowledge_date", "transaction_date", "ticker", "issuer_cik", "insider_cik", "is_officer", "is_ten_percent_owner", "transaction_code", "shares", "price", "shares_owned_after"]


def main():
    d = pd.read_parquet(EXT / "sec_insider_trading/clean/open_market_trades.parquet", columns=COLS)
    d = d[(d.transaction_code == "S") & d.is_ten_percent_owner & ~d.is_officer]
    d["day"] = d.knowledge_date.dt.tz_convert("America/New_York").dt.tz_localize(None)
    d = d[(d.day >= "2016-06-01") & (d.day <= END)]
    d["lag"] = (d.day.dt.normalize() - pd.to_datetime(d.transaction_date)).dt.days
    d = d[(d.lag >= 0) & (d.lag <= 10) & (d.shares > 0)]
    k = pd.read_parquet(EXT / "us_smid_universe/clean/membership.parquet", columns=["date", "label", "cik"]).dropna()
    k = k[k.date <= END]
    k["cik"] = pd.to_numeric(k.cik, errors="coerce")
    p = us_panel.load(["sp400", "sp600", "r1000", "r2000"], start="2017-01-04", end="2021-12-31", extra=["SPY"])
    r = p.close.pct_change(fill_method=None).clip(-0.5, 1.0).where(p.member)
    w = Windows(p, (1 + r.mean(axis=1).fillna(0)).cumprod())
    cal, vol = p.close.index, p.volume.rolling(60, min_periods=30).median()
    dv = p.dollar_volume.rolling(60, min_periods=30).median()
    live = {c: g for c, g in k[k.label.isin(p.close.columns)].groupby("cik")}

    # a filing: shares sold, largest over joint filers; what the seller still owns after the last line
    f = d.groupby(["issuer_cik", "accession_number", "insider_cik"]).agg(day=("day", "max"), sold=("shares", "sum"), after=("shares_owned_after", "last"), price=("price", "mean")).reset_index()
    f = f.sort_values("sold").groupby(["issuer_cik", "accession_number"]).last().reset_index()
    f["date"] = f.day.dt.normalize()
    e = f.groupby(["issuer_cik", "date"]).agg(day=("day", "max"), sold=("sold", "max"), after=("after", "min"), price=("price", "mean")).reset_index()
    rows = []
    for x in e.itertuples():
        g = live.get(pd.to_numeric(x.issuer_cik, errors="coerce"))
        if g is None:
            continue
        lab = g[g.date <= x.date + pd.Timedelta(days=100)].sort_values("date").label
        if not len(lab):
            continue
        lab = lab.iloc[-1]
        i = int(cal.searchsorted(x.date))          # first session on or after the filing day; bought at the next close
        if i < 60 or i >= len(cal) - 1:
            continue
        j = w.col[lab]
        v, m, px = vol.iat[i - 1, j], dv.iat[i - 1, j], p.price.iat[i - 1, j]
        if not (v > 0 and px >= 5 and m >= 3e6 and p.member.iat[i, j]):
            continue
        rows.append((lab, i, x.sold / v, x.sold * px, x.after / x.sold if pd.notna(x.after) else np.nan))
    t = pd.DataFrame(rows, columns=["label", "i", "days", "value", "left"]).sort_values("i")
    t["day"] = cal[t.i]
    print("filings of holders over a tenth, stock in an index, from 5 dollars, 3 million a day:", len(t), t.day.dt.year.value_counts().sort_index().to_dict())
    big = t[(t.days >= 3) & (t.value >= 2e7)]
    print("sold at least three days of usual volume and 20 million dollars:", len(big), big.day.dt.year.value_counts().sort_index().to_dict(), "stocks", big.label.nunique())
    out = big[big.left <= 0.05]
    print("  of them the seller keeps under a twentieth of what he sold (he is out):", len(out), out.day.dt.year.value_counts().sort_index().to_dict(), "stocks", out.label.nunique(), "weeks", out.day.dt.strftime("%G-%V").nunique())
    more = big[big.left > 1]
    print("  of them he keeps more than he sold (more to come):", len(more), more.day.dt.year.value_counts().sort_index().to_dict())
    print("  size in days of usual volume, median:", round(big.days.median(), 1), "value, median, million:", round(big.value.median() / 1e6))
    for nm, s in (("big sale", big), ("big sale, seller out", out)):
        s = s[s.i.diff().fillna(99).ne(0) | s.label.ne(s.label.shift())]
        base = list(zip(s.label, s.i, strict=True))
        for h in (20, 60):
            show(f"{nm}, {h} sessions from the next close", [w.run([(a, b + o) for a, b in base if 0 <= b + o], 1, 1 + h) for o in (-130, -100, 70, 100)], (0.01, 0.02), key="week")


if __name__ == "__main__":
    main()
