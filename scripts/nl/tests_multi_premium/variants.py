"""Extras of the report: each is another roster or input of the same rule, never a new rule
(prereg "Benchmarks" and "Not blind", C17.4, C17.10, C17.11).

"A budget goes to K1" means the sleeve's risk budget is added to K1's before shares are computed.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import replace

import pandas as pd
from bench import engine, series

from tests_multi_premium import PARAMS, rule
from tests_multi_premium.rule import Roster


def without(name: str, roster: Roster | None = None) -> Roster:
    """Leave one sleeve or overlay out. A sleeve's budget goes to K1. K1 itself is absent: it has
    no share and no budget moves, so what exceeds the caps stays in cash. An overlay is dropped."""
    roster = roster or rule.all_in()
    if name in roster.overlays:
        return replace(roster, overlays={k: v for k, v in roster.overlays.items() if k != name})
    slots = dict(roster.slots)
    if name == roster.remainder:
        slots[name] = replace(slots[name], holds=None, sized_by=None)
    else:
        gone = slots.pop(name)
        core = slots[roster.remainder]
        slots[roster.remainder] = replace(core, budget=core.budget + gone.budget)
    return replace(roster, slots=slots)


def leave_one_out() -> dict[str, Roster]:
    """One roster per sleeve and overlay left out; "without_crypto_trend" is the run without K4."""
    everything = rule.all_in()
    return {f"without_{name}": without(name) for name in [*everything.slots, *everything.overlays]}


def replaced(slot: str, source: str, roster: Roster | None = None) -> Roster:
    """``slot`` filled and sized by another input, e.g. K3 by its n = 30 cells."""
    roster = roster or rule.all_in()
    slots = dict(roster.slots)
    slots[slot] = replace(slots[slot], holds=source, sized_by=source)
    return replace(roster, slots=slots)


def without_gold(roster: Roster | None = None,
                 instruments: tuple[str, ...] | None = None) -> Roster:
    """K1 is its no-gold book (another input); K2's gold weight is held in T-bills. K2's returns,
    which give its sigma and drift, are left as they are (no new run of K2)."""
    cfg = PARAMS["without_gold"]
    roster = roster or rule.all_in()
    trend = roster.slots[cfg["trend_sleeve"]].holds
    out = replaced(roster.remainder, cfg["core_input"], roster)
    gold = tuple(cfg["instruments"]) if instruments is None else instruments
    return replace(out, zeroed={**out.zeroed, trend: gold})


def passed_only(passed: set[str], roster: Roster | None = None,
                core_anyway: bool = False) -> Roster:
    """Only what passed its own test ("chosen after the sleeve tests"). A missing sleeve's budget
    goes to K1; if K1 did not pass, its slot is still sized by its returns but held in T-bills
    (``core_anyway``: the information line with K1 as core). Missing overlays are dropped."""
    out = roster or rule.all_in()
    unknown = set(passed) - set(out.slots) - set(out.overlays)
    if unknown:
        raise ValueError(f"not in the roster: {sorted(unknown)}")
    core = out.remainder
    for name in [*out.slots, *out.overlays]:
        if name != core and name not in passed:
            out = without(name, out)
    if core not in passed and not core_anyway:
        slots = dict(out.slots)
        slots[core] = replace(slots[core], holds=None)
        out = replace(out, slots=slots)
    return out


def signal_of(chosen: Roster) -> Callable:
    """A bench signal for another roster, with the parameters of the pre-registered grid so that
    ``engine.run_grid(panel, ..., pre.grid)`` works. ``roster`` of the grid is not read: put the
    name of the extra into ``RunInfo.params`` so that the registry shows it."""
    def signal(panel, roster: str = "all_in", vol: str = "sd_252",
               overlays: str = "with") -> pd.DataFrame:
        return rule.book_rows(panel, chosen, vol, overlays)

    return signal


def k4_share_cost(panel, grid: engine.GridResult, chosen: Roster, *,
                  info: engine.RunInfo | None, bps: float | None = None) -> engine.GridResult:
    """C17.4, beside the headline: ``grid`` (the book's runs of ``chosen``) with ``bps`` on the
    change of K4's share at every reset fill, |c - drifted share|; the headline charges nothing
    there. The one-day drift trades of other rows are not charged. ``bench.series`` registers it."""
    crypto = PARAMS["crypto"]
    bps = crypto["share_cost_bps"] if bps is None else bps
    slot = chosen.slots.get(crypto["sleeve"])
    before, cost, exposure = {}, {}, {}
    for cell, result in zip(grid.cells, grid.results, strict=True):
        days, key = result.daily.index, engine.combo_key(cell)
        changes = pd.Series(0.0, index=days)
        if slot is not None and slot.holds:
            traded = rule.shares_of(panel, chosen, cell["vol"]).traded[crypto["sleeve"]]
            changes = traded.abs().reindex(days, fill_value=0.0)
        before[key] = result.daily["pre"]
        cost[key] = result.daily["cost"] + bps / 1e4 * changes
        exposure[key] = result.daily["exposure"]
    if info is not None:
        info = replace(info, params={**info.params, "extra": "k4_share_cost"})
    return series.run_series_grid(
        panel, pd.DataFrame(before), cost=pd.DataFrame(cost), exposure=pd.DataFrame(exposure),
        info=info, lag=1, cash="tbill", basis="total",
        note=f"the book's engine run plus {bps:g} bp on changes of K4's share")
