# ruff: noqa: E501, I001
"""LT35, the afternoon after a Treasury auction. Docstring written BEFORE any figure was seen (26 Dec 2026). Development
only: minute bars 2016-2021. Long from the open of the first minute bar at or after the auction's close plus 5 minutes (13:05
New York) to the last bar before 16:00 the same day. 1 bp a side (2 beside). Three variants (the scout's):
  A  TLT on 30- and 20-year auction days (reopenings included, no TIPS)
  B  IEF on 7- and 10-year auction days
  C  placebo: the same clock from 13:05 on every other session (no coupon auction of 7 years or more), TLT and IEF
Scout's bar fixed in advance: a gross figure under 6 bp ends it."""

import common  # first: it puts the portfolio area on the path
import lib
import numpy as np
import pandas as pd

END = pd.Timestamp("2021-12-31")


def bars(sym):
    out = []
    for y in range(2016, 2022):
        d = pd.read_parquet(lib.STORE / f"ext/alpaca_minutes/bars/{sym}/{y}.parquet", columns=["ts", "open", "close"])
        t = d.ts.dt.hour * 60 + d.ts.dt.minute
        out.append(d[(t >= 570) & (t < 960)])
    d = pd.concat(out).sort_values("ts")
    assert d.ts.max() < END + pd.Timedelta(days=1)
    return {k: v for k, v in d.groupby(d.ts.dt.normalize())}


def move(day, at):
    x = day[day.ts >= at]
    if x.empty or x.ts.iloc[0] > at + pd.Timedelta(minutes=10) or day.ts.iloc[-1] < day.ts.iloc[0].normalize() + pd.Timedelta(hours=15, minutes=45):
        return np.nan  # no bar near 13:05, or a shortened session
    return (day.close.iloc[-1] / x.open.iloc[0] - 1) * 1e4


def main():
    a = pd.read_parquet(lib.STORE / "ext/calendars/clean/auctions.parquet")
    a["auction_date"] = pd.to_datetime(a.auction_date)
    a = a[(a.auction_date >= "2016-01-01") & (a.auction_date <= END) & ~a.tips & ~a.frn & ~a.cmb & (a.security_type != "Bill")]
    at = a.closing_ts.dt.tz_convert("America/New_York").dt.tz_localize(None)
    a = a.assign(at=at, term=a.original_term.str.split("-").str[0].astype(int))
    long = a[a.term >= 7]
    other_days = set(long.auction_date)
    rows = []
    for name, sym, sel in (("A", "TLT", long[long.term.isin([20, 30])]), ("B", "IEF", long[long.term.isin([7, 10])]), ("C placebo", "TLT", None), ("C placebo", "IEF", None)):
        D = bars(sym)
        if sel is None:
            ev = pd.Series({d: move(v, d + pd.Timedelta(hours=13, minutes=5)) for d, v in D.items() if d not in other_days})
        else:
            ev = pd.Series({r.auction_date: move(D[r.auction_date], r.at + pd.Timedelta(minutes=5)) for r in sel.itertuples() if r.auction_date in D})
        ev = ev.dropna().sort_index()
        for lab, x in (("2016-2021", ev), ("2016-2018", ev.loc[:"2018"]), ("2019-2021", ev.loc["2019":])):
            yrs = 6 if lab == "2016-2021" else 3
            by = x.groupby(x.index.year).sum()
            rows.append({"variant": name, "fund": sym, "period": lab, "n": len(x), "gross_bp": x.mean(), "se": x.std() / len(x) ** 0.5, "median_bp": x.median(), "up": (x > 0).mean(),
                         "net_bp_1": x.mean() - 2, "net_bp_2": x.mean() - 4, "net_pct_a_year": (x - 2).sum() / yrs / 100, "best_year_bp": f"{by.idxmax()} {by.max():.0f} of {by.sum():.0f}"})
    d = pd.DataFrame(rows)
    d.to_csv(common.HERE / "lt35.csv", index=False, float_format="%.3f")
    print(d.round(2).to_string(index=False))
    common.log([("LT35", f"{r['variant']} {r['fund']}", r["fund"], r["period"], f"gross {r['gross_bp']:.1f} bp (se {r['se']:.1f}), n {r['n']}") for r in rows])


if __name__ == "__main__":
    main()
