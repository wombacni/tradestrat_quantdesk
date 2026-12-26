"""The barbell of calm and research-heavy companies (US23 a) against simple substitutes: funds
(SPLV or USMV with QQQ, XLK with XLV), and its long history from published portfolios
(value-weighted quintiles, 1976 to 2021). Rows go to trials.csv."""

from __future__ import annotations

import os
import sys
import warnings
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(ROOT / "scripts/nl/data"), str(ROOT / "scripts/nl"), str(ROOT)]
os.environ.setdefault("OMP_NUM_THREADS", "2")
import loaders_factors as lf  # noqa: E402
import loaders_xasset as xa  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from check1 import log, matched  # noqa: E402
from engine import Sample, against, cagr, drawdown, monthly, nw_t  # noqa: E402
from signals import Signals  # noqa: E402

warnings.filterwarnings("ignore")
END = "2021-12-31"


def line(r, rf, spy):
    ex = monthly(r) - monthly(rf)
    a = against(r, spy, rf)
    return (f"{cagr(r):.1%} vol {r.std() * 252 ** .5:.1%} Sharpe {ex.mean() / ex.std() * 12 ** .5:.2f}"
            f" loss {drawdown(r):.0%} alpha to SPY {a['alpha']:+.1%} (t {a['alpha_t']:.1f})")


s = Sample("L")
g = Signals(s)
rf = pd.Series(s.rf, index=s.days)
calm = s.top(-g.w(s.vol))
inno = s.top(np.where(s.ok & (s.f("operating_cash_flow_now") > 0), g.rdm, np.nan))
prof = s.top(g.w(g.cbop))
book = {"US23a barbell": s.run([(a + b) / 2 for a, b in zip(calm, inno, strict=True)])["r"],
        "US16a calm": s.run(calm)["r"], "US12b innovators": s.run(inno)["r"],
        "US02a profitable": s.run(prof)["r"]}
etf = xa.load_etf_panel("adj_close", ["SPY", "QQQ", "SPLV", "USMV", "XLK", "XLV", "QUAL", "MTUM"],
                        end=END)
etf = etf.reindex(s.days).pct_change(fill_method=None)
spy = etf["SPY"]
book["QQQ"] = etf["QQQ"]
book["SPLV+QQQ"] = (etf["SPLV"] + etf["QQQ"]) / 2
book["USMV+QQQ"] = (etf["USMV"] + etf["QQQ"]) / 2
book["XLK+XLV"] = (etf["XLK"] + etf["XLV"]) / 2
book["SPY"] = spy + 0.0
t = pd.DataFrame(book)
for start in ("2010-07-05", "2011-11-01"):
    x = t.loc[start:].dropna(axis=1)
    print(f"from {start}")
    for k in x:
        txt = line(x[k], rf.reindex(x.index), spy.reindex(x.index)) if k != "SPY" else \
            f"{cagr(x[k]):.1%} vol {x[k].std() * 252 ** .5:.1%} loss {drawdown(x[k]):.0%}"
        print(f"   {k:18s}{txt}")
        if k != "SPY":
            log("US23", f"check against funds: {k} from {start}", s, txt)
x = t.loc["2011-11-01":].dropna()
f = rf.reindex(x.index)
for other in ("SPLV+QQQ", "USMV+QQQ"):
    a = against(x["US23a barbell"], x[other], f)
    print("barbell against", other, f"{a['active']:+.1%} (t {a['t']:.1f}) alpha {a['alpha']:+.1%} "
          f"(t {a['alpha_t']:.1f})")
    log("US23", f"barbell a less {other}", s, f"{a['active']:+.1%} (t {a['t']:.1f})")
sec = matched(s, inno, s.sec)
a = against(book["US12b innovators"], sec, rf.reindex(sec.index))
print(f"US12b against same sectors {a['active']:+.1%} (t {a['t']:.1f})")

# long history
fac = lf.french_us_factors("monthly", "all").loc[:END]
fac.index = fac.index + pd.offsets.MonthEnd(0)


def quint(sig, side="top"):
    p = lf.load_osap_ports(sig, variant="quintilesvw")
    p = p[pd.to_datetime(p["date"]) <= END]
    w = p.pivot_table(index="date", columns="port", values="ret")
    w = w[[c for c in w.columns if str(c).upper() != "LS"]]
    w.index = pd.DatetimeIndex(w.index) + pd.offsets.MonthEnd(0)
    return w[max(w.columns)]


long = pd.DataFrame({"rd": quint("RD"), "calm": quint("RealizedVol"), "cash": quint("CBOperProf"),
                     }).dropna()
long["rd+calm"] = (long["rd"] + long["calm"]) / 2
long["cash+calm"] = (long["cash"] + long["calm"]) / 2
long["rd+calm+cash"] = (long["rd"] + long["calm"] + long["cash"]) / 3
long["market"] = (fac["mkt_rf"] + fac["rf"]).reindex(long.index)
fr = fac["rf"].reindex(long.index)
for a, b in (("1976", "1989"), ("1990", "2004"), ("2005", "2021"), ("1976", "2021")):
    print(f"published value-weighted fifths {a}-{b}")
    for k in long:
        y = (long[k] - fr).loc[a:b]
        m = (long["market"] - fr).loc[a:b]
        beta = np.cov(y, m)[0, 1] / m.var()
        v = (1 + long[k].loc[a:b]).cumprod()
        txt = (f"{v.iloc[-1] ** (12 / len(v)) - 1:.1%} vol {y.std() * 12 ** .5:.1%} Sharpe "
               f"{y.mean() / y.std() * 12 ** .5:.2f} loss {(v / v.cummax() - 1).min():.0%} beta "
               f"{beta:.2f} alpha {(y - beta * m).mean() * 12:+.1%} "
               f"(t {nw_t((y - beta * m).to_numpy()):.1f})")
        print(f"   {k:14s}{txt}")
        if "+" in k:
            log("US23", f"published fifths {k} {a}-{b}", s, txt)
