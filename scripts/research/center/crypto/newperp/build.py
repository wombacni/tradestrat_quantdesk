# ruff: noqa: E501
"""Plan `cr_new_perp_short`: who may open what, and the tables of a period, cut straight from the archive's zips.

The tables of 2021 to 2024 may be built at any time: they hold no outcome. Outcomes, and anything of 2025 or later, need the frozen plan and the frozen program (`gate`).
A file is opened only by `read_file`, which looks at the date in its name first: 2025 or later needs the frozen plan, step 1 saved as passed and the read entered in
locked_reads.csv; December 2026 is never opened. Every process asks anew. Tables go to <store>/nl_results/center/crypto/newperp/dev or /read:
  hours.npz   close, high, dollars, funding rate, funding stamp; row x contract (kept by the archive's exclusion list, no index, no `SETTLED` copy)
  bars5.npz   5-minute close, high and gap for the weeks that are held (short: from the hour of the fill to a day and five days after the exit; the ten: to a day after)
  names.csv   contract, days with trades before the tables, first hour ever, candidate, known, late, months with a funding file
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import re
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from cases import (
    CFG,
    FIVE_DAYS,
    HERE,
    HOLD,
    PLAN,
    ROOT,
    Found,
    Market,
    Period,
    find,
    not_a_coin,
    period,
    store,
)

sys.path[:0] = [str(ROOT / "scripts/data"), str(ROOT / "scripts/nl"), str(ROOT)]
import crypto_archive as ca  # noqa: E402
from crypto_base import costs  # noqa: E402

H1, BAR = pd.Timedelta(hours=1), pd.Timedelta(minutes=5)
LOCKED_FROM, NEVER = "2025-01", "2026-12"                                                      # months; text sorts like time
PROCESSES = 1                                                                                  # one worker beside the program itself: at most two at a time
NOTES = ROOT / "docs/research/center/departments/crypto/notes"
REPAIR = "docs/research/center/departments/crypto/notes/crypto-r02_newperp_repair.md"


class Locked(RuntimeError):
    """Something is asked for that nobody may open yet."""


def home() -> Path:
    return store() / "nl_results/center/crypto/newperp"


def arch() -> Path:
    return store() / "ext/crypto_archive"


# ------------------------------------------------------------------ the locks

def prereg():
    from bench import prereg as p
    return p


def frozen() -> bool:
    try:
        prereg().require_frozen(PLAN)
    except Exception as e:                                                                     # noqa: BLE001  whatever is wrong with the freeze, the answer is no
        print("not frozen:", e)
        return False
    return True


def frozen_rows() -> list[dict]:
    return [r for r in prereg().registry.read_csv_rows(prereg().frozen_path(), prereg().FROZEN_HEADER) if r["id"] == PLAN]


# what decides about a figure: the program, its settings and names, and the three files of the desk it reads with
PROGRAM = "scripts/research/center/crypto/newperp"
WATCHED = [PROGRAM, f"config/research/{PLAN}.yaml", "config/research/crypto_base.yaml", "scripts/nl/crypto_base/costs.py", "scripts/data/crypto_archive.py"]


def git(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True)


def changed() -> str:
    """'' if everything watched is as in the commit of the last frozen row; else what is not. A later row than the first counts only as a dated amendment with its reason.
    The plan's own text is held by its sum (`frozen`)."""
    rows = frozen_rows()
    if not rows:
        return "no frozen row"
    last = rows[-1]
    if len(rows) > 1 and not (last["amendment"].strip() and last["time"].strip()):
        return "the plan was frozen again without a dated amendment"
    if not last["commit"] or git("cat-file", "-e", f"{last['commit']}^{{commit}}").returncode:
        return f"the frozen commit {last['commit']!r} is not known here"
    for f in WATCHED:
        if git("cat-file", "-e", f"{last['commit']}:{f}").returncode:
            return f"{f} is not in the frozen commit"
    d = git("diff", "--name-only", last["commit"], "--", *WATCHED)
    new = git("ls-files", "--others", "--exclude-standard", "--", PROGRAM)
    if d.returncode or new.returncode:
        return "git does not answer"
    return ", ".join(sorted({*d.stdout.split(), *new.stdout.split()}))


def last_freeze() -> dict[str, str] | None:
    """Sum of the plan and commit of the program in the last frozen row."""
    rows = frozen_rows()
    return {k: rows[-1][k] for k in ("sha256", "commit")} if rows else None


def passed() -> bool:
    """Step 1 passed, and under the freeze that holds now: after step 1 neither plan nor program is amended (section 6a)."""
    f = home() / "step1.json"
    if not f.exists():
        return False
    j = json.loads(f.read_text())
    return j.get("passed") is True and "made-up prices" not in j and j.get("frozen") is not None and j["frozen"] == last_freeze()


def entered() -> bool:
    """A row of the read that names the sum and the commit of the last frozen row."""
    z = last_freeze()
    return z is not None and any(r["kind"] == "locked" and (r["hash"], r["commit"]) == (z["sha256"], z["commit"]) for r in prereg().locked_reads(PLAN))


def traces(step: str) -> list[str]:
    """What a step leaves behind: its files, its page, its rows in the register."""
    out = [str(f) for f in (*(home() / f"{step}{x}" for x in (".json", "_cases.csv", "_daily.csv")), NOTES / f"crypto-r02_newperp_{step}.txt") if f.exists()]
    r = prereg().registry
    if any(x["candidate"] == PLAN and x["note"].startswith(f"{step};") for x in r.read_csv_rows(r.registry_path(), r.HEADER)):
        out.append("registry.csv")
    return out


def sum_of(f: Path) -> str:
    return hashlib.sha256(f.read_bytes()).hexdigest()


def repaired() -> str:
    """The sum of a mended build.py if section 6a allows it: step 2 has left no trace, build.py is committed, and the committed note of the repair names its sum. Else ''."""
    new = sum_of(ROOT / PROGRAM / "build.py")
    note = git("show", f"HEAD:{REPAIR}")
    if traces("step2") or note.returncode or new not in note.stdout or git("diff", "--quiet", "HEAD", "--", REPAIR, f"{PROGRAM}/build.py").returncode:
        return ""
    return new


def gate(which: str) -> None:
    """Refuses before a file is opened: any run on real outcomes without the frozen plan and program; the read without step 1 passed and the row in locked_reads.csv."""
    if which not in ("dev", "read"):
        raise Locked("dev or read")
    if not frozen():
        raise Locked(f"{PLAN} is not frozen: only `compare`, `build dev` and `dry`, which show no outcome")
    what = changed()
    if what and not (which == "read" and what == f"{PROGRAM}/build.py" and repaired()):
        raise Locked(f"not as frozen: {what}. Restore it; before step 1 a dated amendment is possible, afterwards only a mended build.py with its note (section 6a)")
    if which == "read":
        if not passed():
            raise Locked("step 1 has not been saved as passed under the freeze that holds now")
        if not entered():
            raise Locked("the read is not entered in locked_reads.csv with the sum and the commit of the last frozen row")


_OPEN = False


def may_open(path) -> Path:
    """The path itself, if the date in its name allows it."""
    global _OPEN
    m = re.search(r"(\d{4}-\d{2})(-\d{2})?\.(zip|parquet)$", str(path))
    if not m:
        raise Locked(f"{Path(path).name} carries no date in its name: not opened")
    if m[1] >= NEVER:
        raise Locked(f"{Path(path).name} lies after the last month of the plan: not opened")
    if m[1] >= LOCKED_FROM and not _OPEN:
        gate("read")
        _OPEN = True
    return Path(path)


def read_file(path) -> bytes:
    return may_open(path).read_bytes()


# ------------------------------------------------------------------ names

def names() -> pd.DataFrame:
    """names.csv, checked: made from the archive's list with the sum in the settings, and the same that newperp/names.py makes from it now."""
    here = ROOT / CFG["names"]["file"]
    got = hashlib.sha256((arch() / "plan/universe.csv").read_bytes()).hexdigest()[:16]
    if got != CFG["names"]["source_sha256"]:
        raise SystemExit(f"plan/universe.csv has the sum {got}, the settings say {CFG['names']['source_sha256']}")
    spec = importlib.util.spec_from_file_location("newperp_names", here.with_name("names.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    with tempfile.TemporaryDirectory() as d:
        mod.__file__, mod.print = f"{d}/names.py", lambda *a, **k: None
        mod.main()
        if (Path(d) / "names.csv").read_bytes() != here.read_bytes():
            raise SystemExit("names.csv is not what names.py makes from plan/universe.csv")
    return pd.read_csv(here, keep_default_na=False)


def contracts() -> list[str]:
    """Every perpetual that may be a case, one of the ten or an old coin."""
    u = pd.read_csv(arch() / "plan/universe.csv", keep_default_na=False)
    out = not_a_coin()
    u = u[(u.market == "um") & (u.excluded == "") & ~u.base.isin(out) & ~u.symbol.str.contains("SETTLED")]
    return sorted(u.symbol)


# ------------------------------------------------------------------ files

def listing(tier: str, kind: str, last: str) -> dict[str, dict[str, str]]:
    """Contract -> month -> file, up to the month `last`."""
    f = pd.read_csv(arch() / f"plan/files_{tier}.csv.gz", dtype=str, keep_default_na=False)
    f = f[(f.market == "um") & (f.kind == kind) & (f.interval == {"A": "1h", "B": "5m"}[tier] if kind == "klines" else f.kind == kind) & (f.date.str.len() == 7) & (f.date <= last)]
    out: dict[str, dict[str, str]] = {}
    gone = [k for k in f.key if not (arch() / "raw" / k).exists()]
    if gone:
        raise SystemExit(f"{len(gone)} files of the archive's list are not on the disk, first {gone[:3]}: a hole would look like the end of a contract")
    for s, d, k in zip(f.symbol, f.date, f.key, strict=True):
        out.setdefault(s, {})[d] = k
    return out


def bars(keys: list[str], interval: str) -> pd.DataFrame | None:
    if not keys:
        return None
    f = pd.concat([ca.read_klines(read_file(arch() / "raw" / k), interval) for k in keys], ignore_index=True)
    f = f[f.volume > 0].drop_duplicates("bar_end").sort_values("bar_end")                      # ended contracts go on printing empty bars
    return None if f.empty else f.reset_index(drop=True)


def hourly(job) -> dict | None:
    """The hours of one contract from its first file on; what lies before the tables gives the first bar and the days with trades only."""
    sym, keys, fkeys, t0, t1 = job
    f = bars(keys, "1h")
    if f is None:
        return None
    before = f[f.bar_end <= t0]
    g = f[(f.bar_end > t0) & (f.bar_end <= t1)]
    pay = pd.Series(dtype=float)
    if fkeys:
        t = pd.concat([ca.read_zip_csv(read_file(arch() / "raw" / k)) for k in fkeys], ignore_index=True)
        t = t.drop_duplicates("calc_time")
        pay = t["last_funding_rate"].astype(float).groupby(ca.to_utc(t["calc_time"]).dt.floor("1h").to_numpy()).sum()
        pay = pay[(pay.index > t0) & (pay.index <= t1)]
    return {"sym": sym, "first": f.bar_end[0], "age0": int((before.bar_end - H1).dt.normalize().nunique()), "at": place(g.bar_end, t0, H1), "pay_at": place(pd.Series(pay.index), t0, H1), "pay": pay.to_numpy(float),
            **{k: g[c].to_numpy(float) for k, c in (("close", "close"), ("high", "high"), ("quote", "quote_volume"))}}


def place(end: pd.Series, t0: pd.Timestamp, step: pd.Timedelta) -> np.ndarray:
    return ((pd.DatetimeIndex(end) - t0) / step).to_numpy().round().astype(int) - 1


def fine(job) -> dict:
    """5-minute close, high and gap of one contract for its windows; only the months they touch are opened."""
    sym, files, windows, t0 = job
    out = {"sym": sym, "keep": []}
    months = sorted({f"{m}" for s, e in windows for m in pd.period_range(t0 + s * BAR, t0 + e * BAR - BAR, freq="M")})
    f = bars([files[m] for m in months if m in files], "5m")
    if f is None:
        return out
    at = place(f.bar_end, t0, BAR)
    gap = costs.bar_gap(f.volume.to_numpy(), f.quote_volume.to_numpy(), f.taker_buy_base.to_numpy(), f.taker_buy_quote.to_numpy(), f.close.to_numpy())
    for s, e in windows:
        m = (at >= s) & (at < e)
        x = np.full((3, e - s), np.nan)
        x[:, at[m] - s] = f.close[m], f.high[m], gap[m]
        out["keep"].append((s, x))
    return out


# ------------------------------------------------------------------ tables

def windows_of(M: Market, F: Found) -> dict[int, list[tuple[int, int]]]:
    """Contract -> 5-minute bars that are needed."""
    want: dict[int, list[list[int]]] = {}
    for c in [*F.cases, *F.later.values(), *F.like.values()]:
        x = 24 * c.k + HOLD
        want.setdefault(c.i, []).append([12 * 24 * c.k, 12 * (x + 25 + FIVE_DAYS)])
        for j in [*c.ten, M.btc]:
            want.setdefault(int(j), []).append([12 * 24 * c.k, 12 * (x + 26)])
    out = {}
    for i, w in want.items():
        got: list[list[int]] = []
        for s, e in sorted(w):
            e = min(e, 12 * M.T)
            if got and s <= got[-1][1]:
                got[-1][1] = max(got[-1][1], e)
            else:
                got.append([s, e])
        out[i] = [(s, e) for s, e in got]
    return out


def tables(P: Period, say=print) -> Market:
    """Everything of a period in memory. The caller has asked the locks; every file asks them again."""
    t, t0, t1 = time.time(), pd.Timestamp(P.tables), pd.Timestamp(P.end) + pd.Timedelta(days=1)
    T, last = int((t1 - t0) / H1), P.end[:7]
    N, ours = names().set_index("symbol"), contracts()
    ks, fs = listing("A", "klines", last), listing("A", "fundingRate", last)
    with ProcessPoolExecutor(PROCESSES) as pool:
        jobs = [(s, [ks[s][m] for m in sorted(ks[s])], [fs[s][m] for m in sorted(fs.get(s, {})) if m >= P.tables[:7]], t0, t1) for s in ours if s in ks]
        got = [g for g in pool.map(hourly, jobs, chunksize=4) if g is not None and len(g["at"])]
        X = {k: np.full((T, len(got)), np.nan) for k in ("close", "high", "quote")} | {"funding": np.zeros((T, len(got))), "stamp": np.zeros((T, len(got)), bool)}
        for c, g in enumerate(got):
            for k in ("close", "high", "quote"):
                X[k][g["at"], c] = g[k]
            X["funding"][g["pay_at"], c], X["stamp"][g["pay_at"], c] = g["pay"], True
        rows = [{"symbol": g["sym"], "age0": g["age0"], "first": g["first"], "candidate": N["in"][g["sym"]] == "in", "known": "" < N.spot_first_month[g["sym"]] < N.first_month[g["sym"]],
                 "late": N.first_month[g["sym"]] >= "2025-12", "funding_months": " ".join(sorted(fs.get(g["sym"], {})))} for g in got]
        del got
        n = pd.DataFrame(rows)
        M = market(t0, n, X, real=P.name)
        say(f"hours: {M.N} contracts, {M.T} hours, {time.time() - t:.0f} s")
        F = find(M, P)
        W, fine_files = windows_of(M, F), listing("B", "klines", last)
        jobs = [(M.symbols[i], fine_files.get(M.symbols[i], {}), w, t0) for i, w in sorted(W.items())]
        at = {s: i for i, s in enumerate(M.symbols)}
        for g in pool.map(fine, jobs, chunksize=2):
            M.windows[at[g["sym"]]] = [(s, *x) for s, x in g["keep"]]
        say(f"5-minute bars: {len(jobs)} contracts, {sum(e - s for w in W.values() for s, e in w):,} bars, {time.time() - t:.0f} s")
    M.names = n
    return M


def market(t0, n: pd.DataFrame, X: dict, windows: dict | None = None, *, real: str) -> Market:
    """`real`: 'dev' or 'read' for prices of the archive, '' for made-up ones."""
    months = [set(str(x).split()) for x in n.funding_months.fillna("")]

    def no_file(i: int, a: int, b: int) -> bool:
        return any(str(m) not in months[i] for m in pd.period_range(pd.Timestamp(t0) + (a + 1) * H1, pd.Timestamp(t0) + (b + 1) * H1, freq="M"))
    M = Market(t0, n.symbol, X["close"], X["high"], X["quote"], X["funding"], age0=n.age0, first=pd.to_datetime(n["first"]), candidate=n.candidate, known=n.known, late=n.late, stamp=X["stamp"], no_file=no_file, windows=windows, real=real)
    M.book = Depth(M)
    return M


class Depth:
    """Dollars within 1% of the price in the last minute before the end of an hour: buyers' orders (-1) for a sale, sellers' (+1) for a purchase; nan without a file."""

    def __init__(self, M: Market):
        self.symbols, self.t0, self.had = M.symbols, M.t0, {}

    def __call__(self, i: int, r: int, side: int) -> float:
        end = self.t0 + (r + 1) * H1
        s, day = self.symbols[i], (end - pd.Timedelta(seconds=1)).normalize()
        if (s, day) not in self.had:
            f = arch() / f"reduced/data/futures/um/daily/bookDepth/{s}/{s}-bookDepth-{day:%Y-%m-%d}.parquet"
            self.had[s, day] = pd.read_parquet(may_open(f), columns=["bar_end", "percentage", "notional"]) if f.exists() else None
        d = self.had[s, day]
        if d is None:
            return np.nan
        d = d[(d.percentage == side) & (d.bar_end <= end) & (d.bar_end > end - pd.Timedelta(minutes=1))]
        return float(d.notional.iloc[-1]) if len(d) else np.nan


# ------------------------------------------------------------------ keep and load

def save(M: Market, folder: Path) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(folder / "hours.npz", close=M.close, high=M.high, quote=M.quote, funding=M.funding, stamp=M.stamp)
    seg = [(i, s, len(x[0])) for i, w in sorted(M.windows.items()) for s, *x in w]
    flat = [np.concatenate([x[q] for i, w in sorted(M.windows.items()) for _, *x in w]) for q in range(3)]
    np.savez_compressed(folder / "bars5.npz", seg=np.array(seg, np.int64), close=flat[0], high=flat[1], gap=flat[2])
    M.names.to_csv(folder / "names.csv", index=False)
    (folder / "done.json").write_text(json.dumps({"t0": str(M.t0), "data": "crypto_archive raw zips, REAL prices", "real": M.real, "contracts": M.N, "made by": made_by()}))


def made_by() -> str:
    """Sum of the files that decide what stands in the tables."""
    h = hashlib.sha256()
    for f in (HERE / "build.py", HERE / "cases.py", ROOT / CFG["names"]["file"], ROOT / f"config/research/{PLAN}.yaml", ROOT / "scripts/nl/crypto_base/costs.py", ROOT / "scripts/data/crypto_archive.py"):
        h.update(f.read_bytes())
    return h.hexdigest()[:16]


def load(which: str) -> Market:
    """The tables for a step on real outcomes."""
    gate(which)
    return read_tables(which)


def read_tables(which: str) -> Market:
    """The tables themselves; those of the read ask the locks here too."""
    if which == "read":
        gate(which)
    d = home() / which
    if not (d / "done.json").exists():
        raise SystemExit(f"no tables: python run.py build {which}")
    if json.loads((d / "done.json").read_text()).get("made by") != made_by():
        raise SystemExit(f"the tables were made by another program or list: python run.py build {which}")
    with np.load(d / "hours.npz") as z:
        X = {k: z[k] for k in z.files}
    w, at = {}, 0
    with np.load(d / "bars5.npz") as z:
        c, h, g = z["close"], z["high"], z["gap"]
        for i, s, n in z["seg"]:
            w.setdefault(int(i), []).append((int(s), c[at : at + n], h[at : at + n], g[at : at + n]))
            at += n
    n = pd.read_csv(d / "names.csv")
    M = market(json.loads((d / "done.json").read_text())["t0"], n, X, w, real=which)
    M.names = n
    return M


def build(which: str) -> None:
    """`dev` needs no freeze: tables of 2021 to 2024, no outcome; every file of 2025 or later is refused by `read_file`."""
    if which != "dev":
        gate(which)
    t = time.time()
    M = tables(period(which))
    save(M, home() / which)
    print(f"{home() / which}: {sum(p.stat().st_size for p in (home() / which).iterdir()) / 1e6:.0f} MB, {time.time() - t:.0f} s")
