# ruff: noqa: E501
"""Second look at the one form that led in the screen (turn_out), beside the plain filter (trend_out). Fixed first:
1. Regions never used for it: the big winners (largest fifth, top fifth by past return) of Europe, Japan and Asia-Pacific
   without Japan (French, daily, US dollars, July 1992 to 2021), each with its own market. Expected if real: a positive
   timing gain in at least two of three and a smaller largest loss in all.
2. The decision day: the same rule decided on each of 20 sessions of the month instead of the last one. A gain that
   depends on month ends is luck.
3. One session more delay (lag 2).
"""

import lib
import numpy as np
import pandas as pd
import screen_risk as sr


def phase(sig, k, start, extra=0):
    """Decision on the k-th session of the month instead of the last one."""
    n = sig.groupby(sig.index.to_period("M")).cumcount() + 1
    return sig.shift(1 + extra).where(n == k).ffill().shift(1).fillna(start)


def turn(idx, name):
    m = (1 + idx).cumprod()
    if name == "turn_out":
        s = (m / m.shift(252) < 1) & (m / m.shift(21) < 1)
    else:
        a = m.rolling(200).mean()
        s = (m < a) & a.notna()
    return 1.0 - s.astype(float)


def one(book, rf, e, bps):
    e = e.reindex(book.index).fillna(1.0)
    r = e * book + (1 - e) * rf - e.diff().abs().fillna(0) * bps / 1e4
    c = e.mean() * book + (1 - e.mean()) * rf
    t = lib.stats.mean_t(r - c)
    return {
        "cagr": lib.cagr(r),
        "plain_cagr": lib.cagr(book),
        "mdd": lib.max_dd(r),
        "plain_mdd": lib.max_dd(book),
        "const_mdd": lib.max_dd(c),
        "avg": e.mean(),
        "gain": t["mean_ann"] * 100,
        "t": t["t"],
        "sharpe": lib.sharpe(r, rf),
        "plain_sharpe": lib.sharpe(book, rf),
    }


def main():
    rows = []
    for reg in ("europe", "japan", "asia_pacific_ex_japan"):
        f = lib.french(f"{reg}_3_factors_daily__factors_daily")
        mkt = f["Mkt-RF"] + f["RF"]
        b = lib.french(f"{reg}_25_portfolios_me_prior_250_20_daily__vw_returns_daily")[
            "BIG HiPRIOR"
        ]
        days = b.dropna().index.intersection(mkt.index)
        days = days[days >= "1992-07-01"]
        for name in ("turn_out", "trend_out"):
            e = sr.monthly(turn(mkt, name), 1.0)
            rows.append({"set": reg, "form": name, **one(b.loc[days], f["RF"].loc[days], e, 10)})
    books = {
        "W": (
            lib.french("10_portfolios_prior_12_2_daily__vw_returns_daily")["Hi PRIOR"].loc[
                "1928-11-01":
            ],
            lib.market()["mkt"],
            10,
        ),
        "N5": (lib.load("ndx5"), lib.fund("QQQ"), 5),
        "S5": (lib.load("sp5"), lib.fund("SPY"), 5),
    }
    for tag, (b, idx, bps) in books.items():
        rf = lib.tbill(b.index)
        for name in ("turn_out", "trend_out"):
            s = turn(idx, name)
            ph = pd.DataFrame([one(b, rf, phase(s, k, 1.0), bps) for k in range(1, 21)])
            lag2 = one(b, rf, sr.monthly(s.shift(1).fillna(1.0), 1.0), bps)
            rows += [
                {"set": f"{tag} 20 days, mean", "form": name, **ph.mean()},
                {"set": f"{tag} 20 days, worst", "form": name, **ph.loc[ph["gain"].idxmin()]},
                {"set": f"{tag} 20 days, best", "form": name, **ph.loc[ph["gain"].idxmax()]},
                {"set": f"{tag} lag 2", "form": name, **lag2},
            ]
            print(
                tag,
                name,
                "days with positive gain",
                int((ph["gain"] > 0).sum()),
                "of 20; mdd range",
                np.round([ph["mdd"].min(), ph["mdd"].max()], 2),
            )
    d = pd.DataFrame(rows)
    d.to_csv(lib.HERE / "turn_check.csv", index=False, float_format="%.4f")
    lib.log_trial(
        [
            {
                "idea": "pf_turn_check",
                "variant": r["form"],
                "book": r["set"],
                "period": "dev",
                "figure": f"gain {r['gain']:.2f} pts t {r['t']:.2f}, mdd {r['mdd']:.2f}",
            }
            for r in rows
        ]
    )
    print(d.round(3).to_string(index=False))


if __name__ == "__main__":
    main()
