"""The only way to a panel of real data. It cuts, checks and logs; it is a seat belt, not a lock.

Use::

    panel = guard.dev_panel("my_id", fetch)                         # developer, dev period
    panel = guard.locked_panel("my_id", frozen_hash, fetch, "me")   # once, by someone else
    panel = guard.replication_panel("my_id", frozen_hash, "set name", fetch, "me")   # once

``fetch(start, end) -> {"prices": DataFrame, "rf": Series, "extra": {name: frame or series}}``
(``extra`` optional; ``"static"``: names of the extras that carry no date at all, e.g. a sector
map: any other extra without a readable date is refused). ``start`` is always None (give all
history, it is the warm-up) and ``end`` the last day wanted. The guard cuts after ``end`` itself
(index, ``date`` and ``available`` columns) and then refuses any later date left anywhere.

A locked or replication read is written to ``locked_reads.csv`` BEFORE ``fetch`` is called: it
counts even if the load then fails, and only a dated amendment by the main session can allow
another one (the file is append-only and no argument here overrides it).
"""

from __future__ import annotations

import re
from collections.abc import Callable

import pandas as pd

from . import prereg as prereg_mod
from . import registry
from .panel import (
    _TOKEN,
    Panel,
    PanelError,
    assert_nothing_after,
    date_fields,
    rows_after,
    text_dates,
)

Fetch = Callable[[object, pd.Timestamp], dict]


class GuardError(RuntimeError):
    """The read is not allowed."""


def _cut(obj, end, name: str):
    out = obj.iloc[~rows_after(obj, end, name)]
    try:
        assert_nothing_after(out, end, name)
    except PanelError as exc:
        raise GuardError(
            f"{exc}. Only the index and columns named 'date' or 'available' are cut: the loader "
            "must drop this column"
        ) from exc
    return out


def _check_dates(obj, name: str, static) -> None:
    """An extra must say when its rows are known, or be declared static."""
    hidden = text_dates(obj, name)
    if hidden:
        raise GuardError(f"{hidden[0]} looks like dates kept as text or numbers: they cannot be "
                         "cut, convert them to datetime")
    dated = any(role == "row" for _, role, _ in date_fields(obj, name))
    if not dated and name not in static:
        raise GuardError(f"{name} has no date index and no 'date' or 'available' column: later "
                         "values could hide in it. If it carries no date at all, list it under "
                         "'static' in the dict that fetch returns")


def _without_before(obj, day, name: str):
    """``obj`` without the rows known on or before ``day`` (a row counts by its latest date);
    a static table has no dates and stays whole."""
    if not any(role == "row" for _, role, _ in date_fields(obj, name)):
        return obj
    return obj.iloc[rows_after(obj, day, name)]


def _source(dataset: str) -> str:
    """"data/store/daily: AAA, BBB" and "data/store/daily, unhedged" are one source."""
    return re.split(r"[,:(]", dataset)[0].strip().casefold()


def _reserved_until(pre):
    """Last day of a replication set taken from the years BEFORE the development period of the
    same source: those years are unused data, so the developer must not get them as warm-up
    (``warmup_days`` in the pre-registration makes a stated exception)."""
    ends = [r.end for r in pre.replication
            if _source(r.dataset) == _source(pre.dataset) and r.end < pre.dev_start]
    return max(ends) if ends else None


def _build(pre, data: dict, *, kind: str, dataset: str, start, end, after=None,
           ppy: int | None = None, grid: dict | None = None, execution: str | None = None,
           evaluate_from=None) -> Panel:
    """Cut ``data`` at ``end`` and make the panel whose results count from ``start``. With
    ``after``, rows dated on or before that day are taken out too."""
    if not isinstance(data, dict) or set(data) - {"prices", "rf", "extra", "static"} \
            or not {"prices", "rf"} <= set(data):
        raise GuardError("fetch must return a dict with prices, rf and optionally extra, static")
    static = tuple(data.get("static") or ())
    for key, value in (data.get("extra") or {}).items():
        _check_dates(value, key, static)
    end = pd.Timestamp(end)
    if after is not None and pre.warmup_days:
        early = data["prices"].index
        allowed = early[early < pd.Timestamp(start)][-pre.warmup_days:]
        if len(allowed):
            after = min(pd.Timestamp(after), allowed[0] - pd.Timedelta(days=1))
    if after is not None:
        data = {**data, "prices": _without_before(data["prices"], after, "prices"),
                "extra": {k: _without_before(v, after, f"extra[{k!r}]")
                          for k, v in (data.get("extra") or {}).items()}}
    prices = _cut(data["prices"], end, "prices")
    if prices.empty:
        raise GuardError(f"no prices on or before {end.date()}")
    last = prices.index[-1]
    rf = data["rf"]
    missing = prices.index.difference(rf.index)
    if len(missing):
        raise GuardError(f"rf misses {len(missing)} price date(s), first {missing[0].date()}")
    rf = rf.loc[prices.index]
    extra = {k: _cut(v, last, f"extra[{k!r}]") for k, v in (data.get("extra") or {}).items()}
    start = max(pd.Timestamp(start), pd.Timestamp(evaluate_from or start))
    inside = prices.index[prices.index >= start]
    if not len(inside):
        raise GuardError(f"no prices between {pd.Timestamp(start).date()} and {end.date()}")
    return Panel(prices=prices, rf=rf, dataset=dataset, kind=kind, candidate=pre.id,
                 eval_start=inside[0], eval_end=last, extra=extra, ppy=ppy or pre.ppy,
                 static=static, grid=grid, execution=execution, token=_TOKEN)


def dev_panel(prereg_id: str, fetch: Fetch) -> Panel:
    """Data up to ``dev_end``; results count from ``dev_start``. Needs a frozen pre-registration
    (protocol section 2: it is frozen before the first backtest). Earlier years of the same
    dataset that are pre-registered as a replication set are withheld."""
    pre, _ = prereg_mod.require_frozen(prereg_id)
    end = pd.Timestamp(pre.dev_end)
    return _build(pre, fetch(None, end), kind="dev", dataset=pre.dataset,
                  start=pre.dev_start, end=end, after=_reserved_until(pre),
                  execution=pre.execution)


def side_panel(prereg_id: str, name: str, fetch: Fetch) -> Panel:
    """A pre-registered read that is neither development nor replication (a gate, a placebo).
    Its runs have the purpose "robustness" and are no evidence for any criterion."""
    pre, _ = prereg_mod.require_frozen(prereg_id)
    sets = {s.name: s for s in pre.side_reads}
    if name not in sets:
        raise GuardError(f"no side read {name!r}; pre-registered: {sorted(sets)}")
    one = sets[name]
    return _build(pre, fetch(None, pd.Timestamp(one.end)), kind="side", dataset=one.dataset,
                  start=one.start, end=one.end, ppy=one.ppy)


def _same_team(a: str, b: str) -> bool:
    """"team 3B", "3 b" and "3B" are one team."""
    def plain(x):
        return re.sub(r"[^a-z0-9]", "", x.casefold()).removeprefix("team")
    return plain(a) == plain(b)


def _twin(pre, rows: list[dict]) -> str | None:
    """Id of another pre-registration with the same rule that has read its locked data."""
    for other in sorted({r["id"] for r in rows if r["id"] != pre.id}):
        try:
            seen = prereg_mod.load(other)
        except prereg_mod.PreregError:
            continue  # its file is gone or was edited: nothing to compare with
        if all(getattr(seen, k) == getattr(pre, k)
               for k in ("dataset", "universe", "grid", "sizing", "locked_start", "locked_end")):
            return other
    return None


def _one_time(prereg_id: str, frozen_hash: str, fetch: Fetch, reader: str, *,
              kind: str, name: str | None) -> Panel:
    pre, frozen = prereg_mod.require_frozen(prereg_id)
    if frozen_hash != pre.sha256:
        raise GuardError(f"frozen_hash {frozen_hash[:12]!r} is not the frozen pre-registration "
                         f"({pre.sha256[:12]})")
    who = (reader or "").strip()
    if not who or _same_team(who, pre.team):
        raise GuardError(f"reader {reader!r}: the locked data is read by someone who did not "
                         f"develop the strategy (developer: team {pre.team!r})")
    if kind == "locked":
        dataset, start, end = pre.dataset, pre.locked_start, pre.locked_end
        more = {"ppy": pre.ppy, "grid": dict(pre.grid), "execution": pre.execution}
    else:
        sets = {r.name: r for r in pre.replication}
        if name not in sets:
            raise GuardError(f"no replication set {name!r}; pre-registered: {sorted(sets)}")
        one = sets[name]
        dataset, start, end = one.dataset, one.start, one.end
        more = {"ppy": one.ppy, "grid": dict(one.grid), "execution": one.execution,
                "evaluate_from": one.evaluate_from}

    path = prereg_mod.locked_reads_path()
    with registry.locked_csv(path, prereg_mod.LOCKED_HEADER) as table:
        rows = table.rows()
        done = [r for r in rows
                if (r["id"], r["kind"], r["dataset"]) == (prereg_id, kind, dataset)]
        if done:
            raise GuardError(f"{prereg_id}: the {kind} data of {dataset} was already read on "
                             f"{done[0]['timestamp']} by {done[0]['reader']}. It is read once.")
        twin = _twin(pre, rows)
        if twin:
            raise GuardError(f"{prereg_id} is the same rule on the same locked period as {twin}, "
                             "whose locked data has been read: a new id is no second read")
        others = sum(r["dataset"] == dataset and r["id"] != prereg_id for r in rows)
        table.append([{
            "timestamp": registry.utc_now(), "id": prereg_id, "kind": kind, "dataset": dataset,
            "period": registry.period_text((start, end)), "hash": pre.sha256,
            "commit": frozen["commit"], "reader": who, "earlier_reads_by_others": others,
        }])

    try:
        return _build(pre, fetch(None, pd.Timestamp(end)), kind=kind, dataset=dataset,
                      start=start, end=end, **more)
    except Exception as exc:
        raise GuardError(
            f"{prereg_id}: loading the {kind} data failed ({type(exc).__name__}: {exc}). The read "
            "is recorded and counts; only a dated amendment by the main session can allow "
            "another one."
        ) from exc


def locked_panel(prereg_id: str, frozen_hash: str, fetch: Fetch, reader: str) -> Panel:
    """The one read of the locked period: history as warm-up, results from ``locked_start``."""
    return _one_time(prereg_id, frozen_hash, fetch, reader, kind="locked", name=None)


def replication_panel(prereg_id: str, frozen_hash: str, name: str, fetch: Fetch,
                      reader: str) -> Panel:
    """The one read of the replication set ``name``: results from its ``start`` to ``end``."""
    return _one_time(prereg_id, frozen_hash, fetch, reader, kind="replication", name=name)
