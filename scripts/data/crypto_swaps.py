"""Split coins at token swaps in the development tables of the crypto programme.

A swap changes the unit of a price (1,000 old tokens become one new one) under an unchanged symbol.
The builder starts a new coin after a hole of more than five days; five swaps came back after about
four, so the change of units stood in the tables as a price move. Since 27 December 2026 the builder
reads the list itself, and the loader refuses tables with a jump that nobody has looked at (it uses
``scan`` of this file). ``--apply`` is how the tables of that day were corrected and is only for
tables that an older builder made. It treats each case of
``config/token_swaps.yaml`` as the builder treats a longer hole: the coin ends at its last trade,
and a new one (segment + 1) starts at the first trade after it. No return, signal window or outcome
spans the swap, and the 30 days of history start again.

    export QUANTDESK_STORE=<main checkout>/data/store
    python scripts/data/crypto_swaps.py --scan     # prices that jump between two bars; reads only
    python scripts/data/crypto_swaps.py --check    # what would be done; writes nothing
    python scripts/data/crypto_swaps.py --apply    # once; a second time it refuses

``--apply`` writes every new table to a folder beside the old ones and compares both; only then
the originals are moved, unchanged, to ``dev_before_swaps_<date>`` and the new ones take their
place. The manifest ``swaps.json`` holds the cases, the hash of every file before and after and both
data versions.
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[2]
for _p in (ROOT, ROOT / "scripts" / "nl"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

CONFIG = ROOT / "config" / "token_swaps.yaml"
START = {"spot": pd.Timestamp("2017-08-01"), "um": pd.Timestamp("2020-01-01")}
LOCKED = pd.Timestamp("2025-01-01")
ZERO = ("quote", "buy", "trades", "funding", "net", "vol", "net10", "vol10", "net100", "vol100")
NOT_BY_COIN = ("still",)                          # one row for the whole market
MANIFEST = "swaps.json"


class Refused(SystemExit):
    """Nothing was written."""


def config() -> dict:
    return yaml.safe_load(CONFIG.read_text())


def default_folder() -> Path:
    from quantdesk import store

    return store.root() / config()["tables"]


def digest(path: Path) -> str:
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def version(folder: Path) -> str:
    """The data version as ``crypto_base.tables.version`` computes it, for any folder."""
    h = hashlib.sha256()
    lists = [p for p in (folder / "coins.csv", folder / "drawn.csv") if p.exists()]
    for p in sorted(folder.rglob("*.npy")) + lists:
        h.update(f"{p.relative_to(folder)}\0{digest(p)}\n".encode())
    return f"crypto_archive@{h.hexdigest()[:8]}"


def coin_table(folder: Path) -> pd.DataFrame:
    return pd.read_csv(folder / "coins.csv", dtype=str, keep_default_na=False)


def fine_names(folder: Path, market: str) -> list[str]:
    path = folder / f"{market}_5" / "done.json"
    return json.loads(path.read_text())["names"] if path.exists() else []


# ------------------------------------------------------------------------------------- the scan
def scan(folder: Path, fold: float = 3.0, grids: tuple = (60, 5)) -> pd.DataFrame:
    """Every place where a coin's first price after a bar lies more than ``fold`` times away from
    its last price before it, on hourly and 5-minute bars. Inside running trade the two are next to
    each other, whatever happens inside a bar, so crashes such as LUNA in May 2022 do not show."""
    out, coins = [], coin_table(folder)
    for m in START:
        for minutes in grids:
            where = folder / f"{m}_{minutes}"
            if not (where / "close.npy").exists():
                continue
            names = coins.loc[coins["market"] == m, "coin"].tolist() if minutes == 60 else (
                fine_names(folder, m))
            first, close, trades = (np.load(where / f"{k}.npy", mmap_mode="r")
                                    for k in ("open", "close", "trades"))
            for i, name in enumerate(names):
                on = np.flatnonzero(np.asarray(trades[i]) > 0)
                if len(on) < 2:
                    continue
                ratio = np.asarray(first[i], float)[on[1:]] / np.asarray(close[i], float)[on[:-1]]
                for k in np.flatnonzero(np.abs(np.log(ratio)) > np.log(fold)):
                    at = START[m] + pd.to_timedelta((on[k: k + 2] + 1) * minutes, "min")
                    out.append({"market": m, "minutes": minutes, "coin": name, "last": at[0],
                                "back": at[1], "ratio": float(ratio[k])})
    return pd.DataFrame(out, columns=["market", "minutes", "coin", "last", "back", "ratio"])


# ------------------------------------------------------------------------------------ the split
def next_name(coin: str) -> str:
    head, segment = coin.rsplit("/", 1)
    return f"{head}/{int(segment) + 1}"


def checked(folder: Path, cases: list[dict]) -> list[dict]:
    """The cases with their row and first bar after the swap; refuses one that the tables do not
    show exactly as listed."""
    coins, out = coin_table(folder), []
    for c in cases:
        mine = coins.loc[coins["market"] == c["market"], "coin"].tolist()
        if c["coin"] not in mine or next_name(c["coin"]) in mine:
            raise Refused(f"{c['coin']}: not in the tables, or split already")
        i, last, back = mine.index(c["coin"]), *(pd.Timestamp(c[k]) for k in ("last", "back"))
        if back >= LOCKED:
            raise Refused(f"{c['coin']}: the case lies in the locked period")
        a, b = (int((t - START[c["market"]]) / pd.Timedelta(hours=1)) - 1 for t in (last, back))
        t = {k: np.load(folder / f"{c['market']}_60" / f"{k}.npy", mmap_mode="r")[i, a: b + 1]
             for k in ("open", "close", "trades")}
        on = np.flatnonzero(np.asarray(t["trades"]) > 0)
        if on.tolist() != [0, b - a]:
            raise Refused(f"{c['coin']}: no halt from {last} to {back}")
        ratio = float(t["open"][-1]) / float(t["close"][0])
        if abs(ratio / c["factor"] - 1) > 0.01:
            raise Refused(f"{c['coin']}: the price moved by {ratio:.5g}, not by {c['factor']}")
        out.append({**c, "row": i, "hour": b, "new": next_name(c["coin"]), "ratio": ratio})
    return out


def empty_of(name: str) -> float:
    return 0.0 if name in ZERO else np.nan


def split_rows(x: np.ndarray, cuts: dict[int, int], fill: float) -> np.ndarray:
    """``cuts``: row -> first bar of the new coin. The new coin's row follows the old one's, as in
    the builder's order by name. Its bars leave the old row."""
    out, at = np.empty((len(x) + len(cuts), x.shape[1]), dtype=x.dtype), 0
    for i in range(len(x)):
        out[at] = x[i]
        if i in cuts:
            out[at, cuts[i]:] = fill
            out[at + 1] = x[i]
            out[at + 1, : cuts[i]] = fill
            at += 1
        at += 1
    return out


def same_as_before(new: np.ndarray, old: np.ndarray, cuts: dict[int, int], fill: float) -> bool:
    """Nothing but the split changed: every other row is the old one bit for bit, and the two rows
    of a split coin hold the old row and nothing else."""
    at = 0
    for i in range(len(old)):
        if i in cuts:
            k = cuts[i]
            whole = np.concatenate([new[at, :k], new[at + 1, k:]])
            rest = np.concatenate([new[at, k:], new[at + 1, :k]])
            if not (np.array_equal(whole, old[i], equal_nan=True) and np.array_equal(
                    rest, np.full(rest.shape, fill, rest.dtype), equal_nan=True)):
                return False
            at += 1
        elif not np.array_equal(new[at], old[i], equal_nan=True):
            return False
        at += 1
    return at == len(new)


def hourly_spread(gap: np.ndarray, day: np.ndarray, hours: int) -> np.ndarray:
    """The builder's hourly half-spread of one coin from its own 5-minute gaps and daily values."""
    from crypto_base import costs
    from crypto_base.world import day_of

    recent = costs.last_bars(np.asarray(gap)[:, None])[11::12]
    return costs.charged(np.asarray(day)[:, None], recent, day_of(np.arange(hours), 60))[:, 0]


def save(path: Path, table: np.ndarray) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    np.save(path, table)


def staged(folder: Path, work: Path, cases: list[dict], say=print) -> list[str]:
    """Writes every table that changes to ``work``; returns their paths inside the folder."""
    changed: list[str] = []
    for m in sorted({c["market"] for c in cases}):
        mine = [c for c in cases if c["market"] == m]
        for minutes in (60, 5):
            where = folder / f"{m}_{minutes}"
            names = coin_table(folder).query("market == @m")["coin"].tolist() if minutes == 60 \
                else fine_names(folder, m)
            for path in sorted(where.glob("*.npy")):
                if path.stem in NOT_BY_COIN or (minutes == 60 and path.stem == "hs"):
                    continue
                per = {60: 1, 5: 12}[minutes]
                if path.stem == "hs_day":
                    cuts = {names.index(c["coin"]): c["hour"] // 24 for c in mine
                            if c["coin"] in names}
                else:
                    cuts = {names.index(c["coin"]): c["hour"] * per for c in mine
                            if c["coin"] in names}
                if not cuts:
                    continue
                old, fill = np.load(path, mmap_mode="r"), empty_of(path.stem)
                if len(old) != len(names):
                    raise Refused(f"{path}: {len(old)} rows for {len(names)} coins")
                new = split_rows(old, cuts, fill)
                if not same_as_before(new, old, cuts, fill):
                    raise Refused(f"{path}: the new table is not the old one, split")
                save(work / path.relative_to(folder), new)
                changed.append(str(path.relative_to(folder)))
                say(f"  {changed[-1]}: {len(old)} -> {len(new)} rows")
                del new, old
        if (folder / f"{m}_60" / "hs.npy").exists():
            changed.append(spreads(folder, work, m, mine))
        done = folder / f"{m}_5" / "done.json"
        if any(c["coin"] in fine_names(folder, m) for c in mine):
            write_done(done, work / done.relative_to(folder), mine)
            changed.append(str(done.relative_to(folder)))
    coins = coin_table(folder)
    for c in cases:
        i = coins.index[(coins["market"] == c["market"]) & (coins["coin"] == c["coin"])][0]
        row = coins.loc[[i]].assign(coin=c["new"], first=str(pd.Timestamp(c["back"])))
        coins = pd.concat([coins.loc[:i], row, coins.loc[i + 1:]], ignore_index=True)
    work.mkdir(parents=True, exist_ok=True)
    coins.to_csv(work / "coins.csv", index=False)
    return [*changed, "coins.csv"]


def spreads(folder: Path, work: Path, m: str, mine: list[dict]) -> str:
    """Hourly half-spreads: other coins keep theirs; both parts of a split coin get what the builder
    computes from their own bars. First the unsplit coin is computed and must equal the table."""
    names = coin_table(folder).query("market == @m")["coin"].tolist()
    old = np.load(folder / f"{m}_60" / "hs.npy", mmap_mode="r")
    fine, new_fine = fine_names(folder, m), []
    for n in fine:
        new_fine += [n] + [c["new"] for c in mine if c["coin"] == n]
    cuts = {names.index(c["coin"]): c["hour"] for c in mine}
    new, hours = split_rows(old, cuts, np.nan), old.shape[1]
    t = {k: [np.load(f / f"{m}_5" / f"{k}.npy", mmap_mode="r") for f in (folder, work)]
         for k in ("gap", "hs_day")} if any(c["coin"] in fine for c in mine) else {}
    for c in mine:
        i = names.index(c["coin"])
        at = i + sum(j < i for j in cuts)
        if c["coin"] not in fine:
            continue
        j = fine.index(c["coin"])
        if not np.array_equal(hourly_spread(t["gap"][0][j], t["hs_day"][0][j], hours), old[i],
                              equal_nan=True):
            raise Refused(f"{c['coin']}: its half-spread cannot be computed again as it stands")
        for k, n in enumerate((c["coin"], c["new"])):
            j = new_fine.index(n)
            new[at + k] = hourly_spread(t["gap"][1][j], t["hs_day"][1][j], hours)
    save(work / f"{m}_60" / "hs.npy", new)
    return f"{m}_60/hs.npy"


def write_done(path: Path, to: Path, mine: list[dict]) -> None:
    """The list of 5-minute coins and what they were cut from, with the new coins in it."""
    d = json.loads(path.read_text())
    for c in mine:
        for k in ("names", "done"):
            if c["coin"] in d[k]:
                d[k].insert(d[k].index(c["coin"]) + 1, c["new"])
        for made in d.get("from", {}).values():
            for i, (name, first, last) in enumerate(list(made[1])):
                if name == c["coin"]:
                    begin = str(pd.Timestamp(c["back"]) - pd.Timedelta(hours=1))
                    made[1][i: i + 1] = [[name, first, str(pd.Timestamp(c["last"]))],
                                         [c["new"], begin, last]]
    to.parent.mkdir(parents=True, exist_ok=True)
    to.write_text(json.dumps(d))


# -------------------------------------------------------------------------------------- applying
def apply(folder: Path, cfg: dict, day: str | None = None, say=print) -> dict:
    day = day or dt.date.today().isoformat()
    keep, work = (folder.parent / f"{folder.name}_{x}" for x in (f"before_swaps_{day}",
                                                                 "swaps_unfinished"))
    if (folder / MANIFEST).exists():
        raise Refused(f"{folder / MANIFEST} exists: the swaps are split already")
    for p in (keep, work):
        if p.exists():
            raise Refused(f"{p} exists: look at it first")
    before = version(folder)
    if before != cfg["before"]:
        raise Refused(f"the tables are {before}, the list was drawn from {cfg['before']}")
    cases = checked(folder, cfg["cases"])
    changed = staged(folder, work, cases, say)
    files = {p: {"before": digest(folder / p), "after": digest(work / p)} for p in changed}
    for p in changed:                             # renames only: the originals are not rewritten
        (keep / p).parent.mkdir(parents=True, exist_ok=True)
        (folder / p).rename(keep / p)
        (work / p).rename(folder / p)
    for d in sorted(work.rglob("*"), reverse=True):
        d.rmdir()
    work.rmdir()
    wrong = [p for p, h in files.items() if digest(keep / p) != h["before"]
             or digest(folder / p) != h["after"]]
    if wrong:
        raise RuntimeError(f"moved, but the hashes differ: {wrong}")
    out = {"applied": day, "script": "scripts/data/crypto_swaps.py",
           "list_sha256": digest(CONFIG), "version_before": before,
           "version_after": version(folder),
           "originals": str(keep), "cases": [{k: c[k] for k in (
               "market", "coin", "new", "last", "back", "factor", "ratio", "source")}
               for c in cases], "files": files}
    (folder / MANIFEST).write_text(json.dumps(out, indent=1) + "\n")
    return out


def main(argv=None) -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    g = p.add_mutually_exclusive_group(required=True)
    for k in ("scan", "check", "apply"):
        g.add_argument(f"--{k}", action="store_true")
    a, cfg, folder = p.parse_args(argv), config(), default_folder()
    if a.scan:
        t = scan(folder, cfg["fold"])
        print(t.to_string(index=False) if len(t) else "no price jumps between two bars")
    elif a.check:
        for c in checked(folder, cfg["cases"]):
            print(f"{c['coin']} -> {c['new']} from {c['back']}: ratio {c['ratio']:.6g}")
    else:
        got = apply(folder, cfg)
        print(f"{got['version_before']} -> {got['version_after']}; originals in {got['originals']}")


if __name__ == "__main__":
    main()
