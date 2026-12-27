"""Independent recomputation and probes of the trend books (T1), the simplest overlays (O1 to O3)
and the owner's question: return, largest loss, round trips and flat spells against holding."""

from __future__ import annotations

import os
from pathlib import Path

import numpy as np
import pandas as pd
from common import START, WORK, bootstrap_p, by_unit

BP, FEE = 1e4, 0.0010
RUNS = 10000


class Days:
    """Daily tables of one market. ``ret[d]``: what a holder earns on day d."""

    def __init__(self, market="spot"):
        d = np.load(WORK / f"{market}_days.npz")
        self.use, self.cls, self.sigma = d["use"], d["cls"], d["sigma"].astype(float)
        self.level, self.names = d["level"].astype(float), d["names"]
        self.hs, self.btc = np.nan_to_num(d["hs"]).astype(float), int(d["btc"])
        worth = np.where(d["over"], d["fill"].astype(float), self.level)
        # after the last trade of an ended coin its worth is what the holder gets
        ret = np.zeros(worth.shape)
        with np.errstate(all="ignore"):
            ret[1:] = worth[1:] / worth[:-1] - 1
        self.ret = np.where(np.isfinite(ret), ret, 0.0)
        if market == "um":
            self.ret -= np.where(d["over"], 0, np.nan_to_num(d["funding"]))
        self.day = START[market] + pd.to_timedelta(np.arange(len(ret)), "D")
        self.eth = int(np.flatnonzero(self.names == "ETH")[0])

    def past(self, n):
        out = np.full(self.level.shape, np.nan)
        with np.errstate(all="ignore"):
            out[n:] = self.level[n:] / self.level[:-n] - 1
        return out


def book(d: Days, w: np.ndarray, lag: int = 2, times: float = 1.0) -> dict:
    """Weights decided at the end of day t, filled at the close of day t + lag - 1, earning from
    day t + lag on. Costs: fee and half-spread on what is traded, against drifted weights."""
    n = len(w)
    held = np.zeros(w.shape)
    held[lag:] = w[:-lag]
    gross = (held * d.ret).sum(axis=1)
    drift = np.zeros(w.shape)
    drift[1:] = held[:-1] * (1 + d.ret[:-1]) / (1 + gross[:-1])[:, None]
    trade = np.abs(held - drift)
    hs = np.vstack([d.hs[:1], d.hs[:-1]])
    cost = times * (trade * (FEE + hs)).sum(axis=1)
    on = held.sum(axis=1)
    closed = ((held <= 0) & (drift > 0)).sum()
    return {
        "gross": gross,
        "net": gross - cost,
        "exposure": on,
        "closed": int(closed),
        "turnover": trade.sum(axis=1),
        "n": n,
    }


def weights(d: Days, n: int, use=None, signal=None, sized=True) -> tuple[np.ndarray, np.ndarray]:
    use = d.use if use is None else use
    past = d.past(n)
    ok = use & np.isfinite(past) & np.isfinite(d.sigma) & (d.sigma > 0)
    ok[:, [d.btc, d.eth]] = False
    with np.errstate(all="ignore"):
        size = np.where(ok, np.minimum(1, 0.6 / d.sigma) if sized else 1.0, 0.0)
    size = size / np.maximum(ok.sum(axis=1), 1)[:, None]
    up = (past if signal is None else signal) > 0
    return np.where(up, size, 0.0), size


def loss(x):
    v = np.r_[1.0, np.cumprod(1 + x)]
    return float((1 - v / np.maximum.accumulate(v)).max())


def under_water(x):
    """Longest stretch of days below an earlier high."""
    v = np.r_[1.0, np.cumprod(1 + x)]
    high, best, k = np.maximum.accumulate(v), 0, 0
    for a, b in zip(v, high, strict=True):
        k = 0 if a >= b else k + 1
        best = max(best, k)
    return best


def yearly(x):
    return float(np.prod(1 + x) ** (365 / len(x)) - 1)


def owner(rule, hold, runs=RUNS, block=91, seed=5):
    """Shares of resampled histories: both conditions, return at least, loss at most two thirds."""
    rng, n, got = np.random.default_rng(seed), len(rule), []
    for k in range(0, runs, 250):
        s = rng.integers(0, n, (min(250, runs - k), -(-n // block)))
        i = ((s[:, :, None] + np.arange(block)) % n).reshape(len(s), -1)[:, :n]
        a, b = np.cumprod(1 + rule[i], axis=1), np.cumprod(1 + hold[i], axis=1)
        da, db = (
            (1 - v / np.maximum(np.maximum.accumulate(v, axis=1), 1)).max(axis=1) for v in (a, b)
        )
        got.append(np.c_[a[:, -1] >= b[:, -1], da <= db * 2 / 3])
    g = np.vstack(got)
    return float(g.all(axis=1).mean()), float(g[:, 0].mean()), float(g[:, 1].mean())


def line(name, x, on=None, closed=None, bills=None):
    flat = 0
    if on is not None:
        k = 0
        for v in on > 1e-9:
            k = 0 if v else k + 1
            flat = max(flat, k)
    s = x - bills
    return {
        "book": name,
        "return_a_year": yearly(x),
        "largest_loss": loss(x),
        "volatility": float(x.std() * 365**0.5),
        "sharpe": float(s.mean() / s.std() * 365**0.5),
        "exposure": 1.0 if on is None else float(on.mean()),
        "round_trips_a_year": np.nan if closed is None else closed / (len(x) / 365),
        "longest_flat_days": flat,
        "longest_under_water_days": under_water(x),
    }


def bills(days):
    t = pd.read_csv(Path(os.environ["QUANTDESK_STORE"]) / "meta" / "rates.csv")
    t = t[t["date"] < "2025-01-01"]
    s = pd.Series(
        pd.to_numeric(t["dtb3"], errors="coerce").to_numpy(), index=pd.to_datetime(t["date"])
    ).dropna()
    return (s.reindex(days, method="ffill").to_numpy() / 100) / 365


def trend_test(d: Days, n: int, first: int, **kw) -> dict:
    lag = kw.pop("lag", 2)
    rule, whole = weights(d, n, **kw)
    a, b = book(d, rule, lag), book(d, whole, lag)
    k = slice(first, None)
    share = rule[first - lag :].sum() / whole[first - lag :].sum()
    x = (a["gross"] - share * b["gross"])[k]
    return {"rule": a, "whole": b, "share": share, "gap": x}


def month_units(days):
    u = np.asarray(days.year * 12 + days.month)
    return u - u.min()


def judge(x, unit, seed=7):
    """(mean by months, one-sided p, t)."""
    m, w = by_unit(unit, x)
    est = (m * w).sum() / w.sum()
    rng = np.random.default_rng(seed)
    size, block = len(m), 3
    s = rng.integers(0, size, (RUNS, -(-size // block)))
    at = ((s[:, :, None] + np.arange(block)) % size).reshape(RUNS, -1)[:, :size]
    b = (m * w)[at].sum(axis=1) / w[at].sum(axis=1)
    return est * BP, (1 + (b <= 0).sum()) / (1 + RUNS), est / b.std()


def bases(d: Days, large: bool):
    """Equal parts of the eligible (large) coins, set on Mondays, drifting between them."""
    pick = d.use & (d.cls == 0) if large else d.use
    monday = (d.day + pd.Timedelta(days=1)).dayofweek == 0  # the midnight that ends the day
    out, now = np.zeros(pick.shape), np.zeros(pick.shape[1])
    for t in range(len(out)):
        g = now * (1 + d.ret[t])
        total = g.sum() + 1 - now.sum()
        now = g / total if total > 0 else g * 0
        if monday[t] or not now.any():
            k = pick[t].sum()
            now = pick[t] / k if k >= 5 else np.zeros(len(now))
        out[t] = now
    return out


def main():
    d = Days()
    out, probes, lines = [], [], []
    for n in (7, 14, 28, 56, 112):
        w = weights(d, n)[1].sum(axis=1)
        first = int(np.flatnonzero((w > 0) & (d.day + pd.Timedelta(days=1) >= "2018-01-01"))[0]) + 2
        t = trend_test(d, n, first)
        days, unit = d.day[first:], month_units(d.day[first:])
        est, p, tt = judge(t["gap"], unit)
        net = t["rule"]["net"][first:] - t["share"] * t["whole"]["gross"][first:]
        net2 = (
            book(d, weights(d, n)[0], 2, 2.0)["net"][first:]
            - t["share"] * t["whole"]["gross"][first:]
        )
        row = {
            "cell": f"T1_L_n{n}d",
            "gross_gap": est,
            "p": p,
            "t": tt,
            "net_gap": judge(net, unit)[0],
            "p_net": judge(net, unit)[1],
            "net_gap_double_cost": judge(net2, unit)[0],
            "p_double_cost": judge(net2, unit)[1],
        }
        late = trend_test(d, n, first, lag=3)["gap"]
        row["one_day_later"], row["p_one_day_later"] = judge(late, unit)[:2]
        plain = trend_test(d, n, first, sized=False)["gap"]
        row["without_sizing"], row["p_without_sizing"] = judge(plain, unit)[:2]
        for g, k in enumerate(("large", "middle", "small")):
            only = trend_test(d, n, first, use=d.use & (d.cls == g))["gap"]
            row[f"alone_{k}"], row[f"p_alone_{k}"] = judge(only, unit)[:2]
        y = days.year.to_numpy()
        for v in range(2018, 2025):
            row[f"y{v}"] = t["gap"][y == v].mean() * BP
        month = pd.Series(t["gap"]).groupby(unit).sum()
        keep = unit != month.idxmax()
        row["without_best_month"] = t["gap"][keep].mean() * BP
        row["without_best_1pct_days"] = np.sort(t["gap"])[: -len(t["gap"]) // 100].mean() * BP
        row["without_both_1pct_days"] = (
            np.sort(t["gap"])[len(t["gap"]) // 100 : -(len(t["gap"]) // 100)].mean() * BP
        )
        # the coins that gave most
        rule, whole = weights(d, n)
        by = ((rule[:-2] - t["share"] * whole[:-2]) * d.ret[2:]).sum(axis=0)
        row["best_five_coins_share"] = float(np.sort(by)[-5:].sum() / by.sum())
        # placebos: the signal moved in time, and handed to other coins
        rng, past, moved, swapped = np.random.default_rng(3), d.past(n), [], []
        real = whole[first - 2 :]
        for _ in range(300):
            a = np.roll(past, int(rng.integers(120, len(past) - 120)), axis=0)
            b = past[:, rng.permutation(past.shape[1])]
            for x, to in ((a, moved), (b, swapped)):
                r = np.where((x > 0), whole, 0.0)
                # coins without a value of the moved signal are left out on both sides
                h = np.where(np.isfinite(x), whole, 0.0)
                k = r[first - 2 :].sum() / max(h[first - 2 :].sum(), 1e-9)
                g = ((r - k * h)[:-2] * d.ret[2:]).sum(axis=1)[first - 2 :]
                to.append(g.mean() * BP)
        del real
        for k, v in (("moved", np.array(moved)), ("swapped", np.array(swapped))):
            row[f"{k}_mean"], row[f"{k}_sd"] = v.mean(), v.std()
            row[f"p_{k}"] = (1 + (v >= t["gap"].mean() * BP).sum()) / 301
        out.append(row)
        print(row, flush=True)
        if n in (14, 28):
            um = Days("um")
            w = weights(um, n)[1].sum(axis=1)
            f2 = int(np.flatnonzero((w > 0) & (um.day >= "2021-01-01"))[0]) + 2
            tu = trend_test(um, n, f2)
            probes.append(
                {
                    "cell": row["cell"],
                    "market": "perpetuals 2021-2024, funding charged",
                    "gap": judge(tu["gap"], month_units(um.day[f2:]))[0],
                    "p": judge(tu["gap"], month_units(um.day[f2:]))[1],
                    "return": yearly(tu["rule"]["net"][f2:]),
                    "loss": loss(tu["rule"]["net"][f2:]),
                }
            )
            f3 = first + int(np.argmax(days >= pd.Timestamp("2021-01-01")))
            probes.append(
                {
                    "cell": row["cell"],
                    "market": "spot 2021-2024",
                    "gap": judge(
                        (t["rule"]["gross"] - t["share"] * t["whole"]["gross"])[f3:],
                        month_units(d.day[f3:]),
                    )[0],
                    "p": judge(
                        (t["rule"]["gross"] - t["share"] * t["whole"]["gross"])[f3:],
                        month_units(d.day[f3:]),
                    )[1],
                    "return": yearly(t["rule"]["net"][f3:]),
                    "loss": loss(t["rule"]["net"][f3:]),
                }
            )
    # ------------------------------------------------------------- the owner's question
    first = int(np.flatnonzero(d.day >= pd.Timestamp("2018-01-03"))[0])
    days, rf = d.day[first:], bills(d.day[first:])
    paths = {}

    def single(j):
        w = np.zeros(d.use.shape)
        w[:, j] = 1.0
        return book(d, w)

    paths["Bitcoin held"] = single(d.btc)
    paths["Ether held"] = single(d.eth)
    w = d.use / np.maximum(d.use.sum(axis=1), 1)[:, None]
    paths["all eligible coins, equal weight, daily"] = book(d, w)
    p1, p2 = bases(d, True), bases(d, False)
    paths["20 large coins, equal weight, Mondays (P1)"] = book(d, p1)
    paths["all eligible coins, equal weight, Mondays (P2)"] = book(d, p2)
    paths["same coins as T1, sized by volatility, no rule"] = book(d, weights(d, 28)[1])
    for n in (7, 14, 28, 56, 112):
        paths[f"T1, {n} days"] = book(d, weights(d, n)[0])
    btc = pd.Series(d.level[:, d.btc])
    o2 = np.mean(
        [
            (btc > btc.rolling(k).mean()).where(btc.rolling(k).mean().notna(), True)
            for k in (50, 200)
        ],
        axis=0,
    )
    m50 = pd.DataFrame(d.level).rolling(50).mean().to_numpy()
    ok = d.use & np.isfinite(m50)
    o3 = np.where(
        ok.sum(axis=1) > 0,
        ((ok & (d.level > m50)).sum(axis=1) / np.maximum(ok.sum(axis=1), 1) >= 0.5).astype(float),
        1.0,
    )
    for k, x in (("O2, Bitcoin above its means", o2), ("O3, breadth", o3)):
        for b, w in (("P1", p1), ("P2", p2)):
            paths[f"{k}, on {b}"] = book(d, w * x[:, None])
    one = np.zeros(d.use.shape)
    one[:, d.btc] = 1.0
    for k, x in (
        ("O2 on Bitcoin alone (not a planned test)", o2),
        (
            "Bitcoin above its price 28 days ago (not a planned test)",
            (d.past(28)[:, d.btc] > 0).astype(float),
        ),
    ):
        paths[k] = book(d, one * x[:, None])
    net = {k: v["net"][first:] for k, v in paths.items()}
    e28 = paths["T1, 28 days"]["exposure"][first:].mean()
    for k, v in paths.items():
        on = v["exposure"][first:]
        r = line(k, net[k], on, v["closed"], rf)
        for h, name in (
            ("Bitcoin held", "btc"),
            ("Ether held", "eth"),
            ("all eligible coins, equal weight, daily", "basket"),
            ("same coins as T1, sized by volatility, no rule", "same_coins"),
        ):
            r[f"measure_vs_{name}"], r[f"return_ok_vs_{name}"], r[f"loss_ok_vs_{name}"] = owner(
                net[k], net[h], 4000
            )
        lines.append(r)
    for h in ("Bitcoin held", "all eligible coins, equal weight, daily"):
        lines.append(line(f"{h}, at {e28:.0%} exposure", net[h] * e28, None, None, rf))
        lines[-1]["exposure"] = e28
    k = days >= pd.Timestamp("2021-01-01")
    for name in (
        "Bitcoin held",
        "all eligible coins, equal weight, daily",
        "T1, 14 days",
        "T1, 28 days",
    ):
        lines.append(
            line(
                f"{name}, 2021-2024", net[name][k], paths[name]["exposure"][first:][k], None, rf[k]
            )
        )
    pd.DataFrame(out).to_csv(WORK / "trend_tests.csv", index=False)
    pd.DataFrame(probes).to_csv(WORK / "trend_markets.csv", index=False)
    pd.DataFrame(lines).to_csv(WORK / "holding.csv", index=False)
    pd.DataFrame(
        {k: pd.Series(v, index=days).groupby(days.year).apply(yearly_sum) for k, v in net.items()}
    ).T.to_csv(WORK / "holding_by_year.csv")
    pd.DataFrame(net, index=days).to_pickle(WORK / "paths.pickle")


def yearly_sum(x):
    return float(np.prod(1 + x) - 1)


if __name__ == "__main__":
    main()
    _ = bootstrap_p
