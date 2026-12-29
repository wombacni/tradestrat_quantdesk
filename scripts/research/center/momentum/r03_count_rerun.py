# ruff: noqa: E501
"""Counts before the rerun of best_stock (best three of the past half year, held six months) on the bought prices. COUNTS ONLY: which names are
picked and what is unclear about them. No later return of a pick is computed, none is printed.

    QUANTDESK_STORE=... python scripts/research_center.py run -- python scripts/research/center/momentum/r03_count_rerun.py
"""
from __future__ import annotations

import sys
from collections import Counter

import numpy as np
import pandas as pd
import r03_wide as w
import yaml

sys.path[:0] = [str(w.ROOT / "scripts/research/best_stock"), str(w.ROOT)]
import run as old  # noqa: E402

C = yaml.safe_load((w.ROOT / "config/research/mo_small_leaders_count.yaml").read_text())["rerun"]
WATCH, HOLD, TOP = C["watch_months"], C["hold_months"], C["names"]
FALSE_DAYS = yaml.safe_load((w.ROOT / "config/research/mo_narrow_or_wide.yaml").read_text())["false_days"]


def mend(d: dict) -> dict:
    """As narrow_or_wide.mend."""
    c = d["close"].copy()
    for n, day, _ in FALSE_DAYS:
        t = c.index.get_loc(pd.Timestamp(day))
        before = c[n].iloc[:t].dropna()
        c.iloc[:t, c.columns.get_loc(n)] = c[n].iloc[:t] * (c[n].iloc[t] / before.iloc[-1])
    return {**d, "close": c}


def best(r: np.ndarray, n: int) -> np.ndarray:
    return np.argsort(-np.where(np.isfinite(r), r, -np.inf), kind="stable")[: min(n, int(np.isfinite(r).sum()))]


def alike(x: np.ndarray, Y: np.ndarray) -> tuple[int, float]:
    """The column of Y that shows the same company as x: equal daily returns on most common days, or, where an old series is rounded (small
    adjusted prices), a correlation from C.same_corr."""
    both = np.isfinite(x)[:, None] & np.isfinite(Y)
    n = both.sum(axis=0)
    eq = ((np.abs(x[:, None] - Y) < C["same_day"]) & both).sum(axis=0) / np.maximum(n, 1)
    eq[n < C["min_days"]] = 0
    k = int(eq.argmax())
    if eq[k] >= C["same_share"]:
        return k, float(eq[k])
    u, v = np.where(both, x[:, None], 0.0), np.where(both, Y, 0.0)
    u, v = np.where(both, u - u.sum(0) / np.maximum(n, 1), 0), np.where(both, v - v.sum(0) / np.maximum(n, 1), 0)
    with np.errstate(all="ignore"):
        c = np.where(n >= C["min_days"], (u * v).sum(0) / np.sqrt((u**2).sum(0) * (v**2).sum(0)), 0)
    k = int(np.nan_to_num(c).argmax())
    return (k, float(c[k])) if c[k] >= C["same_corr"] else (-1, float(c[k]))


def table(title: str, by: dict, cols: list[str]) -> None:
    print(f"\n### {title}\n\n| Year | " + " | ".join(cols) + " |\n|" + "---|" * (len(cols) + 1))
    for y in sorted(by):
        print(f"| {y} | " + " | ".join(str(by[y].get(c, 0)) for c in cols) + " |")
    tot = Counter()
    for y in by:
        tot.update(by[y])
    print("| all | " + " | ".join(str(round(tot.get(c, 0), 1)) for c in cols) + " |")


def main() -> None:
    L = w.lines()
    memb = set()
    for y in range(1997, 2022):
        x = w.panel.load(["member"], start=f"{y}-01-01", end=f"{y}-12-31")
        memb |= set(x.sec[x.member].unique())
    P = w.Wide(np.array(sorted(memb)))
    L = L.set_index("sec").loc[P.secs]
    company, common = pd.factorize(L.company)[0], L.common.to_numpy(bool)
    ends = pd.read_parquet(w.panel.store() / "panel/ends.parquet").set_index("sec")
    raw = old.load("2021-12-31")
    mk = {"old": old.Market(raw), "mended": old.Market(mend(raw))}
    print("Panel:", w.stamp(), "| old days", len(mk["old"].days), "new", len(P.days), "| lines ever member", len(P.secs), ", not common:", int((~common).sum()))
    od = mk["old"].days
    of_old = {(d.year, d.month): m for m, d in enumerate(od[mk["old"].ends])}
    gap = [(P.days[e].date(), od[mk["old"].ends[of_old[(P.days[e].year, P.days[e].month)]]].date()) for e in P.ends if (P.days[e].year, P.days[e].month) in of_old]
    print("month ends on different days, old and new:", sum(a != b for a, b in gap), "of", len(gap), "| sessions only in one calendar from 2000:", len(set(P.days[P.days >= od[0]]) ^ set(od)))

    cover, same = {}, {k: {} for k in mk}
    why, whyold = {k: {} for k in mk}, {k: {} for k in mk}
    marks, twins, stops, ties, odd = {}, {}, {}, Counter(), Counter()
    vals = {k: Counter() for k in mk}
    print("check of the marks, member line-days with jump, spike, huge, no volume, otc:", [int(((P.mark & bit > 0) & P.member).sum()) for bit in (w.JUMP, w.SPIKE, w.HUGE, w.NOVOL, w.OTC)])
    oret = {k: np.vstack([np.full(m.px.shape[1], np.nan), np.where(m.real[1:] & m.real[:-1], m.px[1:] / m.px[:-1] - 1, np.nan)]) for k, m in mk.items()}
    pos_old = od.get_indexer(P.days)
    for m in range(WATCH, len(P.ends)):
        t, s = P.ends[m], P.ends[m - WATCH]
        y = P.days[t].year
        r = P.past(t, s)
        r[~P.member[t]] = np.nan
        pick = best(r, TOP)
        cv = cover.setdefault(y, Counter())
        cv["n"] += 1
        cv["lines"] += int(P.member[t].sum())
        cv["new"] += int(np.isfinite(r).sum())
        # ties and what the frozen rule leaves open
        v = np.sort(r[np.isfinite(r)])[::-1]
        ties["month ends"] += 1
        ties["place 3 and 4 equal"] += int(v[TOP - 1] == v[TOP])
        ties["place 3 and 4 within 1 point"] += int(v[TOP - 1] - v[TOP] < 0.01)
        ties["picks with a base day nobody traded"] += int((P.mark[s, pick] & w.NOVOL > 0).sum())
        ties["picks with a spike on the signal day (known a day later)"] += int((P.mark[t, pick] & w.SPIKE > 0).sum())
        ties["picks member at the signal, not at the fill"] += int((~P.member[t + 1, pick]).sum()) if t + 1 < len(P.days) else 0
        ties["picks not common stock"] += int((~common[pick]).sum())
        ties["picks not the panel's primary class"] += int((~P.primary[t, pick]).sum())
        ties["member lines without a price at the start (listed in the half year), a month"] += int((P.member[t] & P.row[t] & ~P.row[s]).sum())
        spells = [int(P.row[s : t + 1, k].sum() < t - s + 1) for k in pick]
        ties["picks with a gap in the half year"] += sum(spells)
        # marks
        mc = marks.setdefault(y, Counter())
        W, S = P.mark[s + 1 : t + 1][:, pick], P.mark[t, pick]
        for name, bit in (("jump", w.JUMP), ("spike", w.SPIKE), ("huge", w.HUGE), ("otc", w.OTC)):
            mc[name + " window"] += int((W & bit > 0).any(axis=0).sum())
            mc[name + " signal"] += int((S & bit > 0).sum())
        if t + 1 < len(P.days):
            F = P.mark[t + 1, pick]
            mc["any fill"] += int((F & (w.JUMP | w.SPIKE | w.HUGE | w.OTC) > 0).sum())
            mc["no volume fill"] += int((F & w.NOVOL > 0).sum())
            mc["no row fill"] += int((~P.row[t + 1, pick]).sum())
        mc["picks"] += len(pick)
        tw = twins.setdefault(y, Counter())
        tw["two classes in the three"] += int(len(set(company[pick])) < len(pick))
        lead = [k for k in np.flatnonzero(np.isfinite(r)) if (company == company[k]).sum() > 1]
        tw["members of companies with two rankable classes, a month"] += sum(1 for k in lead if sum(company[j] == company[k] for j in lead) > 1) / 12
        # endings while held
        if t + 1 < len(P.days):
            b = min(P.ends[m + HOLD] + 1 if m + HOLD < len(P.ends) else len(P.days) - 1, len(P.days) - 1)
            st = stops.setdefault(y, Counter())
            for k in pick:
                h = P.row[t + 2 : b + 1, k]
                off = (P.mark[t + 2 : b + 1, k] & w.OTC > 0)
                if off.any():
                    st["left the exchange"] += 1
                if len(h) and not h.all() and L.ended.iloc[k]:
                    e = ends.loc[P.secs[k]]
                    st[f"{e.reason} ({e.payment})" if e.payment else e.reason] += 1
                elif len(h) and not h.all():
                    st["gap, goes on"] += 1
            leave = (~P.member[t + 2 : b + 1, pick]).any(axis=0) & P.member[t + 1, pick]
            st["leaves the index while held"] += int(leave.sum())
        # old against new
        key = (P.days[t].year, P.days[t].month)
        for name, M in mk.items():
            if key not in of_old or of_old[key] < WATCH:
                continue
            mo = of_old[key]
            if name == "old":
                cv["n old"] += 1
                cv["old"] += int(np.isfinite(M.past(mo, WATCH, False)).sum())
            q = M.past(mo, WATCH, False)
            opick = best(q, TOP)
            Y = oret[name][pos_old[s + 1 : t + 1]]
            X = np.where(P.row[s + 1 : t + 1], P.ret[s + 1 : t + 1], np.nan)
            link = {int(k): alike(X[:, k], Y) for k in pick}
            got = {j: k for k, (j, _) in link.items() if j >= 0}
            sm, wy, wo = same[name].setdefault(y, Counter()), why[name].setdefault(y, Counter()), whyold[name].setdefault(y, Counter())
            sm[str(len(set(opick) & set(got)))] += 1
            sm["same picks"] += len(set(opick) & set(got))
            sm["month ends"] += 1
            for k in pick:
                j = link[int(k)][0]
                if j >= 0 and np.isfinite(q[j]):
                    vals[name]["new picks rankable in both"] += 1
                    vals[name]["of these the half year differs by more than a point"] += int(abs(q[j] - r[k]) > C["value_differs"])
                if j in opick:
                    continue
                if j < 0:
                    wy["old has no price"] += 1
                elif not M.member[mk["old"].ends[mo], j]:
                    wy["not a member in old"] += 1
                elif not np.isfinite(q[j]):
                    wy["old has no full half year"] += 1
                elif abs(q[j] - r[k]) > C["value_differs"]:
                    wy["value differs"] += 1
                else:
                    wy["same value, pushed out in old"] += 1
            cut = np.sort(r[np.isfinite(r)])[::-1][TOP - 1]
            for j in opick:
                if j in got:
                    continue
                k, _ = alike(Y[:, j], X)
                if k < 0:
                    wo["no such line among new members ever"] += 1
                    odd[M.names[j].split(".")[0]] += name == "old"
                elif not P.member[t, k]:
                    wo["not a member in new"] += 1
                elif not np.isfinite(r[k]):
                    wo["new has no full half year"] += 1
                elif abs(q[j] - r[k]) > C["value_differs"] and q[j] > cut:
                    wo["value differs"] += 1
                else:
                    wo["same value, a stronger name came in"] += 1

    print("\n### 1. Members with a rankable half year at month ends (mean a month)\n\n| Year | Members (new panel, lines) | Rankable, new | Rankable, old | Old, share |\n|---|---|---|---|---|")
    for y, c in cover.items():
        n = c["n"]
        o = c["old"] / c["n old"] if c["n old"] else 0
        print(f"| {y} | {c['lines'] / n:.0f} | {c['new'] / n:.0f} | {o:.0f}{'' if c['n old'] in (0, n) else ' (' + str(c['n old']) + ' months)'} | {o / (c['lines'] / n):.0%} |")
    for name in mk:
        table(f"2. Same picks, {name} against new: month ends by the number of picks alike", same[name], ["month ends", "3", "2", "1", "0", "same picks"])
        table(f"2. New picks that {name} did not have, why", why[name], ["old has no price", "old has no full half year", "not a member in old", "value differs", "same value, pushed out in old"])
        table(f"2. Picks of {name} that new does not have, why", whyold[name], ["same value, a stronger name came in", "value differs", "not a member in new", "new has no full half year", "no such line among new members ever"])
    print("\nvalues of the picks:", {k: dict(v) for k, v in vals.items()})
    if odd:
        print("symbols of old picks without a line in the new panel's members (count of month ends):", dict(odd.most_common(12)))
    table("3. Marks at the new picks", marks, ["picks", "jump window", "spike window", "huge window", "otc window", "jump signal", "spike signal", "huge signal", "otc signal", "any fill", "no volume fill", "no row fill"])
    table("3. Two classes of one company", {y: Counter({k: round(v, 1) for k, v in c.items()}) for y, c in twins.items()}, ["two classes in the three", "members of companies with two rankable classes, a month"])
    keys = [k for k, _ in sum((Counter(c) for c in stops.values()), Counter()).most_common()]
    table("3. New picks whose series ends, or that leave, while held (year of the signal)", stops, keys)
    print("\n### 4. Open points, counted over all month ends\n")
    for k, v in ties.items():
        print(f"- {k}: {v if 'a month' not in k else round(v / ties['month ends'], 1)}")


if __name__ == "__main__":
    main()
