"""Gate of xs_premia: one registered read before anything else (prereg/xs_premia.md, C4.9).

``VAL^AA`` and ``MOM^AA`` of AQR's monthly "value and momentum everywhere" factors, half each,
2013-01 to 2018-12, long-short returns as published (gross, no T-bill subtracted):
mean / sample sd x sqrt(12). Strictly below 0.2 the candidate stops (Tier C). No criterion of the
bar takes this number as evidence.

It runs once: a second call is refused, because the registry has the row of the first.
The AQR files are for private research: no return series is written, only summary statistics.

    export QUANTDESK_STORE=.../data/store
    .venv/bin/python scripts/nl/tests_xs_premia/gate.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
for _p in (ROOT / "scripts" / "nl" / "data", ROOT / "scripts" / "nl", ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from bench import engine, guard, registry, series, stats  # noqa: E402
from common import dataset_dir  # noqa: E402

from quantdesk.validation import json_safe  # noqa: E402

CANDIDATE = "xs_premia"
SIDE_READ = "aqr_gate"
TEAM = "T4"
HYPOTHESIS = "gate"
TABLE = "value_and_momentum_everywhere_factors_monthly__vme_factors"
WEIGHTS = {"VAL^AA": 0.5, "MOM^AA": 0.5}
THRESHOLD = 0.2
MONTHS = pd.date_range("2013-01-31", "2018-12-31", freq="ME")
N_BOOT, SEED = 2000, 0
NOTE = "gate: gross, AQR published factors, no evidence for any criterion"


def data_file() -> Path:
    return dataset_dir("aqr") / "clean" / f"{TABLE}.parquet"


def fetch(start, end) -> dict:
    """The two factors with all history up to ``end``. The cut comes first: later months are
    filtered out while the file is read, and cut once more before anything looks at a value.
    The T-bill return is 0 (long-short returns, none is subtracted). ``run_series`` takes only
    the dates from ``prices``, so they are placeholders: no level is built from AQR returns."""
    end = pd.Timestamp(end)
    long = pd.read_parquet(data_file(), filters=[("date", "<=", end),
                                                 ("series", "in", list(WEIGHTS))])
    long = long[long.index <= end]
    parts = long.pivot(columns="series", values="value")[list(WEIGHTS)]
    parts.columns.name = None
    prices = pd.DataFrame(1.0, index=parts.index, columns=list(WEIGHTS))
    return {"prices": prices, "rf": pd.Series(0.0, index=parts.index), "extra": {"parts": parts}}


def window(panel) -> pd.DataFrame:
    """The two factors on exactly the 72 months of the gate (the panel also holds the warm-up
    history). A missing month or value raises."""
    first, last = engine.eval_window(panel.prices.index, panel.eval_start, panel.eval_end)
    days = panel.prices.index[first : last + 1]
    if len(days) != len(MONTHS) or not (days == MONTHS).all():
        raise ValueError(f"the window must be the {len(MONTHS)} months 2013-01 to 2018-12, got "
                         f"{len(days)} from {days[0].date()} to {days[-1].date()}")
    parts = panel.extra["parts"].loc[days, list(WEIGHTS)]
    if not np.isfinite(parts.to_numpy(dtype=float)).all():
        raise ValueError("a factor value is missing inside the window")
    return parts


def passed(sharpe: float) -> bool:
    """Strictly below the threshold stops the candidate."""
    return not sharpe < THRESHOLD


def describe(x: pd.Series, ppy: int) -> dict:
    return {"sharpe": stats.sharpe(x, ppy=ppy)["sharpe"], "mean_monthly": float(x.mean()),
            "sd_monthly": float(x.std(ddof=1))}


def run() -> dict:
    """The registered read: one registry row, ``results/xs_premia/gate.json``, the record."""
    out = registry.research_dir() / "results" / CANDIDATE / "gate.json"
    seen = registry.read()
    if out.exists() or ((seen["candidate"] == CANDIDATE)
                        & (seen["hypothesis_id"] == HYPOTHESIS)).any():
        raise RuntimeError("the gate of xs_premia has been read: it is read once")
    out.parent.mkdir(parents=True, exist_ok=True)

    panel = guard.side_panel(CANDIDATE, SIDE_READ, fetch)
    parts = window(panel)
    gate = sum(weight * parts[name] for name, weight in WEIGHTS.items())
    alone = {name: describe(parts[name], panel.ppy) for name in WEIGHTS}
    interval = stats.bootstrap_sharpe(gate, n_boot=N_BOOT, seed=SEED, ppy=panel.ppy)

    info = engine.RunInfo(team=TEAM, candidate=CANDIDATE, hypothesis_id=HYPOTHESIS,
                          purpose="robustness", params=dict(WEIGHTS))
    note = NOTE + "; parts alone, description only: " + ", ".join(
        f"{name} {one['sharpe']:.3f}" for name, one in alone.items())
    result = series.run_series(panel, gate, info=info, lag=0, cash="zero", basis="excess",
                               note=note)
    x = result.daily["excess"]
    total = describe(x, panel.ppy)
    seen = registry.read()
    row = seen[(seen["candidate"] == CANDIDATE) & (seen["hypothesis_id"] == HYPOTHESIS)]

    record = {
        "candidate": CANDIDATE, "read": SIDE_READ, "note": NOTE,
        "dataset": panel.dataset, "table": TABLE, "weights": WEIGHTS,
        "returns": "long-short as published, gross of costs, no T-bill subtracted (rf = 0), lag 0",
        "months": len(x),
        "first_month": f"{x.index[0]:%Y-%m}", "last_month": f"{x.index[-1]:%Y-%m}",
        **total,
        "interval": {k: interval[k] for k in
                     ("lo", "hi", "ci", "se", "p_le_zero", "block", "n_boot", "seed")},
        "threshold": THRESHOLD, "passed": passed(total["sharpe"]),
        "parts": alone,
        "registry_row": row.drop(columns=["invalid"]).to_dict(orient="records")[-1],
    }
    record = json_safe(record)
    out.write_text(json.dumps(record, indent=2, allow_nan=False) + "\n")
    return record


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
