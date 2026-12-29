"""The door to the frozen research code. The depot computes eligibility, inputs, forecasts, scores,
fifths and stakes with the functions the rule was read with; nothing of them is copied here.

``check`` compares them with the sums in ``config/coin_rank_frozen.json``: a rule that is being
watched may not change behind. ``unlocked`` moves the date lock of the development code in memory,
as the read did (plan, section 5).
"""

from __future__ import annotations

import contextlib
import hashlib
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
MODELS = ROOT / "scripts" / "research" / "center" / "models"
SUMS = ROOT / "config" / "coin_rank_frozen.json"
for _p in (MODELS / "week_rank_v2", MODELS / "week_rank", MODELS / "week_rank_states"):
    if str(_p) not in sys.path:
        sys.path.append(str(_p))

import states  # noqa: E402, F401
import v2_engine as ve  # noqa: E402, F401
import v2_raw as raw  # noqa: E402, F401
import v2_settings as v2  # noqa: E402, F401
import v2_tables as vt  # noqa: E402, F401
import wr_engine as we  # noqa: E402, F401
import wr_inputs as wi  # noqa: E402, F401
from crypto_base import costs, tables, world  # noqa: E402, F401
from crypto_base import readings as rd  # noqa: E402
from tests_crypto_models import evaluate as ev  # noqa: E402, F401
from tests_crypto_models import features as ft  # noqa: E402, F401

ca = tables.ca
CODE = ("scripts/data/crypto_archive.py", "scripts/nl/bench/stats.py",
        *(f"scripts/nl/crypto_base/{n}.py" for n in (
            "costs", "levels", "readings", "settings", "stats", "tables", "world")),
        "scripts/nl/tests_chart_patterns/models.py", "scripts/nl/tests_crypto_map/geometry.py",
        "scripts/nl/tests_crypto_map/settings.py",
        *(f"scripts/nl/tests_crypto_models/{n}.py" for n in (
            "evaluate", "features", "models", "settings")),
        *(f"scripts/research/center/models/week_rank/wr_{n}.py" for n in (
            "engine", "inputs", "settings")),
        *(f"scripts/research/center/models/week_rank_v2/v2_{n}.py" for n in (
            "engine", "raw", "settings", "tables")),
        "scripts/research/center/models/week_rank_states/states.py",
        "scripts/research/center/models/week_rank_states/inputs.json",
        *(f"config/research/{n}.yaml" for n in (
            "crypto_base", "crypto_map", "crypto_models", "ml_coin_week_rank",
            "ml_coin_week_rank_v2")))


def sums() -> dict[str, str]:
    return {f: hashlib.sha256((ROOT / f).read_bytes()).hexdigest() for f in CODE}


def check() -> None:
    old, now = json.loads(SUMS.read_text()), sums()
    changed = sorted(f for f in {*old, *now} if old.get(f) != now.get(f))
    if changed:
        raise SystemExit(f"the frozen rule has changed: {changed}. Nothing was written.")


@contextlib.contextmanager
def unlocked(limit: pd.Timestamp):
    keep, rd.LOCKED_FROM = rd.LOCKED_FROM, pd.Timestamp(limit)
    try:
        yield
    finally:
        rd.LOCKED_FROM = keep


@contextlib.contextmanager
def instead(module, name: str, value):
    """``module.name`` is ``value`` while this lasts."""
    keep = getattr(module, name)
    setattr(module, name, value)
    try:
        yield
    finally:
        setattr(module, name, keep)


def rules():
    """The rules of the form ``stakes``. They are the engine's own defaults; the settings of the
    plan must say the same (``tests/test_coin_rank.py`` compares them with the read's)."""
    c, r = v2.config(), ve.Rules()
    s, p = c["stake"], c["first"]
    if (r.parts, r.backing, r.maintenance, r.netting, r.hold, r.wait, r.fee, r.no_spread,
            r.end_times) != (s["parts_a_side"], s["backing"], s["maintenance"], s["netting"],
                             24 * p["hold_days"], 1 + p["fill_after_hours"], p["fee_bp"] / 1e4,
                             p["half_spread_missing_bp"] / 1e4, p["end_cost_times"]):
        raise SystemExit("the settings of the plan are not the rules of the engine")
    return r
