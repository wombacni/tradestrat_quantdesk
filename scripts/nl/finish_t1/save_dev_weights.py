"""Development held weights of both sleeves on disk, for ``multi_premium`` (C15). Runs the frozen
cells on the development panels, compares the net paths with the saved ones (1e-9) and writes
data/store/nl_results/<id>/dev_held.parquet (columns: cell or "average", instrument) and
dev_net.parquet. No statistic and no registry row: the same configurations are registered.

    python scripts/nl/finish_t1/save_dev_weights.py
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "scripts" / "nl"), str(ROOT)]

import pandas as pd  # noqa: E402
from bench import guard, prereg  # noqa: E402
from tests_muni_cef_january import data as muni_data  # noqa: E402
from tests_muni_cef_january import held as muni_held  # noqa: E402
from tests_tsy_eom import data as tsy_data  # noqa: E402
from tests_tsy_eom import held as tsy_held  # noqa: E402

OUT = Path(os.environ["QUANTDESK_STORE"]) / "nl_results"


def save(name: str, got: dict, saved: pd.DataFrame) -> None:
    gap = float((got["net"][saved.columns] - saved).abs().max().max())
    if not got["net"].index.equals(saved.index) or gap > 1e-9:
        raise AssertionError(f"{name}: the net paths differ from the saved ones by {gap}")
    pd.concat({**got["cells"], "average": got["average"]}, axis=1).to_parquet(
        OUT / name / "dev_held.parquet")
    got["net"].to_parquet(OUT / name / "dev_net.parquet")
    print(name, "net paths equal, largest gap", gap, "rows", len(saved))


def main() -> None:
    panel = guard.dev_panel("tsy_eom", tsy_data.etf_fetch())
    saved = pd.read_csv(OUT / "tsy_eom" / "dev_daily.csv", parse_dates=["date"], index_col="date")
    save("tsy_eom", tsy_held.held_weights(panel), saved[["net"]].set_axis(["average"], axis=1))

    pre = prereg.load("muni_cef_january")
    panel = guard.dev_panel(pre.id, muni_data.fetcher(
        muni_data.default_sources(), list(pre.universe), "MUB"))
    table = pd.read_csv(OUT / pre.id / "dev_daily.csv", parse_dates=["date"])
    wide = table.pivot(index="date", columns="path", values="net").rename(
        columns={"grid_average": "average"}).drop(columns=["hedged", "last_session"])
    save(pre.id, muni_held.held_weights(panel), wide)


if __name__ == "__main__":
    main()
