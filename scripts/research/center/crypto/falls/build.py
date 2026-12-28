# ruff: noqa: E501
"""Plan `cr_fall_goes_on`: the one builder of the tables of every step, straight from the archive's zips.

``python build.py START END``   hours and 5-minute bars that end in (START 00:00, END 00:00 of the next day], to <store>/nl_results/center/crypto/falls/START_END
``python build.py --compare``   closes at 00:00 and 01:00 of 40 contracts, 2020 to 2024, against the desk's tables; prints how many differ, keeps nothing

A column is a symbol and a life. Spans need the frozen plan; days from 2025 on also an entered read; a later step the one before it passed (`allowed`).
"""

from __future__ import annotations

import json
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
sys.path[:0] = [str(HERE), str(ROOT / "scripts/data"), str(ROOT / "scripts/nl"), str(ROOT)]
import crypto_archive as ca  # noqa: E402
from cases import HOLDS, NOT, OPEN_HOURS, Cases, Market, base_of, excluded, store  # noqa: E402
from crypto_base import costs  # noqa: E402

PLAN = "cr_fall_goes_on"
NL = ROOT / "docs/research/next-level"
H1, BAR = pd.Timedelta(hours=1), pd.Timedelta(minutes=5)
FOLD = 3.0
# step -> first and last day of decision, last day of the daily series, days of the tables (about 120 days before: 60 days of trading, 30 days of volume, quiet days)
STEPS = {"step1": {"first": "2022-01-01", "last": "2024-12-31", "series": "2024-12-31", "tables": ("2021-09-01", "2024-12-31")},
         "step2": {"first": "2020-04-01", "last": "2021-12-31", "series": "2022-01-05", "tables": ("2020-01-01", "2022-01-07")},
         "step3": {"first": "2025-01-01", "last": "2026-11-23", "series": "2026-11-29", "tables": ("2024-09-01", "2026-11-30")}}


def home() -> Path:
    return store() / "nl_results/center/crypto/falls"


def arch() -> Path:
    return store() / "ext/crypto_archive"


# ------------------------------------------------------------------ who may open what

def frozen() -> bool:
    from bench import prereg
    try:
        prereg.require_frozen(PLAN)
    except Exception as e:                                                       # noqa: BLE001  whatever is wrong with the freeze, the answer is no
        print("not frozen:", e)
        return False
    return True


def entered() -> bool:
    return any(f",{PLAN},locked," in x for x in (NL / "locked_reads.csv").read_text().splitlines())


def passed(step: str) -> bool:
    f = home() / f"{step}.json"
    return f.exists() and json.loads(f.read_text()).get("passed") is True


def allowed(a: str, b: str, is_frozen=frozen, is_entered=entered, has_passed=passed) -> None:
    """Refuses a span before any file is opened."""
    if not is_frozen():
        raise SystemExit(f"{PLAN} is not frozen: only --compare")
    a, b = pd.Timestamp(a), pd.Timestamp(b)
    if a < pd.Timestamp(STEPS["step1"]["tables"][0]) and not has_passed("step1"):
        raise SystemExit("days before September 2021 belong to step 2: step 1 has not passed")
    if b > pd.Timestamp("2024-12-31") and not (is_entered() and has_passed("step1") and has_passed("step2")):
        raise SystemExit("days after 2024-12-31 are locked: steps 1 and 2 must have passed and the read must be entered in locked_reads.csv")


# ------------------------------------------------------------------ files

def listing(kind: str, tier: str, a: str, b: str) -> dict[str, list[str]]:
    """Symbol -> files with days in [a, b]; monthly files are cut on reading."""
    f = pd.read_csv(arch() / f"plan/files_{tier}.csv.gz", dtype=str, keep_default_na=False)
    f = f[(f.market == "um") & (f.kind == kind) & (f.interval == {"1h": "1h", "5m": "5m"}.get(tier_interval(kind, tier), ""))]
    m = f.date.str.len() == 7
    f = f[(m & (f.date >= a[:7]) & (f.date <= b[:7])) | (~m & (f.date >= a) & (f.date <= b))]
    return f.sort_values("date").groupby("symbol")["key"].apply(list).to_dict()


def tier_interval(kind: str, tier: str) -> str:
    return "" if kind == "fundingRate" else "1h" if tier == "A" else "5m"


def bodies(keys: list[str]) -> list[bytes]:
    return [p.read_bytes() for p in (arch() / "raw" / k for k in keys) if p.exists()]


def bars(keys: list[str], interval: str, a, b) -> pd.DataFrame | None:
    raw = bodies(keys)
    if not raw:
        return None
    f = pd.concat([ca.read_klines(x, interval) for x in raw], ignore_index=True).drop_duplicates("bar_end").sort_values("bar_end")
    f = f[(f.volume > 0) & (f.bar_end > a) & (f.bar_end <= b)]                    # dead contracts go on printing empty bars
    return None if f.empty else f.reset_index(drop=True)


def lives(f: pd.DataFrame) -> tuple[np.ndarray, list[dict]]:
    """Life of every hourly bar (1, 2, ...), and every jump beyond threefold. New: after more than five days without a trade, or beyond threefold after a pause."""
    wait, ratio = f.bar_end.diff(), (f.close / f.close.shift(1)).to_numpy()
    with np.errstate(divide="ignore", invalid="ignore"):
        jump = np.abs(np.log(ratio)) > np.log(FOLD)
    hole, unit = (wait > pd.Timedelta(hours=OPEN_HOURS)).to_numpy(), jump & (wait > H1).to_numpy()
    life = np.cumsum(hole | unit) + 1
    seen = [{"bar_end": f.bar_end[j], "times": float(ratio[j]), "hours without trade": wait[j] / H1 - 1,
             "read as": "end by a hole" if hole[j] else "new unit" if unit[j] else "move"} for j in np.flatnonzero(jump)]
    return life, seen


def hourly(job) -> dict | None:
    sym, keys, fkeys, a, b = job
    f = bars(keys, "1h", a, b)
    if f is None:
        return None
    life, seen = lives(f)
    pay = pd.Series(dtype=float)
    raw = bodies(fkeys)
    if raw:
        t = pd.concat([ca.read_zip_csv(x) for x in raw], ignore_index=True)
        pay = t["last_funding_rate"].astype(float).groupby(ca.to_utc(t["calc_time"]).dt.round("1h").to_numpy()).last()
    return {"sym": sym, "at": ((f.bar_end - a) / H1).to_numpy().round().astype(int) - 1, "life": life, "jumps": seen, "pay": pay,
            **{k: f[c].to_numpy(float) for k, c in (("close", "close"), ("high", "high"), ("quote", "quote_volume"), ("trades", "trades"))}}


def plain_of(symbol: str) -> str:
    return symbol.replace("SETTLED", "")


BARS = ("at", "life", "close", "high", "quote", "trades")


def without_copies(got: dict[str, dict]) -> dict[str, dict]:
    """The archive holds some ended contracts twice, the second time as `...SETTLED`: bars the plain symbol has as well are taken out of the copy."""
    out = {}
    for s, g in got.items():
        plain = got.get(plain_of(s)) if s.endswith("SETTLED") else None
        if plain is not None:
            same = pd.Series(plain["trades"], plain["at"]).reindex(g["at"]).to_numpy() == g["trades"]
            g = g | {k: g[k][~same] for k in BARS}
            if not len(g["at"]):
                continue
        out[s] = g
    return out


def join_pieces(got: dict[str, dict], t0: pd.Timestamp) -> dict[str, dict]:
    """What is left of a `...SETTLED` piece is the end of the contract of that symbol whose last hourly bar lies at most an hour before the piece's first one (hours
    in which Bitcoin did not trade are none): its bars are joined to it and the lives counted anew. Without such a contract it stays a coin of its own."""
    out = dict(got)
    clock = np.arange(max(int(g["at"][-1]) for g in got.values()) + 2)
    if "BTCUSDT" in got:
        clock = np.cumsum(np.isin(clock, got["BTCUSDT"]["at"]))
    pieces = [(int(g["at"][g["life"] == x][0]), s, x) for s, g in got.items() if s.endswith("SETTLED") and plain_of(s) in got for x in np.unique(g["life"])]
    for first, s, x in sorted(pieces):
        g, p = out[s], out[plain_of(s)]
        m = g["life"] == x
        last, before = int(g["at"][m][-1]), p["at"][p["at"] < first]
        if not len(before) or clock[first] - clock[before[-1]] > 1 or np.any((p["at"] >= first) & (p["at"] <= last)):
            continue
        new = {k: np.r_[p[k], g[k][m]] for k in BARS}
        order = np.argsort(new["at"], kind="stable")
        new = {k: v[order] for k, v in new.items()}
        new["life"], new["jumps"] = lives(pd.DataFrame({"bar_end": t0 + (new["at"] + 1) * H1, "close": new["close"]}))
        out[plain_of(s)] = p | new | {"pieces": [*p.get("pieces", []), (s, first, last)]}
        rest = {k: g[k][~m] for k in BARS}
        if len(rest["at"]):
            out[s] = g | rest
        else:
            del out[s]
    return out


# ------------------------------------------------------------------ hourly tables

def contracts() -> set[str]:
    u = pd.read_csv(arch() / "plan/universe.csv", keep_default_na=False)
    out = excluded()
    return {s for s in u[u.market == "um"].symbol if s not in out and base_of(s) not in NOT}


def hourly_tables(a: str, b: str, pool, only: set[str] | None = None) -> tuple[dict, pd.DataFrame, list[dict]]:
    t0, t1 = pd.Timestamp(a), pd.Timestamp(b) + pd.Timedelta(days=1)
    T = int((t1 - t0) / H1)
    ks, fs, ours = listing("klines", "A", a, b), listing("fundingRate", "A", a, b), contracts() if only is None else only
    jobs = [(s, k, fs.get(s, []), t0, t1) for s, k in sorted(ks.items()) if s in ours]
    got = join_pieces(without_copies({g["sym"]: g for g in pool.map(hourly, jobs, chunksize=4) if g}), t0)
    cols = [(s, x) for s, g in got.items() for x in np.unique(g["life"])]
    X = {k: np.full((T, len(cols)), np.nan, d) for k, d in (("close", np.float64), ("high", np.float64), ("quote", np.float32))} | {"funding": np.zeros((T, len(cols)), np.float32)}
    rows, jumps = [], []
    for c, (s, x) in enumerate(cols):
        g = got[s]
        m = g["life"] == x
        at = g["at"][m]
        for k in ("close", "high", "quote"):
            X[k][at, c] = g[k][m]
        r = ((g["pay"].index - t0) / H1).to_numpy().round().astype(int) - 1 if len(g["pay"]) else np.zeros(0, int)
        ok = (r >= at[0]) & (r <= at[-1])
        X["funding"][r[ok], c] = g["pay"].to_numpy()[ok]
        before = [j for j in g["jumps"] if j["bar_end"] == t0 + (at[0] + 1) * H1]
        rows.append({"symbol": s, "life": int(x), "first": t0 + (at[0] + 1) * H1, "last": t0 + (at[-1] + 1) * H1,
                     "piece": ";".join(f"{q}:{u}:{v}" for q, u, v in g.get("pieces", []) if at[0] <= u <= at[-1]), "why": "first in the span" if x == 1 else "new unit of the price" if before and before[0]["read as"] == "new unit" else "more than five days without a trade"})
    for s, g in got.items():
        jumps += [{"symbol": s} | j for j in g["jumps"]]
    return X, pd.DataFrame(rows), jumps


# ------------------------------------------------------------------ 5-minute bars

def fine(job) -> dict:
    """Half-spread at every full hour, and the 5-minute bars kept."""
    sym, keys, pieces, columns, a, b = job                                               # columns: (column, first hour row, last hour row, windows)
    f = [bars(keys, "5m", a, b)] + [bars(k, "5m", a + u * H1, a + (v + 1) * H1) for k, u, v in pieces]      # the joined end of a contract, from its own files
    f = [x for x in f if x is not None]
    f = pd.concat(f, ignore_index=True).drop_duplicates("bar_end").sort_values("bar_end") if f else None
    n = int((b - a) / BAR)
    if f is None:
        return {"sym": sym, "hs": None, "keep": []}
    at = ((f.bar_end - a) / BAR).to_numpy().round().astype(int) - 1
    x = {k: np.full(n, np.nan) for k in ("open", "high", "low", "close", "gap")}
    for k in ("open", "high", "low", "close"):
        x[k][at] = f[k]
    x["gap"][at] = costs.bar_gap(f.volume.to_numpy(), f.quote_volume.to_numpy(), f.taker_buy_base.to_numpy(), f.taker_buy_quote.to_numpy(), f.close.to_numpy())
    day = costs.day_values(x["gap"].astype("float32"), *(x[k].astype("float32") for k in ("open", "high", "low", "close")))
    recent = costs.last_bars(x["gap"][:, None])[11::12]                          # the twelve bars that end at each full hour
    ended = (np.arange(len(recent)) + 1) // 24 - 1                               # the last day that has ended then
    hs = costs.charged(day[:, None], recent, ended)[:, 0]
    keep = []
    for col, r0, r1, windows in columns:
        mine = np.zeros(n, bool)
        mine[12 * r0 : 12 * (r1 + 1)] = True
        for s, e in windows:
            keep.append((col, s, *(np.where(mine[s:e], x[k][s:e], np.nan).astype(np.float64) for k in ("open", "high", "close"))))
    return {"sym": sym, "hs": hs, "keep": keep}


def spans(days: list[int], n: int) -> list[tuple[int, int]]:
    """5-minute bars from 00:00 of each day to a day after the longest hold, joined where they touch."""
    out: list[list[int]] = []
    for k in sorted(days):
        s, e = 288 * k, min(288 * (k + max(HOLDS) + 1) + 12, n)
        if out and s <= out[-1][1]:
            out[-1][1] = max(out[-1][1], e)
        else:
            out.append([s, e])
    return [(s, e) for s, e in out]


def fine_tables(M: Market, a: str, b: str, names: pd.DataFrame, pool) -> dict:
    t0, n = pd.Timestamp(a), M.T * 12
    C = Cases(M)
    need = C.needed(0, M.K)
    files, by = listing("klines", "B", a, b), {}
    for i in range(M.N):
        if i in need or i == M.btc:
            r = np.flatnonzero(M.traded[:, i])
            w = [(0, n)] if i == M.btc else spans(need.get(i, []), n)
            nxt = M.after(i)
            if nxt >= 0 and any(r[-1] < 24 * (k + max(HOLDS)) for k in need.get(i, [])):                    # held at the end of a life: the first hour of the next one
                f = 12 * int(np.flatnonzero(M.traded[:, nxt])[0])
                by.setdefault(M.symbols[i], []).append((nxt, f // 12, M.T - 1, [(f, f + 12)]))
            by.setdefault(M.symbols[i], []).append((i, r[0], r[-1], w))
    joined = {s: [(q, int(u), int(v)) for x in g if x for q, u, v in (y.split(":") for y in x.split(";"))] for s, g in names.fillna("").groupby("symbol").piece}
    jobs = [(s, files.get(s, []), [(files.get(q, []), u, v) for q, u, v in joined.get(s, [])], c, t0, t0 + M.T * H1) for s, c in by.items()]
    hs, keep = np.full((M.T, M.N), np.nan, np.float32), []
    for g in pool.map(fine, jobs, chunksize=2):
        for i, *_ in by[g["sym"]] if g["hs"] is not None else ():
            hs[:, i] = g["hs"]
        keep += g["keep"]
    return {"hs": hs, "keep": keep}


def book_file(symbol: str, day: pd.Timestamp) -> Path:
    return arch() / f"reduced/data/futures/um/daily/bookDepth/{symbol}/{symbol}-bookDepth-{day:%Y-%m-%d}.parquet"


class Book:
    """Dollars within 1% of the price in the last minute before a fill: sellers' side (+1) for a purchase, buyers' side (-1) for a sale; nan where there is no file."""

    def __init__(self, M: Market):
        self.M, self.had = M, {}

    def __call__(self, i: int, j: int, side: int) -> float:
        end = self.M.t0 + (j + 1) * BAR
        day = (end - pd.Timedelta(seconds=1)).normalize()
        key = (self.M.symbols[i], day)
        if key not in self.had:
            f = book_file(*key)
            self.had[key] = pd.read_parquet(f, columns=["bar_end", "percentage", "notional"]) if f.exists() else None
        d = self.had[key]
        if d is None:
            return np.nan
        d = d[(d.percentage == side) & (d.bar_end <= end) & (d.bar_end > end - pd.Timedelta(minutes=1))]
        return float(d.notional.iloc[-1]) if len(d) and d.notional.iloc[-1] > 0 else np.nan


def write(folder: Path, a: str, X: dict, names: pd.DataFrame, jumps: list[dict], F: dict) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(folder / "hours.npz", **{k: v if k in ("close", "high") else v.astype(np.float32) for k, v in X.items()}, hs=F["hs"])
    seg = [(c, s, len(o)) for c, s, o, _, _ in F["keep"]]
    np.savez_compressed(folder / "bars5.npz", seg=np.array(seg, np.int64), **{k: np.concatenate([x[f] for x in F["keep"]]) for f, k in ((2, "open"), (3, "high"), (4, "close"))})
    names.to_csv(folder / "names.csv", index=False)
    pd.DataFrame(jumps, columns=["symbol", "bar_end", "times", "hours without trade", "read as"]).to_csv(folder / "jumps.csv", index=False)
    (folder / "done.json").write_text(json.dumps({"t0": a, "data": "crypto_archive raw zips"}))


def pieces_of(names: pd.DataFrame) -> dict[int, list[tuple[int, int]]]:
    """Column -> first and last hour of the parts joined from `...SETTLED`."""
    return {i: [tuple(map(int, y.split(":")[1:])) for y in x.split(";")] for i, x in enumerate(names.piece.fillna("")) if x}


def load(a: str, b: str) -> Market:
    d = home() / f"{a}_{b}"
    if not (d / "done.json").exists():
        raise SystemExit(f"no tables: python build.py {a} {b}")
    H, F, names = np.load(d / "hours.npz"), np.load(d / "bars5.npz"), pd.read_csv(d / "names.csv")
    x, w, at = {k: F[k] for k in ("open", "high", "close")}, {}, 0
    for c, s, n in F["seg"]:
        w.setdefault(int(c), []).append((int(s), *(x[k][at : at + n] for k in ("open", "high", "close"))))
        at += n
    M = Market(a, names.symbol, H["close"], H["high"], H["quote"], H["hs"], H["funding"], names.life, w)
    M.pieces = pieces_of(names)
    M.book = Book(M)
    return M


# ------------------------------------------------------------------ commands

def compare(count: int = 40) -> None:
    """Closes at 00:00 and 01:00 and the lives of a sample, 2020 to 2024, against nl_results/crypto_base/dev/um_60."""
    dev = store() / "nl_results/crypto_base/dev"
    c = pd.read_csv(dev / "coins.csv", keep_default_na=False)
    um = c[c.market == "um"].reset_index(drop=True)
    named = ["BNXUSDT", "ICPUSDT", "TLMUSDT", "LUNAUSDT", "WAVESUSDT"]
    ours = contracts()
    rest = sorted(set(um.symbol) & ours - set(named))
    pick = named + sorted(np.random.default_rng(20261228).choice(rest, count - len(named), replace=False).tolist())
    also = {s for s in ours if plain_of(s) in {plain_of(x) for x in pick}} - set(pick)      # both halves of a contract that is split over two symbols
    with ProcessPoolExecutor(2) as pool:
        X, names, jumps = hourly_tables("2020-01-01", "2024-12-31", pool, only=set(pick) | also)
    desk = np.load(dev / "um_60/close.npy", mmap_mode="r")
    trades = np.load(dev / "um_60/trades.npy", mmap_mode="r")
    hour = (np.arange(X["close"].shape[0]) + 1) % 24
    at = np.isin(hour, (0, 1))
    n = differ = mine_only = desk_only = 0
    here, there = names.symbol.map(plain_of), um.symbol.map(plain_of)            # a contract and its `...SETTLED` piece together: here they are joined, at the desk not
    for s in sorted(set(here)):
        m, d = X["close"][at][:, (here == s).to_numpy()], np.asarray(desk[(there == s).to_numpy()], float).T[at]
        d = np.where(np.asarray(trades[(there == s).to_numpy()]).T[at] > 0, d, np.nan)
        p, q = np.nanmax(np.c_[m, np.full(len(m), np.nan)], axis=1), np.nanmax(np.c_[d, np.full(len(d), np.nan)], axis=1)
        both = np.isfinite(p) & np.isfinite(q)
        bad = both & (np.abs(p / q - 1) > 1e-6)
        n, differ = n + int(both.sum()), differ + int(bad.sum())
        mine_only, desk_only = mine_only + int((np.isfinite(p) & ~np.isfinite(q)).sum()), desk_only + int((~np.isfinite(p) & np.isfinite(q)).sum())
        if m.shape[1] != d.shape[1]:
            print(f"  {s}: {m.shape[1]} lives here, {d.shape[1]} at the desk")
    print(f"contracts {len(pick)} (and {sorted(also)}); closes at 00:00 and 01:00 in both {n}, of them different by more than 0.0001%: {differ}; only here {mine_only}, only at the desk {desk_only}")
    print("joined:", names[names.piece != ""][["symbol", "life", "first", "last", "piece"]].to_string(index=False))
    print("lives after the first:", names[names.life > 1].to_string(index=False))
    print("jumps beyond threefold:", pd.DataFrame(jumps).to_string(index=False) if jumps else "none")


def main() -> None:
    if sys.argv[1:] == ["--compare"]:
        return compare()
    a, b = sys.argv[1:3]
    allowed(a, b)
    t = time.time()
    with ProcessPoolExecutor(2) as pool:
        X, names, jumps = hourly_tables(a, b, pool)
        print(f"hours done, {len(names)} columns, {time.time() - t:.0f} s", flush=True)
        M = Market(a, names.symbol, X["close"], X["high"], X["quote"], funding=X["funding"], lives=names.life)
        F = fine_tables(M, a, b, names, pool)
    out = home() / f"{a}_{b}"
    write(out, a, X, names, jumps, F)
    print("jumps beyond threefold:\n", pd.DataFrame(jumps).to_string() if jumps else "none")
    print("lives after the first:\n", names[names.life > 1].to_string())
    cut = names[names.symbol.str.endswith("SETTLED")]
    print("pieces under ...SETTLED, joined:\n", names[names.piece != ""].to_string(), "\nleft as coins of their own:\n", cut.to_string())
    swaps = yaml.safe_load((ROOT / "config/token_swaps.yaml").read_text())["cases"]
    print("listed new units of perpetuals:", [c["coin"] for c in swaps if c["market"] == "um"])
    print(f"{out}: {sum(p.stat().st_size for p in out.iterdir()) / 1e6:.0f} MB, {time.time() - t:.0f} s")


if __name__ == "__main__":
    main()
