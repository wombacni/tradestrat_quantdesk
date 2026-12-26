# ruff: noqa: E501, E731, E402, I001, B008, B023, B007
"""Robustness of co09 b (exposure by the rule's own fall from its high): settings around it, start dates, other coins,
resampled histories. Every cell is a look and is logged. Daily arithmetic, decided a day before the trade, 26 bp a side."""
import sys

import numpy as np
import pandas as pd

import base as b

YEAR = 365.25


def tipp(r: np.ndarray, window=365, floor=0.6, step=0.1, lag=1, bps=26.0, own=True):
    """r: daily returns of the base. (net daily returns, exposure held). Vector form over paths in the second axis."""
    r = r[:, None] if r.ndim == 1 else r
    n, m = r.shape
    v, e = np.ones(m), np.ones(m)
    path, wants, net, held = np.ones((n + 1, m)), np.ones((n + 1, m)), np.zeros((n, m)), np.zeros((n, m))
    level = np.vstack([np.ones(m), np.cumprod(1 + r, axis=0)])
    for i in range(n):
        held[i] = e
        g = e * r[i]
        e2 = e * (1 + r[i]) / (1 + g)                                   # exposure drifts with the price
        v = v * (1 + g)
        path[i + 1] = v
        x = path if own else level
        c = x[i + 1] / x[max(0, i + 2 - window): i + 2].max(axis=0)
        wants[i + 1] = np.clip((c - floor) / (1 - floor), 0, 1)
        w = wants[max(0, i + 1 - lag)]
        go = (np.abs(w - e2) > step) | (((w == 0) | (w == 1)) & (np.abs(w - e2) > 1e-9))
        cost = np.where(go, np.abs(w - e2), 0) * bps / 1e4
        v = v * (1 - cost)
        path[i + 1] = v
        net[i] = (1 + g) * (1 - cost) - 1
        e = np.where(go, w, e2)
    return net, held


def trend(r: np.ndarray, n=28, bps=26.0):
    r = r[:, None] if r.ndim == 1 else r
    lv = np.vstack([np.ones(r.shape[1]), np.cumprod(1 + r, axis=0)])
    s = np.zeros_like(r)
    s[n + 1:] = lv[n: -2] > lv[: -n - 2]                                # known a day before the return begins
    return s * r - np.abs(np.diff(s, axis=0, prepend=0)) * bps / 1e4, s


def fig(x: np.ndarray) -> tuple:
    v = np.cumprod(1 + x, axis=0)
    dd = (v / np.maximum(np.maximum.accumulate(v, axis=0), 1) - 1).min(axis=0)
    return v[-1] ** (YEAR / len(x)) - 1, dd, x.mean(axis=0) / x.std(axis=0) * YEAR ** .5


def base_returns(p: pd.DataFrame, start) -> pd.Series:
    d = p[p.index.hour == 0].loc[start:]
    return d.pct_change().dropna().mean(axis=1)


def line(name, r, **kw):
    net, held = tipp(r.to_numpy(), **kw)
    a, h = fig(net), fig(r.to_numpy()[:, None])
    s = fig(r.to_numpy()[:, None] * held.mean())
    bb, t = b.nw(net[:, 0], np.column_stack([r.to_numpy(), trend(r.to_numpy())[0][:, 0]]))
    b1, t1 = b.nw(net[:, 0], r.to_numpy()[:, None])
    return {"case": name, "ret": a[0][0], "dd": a[1][0], "S": a[2][0], "hold": h[0][0], "hold_dd": h[1][0], "hold_S": h[2][0],
            "expo": held.mean(), "same_ret": s[0][0], "same_dd": s[1][0], "t_hold": t1[0], "t_hold_trend": t[0]}


def old_coin(c: str) -> pd.Series:
    first = {"EOS": "2018-02-16"}.get(c, "2017-09-01")
    d = pd.read_parquet(b.STORE / "ext/crypto/clean/kraken_daily.parquet", columns=["date", "close", "volume"],
                        filters=[("coin", "==", c), ("date", "<=", b.COIN_END.to_pydatetime())]).set_index("date")["close"]
    return d.sort_index().reindex(pd.date_range(first, b.COIN_END)).ffill().pct_change().dropna()


def main():
    P = b.majors()
    r = base_returns(P, b.START)
    rows = [line("as screened", r)]
    for w in (180, 270, 365, 540, 730):
        for f in (0.5, 0.6, 0.7):
            rows.append(line(f"window {w} floor {f}", r, window=w, floor=f))
    rows += [line("two days late", r, lag=2), line("double cost", r, bps=52)]
    for s in pd.date_range("2016-10-01", "2022-01-01", freq="6MS"):
        rows.append(line(f"start {s.date()}", r.loc[s:]))
    rows += [line("BTC alone", base_returns(P[["BTC"]], b.START)), line("ETH alone", base_returns(P[["ETH"]], b.START)),
             line("BTC 2015 to Mar 2016", base_returns(P[["BTC"]], "2015-01-10").loc[:"2016-04-01"])]
    for c in ("LTC", "XRP", "XMR", "BCH", "ETC", "DASH", "ZEC", "EOS"):
        rows.append(line(c, old_coin(c)))
    t = pd.DataFrame(rows).set_index("case")
    t.round(4).to_csv(b.Path(__file__).with_name("protection.csv"))
    print((t * [100, 100, 1, 100, 100, 1, 100, 100, 100, 1, 1]).round(2).to_string())
    if "--log" in sys.argv:
        for k, x in t.iterrows():
            b.log("co09", f"b check: {k}", "to 2024-12-31", f"ret {x.ret:.1%} dd {x.dd:.0%} hold {x.hold:.1%} dd {x.hold_dd:.0%} t {x.t_hold:.1f}")
    # resampled histories: circular blocks; the owner's measure = return at least holding's AND loss at most two thirds of it
    g, x = np.random.default_rng(7), r.to_numpy()
    for block in (1, 30, 90, 365):
        k = -(-len(x) // block)
        at = (g.integers(0, len(x), (k, 2000))[:, None, :] + np.arange(block)[None, :, None]).reshape(-1, 2000)[: len(x)] % len(x)
        z = x[at]
        h = fig(z)
        for name, (net, held) in {"tipp": tipp(z), "trend28": trend(z)}.items():
            a, s = fig(net), fig(z * held.mean(axis=0))
            print(f"blocks {block:3d} {name}: owner's measure {((a[0] >= h[0]) & (a[1] >= h[1] * 2 / 3)).mean():.0%}; return above holding "
                  f"{(a[0] >= h[0]).mean():.0%}; loss at most 2/3 {(a[1] >= h[1] * 2 / 3).mean():.0%}; against same exposure: return better "
                  f"{(a[0] > s[0]).mean():.0%}, loss smaller {(a[1] > s[1]).mean():.0%}; medians ret {np.median(a[0]):.0%} hold {np.median(h[0]):.0%} "
                  f"dd {np.median(a[1]):.0%} hold {np.median(h[1]):.0%} same exposure ret {np.median(s[0]):.0%} dd {np.median(s[1]):.0%}")


if __name__ == "__main__":
    main()
