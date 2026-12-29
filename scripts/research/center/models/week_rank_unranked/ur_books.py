"""The proof of the program, the four forms, their figures, the words, and what stands beside them
(plan, sections 2 to 5). Engines, rules, second run and p are the parent's."""

from __future__ import annotations

import dataclasses

import numpy as np
import pandas as pd
import ur_list as ul
import v2_books as vb
import v2_engine as ve
import v2_run as vr
import v2_verdict as vv
import wr_engine as we
import wr_figures as wf
import wr_run as wr
from bench import stats

HOUR, DAY = ul.wi.HOUR, ul.DAY
TWICE = "twice the costs"
FIRST_LINE = ("Same signals, same weeks: a yes here and the parent's yes are not two independent "
              "answers.")                                     # in every case (plan, section 5)


# ------------------------------------------------------------------------- proof of the program
def agrees(got: float, want: float | None, cfg: dict, what: str, say) -> dict:
    """The parent's known part from this program against her published figure. Another figure is a
    STOP: nothing of the new list is computed. ``want`` None: a made-up market, nothing to compare.
    """
    if want is not None and not abs(got - want) <= cfg["prove"]["tolerance"]:
        raise SystemExit(f"STOP: the parent's known part, {what}, is {got:.6f} a year from this "
                         f"program and {want:.6f} in her result. Nothing of the new list was "
                         "computed. Report to the head")
    say(f"proof of the program, {what}: the parent's known part {got:.6f} a year" + (
        f", published {want:.6f}" if want is not None else " (made up, nothing to compare)"))
    return {"what": what, "known_part": got, "published": want}


def a_year(b: we.Book, start, end) -> float:
    return float(b.frame().loc[start:end, "net"].mean() * 365)


# ------------------------------------------------------------------------------------ the forms
def rules(cfg: dict, form: str) -> ve.Rules:
    """The parent's rules; one form of this plan is new: twice the fee and twice the half-spread."""
    if form != TWICE:
        return vr.rules(cfg["v2"], form)
    t = cfg["twice"]
    return dataclasses.replace(vr.rules(cfg["v2"], "stakes"), fee=t["fee_bp"] / 1e4,
                               spread_times=float(t["spread_times"]))


def run_forms(m: we.Market, orders: list, cfg: dict, say=print) -> dict[str, ve.Book]:
    """The forms of the settings on one set of orders; no other."""
    out = {}
    for form in cfg["forms"]:
        b = out[form] = ve.run(m, orders, rules(cfg, form))
        b.times, b.when = m.times, (m.times - HOUR).normalize()
        if form == "leverage shared margin":                  # the first version's own engine
            old = we.run(m, orders, wr.rules(cfg["v2"]["first"])).frame()["net"]
            if not np.abs(old - b.frame()["net"]).max() <= 1e-9:
                raise RuntimeError("the engine does not give the first version's daily returns")
        say(form)
    return out


def faults(books: dict[str, ve.Book]) -> list[str]:
    """What the parent's check called a fault of the engine, for the forms with stakes."""
    out = []
    for k, b in books.items():
        if not b.gap <= 1e-9:
            out.append(f"{k}: the ledger does not add up")
        if k != "leverage shared margin":
            if not b.least_free >= -1e-12 and not b.uncovered:
                out.append(f"{k}: free money below zero without a named case")
            if not b.largest_loss <= 1 + 1e-9:
                out.append(f"{k}: a loss beyond the stake")
    return out


# ------------------------------------------------------------------------------------- figures
def judged(b: we.Book, start, end) -> np.ndarray:
    return np.asarray((b.days >= pd.Timestamp(start)) & (b.days <= pd.Timestamp(end)))


def figures(b: ve.Book, m: we.Market, start, end, rf: pd.Series, fee: float) -> dict:
    """The parent's figures of a form, and its Sharpe ratio above T-bills: idle money earns nothing
    in ``net``, so the bills are taken off whole. ``fee``: of the form, a side."""
    f, net = vb.figures(b, m, start, end), b.frame().loc[start:end, "net"]
    traded = f["traded_a_day"] * 365
    return f | {"charged_beside_the_fee_bp": (f["cost"] / traded - fee) * 1e4 if traded > 0
                else None,
                "sharpe_above_bills": wf.sharpe(net - rf.reindex(net.index)),
                "bills_a_year": float(rf.reindex(net.index).mean() * 365)}


def verdict_figures(books: dict, assets: np.ndarray, cfg: dict) -> dict:
    """What the word of the read asks, by the parent's functions."""
    r = cfg["read"]
    a, z = r["start"], r["end"]
    b = books["stakes"]
    coin = pd.Series(b.by_coin()[judged(b, a, z)].sum(axis=0)).groupby(assets).sum()
    own = {"read": r | {"watch": {"without_best_coins": cfg["beside"]["without_best_coins"]}}}
    f = vv.figures(b.frame().loc[a:z, "net"], books[TWICE].frame().loc[a:z, "net"], coin, own)
    return {("return_at_twice_the_costs" if k == "return_at_10_bp" else k): v for k, v in f.items()}


def word_of_the_read(f: dict, cfg: dict) -> str:
    """AGAINST, CONFIRMED or NOT SHOWN, in this order (plan, section 4)."""
    if any(not np.isfinite(v) for v in f.values()):
        raise ValueError("a figure of the verdict is missing: nothing is said")
    if f["return"] <= 0:
        return "AGAINST"
    if f["p"] <= cfg["read"]["p"] and f["without_the_two_days"] > 0:
        return "CONFIRMED"
    return "NOT SHOWN"


def conditions(net: pd.Series, cfg: dict) -> dict:
    """Step 1: (a) more than zero, (b) more than zero without 2022. Both, or STOPPED."""
    c = cfg["step1"]
    n = net.loc[c["start"]:c["end"]]
    rest = n[n.index.year != c["without"]]
    a, b = float(n.mean() * 365), float(rest.mean() * 365)
    if not (np.isfinite(a) and np.isfinite(b)):
        raise ValueError("a figure of the conditions is missing: nothing is said")
    return {"a_return": a, "b_return_without_2022": b, "a": a > 0, "b": b > 0,
            "word": "GO" if a > 0 and b > 0 else "STOPPED"}


# -------------------------------------------------------------------------- beside the main form
def held_days(b: ve.Book) -> np.ndarray:
    """Days x contracts: a part was held in some hour of the day. From the pieces themselves."""
    out = np.zeros((len(b.days), len(b.names)), dtype=bool)
    day = ((b.when - b.days[0]) // DAY).to_numpy()
    d = b.deals
    # a lost stake was held into the hour of its loss, every other piece left at an open
    end = d["exit"].to_numpy(int) - (d["why"] != "lost").to_numpy(int)
    first, last = day[d["entry"].to_numpy(int)], day[end]
    for c, a, z in zip(d["coin"].to_numpy(int), first, last, strict=True):
        out[a:z + 1, c] = True
    return out


def overlaps(b: ve.Book, ranked: ul.Ranked, asset: np.ndarray, start, end) -> dict:
    """Coin-days on which this book holds a coin that stood in the parent's step 1 at a decision of
    that day or of the six before, so that both books can hold it at once; and the gain in them.
    ``asset``: code of each contract of the market, -1 for one that is not in the parent's world."""
    on, held, each = judged(b, start, end), held_days(b), b.by_coin()
    since = ranked.last(b.days + pd.Timedelta(hours=20))      # to the last decision of the day
    both = held & (asset >= 0) & (since[:, asset] < 24 * 7)
    x, h = both[on], held[on]
    total, year, days = float(each[on].sum()), 365 / on.sum(), b.days[on]
    return {"coin_days_held": int(h.sum()), "coin_days_in_both_lists": int(x.sum()),
            "share_of_coin_days": float(x.sum() / max(h.sum(), 1)),
            "coins_a_day_held": float(h.sum(axis=1).mean()),
            "coins_a_day_in_both_lists": float(x.sum(axis=1).mean()),
            "by_year": {str(y): int(x[days.year == y].sum()) for y in np.unique(days.year)},
            "gain_in_them_a_year": float(each[on][x].sum() * year),
            "gain_without_them_a_year": float((total - each[on][x].sum()) * year)}


def parts_of(b: ve.Book, group: np.ndarray, start, end, names=("yes", "no")) -> dict:
    """The net return a year and the coin-days of two groups of contracts."""
    on, held = judged(b, start, end), held_days(b)
    each, year = b.by_coin()[on], 365 / on.sum()
    return {n: {"contracts_held": int(held[on][:, g].any(axis=0).sum()),
                "coin_days": int(held[on][:, g].sum()), "return": float(each[:, g].sum() * year)}
            for n, g in zip(names, (group, ~group), strict=True)}


def against_the_parent(net: pd.Series, parent: pd.Series, known: pd.Series, cfg: dict) -> dict:
    """How much of the return is the old one: correlations, and the constant of a regression of the
    daily net return on the parent's book and on its known part together."""
    lags = cfg["read"]["newey_west_days"]
    t = pd.concat([net.rename("own"), parent.rename("parent, stakes"), known.rename(
        "parent, known part")], axis=1, join="inner").dropna()
    if len(t) != len(net):
        raise ValueError(f"the parent's books have {len(t)} of {len(net)} days")
    x = stats.newey_west_alpha(t["own"], t[["parent, stakes", "parent, known part"]], lags, 365)
    whole = float(net.mean() * 365)
    left = x["alpha_ann"] / whole if whole > 0 else None      # described; no proof of independence
    return {"days": len(t), "correlation": t.corr()["own"].drop("own").to_dict(),
            "slopes": x["betas"], "slopes_t": x["t_betas"], "r2": x["r2"],
            "constant_a_year": x["alpha_ann"], "constant_t": x["t_alpha"],
            "share_of_the_return_left": left}


def never_ranked(b: ve.Book, x: ul.Listed, code: np.ndarray, start, end) -> dict:
    """Sum of the net gain on coin-days of coins that up to the end of that day were never in the
    parent's step 1 (its forecast files begin in 2020) and, within this span, never among the
    sister's 60. A sum, no book of its own."""
    on, held, each = judged(b, start, end), held_days(b), b.by_coin()
    at = x.steps.times.searchsorted(b.days + DAY)             # decisions of the day and before
    hers = np.vstack([np.zeros((1, x.hers.shape[1]), bool), np.maximum.accumulate(x.hers)])[at]
    asset = x.steps.grid.b.asset
    whole = np.zeros((len(b.days), len(x.ranked.on[0])), dtype=bool)
    for i, a in enumerate(asset):                             # by coin, not by contract
        whole[:, a] |= hers[:, i]
    since = x.ranked.last(b.days + pd.Timedelta(hours=20))
    new = held & (code >= 0) & np.isinf(since[:, code]) & ~whole[:, code]
    return {"coin_days": int(new[on].sum()), "coins_a_day": float(new[on].sum(axis=1).mean()),
            "share_of_coin_days": float(new[on].sum() / max(held[on].sum(), 1)),
            "gain_a_year": float(each[on][new[on]].sum() * 365 / on.sum())}


def of_the_days(net: pd.Series) -> dict:
    """Months, and the return without the best of them."""
    months = net.groupby(net.index.to_period("M")).sum()
    year, best = 365 / len(net), net.sort_values(ascending=False)
    return {"months": {str(k): float(v) for k, v in months.items()},
            "months_above_zero": float((months > 0).mean()),
            "without_the_three_best_months": float((net.sum() - months.nlargest(3).sum()) * year),
            "without_the_ten_best_days": float(best.iloc[10:].mean() * 365)}


def beside(books: dict, x: ul.Listed, scores: np.ndarray, contracts: pd.DataFrame,
           parent: pd.Series, known: pd.Series, cfg: dict, start, end) -> dict:
    """Section 5 for the form of the test. ``contracts``: one row for each contract of the market:
    asset, new (first traded within the span), spot (a pair of the coin exists), late (in only by
    the list of names of 25 December 2026)."""
    b = books["stakes"]
    net, on = b.frame().loc[start:end, "net"], judged(b, start, end)
    asset, year = contracts["asset"].to_numpy(), 365 / on.sum()
    coin = pd.Series(b.by_coin()[on].sum(axis=0)).groupby(asset).sum().sort_values(
        ascending=False)
    n = cfg["beside"]["without_best_coins"]
    code = np.full(len(contracts), -1)
    code[x.um_rows] = x.steps.grid.b.asset
    by_q = vb.by_quarter(x.steps, scores, x.um_rows, len(contracts))
    return {"against_the_parent": against_the_parent(net, parent, known, cfg),
            "overlaps": overlaps(b, x.ranked, code, start, end),
            "never_on_either_list_before": never_ranked(b, x, code, start, end),
            "named_late": parts_of(b, contracts["late"].to_numpy(bool), start, end,
                                   ("named late", "all others")),
            "first_traded_within_the_span": parts_of(b, contracts["new"].to_numpy(bool), start, end,
                                                     ("new", "older")),
            "spot_pair": parts_of(b, contracts["spot"].to_numpy(bool), start, end,
                                  ("with", "without")),
            f"without_the_{n}_best_coins": float(coin.iloc[n:].sum() * year),
            "best_coins": {str(k): float(v * year) for k, v in coin.iloc[:n].items()},
            "worst_coins": {str(k): float(v * year) for k, v in coin.iloc[-n:].items()},
            "rank_correlation_by_quarter": by_q, **of_the_days(net)}


def daily(books: dict, rf: pd.Series, start, end, run: str = "main") -> pd.DataFrame:
    """For the strategy record, in the parent's columns. ``net_2x``: the same positions at twice
    their costs; the form "twice the costs" is the book that really pays them."""
    out = []
    for form, b in books.items():
        f = b.frame().loc[start:end]
        out.append(pd.DataFrame({
            "date": f.index, "run": run, "form": form, "net": f["net"].to_numpy(),
            "net_2x": (f["net"] - f["cost"]).to_numpy(), "gross": (f["net"] + f["cost"]).to_numpy(),
            "rf": rf.reindex(f.index).to_numpy(), "exposure": f["exposure"].to_numpy()}))
    return pd.concat(out, ignore_index=True)
