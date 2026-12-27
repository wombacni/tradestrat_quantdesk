# ruff: noqa: E501
"""Han, Zhou, Zhu (working paper, read 27 Dec 2026) on the desk's stocks with dead names, August 2016 to 2021, with four kinds of fill.
Tenths by the return of months 7 to 2, equal weight, bought at the month's last close (signal the day before), no rebalancing inside the month."""

import engine as en
import numpy as np
import pandas as pd
from run import cash

LEVELS, FILLS = (0.10, 0.15), ("next_close", "order", "paper", "stop_price")


def leg(p, i0, i1, names, rf, side, level=None, fill=None):
    """Daily value of 1 unit in the leg from the close of i0 to the close of i1, and the share of names stopped. side 1 long, -1 short."""
    c = p.c[i0 : i1 + 1, names] / p.c[i0, names]
    pay = np.cumprod(1 + p.r[i0 + 1 : i1 + 1, names], axis=0)  # includes what a dead share paid
    path = np.vstack([np.ones(len(names)), pay])
    value = 1 + side * (path - 1)
    stopped = 0
    if level is None:
        return value.mean(1), 0.0
    grow = np.cumprod(1 + np.append(0, rf[i0 + 1 : i1 + 1]))
    with np.errstate(all="ignore"):
        o, h, lo = (np.where(np.isfinite(x[i0 : i1 + 1, names]), x[i0 : i1 + 1, names] / p.c[i0, names], c) for x in (p.open, p.high, p.low))
    bad = c if fill == "next_close" else (lo if side == 1 else h)
    stop = 1 - side * level
    limit = stop * (1 - side * level / 2)
    for a in range(len(names)):
        hit = np.flatnonzero(side * (bad[1:, a] - stop) <= 0)
        if not len(hit):
            continue
        t = hit[0] + 1
        if fill == "stop_price":
            x = stop
        elif fill == "order":
            x = min(stop, o[t, a]) if side == 1 else max(stop, o[t, a])
        else:
            t += 1
            if fill == "paper":
                while t < len(c) and side * (lo[t, a] if side == 1 else h[t, a]) > side * limit:
                    t += 1
            if t >= len(c):
                continue
            x = c[t, a]
            if fill == "paper" and side * ((h[t, a] if side == 1 else lo[t, a]) - limit) >= 0:
                x = limit
        if fill in ("next_close", "paper") and p.last[names[a]] < i0 + t:
            continue  # the share was gone before the sale
        stopped += 1
        value[t:, a] = (1 + side * (x - 1)) * grow[t:] / grow[t]
    return value.mean(1), stopped / len(names)


def main():
    p = en.Panel("all")
    rf = cash(p.days)
    s = p.score(126, 21)
    ends = np.flatnonzero(p.month_end)
    ends = ends[p.days[ends] >= "2016-07-28"]
    daily, cut = {}, {}
    for i0, i1 in zip(ends[:-1], ends[1:], strict=True):
        order = en.rank(p, s, i0 - 1)
        order = order[p.last[order] >= i0]
        m = len(order) // 10
        for side, names, tag in ((1, order[:m], "winners"), (-1, order[-m:], "losers")):
            for lv, f in [(None, "none")] + [(a, b) for a in LEVELS for b in FILLS]:
                v, x = leg(p, i0, i1, names, rf, side, lv, f)
                daily.setdefault((tag, lv or 0, f), []).append(pd.Series(v[1:] / v[:-1] - 1, p.days[i0 + 1 : i1 + 1]))
                cut.setdefault((tag, lv or 0, f), []).append(x)
    daily = {k: pd.concat(v) for k, v in daily.items()}
    rows = []
    for lv, f in [(0, "none")] + [(a, b) for a in LEVELS for b in FILLS]:
        w, z = daily["winners", lv, f], daily["losers", lv, f]
        both = {"winners": w, "losers sold short": z, "winners less losers": w + z}
        for tag, x in both.items():
            m = en.monthly(x)
            base = daily["winners", 0, "none"] if tag == "winners" else daily["losers", 0, "none"] if tag.startswith("losers") else daily["winners", 0, "none"] + daily["losers", 0, "none"]
            g = en.boot(m - en.monthly(base)) if lv else {"gain": 0, "lo": 0, "hi": 0}
            share = np.mean(cut["winners" if tag != "losers sold short" else "losers", lv, f])
            # at most two more trades for a stopped name (sold, bought again at the month end), 10 bp a side
            extra = share * 12 * 2 * 0.10 * (2 if tag == "winners less losers" else 1)
            rows.append({"leg": tag, "level": lv, "fill": f, "mean_month": m.mean() * 100, "sd_month": m.std() * 100, "worst_month": m.min() * 100, "worst_in": str(m.idxmin()), "sharpe": m.mean() / m.std() * 12**0.5,
                         "loss": en.pf.max_dd(x), "stopped": share, "gain_a_year": g["gain"], "lo": g["lo"], "hi": g["hi"], "extra_cost_10bp": extra})
    d = pd.DataFrame(rows)
    d.to_csv(en.HERE / "hzz.csv", index=False, float_format="%.3f")
    en.log_trials([{"idea": "ex_hzz", "variant": f"level {r.level} fill {r.fill}", "book": r.leg, "period": "2016-08 2021-12", "figure": f"mean month {r.mean_month:.2f}, worst {r.worst_month:.1f}, change a year {r.gain_a_year:.1f} ({r.lo:.1f} to {r.hi:.1f})"} for r in d.itertuples()])
    print("names a leg", m if isinstance(m, int) else "", "months", len(ends) - 1)
    print(d.round(2).to_string(index=False))


if __name__ == "__main__":
    main()
