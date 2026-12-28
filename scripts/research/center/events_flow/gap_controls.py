# ruff: noqa: E501
"""Part 7: the whole test on one market table, and the controls against false prices (section 4 of the plan)."""

import gap_account as acc
import gap_common as g
import gap_fills as fl
import gap_lead as ld
import gap_orders as od
import gap_prints as pr
import gap_stats as st
import numpy as np
import pandas as pd


def market(x: pd.DataFrame) -> pd.DataFrame:
    """Eligible stocks of the table with day numbers, gaps and the flag `ok` of the four repairs."""
    g.guard(x.label)
    if "base" not in x:
        x = x.assign(base=od.base_price(x))
    calendar = [str(d.date()) for d in pd.DatetimeIndex(sorted(x.date.unique()))]           # early closes too: days on which the account rests
    x = ld.prepare(x[od.eligible(x)].reset_index(drop=True))
    bad = pr.repairs(x)
    left, counts = np.ones(len(x), bool), {}
    for name, b in bad.items():
        counts[name] = int((left & b).sum())
        left &= ~b
    x["ok"] = left
    x.attrs["repairs"], x.attrs["calendar"] = counts, calendar
    x.attrs["not applied"] = {"no usual size": int((x.open.notna() & x.usual.isna()).sum()), "no bar at the print": int((x.open.notna() & x.lo2.isna()).sum())}
    return x


def test(x: pd.DataFrame, seen: str = "927", orders: pd.DataFrame | None = None) -> dict:
    """Orders, fills, lead. Returns the pieces everything else is computed from; `cases` = repaired, `every` = without repairs."""
    if "ok" not in x:
        x = market(x)
    o = fl.index_orders(od.orders(x, seen) if orders is None else orders, x)
    wanted = np.zeros(len(x), bool)
    wanted[o.xi.to_numpy(int)] = True
    ok = x.ok.to_numpy(bool)
    gaps = ld.list_gap(x)
    no_like = wanted | od.too_far(x, seen)
    clean = ld.yardstick(x, no_like, ok if g.BLD["prints"]["repair_like_stocks"] else None)
    every = ld.lead(fl.cases(o, x), ld.yardstick(x, no_like), gaps)
    c = ld.lead(fl.cases(o[ok[o.xi.to_numpy(int)]], x), clean, gaps)
    lost = int(c["lead"].isna().sum())
    c = c[c["lead"].notna()].reset_index(drop=True)
    return {"x": x, "days": pd.DatetimeIndex(x.attrs["days"]), "calendar": pd.DatetimeIndex(x.attrs["calendar"]), "orders": o, "no_like": no_like, "yard": clean, "gaps": gaps, "cases": c, "every": every, "without yardstick": lost}


def cross_control(t: dict) -> dict:
    """The same orders on Nasdaq-100 names from May 2018, before any repair, at the official opening and at the independent cross.
    Only days on which both prices exist; like stocks and exit are the same in both runs, so the difference is the price alone."""
    x, n = t["x"], len(t["days"])
    has = (x.ndx.to_numpy(bool) & x.cross.notna() & x.open.notna() & (x.date >= pd.Timestamp(g.BLD["cross_from"]))).to_numpy()
    o = t["orders"][has[t["orders"].xi.to_numpy(int)]]
    raw = np.ones(len(x), bool)
    yard = ld.yardstick(x, t["no_like"], raw)
    r = {}
    for name, price in (("official", "open"), ("cross", "cross")):
        y = x if price == "open" else x.assign(o_min=570)
        c = ld.lead(fl.cases(o, y, price=price), yard, t["gaps"]) if len(o) else pd.DataFrame()
        r[name] = st.figure(st.days_of(c, "net", n)[0]) if len(c) else st.figure([])
        r[name]["cases"] = len(c)
    r["drop"] = r["official"]["mean"] - r["cross"]["mean"]
    r["false"] = bool(r["drop"] > g.CFG["false_prices"]["independent_price_most_drop_bp"])
    return r


def nyse_shown(t: dict) -> dict:
    """No independent price exists for the NYSE. Shown, never a verdict: its lead before cost before and from November 2020 (since then the exchange's
    own official open equals the print), and days on which more is traded later beside the rest."""
    n, c = len(t["days"]), t["cases"]
    d, ny, later = t["days"][c.di.to_numpy(int)], (c.lex.astype(str) == "NYSE").to_numpy(), pr.later_volume(c)
    new = d >= pd.Timestamp(g.BLD["nyse_label_from"])
    return {k: st.figure(st.days_of(c[m], "lead", n)[0]) | {"cases": int(m.sum())} for k, m in (("before November 2020", ny & ~new), ("from November 2020", ny & new),
            ("more traded later", ny & later), ("the rest", ny & ~later))}


def soundness(t: dict) -> pd.DataFrame:
    """Order days by exchange, list and year: prints under a quarter of the usual one (repair i), prints without a usual size, and, as a description,
    days on which more is traded later. Sizes and minutes only, no price."""
    x = t["x"].iloc[t["orders"].xi.to_numpy(int)]
    q = pd.DataFrame({"lex": x.lex.astype(str).to_numpy(), "grp": x.grp.to_numpy(), "year": x.date.dt.year.to_numpy(), "opened": x.open.notna().to_numpy()})
    q["small"], q["later"], q["unknown"] = q.opened & pr.small(x), q.opened & pr.later_volume(x), q.opened & x.usual.isna().to_numpy()
    out = []
    for name, by in (("exchange", ["lex"]), ("exchange and year", ["lex", "year"]), ("exchange and list", ["lex", "grp"])):
        a = q.groupby(by).agg(**{"order days": ("opened", "size"), "opened": ("opened", "sum"), "print under a quarter of the usual": ("small", "sum"),
                                 "no usual size": ("unknown", "sum"), "more traded later": ("later", "sum")}).reset_index()
        for c in ("print under a quarter of the usual", "more traded later"):
            a[f"{c}, %"] = (100 * a[c] / a.opened.where(a.opened > 0)).round(3)
        out.append(a.assign(by=name))
    return pd.concat(out, ignore_index=True)


def pessimistic(t: dict) -> pd.DataFrame:
    """Fill only if the official opening and the average price of the auction's minute are both better, at the worse of the two."""
    x = t["x"]
    o = t["orders"][x.ok.to_numpy()[t["orders"].xi.to_numpy(int)]]
    return ld.lead(fl.cases(o, x, pessimistic=True), t["yard"], t["gaps"])


def judge(t: dict) -> dict:
    """Main figures, account of 25,000 dollars, controls, conditions, verdict."""
    n, c = len(t["days"]), t["cases"]
    size = g.CFG["account"]["sizes_usd"][0]
    a = acc.on_calendar(acc.run(c, t["days"], size), t["calendar"], size)
    gain = float(a.account.iloc[-1] / size - 1)
    net, gross = st.days_of(c, "net", n), st.days_of(c, "lead", n)
    cost = st.days_of(c, "cost", n)
    legs = {name: {"net": st.figure(net[k]), "before cost": st.figure(gross[k]), "cost": float(np.nanmean(cost[k])), "cases": int(len(c) if k == 0 else (c.side == k).sum())}
            for name, k in (("both legs", 0), ("long", g.LONG), ("short", g.SHORT))}
    for name in ("long", "short"):
        legs[name]["word"] = st.leg_word(legs[name]["net"])
    cross = cross_control(t)
    cond = st.conditions(c, t["days"], gain)
    false = ["Nasdaq-100 against the cross"] if cross["false"] else []
    both = legs["both legs"]
    return {"verdict": st.verdict(both["net"]["mean"], false, cond), "legs": legs, "conditions": cond, "cross": cross, "NYSE, shown": nyse_shown(t), "lead without days on which more is traded later": st.mean(c, "lead", n, ~pr.later_volume(c)),
            "net at twice the cost": both["net"]["mean"] - both["cost"], "survives twice the assumed cost": bool(both["net"]["mean"] - both["cost"] > 0),
            "cost at which the lead is zero, bp": both["before cost"]["mean"], "account": acc.describe(a), "account at twice the cost": acc.describe(a, "net_2x"),
            "break-even multiple of the cost, account": acc.break_even(a, c, t["days"], size), "repairs": t["x"].attrs.get("repairs", {}), "repairs that could not be applied": t["x"].attrs.get("not applied", {}),
            "without yardstick": t["without yardstick"], "no exit": int(c.attrs.get("no_exit", 0)), "path": a}
