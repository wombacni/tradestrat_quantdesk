"""The one replication read of turnover_continuation (French BIG winners). FOR THE READER.

    export QUANTDESK_STORE=<main checkout>/data/store
    <python> scripts/nl/tests_turnover_continuation/run_replication.py --reader "<name>" \\
        --hash <frozen sha256> [--check]

``--check`` runs the reading on made-up data, passes the row through the engine's grid check and
reads nothing. The set holds only the plain form (no turnover cut), so it is a reading, not a
falsifier. Returns are gross of cost, lag 0, as the published portfolios are.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[3]
for _p in (ROOT / "scripts" / "nl" / "data", ROOT / "scripts" / "nl", ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from bench import engine, guard, prereg, registry, stats  # noqa: E402
from bench.panel import synthetic_panel  # noqa: E402

from tests_turnover_continuation import data, report  # noqa: E402

SET = "french_big_winners"
PERIODS = {"to_1972": (None, "1972-12-31"), "1973_to_2000": ("1973-01-01", "2000-12-31"),
           "2001_to_2016": ("2001-01-01", "2016-12-31"), "from_2017": ("2017-01-01", None)}


def summary(x: pd.Series) -> dict:
    """Mean a month and year and Newey-West t, per period."""
    out = {}
    for name, (first, last) in {"all": (None, None), **PERIODS}.items():
        part = x.loc[first:last].dropna()
        if len(part) < 12:
            continue
        out[name] = {"mean_a_month": float(part.mean()), "mean_a_year": float(part.mean() * 12),
                     "t": stats.mean_t(part, ppy=12)["t"], "n": len(part),
                     "first": part.index[0], "last": part.index[-1]}
    return out


def reading(panel) -> dict:
    """BIG HiPRIOR against the mean of the five BIG portfolios."""
    prices = panel.prices.rename(columns=lambda c: c.removeprefix("SYN_"))
    r = prices.pct_change(fill_method=None).iloc[1:]
    spread = (r[data.BIG[-1]] - r[data.BIG].mean(axis=1)).loc[panel.eval_start:panel.eval_end]
    return {"spread": summary(spread), "_path": spread}


def made_up():
    rng = np.random.default_rng(0)
    index = pd.date_range("1926-01-31", "2026-10-31", freq="ME")
    prices = pd.DataFrame(100 * np.cumprod(1 + rng.normal(0.008, 0.05, (len(index), 5)), 0),
                          index=index, columns=["SYN_" + c for c in data.BIG])
    return synthetic_panel(prices, eval_start=index[1])


def info_of(reader: str) -> engine.RunInfo:
    return engine.RunInfo(team=reader, candidate=report.CANDIDATE, hypothesis_id="R_" + SET,
                          purpose="replication", params={"set": SET, "grid": report.GRID},
                          note="published portfolio, winners minus the mean, gross")


def check_grid(pre, info) -> None:
    """The engine's own check of a replication row: the set's grid and the main one."""
    for grid in (dict(one.grid) for one in pre.replication if one.name == SET):
        engine.check_cell(SimpleNamespace(kind="replication", grid=grid), info)
    engine.check_cell(SimpleNamespace(kind="replication", grid=dict(pre.grid)), info)


def main(argv: list[str] | None = None) -> dict:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--reader", required=True)
    parser.add_argument("--hash", required=True)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)

    pre, _ = prereg.require_frozen(report.CANDIDATE)
    if args.hash != pre.sha256:
        raise SystemExit("--hash is not the frozen pre-registration: nothing read")
    if not args.reader.strip():
        raise SystemExit("--reader is empty: nothing read")
    folder = report.results_dir()
    target = folder / f"replication_{SET}.json"
    if target.exists():
        raise SystemExit(f"{target.name} exists: nothing read")
    path = reading(made_up()).pop("_path")            # the whole path on made-up data first
    info = info_of(args.reader)
    check_grid(pre, info)
    registry._row(info, "check only", (path.index[0], path.index[-1]),
                  engine.excess_sharpe(path, 12))     # a well-formed row, not written
    state = report.code_state()
    if args.check:
        if state["uncommitted"]:
            print("WARNING, the read itself will refuse this: " + str(state["uncommitted"]))
        print("--check: nothing was read")
        return {}
    if state["uncommitted"]:
        raise SystemExit(f"uncommitted changes in the frozen code: {state['uncommitted']}")
    panel = guard.replication_panel(report.CANDIDATE, args.hash, SET, data.fetch_french,
                                    args.reader)
    out = reading(panel)
    path = out.pop("_path")
    registry.record_run(info, panel.dataset, (path.index[0], path.index[-1]),
                        engine.excess_sharpe(path, panel.ppy))
    report.write_json(target, {"id": report.CANDIDATE, "set": SET, "reader": args.reader,
                               "prereg_sha256": pre.sha256, "code": state, **out})
    print(out)
    return out


if __name__ == "__main__":
    main()
