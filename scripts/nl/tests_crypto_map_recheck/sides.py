"""Long books and short sides of the sorts on perpetuals (B4) and of the day's extremes (K2) and
heavy volume (K5) where they could be sold short: on perpetuals, with funding charged."""

from __future__ import annotations

import numpy as np
import pandas as pd
from common import WORK, Rows, mean, tile
from prep import due, table
from sorts import fifths

BP, DAY = 1e4, 6


def four_hours(market: str, r: Rows) -> tuple[np.ndarray, np.ndarray]:
    """(price change, funding) from the fill of a row to the fill of the next one, 4 hours later."""
    n = r.use.shape[1]
    price, fund = np.full((len(r.t), n), np.nan, np.float32), np.zeros((len(r.t), n), np.float32)
    for j in range(n):
        o, c, k, hs = (np.array(table(market, x)[j]) for x in ("open", "close", "trades", "hs"))
        on = k > 0
        if not on.any():
            continue
        over = np.flatnonzero(on)[-1] < len(on) - 121
        got, _ = due(o, on, c, hs, over, 24)
        a = r.t + 2
        ok = a + 4 < len(got)
        with np.errstate(all="ignore"):
            price[ok, j] = got[a[ok] + 4] / got[a[ok]] - 1
        if market == "um":
            paid = np.cumsum(np.nan_to_num(np.array(table(market, "funding")[j])), dtype=float)
            fund[ok, j] = paid[a[ok] + 3] - paid[a[ok] - 1]
    return np.nan_to_num(price), fund


def slices(pick: np.ndarray, m: int) -> np.ndarray:
    """Equal weight inside a decision, the last m decisions share the account."""
    w = pick / np.maximum(pick.sum(axis=1), 1)[:, None]
    c = np.vstack([np.zeros((1, w.shape[1])), np.cumsum(w, axis=0)])
    e = np.arange(len(w)) + 1
    return np.maximum(c[e] - c[np.maximum(e - m, 0)], 0) / m


def like(r: Rows, w: np.ndarray, picks: np.ndarray, m: int) -> np.ndarray:
    """The same weight in every size class, spread over all eligible coins of the class."""
    own = picks / np.maximum(picks.sum(axis=1), 1)[:, None]
    out = np.zeros(own.shape)
    for g in range(3):
        k = r.use & (r.cls == g)
        share = (own * (r.cls == g)).sum(axis=1)[:, None]
        out += np.where(k, share / np.maximum(k.sum(axis=1), 1)[:, None], 0)
    c = np.vstack([np.zeros((1, w.shape[1])), np.cumsum(out, axis=0)])
    e = np.arange(len(w)) + 1
    return (c[e] - c[np.maximum(e - m, 0)]) / m


def turnover(w: np.ndarray, ret: np.ndarray) -> np.ndarray:
    g = (w * ret).sum(axis=1)
    drift = np.zeros(w.shape)
    drift[1:] = w[:-1] * (1 + ret[:-1]) / (1 + g[:-1])[:, None]
    return np.abs(w - drift)


def interval(x: np.ndarray, block: int = 28, runs: int = 10000) -> tuple[float, float]:
    rng = np.random.default_rng(1)
    s = rng.integers(0, len(x), (runs, -(-len(x) // block)))
    c = np.r_[0, np.cumsum(np.r_[x, x[:block]])]
    m = (c[s + block] - c[s]).sum(axis=1) / (s.shape[1] * block)
    return tuple(np.quantile(m, [0.025, 0.975]) * BP)


def daily(r: Rows, x: np.ndarray) -> pd.Series:
    return pd.Series(x, index=(r.time + pd.Timedelta(hours=1)).normalize()).groupby(level=0).sum()


def long_and_short(name: str, r: Rows, good, bad, h: int, price, fund, hs) -> list[dict]:
    m, out = h // 4, []
    ret = price - fund
    parts = {}
    for side, pick in (("long the better group", good), ("short the worse group", bad)):
        w = slices(pick & r.use, m)
        v = like(r, w, pick & r.use, m)
        sign = 1 if side.startswith("long") else -1
        gap = sign * ((w - v) * ret).sum(axis=1)
        trade = turnover(w, ret)
        by = {
            "price": sign * ((w - v) * price).sum(axis=1),
            "funding": -sign * ((w - v) * fund).sum(axis=1),
        }
        for fee in (5, 10, 25):
            net = gap - (trade * (fee / BP + hs)).sum(axis=1)
            d = daily(r, net)
            lo, hi = interval(d.to_numpy())
            y = d.groupby(d.index.year).mean() * BP
            no21 = d[d.index.year != 2021].to_numpy()
            out.append(
                {
                    "cell": name,
                    "side": side,
                    "fee_bp": fee,
                    "against_class_bp_a_day": d.mean() * BP,
                    "low": lo,
                    "high": hi,
                    "before_costs": daily(r, gap).mean() * BP,
                    "from_price": daily(r, by["price"]).mean() * BP,
                    "from_funding": daily(r, by["funding"]).mean() * BP,
                    "turnover_a_day": daily(r, trade.sum(axis=1)).mean(),
                    "without_2021": no21.mean() * BP,
                    "low_without_2021": interval(no21)[0],
                    **{f"y{k}": v for k, v in y.items()},
                }
            )
        parts[side] = gap
    return out


def main() -> None:
    r = Rows("um", 4, "2021-01-01")
    price, fund = four_hours("um", r)
    hs = np.nan_to_num(r.hourly("hs"))
    out = []
    x = r.hourly("fund72")
    top, low = fifths(x, r.use & np.isfinite(x))
    for h in (24, 72):
        out += long_and_short(f"B4_M_funding_H{h}h", r, low, top, h, price, fund, hs)
    x = r.hourly("ls_all")
    top, low = fifths(x, r.use & np.isfinite(x))
    for h in (24, 72):
        out += long_and_short(f"B4_M_all_ratio_H{h}h", r, low, top, h, price, fund, hs)
    # the day's extremes on perpetuals
    past = r.hourly("past24")
    small = r.use & (r.cls == 2) & r.small_years()[:, None] & np.isfinite(past)
    v = pd.DataFrame(np.where(small, past, np.nan))
    enough = (small.sum(axis=1) >= 15)[:, None]
    for end in ("best", "worst"):
        k = (v.rank(axis=1, method="first", ascending=end == "worst").to_numpy() <= 3) & enough
        out += long_and_short(
            f"K2_M_{end}_H72h (perpetual)", r, small & ~k & enough, k, 72, price, fund, hs
        )
    pd.DataFrame(out).to_csv(WORK / "sides.csv", index=False)
    # how much of the pay-off is funding, and how lasting the signal is per coin
    x = r.hourly("fund72")
    t = tile(x, r.use & np.isfinite(x), 5)
    print(
        "funding of three days, mean by fifth, bp:",
        [round(float(np.nanmean(np.where(t == g, x, np.nan)) * BP), 1) for g in range(5)],
    )
    print(
        "mean beta by fifth:", [round(float(np.nanmean(mean(r.beta, t == g))), 2) for g in range(5)]
    )


if __name__ == "__main__":
    main()
    print(pd.read_csv(WORK / "sides.csv").round(2).to_string())
