# ruff: noqa: E501
"""ml_setting_persistence, part 4: one path from monthly books to the finished result.

    python scripts/research/center/models/persistence/run.py --made-up <case> [--out <folder>]     # cases: --list
    python scripts/research/center/models/persistence/run.py --real [--series <new folder of the store>]

Made-up output goes to --out, else to the folder in ML_PERSISTENCE_OUT, else to one under the system's temporary folder. The
real result always goes to the results folder of the repository.

--real stops unless the plan is frozen as it stands and config and code equal the frozen commit. It runs once: an existing
result or an existing register row of this test stops it. The register rows are written after the computation and before any
figure is printed or saved, so that no figure exists without its row.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import tempfile
import time
from pathlib import Path

import books
import madeup
import measure
import numpy as np
import pandas as pd

OUT = books.ROOT / "docs" / "research" / "next-level" / "results" / books.ID
TEAM = "research center, models (quant)"
PLANTED = {
    # the ones the plan names
    "none": {}, "constant_020": {"spread": 0.20}, "ten_years_030": {"spread": 0.30, "length": 10}, "earns_nothing": {"level": 0.0}, "loses": {"level": -0.3},
    # one for each path of section 4 and of the second question; seed and path that must come out stand in WALK
    "pays": {"spread": 0.45, "length": 20}, "pays_old_as_good": {"spread": 0.45, "shared": True},
    "average_worse": {"level": 0.9}, "average": {"spread": 0.05}, "better_but_small": {"spread": 0.02, "level": 0.1, "calm": True},
    "undecided": {"spread": 0.20, "length": 10}, "average_but_fresh": {"spread": 0.20, "length": 10}, "above_not_picked": {"level": -0.6}, "hangs_on_family": {"spread": 0.45, "only": "industries"},
    "average_hangs": {"spread": 0.10}, "hangs_on_one_month": {"spread": 0.30, "shape": "1 month bad"}, "fresh_hangs": {"spread": 0.35, "length": 10, "only": "futures"}}
WALK = {  # case -> (seed found by trying, verdict, wording that must occur)
    "pays": (1, 1, "because it picks well", "question: a fresh choice is worth more"), "pays_old_as_good": (1, 1, "because it picks well", "question: not shown"),
    "average_worse": (1, 2, "choosing is worse"), "average": (1, 2, "is ruled out |"),
    "better_but_small": (1, 2, "better, but by less than is worth having"), "undecided": (12, 3, "undecided |", "question: not shown"),
    "average_but_fresh": (15, 2, "is ruled out |", "question: a fresh choice is worth more"),
    "above_not_picked": (1, 3, "not because the choice picks well", "the rules themselves earned nothing after costs"),
    "hangs_on_family": (2, 3, "undecided, hangs on industries |"), "average_hangs": (15, 3, "undecided, hangs on futures |"),
    "hangs_on_one_month": (1, 3, "undecided, hangs on the one-month setting |"), "fresh_hangs": (20, 3, "question: shown, but hangs on futures")}
PRICES = {"prices_free": (0.0, 0.0), "prices_cost": (0.0, None), "prices_drift_free": (0.4, 0.0), "prices_drift_cost": (0.4, None)}


def made_up_folder(given: Path | None = None) -> Path:
    """Where made-up output goes: the argument, else ML_PERSISTENCE_OUT, else a folder under the temporary folder."""
    return Path(given or os.environ.get("ML_PERSISTENCE_OUT") or Path(tempfile.gettempdir()) / "ml_persistence")


def books_of(case: str | None, cfg: dict, seed: int | None):
    """(units, one world of gross returns), twice: the 14 units and the five long-only ones."""
    if case is None:
        return [(u, [x.gross[None] for x in u]) for u in (books.real_units(cfg, True), books.real_units(cfg, True, True))]
    seed = WALK.get(case, (1,))[0] if seed is None else seed
    if case in PRICES:
        shape, (drift, bps) = books.shape_of_data(cfg), PRICES[case]
        both = [madeup.random_units(shape, cfg, seed, drift, lo, bps) for lo in (False, True)]
        return [(u, [x.gross[None] for x in u]) for u in both]
    out = []
    for long_only in (False, True):
        units = books.real_units(cfg, long_only=long_only)
        out.append((units, list(madeup.Planted(units, 1, seed=seed, **PLANTED[case]))))
    return out


def tables(res: dict) -> dict[str, pd.DataFrame]:
    """Small tables of statistics, and figures.csv: every estimate with its interval, ready to be drawn."""
    rows = []
    for tag in ("cost once", "cost twice"):
        r = res[tag]
        b = r["beside"]
        rows += [{"costs": tag, "group": "measures", "what": q, **r[q]} for q in "DFK"]
        rows += [{"costs": tag, "group": f"{q} without", "what": k, **v} for q in "DF" for k, v in r[f"{q}_without"].items()]
        rows += [{"costs": tag, "group": "D by family", "what": k, **v} for k, v in r["D_by_family"].items()]
        for key in ("1 smoothing and shrinking", "2 all past, and once", "5 long-only"):
            rows += [{"costs": tag, "group": key, "what": k, **v} for k, v in b[key].items()]
        rows += [{"costs": tag, "group": "period", "what": k, **v} for k, v in b["4 units, periods, changes"]["periods"].items()]
        key = "6 fixed 12 months, own trend outside 1985 to 2009"
        rows.append({"costs": tag, "group": key, "what": "12 months minus average", **b[key]})
        rows += [{"costs": tag, "group": "unit", "what": u["unit"], **{q: u[q] for q in ("value", "se", "lo", "hi", "unit_years")}}
                 for u in b["4 units, periods, changes"]["units"]]
    agree = [{"costs": tag, "distance": k, **v} for tag in ("cost once", "cost twice")
             for k, v in res[tag]["beside"]["3 does the ranking last"]["agreement"].items()]
    return {"figures": pd.DataFrame(rows), "units": pd.DataFrame(res["cost once"]["beside"]["4 units, periods, changes"]["units"]),
            "agreement": pd.DataFrame(agree), "years": pd.DataFrame(res["cost once"]["by_year"])}


def files_read(cfg: dict) -> dict[str, str]:
    """SHA-256 of each file the books are built from. Read only: `quantdesk.data_version` knows none of these datasets and
    would write a cache into the store."""
    store = Path(os.environ["QUANTDESK_STORE"])
    out = {}
    for name in cfg["data"].values():
        with (store / name).open("rb") as f:
            out[name] = hashlib.file_digest(f, "sha256").hexdigest()
    return out


def register(res: dict, cfg: dict, row: dict) -> None:
    """33 rows: D and F, whole and without each of five parts, and K, at both costs; one for each of the seven blocks of section 5."""
    from bench import registry
    from bench.engine import RunInfo

    data = "; ".join(f"{name} [sha256 {code[:8]}]" for name, code in res["files"].items())
    period = ("1926-07-01", cfg["end"])
    out = []

    def add(what, params, note):
        info = RunInfo(TEAM, books.ID, what, "dev", {**params, "code": row["commit"][:10], "plan": row["sha256"][:10]})
        out.append((info, data, period, None, note))

    for tag, mult in (("cost once", 1), ("cost twice", cfg["costs_bps"]["double"])):
        for q in "DFK":
            for part, r in {"all": res[tag][q], **{f"without {k}": v for k, v in res[tag].get(f"{q}_without", {}).items()}}.items():
                add(q, {"costs": mult, "part": part}, f"figure {r['value']:.4f}, error {r['se']:.4f}, interval {r['lo']:.4f} to {r['hi']:.4f} (Sharpe units, a difference)")
    for k in sorted(res["cost once"]["beside"]):
        add(f"block {k}", {"costs": f"1 and {cfg['costs_bps']['double']}"}, "beside, no verdict; figures in result.json")
    if len(out) != 33:
        raise RuntimeError(f"{len(out)} register rows, the plan counts 33")
    registry.record_many(out)


def stop_if_done() -> None:
    from bench import registry
    if (OUT / "result.json").exists() or registry.count_trials(books.ID):
        raise SystemExit(f"{books.ID} has a result or register rows already: the real run happens once")


def series_folder(folder: Path) -> Path:
    """Looked at before anything is computed: a wrong folder must not cost the one run."""
    folder = folder.resolve()
    if books.ROOT in folder.parents or "store" not in folder.parts:
        raise SystemExit("--series must be a folder of the store")
    if folder.exists():
        raise SystemExit(f"--series must be a new folder: {folder} exists")
    return folder


def monthly_series(cfg, units, worlds, folder: Path) -> None:
    """Monthly net series of the compared books, only into the store: they come from licensed sources."""
    folder.mkdir(parents=True, exist_ok=False)
    _, kept = measure.primary(units, worlds, cfg)
    for u, p in zip(units, kept, strict=True):
        pd.DataFrame({k: v[0] for k, v in p.net.items() if v.ndim == 2}, u.months.astype(str)).to_csv(folder / f"{u.name.replace(' ', '_')}.csv")


def main() -> None:
    ap = argparse.ArgumentParser()
    what = ap.add_mutually_exclusive_group(required=True)
    what.add_argument("--made-up", choices=[*PLANTED, *PRICES])
    what.add_argument("--real", action="store_true")
    what.add_argument("--list", action="store_true")
    ap.add_argument("--seed", type=int)
    ap.add_argument("--series", type=Path)
    ap.add_argument("--out", type=Path, help="folder for made-up output")
    a = ap.parse_args()
    if a.real and a.out:
        ap.error("--out is for made-up data; the real result has its fixed place")
    if a.list:
        print(*PLANTED, *PRICES)
        return
    began, cfg, row = time.time(), books.config(), None
    if a.real:
        row = books.require_go()
        stop_if_done()
        a.series = series_folder(a.series) if a.series else None
        files = files_read(cfg)
    (units, worlds), long_only = books_of(None if a.real else a.made_up, cfg, a.seed)
    res = measure.report(units, worlds, cfg, long_only)
    res["data"] = "real, development years to " + str(cfg["end"]) if a.real else f"MADE UP: {a.made_up}"
    if a.real:
        res["frozen"] = {k: row[k] for k in ("sha256", "commit", "time")}
        res["files"] = files
    said = "; ".join([res["verdict"]["text"], *res["verdict"]["said"]]) + " | second question: " + res["second_question"]["text"]
    if a.made_up in WALK and a.seed is None:
        _, number, *words = WALK[a.made_up]
        if res["verdict"]["verdict"] != number or any(w not in said for w in words):
            raise SystemExit(f"{a.made_up}: another path came out: {said}")
    text = json.dumps(res, indent=1, allow_nan=False)
    if a.real:
        register(res, cfg, row)
    out = OUT if a.real else made_up_folder(a.out) / a.made_up
    out.mkdir(parents=True, exist_ok=True)
    (out / "result.json").write_text(text + "\n")
    for name, t in tables(res).items():
        t.to_csv(out / f"{name}.csv", index=False, float_format="%.5f")
    if a.real and a.series:
        monthly_series(cfg, units, worlds, a.series)
    print(res["data"], "| verdict", res["verdict"]["verdict"], "|", said)
    print(*("{} {value:+.3f} ({lo:+.3f} to {hi:+.3f}), error {se:.3f}, unit-years {unit_years:.0f}".format(q, **res["cost once"][q]) for q in "DFK"), sep=" | ")
    print(out, f"| {time.time() - began:.0f} s")


if __name__ == "__main__":
    np.seterr(all="raise", under="ignore")
    main()
