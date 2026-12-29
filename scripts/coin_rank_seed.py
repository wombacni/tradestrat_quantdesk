"""The first tables of the depot "Coins ranked a week ahead" from the laptop's store, made by the
depot's own code, day by day, from the raw files as the archive had them.

    python scripts/coin_rank_seed.py days OUT FIRST LAST     day files <date>.npz
    python scripts/coin_rank_seed.py funding OUT MONTH ...   true funding of ended months
    python scripts/coin_rank_seed.py premium TO TABLES FIRST LAST     premium index, by day;
                                                             a MONTH alone: its monthly files
    python scripts/coin_rank_seed.py estimate OUT TO FUNDING FIRST LAST     estimated funding into
                                                             the day files of a month without a file
    python scripts/coin_rank_seed.py lay OUT FOLDER MARKET   the folder of the private repository

OUT must lie outside this repository: these are prices of Binance. Prints counts only.
"""

from __future__ import annotations

import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path
from urllib.parse import quote as q

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from quantdesk.coin_demand import fetch as cd_fetch  # noqa: E402
from quantdesk.coin_rank import day as dy  # noqa: E402
from quantdesk.coin_rank import decide, months, pull, run, window  # noqa: E402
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
    (market, symbol), paths, known, days = job
    got = {k: load(k, v) for k, v in paths.items()}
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


def build(out: Path, first: pd.Timestamp, last: pd.Timestamp) -> None:
    began, days = time.time(), list(pd.date_range(first, last))
    known, have = known_before(first), files(first - dy.DAY, last)
    jobs = [((m, s), have.get((m, s), {}), k, days)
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


# ------------------------------------------------------------- funding of a month without its file
def premium(to: Path, tables: Path, first: pd.Timestamp, last: pd.Timestamp) -> None:
    """The premium index of every contract that traded on a day, kept as it came."""
    web = cd_fetch.Web(pull.CFG["fetch"]["archive_per_second"])
    for d in pd.date_range(first, last):
        t, folder = dy.read(tables, d), to / f"{d:%Y-%m-%d}"
        folder.mkdir(parents=True, exist_ok=True)
        names = [s for s in dict.fromkeys(n.split("/")[0] for n in t.names["um"])
                 if s in t.known["um"] and not (folder / f"{s}.zip").exists()]

        def one(s, d=d, folder=folder):
            b = web.get(f"{pull.CFG['fetch']['archive']}/"
                        f"{pull.key('um', 'premiumIndexKlines', s, '1m', d)}")
            if b:
                (folder / f"{s}.zip").write_bytes(b)
            return b is not None
        with ThreadPoolExecutor(pull.CFG["fetch"]["workers"]) as pool:
            print(f"{d.date()}: {sum(pool.map(one, names))} of {len(names)}", flush=True)


def premium_of_month(to: Path, tables: Path, month: str) -> None:
    """The same in one file a contract, for a month that has ended."""
    web, folder = cd_fetch.Web(pull.CFG["fetch"]["archive_per_second"]), to / month
    folder.mkdir(parents=True, exist_ok=True)
    known = dy.read(tables, pd.Timestamp(month) + pd.offsets.MonthEnd(0)).known["um"]
    names = [s for s, k in known.items() if k.get("name") and pd.Timestamp(k["last"])
             > pd.Timestamp(month) and not (folder / f"{s}.zip").exists()]

    def one(s):
        b = web.get(f"{pull.CFG['fetch']['archive']}/futures/um/monthly/premiumIndexKlines/{q(s)}"
                    f"/1m/{q(s)}-1m-{month}.zip")
        if b:
            (folder / f"{s}.zip").write_bytes(b)
        return b is not None
    with ThreadPoolExecutor(pull.CFG["fetch"]["workers"]) as pool:
        print(f"{month}: {sum(pool.map(one, names))} of {len(names)}")


def rates_of(to: Path, s: str, d: pd.Timestamp, how: months.Terms, months_: dict) -> dict | None:
    """Estimated payments of a day, from its own file or from that of the month."""
    f, whole = to / f"{d:%Y-%m-%d}/{s}.zip", to / f"{d:%Y-%m}/{s}.zip"
    if f.exists():
        return pull.estimated(cd_fetch.bars(f.read_bytes(), 1, traded=False), d, how)
    if s not in months_ and whole.exists():
        x = cd_fetch.bars(whole.read_bytes(), 1, traded=False)[["open", "close"]]
        months_[s] = x.astype(np.float64)
    return pull.estimated(months_[s], d, how) if s in months_ else None


def estimate(out: Path, to: Path, funding: Path, first: pd.Timestamp, last: pd.Timestamp,
             into: Path | None = None) -> None:
    """The day files once more with the estimate of funding, as a live run would have had it."""
    if months.there(funding)[-1] >= f"{first:%Y-%m}":
        raise SystemExit("this folder holds true funding of the month: a live run had none")
    terms, whole = months.terms(funding), {}
    k, on = dy.FIELDS["um"].index("funding"), dy.FIELDS["um"].index("trades")
    for d in pd.date_range(first, last):
        t, n = dy.read(out, d), 0
        for i, name in enumerate(t.names["um"]):
            s, x = name.split("/")[0], np.zeros(24, np.float32)
            got = rates_of(to, s, d, terms.get(s, pull.NEW), whole)
            for h, r in (got or {}).items():
                x[h - 1] = r
            n += got is not None
            life = t.known["um"].get(s, {})
            if life.get("name") == name and pd.Timestamp(life["first"]) > d:
                x[: int(np.argmax(t.x["um"][on, i] > 0))] = 0
            t.x["um"][k, i] = x
            if s in t.known["um"]:
                t.known["um"][s] |= {"premiumIndexKlines": got is not None}
        if into is None:
            (out / f"{d:%Y-%m-%d}.npz").unlink()
        dy.write(into or out, t)
        print(f"{d.date()}: {n} contracts", flush=True)


def lay(tables: Path, folder: Path, market: Path) -> None:
    """``coin_rank/`` of the private repository: sums of the day files, the past year of the market
    columns up to the first decision, the start. The day files to upload are those with a sum."""
    first = decide.first_decision().normalize()
    f = window.read_market(market)
    for d in pd.date_range(f.index[-1], first - dy.DAY):
        p = window.inputs(window.Window(tables, folder / "funding", d), f)
        f = pd.concat([f, p.market])
    window.write_market(folder / "market.csv", f.loc[first - pd.Timedelta(days=400):])
    old = min(first - (window.CFG["tables"]["window_days"] + 5) * dy.DAY, first)
    files = [tables / f"{d:%Y-%m-%d}.npz" for d in dy.days_there(tables) if d >= old]
    (folder / "tables.csv").unlink(missing_ok=True)
    run.sign(folder, files)
    run.jdump(folder / "state.json", {"start": str(pull.CFG["start"])})
    print(f"market columns to {f.index[-1]}; {len(files)} day files from {files[0].stem} to "
          f"{files[-1].stem}, {sum(x.stat().st_size for x in files) / 1e6:.0f} MB")


def outside(path: str) -> Path:
    p = Path(path).resolve()
    if p.is_relative_to(ROOT) or p.is_relative_to(STORE.parents[1] / "docs"):
        raise SystemExit("the tables may not lie in this repository")
    return p


def main() -> None:
    what, where, more = sys.argv[1], outside(sys.argv[2]), sys.argv[3:]
    if what == "days":
        build(where, *(pd.Timestamp(x) for x in more))
    elif what == "funding":
        for m in more:
            funding(where, m)
    elif what == "premium" and len(more) == 2:
        premium_of_month(where, outside(more[0]), more[1])
    elif what == "premium":
        premium(where, outside(more[0]), *(pd.Timestamp(x) for x in more[1:]))
    elif what == "estimate":
        estimate(where, outside(more[0]), outside(more[1]), *(pd.Timestamp(x) for x in more[2:4]),
                 *(outside(x) for x in more[4:]))
    elif what == "lay":
        lay(where, *(outside(x) for x in more))


if __name__ == "__main__":
    np.seterr(invalid="ignore", divide="ignore")
    main()
