"""The first tables of the depot "Coins ranked a week ahead" from the laptop's store, made by the
depot's own code, day by day, from the raw files as the archive had them.

    python scripts/coin_rank_seed.py days OUT FIRST LAST     day files <date>.npz
    python scripts/coin_rank_seed.py funding OUT MONTH ...   true funding of ended months

OUT must lie outside this repository: these are prices of Binance. Prints counts only.
"""

from __future__ import annotations

import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from quantdesk.coin_demand import fetch as cd_fetch  # noqa: E402
from quantdesk.coin_demand.tables import provisional  # noqa: E402
from quantdesk.coin_rank import day as dy  # noqa: E402
from quantdesk.coin_rank import months, pull  # noqa: E402
from quantdesk.coin_rank.frozen import ca, vt  # noqa: E402

STORE = Path(os.environ["QUANTDESK_STORE"])
ARCH = STORE / "ext/crypto_archive"
READ = STORE / "nl_results/center/ml_coin_week_rank_v2/read"
KINDS = {("A", "klines", "1h"): "hour", ("B", "klines", "5m"): "five", ("A", "metrics", ""):
         "metrics", ("A", "fundingRate", ""): "rates"}


def files(first: pd.Timestamp, last: pd.Timestamp) -> dict:
    """(market, symbol) -> kind -> raw files that hold bars of the span."""
    out = {}
    for (tier, kind, every), name in KINDS.items():
        for f in ca.read_files(ARCH, tier, [kind]):
            if f["interval"] != every:
                continue
            a = pd.Timestamp(f["date"] + "-01" if len(f["date"]) == 7 else f["date"])
            z = a + (pd.offsets.MonthEnd(0) if len(f["date"]) == 7 else pd.Timedelta(0))
            if a <= last and z >= first:
                out.setdefault((f["market"], f["symbol"]), {}).setdefault(name, []).append(
                    str(ARCH / "raw" / f["key"]))
    return out


def by_day(f: pd.DataFrame, stamp) -> dict:
    key = (pd.DatetimeIndex(stamp) - pd.Timedelta(1, "ms")).normalize()
    return {d: g for d, g in f.groupby(key)}


def load(kind: str, paths: list[str]) -> dict:
    """day -> what the archive's daily file of that day would hold."""
    if kind == "rates":
        out = {}
        for p in paths:
            for t, r in cd_fetch.funding(Path(p).read_bytes())[1].items():
                d = (t - pd.Timedelta(1, "ms")).normalize()
                out.setdefault(d, {})[int((t - d) / dy.H)] = r
        return out
    parts = [Path(p).read_bytes() for p in paths]
    if kind == "metrics":                                      # these files are daily already
        return {pd.Timestamp(p[-14:-4]): ca.read_zip_csv(b)
                for p, b in zip(paths, parts, strict=True)}
    f = pd.concat([ca.read_klines(b, {"hour": "1h", "five": "5m"}[kind]) for b in parts])
    return by_day(f, f["bar_end"])


def one_symbol(job):
    (market, symbol), paths, known, days, estimate = job
    got = {k: load(k, v) for k, v in paths.items()}
    if estimate:
        got["rates"] |= estimate_rates(symbol, estimate, known.get("every"))
    past, rows, after, nan = {}, [], [], np.full(dy.PAST, np.nan)
    for d in days:
        g = dy.Got(got.get("hour", {}).get(d), got.get("five", {}).get(d),
                   got.get("metrics", {}).get(d), got.get("rates", {}).get(d, {}))
        out, known = dy.one(symbol, market, d, g, known, past, pull.CFG["tables"]["silent_days"])
        rows.append(out)
        after.append(known)
        for n in {*past, *(r.name for r in out)}:
            v = next((r.hs_day for r in out if r.name == n), np.nan)
            past[n] = np.r_[past.get(n, nan)[1:], v]
    on = {d: got["five"].get(d) for d in days} if (market, symbol) == ("spot", "BTCUSDT") else None
    return market, symbol, rows, after, on


def estimate_rates(symbol: str, folder: str, every: int | None) -> dict:
    """The estimate from the premium index for the days of ``folder`` (<date>/<symbol>.zip or a
    month's file <month>/<symbol>.zip)."""
    out = {}
    for p in sorted(Path(folder).glob(f"*/{symbol}.zip")):
        f = cd_fetch.bars(p.read_bytes(), 5, traded=False)
        for d, g in by_day(f, f.index).items():
            grid = pd.date_range(d + pd.Timedelta(minutes=5), d + dy.DAY, freq="5min")
            out[d] = provisional(g.reindex(grid),
                                 every or pull.CFG["tables"]["new_every_hours"])
    return out


def known_before(first: pd.Timestamp) -> dict:
    """market -> symbol -> what the tables of the read know of it at 00:00 of ``first``."""
    j = vt.load(READ / "tables", vt.v2.st.LAST)
    uni = pd.read_csv(ARCH / "plan/universe.csv")
    out = {m: {} for m in dy.FIELDS}
    for r in uni.itertuples():
        why = r.excluded if isinstance(r.excluded, str) else None
        if why == "new_perpetual_not_a_known_coin":
            why = None                                         # it counts once it has a spot pair
        elif why is None and r.symbol.endswith("SETTLED"):
            why = "copy of an ended contract"
        elif why is None and pull.base_of(r.symbol) in pull.tables.NOT_COINS:
            why = "not a coin"
        out[r.market][r.symbol] = {"left_out": why} if why else {}
    n = int(j.times.searchsorted(first, side="right"))
    for m in dy.FIELDS:
        old, c = vt.stored_until(m, "trades", j.split), j.coins[m]
        old_close, grid = vt.stored_until(m, "close", j.split), vt.tables.grid(m, 60)
        on, close = np.asarray(j.new[m]["trades"])[:, :n] > 0, j.new[m]["close"]
        begun = j.first_trade(m)
        for i, r in enumerate(c.itertuples()):
            k = out[m].get(r.symbol, {"left_out": "not in the plan of the download"})
            if on[i].any():
                at = int(np.flatnonzero(on[i])[-1])
                last, price = j.times[at], close[i, at]
            elif i < len(old) and (np.nan_to_num(old[i]) > 0).any():
                at = int(np.flatnonzero(np.nan_to_num(old[i]) > 0)[-1])
                last, price = grid[at], old_close[i, at]
            else:
                continue
            if "left_out" not in k and (not k.get("last") or last > pd.Timestamp(k["last"])):
                out[m][r.symbol] = {"name": r.coin, "asset": r.asset, "last": str(last), "close":
                                    float(price), "first": str(j.times[0] + int(begun[i]) * dy.H)}
    return out


def build(out: Path, first: pd.Timestamp, last: pd.Timestamp, estimate: str | None = None,
          every: dict | None = None) -> None:
    began, days = time.time(), list(pd.date_range(first, last))
    known, have = known_before(first), files(first - dy.DAY, last)
    for s, h in (every or {}).items():
        if s in known["um"]:
            known["um"][s]["every"] = h
    jobs = [((m, s), have.get((m, s), {}), k, days, estimate if m == "um" else None)
            for m in known for s, k in known[m].items()
            if "left_out" not in k and (m, s) in have]
    rows = [{m: [] for m in known} for _ in days]
    after = [{m: {s: k for s, k in known[m].items()} for m in known} for _ in days]
    bitcoin = None
    with ProcessPoolExecutor(2) as pool:
        for n, (m, s, got, kn, on) in enumerate(pool.map(one_symbol, jobs, chunksize=4), 1):
            for i in range(len(days)):
                rows[i][m] += got[i]
                after[i][m][s] = kn[i]
            bitcoin = on or bitcoin
            if n % 200 == 0:
                print(f"{time.time() - began:.0f} s: {n} of {len(jobs)} symbols", flush=True)
    before = True
    for i, d in enumerate(days):
        still, before = dy.standstill(bitcoin[d], d, before)
        dy.write(out, dy.assemble(d, rows[i], after[i], still, before))
        rows[i] = None
    print(f"{time.time() - began:.0f} s: {len(days)} days, {len(jobs)} symbols")


def funding(out: Path, month: str) -> None:
    got = {}
    for (m, s), own in files(pd.Timestamp(month), pd.Timestamp(month)).items():
        if m == "um" and "rates" in own:
            got[s] = cd_fetch.funding(Path(own["rates"][0]).read_bytes())
    months.write(out, month, got)
    print(f"{month}: {len(got)} contracts")


def outside(path: str) -> Path:
    p = Path(path).resolve()
    if p.is_relative_to(ROOT) or p.is_relative_to(STORE.parents[1] / "docs"):
        raise SystemExit("the tables may not lie in this repository")
    return p


def main() -> None:
    what, where = sys.argv[1], outside(sys.argv[2])
    if what == "days":
        build(where, *(pd.Timestamp(x) for x in sys.argv[3:5]))
    else:
        for m in sys.argv[3:]:
            funding(where, m)


if __name__ == "__main__":
    np.seterr(invalid="ignore", divide="ignore")
    main()
