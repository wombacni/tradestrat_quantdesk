# ruff: noqa: E501
"""Round cross_asset-r04, ground 2: several preferred shares or small bonds of one issuer. Count, dollars,
spread estimate and endings to 2021; the gap between sisters to 31 Dec 2018 only. No rule, no return after
a signal. Statistics only.

    python r04_preferreds.py <scratch folder>
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from r04_classes import LAGS, variogram

DESIGN = pd.Timestamp("2018-12-31")
CLEAN = Path(os.environ["QUANTDESK_STORE"]) / "ext/sharadar/clean"


def whole(by: dict) -> dict:
    """Only days with a dividend on file in the 100 days before and in the 100 after (or up to the end of the line).
    About one line in five has none on file; its price then falls at each payment and climbs back over the quarter,
    which looks like a gap that closes. Uses later days: good for a description, not for a rule."""
    a = pd.read_parquet(CLEAN / "actions.parquet")
    a = a[a.action == "dividend"]
    a = a.assign(date=pd.to_datetime(a.date)).sort_values("date")
    paid = {k: g.date.to_numpy() for k, g in a[a.ticker.isin(by)].groupby("ticker")}
    out = {}
    for k, x in by.items():
        p = paid.get(k)
        if p is None:
            continue
        d = x.index.to_numpy()
        i = np.searchsorted(p, d, side="right")
        far = np.timedelta64(100, "D")
        before = np.where(i > 0, d - p[np.maximum(i - 1, 0)] <= far, d - d[0] <= far)
        after = np.where(i < len(p), p[np.minimum(i, len(p) - 1)] - d <= far, d[-1] - d <= far)
        if (before & after).sum() > 20:
            out[k] = x[before & after]
    return out


def load(out: Path, clean: bool = True) -> tuple[pd.DataFrame, dict]:
    t = pd.read_parquet(out / "r04_lines.parquet")
    t = t[t.kind.isin(["pfd", "etd", "cefpfd"]) & t.cik.notna()]
    d = pd.concat([pd.read_parquet(out / f"r04_{k}.parquet") for k in ("stocks", "funds")])
    d = d[d.ticker.isin(t.ticker)].copy()
    d["date"] = pd.to_datetime(d.date)
    by = {k: g.set_index("date").sort_index() for k, g in d.groupby("ticker")}
    return t, whole(by) if clean else by


def spread(x: pd.DataFrame) -> float:
    """Abdi and Ranaldo 2017, the year's estimate in one piece, share of the price (days with trade and a range)."""
    v = x[x.volume > 0]
    if len(v) < 40:
        return np.nan
    c, m = np.log(v.close), (np.log(v.high) + np.log(v.low)) / 2
    s2 = 4 * ((c - m) * (c - m.shift(-1))).mean()
    return float(np.sqrt(max(s2, 0)))


def main(out: Path) -> None:
    t, by = load(out, clean=False)
    div = pd.read_parquet(CLEAN / "actions.parquet")
    div = div[(div.action == "dividend") & div.ticker.isin(t.ticker)]
    print("lines", len(t), "with dividends on file", div.ticker.nunique(), "| by kind", t[t.ticker.isin(div.ticker)].kind.value_counts().to_dict())
    rows = []
    for r in t.itertuples():
        if r.ticker not in by:
            continue
        x = by[r.ticker]
        for y, g in x.groupby(x.index.year):
            if len(g) < 60:
                continue
            u = g.close * g.volume
            rows.append({"y": y, "t": r.ticker, "cik": r.cik, "kind": r.kind, "price": float(g.closeunadj.median()), "usd": float(u.median()),
                         "traded": float((g.volume > 0).mean()), "spread": spread(g), "range": float((np.log(g.high / g.low))[g.volume > 0].median())})
    q = pd.DataFrame(rows)
    q["par25"] = q.price.between(10, 35)
    print("\nlines by year and kind; share priced 10 to 35 dollars")
    print(q.groupby(["y", "kind"]).agg(n=("t", "size"), par25=("par25", "mean"), usd=("usd", "median"), traded=("traded", "median"), spread=("spread", "median"), rng=("range", "median")).round(4).unstack().to_string())
    k = q[q.par25].copy()
    for name, sel in (("preferred", k.kind == "pfd"), ("small bonds", k.kind == "etd"), ("both kinds", k.kind != "cefpfd")):
        z = k[sel]
        for floor in (0, 5e4, 2e5):
            w = z[z.usd >= floor].groupby(["y", "cik"]).size().rename("n").reset_index()
            w2 = w[w.n >= 2]
            print(f"\n{name}, floor {floor:.0f}: issuers with 2+ lines / their lines / issuers with 4+")
            print(" ".join(f"{y}:{len(g)}/{g.n.sum()}/{(g.n >= 4).sum()}" for y, g in w2.groupby("y")))

    print("\nhow preferred lines end, to 2021 (last price as traded)")
    e = []
    act = pd.read_parquet(CLEAN / "actions.parquet")
    act = act[act.ticker.isin(t.ticker)]
    act["date"] = pd.to_datetime(act.date)
    for r in t.itertuples():
        if r.ticker not in by or by[r.ticker].index[-1] >= pd.Timestamp("2021-12-30"):
            continue
        x = by[r.ticker]
        last = float(x.closeunadj.iloc[-1])
        kinds = set(act.action[(act.ticker == r.ticker) & (act.date >= x.index[-1] - pd.Timedelta(days=15)) & (act.date <= x.index[-1] + pd.Timedelta(days=60))])
        kinds -= {"dividend"}
        e.append({"kind": r.kind, "y": x.index[-1].year, "last": "25 +-0.7" if abs(last - 25) <= .7 else "under 15" if last < 15 else "15 to 24.3" if last < 24.3 else "25.7 to 35" if last <= 35 else "other par",
                  "why": ",".join(sorted(kinds)) or "nothing", "life": len(x) / 252})
    e = pd.DataFrame(e)
    print(e.groupby(["kind", "last"]).size().unstack().fillna(0).astype(int).to_string())
    print(e.why.value_counts().head(10).to_string())
    print("ended by year:", e.groupby("y").size().to_dict(), "| middle life in years of the ended", round(e.life.median(), 1))

    by = whole(by)
    print("\nOnly lines and days with whole dividends from here on. Lines left:", len(by))
    print("Gap between two sisters to 2018 (total return). root of the mean squared change in %; every issuer the same weight")
    lines = {c: g.ticker.tolist() for c, g in t[t.kind == "pfd"].groupby("cik")}
    mean_of: dict = {}
    for label, lo, hi in (("under 50k", 1, 5e4), ("50k to 200k", 5e4, 2e5), ("200k to 1m", 2e5, 1e6), ("over 1m", 1e6, 1e12), ("over 50k", 5e4, 1e12), ("over 200k", 2e5, 1e12)):
        for mode in ("all days", "both traded well", "without 2015", "within 23 to 26"):
            res, npairs, py = [], 0, 0.0
            for _, names in lines.items():
                tot = {h: [0.0, 0] for h in LAGS}
                names = [n for n in names if n in by]
                for i in range(len(names)):
                    for j in range(i + 1, len(names)):
                        key = (names[i], names[j])
                        if key not in mean_of:
                            x = by[key[0]].join(by[key[1]], suffixes=("_a", "_b"), how="inner")
                            x = x[x.index <= DESIGN]
                            thin = pd.concat([x.close_a * x.volume_a, x.close_b * x.volume_b], axis=1).min(axis=1)
                            mean_of[key] = (pd.DataFrame({"g": np.log(x.closeadj_a / x.closeadj_b), "thin": thin, "size": thin.rolling(63, min_periods=21).median(),
                                            "par": x.closeunadj_a.between(10, 35) & x.closeunadj_b.between(10, 35),
                                            "near": x.closeunadj_a.between(23, 26) & x.closeunadj_b.between(23, 26)}) if len(x) >= 63 else None)
                        x = mean_of[key]
                        if x is None:
                            continue
                        ok = x.par & (x["size"] >= lo) & (x["size"] < hi)
                        if mode == "both traded well":
                            ok &= x.thin >= x["size"] * 0.5
                        elif mode == "without 2015":
                            ok &= x.index.year != 2015
                        elif mode == "within 23 to 26":
                            ok &= x.near
                        if ok.sum() < 40:
                            continue
                        npairs += 1
                        py += ok.sum() / 252
                        for h, (v, n) in variogram(x.g, ok).items():
                            tot[h][0] += v
                            tot[h][1] += n
                if tot[1][1]:
                    res.append({h: v / n if n else np.nan for h, (v, n) in tot.items()})
            if not res:
                continue
            z = pd.DataFrame(res)
            print(f"{label:12s} {mode:17s} issuers {len(z):3d} pairs {npairs:4d} pair-years {py:5.0f}  mean " + " ".join(f"{h}:{100 * np.sqrt(z[h].mean()):.2f}" for h in LAGS)
                  + "  | middle issuer " + " ".join(f"{h}:{100 * np.sqrt(z[h].median()):.2f}" for h in (1, 5, 21, 63, 250)))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
