"""The sister (coin_neutral): her daily panel, eight signals, trees, construction and two books.

Her modules are imported, never changed. ``crypto_panel.py`` is a script that reads the tables of
``$QUANTDESK_STORE``; for the filled tables it runs on a folder of links in which only the closes
and half-spreads are other files. Day d of her panel ends at 00:00 (plus the hour H) of the label d.
"""

from __future__ import annotations

import contextlib
import os
import shutil
import subprocess
import sys
from pathlib import Path

import crypto_books as cb
import crypto_signals as cs
import crypto_tree as ct
import numpy as np
import pandas as pd
import wr_inputs as wi
import wr_settings as st
from crypto_base import tables

SCRIPT = st.ROOT / "scripts" / "research" / "neutral" / "crypto_panel.py"
END = "2024-12-31"


# ------------------------------------------------------------------------------- her daily panel
def linked_store(um: dict | None, where: Path) -> Path:
    """A store that holds links to the development tables, with the closes and half-spreads of
    ``um`` in place of the stored ones. None: links alone."""
    base, dev = wi.folder(), where / "nl_results" / "crypto_base" / "dev"
    (dev / "um_60").mkdir(parents=True)
    for name in ("coins.csv", "um_5"):
        (dev / name).symlink_to((base / name).resolve())
    for k in ("close", "quote", "buy", "funding", "hs"):
        if um is not None and k in ("close", "hs"):
            np.save(dev / "um_60" / f"{k}.npy", np.asarray(um[k]))
        else:
            (dev / "um_60" / f"{k}.npy").symlink_to((base / "um_60" / f"{k}.npy").resolve())
    return where


class Panels:
    """Her panels by hour of the decision, made when asked for. One lies on the disk at a time."""

    def __init__(self, um: dict | None, work: Path):
        self.work = work
        if work.exists():
            raise SystemExit(f"{work} exists: a scratch folder must be new")
        self.source = linked_store(um, work / "store")

    def get(self, hour: int) -> dict[str, pd.DataFrame]:
        out = self.work / f"h{hour:02d}"
        env = os.environ | {"QUANTDESK_STORE": str(self.source), "PYTHONWARNINGS": "ignore"}
        subprocess.run([sys.executable, str(SCRIPT), str(out), str(hour)], check=True, env=env,
                       capture_output=True)
        p = cs.load(out, END)
        shutil.rmtree(out)
        st.refuse_late(p["close"].index, "daily panel")
        return p

    def close(self) -> None:
        shutil.rmtree(self.work)


# ------------------------------------------------------------------------------ the eight signals
@contextlib.contextmanager
def filter_open():
    """Without her filter (60 largest, 10 million dollars, 60 days). The least numbers of days
    inside the formulas stay."""
    keep = dict(cs.U)
    cs.U.update(top=10**6, least_usd_day=-1, least_days=1, median_days=1)
    try:
        yield
    finally:
        cs.U.clear()
        cs.U.update(keep)


def eight(panels: Panels, s: wi.Steps, hours) -> dict[str, np.ndarray]:
    """name -> decisions x coins: her signals of the picked perpetual, higher is better."""
    out = {}
    for h in hours:
        with filter_open():
            got, *_ = cs.signals(panels.get(h))
        d = np.flatnonzero(s.times.hour == h)
        for name, x in got.items():
            x = x.reindex(s.times[d].normalize()).to_numpy()
            to = out.setdefault(name, np.full(s.pick.shape, np.nan, dtype=np.float32))
            to[d] = wi.at_pick(x, s.pick[d])
    return out


# ----------------------------------------------------------------------------------- her trees
def trees(p: dict, first: str, last: str) -> dict:
    """Her trees as in ``crypto_learn.py``: refitted each month on all earlier days. Gives what her
    construction needs: forecasts, eligible coins, volatility, beta."""
    f, y, ok, vol, beta, *_ = ct.inputs(p)
    days = p["close"].index
    pred = np.full(y.shape, np.nan)
    ct._start(f, y, days.get_loc("2020-10-01"))
    for m in pd.period_range(first, last, freq="M"):
        te, z = ct.fit(np.where(days.to_period("M") == m)[0])
        pred[te] = z
    ct.BOX.clear()
    return {"pred": pd.DataFrame(pred, days, ok.columns).where(ok), "ok": ok, "vol": vol,
            "beta": beta}


def her_way(score: pd.DataFrame, among: pd.DataFrame, t: dict, p: dict, start) -> dict:
    """Her construction on any score: z over the coins ``among``, over volatility, money and beta
    taken out; renewed daily and half of the way. Nothing is held before ``start``."""
    z = cs.z(score.where(among)).loc[start:]
    ok = (among & score.notna()).loc[start:]
    w = cs.weights(z.where(ok), t["vol"].loc[start:], t["beta"].loc[start:], ok)
    cut, r = {k: v.loc[start:] for k, v in p.items()}, cs.returns(p).loc[start:]
    return {name: cs.book(cs.banded(w, ok, rate, 0), cut, r)
            for name, rate in (("daily", 1.0), ("half way", 0.5))}


def onto_perpetuals(x: np.ndarray, s: wi.Steps, days: pd.DatetimeIndex, columns) -> pd.DataFrame:
    """A table of the 00:00 decisions on her days and coins."""
    d = np.flatnonzero(s.times.hour == 0)
    out = np.full((len(d), len(columns)), np.nan)
    a, j = np.nonzero(np.isfinite(x[d]) & (s.pick[d] >= 0))
    out[a, s.pick[d][a, j]] = x[d][a, j]
    return pd.DataFrame(out, s.times[d], columns).reindex(days)


def from_perpetuals(x: pd.DataFrame, s: wi.Steps) -> np.ndarray:
    """The way back: her daily table on our decisions of 00:00; NaN at the other hours."""
    d = np.flatnonzero(s.times.hour == 0)
    out = np.full(s.pick.shape, np.nan)
    out[d] = wi.at_pick(x.reindex(s.times[d]).to_numpy(float), s.pick[d])
    return out


# ------------------------------------------------------------------------------- her two books
def hourly_path(w: pd.DataFrame, p: dict, um: dict, hour: int) -> pd.DataFrame:
    """Price, funding and cost of the daily weights ``w``, hour by hour of the stored tables. Units
    are fixed at the fill (the close of the hour after the decision) until the next fill."""
    t = tables.grid("um", 60)
    level = pd.DataFrame(np.asarray(um["close"]).T).ffill().to_numpy()
    rate = np.nan_to_num(np.asarray(um["funding"])).T
    rows = t.get_indexer(w.index.normalize() + pd.Timedelta(hours=hour)) + 1        # fill rows
    may = p["close"].notna().to_numpy()
    price, funding, cost = (np.zeros(len(t)) for _ in range(3))
    x = w.to_numpy()
    for d in range(len(w) - 1):
        a, z = rows[d], rows[d + 1]
        on = np.flatnonzero(x[d] != 0)
        some = on[may[d, on] & np.isfinite(level[a, on])]
        price[a + 1:z + 1] = (np.diff(level[a:z + 1, some], axis=0) / level[a, some]) @ x[d, some]
        funding[a + 1:z + 1] = -(rate[a + 1:z + 1, on] @ x[d, on])
    side = cs.CFG["fee_bp_side"] * 1e-4 + p["hs"].ffill(limit=5).fillna(20e-4)
    cost[rows] = (w.diff().abs() * side).sum(axis=1).to_numpy()
    return pd.DataFrame({"price": price, "funding": funding, "cost": cost}, index=t)


def two_books(panels: Panels, um: dict, start="2022-01-01") -> tuple[pd.DataFrame, dict]:
    """(daily returns of ``neutral`` and ``trend``, 00:00 to 00:00, net; what her own daily tables
    say, for the test that both reckonings agree)."""
    total, own = {}, {}
    hours = cb.FI["hours"]
    for h in hours:
        p = panels.get(h)
        r = cs.returns(p)
        weights, _ = cb.raw_weights(p)
        for name, w in weights.items():
            w = cb.scaled(w, p, r)
            path = hourly_path(w, p, um, h)
            own[name, h] = (cs.book(w, p, r), path)
            total[name] = total.get(name, 0) + (path.price + path.funding - path.cost) / len(hours)
    out = pd.DataFrame(total)
    out.index = (out.index - wi.HOUR).normalize()
    return out.groupby(level=0).sum().loc[start:"2024-12-29"], own
