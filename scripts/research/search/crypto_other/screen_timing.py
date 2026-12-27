# ruff: noqa: E501, E731, E402, I001, B008, B023, B007
"""Screens of ideas that time Bitcoin and Ether (variants.yaml: co02 to co06, co08 to co10, co12, co13)."""
import sys

import numpy as np
import pandas as pd

import base as b
from base import GRID, H

P = b.majors()
D = P[P.index.hour == 0]
RF = b.bills()
INC = pd.DataFrame(0.0, GRID, P.columns)


def both(e: pd.Series) -> pd.DataFrame:
    """Half of each coin while e is 1."""
    return pd.DataFrame({c: 0.5 * e.astype(float).fillna(0) for c in P.columns}, GRID)


def clock(mask) -> pd.Series:
    return pd.Series(np.asarray(mask, float), GRID)


def month_window(before: int, after: int) -> pd.Series:
    """Days from ``before`` last days of a month to the first ``after`` days of the next. Row t is held t to t+1h."""
    d = GRID.normalize()
    left = d.days_in_month - d.day
    return clock((left < before) | (d.day <= after))


def expiry(offset_from: int, offset_to: int) -> pd.Series:
    out = pd.Series(0.0, GRID)
    for m in pd.date_range("2015-01-01", "2025-01-01", freq="MS"):
        last = m + pd.offsets.MonthEnd(0)
        fri = last - pd.Timedelta(days=(last.day_of_week - 4) % 7) + 8 * H
        out.loc[fri + offset_from * H: fri + (offset_to - 1) * H] = 1.0
    return out


def weekend():
    """Weekend return per Sunday 22:00 UTC, mean of the two coins."""
    fri, sun = P[(P.index.day_of_week == 4) & (P.index.hour == 21)], P[(P.index.day_of_week == 6) & (P.index.hour == 22)]
    f = fri.reindex(sun.index - 49 * H).to_numpy()
    return pd.Series((sun.to_numpy() / f - 1).mean(axis=1), sun.index)


def hold_after(sig: pd.Series, start: int, length: int) -> pd.Series:
    out = pd.Series(0.0, GRID)
    for t in sig.index[sig.fillna(False)]:
        out.loc[t + start * H: t + (start + length - 1) * H] = 1.0
    return out


def rotation(n: int, cash: bool) -> pd.DataFrame:
    r = D / D.shift(n) - 1
    r = r[r.index.day_of_week == 0]
    w = pd.DataFrame(0.0, r.index, P.columns)
    w["ETH"] = (r["ETH"] > r["BTC"]).astype(float)
    w["BTC"] = 1 - w["ETH"]
    if cash:
        w = w.where(r > 0, 0.0)
    w.index = w.index + 24 * H
    return w.reindex(GRID, method="ffill").fillna(0)


def trend28() -> pd.DataFrame:
    s = (D > D.shift(28)).astype(float) * 0.5
    s.index = s.index + 24 * H
    return s.reindex(GRID, method="ffill").fillna(0)


def premium():
    usdt = b.tables.tether(b.COIN_END)          # dated by the day covered: known at the next 00:00
    usdt.index = usdt.index + pd.Timedelta(days=1)
    bn = b.archive("spot", "close", ["BTC"]).iloc[:, 0]
    bn = bn[bn.index.hour == 0]
    prem = D["BTC"].reindex(bn.index) / (bn * usdt.reindex(bn.index)) - 1
    up = lambda s: (s.rolling(7).mean() > s.rolling(90).mean()).where(s.rolling(90).count() == 90)
    return up(usdt.loc["2017-10-01":]), up(prem)


def protect(own: bool) -> pd.Series:
    """Exposure by the fall from the 365-day high, of holding or of the rule's own value; decided a day before."""
    d = b.account(P.loc[b.START:], both(clock(np.ones(len(GRID)))).loc[b.START:], 26)[0]
    d = d[d.index.hour == 0]
    r, e, v, path, want, out = d.pct_change().fillna(0).to_numpy(), 1.0, 1.0, [], [], []
    for i in range(len(d)):
        v *= 1 + e * r[i]
        path.append(v)
        c = v / max(path[-365:]) if own else d.iloc[i] / d.iloc[max(0, i - 364): i + 1].max()
        want.append(float(np.clip(2.5 * (c - 0.6), 0, 1)))
        w = want[i - 1] if i else 1.0
        if abs(w - e) > 0.1 or (w in (0.0, 1.0) and w != e):
            e = w
        out.append(e)
    return pd.Series(out, d.index)


def funds():
    q, u = b.fund("QQQ"), b.fund("UUP")
    stamp = lambda s: pd.Series(s.to_numpy(), pd.DatetimeIndex(s.index.normalize()).as_unit("ns") + 24 * H)
    a = stamp((q["adj_close"] > q["adj_close"].rolling(50).mean()).astype(float))   # known 21 UTC, stamped 24 UTC
    c = stamp((u["adj_close"] < u["adj_close"].rolling(50).mean()).astype(float))
    up = stamp(q["adj_close"].pct_change() > 0)
    e = pd.Series(0.0, GRID)
    for t in up.index[up]:
        e.loc[t: t + 23 * H] = 1.0
    return b.lagged(a), e, b.lagged(c)


def sessions(us: bool) -> pd.Series:
    r = np.log(P).diff().mean(axis=1)
    inside = pd.Series((GRID.hour > 14) & (GRID.hour <= 21) & (GRID.day_of_week < 5), GRID)
    x = r.where(inside if us else ~inside, 0.0).rolling(28 * 24).sum()
    return b.lagged((x[x.index.hour == 0] > 0).astype(float))


def vol_state(below: bool) -> pd.Series:
    r = np.log(D).diff().mean(axis=1)
    s = r.rolling(5).std() < r.rolling(60).std()
    return b.lagged((s if below else ~s).where(r.rolling(60).count() == 60).astype(float))


def rules() -> dict:
    h = GRID.hour
    wk = weekend()
    out_we = ~(((GRID.day_of_week == 4) & (h >= 21)) | (GRID.day_of_week >= 5))
    usdt, prem = premium()
    fa, fb, fc = funds()
    f = {"end": b.FUND_END + pd.Timedelta(days=1)}
    late = {"start": pd.Timestamp("2018-01-15")}
    B = b.lagged
    return {
        "known trend28": (trend28(), {}),
        "co02 a": (both(clock((h >= 21) & (h < 23))), {}), "co02 b": (both(clock((h >= 14) & (h < 21))), {}),
        "co02 c": (both(clock(h < 8)), {}),
        "co03 a": (both(hold_after(wk < 0, 2, 24)), {}), "co03 b": (both(hold_after(wk < 0, 2, 117)), {}),
        "co03 c": (both(clock(out_we)), {}),
        "co04 a": (both(month_window(1, 3)), {}), "co04 b": (both(month_window(3, 5)), {}),
        "co05 a": (both(expiry(0, 72)), {}), "co05 b": (both(expiry(-72, 0)), {}),
        "co06 a": (rotation(28, False), {}), "co06 b": (rotation(28, True), {}), "co06 c": (rotation(90, False), {}),
        "co08 a": (both(B(usdt.astype(float))), late), "co08 b": (both(B(prem.astype(float))), late),
        "co08 c": (both(B(usdt.astype(float) * prem.astype(float))), late),
        "co09 a": (both(protect(False).reindex(GRID, method="ffill")), {}),
        "co09 b": (both(protect(True).reindex(GRID, method="ffill")), {}),
        "co10 a": (both(fa), f), "co10 b": (both(fb), f), "co10 c": (both(fc), f),
        "co12 a": (both(sessions(True)), {}), "co12 b": (both(sessions(False)), {}),
        "co13 a": (both(vol_state(True)), {}), "co13 b": (both(vol_state(False)), {}),
    }


if __name__ == "__main__":
    known = b.daily(b.account(P.loc[b.START:], trend28().loc[b.START:], 26)[0])
    rows = []
    for name, (w, kw) in rules().items():
        k = b.judge(name, P, w, RF, None if name.startswith("known") else known, **kw)
        rows.append(k)
        if "--log" in sys.argv:
            b.log(name[:4].strip(), name[-1] if name[0] == "c" else "comparator", f"{k['from']}..{k['to']}",
                  f"net {k['ret']:.1%} S {k['sharpe']:.2f} dd {k['maxdd']:.0%} alpha t {k['alpha_t']:.1f} shift p {k['shift_p']:.2f}")
    t = pd.DataFrame(rows).set_index("rule")
    t.round(4).to_csv(b.Path(__file__).with_name("timing.csv"))
    pd.set_option("display.width", 250, "display.max_columns", 50)
    pc = ["expo", "ret", "vol", "maxdd", "ret_2x", "hold_ret", "hold_dd", "same_expo_ret", "same_expo_dd", "alpha", "alpha_known", "gross_y"]
    show = t.copy()
    show[pc] = (show[pc] * 100).round(1)
    print(show.drop(columns=["from", "to"]).round(2).T.to_string())
