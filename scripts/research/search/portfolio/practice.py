# ruff: noqa: E501
"""What running the books means: sessions with orders, orders a month, whole shares against account size, and the
owner's measure (return at least holding, largest loss at most two thirds) with a paired block bootstrap.
Development data only."""

import combine
import lib
import numpy as np
import pandas as pd
import yaml

R = lib.STORE / "nl_results"


def held(name):
    if name in ("ndx5", "sp5"):
        d = pd.read_parquet(
            R / f"reruns_wave1/mom_rot_{'ndx100' if name == 'ndx5' else 'sp500'}_d1/C_held.parquet"
        )
        return d.loc[:"2021-12-31"].fillna(0)
    if name == "rb_core":
        d = pd.read_parquet(R / "rb_core/dev_weights.parquet")
        d = d[
            (d["book"] == "rule")
            & (d["kind"] == d["kind"].iloc[0])
            & (d["cell"] == d["cell"].iloc[0])
        ]
        return d.set_index("date")[["SPY", "IEF", "GLD", "DBC"]].loc["2008":"2018-12-31"]
    return pd.read_parquet(R / "xa_trend/shares_dev_held.parquet").loc[:"2018-12-31"].fillna(0)


def raw_price(sym):
    p = lib.STORE / "daily" / f"{sym.split('.')[0]}.parquet"
    if not p.exists():
        return None
    c = pd.read_parquet(p, columns=["close_raw"])["close_raw"]
    return c[c.index <= lib.HARD_DEFAULT]


def trading(name):
    w = held(name)
    on = w > 1e-9
    a = (on != on.shift(1)).iloc[1:].sum(axis=1)
    months = w.index.to_period("M").nunique()
    me = w[w.index.to_period("M") != pd.Series(w.index.to_period("M")).shift(-1).to_numpy()]
    px = {s: raw_price(s) for s in w.columns if on[s].any()}
    out = {}
    for cap in (5e3, 10e3, 25e3, 50e3, 100e3):
        lost = []
        for t, row in me.iterrows():
            tot, miss = 0.0, 0.0
            for s, x in row[row > 1e-9].items():
                if px[s] is None or t not in px[s].index:
                    continue
                p = px[s].loc[t]
                tot += x
                miss += x - np.floor(x * cap / p) * p / cap
            if tot > 0:
                lost.append(miss / tot)
        out[f"{cap / 1e3:.0f}k"] = np.mean(lost)
    return {
        "record": name,
        "names": on.sum(axis=1).mean(),
        "names in or out a month": a.sum() / months,
        "orders a month at most": on.sum(axis=1).mean() + a.sum() / months / 2,
        **{f"cash left by rounding {k}": v for k, v in out.items()},
    }


def owner(r, b, rf, n=2000, block=63, seed=0):
    """Share of paired resamples (blocks of about a quarter) in which the book meets the owner's measure against b."""
    rng, T = np.random.default_rng(seed), len(r)
    x, y = r.to_numpy(), b.to_numpy()
    hit, ret, loss = 0, 0, 0
    for _ in range(n):
        new = rng.random(T) < 1 / block
        new[0] = True
        start = np.where(new, rng.integers(0, T, T), 0)
        last = np.maximum.accumulate(np.where(new, np.arange(T), 0))
        i = (start[last] + np.arange(T) - last) % T
        a, c = lib.cagr(x[i]) >= lib.cagr(y[i]), lib.max_dd(x[i]) >= lib.max_dd(y[i]) * 2 / 3
        hit, ret, loss = hit + (a and c), ret + a, loss + c
    return {
        "cagr": lib.cagr(x),
        "hold cagr": lib.cagr(y),
        "mdd": lib.max_dd(x),
        "hold mdd": lib.max_dd(y),
        "p both": hit / n,
        "p return": ret / n,
        "p loss": loss / n,
    }


def main():
    pd.set_option("display.width", 220)
    t = pd.DataFrame([trading(n) for n in ("ndx5", "sp5", "rb_core", "xa_trend")])
    print(t.round(3).to_string(index=False))
    e = (
        pd.read_csv(R / "index_reversal_live/dev_daily.csv", parse_dates=["date"])
        .set_index("date")
        .loc[:"2021-12-31"]
    )
    ch = e["1540_exposure"].diff().abs() > 1e-9
    print(
        "reversal: sessions with an order a year",
        round(ch.mean() * 252, 1),
        "mean exposure",
        round(e["1540_exposure"].mean(), 2),
    )
    cfg = yaml.safe_load((lib.HERE / "books.yaml").read_text())
    rows = []
    for name in ("two_part", "two_part_filter", "five_equal", "four_equal", "core_rebuilt_eq"):
        one = cfg["books"][name]
        r, _, _, _, rf = combine.build(one, one.get("window", cfg["window"]))
        B = combine.bench(r.index)
        a = one.get("report_from", ["2008-03-03"])[0]
        r, rf = r.loc[a:], rf.loc[a:]
        k, s = combine.scaled(r, rf, B["SPY"].loc[a:].std() * 252**0.5)
        k15 = lib.blend(r, rf, 1.5)
        for lab, x in (("1.0", r), ("1.5", k15), (f"SPY volatility ({k:.2f})", s)):
            for b in ("SPY", "QQQ"):
                rows.append(
                    {"book": name, "from": a, "exposure": lab, "against": b, **owner(x, B[b].loc[a:], rf)}
                )
    d = pd.DataFrame(rows)
    print(d.round(3).to_string(index=False))
    t.to_csv(lib.HERE / "practice_trading.csv", index=False, float_format="%.4f")
    d.to_csv(lib.HERE / "practice_owner.csv", index=False, float_format="%.4f")
    lib.log_trial(
        [
            {
                "idea": "pf_owner_measure",
                "variant": f"{x['book']} at {x['exposure']}",
                "book": x["against"],
                "period": x["from"],
                "figure": f"p both {x['p both']:.2f}",
            }
            for x in rows
        ]
    )


if __name__ == "__main__":
    main()
