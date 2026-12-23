"""The frozen rule of earn_reaction. Pure functions on a bench panel; nothing here loads a file
except the constants (config/research/earn_reaction.yaml).

The panel (see ``data.py``): ``prices`` are total-return levels, one column per series (a store
ticker, or ``S:`` + symbol for the delisted set; a stopped series may be continued on another
ticker of the same company) plus SPY and IWM. Extras, all dated:

    raw, volume, dollar   date x series, the series' own rows only (no continuation)
    events                one row per calendar release: available (= day 0), cik, ticker,
                          session, form, accession
    mismatch              date, symbol: store and set raw closes differ by more than 2%
    delisting             date (last price), symbol, ret, reason

Positions are counted in sessions of the panel's calendar: day 0 is position ``pos``, "session
-1" is ``pos - 1`` whether or not the stock has a row there.
"""

from __future__ import annotations

import dataclasses
from pathlib import Path

import numpy as np
import pandas as pd
import yaml
from bench import engine, events

ROOT = Path(__file__).resolve().parents[3]
CONFIG = yaml.safe_load((ROOT / "config" / "research" / "earn_reaction.yaml").read_text())
PREFIX = CONFIG["series"]["set_prefix"]
INDEX, SHOWN = CONFIG["book"]["index"], CONFIG["book"]["shown"]
SLOTS = int(CONFIG["book"]["slots"])
BANDS = {"mid": tuple(float(x) for x in CONFIG["eligible"]["band"]),
         "large": tuple(float(x) for x in CONFIG["eligible"]["band_large"])}
FEATURES = ["available", "pos", "cik", "ticker", "accession", "col", "reason", "r0", "beta", "s",
            "n_ret", "z", "v", "dollar", "n_dollar", "raw_prev"]


def set_name(ticker: str) -> str:
    return PREFIX + ticker


def fund(columns, name: str) -> str:
    """The column of an index fund: its name, or ``SYN`` + name on made-up data."""
    return name if name in columns else "SYN" + name


# ------------------------------------------------------------------------------- events
def event_rows(table: pd.DataFrame, index: pd.DatetimeIndex) -> pd.DataFrame:
    """The releases the rule trades on: form 8-K, a ticker, accepted outside a session, day 0 a
    session of the panel; one per company and day 0 (the first accession)."""
    cfg = CONFIG["events"]
    keep = ((table["form"] == cfg["form"]) & table["session"].isin(cfg["sessions"])
            & table["ticker"].notna() & table["cik"].notna() & table["available"].isin(index))
    out = table[keep.to_numpy()].sort_values(["available", "cik", "accession"], kind="stable")
    return out.drop_duplicates(["cik", "available"]).reset_index(drop=True)


def resolve(tickers, pos: np.ndarray, raw: pd.DataFrame, mismatch: pd.DataFrame,
            identity_offset: int = 1) -> tuple[np.ndarray, np.ndarray]:
    """The series of each (ticker, position): ``(column or None, reason)``.

    (1) the store column named like the ticker, with a row at ``pos``; dropped ("identity") if the
    set's raw close differs by more than 2% at ``pos - identity_offset``. (2) Otherwise the set
    column of that symbol with rows at ``pos - 1`` and ``pos``. Else "no price".
    """
    columns = pd.Index(raw.columns)
    values = raw.to_numpy(float)
    n, width = values.shape
    pos = np.asarray(pos, dtype=int)
    names = np.array([t if isinstance(t, str) else "" for t in tickers], dtype=object)
    store = columns.get_indexer(names)
    other = columns.get_indexer(np.array([set_name(t) for t in names], dtype=object))
    inside = (pos >= 1) & (pos < n)
    at, before = np.where(inside, pos, 1), np.where(inside, pos, 1) - 1
    in_store = inside & (store >= 0) & np.isfinite(values[at, np.maximum(store, 0)])
    in_set = (inside & ~in_store & (other >= 0) & np.isfinite(values[at, np.maximum(other, 0)])
              & np.isfinite(values[before, np.maximum(other, 0)]))
    differs = np.zeros(len(pos), dtype=bool)
    if len(mismatch):
        days = raw.index.get_indexer(pd.DatetimeIndex(mismatch["date"]))
        cols = columns.get_indexer(np.array([s if isinstance(s, str) else "" for s
                                             in mismatch["symbol"]], dtype=object))
        known = (days >= 0) & (cols >= 0)
        bad = days[known].astype(np.int64) * width + cols[known]
        here = (pos - identity_offset).astype(np.int64) * width + np.maximum(store, 0)
        differs = in_store & np.isin(here, bad)
    col = np.full(len(pos), None, dtype=object)
    labels = np.asarray(columns, dtype=object)
    col[in_store & ~differs] = labels[store[in_store & ~differs]]
    col[in_set] = labels[other[in_set]]
    reason = np.where(differs, "identity", np.where(in_store | in_set, "", "no price"))
    return col, reason.astype(object)


# ----------------------------------------------------------------------------- features
def _prefix(v: np.ndarray) -> np.ndarray:
    return np.concatenate([[0.0], np.cumsum(v)])


def market_model(r: np.ndarray, m: np.ndarray, at: np.ndarray, far: int, near: int) -> dict:
    """Beta and residual standard deviation of ``r`` on ``m`` (with intercept) over the sessions
    ``at - far`` to ``at - near``, for every position in ``at``; ``n`` valid return pairs."""
    ok = np.isfinite(r) & np.isfinite(m)
    x, y = np.where(ok, m, 0.0), np.where(ok, r, 0.0)
    sums = [_prefix(v) for v in (ok.astype(float), x, y, x * x, y * y, x * y)]
    lo, hi = at - far, at - near + 1
    inside = (lo >= 0) & (hi <= len(r))
    lo, hi = np.where(inside, lo, 0), np.where(inside, hi, 0)
    n, sx, sy, sxx, syy, sxy = (s[hi] - s[lo] for s in sums)
    with np.errstate(divide="ignore", invalid="ignore"):
        cxx, cyy, cxy = sxx - sx * sx / n, syy - sy * sy / n, sxy - sx * sy / n
        beta = cxy / cxx
        resid = np.sqrt(np.maximum(cyy - beta * cxy, 0.0) / (n - 2))
    return {"n": n, "beta": beta, "s": resid}


def window_median(v: np.ndarray, at: np.ndarray, far: int, near: int) -> tuple:
    """Median of ``v`` over the sessions ``at - far`` to ``at - near`` and the number of values."""
    offsets = np.arange(far, near - 1, -1)
    rows = at[:, None] - offsets[None, :]
    inside = (rows >= 0).all(axis=1) & (rows < len(v)).all(axis=1)
    got = v[np.where(inside[:, None], rows, 0)]
    count = np.where(inside, np.isfinite(got).sum(axis=1), 0)
    median = np.full(len(at), np.nan)
    some = count > 0
    if some.any():
        median[some] = np.nanmedian(got[some], axis=1)
    return median, count


def measure(panel, cols: np.ndarray, pos: np.ndarray, day0: bool = True) -> pd.DataFrame:
    """For each (series, position of day 0): what eligibility and the signal need. Everything but
    ``r0``, ``z`` and ``v`` uses data through ``pos - 1`` only; with ``day0=False`` those three
    are left out (month-end membership of the baseline: ``pos`` is then the session after)."""
    cfg, sig = CONFIG["eligible"], CONFIG["signal"]
    prices = panel.prices
    names = {name: j for j, name in enumerate(prices.columns)}
    level = prices.to_numpy(float)
    extra = {key: panel.extra[key].to_numpy(float) for key in ("raw", "volume", "dollar")}
    spots = {key: {name: j for j, name in enumerate(panel.extra[key].columns)}
             for key in extra}
    with np.errstate(divide="ignore", invalid="ignore"):
        spy = level[:, names[fund(names, INDEX)]]
        market = spy[1:] / spy[:-1] - 1.0
    market = np.concatenate([[np.nan], market])
    out = {key: np.full(len(cols), np.nan)
           for key in ("r0", "beta", "s", "n_ret", "z", "v", "dollar", "n_dollar", "raw_prev")}
    order = pd.Series(np.arange(len(cols))).groupby(pd.Series(cols, dtype=object)).indices
    far, near = cfg["beta_window"]
    v_far, v_near = sig["volume_window"]
    for name, rows in order.items():
        at = np.asarray(pos)[rows].astype(int)
        p = level[:, names[name]]
        with np.errstate(divide="ignore", invalid="ignore"):
            r = np.concatenate([[np.nan], p[1:] / p[:-1] - 1.0])
        fit = market_model(r, market, at, far, near)
        raw = extra["raw"][:, spots["raw"][name]]
        dollar = extra["dollar"][:, spots["dollar"][name]]
        med, count = window_median(dollar, at, cfg["dollar_window"], 1)
        ok = (at >= 1) & (at < len(p))
        safe = np.where(ok, at, 1)
        out["beta"][rows], out["s"][rows], out["n_ret"][rows] = fit["beta"], fit["s"], fit["n"]
        out["dollar"][rows], out["n_dollar"][rows] = med, count
        out["raw_prev"][rows] = np.where(ok, raw[safe - 1], np.nan)
        if not day0:
            continue
        volume = extra["volume"][:, spots["volume"][name]]
        usual, n_vol = window_median(volume, at, v_far, v_near)
        with np.errstate(divide="ignore", invalid="ignore"):
            r0 = np.where(ok, r[safe], np.nan)
            z = (r0 - fit["beta"] * market[safe]) / fit["s"]
            v = np.where((n_vol >= sig["volume_min_obs"]) & (usual > 0),
                         np.where(ok, volume[safe], np.nan) / usual, np.nan)
        out["r0"][rows], out["z"][rows], out["v"][rows] = r0, np.where(ok, z, np.nan), v
    return pd.DataFrame(out)


def features(panel) -> pd.DataFrame:
    """One row per event of the rule with its series and measures (columns ``FEATURES``)."""
    index = panel.prices.index
    rows = event_rows(panel.extra["events"], index)
    pos = index.get_indexer(pd.DatetimeIndex(rows["available"]))
    col, reason = resolve(rows["ticker"].to_numpy(), pos, panel.extra["raw"],
                          panel.extra["mismatch"])
    out = rows[["available", "cik", "ticker", "accession"]].copy()
    out["pos"], out["col"], out["reason"] = pos, col, reason
    found = np.array([c is not None for c in col], dtype=bool)
    got = measure(panel, col[found], pos[found])
    for key in got.columns:
        out[key] = np.nan
        out.loc[found, key] = got[key].to_numpy()
    return out[FEATURES].reset_index(drop=True)


def eligible(feat: pd.DataFrame, band: str = "mid", day0: bool = True) -> np.ndarray:
    """Eligible on day 0: a series, raw close of day -1 at least USD 5, median dollar volume in
    the band, at least 100 returns in the beta window (and, for an event, a day-0 return)."""
    cfg = CONFIG["eligible"]
    low, high = BANDS[band]
    ok = (np.array([c is not None for c in feat["col"]], dtype=bool)
          & (feat["raw_prev"] >= cfg["min_raw_close"]).to_numpy()
          & (feat["n_dollar"] >= cfg["dollar_min_obs"]).to_numpy()
          & (feat["dollar"] >= low).to_numpy() & (feat["dollar"] < high).to_numpy()
          & (feat["n_ret"] >= cfg["min_returns"]).to_numpy())
    return ok & np.isfinite(feat["z"].to_numpy(float)) if day0 else ok


def qualify(feat: pd.DataFrame, band: str = "mid", volume: bool = True) -> pd.DataFrame:
    """The eligible events with their cut-offs and ``qualifies``. Cut-offs: 90th percentile of z
    and median of V over the eligible events whose day 0 lies in the 252 sessions before."""
    sig = CONFIG["signal"]
    e = feat[eligible(feat, band)].sort_values(["pos", "ticker"], kind="stable")
    e = e.reset_index(drop=True)
    pos, z, v = e["pos"].to_numpy(int), e["z"].to_numpy(float), e["v"].to_numpy(float)
    z_cut, v_cut, count = (np.full(len(e), np.nan) for _ in range(3))
    for day in np.unique(pos):
        lo = np.searchsorted(pos, day - sig["reference_sessions"], side="left")
        hi = np.searchsorted(pos, day, side="left")
        rows = slice(hi, np.searchsorted(pos, day, side="right"))
        count[rows] = hi - lo
        if hi - lo < sig["min_reference_events"]:
            continue
        z_cut[rows] = np.percentile(z[lo:hi], sig["z_percentile"])
        seen = v[lo:hi][np.isfinite(v[lo:hi])]
        if len(seen):
            v_cut[rows] = np.percentile(seen, sig["v_percentile"])
    e["z_cut"], e["v_cut"], e["reference"] = z_cut, v_cut, count
    with np.errstate(invalid="ignore"):
        passed = z >= z_cut
        if volume:
            passed &= v >= v_cut
    e["qualifies"] = passed
    return e


def signal(panel, what: str = "qualified", volume: bool = True, band: str = "mid"
           ) -> pd.DataFrame:
    """The decision as a frame dated day 0 (for the look-ahead probe): the z of every event that
    qualifies (``what="qualified"``), or the z or V of every eligible event."""
    table = qualify(features(panel), band, volume)
    if what == "qualified":
        table = table[table["qualifies"]]
    value = "v" if what == "v" else "z"
    table = table[np.isfinite(table[value].to_numpy(float))]
    out = table.pivot_table(index="available", columns="col", values=value, aggfunc="first")
    out.index, out.columns.name = pd.DatetimeIndex(out.index), None
    return out


# -------------------------------------------------------------------------- orders, slots
def orders(qualified: pd.DataFrame, index: pd.DatetimeIndex, hold: int,
           entry_day: int = 1) -> pd.DataFrame:
    """One order per qualifying event: bought at the close of day ``entry_day`` (1: the rule;
    0: the labelled upper bound), sold ``hold`` sessions later. Highest z first, ties by ticker.

    The engine refuses an entry on the signal day, so the upper bound gives the session before
    day 0 as ``signal_date``; its runs are labelled lag 0 in the registry.
    """
    q = qualified[qualified["qualifies"].to_numpy()]
    q = q[(q["pos"] + entry_day < len(index)).to_numpy()]
    q = q.sort_values(["pos", "ticker", "cik"], kind="stable")
    pos = q["pos"].to_numpy(int)
    signal_pos = pos if entry_day >= 1 else pos - 1
    day0 = pd.DatetimeIndex(q["available"]).strftime("%Y%m%d")
    return pd.DataFrame({
        "id": [f"{c}:{d}" for c, d in zip(q["cik"], day0, strict=True)],
        "symbol": q["col"].to_numpy(), "side": "long", "weight": 1.0 / SLOTS,
        "priority": -q["z"].to_numpy(float), "signal_date": index[signal_pos],
        "entry_date": index[pos + entry_day], "entry_at": "close", "exit_at": "close",
        "hold_days": int(hold), "setup": q["cik"].to_numpy(),
    }).reset_index(drop=True)


class _SlotBook(events._Book):
    """The engine's book with the one rule it does not have: a company already held is not
    bought again. With ``capital`` an entry is cut to whole shares at the raw close."""

    def configure(self, raw: np.ndarray | None, capital: float | None) -> None:
        self.raw, self.capital = raw, capital
        self.taken: dict = {}

    def entries(self, orders, at_open, max_gross, max_positions):
        due = sorted((o for o in orders if o.entry_open == at_open),
                     key=lambda o: (o.priority, o.signal, o.row))
        for o in due:
            if o.setup in {p.order.setup for p in self.positions}:
                self.reject(o, "company held")
                continue
            if self.capital:
                price = self.raw[self.i, o.j]
                if np.isfinite(price) and price > 0:
                    account = self.capital * self.nav_start
                    whole = np.floor(o.weight * account / price)
                    if whole < 1:
                        self.reject(o, "less than one share")
                        continue
                    o = dataclasses.replace(o, weight=float(whole * price / account))
            before = len(self.positions)
            super().entries([o], at_open, max_gross, max_positions)
            if len(self.positions) > before:
                self.taken[o.oid] = o.weight


def take(panel, trades: pd.DataFrame, costs: engine.Costs, *, cash: str,
         delisting: dict | None, max_positions: int = SLOTS,
         max_gross: float = CONFIG["book"]["max_gross"], capital: float | None = None
         ) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Which orders get a slot: ``(orders taken, with their weights; orders not taken, with the
    reason)``. A dry pass through the engine's own day loop (same prices, costs, delistings,
    ``missing="hold"``), with the company rule added. No performance leaves this function: the
    orders taken are then run, and registered, through ``bench.events.run_events``.
    """
    calendar, names = panel.prices.index, list(panel.prices.columns)
    start, end = engine.eval_window(calendar, panel.eval_start, panel.eval_end)
    costs = engine.costs_for(panel, costs)
    listed = events._orders(trades, calendar, names)
    used = np.isin(names, [o.symbol for o in listed])
    close = panel.prices.to_numpy(float)
    delist_day, delist_ret = engine.delisting_table(close, names, delisting)
    bars = {key: close for key in ("open", "high", "low", "close")}   # only close fills
    book = _SlotBook(calendar, names, close, bars, costs.array("bps", names, used), "hold", start)
    raw = None
    if capital:
        raw = panel.extra["raw"].reindex(index=calendar, columns=names).to_numpy(float)
    book.configure(raw, capital)
    events._walk(book, listed, panel.rf.to_numpy(float), np.zeros(len(names)),
                 costs.financing_spread / panel.ppy, cash == "tbill", delist_day, delist_ret,
                 max_gross, max_positions, end)
    taken = trades[trades["id"].isin(book.taken)].copy()
    taken["weight"] = taken["id"].map(book.taken).astype(float)
    refused = pd.DataFrame(book.rejected, columns=["id", "symbol", "entry_date", "reason"])
    return taken.reset_index(drop=True), refused


# ----------------------------------------------------------------------------- delisting
def delisting_map(table: pd.DataFrame, bound: str | None = None) -> dict:
    """``{series: return}`` for the engine: the rule's return, or one of the two bounds."""
    if bound is None:
        return dict(zip(table["symbol"], table["ret"].astype(float), strict=True))
    value = float(CONFIG["delisting"]["bounds"][bound])
    return {symbol: value for symbol in table["symbol"]}


def held_values(part: np.ndarray, first: int, delist_day: np.ndarray,
                delist_ret: np.ndarray) -> np.ndarray:
    """Value of one unit bought at the first row of ``part`` (levels of the days ``first``
    onwards, days x series): a missing close carries the last one; from its delisting day on a
    series is worth its last close times (1 + return)."""
    part = pd.DataFrame(part).ffill().to_numpy(copy=True)
    last = first + len(part) - 1
    for j in np.flatnonzero((delist_day > first) & (delist_day <= last)):
        if np.isfinite(delist_ret[j]):
            day = int(delist_day[j]) - first
            part[day:, j] = part[day - 1, j] * (1.0 + delist_ret[j])
    with np.errstate(divide="ignore", invalid="ignore"):
        return part / part[0]


# ------------------------------------------------------------------------------ baseline
def month_ends(index: pd.DatetimeIndex) -> np.ndarray:
    """Positions whose next session lies in another month (the last position is left out: what
    follows it is not known)."""
    months = index.to_period("M")
    return np.flatnonzero(months[1:] != months[:-1])


def members(panel, at: int, band: str = "mid") -> list[str]:
    """The baseline's series at the close of position ``at``: companies with a calendar release
    in the past 400 days (the latest one's ticker), eligible with ``at`` as session -1."""
    index = panel.prices.index
    table = panel.extra["events"]
    day = index[at]
    since = day - pd.Timedelta(days=CONFIG["baseline"]["release_days"])
    recent = table[(table["available"] <= day) & (table["available"] > since)
                   & table["ticker"].notna() & table["cik"].notna()]
    latest = recent.sort_values(["available", "accession"], kind="stable").drop_duplicates(
        "cik", keep="last")
    pos = np.full(len(latest), at)
    col, _ = resolve(latest["ticker"].to_numpy(), pos, panel.extra["raw"],
                     panel.extra["mismatch"], identity_offset=0)
    found = np.array([c is not None for c in col], dtype=bool)
    if at + 1 >= len(index) or not found.any():
        return []
    got = measure(panel, col[found], pos[found] + 1, day0=False)
    got["col"] = col[found]
    return sorted(set(got["col"][eligible(got, band, day0=False)]))


def universe(panel, band: str = "mid", delisting: dict | None = None) -> pd.DataFrame:
    """The equal weight of the universe: members set at each month's last close, equal weight
    from that close, held (drifting) to the next month's last close. Columns ``ret`` (NaN before
    the first month with members) and ``n`` (members held that day). No cost."""
    index, names = panel.prices.index, list(panel.prices.columns)
    level = panel.prices.to_numpy(float)
    delist_day, delist_ret = engine.delisting_table(level, names, delisting)
    spots = {name: j for j, name in enumerate(names)}
    ends = month_ends(index)
    ret, count = np.full(len(index), np.nan), np.zeros(len(index))
    for k, at in enumerate(ends):
        last = int(ends[k + 1]) if k + 1 < len(ends) else len(index) - 1
        held = [spots[c] for c in members(panel, int(at), band)]
        if not held:
            continue
        value = held_values(level[int(at):last + 1][:, held], int(at), delist_day[held],
                            delist_ret[held])
        total = value.mean(axis=1)
        ret[at + 1:last + 1] = total[1:] / total[:-1] - 1.0
        count[at + 1:last + 1] = len(held)
    return pd.DataFrame({"ret": ret, "n": count}, index=index)


def at_exposure(ret: pd.Series, exposure: pd.Series, rf: pd.Series) -> pd.Series:
    """``ret`` held at the book's start-of-day exposure, the rest in T-bills (total return)."""
    if ret.reindex(exposure.index).isna().any():
        raise ValueError("the comparison has no return on a day of the book")
    e = exposure.clip(upper=1.0)
    return e * ret.reindex(e.index) + (1.0 - e) * rf.reindex(e.index)


# ------------------------------------------------------------------------ per-event reading
def event_returns(panel, qualified: pd.DataFrame, base: pd.Series, horizons,
                  delisting: dict | None, entry_day: int = 1) -> pd.DataFrame:
    """For every qualifying event (taken by the book or not): the return from the close of day
    ``entry_day`` over each horizon, the fully invested baseline's over the same sessions and the
    difference (``x<h>``). NaN where the horizon ends after the data or the entry has no price."""
    index, names = panel.prices.index, list(panel.prices.columns)
    level = panel.prices.to_numpy(float)
    delist_day, delist_ret = engine.delisting_table(level, names, delisting)
    spots = {name: j for j, name in enumerate(names)}
    q = qualified[qualified["qualifies"].to_numpy()].reset_index(drop=True)
    out = q[["available", "cik", "ticker", "col", "pos", "z", "v"]].copy()
    out["week"] = pd.DatetimeIndex(q["available"]).to_period("W").astype(str)
    growth = np.concatenate([[0.0], np.nancumsum(np.log1p(base.reindex(index).to_numpy(float)))])
    known = base.reindex(index).notna().to_numpy()
    filled = pd.DataFrame(level).ffill().to_numpy()
    last_price = np.where(np.isfinite(level).any(axis=0),
                          len(level) - 1 - np.argmax(np.isfinite(level)[::-1], axis=0), -1)
    entry = q["pos"].to_numpy(int) + entry_day
    col = np.array([spots[c] for c in q["col"]], dtype=int)
    inside = entry < len(index)
    safe = np.where(inside, entry, 0)
    bought = np.where(inside, level[safe, col], np.nan)
    for h in horizons:
        done = safe + h
        ok = inside & (done < len(index)) & np.isfinite(bought)
        at = np.where(ok, done, 0)
        sold = filled[at, col]
        ended, haircut = delist_day[col], delist_ret[col]
        gone = ok & (ended > safe) & (ended <= at) & np.isfinite(haircut)
        sold = np.where(gone, level[np.maximum(last_price[col], 0), col] * (1 + haircut), sold)
        with np.errstate(divide="ignore", invalid="ignore"):
            own = np.where(ok, sold / bought - 1.0, np.nan)
        whole = np.array([known[a + 1:b + 1].all() for a, b in zip(safe, at, strict=True)],
                         dtype=bool)
        bench = np.where(ok & whole, np.expm1(growth[at + 1] - growth[safe + 1]), np.nan)
        out[f"r{h}"], out[f"b{h}"], out[f"x{h}"] = own, bench, own - bench
    return out


def cluster_mean(x, groups) -> dict:
    """Mean of ``x`` with a standard error clustered by ``groups``."""
    frame = pd.DataFrame({"x": np.asarray(x, dtype=float), "g": np.asarray(groups)}).dropna()
    n, mean = len(frame), float(frame["x"].mean()) if len(frame) else np.nan
    sums = (frame["x"] - mean).groupby(frame["g"]).sum().to_numpy() if n else np.zeros(0)
    g = len(sums)
    if g < 2:
        return {"n": n, "clusters": g, "mean": mean, "se": np.nan, "t": np.nan}
    se = float(np.sqrt(g / (g - 1) * (sums ** 2).sum()) / n)
    return {"n": n, "clusters": g, "mean": mean, "se": se,
            "t": mean / se if se > 0 else np.nan, "median": float(frame["x"].median()),
            "share_positive": float((frame["x"] > 0).mean())}


# ----------------------------------------------------------------------------- replication
def published_series(deciles: pd.DataFrame) -> pd.DataFrame:
    """The replication reading of one weighting: top decile minus the mean of the ten deciles,
    with the first sessions of every month set to zero. Columns ``before_cost``, ``cost`` (the
    stated yearly cost spread over the evaluated days) and ``evaluated``."""
    cfg = CONFIG["osap"]
    ports = [f"{k:02d}" for k in range(1, 11)]
    absent = [p for p in ports if p not in deciles.columns]
    if absent:
        raise ValueError(f"deciles missing: {absent}")
    spread = deciles[cfg["top"]] - deciles[ports].mean(axis=1, skipna=False)
    months = spread.index.to_period("M")
    rank = pd.Series(np.arange(len(spread)), index=spread.index).groupby(months).rank()
    evaluated = (rank > cfg["skip_sessions"]).to_numpy() & spread.notna().to_numpy()
    return pd.DataFrame({"before_cost": np.where(evaluated, spread.fillna(0.0), 0.0),
                         "cost": np.where(evaluated, cfg["cost_a_year"] / 252.0, 0.0),
                         "evaluated": evaluated}, index=spread.index)
