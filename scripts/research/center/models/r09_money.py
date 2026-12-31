# ruff: noqa: B023, B905, C408, E402, E501, E731, UP031
"""models-r09: the account of the group from SAVED leads (search files, page masters-r08, look of momentum-r08) and counted cases.
No lead is computed. Swing and largest loss come from the days of 2017 to 2021 with one random sign for the whole day (drawn without a seed, not kept).
Rules: rounds/models-r09.md, written before."""
import os
import sys
from statistics import NormalDist

import numpy as np
import pandas as pd
from r09_links import FIRST, MAIN, cases, place, tables

N = NormalDist()
DRAWS = int(os.environ.get("R09_DRAWS", 200))
#        lead before cost and cost there and back, bp: with the auction where the order can go there; as tested; source file and line
SAVED = {"results": (39.6, 7.2, 39.6, 7.2, "notes/momentum-r08_look.txt; cases equal, official auctions"),
         "IS02B": (18.0, 10.8, 18.0, 10.8, "search/intraday_stocks/trials.csv:41"),
         "NC01B2": (53.8, 7., 47.5, 15.7, "search/news_clock/trials.csv:30; path from the close of the day: -47.5 less 6.3"),
         "NC09C": (36.0, 7., 54.9, 16.5, "search/news_clock/trials.csv:43; path: -54.9 less -18.9"),
         "NC01C": (25.1, 7., 25.5, 17.3, "search/news_clock/trials.csv:4; path: 25.5 less 0.4"),
         "NC08": (12.7, 7., 13.4, 23.2, "search/news_clock/trials.csv:38; path: 13.4 less 0.7"),
         "V_break": (30.47, 7., 30.47, 21.57, "results/chart_patterns/rules.csv:59"),
         "V_round": (23.67, 7., 23.67, 21.68, "results/chart_patterns/rules.csv:69"),
         "R1_triangle": (66.4, 7., 66.4, 21.08, "results/chart_patterns/rules.csv:16"),
         "V_air": (45.75, 7., 45.75, 21.27, "results/chart_patterns/rules.csv:68"),
         "B_traded": (22.09 / 2, 7., 22.09 / 2, 21., "results/x_rs_short_map/tests.csv:59; half of the difference of two groups"),
         "A3_sectors": (40.6 / 2, 7., 40.6 / 2, 21., "results/x_rs_short_map/tests.csv:33; half of the difference of two groups"),
         "P04B": (20.6, 7., 20.6, 8.6, "search/pressure/trials.csv:39"),
         "IN01": (10.9, 4.07, 10.9, 4.07, "search/intraday/trials.csv:12"),
         "P10C": (27.7, 10.2, 27.7, 10.2, "search/pressure/trials.csv:37")}
FIRSTROW = {"R1_triangle": (19.4, 5), "V_air": (35.7, 5), "A3_sectors": (4.7 / 2, 5), "P04B": (13.9, 20)}
# saved gain a case by year, 2017 to 2021, in the direction of the trade (lead; IS02B plain gain; results after cost), same rows as SAVED
BY_YEAR = {"results": (66, 12, -46, 125, 46), "IS02B": (21, 20, -4, 40, 18), "NC01B2": (27, -1, 14, 162, 7), "NC09C": (12, 46, 16, 148, 48), "NC01C": (-8, 7, 20, 39, 20), "NC08": (38, 10, 16, 5, -6),
           "V_break": (40, -17, 14, 50, 66), "V_round": (7, 20, 9, 81, 1), "R1_triangle": (88, 112, 44, 2, 88), "V_air": (43, 23, 14, 34, 114), "B_traded": (-18, 13, 23, 77, 15), "A3_sectors": (76, 76, 79, -68, 41), "P04B": (5, -13, 24, 80, 2)}
TWELVE = [k for k in MAIN if k != "V_round"]
MOMENT = {"9:28": 0, "9:31": 1, "10:01": 2, "close": 3}
YEARS_LATER = 4.95


def nets(x, f, bill="auction", floor=None, leads=None):
    """Net gain a case in bp at size f, after cost, lost interest and loan fee."""
    k = 0 if bill == "auction" else 2
    if bill == "better":
        a, b = nets(x, f, "auction"), nets(x, f, "tested")
        full = {p: (SAVED[p][0] - SAVED[p][1]) >= (SAVED[p][2] - SAVED[p][3]) for p in SAVED}
        return np.where(x.part.map(full), a, b)
    lead = x.part.map({p: (leads or {}).get(p, SAVED[p][k]) for p in SAVED}).to_numpy(float)
    cost = x.part.map({p: SAVED[p][k + 1] for p in SAVED}).to_numpy(float)
    if floor is not None:
        cost = np.where(cost == 7., floor, cost)
    nights = (x.exit - x.entry).dt.days.to_numpy()
    short = (x.side.to_numpy() < 0) & (nights > 0)
    return f * lead - cost - short * (200 * nights / 365 + 3 * (x.b - x.a).to_numpy() / 10)


def fill(x, places, days, rng, first=None, own=None):
    """Which cases get a place. `first`: a rank, lowest served first inside one moment (else by lot). `own`: places kept for each idea."""
    x_a, x_b, x_i, m = x.a.to_numpy(), x.b.to_numpy(), x.i.to_numpy(), x.moment.map(MOMENT).to_numpy()
    part = pd.factorize(x.part)[0]
    order = np.lexsort((rng.random(len(x)), np.zeros(len(x)) if first is None else first, m, x_a))
    cap = np.full(part.max() + 1, own if own else 0)
    free = places
    out, busy = np.zeros(len(x), bool), set()
    used = np.zeros(part.max() + 1, int)
    ends = {}                                                # (day, moment) of the end -> cases
    refused_full, refused_same = 0, 0
    keys = x_a[order] * 4 + m[order]
    cuts = np.flatnonzero(np.r_[True, keys[1:] != keys[:-1], True])
    for c0, c1 in zip(cuts[:-1], cuts[1:]):
        key = keys[c0]
        for e in [q for q in ends if q <= key]:                  # an end in a closing auction frees the place for the same auction
            for j in ends.pop(e):
                free += 1
                used[part[j]] -= 1
                busy.discard(x_i[j])
        for j in order[c0:c1]:
            if own:
                if used[part[j]] >= cap[part[j]]:
                    refused_full += 1
                    continue
            elif free <= 0:
                refused_full += 1
                continue
            if x_i[j] in busy and x_i[j] >= 0:
                refused_same += 1
                continue
            out[j] = True
            free -= 1
            used[part[j]] += 1
            busy.add(x_i[j])
            ends.setdefault(x_b[j] * 4 + 3, []).append(j)
    return out, refused_full, refused_same


def daily(x, stake, T, shape, less):
    """Sum of a day over the account (share of the account), before any sign."""
    s = np.zeros(shape[0])
    for a, b, i, sd in zip(x.a, x.b, x.i, x.side):
        if i < 0:
            continue
        if a == b:
            s[a] += sd * stake * T["day_less" if less else "day"][a, i]
        else:
            s[a + 1: b + 1] += sd * stake * T["night_less" if less else "night"][a + 1: b + 1, i]
    return s


def losses(s, gain, rng):
    """Largest loss of a path, in parts of the money at the start: the days with random signs, plus the expected gain. The stake is fixed,
    so days are added and not compounded (checker, 31 December 2026)."""
    e = np.cumsum(s * rng.choice([-1., 1.], len(s)) + gain / 252)
    return (e - np.maximum.accumulate(np.r_[0., e])[1:]).min()


def run(x, places, T, days, f0, name, bill="auction", floor=None, leads=None, ceiling=None, own=None, sizes=(1., .5, .25), draws=DRAWS, show=True):
    rng = np.random.default_rng()
    yrs = (len(days) - f0) / 252
    if ceiling is not None:                                    # places first to the best gain a day after cost at this size, losers left out
        v = pd.Series(nets(x, ceiling, bill, floor, leads)).groupby(x.part.to_numpy()).transform("mean")     # by part, not by case (checker)
        x = x[(v > 0).to_numpy()].reset_index(drop=True)
        if not len(x):
            print(f"{name}: no part earns its cost")
            return None
        v = nets(x, ceiling, bill, floor, leads) / np.maximum((x.b - x.a).to_numpy(), 1)
    if own:
        places = own * x.part.nunique()
    stake = 1 / places
    N_ = {f: nets(x, f, bill, floor, leads) for f in sizes}
    acc = {f: [] for f in sizes}
    work, net_long, taken, sw, sw2, S1, S2, rf, rs = [], [], [], [], [], [], [], [], []
    long_, shorts = (x.side > 0).to_numpy(), (x.side < 0).to_numpy()
    span = np.where(x.a == x.b, 0, x.b - x.a)
    for d in range(draws):
        t, a, b = fill(x, places, days, rng, None if ceiling is None else -v, own)
        rf.append(a), rs.append(b)
        for f in sizes:
            acc[f].append(N_[f][t].sum() * stake / yrs / 100)
        work.append(100 * span[t].sum() * stake / (len(days) - f0))
        net_long.append(100 * (span[t & long_].sum() - span[t & shorts].sum()) * stake / (len(days) - f0))
        taken.append(x.part[t].value_counts() / yrs)
        if d < 60:
            y = x[t]
            s1, s2 = daily(y, stake, T, (len(days),), True)[f0:], daily(y, stake, T, (len(days),), False)[f0:]
            S1.append(s1), S2.append(s2)
            sw.append(np.sqrt((s1 ** 2).mean() * 252) * 100), sw2.append(np.sqrt((s2 ** 2).mean() * 252) * 100)
    r = {"form": name, "places": places, "cases a year": round(sum(z.sum() for z in taken) / draws), "refused, all places taken, a year": round(np.mean(rf) / yrs), "money over night %": round(np.mean(work)), "bought less sold %": round(np.mean(net_long)),
         "swing": round(np.mean(sw), 1), "swing, market in": round(np.mean(sw2), 1)}
    for f in sizes:
        g = np.mean(acc[f])
        r[f"a year x{f}"] = round(g, 1)
    h = .5 if ceiling is None else ceiling
    g = np.mean(acc[h])
    r["chance %"] = round(100 * (1 - N.cdf(1.645 - g / (np.mean(sw) / np.sqrt(YEARS_LATER)))))
    r["chance at full %"] = round(100 * (1 - N.cdf(1.645 - np.mean(acc[sizes[0]]) / (np.mean(sw) / np.sqrt(YEARS_LATER))))) if ceiling is None else None
    r["with the market at 6"] = round(g + 6 * np.mean(net_long) / 100, 1)
    q1 = [losses(s, g / 100, rng) for s in S1 for _ in range(4)]
    q2 = [losses(s, g / 100, rng) for s in S2 for _ in range(4)]
    r["loss middle/worst 20th"] = f"{100 * np.median(q1):.0f}/{100 * np.quantile(q1, .05):.0f}"
    r["loss, market in"] = f"{100 * np.median(q2):.0f}/{100 * np.quantile(q2, .05):.0f}"
    if show:
        print("\n" + "; ".join(f"{k}: {v}" for k, v in r.items() if v is not None))
        print("   cases a year by part:", (sum(z.reindex(SAVED, fill_value=0) for z in taken) / draws).round(1).loc[lambda z: z > 0].to_dict(), flush=True)
    return r


def paper(x, T, days, f0, parts):
    """Every case taken, each idea the same share of the money, spread evenly over its open cases: no small account can hold it; the widest spread there is."""
    n, k = len(days) - f0, len(parts)
    s, gain = np.zeros(n), {1.: 0., .5: 0., .25: 0.}
    for p in parts:
        y = x[x.part == p]
        w, z = np.zeros(len(days)), np.zeros(len(days))
        g = {f: np.zeros(len(days)) for f in gain}
        v = {f: nets(y, f) for f in gain}
        for q, (a, b, i, sd) in enumerate(zip(y.a, y.b, y.i, y.side)):
            c = slice(a, a + 1) if a == b else slice(a + 1, b + 1)
            w[c] += 1
            if i >= 0:
                z[c] += sd * T["day_less" if a == b else "night_less"][c, i]
            for f in gain:
                g[f][c] += v[f][q] / (c.stop - c.start)
        on = np.maximum(w, 1)
        s += (z / on)[f0:] / k
        for f in gain:
            gain[f] += (g[f] / on)[f0:].sum() / k / (n / 252) / 100
    sw = np.sqrt((s ** 2).mean() * 252) * 100
    print(f"\npaper form, {k} ideas: swing {sw:.1f}; a year at full, half, quarter size " + " / ".join(f"{gain[f]:.1f}" for f in gain) + f"; chance at half {100 * (1 - N.cdf(1.645 - gain[.5] / (sw / np.sqrt(YEARS_LATER)))):.0f}")


def main():
    x = cases()
    days, names, T = tables()
    x = place(x, days, names)
    f0 = days.searchsorted(FIRST)
    print("cases without a price series:", x[x.i < 0].groupby("part").size().to_dict())
    hold = {p: int((g.b - g.a).mean()) for p, g in x.groupby("part")}
    print("\nbill of a case, bp (lead before cost, cost, interest and loan; net at full, half, quarter size; net at half a session held)")
    for p in SAVED:
        y = x[x.part == p]
        v = {f: nets(y, f).mean() for f in (1., .5, .25)}
        fee = SAVED[p][0] - SAVED[p][1] - v[1.]
        print(f"  {p:12s} hold {hold[p]:2d}  lead {SAVED[p][0]:5.1f}  cost {SAVED[p][1]:4.1f}  interest, loan {fee:4.1f}  net {v[1.]:5.1f} {v[.5]:5.1f} {v[.25]:5.1f}   {v[.5] / max(hold[p], 1):5.1f}   as tested at half {.5 * SAVED[p][2] - SAVED[p][3] - fee:5.1f}   {SAVED[p][4]}")
    sub = lambda q: x[x.part.isin(q)].reset_index(drop=True)
    t = sub(TWELVE)
    o = []
    for n in (10, 20, 40):
        o.append(run(t, n, T, days, f0, "MAIN" if n == 10 else "main with more places"))
    o.append(run(t, 0, T, days, f0, "kind i: own places for each idea, 4 each", own=4))
    for n in (10, 20, 40):
        o.append(run(t, n, T, days, f0, "kind ii: ceiling, best at half size first", ceiling=.5))
    o.append(run(sub(MAIN), 10, T, days, f0, "nothing merged, 13"))
    o.append(run(sub([k for k in TWELVE if k != "R1_triangle"]), 10, T, days, f0, "all broken levels one idea, 11"))
    o.append(run(sub(list(SAVED)), 10, T, days, f0, "everything left out put back, 15"))
    o.append(run(t, 10, T, days, f0, "bill of 3.2 instead of 7 in auctions", floor=3.2))
    o.append(run(t, 10, T, days, f0, "the better of auction and tested fill", bill="better"))
    y = t.copy()
    for p, (_, h) in FIRSTROW.items():
        q = (y.part == p).to_numpy()
        y.loc[q, "b"] = np.minimum(y.a[q] + h, len(days) - 1)
        y.loc[q, "exit"] = days[y.b[q]]
    o.append(run(y, 10, T, days, f0, "very first row of each idea (cases of the later row)", leads={p: v[0] for p, v in FIRSTROW.items()}))
    # asked after the sums above had been seen
    o.append(run(sub([k for k in TWELVE if k not in ("B_traded", "A3_sectors")]), 10, T, days, f0, "after: without the two group books, 10"))
    few = [k for k in TWELVE if k not in ("B_traded", "A3_sectors", "P04B")]
    o.append(run(sub(few), 10, T, days, f0, "after: and without P04B, 9"))
    o.append(run(sub(few), 0, T, days, f0, "after: the 9, own places, 4 each", own=4))
    less = {p: SAVED[p][0] * (sum(v) - v[3]) / 4 / (sum(v) / 5) for p, v in BY_YEAR.items()}
    print("\nleads scaled to the plain mean of the four years without 2020:", {k: round(v, 1) for k, v in less.items()})
    o.append(run(t, 10, T, days, f0, "after: leads without 2020", leads=less))
    o.append(run(t, 0, T, days, f0, "after: leads without 2020, own places, 4 each", leads=less, own=4))
    paper(x, T, days, f0, TWELVE)
    paper(x, T, days, f0, list(SAVED))
    pd.set_option("display.width", 300)
    pd.set_option("display.max_columns", 40)
    print("\nThe gate: main form, ten places, half size: at least 5.0 a year and 60 in 100. Here", o[0]["a year x0.5"], "a year and", o[0]["chance %"], "in 100:", "met" if o[0]["a year x0.5"] >= 5 and o[0]["chance %"] >= 60 else "MISSED")
    print("\n" + pd.DataFrame([r for r in o if r]).drop(columns=["refused, all places taken, a year"]).to_string(index=False))


if __name__ == "__main__":
    sys.exit(main())
