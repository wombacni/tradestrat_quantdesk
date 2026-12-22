"""Look-ahead probe: change the future and see whether past weights move.

For several decision dates t every price and every extra value that was not known at the close of t
is replaced (shuffled, sign-flipped, multiplied, NaN). The weight rows dated t or earlier must not
change. A row of an extra is "not known" if its ``available`` date (when the extra has one) is after
t, otherwise if its date is after t.

A pass says nothing unless the signal reacts to the data at all (``reacts``), and it cannot see
what never passes through the panel (a signal that loads a file itself, or knows the answer).
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from .panel import _TOKEN, DATE_COLUMNS, Panel, date_fields

KINDS = ("shuffle", "flip", "scale", "nan")
TOLERANCE = 1e-9
MIN_ROWS_AFTER = 30  # cuts leave at least this many days to scramble, where possible


@dataclass(frozen=True)
class ProbeResult:
    passed: bool                    # no weight row up to a cut changed, and every probe ran
    reacts: bool                    # changing the future changed later weights
    first_difference: dict | None   # {date, cut, kind, max_abs} of the earliest changed row
    cuts: list
    differences: list = field(default_factory=list)
    errors: list = field(default_factory=list)      # the signal raised on changed data
    reacts_to: dict = field(default_factory=dict)   # per input: did changing it change weights
    not_probed: list = field(default_factory=list)  # extras without any date
    warnings: list = field(default_factory=list)    # to be read by a person, see lookahead

    @property
    def ok(self) -> bool:
        """Passed, and the probe was able to show something."""
        return self.passed and self.reacts

    def message(self) -> str:
        if self.errors and not self.differences:
            return f"the signal failed on changed data: {self.errors[0]['error']}"
        if self.first_difference:
            d = self.first_difference
            return (f"LOOK-AHEAD: weights of {d['date']} change when data after {d['cut']} is "
                    f"changed ({d['kind']})")
        if not self.reacts:
            return "no leak found, but the weights never react to the data: proves nothing"
        return f"no look-ahead found at {len(self.cuts)} dates"


# ---------------------------------------------------------------------------- scrambling
def _factor(rng: np.random.Generator, size: int) -> np.ndarray:
    """Far from 1 on either side: 0.1 to 0.5 or 2 to 10."""
    big = np.exp(rng.uniform(np.log(2), np.log(10), size))
    return np.where(rng.random(size) < 0.5, big, 1 / big)


def scramble_prices(prices: pd.DataFrame, cut, kind: str,
                    rng: np.random.Generator) -> pd.DataFrame:
    """``prices`` with every row after ``cut`` replaced; rows up to ``cut`` are untouched."""
    out = prices.copy()
    start = int(prices.index.searchsorted(pd.Timestamp(cut), side="right"))
    n, m = len(prices) - start, prices.shape[1]
    if n <= 0:
        return out
    if kind == "nan":
        out.iloc[start:] = np.nan
        return out
    filled = prices.ffill()
    anchor = filled.iloc[start - 1].fillna(100.0).to_numpy() if start else np.full(m, 100.0)
    path = np.vstack([anchor, filled.iloc[start:].fillna(pd.Series(anchor, prices.columns))])
    ret = path[1:] / path[:-1] - 1.0
    jump = np.ones(m)
    if kind == "shuffle":
        ret = rng.permuted(ret, axis=0)
    elif kind == "flip":
        ret = -ret
    elif kind == "scale":  # other volatility per instrument, and a jump in level
        ret = ret * _factor(rng, m)
        jump = _factor(rng, m)
    else:
        raise ValueError(f"unknown scramble {kind!r}")
    values = anchor * jump * np.cumprod(1.0 + np.clip(ret, -0.5, 1.0), axis=0)
    values[np.isnan(prices.iloc[start:].to_numpy())] = np.nan  # keep the pattern of gaps
    out.iloc[start:] = values
    return out


def _row_dates(obj, name: str) -> tuple[pd.DatetimeIndex | None, pd.DatetimeIndex | None]:
    """``(available, reference)`` dates of an extra's rows, each None if it has none."""
    available = reference = None
    for where, role, dates in date_fields(obj, name):
        if role != "row":
            continue
        if where.lower().endswith(("index (available)", "column 'available'")):
            available = dates
        elif reference is None:
            reference = dates
    return available, reference


def _unknown_at(obj, cut, name: str) -> np.ndarray | None:
    """Rows of an extra that were not known at ``cut``; None if the extra has no dates."""
    available, reference = _row_dates(obj, name)
    dates = reference if available is None else available
    if dates is None:
        return None
    limit = pd.Timestamp(cut).normalize() + pd.Timedelta(days=1)
    return np.asarray(dates >= limit) | np.asarray(dates.isna())


def _scramble_values(column: pd.Series, mask: np.ndarray, kind: str,
                     rng: np.random.Generator) -> pd.Series:
    values = column.to_numpy()[mask]
    numeric = pd.api.types.is_numeric_dtype(column.dtype)
    boolean = pd.api.types.is_bool_dtype(column.dtype)
    out = column.copy()
    if kind == "nan":
        out = out.astype(float) if numeric else out.astype(object)
        out.iloc[mask] = np.nan if numeric else None
        return out
    if not numeric or (kind == "shuffle" and len(values) > 1):
        new = rng.permutation(values)
    elif boolean:
        new = ~values.astype(bool)
    elif kind == "flip":
        new = -column[mask].astype(float).to_numpy()
        out = out.astype(float)
    else:
        x = column[mask].astype(float).to_numpy()
        spread = np.nanstd(column.astype(float).to_numpy()) or 1.0
        new = x * _factor(rng, len(x)) + spread * rng.normal(0, 3, len(x))
        out = out.astype(float)
    out.iloc[mask] = new
    return out


def scramble_extra(obj, cut, kind: str, rng: np.random.Generator, name: str = "extra"):
    """``obj`` with the values of the rows unknown at ``cut`` replaced (dates stay)."""
    mask = _unknown_at(obj, cut, name)
    if mask is None or not mask.any():
        return obj.copy()
    if isinstance(obj, pd.Series):
        return _scramble_values(obj, mask, kind, rng)
    out = obj.copy()
    dated = {where for where, _, _ in date_fields(obj, name)}
    for j, column in enumerate(obj.columns):
        if str(column).lower() in DATE_COLUMNS or f"{name} column {column!r}" in dated:
            continue  # dates say when a row is known; they stay
        out.isetitem(j, _scramble_values(obj.iloc[:, j], mask, kind, rng))
    return out


# ------------------------------------------------------------------------------ the probe
def _weights(signal: Callable, panel: Panel, params: dict) -> pd.DataFrame:
    out = signal(panel, **params)
    if not isinstance(out, pd.DataFrame) or not isinstance(out.index, pd.DatetimeIndex):
        raise TypeError("a signal returns a weights frame with a DatetimeIndex")
    return out.sort_index().astype(float)


def _changed(a: pd.DataFrame, b: pd.DataFrame) -> tuple[pd.Timestamp, float] | None:
    """First date whose row differs between the two weight frames, and the largest gap."""
    rows = a.index.union(b.index)
    cols = a.columns.union(b.columns)
    x = a.reindex(index=rows, columns=cols).to_numpy()
    y = b.reindex(index=rows, columns=cols).to_numpy()
    gap = np.abs(x - y)
    differs = ~((gap <= TOLERANCE) | (np.isnan(x) & np.isnan(y)))
    differs |= (~rows.isin(a.index) | ~rows.isin(b.index))[:, None]  # a row came or went
    if not differs.any():
        return None
    first = rows[int(np.argmax(differs.any(axis=1)))]
    finite = gap[np.isfinite(gap)]
    return first, float(finite.max()) if len(finite) else float("nan")


def _choose_cuts(weights: pd.DataFrame, panel: Panel, cuts: int,
                 rng: np.random.Generator) -> list[pd.Timestamp]:
    """One decision date out of each of ``cuts`` equal stretches (every other one moved to the
    last decision of its month, where calendar rules peek), plus days on which a price is missing
    inside a series (where backward filling peeks) and, for extras with an ``available`` column,
    days on which a row is dated but not yet published."""
    index = panel.prices.index
    decided = weights.index[weights.notna().any(axis=1)].intersection(index)
    if not len(decided):
        raise ValueError("the signal gave no weight row on any price date")
    usable = decided[decided < index[-1]]
    usable = usable if len(usable) else decided
    for narrowed in (usable[usable >= panel.eval_start],
                     usable[usable <= index[max(len(index) - 1 - MIN_ROWS_AFTER, 0)]]):
        usable = narrowed if len(narrowed) else usable
    stretches = np.array_split(np.arange(len(usable)), min(cuts, len(usable)))
    chosen = [usable[int(rng.choice(stretch))] for stretch in stretches]
    for i in range(1, len(chosen), 2):
        same = usable[(usable.year == chosen[i].year) & (usable.month == chosen[i].month)]
        chosen[i] = same[-1]
    has = panel.prices.notna()
    hole = (~has & has.cummax() & has[::-1].cummax()[::-1]).any(axis=1)
    holes = usable[hole.reindex(usable).to_numpy()]
    if len(holes):
        chosen += [holes[i] for i in rng.choice(len(holes), min(2, len(holes)), replace=False)]
    for name, obj in panel.extra.items():
        available, reference = _row_dates(obj, name)
        if available is None or reference is None:
            continue
        gaps = []
        for dated, published in zip(reference, available, strict=True):
            between = usable[(usable >= dated) & (usable < published)]
            if len(between):
                gaps.append(between[-1])
        if gaps:
            chosen += [gaps[i] for i in rng.choice(len(gaps), min(2, len(gaps)), replace=False)]
    return sorted(set(chosen))


def _shortened(panel: Panel, cut) -> Panel:
    """The panel as it was at the close of ``cut``: later rows are not there at all."""
    prices = panel.prices.loc[:cut]
    extra = {}
    for name, obj in panel.extra.items():
        late = _unknown_at(obj, cut, name)
        extra[name] = obj if late is None else obj[~late]
    return Panel(prices=prices, rf=panel.rf.loc[:cut], dataset=panel.dataset, kind="probe",
                 candidate=panel.candidate, eval_start=min(panel.eval_start, prices.index[-1]),
                 eval_end=prices.index[-1], extra=extra, ppy=panel.ppy, static=panel.static,
                 token=_TOKEN)


def _warnings(signal, panel: Panel, params: dict, base: pd.DataFrame, dates: list) -> list[str]:
    """What the scrambling cannot decide: use of the panel's END, and undeclared publication."""
    out = []
    for name, obj in panel.extra.items():
        available, reference = _row_dates(obj, name)
        if available is None and reference is not None:
            out.append(f"extra {name!r} has no 'available' date: its rows are taken as known on "
                       "the date they carry. Check that this is true")
    for cut in dates:
        try:
            short = _weights(signal, _shortened(panel, cut), params)
        except Exception as exc:
            out.append(f"the signal fails on data that ends on {cut.date()}: "
                       f"{type(exc).__name__}: {exc}")
            break
        differs = _changed(base.loc[:cut], short.loc[:cut])
        if differs is not None:
            out.append(f"weights of {differs[0].date()} change when the data ends on "
                       f"{cut.date()}: the signal uses where the data ends (harmless only if it "
                       "asks the exchange calendar which day is the last of a month)")
            break
    return out


def lookahead(signal: Callable, panel: Panel, params: dict, cuts: int = 12,
              seed: int = 0) -> ProbeResult:
    """Run ``signal(panel, **params)`` on changed futures and compare the past weight rows.

    ``warnings`` lists what this cannot decide by itself: the weights differ when the data simply
    ends at the cut, or an extra gives no ``available`` date. Read them before you go on."""
    rng = np.random.default_rng(seed)

    def copy(prices=None, extra=None):
        return panel.with_prices(
            panel.prices.copy() if prices is None else prices,
            {k: v.copy() for k, v in panel.extra.items()} if extra is None else extra,
        )

    base = _weights(signal, copy(), params)
    if _changed(base, _weights(signal, copy(), params)) is not None:
        raise ValueError("the signal is not deterministic: two runs on the same data differ")
    dates = _choose_cuts(base, panel, cuts, rng)
    differences, errors, reacts = [], [], False
    for cut in dates:
        for kind in KINDS:
            changed = copy(
                scramble_prices(panel.prices, cut, kind, rng),
                {k: scramble_extra(v, cut, kind, rng, k) for k, v in panel.extra.items()},
            )
            try:
                new = _weights(signal, changed, params)
            except Exception as exc:  # reported: an unprobed case is not a pass
                errors.append({"cut": str(cut.date()), "kind": kind,
                               "error": f"{type(exc).__name__}: {exc}"})
                continue
            past = _changed(base.loc[:cut], new.loc[:cut])
            if past is not None:
                differences.append({"date": str(past[0].date()), "cut": str(cut.date()),
                                    "kind": kind, "max_abs": past[1]})
            later = _changed(base.loc[cut + pd.Timedelta(days=1):],
                             new.loc[cut + pd.Timedelta(days=1):])
            reacts = reacts or later is not None

    reacts_to, not_probed = {}, []
    for name in ("prices", *panel.extra):
        if name != "prices" and _unknown_at(panel.extra[name], dates[0], name) is None:
            not_probed.append(name)
            continue
        reacts_to[name] = False
        for kind in ("scale", "flip", "shuffle"):
            prices = scramble_prices(panel.prices, dates[0], kind, rng) \
                if name == "prices" else None
            extra = None
            if name != "prices":
                extra = {k: scramble_extra(v, dates[0], kind, rng, k) if k == name else v.copy()
                         for k, v in panel.extra.items()}
            try:
                if _changed(base, _weights(signal, copy(prices, extra), params)) is not None:
                    reacts_to[name] = True
                    break
            except Exception:  # already covered by the loop above
                continue

    blocking = [e for e in errors if e["kind"] != "nan"]  # all-NaN futures may break honest code
    first = min(differences, key=lambda d: (d["date"], d["cut"])) if differences else None
    return ProbeResult(
        passed=not differences and not blocking, reacts=reacts, first_difference=first,
        cuts=[str(d.date()) for d in dates], differences=differences, errors=errors,
        reacts_to=reacts_to, not_probed=not_probed,
        warnings=_warnings(signal, panel, params, base, dates),
    )
