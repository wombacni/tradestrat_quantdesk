"""The two replication reads of short_term_mix, one each. FOR THE READER.

    export QUANTDESK_STORE=<main checkout>/data/store
    <python> scripts/nl/tests_short_term_mix/run_replication.py --reader "<name>" \\
        --hash <frozen sha256> --set us_published_parts [--check]
    ... and --set developed_ex_us_parts

No set holds the composite: the parts' published long sides, equally weighted, monthly, gross,
formed at the close where the return starts (lag 0). Reported, not a falsifier.
``--check`` runs the reading on made-up data, checks every registry row and reads nothing.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
for _p in (ROOT / "scripts" / "nl" / "data", ROOT / "scripts" / "nl", ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from bench import engine, guard, prereg, registry, stats  # noqa: E402
from bench.panel import synthetic_panel  # noqa: E402

from tests_short_term_mix import data, report, rule  # noqa: E402

SETS = ("us_published_parts", "developed_ex_us_parts")
ERAS = {"to_1985": (None, "1985-12-31"), "1986_to_2011": ("1986-01-01", "2011-12-31"),
        "from_2012": ("2012-01-01", None)}
SEAS = ("seas_1_1an", "seas_2_5an", "seas_6_10an")
TOP = int(rule.CONFIG["replication"]["industries_top"])
PARTS = {SETS[0]: ("reversal", "own_risk", "seasonality", "industry", "composite"),
         SETS[1]: ("reversal", "own_risk", "seasonality", "composite")}


def summary(x: pd.Series) -> dict:
    """Mean a month, mean a year and Newey-West t, per era."""
    out = {}
    for name, (first, last) in {"all": (None, None), **ERAS}.items():
        part = x.loc[first:last].dropna()
        if len(part) < 12:
            continue
        out[name] = {"mean_a_month": float(part.mean()), "mean_a_year": float(part.mean() * 12),
                     "t": stats.mean_t(part, ppy=12)["t"], "n": len(part),
                     "first": part.index[0], "last": part.index[-1]}
    return out


def us_parts(returns: pd.DataFrame) -> pd.DataFrame:
    def tercile(name: str, favourable: int) -> pd.Series:
        cols = [f"{name}|{k}" for k in (1, 2, 3)]
        three = returns[cols]
        return (three[f"{name}|{favourable}"] - three.mean(axis=1)).where(three.notna().all(axis=1))

    industries = returns[[c for c in returns.columns if c.startswith("ind|")]]
    values = industries.to_numpy(dtype=float)
    spread = np.full(len(values), np.nan)
    for t in range(1, len(values)):
        have = np.flatnonzero(np.isfinite(values[t - 1]) & np.isfinite(values[t]))
        if len(have) < TOP:
            continue
        order = have[np.lexsort((np.array(industries.columns)[have], -values[t - 1, have]))]
        spread[t] = values[t, order[:TOP]].mean() - values[t, have].mean()
    out = pd.DataFrame({"reversal": tercile("ret_1_0", 1),
                        "own_risk": tercile("ivol_ff3_21d", 1),
                        "seasonality": pd.concat([tercile(n, 3) for n in SEAS], axis=1)
                        .mean(axis=1),
                        "industry": pd.Series(spread, index=returns.index)})
    return out.assign(composite=out.mean(axis=1, skipna=False))


def developed_parts(returns: pd.DataFrame) -> pd.DataFrame:
    seas = returns.reindex(columns=list(SEAS)).mean(axis=1)
    out = pd.DataFrame({"reversal": returns["ret_1_0"], "own_risk": returns["ivol_ff3_21d"],
                        "seasonality": seas})
    return out.assign(composite=out.mean(axis=1, skipna=False))


def reading(name: str, panel) -> dict:
    prices = panel.prices.rename(columns=lambda c: c.removeprefix("SYN_"))
    returns = prices.pct_change(fill_method=None).iloc[1:]
    parts = (us_parts if name == SETS[0] else developed_parts)(returns)
    parts = parts.loc[panel.eval_start:panel.eval_end]
    out = {part: summary(parts[part]) for part in PARTS[name]}
    out["_path"] = parts
    return out


def made_up(name: str):
    rng = np.random.default_rng(0)
    index = pd.date_range("1950-01-31", "2025-12-31", freq="ME")
    if name == SETS[0]:
        columns = [f"{f}|{k}" for f in data.FACTORS for k in (1, 2, 3)]
        columns += [f"ind|I{k:02d}" for k in range(49)]
        start = "1951-07-31"
    else:
        columns = list(data.FACTORS)
        start = "1988-08-31"
    prices = pd.DataFrame(100 * np.cumprod(1 + rng.normal(0.008, 0.05, (len(index), len(columns))),
                                           0), index=index,
                          columns=["SYN_" + c for c in columns])
    return synthetic_panel(prices, eval_start=start, ppy=12)


def rows(pre, name: str, reader: str) -> list:
    """The registry rows of one read."""
    return [engine.RunInfo(team=reader, candidate=report.CANDIDATE, hypothesis_id=f"R_{name}",
                           purpose="replication",
                           params={"set": name, "part": part, "grid": dict(pre.grid)},
                           note="published portfolios, long side or signed factor, gross")
            for part in PARTS[name]]


def main(argv: list[str] | None = None) -> dict:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--reader", required=True)
    parser.add_argument("--hash", required=True)
    parser.add_argument("--set", required=True, choices=SETS, dest="name")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)

    pre, _ = prereg.require_frozen(report.CANDIDATE)
    if args.hash != pre.sha256:
        raise SystemExit("--hash is not the frozen pre-registration: nothing read")
    if not args.reader.strip():
        raise SystemExit("--reader is empty: nothing read")
    folder = report.results_dir()
    target = folder / f"replication_{args.name}.json"
    if target.exists():
        raise SystemExit(f"{target.name} exists: nothing read")
    for name in SETS:             # the whole path on made-up data, and every row, before any read
        reading(name, made_up(name))
        for info in rows(pre, name, args.reader):
            report.check_row(report.stand_in(pre, "replication"), info)
    state = report.code_state()
    if args.check:
        if state["uncommitted"]:
            print("WARNING, the read itself will refuse this: " + str(state["uncommitted"]))
        print("--check: nothing was read")
        return {}
    if state["uncommitted"]:
        raise SystemExit(f"uncommitted changes in the frozen code: {state['uncommitted']}")
    fetch = data.fetch_us if args.name == SETS[0] else data.fetch_developed
    panel = guard.replication_panel(report.CANDIDATE, args.hash, args.name, fetch, args.reader)
    out = reading(args.name, panel)
    path = out.pop("_path")
    private = report.private_dir()
    private.mkdir(parents=True, exist_ok=True)
    path.to_parquet(private / f"replication_{args.name}_monthly.parquet")
    for info in rows(pre, args.name, args.reader):
        x = path[info.params["part"]].dropna()
        registry.record_run(info, panel.dataset, (x.index[0], x.index[-1]),
                            engine.excess_sharpe(x, panel.ppy))
    report.write_json(target, {"id": report.CANDIDATE, "set": args.name, "reader": args.reader,
                               "prereg_sha256": pre.sha256, "code": state, **out})
    print(out)
    return out


if __name__ == "__main__":
    main()
