"""The read, rebuilt: what is taken as given (the forecast file and the joined tables), and nothing
else."""

import hashlib
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[5]
SCRATCH = Path(os.environ["CK_SCRATCH"])
MODELS = ROOT / "scripts" / "research" / "center" / "models"
sys.path.append(str(MODELS / "week_rank_v2"))
sys.path.append(str(MODELS / "week_rank"))
import v2_settings  # noqa: E402,F401  (adds the other paths)
import v2_tables  # noqa: E402

READ = (
    Path(os.environ["QUANTDESK_STORE"]) / "nl_results" / "center" / "ml_coin_week_rank_v2" / "read"
)
HASH = "6cf3ecf79a20c2348d024321e7e17f18f68418d7454165c39c6475844391c47a"
FIRST_DECISION, LAST_DECISION = pd.Timestamp("2025-01-01 00:00"), pd.Timestamp("2026-11-30 20:00")
RUN_UP = pd.Timestamp("2024-01-01")


def joined():
    return v2_tables.load(READ / "tables", RUN_UP)


def forecast_file():
    got = hashlib.sha256((READ / "forecasts.npz").read_bytes()).hexdigest()
    assert got == HASH, got
    f = np.load(READ / "forecasts.npz")
    times, names = pd.DatetimeIndex(f["times"]), [str(x) for x in f["names"]]
    z = {}
    for model in ("M0", "M1", "M2"):
        x = np.full((len(times), len(names)), np.nan, dtype=np.float32)
        v = f[model]
        x[f["m"], f["i"]] = v if v.ndim == 1 else v[:, 2]
        z[model] = x
    return times, names, z, f[model].ndim
