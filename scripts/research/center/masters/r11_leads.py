# ruff: noqa: E501
"""masters-r11: weekly lead of every fund over the plain mix it could have been replaced by, known beforehand. To 31 December 2021.

    QUANTDESK_STORE=... python scripts/research/center/masters/r11_leads.py build     # writes the leads to the store, prints no mean
    QUANTDESK_STORE=... python scripts/research/center/masters/r11_leads.py counts    # scatter and dates only, every mean is taken out first

Plain mix: weights of a fixed menu of plain funds, fitted on the fund's own PAST 104 weeks (at least 26) without looking at the mean,
renewed every 13 weeks, no weight below zero except the US market itself, the rest in (or borrowed at) T-bills. First 26 weeks: see first_mix.
"""
from __future__ import annotations

import os
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import nnls

S = Path(os.environ["QUANTDESK_STORE"])
SRC, OUT = S / "nl_results/center/ml_funds_wide", S / "nl_results/center/ma_fund_kinds"
LAST, START = pd.Timestamp("2021-12-31"), pd.Timestamp("2004-01-02")
NARROW = ["SPY", "IWM", "EFA", "EEM", "IEF"]
WIDE = NARROW + ["XLK", "XLF", "XLE", "XLV", "XLI", "XLY", "XLP", "XLU", "XLB", "IYR", "TLT", "LQD", "HYG", "TIP", "MUB", "EMB", "GLD", "DBC"]
BACK, LEAST, RENEW, CLOSE_COST = 104, 26, 13, 0.005
BONDWORD = re.compile(r"BOND|TREASUR|CORPORATE|MUNI|FIXED INCOME|LOAN|DEBT|CREDIT|MORTGAGE|DURATION|PREFERRED")
RAWWORD = re.compile(r"COMMODIT|CRUDE|\bOIL FUND|CMCI")
BILLWORD = re.compile(r"NEUTRAL|MERGER|ARBITRAGE|MANAGED FUTURES|CURRENCY|CARRY|LONG/SHORT|VIX|HEDGE (FUND|REPLIC)")
EMWORD = re.compile(r"EMERGING|CHINA|INDIA|BRAZIL|ASIA EX|LATIN|FRONTIER|\bEM\b|BRIC|RUSSIA|KOREA|TAIWAN|AFRICA")
FARWORD = re.compile(r"INTERNATIONAL|INTL|EUROPE|EAFE|JAPAN|DEVELOPED|EX-? ?U\.?S|ASIA|PACIFIC|GERMANY|KINGDOM|FOREIGN|EUROZONE|CANADA|AUSTRALIA")
WORLDWORD = re.compile(r"GLOBAL|WORLD|ACWI")
SMALLWORD = re.compile(r"SMALL|2000|600\b|MICRO|RUSSELL2000")


def word_mix(name: str) -> dict[str, float]:
    """The mix of the first half year, from the name alone."""
    n = (name or "").upper()
    if BILLWORD.search(n):
        return {}
    if BONDWORD.search(n):
        return {"IEF": 1.0}
    if RAWWORD.search(n):
        return {"DBC": 1.0}
    if EMWORD.search(n):
        return {"EEM": 1.0}
    if FARWORD.search(n):
        return {"EFA": 1.0}
    if WORLDWORD.search(n.replace("GLOBAL X", "")):
        return {"SPY": 0.55, "EFA": 0.35, "EEM": 0.10}
    if SMALLWORD.search(n):
        return {"IWM": 1.0}
    return {"SPY": 1.0}


def fit(A: np.ndarray, v: np.ndarray) -> np.ndarray:
    """Weights that copy the swings; averages are out. The first column, the US market, may also be sold, else what is left leans against it."""
    A, v = A - A.mean(0), v - v.mean()
    c, _ = nnls(np.column_stack([A, -A[:, 0]]), v)
    w = c[:-1].copy()
    w[0] -= c[-1]
    return w


def first_mix(y: np.ndarray, m: np.ndarray, name: str, menu: list[str]) -> np.ndarray:
    """First half year: the swings of these same weeks on the narrow menu, for both menus (skeptic, fault 2). A yardstick for judging, no mix one could have held then. Under 8 weeks: the words."""
    ok = np.isfinite(y)
    if ok.sum() < 8:
        return pd.Series(word_mix(name), dtype=float).reindex(menu).fillna(0).to_numpy()
    use = ~np.isnan(m[ok]).any(axis=0)
    w = np.zeros(len(NARROW))
    w[use] = fit(m[ok][:, use], y[ok])
    return pd.Series(w, NARROW).reindex(menu).fillna(0).to_numpy()


def weekly(say: bool = False) -> pd.DataFrame:
    """Weekly returns with pay-outs, only for weeks in which the fund could really be traded (known the week before).

    In: after 15 of its last 21 sessions had trades and the mean was 50,000 dollars a day. Out: fewer than 6 of the last 63 sessions had trades.
    Prices are those of sessions with trades. A jump of more than 10% that is gone the next day while the market moved less than 3% is a fault: the price before it stands.
    """
    x = pd.read_parquet(SRC / "base.parquet", columns=["ticker", "date", "close", "closeadj", "volume"])
    assert x.date.max() <= LAST
    w = {c: x.pivot(index="date", columns="ticker", values=c).astype("float64") for c in ("close", "closeadj", "volume")}
    listed = w["closeadj"].notna()
    trade = w["volume"].gt(0) & listed
    p = w["closeadj"].where(trade).ffill()
    day = p / p.shift(1) - 1
    calm = day["SPY"].abs() < 0.03
    nxt = p.shift(-1) / p.shift(1) - 1
    fault = (day.abs() > 0.10) & (nxt.abs() < 0.25 * day.abs()) & calm.to_numpy()[:, None]
    p = p.mask(fault).ffill()
    usd = (w["close"] * w["volume"]).where(listed)
    enter = (trade.rolling(21, min_periods=1).sum() >= 15) & (usd.rolling(21, min_periods=15).mean() >= 50_000)
    leave = (trade.rolling(63, min_periods=63).sum() < 6)
    st = pd.DataFrame(np.where(leave, 0.0, np.where(enter, 1.0, np.nan)), index=p.index, columns=p.columns).ffill().fillna(0).astype(bool) & listed
    per = p.index.to_period("W-FRI")
    wk = p.index.to_series().groupby(per).max().to_numpy()
    q, on = p.loc[wk], st.loc[wk]
    last = listed.groupby(per).any()
    last.index = q.index
    r = (q / q.shift(1) - 1).where(on.shift(1, fill_value=False) & last)
    if say:
        big = (usd.rolling(21, min_periods=15).mean() >= 1_000_000).loc[wk].shift(1, fill_value=False)
        big.to_parquet(OUT / "big.parquet")                  # a million dollars a day, known the week before
        ever = r.notna().any()
        print("funds", r.shape[1], "ever in", int(ever.sum()), "faults mended", int(fault.sum().sum()), "first week in after launch, sessions, middle", float((r.notna().idxmax()[ever] - listed.idxmax()[ever]).dt.days.median()), "calendar days")
    return r


def leads(r: pd.DataFrame, rf: pd.Series, names: pd.Series, funds: list[str], menu: list[str]) -> tuple[pd.DataFrame, pd.DataFrame]:
    ex = r.sub(rf, axis=0)
    m = ex[menu].to_numpy()
    idx = r.index
    out, share = {}, {}
    for f in funds:
        y = ex[f].to_numpy()
        have = np.flatnonzero(~np.isnan(y))
        if len(have) == 0:
            continue
        a, z = have[0], have[-1]
        d = np.full(len(y), np.nan)
        w = first_mix(y[a:a + LEAST], ex[NARROW].to_numpy()[a:a + LEAST], names[f], menu)
        gross = np.full(len(y), np.nan)
        for t in range(a, z + 1):
            lo = max(a, t - BACK)
            if t - a >= LEAST and (t - a - LEAST) % RENEW == 0 and np.isfinite(y[lo:t]).sum() >= LEAST:
                yy, mm = y[lo:t], m[lo:t]                    # weeks before t only
                ok = ~np.isnan(yy)
                use = ~np.isnan(mm[ok]).any(axis=0)
                w = np.zeros(len(menu))
                w[use] = fit(mm[ok][:, use], yy[ok])
            mt = np.where(w != 0, m[t], 0.0)
            d[t] = y[t] - float(np.nansum(w * mt))
            gross[t] = w.sum()
        out[f], share[f] = d, gross
    return pd.DataFrame(out, index=idx), pd.DataFrame(share, index=idx)


def four(x: pd.Series) -> np.ndarray:
    """Sums of four weeks in a row, to let neighbouring weeks speak together."""
    v = x.dropna().to_numpy()
    v = v[len(v) % 4:]
    return v.reshape(-1, 4).sum(1)


def kind_series(L: pd.DataFrame, kind: pd.Series, least: int = 3) -> tuple[pd.DataFrame, pd.DataFrame]:
    k = kind.reindex(L.columns)
    n = L.notna().T.groupby(k).sum().T
    s = L.T.groupby(k).mean().T
    return s.where(n >= least), n


if __name__ == "__main__":
    what = sys.argv[1]
    if what == "build":
        sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "models"))
        from r08_form import bills
        k = pd.read_parquet(OUT / "kinds.parquet").set_index("ticker")
        r = weekly(say=True)
        b = bills()
        rf = ((1 + b.reindex(r.index, method="ffill")) ** (7 / 365.25) - 1).shift(1).fillna(0)   # the rate of the week before
        assert r.index.max() <= LAST and rf.abs().max() < 0.002, rf.describe()
        ended = k.index[k.ended]
        for f in ended.intersection(r.columns):              # an ending is paid half a point under the last price (assumed, as in models-r08)
            i = r[f].last_valid_index()
            if i is not None:
                r.loc[i, f] -= CLOSE_COST
        keep = ~k.kind.str.startswith("P ") | k.kind.str.endswith("plain")      # plain kinds go through the same machine as a control
        funds = [f for f in k.index[keep] if f in r.columns and r[f].notna().any() and f not in WIDE]
        (r["SPY"] - rf).to_frame("market").to_parquet(OUT / "market.parquet")
        for tag, menu in (("narrow", NARROW), ("wide", WIDE)):
            L, g = leads(r, rf, k.name, funds, menu)
            L.to_parquet(OUT / f"leads_{tag}.parquet")
            g.to_parquet(OUT / f"gross_{tag}.parquet")
            print(tag, "funds", L.shape[1], "fund weeks", int(L.notna().sum().sum()))
    if what == "counts":
        k = pd.read_parquet(OUT / "kinds.parquet").set_index("ticker")
        rows = {}
        for tag in ("narrow", "wide"):
            L = pd.read_parquet(OUT / f"leads_{tag}.parquet").loc[START:]
            s, n = kind_series(L, k.kind)
            for c in s.columns:
                v = s[c].dropna()
                if not len(v):
                    continue
                v = v - v.mean()                             # the mean is thrown away unseen
                f4 = four(v)
                sw = f4.std(ddof=1) * np.sqrt(13) * 100
                yrs = len(v) / 52.18
                rows.setdefault(c, {}).update({"from": str(v.index[0].date()), "to": str(v.index[-1].date()), "years": round(yrs, 1), "funds_mid": int(n[c].loc[v.index].median()), f"swing_{tag}": round(sw, 1), f"err_{tag}": round(sw / np.sqrt(yrs), 2)})
        t = pd.DataFrame(rows).T.sort_values("years", ascending=False)
        print(t.to_string())
