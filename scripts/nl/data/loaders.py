"""One import for all external datasets of the next-level programme.

    sys.path.insert(0, "scripts/nl/data")
    import loaders
    loaders.load_etf_panel("adj_close", ["SPY", "TLT"])

The functions live in ``loaders_<area>.py``; their docstrings state units and from when a value
may be used. ``docs/research/next-level/data/INDEX.md`` says what each dataset is good for.
Areas whose module is not finished yet are listed in ``MISSING`` instead of failing the import.
"""

from __future__ import annotations

import importlib
import inspect
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

AREAS = ("factors", "vol", "xasset", "crypto", "muni_cef", "store_audit", "calendars", "stocks",
         "long", "archive")
MISSING: list[str] = []
__all__: list[str] = []

for _area in AREAS:
    try:
        _mod = importlib.import_module(f"loaders_{_area}")
    except ModuleNotFoundError as err:
        if err.name != f"loaders_{_area}":
            raise
        MISSING.append(_area)
        continue
    for _name, _fn in inspect.getmembers(_mod, inspect.isfunction):
        if _name.startswith("_") or _fn.__module__ != _mod.__name__:
            continue
        if _name in globals():
            raise ImportError(f"loader name {_name} is defined in two areas")
        globals()[_name] = _fn
        __all__.append(_name)
