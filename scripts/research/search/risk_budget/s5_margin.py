# ruff: noqa: E501
"""Part 2, the forced sale: worst day and week of every book at a scale, how often a broker would have sold in ten resampled years
(daily closes, blocks of 12 months, scale restored at month ends), how often in 27 countries' history, and how much of portfolio A's
scale needs a loan at all. Also the look-ahead check of the gates. Writes s5_*.csv."""
import numpy as np
import pandas as pd
import rb
import s3_routes as s3
from rb import lib

if __name__ == "__main__":
    pd.set_option("display.width", 220, "display.max_columns", 40, "display.max_rows", 200)
    B = pd.read_pickle(rb.SCRATCH / "books.pkl")
    B["coins"] = pd.read_pickle(rb.SCRATCH / "coins.pkl")
    m = lib.market()["mkt"]
    z = m.copy()
    T = len(m) * 2 // 3
    z.iloc[T:] = np.random.default_rng(1).normal(0, .02, len(z) - T)
    a, b = rb.gates(m)["mix"], rb.gates(z)["mix"]
    assert (a.iloc[:T + 1] == b.iloc[:T + 1]).all() and not (a.iloc[T + 1:] == b.iloc[T + 1:]).all()
    print("look-ahead check passed")
    eq = pd.read_csv(rb.HERE / "s1_equal.csv")
    rows, tr = [], []
    for n in ("index_mix", "winners_turn", "long_two_part", "mom", "portfolio_a", "two_part", "coins"):
        d = B[n]
        S = rb.C["financing"]["coins"] if n == "coins" else rb.S
        for lab, k in (("1", 1.0), ("1.5", 1.5), ("equal loss", float(eq[(eq.book == n) & (eq.equal == "loss")].scale.iloc[0]))):
            r = rb.at(d, k, S)
            w = np.expm1(np.log1p(r).rolling(5).sum())
            loan = (k * d.expo - 1).clip(lower=0)
            rows.append({"book": n, "scale": lab, "k": k, "worst day": r.min(), "on": r.idxmin().date(), "worst five sessions": w.min(), "to": w.idxmin().date(), "mean loan": loan.mean(), "days with a loan": (loan > 1e-9).mean(),
                         "cost of loan spread, points": loan.mean() * S})
    t = pd.DataFrame(rows)
    t.to_csv(rb.HERE / "s5_worst.csv", index=False, float_format="%.4f")
    print(t.round(3).to_string(index=False))
    tr += [{"idea": "rb_worst", "variant": f"scale {x.k:.2f}", "book": x.book, "period": "own years", "figure": f"worst day {x['worst day']:.3f}, five sessions {x['worst five sessions']:.3f}"} for _, x in t.iterrows()]
    # ten resampled years on a margin loan
    TEN = rb.C["ten_years"]
    rows = []
    plain = B["index_mix"].assign(net=B["index_mix"].bench, expo=1.0)
    for n, d in (("index mix", B["index_mix"]), ("index, no gate", plain), ("winners filtered", B["winners_turn"]), ("portfolio A", B["portfolio_a"]), ("desk momentum filtered", B["mom"])):
        e = d.expo.to_numpy()
        with np.errstate(divide="ignore", invalid="ignore"):
            risky = np.where(e > 1e-9, d.rf + (d.net - d.rf) / e, d.rf)  # return of the part at risk
        risky = np.clip(risky, -.5, 1)
        M, F = rb.month_rows(d.index), s3.flags(d.index)
        Q = rb.month_draws(len(M), TEN["block_months"], 1000, 12, 120)
        rows_of = [np.concatenate([M[j] for j in q]) for q in Q]
        L = min(len(i) for i in rows_of)
        ix = np.stack([i[:L] for i in rows_of], axis=1)
        fl = F[ix]
        for k in (1.25, 1.5, 2.0):
            for mm in rb.C["routes"]["maintenance_shown"]:
                if mm == .5 and k == 2.0:
                    continue  # twice the money is half equity: at the line from the first day
                v, q, calls = s3.simulate(risky[ix], d.rf.to_numpy()[ix], k * e[ix], fl, "margin_low", mm)
                rows.append({"book": n, "scale": k, "line": mm, "sold at least once in ten years": (calls > 0).mean(), "money ends lower than without a line": np.nan})
                if mm == .3:
                    free = s3.simulate(risky[ix], d.rf.to_numpy()[ix], k * e[ix], fl, "margin_low", mm, sell=False)[0][-1]
                    hit = calls > 0
                    rows[-1]["money ends lower than without a line"] = float((v[-1][hit] < free[hit]).mean()) if hit.any() else np.nan
    t2 = pd.DataFrame(rows)
    t2.to_csv(rb.HERE / "s5_forced.csv", index=False, float_format="%.4f")
    print(t2.round(3).to_string(index=False))
    tr += [{"idea": "rb_forced", "variant": f"{x.scale} times, line {x.line}", "book": x.book, "period": "10 years resampled", "figure": f"P(forced sale) {x['sold at least once in ten years']:.3f}"} for _, x in t2.iterrows()]
    C = pd.read_pickle(rb.SCRATCH / "countries.pkl")
    rows = []
    for c, d in C.items():
        for k in (1.5, 2.0):
            for g in (True, False):
                r, q, n = s3.one(d, k, "margin_low", gate=g)
                rows.append({"country": c, "scale": k, "gate": g, "forced sales": n, "lowest equity": q.min(), "worst day": r.min(), "years": len(d) / 252})
    t3 = pd.DataFrame(rows)
    t3.to_csv(rb.HERE / "s5_countries.csv", index=False, float_format="%.4f")
    print(t3.groupby(["scale", "gate"]).agg(countries=("forced sales", lambda x: int((x > 0).sum())), sales=("forced sales", "sum"), lowest=("lowest equity", "min"), median=("lowest equity", "median"), worst=("worst day", "min"), years=("years", "sum")).round(3).to_string())
    print(t3[t3["forced sales"] > 0].round(2).to_string(index=False))
    tr += [{"idea": "rb_forced", "variant": f"{x.scale} times, {'gate' if x.gate else 'no gate'}, line 0.3", "book": x.country, "period": "to 2021", "figure": f"forced sales {x['forced sales']}, lowest equity {x['lowest equity']:.2f}"} for _, x in t3.iterrows()]
    rb.log(tr)
