# ruff: noqa: E501, E731, UP031, B905
"""momentum-r08: the ONE look on 2017 to 2021 at bad results sold short in the opening auction (plan in force: second form on the round page).

`python r08_look.py --run` works once: it refuses when the result file exists. Tests on made-up data: tests/test_mo_results_auction_short.py."""

import csv
import datetime as dt
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[4]
CSV = Path(__file__).resolve().parent / "trials.csv"
NOTE = ROOT / "docs/research/center/departments/momentum/notes/momentum-r08_look.txt"
Z = 1.645
PLACE = 2500.
RECORD, TOL = (45.2, 54.7), 3.


def cost(usual, place=PLACE):
    return np.maximum(7., 1 + 50 * np.sqrt(100 * place / usual))


def groups(z):
    """Cases, control (light trading), rises, pool of like shares: masks on eligible share-days."""
    dn, up, hv = z.g <= -.75, z.g >= .75, z.share > .02
    free = ~z.r201.astype(bool)
    return dict(case=dn & hv & z.res & free, control=dn & ~hv & z.res & free, rise=up & hv & z.res, pool=~((dn | up) & hv) & ~z.res, results=z.res & free)


def lead(z, mask, pool, a, b, side=-1):
    """Rows of `mask` with raw gain and lead in bp from price a to price b. Like shares: same day, list, third."""
    r = (z[b] / z[a] - 1) * 1e4
    q = pool & r.notna()
    m = r[q].groupby([z.date[q], z.grp[q], z.third[q]]).agg(["mean", "size"])
    x = z[mask & r.notna()].copy()
    k = pd.MultiIndex.from_arrays([x.date, x.grp, x.third])
    x["raw"], x["like"], x["n_like"] = side * r[x.index], side * m["mean"].reindex(k).to_numpy(), m["size"].reindex(k).to_numpy()
    x["lead"] = x.raw - x.like
    x["cost"] = cost(x.usual)
    x["net"] = x.lead - x.cost
    return x


def two(v, date):
    """(mean, error) with cases equal (errors by day) and with days equal."""
    v, date = pd.Series(np.asarray(v, float)), pd.Series(np.asarray(date))
    assert v.notna().all()
    m = v.mean()
    s = (v - m).groupby(date).sum()
    d = v.groupby(date).mean()
    return dict(cases=(m, float((s ** 2).sum() ** .5 / len(v))), days=(d.mean(), float(d.std(ddof=1) / len(d) ** .5)), n=len(v), nd=len(d))


def cell(x):
    """List x depth: 0.75 to 1.5, 1.5 to 3, over 3 swings; the last split at 10% down (skeptic)."""
    return x.grp.astype(int) * 10 + np.digitize(-x.g, [1.5, 3.0]) + ((x.g < -3) & (x.gap <= -.10)).astype(int)


def versus(x, y, col="lead"):
    """Cases x less control y, the control weighted to the cases' mix of list and depth, in both ways of counting; errors by day over the days of both."""
    cx, cy = cell(x), cell(y)
    assert set(cx) <= set(cy)
    days = pd.Index(sorted(set(x.date) | set(y.date)))
    out = dict(n=len(y), nd=y.date.nunique(), control={})
    for way in ("cases", "days"):
        ux, uy = (pd.Series(1. / len(q), q.index) if way == "cases" else 1. / (q.date.nunique() * q.groupby("date").date.transform("size")) for q in (x, y))
        w = uy * cy.map(ux.groupby(cx).sum() / uy.groupby(cy).sum()).fillna(0.)
        mx, my = float((ux * x[col]).sum() / ux.sum()), float((w * y[col]).sum() / w.sum())
        i = (ux * (x[col] - mx)).groupby(x.date).sum().reindex(days, fill_value=0.) / ux.sum() - (w * (y[col] - my)).groupby(y.date).sum().reindex(days, fill_value=0.) / w.sum()
        out[way], out["control"][way] = (mx - my, float((i ** 2).sum() ** .5)), my
    return out


def account(x, days, places=10, times=1., start=25_000.):
    """Fully paid, a place = the account over the larger of `places` and the day's cases. x.raw is the gain in bp."""
    n = x.groupby("date").raw.transform("size").clip(lower=places)
    day = ((x.raw - times * cost(x.usual, start / n)) / 1e4 / n).groupby(x.date).sum().reindex(days, fill_value=0.)
    eq = (1 + day).cumprod()
    return dict(year=float(eq.iloc[-1] ** (252 / len(days)) - 1), loss=float((eq / eq.cummax().clip(lower=1.) - 1).min()), worst=float(day.min()), swing=float(day.std() * 252 ** .5),
                years={int(k): float((1 + v).prod() - 1) for k, v in day.groupby(day.index.year)})


def lean(x):
    """How far the stand-ins flatter a short sale, bp a case: bought opening too high plus raw daily close too low."""
    q = x[x.sh_open.notna() & x.d_close.notna() & ((x.sh_prev / x.yc - 1).abs() < .02)]      # same company: the bought close of the day before is ours
    v = (q.sh_open / q.o_px - 1) * 1e4 - (q.d_close / q.c_px - 1) * 1e4
    return v, q.date


def bars(x, ctrl, z):
    """The three bars of the plan, each both ways."""
    L, V = two(x.net, x.date), versus(x, ctrl)
    v, d = lean(x[x.ex == "NYSE"])
    S = two(v, d)
    out = {"1 lead after cost at least 29": (L, L["cases"][0] >= 29 and L["days"][0] >= 29),
           "2 over the light falls above zero": (V, V["cases"][0] > 0 and V["days"][0] > 0),
           "3 lean of the stand-ins plus 1.645 errors at most 10": (S, all(S[k][0] + Z * S[k][1] <= 10 for k in ("cases", "days")))}
    b1, b2, b3 = (o[1] for o in out.values())
    words = []
    if not b1:
        words.append("Stopped: the bar was missed")
    if not b2:
        words.append("Stopped: the same fall without heavy trading does as well; the signal is not what earns it")
    if b1 and b2:
        words.append("Not stopped. Passing was likely beforehand and is no new evidence. The size was chosen on these same years")
    if not all(V[k][0] > Z * V[k][1] for k in ("cases", "days")):
        words.append("It is not shown that heavy trading adds anything")
    words.append("No large lean of the stand-ins was seen in 2017 to 2021" if b3 else "The NYSE cannot be judged from 2022 on without its official auctions")
    return out, words


def show(name, r):
    f = lambda k: "%7.1f (error %.1f, t %.1f)" % (r[k][0], r[k][1], r[k][0] / r[k][1])
    return f"{name:58s} cases equal {f('cases')} | days equal {f('days')} | {r['n']} on {r['nd']} days"


def main():
    from r08_build import OUT

    res = OUT / "look_result.json"
    if res.exists():
        sys.exit("the look has been run; it runs once")
    code = {p.name: hashlib.sha256(p.read_bytes()).hexdigest()[:16] for p in (Path(__file__), Path(__file__).with_name("r08_frame.py"))}
    res.write_text(json.dumps({"started": dt.datetime.now(dt.UTC).isoformat(), "code": code}))      # from here on the look is spent
    z = pd.read_parquet(OUT / "look_frame.parquet")
    old, z = z[z.form == "old"].reset_index(drop=True), z[z.form == "plan"].reset_index(drop=True)
    lines, rows = [], []

    def say(text, log=None):
        lines.append(text)
        print(text, flush=True)
        if log:
            rows.append((log, text))

    # ---- step 0: the old figures
    ev = (old.g <= -.75) & (old.share > .02) & old.res
    eleven = ev & (old.d_close < 5)                  # left out by the old program through a look at the day's close; out in step 0 only (head)
    s0 = lead(old, ev & ~eleven, ~ev, "o0", "last")
    s31 = lead(old, ev & ~eleven, ~ev, "f31", "last")
    say("THE STEPS, before cost")
    say(show("0 old cases, first bar to last bar (record 45.2)", two(s0.lead, s0.date)), "step 0")
    say(show("0 the same from 9:31 (record 54.7; days 47.5)", two(s31.lead, s31.date)), "step 0 from 9:31")
    if abs(s0.lead.mean() - RECORD[0]) > TOL or abs(s31.lead.mean() - RECORD[1]) > TOL:
        res.write_text(json.dumps({"stopped": "step 0 does not meet the record", "o0": s0.lead.mean(), "f31": s31.lead.mean()}))
        NOTE.write_text("\n".join(lines) + "\nSTOPPED: step 0 does not meet the record\n")
        sys.exit("step 0 does not meet the record: the program is wrong, the look stops")
    for n, a, b in (("0b the 11 cases put back", "o0", "last"), ("1 official close", "o0", "exit"), ("2 official opening", "o_px", "exit")):
        q = lead(old, ev, ~ev, a, b)
        say(show(n, two(q.lead, q.date)), "step " + n)
    g = groups(z)
    q = lead(z, g["case"], ~g["case"], "o_px", "exit")
    say(show("3 cases known by 9:27, no Rule 201", two(q.lead, q.date)), "step 3")
    g["pool"] &= ~z.late_exit.astype(bool)                            # like shares without both prints drop out
    x = lead(z, g["case"], g["pool"], "o_px", "exit")
    say(show("4 like shares of the plan", two(x.lead, x.date)), "step 4, main before cost")
    y = lead(z, g["control"], g["pool"], "o_px", "exit")
    # ---- the bars
    out, words = bars(x, y, z)
    say("\nTHE BARS (2017 to 2021), each must hold both ways")
    for k, (r, ok) in out.items():
        say(show(k, r) + ("   MET" if ok else "   MISSED"), "bar " + k)
    say("   control alone, weighted: cases equal %.1f, days equal %.1f" % tuple(out["2 over the light falls above zero"][0]["control"].values()))
    v, d = lean(x[(x.ex == "NYSE") & (x.o_min >= 572)])
    say(show("   lean on NYSE openings from 9:32", two(v, d)), "shown")
    say("WORDS: " + ". ".join(words) + ".")
    # ---- shown, no condition
    say("\nSHOWN, chosen from never: lead after cost")
    say(show("twice the cost", two(x.lead - 2 * x.cost, x.date)), "shown")
    best = x.groupby("date").net.mean().nlargest(10).index
    w = x[~x.date.isin(best)]
    say(show("without the ten best days", two(w.net, w.date)), "shown")
    say(show("plain gain after cost, no like shares taken off", two(x.raw - x.cost, x.date)), "shown")
    easy = (x.grp.isin([1, 2]) | (x.usual >= 5e7)) & (x.yc >= 10)
    cuts = {str(k): x.date.dt.year == k for k in range(2017, 2022)} | {"without 2020": x.date.dt.year != 2020, "S&P 500, Nasdaq-100": x.grp == 1, "S&P 400": x.grp == 2, "S&P 600": x.grp == 3, "NYSE": x.ex == "NYSE", "Nasdaq": x.ex == "Nasdaq",
            "opened at 9:32 or later": x.o_min >= 572, "down 10% or more at 9:27": x.gap <= -.10, "down less than 10%": x.gap > -.10, "stand-in for easy borrowing": easy, "the rest": ~easy}
    for k, c in cuts.items():
        say(show(k, two(x.net[c], x.date[c])), "shown")
    p31 = lead(z, g["case"], g["pool"], "f31", "exit")
    j = x[["date", "label", "gap", "lead", "cost"]].merge(p31[["date", "label", "lead"]], on=["date", "label"], suffixes=("", "31"))
    say("\n9:31 instead of the auction (auction less 9:31, before cost)")
    for k, c in (("all", j.gap < 0), ("down less than 10%", j.gap > -.10), ("down 10% or more (sale at the bid barred)", j.gap <= -.10)):
        say(show(k, two((j.lead - j.lead31)[c], j.date[c])), "shown")
    say("   from 9:31 before cost: %.1f; after the auction's 3.5 at the close and a half spread of 7.5 or 26.7 at 9:31: %.1f or %.1f; the auction after cost %.1f" % (j.lead31.mean(), j.lead31.mean() - 11, j.lead31.mean() - 30.2, x.net.mean()))
    v = (x.o_px / x.o0 - 1) * 1e4
    say(show("official opening against the first bar, bp", two(v, x.date)), "shown")
    for e in ("NYSE", "Nasdaq"):
        say(show("   the same, " + e, two(v[x.ex == e], x.date[x.ex == e])), "shown")
    a = lead(z, g["results"], g["pool"], "o_px", "exit")
    say(show("all shares with results, sold, before cost", two(a.lead, a.date)), "shown")
    u = lead(z, g["rise"], g["pool"], "o_px", "exit", side=1)
    say(show("mirror: heavy rises with results, bought, after cost", two(u.net, u.date)), "shown")
    days = pd.DatetimeIndex(np.sort(z.date.unique()))
    say("\nACCOUNT, 25,000 dollars, fully paid, plain gain, %d days" % len(days))
    acc = {}
    for n, p, t in (("ten places", 10, 1), ("ten places, twice the cost", 10, 2), ("five places", 5, 1)):
        k = acc[n] = account(x, days, p, t)
        say("%-28s %.1f%% a year, largest loss %.1f%%, worst day %.1f%%, swing %.1f%%; " % (n, 100 * k["year"], 100 * k["loss"], 100 * k["worst"], 100 * k["swing"]) + ", ".join("%d %.1f" % (i, 100 * j) for i, j in k["years"].items()), "account")
    say("worst case %.1f%% of a place; no closing print %d; like shares at least %d" % (x.raw.min() / 100, int(x.late_exit.sum()), int(x.n_like.min())))
    res.write_text(json.dumps({"code": code, "bars": {k: {"cases": r["cases"], "days": r["days"], "n": r["n"], "nd": r["nd"], "met": bool(ok)} for k, (r, ok) in out.items()}, "words": words, "account": acc}, default=float, indent=1))
    x.to_parquet(OUT / "look_cases.parquet", index=False)
    NOTE.write_text("momentum-r08, the one look, %s. bp a case; statistics only. Program r08_look.py.\n\n" % dt.datetime.now(dt.UTC).strftime("%d %B %Y %H:%M UTC") + "\n".join(lines) + "\n")
    now = dt.datetime.now(dt.UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    with open(CSV, "a", newline="") as f:
        q = csv.writer(f, lineterminator="\n")
        for k, t in rows:
            q.writerow([now, "momentum-r08", "lead", "mo_results_auction_short", k, "alpaca_auctions; alpaca_minutes; us_panel; sec_fundamentals; sharadar opening", "2017-02-01 to 2021-12-31", "the one look", " ".join(t.split()), "bp"])


if __name__ == "__main__":
    if "--run" not in sys.argv:
        sys.exit("give --run; the look runs once")
    main()
