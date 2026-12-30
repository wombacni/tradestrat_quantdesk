# ruff: noqa: E501
"""Round cross_asset-r04, gate 1: the dividends of preferred shares of 25 dollars, repaired from the price alone.

A line without dividends on file: they come every quarter near one day of the month, all of one size. Each month and day
is tried as the pattern; the one after which the price falls most, against all other preferreds that day, is taken; the
size is the mean fall over 0.94 (see FALL). First tried on lines whose dividends
are on file, with these hidden. Then late, skipped and changed ones of the file. No gap, no signal, no return of a rule.
Writes r04_dividends.parquet (ticker, date, value, how) to the scratch folder; prints statistics only.

    python r04_repair.py <scratch folder>
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from r04_preferreds import CLEAN, load

LAST = pd.Timestamp("2021-12-31")
FALL = 0.94     # 0.85 of a dividend, times 1.11: the days are chosen by the largest fall (first trial)
TILL = pd.Timestamp("2018-12-31")   # moves of the price beyond a dividend's own days are described to here only


def excess(by: dict, paid: dict) -> pd.DataFrame:
    """Daily raw move of each line less the middle move of all lines that have no dividend on file near that day."""
    r = pd.concat({n: np.log(x.closeunadj).diff().clip(-.2, .2) for n, x in by.items()}, axis=1, sort=True)
    calm = r.copy()
    for n, g in paid.items():
        if n in calm:
            at = calm.index.searchsorted(g.date.to_numpy())
            for k in (-1, 0, 1):
                i = np.clip(at + k, 0, len(calm) - 1)
                calm.iloc[i, calm.columns.get_loc(n)] = np.nan
    return r.sub(calm.median(axis=1), axis=0)


def pattern(fall: pd.Series, step: int = 3) -> tuple[np.ndarray, float, float, float]:
    """Best month (0 to step-1) and day of the month. Returns positions of the days, size of the mean fall (share of the
    price), its t-value, and the lead in t over the best pattern at least five days away from it."""
    v = fall.fillna(0.0).to_numpy()
    wide = v + np.r_[v[1:], 0] + np.r_[0, v[:-1]]
    idx = fall.index
    months = pd.period_range(idx[0], idx[-1], freq="M")
    noise = 1.4826 * np.nanmedian(np.abs(wide - np.nanmedian(wide)))
    best = []
    for m in range(step):
        use = [p for p in months if (p.year * 12 + p.month) % step == m]
        for d in range(1, 32):
            days = np.array([np.datetime64(p.start_time + pd.Timedelta(days=min(d, p.days_in_month) - 1)) for p in use])
            pos = np.searchsorted(idx.to_numpy(), days, side="right") - 1
            ok = (pos >= 1) & (pos < len(v) - 1) & (days <= idx[-1].to_datetime64())
            pos = pos[ok]
            if len(pos) < 3:
                continue
            w = np.clip(wide[pos], -.03, .04)
            best.append((w.mean() * np.sqrt(len(w)) / max(noise, 1e-4), m, d, pos, w.mean()))
    if not best:
        return np.array([], int), 0.0, 0.0, 0.0
    best.sort(key=lambda q: -q[0])
    t, m, d, pos, size = best[0]
    far = [q[0] for q in best if q[1] != m or min(abs(q[2] - d), 31 - abs(q[2] - d)) > 5]
    # inside three sessions of the pattern take the day of the largest fall
    out = []
    for p in pos:
        lo, hi = max(p - 3, 1), min(p + 4, len(v))
        seg = v[lo:hi] - 0.0015 * np.abs(np.arange(lo, hi) - p)
        out.append(lo + int(np.argmax(seg)))
    return np.array(out), float(size), float(t), float(t - (max(far) if far else 0.0))


def main(out: Path) -> None:
    t, by = load(out, clean=False)
    t = t[t.kind == "pfd"].set_index("ticker")
    a = pd.read_parquet(CLEAN / "actions.parquet")
    a["date"] = pd.to_datetime(a.date)
    a = a[(a.action == "dividend") & a.ticker.isin(t.index) & (a.date <= LAST)].sort_values("date")
    par = {n: x for n, x in by.items() if n in t.index and 10 < x.closeunadj.median() < 35 and len(x) >= 126 and (x.close * x.volume).median() >= 5e4}
    paid = {n: g for n, g in a.groupby("ticker") if n in par}
    ex = excess(par, paid)
    gone = t.isdelisted.eq("Y")
    print("lines of 25 dollars, half a year of days, 50,000 dollars a day:", len(par), "| ended", int(gone[list(par)].sum()), "| without any dividend on file", len(set(par) - set(paid)))

    # 1. hidden dividends found again
    rows, day_off, err, raw = [], [], [], []
    for n, g in paid.items():
        if len(g) < 6:
            continue
        gapd = g.date.diff().dt.days.median()
        if not 80 < gapd < 100 or (np.abs(g.value / g.value.median() - 1) < .02).mean() < .8:
            continue
        x = ex[n].reindex(par[n].index)
        # a life as long as that of the lines to be repaired: at most the last 2.5 years
        x = x.iloc[-min(len(x), 630):]
        real = g[(g.date > x.index[3]) & (g.date <= x.index[-1])]
        if len(real) < 3:
            continue
        pos, size, tv, lead = pattern(-x)
        price = par[n].closeunadj.reindex(x.index)
        rp = np.searchsorted(x.index.to_numpy(), real.date.to_numpy())
        near = np.array([np.min(np.abs(pos - r)) if len(pos) else 99 for r in rp])
        sign = [(pos[np.argmin(np.abs(pos - r))] - r) if len(pos) else 99 for r in rp]
        made = sum(np.min(np.abs(rp - p)) > 5 for p in pos)
        day_off += sign
        if len(pos) and tv >= 5 and lead >= 1.5:
            d_true, d_found = np.zeros(len(x)), np.zeros(len(x))
            np.add.at(d_true, rp[rp < len(x)], (real.value / price.iloc[np.minimum(rp, len(price) - 1)].to_numpy())[rp < len(x)])
            np.add.at(d_found, pos, size / FALL)
            miss = pd.Series(np.cumsum(d_found - d_true))
            hole = pd.Series(np.cumsum(-d_true))
            err.append((miss - miss.rolling(126, min_periods=60).mean()).pow(2).mean() ** .5)
            raw.append((hole - hole.rolling(126, min_periods=60).mean()).pow(2).mean() ** .5)
        true = float((real.value / price.iloc[np.minimum(rp, len(price) - 1)].to_numpy()).mean())
        rows.append({"t": tv, "lead": lead, "n": len(rp), "same": (near == 0).sum(), "one": (near <= 1).sum(), "found": (near <= 5).sum(), "made": made, "size": size / FALL / true})
    z = pd.DataFrame(rows)
    print("\ntrial on lines with dividends on file, hidden:", len(z), "lines,", int(z.n.sum()), "dividends")
    for need_t, need_lead in ((0, 0), (4, 0), (4, 1), (5, 1.5), (6, 2)):
        u = z[(z.t >= need_t) & (z.lead >= need_lead)]
        q = u["size"].quantile([.05, .25, .5, .75, .95]).round(2).tolist()
        print(f"t from {need_t}, lead from {need_lead}: lines {len(u)} ({len(u) / len(z):.0%}) | right month and day in {(u.found / u.n > .8).mean():.1%} of them | dividends: same day {u.same.sum() / u.n.sum():.1%}, within one day {u.one.sum() / u.n.sum():.1%}, within five {u.found.sum() / u.n.sum():.1%} | invented (none within five days) {u.made.sum() / max((u.n.sum() + u.made.sum()), 1):.1%} | size found over true, 5 to 95 in 100: {q}")
    near = pd.Series([s for s in day_off if abs(s) <= 5]).value_counts(normalize=True).sort_index().round(3).to_dict()
    print(f"error left in the line's value against its own mean of 126 days, root of the mean square, middle line: {100 * np.median(err):.2f}% (nine in ten under {100 * np.quantile(err, .9):.2f}%); without any repair {100 * np.median(raw):.2f}%")
    print("sessions between found and true, where within five:", near)

    # 2. lines without any
    need_t, need_lead = 5, 1.5
    made, left = [], []
    for n in sorted(set(par) - set(paid)):
        x = ex[n].reindex(par[n].index)
        pos, size, tv, lead = pattern(-x)
        ok = tv >= need_t and lead >= need_lead and .008 < size / FALL < .035
        left.append({"n": n, "ok": ok, "t": tv, "size": size / FALL, "end": x.index[-1].year, "years": len(x) / 252})
        if ok:
            price = par[n].closeunadj
            v = size / FALL * float(price.median())
            made += [{"ticker": n, "date": price.index[p], "value": v, "how": "found"} for p in pos]
    w = pd.DataFrame(left)
    print("\nlines without any dividend:", len(w), "| repaired", int(w.ok.sum()), "| years of life, repaired", w[w.ok].years.median().round(1), "left out", w[~w.ok].years.median().round(1))
    print("repaired by year of the end:", w[w.ok].end.value_counts().sort_index().to_dict(), "| left out:", w[~w.ok].end.value_counts().sort_index().to_dict())
    print("size of the found, % of the price a quarter, quartiles:", (100 * w[w.ok]["size"].quantile([.05, .25, .5, .75, .95])).round(2).tolist(), "| on file:", (100 * pd.Series([g.value.median() / par[n].closeunadj.median() for n, g in paid.items() if 80 < g.date.diff().dt.days.median() < 100]).quantile([.05, .25, .5, .75, .95])).round(2).tolist())

    # 3. the file's own: late or early by a day; holes; changes
    moved = {-1: 0, 1: 0}
    total = 0
    rows = []
    holes = {"file": 0, "price fell all the same": 0, "price did not fall": 0, "too noisy": 0}
    fixed = []
    for n, g in paid.items():
        x = ex[n].reindex(par[n].index)
        v = -x.to_numpy()
        price = par[n].closeunadj.to_numpy()
        at = np.searchsorted(x.index.to_numpy(), g.date.to_numpy())
        for i, d in zip(at, g.itertuples(), strict=True):
            if not 2 <= i < len(v) - 2:
                continue
            total += 1
            s = d.value / price[i]
            for k in (-1, 1):
                if s > .008 and v[i + k] - v[i] > .8 * s and v[i] < .35 * s and .6 * s < v[i + k] < 1.6 * s:
                    moved[k] += 1
        fixed += [{"ticker": n, "date": d.date, "value": d.value, "how": "file"} for d in g.itertuples()]
        step = g.date.diff().dt.days
        mid = step.median()
        if 80 < mid < 100:
            for k in np.flatnonzero((step > 1.5 * mid).to_numpy()):
                n_miss = int(round(step.iloc[k] / mid)) - 1
                s = g.value.median() / float(np.median(price))
                for q in range(1, n_miss + 1):
                    want = g.date.iloc[k - 1] + pd.Timedelta(days=mid * q)
                    p = int(np.searchsorted(x.index.to_numpy(), want.to_datetime64()))
                    if not 8 <= p < len(v) - 8:
                        continue
                    holes["file"] += 1
                    seg = v[p - 7:p + 8]
                    j = int(np.nanargmax(seg))
                    if np.nanmax(seg) > .65 * s and s > 2.5 * np.nanmedian(np.abs(v[max(p - 60, 0):p + 60])):
                        holes["price fell all the same"] += 1
                        fixed.append({"ticker": n, "date": x.index[p - 7 + j], "value": g.value.median(), "how": "hole"})
                    elif np.nanmax(seg) < .4 * s:
                        holes["price did not fall"] += 1
                    else:
                        holes["too noisy"] += 1
    print(f"\ndividends on file inside the lives: {total} | price fell a day before the file's date: {moved[-1]} ({moved[-1] / total:.1%}); a day after, which should not happen and measures the false alarms: {moved[1]} ({moved[1] / total:.1%})")
    print("quarters without a dividend between two on file:", holes)
    # false alarms of the hole test: the same look half a quarter away from true dividends
    fa = tries = 0
    for n, g in paid.items():
        x = ex[n].reindex(par[n].index)
        v = -x.to_numpy()
        s = g.value.median() / float(par[n].closeunadj.median())
        for d in g.date:
            p = int(np.searchsorted(x.index.to_numpy(), (d + pd.Timedelta(days=45)).to_datetime64()))
            if 8 <= p < len(v) - 8:
                tries += 1
                fa += np.nanmax(v[p - 7:p + 8]) > .65 * s and s > 2.5 * np.nanmedian(np.abs(v[max(p - 60, 0):p + 60]))
    print(f"the same look half a quarter away, where nothing is paid: a fall of that size in {fa / tries:.1%} of {tries}")
    # every dividend on file stays, also of lines too short or small for the tests above (the checker's find: the first
    # version dropped them by a filter that looks at the whole life)
    fixed += [{"ticker": d.ticker, "date": d.date, "value": d.value, "how": "file"} for d in a[~a.ticker.isin(paid)].itertuples()]
    allp = pd.concat([pd.DataFrame(fixed), pd.DataFrame(made)], ignore_index=True).drop_duplicates(["ticker", "date"])
    allp.to_parquet(out / "r04_dividends.parquet")
    print("rows written:", allp.how.value_counts().to_dict())
    steady = [n for n, g in paid.items() if len(g) >= 4 and (np.abs(g.value / g.value.median() - 1) < .02).mean() >= .9]
    print("lines with four or more dividends:", sum(len(g) >= 4 for g in paid.values()), "| steady in nine of ten:", len(steady))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
