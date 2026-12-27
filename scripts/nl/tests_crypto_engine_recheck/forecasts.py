"""Recheck of crypto_engine, step 2: the stored networks' forecasts, on the processor alone.

The run kept its networks, not its forecasts. Here every stored network (five seeds, two for the
engine without signed volume) reads the charts cut by ``charts_own.py``, month by month with the
networks in force. Ranks between coins are taken here. The result is compared with the forecasts
that the run wrote into its explanation records.

    python scripts/nl/tests_crypto_engine_recheck/forecasts.py d1|h4 engine|engine_minus [noise]
"""

from __future__ import annotations

import sys
import time
from types import SimpleNamespace

import numpy as np
from charts_own import START, TABLES, WARM, WORK

import pandas as pd  # isort: skip
import torch  # isort: skip

torch.set_num_threads(2)
FITS = TABLES.parents[1] / "crypto_engine" / "fits"
KEY = "584e49afff_4284c263"
HOURS = {"h4": 4, "d1": 24}


def days(size: str, n: int) -> pd.DatetimeIndex:
    return WARM + pd.to_timedelta(HOURS[size] * np.arange(1, n + 1), "h")


def ranks(x: np.ndarray, use: np.ndarray) -> np.ndarray:
    """Mean rank among the row's used coins, as a uniform figure of variance 1; 0 where missing."""
    v = pd.DataFrame(np.where(use & np.isfinite(x), x, np.nan))
    n = v.notna().sum(axis=1).to_numpy()[:, None]
    r = v.rank(axis=1).to_numpy()
    out = ((r - 0.5) / np.maximum(n, 1) - 0.5) * np.sqrt(12)
    return np.nan_to_num(np.where(n > 1, out, np.nan)).astype(np.float32)


def numbers(folder, use) -> tuple[np.ndarray, np.ndarray]:
    """The six plain numbers and the twelve about the range, written from the plan's words."""
    get = {k: np.load(folder / f"{k}.npy").astype(float) for k in (
        "close", "high", "quote", "top", "bottom", "length", "span", "late", "bal_range", "buy")}
    c, q = pd.DataFrame(get["close"]), get["quote"]
    with np.errstate(all="ignore"):
        units = np.where((q > 0) & (get["close"] > 0), q / get["close"], 0.0)
        v = pd.DataFrame(units.astype(np.float32).astype(float))
        r1 = c / c.shift(1) - 1
        six = [c / c.shift(5) - 1, c / c.shift(21) - 1, c / c.shift(60) - 1,
               v.rolling(5).mean() / v.rolling(60, min_periods=40).mean(),
               r1.rolling(CONFIG_VOL, min_periods=CONFIG_VOL * 2 // 3).std(),
               c / pd.DataFrame(get["high"]).rolling(60, min_periods=40).max()]
        place = (get["close"] - get["bottom"]) / (get["top"] - get["bottom"]) - 0.5
        raw = [np.log(get["top"] / get["bottom"]) / get["span"], c.shift(10) / c.shift(31) - 1]
        bar = np.where(q > 0, 2 * get["buy"] / q - 1, 0.0)
        for x in (bar, get["late"], get["bal_range"]):
            m = pd.DataFrame(x).rolling(10).mean()
            raw += [m, m - m.shift(10)]
    at = np.load(folder / "volume_at.npy", mmap_mode="r")
    lean = np.empty(use.shape)
    for a in range(0, len(use), 1000):
        lean[a: a + 1000] = np.asarray(at[a: a + 1000], float) @ (np.arange(24) - 11.5)
    raw.append(lean)
    ln = get["length"]
    x = np.stack([ranks(np.asarray(k, float), use) for k in six], 2)
    more = [np.nan_to_num(place) * 2, ln / 20 - 1, (ln > 0) * 1.0,
            *(ranks(np.asarray(k, float), use) for k in raw)]
    return x, np.nan_to_num(np.stack(more, 2)).astype(np.float32)


def stretches(d: pd.DatetimeIndex):
    for y in (2022, 2023, 2024):
        for m in range(1, 13):
            a = pd.Timestamp(year=y, month=m, day=1)
            b = a + pd.offsets.MonthBegin(1)
            yield y, m, int(d.searchsorted(a)), min(int(d.searchsorted(b)), len(d))


def networks(reader, name: str, size: str, y: int, m: int, seeds: int) -> list:
    out = []
    for s in range(1, seeds + 1):
        if m == 1:
            got = torch.load(FITS / f"{name}_{size}_{y}_{KEY}.pt", weights_only=True)["nets"][s]
        else:
            got = torch.load(FITS / f"{name}_{size}_{y}u{m:02d}_s{s}_{KEY}.pt",
                             weights_only=True)["nets"][0]
        net = reader.net()
        net.load_state_dict(got)
        out.append(net.eval())
    return out


def tape_of(folder, at, size, x, more, off):
    """The run's input code on some coins of the own tables, bars from off on."""
    from tests_chart_patterns.levels import Zones
    from tests_chart_patterns.targets import Range
    from tests_crypto_engine.inputs import Tape
    from tests_crypto_engine.settings import spec

    def get(k):
        return np.array(np.load(folder / f"{k}.npy", mmap_mode="r")[off:, at])
    q, b, c = get("quote"), get("buy"), get("close")
    with np.errstate(all="ignore"):
        share = np.where(q > 0, b / q, 0.5).astype(np.float32)
        units = np.where((q > 0) & (c > 0), q / c, 0.0).astype(np.float32)
    chart = SimpleNamespace(
        open=get("open"), high=get("high"), low=get("low"), close=c, volume=units, quote=q,
        net=2 * b - q, share=share, spec=spec(size), covered=np.ones(c.shape, bool),
        h_share=get("h_share"), **{f"h_{k}": get(f"h_{k}") for k in ("high", "low", "close",
                                                                     "volume")})
    bal = {"bar": 2 * share.astype(float) - 1, "late": get("late"), "range": get("bal_range")}
    return Tape(chart, Zones(get("zone_low"), get("zone_high"), get("zone_side")),
                get("volume_at"), get("span"), x[off:, at], more[off:, at],
                Range(get("length"), get("top"), get("bottom")), bal, torch.device("cpu"))


def main(size: str, name: str, noise: bool = False) -> None:
    from tests_chart_patterns import models as pm
    from tests_crypto_engine.nets import ENGINE, MINUS

    began = time.time()
    folder = WORK / (f"{size}_noise" if noise else size)
    reader, seeds = (ENGINE, 5) if name == "engine" else (MINUS, 2)
    use = np.load(folder / "use.npy") & ~np.load(folder / "no_btc.npy")
    x, more = numbers(folder, np.load(folder / "use.npy"))
    d = days(size, len(use))
    kept = [k for k, o in enumerate(pm.OUTPUTS) if o.startswith("exit") or o.endswith("_10")
            and not o.startswith(("return", "move"))]
    z = np.lib.format.open_memmap(folder / f"z_{name}.npy", "w+", np.float32,
                                  (*use.shape, len(kept)))
    z[:] = np.nan
    two = np.full(use.shape, np.nan, np.float32)
    np.save(WORK / "outputs.npy", np.array([pm.OUTPUTS[k] for k in kept]))
    spans = [s for s in stretches(d) if s[3] > s[2]]
    if noise:                                       # the month of the cut alone
        spans = [s for s in spans if (s[0], s[1]) == (2023, 6)]
    nets = {s[:2]: None for s in spans}
    off = int(d.searchsorted(pd.Timestamp("2021-09-01")))     # 120 bars and more before the first
    for a in range(0, use.shape[1], 40):
        at = np.arange(a, min(a + 40, use.shape[1]))
        tape = tape_of(folder, at, size, x, more, off)
        for y, m, r0, r1 in spans:
            t, i = np.nonzero(use[r0:r1][:, at])
            if not len(t):
                continue
            if nets[y, m] is None:
                nets[y, m] = networks(reader, name, size, y, m, seeds)
            total = 0.0
            for k, net in enumerate(nets[y, m]):
                raw = pm.predict(reader, net, tape, t + r0 - off, i, 1024)
                total = total + pm.to_probabilities(raw)
                if k == 1:
                    two[t + r0, at[i]] = total[:, pm.OUTPUTS.index("exit_up")] / 2
            z[t + r0, at[i]] = (total / len(nets[y, m]))[:, kept]
        del tape
        print(size, name, f"{at[-1] + 1} coins, {time.time() - began:.0f} s", flush=True)
    z.flush()
    np.save(folder / f"two_{name}.npy", two)


CONFIG_VOL = 60
if __name__ == "__main__":
    assert START < WARM
    main(sys.argv[1], sys.argv[2], len(sys.argv) > 3)
