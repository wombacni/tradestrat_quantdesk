"""Settings of stage 2 (``config/research/crypto_engine2_stage2.yaml``), its ten tests, and the hash
that ties a noise check to code and settings."""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import yaml

NL = Path(__file__).resolve().parents[1]
ROOT = NL.parents[1]
sys.path[:0] = [p for p in (str(NL), str(NL / "data"), str(ROOT)) if p not in sys.path]
from crypto_base import settings as base  # noqa: E402

from tests_crypto_engine2 import detect2 as d2  # noqa: E402

CONFIG = yaml.safe_load((ROOT / "config" / "research" / "crypto_engine2_stage2.yaml").read_text())
BASE, ID = base.CONFIG, CONFIG["id"]
LockedDates, refuse_locked = base.LockedDates, base.refuse_locked
CAL = CONFIG["calibration"]
FAMILY = {n: f for f, names in CONFIG["families"].items() for n in names}
FOUR = tuple(CONFIG["continuation"])
FORECAST, MONEY = (tuple(CONFIG["tests"][k]) for k in ("forecast", "money"))
TESTS = (*FORECAST, *MONEY)
WORDS = {
    "D1": "after a strong, loud impulse a continuation pattern goes on in its direction",
    "D2": "the same after a fall alone (the owner's example)",
    "D3": "the same for symmetrical triangles, after a rise or a fall",
    "D4": "symmetrical triangles after a fall (his model case)",
    "Z": "strong zones turn the price more often than levels at random places",
    "P": "buyers' pressure in the pattern goes with the upward side",
    "M1": "bought at an upward break of a continuation pattern after a strong, loud rise",
    "M2": "bought at an upward break of a pattern the books expect upward, gauge above zero",
    "M3": "coins with a continuation pattern after a strong, loud fall left out for 20 bars",
    "M4": "bought at the touch of a strong zone from above"}
# modules this plan runs; the page for the marks and the audit's sampling are not among them
OWN = ("detect2", "context", "direction", "made_up", "coins", "stage2", "panel", "markets",
       "seeing", "fast", "judge2", "round2", "books2", "noise2", "run_engine2",
       "audit/data", "audit/after")
MAP = ("books", "middle_long", "settings", "trend", "measure")


def files() -> list[Path]:
    here = Path(__file__).resolve().parent
    out = [here / f"{n}.py" for n in OWN] + [here / "mark" / "marks_report.py"]
    return base.own_files() + out + [NL / "tests_crypto_map" / f"{n}.py" for n in MAP]


def code_state() -> str:
    """Hash of the code, the numbers of this plan, of the detector and context, and the base's."""
    from tests_crypto_map.settings import CONFIG as THE_MAP

    kept = {k: v for k, v in d2.ALL.items() if k != "checklist"}
    return base.code_hash(files(), BASE, CONFIG, kept, {"rules": d2.RULES},
                          {k: THE_MAP[k] for k in ("verdict", "owner", "event_books")})


def definitions() -> str:
    """Hash of what the owner's charts were drawn with: detector and context, code and numbers."""
    h = hashlib.sha256()
    for n in ("detect2", "context"):
        h.update((Path(__file__).resolve().parent / f"{n}.py").read_bytes())
    h.update(json.dumps([d2.K, d2.ALL["context"]], sort_keys=True).encode())
    return h.hexdigest()[:16]
