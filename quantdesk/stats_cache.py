"""Remember finished bootstrap intervals between two site builds.

The interval of a Sharpe ratio is the slow part of a build: thousands of resamples for each of some
90 research records, although a record hardly ever changes. The result depends only on the numbers
that go in and the settings, so it is kept under a fingerprint of exactly these. A changed return,
setting or version of the method gives another fingerprint and is computed anew: a remembered value
can be missing, never outdated.

Off unless ``use(path)`` was called (quantdesk/pipeline.py), so research runs and tests always
compute. The file holds fingerprints and finished statistics, no returns and no prices: it may lie
in the Actions cache of a public repository. ``save()`` keeps what this build has used and drops
the rest, so the file does not grow.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np

METHOD = "sharpe_ci/1"  # raise it when validation.sharpe_ci computes anything differently
_state: dict = {"path": None, "old": {}, "used": {}, "hits": 0}


def use(path: Path | str) -> None:
    """Read the file, if there is a readable one, and remember from now on."""
    p = Path(path)
    try:
        doc = json.loads(p.read_text())
        old = doc["values"] if doc.get("method") == METHOD else {}
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        old = {}
    _state.update(path=p, old=old, used={}, hits=0)


def stop() -> None:
    _state.update(path=None, old={}, used={}, hits=0)


def remembered(x: np.ndarray, settings: tuple, compute) -> dict:
    """The result for ``x`` under ``settings``: from the last build, else from ``compute()``."""
    if _state["path"] is None:
        return compute()
    data = np.ascontiguousarray(x, dtype="<f8")
    key = hashlib.sha256(
        f"{METHOD}|{np.__version__}|{data.size}|{settings!r}|".encode() + data.tobytes()
    ).hexdigest()[:40]
    if key not in _state["used"]:
        hit = _state["old"].get(key)
        _state["hits"] += hit is not None
        _state["used"][key] = compute() if hit is None else hit
    return dict(_state["used"][key])


def save() -> tuple[int, int]:
    """Write what this build used; returns (taken from the last build, all)."""
    p, used = _state["path"], _state["used"]
    if p is None:
        return 0, 0
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps({"method": METHOD, "values": used}, separators=(",", ":")))
    tmp.replace(p)
    return _state["hits"], len(used)
