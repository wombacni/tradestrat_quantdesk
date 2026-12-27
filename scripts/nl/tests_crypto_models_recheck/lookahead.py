"""Recheck of crypto_models, step 3: does anything known at a decision use later data?

The run's own table of features, its raw bars for the network and its marks of what a fit may see
are built twice from the real tables: once as they are, once with every price, volume, trade count,
spread, funding rate, open interest and ratio after 1 June 2023, 00:00 UTC replaced by noise (hourly
and 5-minute bars). Everything up to that moment has to be the same in both. Then ridge and trees
for June 2023 are fitted on the noisy tables and must give the stored forecasts of 00:00 UTC.

    python scripts/nl/tests_crypto_models_recheck/lookahead.py
"""

from __future__ import annotations

import gc
import os
import sys
from pathlib import Path

for _k in ("OMP_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ.setdefault(_k, "4")
ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "scripts" / "nl"), str(ROOT)]

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import torch  # noqa: E402
from crypto_base import tables  # noqa: E402
from tests_crypto_models import features as ft  # noqa: E402
from tests_crypto_models import models as md  # noqa: E402
from tests_crypto_models import walk as wk  # noqa: E402
from tests_crypto_models.settings import CONFIG, HOURS  # noqa: E402

CUT = pd.Timestamp("2023-06-01")
SHELF = Path(os.environ["QUANTDESK_STORE"]).joinpath(
    "nl_results/crypto_models/run/fits/a6a8ae4c58_4284c263")


def noisy(x: np.ndarray, first: int, rng) -> np.ndarray:
    """Rows from ``first`` on: values of the same column scaled at random, a tenth of them gone."""
    out = np.array(x)
    part = out[first:]
    part *= np.exp(rng.normal(0, 1, part.shape)).astype(part.dtype)
    part[rng.random(part.shape) < 0.1] = np.nan if np.isnan(x[:first]).any() else 0
    return out


class NoisyFine:
    """The 5-minute source with noise from one row on."""

    def __init__(self, real, first: int):
        self.real, self.first = real, first

    def __getattr__(self, name):
        return getattr(self.real, name)

    def load(self, a: int, b: int) -> dict:
        out = {k: np.array(v) for k, v in self.real.load(a, b).items()}
        if b > self.first:
            s = max(self.first - a, 0)
            for v in out.values():
                if v.ndim and len(v) == b - a and v.dtype.kind == "f":
                    v[s:] = np.random.default_rng(a).random(v[s:].shape) * 1000
        return out


def spoil(w) -> None:
    rng = np.random.default_rng(1)
    for b in w.markets():
        first = int(b.times.searchsorted(CUT, side="right"))
        for k in ("open", "high", "low", "close", "quote", "buy", "trades", "hs", "funding"):
            x = getattr(b, k)
            if x is not None:
                setattr(b, k, noisy(x, first, rng))
        for k in b.more:
            b.more[k] = noisy(b.more[k], first, rng)
        b._cache.clear()
    w.fine_spot = NoisyFine(w.fine_spot, int(w.spot.times.searchsorted(CUT, side="right")) * 12)
    w.universe = {}


def cutout(w) -> dict:
    """What is known up to the cut: rows, inputs, what the fit for June may see, raw bars."""
    g = ft.make_grid(w)
    t = ft.build(g)
    n = int((g.times <= CUT).sum())
    keep = t.m < n
    window = wk.Window(g, t)
    first = int(g.rows[n - 1])                               # the decision of 1 June, 00:00
    seen = window.seen(first)
    out = {"m": t.m[keep], "i": t.i[keep], "x": t.x[keep], "vol": g.vol[t.m[keep], t.i[keep]],
           "seen": seen[keep], "seen_later": np.array([seen[~keep].sum()])}
    y = np.column_stack([t.y[h] for h in HOURS])
    out["y_seen"] = np.where(seen, y, np.nan)[keep]
    out["y_unseen"] = np.where(seen, np.nan, y)[keep]
    for name, daily in (("hour_bars", False), ("day_bars", True)):
        b = w.days_of(g.b) if daily else g.b
        at = np.arange(len(b.times)) * 24 + 23 if daily else np.arange(len(b.times))
        out[name] = md._bar_channels(g, b, at, daily)[: int((b.times <= CUT).sum())][-3000:]
    return out


def compare(a: dict, b: dict) -> None:
    for k in a:
        if a[k].shape != b[k].shape:
            print(k, "SHAPES DIFFER", a[k].shape, b[k].shape)
            continue
        same = (a[k] == b[k]) | ((a[k] != a[k]) & (b[k] != b[k]))
        print(f"{k}: {a[k].size:,} values compared, {int((~same).sum()):,} different", flush=True)


def refit(c: dict) -> None:
    """Ridge and trees of June 2023 on the noisy tables, against the stored forecasts."""
    now = c["m"] == c["m"].max()
    rows = c["seen"]
    for model in ("M0", "M1"):
        for h, k in ((4, 0), (24, 1), (168, 2)):
            own = np.flatnonzero(rows[:, k])
            x, y = c["x"][own], c["y_seen"][own, k]
            path = next(p for p in SHELF.glob(f"fit_{model}_{h}_*.pt")
                        if int(p.stem.split("_")[3]) == c["row"])
            got = torch.load(path, weights_only=True)
            fit = md.fit_ridge(x, y, got["setting"]["penalty"]) if model == "M0" else md.fit_trees(
                x, y, got["setting"])
            z, old = fit(c["x"][now]).astype(np.float32), got["z"].numpy()[: int(now.sum())]
            print(f"{model} {h}h: fitted on {len(own):,} rows (stored: {got['n']:,}), "
                  f"{int(now.sum())} forecasts of 1 June 2023, largest difference "
                  f"{np.abs(z - old).max():.2e} (size of a forecast {np.abs(old).mean():.2e})",
                  flush=True)


def main() -> None:
    np.seterr(all="ignore")
    w = tables.load(CONFIG["walk"]["end"])
    row = int(w.spot.times.searchsorted(CUT))
    a = cutout(w)
    # own columns of step 1 against the run's table: a check of what the columns are
    print("inputs built; now with noise", flush=True)
    spoil(w)
    gc.collect()
    b = cutout(w)
    compare(a, b)
    b["row"] = row
    refit(b)


if __name__ == "__main__":
    main()
