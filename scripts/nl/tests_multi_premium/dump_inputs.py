"""Steps A and B: check the adapters on the development period, then write the development
inputs for the re-implementer. No book, no portfolio number.

    QUANTDESK_STORE=<store> <python> scripts/nl/tests_multi_premium/dump_inputs.py

Writes ``<store>/nl_results/multi_premium/dev_checks.json`` (gaps only) and ``.../dev_inputs/``.
A gap above tolerance stops before anything of ``dev_inputs`` is written.
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
if sys.path and Path(sys.path[0]).resolve() == HERE:
    sys.path.pop(0)  # or this folder's modules would shadow other names
sys.path[:0] = [str(ROOT), str(ROOT / "scripts" / "nl"), str(ROOT / "scripts" / "nl" / "data")]

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from bench import engine, prereg  # noqa: E402

from tests_multi_premium import CANDIDATE, adapters, checks, inputs, saved  # noqa: E402

CRYPTO_NAME = "crypto_trend"

README = """Development inputs of multi_premium, {first} to {end}. Inputs only, no result.

prices.parquet      date x instrument: total-return levels (adjusted closes) on the sessions,
                    NaN where an instrument has none. The crypto instrument is NOT here: build it
                    from crypto_trend/net.parquet (C17.4).
rf.parquet          column rf: T-bill return of each session (DTB3 of the previous close,
                    actual days / 360).
delisting.json      instrument -> delisting return, one entry per series that ends (no "*"):
                    it applies the day after the last price.
costs.json          the book's costs (bps by instrument, "*" for the rest), borrow_bps a year,
                    financing_spread a year on a debit, cash on idle money, lag, days a year.
<sleeve>/net.parquet      columns net, net_2x: daily return of the sleeve's grid average from its
                    own dev_start. crypto_trend: on CALENDAR days; everything else: sessions.
<sleeve>/cells.json       the grid cells, in the order of the files' numbers.
<sleeve>/orders_<k>.parquet   order rows of cell k, dated the decision day t (filled at the
                    close of t+1), target weights as fractions of the cell; all other
                    instruments 0.
<sleeve>/held_<k>.parquet     weights of cell k at the START of each day (the bench engine's
                    held[t]): held[t] is the position after the close of t-1.

Sleeves: rb_core (K1), xa_trend (K2), mom_div (K3), crypto_trend (K4), tsy_eom (O1),
muni_cef_january (O2). For the variants: rb_core_no_gold, mom_div_n30. crypto_trend has no
orders or held: the book holds it as one instrument with weight 1 inside the sleeve.
mom_div holds only the instruments that some cell orders or holds.
"""


def _write(frame: pd.DataFrame, path: Path, end: pd.Timestamp) -> None:
    if len(frame) and frame.index.max() > end:
        raise ValueError(f"{path.name}: a row after {end.date()}")
    frame.rename_axis("date").to_parquet(path)


def _json(path: Path, obj) -> None:
    path.write_text(json.dumps(obj, indent=1, default=str) + "\n")


def ended_without_entry(prices: pd.DataFrame, table: dict) -> list[str]:
    """Series that end in the engine's sense (more than a few days early) and have no entry."""
    gone, _ = engine.delisting_table(prices.to_numpy(dtype=float), list(prices.columns),
                                     {"*": 0.0})
    return sorted(n for n, at in zip(prices.columns, gone, strict=True)
                  if at >= 0 and n not in table)


def dump(sleeves: adapters.Sleeves, end, folder: Path, say=print) -> dict:
    """Write the inputs through ``end``; returns sizes and anything odd in the data."""
    end = pd.Timestamp(end)
    folder.mkdir(parents=True, exist_ok=True)
    pre = prereg.load(CANDIDATE)
    built, names = {}, list(sleeves.adapters())
    for name in names:
        one = built[name] = sleeves.adapters()[name](end)
        out = folder / name
        out.mkdir(exist_ok=True)
        if name == CRYPTO_NAME:
            daily = sleeves.crypto_run(end)["daily"][saved.AVERAGE]
            start = pd.Timestamp(prereg.load(name).dev_start)
            _write(daily.loc[start:end, ["net", "net_2x"]], out / "net.parquet", end)
            say(f"{name}: written")
            continue
        raw = sleeves.raw("mom_div" if name == "mom_div_n30" else name, end)
        cells = [c for c in raw.cells if name != "mom_div_n30" or c["n"] == adapters.N30]
        _write(pd.DataFrame({"net": one.net, "net_2x": one.net_2x}), out / "net.parquet", end)
        _json(out / "cells.json", cells)
        for k, (orders, held) in enumerate(zip(one.orders, one.held, strict=True)):
            _write(orders, out / f"orders_{k}.parquet", end)
            _write(held.shift(1).fillna(0.0), out / f"held_{k}.parquet", end)
        say(f"{name}: {len(cells)} cells, {one.prices.shape[1]} instruments, "
            f"{one.prices.index[0].date()} to {one.prices.index[-1].date()}")
    calendar = pd.DatetimeIndex([])
    for one in built.values():
        calendar = calendar.union(one.prices.index)
    data = inputs.assemble(built, sleeves.rf(calendar), end)
    prices = data["prices"].drop(columns=inputs.CRYPTO)
    table = {k: float(v) for k, v in data["extra"].get("delisting", {}).items()}
    _write(prices, folder / "prices.parquet", end)
    _write(data["rf"].rename("rf").to_frame(), folder / "rf.parquet", end)
    _json(folder / "delisting.json", table)
    _json(folder / "costs.json", {**pre.costs, "cash": pre.cash, "lag": pre.lag, "ppy": pre.ppy})
    (folder / "README.txt").write_text(README.format(first=calendar[0].date(), end=end.date()))
    values = prices.to_numpy(dtype=float)
    returns = prices.ffill().pct_change(fill_method=None)
    return {"sessions": len(calendar), "instruments": int(prices.shape[1]),
            "delisted": len(table), "ended_without_entry": ended_without_entry(prices, table),
            "price_not_positive": int((values <= 0).sum()),
            "daily_moves_above_100pct": int((returns.abs() > 1.0).to_numpy().sum()),
            "inf": int(np.isinf(values).sum())}


def main() -> None:
    began = time.time()
    end = pd.Timestamp(prereg.load(CANDIDATE).dev_end)
    folder = saved.store_results() / CANDIDATE
    folder.mkdir(parents=True, exist_ok=True)
    sleeves = adapters.Sleeves()

    def say(text):
        print(f"[{time.time() - began:6.0f}s] {text}", flush=True)

    report = checks.development(sleeves, end, say)
    _json(folder / "dev_checks.json", report)
    bad = checks.failures(report)
    if bad:
        raise SystemExit("above tolerance, no inputs written:\n  " + "\n  ".join(bad))
    say("step A passed")
    report["inputs"] = dump(sleeves, end, folder / "dev_inputs", say)
    _json(folder / "dev_checks.json", report)
    say(f"inputs written: {report['inputs']}")


if __name__ == "__main__":
    main()
