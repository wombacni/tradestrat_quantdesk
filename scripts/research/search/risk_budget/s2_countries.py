# ruff: noqa: E501
"""Part 1 abroad: the index gate (mix of trend and turning point) at a scale in 27 countries (set L of gates_abroad.py), local cash.
Scales: 1.5 and the US equal-loss scale for all (out of sample for the scale), and each country's own equal-loss and equal-volatility
scale (hindsight). Unit: calendar months, all countries together, blocks of 6 and 36 months. Writes s2_countries.csv."""
import numpy as np
import pandas as pd
import rb
from rb import lib

US = 2.0  # equal-loss scale of the US history (s1: 1.995)


def books():
    from gates_abroad import WARM, local_set

    out = {}
    for c, (r, rf, _) in local_set().items():
        days = r.index[WARM:]
        if len(days) < 2520 - WARM:
            continue
        e = rb.gates(r)["mix"].loc[days]
        out[c] = rb.frame(rb.gated(r.loc[days], rf.loc[days], e, 10), e, r.loc[days], rf.loc[days])
    return out


def pooled(day, block, draws=10000):
    """Mean over country-days of the growth difference, log points a year; months in blocks, countries together."""
    m = day.groupby([day.index.year * 12 + day.index.month]).agg(["sum", "size"]).to_numpy()
    q = m[rb.month_draws(len(m), block, draws, 5)].sum(1)
    x = q[:, 0] / q[:, 1] * 25200
    return m[:, 0].sum() / m[:, 1].sum() * 25200, *np.percentile(x, [2.5, 97.5]), float((x <= 0).mean())


if __name__ == "__main__":
    pd.set_option("display.width", 250, "display.max_columns", 40)
    B = books()
    pd.to_pickle(B, rb.SCRATCH / "countries.pkl")
    rows, D = [], {}
    for c, d in B.items():
        md = lib.max_dd(d.bench)
        ks = {"1x": 1.0, "1.5": 1.5, "US scale": US, "own loss": rb.scale_for_loss(d, md), "own vol": rb.scale_for_vol(d)}
        row = {"country": c, "from": d.index[0].year, "held": rb.cagr(d.bench), "held loss": md, "share": d.expo.mean()}
        for n, k in ks.items():
            r = rb.at(d, k)
            row |= {f"k {n}": k, f"ret {n}": rb.cagr(r), f"loss {n}": lib.max_dd(r), f"diff {n}": (rb.cagr(r) - rb.cagr(d.bench)) * 100}
            D.setdefault(n, []).append(np.log1p(r) - np.log1p(d.bench))
        half = len(d) // 2
        a, b = d.iloc[:half], d.iloc[half:]
        row |= {"held loss first half": lib.max_dd(a.bench), "held loss second half": lib.max_dd(b.bench), "book loss first half": lib.max_dd(a.net), "book loss second half": lib.max_dd(b.net)}
        k = rb.scale_for_loss(a, lib.max_dd(a.bench))
        q = rb.at(b, k)
        row |= {"k first half": k, "carried loss": lib.max_dd(q), "carried diff": (rb.cagr(q) - rb.cagr(b.bench)) * 100}
        rows.append(row)
    t = pd.DataFrame(rows)
    t.to_csv(rb.HERE / "s2_countries.csv", index=False, float_format="%.4f")
    print(t.round(2).to_string(index=False))
    print(t.drop(columns=["country"]).agg(["mean", "median"]).T.round(3).to_string())
    tr = []
    for n, x in D.items():
        x = pd.concat(x)
        res = {b: pooled(x, b) for b in (6, 36)}
        dev = {lab: x[(x.index >= a) & (x.index <= z)].mean() * 25200 for lab, a, z in (("to 1994", "1900", "1994-12-31"), ("1995 to 2013-05", "1995-01-01", "2013-05-31"), ("2013-06 on", "2013-06-01", "2021-12-31"))}
        no8 = x[(x.index < "2007-01-01") | (x.index > "2009-12-31")].mean() * 25200
        line = "; ".join(f"block {b}: {v[0]:+.2f} ({v[1]:+.2f} to {v[2]:+.2f}), p {v[3]:.3f}" for b, v in res.items())
        print(f"{n:9s} growth minus held, log points a year: {line} | without 2007-09 {no8:+.2f} | {({k: round(v, 2) for k, v in dev.items()})} | countries ahead {(t[f'diff {n}'] > 0).sum()} of {len(t)}, smaller loss {(t[f'loss {n}'] > t['held loss']).sum()}")
        tr.append({"idea": "rb_countries", "variant": f"mix at {n}", "book": "27 countries pooled", "period": "to 2021", "figure": line})
        tr += [{"idea": "rb_countries", "variant": f"mix at {n}", "book": r.country, "period": f"{r['from']} to 2021", "figure": f"scale {r[f'k {n}']:.2f}, cagr {r[f'ret {n}']:.3f}, mdd {r[f'loss {n}']:.2f}, diff {r[f'diff {n}']:+.2f}"} for _, r in t.iterrows()]
    print("carried from first half: mean diff", t["carried diff"].mean(), "ahead", (t["carried diff"] > 0).sum(), "loss deeper than the index", (t["carried loss"] < t["held loss second half"]).sum(),
          "| second-half loss larger than first: held", (t["held loss second half"] < t["held loss first half"]).sum(), "book", (t["book loss second half"] < t["book loss first half"]).sum(), "of", len(t))
    tr.append({"idea": "rb_countries", "variant": "own equal-loss scale of the first half", "book": "27 countries, second half", "period": "to 2021", "figure": f"mean diff {t['carried diff'].mean():+.2f}"})
    rb.log(tr)
