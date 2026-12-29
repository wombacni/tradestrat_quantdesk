# ruff: noqa: E402, E501
"""Skeptic, crypto-r02, last look before the freeze: cases worked out on paper against the program, and tries at the locks. Made-up prices and a fake store only.

    python r02_last_look.py <empty folder for the fake store>
"""
import os
import sys
from pathlib import Path
from types import SimpleNamespace

FAKE = Path(sys.argv[1]).resolve()
assert "scratchpad" in str(FAKE), "a folder of the scratchpad, never the real store"
os.environ["QUANTDESK_STORE"] = str(FAKE)
HERE = Path(__file__).resolve().parents[1] / "newperp"
sys.path.insert(0, str(HERE))

import book
import build
import cases
import numpy as np
import pandas as pd
import report
import world
from scipy.stats import t as student

T0, D = pd.Timestamp("2021-03-01"), 110
N5, K = 288 * D, 42
R0 = 24 * K
P = cases.Period("dev", "2021-04-05", f"{T0 + pd.Timedelta(days=D - 8):%Y-%m-%d}", f"{T0 + pd.Timedelta(days=D - 1):%Y-%m-%d}", "2021-03-01")
OLD = [f"{a}USDT" for a in ("AA", "BTC", "CC", "DD", "EE", "FF", "GG", "HH", "II", "JJ", "KK", "LL")]
bad = 0


def check(name: str, got, want, tol: float = 1e-9) -> None:
    global bad
    ok = got == want if isinstance(want, (str, bool)) or want is None else abs(got - want) <= tol
    bad += not ok
    print(f"{'ok ' if ok else 'BAD'} {name}: program {got}, paper {want}")


def market(entry: float = 100.0):
    c = {s: np.full(N5, 100.0) for s in OLD}
    x = np.full(N5, np.nan)
    x[288 * 40 + 60:] = entry
    c["NEWUSDT"] = x
    return c, {s: 1e9 - 5e7 * i for i, s in enumerate(OLD)} | {"NEWUSDT": 1e8}


def run(c, v, **kw):
    return report.Run(world.from_bars(T0, c, usd_day=v, candidate=["NEWUSDT"], **kw), P)


def at(h):                                                                                     # first 5-minute bar of the h-th hour after the fill
    return 12 * (R0 + h)


# 1. entry 200, 150 from the 100th hour on, funding of both signs, one of the ten up 10% and paying
c, v = market(200.0)
c["NEWUSDT"][at(100):] = 150.0
c["AAUSDT"][at(50):] = 110.0
R = run(c, v, funding={"NEWUSDT": {R0: 0.5, R0 + 8: 1e-3, R0 + 120: -2e-3, R0 + 168: 5e-4, R0 + 169: 0.5}, "AAUSDT": {R0 + 60: 1e-3}})
r = R.main[0]
check("1 price of the short", r.price_short(), 0.25)
check("1 funding: +0.001 - 0.002 x 0.75 + 0.0005 x 0.75, less a tenth of 0.001 x 1.1", r.funding(), 0.001 - 0.0015 + 0.000375 - 0.00011)
imp = 0.01 * 2500 / 96000
check("1 costs", r.costs(), (5e-4 + 5e-4 + imp) * 1.75 + (5e-4 + 1e-4) * 2.01)
check("1 net", r.net(), 0.256353271, 1e-8)
check("1 costs twice", r.net(**report.TWICE), 0.259765 - 2 * 0.003411729, 1e-8)
check("1 fee 10 bp, spread twice, impact once", r.net(**report.STRESSED), 0.259765 - 2 * (0.001 * 1.75 + 6e-4 * 2.01) - 1.75 * imp)
check("1 short alone", r.short_alone(), 0.25 - 0.000125 - (0.001 + imp) * 1.75)

# 2. funding paid lowers the price of the forced closing: (2 - 0.2) / 1.05 = 1.714286
for high, how in ((171.42, "time"), (171.44, "forced")):
    c, v = market()
    h = c["NEWUSDT"].copy()
    h[at(30) + 4] = high
    c["BTCUSDT"][at(30) + 5] = 104.0
    x = run(c, v, high5={"NEWUSDT": h}, funding={"NEWUSDT": {R0 + 10: -0.2}, "CCUSDT": {R0 + 29: 0.01, R0 + 30: 0.5}}).main[0]
    check(f"2 a high of {high} after 20 points paid", x.short.why, how)
    if how == "forced":
        check("2 before costs: -1, a tenth of 4% on Bitcoin, a tenth of 1% paid by CC (the payment at the end of that hour is too late)", x.before(), -1 + 0.004 - 0.001)
        check("2 costs: entry of the short alone, both sides of the ten", x.costs(), 1e-3 + imp + 6e-4 * 2.004)

# 3. the coin falls by half, comes back after four silent hours in which it alone was silent
c, v = market()
c["NEWUSDT"][at(20):] = 50.0
c["NEWUSDT"][at(60):at(64)] = np.nan
c["NEWUSDT"][at(64):] = 80.0
x = run(c, v, funding={"NEWUSDT": {R0 + 62: 0.01, R0 + 64: 0.01}}).main[0]
check("3 pause", x.short.why, "pause")
check("3 before costs: 20% and 1% on the last price 50 in the pause and 1% on 80", x.before(), 0.2 + 0.005 + 0.008)

# 4. weekly error against own arithmetic, and the week of a Monday and a Sunday
rng = np.random.default_rng(1)
y, w = rng.normal(0.01, 0.3, 200), rng.integers(0, 60, 200)
s = report.by_week(y, w)
z = pd.Series(y - y.mean()).groupby(w).sum()
e = np.sqrt((z**2).sum() * len(z) / (len(z) - 1)) / 200
check("4 error", s["error"], float(e))
check("4 p", s["p"], float(1 - student.cdf(y.mean() / e, len(z) - 1)))

# 5. the name of a find, only beside a find
good = {"mean": 0.02, "p": 0.01}
for w5, want in (("AGAINST", "no find, no name"), ("NOT SHOWN", "no find, no name"), ("CONFIRMED", "a short on new perpetuals")):
    check(f"5 name beside {w5}", report.verdict(SimpleNamespace(word=lambda w5=w5: w5, lead_later=good, lead_like=good), "step2")["name of a find"], want)

# 6. a market marked as real gives no outcome before the freeze
print()
c, v = market()
M = world.from_bars(T0, c, usd_day=v, candidate=["NEWUSDT"])
M.real = "dev"
for nm, f, err in (("Run", lambda: report.Run(M, P), build.Locked), ("outcome", lambda: book.outcome(M, None), PermissionError)):
    try:
        f()
        got = "NOT refused"
    except err as e:
        got = "refused"
        print("   ", str(e)[:110])
    check(f"6 {nm} on prices marked as real", got, "refused")
check("6 fixed sentences", all(x in (HERE / "report.py").read_text() for x in ("no evidence", "This is no proof", "not the claim")), True)
print("\nwrong:", bad)
