"""The two heavy steps of a January, called by ``january.py``; each can be stopped and goes on.

    new_year.py --load <year>    # are December's files published? then loads what is missing
    new_year.py --fit <year>     # tables, checks, fits, the file of the models, its proof

Exit code 0: done; 10: not yet, or something passing (network, a file that is still missing); 3:
STOP, the reason stands in stop.json and nothing is handed over; any other: broken off.

WHAT IS LOADED: files of the kinds that the archive already has (hourly, daily and 5-minute bars,
funding, positioning), by the functions of ``scripts/data/crypto_archive.py`` and at its pace. The
lists of the archive are made anew with the months to November and the days of December, on whatever
day this runs, so that a month that is just being published cannot cut a coin short. **A file that
the store holds is never loaded again,** also if the exchange has replaced it since: on 29 December
2026, 858 positioning files of four contracts from 2025 had another size than those of the read.

NOTHING THAT SPEAKS OF OUTCOMES IS SHOWN OR STORED.
"""

from __future__ import annotations

import argparse
import fcntl
import gc
import json
import shutil
import sys
import time
import urllib.error
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import fit_states as fs  # noqa: E402, I001
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import states as sm  # noqa: E402
import v2_raw as raw  # noqa: E402

st, vf, vt, v2, ca = fs.st, fs.vf, fs.vt, fs.v2, raw.ca
FREE_GB = 30                                 # stay free on the disk whatever is loaded or made
WORK_GB = 4                                  # tables and scratch of the fits
LATE = 0.02                                  # share of series that may lack the last day
NEAR = 1e-4                                  # share of cells that may differ from the read's tables
PROCESSES = 2


class NotYet(Exception):
    """Try again at the next wake."""


class Stop(Exception):
    """A person must look."""


def ends(year: int) -> tuple[pd.Timestamp, pd.Timestamp]:
    """(midnight at which the year begins, the last day before it)."""
    first = pd.Timestamp(year, 1, 1)
    return first, first - pd.Timedelta(days=1)


def folder_of(year: int) -> Path:
    return fs.place(year).parent


def room(gigabytes: float) -> None:
    free = shutil.disk_usage(st.store()).free / 1e9
    if free - gigabytes < FREE_GB:
        raise NotYet(f"{free:.0f} GB are free; {gigabytes:.1f} are needed and {FREE_GB} must stay")


# ------------------------------------------------------------------------------------- loading
def sentinels(year: int) -> list[str]:
    """Files of Bitcoin that are published last: December's funding and the last day."""
    day, month = ends(year)[1].strftime("%Y-%m-%d"), f"{year - 1}-12"
    s, um, spot = "BTCUSDT", "data/futures/um", "data/spot"
    return [f"{um}/monthly/fundingRate/{s}/{s}-fundingRate-{month}.zip",
            f"{um}/daily/metrics/{s}/{s}-metrics-{day}.zip",
            *(f"{x}/daily/klines/{s}/{i}/{s}-{i}-{day}.zip" for x in (um, spot) for i in (
                "1h", "5m"))]


def published(year: int, http, cfg: dict) -> None:
    for key in sentinels(year):
        try:
            http.get(f"{cfg['base_url']}/{key}.CHECKSUM")
        except urllib.error.HTTPError as e:
            if e.code == 404:
                raise NotYet(f"not published yet: {Path(key).name}") from e
            raise


class December(ca.Planner):
    """The planner of the archive with the months to November and the days from December on."""

    def __init__(self, year: int, *args):
        super().__init__(*args)
        self.newest_month, self.first = f"{year - 1}-11", ends(year)[0].strftime("%Y-%m-%d")

    def series(self, market, kind, symbol, interval=None, monthly=True):
        out = super().series(market, kind, symbol, interval, monthly)
        if kind == "fundingRate":
            return [f for f in out if ca.file_date(f[0]) < self.first]
        return [f for f in out if ca.file_date(f[0]) < self.first and (
            len(ca.file_date(f[0])) == 10 or ca.file_date(f[0]) <= self.newest_month)]


def listed(year: int, http, cfg: dict, scratch: Path, say) -> dict[str, list[dict]]:
    """Tier A and B as ``Planner.run`` lists them."""
    p = December(year, cfg, ca.Lister(cfg["list_url"], scratch, http, True), say)
    uni = p.drop_shares(p.universe())
    inc = uni[uni["excluded"].isna()]
    pairs = list(zip(inc["market"], inc["symbol"], strict=True))
    um = [s for m, s in pairs if m == "um"]
    a = p.collect([(m, "klines", s, i, True) for m, s in pairs for i in cfg["tiers"]["A"][
        "klines"]], "A")
    a += p.collect([("um", "fundingRate", s, None, True) for s in um], "A")
    a += [f for f in p.collect([("um", "metrics", s, None, False) for s in um], "A")
          if f["size"] > cfg["empty_file_bytes"]]
    b = p.collect([(m, "klines", s, "5m", True) for m, s in pairs], "B")
    shutil.rmtree(scratch / "listing", ignore_errors=True)
    say(f"listed: {len(pairs)} symbols, {len(a) + len(b)} files")
    return {"A": a, "B": b}


def whole(files: dict[str, list[dict]], year: int) -> dict[str, int]:
    """Refuses lists in which the last day or December's funding is still being published: of the
    series with a file of the day before, almost all must have one of the last day. (Contracts that
    ended keep empty bars for years; positioning is published only for those that trade.)"""
    last, before = (ends(year)[1] - pd.Timedelta(days=k) for k in (0, 1))
    last, before, month = str(last.date()), str(before.date()), f"{year - 1}-12"
    f = pd.DataFrame(files["A"] + files["B"])
    kind = f["market"] + " " + f["kind"] + " " + f["interval"]
    out, late = {}, []
    lists = {(k, d): set(g["symbol"]) for (k, d), g in f.assign(kind=kind)[f["date"].isin(
        [last, before, month])].groupby(["kind", "date"])}
    wanted = {k: (k, last, lists.get((k, before), set())) for k in kind.unique()
              if "fundingRate" not in k}
    wanted["funding"] = ("um fundingRate ", month, lists.get(("um metrics ", before), set()))
    if len(wanted) < 8:
        raise Stop(f"the lists hold other kinds of files than planned: {sorted(wanted)}")
    for name, (k, date, old) in wanted.items():
        gone = old - lists.get((k, date), set())
        out[name.strip()] = len(gone)
        if not old or len(gone) > max(2, LATE * len(old)):
            late.append(f"{name.strip()}: {len(gone)} of {len(old)}")
    if late:
        raise NotYet(f"still being published, without {date}: {'; '.join(late)}")
    return out


def as_first_loaded(files: dict[str, list[dict]], root: Path, ledger) -> int:
    """Gives files that lie in the store the size they have there, so that no pull replaces them.
    How many the exchange has replaced."""
    n = 0
    for f in (f for rows in files.values() for f in rows):
        own = ledger.seen.get(f["key"])
        if own and own["bytes"] != f["size"] and (root / "raw" / f["key"]).exists():
            f["size"], n = own["bytes"], n + 1
    return n


def load(year: int, say, http=None) -> None:
    v2.require_read()
    cfg, root, own = ca.load_config(), raw.tables.archive(), folder_of(year)
    mark = own / "loaded.json"
    if mark.exists():
        say("the files are loaded already")
        return
    p = cfg["polite"]
    http = http or ca.Http(p["list_requests_per_second"], p["retries"], p["timeout_seconds"])
    published(year, http, cfg)
    files = listed(year, http, cfg, own, say)
    missing = whole(files, year)
    ledger = ca.Ledger(root)
    replaced = as_first_loaded(files, root, ledger)
    new = sum(f["size"] for t in files.values() for f in t if not ca.have(root, f, ledger)) / 1e9
    room(2 * new + WORK_GB)                                   # as ``research_center.py disk`` asks
    for tier, rows in files.items():
        path = root / "plan" / f"files_{tier}.csv.gz"
        keep = path.with_name(f"files_{tier}_before_{year}.csv.gz")
        if path.exists() and not keep.exists():
            shutil.copy2(path, keep)
        part = root / "plan" / "january"
        part.mkdir(exist_ok=True)
        ca.write_tier(part, tier, rows)
        (part / path.name).replace(path)
        part.rmdir()
        got = ca.pull(root, tier, cfg, say=say, http=ca.Http(
            p["requests_per_second"], p["retries"], p["timeout_seconds"]) if http.__class__
            is ca.Http else http)
        if got["failed"] or got["bad_checksum"]:
            raise NotYet(f"tier {tier}: {got}")
    gone = raw.absent(raw.Span(st.LAST, ends(year)[0]))
    if gone:
        raise NotYet(f"{len(gone)} listed files are not on the disk, first {gone[0]}")
    mark.write_text(json.dumps({"gigabytes": round(new, 2), "series_without_the_last_day": missing,
                                "replaced_by_the_exchange_and_not_loaded_again": replaced,
                                "time": str(pd.Timestamp.now("UTC"))}, indent=1) + "\n")
    say(f"loaded: {new:.2f} GB; series without the last day: {missing}")


# ------------------------------------------------------------------------------------- fitting
def against_the_read(j: vt.Joined, folder: Path) -> dict:
    """Cells of the new tables that differ from the tables of the read, by column, in the hours and
    coins that both have. The code is the same: what differs is a raw file that was changed. The
    last hour of the read is left out: its funding stands in a file that the read did not have."""
    r = vt.load(folder, j.start)
    n, out = len(pd.date_range(r.split + vt.HOUR, min(r.limit, j.limit), freq="h")) - 1, {}
    for m in vt.MARKETS:
        at = pd.Series(np.arange(len(j.coins[m])), j.coins[m]["coin"])
        here = r.coins[m]["coin"].isin(at.index).to_numpy()
        out[f"{m} coins the new tables lack"] = float((~here).mean())
        rows = at[r.coins[m]["coin"][here]].to_numpy()
        for k in raw.KEPT[m]:
            x, y = np.asarray(j.new[m][k])[:, :n][rows], np.asarray(r.new[m][k])[:, :n][here]
            same = (x == y) | ((x != x) & (y != y))
            on = np.isfinite(y) if k in ("hs", *raw.tables.METRICS) else np.ones(y.shape, bool)
            out[f"{m} {k}"] = float((~same & on).sum() / max(on.sum(), 1))
    return out


def tables(year: int, folder: Path, say, reference: Path) -> vt.Joined:
    """Cuts the hours since 2025 from the raw files and asks the stops of the read."""
    cut, limit = folder / "tables", ends(year)[0]
    if not (cut / "done.json").exists():
        t = raw.prove(PROCESSES, say)
        bad = int(t["different"].sum() + t["coins_not_stored"].sum())
        say(f"rebuild of the last three months to 2024: {bad} cells differ")
        if bad:
            raise Stop("the loader does not give the stored tables of 2024")
        shutil.rmtree(cut, ignore_errors=True)
        vt.cut_new(v2.config(), st.LAST, limit, cut, PROCESSES, st.LAST - vf.RUN_UP, say)
    j = vt.load(cut, st.LAST - vf.RUN_UP)
    if j.limit != limit:
        raise Stop(f"tables to {j.limit} lie in the folder of {year}")
    gap = against_the_read(j, reference)
    (folder / "against_the_read.json").write_text(json.dumps(gap, indent=1) + "\n")
    far = {k: round(v, 6) for k, v in gap.items() if v > (LATE if "coins" in k else NEAR)}
    say(f"against the tables of the read: largest share of differing cells {max(gap.values()):.1e}")
    if far:
        raise Stop(f"the tables differ from those of the read: {far}")
    return j


def fit(year: int, say, reference: Path | None = None, code: str = "", device=None,
        made_up: bool = False) -> dict:
    """The models of a year. The first complete set counts: a finished file is never made again."""
    row, cfg, path = v2.require_read(), v2.config(), fs.place(year)
    own, made = path.parent, path.parent / "made.json"
    if made.exists():
        say("the models of this year are made already")
        return json.loads(made.read_text())
    room(WORK_GB)
    mark, code = own / "code.txt", code or row["commit"]
    if mark.exists() and mark.read_text().strip() != code and (own / "fits").exists():
        raise Stop(f"fits of another state of the code ({mark.read_text().strip()[:10]}) lie here")
    mark.write_text(code + "\n")
    j = tables(year, own, say, reference or fs.rd.place().folder / "tables")
    old = [str(n) for n in np.load(st.store() / cfg["first"]["forecasts"])["names"]]
    names, um_rows = vt.kept(j, old)
    q = vt.quality(j, names, um_rows, cfg)
    (own / "quality.json").write_text(json.dumps(q, indent=1) + "\n")
    say(f"{len(names)} coins, {len(um_rows)} perpetuals; counts of quality over their limit: "
        f"{q['over'] or 'none'}")
    if not q["passed"]:
        raise Stop(f"the new tables are worse than the plan allows: {q['over']}")
    tape, (limit, last) = own / "bars.npy", ends(year)
    try:
        with vf.unlocked(limit):
            data, days = vf.inputs(j, old, names, um_rows, last, tape, say)
        if data.checked["not_equal"]:
            raise Stop(f"inputs of the last days to 2024 differ: {data.checked}")
        if data.g.times[-1] != limit - pd.Timedelta(hours=4):
            raise Stop(f"the last decision is {data.g.times[-1]}")
        del j
        gc.collect()
        got = fs.january(data, days, tape, year, fs.Shelf(own / "fits"), say, device=device)
        if path.exists():                                     # written, but not yet entered
            path.with_name("sum.txt").unlink(missing_ok=True)
            path.unlink()
        total, gap = fs.put_away(got, year, path, code, f"Fits of January {year} by the frozen "
                                 "rule; first complete set.", made_up=made_up)
        got["tape"].hours = None
    finally:
        tape.unlink(missing_ok=True)
    out = {"year": year, "sha256": total, "what": "first complete set of the year",
           "made": sm.load(path, made_up=made_up).header["made"],
           "file_against_fit": gap, "settings": got["settings"], "rows_seen": got["rows_seen"],
           "coins": len(names), "code": code}
    part = made.with_suffix(".part")
    part.write_text(json.dumps(out, indent=1) + "\n")
    part.replace(made)
    shutil.rmtree(own / "tables", ignore_errors=True)         # 1 GB that can be cut again
    say(f"models of {year} complete, sha256 {total}")
    return out


# ------------------------------------------------------------------------------------ the doors
def main(argv=None, **more) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    what = ap.add_mutually_exclusive_group(required=True)
    what.add_argument("--load", type=int)
    what.add_argument("--fit", type=int)
    ap.add_argument("--code", default="")
    a, began = ap.parse_args(argv), time.time()
    year = a.load or a.fit
    own = folder_of(year)
    own.mkdir(parents=True, exist_ok=True)
    st.quiet()

    def say(text):
        now, most = st.memory()
        print(f"{pd.Timestamp.now('UTC'):%Y-%m-%d %H:%M:%S} UTC {time.time() - began:5.0f} s  "
              f"{now:.2f} GB (most {most:.2f})  {text}", flush=True)
    with (own / "worker.lock").open("w") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            say("another program works on this year")
            return 10
        try:
            if a.load:
                load(year, say, **more)
            else:
                fit(year, say, code=a.code, **more)
        except (NotYet, urllib.error.URLError, ConnectionError, TimeoutError) as e:
            say(f"not yet: {e}")
            return 10
        except (RuntimeError, OSError) as e:                  # fitting: a fault; loading: passing
            passing = a.load and not isinstance(e, (Stop, st.NotFrozen, st.LateRow)) and (
                not isinstance(e, ca.Stop) or "GB free" in str(e))
            if passing:
                say(f"not yet: {type(e).__name__}: {e}")
                return 10
            return stopped(own, a.load, e, say)
        except (Stop, ValueError) as e:
            return stopped(own, a.load, e, say)
    return 0


def stopped(own: Path, loading, e: Exception, say) -> int:
    why = f"{type(e).__name__}: {e}"
    (own / "stop.json").write_text(json.dumps({"step": "load" if loading else "fit", "why": why},
                                              indent=1) + "\n")
    say(f"STOP: {why}")
    return 3


if __name__ == "__main__":
    if sys.argv[1:2] != ["--load"]:
        st.give_memory_back()
    raise SystemExit(main())
