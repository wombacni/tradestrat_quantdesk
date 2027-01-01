# ruff: noqa: E501
"""Round cross_asset-r12, the skeptic's own counts on the design. Shares and dollars traded, holdings, dates, payments.
No return, no close against an earlier close or against 25. Prints statistics only.

    python skeptic_r12.py <scratch folder>
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import r12_halves as lot  # noqa: E402


def main(out: Path) -> None:
    t = pd.read_parquet(out / "papers.parquet")
    t = t[t.par25].copy()
    t["half"] = lot.sides(t)
    d = pd.read_parquet(out / "days.parquet", columns=["ticker", "date", "close", "volume"])
    d = d[d.ticker.isin(t.ticker)].sort_values(["ticker", "date"])
    s = pd.DatetimeIndex(np.sort(d.date.unique()))
    pos = pd.Series(range(len(s)), index=s)
    last = [pos[x] for x in pd.Series(s, index=s).groupby([s.year, s.month]).max()]
    third = [pos[x] for x in s if x.weekday() == 4 and 15 <= x.day <= 21 and x.month in (1, 4, 7, 10)]
    third = [x for x in third if s[x] >= pd.Timestamp("2015-01-01")]
    ref = {}
    for x in third:
        ff = pd.Timestamp(s[x].year, s[x].month, 1)
        ff += pd.Timedelta(days=(4 - ff.weekday()) % 7)
        ref[x] = s.searchsorted(ff) - 5
    n = t[t.new].copy()
    n["p"] = pos.reindex(n["first"]).to_numpy()
    vol = d[d.ticker.isin(n.ticker)].pivot(index="date", columns="ticker", values="volume").reindex(s)
    V = {k: vol[k].to_numpy() for k in vol}

    def burst(k: str, i: int) -> float:
        v = V[k]
        if i < 0 or i + 3 >= len(v):
            return np.nan
        w = np.r_[v[max(i - 6, 0):max(i - 1, 0)], v[i + 2:i + 7]]
        w = w[~np.isnan(w)]
        return v[i] / np.median(w) if len(w) >= 5 and np.median(w) > 0 else np.nan

    def line(x) -> str:
        x = pd.Series(x, dtype=float).dropna()
        return f"middle {x.median():5.2f}, above three {np.mean(x > 3):4.0%}, n {len(x)}"

    edges = [(0, 1), (2, 3), (4, 6), (7, 10), (11, 15), (16, 23)]
    a, b = pd.Timestamp("2019-11-01"), pd.Timestamp("2021-12-20")
    ice = n[n["first"].between(a, b)].copy()
    spy = n[n["first"] <= "2018-12-31"].copy()
    nxt = lambda p, days: next((x for x in days if x >= p), None)  # noqa: E731
    ice["me"] = [nxt(p, last) for p in ice.p]
    spy["me"] = [nxt(p, last) for p in spy.p]
    for q in (ice, spy):
        q["age"] = q.me - q.p
        for k in range(-3, 4):
            q[f"b{k}"] = [burst(r.ticker, r.me + k) if r.me + k >= r.p else np.nan for r in q.itertuples()]
    print("1. PLACEBO. burst at the first month end, by age; beside it the same age on days that are no month end (three or more sessions away), ICE papers; and the same month end in the S&P years")
    notme = np.setdiff1d(np.arange(len(s)), np.unique(np.r_[[np.arange(x - 2, x + 3) for x in last]]))
    notme = set(notme.tolist())
    for lo, hi in edges:
        plc = [burst(r.ticker, r.p + g) for r in ice.itertuples() for g in range(lo, hi + 1) if r.p + g in notme]
        print(f"  age {lo:>2} to {hi:>2}: ICE {line(ice.b0[ice.age.between(lo, hi)])} | same age, other days {line(plc)} | S&P years, month end {line(spy.b0[spy.age.between(lo, hi)])}")
    print("  all: ICE", line(ice.b0), "| S&P years, month end", line(spy.b0))
    print("  sessions beside the month end, ICE:", {k: round(float(ice[f'b{k}'].median()), 2) for k in range(-3, 4)}, "| above three", {k: round(float((ice[f'b{k}'].dropna() > 3).mean()), 2) for k in range(-3, 4)})

    # who buys
    h = pd.read_parquet(out / "fund_holdings.parquet")
    key = t.assign(cusip=t.cusips.str.split()).explode("cusip")[["ticker", "cusip"]]
    key["cusip"] = key.cusip.str.strip(",")
    h = h.merge(key, on="cusip")
    hp, hx = h[h.fund == "PFF"], h[h.fund == "PGX"]
    ic = ice[ice["first"] <= "2021-10-31"].copy()
    ic["pff"], ic["pgx"] = ic.ticker.isin(hp.ticker), ic.ticker.isin(hx.ticker)
    print("\n2. WHO. burst at the first month end (age two or more) by fund that holds the paper at some report date")
    for x in (True, False):
        for y in (True, False):
            print(f"  PFF {x!s:5} PGX {y!s:5}: {line(ic.b0[(ic.pff == x) & (ic.pgx == y) & (ic.age >= 2)])}")
    # PGX at a report date that is the first month end: held already?
    for f, hh in (("PFF", hp), ("PGX", hx)):
        rd = {(r.year, r.month): set(g.ticker) for r, g in hh.groupby("report_date")}
        u = ic[[(s[m].year, s[m].month) in rd for m in ic.me]]
        u = u[u.age >= 2]
        got = [r.ticker in rd[(s[r.me].year, s[r.me].month)] for r in u.itertuples()]
        ev = u.ticker.isin(hh.ticker)
        print(f"  {f}: papers whose first month end is a report date: {len(u)}, ever held {int(ev.sum())}, of these on the books that day {np.mean(np.array(got)[ev]):.0%}; burst of those on the books {line(u.b0[np.array(got)])}; ever held, not yet on them {line(u.b0[ev.to_numpy() & ~np.array(got)])}")
    first = hp[hp.report_date >= "2019-11-01"].sort_values("report_date").groupby("ticker").first()
    ic["bal"] = ic.ticker.map(first.balance)
    ic["rd"] = ic.ticker.map(first.report_date)
    ic["vme"] = [V[r.ticker][r.me] for r in ic.itertuples()]
    usual = d.assign(k=d.groupby("ticker").cumcount()).query("20 <= k <= 62").groupby("ticker").volume.median()
    ic["u"] = ic.ticker.map(usual)
    y = ic[ic.pff & (ic.age >= 2)]
    early = y[(y.rd - s[y.me]).dt.days.between(1, 100)]
    print("  PFF's papers, first report after the first month end:", len(early), "| shares traded at that month end over PFF's first seen holding, quarters", (early.vme / early.bal).quantile([.25, .5, .75]).round(2).tolist(), "| over usual days", (early.vme / early.u).quantile([.25, .5, .75]).round(1).tolist())
    print("  share of papers in which the whole trade of that day is under half of PFF's holding:", f"{(early.vme / early.bal < .5).mean():.0%}", "| under all of it:", f"{(early.vme / early.bal < 1).mean():.0%}")

    print("\n3. TOLD BEFOREHAND. taken by PFF against dollars traded in the first five sessions, as on the page, and with only the sessions before the month end")
    c = d.assign(k=d.groupby("ticker").cumcount(), usd=d.close * d.volume)
    five = c[c.k < 5].groupby("ticker").usd.sum()

    def auc(x, g):
        q = x.notna()
        x, g = x[q], g[q]
        return np.mean([(x[g] > v).mean() + .5 * (x[g] == v).mean() for v in x[~g]])
    ic["five"] = ic.ticker.map(five)
    print("  papers", len(ic), "| the month end lies inside the first five sessions:", f"{(ic.age <= 4).mean():.0%}", "| fewer than seven sessions (no order possible after five):", f"{(ic.age <= 6).mean():.0%}")
    print("  right in 100 pairs: all", round(100 * auc(ic.five, ic.pff)), "| month end six sessions or later", round(100 * auc(ic.five[ic.age >= 6], ic.pff[ic.age >= 6])), "| session 0 alone", round(100 * auc(ic.ticker.map(c[c.k < 1].groupby("ticker").usd.sum()), ic.pff)))
    sel = ic[ic.age >= 6]
    cut = sel.five.median()
    print("  taken above and below the middle, those papers:", f"{sel.pff[sel.five > cut].mean():.0%}, {sel.pff[sel.five <= cut].mean():.0%}")

    print("\n4. S&P RULE. days around the list: groups of papers by sessions between first price and reference day, by half")
    rows = []
    for r in spy.itertuples():
        for x in third:
            g = ref[x] - r.p
            if -25 <= g <= 25 and s[x] <= pd.Timestamp("2019-01-20"):
                rows.append((r.ticker, r.half, x, g, x - r.p, burst(r.ticker, x)))
    z = pd.DataFrame(rows, columns=["ticker", "half", "x", "g", "age", "b"])
    z = z[z.age >= 0]
    for lo, hi in ((-10, -1), (0, 4), (5, 9), (10, 14), (15, 19), (20, 25)):
        u = z[z.g.between(lo, hi)]
        print(f"  listed {lo:>3} to {hi:>3} sessions before the list is fixed: {line(u.b)}; learning {int((u.half == 'learning').sum())}")
    near = z[z.g.between(-10, 14)].assign(before=lambda q: q.g >= 0)
    w = near.pivot_table(index="x", columns=["half", "before"], values="ticker", aggfunc="count").fillna(0).astype(int)
    print("  within ten sessions after and fifteen before: papers by half and side\n" + near.groupby(["half", "before"]).size().unstack(fill_value=0).to_string())
    both = {hf: int(((w[hf].get(True, 0) > 0) & (w[hf].get(False, 0) > 0)).sum()) for hf in ("learning", "alone")}
    print("  index days at which the same half holds papers of both sides:", both, "of", len(w))

    print("\n5. THE LOT. index days of the two halves")
    ix = pd.read_parquet(out / "index_days.parquet").merge(t[["ticker", "half"]], on="ticker")
    ss = s[s >= "2015-01-01"]
    ix["day"] = [ss[min(i, len(ss) - 1)] for i in ix.idx]
    ix["era"] = np.select([ix.day <= "2019-01-20", ix.day < "2019-11-01"], ["S&P", "moving"], "ICE")
    for e, g in ix.groupby("era"):
        days = {k: set(u.day) for k, u in g.groupby("half")}
        L, A = days.get("learning", set()), days.get("alone", set())
        print(f"  {e}: papers {g.half.value_counts().to_dict()}, separate index days learning {len(L)}, alone {len(A)}, shared {len(L & A)}; papers a day, middle {g.groupby(['half', 'day']).size().groupby('half').median().to_dict()}")
    ix["p"] = ss.searchsorted(ix["first"])
    for name, end in (("to index day", ix.idx), ("index day + 10", ix.idx + 10), ("62 sessions", ix.p + 62), ("250 sessions", ix.p + 250)):
        q1 = ix["first"].dt.to_period("Q")
        q2 = pd.DatetimeIndex(ss[np.minimum(end, len(ss) - 1)]).to_period("Q")
        L = ix.half.eq("learning").to_numpy()
        half = lot.quarters().set_index("quarter").half
        inalone = np.array([half[str(p)] == "alone" for p in q2])
        print(f"  learning papers whose window ({name}) ends in another quarter: {np.mean((q1 != q2)[L]):.0%}; in a quarter of the half left alone: {inalone[L].mean():.0%}")
    lst = pd.read_parquet(out / "listing.parquet")
    lst = lst.reset_index().rename(columns={"index": "ticker"}) if "ticker" not in lst else lst
    g, _ = lot.learning(out)
    print("  papers marked 'no new issue' that the door still hands out:", int(g.ticker.isin(lst.ticker[lst.out]).sum()), "of", int(lst.out.sum()))
    print("  listed in 2020 Q1 (alone):", int((n["first"].dt.to_period('Q') == "2020Q1").sum()), "of ICE papers alone", int(((ix.era == "ICE") & (ix.half == "alone")).sum()))

    m0, m1 = ss.searchsorted(pd.Timestamp("2020-02-20")), ss.searchsorted(pd.Timestamp("2020-03-23"))
    print("  papers held at some time from 20 February to 23 March 2020:", {nm: {hf: int(((ix.half == hf) & (ix.p + 1 < m1) & (e > m0)).sum()) for hf in ("learning", "alone")} for nm, e in (("to index day", ix.idx), ("index day + 10", ix.idx + 10), ("62 sessions", ix.p + 62))})

    print("\n6. CASES in the ICE years, learning: age at the index day")
    e = ix[(ix.era == "ICE")]
    for hf in ("learning", "alone"):
        u = e[e.half == hf]
        print(f"  {hf}: papers {len(u)}, wait 11 or more (ten sessions run in, bought at session 1) {(u.wait >= 11).mean():.0%}; taken by PFF and wait 11 or more {int((u.ticker.isin(hp.ticker) & (u.wait >= 11)).sum())}; taken, any wait {int(u.ticker.isin(hp.ticker).sum())}; not taken {int((~u.ticker.isin(hp.ticker)).sum())}")
    print("  index day + 10 falls at age, tenths 10 50 90:", (e.wait + 10).quantile([.1, .5, .9]).astype(int).tolist(), "(ICE);", (ix[ix.era == "S&P"].wait + 10).quantile([.1, .5, .9]).astype(int).tolist(), "(S&P)")

    print("\n7. PAYMENTS. new papers: first payment inside the window")
    act = pd.read_parquet(out / "actions.parquet")
    pay = act[(act.action == "dividend") & (act.value > 0) & act.ticker.isin(t.ticker)].sort_values("date")
    fp = pay.merge(n[["ticker", "first"]], on="ticker").query("date >= first").groupby("ticker").date.min()
    ix["fp"] = ix.ticker.map(fp)
    known = ix[ix.fp.notna()]
    for era in ("S&P", "ICE"):
        k = known[known.era == era]
        q = ss.searchsorted(k.fp)
        print(f"  {era}: a payment before or on the index day {np.mean(q <= k.idx):.0%}; to ten sessions after {np.mean(q <= k.idx + 10):.0%}; in the first 62 sessions {np.mean(q <= k.p + 62):.0%}")
    found = pd.read_parquet(out / "found_payments.parquet")
    allp = pd.concat([pay[["ticker", "date"]], found[["ticker", "date"]]])
    o = t[~t.new & (t.end.isna() | (t.end > "2015-06-30"))]
    usable = o[o.ticker.isin(allp.ticker)]
    rows = []
    for r in usable.itertuples():
        dd = np.sort(allp.date[allp.ticker == r.ticker].to_numpy())
        end = r.end if pd.notna(r.end) else s[-1]
        for a0, b0, e0 in (("2015-01-01", "2018-12-31", "2015 to 2018"), ("2019-01-01", "2021-12-31", "2019 to 2021")):
            lo, hi = np.datetime64(a0), min(np.datetime64(b0), np.datetime64(end))
            if (hi - lo).astype("timedelta64[D]").astype(int) < 95:
                continue
            grid = np.arange(lo, hi - np.timedelta64(95, "D"), np.timedelta64(30, "D")).astype("datetime64[ns]")
            has = [(np.searchsorted(dd, x + np.timedelta64(95, "D")) - np.searchsorted(dd, x)) > 0 for x in grid]
            rows.append((r.ticker, r.half, r.kind, e0, r.ticker in set(found.ticker), len(has), len(has) - sum(has)))
    q = pd.DataFrame(rows, columns=["ticker", "half", "kind", "era", "found", "n", "miss"])
    print("  older 'usable' papers: share of 95-day stretches without any payment, file and mended together")
    for cols in (["era"], ["era", "half"], ["era", "kind"], ["era", "found"]):
        g = q.groupby(cols)[["n", "miss"]].sum()
        print("   ", (100 * g.miss / g.n).round(1).to_dict())
    print("  papers with more than a fifth of stretches empty:", f"{(q.miss / q.n > .2).mean():.0%}", "| all empty", f"{(q.miss == q.n).mean():.0%}")

    print("\n8. YARDSTICK. learning papers listed more than 250 sessions, with a payment on file or mended (no price condition), middle number a month end")
    L = t[(t.half == "learning") & t.ticker.isin(allp.ticker)].copy()
    L["p"] = [s.searchsorted(x) if nw else -999 for x, nw in zip(L["first"], L.new, strict=True)]
    L["e"] = [s.searchsorted(x) if pd.notna(x) else 10 ** 6 for x in L.end]
    for e0, a0, b0 in (("S&P years", "2015-01-01", "2019-01-31"), ("ICE years", "2019-11-01", "2021-12-31")):
        md = [x for x in last if pd.Timestamp(a0) <= s[x] <= pd.Timestamp(b0)]
        for kind in ("pfd", "etd", "cefpfd"):
            K = L[L.kind == kind]
            alln = [((K.p < x - 250) & (K.e > x)).sum() for x in md]
            yng = [((K.p < x - 250) & (K.p > x - 1000) & (K.e > x)).sum() for x in md]
            print(f"  {e0} {kind}: {np.median(alln):.0f} (fewest {min(alln)}); listed one to four years before, known to the file {np.median(yng):.0f}")
    newL = n[(n.half == "learning")]
    own = []
    for r in newL.itertuples():
        m = L[(L.cik == r.cik) & (L.kind == r.kind) & (L.p < r.p - 250) & (L.e > r.p + 62)]
        every = t[(t.cik == r.cik) & (t.kind == r.kind) & t.ticker.isin(allp.ticker)]
        pp = np.array([s.searchsorted(x) if nw else -999 for x, nw in zip(every["first"], every.new, strict=True)])
        own.append((len(m) > 0, bool((pp < r.p - 250).any())))
    own = np.array(own)
    print(f"  learning papers with an older paper of the same issuer and kind behind the door: {own[:, 0].mean():.0%}; if the halves did not part them {own[:, 1].mean():.0%}")
    ob = d[d.ticker.isin(t.ticker[~t.new])]

    print("\n9. SUMS BY ERA, all new papers, stake 10 and 5%, from the close of session 1 to the index day")
    ix = ix.sort_values("p")
    for era, a0, b0 in (("S&P", "2015-01-01", "2019-01-18"), ("ICE", "2019-11-01", "2021-10-31")):
        lo, hi = ss.searchsorted(pd.Timestamp(a0)), ss.searchsorted(pd.Timestamp(b0))
        for sub in ("all", "taken"):
            if era == "S&P" and sub == "taken":
                continue
            for stake in (.10, .05):
                u = ix[(ix["first"] >= a0) & (ix["first"] <= b0)]
                if sub == "taken":
                    u = u[u.ticker.isin(hp.ticker)]
                op, k, held = [], 0, 0
                for r in u.itertuples():
                    a1, b1 = r.p + 1, r.idx
                    op = [x for x in op if x > a1]
                    if b1 > a1 and len(op) < round(1 / stake):
                        op.append(b1)
                        k += 1
                        held += min(b1, hi) - a1
                yrs = (hi - lo) / 252
                work, c1 = held * stake / (hi - lo), k / yrs
                x = (4 - work * 5.2) / (stake * c1) + .27
                y1 = (4.7 - work * 4.7) / (stake * c1) + .27
                print(f"  {era} {sub}, stake {stake:.0%}: cases a year {c1:.0f}, at work {work:.0%}; a case must lead by {x:.2f}% (4 points over bills, coupon counted), {y1:.2f}% to be level with PFF's 4.7 when the class earns as PFF; hard fill {x + .38:.2f} and {y1 + .38:.2f}")

    print("\n10. CALL LOOK (D). learning papers, known listing day, whose fifth year ends before 2022")
    five_y = newL[newL["first"] <= "2016-12-31"]
    al = five_y[(five_y.end.isna()) | ((five_y.end - five_y["first"]).dt.days > 4 * 365)]
    print("  papers", len(five_y), "| alive at four years", len(al), "| whose fifth year holds March 2020:", int((((al['first'] + pd.DateOffset(years=4)) <= '2020-03-31') & ((al['first'] + pd.DateOffset(years=5)) >= '2020-03-01')).sum()))

    print("\n11. OLDER PAPERS on the index day, ICE: shares traded there against days beside")
    vo = ob.pivot(index="date", columns="ticker", values="volume").reindex(s)
    V.update({k: vo[k].to_numpy() for k in vo})
    held_old = set(hp.ticker)
    for nm, q in (("held by PFF", [k for k in vo if k in held_old]), ("not held", [k for k in vo if k not in held_old])):
        print(f"  {nm}: {line([burst(k, x) for k in q for x in last if pd.Timestamp('2019-11-01') <= s[x] <= pd.Timestamp('2021-12-20')])}")

    print("\n12. OLDER PAPERS counted as usable by r12_repair.py (any payment on file at any time, or mended)")
    rep = pd.read_parquet(out / "repair.parquet")
    o = o.copy()
    o["ever"], o["since"] = o.ticker.isin(pay.ticker), o.ticker.isin(pay.ticker[pay.date >= "2015-01-01"])
    o["mended"] = o.ticker.isin(rep.n[rep.ok])
    o["state"] = np.select([o.mended, o.since, o.ever], ["mended", "payments since 2015", "payments only before 2015"], "none")
    print(pd.crosstab(o.state, o.kind).to_string())
    print("  last payment of those with payments only before 2015, quarters:", pay[pay.ticker.isin(o.ticker[o.state == "payments only before 2015"])].groupby("ticker").date.max().quantile([.25, .5, .75]).dt.date.astype(str).tolist())
    print("  ended before 2022 among them:", f"{o.end.notna()[o.state == 'payments only before 2015'].mean():.0%}")
    good = o.mended | o.since
    print(f"  truly with payments since 2015: {good.mean():.0%} (page: 94%); small bonds {good[o.kind == 'etd'].mean():.0%}; ended {good[o.end.notna()].mean():.0%}, living {good[o.end.isna()].mean():.0%}")
    # what the yardstick of the learning half would lose: alive, listed over 250 sessions, no payment within 130 days on either side
    dd = {k: np.sort(v.to_numpy()) for k, v in allp.groupby("ticker").date}
    val = pay[pay.date >= "2014-01-01"].groupby("ticker").value.median()
    gapd = pay.groupby("ticker").date.apply(lambda v: v.diff().dt.days.median())
    yld = (val * 365.25 / gapd / 25).where(lambda v: v.between(.02, .14))
    print("  usual payment a year over 25 dollars, new papers, middle: S&P years", f"{yld.reindex(spy.ticker).median():.2%}", "| ICE years", f"{yld.reindex(ice.ticker).median():.2%}")
    for e0, a0, b0 in (("S&P years", "2015-01-01", "2019-01-31"), ("ICE years", "2019-11-01", "2021-09-30")):
        for kind in ("pfd", "etd"):
            K = L[L.kind == kind]
            sh, sh2 = [], []
            for x in [x for x in last if pd.Timestamp(a0) <= s[x] <= pd.Timestamp(b0)]:
                al = K[(K.p < x - 250) & (K.e > x + 70)]
                now = np.datetime64(s[x])
                dry = [np.searchsorted(dd[k], now + np.timedelta64(100, "D")) == np.searchsorted(dd[k], now) for k in al.ticker]
                sh.append(np.mean(dry))
                sh2.append(np.mean([dd[k][-1] < np.datetime64("2015-01-01") for k in al.ticker]))
            m = float(np.mean(sh))
            print(f"  {e0} {kind}: share of yardstick papers with no payment in the next 100 days {m:.0%} (of them payments only before 2015: {np.mean(sh2):.0%}); at 6% a year a yardstick too low by {m * 6 * 10 / 252:.2f}% in 10 sessions, {m * 6 * 42 / 252:.2f}% in 42, {m * 6 * 62 / 252:.2f}% in 62, {m * 6 * 250 / 252:.1f}% in 250")

    print("\n13. ANOTHER LOT. blocks whose borders lie half a quarter away from the day the list is fixed (15 Feb, May, Aug, Nov): same index day, both sides together")
    def block(x):
        y = x - pd.Timedelta(days=45)
        return y.dt.to_period("Q")
    zz = near.merge(t[["ticker", "first"]], on="ticker")
    for nm, bl in (("quarters as drawn", zz["first"].dt.to_period("Q")), ("blocks from mid-quarter", block(zz["first"]))):
        g = zz.assign(bl=bl.astype(str)).groupby(["x", "bl"]).before.agg(["sum", "size"])
        both = ((g["sum"] > 0) & (g["sum"] < g["size"]))
        print(f"  {nm}: index days with both sides inside one block {int(both.groupby('x').max().sum())} of {zz.x.nunique()}; papers in such blocks {int(g['size'][both].sum())} of {len(zz)}")
    fst = pd.DataFrame({"ticker": ix.ticker, "first": ix["first"], "day": ix.day, "era": ix.era})
    for nm, f in (("quarters as drawn", lambda v: v.dt.to_period("Q")), ("blocks from mid-quarter", block)):
        q = fst[fst.era == "S&P"]
        print(f"  {nm}: S&P papers whose index day lies in another block: {np.mean(f(q['first']).astype(str) != f(q.day).astype(str)):.0%}")

    print("\n14. WHAT CAN BE SEEN, two errors, % a paper: own swing as on the page (1.6% in 10 sessions, 3.1% in 42), and a swing c that all new papers of one index day share against the yardstick")
    cnt = {"S&P, learning": (3.1, 191, 9), "S&P, alone": (3.1, 163, 10), "ICE, learning": (1.6, 158, 16), "ICE, alone": (1.6, 107, 12), "ICE taken, learning": (1.6, 107, 16), "ICE taken, alone": (1.6, 62, 12)}
    print(pd.DataFrame({k: {f"c {c}": round(2 * np.sqrt(sw ** 2 / m + c ** 2 / g), 2) for c in (0, .5, 1.0, 1.5)} for k, (sw, m, g) in cnt.items()}).T.to_string())


if __name__ == "__main__":
    main(Path(sys.argv[1]))
