"""Data panels: everything a signal may see, with its kind (synthetic, dev, locked, ...).

``prices`` are total-return levels (date x instrument), ``rf`` the daily T-bill return as a
decimal. A panel built on real data ("dev", "locked", "replication") can only come from
``bench.guard``; "probe" panels (scrambled futures) only from :meth:`Panel.with_prices`. The
private token below is a seat belt against mistakes, not a security measure: anyone who wants to
get around it can.
"""

from __future__ import annotations

import hashlib
import re
from collections.abc import Mapping
from dataclasses import InitVar, dataclass, field
from datetime import date

import numpy as np
import pandas as pd

KINDS = ("synthetic", "dev", "side", "locked", "replication", "probe")
SYNTHETIC_DATASET = "synthetic"
SYNTHETIC_PREFIX = "SYN"
#: columns that say when a row's value refers to, or when it became known
DATE_COLUMNS = ("available", "date")
MAX_DAILY_RF = 0.01  # a larger rate is annual or percent by mistake (monthly: in proportion)

_TOKEN = object()  # held by this module and guard.py only


class PanelError(ValueError):
    """The panel would be invalid (or was built the wrong way)."""


# ------------------------------------------------------------------ finding dates in a table
def _to_dates(values, where: str) -> pd.DatetimeIndex | None:
    """``values`` as timestamps if they hold dates, else None (periods count at their end)."""
    a = pd.Index(values)
    if isinstance(a, pd.PeriodIndex):
        a = a.to_timestamp(how="end")
    elif not isinstance(a, pd.DatetimeIndex):
        first = next((v for v in a if pd.api.types.is_scalar(v) and pd.notna(v)), None)
        if not isinstance(first, (date, np.datetime64, pd.Period)):
            return None
        try:
            a = pd.DatetimeIndex([v.end_time if isinstance(v, pd.Period) else v for v in a])
        except (TypeError, ValueError) as exc:
            raise PanelError(f"{where}: dates that cannot be read ({exc})") from exc
    if a.tz is not None:
        raise PanelError(f"{where}: timezone-aware dates; give local calendar dates without tz")
    return a


def _named_dates(values, where: str) -> pd.DatetimeIndex:
    """A column or level called ``date`` / ``available``: it must be readable as dates."""
    got = _to_dates(values, where)
    if got is not None:
        return got
    a = pd.Index(values)
    if len(a) and pd.api.types.is_numeric_dtype(a.dtype):
        raise PanelError(f"{where}: numbers in a date column; convert to datetime first")
    try:
        got = pd.DatetimeIndex(pd.to_datetime(a))
    except (TypeError, ValueError) as exc:
        raise PanelError(f"{where}: not readable as dates ({exc})") from exc
    if got.tz is not None:
        raise PanelError(f"{where}: timezone-aware dates; give local calendar dates without tz")
    return got


_TEXT_DATE = re.compile(r"\s*(19|20)\d{2}[-/.]?(0[1-9]|1[0-2])([-/.]?[0-3]\d)?(\D.*)?$")


def text_dates(obj: pd.DataFrame | pd.Series, name: str = "table") -> list[str]:
    """Places that seem to hold dates as text or integers (2020-01-31, 202001, 20200131): the
    guard cannot cut on them. Judged by the values, all of which must look like a date."""
    def named(label) -> bool:  # these are read as dates whatever their type, see date_fields
        return str(label).strip().lower() in DATE_COLUMNS

    levels = [obj.index.get_level_values(i) for i in range(obj.index.nlevels)]
    fields = [(f"{name} index", level) for level in levels if not named(level.name)]
    if isinstance(obj, pd.Series):
        fields.append((f"{name} values", pd.Index(obj)))
    else:
        fields.append((f"{name} column labels", obj.columns.get_level_values(0)))
        fields += [(f"{name} column {c!r}", pd.Index(obj.iloc[:, j]))
                   for j, c in enumerate(obj.columns) if not named(c)]
    out = []
    for where, values in fields:
        if pd.api.types.is_float_dtype(values.dtype) or isinstance(values, pd.DatetimeIndex):
            continue
        seen = [str(v) for v in values.dropna().unique()[:200]]
        if len(seen) and all(_TEXT_DATE.match(v) for v in seen):
            out.append(where)
    return out


def date_fields(obj: pd.DataFrame | pd.Series, name: str = "table"
                ) -> list[tuple[str, str, pd.DatetimeIndex]]:
    """Every place of ``obj`` that holds dates, as ``(where, role, dates)``.

    ``role`` is "row" for the index and for columns named ``date`` / ``available`` (they date the
    row, so the guard may cut on them), "other" for every other datetime column or value. Column
    labels that are dates (wide tables) are reported with the role "labels".
    """
    out: list[tuple[str, str, pd.DatetimeIndex]] = []
    idx = obj.index
    for i in range(idx.nlevels):
        level = idx.get_level_values(i)
        label = level.name if level.name is not None else f"level {i}"
        where = f"{name} index ({label})"
        if str(level.name).strip().lower() in DATE_COLUMNS:
            out.append((where, "row", _named_dates(level, where)))
        elif (got := _to_dates(level, where)) is not None:
            out.append((where, "row", got))
    if isinstance(obj, pd.Series):
        if (got := _to_dates(obj, f"{name} values")) is not None:
            out.append((f"{name} values", "other", got))
        return out
    if (got := _to_dates(obj.columns, f"{name} column labels")) is not None:
        out.append((f"{name} column labels", "labels", got))
    for j, col in enumerate(obj.columns):
        where = f"{name} column {col!r}"
        if str(col).strip().lower() in DATE_COLUMNS:
            out.append((where, "row", _named_dates(obj.iloc[:, j], where)))
        elif (got := _to_dates(obj.iloc[:, j], where)) is not None:
            out.append((where, "other", got))
    return out


def rows_after(obj: pd.DataFrame | pd.Series, end, name: str = "table") -> np.ndarray:
    """Mask of the rows dated after ``end`` (index, ``date`` or ``available`` column)."""
    limit = pd.Timestamp(end).normalize() + pd.Timedelta(days=1)
    mask = np.zeros(len(obj), dtype=bool)
    for _, role, dates in date_fields(obj, name):
        if role == "row":
            mask |= np.asarray(dates >= limit)  # NaT compares False
    return mask


def assert_nothing_after(obj: pd.DataFrame | pd.Series, end, name: str = "table") -> None:
    """Raise unless every date anywhere in ``obj`` is on or before ``end``."""
    limit = pd.Timestamp(end).normalize() + pd.Timedelta(days=1)
    for where, _, dates in date_fields(obj, name):
        late = dates[np.asarray(dates >= limit)]
        if len(late):
            raise PanelError(
                f"{where}: {len(late)} value(s) after {pd.Timestamp(end).date()}, "
                f"latest {late.max().date()}"
            )


# -------------------------------------------------------------------------------- the panel
def _check_prices(prices: pd.DataFrame) -> pd.DataFrame:
    if not isinstance(prices, pd.DataFrame) or prices.empty:
        raise PanelError("prices must be a non-empty DataFrame (date x instrument)")
    idx = prices.index
    if not isinstance(idx, pd.DatetimeIndex) or idx.tz is not None or idx.hasnans:
        raise PanelError("prices need a DatetimeIndex without timezone and without NaT")
    if not (idx.is_monotonic_increasing and idx.is_unique):
        raise PanelError("price dates must be sorted and unique")
    if (idx != idx.normalize()).any():
        raise PanelError("price dates must be days, without a time of day")
    cols = prices.columns
    if not cols.is_unique or not all(isinstance(c, str) and c for c in cols):
        raise PanelError("instrument names must be unique non-empty strings")
    if not all(pd.api.types.is_numeric_dtype(t) and not pd.api.types.is_bool_dtype(t)
               for t in prices.dtypes):
        raise PanelError("prices must be numbers")
    p = prices.astype(float)
    values = p.to_numpy()
    bad = ~np.isnan(values) & ~(np.isfinite(values) & (values > 0))
    if bad.any():
        i, j = np.argwhere(bad)[0]
        raise PanelError(
            f"prices must be positive or NaN: {values[i, j]} for {cols[j]} on {idx[i].date()}"
        )
    return p  # astype returns a new object: later edits of the input do not reach the panel


def _check_rf(rf: pd.Series, index: pd.DatetimeIndex, ppy: int) -> pd.Series:
    if not isinstance(rf, pd.Series) or not rf.index.equals(index):
        raise PanelError("rf must be a Series on exactly the price dates")
    r = rf.astype(float)
    if not np.isfinite(r.to_numpy()).all():
        raise PanelError("rf must be complete (no NaN)")
    if (r.abs() > MAX_DAILY_RF * max(1.0, 252 / ppy)).any():
        raise PanelError("rf must be a daily decimal return, or one per period of the data "
                         "(this looks annualised or percent)")
    return r


@dataclass(frozen=True)
class Panel:
    """Prices, T-bill return and further inputs, all cut at the same last date.

    ``eval_start`` to ``eval_end`` are the days whose results count; earlier rows are warm-up.
    ``rf[t]`` is earned from the close of t-1 to the close of t. ``extra`` values are frames or
    series; no date in them may lie after the last price date.
    """

    prices: pd.DataFrame
    rf: pd.Series
    dataset: str
    kind: str
    candidate: str | None
    eval_start: pd.Timestamp
    eval_end: pd.Timestamp
    extra: Mapping[str, pd.DataFrame | pd.Series] = field(default_factory=dict)
    ppy: int = 252
    grid: Mapping[str, list] | None = None   # locked, replication: the only cells that may run
    static: tuple[str, ...] = ()             # extras declared to carry no date
    execution: str | None = None             # "intraday_1540" where the prereg allows it
    token: InitVar[object] = None

    def __post_init__(self, token):
        if self.kind not in KINDS:
            raise PanelError(f"kind must be one of {KINDS}, got {self.kind!r}")
        if self.kind != "synthetic" and token is not _TOKEN:
            raise PanelError(
                f"a {self.kind!r} panel cannot be built by hand: use bench.guard (real data) or "
                "Panel.with_prices (probes); synthetic data: synthetic_panel()"
            )
        set_ = object.__setattr__
        set_(self, "prices", _check_prices(self.prices))
        if isinstance(self.ppy, bool) or not isinstance(self.ppy, (int, np.integer)) \
                or self.ppy <= 0:
            raise PanelError("ppy must be a positive integer (252 exchange days, 365 crypto, "
                             "12 monthly)")
        set_(self, "rf", _check_rf(self.rf, self.prices.index, self.ppy))
        index = self.prices.index
        if not isinstance(self.dataset, str) or not self.dataset:
            raise PanelError("dataset needs a name")
        if self.kind == "synthetic":
            if self.dataset != SYNTHETIC_DATASET:
                raise PanelError(f"a synthetic panel's dataset is {SYNTHETIC_DATASET!r}")
            wrong = [c for c in self.prices.columns if not c.startswith(SYNTHETIC_PREFIX)]
            if wrong:
                raise PanelError(
                    f"synthetic instruments must start with {SYNTHETIC_PREFIX!r}; got {wrong[:5]} "
                    "(real data goes through bench.guard)"
                )
        elif self.kind != "probe" and not self.candidate:
            raise PanelError(f"a {self.kind!r} panel needs the candidate id")
        extra = dict(self.extra or {})
        for key, obj in extra.items():
            if not isinstance(obj, (pd.DataFrame, pd.Series)):
                raise PanelError(f"extra[{key!r}] must be a DataFrame or Series")
            assert_nothing_after(obj, index[-1], f"extra[{key!r}]")
            extra[key] = obj.copy()
        set_(self, "extra", extra)
        start, end = pd.Timestamp(self.eval_start), pd.Timestamp(self.eval_end)
        if not index[0] <= start <= end <= index[-1]:
            raise PanelError(
                f"need first date <= eval_start <= eval_end <= last date, got {start.date()} and "
                f"{end.date()} for data {index[0].date()} to {index[-1].date()}"
            )
        set_(self, "eval_start", start)
        set_(self, "eval_end", end)
        set_(self, "_fingerprint", self._digest())

    def _digest(self) -> str:
        """Hash of the prices and the T-bill return the engines earn on."""
        out = hashlib.sha256(self.prices.to_numpy().tobytes())
        out.update(self.rf.to_numpy().tobytes())
        return out.hexdigest()

    def assert_unchanged(self) -> None:
        """Raise if a signal wrote into ``prices`` or ``rf``: it would earn on made-up prices."""
        if self._digest() != self._fingerprint:
            raise PanelError("the panel's prices or rf were changed after it was built (a signal "
                             "that writes into panel.prices?): work on a copy")

    def with_prices(self, prices: pd.DataFrame,
                    extra: Mapping[str, pd.DataFrame | pd.Series] | None = None) -> Panel:
        """The same panel with other prices (and extras), of kind "probe": weights only.

        For look-ahead probes: same dates, same instruments. ``extra=None`` keeps the extras.
        """
        if not (prices.index.equals(self.prices.index)
                and prices.columns.equals(self.prices.columns)):
            raise PanelError("probe prices need the same dates and instruments")
        return Panel(
            prices=prices, rf=self.rf, dataset=self.dataset, kind="probe",
            candidate=self.candidate, eval_start=self.eval_start, eval_end=self.eval_end,
            extra=self.extra if extra is None else extra, ppy=self.ppy, static=self.static,
            execution=self.execution,
            token=_TOKEN,
        )


def synthetic_panel(prices: pd.DataFrame, rf: pd.Series | None = None,
                    extra: Mapping | None = None, eval_start=None, ppy: int = 252) -> Panel:
    """A panel of made-up data: instrument names must start with "SYN". ``rf=None`` means zero.

    Results count from ``eval_start`` (default: the first date) to the last date.
    """
    if rf is None:
        rf = pd.Series(0.0, index=prices.index)
    start = prices.index[0] if eval_start is None else eval_start
    return Panel(
        prices=prices, rf=rf, dataset=SYNTHETIC_DATASET, kind="synthetic", candidate=None,
        eval_start=start, eval_end=prices.index[-1], extra=extra or {}, ppy=ppy,
    )
