# ruff: noqa: E501
"""The screen `ef_results_fall_short`: ladder, filled against unfilled, everything the plan shows, account, hurdle. One run, one form.

Needs `cases.parquet` (fall_step0.py) and `yard.parquet` (fall_yard.py). Writes case table and tables to the store, one row a look to trials.csv.
Unclear steps of the plan and the reading taken (the harder one each time) stand in the note `events_flow-r01_fall_result.md`.
"""

import fall_common as f
import numpy as np
import pandas as pd

S, H, COST = f.CFG["shown"], f.CFG["hurdle"], f.CFG["cost_bp"]
BP = 1e4


def simulate(c: pd.DataFrame) -> pd.DataFrame:
    out = []
    for t, g in c.groupby("t"):
        b = f.minutes(t, g.date, ("open", "high", "low", "close", "volume", "vwap"))
        try:
            close = f.official(t).reindex(pd.DatetimeIndex(g.date))
        except FileNotFoundError:
            close = pd.Series(np.nan, index=pd.DatetimeIndex(g.date))
        for i, d in g.date.items():
            x = b[b.date == d]
            px, src = close[d], "daily"
            if not np.isfinite(px):
                px, src = f.auction_bar(x), "auction bar"
            r = f.play(x, px)
            assert not r["late"] and np.isfinite(r["exit"]), "a halt over the close: read the later days first"
            reg = x[(x.m >= 0) & (x.m < 390)]
            r |= {"i": i, "src": src, "last_bar": reg.close.iloc[-1], "ten_bar": bool((x.m == f.CFG["order"]["bar"]).any())}
            r["b_in"], r["c_in"] = f.open_at(reg, f.CFG["ladder"]["seen_bar"]), f.open_at(reg, f.CFG["ladder"]["open_bar"])
            out.append(r)
    return c.join(pd.DataFrame(out).set_index("i"))


def others(c, y, k, last=False):
    """Mean short return, bp, of all other stocks of the same list and day from the open of minute k (one per case) to the close; and of SPY."""
    e = y["last"] if last else y.close
    o, spy = pd.Series(np.nan, c.index), pd.Series(np.nan, c.index)
    for m in sorted(set(k.dropna().astype(int))):
        r = ((1 - e / y[f"o{m}"]) * BP).rename("r")
        z = y[["date", "t", "grp"]].assign(r=r).dropna(subset=["r"])
        g = z[z.grp.notna()].groupby(["date", "grp"]).r.agg(["sum", "count"])
        own = z.set_index(["date", "t"]).r
        q = c.index[k == m]
        a = g.reindex(pd.MultiIndex.from_arrays([c.date[q], c.grp[q].astype(float)]))
        me = own.reindex(pd.MultiIndex.from_arrays([c.date[q], c.t[q]])).to_numpy()
        o[q] = (a["sum"].to_numpy() - np.nan_to_num(me)) / (a["count"].to_numpy() - np.isfinite(me))
        spy[q] = own.reindex(pd.MultiIndex.from_arrays([c.date[q], ["SPY"] * len(q)])).to_numpy()
    return o, spy


def line(x, date, w=1):
    m, se = f.ct(x, date)
    return f"{m:.1f} (error {se:.1f}, t {m / se:.1f})" if np.isfinite(se) and se > 0 else f"{m:.1f}"


def show(name, value, purpose="shown always", log=True, note=""):
    print(f"{name}: {value}")
    if log:
        f.log(name, purpose, str(value), note)


def bootstrap(r):
    b = f.CFG["bootstrap"]
    rng = np.random.default_rng(b["seed"])
    n, p, x = len(r), 1 / b["mean_block_days"], np.asarray(r)
    s = []
    for _ in range(b["draws"]):
        new = rng.random(n) < p
        new[0] = True
        st = rng.integers(0, n, n)
        pos = np.arange(n)
        first = np.maximum.accumulate(np.where(new, pos, 0))
        z = x[(st[first] + pos - first) % n]
        s.append(z.mean() / z.std() * 252**0.5)
    return np.quantile(s, b["interval"])


def account(c, net, days):
    x = c[c.taken & c.filled]
    n = x.groupby("date").size().reindex(days, fill_value=0)
    d = (net[x.index] / BP).groupby(x.date).sum().reindex(days, fill_value=0) / f.CFG["account"]["places"]
    nav = (1 + d).cumprod()
    dd = (nav / np.maximum(nav.cummax(), 1) - 1).min()
    yr = len(d) / 252
    return d, {"a year %": round((nav.iloc[-1] ** (1 / yr) - 1) * 100, 2), "largest loss %": round(dd * 100, 1), "volatility %": round(d.std() * 252**0.5 * 100, 1),
               "Sharpe": round(d.mean() / d.std() * 252**0.5, 2), "worst day %": round(d.min() * 100, 2), "worst case, % of the position": round(net[x.index].min() / 100, 1),
               "days without a position %": round((n == 0).mean() * 100, 1), "positions": len(x), "positions a year": round(len(x) / yr), "turned a year (one way)": round(len(x) / yr / f.CFG["account"]["places"], 1),
               "by year %": {int(k): round(((1 + v).prod() - 1) * 100, 1) for k, v in d.groupby(d.index.year)}}


def main():
    c = simulate(pd.read_parquet(f.OUT / "cases.parquet"))
    assert len(c) == f.CFG["step0"]["cases"] and c.date.max() <= f.END
    y = pd.read_parquet(f.OUT / "yard.parquet")
    c["taken"] = f.choose(c)
    date, filled = c.date, c.filled
    c["a"], c["b"], c["c"] = c.seen, (1 - c.exit / c.b_in) * BP, (1 - c.exit / c.c_in) * BP
    c["fall"] = c.ret * BP                                   # from the limit to the close, filled or not
    c["d"] = c.fall.where(filled, 0.0)
    net = {k: c[k] - COST[0] for k in "abc"} | {"d": c.d - COST[0] * filled}
    net2 = {k: c[k] - COST[1] for k in "abc"} | {"d": c.d - COST[1] * filled}
    print("minute bars raw against the old table: largest gap of entry (b) in bp", round(float(((c.b_in / c.b_in * (c.last_bar / c.b_in) / (c.close / c.F1_1000)) - 1).abs().max() * BP), 2))
    show("closes not in the daily store, taken from the auction bar", int((c.src != "daily").sum()), "data")
    show("no trade in the 10:00 minute / no order / halt over the close", f"{int((~c.ten_bar).sum())} / {int(c.limit.isna().sum())} / {int(c.late.sum())}", "data")
    diff = c[(c.exit / c.last_bar - 1).abs() > f.CFG["exit"]["differ"]]
    diff[["date", "t", "filled", "last_bar", "exit", "src", "limit"]].to_csv(f.OUT / "exits_differ.csv", index=False)
    show("exits differ by over 1%", f"{len(diff)}, of them filled {int(diff.filled.sum())}", "data", note="names in the store: exits_differ.csv")

    print("\n== ladder, bp a signal, 525 signals")
    k = {"a": pd.Series(31, c.index), "b": pd.Series(31, c.index), "c": pd.Series(32, c.index), "d": c.k}
    names = {"a": "(a) seen form", "b": "(b) exit in the closing auction", "c": "(c) sold at the open of 10:02 without the rule", "d": "(d) the plan"}
    for v in "abcd":
        o, s = others(c, y, k[v], last=v == "a")
        c["others_" + v], c["spy_" + v] = o, s
        oo, ss = (o.fillna(0), s.fillna(0)) if v == "d" else (o, s)
        show(names[v], f"before cost {line(c[v], date)}; after 7 bp {line(net[v], date)}; after 14 bp {net2[v].mean():.1f}; same minutes: others {oo.mean():.1f}, SPY {ss.mean():.1f}; lead over others {line(c[v] - oo, date)}, over SPY {line(c[v] - ss, date)}", "ladder")
    show("price of waiting, (c) less (d), before cost", line(c.c - c.d, date), "ladder")

    print("\n== filled against not filled, from the limit to the close, before cost")
    for n, q in (("filled", filled), ("not filled", ~filled)):
        show(n, f"{int(q.sum())} ({q.mean() * 100:.0f}%), {line(c.fall[q], date[q])}, median {c.fall[q].median():.0f}; at 10:02 without the rule {c.c[q].mean():.1f}")
    show("a filled case after 7 bp", line(net["d"][filled], date[filled]))
    w = (c.k - f.CFG["order"]["live"][0])[filled]
    show("time to fill: share by bar 10:02, 10:03, ... 10:11, %", (w.value_counts(normalize=True).sort_index() * 100).round(0).astype(int).tolist(), note=f"median bar {w.median():.0f} after 10:02")
    show("highest price between fill and close: share that went 10, 20, 30% against", [f"{(c.top[filled] >= a).mean() * 100:.1f}% ({int((c.top[filled] >= a).sum())})" for a in S["against"]], note=f"largest {c.top.max() * 100:.0f}%")

    print("\n== the plan by part, bp a signal after 7 bp (before cost)")
    d = net["d"]
    part = lambda q: f"{int(q.sum())} signals, filled {filled[q].mean() * 100:.0f}%, {line(d[q], date[q])} ({c.d[q].mean():.1f})"  # noqa: E731
    for yv in sorted(date.dt.year.unique()):
        show(f"year {yv}", part(date.dt.year == yv))
    show("without 2020", part(date.dt.year != S["without_year"]))
    by = d.groupby(date).sum().sort_values()
    best = by.index[-S["best_days"]:]
    show("without the ten best days", part(~date.isin(best)))
    for g, n in ((1, "S&P 500 or Nasdaq-100"), (2, "S&P 400"), (3, "S&P 600")):
        show(f"list {n}", part(c.grp == g))
    e = S["easy"]
    easy = (c.grp.isin(e["lists"]) | (c.dv20 >= e["turnover"])) & (c.rawprev >= e["price"])
    assert easy.sum() == S["easy_count"]
    show("stand-in for easy borrowing (unproven)", part(easy))
    ov = c.over & filled
    show("bar 10:02 opens above the limit", f"{int(c.over.sum())} signals, {int(ov.sum())} filled, {line(d[ov], date[ov])} a filled case after 7 bp")
    show("without them (they count as not filled)", line(d.where(~c.over, 0.0), date), note=f"dropped from the count instead: {d[~c.over].mean():.1f}")
    hi = c.k_higher.notna()
    show("fill only 10 bp above the limit", f"filled {hi.mean() * 100:.0f}%, {line(((c.fall - COST[0]).where(hi, 0.0)), date)}", note="same limit, stricter proof of the fill")
    dm = d.groupby(date).mean()
    show("each day counts once", f"{dm.mean():.1f} (error {dm.std() / len(dm)**0.5:.1f}), {len(dm)} days")
    show("after 14 bp", line(net2["d"], date))

    print("\n== account, five places of a fifth, no interest on idle money")
    days = pd.DatetimeIndex(pd.read_csv(f.OLD / "days.csv", parse_dates=["date"]).date)
    assert days.max() <= f.END
    show("signals over five a day, left out", int((~c.taken).sum()), "account")
    daily, a = account(c, d, days)
    lo, hi_ = bootstrap(daily)
    show("account after 7 bp", a | {"Sharpe 5% to 95%": [round(lo, 2), round(hi_, 2)]}, "account")
    daily2, a2 = account(c, net2["d"], days)
    show("account after 14 bp", a2, "account")
    pd.DataFrame({"net": daily, "net_double_cost": daily2}).to_csv(f.OUT / "account_daily.csv")

    print("\n== hurdle: all of it")
    rows = [("a signal after 7 bp", d.mean(), ">=", H["signal_net"]), ("each day once", dm.mean(), ">=", H["day_net"]), ("without the ten best days", d[~date.isin(best)].mean(), ">", H["without_best_days"]),
            ("stand-in for easy borrowing", d[easy].mean(), ">=", H["easy_net"]), ("account, % a year", a["a year %"], ">=", H["account_year"]), ("account, largest loss %", -a["largest loss %"], "<=", H["account_loss"])]
    t = pd.DataFrame([(n, round(v, 1), f"{op} {h}", "met" if {">=": v >= h, ">": v > h, "<=": v <= h}[op] else "not met") for n, v, op, h in rows], columns=["condition", "figure", "asked", "result"])
    print(t.to_string(index=False))
    t.to_csv(f.OUT / "hurdle.csv", index=False)
    f.log("hurdle, six figures", "hurdle", "; ".join(f"{r.condition} {r.figure} ({r.asked}) {r.result}" for r in t.itertuples()))
    c.to_parquet(f.OUT / "result_cases.parquet")


if __name__ == "__main__":
    main()
