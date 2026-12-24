"""The parents' own code, called unchanged. Where a parent's loader cannot take a panel, the wrap is
here and nowhere else:

* ``mom_rot_*``: ``research_momentum_rotation.Data.__init__`` reads the store itself. ``PanelData``
  replaces that one method and fills the same attributes from the bench panel; score, parameters
  and orders come from ``scripts/corrections/rotation.py`` (``LagRunner``, the code of the 22 Dec
  records) and ``momentum_rotation.rotation_weights``. The old code dates an order on its fill day;
  the engine wants the session before (it fills at lag 1), so the rows move one session up.
* ``mom_div``: none. ``stockpanel.fetch`` returns the dict the names are added to;
  ``mom_signal.mom_weights`` and ``books.ew_weights`` take a panel.
* ``ndx_leaders``: none. ``data.fetch_ndx`` returns the dict; ``report.run_forms`` takes a panel.
"""

from __future__ import annotations

import contextlib
import importlib.util
import subprocess
import sys
import tempfile
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd

from quantdesk import refdata, store

ROOT = Path(__file__).resolve().parents[3]


@lru_cache(maxsize=1)
def rotation():
    """``scripts/corrections/rotation.py`` as a module (its ``RM`` is the research script)."""
    if "wave1_rotation" not in sys.modules:
        spec = importlib.util.spec_from_file_location(
            "wave1_rotation", ROOT / "scripts" / "corrections" / "rotation.py")
        module = importlib.util.module_from_spec(spec)
        sys.modules["wave1_rotation"] = module
        spec.loader.exec_module(module)
    return sys.modules["wave1_rotation"]


# --------------------------------------------------------------------------- mom_rot_*
@lru_cache(maxsize=4)
def rotation_rule(parent: str) -> tuple[dict, dict, dict]:
    """``(config, strategy entry, frozen parameters)``, all from the parent's files."""
    code = rotation()
    cfg = code.load_config()
    return cfg, cfg["strategies"][parent], code.old_record(parent)["frozen"]


def panel_data(panel, spec: dict, benchmark: str):
    """A ``research_momentum_rotation.Data`` whose tables come from a bench panel."""
    base = rotation().RM.Data

    class PanelData(base):
        def __init__(self):
            flags = panel.extra["member"]
            bench = panel.prices[benchmark]
            self.index, self.spec = panel.prices.index, spec
            self.start = pd.Timestamp(spec["start"])
            self.close = panel.prices[list(flags.columns)]
            self.member = flags.astype(float).gt(0.5)
            self.rets = self.close.pct_change(fill_method=None)
            self.rf, self.market, self.trend_bench = panel.rf, bench, bench
            self._scores = {}

    return PanelData()


def rotation_weights(panel, parent: str, benchmark: str | None = None) -> pd.DataFrame:
    """The frozen book's orders for the engine at lag 1 (a row is dated the day before its fill)."""
    cfg, spec, frozen = rotation_rule(parent)
    data = panel_data(panel, spec, benchmark or spec["benchmark"])
    targets = rotation().LagRunner(data, cfg, 1).rotation(frozen).targets.dropna(how="all")
    at = data.index.get_indexer(targets.index)
    targets = targets[at > 0].set_axis(data.index[at[at > 0] - 1])
    targets.index.name = data.index.name
    return targets.reindex(columns=panel.prices.columns, fill_value=0.0)


def rotation_dict(parent: str, end) -> dict:
    """The parent's own loader (``RM.Data``), as a dict for the guard."""
    cfg, spec, _ = rotation_rule(parent)
    data = rotation().RM.Data(spec, cfg, end)
    name = spec["benchmark"]
    prices = data.close[data.member.columns].copy()
    prices[name] = data.bench_close[name]
    prices.index.name = data.rf.index.name = "date"
    member = data.member.rename_axis("date")
    return {"prices": prices, "rf": data.rf.rename("rf"),
            "extra": {"member": member}}


@contextlib.contextmanager
def corrections_of(commit: str):
    """Read the store with the price corrections and the ticker map of ``commit``."""
    old = store.PRICE_CORRECTIONS_PATH, refdata.TICKER_CHANGES_PATH
    with tempfile.TemporaryDirectory() as tmp:
        for name in ("price_corrections.yaml", "ticker_changes.yaml"):
            (Path(tmp) / name).write_text(subprocess.check_output(
                ["git", "show", f"{commit}:config/{name}"], cwd=ROOT, text=True))
        store.PRICE_CORRECTIONS_PATH = Path(tmp) / "price_corrections.yaml"
        refdata.TICKER_CHANGES_PATH = Path(tmp) / "ticker_changes.yaml"
        try:
            yield
        finally:
            store.PRICE_CORRECTIONS_PATH, refdata.TICKER_CHANGES_PATH = old


def rotation_record(parent: str, end, commit: str) -> tuple[pd.DataFrame, dict]:
    """Path A of the rotation books: the frozen settings through the OLD simulator with the
    corrections of the record. The published file holds these settings from the holdout start only
    (before it: yearly re-chosen settings), so that part is compared day by day."""
    cfg, spec, frozen = rotation_rule(parent)
    with corrections_of(commit):
        data = rotation().RM.Data(spec, cfg, end)
        run = rotation().LagRunner(data, cfg, 1)
        sim = run.sim(frozen)
        net = run.net(frozen)
    daily = pd.DataFrame({"net": net, "rf": data.rf.reindex(net.index),
                          "turnover": sim["turnover"], "exposure": sim["exposure"]})
    daily["excess"] = daily["net"] - daily["rf"]
    path = ROOT / "history" / "snapshots" / "local-2026-12-22" / parent / "returns.csv"
    published = pd.read_csv(path, parse_dates=["date"], index_col="date")
    published = published.loc[published["holdout"] == 1, "ret"]
    gap = (daily["net"].reindex(published.index) - published).abs()
    return daily, {"days_compared": int(len(gap)), "largest_gap_a_day": float(gap.max()),
                   "days_without_match": int(gap.isna().sum())}


# --------------------------------------------------------------------------- pieces of the parents
def pieces_as_resolved(raw: pd.DataFrame) -> pd.DataFrame:
    """How the rotation books map a label to a store file: ticker changes, nothing else."""
    m = refdata.apply_ticker_changes(raw.rename(columns={"label": "ticker"}))
    return m.rename(columns={"orig": "label", "ticker": "file"})[["label", "file", "start", "end"]]


def saved_daily(kind: str) -> pd.DataFrame:
    """Path A of the two bench tests: their saved daily paths, development and locked joined."""
    base = store.root() / "nl_results"
    if kind == "mom_div":
        parts = [pd.read_parquet(base / "mom_div" / p / "daily" / "grid_average.parquet")
                 for p in ("dev", "locked")]
    else:
        parts = [pd.read_parquet(base / "ndx_leaders" / f"{p}_board_daily.parquet")["average"]
                 for p in ("dev", "locked")]
    out = pd.concat(parts)
    if not (out.index.is_monotonic_increasing and out.index.is_unique):
        raise ValueError(f"{kind}: the saved periods overlap")
    return out


def held_names(held: pd.DataFrame, columns) -> dict:
    """Which of ``columns`` were ever held, in how many spells and for what share of the book."""
    own = held[[c for c in columns if c in held.columns]].to_numpy() > 1e-12
    before = np.vstack([np.zeros((1, own.shape[1]), bool), own[:-1]])
    weight = held[[c for c in columns if c in held.columns]].sum(axis=1)
    return {"names": int(own.any(axis=0).sum()), "spells": int((own & ~before).sum()),
            "share_of_name_days": float(own.sum() / max(1, (held.to_numpy() > 1e-12).sum())),
            "mean_weight": float(weight.mean())}

