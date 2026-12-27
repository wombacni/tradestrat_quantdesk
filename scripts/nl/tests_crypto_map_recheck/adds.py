"""What the trend books of T1 add: alpha with Newey-West t on other books, own regression code."""

from __future__ import annotations

import numpy as np
import pandas as pd
from common import WORK
from trend import Days, book, weights


def alpha(y: np.ndarray, x: np.ndarray, lags: int) -> tuple[float, float]:
    """(intercept a year, its t) with a Bartlett kernel."""
    z = np.c_[np.ones(len(y)), x]
    inv = np.linalg.inv(z.T @ z)
    b = inv @ z.T @ y
    u = z * (y - z @ b)[:, None]
    s = u.T @ u
    for k in range(1, lags + 1):
        g = u[k:].T @ u[:-k]
        s += (1 - k / (lags + 1)) * (g + g.T)
    cov = inv @ s @ inv * len(y) / (len(y) - z.shape[1])
    return float(b[0] * 365), float(b[0] / cov[0, 0] ** 0.5)


def slices(pick, m):
    w = pick / np.maximum(pick.sum(axis=1), 1)[:, None]
    c = np.vstack([np.zeros((1, w.shape[1])), np.cumsum(w, axis=0)])
    e = np.arange(len(w)) + 1
    return np.maximum(c[e] - c[np.maximum(e - m, 0)], 0) / m


def end_fifth(d, x, high, least=25):
    """The best or worst fifth. The plan asks for five coins in the top and in the bottom fifth of
    the row; that is the case from 25 coins on. ``least=20``: held from 20 coins on."""
    v = pd.DataFrame(np.where(d.use & np.isfinite(x), x, np.nan))
    r = v.rank(axis=1, method="first").to_numpy()
    n = np.isfinite(r).sum(axis=1)[:, None]
    t = np.floor((np.nan_to_num(r, nan=1) - 1) * 5 / np.maximum(n, 1))
    return np.isfinite(r) & (t == (4 if high else 0)) & (n >= least)


def main():
    d = Days()
    net = pd.read_pickle(WORK / "paths.pickle")
    first = int(np.flatnonzero(d.day == net.index[0])[0])
    p28 = d.past(28)
    rising = d.use & (p28 > 0)
    rising[:, [d.btc, d.eth]] = False
    share = 1 / np.maximum(d.use.sum(axis=1), 1)[:, None]
    other = {
        "all coins": d.use * share,
        "trend 28 unsized": rising * share,
        "last week's losers": slices(end_fifth(d, d.past(7), False), 7),
        "28-day winners": slices(end_fifth(d, p28, True), 7),
    }
    books = {k: book(d, w) for k, w in other.items()}
    btc = net["Bitcoin held"].to_numpy()
    btc_trend = net["Bitcoin above its price 28 days ago (not a planned test)"].to_numpy()
    # the run's comparison books begin in March 2020, the first month with 20 eligible coins
    broad, late = (int(np.argmax(net.index >= x)) for x in ("2020-03-02", "2021-01-01"))
    out = []
    for n in (7, 14, 28, 56, 112):
        own = book(d, weights(d, n)[0])
        for kind in ("gross", "net"):
            y = own[kind][first:]
            x = np.c_[tuple(v[kind][first:] for v in books.values())]
            three = x[:, [0, 2, 3]]
            for against, z in (
                ("the plan's four books", x),
                ("the same without trend 28", three),
                ("all coins", x[:, :1]),
                ("Bitcoin", btc[:, None]),
                ("Bitcoin, Ether, all coins", np.c_[btc, net["Ether held"], x[:, 0]]),
                ("Bitcoin and 28-day trend on Bitcoin", np.c_[btc, btc_trend]),
            ):
                a, t = alpha(y, z, 28)
                out.append(
                    {
                        "cell": f"T1_L_n{n}d",
                        "returns": kind,
                        "against": against,
                        "alpha_a_year": a,
                        "t": t,
                        "t_since_mar_2020": alpha(y[broad:], z[broad:], 28)[1],
                        "t_2021_on": alpha(y[late:], z[late:], 28)[1],
                    }
                )
    # how much hangs on the crash of March 2020: with 20 to 24 eligible coins the books of the
    # losers and the winners are empty by the plan's least group size; without it they hold coins
    own = book(d, weights(d, 28)[0])
    frail = []
    for least in (25, 20):
        loose = [other["all coins"], slices(end_fifth(d, d.past(7), False, least), 7),
                 slices(end_fifth(d, p28, True, least), 7)]
        for start in ("2020-03-02", "2020-04-01", "2020-07-01", "2021-01-01"):
            k = int(np.flatnonzero(d.day == start)[0])
            for kind in ("gross", "net"):
                made = []
                for w in loose:
                    w = w.copy()
                    w[: k if start == "2020-03-02" else 0] = 0
                    made.append(book(d, w)[kind][k:])
                a, t = alpha(own[kind][k:], np.c_[tuple(made)], 28)
                frail.append({"books_hold_from_coins": least, "from": start, "returns": kind,
                              "alpha_a_year": a, "t": t})
    pd.DataFrame(frail).to_csv(WORK / "adds_frail.csv", index=False)
    print(pd.DataFrame(frail).round(3).to_string())
    t = pd.DataFrame(out)
    t.to_csv(WORK / "adds.csv", index=False)
    print(t.round(3).to_string())
    k = [
        "T1, 14 days",
        "T1, 28 days",
        "Bitcoin held",
        "all eligible coins, equal weight, daily",
        "Bitcoin above its price 28 days ago (not a planned test)",
    ]
    print(net[k].corr().round(2).to_string())
    x = net["T1, 28 days"] - net["T1, 14 days"]
    print("28 minus 14 days, bp a day", x.mean() * 1e4, "t", x.mean() / x.std() * len(x) ** 0.5)


if __name__ == "__main__":
    main()
