"""Loaders for the store audit (``ext/store_audit/clean``; build with ``build_store_audit.py``).

These are data-quality filters, not signals. The verdicts were reached in December 2026 with
hindsight: use them to remove bad input, never as information a strategy could have had.
Dates are exchange dates; ``end`` of a membership interval is exclusive.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parents[3]))

from common import ext_root, read_clean  # noqa: E402

from quantdesk import store  # noqa: E402
from quantdesk.refdata import apply_ticker_changes  # noqa: E402

DS = "store_audit"


def bad_price_ranges(action: str | None = None) -> pd.DataFrame:
    """Ranges to drop (``action="exclude"``) or treat with care (``"caution"``).

    Columns: ticker, start, end (both inclusive), issue, action, evidence. The list covers S&P
    500 / Nasdaq-100 members and ETFs only and is not complete for spin-off adjustment errors.
    """
    out = read_clean(DS, "bad_price_ranges")
    return out if action is None else out[out["action"] == action].reset_index(drop=True)


def wrong_company_series() -> pd.DataFrame:
    """Member intervals whose store file is another company's series (curated, cited rows).

    ``verdict`` is ``wrong`` (checked) or ``suspicious`` (legal successor, not checked);
    ``series_is`` names what the file holds; ``recover_from`` names a store file that does hold
    the member's history, if one was found. ``end`` is exclusive.
    """
    return read_clean(DS, "wrong_company_series")


def recovery_map() -> pd.DataFrame:
    """Member history found under another store ticker. ``basis``: ``iex`` (same closes as an
    independent source), ``filing`` (cited price) or ``inferred`` (rename and price level)."""
    return read_clean(DS, "recovery_map")


def member_coverage(index: str = "sp500") -> pd.DataFrame:
    """Month-end share of point-in-time members with a close in the last five sessions.

    ``share`` as the membership file resolves today, ``share_clean`` without wrong-company
    series, ``share_recovered`` also with the recovery map. ``index``: ``sp500`` or ``ndx100``.
    """
    return read_clean(DS, f"member_coverage_{index}").set_index("date")


def _membership(index: str, store_root) -> pd.DataFrame:
    if index == "sp500":
        m = store.read_membership(store_root)
    elif index == "ndx100":
        m = pd.read_csv(store.meta_dir(store_root) / "ndx100_membership.csv",
                        dtype={"ticker": str}, keep_default_na=False)
        m["start"] = pd.to_datetime(m["start"])
        m["end"] = pd.to_datetime(m["end"].replace("", None))
        m = apply_ticker_changes(m)
    else:
        raise ValueError("index must be 'sp500' or 'ndx100'")
    return m


def filter_members(membership: pd.DataFrame, date, index: str, wrong: pd.DataFrame,
                   recovery: pd.DataFrame | None = None) -> list[str]:
    """Pure part of :func:`clean_members_on`. ``membership`` needs ticker, start, end, orig."""
    d = pd.Timestamp(date)
    live = membership[(membership["start"] <= d)
                      & (membership["end"].isna() | (membership["end"] > d))]
    pairs = dict(zip(live["orig"], live["ticker"], strict=True))
    w = wrong[(wrong["index"] == index) & (wrong["verdict"] == "wrong")
              & (wrong["start"] <= d) & (wrong["end"] > d)]
    bad = set(w["label"])
    out = {label: t for label, t in pairs.items() if label not in bad}
    if recovery is not None:
        r = recovery[(recovery["index"] == index) & (recovery["start"] <= d)
                     & (recovery["end"].isna() | (recovery["end"] > d))]
        out.update({x.label: x.file for x in r.itertuples() if x.label in pairs})
    return sorted(set(out.values()))


def clean_members_on(date, index: str = "sp500", *, recover: bool = False,
                     store_root=None) -> list[str]:
    """Store tickers of the members on ``date`` with wrong-company series removed.

    Membership is point in time (the file's ``start`` is the first session in the index; changes
    were announced a median 7 to 10 days earlier, which this does not use). ``recover=True``
    swaps in the file that holds the member's history where one was found. Members with no data
    are still listed: check for prices before using a name. The S&P file has no change after
    2026-08-18.
    """
    root = store_root or ext_root().parent
    return filter_members(_membership(index, root), date, index, wrong_company_series(),
                          recovery_map() if recover else None)
