"""Turn the saved daily returns of finished tests into strategy records (docs/RESULTS.md).

    export QUANTDESK_STORE=<main checkout>/data/store
    export QUANTDESK_PRIVATE_REPO=$QUANTDESK_STORE/private_site
    python scripts/research_record.py [ID ...] [--check]

A test with an entry in the knowledge base appears in the lists and the log. The leaderboard, return
and risk, the correlation, the pipeline and the strategy page need a record as well: this script
writes it from the test's own saved path (``config/research_records.yaml`` says which), with the
words of the knowledge base and the one mechanical verdict of ``quantdesk/evidence.py``. Nothing is
tested again and no unread year is opened. A record is refused when the series does not give the
published Sharpe ratios again. The public folder gets finished statistics only, the daily file goes
to the private clone. ``--check`` compares and writes nothing. Records are never overwritten.
"""

from __future__ import annotations

import argparse
import os
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from quantdesk import evidence, findings, report, tearsheet  # noqa: E402
from quantdesk import validation as va  # noqa: E402

CONFIG = ROOT / "config" / "research_records.yaml"
KB = ROOT / "docs" / "research" / "knowledge_base.yaml"
SNAP = ROOT / "history" / "snapshots"
COLUMNS = ("net", "net_2x", "gross", "rf", "exposure")  # gross: before trading costs
TOL = 0.011  # the published figures have two digits
WITHHELD = ("Only finished statistics are public: the daily returns come from data that must not "
            "be published. The private site shows them.")


def store() -> Path:
    return Path(os.environ["QUANTDESK_STORE"])


# ---------------------------------------------------------------- paths that lie in the store
def saved(spec: dict) -> pd.DataFrame:
    """The parts of a test as one table with COLUMNS, by date."""
    return pd.concat([_part(store() / "nl_results" / f, spec) for f in spec["files"]])


def _part(path: Path, spec: dict) -> pd.DataFrame:
    d = pd.read_csv(path) if path.suffix == ".csv" else pd.read_parquet(path)
    d = d.rename(columns=spec.get("columns", {}))
    pick = spec.get("pick")
    if isinstance(pick, dict):
        if pick.get("cell") == "average" and "average" not in set(d["cell"]):
            cells = d.pivot_table(index="date", columns="cell", aggfunc="first")  # mean of the grid
            d = pd.DataFrame({c: cells[c].mean(axis=1) for c in d.columns
                              if c not in ("date", "cell")}).reset_index()
            pick = {}
        for column, value in pick.items():
            d = d[d[column] == value]
    elif pick:
        d = d[pick]
    if "date" in d:
        d = d.set_index("date")
    d.index = pd.to_datetime(d.index).normalize()
    p = spec.get("prefix", "")
    out = pd.DataFrame({"net": d[f"{p}net"], "net_2x": d[f"{p}net_2x"], "rf": d["rf"],
                        "exposure": d[f"{p}exposure"]})
    out["gross"] = 2 * out.net - out.net_2x  # the same trades without their costs
    if not out.index.is_unique:
        raise ValueError(f"{path.name}: more than one row a day, `pick` is missing or too wide")
    return out


# ---------------------------------------------------------------- paths computed from saved panels
def _perpetuals(parts: list[pd.DataFrame]) -> pd.DataFrame:
    """The mean of books on margin. A row is the day of the decision, its return is earned the day
    after. The capital is counted at the T-bill rate, so net minus rf is the positions' return."""
    b = sum(parts) / len(parts)
    b.index = b.index.normalize() + pd.Timedelta(days=1)
    return pd.DataFrame({"net": b.net, "net_2x": b.net - b.cost, "gross": b.net + b.cost,
                         "exposure": b.exposure}).dropna()


def _research(folder: str) -> None:
    sys.path.insert(0, str(ROOT / "scripts" / "research" / folder))


def coin_trend(_: dict) -> pd.DataFrame:
    _research("neutral")
    import crypto_books as c

    parts = []
    for h in c.FI["hours"]:
        panel = c.load(store() / f"nl_results/coin_neutral/panel/h{h:02d}", "2026-12-24")
        r = c.returns(panel)
        w = c.scaled(c.raw_weights(panel)[0]["trend"], panel, r)
        b = c.book(w, panel, r).assign(exposure=w.abs().sum(axis=1))
        b.index = b.index.normalize()
        parts.append(b if not parts else b.reindex(parts[0].index))
    return _perpetuals(parts)


def coin_america(_: dict) -> pd.DataFrame:
    _research("neutral")
    _research("coin_premia")
    import read

    # as in the test: before 2025 from the files of the development, then from those of the read
    out = [read.regions(end, folder)["America"].loc[a:b] for end, folder, a, b in (
        ("2024-12-31", "daily", "2021-04-01", "2024-12-29"),
        ("2026-12-24", "daily_full", "2025-01-01", "2026-12-21"))]
    b = pd.concat(out)
    return _perpetuals([b.assign(exposure=1.0)])


def coin_straddles(spec: dict) -> pd.DataFrame:
    _research("neutral")
    _research("coin_premia")
    import options_read as o

    a, e = spec["split"][:2]
    quotes = o.quotes(e)
    panel = {k: pd.read_parquet(o.r.PANEL / f"{k}.parquet").loc["2025-01-01":e]
             for k in ("close", "funding_day")}
    coins = o.C["groups"]["small"]
    one, two = ([o.book(quotes[c], panel["close"][f"{c}USDT"],
                        panel["funding_day"][f"{c}USDT"].fillna(0), m) for c in coins]
                for m in (1, 2))
    x, y = sum(one) / len(one), sum(two) / len(two)
    size = 0.15 / (x.net.iloc[1:].std() * 365**0.5)
    return pd.DataFrame({"net": x.net * size, "net_2x": y.net * size,
                         "gross": (x.gross + x.funding) * size, "exposure": 1.0}).loc[a:e]


def best_three(spec: dict) -> pd.DataFrame:
    _research("best_stock")
    import run

    first, last = pd.Timestamp(spec["split"][0]), pd.Timestamp(spec["split"][3])
    mk = run.Market(run.load(spec["split"][3]))
    c = run.CFG["three_half_year"]
    r = {k: run.mean_book(mk, c["watch_months"], c["hold_months"], c["names"], first, last,
                          cost=5e-4 * m)[0] for k, m in (("net", 1), ("net_2x", 2), ("gross", 0))}
    return pd.DataFrame(r).assign(exposure=1.0)


def best_three_full(spec: dict) -> pd.DataFrame:
    """Years to 2021 from the rerun on full data (best_stock_d1, run once), later years as best_three."""
    a, b, c, _ = map(pd.Timestamp, spec["split"])
    path = store() / "ext/sharadar/results/best_stock_d1/new_daily.parquet"
    x = pd.read_parquet(path).loc[a:b]
    gross = (1 + x["C"]) ** 2 / (1 + x["C 10 bp"]) - 1  # not saved; from the two costs, to 1e-7
    new = pd.DataFrame({"net": x["C"], "net_2x": x["C 10 bp"], "gross": gross, "exposure": 1.0})
    old = best_three({**spec, "split": ["2001-01-01", *spec["split"][1:]]})
    return pd.concat([new, old.loc[c:]])


def coin_week(spec: dict) -> pd.DataFrame:
    """The saved days of one form of the week-ahead ranking; net is the positions' return alone."""
    d = pd.read_parquet(store() / "nl_results" / spec["files"][0])
    d = d[d["form"] == spec["form"]].set_index("date")
    return d[["net", "net_2x", "gross", "exposure"]]


MAKERS = {f.__name__: f for f in (coin_trend, coin_america, coin_straddles, best_three,
                                  best_three_full, coin_week)}
MARGIN = {"coin_trend", "coin_america", "coin_straddles", "coin_week"}


# ---------------------------------------------------------------- one record
def _sharpe(x: pd.Series, days: int) -> float:
    return float(x.mean() / x.std() * days**0.5)


def split(d: pd.DataFrame, spec: dict) -> list[pd.DataFrame]:
    if spec.get("split"):
        a, b, c, e = spec["split"]
        shift = pd.Timedelta(days=1 if spec.get("maker") in ("coin_trend", "coin_america") else 0)
        t = pd.Timestamp
        parts = [d.loc[t(a) + shift:t(b) + shift]]
        return parts + ([d.loc[t(c) + shift:t(e) + shift]] if c else [])
    cut = _part(store() / "nl_results" / spec["files"][1], spec).index[0]
    return [d[d.index < cut], d[d.index >= cut]]


def onto_sessions(d: pd.DataFrame) -> pd.DataFrame:
    """Calendar days compounded onto New York sessions, as every record counts them."""
    days = evidence.nyse_days(d.index[0], d.index[-1])
    slot = days.searchsorted(d.index)
    d, slot = d[slot < len(days)], slot[slot < len(days)]
    g = d.groupby(slot)
    out = pd.DataFrame({c: g[c].apply(lambda r: float(np.prod(1 + r.to_numpy()) - 1))
                        for c in ("net", "net_2x", "gross")})
    out["exposure"] = g["exposure"].last()
    if "rf" in d:
        out["rf"] = g["rf"].apply(lambda r: float(np.prod(1 + r.to_numpy()) - 1))
    return out.set_axis(days[np.unique(slot)])


def excess(d: pd.DataFrame, spec: dict) -> pd.Series:
    return d.net if spec.get("maker") in MARGIN else d.net - d.rf


def paths(sid: str, spec: dict) -> tuple[list[pd.DataFrame], list[float]]:
    """The development and the later path on sessions, and their Sharpe ratios as published."""
    margin, own = spec.get("maker") in MARGIN, spec.get("maker")
    d = MAKERS[own](spec) if own else saved(spec)
    if own and not margin:
        d["rf"] = evidence.tbill(d.index)
    calendar = margin or spec.get("calendar", False)
    parts = split(d, spec)
    whole = spec.get("whole")
    if whole is not None and abs(_sharpe(excess(d, spec), 252) - whole) > TOL:
        raise SystemExit(f"{sid}: the whole series does not give the published {whole}")
    seen = [_sharpe(excess(p, spec), 365 if calendar else 252) for p in parts]
    for got, want in zip(seen, spec["check"], strict=False):
        if want is not None and abs(got - want) > TOL:
            raise SystemExit(f"{sid}: the series gives {got:.3f}, published is {want}")
    if calendar:
        parts = [onto_sessions(p) for p in parts]
        for p in parts:
            if margin:
                p["rf"] = evidence.tbill(p.index)
                for c in ("net", "net_2x", "gross"):
                    p[c] += p["rf"]
    return parts, seen


def block(p: pd.DataFrame, bench: pd.Series | None) -> dict:
    x = p.net - p.rf
    ci = va.sharpe_ci(x, n_boot=2000, seed=0)
    out = {"period": [str(p.index[0].date()), str(p.index[-1].date())], "point": ci["sharpe"],
           "lo": ci["lo"], "hi": ci["hi"], "double_cost": va.annual_sharpe(p.net_2x - p.rf),
           "excess_sharpe": ci["sharpe"], "total_sharpe": va.annual_sharpe(p.net),
           "alpha_ann": None, "alpha_t": None, "beta": None}
    if bench is not None:
        fit = evidence.nw_alpha(x, tearsheet.align_benchmark(bench, p.index) - p.rf)
        out |= {k: fit[k] for k in ("alpha_ann", "alpha_t", "beta")}
    return out


def trials(entry: dict) -> int:
    found = re.search(r"\d[\d,]*", str(entry["trials"]))
    return int(found[0].replace(",", "")) if found else 1


def write(sid: str, spec: dict, entry: dict, run: str, out: Path = SNAP) -> Path:
    parts, _ = paths(sid, spec)
    bid = spec.get("benchmark", "SPY")
    bench = evidence.benchmark(bid) if bid else None
    head = block(parts[0], bench)
    later = block(parts[1], bench) if len(parts) > 1 else None
    n = trials(entry)
    x = parts[0].net - parts[0].rf
    dsr = va.deflated_sharpe(x, n_trials=n, trial_sharpe_var=252 / len(x))
    picked = bool(spec.get("picked"))
    selection = "frozen_in_sample" if picked else "fixed_rule"
    verdict, why = evidence.verdict(
        {**head, "excess_sharpe": head["excess_sharpe"]}, "sharpe", dsr=dsr, holdout=later,
        tradable=True, selection=selection, has_benchmark=bid is not None)
    if verdict == "pass" and findings.outcome(entry) != "passed":  # the plan's own marks come first
        verdict, why = "inconclusive", ("The general checks are met on the older years, but the "
                                        "test missed the marks its own plan had set.")
    words = str(entry.get("plain") or "").strip()
    date = max(re.findall(r"\d{4}-\d{2}-\d{2}", str(entry["tested_on"])))
    note = ("Chosen on the years shown." if picked else
            "A rule fixed in the development period: these days were known when the idea was "
            "developed. The later years were opened once, after it was fixed.")
    execution = ("Signal on prices seen at 15:40 New York, filled at the close." if
                 spec.get("at_1540") else "Signal on finished prices, filled later: the plan of "
                 "the test says when.")
    summary = {
        "id": sid, "name": spec["name"], "verdict": verdict,
        "verdict_text": f"{words} {why}".strip(), "metric": "sharpe",
        **{k: head[k] for k in ("point", "lo", "hi", "double_cost")}, "deflated_sharpe": dsr,
        "n_trials": n, "period": head["period"], "source": str(entry["data"]), "run_date": date,
        "universe": str(entry["asset_class"]), "benchmark": bid, "stage": "research", "lag": 1,
        "caveats": [note, *spec.get("caveats", [])], "sharpe_basis": "excess",
        **{k: head[k] for k in ("excess_sharpe", "total_sharpe", "alpha_ann", "alpha_t", "beta")},
        "in_sample": picked, "tradable": True, "not_tradable_reason": None, "selection": selection,
        "out_of_sample": note, "execution": execution,
        "cash_convention": "The Sharpe ratio is measured above the T-bill rate.",
        "daily_file": False, "family": entry["family"],
        "result_doc": entry["links"].get("result"),
    }
    if spec.get("correction"):
        summary["correction"] = spec["correction"]
    if later:
        summary["holdout"] = {**later, "read_count": 1}
    advice = evidence.audit_verdict(sid)
    summary["audit"] = {"date": date, **{k: str(v) for k, v in advice.items()}}
    if advice["verdict"] == "retire":
        summary["stage"] = "retired"
    rows = [pd.DataFrame({"ret": p.net, "oos": int(k or not picked), "holdout": k,
                          "exposure": p.exposure, "ret_2x": p.net_2x, "ret_gross": p.gross,
                          "rf": p.rf}) for k, p in enumerate(parts)]
    meta = {
        "command": f"python scripts/research_record.py {sid}", "data_source": str(entry["data"]),
        "run_date": date, "universe": str(entry["asset_class"]), "candidate": sid,
        "known_biases": spec.get("caveats", []) or ["See the result page."], "lag": 1,
        "execution": execution, "prereg": entry["links"].get("prereg"),
        "result": entry["links"].get("result"),
        "returns_source": "The test's own saved path; nothing was tested again.",
        "disclosure": {"checked": False, "publish_daily": False},
    }
    folder = out / run / sid
    if folder.exists():
        raise SystemExit(f"{folder} exists: a record is never overwritten")
    return report.write_record(
        folder, summary, pd.concat(rows).rename_axis("date"), meta, publish_daily=False,
        bench=bench, bench_id=bid, withheld_note=WITHHELD)


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("ids", nargs="*")
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args(argv)
    cfg = yaml.safe_load(CONFIG.read_text())
    entries = {e["id"]: e for e in yaml.safe_load(KB.read_text())["entries"]}
    for sid in a.ids or cfg["records"]:
        spec = cfg["records"][sid]
        if a.check:
            parts, seen = paths(sid, spec)
            print(sid, "gives the published figures again:", [round(s, 2) for s in seen],
                  "sessions", [len(p) for p in parts])
            continue
        anew = "run" in spec and not (SNAP / spec["run"] / sid).exists()  # corrected: a new run
        if any(SNAP.glob(f"*/{sid}/summary.json")) and not (anew and spec.get("correction")):
            print(sid, "has a record already")
            continue
        print(write(sid, spec, entries[sid], spec.get("run", cfg["run"])).relative_to(ROOT))


if __name__ == "__main__":
    main()
