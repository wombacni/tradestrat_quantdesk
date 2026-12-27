"""Independent recomputation and probes of the two event tests in the set: the buying climax (B3)
and heavy volume without a move in small coins (K5), both held 72 hours."""

from __future__ import annotations

import numpy as np
import pandas as pd
from common import WORK, Rows, average, bootstrap_p, by_unit, others, tile

BP = 1e4


def first_only(hit: np.ndarray, t: np.ndarray, silence: int) -> tuple[np.ndarray, np.ndarray]:
    """Marks, each followed by ``silence`` rows in which the coin gives no further one."""
    rows, cols = [], []
    for j in np.flatnonzero(hit.any(axis=0)):
        last = -(10**9)
        for i in np.flatnonzero(hit[:, j]):
            if i - last >= silence:
                rows.append(i)
                cols.append(j)
                last = i
    o = np.argsort(rows, kind="stable")
    return np.array(rows)[o], np.array(cols)[o]


def matched(key, size, key_c, size_c, val_c) -> np.ndarray:
    """Mean outcome of the plain moves of the same month and class within half a usual hour."""
    out, ok = np.full(len(key), np.nan), np.isfinite(val_c)
    for k in np.unique(key):
        a, b = np.flatnonzero(key == k), np.flatnonzero(ok & (key_c == k))
        if not len(b):
            continue
        near = np.abs(size[a][:, None] - size_c[b][None, :]) <= 0.5
        n = near.sum(axis=1)
        out[a] = np.where(n > 0, (near * val_c[b][None, :]).sum(axis=1) / np.maximum(n, 1), np.nan)
    return out


def deals(unit, rows, cols, e, pool, cls, less, runs=2000) -> tuple[float, float]:
    """Each event goes to a random eligible coin of its class at its moment."""
    from scipy.stats import norm

    rng, x = np.random.default_rng(5), e[rows, cols] - less
    ok = np.isfinite(x)
    n = np.bincount(unit[rows[ok]], minlength=unit.max() + 1)
    w = np.minimum(n, 10)
    share = np.where(n > 0, w / np.maximum(n, 1), 0) / w.sum()
    est, got = float((x[ok] * share[unit[rows[ok]]]).sum()), np.zeros(runs)
    for i in np.flatnonzero(ok):
        t = rows[i]
        v = e[t, pool[t] & (cls[t] == cls[t, cols[i]]) & np.isfinite(e[t])]
        got += (v[rng.integers(0, len(v), runs)] - (less[i] if np.ndim(less) else less)) * share[
            unit[t]
        ]
    lo, hi = (1 + (got <= est).sum()) / (1 + runs), (1 + (got >= est).sum()) / (1 + runs)
    return min(1.0, 2 * min(lo, hi)), float(2 * norm.sf(abs(est - got.mean()) / got.std()))


def one(cell: str, market: str = "spot") -> dict:
    r = Rows(market, 1, "2020-03-01" if market == "spot" else "2021-01-01")
    d, day, unit = r.d, r.day, r.units("week")
    use = r.use.copy()
    f = r.hourly("f72")
    if cell.startswith("B3"):
        z = (r.time >= "2022-07-08") & (r.time < "2023-03-24")
        use[z, r.btc] = False
        with np.errstate(all="ignore"):
            size = r.hourly("past1") / d["usual_hour"][day]
            heavy = r.hourly("quote") >= 5 * d["median_hour"][day]
            pushed = r.hourly("share") >= 0.55
        hit = (size >= 4) & heavy & pushed & use
        plain = (size >= 3.5) & ~heavy & ~pushed & use
    else:
        use &= (r.cls == 2) & r.small_years()[:, None]
        with np.errstate(all="ignore"):
            hit = (
                (r.hourly("q24") >= 3 * d["median30"][day])
                & (np.abs(r.hourly("past24")) <= d["usual_day"][day])
                & use
            )
    i, j = first_only(hit, r.t, 24)
    del hit

    def eb(x):
        k = r.use & np.isfinite(x)
        m = np.where(k, x, 0).sum(axis=1) / np.maximum(k.sum(axis=1), 1)
        return (x - r.beta * m[:, None]).astype(np.float32)

    less, out = 0.0, {"cell": f"{cell}{'' if market == 'spot' else ' (perpetual)'}"}
    e = eb(f)
    if cell.startswith("B3"):
        i2, j2 = first_only(plain, r.t, 24)
        key = np.asarray(r.time.year * 12 + r.time.month) * 3
        less = matched(
            key[i] + r.cls[i, j], size[i, j], key[i2] + r.cls[i2, j2], size[i2, j2], e[i2, j2]
        )
        del plain, size, heavy, pushed

    def weekly(x, keep=None):
        k = np.ones(len(x), bool) if keep is None else keep
        return average(unit[i][k], x[k]) * BP

    x = e[i, j] - less
    out["events"], out["eb"] = int(np.isfinite(x).sum()), weekly(x)
    p, se = bootstrap_p([by_unit(np.r_[unit[i], unit.max()], np.r_[x, np.nan])], 4)
    out["t_eb"], out["p_blocks"] = out["eb"] / se / BP, p
    pool = use
    out["p_deals"] = deals(unit, i, j, e, pool, r.cls, less)[0]
    out["events_alone_eb"] = weekly(e[i, j])
    if not cell.startswith("B3"):
        e1 = f - others(f, r.use, r.cls, 3, False)
        out["e1"] = weekly(e1[i, j])
        p1, _ = bootstrap_p([by_unit(np.r_[unit[i], unit.max()], np.r_[e1[i, j], np.nan])], 4)
        out["p_blocks"] = max(p, p1)
        out["p_deals"] = max(
            out["p_deals"], deals(unit, i, j, e1.astype(np.float32), pool, r.cls, 0.0)[0]
        )
        x = e1[i, j]
        del e1
    out["raw"] = weekly(f[i, j])
    vol = f - others(f, r.use, tile(r.sigma, r.use, 5), 5, False)
    out["same_volatility"] = weekly(vol[i, j])
    del vol
    out["price_only"] = weekly(eb(r.hourly("p72"))[i, j])
    later = eb(r.hourly("g72"))[i, j]
    out["one_bar_later_events_alone_eb"] = weekly(later)
    hs = d["hs"][day][i, j]
    out["trip_cost_spot"] = 2 * (10 + float(np.nanmean(hs)) * BP)
    for g, k in enumerate(("large", "middle", "small")):
        out[k] = weekly(x, r.cls[i, j] == g)
    year, month = r.time.year.to_numpy()[i], np.asarray(r.time.year * 12 + r.time.month)[i]
    for y in range(2020, 2025):
        out[f"y{y}"] = weekly(x, year == y)
    s = np.sign(np.nanmean(x))
    left = [weekly(x, month != m) for m in np.unique(month)]
    out["without_best_month"] = min(left, key=lambda v: s * v)
    out["without_best_1pct"] = weekly(np.where(s * x > np.nanquantile(s * x, 0.99), np.nan, x))
    wide = np.nanquantile(np.abs(x), 0.99)
    out["without_both_1pct"] = weekly(np.where(np.abs(x) > wide, np.nan, x))
    out["median_event"] = float(np.nanmedian(x)) * BP
    # placebo: the same coins at a random other moment, 20 to 200 days away
    rng, moved = np.random.default_rng(9), []
    for _ in range(200):
        k = np.clip(
            i + rng.integers(480, 4800, len(i)) * rng.choice([-1, 1], len(i)), 0, len(e) - 1
        )
        y = np.where(use[k, j], e[k, j], np.nan)
        moved.append(average(unit[k], y) * BP)
    out["moved_mean"], out["moved_sd"] = float(np.mean(moved)), float(np.std(moved))
    return out


if __name__ == "__main__":
    got = []
    for c, m in (("K5_M_day_H72h", "spot"), ("B3_M_buying_H72h", "spot"), ("K5_M_day_H72h", "um")):
        got.append(one(c, m))
        print(
            {k: round(float(v), 4) if not isinstance(v, str) else v for k, v in got[-1].items()},
            flush=True,
        )
        pd.DataFrame(got).to_csv(WORK / "events.csv", index=False)
