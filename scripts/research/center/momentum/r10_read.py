# ruff: noqa: E501, E731, UP031
"""momentum-r10: bad results sold short in the opening auction, 2022 to 2026. Plan: docs/research/next-level/prereg/mo_results_auction_short_later.md.

    r10_read.py --rehearse          2017 to 2021 only: round 8 again to the digit, then with the mends, then with the prices the later years have
    r10_read.py --read <commit>     the one read; r10_lock.py says when it opens. It runs once: a start mark is written before the first figure.

Statistics only are printed and written to the repository; daily series stay in the store."""

import argparse
import datetime as dt
import json
import sys

import numpy as np
import pandas as pd
import r10_build as B
import r10_lock as lock
from r08_look import Z, account, cost, groups, lead, two

NOTES = B.ROOT / "docs/research/center/departments/momentum/notes"


def table(z, a="opening", b="closing", deduct=True):
    """Cases with gain, lead, cost and deduction in bp. The like shares carry no deduction and no cost."""
    g = groups(z)
    x = lead(z, g["case"], g["pool"] & ~z.late_exit.astype(bool), a, b)
    x["ded"] = B.deduction(x) if deduct else 0.
    x["net"], x["net2"] = x.lead - x.cost - x.ded, x.lead - 2 * x.cost - x.ded
    return x


def daily(x, days, times=1.):
    """The account of round 8 as a daily series: fully paid, a place = the account over the larger of ten and the day's cases; the deduction is paid like a cost."""
    n = x.groupby("date").raw.transform("size").clip(lower=B.CFG["places"])
    gain = (x.raw - times * cost(x.usual, B.CFG["start_dollars"] / n) - x.ded) / 1e4 / n
    d = gain.groupby(x.date).sum().reindex(days, fill_value=0.)
    return d, (1 / n).groupby(x.date).sum().reindex(days, fill_value=0.)


def money(d, rf, spy):
    """A year of 252 days. `ratio`: Sharpe ratio above T-bills with no interest on the account's idle cash (the strict line that is judged); `ratio_zero`: the same without taking
    the T-bill off, as if the cash, free every night, earned it."""
    eq = (1 + d).cumprod()
    e, m = d - rf, spy - rf
    beta = float(np.cov(e, m)[0, 1] / m.var())
    s = lambda v: float(v.mean() / v.std() * 252 ** .5)
    low = lambda q: float((q / q.cummax().clip(lower=1.) - 1).min())
    return dict(year=float(eq.iloc[-1] ** (252 / len(d)) - 1), loss=low(eq), worst=float(d.min()), swing=float(d.std() * 252 ** .5), ratio=s(e), ratio_zero=s(d), end=float(eq.iloc[-1]),
                over_bills=float(e.mean() * 252), beta=beta, alpha_spy=float((e.mean() - beta * m.mean()) * 252), spy_year=float((1 + spy).prod() ** (252 / len(d)) - 1), spy_loss=low((1 + spy).cumprod()), spy_ratio=s(m),
                bills=float((1 + rf).prod() ** (252 / len(d)) - 1), years={int(k): float((1 + v).prod() - 1) for k, v in d.groupby(d.index.year)}, spy_years={int(k): float((1 + v).prod() - 1) for k, v in spy.groupby(spy.index.year)})


def word(r, m):
    """First that applies: AGAINST, CONFIRMED, NOT SHOWN. r: lead after cost and deduction, both ways; m: the account."""
    if all(r[k][0] <= 0 for k in ("cases", "days")) or m["end"] <= 1:
        return "AGAINST"
    return "CONFIRMED" if all(r[k][0] > Z * r[k][1] for k in ("cases", "days")) else "NOT SHOWN"


def passed(now, twice, before):
    """The conditions of A17 that a figure can answer, printed beside the word; they give no verdict here."""
    return {"P2 above T-bills in both spans": now["ratio"] > 0 and before["ratio"] > 0, "P2 later ratio at least half of the earlier": now["ratio"] >= before["ratio"] / 2, "P3 later ratio at least 0.75": now["ratio"] >= .75,
            "P3 at least 0.5 at twice the cost": twice["ratio"] >= .5, "P4 with T-bills as yardstick (the same test as P2)": now["over_bills"] > 0 and before["over_bills"] > 0,
            "P4 with SPY as yardstick, gain beyond beta above zero in both spans": now["alpha_spy"] > 0 and before["alpha_spy"] > 0, "P4 with SPY as yardstick (this one counts), ratio not below SPY's in both spans": now["ratio"] >= now["spy_ratio"] and before["ratio"] >= before["spy_ratio"]}


def line(name, r):
    f = lambda k: "%6.1f (error %.1f, t %.1f)" % (r[k][0], r[k][1], r[k][0] / r[k][1] if r[k][1] else np.nan)
    return f"{name:62s} cases equal {f('cases')} | days equal {f('days')} | {r['n']} on {r['nd']} days"


def cut(name, v, date):
    """A shown row; one with too few days says so instead of stopping the read."""
    return line(name, two(v, date)) if pd.Series(np.asarray(date)).nunique() > 2 else f"{name:62s} too few days ({len(v)} cases)"


def say_money(name, m):
    return "%-44s %.1f%% a year, largest loss %.1f%%, worst day %.1f%%, swing %.1f%%, ratio above T-bills %.2f (T-bill not taken off %.2f); " % (name, 100 * m["year"], 100 * m["loss"], 100 * m["worst"], 100 * m["swing"], m["ratio"], m["ratio_zero"]) + ", ".join(f"{k} {100 * v:.1f}" for k, v in m["years"].items())


def market(days):
    """T-bill a day and SPY with dividends, close to close, for the days of the account."""
    from quantdesk import store
    from quantdesk.strategies.momentum_rotation import tbill_daily

    sys.path[:0] = [str(B.ROOT / "scripts/nl")] * (str(B.ROOT / "scripts/nl") not in sys.path)
    before = pd.DatetimeIndex([days[0] - pd.Timedelta(days=5)])
    rf = tbill_daily(store.read_rates().loc[: days[-1]], before.append(days)).iloc[1:]
    f = pd.read_parquet(B.S / "ext/sharadar/clean/funds.parquet", columns=["ticker", "date", "closeadj"], filters=[("ticker", "==", "SPY"), ("date", ">=", days[0] - pd.Timedelta(days=10)), ("date", "<=", days[-1])])
    f = f.assign(date=pd.to_datetime(f.date).astype("datetime64[ns]")).set_index("date").closeadj.sort_index()
    spy = (f / f.shift(1) - 1).reindex(days)
    assert rf.notna().all() and spy.notna().all()
    return rf, spy


def report(z, before, say):
    """Everything the read prints. No list of an index is cut out: the large companies alone are kept for another day."""
    x = table(z)
    lost = int(groups(z)["case"].sum()) - len(x)
    days = pd.DatetimeIndex(np.sort(z.date.unique()))
    rf, spy = market(days)
    r = two(x.net, x.date)
    d, used = daily(x, days)
    m, m2 = money(d, rf, spy), money(daily(x, days, 2.)[0], rf, spy)
    w = word(r, m)
    say(f"HEADLINE, {days[0].date()} to {days[-1].date()}, bp a case, short side positive")
    say(line("lead over like shares after cost and deduction", r))
    say(f"   cases without a price, not in the figures: {lost}")
    say("   mean deduction %.1f, mean cost %.1f" % (x.ded.mean(), x.cost.mean()))
    say(f"WORD: {w}")
    say("\nMONEY, 25,000 dollars, ten places, fully paid, no hedge")
    say(say_money("after cost and deduction", m))
    say(say_money("at twice the cost", m2))
    say("SPY, held: %.1f%% a year, largest loss %.1f%%, ratio %.2f; T-bills %.1f%% a year; " % (100 * m["spy_year"], 100 * m["spy_loss"], m["spy_ratio"], 100 * m["bills"]) + ", ".join(f"{k} {100 * v:.1f}" for k, v in m["spy_years"].items()))
    say("beta to SPY %.2f, gain beyond T-bills and beta %.1f%% a year; money at work %.0f%% on average; worst case %.0f%% of a place; no closing price that day %d" % (m["beta"], 100 * m["alpha_spy"], 100 * used.mean(), x.raw.min() / 100, int(x.late_exit.sum())))
    p = passed(m, m2, before)
    say("\nCONDITIONS OF 'PASSED' (A17) that a figure can answer; earlier ratio %.2f" % before["ratio"])
    for k, v in p.items():
        say(f"   {k}: {'yes' if v else 'NO'}")
    say("\nSHOWN, chosen from never")
    say(cut("before cost and deduction", x.lead, x.date))
    say(cut("after cost, no deduction", x.net + x.ded, x.date))
    say(cut("twice the cost, with the deduction", x.net2, x.date))
    say(cut("plain gain after cost and deduction, no like shares taken off", x.raw - x.cost - x.ded, x.date))
    top = x.groupby("date").net.mean().nlargest(10).index
    say(cut("without the ten best days", x.net[~x.date.isin(top)], x.date[~x.date.isin(top)]))
    for k in sorted(x.date.dt.year.unique()):
        say(cut(str(k), x.net[x.date.dt.year == k], x.date[x.date.dt.year == k]))
    for k in ("NYSE", "Nasdaq"):
        say(cut(f"{k} (as named today)", x.net[x.exchange == k], x.date[x.exchange == k]))
    q = x[x.source == "exchange"]
    if len(q):                                                                          # their gain is not printed: it would answer for the large companies
        v = (q.bought_px / q.opening - 1) * 1e4
        say(cut("bought opening over the official one, bp, where both exist (a hint)", v[v.notna()], q.date[v.notna()]))
    return x, dict(word=w, lead=r, money=m, twice=m2, passed=p, deduction=float(x.ded.mean()), sources=x.source.value_counts().to_dict()), pd.DataFrame({"net": d, "net_2x": daily(x, days, 2.)[0], "rf": rf, "exposure": used, "spy": spy})


def earlier():
    """The mended rule on 2017 to 2021 with the official auctions of every exchange: the ratio the later one is held against."""
    z = B.prices("old", pd.read_parquet(B.OUT / "frame_old.parquet"), official=True)
    x = table(z, deduct=False)
    days = pd.DatetimeIndex(np.sort(z.date.unique()))
    return z, x, money(daily(x, days)[0], *market(days))


def rehearse():
    out = []
    say = lambda t: (out.append(t), print(t, flush=True))
    say("A. ROUND 8 AGAIN, its own frame, before the mends (record: 32.4 and 26.5, 11.9% a year, largest loss -28.6%)")
    f = pd.read_parquet(B.R8 / "look_frame.parquet")
    f = f[f.form == "plan"].reset_index(drop=True)
    f["opening"], f["closing"], f["source"], f["exchange"] = f.o_px, f.exit, "exchange", "NYSE"
    x = table(f, deduct=False)
    days = pd.DatetimeIndex(np.sort(f.date.unique()))
    mk = market(days)
    r, d = two(x.net, x.date), daily(x, days)[0]
    m, old = money(d, *mk), account(x, days)
    say(line("lead after cost", r))
    say(say_money("account", m))
    same = abs(r["cases"][0] - 32.4) < .05 and abs(r["days"][0] - 26.5) < .05 and abs(m["year"] - .119) < .0005 and abs(m["loss"] + .286) < .0005 and abs(m["year"] - old["year"]) < 1e-12 and len(x) == 1701
    say(f"   the record is {'met' if same else 'NOT MET'}")
    if not same:
        sys.exit("the rehearsal does not meet round 8")
    say("\nB. WITH THE MENDS, official auctions")
    z, x, before = earlier()
    say(line("lead after cost", two(x.net, x.date)))
    say(say_money("account", before))
    say("\nC. WITH THE MENDS AND THE PRICES THE LATER YEARS HAVE, deduction taken off")
    report(B.prices("old", pd.read_parquet(B.OUT / "frame_old.parquet")), before, say)
    (NOTES / "momentum-r10_rehearsal.txt").write_text("momentum-r10, rehearsal on 2017 to 2021 (years seen in round 8), bp a case; statistics only. Program r10_read.py --rehearse.\n\n" + "\n".join(out) + "\n")
    (B.OUT / "earlier.json").write_text(json.dumps(before))


def read(commit):
    lock.require(commit)
    res = B.OUT / "later_result.json"
    if res.exists():
        sys.exit("the read has been done; it is done once")
    before = json.loads((B.OUT / "earlier.json").read_text())
    z = B.frame("later")
    found, want = B.fingerprint(z[groups(z)["case"]]), tuple(B.CFG["cases_later"])
    if found != want or abs(before["ratio"] - B.CFG["earlier_ratio"]) > .005:
        sys.exit(f"STOPPED before any price was loaded: cases {found}, the plan has {want}; earlier ratio {before['ratio']:.3f}, the plan has {B.CFG['earlier_ratio']}")
    res.write_text(json.dumps({"started": dt.datetime.now(dt.UTC).isoformat(), "commit": commit}))
    out = []
    x, r, series = report(B.prices("later", z, commit), before, out.append)                 # nothing is on the screen before everything is saved
    res.write_text(json.dumps({"commit": commit, "cases": found, **r}, default=float, indent=1))
    (NOTES / "momentum-r10_read.txt").write_text(f"momentum-r10, the one read of 2022 to 2026 at {commit}. bp a case; statistics only. Program r10_read.py.\n\n" + "\n".join(out) + "\n")
    series.to_parquet(B.OUT / "later_daily.parquet")
    x.to_parquet(B.OUT / "later_cases.parquet", index=False)
    print("\n".join(out))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--rehearse", action="store_true")
    g.add_argument("--read", metavar="COMMIT")
    a = p.parse_args()
    rehearse() if a.rehearse else read(a.read)
