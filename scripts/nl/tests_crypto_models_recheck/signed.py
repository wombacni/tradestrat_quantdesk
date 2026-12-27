"""Recheck of crypto_models, step 6: what the raw bars and the known side of every trade are worth
to the network (January fits, seed 1, decisions at 00:00 UTC).

The run's ``importance.csv`` compares five seeds together with one seed that saw dealt inputs, which
makes every group look useful. Here seed 1 is compared with itself. Then the stored networks are
run again (processor only, nothing is fitted) with the channel "share bought by takers" of both
windows taken from another coin of the same moment, or set to "balanced".

    python scripts/nl/tests_crypto_models_recheck/signed.py
"""

from __future__ import annotations

import gc
import os
import sys
import time
from pathlib import Path

for _k in ("OMP_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ.setdefault(_k, "4")
ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "scripts" / "nl"), str(ROOT)]

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import torch  # noqa: E402
from own import HOLDS, SHELF, UNIT, WORK, Data, flat, readings, spread, verdict  # noqa: E402

SIGNED = 5                                                    # channel: share bought by takers


def value(x: Data, z: np.ndarray, h: int) -> dict:
    """The neutral spread of forecasts given for all rows of the run (NaN where there are none)."""
    k = x.at(24)
    wide = np.full(x.use.shape, np.nan)
    wide[x.row, x.col] = z
    e = readings(x[f"f{h}"][k], x.use[k], x.cls[k], x.beta[k])["eb"]
    return spread(flat(wide[k], x.vol[k], x.beta[k], x.use[k]), e), x.time[k], UNIT[h]


def line(x: Data, name: str, h: int, full: np.ndarray, other: np.ndarray) -> dict:
    (a, t, kind), (b, *_) = value(x, full, h), value(x, other, h)
    v = verdict(a - b, t, kind)
    return {"inputs of another coin": name, "horizon": h, "spread": np.nanmean(a) * 1e4,
            "with it": np.nanmean(b) * 1e4, "lost": v["estimate"] * 1e4, "p": v["p"],
            "low": v["low"] * 1e4, "high": v["high"] * 1e4}


def stored(x: Data) -> pd.DataFrame:
    """The run's own dealt inputs, seed 1 against seed 1."""
    rows, midnight = [], np.asarray(x.midnight)[x.row]
    for kind in ("M2", "MF"):
        full, mixed = np.full((len(x.row), 3), np.nan), {}
        for p in sorted(SHELF.glob(f"fit_{kind}_s1_*_j.pt")):
            a, b = (int(q) for q in p.stem.split("_")[3:5])
            got = torch.load(p, weights_only=True)
            mine = np.flatnonzero((x.t[x.row] >= a) & (x.t[x.row] <= b))
            full[mine] = got["z"].numpy()
            for g, z in got["mixed"].items():
                mixed.setdefault(g, np.full((len(x.row), 3), np.nan))[mine[midnight[mine]]] = (
                    z.numpy())
        for g, z in mixed.items():
            rows += [{"model": kind} | line(x, g, h, full[:, c], z[:, c])
                     for c, h in enumerate(HOLDS)]
    return pd.DataFrame(rows)


def again(x: Data) -> pd.DataFrame:
    """The stored January networks once more, with the signed channel dealt or balanced."""
    from crypto_base import tables
    from tests_crypto_models import features as ft
    from tests_crypto_models import models as md
    from tests_crypto_models import walk as wk

    np.seterr(all="ignore")
    torch.set_num_threads(4)
    w = tables.load("2024-12-31")
    g = ft.make_grid(w)
    t = ft.build(g)
    other = wk._dealt(t)
    for b in w.markets():
        b._cache.clear()
    gc.collect()
    tape = md.Tape(g, t, torch.device("cpu"))
    off = len(t.m) - len(x.row)                               # rows before the test years
    rows = np.flatnonzero(np.asarray(x.midnight)[x.row])
    x_all = {n: np.full((len(x.row), 3), np.nan) for n in ("as it is", "dealt", "balanced")}
    where = x.t[x.row]
    for p in sorted(SHELF.glob("fit_M2_s1_*_j.pt")):
        a, b = (int(q) for q in p.stem.split("_")[3:5])
        got = torch.load(p, weights_only=True)
        net = md.make_net("M2", tape.columns)
        net.load_state_dict(got["state"])
        net.eval()
        mine = rows[(where[rows] >= a) & (where[rows] <= b)]
        first, clock = int(np.flatnonzero(where >= a)[0]), time.time()
        with torch.no_grad():
            for s in range(0, len(mine), 1024):
                k = torch.from_numpy(mine[s: s + 1024] + off)
                j = torch.from_numpy(other[mine[s: s + 1024] + off])
                (h, d), (h2, d2) = tape.windows(k), tape.windows(j)
                for name in x_all:
                    if name != "as it is":
                        h, d = h.clone(), d.clone()
                        h[:, SIGNED] = h2[:, SIGNED] if name == "dealt" else 0
                        d[:, SIGNED] = d2[:, SIGNED] if name == "dealt" else 0
                    x_all[name][mine[s: s + 1024]] = net(h, d, tape.x[k]).numpy()
        gap = np.abs(x_all["as it is"][mine] - got["z"].numpy()[mine - first]).max()
        print(p.name, len(mine), f"rows, largest difference to the stored forecast {gap:.1e},",
              f"{time.time() - clock:.0f} s", flush=True)
    return pd.DataFrame([{"model": "M2"} | line(x, f"signed volume in the bars, {n}", h, x_all[
        "as it is"][:, c], x_all[n][:, c]) for n in ("dealt", "balanced")
        for c, h in enumerate(HOLDS)])


def main() -> None:
    x = Data()
    a = stored(x)
    print(a.round(3).to_string(), flush=True)
    a.to_csv(WORK / "importance_seed1.csv", index=False)
    b = again(x)
    print(b.round(3).to_string())
    pd.concat([a, b]).round(4).to_csv(WORK / "importance_seed1.csv", index=False)


if __name__ == "__main__":
    main()
