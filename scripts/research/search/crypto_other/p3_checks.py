# ruff: noqa: E501, B023
"""Third pass, checks of part 1: nothing reads later data; other start dates; one day later; the years 2015 to 2017;
and the rules RUN AGAIN on resampled prices (the figures of p3_limiters resample the finished returns, which keeps every
lucky exit of the real path; this does not). Writes p3_checks.csv."""
import sys

import numpy as np
import p3_lib as p
import p3_limiters as q
import pandas as pd
from check_protection import tipp

KEYS = ["a BTC, 28-day trend", "b co09 on BTC and ETH", "b' co09 on BTC", "c LT36, 20 coins, sized", "c' LT36 without sizing", "c' nine speeds on BTC",
        "e BTC, volatility 60%", "f BTC, trend and volatility 60%", "g five, own trend", "g five, co09", "g five, trend and volatility"]


def look_ahead(t: dict) -> None:
    """Noise in every price, volume and flag after a moment must not move a target up to it."""
    at = int(np.flatnonzero(p.T == pd.Timestamp("2021-06-15"))[0])
    g = np.random.default_rng(3)
    keep = p.P.copy(), p.X.copy(), p.VOL.copy(), p.ELIG.copy()
    noise = np.exp(g.normal(0, 0.5, p.P[at + 1:].shape))
    p.P[at + 1:] *= noise
    p.X[p.PRE + at + 1:] *= noise
    p.VOL[at + 1:] *= noise
    p.ELIG[at + 1:] &= g.random(noise.shape) < 0.5
    q.up, q.sig30, q.sig90 = p.past(28) > 0, p.vol(30), p.vol(90)
    n = q.rules()
    moved = 0
    for k, (x, _, _) in t.items():
        for a, b in zip(x if isinstance(x, list) else [x], n[k][0] if isinstance(x, list) else [n[k][0]], strict=True):
            assert np.allclose(a[: at + 1], b[: at + 1], equal_nan=True), k
            moved += not np.allclose(a[at + 1:], b[at + 1:], equal_nan=True)
    for a, b in zip((p.P, p.X, p.VOL, p.ELIG), keep, strict=True):
        a[:] = b
    q.up, q.sig30, q.sig90 = p.past(28) > 0, p.vol(30), p.vol(90)
    print("look-ahead: no target up to the cut moved;", moved, "tables moved after it")


def daily_rules(b: np.ndarray, half: np.ndarray, warm: int) -> dict:
    """Net daily returns of the Bitcoin rules on resampled days (day x path), decided a day before the trade."""
    n = len(b)
    lv = np.vstack([np.ones(b.shape[1]), np.cumprod(1 + b, axis=0)])
    known = lv[:-2]                                                  # row i: the close known when day i+1's holding is set
    f = pd.DataFrame(lv)
    trend = np.zeros(b.shape)
    trend[29:] = known[28:] > known[:-28]
    s = pd.DataFrame(b).rolling(30).std().to_numpy() * 365 ** .5
    vol = np.zeros(b.shape)
    vol[2:] = np.nan_to_num(np.minimum(1, 0.6 / s[:-2]))
    state = np.zeros(lv.shape)
    for k in (5, 10, 20, 30, 60, 90, 150, 250, 360):
        hi, lo = f.rolling(k).max().to_numpy(), f.rolling(k).min().to_numpy()
        mid, inside, stop = (hi + lo) / 2, np.zeros(b.shape[1], bool), np.full(b.shape[1], -np.inf)
        for i in range(k, len(lv)):
            stop = np.where(inside, np.fmax(stop, mid[i]), stop)
            leave = inside & (lv[i] < stop)
            enter = ~inside & (lv[i] >= hi[i])
            inside = (inside & ~leave) | enter
            stop = np.where(enter, mid[i], stop)
            state[i] += inside / 9
    speeds = np.zeros(b.shape)
    speeds[1:] = state[:-2]
    out = {}
    for name, w in {"a": trend, "e": vol, "f": trend * vol, "c' BTC": speeds}.items():
        out[name] = (w * b - np.abs(np.diff(w, axis=0, prepend=0)) * 10.5e-4)[warm:]
    out["b"] = tipp(half[warm:], bps=10.5)[0]
    out["b' BTC"] = tipp(b[warm:], bps=10.5)[0]
    assert n == len(out["a"]) + warm
    return out


def again(block: int, paths: int = 1000) -> dict:
    """Rules run again on paths of ``block`` whole months: the owner's money measure against Bitcoin held."""
    rb, re = (pd.Series(p.P[p.S0 - 4:, j], p.T[p.S0 - 4:]).iloc[::4].pct_change().dropna() for j in (p.BTC, p.ETH))
    r = pd.DataFrame({"b": rb.to_numpy(), "e": re.to_numpy()}, rb.index - pd.Timedelta(days=1)).loc["2018-01-03":]
    m = (r.index.year * 12 + r.index.month).to_numpy()
    rows = [np.flatnonzero(m == k) for k in np.unique(m)]
    g, warm, size = np.random.default_rng(5), 400, 400 + len(r)
    at = np.empty((size, paths), int)
    for j in range(paths):
        x = [rows[(a + k) % len(rows)] for a in g.integers(0, len(rows), 110 // block + 1) for k in range(block)]
        at[:, j] = np.concatenate(x)[:size]
    b, h = r["b"].to_numpy()[at], r.mean(axis=1).to_numpy()[at]
    hold = p.figures(b[warm:])
    out = {}
    for k, x in daily_rules(b, h, warm).items():
        ret, dd = p.figures(x)
        out[k] = ((ret >= hold[0]) & (dd >= hold[1] * 2 / 3)).mean(), (ret >= hold[0]).mean(), (dd >= hold[1] * 2 / 3).mean(), np.median(ret), np.median(dd)
    print(f"\nrules run again, blocks of {block} months: both, return, loss, median return, median loss; Bitcoin {np.median(hold[0]):.0%} {np.median(hold[1]):.0%}")
    print(pd.DataFrame(out).T.round(2).to_string(header=False))
    return out


def main():
    t = q.rules()
    look_ahead(t)
    rows = []

    def add(case, k, r, h, seen=""):
        a, b = p.figures(r), p.figures(h)
        rows.append({"case": case, "rule": k, "ret": a[0], "dd": a[1], "btc_ret": b[0], "btc_dd": b[1], "money": a[0] >= b[0] and a[1] >= b[1] * 2 / 3})
        if "--log" in sys.argv:
            p.log(f"p3-{k[0]}", f"check {k}: {case}", "to 2024-12-31", f"net {a[0]:.1%} dd {a[1]:.0%}; Bitcoin {b[0]:.1%} {b[1]:.0%}")

    for s in pd.date_range("2018-07-01", "2023-01-01", freq="6MS"):
        i = int(np.flatnonzero(p.T == s)[0])
        h = p.book(t["hold BTC"][0], p.D[:1], band=9, start=i)["r"].to_numpy()
        for k in KEYS:
            x, bk, kw = t[k]
            add(f"start {s:%Y-%m}", k, p.book(x, bk, **kw, start=i)["r"].to_numpy(), h)
    h = p.book(t["hold BTC"][0], p.D[:1], band=9)["r"].to_numpy()
    for k in KEYS:
        x, bk, kw = t[k]
        add("one day later", k, p.book(x, bk, **kw, lag=8)["r"].to_numpy(), h)
    # Bitcoin alone on Bitstamp, 2015 to 2017: outside the programme's years, not blind for trend
    old = p._hourly("bitstamp_hourly.parquet", "BTC").loc[:"2018-01-01"].iloc[::24].pct_change().dropna().to_numpy()
    warm = 400
    b = np.r_[old][:, None]
    for k, x in daily_rules(b, b, warm).items():
        if k != "b":
            add("Bitstamp Feb 2016 to 2017", k, x[:, 0], b[warm:, 0])
    f = pd.DataFrame(rows)
    f.round(4).to_csv(p.tables.Path(__file__).with_name("p3_checks.csv"), index=False)
    s = f[f["case"].str.startswith("start")]
    print(s.pivot(index="rule", columns="case", values="ret").round(2).to_string())
    print(s.pivot(index="rule", columns="case", values="dd").round(2).to_string())
    print(s.drop_duplicates("case")[["case", "btc_ret", "btc_dd"]].round(2).to_string())
    print(s.groupby("rule")["money"].agg(["sum", "count"]))
    print(f[~f["case"].str.startswith("start")].round(2).to_string())
    for block in (1, 3, 12):
        z = again(block)
        if "--log" in sys.argv:
            for k, v in z.items():
                p.log(f"p3-{k[0]}", f"check {k}: rules run again on resampled months, blocks {block}", "2018..2024", f"owner's money measure {v[0]:.0%}, return {v[1]:.0%}, loss {v[2]:.0%}")


if __name__ == "__main__":
    main()
