# ruff: noqa: E501
"""Memory and time of `build read` and `step2` of cr_new_perp_short at the size of 2025 and 2026, on made-up numbers.

    python r02_newperp_size.py make   <empty folder>     a store with the archive's own file list and a made-up zip for every perpetual file up to November 2026
    python r02_newperp_size.py build  <that folder>      the real builder on it
    python r02_newperp_size.py step2  <that folder>      the real step 2, from the tables to the page
    python r02_newperp_size.py watch  <command ...>      runs a command, prints the largest memory of all its processes together, and minutes

Of the real store only plan/ (names, months, sizes) and names.csv are read. The locks are open here for a folder that carries the mark MADE-UP and lies outside store and
repository, and for nothing else. Every numbered file is made up: hours from November 2024 on are drawn contract by contract, older hours, 5-minute bars and funding are one
of a few drawings a month, linked under every name.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import time
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(ROOT / "scripts/research/center/crypto/newperp")]
HEAD = "open_time,open,high,low,close,volume,close_time,quote_volume,count,taker_buy_volume,taker_buy_quote_volume,ignore\n"
MARK, KINDS = "MADE-UP", 4


def fake_store(folder: str) -> Path:
    f = Path(folder).resolve()
    if ROOT in f.parents or "data/store" in str(f):
        raise SystemExit("not inside the repository or a store")
    return f


def klines(rng, month, minutes: int, usd_day: float, begin: int = 0, spike: bool = False) -> str:
    import numpy as np
    import pandas as pd
    t = pd.date_range(month.start_time, month.end_time, freq=f"{minutes}min").as_unit("ms").asi8[begin:]
    n = len(t)
    c = 100 * np.exp(np.cumsum(rng.standard_normal(n)) * 0.004 * (minutes / 60) ** 0.5)
    o = np.r_[c[0], c[:-1]]
    h, lo = np.maximum(o, c) * (1 + 0.002 * rng.random(n)), np.minimum(o, c) * (1 - 0.002 * rng.random(n))
    if spike:
        h[n // 2] *= 3
    q = usd_day * minutes / 1440 * np.exp(rng.normal(0, 0.5, n))
    v, b = q / c, rng.uniform(0.3, 0.7, n)
    bq = v * b * c * (1 + 3e-4)
    k = rng.integers(500, 90000, n)
    return HEAD + "".join(f"{t[i]},{o[i]:.5f},{h[i]:.5f},{lo[i]:.5f},{c[i]:.5f},{v[i]:.3f},{t[i] + minutes * 60000 - 1},{q[i]:.6f},{k[i]},{v[i] * b[i]:.3f},{bq[i]:.6f},0\n" for i in range(n))


def put(p: Path, text: str) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(p, "w", zipfile.ZIP_DEFLATED, compresslevel=1) as z:
        z.writestr(p.stem + ".csv", text)


def make(folder: str) -> None:
    import numpy as np
    import pandas as pd
    to = fake_store(folder)
    real = Path(os.environ["QUANTDESK_STORE"]).resolve() / "ext/crypto_archive/plan"
    to.mkdir(parents=True, exist_ok=False)
    (to / MARK).write_text("made-up numbers\n")
    arch = to / "ext/crypto_archive"
    (arch / "plan").mkdir(parents=True)
    for f in ("universe.csv", "files_A.csv.gz", "files_B.csv.gz"):
        shutil.copy(real / f, arch / "plan" / f)
    rng = np.random.default_rng(20261229)
    size, n = {}, 0
    for tier, kinds in (("A", ("klines", "fundingRate")), ("B", ("klines",))):
        L = pd.read_csv(real / f"files_{tier}.csv.gz", dtype=str, keep_default_na=False)
        L = L[(L.market == "um") & L.kind.isin(kinds) & (L.interval != "1d") & (L.date.str.len() == 7) & (L.date <= "2026-11")].sort_values(["symbol", "date"])
        first = L[L.kind == "klines"].groupby("symbol").date.min()
        for (kind, date), g in L.groupby(["kind", "date"]):
            m = pd.Period(date)
            own = tier == "A" and kind == "klines" and date >= "2024-11"
            if not own:
                for x in range(KINDS):
                    p = arch / f"drawn/{tier}-{kind}-{date}-{x}.zip"
                    if kind == "fundingRate":
                        t = pd.date_range(m.start_time, m.end_time, freq="4h").as_unit("ms").asi8 + 7
                        put(p, "calc_time,funding_interval_hours,last_funding_rate\n" + "".join(f"{a},4,{r:.8f}\n" for a, r in zip(t, rng.normal(0, 1e-4, len(t)), strict=True)))
                    else:
                        put(p, klines(rng, m, 60 if tier == "A" else 5, 1e8, spike=x == 3 and int(date[-1]) % 4 == 0))
            for s, key in zip(g.symbol, g.key, strict=True):
                p = arch / "raw" / key
                p.parent.mkdir(parents=True, exist_ok=True)
                n += 1
                if own:
                    if s not in size:
                        size[s] = {"BTCUSDT": 1.5e10, "ETHUSDT": 1.2e10}.get(s) or float(np.exp(rng.normal(np.log(1.2e8), 1.3)))
                    begin = int(rng.integers(5, 24 * 27)) if first[s] == date else 0
                    put(p, klines(rng, m, 60, max(size[s], 1.3e7) * float(np.exp(rng.normal(0, 0.5))), begin))
                else:
                    os.link(arch / f"drawn/{tier}-{kind}-{date}-{int(rng.integers(KINDS))}.zip", p)
    print(f"{n:,} files under their names; on the disk {int(subprocess.run(['du', '-sk', str(to)], capture_output=True, text=True).stdout.split()[0]) / 1e6:.1f} GB")


def open_here() -> None:
    """In this process and in the workers: the gate asks for the mark of a made-up store instead of the freeze."""
    import build

    def gate(which: str) -> None:
        f = fake_store(os.environ["QUANTDESK_STORE"])
        if not (f / MARK).exists() or not Path(build.arch()).resolve().is_relative_to(f):
            raise build.Locked("only for a made-up store")
    build.gate = gate


def run(what: str, folder: str) -> None:
    f = fake_store(folder)
    os.environ["QUANTDESK_STORE"], os.environ["QUANTDESK_NL_ROOT"] = str(f), str(f)
    from functools import partial

    import build
    open_here()
    build.gate("read")
    build.ProcessPoolExecutor = partial(build.ProcessPoolExecutor, initializer=open_here)
    if what == "build":
        return build.build("read")
    import report
    build.NOTES = f
    build.changed, build.last_freeze = lambda: "", lambda: {"sha256": MARK, "commit": MARK}
    report.step("step2")


def watch(command: list[str]) -> None:
    t, peak, most = time.time(), 0, 0
    p = subprocess.Popen(command)
    while p.poll() is None:
        rows = [x.split() for x in subprocess.run(["ps", "-axo", "pid=,ppid=,rss="], capture_output=True, text=True).stdout.splitlines()]
        kids, mine = {}, {p.pid}
        for a, b, _ in rows:
            kids.setdefault(int(b), []).append(int(a))
        todo = [p.pid]
        while todo:
            for a in kids.get(todo.pop(), []):
                mine.add(a)
                todo.append(a)
        r = [int(m) for a, _, m in rows if int(a) in mine]
        peak, most = max(peak, sum(r)), max(most, len(r))
        time.sleep(0.25)
    print(f"WATCH: exit {p.returncode}, {(time.time() - t) / 60:.1f} minutes, all processes together at most {peak / 1e6:.2f} GB, at most {most} processes")


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["make"]:
        make(a[1])
    elif a[:1] in (["build"], ["step2"]):
        run(a[0], a[1])
    elif a[:1] == ["watch"]:
        watch(a[1:])
    else:
        raise SystemExit(__doc__)
