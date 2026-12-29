# ruff: noqa: E501
"""Plan `cr_new_perp_short`, dry run: the whole way of step 1 on the tables of 2021 to 2024 with every price replaced by a made-up one.

Real stay: which hours and bars have a trade, dollars, spreads, funding stamps, books, names. Made up: every 5-minute and hourly price (a seeded walk for each contract, with the scatter
of its own hourly returns and no mean) and its funding: less the contract's mean, dealt anew over its stamps, every payment with a random sign. So no figure below says anything about the rule. Files go to a folder outside store and repository.
"""

from __future__ import annotations

import os
from pathlib import Path

import build
import numpy as np
import report
from cases import ROOT, Market, period, store

HEAD = "MADE-UP PRICES. Dry run of the program: every price is a seeded random walk, the funding has a random sign. NOTHING BELOW IS A RESULT.\n\n"
SEED = 20261229
SCATTER = (5e-4, 0.05)                                                                         # least and most of an hour


def made_up_prices(M: Market, seed: int = SEED) -> Market:
    """The same market with other prices. 5-minute bars, hourly closes and hourly highs fit together as in the real files."""
    X = {k: np.full((M.T, M.N), np.nan) for k in ("close", "high")} | {"quote": M.quote, "funding": np.zeros((M.T, M.N)), "stamp": M.stamp}
    windows = {}
    for i in range(M.N):
        rng = np.random.default_rng((seed, i))
        on = M.rows(i)
        z = np.diff(np.log(M.close[on, i]))
        s = float(np.clip(np.std(z) if len(z) > 1 else 0.01, *SCATTER)) / 12**0.5
        walk = np.exp(np.cumsum(rng.standard_normal(12 * M.T) * s - s * s / 2))
        top = np.maximum(walk, np.r_[1.0, walk[:-1]]) * np.exp(np.abs(rng.standard_normal(12 * M.T)) * s * 0.5)
        x, y = walk.reshape(M.T, 12).copy(), top.reshape(M.T, 12).copy()
        windows[i] = []
        for a, c, _, g in M.windows.get(i, ()):                                                # a bar without a trade stays one, also inside its hour
            b, silent = a + len(c), ~np.isfinite(c)
            windows[i].append((a, np.where(silent, np.nan, walk[a:b]), np.where(silent, np.nan, top[a:b]), g))
            x.reshape(-1)[a:b][silent], y.reshape(-1)[a:b][silent] = np.nan, np.nan
        some = np.isfinite(x)
        last = np.where(some.any(axis=1), 11 - some[:, ::-1].argmax(axis=1), 11)
        close = np.where(some.any(axis=1), x[np.arange(M.T), last], walk[11::12])
        high = np.maximum(np.where(np.isfinite(y), y, -np.inf).max(axis=1), close)
        X["close"][on, i], X["high"][on, i] = close[on], high[on]
        at = np.flatnonzero(M.stamp[:, i])
        f = M.funding[at, i]
        X["funding"][at, i] = rng.permutation(f - f.mean() if len(f) else f) * rng.choice([-1.0, 1.0], len(at))
    out = build.market(M.t0, M.names, X, windows, real="")
    out.names = M.names
    return out


def outside(folder: Path) -> Path:
    folder = folder.resolve()
    for no in (store().resolve(), ROOT.resolve()):
        if folder == no or no in folder.parents:
            raise SystemExit(f"{folder} lies in the store or the repository: a dry run writes to scratch only")
    return folder


def main(folder: str) -> None:
    where = outside(Path(folder))
    M = made_up_prices(build.read_tables("dev"))
    before = os.environ.get("QUANTDESK_NL_ROOT")
    os.environ["QUANTDESK_NL_ROOT"] = str(where)                                               # the register of this folder, never registry.csv of the project
    try:
        report.carry_out(M, period("dev"), "step1", where, where, stem="made_up_step1", head=HEAD, extra={"made-up prices": True})
    finally:
        if before is None:
            del os.environ["QUANTDESK_NL_ROOT"]
        else:
            os.environ["QUANTDESK_NL_ROOT"] = before
