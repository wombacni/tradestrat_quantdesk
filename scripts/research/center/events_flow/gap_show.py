# ruff: noqa: E501, E731, B023
"""Part 8: everything of section 7 of the plan (shown always, chosen from never) as one table: a row a look."""

import gap_account as acc
import gap_common as g
import gap_controls as gc
import gap_fills as fl
import gap_lead as ld
import gap_orders as od
import gap_stats as st
import numpy as np
import pandas as pd

WEEK = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]


def row(group: str, name, c: pd.DataFrame, n: int, mask=None) -> dict:
    """Day means of one cut of the cases: lead before cost, net with error, twice the cost, each leg."""
    q = c if mask is None else c[np.asarray(mask, bool)]
    if not len(q):
        return {"group": group, "cut": str(name), "cases": 0, "days": 0}
    v = st.days_of(q, "net", n)
    f = st.figure(v[0])
    gross, cost = st.mean(q, "lead", n), st.mean(q, "cost", n)
    return {"group": group, "cut": str(name), "cases": len(q), "days": f["days"], "before cost": gross, "net": f["mean"], "error": f["error"], "t": f["t"], "at twice the cost": f["mean"] - cost,
            "long, net": float(np.nanmean(v[g.LONG])) if np.isfinite(v[g.LONG]).any() else np.nan, "short, net": float(np.nanmean(v[g.SHORT])) if np.isfinite(v[g.SHORT]).any() else np.nan,
            "to the second minute": st.mean(q, "first_part", n), "from there to the close": st.mean(q, "rest", n), "without like stocks, before cost": st.mean(q, "raw", n)}


def section7(t: dict) -> pd.DataFrame:
    c, n, days, x = t["cases"], len(t["days"]), t["days"], t["x"]
    d = days[c.di.to_numpy(int)]
    lex, s = c.lex.astype(str).to_numpy(), c.side.to_numpy()
    R = [row("main", "repaired cases", c, n), row("main", "without repairs", t["every"][t["every"]["lead"].notna()], n)]
    add = lambda grp, name, mask, cc=c: R.append(row(grp, name, cc, n, mask))
    for y in sorted(set(days.year)):
        add("year", y, d.year == y)
    add("days", "without 2020", d.year != 2020)
    add("days", "without the ten best days", ~np.isin(c.di, st.best_days(c, n)))
    add("days", "March 2020 alone", (d.year == 2020) & (d.month == 3))
    add("days", "without days on which the list gaps", ~c.whole)
    add("days", "days on which the list gaps", c.whole)
    for k, r in enumerate(g.RUNGS):
        add("limit, ATR", r, c.rung == k)
    for k, name in g.LISTS.items():
        add("list", name, c.grp == k)
    for e in sorted(set(lex)):
        add("listing exchange", e, lex == e)
    for k, name in enumerate(WEEK):
        add("weekday", name, d.dayofweek == k)
    add("filing", "results filed after 9:20 of the day", c.res_late)
    add("filing", "no results that day", ~c.res_late)
    add("filing", "another 8-K since the last close", c.other_8k)
    add("filing", "no filing", ~c.other_8k & ~c.res_late)
    lo = 0
    for hi in [*g.BLD["pre_age_minutes"], np.inf]:
        add("age of the last pre-market trade, minutes", f"{lo} to {hi}", (c.age >= lo) & (c.age < hi) if lo else c.age < hi)
        lo = hi
    whole = x.assign(cc=(x.close / x.base - 1) / x.atr)
    moved = np.abs(ld.list_gap(whole, "cc"))[ld.key(c.di, c.grp)] > g.BLD["list_moved_atr"]
    add("move of the list, last close to close", "over one ATR", moved)
    add("move of the list, last close to close", "ordinary days", ~moved)
    legs = np.zeros((n, 2), bool)
    legs[c.di.to_numpy(int), (s < 0).astype(int)] = True
    both = legs.all(1)[c.di.to_numpy(int)]
    add("legs", "both filled that day", both)
    add("legs", "one leg alone", ~both)
    b = g.BLD
    add("borrowing", f"S&P 500, Nasdaq-100 and 400 from {b['price_shown_from']} dollars", (c.grp <= 2) & (c.base >= b["price_shown_from"]))
    share = g.CFG["costs"]["place_usd_of_the_claim"] / (c.o_size * c.px)
    add("size", "place at most 5% of the opening volume", ~(share > b["opening_share"]))
    add("size", "sent with ten places a side", c.sent)
    add("late opening", "opened after 9:30", c.o_min > 570)
    add("exit", "no closing auction that day", c.exit_late)
    last = (c.end_left <= g.BLD["last_sessions"]).to_numpy()
    for r in sorted(set(c.end_reason[last].astype(str))):
        add(f"last {g.BLD['last_sessions']} sessions of a company, by reason of the end", r, last & (c.end_reason.astype(str) == r).to_numpy())
    add(f"last {g.BLD['last_sessions']} sessions of a company, by reason of the end", "all other cases", ~last)
    nyse = lex == "NYSE"
    later, new = gc.pr.later_volume(c), d >= pd.Timestamp(g.BLD["nyse_label_from"])
    add("NYSE", "before November 2020", nyse & ~new)
    add("NYSE", "from November 2020 (the exchange's own label equals the print)", nyse & new)
    add("NYSE", "days on which more is traded later", nyse & later)
    add("NYSE", "the rest", nyse & ~later)
    add("more traded later (known only after the entry)", "main figure without these days", ~later)
    add("more traded later (known only after the entry)", "these days alone", later)
    R.append(row("controls", "pessimistic price", gc.pessimistic(t), n))
    # orders by the price at 9:20, and the evening form: runs of their own
    R.append(row("orders", "by the price at 9:20", gc.test(x, "920")["cases"], n))
    R.append(row("orders", "evening form (lag 1): all stocks, both sides, nobody can place it", evening_form(t), n))
    # what got away: orders whose auction opened, but not through the limit, as if bought at the opening
    ok = x.ok.to_numpy(bool)
    o = t["orders"][ok[t["orders"].xi.to_numpy(int)]]
    u = ld.lead(fl.cases(o, x, keep_unfilled=True), t["yard"], t["gaps"])
    R.append(row("filled or not", "filled", u, n, u.hit))
    R.append(row("filled or not", "not filled, had they been bought at the opening", u, n, ~u.hit))
    return pd.DataFrame(R)


def evening_form(t: dict) -> pd.DataFrame:
    """Lag 1: steps 1 to 4 for every stock of the lists, against the same like stocks."""
    x = t["x"]
    parts = []
    for side in (g.LONG, g.SHORT):
        near = x[x.ok & (-side * x.gap >= g.RUNGS[0] - .05)]             # the others cannot reach the first limit
        o = od.evening(near, side).assign(xi=near.index[od.eligible(near) & ~((side == g.SHORT) & near.rule201)] if g.BLD["lead"]["evening_form_with_results"] else None)
        if not g.BLD["lead"]["evening_form_with_results"]:
            o = o.drop(columns="xi")
        parts.append(fl.cases(o, x))
    c = ld.lead(pd.concat(parts, ignore_index=True), t["yard"], t["gaps"])
    return c[c["lead"].notna()]


def counts(t: dict) -> pd.DataFrame:
    """Orders, fills, orders without a place, and the gaps nobody could see at 9:27. Counts only."""
    x, o, c = t["x"], t["orders"], t["cases"]
    none = x.no_data.to_numpy(bool)[o.xi.to_numpy(int)]
    missing, o = o[none], o[~none]
    yrs = len(t["days"]) / 252
    rows = []
    for s, name in ((g.LONG, "long"), (g.SHORT, "short")):
        q, f = o[o.side == s], c[c.side == s]
        hit = f.drop_duplicates(["di", "xi"])
        gap = x[(-s * x.gap >= g.RUNGS[0]) & ~x.res_known]
        seen = gap.index.isin(q.xi)
        r = {"leg": name, "orders a year": len(q) / yrs, "orders on days without auction data, in all": int((missing.side == s).sum()), "stocks filled a year": len(hit) / yrs, "share of orders filled": len(hit) / max(len(q), 1), "days a year with a fill": f.di.nunique() / yrs,
             "not sent for lack of places": 1 - q.sent.mean(), "gaps from the first limit, a year": len(gap) / yrs, "of them with an order at 9:27": seen.mean()}
        r |= {f"of them with an order, {g.LISTS[k]}": seen[(gap.grp == k).to_numpy()].mean() for k in g.LISTS}
        rows.append(r)
    return pd.DataFrame(rows).set_index("leg").T.rename_axis("figure").reset_index()


def names(t: dict) -> dict:
    """How much hangs on few names: share of the summed net lead of the ten best names, and the day mean without them (a description)."""
    c = t["cases"]
    s = c.net.groupby(c.label.astype(str)).sum().sort_values(ascending=False)
    top = set(s.index[:10])
    return {"names": len(s), "names above zero": float((s > 0).mean()), "net lead without the ten best names": st.mean(c, "net", len(t["days"]), ~c.label.astype(str).isin(top).to_numpy())}


def accounts(t: dict, spy: pd.DataFrame | None = None, rf: np.ndarray | None = None) -> tuple[pd.DataFrame, dict]:
    """The account at the three sizes; beside it twenty orders a side, SPY against the net exposure, half the size, SPY, and equal weight of the lists."""
    c, days, x, cal = t["cases"], t["days"], t["x"], t["calendar"]
    rows, paths = [], {}
    run = lambda size, n=None, h=None: acc.on_calendar(acc.run(c, days, size, n, h), cal, size)
    day = spy.day.reindex(cal).fillna(0).to_numpy() if spy is not None else None

    def add(name, a, size, col="net"):
        f = acc.describe(a, col, rf)
        rows.append({"form": name, "cost": {"net": "once", "net_2x": "twice", "gross": "none"}[col], **{k: v for k, v in f.items() if k != "by year"}, **{str(k): v for k, v in f["by year"].items()}})

    for size in g.CFG["account"]["sizes_usd"]:
        a = paths[size] = run(size)
        for col in ("net", "net_2x", "gross"):
            add(f"{size} dollars", a, size, col)
        rows[-3] |= acc.turnover(a, t["orders"], size) | {"cost multiple at which nothing is left": acc.break_even(a, c, days, size)}
    s0 = g.CFG["account"]["sizes_usd"][0]
    add("twenty orders a side", run(s0, g.CFG["account"]["shown_orders_a_side"]), s0)
    if day is not None:
        add("SPY against the net exposure", run(s0, h=spy.day.reindex(days).fillna(0).to_numpy()), s0)
    half = paths[s0] * .5
    half["n_pos"] = paths[s0].n_pos
    add("the same book at half the size", half, s0)
    ew = pd.Series((x.close / x.open - 1).to_numpy()).groupby(x.di.to_numpy()).mean().set_axis(days).reindex(cal).fillna(0).to_numpy()
    for name, r in [("equal weight of the lists, open to close", ew), *([("SPY, open to close", day), ("SPY, held", spy.whole.reindex(cal).fillna(0).to_numpy())] if spy is not None else [])]:
        add(name, pd.DataFrame({"net": r, "n_pos": 1}, index=cal), s0)
    return pd.DataFrame(rows), paths
