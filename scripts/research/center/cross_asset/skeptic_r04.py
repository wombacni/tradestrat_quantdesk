# ruff: noqa: E501
"""Round cross_asset-r04, skeptic on the plan: which changes headline (a) would make in 2015 to 2018, described by what is
known at the signal day or before (and by counts of endings). No price after a signal is turned into a return. Every price
is cut at 31 Dec 2018. Statistics only.

    python skeptic_r04.py <scratch folder>
"""
from __future__ import annotations

import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from r04_list import line
from r04_preferreds import load

END = pd.Timestamp("2018-12-31")
NEED = .02
warnings.simplefilter("ignore", RuntimeWarning)


def gaps(v: np.ndarray) -> np.ndarray:
    """dev[t, i, j]: value i less value j, less its mean over the last 126 shared sessions (60 at least)."""
    n, m = v.shape
    out = np.full((n, m, m), np.nan)
    for i in range(m):
        for j in range(i + 1, m):
            d = v[:, i] - v[:, j]
            ok = np.isfinite(d)
            s = pd.Series(d[ok])
            q = (s - s.rolling(126, min_periods=60).mean()).to_numpy()
            out[ok, i, j] = q
            out[ok, j, i] = -q
    return out


def changes(dev: np.ndarray, on: np.ndarray, traded: np.ndarray, two: bool = True, both: bool = True) -> list:
    """(signal row, from, to, forced). Signal row s, fill s + 1. Held line leaving the list: to the cheapest."""
    n, m, _ = dev.shape
    held, out = -1, []
    for t in range(1, n - 1):
        k = on[t]
        if k.sum() < 2:
            held = held if held >= 0 and k[held] else -1
            continue
        with np.errstate(all="ignore"):
            a = np.where(k[:, None] & k[None, :], dev[t], np.nan)
            cnt = np.isfinite(a).sum(1)
            score = np.where(cnt > 0, np.nansum(a, 1) / np.maximum(cnt, 1), np.nan)
        if not np.isfinite(score).any():
            continue
        if held < 0 or not k[held]:
            new = int(np.nanargmin(score))
            out.append((t, held, new, True))
            held = new
            continue
        g = a[held]
        ok = g > NEED
        if two:
            ok &= dev[t - 1, held] > NEED
        if both:
            ok &= traded[t] & traded[t, held]
            if two:
                ok &= traded[t - 1] & traded[t - 1, held]
        if ok.any():
            new = int(np.nanargmax(np.where(ok, g, np.nan)))
            out.append((t, held, new, False))
            held = new
    return out


def pct(s, q=(.1, .25, .5, .75, .9), k=1.0, r=2) -> list:
    return (k * pd.Series(s).dropna().quantile(list(q))).round(r).tolist()


def main(out: Path) -> None:
    t, by = load(out, clean=False)
    t = t[t.kind == "pfd"].set_index("ticker")
    ends = {n: (x.index[-1], float(x.closeunadj.iloc[-1])) for n, x in by.items()}
    dv = pd.read_parquet(out / "r04_dividends.parquet")
    g = dict(list(dv.groupby("ticker")))
    found = set(dv[dv.how == "found"].ticker)
    holes = dv[dv.how == "hole"].groupby("ticker").date.apply(list).to_dict()
    z = {}
    for n in t.index:
        if n in by and len(by[n]) >= 63:
            x = by[n][:END]
            if len(x) < 63:
                continue
            o = line(x, g.get(n))
            o["low"], o["high"] = x.low * o.price / x.close, x.high * o.price / x.close
            o["vol"] = x.volume
            o["cpn"] = o["div"].where(o["div"] > 0).ffill() * 4 / 25
            z[n] = o
    cik = pd.Series({n: t.cik[n] for n in z})
    rows, held_days, var_rows, hard = [], [], {"plan": 0, "one session": 0, "mid price": 0}, []
    gapchg = {}
    days2 = 0
    for c, q in cik.groupby(cik):
        ns = list(q.index)
        if len(ns) < 2:
            continue
        idx = pd.DatetimeIndex(sorted(set().union(*[z[n].index for n in ns])))
        f = {k: np.column_stack([z[n][k].reindex(idx).to_numpy(float) for n in ns]) for k in ("tr", "trmid", "usd", "price", "low", "high", "vol", "div", "cpn", "size", "mid")}
        on = np.column_stack([z[n].on.reindex(idx).fillna(False).astype(bool).to_numpy() for n in ns])
        on[idx < "2015-01-01"] = False
        if not (on.sum(1) >= 2).any():
            continue
        tr = f["vol"] > 0
        dev, devm = gaps(f["tr"]), gaps(f["trmid"])
        ch = changes(dev, on, tr)
        var_rows["plan"] += sum(not k[3] for k in ch)
        var_rows["one session"] += sum(not k[3] for k in changes(dev, on, tr, two=False))
        chm = changes(devm, on, tr)
        var_rows["mid price"] += sum(not k[3] for k in chm)
        days2 += (on.sum(1) >= 2).sum()
        # hard fill on all line-days of the list, whatever the signal
        for i, n in enumerate(ns):
            o = z[n]
            nx = np.log((o.mid.shift(-1) + o["div"].shift(-1)) / o.price)
            nd = np.log(o.mid.shift(-1) / o.price)
            h = pd.DataFrame({"buy": nx.clip(lower=0), "sell": (-nx).clip(lower=0), "sellraw": (-nd).clip(lower=0), "size": o["size"]})[pd.Series(on[:, i], idx).reindex(o.index).to_numpy()]
            hard.append(h)
        # gaps' moves signed by coupon: dear coupon less low coupon, mean of the issuer
        cp = np.where(on, f["cpn"], np.nan)
        r = np.vstack([np.full(len(ns), np.nan), np.diff(f["tr"], axis=0)])
        r = np.where(on, np.clip(r, -.1, .1), np.nan)
        with np.errstate(all="ignore"):
            med = np.nanmean(cp, 1, keepdims=True)
            w = cp - med
            w = w / np.nansum(np.abs(w), 1, keepdims=True) * 2
            s = np.nansum(w * r, 1)
        s[(on.sum(1) < 2) | ~np.isfinite(w).any(1) | (np.nanmax(np.abs(np.nan_to_num(cp - med)), 1) < .001)] = np.nan
        gapchg[c] = pd.Series(s, idx)
        hold = np.full(len(idx), -1)
        for (a, _, b, _), nxt in zip(ch, [k[0] for k in ch[1:]] + [len(idx) - 1], strict=False):
            hold[a + 1:nxt + 1] = b
        for i in np.flatnonzero(hold >= 0):
            b = hold[i]
            if not on[i, b] or on[i].sum() < 2:
                continue
            k = on[i]
            held_days.append((idx[i], c, f["cpn"][i, b] - np.nanmean(f["cpn"][i, k]), f["price"][i, b] - np.nanmean(f["price"][i, k]), f["price"][i, b] > 25.5, (f["price"][i, k] > 25.5).mean(),
                              (ends[ns[b]][0] - idx[i]).days <= 90 and ends[ns[b]][0] < pd.Timestamp("2021-12-30"), np.mean([(ends[n][0] - idx[i]).days <= 90 and ends[n][0] < pd.Timestamp("2021-12-30") for n, u in zip(ns, k, strict=True) if u])))
        for s, a, b, forced in ch:
            if forced:
                rows.append({"c": c, "d": idx[s], "forced": True, "start": a < 0})
                continue
            now = dev[s, a, b]
            path = [dev[s - k, a, b] if s >= k else np.nan for k in (1, 2, 5, 10, 21, 42)]
            fall_b = np.nanmin(np.diff(f["tr"][max(s - 5, 0):s + 1, b]))
            near = {i: np.nansum(f["div"][max(s - 3, 0):s + 1, i]) > 0 for i in (a, b)}
            last21 = slice(max(s - 20, 0), s + 1)
            rows.append({"c": c, "d": idx[s], "forced": False, "now": now, **{f"b{k}": p for k, p in zip((1, 2, 5, 10, 21, 42), path, strict=True)}, "mid": devm[s, a, b], "mid1": devm[s - 1, a, b],
                         "atlow": f["price"][s, b] - f["low"][s, b] < .005, "athigh": f["high"][s, a] - f["price"][s, a] < .005,
                         "usd_s": min(f["usd"][s, a], f["usd"][s, b]), "usd_f": np.nanmin([f["usd"][s + 1, a], f["usd"][s + 1, b]]), "size": min(f["size"][s, a], f["size"][s, b]),
                         "p_new": f["price"][s, b], "p_old": f["price"][s, a], "cpn_new": f["cpn"][s, b], "cpn_old": f["cpn"][s, a],
                         "exdiv": near[a] or near[b], "found": ns[a] in found or ns[b] in found, "hole": any(abs((h - idx[s]).days) <= 180 for n in (ns[a], ns[b]) for h in holes.get(n, [])),
                         "end_new": (ends[ns[b]][0] - idx[s]).days if ends[ns[b]][0] < pd.Timestamp("2021-12-30") else 9999, "end_old": (ends[ns[a]][0] - idx[s]).days if ends[ns[a]][0] < pd.Timestamp("2021-12-30") else 9999,
                         "last_new": ends[ns[b]][1], "pinned": np.nanstd(np.diff(f["tr"][last21, b])[-8:]) < .0012 and abs(f["price"][s, b] - 25.2) < .4, "fall1": fall_b, "n": on[s].sum(),
                         "score_same": int(np.nanargmin(np.where(on[s], np.nanmean(np.where(on[s][:, None] & on[s][None, :], dev[s], np.nan), 1), np.nan))) == b})
    d = pd.DataFrame(rows)
    x = d[~d.forced].copy()
    iy = days2 / 252
    print(f"issuers with two on the list {gapchg.__len__()}, issuer-years {iy:.0f}; changes by the 2% rule {len(x)} ({len(x) / iy:.2f} a year an issuer), begun or forced by the list {int(d.forced.sum())} (of these first starts or restarts {int(d.start.fillna(False).astype(bool).sum())})")
    print("changes under other readings:", var_rows)
    print("changes by year", x.groupby(x.d.dt.year).size().to_dict(), "| of issuers", x.c.nunique(), "| share of the ten busiest", round(x.c.value_counts().head(10).sum() / len(x), 2))
    print("\n1. single prints")
    print("gap at the signal %, 10 to 90 in 100", pct(x.now, k=100))
    for k in (1, 2, 5, 10, 21, 42):
        print(f"  gap {k} sessions before %, middle {100 * x[f'b{k}'].median():.2f}; share of changes with gap then under 1%: {(x[f'b{k}'] < .01).mean():.0%}")
    print(f"  middle of the range, both sessions over 2%: {((x.mid > .02) & (x.mid1 > .02)).mean():.0%}; over 1.5%: {((x.mid > .015) & (x.mid1 > .015)).mean():.0%}; under 1% on the day: {(x.mid < .01).mean():.0%}")
    print(f"  bought line closed at the day's low {x.atlow.mean():.0%}, sold line at the high {x.athigh.mean():.0%}; both {(x.atlow & x.athigh).mean():.0%}")
    print(f"  largest fall in a session of the last five, bought line: over 3% {(x.fall1 < -.03).mean():.0%}, over 5% {(x.fall1 < -.05).mean():.0%}")
    print(f"  ex day of either line within the four sessions to the signal {x.exdiv.mean():.0%}; a line with found dividends {x.found.mean():.0%}, with a filled hole within half a year {x.hole.mean():.0%}")
    print("\n2. lasting reasons")
    print("price of the bought", pct(x.p_new), "of the sold", pct(x.p_old), f"| bought is the lower priced {(x.p_new < x.p_old).mean():.0%}; the lower coupon {(x.cpn_new < x.cpn_old - .0005).mean():.0%}, the higher {(x.cpn_new > x.cpn_old + .0005).mean():.0%}")
    print(f"bought above 25.5: {(x.p_new > 25.5).mean():.0%}, above 26: {(x.p_new > 26).mean():.0%}; sold above 25.5: {(x.p_old > 25.5).mean():.0%}, above 26: {(x.p_old > 26).mean():.0%}")
    h = pd.DataFrame(held_days, columns=["d", "c", "cpn", "price", "hi", "hiall", "endh", "endall"])
    print(f"held line-days: coupon against sisters {100 * h.cpn.mean():+.3f} points, price {h.price.mean():+.2f} dollars; above 25.5 held {h.hi.mean():.1%} sisters {h.hiall.mean():.1%}; within 90 days of its end held {h.endh.mean():.2%} sisters {h.endall.mean():.2%}")
    print("\n3. calls")
    for k in (30, 60, 90, 180):
        print(f"  bought ends within {k} days {(x.end_new <= k).mean():.1%} ({int((x.end_new <= k).sum())}), sold ends {(x.end_old <= k).mean():.1%} ({int((x.end_old <= k).sum())})")
    print(f"  bought looks pinned near 25 (moves of the last 8 sessions under 0.12%): {int(x.pinned.sum())}")
    e = x[x.end_new <= 60]
    print("  bought and ended within 60 days: ends between 24 and 26:", int(e.last_new.between(24, 26).sum()), "of", len(e))
    # how a call shows in the gap: lines on the list that ended near 25 to 2018, price 63, 42, 30, 21, 10, 1 sessions before the end
    prem, idle = [], []
    lone = 0
    for n, o in z.items():
        if ends[n][0] <= pd.Timestamp("2018-12-15") and 24 <= ends[n][1] <= 26 and o.on.iloc[-126:].any() and len(o) > 130:
            prem.append([o.price.iloc[-1 - k] - 25 for k in (63, 42, 30, 21, 10, 0)])
            lone += 1
            idle.append(int(o.on.iloc[-1]))
    print(f"  lines that ended near 25 to 2018 and had been on the list: {lone}; price less 25, sessions before the end 63 42 30 21 10 0: 25th", np.round(np.quantile(prem, .25, 0), 2).tolist(), "middle", np.round(np.median(prem, 0), 2).tolist(), "90th", np.round(np.quantile(prem, .9, 0), 2).tolist(), f"| still on the list on the last day {np.mean(idle):.0%}")
    allend = [ends[n][1] for n, o in z.items() if ends[n][0] <= pd.Timestamp("2018-12-15") and o.on.iloc[-126:].any()]
    a = pd.Series(allend)
    print("  all ends of listed lines to 2018 by last price: under 15", int((a < 15).sum()), "| 15 to 24", int(a.between(15, 24, inclusive="left").sum()), "| 24 to 26", int(a.between(24, 26).sum()), "| over 26", int((a > 26).sum()))
    print("\n4. dollars, the thinner of the two lines")
    print("fill day", pct(x.usd_f, (.01, .05, .1, .25, .5), 1, 0), f"| under 5,000 {(x.usd_f < 5e3).mean():.1%}, 20,000 {(x.usd_f < 2e4).mean():.1%}, 50,000 {(x.usd_f < 5e4).mean():.1%}, 100,000 {(x.usd_f < 1e5).mean():.1%} | usual size under 300,000: {(x['size'] < 3e5).mean():.0%}")
    hh = pd.concat(hard)
    for name, u in (("all", hh), ("100k to 300k", hh[hh["size"] < 3e5]), ("over 300k", hh[hh["size"] >= 3e5])):
        print(f"  hard fill on any line-day, {name}: buy {100 * u.buy.mean():.2f}%, sell {100 * u.sell.mean():.2f}%, together {100 * (u.buy + u.sell).mean():.2f}% a change; if a dividend of the next day is not put back {100 * (u.buy + u.sellraw).mean():.2f}%")
    print("\n5. moving together")
    G = pd.DataFrame(gapchg)
    G = G[(G.index >= "2015-01-01")]
    for name, k in (("day", G), ("21 sessions", G.fillna(0).where(G.notna()).rolling(21, min_periods=15).sum().iloc[::21])):
        k = k.loc[:, k.notna().sum() >= .5 * len(k)]
        cc = k.corr(min_periods=20).to_numpy()
        o = cc[np.triu_indices_from(cc, 1)]
        mean = k.mean(axis=1)
        print(f"  high coupon less low coupon, {name}: issuers {k.shape[1]}, mean correlation between issuers {np.nanmean(o):.2f}; swing of the equal mix against independent ones {mean.std() / (k.std().mean() / np.sqrt(k.shape[1])):.1f} times")
    w = h.groupby("d").cpn.mean() * 100
    print("  tilt of the held lines in coupon, points, by quarter", w.resample("QE").mean().round(3).tolist())
    m = x.groupby(x.d.dt.to_period("M")).size()
    print("  changes by month: share of the five busiest months", round(m.sort_values().tail(5).sum() / m.sum(), 2), "of", len(m), "| within the busiest months, share to the lower coupon", [(str(p), int(v), round(float((x[x.d.dt.to_period('M') == p].cpn_new < x[x.d.dt.to_period('M') == p].cpn_old).mean()), 2)) for p, v in m.sort_values().tail(5).items()])
    print(f"  bought is also the line with the lowest mean gap of all sisters (issuers of three and more): {x[x.n > 2].score_same.mean():.0%}")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
