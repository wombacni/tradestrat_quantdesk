"""Development-period run (2009-2018) of the blind re-implementation on the saved inputs.

Usage: python run_dev.py <data/store directory>   (or set QUANTDESK_STORE)
Reads nl_results/multi_premium/dev_inputs, writes nl_results/multi_premium/reimpl.
The rule code is reimpl.py, unchanged. Every check runs before any statistic.
"""

from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import reimpl as R

FIRST_DECISION = pd.Timestamp("2008-12-31")
DEV_START = pd.Timestamp("2009-01-02")
DEV_END = pd.Timestamp("2018-12-31")
NEXT_SESSION = pd.Timestamp("2019-01-02")  # calendar knowledge only, no data


def read(path: Path) -> pd.DataFrame:
    """The files mix us and ns index resolution; one resolution for everything."""
    frame = pd.read_parquet(path)
    frame.index = pd.DatetimeIndex(frame.index).as_unit("ns")
    return frame


def load(inputs: Path):
    prices = read(inputs / "prices.parquet")
    rf = read(inputs / "rf.parquet")["rf"]
    delisting = json.loads((inputs / "delisting.json").read_text())
    book = json.loads((inputs / "costs.json").read_text())
    theirs = (book["borrow_bps"] / 1e4, book["financing_spread"], book["ppy"], book["lag"])
    assert theirs == (R.SHORT_BORROW, R.FINANCING_SPREAD, R.YEAR, 1), theirs
    assert book["cash"] == "tbill"
    sleeves = {}
    for name in R.ROSTER:  # the variants rb_core_no_gold and mom_div_n30 are not read
        cells = {}
        if name != R.CRYPTO:
            grid = json.loads((inputs / name / "cells.json").read_text())
            for k, params in enumerate(grid):
                cells["_".join(str(v) for v in params.values())] = {
                    "orders": read(inputs / name / f"orders_{k}.parquet"),
                    "held": read(inputs / name / f"held_{k}.parquet"),
                }
        sleeves[name] = {"net": read(inputs / name / "net.parquet")["net"], "cells": cells}
    return prices, rf, sleeves, delisting, book["bps"]


def check_inputs(prices, rf, sleeves) -> None:
    sessions = prices.index
    dated = [prices, rf]
    for sleeve in sleeves.values():
        dated.append(sleeve["net"])
        dated += [cell[part] for cell in sleeve["cells"].values() for part in ("orders", "held")]
    latest = max(x.index.max() for x in dated)
    assert latest <= DEV_END, latest
    assert rf.index.equals(sessions) and rf.notna().all()
    print(f"inputs: {len(dated)} tables, latest date {latest.date()}")

    for name, sleeve in sleeves.items():
        net = sleeve["net"]
        if name == R.CRYPTO:
            days = pd.date_range(net.index[0], DEV_END)
        else:
            days = sessions[sessions >= net.index[0]]
        assert net.index.equals(days) and net.notna().all(), f"{name}: returns missing"
        aligned = 0
        for key, cell in sleeve["cells"].items():
            held, orders = cell["held"], cell["orders"]
            assert held.index.equals(sessions[sessions >= held.index[0]]), (name, key)
            assert not held.isna().any().any(), (name, key)
            # start-of-day weights: an order dated t fills at t+1 and is held[t+2] exactly
            pos = sessions.get_indexer(orders.index)
            assert (pos >= 0).all(), (name, key)
            use = (pos + 2 < len(sessions)) & (orders.index >= held.index[0])
            got = held.reindex(sessions[pos[use] + 2])[orders.columns].to_numpy()
            assert np.allclose(got, orders.to_numpy()[use], rtol=0, atol=1e-9), (name, key)
            aligned += int(use.sum())
        print(
            f"  {name}: a return on every {'calendar day' if name == R.CRYPTO else 'session'} "
            f"from {net.index[0].date()} ({len(net)}); {aligned} order rows equal held[t+2]"
        )


def check_outputs(out) -> None:
    for vol, table in out["shares"].items():
        table = table.loc[:DEV_END]
        first = {
            name: table.index[table[f"sigma_{name}"].notna()][0].date().isoformat()
            for name in R.BUDGETS
        }
        for part in ("target", "before", "share"):
            total = table[[f"{part}_{name}" for name in R.BUDGETS]].sum(axis=1)
            total = total.iloc[1:] if part == "before" else total  # nothing held at first
            assert np.allclose(total, 1.0, rtol=0, atol=1e-12), (vol, part)
        print(f"{vol}: present from {first}; {len(table)} months, shares sum to 1")
    for name, cell in out["cells"].items():
        orders, weights, net = cell["orders"], cell["weights"], cell["net"]
        assert orders.index[0] == FIRST_DECISION, (name, orders.index[0])
        assert weights.index[0] == DEV_START == net.index[0], name
        assert not weights.iloc[0].any() and weights.iloc[1].any(), name
        assert net.index[-1] == DEV_END and net.notna().all(), name
    print("first order decided 2008-12-31, filled 2009-01-02, nothing held before: yes")


def save(out, folder: Path) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    daily = {}
    for name, cell in {**out["cells"], "average": out["average"]}.items():
        daily[f"{name}_net"] = cell["net"]
        daily[f"{name}_excess"] = cell["excess"]
    pd.DataFrame(daily).to_parquet(folder / "dev_daily.parquet")
    for name, cell in out["cells"].items():
        cell["orders"].to_parquet(folder / f"dev_orders_{name}.parquet")
    out["average"]["weights"].to_parquet(folder / "dev_weights_average.parquet")
    for vol, table in out["shares"].items():
        table.loc[:DEV_END].to_parquet(folder / f"dev_shares_{vol}.parquet")


def report(out) -> None:
    print("\ncell              excess Sharpe  annual return  volatility  order rows  cap bound")
    for name, cell in {**out["cells"], "average": out["average"]}.items():
        net, excess = cell["net"], cell["excess"]
        sharpe = excess.mean() / excess.std() * np.sqrt(R.YEAR)
        annual = (1.0 + net).prod() ** (R.YEAR / len(net)) - 1.0
        vol = net.std() * np.sqrt(R.YEAR)
        line = f"{name:18s}{sharpe:13.3f}{annual:15.2%}{vol:12.2%}"
        if "orders" in cell:
            gross = cell["orders"].abs().sum(axis=1)
            assert gross.max() <= R.GROSS_CAP + 1e-9, (name, gross.max())
            bound = int((gross >= R.GROSS_CAP - 1e-9).sum())
            line += f"{len(gross):12d}{bound:11d}"
        print(line)
    for vol, table in out["shares"].items():
        resets = table.loc[:DEV_END, "reset"].astype(bool)
        print(f"{vol}: {int(resets.sum())} share resets (first order included)")


def main() -> None:
    begun = time.perf_counter()
    store = sys.argv[1] if len(sys.argv) > 1 else os.environ["QUANTDESK_STORE"]
    base = Path(store) / "nl_results" / "multi_premium"
    prices, rf, sleeves, delisting, costs = load(base / "dev_inputs")
    check_inputs(prices, rf, sleeves)
    calendar = prices.index.append(pd.DatetimeIndex([NEXT_SESSION]).as_unit("ns"))
    out = R.run(prices, rf, sleeves, delisting, costs, start=DEV_START, calendar=calendar)
    check_outputs(out)
    save(out, base / "reimpl")
    report(out)
    print(f"runtime {time.perf_counter() - begun:.1f} s")


if __name__ == "__main__":
    main()
