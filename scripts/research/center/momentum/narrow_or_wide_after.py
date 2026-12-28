# ruff: noqa: E501
"""Descriptions of the finished books of narrow_or_wide.py: what could be false in them, and where the lead comes from. No new rule, no new row.

    python narrow_or_wide_after.py real|made-up
"""

from __future__ import annotations

import sys

import narrow_or_wide as nw
import numpy as np
import pandas as pd

pd.set_option("display.width", 220, "display.max_columns", 40, "display.max_rows", 200)


def main() -> None:
    made = sys.argv[1] != "real"
    out = nw.OUT / ("made_up" if made else "real")
    say = nw.Report(out, "after").say
    for name, c in nw.CFG["places"].items():
        pl = nw.load_made_up(name) if made else nw.load_real(name)
        sel = nw.choices(pl, c["slice"], 2, nw.CFG["seed"], 3)
        cost, spans = c["cost_bp_side"] / 1e4, pl.periods()
        say(f"\n================ {name}")

        # single returns nobody may have earned
        hold = [(s["day"].date(), pl.names[k], i + 1, pl.px[s["b"], k] / pl.px[s["a"], k] - 1) for s in sel for i, k in enumerate(s["cols"])]
        h = pd.DataFrame(hold, columns=["choice", "name", "rank", "return"])
        odd = h[(h["return"] > 1.5) | (h["return"] < -0.8)]
        say(f"holding returns in the slice: {len(h)}, highest {h['return'].max():.0%}, lowest {h['return'].min():.0%}; above 150% or below -80%: {len(odd)} cases, {odd.name.nunique()} names\n" + odd.to_string(index=False))
        jumps = {}
        for s in sel:
            for k in s["cols"][:3]:
                x = pl.px[s["a"] : s["b"] + 1, k]
                for t in np.flatnonzero(np.abs(x[1:] / x[:-1] - 1) > (0.6 if name == "stocks" else 0.4)):
                    jumps[pl.names[k], pl.days[s["a"] + t + 1].date()] = x[t + 1] / x[t] - 1
        one = np.concatenate([pl.px[s["a"] + 1 : s["b"] + 1, s["cols"][:3]].ravel() / pl.px[s["a"] : s["b"], s["cols"][:3]].ravel() - 1 for s in sel])
        say(f"moves from one row to the next above {'60% in a day' if name == 'stocks' else '40% in a month'} while the real three held the name: {len(jumps)} {[(n, str(d), f'{v:+.0%}') for (n, d), v in sorted(jumps.items(), key=lambda z: z[0][1])]}; lowest {one.min():.0%}, highest {one.max():.0%}")

        # one thing under two names
        twins = set()
        for s in sel:
            x = pl.px[s["a"] : s["b"] + 1, s["cols"]] if name == "stocks" else pl.px[max(0, s["a"] - 24) : s["a"] + 1, s["cols"]]
            r = np.diff(np.log(x), axis=0)
            if len(r) < 20:
                continue
            q = np.triu(np.nan_to_num(np.corrcoef(r.T)), 1)
            twins |= {(pl.names[s["cols"][a]], pl.names[s["cols"][b]], bool(a < 3 and b < 3)) for a, b in np.argwhere(q > 0.99)}
            co = pl.company[s["cols"]]
            twins |= {(pl.names[s["cols"][a]], pl.names[s["cols"][b]], bool(b < 3)) for a in range(len(co)) for b in range(a + 1, len(co)) if co[a] == co[b]}
        say(f"pairs in one slice that move alike (above 0.99) or are one company: {sorted(twins) or 'none'} (last entry: both among the real three)")

        # where the lead comes from, choice by choice, before costs, equal money at every choice
        years = len(sel) / 12
        d = pd.DataFrame([(pl.names[k], s["day"], (pl.px[s["b"], k] / pl.px[s["a"], k] - (pl.px[s["b"], s["cols"]] / pl.px[s["a"], s["cols"]]).mean()) / 3) for s in sel for k in s["cols"][:3]], columns=["name", "day", "gain"])
        g = 100 * d.groupby("name").gain.sum().sort_values(ascending=False) / pl.hold / years
        n = d.groupby("name").size()
        say(f"lead over the slice by names, points a year (sum over choices of return less the slice's, over 3): total {g.sum():.2f} from {len(g)} names; the five that helped most {({i: f'{v:.2f} ({n[i]} choices)' for i, v in g.head(5).items()})}, "
            f"together {g.head(5).sum():.2f}, left {g.sum() - g.head(5).sum():.2f}; the five that hurt most {({i: f'{v:.2f} ({n[i]})' for i, v in g.tail(5).items()})}, together {g.tail(5).sum():.2f}")

        # months and years of the finished book
        R, S = (nw.after_cost(nw.run(pl, sel, w, 3), cost) for w in ("real", "slice"))
        B = pl.bench[pl.marks]
        for k, (s, e) in spans.items():
            p = pl.groups[pl.main][0]
            v = {"real three": nw.group_path(R, p, s, e)[:, 0], "slice": nw.group_path(S, p, s, e)[:, 0], "index": B[s : e + 1] / B[s]}
            r = {i: x[1:] / x[:-1] - 1 for i, x in v.items()}
            yr = pl.year[s:e]
            for other in ("slice", "index"):
                x = r["real three"] - r[other]
                o = np.argsort(-x)
                rest = np.delete(x, o[:3])
                a = pd.Series(x).groupby(yr).sum()
                t = lambda z: z.mean() / nw.nw_se(z)                                              # noqa: E731
                say(f"{k}, {pl.main}, real three less {other}: mean {1200 * x.mean():.2f} points a year (t {t(x):.2f}); best three months {[(str(pl.days[pl.marks[s + i]].date()), f'{x[i]:+.1%}') for i in o[:3]]} make {1200 * x[o[:3]].sum() / len(x):.2f} of it; "
                    f"without them {1200 * rest.mean():.2f} (t {t(rest):.2f}); years ahead {int((a > 0).sum())} of {len(a)}; without the best year ({a.idxmax()}) {1200 * x[yr != a.idxmax()].mean():.2f}")
            if k == next(iter(spans)):
                y = pd.DataFrame({i: pd.Series(np.log1p(x)).groupby(yr).sum().pipe(np.expm1) for i, x in r.items()})
                y.round(4).to_csv(out / f"{name}_after_years.csv")
                if name == "stocks":
                    say((100 * y).round(1).to_string())
                half = len(r["index"]) // 2
                x = r["real three"] - r["slice"]
                say(f"first half {1200 * x[:half].mean():.2f}, second half {1200 * x[half:].mean():.2f} points a year over the slice; by twenty years " + str({int(q): round(1200 * x[(yr // 20 * 20) == q].mean(), 2) for q in np.unique(yr // 20 * 20)}))
                # more market or more pick: regression on slice and index, monthly, above T-bills
                cash = pl.cash[pl.marks]
                c0 = cash[s + 1 : e + 1] / cash[s:e] - 1
                for other in ("slice", "index"):
                    z, w = r[other] - c0, r["real three"] - c0
                    beta = np.cov(w, z)[0, 1] / z.var(ddof=1)
                    a_ = w - beta * z
                    say(f"real three against {other}: beta {beta:.2f}; left after beta {1200 * a_.mean():.2f} points a year (t {t(a_):.2f}); the lead that beta alone gives {1200 * (beta - 1) * z.mean():.2f}")

        # why the cost differs from section 7: own volatility, common movement, tails
        sp = nw.spread_table(pl, sel)
        f = sp[sp.full]
        tot, rho = [], []
        for s in sel:
            w = pl.px[s["a"] : s["b"] + 1, s["cols"]] if name == "stocks" else pl.px[s["a"] : min(len(pl.px), s["a"] + 13), s["cols"]]
            r = w[1:] / w[:-1] - 1
            if len(r) < 6:
                continue
            per = 252 if name == "stocks" else 12
            var, cov = r.var(axis=0, ddof=1), np.cov(r.T)
            M = len(var)
            rho.append((cov.sum() - var.sum()) / (M - 1) / var.sum())
            tot.append(var.mean() * per)
        s2 = f.S2.mean() * 12 / pl.hold
        z = np.concatenate([(lambda q: (q - q.mean()) / q.std())(pl.px[s["b"], s["cols"]] / pl.px[s["a"], s["cols"]]) for s in sel])
        say(f"spread of single names a year {s2**0.5:.3f} (section 7 assumed {({'stocks': 0.35, 'industries': 0.166, 'countries': 0.130}[name])}); whole volatility of a name {np.mean(tot) ** 0.5:.3f}, mean correlation between names {np.mean(rho):.2f}, so apart from each other {(np.mean(tot) * (1 - np.mean(rho))) ** 0.5:.3f}; "
            f"slice {f.M.mean():.0f} names, 1/3 - 1/M {(1 / 3 - 1 / f.M).mean():.3f}; mean holding return of the slice {f.R.mean():.3f}; cost without its square {50 * (f.S2 * (1 / 3 - 1 / f.M)).mean() * 12 / pl.hold:.2f}, with {100 * nw.arithmetic(sp, 3, pl.hold):.2f}; tails: kurtosis of single returns {(z**4).mean():.1f} (normal 3), skew {(z**3).mean():.2f}")


if __name__ == "__main__":
    main()
