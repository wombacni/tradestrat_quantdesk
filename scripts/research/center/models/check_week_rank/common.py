"""Paths and imports of the checker's recomputation of ml_coin_week_rank (step 1). Development years only."""

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[5]
for p in ("scripts/nl", "scripts/nl/data", "scripts", "src", "scripts/research/neutral"):
    sys.path.append(str(ROOT / p))

STORE = Path(os.environ["QUANTDESK_STORE"])
DEV = STORE / "nl_results/crypto_base/dev"
FC = STORE / "nl_results/crypto_models/run/forecasts.npz"
SCRATCH = Path(os.environ.get("CHECK_SCRATCH",
                              "/private/tmp/claude-501/s/348917095205/scratchpad/ml_check_r02"))
PY = sys.executable

HOLES = (("2022-02-26 01:00", 72), ("2022-04-01 01:00", 48))
HOURS = (0, 4, 8, 12, 16, 20)
BETA_SEED = 20261228
