"""Skeptic, models-r12: tries to get closed quarters through the door, on an invented table."""

from __future__ import annotations

import sys
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

sys.path[:0] = [str(Path(__file__).resolve().parents[1])]
import r12_door as door  # noqa: E402
import r12_halves as halves  # noqa: E402

t = pd.date_range("2020-01-01 01:00", "2025-01-01", freq="h")
rng = np.random.default_rng(3)
level = np.exp(np.cumsum(rng.normal(0, 0.01, len(t))))[None]
door._raw = lambda market, field: (level, t)
door.coins = lambda market: pd.DataFrame({"name": ["INVENTED"]})
d = Path(tempfile.mkdtemp())
door.HALVES = d / "h.yaml"
door.HALVES.write_text(yaml.safe_dump(halves.draw("0" * 40)))

x = door.hours("um", "close").INVENTED
q = (x.index - pd.Timedelta(seconds=1)).to_period("Q")
print("learning:", [str(k) for k in door.learning()])
full = pd.Series(level[0], t)
hit = 0
ends = x.groupby(q).agg(["first", "last"])
for a, b in zip(ends.index[:-1], ends.index[1:], strict=True):
    if b.ordinal - a.ordinal > 1:
        got = ends["first"][b] / ends["last"][a] - 1
        true = full[b.start_time + door.HOUR] / full[(a + 1).start_time] - 1
        hit += 1
        print(f"closed {a + 1} to {b - 1}: read through the door {got:+.4f}, truth {true:+.4f}")
print(f"biggest hour seen by pct_change: {x.pct_change().abs().max():.2f} (true: about 0.04)")
print("a 30-day mean at the start of a learning quarter takes in the last learning quarter:",
      (x.rolling(720).mean().index[719:] - x.index[:-719]).max())

door.learning.cache_clear()
h = halves.draw("0" * 40)
h["quarters_learning"] = h["quarters_learning"] + h["quarters_left_alone"]
door.HALVES.write_text(yaml.safe_dump(h))
print("file edited by hand to all sixteen quarters: door opens", len(door.learning()))

halves.OUT = d / "other.yaml"
halves.OUT.write_text(yaml.safe_dump(halves.draw("f" * 40)))
print("seed that is no commit accepted by draw():", halves.draw("f" * 40)["seed"][:6])
