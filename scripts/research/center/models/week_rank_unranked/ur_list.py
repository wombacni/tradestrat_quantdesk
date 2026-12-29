"""The list, the eight signals and the score (plan, section 2, steps 1 to 3).

Everything stands on the parent's steps (``wr_inputs.Steps``): its world holds the hourly bars of
all perpetuals and the parent's own answer to "which perpetual is eligible". Nothing of it is
reckoned anew here; asked is only the other market. Tables are decisions x perpetuals of that world;
``um_rows`` gives the row of each in the tables. The parent's forecasts are read as "which coin has
a row at which decision", never their values.
"""

from __future__ import annotations

import dataclasses
from dataclasses import dataclass
from types import SimpleNamespace

import numpy as np
import pandas as pd
import ur_settings as ur
import v2_fits as vf
import wr_inputs as wi
import wr_sister as ws
from crypto_base import tables
from crypto_base.world import World
from tests_crypto_models import features as ft

DAY = pd.Timedelta(days=1)


# ------------------------------------------------------------------- which coins the parent ranked
@dataclass
class Ranked:
    """The parent's step 1 as coins (asset codes): ``times`` of its decisions, decisions x assets.
    """

    times: pd.DatetimeIndex
    on: np.ndarray

    def last(self, times: pd.DatetimeIndex) -> np.ndarray:
        """times x assets: hours since the coin was last in the parent's step 1, at that moment or
        before it; endless without one."""
        hour = ((self.times - self.times[0]) // wi.HOUR).to_numpy(float)
        x = np.where(self.on, hour[:, None], -np.inf)
        x = np.vstack([np.full((1, x.shape[1]), -np.inf), np.maximum.accumulate(x, axis=0)])
        now = ((times - self.times[0]) // wi.HOUR).to_numpy(float)
        return now[:, None] - x[self.times.searchsorted(times, side="right")]


def rows_of(path, since=None, until=None) -> tuple[pd.DatetimeIndex, list, np.ndarray]:
    """(decisions, coins, decisions x coins: has a row). No value of a forecast is loaded."""
    f = np.load(path)
    times, names = pd.DatetimeIndex(f["times"]), [str(x) for x in f["names"]]
    a = 0 if since is None else int(times.searchsorted(pd.Timestamp(since)))
    z = len(times) if until is None else int(times.searchsorted(pd.Timestamp(until)))
    m, i = f["m"], f["i"]
    keep = (m >= a) & (m < z)
    on = np.zeros((z - a, len(names)), dtype=bool)
    on[m[keep] - a, i[keep]] = True
    return times[a:z], names, on


def ranked(pieces: list, assets: list) -> Ranked:
    """One table from the pieces of :func:`rows_of`, oldest first."""
    code = {a: i for i, a in enumerate(assets)}
    out = []
    for _, names, on in pieces:
        x = np.zeros((len(on), len(assets)), dtype=bool)
        for i, n in enumerate(names):
            if n.split("/")[1] in code:                       # else no contract of these tables
                x[:, code[n.split("/")[1]]] |= on[:, i]
        out.append(x)
    times = pieces[0][0].append([p[0] for p in pieces[1:]])
    if not times.is_monotonic_increasing or times.has_duplicates:
        raise RuntimeError("the pieces of the parent's decisions overlap")
    return Ranked(times, np.vstack(out))


# ----------------------------------------------------------------------------- the other market
def grid(s: wi.Steps, limit) -> ft.Grid:
    """``make_grid`` of the parent with the bars of the perpetuals in the place of the spot bars.
    Eligibility, size class and beta are those that the parent's ``universe`` gave for the market
    "um" of the parent's own world; own volatility is made from the bars. The decisions are the
    parent's: standstills come from the spot table."""
    w = s.grid.w
    if not w.um.times.equals(w.spot.times) or "um" not in w.universe:
        raise RuntimeError("spot and perpetuals of the parent's world do not stand on one grid")
    b = dataclasses.replace(w.um, outage=w.spot.outage)
    own = World(b, b, w.assets, made_up=w.made_up)
    own.universe = {"spot": w.universe["um"], "um": w.universe["um"]}
    with vf.unlocked(pd.Timestamp(limit)):
        g = ft.make_grid(own, start=s.times[0], end=s.times[-1].normalize())
    if not g.times.equals(s.times):
        raise RuntimeError("the decisions are not those of the parent")
    g.f, g.e1, g.eb, g.e_vol = {}, {}, {}, {}                 # outcomes: nobody reads them here
    return g


def days_traded(on: np.ndarray, rows: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """(number of spans of 24 hours up to each of ``rows`` that hold a trade, the last span holds
    one). ``on``: hours x coins. The spans end at the decision, as the days of ``coin_neutral``."""
    total = np.zeros((len(on) + 1, on.shape[1]), dtype=np.int32)
    np.cumsum(on, axis=0, out=total[1:])
    days, alive = (np.zeros((len(rows), on.shape[1]), dtype=t) for t in (np.int32, bool))
    for h in np.unique(rows % 24):
        ends = np.arange(h, rows.max() + 1, 24)
        live = total[ends + 1] - total[np.maximum(ends - 23, 0)] > 0
        k = np.flatnonzero(rows % 24 == h)
        at = (rows[k] - h) // 24
        days[k], alive[k] = np.cumsum(live, axis=0)[at], live[at]
    return days, alive


def signals(panels, times: pd.DatetimeIndex, um_rows: np.ndarray, hours
            ) -> tuple[dict[str, np.ndarray], np.ndarray]:
    """(her eight signals of every perpetual, her own 60), decisions x perpetuals. ``ws.eight`` asks
    of the parent's steps only ``times`` and ``pick``: here every perpetual is its own pick."""
    every = SimpleNamespace(times=times, pick=np.broadcast_to(um_rows, (len(times), len(um_rows))))
    out, hers = {}, np.zeros((len(times), len(um_rows)), dtype=bool)
    for h in hours:
        p, d = panels.get(h), np.flatnonzero(times.hour == h)
        ok = ws.cs.signals(p)[1].reindex(times[d].normalize())
        if ok.isna().any(axis=None):
            raise RuntimeError("a decision without a day of her panel")
        hers[d] = ok.to_numpy(bool)[:, um_rows]
        for k, x in ws.eight(SimpleNamespace(get=lambda _, p=p: p), every, [h]).items():
            out.setdefault(k, np.full(hers.shape, np.nan, dtype=np.float32))[d] = x[d]
    if len(out) != 8:
        raise RuntimeError(f"{len(out)} signals")
    return out, hers


def no_coins() -> set[str]:
    """What the archive's list and the base leave out by name."""
    u = tables.ca.load_config()["universe"]
    return {str(x) for k in ("stable_and_fiat", "wrapped_and_commodity", "not_crypto_um")
            for x in u[k]} | set(tables.NOT_COINS)


# ------------------------------------------------------------------------------------ the list
@dataclass
class Listed:
    """``steps``: the list in the form of the parent's steps (``use`` and ``step4`` are the list,
    ``pick`` the perpetual itself), so that her functions read it. ``why``: how many contracts each
    condition leaves, decisions x conditions."""

    steps: wi.Steps
    why: pd.DataFrame
    signals: dict
    um_rows: np.ndarray
    ranked: Ranked
    hers: np.ndarray                    # the sister's 60


def the_list(s: wi.Steps, um_rows: np.ndarray, before: Ranked, eight: dict, hers: np.ndarray,
             cfg: dict, limit) -> Listed:
    """Step 1 at every decision of ``s``, by what is known then."""
    c, g = cfg["list"], grid(s, limit)
    if c["market"] != g.b.market:
        raise ValueError("the settings name another market")
    b, rows, asset = g.b, g.rows, g.b.asset
    days, alive = days_traded(b.traded, rows)
    since = before.last(s.times)[:, asset]
    use, why = np.ones(g.use.shape, dtype=bool), {}
    for name, ok in (("size", g.use), ("age", days >= c["traded_days"]), ("alive", alive),
                     ("half-spread", np.isfinite(b.hs[rows])),
                     ("not the parent's now", since > 0),
                     ("nor in the days before", since > 24 * c["parent_free_days"]),
                     ("not the sister's", ~hers)):
        use = use & ok
        why[name] = use.sum(axis=1)
    for a in np.flatnonzero(np.bincount(asset) > 1):          # two contracts of a coin: the first
        k = np.flatnonzero(asset == a)
        use[:, k] &= np.cumsum(use[:, k], axis=1) == 1
    why["one contract a coin"] = use.sum(axis=1)
    bad = {g.w.assets[a] for a in np.unique(asset[use.any(axis=0)])} & no_coins()
    if bad:
        raise SystemExit(f"STOP: {sorted(bad)} on the list are no coins. Report to the head")
    pick = np.where(use, um_rows, -1)
    volume = np.zeros(use.shape, dtype=np.float32)            # her "60 largest": not asked here
    for k in [k for k in b._cache if k != "first"]:           # some GB that are not needed again
        del b._cache[k]
    return Listed(wi.Steps(s.times, s.rows, list(b.names), use, {}, g, pick, use, g.cls, volume),
                  pd.DataFrame(why, index=s.times), eight, um_rows, before, hers)


def score(x: Listed) -> np.ndarray:
    """Steps 2 and 3: the mean of the eight ranks over the list, a missing one in the middle, then
    the parent's neutral score over the list."""
    s = x.steps
    ranks = [ft.ranks(v, s.step4) for v in x.signals.values()]
    known = np.where(s.step4, np.mean([np.nan_to_num(r) for r in ranks], axis=0), np.nan)
    return s.score(known, s.step4)


def counts(x: Listed) -> dict:
    """Coins on the list; nothing here is a return."""
    n = pd.Series(x.steps.step4.sum(axis=1), x.steps.times)
    night = n[n.index.hour == 0]
    missing = pd.DataFrame({k: (np.isnan(v) & x.steps.step4).sum(axis=1)
                            for k, v in x.signals.items()}, n.index)
    year = n.index.year
    return {"middle_day_by_quarter": {str(q): float(v) for q, v in night.groupby(
                night.index.to_period("Q")).median().items()},
            "least_by_year": {str(y): int(v) for y, v in n.groupby(year).min().items()},
            "days_below_20_by_year": {str(y): int(v) for y, v in (night < 20).groupby(
                night.index.year).sum().items()},
            "decisions_below_20": int((n < 20).sum()), "decisions": len(n),
            "different_contracts": int(x.steps.step4.any(axis=0).sum()),
            "left_after_each_condition": {str(y): {k: float(v) for k, v in r.items()}
                                          for y, r in x.why.groupby(year).mean().iterrows()},
            "missing_signals_by_year": {str(y): {k: float(v) for k, v in r.items()} for y, r in (
                missing.groupby(year).sum().div(n.groupby(year).sum(), axis=0)).iterrows()}}


def file_before(store, first) -> tuple:
    """All decisions of the parent before ``first``, from the forecast file of 2020 to 2024. The
    list asks for seven days of them, the line "never on either list" for all."""
    return rows_of(store / ur.v2.config()["first"]["forecasts"], None, first)
