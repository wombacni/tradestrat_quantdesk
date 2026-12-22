"""Daily data of the large-cap stock tests, as ``bench.guard`` wants it (used by ``mom_div``;
general enough for ``loser_eom``).

``fetch(start, end)`` returns

prices
    Total-return levels (``close`` of ``data/store/daily``, split and dividend adjusted, with the
    single broken spin-off days of ``price_corrections.yaml`` repaired) of every store ticker that
    is a clean member at any date up to ``end``, plus ``SPY`` (``ext/etf_daily`` adj_close).
    Calendar: the dates of the store's SPY file (it starts on 3 January 2000).
rf
    Daily T-bill return (``tbill_daily`` on DTB3 by observation date).
extra
    ``member``          bool, date x ticker: ``clean_members_on(date, recover=True)``
    ``close_raw``       close as traded (for price filters and whole shares)
    ``dollar_volume``   adjusted close x volume of the day (clarification C5.2, as first frozen:
                        it shrinks old days by dividends paid later)
    ``dollar_volume_traded``
                        what changed hands on the day: ``close_raw`` x volume over the split ratios
                        the vendor applied after it (``later_split_product``; clarification C11,
                        the deciding series)
    ``factors``         adj_close of SPY, IWM, IWD, IWF
    ``tbill``           the same numbers as ``rf``, so that the look-ahead probe scrambles them

Nothing dated after ``end`` is in the result. Membership intervals and the curated data-quality
tables are applied only to dates up to ``end``. One thing is computed from later rows, and only
there: how many of today's shares one share of a day has become (``later_split_product``), because
the store's volume is on today's share basis. It takes hindsight out of the volume column, and no
price, date or return of a later row leaves that function.
"""

from __future__ import annotations

import sys
import warnings
from fractions import Fraction
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
for _p in (str(ROOT / "scripts" / "nl" / "data"), str(ROOT / "scripts" / "nl"), str(ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import loaders_store_audit as audit  # noqa: E402
import loaders_xasset  # noqa: E402

from quantdesk import store  # noqa: E402
from quantdesk.strategies.momentum_rotation import tbill_daily  # noqa: E402

CORRECTIONS = HERE / "price_corrections.yaml"
VOLUME_SPLITS = HERE / "volume_splits.yaml"  # split entries hidden behind a distribution
FACTOR_ETFS = ("SPY", "IWM", "IWD", "IWF")
BENCH = "SPY"
_PRICE_COLUMNS = ("open", "high", "low", "close")

# How a split entry of the vendor is recognised in close / close_raw (``split_ratio``). These are
# tolerances of the data format, not parameters of a rule.
SPLIT_MIN_STEP = 0.0089   # a smaller step is a dividend: no split entry under 0.9% is recognised
RATIO_EXACT = 2e-6        # relative distance to a ratio of two small whole numbers
DECIMAL_EXACT = 6e-7      # relative distance to a 3-decimal (large steps: 4-decimal) ratio
CASH_EXACT = 6e-7         # the same distance to a whole number of cents paid per share


def store_root(path=None) -> Path:
    """Explicit argument, else env QUANTDESK_STORE, else the store of the main checkout."""
    import os

    chosen = path or os.environ.get("QUANTDESK_STORE")
    return Path(chosen) if chosen else audit.ext_root().parent


# ------------------------------------------------------------------ price corrections
def load_corrections(path: Path = CORRECTIONS) -> dict[str, list[dict]]:
    """The frozen copy of commit 08bae81, by ticker."""
    entries = yaml.safe_load(Path(path).read_text())["corrections"]
    out: dict[str, list[dict]] = {}
    for one in entries:
        out.setdefault(one["ticker"], []).append({**one, "date": pd.Timestamp(one["date"])})
    return out


def apply_corrections(frame: pd.DataFrame, entries: list[dict]) -> pd.DataFrame:
    """One ticker's daily frame (needs ``close`` and ``close_raw``) with the entries applied.

    ``set_return`` / ``neutral``: all EARLIER adjusted prices are multiplied by one constant so
    that the close-to-close return of ``date`` is ``value`` (0 for ``neutral``); ``close_raw``
    and volume stay. ``set_value``: the level of ``date`` (``close_raw`` too). ``drop_row``: the
    row goes. A date after the last row is left out quietly (the frame was cut there), another
    date that is not in the frame with a warning.
    """
    out = frame.copy()
    for one in sorted(entries, key=lambda e: e["date"]):
        day, action = one["date"], one["action"]
        if not len(out) or day > out.index[-1]:
            continue
        if day not in out.index:
            warnings.warn(f"price correction {one.get('ticker')} {day.date()}: date not in the "
                          "file", stacklevel=2)
            continue
        if action == "drop_row":
            out = out.drop(index=day)
        elif action == "set_value":
            out.loc[day, "close"] = one["value"]
            out.loc[day, "close_raw"] = one["value"]
            for column in ("open", "high", "low"):
                if column in out.columns and column in one:
                    out.loc[day, column] = one[column]
        elif action in ("set_return", "neutral"):
            before = out["close"].loc[out.index < day].dropna()
            if not len(before):
                continue  # nothing earlier: there is no return to repair
            value = 0.0 if action == "neutral" else float(one["value"])
            factor = out.at[day, "close"] / ((1.0 + value) * before.iloc[-1])
            if not np.isfinite(factor) or factor <= 0:
                raise ValueError(f"price correction {one.get('ticker')} {day.date()}: factor "
                                 f"{factor}")
            columns = [c for c in _PRICE_COLUMNS if c in out.columns]
            out.loc[out.index < day, columns] *= factor
        else:
            raise ValueError(f"unknown correction action {action!r}")
    return out


def read_stock(ticker: str, end, corrections: dict | None, root=None) -> pd.DataFrame:
    """close (adjusted), close_raw and volume of one store file up to ``end``; empty if there
    is no file."""
    d = store.read_daily_one(ticker, store_root(root))
    d = d.loc[:pd.Timestamp(end)]
    if corrections and ticker in corrections and len(d):
        d = apply_corrections(d, corrections[ticker])
    return d[["close", "close_raw", "volume"]]


# ------------------------------------------------------------------ shares actually traded
def split_ratio(step: float, raw_before: float) -> float | None:
    """The split entry behind one step of adjusted / traded price, or None (cash, or unexplained).

    ``step`` is (adjusted ratio) / (traded ratio) of two consecutive rows. A split entry of the
    vendor (splits, reverse splits, stock dividends, and the spin-offs it books as a split, such
    as 2.376 for eBay in 2015) gives exactly its ratio: two small whole numbers or a short decimal.
    A distribution booked as cash gives ``raw_before / (raw_before - cash)``, whose implied cash is
    a whole number of cents. A day with both is neither and returns None.
    """
    if not np.isfinite(step) or step <= 0 or abs(step - 1.0) < SPLIT_MIN_STEP:
        return None
    up = max(step, 1.0 / step)
    small = Fraction(up).limit_denominator(10)
    if abs(up / float(small) - 1.0) <= RATIO_EXACT:
        return float(small if step > 1.0 else 1 / small)
    ratio = round(step, 4 if step >= 1.15 or step < 1.0 else 3)
    if abs(step / ratio - 1.0) > DECIMAL_EXACT:
        return None
    if step > 1.0:
        cash = raw_before * (1.0 - 1.0 / step)
        if abs(cash - round(cash, 2)) / raw_before * step <= CASH_EXACT:
            return None
    return ratio


def split_steps(close: pd.Series, close_raw: pd.Series) -> pd.DataFrame:
    """Every step of adjusted / traded price of at least ``SPLIT_MIN_STEP`` in one name: columns
    ``step``, ``raw_before`` and ``ratio`` (the split entry; NaN: none), indexed by the first day
    of the new basis. Rows without both prices are skipped."""
    both = pd.concat([close, close_raw], axis=1, keys=["adjusted", "traded"])
    both = both[(both > 0).all(axis=1)]
    before = both.shift(1)
    step = (both["adjusted"] / before["adjusted"]) / (both["traded"] / before["traded"])
    days = step.index[(step - 1.0).abs() >= SPLIT_MIN_STEP]
    out = pd.DataFrame({"step": step[days], "raw_before": before["traded"][days]}, index=days)
    out["ratio"] = [np.nan if r is None else r
                    for r in (split_ratio(float(a), float(b))
                              for a, b in zip(out["step"], out["raw_before"], strict=True))]
    return out


def load_volume_splits(path: Path = VOLUME_SPLITS) -> dict[str, list[tuple]]:
    """{ticker: [(date, ratio), ...]} of the split entries that the prices do not show alone."""
    out: dict[str, list[tuple]] = {}
    for one in yaml.safe_load(Path(path).read_text())["splits"]:
        out.setdefault(one["ticker"], []).append((pd.Timestamp(one["date"]), float(one["ratio"])))
    return out


def later_split_product(ticker: str, end, root=None) -> pd.Series:
    """For every row of the store file up to ``end``: the product of the split ratios the vendor
    applied after that day, up to the end of the FILE. The store's volume is on that basis, so
    volume / this = the shares that traded on the day.

    This is the one place that reads rows after ``end`` (close and close_raw only, clarification
    C11): a split that came later is already in the stored volume, and only this number takes it
    out again. Nothing else of those rows leaves the function. It reads the file as the vendor
    delivered it (no price corrections): the volume basis is the vendor's. The result does not
    depend on ``end``.
    """
    full = store.read_daily_one(ticker, store_root(root))[["close", "close_raw"]]
    if not len(full):
        return pd.Series(dtype=float)
    on_day = split_steps(full["close"], full["close_raw"])["ratio"].reindex(full.index)
    on_day = on_day.fillna(1.0)
    for day, ratio in load_volume_splits().get(ticker, []):
        if day in on_day.index:
            on_day[day] = ratio
    after = on_day[::-1].cumprod()[::-1].shift(-1, fill_value=1.0)
    return after.loc[: pd.Timestamp(end)]


# ------------------------------------------------------------------ membership
def membership_frame(days: pd.DatetimeIndex, index: str = "sp500", *, recover: bool = True,
                     root=None) -> pd.DataFrame:
    """date x ticker (bool): ``clean_members_on(date, index, recover=recover)`` for every date.

    Membership changes only where an interval of one of the three tables begins or ends, so the
    function of the audit loader is evaluated once per stretch between two such days.
    """
    members = audit._membership(index, store_root(root))
    wrong = audit.wrong_company_series()
    recovery = audit.recovery_map() if recover else None
    bounds = [members["start"], members["end"].dropna()]
    for table in (wrong, recovery):
        if table is not None:
            own = table[table["index"] == index]
            bounds += [own["start"], own["end"].dropna()]
    bounds = np.unique(pd.concat(bounds).to_numpy().astype("datetime64[ns]"))
    segment = np.searchsorted(bounds, days.to_numpy().astype("datetime64[ns]"), side="right")
    names_of = {}
    for s in np.unique(segment):
        first = days[int(np.argmax(segment == s))]
        names_of[s] = audit.filter_members(members, first, index, wrong, recovery)
    tickers = sorted(set().union(*names_of.values()))
    column = {t: j for j, t in enumerate(tickers)}
    flags = np.zeros((len(days), len(tickers)), dtype=bool)
    for s, names in names_of.items():
        flags[np.ix_(segment == s, [column[t] for t in names])] = True
    return pd.DataFrame(flags, index=days, columns=tickers)


def calendar(end, root=None) -> pd.DatetimeIndex:
    """The sessions of the panel: dates with a SPY close in the store, up to ``end``."""
    spy = store.read_daily_one("SPY", store_root(root))["close"].dropna()
    return pd.DatetimeIndex(spy.loc[:pd.Timestamp(end)].index, name="date")


# ------------------------------------------------------------------ the panel
def fetch(start, end, *, corrected: bool = True, index: str = "sp500", root=None) -> dict:
    """``{"prices", "rf", "extra"}`` for ``bench.guard`` (see the module text)."""
    end = pd.Timestamp(end)
    days = calendar(end, root)
    if start is not None:
        days = days[days >= pd.Timestamp(start)]
    member = membership_frame(days, index, root=root)
    corrections = load_corrections() if corrected else None
    close, raw, volume, later = {}, {}, {}, {}
    for ticker in member.columns:
        d = read_stock(ticker, end, corrections, root)
        d = d.reindex(days)
        if d["close"].notna().any():
            close[ticker], raw[ticker], volume[ticker] = d["close"], d["close_raw"], d["volume"]
            later[ticker] = later_split_product(ticker, end, root).reindex(days)
    names = sorted(close)
    close = pd.DataFrame({t: close[t] for t in names}, index=days)
    raw = pd.DataFrame({t: raw[t] for t in names}, index=days)
    volume = pd.DataFrame({t: volume[t] for t in names}, index=days)
    later = pd.DataFrame({t: later[t] for t in names}, index=days)

    etf = loaders_xasset.load_etf_panel("adj_close", list(FACTOR_ETFS), end=str(end.date()))
    etf = etf.reindex(days)[list(FACTOR_ETFS)]
    etf.columns.name = None
    etf.index.name = "date"
    rates = store.read_rates(store_root(root)).loc[:end]
    rf = tbill_daily(rates, days)
    rf.index.name = "date"

    prices = close.copy()
    prices[BENCH] = etf[BENCH]
    return {
        "prices": prices,
        "rf": rf,
        "extra": {
            "member": member[names],
            "close_raw": raw,
            "dollar_volume": close * volume,
            "dollar_volume_traded": raw * volume / later,
            "factors": etf,
            "tbill": rf.rename("tbill"),
        },
    }


def fetch_uncorrected(start, end) -> dict:
    """The check of clarification C5.1: the same without the price corrections."""
    return fetch(start, end, corrected=False)
