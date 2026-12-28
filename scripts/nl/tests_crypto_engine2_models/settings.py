"""Settings of the model stage (``config/research/crypto_engine2_models.yaml``), names, folders, and
the hash that ties fits and noise check to code and numbers."""

from __future__ import annotations

import os
import sys
from pathlib import Path

for _k in ("OMP_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ.setdefault(_k, "1")

import pandas as pd  # noqa: E402
import yaml  # noqa: E402

NL = Path(__file__).resolve().parents[1]
ROOT = NL.parents[1]
sys.path[:0] = [p for p in (str(NL), str(NL / "data"), str(ROOT)) if p not in sys.path]
from tests_crypto_engine2 import detect2 as d2  # noqa: E402
from tests_crypto_engine2 import stage2  # noqa: E402

CONFIG = yaml.safe_load((ROOT / "config" / "research" / "crypto_engine2_models.yaml").read_text())
ID, SEED = CONFIG["id"], CONFIG["seed"]
BASE, LockedDates, refuse_locked = stage2.BASE, stage2.LockedDates, stage2.refuse_locked
TRAIN_END = pd.Timestamp(CONFIG["train_end"])
YEARS = tuple(CONFIG["test_years"])
W, P, L, R, E, M, CAL = (CONFIG[k] for k in (
    "windows", "pictures", "labels", "recognition", "events", "models", "calibration"))

# the names a recogniser may say; "pennant" left with the owner's first round
NAMES = tuple(k for k in d2.KINDS if k != "pennant")
NOTHING = len(NAMES)
STAGES = ("nothing", "forming", "only the break is missing", "broken upward", "broken downward")
# read together, because mirror images share their rules (as in stage 2's recognition)
FAMILIES = {k: tuple(v) for k, v in stage2.CONFIG["recognition"]["kinds"].items()}
FAMILY_OF = {n: j for j, v in enumerate(FAMILIES.values()) for n in v}
FAMILY = tuple(FAMILIES)
TWIN = {a: b for k, v in d2.TURNED.items() if k != "pennant" for a, b in ((k, v), (v, k))}
OWN = ("settings", "tracks", "labels", "nets", "recognise", "compare", "owner", "events",
       "models", "judge3", "noise3", "run_models")


def twin(name: str) -> int:
    """Number of the name upside down; a cup or bowl upside down is nothing in this library."""
    return NAMES.index(TWIN[name]) if name in TWIN else NOTHING


def d2_first(name: str) -> float:
    """Points a name gets in the choice among several (never in its quality)."""
    return d2.K["first"].get(name, 0)


def private() -> Path:
    """Weights, tables of cases, charts: the store, never the repository."""
    from quantdesk import store

    return store.root() / "nl_results" / "crypto_engine2" / "models"


def files() -> list[Path]:
    """Own modules and those of stage 2 that are used by import."""
    here = Path(__file__).resolve().parent
    return [here / f"{n}.py" for n in OWN if (here / f"{n}.py").exists()] + stage2.files()


def code_state() -> str:
    from crypto_base import settings as base

    kept = {k: v for k, v in d2.ALL.items() if k != "checklist"}
    return base.code_hash(files(), BASE, CONFIG, stage2.CONFIG, kept, {"rules": d2.RULES})


def label_state() -> str:
    """Hash of what the labels depend on."""
    from crypto_base import settings as base

    own = [Path(__file__).resolve().parent / "labels.py", Path(d2.__file__)]
    kept = {k: v for k, v in L.items() if k in ("stride", "next", "thin")}
    kept["thin"] = {k: v for k, v in kept["thin"].items() if k in ("step", "some")}
    return base.code_hash(own, {"train_end": CONFIG["train_end"], "labels": kept},
                          {"k": d2.K, "rules": d2.RULES})


def fit_state() -> str:
    """Hash of what a recognition network depends on: detector, labels, windows, training."""
    from crypto_base import settings as base

    here = Path(__file__).resolve().parent
    own = [here / f"{n}.py" for n in ("tracks", "labels", "nets", "recognise")]
    kept = {k: CONFIG[k] for k in ("seed", "train_end", "windows", "pictures", "labels")} | {
        k: R[k] for k in ("coins", "keep_away", "held_back", "gap", "heads", "grades", "fit",
                          "nets")}
    return base.code_hash([*own, Path(d2.__file__)], kept, {"k": d2.K, "rules": d2.RULES})


def rule_state() -> str:
    """Hash of what the limits and the simple recognisers depend on, beside the networks."""
    from crypto_base import settings as base

    own = [Path(__file__).resolve().parent / "compare.py"]
    return base.code_hash(own, R, {"fits": fit_state(), "ridge": M["trees"]["ridge"],
                                   "walks": CONFIG["random_charts"]})
