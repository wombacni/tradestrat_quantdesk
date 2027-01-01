# ruff: noqa: E501
"""events_flow-r10: the frozen rule `ef_deposit_rank` on weeks nobody has read for it. A wrapper.

    r10_look.py build [--ended "<why the load stopped>"]   deposits of the loaded weeks, counts only
    r10_look.py chances                                    chance to pass the five lines, made-up weeks
    r10_look.py run                                        the one look

The rule is models/r10_coins.py as it ran (commit 05be4d4f): fifths, regression, entry, exit, cost,
T-bill and funding are called there, none is written here. Deposits come from r05_flows.py.
`week_rows` repeats the lines of r05_flows.build that put price and trade of day d beside the
deposits (build itself is bound to blocks of four days); a test holds it to the saved table.
"""

from __future__ import annotations

import csv
import json
import subprocess
import sys
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "models")]
import r05_flows as flows  # noqa: E402
import r10_coins as rule  # noqa: E402
import r10_common as common  # noqa: E402
import r10_load as weeks  # noqa: E402

ROOT = weeks.ROOT
NOTES = weeks.NOTE.parent
PAGE = NOTES.parent / "rounds/events_flow-r10.md"
TRIALS = HERE / "trials.csv"
ROUND, IDEA = "events_flow-r10", "ef_deposit_rank"
LABELS = pd.Timestamp("2022-09-01")  # line 4: from here on the labels no longer know the future
NEEDS, LEAST = 1.645, 100
USED = ["coin", "who", "kind", "usd", "day", "trade", "med", "ret", "past", "sd"]
FROZEN = [
    *(HERE / f for f in ("r10_look.py", "r10_load.py", "r05_flows.py", "r05_load.py", "r05_count.py")),
    *(HERE.parent / "models" / f for f in ("r10_coins.py", "r10_common.py")),
    NOTES / "events_flow-r05_contracts.csv",
    weeks.NOTE,
    PAGE,
]


# ------------------------------------------------------------------------------ the deposits
def week_rows(day: pd.Timestamp, folder: Path, c, wallets: dict, market: dict) -> pd.DataFrame:
    """Deposits of day d by coin and sender, from the files of d-1 and d."""
    plain, flows.OUT = flows.OUT, folder
    try:
        x = flows.block(weeks.files(day), c)
    finally:
        flows.OUT = plain
    d = flows.deposits(x, wallets, 1)
    names = c.symbol
    mult = {s: 1_000_000 if s.startswith("1000000") else 1000 if s.startswith("1000") else 1 for s in names}
    d = d[d.coin.isin(market["px"].columns)]
    d = d[[bool(market["ok"].at[day, s]) for s in d.coin]].copy()
    for k in ("px", "trade", "med", "ret", "past", "sd"):
        d[k] = [market[k].at[day, s] for s in d.coin]
    d["usd"] = d.amount * d.px / d.coin.map(mult)
    d["day"] = day
    return d


def build(ended: str) -> None:
    got = weeks.complete()
    if len(got) < len(weeks.weeks()) and not ended:
        sys.exit(f"{len(got)} weeks complete: the load is not over")
    c, w, m = flows.contracts(), flows.wallets(), flows.market()
    dep = pd.concat([week_rows(d, weeks.NEW, c, w, m) for d in sorted(got)], ignore_index=True)
    dep.to_parquet(weeks.NEW / "deposits.parquet")
    days = "\n".join(f"{d:%Y-%m-%d}" for d in sorted(got))
    (weeks.NEW / "weeks_read.txt").write_text(days + "\n")
    h, _ = rule.load_hours()
    print("weeks with both files:", len(got), "| load ended:", ended or "all weeks loaded")
    print("weeks without any deposit row:", len(set(got) - set(dep.day)))
    for k, v in rule.count_deposits(dep[USED], h).items():
        print(f"{k}: {v}")


# ---------------------------------------------------------------------------------- the look
@contextmanager
def other_rounding():
    """The fifth rounded to the nearest whole number instead of down (the checker's reading)."""
    plain = rule.fifth_sides
    rule.fifth_sides = lambda score, k: plain(score, int(round(len(score) / 5)))
    try:
        yield
    finally:
        rule.fifth_sides = plain


def figures(dep: pd.DataFrame, h, bill: pd.Series, blocks: dict) -> dict:
    """Lead of every block for the rule, its double cost, the comparison and the other rounding."""
    cost = rule.DEPOSIT_COST
    k = rule.deposit_cases(dep, h)
    main, daily, count = rule.deposit_score(k["books"], blocks, h, bill, cost)
    with other_rounding():
        o = rule.deposit_cases(dep, h)
    return dict(
        rule=main,
        double=rule.deposit_score(k["books"], blocks, h, bill, 2 * cost)[0],
        rival=rule.deposit_score(k["rivals"], blocks, h, bill, cost)[0],
        rounded=rule.deposit_score(o["books"], blocks, h, bill, cost)[0],
        daily=daily,
        count=count,
        positions=sum(len(b["rows"]) for b in k["books"]),
        positions_rounded=sum(len(b["rows"]) for b in o["books"]),
    )


def lines(f: dict, late: np.ndarray) -> dict:
    """The five lines of the charter: figure and whether it holds."""
    t = common.judge(f["rule"], a_year=52)["t"]
    value = {
        "1 t of the weekly lead": t,
        "2 above the comparison": float((f["rule"] - f["rival"]).mean()),
        "3 double cost": float(f["double"].mean()),
        "4 from September 2022": float(f["rule"][late].mean()),
        "5 other rounding": float(f["rounded"].mean()),
    }
    return {k: (v, bool(v > (NEEDS if k[0] == "1" else 0))) for k, v in value.items()}


def verdict(f: dict, days: pd.DatetimeIndex) -> dict:
    got = lines(f, np.asarray(days >= LABELS))
    return {"lines": got, "all_hold": all(ok for _, ok in got.values())}


def release() -> str:
    """Stops unless program, rule, drawn weeks and page are committed and there was no look."""
    git = ["git", "-C", str(ROOT)]
    names = [str(f) for f in FROZEN]
    known = subprocess.run([*git, "ls-files", "--error-unmatch", "--", *names], capture_output=True)
    dirty = subprocess.run([*git, "status", "--porcelain", "--", *names], capture_output=True, text=True)
    if known.returncode or dirty.returncode or dirty.stdout.strip():
        sys.exit(f"not committed, no run\n{dirty.stdout}{known.stderr.decode()}")
    for r in csv.DictReader(TRIALS.open()):
        if r["round"] == ROUND and r["purpose"] == "look":
            sys.exit("the look has been taken")
    return subprocess.run([*git, "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()


def describe(x: np.ndarray) -> dict:
    j = common.judge(x, a_year=52)
    return {"weeks": len(x), "mean_week": float(x.mean()), "ratio": j["ratio"], "t": j["t"]}


def run() -> None:
    commit = release()
    days = pd.DatetimeIndex((weeks.NEW / "weeks_read.txt").read_text().split())
    if len(days) < LEAST:
        sys.exit(f"{len(days)} weeks, {LEAST} are needed: no look")
    assert days.max() <= weeks.LAST and set(days) <= set(weeks.weeks())
    dep = pd.read_parquet(weeks.NEW / "deposits.parquet", columns=USED)
    h, _ = rule.load_hours()
    bill = common.bill_days(pd.date_range("2020-12-01", common.COIN_END, freq="D"))
    f = figures(dep, h, bill, {d: i for i, d in enumerate(days)})
    out = verdict(f, days)
    late, year = np.asarray(days >= LABELS), days.year.to_numpy()
    _, account = rule.beside(f["daily"], "2021-01-01", "2024-12-31", bill)
    out |= {
        "commit": commit,
        "rule": describe(f["rule"]) | {"lead_a_year_at_work": float(f["rule"].mean() * 52)},
        "comparison": describe(f["rival"]),
        "double": describe(f["double"]),
        "rounded": describe(f["rounded"]),
        "to_august_2022": describe(f["rule"][~late]),
        "from_september_2022": describe(f["rule"][late]),
        "by_year": {int(y): describe(f["rule"][year == y]) for y in np.unique(year)},
        "account": account,
        "weeks_with_a_position": int((f["count"] > 0).sum()),
        "positions": [f["positions"], f["positions_rounded"]],
    }
    text = json.dumps(out, indent=1, default=float)
    (NOTES / "events_flow-r10_look.json").write_text(text + "\n")
    weekly = pd.DataFrame({k: f[k] for k in ("rule", "double", "rival", "rounded", "count")}, days)
    weekly.to_parquet(weeks.NEW / "weekly.parquet")  # stays in the store
    row = [
        f"{datetime.now(UTC):%Y-%m-%dT%H:%M:%SZ}",
        ROUND,
        "lead",
        IDEA,
        "frozen rule of models-r10, one day a week, fifths rounded down",
        "ef_eth_flows_weeks, crypto_archive hourly perpetuals and funding",
        "2021-01 to 2024-12",
        "look",
        "all five lines hold" if out["all_hold"] else "dead",
        f"t {out['rule']['t']:.2f}, mean week {100 * out['rule']['mean_week']:.2f}%, {len(days)} weeks",
    ]
    with TRIALS.open("a", newline="") as g:
        csv.writer(g, lineterminator="\n").writerow(row)
    print(text)


# -------------------------------------------------------------------------------- the chances
def old_blocks() -> tuple[dict, pd.Series]:
    """The 24 blocks already read, by the same functions."""
    dep = rule.load_deposits()
    h, _ = rule.load_hours()
    bill = common.bill_days(pd.date_range("2020-12-01", common.COIN_END, freq="D"))
    return figures(dep, h, bill, rule.blocks_of(dep.day)), bill


def chances(f: dict, late: np.ndarray, ratio: float, tails: bool, runs=20000, seed=20270102):
    """Made-up weeks with the scatter and the kinship the old blocks had. True means: the rule and
    its other rounding `ratio` a year, the comparison nothing before cost."""
    rng = np.random.default_rng(seed)
    x = np.column_stack([f["rule"], f["rival"], f["rounded"]])
    x = x - x.mean(axis=0)
    sd = x[:, 0].std(ddof=1)
    n, cost = len(late), float((f["rule"] - f["double"]).mean())
    held = np.zeros(6)
    for _ in range(runs):
        if tails:
            w = x[rng.integers(0, len(x), n)] * np.sqrt(len(x) / (len(x) - 1))
        else:
            w = rng.multivariate_normal(np.zeros(3), np.cov(x.T), n)
        w = w + np.array([ratio * sd / np.sqrt(52), -cost, ratio * sd / np.sqrt(52)])
        made = dict(rule=w[:, 0], rival=w[:, 1], rounded=w[:, 2], double=w[:, 0] - cost)
        ok = [v for _, v in lines(made, late).values()]
        held += [*ok, all(ok)]
    return held / runs


def show_chances() -> None:
    f, _ = old_blocks()
    x = pd.DataFrame({k: f[k] for k in ("rule", "rival", "rounded")}) * 100
    print("24 old blocks: scatter of a week, %:", x.std().round(2).to_dict())
    print("kinship of the three:\n" + x.corr().round(2).to_string())
    for n in (len(weeks.weeks()), LEAST):
        late = np.array([d >= LABELS for d in weeks.weeks()[:n]])
        print(f"\n{n} weeks, {late.sum()} of them from September 2022; chance of each line, and of all five")
        for tails in (True, False):
            for r in (0.0, 0.5, 1.0, 1.5):
                p = chances(f, late, r, tails)
                print("drawn from the old blocks" if tails else "bell-shaped", r, np.round(p * 100, 1))


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else ""
    if what == "build":
        build(sys.argv[3] if "--ended" in sys.argv else "")
    elif what == "chances":
        show_chances()
    elif what == "run":
        run()
    else:
        sys.exit(__doc__)
