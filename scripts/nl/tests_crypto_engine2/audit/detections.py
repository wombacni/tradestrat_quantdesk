"""Step 2: every detection that counted in the run, with the bars its lines are drawn through.

    python scripts/nl/tests_crypto_engine2/audit/detections.py [shuffled]

One row each: bar size, rule, bar t, coin, year, size class, the engine's probabilities (that the
rule fires within ten bars, said one bar before and at t; exit upward, at t) and the anchors that
the run's own code returns, as the viewer drew them. For shapes between two lines also the length
of the window and the two lines the detector really used. No bar after t is read.
"""

from __future__ import annotations

import json
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

NL = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(NL), str(NL / "data"), str(NL.parents[1])]
from tests_crypto_engine2.audit.data import (  # noqa: E402
    BANDS,
    CANDLES,
    CHART,
    CLASSES,
    FOLDER,
    LEVELS,
    SHAPES,
    TWIN,
    Panel,
)

_kept: dict = {}


def bars(p: Panel, i: int):
    """One coin in the form the run's detectors read, and the stretch of its chart."""
    from tests_chart_patterns.data import Bars
    from tests_crypto_engine import shapes

    if (p.size, p.kind, i) not in _kept:
        _kept.clear()
        x = {k: p.get(k)[:, i: i + 1].astype(float) for k in ("open", "high", "low", "close",
                                                              "quote")}
        with np.errstate(invalid="ignore", divide="ignore"):
            v = np.where((x["quote"] > 0) & (x["close"] > 0), x["quote"] / x["close"], 0.0)
        b = Bars(p.days, x["open"], x["high"], x["low"], x["close"], v, x["close"])
        _kept[p.size, p.kind, i] = b, shapes.stretch(b)[:, 0]
    return _kept[p.size, p.kind, i]


def lines(p: Panel, name: str, t: int, i: int, one) -> dict:
    """Length of the window and the two lines (log price at its first bar, slope a bar), the
    longest window that gives the signal, as the run's ``anchors`` takes it."""
    from tests_chart_patterns import library as lib

    turned = name in TWIN
    b = lib.inverted(one) if turned else one
    same, last = TWIN.get(name, name), len(one.close) - 1
    n = next(n for n in lib.C["bands"]["lengths"][::-1] if lib.bands(b, [n])[same][last, 0])
    _, h, low, _ = p.logs
    (u0, us), (l0, ls) = (lib.edge(x[t - n: t, i][None, :], top) for x, top in ((h, True),
                                                                               (low, False)))
    return {"n": n, "u0": float(u0[0]), "us": float(us[0]), "l0": float(l0[0]),
            "ls": float(ls[0])}


def of_coin(job) -> list[dict]:
    size, kind, i, wanted = job
    from tests_crypto_engine import shapes

    p, out = _panel(size, kind), []
    for name, t in wanted:
        b, k = bars(p, i)
        row = {"rule": name, "t": t, "i": i}
        if name in SHAPES:
            with np.errstate(all="ignore"):
                row["anchors"] = json.dumps(shapes.anchors(b, name, t, 0, float(k[t])))
                if name in BANDS:
                    row |= lines(p, name, t, i, shapes.stretched(b, t, 0, float(k[t])))
        out.append(row)
    return out


def _panel(size: str, kind: str = "") -> Panel:
    if (size, kind) not in _kept_panels:
        _kept_panels[size, kind] = Panel(size, kind)
    return _kept_panels[size, kind]


_kept_panels: dict = {}


def table(size: str, kind: str = "", names=(*SHAPES, *LEVELS), processes: int = 2) -> pd.DataFrame:
    p, by = _panel(size, kind), {}
    for name in names:
        for t, i in zip(*np.nonzero(p.events(name)), strict=True):
            by.setdefault(int(i), []).append((name, int(t)))
    jobs = [(size, kind, i, v) for i, v in sorted(by.items())]
    with ProcessPoolExecutor(processes) as pool:
        rows = [r for part in pool.map(of_coin, jobs, chunksize=4) for r in part]
    f = pd.DataFrame(rows)
    t, i = f["t"].to_numpy(), f["i"].to_numpy()
    f.insert(0, "size", size)
    f["year"], f["cls"] = p.year[t], np.array(CLASSES)[p.world["cls"][t, i]]
    f["coin"], f["day"] = [p.coin(k) for k in i], p.days[t].strftime("%Y-%m-%d %H:%M")
    if kind:
        return f.sort_values(["rule", "t", "i"], ignore_index=True)
    f["exit_up"] = p.forecast("exit_up")[t, i]
    f["p_before"], f["p_now"] = np.nan, np.nan
    for name in SHAPES:
        k = (f["rule"] == name).to_numpy()
        z = p.forecast(f"{name}_10")
        f.loc[k, "p_before"], f.loc[k, "p_now"] = z[t[k] - 1, i[k]], z[t[k], i[k]]
    return f.sort_values(["rule", "t", "i"], ignore_index=True)


if __name__ == "__main__":
    for s in ("d1", "h4"):
        began = time.time()
        if len(sys.argv) < 2:
            got = table(s)
            got.to_parquet(FOLDER / f"detections_{s}.parquet", index=False)
            print(s, len(got), f"{time.time() - began:.0f} s", flush=True)
        else:                                                   # after ``shuffled.py``
            got = table(s, "shuffled", (*CHART, *CANDLES))
            got.to_parquet(FOLDER / f"detections_{s}_shuffled.parquet", index=False)
            print(s, "shuffled", len(got), f"{time.time() - began:.0f} s", flush=True)
