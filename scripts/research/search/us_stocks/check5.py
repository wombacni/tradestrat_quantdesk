"""US23 c in smaller companies: S and R half and half, without the R&D add-back, and the long
history of cash profit in equal-weighted published fifths (small companies weigh most)."""

from __future__ import annotations

import os
import sys
import warnings
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(ROOT / "scripts/nl/data"), str(ROOT)]
os.environ.setdefault("OMP_NUM_THREADS", "2")
import loaders_factors as lf  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from check1 import log  # noqa: E402
from engine import Sample, against, cagr, drawdown, monthly, nw_t, screen  # noqa: E402
from signals import Signals, zero  # noqa: E402

warnings.filterwarnings("ignore")
books, bench, fund = {}, {}, {}
for tag in ("L", "S", "R"):
    s = Sample(tag)
    g = Signals(s)
    w, f = g.w, s.f
    calm = w(s.vol) <= 0.5
    books[tag] = s.run(s.top(np.where(calm, w(g.cbop), np.nan)))["r"]
    books[tag + "2"] = s.run(s.top(np.where(calm, w(g.cbop), np.nan), n=20, keep=40), double=2)["r"]
    bench[tag] = s.bench
    fund[tag] = pd.Series(s.funds[:, -1], index=s.days).pct_change()
    cfo = np.where(~g.fin, (f("operating_cash_flow_now") + zero(f("interest_expense_now")))
                   / f("total_assets_now"), np.nan)
    screen(s, "US23", "c", s.top(np.where(calm, w(cfo), np.nan)), "check: no R&D add-back")
    rf = pd.Series(s.rf, index=s.days)
spy = pd.Series(s.funds[:, 0], index=s.days).pct_change()
r = (books["S"] + books["R"]) / 2
b = (bench["S"] + bench["R"]) / 2
i = (fund["S"] + fund["R"]).reindex(r.index) / 2
small = (books["S2"] + books["R2"]) / 2
for name, x in (("40 + 40 names", r), ("20 + 20 names, double cost", small)):
    f0 = rf.reindex(x.index)
    ex = monthly(x) - monthly(f0)
    row = [f"{cagr(x):.1%} vol {x.std() * 252 ** .5:.1%} Sharpe "
           f"{ex.mean() / ex.std() * 12 ** .5:.2f} loss {drawdown(x):.0%}"]
    for k, y in (("equal weight", b), ("IJR and IWM", i), ("SPY", spy.reindex(x.index))):
        a = against(x, y, f0)
        row.append(f"less {k} ({cagr(y):.1%}, loss {drawdown(y):.0%}) {a['active']:+.1%} "
                   f"(t {a['t']:.1f}) beta {a['beta']:.2f} alpha {a['alpha']:+.1%} "
                   f"(t {a['alpha_t']:.1f})")
        if k != "SPY":
            continue
    print(name, "; ".join(row))
    log("US23", f"check c on S and R together, {name}", s, "; ".join(row))
    y = pd.DataFrame({"book": monthly(x), "ew": monthly(b), "funds": monthly(i),
                      "spy": monthly(spy.reindex(x.index))})
    print(((1 + y).groupby(level=0).prod() - 1).round(3).to_string())

for sig in ("CBOperProf", "GP", "OperProfRD"):
    q = lf.load_osap_ports(sig, variant="quintilesew").loc[:"2021-12-31"].dropna(how="all")
    c = [k for k in q.columns if str(k).upper() != "LS"]
    d = (q[max(c)] - q[c].mean(axis=1)).dropna()
    txt = "; ".join(f"{a}-{z}: {d.loc[a:z].mean() * 12:+.1%} (t {nw_t(d.loc[a:z].to_numpy()):.1f})"
                    for a, z in (("1965", "1989"), ("1990", "2004"), ("2005", "2016"),
                                 ("2017", "2021")))
    print(sig, "equal-weighted top fifth less all fifths", txt)
    log("LONG", f"{sig} equal-weighted top fifth less all", s, txt)
