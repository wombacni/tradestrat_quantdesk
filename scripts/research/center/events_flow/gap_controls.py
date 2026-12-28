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


def market(x: pd.DataFrame, rule: str | None = None) -> pd.DataFrame:
    """Eligible stocks of the table with day numbers, gaps and the flag `ok` of the four repairs."""
    g.guard(x.label)
    if "base" not in x:
        x = x.assign(base=od.base_price(x))
    x = ld.prepare(x[od.eligible(x)].reset_index(drop=True))
    bad = pr.repairs(x, rule)
    left, counts = np.ones(len(x), bool), {}
    for name, b in bad.items():
        counts[name] = int((left & b).sum())
        left &= ~b
    x["ok"] = left
    x.attrs["repairs"] = counts
    return x


def test(x: pd.DataFrame, seen: str = "927", rule: str | None = None, orders: pd.DataFrame | None = None) -> dict:
    """Orders, fills, lead. Returns the pieces everything else is computed from; `cases` = repaired, `every` = without repairs."""
    if "ok" not in x:
        x = market(x, rule)
    o = fl.index_orders(od.orders(x, seen) if orders is None else orders, x)
    wanted = np.zeros(len(x), bool)
    wanted[o.xi.to_numpy(int)] = True
    ok = x.ok.to_numpy(bool)
    gaps = ld.list_gap(x)
    clean = ld.yardstick(x, wanted, ok if g.BLD["prints"]["repair_like_stocks"] else None)
    every = ld.lead(fl.cases(o, x), ld.yardstick(x, wanted), gaps)
    c = ld.lead(fl.cases(o[ok[o.xi.to_numpy(int)]], x), clean, gaps)
    lost = int(c["lead"].isna().sum())
    c = c[c["lead"].notna()].reset_index(drop=True)
    return {"x": x, "days": pd.DatetimeIndex(x.attrs["days"]), "orders": o, "wanted": wanted, "yard": clean, "gaps": gaps, "cases": c, "every": every, "without yardstick": lost}


def cross_control(t: dict) -> dict:
    """The same orders on Nasdaq-100 names from May 2018, before any repair, at the official opening and at the independent cross.
    Only days on which both prices exist; like stocks and exit are the same in both runs, so the difference is the price alone."""
    x, n = t["x"], len(t["days"])
    has = (x.ndx.to_numpy(bool) & x.cross.notna() & x.open.notna() & (x.date >= pd.Timestamp(g.BLD["cross_from"]))).to_numpy()
    o = t["orders"][has[t["orders"].xi.to_numpy(int)]]
    raw = np.ones(len(x), bool)
    yard = ld.yardstick(x, t["wanted"], raw)
    r = {}
    for name, price in (("official", "open"), ("cross", "cross")):
        y = x if price == "open" else x.assign(o_min=570)
        c = ld.lead(fl.cases(o, y, price=price), yard, t["gaps"]) if len(o) else pd.DataFrame()
        r[name] = st.figure(st.days_of(c, "net", n)[0]) if len(c) else st.figure([])
        r[name]["cases"] = len(c)
    r["drop"] = r["official"]["mean"] - r["cross"]["mean"]
    r["false"] = bool(r["drop"] > g.CFG["false_prices"]["independent_price_most_drop_bp"])
    return r


def nyse_control(t: dict) -> dict:
    """NYSE cases by soundness (before the repairs) and, among the repaired ones, those whose print is the largest of the first 15 minutes."""
    n, r = len(t["days"]), {}
    e = t["every"]
    e = e[(e.lex.astype(str) == "NYSE").to_numpy() & e["lead"].notna().to_numpy()]
    s = pr.sound(e) if len(e) else np.array([], bool)
    c = t["cases"][(t["cases"].lex.astype(str) == "NYSE").to_numpy()]
    f = pr.firmest(c) if len(c) else np.array([], bool)
    for name, q in (("sound", e[s]), ("unsound", e[~s]), ("print is the largest", c[f]), ("the rest", c[~f]), ("all repaired", c)):
        r[name] = st.figure(st.days_of(q, "lead", n)[0]) | {"cases": len(q)}
    inside, whole = r["print is the largest"]["mean"], r["all repaired"]["mean"]
    r["false"] = bool(inside <= 0 and (whole > 0 or not g.BLD["nyse_false_price_needs_positive_lead"]))
    return r


def soundness(t: dict) -> pd.DataFrame:
    """Check 3 of section 4: share of unsound prints among the order days, by exchange and list. Sizes only, no price."""
    x = t["x"].iloc[t["orders"].xi.to_numpy(int)]
    x = x[x.open.notna()]
    q = pd.DataFrame({"lex": x.lex.astype(str).to_numpy(), "grp": x.grp.to_numpy(), "unsound": ~pr.sound(x), "no bar in its minute": ~(x.own_vol > 0).to_numpy()})
    a = q.groupby(["lex", "grp"])[["unsound", "no bar in its minute"]].agg(["mean", "size"])
    a.columns = ["unsound", "order days", "no bar", "_"]
    b = q.groupby("lex")[["unsound", "no bar in its minute"]].agg(["mean", "size"])
    b.columns = a.columns
    b.index = pd.MultiIndex.from_tuples([(k, 0) for k in b.index], names=["lex", "grp"])
    return pd.concat([b, a]).drop(columns="_").reset_index()


def pessimistic(t: dict) -> pd.DataFrame:
    """Fill only if the official opening and the average price of the auction's minute are both better, at the worse of the two."""
    x = t["x"]
    o = t["orders"][x.ok.to_numpy()[t["orders"].xi.to_numpy(int)]]
    return ld.lead(fl.cases(o, x, pessimistic=True), t["yard"], t["gaps"])


def judge(t: dict) -> dict:
    """Main figures, account of 25,000 dollars, controls, conditions, verdict."""
    n, c = len(t["days"]), t["cases"]
    size = g.CFG["account"]["sizes_usd"][0]
    a = acc.run(c, t["days"], size)
    gain = float(a.account.iloc[-1] / size - 1)
    net, gross = st.days_of(c, "net", n), st.days_of(c, "lead", n)
    cost = st.days_of(c, "cost", n)
    legs = {name: {"net": st.figure(net[k]), "before cost": st.figure(gross[k]), "cost": float(np.nanmean(cost[k])), "cases": int(len(c) if k == 0 else (c.side == k).sum())}
            for name, k in (("both legs", 0), ("long", g.LONG), ("short", g.SHORT))}
    for name in ("long", "short"):
        legs[name]["word"] = st.leg_word(legs[name]["net"])
    cross, nyse = cross_control(t), nyse_control(t)
    cond = st.conditions(c, t["days"], gain)
    false = [w for w, k in (("Nasdaq-100 against the cross", cross), ("NYSE", nyse)) if k["false"]]
    both = legs["both legs"]
    return {"verdict": st.verdict(both["net"]["mean"], false, cond), "legs": legs, "conditions": cond, "cross": cross, "nyse": nyse,
            "net at twice the cost": both["net"]["mean"] - both["cost"], "survives twice the assumed cost": bool(both["net"]["mean"] - both["cost"] > 0),
            "cost at which the lead is zero, bp": both["before cost"]["mean"], "account": acc.describe(a), "account at twice the cost": acc.describe(a, "net_2x"),
            "break-even multiple of the cost, account": acc.break_even(a, c, t["days"], size), "repairs": t["x"].attrs.get("repairs", {}),
            "without yardstick": t["without yardstick"], "no exit": int(c.attrs.get("no_exit", 0)), "path": a}
