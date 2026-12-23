"""The two replication reads of reversal_lowturn, one each. FOR THE READER.

    export QUANTDESK_STORE=<main checkout>/data/store
    <python> scripts/nl/tests_reversal_lowturn/run_replication.py --reader "<name>" \\
        --hash <frozen sha256> --set french_big_losers [--check]
    ... and --set osap_streversal_losers

``--check`` runs the reading on made-up data and reads nothing. Both sets hold only the plain
reversal (no industry, announcement or turnover step), so they are readings, not falsifiers.
Returns are gross of cost, as the published portfolios are.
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

from tests_reversal_lowturn import data, report  # noqa: E402

SETS = ("french_big_losers", "osap_streversal_losers")
PERIODS = {"to_1972": (None, "1972-12-31"), "1973_to_april_2001": ("1973-01-01", "2001-04-30"),
           "may_2001_to_2021": ("2001-05-01", "2021-12-31"),
           "published_history_from_2022": ("2022-01-01", None)}


def summary(x: pd.Series, ppy: int) -> dict:
    """Mean a year and Newey-West t, per period."""
    out = {}
    for name, (first, last) in {"all": (None, None), **PERIODS}.items():
        part = x.loc[first:last].dropna()
        if len(part) < 12:
            continue
        out[name] = {"mean_a_month": float(part.mean() * ppy / 12),
                     "mean_a_year": float(part.mean() * ppy),
                     "t": stats.mean_t(part, ppy=ppy)["t"], "n": len(part),
                     "first": part.index[0], "last": part.index[-1]}
    return out


def returns_of(prices: pd.DataFrame) -> pd.DataFrame:
    return prices.pct_change(fill_method=None).iloc[1:]


def french_reading(panel) -> dict:
    r = returns_of(panel.prices)
    spread = (r[data.BIG[0]] - r[data.BIG].mean(axis=1)).loc[panel.eval_start:panel.eval_end]
    return {"spread": summary(spread, 12), "_path": spread}


def skip_first_session(x: pd.Series) -> pd.Series:
    """Zero on each month's first session: every position is then a session old."""
    first = ~x.index.to_period("M").duplicated()
    return x.where(~first, 0.0)


def monthly_low_label(daily: pd.DataFrame, french_low: pd.Series) -> dict:
    """Which decile is last month's losers: the correlation of decile 01 and 10 with French's
    lowest prior-return decile on 1934 to 1987."""
    monthly = (1.0 + daily).groupby(daily.index.to_period("M")).prod() - 1.0
    low = french_low.set_axis(french_low.index.to_period("M"))
    both = monthly.index.intersection(low.index)
    both = both[(both >= pd.Period("1934-01", "M")) & (both <= pd.Period("1987-12", "M"))]
    corr = {p: float(np.corrcoef(monthly.loc[both, p], low.loc[both])[0, 1])
            for p in ("01", "10")}
    return {"correlation_with_french_lowest_1934_1987": corr,
            "losers": max(corr, key=corr.get), "months": len(both)}


def osap_reading(panel) -> dict:
    daily = returns_of(panel.prices)
    label = monthly_low_label(daily, panel.extra["french_low"]["Lo PRIOR"])
    port = label["losers"]
    window = slice(panel.eval_start, panel.eval_end)
    out: dict = {"label": label}
    spread = lambda table: (table[port] - table[data.DECILES].mean(axis=1)).loc[window]  # noqa
    main = skip_first_session(spread(daily))
    out["value_weighted_first_session_skipped"] = summary(main, 252)
    out["value_weighted_with_first_session"] = summary(spread(daily), 252)
    ew = panel.extra["ew"]
    out["equal_weighted_first_session_skipped"] = summary(
        skip_first_session(spread(ew.dropna())), 252)
    out["monthly_without_smallest_fifth"] = summary(spread(panel.extra["screened"].dropna()), 12)
    out["_path"] = main
    return out


def made_up(name: str):
    rng = np.random.default_rng(0)
    if name == SETS[0]:
        index = pd.date_range("1926-01-31", "2026-10-31", freq="ME")
        prices = pd.DataFrame(100 * np.cumprod(1 + rng.normal(0.008, 0.05, (len(index), 5)), 0),
                              index=index, columns=data.BIG)
        prices.columns = ["SYN_" + c for c in data.BIG]
        return synthetic_panel(prices, eval_start=index[1]), {c: "SYN_" + c for c in data.BIG}
    index = pd.bdate_range("1926-01-01", "2025-12-31")
    prices = pd.DataFrame(100 * np.cumprod(1 + rng.normal(0.0003, 0.01, (len(index), 10)), 0),
                          index=index, columns=["SYN" + d for d in data.DECILES])
    monthly = returns_of(prices).groupby(index[1:].to_period("M")).mean()
    monthly.index = monthly.index.to_timestamp(how="end").normalize()
    extra = {"ew": returns_of(prices).set_axis(data.DECILES, axis=1),
             "screened": monthly.set_axis(data.DECILES, axis=1),
             "french_low": monthly.iloc[:, [0]].set_axis(["Lo PRIOR"], axis=1)}
    return synthetic_panel(prices, extra=extra, eval_start=index[1]), None


def reading(name: str, panel, names: dict | None = None) -> dict:
    if names:            # made-up data: put the published column names back
        panel = type("P", (), {"prices": panel.prices.rename(columns={v: k for k, v in
                                                                     names.items()}),
                               "eval_start": panel.eval_start, "eval_end": panel.eval_end})()
    elif name == SETS[1] and panel.kind == "synthetic":
        panel = type("P", (), {"prices": panel.prices.rename(columns=lambda c: c[3:]),
                               "extra": panel.extra, "eval_start": panel.eval_start,
                               "eval_end": panel.eval_end})()
    return french_reading(panel) if name == SETS[0] else osap_reading(panel)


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
    for name in SETS:             # the whole path on made-up data, before any read
        reading(name, *made_up(name))
    if args.check:
        state = report.code_state()
        if state["uncommitted"]:
            print("WARNING, the read itself will refuse this: " + str(state["uncommitted"]))
        print("--check: nothing was read")
        return {}
    state = report.code_state()
    if state["uncommitted"]:
        raise SystemExit(f"uncommitted changes in the frozen code: {state['uncommitted']}")
    fetch = data.fetch_french if args.name == SETS[0] else data.fetch_osap
    panel = guard.replication_panel(report.CANDIDATE, args.hash, args.name, fetch, args.reader)
    out = reading(args.name, panel)
    path = out.pop("_path")
    registry.record_run(
        engine.RunInfo(team=args.reader, candidate=report.CANDIDATE, hypothesis_id="R_" + args.name,
                       purpose="replication", params={"set": args.name},
                       note="published portfolio, losers minus the mean, gross"),
        panel.dataset, (path.index[0], path.index[-1]),
        engine.excess_sharpe(path, panel.ppy))
    report.write_json(target, {"id": report.CANDIDATE, "set": args.name, "reader": args.reader,
                               "prereg_sha256": pre.sha256, "code": state, **out})
    print(out)
    return out


if __name__ == "__main__":
    main()
