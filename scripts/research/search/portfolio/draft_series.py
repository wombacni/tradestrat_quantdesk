# ruff: noqa: E501, E402
"""Daily series of the surviving sleeves for the portfolio draft, each rebuilt with its own area's code and written
definition, cut at the end of its development. One process per area (their modules share names):

    python draft_series.py momentum|calm|ev20|ev25|in42|us39b|ea03|co09|euro     (or: all)

Writes only to the scratch folder (columns ``net`` = daily net total return, ``pos`` = share invested where it has one).
Prints the area's own headline figure beside the rebuilt one, so that a wrong rebuild shows."""

import ast
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

SEARCH = Path(__file__).resolve().parents[1]
OUT = Path("/private/tmp/claude-501/s/458681496549/scratchpad/search/portfolio/draft")
OUT.mkdir(parents=True, exist_ok=True)
CUT = pd.Timestamp("2021-12-31")


def save(name, net, pos=None, bills=None):
    d = pd.DataFrame({"net": net})
    if pos is not None:
        d["pos"] = pos
    d = d[d.net.notna()]
    if d.index[-1] > CUT or not d.index.is_unique or not d.index.is_monotonic_increasing:
        raise ValueError(name)
    d.to_parquet(OUT / f"{name}.parquet")
    v = (1 + d.net).cumprod()
    x = d.net - (0 if bills is None else bills.reindex(d.index).ffill().fillna(0))
    print(f"{name:12s} {d.index[0].date()}..{d.index[-1].date()} {v.iloc[-1] ** (252 / len(d)) - 1:7.1%} vol {d.net.std() * 252**0.5:.1%} "
          f"Sharpe {x.mean() / x.std() * 252**0.5:.2f} loss {(v / v.cummax().clip(lower=1) - 1).min():.0%}")


def area(name):
    sys.path.insert(0, str(SEARCH / name))


def momentum():
    area("portfolio")
    import check_turn as ct
    import lib
    import lit
    from stagger import exposure, filtered, stagger

    half = pd.concat([lib.load("ndx5"), lib.load("sp5")], axis=1, sort=True).loc["2008-03-03":].mean(axis=1)
    rf = lib.tbill(half.index)
    rf.to_frame("net").to_parquet(OUT / "tbill.parquet")
    spy = lib.fund("SPY")
    e = exposure(spy, "S1").reindex(half.index).fillna(1.0)
    print("area: filter in quarters 2008-21 21%, -34%; plain 22%, -53%")
    save("mom_plain", half, bills=rf)
    save("mom", filtered(half, rf, e, 5), e, rf)
    for n in ("ndx5", "sp5"):
        save(n, lib.load(n).loc["2008-03-03":], bills=rf)
    # comparison line only: the unemployment gate in quarters
    u = lit.unemployment(spy.index)
    g = stagger(1.0 - (lit.price_under(spy) & (u.reindex(spy.index).ffill() == 1)).astype(float))
    g = g.reindex(half.index).fillna(1.0)
    save("mom_gate", filtered(half, rf, g, 5), g, rf)
    import combine

    for k, v in combine.bench(half.index).items():
        save(k.replace("/", ""), v, bills=rf)
    mk = lib.market().loc["1963-01-01":]
    (mk["mkt"] - mk["rf"]).to_frame("net").to_parquet(OUT / "market_excess_1963.parquet")
    assert ct is not None


def calm():
    area("portfolio")
    import lib

    print("area: rb_core 2005-18 6%, -15%, 0.75; xa_trend 2008-18 2%, -4%, 0.58")
    for n in ("rb_core", "xa_trend"):
        r = lib.load(n)
        save(n, r, bills=lib.tbill(r.index))


def ev20():
    area("events")
    from batch3 import etf, tb
    from bondauction import T

    r = etf("TLT")["adj_close"].pct_change().dropna()["2009":]
    ix, t = r.index, tb(r.index)
    me = pd.Series(range(len(ix)), index=ix).groupby(pd.PeriodIndex(ix, freq="M")).max()
    p = pd.Series(0.0, ix)
    for d in T("30-Year")[T("30-Year") >= "2009"]:
        i = ix.searchsorted(d)
        p.iloc[i + 1 : me[pd.Period(ix[i], "M")] + 1] = 1
    print("area: 2009-21 12.2%, 1.05, -13%")
    save("ev20", p * r + (1 - p) * t - p.diff().abs().fillna(0) * 5e-4, p, t)


def ev25():
    area("events")
    import newsy2 as n2
    from batch3 import etf, tb

    q = n2.rules["newsy rule"]["1937":"2021"].fillna(0)
    m = q * n2.r["1937":] + (1 - q) * n2.rf["1937":] - q.diff().abs().fillna(0) * 5e-4
    print("area: US market 1937-2021 10.6%, 0.63, -34%")
    save("ev25_market", m, q, n2.rf["1937":])
    r = etf("SPY")["adj_close"].pct_change().dropna()["2001":]
    t = tb(r.index)
    q = q.reindex(r.index).ffill()
    save("ev25", q * r + (1 - q) * t - q.diff().abs().fillna(0) * 5e-4, q, t)


def in42():
    area("intraday")
    import s20_days as s

    f = pd.read_parquet(s.EXT / "fx_rates/clean/fred.parquet")
    f = f.reset_index() if "date" not in f.columns else f
    col = "series_id" if "series_id" in f.columns else "series"
    b = f[(f[col] == "DTB3") & (f.date <= s.CUT)].set_index("date")["value"] / 100 / 252
    b = b.reindex(s.c.index).ffill().fillna(0)
    s.bill = s.r["BIL"].fillna(b)
    s.ex = s.r.sub(s.bill, axis=0)
    w, h = s.signals()["N2 A"]
    n, held, _ = s.run(w, h, 1)
    print("area: 2001-21 excess 3.5%, vol 4.6%, 0.76, -10% (excess series)")
    save("in42", n + s.bill.reindex(n.index), held.sum(axis=1), s.bill)


def us39b():
    """The hedge function and call of us39_defensive.py (that file runs all its variants on import), on the book the
    second agent stored in scrutiny.parquet (same rule: run(p, his(p)))."""
    area("us_stocks")
    from v2_core import END
    from v2_core import OUT as V2

    from quantdesk import us_panel

    tree = ast.parse((SEARCH / "us_stocks/us39_defensive.py").read_text())
    fn = [x for x in tree.body if isinstance(x, ast.FunctionDef) and x.name == "hedge"]
    env = {"pd": pd, "np": np}
    exec(compile(ast.Module(fn, []), "us39_defensive.py", "exec"), env)  # noqa: S102
    z = pd.read_parquet(V2 / "scrutiny.parquet")
    iwm = us_panel.load(["sp400"], start="2017-01-03", end=END, lookback=252, extra=["IWM"]).close["IWM"]

    class P:
        days = iwm.index

    d = pd.Series(P.days)
    last = d.groupby(d.dt.to_period("M")).last()
    first = P.days.get_loc(d[d >= "2016-12-30"].iloc[0])
    P.signals = [P.days.get_loc(x) for x in last if P.days.get_loc(x) >= first][:-1]
    book = (z["S"]["book"] + z["R"]["book"]) / 2
    legs = pd.DataFrame({"SPY": z["S"]["spy"], "IWM": iwm.pct_change()})
    r = env["hedge"](P, book, legs).dropna()
    print("area: 2017-07-05..2021 4.9%, vol 7.3%, 0.62, -9%; unhedged 20.9%, -35%")
    save("us39b", r, bills=z["S"]["rf"])
    save("us23c", book.dropna(), bills=z["S"]["rf"])


def ea03():
    area("etf_allocation")
    import lib

    p = lib.prices(["SPY", "SSO"])
    r = p.pct_change(fill_method=None)
    rf = lib.bill(p.index)
    s = (p["SPY"] > p["SPY"].rolling(200).mean()).astype(float).loc["2006-06-22":]
    t = pd.DataFrame({"SSO": s}).where(s != s.shift(1))
    x, _, e = lib.simulate(t, r.loc["2006-06-22":], rf.loc["2006-06-22":], 0.0005)
    print("area: SSO 2006-21 14.3%, -43%, 0.64")
    save("ea03", x, e["SSO"], rf)


def co09():
    area("crypto_other")
    import base as b
    from check_protection import base_returns, tipp

    r = base_returns(b.majors(), b.START)
    net, held = tipp(r.to_numpy())
    v = pd.Series(np.cumprod(1 + net[:, 0]), r.index)
    print(f"area: to 2024 101% a year, -45%; rebuilt {v.iloc[-1] ** (365.25 / len(v)) - 1:.0%}, {(v / v.cummax() - 1).min():.0%}")
    # value at 00:00 UTC of the next day (three hours after the New York close) belongs to the session before it
    v = v[v.index <= pd.Timestamp("2022-01-01")]
    v.index = v.index - pd.Timedelta(days=1)
    days = pd.read_parquet(OUT / "tbill.parquet").index
    w = v.reindex(v.index.union(days)).ffill().reindex(days[days >= v.index[0]])
    h = pd.Series(held[: len(v), 0], v.index).reindex(w.index)
    save("co09", w.pct_change().dropna(), h)


def euro():
    """What the German investor would hold: ev20 in IS04 a day later, the S&P 500 sleeves in SXR8, EA03 in DBPG."""
    area("executable_eu")
    import candidates as c

    au = c.module("events", "bondauction", "bondauction").T("30-Year")
    ix = c.DAYS
    me = pd.Series(range(len(ix)), index=ix).groupby(ix.to_period("M")).max()
    start = c.x.clean("IS04.DE", "TLT", "EUR")[0].index[0]
    pos = pd.Series(0.0, ix)
    for d in au[(au >= start) & (au <= c.LAST)]:
        i = ix.searchsorted(d)
        pos.iloc[i + 2 : me[ix[i].to_period("M")] + 1] = 1
    r = c.eu_ret("IS04.DE", "TLT")
    print("area: IS04 a day later 2015-04..2021 8.2%, -12%, 0.76")
    save("ev20_eu", (pos * r.fillna(0) + (1 - pos) * c.RF - pos.diff().abs().fillna(0) * 5e-4).loc[start:], pos.loc[start:], c.RF)
    s = c.eu_ret("SXR8.DE", "SPY")
    for n in ("ev25", "in42"):
        q = pd.read_parquet(OUT / f"{n}.parquet")["pos"].reindex(ix)
        x = (q * s + (1 - q) * c.RF - q.diff().abs().fillna(0) * 5e-4).loc["2010-11-03":]
        save(f"{n}_eu", x, q.loc[x.index], c.RF)
    c.FX.dropna().to_frame("net").to_parquet(OUT / "usd_per_eur.parquet")


if __name__ == "__main__":
    want = sys.argv[1]
    if want == "all":
        for k in ("momentum", "calm", "ev20", "ev25", "in42", "us39b", "ea03", "co09", "euro"):
            subprocess.run([sys.executable, __file__, k], check=True)
    else:
        globals()[want]()
