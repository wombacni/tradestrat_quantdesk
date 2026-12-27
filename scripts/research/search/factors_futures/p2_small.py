# ruff: noqa: E501
"""Second pass, part 2: the same carry and trend rules on the markets with a small contract, in whole contracts."""

import numpy as np
import pandas as pd
from lib import HERE, SCRATCH, X, log, stats
from p2_lib import LAG, P1, P2, Panel

T = P2["tradable"]
SPEC = pd.DataFrame({m: s for ms in T.values() for m, s in ms.items()}).T
P = Panel({c: list(ms) for c, ms in T.items()})
FULL = Panel(P1["markets"])
last = P.price.iloc[-1]
eurusd = float(P.price["EUR_micro"].iloc[-1])
fx = pd.Series({m: eurusd if SPEC["fx"].get(m) == "EUR" else 1.0 for m in SPEC.index})
mult = SPEC["mult"].astype(float)
V21 = last * mult * fx                                    # dollars a contract, end of 2021
sp = pd.read_csv(X.common.dataset_dir("futures_proxies") / "raw/carver/csvconfig/spreadcosts.csv").set_index("Instrument")["SpreadCost"]
wider = pd.Series({m: 2.0 if m in ("DAX", "US10", "US20", "GAS_US_mini", "SOYMEAL", "SOYOIL") else 1.0 for m in SPEC.index})  # no recorded spread of the small contract
side = sp[SPEC.index] * wider * mult * fx + SPEC["comm"].astype(float) * fx  # dollars a contract and side
PER = {"1984-2008": ("1984", "2008"), "2009-2021": ("2009", "2021"), "2013-2021": ("2013", "2021")}


def signals(panel):
    c, t = panel.weights(panel.s_carry), panel.weights(panel.s_trend)
    return {"S1 carry": c, "S2 trend": t, "S3 half and half": 0.5 * panel.unit(t) + 0.5 * panel.unit(c)}


def whole(p, account, values="2021", rounded=True, double=1):
    """Contracts decided once a month (the day the month's positions are first held) from the target shares ``p``."""
    v = pd.DataFrame(1.0, p.index, p.columns) * V21 if values == "2021" else (P.price * mult * fx)
    first = pd.Series(p.index, index=p.index).groupby(p.index.to_period("M")).nth(LAG - 1)
    days = pd.DatetimeIndex(first.values)
    n = p.loc[days] * account / v.shift(1).loc[days]      # price known the evening before
    n = (n.round() if rounded else n).reindex(p.index).ffill().fillna(0)
    pnl = (n * v.shift(1) * P.R0).sum(axis=1)
    moved, rolls = n.diff().abs(), n.abs() * P.roll
    cost = double * ((moved + 2 * rolls) * side).sum(axis=1)
    margin = (n.abs() * v * P.vol / 252**0.5 * 5).sum(axis=1) / account
    return (pnl - cost) / account, n, {"cost": cost / account, "margin": margin, "moved": moved, "rolls": rolls}


def row(name, r, extra=None):
    out = []
    for per, (a, b) in PER.items():
        s = stats(r.loc[a:b])
        out.append({"book": name, "period": per, **{k: round(v, 4) for k, v in s.items()}, **(extra(a, b) if extra else {})})
        log("P2-2", name, per, f"excess ret {s['ret']:.1%} vol {s['vol']:.1%} SR {s['sr']:.2f} dd {s['dd']:.0%}")
    return out


if __name__ == "__main__":
    pd.set_option("display.width", 260)
    vol21 = P.vol.iloc[-1]
    tab = pd.DataFrame({"name": SPEC["name"], "class": P.kl, "from": P.R0.apply(lambda x: x.first_valid_index().date()), "value 2021, USD": V21.round(-2),
                        "one-year swing, USD": (V21 * P.vol.loc["2012":].median()).round(-1), "cost a side, USD": side.astype(float).round(2),
                        "cost, bp": (side / V21 * 1e4).astype(float).round(1)})
    # target contracts at 50,000 with S3, average absolute, 2009-2021
    rows, keep = [], {}
    big, small = signals(FULL), signals(P)
    for s in small:
        rb, _ = FULL.book(big[s])
        keep[f"{s}|52"] = rb
        rows += row(f"{s}, 52 markets, fractional", rb)
        _, p = P.book(small[s])
        p = p.where(p.abs().sum(axis=1) > 0)
        ref, nr, i0 = whole(p.fillna(0), 1e5, rounded=False)
        ref = ref.loc["1984":]
        keep[f"{s}|23"] = ref
        rows += row(f"{s}, 23 markets, fractional", ref, lambda a, b, i0=i0: {"cost": round(i0["cost"].loc[a:b].mean() * 252, 4), "margin mean": round(i0["margin"].loc[a:b].mean(), 3)})
        for acc in P2["accounts_usd"]:
            for values in ("2021", "then"):
                r, n, i = whole(p.fillna(0), acc, values)
                r = r.loc["1984":]
                want = p.fillna(0) * acc / V21
                base = ref if values == "2021" else whole(p.fillna(0), acc, values, rounded=False)[0].loc["1984":]

                def extra(a, b, r=r, n=n, i=i, want=want, base=base, acc=acc):
                    on = want.loc[a:b].abs() > 1e-9
                    m = i["moved"].loc[a:b]
                    yrs = len(m) / 252
                    return {"tracking error": round((r - base).loc[a:b].std() * 252**0.5, 4), "corr": round(r.loc[a:b].corr(base.loc[a:b]), 3),
                            "markets held": round((n.loc[a:b] != 0).sum(axis=1).mean(), 1), "of": round(on.sum(axis=1).mean(), 1),
                            "margin mean": round(i["margin"].loc[a:b].mean(), 3), "margin max": round(i["margin"].loc[a:b].max(), 3),
                            "cost": round(i["cost"].loc[a:b].mean() * 252, 4), "orders a year": round((m > 0).sum().sum() / yrs, 0),
                            "rolls a year": round((i["rolls"].loc[a:b] > 0).sum().sum() / yrs, 0),
                            "worst day, USD": round(r.loc[a:b].min() * acc), "worst month, USD": round(r.loc[a:b].resample("ME").sum().min() * acc)}

                rows += row(f"{s}, {acc // 1000}k whole contracts, values {values}", r, extra)
                if values == "2021":
                    keep[f"{s}|{acc // 1000}k"] = r
                    r2 = whole(p.fillna(0), acc, values, double=2)[0].loc["1984":]
                    rows += row(f"{s}, {acc // 1000}k whole contracts, double cost", r2)
                    if s.startswith("S3"):
                        q = n.loc["2009":]
                        tab[f"mean contracts {acc // 1000}k"] = q.abs().mean().round(2)
                        tab[f"share of days held {acc // 1000}k"] = (q != 0).mean().round(2)
    d = pd.DataFrame(rows)
    d.to_csv(HERE / "p2_small.csv", index=False)
    pd.DataFrame(keep).to_parquet(SCRATCH / "p2/small_books.parquet")
    tab.to_csv(HERE / "p2_contracts.csv")
    print(tab.to_string())
    print(d.to_string())
    # look-ahead: contracts rebuilt from data cut at 2015-06-30
    cut = pd.Timestamp("2015-06-30")
    p = P.book(small["S3 half and half"])[1].fillna(0)
    full = whole(p, 5e4)[1].loc[:cut]
    for k in ("R0", "roll", "carry", "price", "vol", "ready", "cs", "listed", "s_long"):
        setattr(P, k, getattr(P, k).loc[:cut])
    P.s_carry = np.sign(P.carry.rolling(63, min_periods=40).mean()).fillna(0)
    P.s_trend = np.sign(np.log1p(P.R0).rolling(252, min_periods=226).sum())
    again = whole(P.book(signals(P)["S3 half and half"])[1].fillna(0), 5e4)[1]
    print("look-ahead, days with other contracts before the cut:", int(((full - again).abs() > 0).any(axis=1).iloc[:-25].sum()))
