"""crypto-r08: quality of the five-minute open interest (metrics) to 31 December 2024. No return.

    r08_quality.py stamps   which five minutes does a row describe? 200 drawn coin-days
    r08_quality.py scan     every file: rows, holes, zeros, spikes; one row a coin-day
    r08_quality.py report   the scan by year

Files dated 2025 or later are refused by ``tables.read_bytes`` before they are opened.
"""
from __future__ import annotations

import io
import sys
import zipfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts"), str(ROOT / "src")]
from nl.crypto_base import tables as T  # noqa: E402

from quantdesk import store  # noqa: E402

OUT = store.root() / "nl_results" / "center" / "crypto" / "r08"


def rows(path: Path) -> pd.DataFrame:
    with zipfile.ZipFile(io.BytesIO(T.read_bytes(path))) as z:
        d = pd.read_csv(z.open(z.namelist()[0]))
    d["stamp"] = pd.to_datetime(d["create_time"])
    return d


def scan_symbol(job) -> list[tuple]:
    symbol, items = job
    out, last = [], np.nan
    for f in items:
        p = T.raw(f)
        if not p.exists():
            continue
        d = rows(p)
        n_raw = len(d)
        d = d.drop_duplicates("stamp").sort_values("stamp")
        oi = pd.to_numeric(d["sum_open_interest"], errors="coerce").to_numpy(float)
        off = int((d["stamp"].dt.minute % 5 != 0).sum() + (d["stamp"].dt.second > 0).sum())
        good = oi > 0
        x = np.log(oi[good])
        step = np.diff(x)
        back = int(((np.abs(step[:-1]) > .2) & (np.abs(step[1:]) > .2)
                    & (np.sign(step[:-1]) != np.sign(step[1:]))).sum()) if len(step) > 1 else 0
        t = d["stamp"].to_numpy()
        hole = float(np.max(np.diff(t)) / np.timedelta64(1, "m")) if len(t) > 1 else 1440.
        first = float(abs(np.log(oi[good][0] / last))) if good.any() and last > 0 else 0.
        if good.any():
            last = oi[good][-1]
        out.append((symbol, f["date"], n_raw, len(d), off, int((~good).sum()), hole, back,
                    float(np.abs(step).max()) if len(step) else 0., first,
                    float(np.clip(step, 0, None).sum()), int((step == 0).sum())))
    return out


def scan() -> None:
    files = T.planned("A", "metrics")
    jobs = [(k[1], v) for k, v in files.items()]
    got = []
    with ProcessPoolExecutor(2) as pool:
        for n, r in enumerate(pool.map(scan_symbol, jobs), 1):
            got += r
            if n % 50 == 0:
                print(n, len(jobs), flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    names = ["symbol", "date", "raw", "rows", "off_grid", "empty", "hole", "back", "max_step",
             "night", "grown", "same"]
    pd.DataFrame(got, columns=names).to_parquet(OUT / "quality.parquet")


def stamps() -> None:
    """The taker ratio of a row against the ratio of the bars around it, and the price inside
    (value over coins) against the closes around it."""
    files = T.planned("A", "metrics")
    names = T.fine_coins("um")
    table = T.coin_table().query("market == 'um'").set_index("coin")["symbol"]
    grid, where = T.grid("um", 5), T.folder() / "um_5"
    t = {k: np.load(where / f"{k}.npy", mmap_mode="r") for k in ("buy", "quote", "close")}
    rng = np.random.default_rng(20261231)
    res = []
    for year in ("2020", "2021", "2022", "2023", "2024"):
        pool = [(i, f) for i, n in enumerate(names) for f in files.get(("um", table[n]), [])
                if f["date"][:4] == year]
        for j in rng.choice(len(pool), 40, replace=False):
            i, f = pool[j]
            d = rows(T.raw(f)).drop_duplicates("stamp")
            at = grid.get_indexer(pd.DatetimeIndex(d["stamp"]))
            ok = (at > 3) & (at < len(grid) - 4)
            d, at = d[ok], at[ok]
            ratio = pd.to_numeric(d["sum_taker_long_short_vol_ratio"], errors="coerce").to_numpy()
            inside = (pd.to_numeric(d["sum_open_interest_value"])
                      / pd.to_numeric(d["sum_open_interest"])).to_numpy()
            for shift in range(-2, 4):
                b, q, c = (np.asarray(t[k][i, at + shift], dtype=float)
                           for k in ("buy", "quote", "close"))
                with np.errstate(all="ignore"):
                    r = np.log(b / (q - b)) - np.log(ratio)
                    p = np.log(c / inside)
                res.append((year, shift, np.nanmedian(np.abs(r)), 1e4 * np.nanmedian(np.abs(p))))
    r = pd.DataFrame(res, columns=["year", "shift", "ratio_off", "price_off_bp"])
    print("median distance; shift 0 = bar that ended at the stamp, 1 = bar that began at the stamp")
    print(r.groupby(["year", "shift"]).median().unstack(0).round(3).to_string())


def report() -> None:
    q = pd.read_parquet(OUT / "quality.parquet")
    q["year"] = q["date"].str[:4]
    q["hours"] = q["hole"] / 60
    g = q.groupby("year")
    print(pd.DataFrame({
        "coins": g["symbol"].nunique(), "coin_days": g.size(),
        "full": g["rows"].apply(lambda x: (x >= 287).mean()),
        "under_90pc": g["rows"].apply(lambda x: (x < 260).mean()),
        "hole_over_1h": g["hours"].apply(lambda x: (x > 1).mean()),
        "off_grid": g["off_grid"].apply(lambda x: (x > 0).mean()),
        "with_empty": g["empty"].apply(lambda x: (x > 0).mean()),
        "spike_and_back": g["back"].apply(lambda x: (x > 0).mean()),
        "step_over_30pc": g["max_step"].apply(lambda x: (x > .3).mean()),
        "no_change_half": g.apply(lambda x: (x["same"] > x["rows"] / 2).mean()),
        "grown_a_day": g["grown"].median()}).round(4).T.to_string())
    d = q.sort_values(["symbol", "date"])
    gap = pd.to_datetime(d["date"]).groupby(d["symbol"]).diff().dt.days
    miss = d.assign(gap=gap)[gap > 1]
    print("missing days between files:", int((miss["gap"] - 1).sum()), "in", len(miss), "holes;",
          miss.assign(y=miss["date"].str[:4]).groupby("y")["gap"].agg(["size", "sum"]).to_dict())
    end = d.groupby("symbol")["date"].max()
    print("coins whose files end before December 2024:", int((end < "2024-12-01").sum()),
          "of", len(end))


if __name__ == "__main__":
    globals()[sys.argv[1]]()
