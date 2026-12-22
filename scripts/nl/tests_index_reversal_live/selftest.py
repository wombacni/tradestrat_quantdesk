"""End to end on MADE-UP data: fake store files, a temporary registry, then run_probe, run_dev and
run_locked exactly as they run on real data. Nothing real is read and the real registry is not
touched.

    python selftest.py [folder]
"""

from __future__ import annotations

import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

import _paths

FOLDER = Path(sys.argv[1] if len(sys.argv) > 1 else tempfile.mkdtemp()).resolve()
# set BEFORE anything reads them
os.environ["QUANTDESK_STORE"] = str(FOLDER / "store")
os.environ["QUANTDESK_EXT"] = str(FOLDER / "store" / "ext")
os.environ["QUANTDESK_NL_ROOT"] = str(FOLDER / "root")

import analysis  # noqa: E402
import common  # noqa: E402
import data  # noqa: E402
import pandas as pd  # noqa: E402
import run_dev  # noqa: E402
import run_locked  # noqa: E402
import run_probe  # noqa: E402
import synthetic  # noqa: E402
from bench import registry  # noqa: E402

from quantdesk import store  # noqa: E402


def check(what: str, condition: bool) -> None:
    print(("ok   " if condition else "FAIL ") + what, flush=True)
    if not condition:
        raise SystemExit(1)


def errors_in(node, where: str = "") -> list[str]:
    """Every statistic that was reported as failed, with its place."""
    if isinstance(node, dict):
        if "error" in node:
            return [f"{where}: {node['error']}"]
        return [e for k, v in node.items() for e in errors_in(v, f"{where}/{k}")]
    if isinstance(node, list):
        return [e for v in node for e in errors_in(v, where)]
    return []


def planted_oddities(out: Path) -> None:
    """The properties of the made-up store that must not stop a one-time read did occur."""
    funds = json.loads((out / "rep_mid_small.json").read_text())
    check("a fund starts on the first evaluation day of the funds set",
          funds["blend_days_with_fewer_instruments"]["days"][0] == "2003-05-01")
    probe = json.loads((out / "probe_locked.json").read_text())
    idle = [k for k, c in probe["intraday_1540"].items() if c["flat_in_window"]]
    check(f"cells without any position in the locked window: {len(idle)} of 8", len(idle) == 4)
    # (the made-up T-bill rate is negative only before 2022, so not in the locked window)
    for name in ("dev_daily.csv", "rep_mid_small_daily.csv", "rep_dax_daily.csv"):
        check(f"negative cash rate in {name}", pd.read_csv(out / name)["rf"].min() < 0)
    locked = json.loads((out / "locked.json").read_text())
    dev = json.loads((out / "dev.json").read_text())
    check("VIX source stated",
          all("17.76" in x["vix_source"] for x in (dev, locked, funds)))
    for name, block in (("dev", dev), ("locked", locked), ("funds", funds)):
        robust = block["robustness_fred_vix"]
        check(f"FRED-VIX variant in the {name} file: 8 cells and the average",
              "error" not in robust and len(robust["cells"]) == 8 and "average" in robust)


def main() -> None:
    for path in (store.root(), common.ext_root(), registry.root()):
        check(f"inside the temporary folder: {path}", FOLDER in Path(path).resolve().parents)
    prereg = Path("docs/research/next-level/prereg")
    (registry.root() / prereg).mkdir(parents=True, exist_ok=True)
    for name in (f"{data.ID}.md", "frozen.csv"):
        shutil.copy(_paths.ROOT / prereg / name, registry.root() / prereg / name)
    synthetic.fake_store(store.root())

    # the fetch functions take `end` seriously
    for fetch, end in ((data.fetch_us, "2021-12-31"), (data.fetch_funds, "2021-12-31"),
                       (data.fetch_dax, "2021-12-31")):
        got = fetch(None, pd.Timestamp(end))
        dates = [got["prices"].index.max(), got["rf"].index.max()]
        for value in got["extra"].values():
            index = value.index
            dates.append(index.get_level_values("time" if "time" in index.names else 0).max()
                         if isinstance(index, pd.MultiIndex) else index.max())
        check(f"{fetch.__name__}: nothing after {end}",
              max(dates) < pd.Timestamp(end) + pd.Timedelta(days=1))
    bars = data.fetch_us(None, "2021-12-31")["extra"]["bars"].loc["SPY"]
    extra = data.fetch_us(None, pd.Timestamp("2026-12-18"))["extra"]
    day = pd.Timestamp("2026-02-06")
    check("the wrong store VIX close of 2026-02-06 is replaced by 17.76",
          extra["vix"][day] == 17.76 and abs(extra["vix_fred"][day] - 17.76) < 1e-9)
    check("bars after 13:00 on an early close are dropped",
          bars.loc["2021-11-26"].index.max() == pd.Timestamp("2021-11-26 12:59"))

    check("run_probe is ok", run_probe.main())
    run_dev.main()
    check("run_locked runs all three sets", run_locked.main(["--reader", "selftest"]) == 0)
    check("a second read is refused", run_locked.main(["--reader", "selftest"]) == 1)

    out = analysis.results_dir()
    for name in ("probe.json", "dev.json", "dev_daily.csv", "locked.json", "locked_daily.csv",
                 "rep_mid_small.json", "rep_dax.json", "rep_dax_daily.csv"):
        check(f"written: {name}", (out / name).exists())
    reads = pd.read_csv(registry.research_dir() / "locked_reads.csv")
    check("three reads logged, once each", len(reads) == 3)
    rows = registry.read()
    print(rows.groupby(["purpose", "hypothesis_id", "dataset"]).size().to_string())
    check("8 development cells of each form plus one share run", int(
        (rows["purpose"] == "dev").sum()) == 17)
    check("8 development cells of the FRED-VIX variant, purpose robustness", int(
        (rows["purpose"] == "robustness").sum()) == 8)
    planted_oddities(out)
    dax = json.loads((out / "rep_dax.json").read_text())
    print("DAX criterion block on made-up data:", dax["criterion_6"])
    for name in ("dev.json", "locked.json", "rep_mid_small.json", "rep_dax.json"):
        found = errors_in(json.loads((out / name).read_text()))
        print(f"{name}: {len(found)} statistic(s) reported as failed", *found[:6], sep="\n    ")
    print("folder:", FOLDER)


if __name__ == "__main__":
    main()
