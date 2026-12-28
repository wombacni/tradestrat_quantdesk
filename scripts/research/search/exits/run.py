# ruff: noqa: E501
"""All rules of plan.yaml on all books and samples. python run.py -> results.csv, crashes.csv, trials.csv; daily paths stay in scratch."""

import engine as en
import numpy as np
import pandas as pd

P = en.PLAN
RULES = P["rules"]
BOOKS = {
    "N5": ("ndx", P["books"]["N5"]), "S5": ("sp", P["books"]["S5"]), "P20": ("sp", P["books"]["P20"]),
    "P20_400": ("s400", P["books"]["P20"]), "P20_600": ("s600", P["books"]["P20"]),
    "I5": (None, {"n": 5, "weights": "equal", "signal": [126, 21], "filter_index": "market"}),
}
START = {"N5": "2007-04-02", "S5": "2007-04-02", "P20": "2005-02-01", "P20_400": "2017-02-01", "P20_600": "2017-02-01", "I5": "1928-11-01"}
COST = {"P20_400": 15, "P20_600": 15, "I5": 10}
SAMPLES = {
    "clean": {b: ("2016-08-01" if b in ("N5", "S5", "M10") else "2017-02-01") for b in ("M10", "N5", "S5", "P20", "P20_400", "P20_600")},
    "old": {"M10": "2007-04-02", "N5": "2007-04-02", "S5": "2007-04-02", "P20": "2005-02-01"},
    "long": {"I5": "1928-11-01", "W": "1928-11-01"},
}
END = {"clean": "2021-12-31", "old": "2016-07-31", "long": "2021-12-31"}


def cash(days):
    return en.pf.tbill(days).to_numpy()


def panel(b):
    if b == "I5":
        x = en.pf.french("48_industry_portfolios_daily__vw_returns_daily").loc["1927-06-01":] / 1.0
        x = x.where(x > -0.99)
        return en.Panel(close=(1 + x.fillna(0)).cumprod().where(x.ffill().notna()))
    return en.Panel(BOOKS[b][0])


def move_ratio():
    p = en.Panel("sp")
    prev = np.vstack([p.c[:1], p.c[:-1]])
    tr = np.fmax(p.high, prev) - np.fmin(p.low, prev)
    ok = p.member & np.isfinite(tr) & np.isfinite(prev)
    return float((tr / p.c)[ok].mean() / np.abs(p.c / prev - 1)[ok].mean())


def paths():
    """{(book, rule, fill): frame} and whipsaws."""
    en.ATR_OF_MOVE = move_ratio()
    print("true range per absolute move, S&P 500 members:", round(en.ATR_OF_MOVE, 3), flush=True)
    out, saw = {}, []
    for b in BOOKS:
        p, spec = panel(b), BOOKS[b][1]
        s, rf, bps = p.score(*spec["signal"]), cash(p.days), COST.get(b, 5)
        jobs = [("plain", None, "next_close", False), ("weekly", None, "next_close", True)]
        jobs += [(k, r, "next_close", False) for k, r in RULES.items() if r["kind"] != "book"]
        if b != "I5":
            jobs += [(k, RULES[k], f, False) for k in ("a1", "a2", "a3") for f in ("order", "stop_price")]
        for name, rule, fill, weekly in jobs:
            d, ex, buys = en.simulate(p, spec, s, rf, START[b], rule, fill, bps, weekly)
            d["cost"] = d["turn"] * bps / 1e4
            out[b, name, fill] = d
            if rule:
                for smp, own in SAMPLES.items():
                    if b in own:
                        saw.append({"sample": smp, "book": b, "rule": name, "fill": fill, **en.whipsaw(p, ex, buys, own[b], END[smp])})
        print(b, "done", flush=True)
    for key in [k for k in out if k[0] == "N5"]:
        a, c = out[key], out[("S5", *key[1:])]
        out[("M10", *key[1:])] = (a + c.reindex(a.index)) / 2
    w = en.pf.french("10_portfolios_prior_12_2_daily__vw_returns_daily")["Hi PRIOR"].loc["1928-11-01":]
    out["W", "plain", "next_close"] = pd.DataFrame({"net": w, "gross": w, "held": 1.0, "turn": 0.0, "cost": 0.0})
    for b in ("N5", "S5", "M10", "P20", "P20_400", "P20_600", "I5", "W"):
        for k, r in RULES.items():
            if r["kind"] == "book":
                x = out[b, "plain", "next_close"]
                e = en.book_rule(x["net"], r)
                out[b, k, "next_close"] = overlay(x, e, COST.get(b, 10 if b == "W" else 5))
    pd.to_pickle(out, en.OUT / "paths.pkl")
    return out, pd.DataFrame(saw)


def overlay(x, e, bps):
    rf = pd.Series(cash(x.index), x.index)
    move = e.diff().abs().fillna(0) * x["held"]
    c = move * bps / 1e4
    return pd.DataFrame({"net": e * x["net"] + (1 - e) * rf - c, "gross": e * x["gross"] + (1 - e) * rf, "held": e * x["held"], "turn": e * x["turn"] + move, "cost": e * x["cost"] + c})


def gate(b, ix):
    if b in ("I5", "W"):
        m = en.pf.market()["mkt"]
        return en.turning_point(m).reindex(ix).ffill().fillna(1.0)
    q, s = (en.turning_point(en.pf.fund(k)).reindex(ix).ffill().fillna(1.0) for k in ("QQQ", "SPY"))
    return {"N5": q, "M10": None}.get(b, s) if b != "M10" else (q, s)


def gated(out, b, name, fill):
    if b == "M10":
        x, y = (gated(out, z, name, fill) for z in ("N5", "S5"))
        return (x + y.reindex(x.index)) / 2
    if name.startswith("f"):
        # the book rule watches the plain book; both shares are applied to it
        x = out[b, "plain", "next_close"]
        return overlay(x, en.book_rule(x["net"], RULES[name]) * gate(b, x.index), COST.get(b, 10 if b == "W" else 5))
    x = out[b, name, fill]
    return overlay(x, gate(b, x.index), COST.get(b, 5))


def figures(x, base, rf, half):
    k, same = en.share(x, base, rf)
    a, p, s = (en.monthly(z) for z in (x["net"], base["net"], same))
    yrs = len(x) / 252
    g, gp = en.boot(a - s), en.boot(a - p)
    h1, h2 = ((a - s)[(a.index < pd.Period(half, "M")) == f].mean() * 1200 for f in (True, False))
    dbl = en.monthly(x["net"] - x["cost"])
    sd = en.monthly(k * (base["net"] - base["cost"]) + (1 - k) * rf)
    return {
        "ret": en.pf.cagr(x["net"]), "vol": x["net"].std() * 252**0.5, "sharpe": en.pf.sharpe(x["net"], rf), "loss": en.pf.max_dd(x["net"]), "worst_month": a.min(),
        "invested": x["held"].mean(), "turnover": x["turn"].sum() / 2 / yrs, "cost": x["cost"].sum() / yrs, "same_ret": en.pf.cagr(same), "same_loss": en.pf.max_dd(same), "same_sharpe": en.pf.sharpe(same, rf),
        "same_worst_month": s.min(), "gain": g["gain"], "lo": g["lo"], "hi": g["hi"], "t": g["t"], "half1": h1, "half2": h2, "vs_plain": gp["gain"], "vp_lo": gp["lo"], "vp_hi": gp["hi"], "gain_double_cost": (dbl - sd).mean() * 1200,
    }


def main():
    out, saw = paths()
    rows, crash = [], []
    for smp, books in SAMPLES.items():
        for b, a in books.items():
            z = END[smp]
            for flt in (False, True):
                def get(name, fill, b=b, flt=flt):
                    return gated(out, b, name, fill) if flt else out[b, name, fill]
                base = get("plain", "next_close").loc[a:z]
                rf = pd.Series(cash(base.index), base.index)
                keys = [k[1:] for k in out if k[0] == b and (not flt or k[2] == "next_close")]
                for name, fill in keys:
                    x = get(name, fill).loc[a:z]
                    rows.append({"sample": smp, "book": b, "filter": flt, "rule": name, "fill": fill, **figures(x, base, rf, P["halves"][smp])})
                    if fill == "next_close":
                        for lo, hi, kind in P["crashes"]:
                            if pd.Timestamp(lo) >= pd.Timestamp(a) and pd.Timestamp(hi) <= pd.Timestamp(z):
                                crash.append({"sample": smp, "book": b, "filter": flt, "rule": name, "from": lo, "to": hi, "kind": kind, "ret": (1 + x["net"].loc[lo:hi]).prod() - 1, "invested": x["held"].loc[lo:hi].mean()})
    pair = saw[saw["book"].isin(["N5", "S5"])].fillna(0)
    pair = pair.assign(h=pair["back_higher"] * pair["bought_back"], q=pair["higher_21"] * pair["exits"]).groupby(["sample", "rule", "fill"], as_index=False)[["exits", "bought_back", "h", "q"]].sum()
    pair = pair.assign(book="M10", back_higher=pair["h"] / pair["bought_back"], higher_21=pair["q"] / pair["exits"]).drop(columns=["h", "q"])
    saw = pd.concat([saw, pair])
    d = pd.DataFrame(rows).merge(saw, how="left", on=["sample", "book", "rule", "fill"])
    d.to_csv(en.HERE / "results.csv", index=False, float_format="%.4f")
    pd.DataFrame(crash).to_csv(en.HERE / "crashes.csv", index=False, float_format="%.4f")
    en.log_trials([{"idea": f"ex_{r.rule[0] if r.rule not in ('plain', 'weekly') else r.rule}", "variant": f"{r.rule} fill {r.fill}{' + filter' if r.filter else ''}", "book": r.book, "period": f"{r.sample} {SAMPLES[r.sample][r.book]} {END[r.sample]}",
                    "figure": f"ret {r.ret:.3f}, loss {r.loss:.2f}, gain at same exposure {r.gain:.2f} ({r.lo:.1f} to {r.hi:.1f})"} for r in d.itertuples()])
    print(len(d), "rows")


if __name__ == "__main__":
    main()
