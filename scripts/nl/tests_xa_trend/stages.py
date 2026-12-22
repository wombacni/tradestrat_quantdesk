"""All registered runs of one stage (development, locked, or one replication set), lag 1.

H1 is the grid. Everything else (static mix, long-short, 60/40, the base alone) is a separate
registered run with hypothesis "extra", labelled "extra, no evidence". On locked and replication
panels an extra also carries the frozen grid in its params, so that the bench accepts it.

The static mix is the headline's benchmark: s = 1, same dates and costs, one book per universe,
then their average. Order rows (dated F-1) are kept next to the engines' start-of-day weights.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass, field

import pandas as pd
from bench import engine, futures, validate
from bench.panel import Panel

from . import rule as xa_rule
from . import sessions
from .settings import Settings

TEAM, CANDIDATE, HEADLINE, EXTRA = "T2", "xa_trend", "H1", "extra"
EXTRA_NOTE = "extra, no evidence"
LAG = 1


@dataclass
class Stage:
    """Results of one stage as plain tables, keyed by series name.

    "average" is the grid average (headline), "cell:<key>" its cells, "static" the benchmark
    ("static:<universe>" per universe), "ls_average" / "ls:<key>" long-short, "60_40" and
    "base_tbill" the further benchmarks.
    """

    name: str
    ppy: int
    grid: dict
    base_name: str
    cells: dict[str, dict] = field(default_factory=dict)        # cell series -> parameters
    static_of: dict[str, str] = field(default_factory=dict)     # cell series -> static series
    daily: dict[str, pd.DataFrame] = field(default_factory=dict)
    held: dict[str, pd.DataFrame] = field(default_factory=dict)
    orders: dict[str, pd.DataFrame] = field(default_factory=dict)
    contributions: dict[str, pd.Series] = field(default_factory=dict)
    diagnostics: dict[str, dict] = field(default_factory=dict)
    base_excess: pd.Series | None = None   # the base's own excess return, without costs

    def add(self, series: str, result, orders: pd.DataFrame) -> None:
        self.daily[series] = result.daily
        self.held[series] = result.held
        self.orders[series] = orders
        self.contributions[series] = result.contributions
        self.diagnostics[series] = result.diagnostics


def check_prereg(settings: Settings, pre) -> None:
    """The market tables of params.yaml must fit the frozen pre-registration."""
    if sorted(pre.universe) != sorted(settings.universes["broad31"].markets):
        raise ValueError("broad31 is not the pre-registered ETF list")
    if set(pre.grid["universe"]) - set(settings.universes):
        raise ValueError("a grid universe has no market table")
    if set(pre.grid["speed"]) != set(settings.rule.lookbacks):
        raise ValueError("the grid's speeds and the lookbacks differ")
    for one in pre.replication:
        if set(one.grid) != {"rule", "speed"} or one.name not in settings.universes:
            raise ValueError(f"replication set {one.name}: grid or market table missing")


def mean_orders(frames: list[pd.DataFrame]) -> pd.DataFrame:
    """Order rows of equal sub-accounts: the mean over books. A book is in cash before its first
    row and holds nothing of a market outside its universe."""
    index = frames[0].index
    for frame in frames[1:]:
        index = index.union(frame.index)
    columns = list(dict.fromkeys(c for f in frames for c in f.columns))
    total = sum(f.reindex(index=index, columns=columns, fill_value=0.0) for f in frames)
    return total / len(frames)


def extra_info(panel: Panel, purpose: str, params: Mapping) -> engine.RunInfo:
    params = {**params, "grid": dict(panel.grid)} if panel.grid else dict(params)
    return engine.RunInfo(TEAM, CANDIDATE, EXTRA, purpose, params, note=EXTRA_NOTE)


def headline_info(purpose: str) -> engine.RunInfo:
    return engine.RunInfo(TEAM, CANDIDATE, HEADLINE, purpose, {})


def base_excess(panel: Panel, base: str, index: pd.DatetimeIndex) -> pd.Series:
    """The base's daily return from its own levels minus the T-bill return, on ``index``."""
    gain = panel.prices[base] / panel.prices[base].shift(1) - 1.0
    return (gain - panel.rf).reindex(index).rename(base)


# ------------------------------------------------------------------------------------ ETFs
def etf_signal(settings: Settings, version: str) -> Callable[..., pd.DataFrame]:
    """``signal(panel, universe, rule, speed)`` for the bench: order rows of one book."""

    def signal(panel, universe: str, rule: str | None = None, speed: str | None = None):
        chosen = settings.universes[universe]
        calendar = sessions.calendar_for(panel.prices.index, chosen.kind, settings.nyse)
        return xa_rule.book_weights(panel.prices, panel.rf, calendar, chosen, settings.rule,
                                    version=version, rule=rule, speed=speed)

    return signal


def fixed_signal(settings: Settings, weights: Mapping) -> Callable[..., pd.DataFrame]:
    """``signal(panel)`` of a constant mix on the ETF fill days."""

    def signal(panel):
        calendar = sessions.calendar_for(panel.prices.index, "etf", settings.nyse)
        return xa_rule.fixed_weights(panel.prices, calendar, dict(weights), settings.rule)

    return signal


def recording(signal: Callable, frames: dict) -> Callable:
    """``signal`` that also keeps its order rows under the cell's key."""

    def wrapped(panel, **params):
        frame = signal(panel, **params)
        frames[engine.combo_key(params)] = frame
        return frame

    return wrapped


def _run_etf_grid(panel, settings, version, grid, costs, cash, info):
    frames: dict[str, pd.DataFrame] = {}
    result = engine.run_grid(panel, recording(etf_signal(settings, version), frames), grid, costs,
                             cash=cash, info=info, lag=LAG, missing="error")
    return result, [frames[engine.combo_key(c)] for c in result.cells]


def _add_grid(stage: Stage, result, frames, prefix: str, average: str) -> None:
    for cell, one, frame in zip(result.cells, result.results, frames, strict=True):
        stage.add(prefix + engine.combo_key(cell), one, frame)
    stage.add(average, result.average, mean_orders(frames))


def etf_stage(panel: Panel, settings: Settings, grid: Mapping, costs: engine.Costs, cash: str, *,
              name: str, purpose: str) -> tuple[Stage, engine.GridResult]:
    """Grid (H1), static mix per universe, long-short, 60/40 and the base on ``panel``. Returns
    the stage and the headline's ``GridResult``."""
    marks = settings.benchmarks["etf"]
    stage = Stage(name, panel.ppy, dict(grid), marks.base)
    trend, frames = _run_etf_grid(panel, settings, "long", grid, costs, cash,
                                  headline_info(purpose))
    _add_grid(stage, trend, frames, "cell:", "average")
    static, static_frames = _run_etf_grid(
        panel, settings, "static", {"universe": grid["universe"]}, costs, cash,
        extra_info(panel, purpose, {"book": "static"}))
    for cell, one, frame in zip(static.cells, static.results, static_frames, strict=True):
        stage.add(f"static:{cell['universe']}", one, frame)
    stage.add("static", static.average, mean_orders(static_frames))
    short, short_frames = _run_etf_grid(panel, settings, "long_short", grid, costs, cash,
                                        extra_info(panel, purpose, {"book": "long_short"}))
    _add_grid(stage, short, short_frames, "ls:", "ls_average")
    for series, weights in (("60_40", marks.sixty_forty), ("base_tbill", {marks.base: 1.0})):
        frame = fixed_signal(settings, weights)(panel)
        result = engine.run_weights(panel, frame, costs, cash=cash, lag=LAG, missing="error",
                                    info=extra_info(panel, purpose, {"book": series}))
        stage.add(series, result, frame)
    for cell in trend.cells:
        series = "cell:" + engine.combo_key(cell)
        stage.cells[series] = cell
        stage.static_of[series] = f"static:{cell['universe']}"
    stage.base_excess = base_excess(panel, marks.base, stage.daily["average"].index)
    return stage, trend


# --------------------------------------------------------------------------------- futures
def futures_orders(panel: Panel, settings: Settings, set_name: str, version: str,
                   rule: str | None = None, speed: str | None = None) -> pd.DataFrame:
    """Order rows of one book on a futures panel (prices = signal levels)."""
    universe = settings.universes[set_name]
    calendar = sessions.calendar_for(panel.prices.index, universe.kind, settings.nyse)
    return xa_rule.book_weights(panel.prices, panel.rf, calendar, universe, settings.rule,
                                version=version, rule=rule, speed=speed)


def futures_stage(panel: Panel, settings: Settings, set_name: str, grid: Mapping,
                  contracts: Mapping, held: Mapping, specs: Mapping, *, name: str,
                  purpose: str) -> Stage:
    """Grid (H1, long or flat), static mix, long-short, 60/40 and the base future. Cash earns
    nothing and ``rf`` is 0 (futures returns are excess returns)."""
    marks = settings.benchmarks["futures"]
    universe = settings.universes[set_name]
    stage = Stage(name, panel.ppy, dict(grid), marks.base)

    def run(frame: pd.DataFrame, markets: list, info) -> engine.Result:
        return futures.run_futures(
            {m: contracts[m] for m in markets}, {m: held[m] for m in markets}, frame, specs,
            rf=panel.rf, cash="zero", capital=settings.capital, whole=False, info=info, lag=LAG,
            missing="hold", panel=panel)

    cells = validate.grid_cells(dict(grid))
    for version, prefix, average, info in (
            ("long", "cell:", "average", headline_info(purpose)),
            ("long_short", "ls:", "ls_average",
             extra_info(panel, purpose, {"book": "long_short"}))):
        results, frames = [], []
        for cell in cells:
            frame = futures_orders(panel, settings, set_name, version, **cell)
            one = engine.RunInfo(info.team, info.candidate, info.hypothesis_id, info.purpose,
                                 {**info.params, **cell}, info.note)
            results.append(run(frame, universe.markets, one))
            frames.append(frame)
        _add_grid(stage, engine.collect(cells, results, info), frames, prefix, average)
    static = futures_orders(panel, settings, set_name, "static")
    stage.add("static", run(static, universe.markets,
                            extra_info(panel, purpose, {"book": "static"})), static)
    calendar = sessions.calendar_for(panel.prices.index, "futures", settings.nyse)
    for series, weights in (("60_40", marks.sixty_forty), ("base_tbill", {marks.base: 1.0})):
        frame = xa_rule.fixed_weights(panel.prices, calendar, dict(weights), settings.rule)
        stage.add(series, run(frame, list(weights),
                              extra_info(panel, purpose, {"book": series})), frame)
    for cell in cells:
        series = "cell:" + engine.combo_key(cell)
        stage.cells[series] = cell
        stage.static_of[series] = "static"
    stage.base_excess = base_excess(panel, marks.base, stage.daily["average"].index)
    return stage
