"""Recheck of crypto_engine, step 1: charts of coins cut from the development tables with own code.

The universe (eligible, classes, betas) is the one of the map's recheck
(``tests_crypto_map_recheck/prep.py``, own code). Bars, balance and outcomes are cut here. The
pattern detectors and the network's input tape are the run's: they are what is looked at, so they
are fed with these bars, a few coins at a time. Nothing after 31 December 2024 is in the tables.

    export QUANTDESK_STORE=<main checkout>/data/store RECHECK_WORK=<folder of the map's recheck>
    export ENGINE_WORK=<folder outside the repository>
    python scripts/nl/tests_crypto_engine_recheck/charts_own.py d1|h4 [scramble-after date]

With a date, every price and volume after it is replaced by noise and the tables go to a folder of
their own: ``lookahead.py`` compares what was known before that date.
"""

from __future__ import annotations

import os
import sys
import time
from pathlib import Path
from types import SimpleNamespace

for _k in ("OMP_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ.setdefault(_k, "2")

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
for _p in (ROOT / "scripts" / "nl" / "data", ROOT / "scripts" / "nl", ROOT):
    sys.path.insert(0, str(_p))

TABLES = Path(os.environ["QUANTDESK_STORE"]) / "nl_results" / "crypto_base" / "dev"
MAP, WORK = Path(os.environ["RECHECK_WORK"]), Path(os.environ["ENGINE_WORK"])
START, WARM = pd.Timestamp("2017-08-01"), pd.Timestamp("2019-03-01")
HOURS = {"h4": 4, "d1": 24}
FIRST = int((WARM - START) / pd.Timedelta(hours=1))
KEYS = ("open", "high", "low", "close", "quote", "buy", "trades")


def coins() -> tuple[np.ndarray, np.ndarray, int]:
    """(columns of the spot tables that are ever eligible, their names, Bitcoin's place)."""
    d = np.load(MAP / "spot_days.npz")
    use = d["use"][FIRST // 24:]
    ever = use.any(axis=0)
    ever[int(d["btc"])] = True
    cols = np.flatnonzero(ever)
    t = pd.read_csv(TABLES / "coins.csv", dtype=str, keep_default_na=False)
    names = t.loc[t["market"] == "spot", "coin"].to_numpy()
    return cols, names[cols], int(np.flatnonzero(cols == int(d["btc"]))[0])


def noise(x: dict, first: int, seed: int) -> dict:
    """Rows from ``first`` on: other prices (still ordered) and other volumes."""
    if first >= len(x["close"]):
        return x
    rng, n = np.random.default_rng(seed), len(x["close"]) - max(first, 0)
    s = slice(max(first, 0), None)
    move = np.exp(rng.normal(0, 0.3, (n, 1))).astype(np.float32)
    for k in ("open", "high", "low", "close"):
        x[k][s] = x[k][s] * move
    x["quote"][s] = x["quote"][s] * np.exp(rng.normal(0, 2, (n, 1))).astype(np.float32)
    x["buy"][s] = x["quote"][s] * rng.random((n, 1)).astype(np.float32)
    return x


class Source:
    """5-minute bars of a few coins, read from the files when asked for."""

    def __init__(self, cols: np.ndarray, names: np.ndarray, after=None):
        import json

        fine = json.loads((TABLES / "spot_5" / "done.json").read_text())["names"]
        at = {c: j for j, c in enumerate(fine)}
        self.at = np.array([at[n] for n in names])
        self.tables = {k: np.load(TABLES / "spot_5" / f"{k}.npy", mmap_mode="r") for k in KEYS}
        n = self.tables["close"].shape[1]
        self.times = START + pd.to_timedelta(5 * np.arange(1, n + 1), "min")
        self.after = None if after is None else int(self.times.searchsorted(after, side="right"))

    def load(self, first: int, stop: int) -> dict:
        x = {k: np.array(v[self.at, first:stop]).T for k, v in self.tables.items()}
        if self.after is not None:
            noise(x, self.after - first, 11)
        return x


def hourly(cols: np.ndarray, after=None) -> dict:
    x = {k: np.array(np.load(TABLES / "spot_60" / f"{k}.npy", mmap_mode="r")[cols, FIRST:]).T
         for k in (*KEYS, "hs")}
    x["times"] = START + pd.to_timedelta(FIRST + 1 + np.arange(len(x["close"])), "h")
    if after is not None:
        noise(x, int(x["times"].searchsorted(after, side="right")), 12)
    return x


def bars(x: dict, hours: int) -> dict:
    """Bars of ``hours`` hours: first open, highest high, lowest low, last close of traded hours."""
    n = len(x["close"]) // hours
    cut = {k: v[: n * hours].reshape(n, hours, -1) for k, v in x.items() if k != "times"}
    on = cut["trades"] > 0
    some = on.any(axis=1)
    a, b = np.argmax(on, axis=1), hours - 1 - np.argmax(on[:, ::-1], axis=1)

    def at(k, r):
        return np.where(some, np.take_along_axis(cut[k], r[:, None], 1)[:, 0], np.nan)
    out = {"open": at("open", a), "close": at("close", b),
           "high": np.where(some, np.where(on, cut["high"], -np.inf).max(1), np.nan),
           "low": np.where(some, np.where(on, cut["low"], np.inf).min(1), np.nan),
           **{k: np.nansum(cut[k], axis=1) for k in ("quote", "buy", "trades")},
           "hs": cut["hs"][:, -1]}
    return {k: v.astype(np.float32) for k, v in out.items()} | {
        "times": x["times"][hours - 1: n * hours: hours], "traded": some}


def as_market(cols, names, btc, after=None) -> SimpleNamespace:
    """The few coins in the form the run's chart code asks for."""
    from crypto_base.world import Bars

    x = hourly(cols, after)
    d = np.load(MAP / "spot_days.npz")
    b = Bars("spot", 60, x["times"], list(names), np.arange(len(cols)),
             **{k: x[k] for k in KEYS}, hs=x["hs"], outage=np.array(d["outage"][FIRST:]))
    return SimpleNamespace(
        bars=b, u=SimpleNamespace(eligible=d["use"][FIRST // 24:][:, cols]), btc=btc,
        source=Source(cols, names, after), at=np.arange(len(cols)), first=FIRST, cols=cols)


def pieces(size: str, after=None) -> Path:
    """Everything the engine is shown, coin by coin, to dense files: bars x coins."""
    from tests_chart_patterns import levels as lv
    from tests_chart_patterns import patterns as pt
    from tests_chart_patterns import targets as tg
    from tests_crypto_engine import inputs, shapes, study
    from tests_crypto_engine.charts import chart, profile, usable, zero_fee
    from tests_crypto_engine.settings import CONFIG, spec

    folder = WORK / (size if after is None else f"{size}_noise")
    folder.mkdir(parents=True, exist_ok=True)
    cols, names, btc = coins()
    s, files, n, began = spec(size), {}, len(cols), time.time()

    def put(name, part, at):
        part = np.asarray(part)
        if part.dtype == np.float64:
            part = part.astype(np.float32)
        if name not in files:
            files[name] = np.lib.format.open_memmap(
                folder / f"{name}.npy", "w+", part.dtype, (len(part), n, *part.shape[2:]))
        files[name][:, at] = part

    for a in range(0, n, 16):
        at = np.arange(a, min(a + 16, n))
        m = as_market(cols[at], names[at], int(btc - a) if btc in at else -1, after)
        c = chart(m, s, fine=True, prices=True)
        own = bars({k: getattr(m.bars, k) for k in (*KEYS, "hs", "times")}, HOURS[size])
        for k in ("open", "high", "low", "close", "quote"):       # own bars against the run's
            assert np.allclose(own[k], getattr(c, k), rtol=1e-5, equal_nan=True), k
        for k, v in own.items():
            if k != "times":
                put(k, v, at)
        use = usable(c, m)
        hits = shapes.one_by_one(c, use, 1)
        volume_at, zones = profile(c, use), lv.zones(c, use)
        c.typ = c.units = None
        hits |= study.level_signals(c, zones, volume_at)
        span, rng, no = lv.median_range(c), tg.in_range(c), zero_fee(c, m)
        bal = inputs.balances(c, rng)
        for k, v in {"use": use, "no_btc": no, "span": span, "length": rng.length.astype(np.int16),
                     "top": rng.top, "bottom": rng.bottom, "zone_low": zones.low,
                     "zone_high": zones.high, "zone_side": zones.side, "volume_at": volume_at,
                     "late": c.late, "bal_range": bal["range"],
                     **{f"h_{k}": getattr(c, f"h_{k}") for k in ("high", "low", "close", "volume",
                                                                 "share")},
                     **{f"hit_{k}": v for k, v in hits.items()},
                     **{f"mark_{k}": v for k, v in study.marks(c).items()}}.items():
            put(k, v, at)
        del m, c, hits, volume_at, zones
        print(size, f"{at[-1] + 1}/{n} coins, {time.time() - began:.0f} s", flush=True)
    for f in files.values():
        f.flush()
    assert pt and CONFIG
    return folder


if __name__ == "__main__":
    WORK.mkdir(parents=True, exist_ok=True)
    pieces(sys.argv[1], pd.Timestamp(sys.argv[2]) if len(sys.argv) > 2 else None)
