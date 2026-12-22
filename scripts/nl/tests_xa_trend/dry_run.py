"""All runners on the real dates, files, rolls, price holes and costs, with RANDOM returns in place
of the real ones, so that a crash does not burn a one-time read.

Real data gives the structure only: which dates exist, where a price is missing, which contract a
row holds. Every price is replaced by a random walk. The T-bill series and the futures costs are
the real ones. Everything is written into a temporary folder (registry, results, series), which is
deleted; the one-time guard functions are never called (their stand-ins build the panel as the
guard does after it has logged the read). Saved in the repo: counts only, ``dry_run.json``. It
needs results/xa_trend/ of the temporary folder to hold JSON only, as the real one.

    TMPDIR=<scratch> QUANTDESK_STORE=<store> python scripts/nl/tests_xa_trend/dry_run.py
"""

from __future__ import annotations

import os
import shutil
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import tests_xa_trend  # noqa: E402, F401  (first: puts bench, loaders and this worktree on the path)

# isort: split
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from bench import guard, prereg, registry  # noqa: E402

from tests_xa_trend import load, output, run_dev, run_locked, run_replication, stages  # noqa: E402
from tests_xa_trend.settings import load_settings  # noqa: E402

VALUES = (("price", "price_contract"), ("carry", "carry_contract"),
          ("forward", "forward_contract"))


def random_etfs(real: pd.DataFrame, rng: np.random.Generator) -> pd.DataFrame:
    """Random walks with the dates, columns and missing days of ``real``."""
    steps = rng.normal(0.0, 0.01, real.shape)
    walk = pd.DataFrame(100.0 * np.exp(np.cumsum(steps, axis=0)), real.index, real.columns)
    return walk.where(real.notna())


def random_contracts(real: pd.DataFrame, rng: np.random.Generator) -> pd.DataFrame:
    """A contract file with the rows, labels and missing values of ``real``: one random walk, and
    per contract a fixed random factor on it."""
    walk = 100.0 * np.exp(np.cumsum(rng.normal(0.0, 0.01, len(real))))
    labels = pd.unique(pd.concat([real[label] for _, label in VALUES]).dropna())
    factor = dict(zip(labels, 1.0 + rng.uniform(-0.01, 0.01, len(labels)), strict=True))
    out = real.copy()
    for value, label in VALUES:
        made = walk * real[label].map(factor).fillna(1.0).to_numpy(float)
        out[value] = np.where(real[value].notna(), made, np.nan)
    return out


def stand_in_guard() -> SimpleNamespace:
    """``guard`` without the log of the read: the panel is built by the guard's own ``_build``
    with the arguments ``_one_time`` passes; ``dev_panel`` is the real one."""

    def locked_panel(prereg_id, frozen_hash, fetch, reader):
        pre, _ = prereg.require_frozen(prereg_id)
        return guard._build(pre, fetch(None, pd.Timestamp(pre.locked_end)), kind="locked",
                            dataset=pre.dataset, start=pre.locked_start, end=pre.locked_end,
                            ppy=pre.ppy, grid=dict(pre.grid), execution=pre.execution)

    def replication_panel(prereg_id, frozen_hash, name, fetch, reader):
        pre, _ = prereg.require_frozen(prereg_id)
        one = {r.name: r for r in pre.replication}[name]
        return guard._build(pre, fetch(None, pd.Timestamp(one.end)), kind="replication",
                            dataset=one.dataset, start=one.start, end=one.end, ppy=one.ppy,
                            grid=dict(one.grid), execution=one.execution,
                            evaluate_from=one.evaluate_from)

    return SimpleNamespace(dev_panel=guard.dev_panel, locked_panel=locked_panel,
                           replication_panel=replication_panel)


def replace_prices(seed: int = 0) -> None:
    """Make every loader give random prices on the real structure."""
    settings = load_settings()
    rng = np.random.default_rng(seed)
    etfs = settings.universes["broad31"].markets
    etf_prices = random_etfs(load.loaders_xasset.load_etf_panel("adj_close", etfs)[etfs], rng)
    marks = settings.benchmarks["futures"]
    futures_markets = [m for name in run_replication.SETS
                       for m in settings.universes[name].markets]
    contracts = {m: random_contracts(load.read_market(m), rng)
                 for m in dict.fromkeys([*futures_markets, marks.base, *marks.sixty_forty,
                                         settings.calendar_market])}
    rates, config = load.tbill_rates(), load.carver_config()

    def etf_panel(field, tickers, start=None, end=None):
        prices = etf_prices[list(tickers)]
        return prices if end is None else prices[prices.index <= pd.Timestamp(end)]

    load.loaders_xasset.load_etf_panel = etf_panel
    load.read_market = contracts.__getitem__
    load.tbill_rates = lambda: rates          # read above: the temporary root has no ext files
    load.carver_config = lambda: config


def use_temporary_roots(folder: Path) -> None:
    """Registry, results and series go to ``folder``; raises if one of them would not."""
    source = registry.research_dir() / "prereg"
    target = folder / "nl" / "docs" / "research" / "next-level" / "prereg"
    target.mkdir(parents=True)
    for name in (f"{stages.CANDIDATE}.md", "frozen.csv"):
        shutil.copy(source / name, target / name)
    os.environ["QUANTDESK_NL_ROOT"] = str(folder / "nl")
    os.environ["QUANTDESK_EXT"] = str(folder / "ext")
    for path in (registry.registry_path(), output.repo_folder(), output.private_folder()):
        if not path.resolve().is_relative_to(folder.resolve()):
            raise RuntimeError(f"a dry run would write to {path}")


def counts(folder: Path, name: str) -> dict:
    """How much one stage wrote: series, days, first and last day. No result is read."""
    daily = pd.read_parquet(folder / f"{name}_daily.parquet", columns=["date", "series"])
    return {"series": int(daily["series"].nunique()), "days": int(daily["date"].nunique()),
            "first": str(daily["date"].min().date()), "last": str(daily["date"].max().date())}


def dry_run(folder: Path) -> dict:
    """Run every runner in ``folder``; the counts."""
    pre, _ = prereg.require_frozen(stages.CANDIDATE)
    replace_prices()
    use_temporary_roots(folder)
    run_locked.guard = run_replication.guard = stand_in_guard()
    who = ["--reader", "dry run", "--hash", pre.sha256]
    run_dev.main()
    report = {"dev": counts(output.private_folder(), "dev")}
    report["dev"]["registry_rows"] = int(len(registry.read()))
    run_locked.main(who)
    report["locked"] = counts(output.private_folder(), "locked")
    for name in run_replication.SETS:
        summary = run_replication.main([*who, "--set", name])
        stage = f"replication_{name}"
        report[stage] = counts(output.private_folder(), stage)
        report[stage]["static_rolls"] = summary["rolls"]["counts"]["static"]
        report[stage]["unlinked_rolls"] = len(summary["unlinked_rolls"])
    report["registry_rows_total"] = int(len(registry.read()))
    report["repo_files"] = sorted(p.name for p in output.repo_folder().iterdir())
    report["private_files"] = sorted(p.name for p in output.private_folder().iterdir())
    if not all(name.endswith(".json") for name in report["repo_files"]):
        raise RuntimeError("something else than JSON statistics went to the results folder")
    return report


def main() -> dict:
    results = output.repo_folder()  # the real one, before the roots are changed
    with tempfile.TemporaryDirectory() as folder:
        report = dry_run(Path(folder))
    report = {"note": "random returns on the real dates and files: nothing here is a result",
              **report}
    results.mkdir(parents=True, exist_ok=True)
    output.write_json(results / "dry_run.json", report)
    print("dry run complete", report)
    return report


if __name__ == "__main__":
    main()
