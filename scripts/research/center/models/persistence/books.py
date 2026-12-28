# ruff: noqa: E501
"""ml_setting_persistence, part 1: from daily returns to monthly books of every setting.

Plan: docs/research/next-level/prereg/ml_setting_persistence.md, section 1; numbers: config/research/<same>.yaml.

A `Unit` is what the measure sees: the monthly return of each setting's equal-risk book before costs, and a `Trades`
object that answers one question: what turnover does a given path of holdings cause. Month m is the holding period that
ends at the fill of m; its position was bought at the fill of m-1, and that trade is charged to m.

THE GATE. `real_units(cfg)` is the only way to books on real prices. Without `frozen=True` every setting's series is
demeaned and the share of time long is removed before the function returns; the positions stay inside `trades`, because
turnover needs them, so this guards against accident and not against intent. With `frozen=True`
the plan must be frozen with its present text, and config and code must equal the frozen commit.
"""
from __future__ import annotations

import os
import subprocess
import sys
from dataclasses import dataclass, replace
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[5]
ID = "ml_setting_persistence"
CONFIG = ROOT / "config" / "research" / f"{ID}.yaml"
for _p in (ROOT / "scripts" / "nl", ROOT / "scripts" / "nl" / "data", ROOT):
    if str(_p) not in sys.path:
        sys.path.append(str(_p))
YEAR = np.sqrt(12)


def config() -> dict:
    return yaml.safe_load(CONFIG.read_text())


# ------------------------------------------------------------------------------- prices to months
def monthly(daily: pd.DataFrame):
    """(sig, hold, own), one row a month, dated by the month of the fill (last row of the calendar month).

    sig   price index one row before the fill, NaN where the member is not present on that row
    hold  return from the fill before to this fill; the index carries its last value, so a member that ends has one
    own   the same, only where the member is present at both fills (for its volatility)
    """
    index = (1 + daily.fillna(0)).cumprod().where(daily.notna().cumsum() > 0)
    seen = index.where(daily.notna().rolling(25, min_periods=1).sum() > 5)
    last = pd.Series(np.arange(len(daily)), daily.index).groupby(daily.index.to_period("M")).last()
    months = pd.period_range(last.index[0], last.index[-1], freq="M")
    if len(months) != len(last):
        raise ValueError(f"months without any row: {sorted(set(months) - set(last.index))[:5]}")
    at = last.to_numpy()
    fill = index.iloc[at].set_axis(months)
    here = seen.iloc[at].set_axis(months)
    sig = seen.iloc[np.maximum(at - 1, 0)].set_axis(months)
    sig[at == 0] = np.nan
    return sig, fill / fill.shift(1) - 1, here / here.shift(1) - 1


def past_vol(x, cfg):
    """Standard deviation of the last 36 (at least 24) monthly values, seen at the fill of the row: up to the row before."""
    v = cfg["vol_months"]
    return x.rolling(v["window"], min_periods=v["least"]).std().shift(1)


def raw_weights(rule: str, sig: pd.DataFrame, own: pd.DataFrame, lookback: int, cfg: dict) -> pd.DataFrame:
    """Weights bought at the fill of each row, before equal risk. A row of NaN: no book."""
    past = sig / sig.shift(lookback) - 1
    ok = past.notna()
    if rule in ("RS", "LONG"):
        n = ok.sum(axis=1)
        w = past.rank(axis=1, pct=True).gt(cfg["rs"]["share"]).astype(float)
        w = w.div(w.sum(axis=1).replace(0, np.nan), axis=0)
        if rule == "RS":
            w = w.sub(ok.div(n.replace(0, np.nan), axis=0))
        return w.where(n >= cfg["rs"]["least_members"])
    if rule != "TS":
        raise ValueError(rule)
    vol = past_vol(own, cfg)
    w = np.sign(past) / vol.where(vol > 0)
    n = w.notna().sum(axis=1)
    return w.div(n.replace(0, np.nan), axis=0).fillna(0).where(n > 0)


# ------------------------------------------------------------------------------- positions and their trades
class Trades:
    """Turnover of any path that holds the settings' equal-risk books in changing parts.

    w[m, k, i]: position of setting k in member i during month m. d[m, k, i]: the position held during m-1, drifted by the
    member's own return to the fill at which w[m] is bought. Turnover is in units of notional, not yet a cost.
    """

    def __init__(self, w: np.ndarray, d: np.ndarray):
        self._w, self._d = w, d
        t, k, _ = w.shape
        self.enter = np.abs(w).sum(2)
        self.pair = np.empty((t, k, k))                                    # from setting j to setting k
        for j in range(k):
            self.pair[:, j] = np.abs(w - d[:, [j]]).sum(2)
        self.own = np.einsum("tkk->tk", self.pair)

    def path(self, part: np.ndarray, start: int) -> np.ndarray:
        """part[m, k]: how much of each setting is held in month m. Nothing is held before `start`."""
        out = np.zeros(len(part))
        now = np.einsum("tk,tki->ti", part[start:], self._w[start:])
        before = np.zeros_like(now)
        before[1:] = np.einsum("tk,tki->ti", part[start:-1], self._d[start + 1:])
        out[start:] = np.abs(now - before).sum(1)
        return out


@dataclass(frozen=True)
class Unit:
    name: str                       # "TS futures_fx"
    rule: str                       # RS, TS, LONG
    family: str                     # industries, countries, factors, futures
    months: pd.PeriodIndex          # from the first month in which every setting has a return; no gap after it
    gross: np.ndarray               # months x settings, equal risk, before costs
    trades: Trades
    bps: float
    members: int
    long_share: np.ndarray | None   # TS: share of member-months held long, by setting
    blind: bool = False

    @property
    def first_year(self) -> int:
        """First whole calendar year of the history."""
        m = self.months[0]
        return m.year if m.month == 1 else m.year + 1


def equal_risk(rule, sig, hold, own, lookback, cfg):
    """(weights at equal risk by fill, weights before) for one setting."""
    raw = raw_weights(rule, sig, own, lookback, cfg)
    earned = (raw.shift(1).fillna(0) * hold.fillna(0)).sum(axis=1).where(raw.shift(1).notna().all(axis=1))
    vol = past_vol(earned, cfg) * YEAR
    return raw.div(vol.where(vol > 0), axis=0), raw


def build(name: str, rule: str, family: str, daily: pd.DataFrame, bps: float, cfg: dict, trade_on=None) -> Unit:
    """Books of all settings on one group. `trade_on`: other daily returns of the same members to earn (long-only minus bill)."""
    sig, hold, own = monthly(daily)
    if trade_on is not None:
        hold = monthly(trade_on)[1]
    w = np.stack([equal_risk(rule, sig, hold, own, lb, cfg)[0].to_numpy() for lb in cfg["lookbacks"]], 1)
    h = hold.fillna(0).to_numpy()
    held = np.full_like(w, np.nan)
    held[1:] = w[:-1]                                                      # held during the month of the row
    live = np.isfinite(held).all((1, 2))
    if not live[-1]:
        raise ValueError(f"{name}: no book in the last month")
    start = int(np.flatnonzero(~live)[-1]) + 1 if (~live).any() else 0
    drift = np.zeros_like(held)
    drift[1:] = np.nan_to_num(held[:-1]) * (1 + h[:-1, None, :])
    gross = np.einsum("tki,ti->tk", np.nan_to_num(held), h)
    held, drift = held[start:], drift[start:]
    share = (held > 0).sum((0, 2)) / (held != 0).sum((0, 2)) if rule == "TS" else None
    return Unit(name, rule, family, sig.index[start:], gross[start:], Trades(held, drift), bps, daily.shape[1], share)


# ------------------------------------------------------------------------------- the 14 units
def costs(groups: list, cfg: dict) -> float:
    found = {cfg["costs_bps"].get(g, cfg["costs_bps"]["default"]) for g in groups}
    if len(found) != 1:
        raise ValueError(f"one unit, two cost levels: {groups}")
    return float(found.pop())


def build_units(panel: dict, cfg: dict, long_only: bool = False, bps: float | None = None) -> list[Unit]:
    """panel: group -> daily returns (trend uses "industries_excess" for industries). The 14 units, or the 5 long-only ones."""
    out = []
    for rule in (("RS",) if long_only else ("RS", "TS")):
        for name, groups in cfg["units"][rule].items():
            daily = panel["industries_excess"] if (rule, name) == ("TS", "industries") else \
                panel[groups[0]] if len(groups) == 1 else pd.concat([panel[g] for g in groups], axis=1)
            daily = daily.sort_index().dropna(how="all")
            also = panel["industries_excess"].reindex(daily.index) if long_only and name == "industries" else None
            family = next(f for f in cfg["families"] if name.startswith(f))
            kind = "LONG" if long_only else rule
            out.append(build(f"{kind} {name}", kind, family, daily, costs(groups, cfg) if bps is None else bps, cfg, also))
    return out


# ------------------------------------------------------------------------------- real data, behind the gate
class NotFrozen(RuntimeError):
    """The real, undemeaned books were asked for and the plan does not allow it yet."""


def require_go() -> dict:
    """The plan is frozen as it stands, and config and code are those of the frozen commit."""
    from bench import prereg
    try:
        _, row = prereg.require_frozen(ID)
    except prereg.PreregError as exc:
        raise NotFrozen(str(exc)) from exc
    paths = [CONFIG.relative_to(ROOT).as_posix(), Path(__file__).resolve().parent.relative_to(ROOT).as_posix(),
             "scripts/nl/data/loaders_xasset.py"]
    same = subprocess.run(["git", "-C", str(ROOT), "diff", "--quiet", row["commit"], "--", *paths], capture_output=True)
    if same.returncode:
        raise NotFrozen(f"config or code differs from the frozen commit {row['commit'][:10]}")
    new = subprocess.run(["git", "-C", str(ROOT), "ls-files", "--others", "--exclude-standard", "--", *paths],
                         capture_output=True, text=True).stdout.split()
    if new:
        raise NotFrozen(f"files that are not in the frozen commit: {new}")
    return row


def _load(cfg: dict) -> dict:
    """Daily returns by group. Every file is cut at the end of development while it is read."""
    import loaders_xasset as lx
    store = Path(os.environ["QUANTDESK_STORE"])
    end = pd.Timestamp(cfg["end"])
    keep = [("date", "<=", end)]

    def read(key, more=(), **kw):
        d = pd.read_parquet(store / cfg["data"][key], filters=keep + list(more), **kw)
        d = d if "date" in d.columns else d.reset_index()
        if d["date"].max() > end:
            raise ValueError(f"{key}: rows after {end.date()}")
        return d

    def pivot(d, columns, values):
        return d.pivot(index="date", columns=columns, values=values).sort_index()

    ind = pivot(read("industries"), "series", "value")
    bill = read("tbill")
    bill = bill[bill["series"].eq("RF")].set_index("date")["value"].sort_index().reindex(ind.index).ffill().fillna(0)
    out = {"industries": ind, "industries_excess": ind.sub(bill, axis=0)}
    c = cfg["countries"]
    d = read("countries", [("location", "in", c["list"]), ("n_stocks", ">=", c["least_stocks"]), ("date", ">=", pd.Timestamp(c["from"]))])
    d = pivot(d, "location", "ret")
    out["countries"] = d[d.index.dayofweek < 5].clip(-cfg["cut"], cfg["cut"])
    d = read("factors", [("date", ">=", pd.Timestamp(cfg["factors"]["from"]))], columns=["name", "date", "ret"])
    out["factors"] = pivot(d, "name", "ret")
    markets = [m for g in cfg["futures"].values() for m in g]
    d = read("futures", [("market", "in", markets)]).set_index("date")
    got = {m: lx.roll_safe_returns(x.sort_index()) for m, x in d.groupby("market")}
    got = {m: x[~x.index.duplicated()] for m, x in got.items()}
    if set(got) != set(markets):
        raise ValueError(f"futures missing: {set(markets) - set(got)}")
    got = pd.DataFrame(got)
    got = got[got.index.dayofweek < 5].clip(-cfg["cut"], cfg["cut"])
    out.update({g: got[m] for g, m in cfg["futures"].items()})
    if set(out["countries"].columns) != set(c["list"]):
        raise ValueError("countries missing")
    return out


def real_units(cfg: dict, frozen: bool = False, long_only: bool = False) -> list[Unit]:
    """THE GATE. frozen=False: demeaned series only. frozen=True: refuses unless the plan is frozen as it stands."""
    if frozen:
        require_go()
    units = build_units(_load(cfg), cfg, long_only)
    if not frozen:
        units = [replace(u, gross=u.gross - u.gross.mean(0), long_share=None, blind=True) for u in units]
    return units


def shape_of_data(cfg: dict) -> dict:
    """Calendars, who has a value when, volatility and correlations of a group: what random prices need, no direction.
    `root`: root of the correlation matrix (pairs with under 500 common days get the mean, negative eigenvalues are cut)."""
    out = {}
    for g, d in _load(cfg).items():
        if g == "industries_excess":
            continue
        d = d.sort_index().dropna(how="all")
        c = d.corr(min_periods=500).to_numpy()
        c = np.where(np.isfinite(c), c, np.nanmean(c[np.triu_indices(len(c), 1)]))
        value, vector = np.linalg.eigh(c)
        root = vector * np.sqrt(np.clip(value, 0, None))
        out[g] = {"has": d.notna(), "vol": d.std().to_numpy(), "root": root / np.sqrt((root ** 2).sum(1, keepdims=True))}
    return out
