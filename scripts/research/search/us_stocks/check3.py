"""Robustness of what is left after three rounds: rebalance day, quarterly trading, size of the
book, sector control, drawdowns by episode; and US31 (R&D ability). Rows go to trials.csv."""

from __future__ import annotations

import warnings

import numpy as np
import pandas as pd
from check1 import log, matched
from engine import Sample, against, cagr, drawdown, monthly, rank, screen
from signals import Signals, zero

warnings.filterwarnings("ignore")


def summary(s, r, tag=""):
    rf = pd.Series(s.rf, index=s.days).reindex(r.index)
    spy = pd.Series(s.funds[:, 0], index=s.days).pct_change().reindex(r.index)
    e, m = against(r, s.bench, rf), against(r, spy, rf)
    ex = monthly(r) - monthly(rf)
    return (f"{cagr(r):.1%} vol {r.std() * 252 ** .5:.1%} Sharpe "
            f"{ex.mean() / ex.std() * 12 ** .5:.2f} loss {drawdown(r):.0%} alpha EW "
            f"{e['alpha']:+.1%} (t {e['alpha_t']:.1f}) alpha SPY {m['alpha']:+.1%} "
            f"(t {m['alpha_t']:.1f}) {tag}")


def ability(s):
    """Cohen, Diether, Malloy 2013, as far as filings since 2009 allow: mean slope of sales growth
    on log(1 + R&D / sales) one to five years before, at least six pairs in eight years."""
    rev, rd = s.f("revenue_now"), s.f("research_and_development_now")
    years = 13
    t0 = len(s.rows)
    lag = [np.full((years, *rev.shape), np.nan) for _ in range(2)]
    for k in range(years):
        for i in range(12 * k, t0):
            lag[0][k, i], lag[1][k, i] = rev[i - 12 * k], rd[i - 12 * k]
    sales, spend = lag
    with np.errstate(all="ignore"):
        growth = np.log(sales[:-1] / sales[1:])
        x = np.log1p(np.where(spend > 0, spend, np.nan) / sales)
    slopes = []
    for j in range(1, 6):
        a, b = growth[:8 if j <= 4 else 7], x[j:j + (8 if j <= 4 else 7)]
        n = min(len(a), len(b))
        a, b = a[:n], b[:n]
        good = np.isfinite(a) & np.isfinite(b)
        c = good.sum(0)
        a, b = np.where(good, a, np.nan), np.where(good, b, np.nan)
        ma, mb = np.nanmean(a, 0), np.nanmean(b, 0)
        sl = np.nansum((a - ma) * (b - mb), 0) / np.nansum((b - mb) ** 2, 0)
        slopes.append(np.where(c >= 6, sl, np.nan))
    return np.nanmean(np.stack(slopes), 0), np.where(rd > 0, rd / rev, np.nan)


if __name__ == "__main__":
    alphas = {}
    for tag in ("S", "L"):
        s = Sample(tag)
        g = Signals(s)
        w, rows = g.w, s.rows.copy()
        calm = lambda n=40, s=s, g=g: s.top(-g.w(s.vol), n=n, keep=2 * n)        # noqa: E731
        prof = lambda n=40, s=s, g=g: s.top(g.w(g.cbop), n=n, keep=2 * n)        # noqa: E731
        inno_score = np.where(s.ok & (s.f("operating_cash_flow_now") > 0), g.rdm, np.nan)
        half = lambda a, b: [(x + y) / 2 for x, y in zip(a, b, strict=True)]     # noqa: E731
        books = {"US23b 40+40": half(calm(), prof()), "US23b 20+20": half(calm(20), prof(20)),
                 "US23c 40": s.top(np.where(w(s.vol) <= 0.5, w(g.cbop), np.nan)),
                 "US12b 40": s.top(inno_score), "US12b 20": s.top(inno_score, n=20, keep=40)}
        for k, b in books.items():
            r = s.run(b, double=2)["r"]
            txt = summary(s, r)
            print(f"{tag} {k:13s} double cost {txt}")
            log(k.split()[0], f"check {k} double cost", s, txt)
            if k in ("US23b 40+40", "US23c 40", "US12b 40"):
                rf = pd.Series(s.rf, index=s.days).reindex(r.index)
                d = against(r, s.bench, rf)
                a = d["d"] + (1 - d["beta"]) * (monthly(s.bench) - monthly(rf))
                alphas[f"{tag} {k}"] = a
                print("      alpha by year", " ".join(
                    f"{y}:{v:+.0%}" for y, v in a.groupby(level=0).sum().items()))
                e = against(r, matched(s, b, s.sec), rf)
                print(f"      against same sectors {e['active']:+.1%} (t {e['t']:.1f}), alpha "
                      f"{e['alpha']:+.1%} (t {e['alpha_t']:.1f})")
                # later fills, same signal
                late = []
                for shift in (5, 10, 15):
                    s.rows = np.minimum(rows + shift, len(s.days) - 3)
                    x = s.run(b)["r"]
                    late.append(summary(s, x).split(" alpha SPY")[0])
                    s.rows = rows
                print("      filled 6, 11, 16 sessions after the signal:")
                for x in late:
                    print("        ", x)
                quarterly = [b[i - i % 3] for i in range(len(b))]
                print("      quarterly", summary(s, s.run(quarterly)["r"]))
        for lo, hi, name in (("2011-07", "2011-10", "summer 2011"), ("2015-08", "2016-02",
                             "2015/16"), ("2018-10", "2018-12", "late 2018"),
                             ("2020-02-19", "2020-03-23", "crash 2020"),
                             ("2020-11", "2021-03", "value rally"), ):
            row = []
            for k in ("US23b 40+40", "US23c 40", "US12b 40"):
                r = s.run(books[k])["r"].loc[lo:hi]
                if len(r):
                    row.append(f"{k} {(1 + r).prod() - 1:+.0%}")
            q = s.bench.loc[lo:hi]
            y = pd.Series(s.funds[:, 0], index=s.days).pct_change().loc[lo:hi]
            if len(q):
                print(f"   {name}: EW {(1 + q).prod() - 1:+.0%} SPY {(1 + y).prod() - 1:+.0%}",
                      ", ".join(row))
        # US29 inside sectors
        f = s.f
        debt = zero(f("short_term_debt_now")) + zero(f("long_term_debt_now"))
        cash = zero(f("cash_and_equivalents_now")) + zero(f("short_term_investments_now"))
        net = np.where(~g.fin & (f("operating_cash_flow_now") > 0), (cash - debt) / s.mcap, np.nan)
        screen(s, "US29", "b", s.top(w(net)), "within sector")
        # US31
        ab, rds = ability(s)
        ab, rds = np.where(s.ok, ab, np.nan), np.where(s.ok, rds, np.nan)
        have = np.isfinite(ab) & np.isfinite(rds)
        pick = (rank(np.where(have, ab, np.nan)) >= 2 / 3) & (rank(np.where(have, rds, np.nan))
                                                              >= 1 / 2)
        print("   R&D ability names by year", {int(y): int(pick[s.dates.year == y].sum(1).mean())
                                               for y in np.unique(s.dates.year)})
        first = int(np.argmax(pick.sum(1) >= 12))
        s.rows = rows[first:]
        for key in ("bench", "ok", "sec", "vol", "bucket", "mom"):
            s.__dict__.pop(key, None)
        screen(s, "US31", "a", s.equal(pick[first:]), "R&D ability")
    a = pd.DataFrame(alphas).dropna()
    print(a.corr().round(2).to_string())
