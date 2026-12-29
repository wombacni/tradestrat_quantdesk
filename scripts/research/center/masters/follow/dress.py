"""Dress rehearsal of `ma_gmx_follow`: the real commands, locks and files, on made-up rows.

    python run.py dress FOLDER [pass|fail_a|fail_b] [small|read]

FOLDER (new, outside repository and store) gets a small git repository with a copy of the program,
the settings, the plan and the bench, the plan frozen THERE, and a store with made-up files of all
40 months. Then the commands run in their order as separate processes, also those that must be
refused. `read` is the size expected of the read: about 6 million changes, 400,000 accounts.
Nothing in FOLDER is a result.
"""

from __future__ import annotations

import io
import os
import re
import shutil
import subprocess
import sys
import time
import zipfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import lock
import numpy as np
import pandas as pd
import world
from rules import DAY, PLAN, PROGRAM, ROOT, STEP, ZERO, Calendar, read

WORLDS = {
    "pass": {"skilled": 0.25, "p": 0.72},
    "fail_a": {},
    # most accounts lose for sure, the rest only pay the costs: ranks last, the book loses
    "fail_b": {"skilled": 0.6, "p": 0.3},
}
SIZES = {
    "small": {},
    "read": {"slow": 8500, "fast": 1500, "casual": 390_000},
}
COPIED = (
    PROGRAM,
    f"config/research/{PLAN}.yaml",
    f"docs/research/next-level/prereg/{PLAN}.md",
    "scripts/nl/bench",
)


def outside(folder: Path) -> Path:
    folder = folder.resolve()
    real = Path(os.environ.get("QUANTDESK_STORE", "/nonexistent")).resolve()
    for no in (real, ROOT.resolve()):
        if folder == no or no in folder.parents:
            raise SystemExit(f"{folder} lies in the store or the repository")
    if folder.exists() and any(folder.iterdir()):
        raise SystemExit(f"{folder} is not empty")
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def zipped(path: Path, table: pd.DataFrame) -> int:
    path.parent.mkdir(parents=True, exist_ok=True)
    text = io.StringIO()
    table.to_csv(text, index=False)
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED, compresslevel=1) as z:
        z.writestr(path.with_suffix(".csv").name, text.getvalue())
    return path.stat().st_size


def write_store(root: Path, cal: Calendar, plan: world.Plan, seed: int) -> dict:
    """The files as the archive and the loader of GMX write them."""
    column = world.walk(cal, plan, seed)
    mk = world.made_market(cal, plan, seed)
    changes = world.rows(cal, plan, seed, mk)
    del mk
    folder = root / "ext/ma_gmx_accounts"
    folder.mkdir(parents=True)
    for month, t in world.by_month(changes, cal):
        t = t.astype({"market": str, "type": str})
        t.assign(sizeInUsd=0.0, executionPrice=0.0, sizeDeltaInTokens=0.0).to_parquet(
            folder / f"changes_{month}.parquet", index=False
        )
    counts = {"changes": len(changes), "accounts": int(changes.account.nunique())}
    del changes
    archive = root / "ext/crypto_archive"
    um = "data/futures/um/monthly"
    listed = {"A": [], "B": []}
    edge = [cal.first_day(m) * DAY for m in range(len(cal.months) + 1)]
    for name in world.NAMES:
        k, price, volume, stamp, rate = column(name)
        opened = (ZERO + (k - 1) * STEP) * 1000
        paid = (ZERO + stamp * STEP) * 1000 + 3
        for m, month in enumerate(cal.months.astype(str)):
            on = slice(edge[m], edge[m + 1])
            p = np.round(price[on], 7)
            bars = {"open_time": opened[on], "open": p, "high": p, "low": p, "close": p}
            bars |= {"volume": volume[on], "close_time": opened[on] + 299_999}
            bars |= {f"other{i}": volume[on] for i in range(5)}
            key = f"{um}/klines/{name}/5m/{name}-5m-{month}.zip"
            size = zipped(archive / "raw" / key, pd.DataFrame(bars))
            listed["B"].append(["B", "um", "klines", "5m", name, month, key, size])
            s = (stamp >= edge[m]) & (stamp < edge[m + 1])  # midnight stands in the next file
            t = {"calc_time": paid[s], "funding_interval_hours": 8, "last_funding_rate": rate[s]}
            key = f"{um}/fundingRate/{name}/{name}-fundingRate-{month}.zip"
            size = zipped(archive / "raw" / key, pd.DataFrame(t))
            listed["A"].append(["A", "um", "fundingRate", "", name, month, key, size])
    (archive / "plan").mkdir()
    head = ["tier", "market", "kind", "interval", "symbol", "date", "key", "size"]
    for tier, rows in listed.items():
        path = archive / f"plan/files_{tier}.csv.gz"
        pd.DataFrame(rows, columns=head).to_csv(path, index=False)
    (root / "meta").mkdir()
    dates = pd.bdate_range("2023-07-03", cal.end)
    pd.DataFrame({"date": dates, "dtb3": 5.0}).to_csv(root / "meta/rates.csv", index=False)
    return counts


def repository(folder: Path) -> Path:
    """The program in a repository of its own, the plan frozen there."""
    repo = folder / "repo"
    for path in COPIED:
        to = repo / path
        to.parent.mkdir(parents=True, exist_ok=True)
        if (ROOT / path).is_dir():
            shutil.copytree(ROOT / path, to, ignore=shutil.ignore_patterns("__pycache__", ".*"))
        else:
            shutil.copy(ROOT / path, to)
    (repo / ".gitignore").write_text("__pycache__/\n.ruff_cache/\n")

    def git(*a):
        who = ["-c", "user.name=dress", "-c", "user.email=dress@localhost"]
        subprocess.run(["git", *who, *a], cwd=repo, check=True, capture_output=True)

    git("init", "-q")
    git("add", "-A")
    git("commit", "-q", "--no-verify", "-m", "made-up rows only")
    code = (
        "import sys; sys.path.insert(0, 'scripts/nl')\n"
        f"from bench import prereg; print(prereg.freeze('{PLAN}', 'HEAD')['commit'])"
    )
    subprocess.run([sys.executable, "-c", code], cwd=repo, check=True, env=environment(folder))
    git("add", "-A")
    git("commit", "-q", "--no-verify", "-m", "frozen here, not in the project")
    return repo


def environment(folder: Path) -> dict:
    env = {k: v for k, v in os.environ.items() if k != "QUANTDESK_NL_ROOT"}
    return env | {"QUANTDESK_STORE": str(folder / "store")}


def command(folder: Path, *args: str) -> tuple[int, str, str]:
    run = folder / "repo" / PROGRAM / "run.py"
    begun = time.time()
    done = subprocess.run(
        [sys.executable, str(run), *args],
        cwd=folder,
        env=environment(folder),
        capture_output=True,
        text=True,
    )
    most = re.findall(r"most ([\d.]+) GB", done.stderr)
    note = f"{time.time() - begun:.0f} s" + (f", most {most[-1]} GB" if most else "")
    last = (done.stderr.strip().splitlines() or [""])[-1]
    print(f"$ run.py {' '.join(args)}: exit {done.returncode}, {note}. {last[:160]}", flush=True)
    if most:
        print(done.stderr)
    return done.returncode, done.stdout, done.stderr


def mend(folder: Path, refused) -> None:
    """Section 6: loading and writing out may be mended before a figure is out, with a committed
    note; a rule never."""
    repo = folder / "repo"

    def commit(text):
        who = ["-c", "user.name=dress", "-c", "user.email=dress@localhost"]
        subprocess.run(["git", "add", "-A"], cwd=repo, check=True)
        subprocess.run(["git", *who, "commit", "-qnm", text], cwd=repo, check=True)

    files = [repo / path for path in lock.MENDABLE]
    for path in files:
        path.write_text(path.read_text() + "\n# mended in the dress rehearsal\n")
    refused("changed without a note")
    note = repo / lock.REPAIR
    note.parent.mkdir(parents=True, exist_ok=True)
    rule = repo / PROGRAM / "study.py"
    before = rule.read_text()
    rule.write_text(before + "\n# a rule\n")
    note.write_text("\n".join(f"{p.name} {lock.sum_of(p)}" for p in [*files, rule]) + "\n")
    commit("a rule touched")
    refused("a rule changed, with a note")
    rule.write_text(before)
    commit("mended")


def no_account(folder: Path) -> int:
    """No private number of an account in any file outside the made-up store's own rows."""
    ids = set()
    for path in (folder / "store/ext/ma_gmx_accounts").glob("*.parquet"):
        ids |= set(pd.read_parquet(path, columns=["account"]).account.astype(str))
    places = [folder / f"repo/docs/research/next-level/results/{PLAN}"]
    places += [folder / f"store/nl_results/{PLAN}", folder / "repo/docs/research/next-level"]
    looked = 0
    for path in {p for d in places if d.exists() for p in d.rglob("*") if p.is_file()}:
        found = set(re.findall(r"(?<![\d.])\d{5,}(?![\d.])", path.read_text())) & ids
        if found:
            raise SystemExit(f"{path.name} holds {len(found)} numbers of accounts")
        looked += 1
    return looked


def main(argv: list[str]) -> None:
    folder = outside(Path(argv[0]))
    what = argv[1] if len(argv) > 1 else "pass"
    size = argv[2] if len(argv) > 2 else "small"
    plan = world.Plan(**{**SIZES[size], **WORLDS[what]})
    begun = time.time()
    with ProcessPoolExecutor(1) as pool:  # its memory goes back before the commands run
        counts = pool.submit(write_store, folder / "store", read(), plan, 20261229).result()
    print(f"made-up store, {what}, {size}: {counts}, {time.time() - begun:.0f} s", flush=True)
    repository(folder)
    seen = {}

    def expect(name, code, *args):
        got, out, err = command(folder, *args)
        seen[name] = out
        if (got == 0) != (code == 0) or (code and "REFUSED" not in err):
            raise SystemExit(f"{name}: not as expected\n{out[-1500:]}\n{err[-3000:]}")

    who = "rc-checker, made-up; order: dress rehearsal"
    expect("b before a", 1, "step", "b")
    expect("read before all", 1, "read")
    expect("a", 0, "step", "a")
    print(seen["a"])
    expect("a twice", 1, "step", "a")
    a = "goes on" in seen["a"]
    if a != (what != "fail_a"):
        raise SystemExit(f"step a: not what {what} was made for")
    expect("b", 0 if a else 1, "step", "b")
    print(seen["b"])
    b = a and "goes on" in seen["b"]
    if a and b != (what == "pass"):
        raise SystemExit(f"step b: not what {what} was made for")
    expect("read without order", 1, "read")
    expect("order by the team itself", 1, "order", "masters/quant; order: x")
    expect("order", 0 if b else 1, "order", who)
    if b:
        mend(folder, lambda why: expect(f"read, {why}", 1, "read"))
    expect("read", 0 if b else 1, "read")
    if b and not all(f"{path} was mended" in seen["read"] for path in lock.MENDABLE):
        raise SystemExit("the page does not say what was mended")
    print(seen["read"])
    if b:
        expect("read twice", 1, "read")
        expect("order twice", 1, "order", who)
    print(f"{no_account(folder)} files looked at: no number of an account in them")
    rows = (folder / "repo/docs/research/next-level/registry.csv").read_text().splitlines()
    print(f"{len(rows) - 1} rows in the register of the copy")
