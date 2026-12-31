# ruff: noqa: E501
"""Checker's own recount for masters-r07 (two counts). Written from the plan alone.

Prints swings, power figures, price steps and whole-contract ratios. No mean, sign or lead of the
rule is printed or saved: every swing takes each calendar year's mean out first. Rows after
2021-12-31 are filtered out at reading.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import norm

ROOT = Path(os.environ["QUANTDESK_STORE"]) / "ext/futures_proxies"
OUT = Path("/private/tmp/claude-501/s/873273256953/scratchpad/masters/check")
FIRST, LAST = pd.Timestamp("2010-01-01"), pd.Timestamp("2021-12-31")

NEW = ("CAD5 EU-BANKS EU-DIV30 EU-DJ-OIL EU-DJ-TELECOM EU-DJ-UTIL EU-OIL EURCHF EURO600 INR "
       "JP-REALESTATE MUMMY NIKKEI400 RUR SOFR US-PROPERTY US-STAPLES V2X VIX ZAR").split()
SOURCE_LARGE = ("US10 CAD10 US5 US2 BOBL BUND CAD CHF AUD CORN SOYOIL SOYMEAL EUROSTX OAT GASOIL GILT "
                "REDWHEAT BTP3 JGB KR10 KR3 LIVECOW LEANHOG MSCISING MXP NIKKEI NZD MILLWHEAT SHATZ "
                "SOYBEAN SUGAR11 US20 TOPIX US30 US10U WHEAT").split()
SMALL19 = ("CORN SOYOIL WHEAT SOYMEAL SOYBEAN MILLWHEAT SUGAR11 LEANHOG REDWHEAT LIVECOW NIKKEI TOPIX "
           "MSCISING EUROSTX AUD CAD MXP NZD GASOIL").split()
SMALL_POINTS = {"CORN": 5, "WHEAT": 5, "SOYBEAN": 5, "SOYMEAL": 10, "SOYOIL": 60, "AUD": 10_000,
                "CAD": 10_000, "NIKKEI": 10}
FX = {"USD": 1.0, "EUR": 1.137, "JPY": 1 / 115.1, "CAD": 0.791, "SGD": 0.741}


def load() -> dict[str, pd.DataFrame]:
    raw = pd.read_parquet(ROOT / "clean/carver_multiple.parquet",
                          filters=[("date", "<=", LAST)]).reset_index()
    assert raw.date.max() <= LAST
    out = {}
    for name, g in raw.groupby("market"):
        g = g.set_index("date").sort_index()
        same = g.price_contract == g.price_contract.shift()
        rolled = ~same & (g.price_contract == g.forward_contract.shift())
        change = pd.Series(np.nan, index=g.index)
        prev = pd.Series(np.nan, index=g.index)
        prev[same] = g.price.shift()[same]
        prev[rolled] = g.forward.shift()[rolled]
        change = g.price - prev
        out[name] = pd.DataFrame({"price": g.price, "change": change, "prev": prev})
    return out


def signal(f: pd.DataFrame) -> pd.DataFrame:
    p = f.change.fillna(0).cumsum()
    parts = []
    for tau in (5, 10, 20, 50):
        diff = p.ewm(com=tau).mean() - p.ewm(com=4 * tau).mean()
        parts.append((diff / diff.ewm(com=16 * tau).std()).clip(-2, 2))
    s = sum(parts) / 4
    sigma = 1.25 * f.change.abs().ewm(com=80).mean()
    return f.assign(s=s, sigma=sigma)


def calendar(data) -> pd.DatetimeIndex:
    days = sorted(set().union(*[set(f.index) for f in data.values()]))
    days = pd.DatetimeIndex(days)
    return days[(days >= FIRST) & (days <= LAST) & (days.dayofweek < 5)]


def swing(x: pd.Series) -> float:
    """Yearly swing with each calendar year's mean taken out. Returns no mean."""
    dev = x - x.groupby(x.index.year).transform("mean")
    per_year = len(x) / x.index.year.nunique()
    return float(np.sqrt((dev**2).sum() / (len(x) - x.index.year.nunique()) * per_year))


def book(data, names, days):
    gains, listed = {}, {}
    for m in names:
        f = data[m]
        stake = (f.s / f.sigma).replace([np.inf, -np.inf], np.nan)
        g = stake.shift(2) * f.change
        gains[m] = g.reindex(days).fillna(0.0)
        has = f.change.reindex(days).notna()
        share = has.groupby(days.year).mean()
        listed[m] = pd.Series(days.year.map(share > 0.5), index=days).astype(bool)
    gains, listed = pd.DataFrame(gains), pd.DataFrame(listed)
    n = listed.sum(axis=1)
    b = gains.where(listed, 0.0).sum(axis=1) / n.replace(0, np.nan)
    per_year = listed.groupby(days.year).first().sum(axis=1)
    return b.fillna(0.0), per_year


def grid_of(prices: np.ndarray):
    """Strict common divisor, and the coarsest common tick on which 99% of the prices lie."""
    u = np.unique(np.round(prices, 8))
    ints = np.round((u - u[0]) * 1e8).astype(np.int64)
    strict = np.gcd.reduce(np.diff(ints)) / 1e8
    cands = set()
    for base in (1.0, 0.5, 0.25, 0.2, 0.125, 0.1, 0.05, 0.025, 0.02):
        for e in range(-7, 3):
            cands.add(round(base * 10.0**e, 12))
    cands |= {1 / k for k in (32, 64, 128, 256)}
    best = None
    for c in sorted(cands, reverse=True):
        r = prices / c
        if (np.abs(r - np.round(r)) < 1e-4).mean() >= 0.99:
            best = c
            break
    return float(strict), best


def count_a(data, days):
    res = {}
    n_changes = {m: int(data[m].change.reindex(days).notna().sum()) for m in SOURCE_LARGE + NEW}
    dropped = [m for m in SOURCE_LARGE if n_changes[m] < 750]
    source = [m for m in SOURCE_LARGE if m not in dropped]
    res["dropped_source"] = dropped or "none (all 36 used)"
    res["source_min_changes"] = min(n_changes[m] for m in source)
    res["new_changes"] = {m: n_changes[m] for m in NEW}
    b_l, ny_l = book(data, source, days)
    b_n, ny_n = book(data, NEW, days)
    d_l, d_n = swing(b_l), swing(b_n)
    size = 1.05 * d_l
    error = d_n / np.sqrt(12)
    res.update(D_source=d_l, D_new=d_n, size=size, error=error, ratio=size / error,
               power_full=float(100 * norm.cdf(size / error - 1.645)),
               power_half=float(100 * norm.cdf(0.5 * size / error - 1.645)),
               listed_source=ny_l.to_dict(), listed_new=ny_n.to_dict())
    # variants where the plan is open
    alt = {}
    act = ny_n[ny_n > 0].index
    sub = b_n[b_n.index.year.isin(act)]
    alt["new_only_years_with_a_market"] = dict(
        years=len(act), D_new=swing(sub),
        power_full=float(100 * norm.cdf(size / (swing(sub) / np.sqrt(len(act))) - 1.645)),
        power_half=float(100 * norm.cdf(0.5 * size / (swing(sub) / np.sqrt(len(act))) - 1.645)))
    # size restated for the new book: ratio 1.05 times the NEW book's own swing
    alt["ratio_1.05_on_new_book"] = dict(
        power_full=float(100 * norm.cdf(1.05 * np.sqrt(12) - 1.645)),
        power_half=float(100 * norm.cdf(0.525 * np.sqrt(12) - 1.645)))
    res["variants"] = alt
    return res


def steps(data, days, names):
    out = {}
    for m in names:
        f = data[m]
        win = f.loc[(f.index >= FIRST) & (f.index <= LAST)]
        if win.change.notna().sum() < 100:
            out[m] = None
            continue
        strict, tick = grid_of(win.price.to_numpy())
        sd = float(win.change.std())
        out[m] = dict(strict=strict, tick=tick, sd=sd, strict_ratio=strict / sd,
                      tick_ratio=(tick / sd if tick else None))
    return out


def similar(data, days):
    """Highest correlation of daily price changes with a source market (co-movement only)."""
    src = ("US10 CAD10 US2 US5 AEX AUD BOBL BUND CAC CHF CORN CRUDE_W DAX DOW EUR EUROSTX FTSE100 GBP "
           "JPY NIKKEI TOPIX SP500 SP500_micro SP400 NASDAQ RUSSELL SMI OAT GILT BTP SHATZ BUXL "
           "MSCIWORLD EM MSCIASIA MSCISING CHINAA HANG HANGENT NIFTY KOSPI MIB IBEX TSX ASX "
           "BOVESPA BRE MXP US30 US20 US10U").split()
    src = [m for m in src if m in data]
    wk = {m: data[m].change.loc[FIRST:LAST].resample("W-FRI").sum(min_count=1) for m in NEW + src}
    out = {}
    for m in NEW:
        c = {k: wk[m].corr(wk[k]) for k in src if k != m and pd.concat([wk[m], wk[k]], axis=1).dropna().shape[0] > 50}
        top = sorted(c.items(), key=lambda kv: -abs(kv[1]))[:2]
        out[m] = [(k, round(float(v), 2)) for k, v in top]
    return out, src


def count_b(data, days):
    info = pd.read_csv(ROOT / "raw/carver/csvconfig/instrumentconfig.csv").set_index("Instrument")
    cv, held_s, edge_u, pct, lastday = {}, {}, {}, {}, {}
    for m in SMALL19:
        f = data[m]
        last = f.price.loc[:LAST].dropna()
        lastday[m] = (str(last.index[-1].date()), float(last.iloc[-1]))
        points = SMALL_POINTS.get(m, float(info.loc[m, "Pointsize"]))
        cv[m] = float(last.iloc[-1]) * points * FX[info.loc[m, "Currency"]]
        vol = f.sigma / f.price
        raw = (f.s / vol).replace([np.inf, -np.inf], np.nan).shift(2)
        drift = (f.s * vol).shift(2)
        # positions are held over holidays
        held_s[m] = raw.reindex(f.index.union(days)).ffill().reindex(days).fillna(0)
        edge_u[m] = drift.reindex(f.index.union(days)).ffill().reindex(days).fillna(0)
        edge_u[m] = edge_u[m].where(f.change.reindex(days).notna(), 0.0)  # no gain on a closed day
        pct[m] = (f.change / f.prev).reindex(days).fillna(0)
    cv = pd.Series(cv)
    raw, drift, pct = pd.DataFrame(held_s), pd.DataFrame(edge_u), pd.DataFrame(pct)
    one = {m: cv[m] * swing(pct[m]) for m in SMALL19}
    order = sorted(SMALL19, key=one.get)

    def stakes(names, account, mode):
        x = raw[names]
        gross = x.abs().sum(axis=1)
        if mode == "before_cut":
            k = 0.8 * account / gross.mean()
        else:  # average of 0.8 holds after the cut
            lo, hi = 0.0, 100 * account / gross.mean()
            for _ in range(80):
                k = (lo + hi) / 2
                lo, hi = (k, hi) if np.minimum(k * gross, account).mean() < 0.8 * account else (lo, k)
        x = x * k
        cut = (account / x.abs().sum(axis=1).replace(0, np.nan)).clip(upper=1).fillna(1)
        return x.mul(cut, axis=0)

    def ratio_of(x):
        names = list(x.columns)
        s = swing((x * pct[names]).sum(axis=1))
        if s == 0:
            return 0.0
        return float((x * drift[names]).sum(axis=1).sum() / len(x) / s)  # expected, not realised

    def rounded(x, account):
        c = cv[list(x.columns)]
        n = (x / c).round()
        over = (n.abs() * c).sum(axis=1) > account
        n.loc[over] = np.trunc(x.loc[over] / c)
        return n * c, float(over.mean())

    res = {"contract_value": cv.round(0).to_dict(), "one_contract_swing": {m: round(one[m]) for m in order},
           "last_row": lastday, "order": order, "acc": {}}
    for mode in ("before_cut", "after_cut"):
        for account in (10_000, 25_000, 100_000, 200_000):
            full = stakes(SMALL19, account, mode)
            base = ratio_of(full)
            h, over = rounded(full, account)
            rows = []
            for n in range(1, 20):
                x = stakes(order[:n], account, mode)
                hx, _ = rounded(x, account)
                own = ratio_of(x)
                rows.append((n, ratio_of(hx) / base, ratio_of(hx) / own, own / base))
            best19 = max(rows, key=lambda r: r[1])
            bestown = max(rows, key=lambda r: r[2])
            res["acc"][f"{mode}_{account}"] = dict(
                all19=ratio_of(h) / base, days_over_all19=over,
                best_n=best19[0], best=best19[1], best_unrounded_of_n=best19[3],
                best_n_vs_own=bestown[0], best_vs_own=bestown[2],
                mean_gross_held=float(h.abs().sum(axis=1).mean() / account),
                curve=[(r[0], round(r[1], 3)) for r in rows])
    return res


def main():
    data = {m: signal(f) for m, f in load().items()}
    days = calendar(data)
    a = count_a(data, days)
    a["days"] = len(days)
    st = steps(data, days, SOURCE_LARGE + NEW)
    sim, src = similar(data, days)
    b = count_b(data, days)
    res = dict(A=a, steps=st, similar=sim, similar_against=src, B=b)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "figures.json").write_text(json.dumps(res, indent=1, default=str))
    for k, v in a.items():
        print(k, v)
    for label, names in (("SOURCE", SOURCE_LARGE), ("NEW", NEW)):
        print(label)
        for m in names:
            v = st[m]
            print(f"  {m:14s}", "too few" if v is None else
                  f"tick {v['tick']} strict {v['strict']:.8g} sd {v['sd']:.5g} tick/sd {v['tick_ratio']} strict/sd {v['strict_ratio']:.4g}")
        vals = [st[m] for m in names if st[m]]
        print("  median tick/sd", np.median([v["tick_ratio"] for v in vals if v["tick_ratio"]]),
              "strict", np.median([v["strict_ratio"] for v in vals]))
    print("similar", sim)
    for k in ("contract_value", "one_contract_swing", "last_row"):
        print(k, b[k])
    for k, v in b["acc"].items():
        print(k, {kk: (round(vv, 3) if isinstance(vv, float) else vv) for kk, vv in v.items() if kk != "curve"})
        print("   curve", v["curve"])


if __name__ == "__main__":
    main()
