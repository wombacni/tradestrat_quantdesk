"""Can index change lists carry the fund holdings back before 2019? Read only, no network.

    python scripts/data/smid_walkback_check.py [--store data/store]

Starts from a fund's Form N-PORT holdings about three years after its first report, undoes the
index changes of ``ext/index_changes_zenodo`` (local use only) back to the first report, and
compares the result by symbol with the holdings actually reported then. Plan and findings:
``docs/research/notes/stock_universe_data.md``.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

FUNDS = {"MidCap 400": "IJH", "SmallCap 600": "IJR", "Russell 1000": "IWB",
         "Russell 2000": "IWM"}
ANCHOR = pd.Timestamp("2022-10-05")


def change_dates(changes: pd.DataFrame) -> pd.Series:
    """Dated rows keep their day; quarterly rows ("10/1 - 12/31/2022") get the range's end."""
    end = changes["date_text"].str.extract(r"-\s*(\d+/\d+/\d{4})")[0]
    return pd.to_datetime(changes["date"], errors="coerce").fillna(
        pd.to_datetime(end, errors="coerce"))


def walk_back(members: set, changes: pd.DataFrame, first: pd.Timestamp,
              last: pd.Timestamp) -> set:
    """Members at ``first``, given those at ``last`` and the changes (column ``d``) between."""
    cur = set(members)
    inside = changes[(changes["d"] > first) & (changes["d"] <= last)]
    for _, day in inside.sort_values("d", ascending=False).groupby("d", sort=False):
        cur -= set(day["added"].dropna())
        cur |= set(day["removed"].dropna())
    return cur


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--store", default="data/store")
    ext = Path(ap.parse_args().store) / "ext"
    changes = pd.read_parquet(ext / "index_changes_zenodo" / "clean" / "changes.parquet")
    changes["d"] = change_dates(changes)
    held = pd.read_parquet(ext / "sec_nport_holdings" / "clean" / "etf_holdings.parquet")
    held = held[held["asset_category"] == "EC"].assign(
        day=lambda x: pd.to_datetime(x["report_date"]))
    for name, fund in FUNDS.items():
        x = changes[changes["file"].str.contains(name)]
        g = held[held["fund"] == fund]
        first, last = g["day"].min(), g.loc[g["day"] <= ANCHOR, "day"].max()
        then = set(g.loc[g["day"] == first, "map_ticker"].dropna())
        later = set(g.loc[g["day"] == last, "map_ticker"].dropna())
        got = walk_back(later, x, first, last)
        print(f"{fund}: {first.date()} from {last.date()}: holdings {len(then)}, walked back "
              f"{len(got)}, both {len(got & then)}, of holdings found "
              f"{len(got & then) / len(then):.1%}, "
              f"Jaccard {len(got & then) / len(got | then):.3f}, "
              f"without the changes {len(later & then) / len(later | then):.3f}")


if __name__ == "__main__":
    main()
