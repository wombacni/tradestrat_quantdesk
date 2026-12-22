"""Independent re-implementation of ``mom_div`` from its pre-registration text alone.

Development period only (nothing after 2021-12-31 is read into any calculation). No code of the
test bench is used: data handling, signals and engine are written here. The rule is frozen in
``docs/research/next-level/prereg/mom_div.md`` (with CLARIFICATIONS C5); the constants below
repeat it and are not to be tuned.

Timing: a fill day F uses data through the session before it (index ``i`` = F-1), trades at the
close of F and earns from the next session.

Two versions of the 20M liquidity filter: adjusted close x volume (the text as first frozen, the
default here) and traded dollar volume (``--traded``, clarification C11, the deciding one).

Run (from the repository root):
    QUANTDESK_STORE=<store> PYTHONPATH=scripts/nl/data:. python scripts/nl/reimpl_mom_div/reimpl.py
"""

from __future__ import annotations

import argparse
import sys
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import loaders_store_audit as audit
import loaders_xasset as xasset
import numpy as np
import pandas as pd
import splits
import yaml
from scipy.stats import rankdata

REPO = Path(__file__).resolve().parents[3]
STORE = audit.ext_root().parent
OUT = audit.ext_root() / "_reimpl" / "mom_div"
CORRECTIONS = REPO / "scripts" / "nl" / "tests_mom_div" / "price_corrections.yaml"
SPINOFF_TICKERS = ("DHR", "XRX", "EXPE", "VTR", "JCI", "DD", "ETN", "DLX", "CNP")  # C5.1

DEV_START = pd.Timestamp("2005-01-03")
DEV_END = pd.Timestamp("2021-12-31")
WARMUP = pd.Timestamp("2004-01-01")

FILL_SESSIONS = (1, 6, 11, 16)          # one tranche each
SIGNALS = ("raw", "raw_plus_residual")
NAMES = (30, 50, 100)
LOOKBACKS = (63, 126, 252)
SKIP = 21
BLOCK, N_BLOCKS = 21, 36
MIN_RAW_CLOSE = 5.0
MIN_DOLLAR_VOLUME = 20e6
DV_WINDOW = 60
MIN_CLOSES = 253
ETFS = ("SPY", "IWM", "IWD", "IWF")
COST_BPS = 5.0
FINANCING_SPREAD = 0.025                # protocol amendment A1
DELIST_RETURN = -0.30
PPY = 252


@dataclass
class Market:
    """Arrays on the session calendar (date x ticker, columns sorted by ticker)."""

    dates: pd.DatetimeIndex
    tickers: list[str]
    adj: np.ndarray            # adjusted close, corrected; NaN = no price
    raw: np.ndarray            # close as traded
    dv_median: np.ndarray      # 60-session median of adj x volume
    n_closes: np.ndarray       # closes up to and including the row
    rf: np.ndarray             # T-bill return earned from the previous close to this close
    etf: np.ndarray            # date x (SPY, IWM, IWD, IWF) total-return levels


# ------------------------------------------------------------------------------------ data
def tbill(rates_pct: pd.Series, idx: pd.DatetimeIndex) -> np.ndarray:
    """Daily T-bill return: annual rate (percent) known at the previous session, actual/360."""
    on_day = rates_pct.reindex(idx.union(rates_pct.index)).ffill().reindex(idx)
    days = idx.to_series().diff().dt.days.fillna(1.0).to_numpy()
    return np.nan_to_num(on_day.shift(1).to_numpy() / 100.0 * days / 360.0)


def apply_set_return(df: pd.DataFrame, date: pd.Timestamp, value: float) -> pd.DataFrame:
    """Make the close-to-close return of ``date`` equal ``value``: earlier closes are scaled."""
    k = df.index.get_loc(date)
    factor = (df["close"].iat[k] / df["close"].iat[k - 1]) / (1.0 + value)
    out = df.copy()
    out.iloc[:k, out.columns.get_loc("close")] *= factor
    return out


def load_corrections() -> list[dict]:
    rows = yaml.safe_load(CORRECTIONS.read_text())["corrections"]
    rows = [r for r in rows if r["ticker"] in SPINOFF_TICKERS]
    assert len(rows) == len(SPINOFF_TICKERS)
    assert all(r["action"] in ("set_return", "neutral") for r in rows)
    return rows


def read_stock(ticker: str, fixes: list[dict]) -> pd.DataFrame | None:
    path = STORE / "daily" / f"{ticker}.parquet"
    if not path.exists():
        return None
    df = pd.read_parquet(path, columns=["close", "close_raw", "volume"]).astype(float)
    df = df[df.index <= DEV_END]
    for r in fixes:
        if r["ticker"] == ticker and pd.Timestamp(r["date"]) in df.index:
            df = apply_set_return(df, pd.Timestamp(r["date"]), float(r["value"]))
    return df if len(df) else None


def build_market(dates: pd.DatetimeIndex, frames: dict[str, pd.DataFrame], rf: np.ndarray,
                 etf: np.ndarray, dollar_volume: pd.DataFrame | None = None) -> Market:
    """``dollar_volume`` (date x ticker) replaces adjusted close x volume in the 20M filter."""
    tickers = sorted(frames)

    def wide(col):
        return pd.DataFrame({t: frames[t][col] for t in tickers}).reindex(dates)

    adj = wide("close")
    dv = adj * wide("volume") if dollar_volume is None else dollar_volume[tickers].reindex(dates)
    return Market(
        dates=dates, tickers=tickers, adj=adj.to_numpy(), raw=wide("close_raw").to_numpy(),
        dv_median=dv.rolling(DV_WINDOW, min_periods=1).median().to_numpy(),
        n_closes=adj.notna().cumsum().to_numpy(), rf=rf, etf=etf)


def session_calendar() -> pd.DatetimeIndex:
    spy = pd.read_parquet(STORE / "daily" / "SPY.parquet", columns=["close"])
    return pd.DatetimeIndex(spy.index[spy.index <= DEV_END])


def traded_dollar_volume(tickers: list[str]) -> tuple[pd.DataFrame, pd.DataFrame, list, list]:
    """Clarification C11: close_raw x volume / (split ratios after the day), date x ticker.

    ``close`` and ``close_raw`` are read over the whole file to find the splits; ``volume`` only up
    to the end of the development period. Returns dollar volume, factor, split events and the
    segments the volume could not confirm, all cut at ``DEV_END``.
    """
    dates = session_calendar()
    dv, factor, events, unresolved = {}, {}, [], []
    for t in tickers:
        path = STORE / "daily" / f"{t}.parquet"
        if not path.exists():
            continue
        px = pd.read_parquet(path, columns=["close", "close_raw"]).astype(float)
        vol = pd.read_parquet(path, columns=["volume"], filters=[("date", "<=", DEV_END)])
        vol = vol["volume"].astype(float)
        if not len(vol):
            continue
        assert vol.index.max() <= DEV_END and vol.index.equals(px.index[:len(vol)])
        res = splits.split_factor(px.index.to_numpy(), px["close"].to_numpy(),
                                  px["close_raw"].to_numpy(), vol.to_numpy())
        factor[t] = pd.Series(res.factor, index=vol.index)
        dv[t] = px["close_raw"].iloc[:len(vol)] * vol / factor[t]
        events += [{"ticker": t, **e} for e in res.events
                   if pd.Timestamp(e["date"]) <= DEV_END]
        unresolved += [{"ticker": t, **u, "to": min(pd.Timestamp(u["to"]), DEV_END)}
                       for u in res.unresolved if pd.Timestamp(u["from"]) <= DEV_END]
    return (pd.DataFrame(dv).reindex(dates), pd.DataFrame(factor).reindex(dates), events,
            unresolved)


def load_market(tickers: list[str], *, corrections: bool = True, blank_bad: bool = False,
                dollar_volume: pd.DataFrame | None = None) -> Market:
    dates = session_calendar()
    fixes = load_corrections() if corrections else []
    frames = {t: f for t in tickers if (f := read_stock(t, fixes)) is not None}
    if blank_bad:                       # alternative reading only
        for r in audit.bad_price_ranges("exclude").itertuples():
            if r.ticker in frames:
                f = frames[r.ticker]
                frames[r.ticker] = f[(f.index < r.start) | (f.index > r.end)]
    rates = pd.read_csv(STORE / "meta" / "rates.csv", parse_dates=["date"], index_col="date")
    etf = xasset.load_etf_panel("adj_close", list(ETFS), end=str(DEV_END.date()))
    etf = etf.reindex(dates)[list(ETFS)].to_numpy()
    return build_market(dates, frames, tbill(rates["dtb3"], dates), etf, dollar_volume)


# -------------------------------------------------------------------------------- calendar
def fill_days(dates: pd.DatetimeIndex) -> list[tuple[int, int]]:
    """(row of the fill day, tranche 1..4): sessions 1, 6, 11, 16 of each month from 2004."""
    number = pd.Series(1, index=dates).groupby([dates.year, dates.month]).cumsum().to_numpy()
    return [(t, FILL_SESSIONS.index(number[t]) + 1) for t in range(len(dates))
            if dates[t] >= WARMUP and number[t] in FILL_SESSIONS]


def month_end_days(dates: pd.DatetimeIndex) -> list[int]:
    """Rows of the last session of each month from 2004."""
    rows = pd.Series(np.arange(len(dates)), index=dates)
    last = rows.groupby([dates.year, dates.month]).max().to_numpy()
    return [int(t) for t in last if dates[t] >= WARMUP]


# --------------------------------------------------------------------------------- signals
def eligible(m: Market, i: int, members: list[str]) -> np.ndarray:
    """Columns that pass the universe filters with data through row ``i`` (= F-1)."""
    col = {t: k for k, t in enumerate(m.tickers)}
    c = np.array(sorted(col[t] for t in members if t in col), dtype=int)
    if i < max(LOOKBACKS):
        return c[:0]
    ok = (m.n_closes[i, c] >= MIN_CLOSES) & (m.raw[i, c] > MIN_RAW_CLOSE)
    ok &= m.dv_median[i, c] > MIN_DOLLAR_VOLUME
    for back in (0, SKIP, *LOOKBACKS):  # a close at F-1 and at every point the signal reads
        ok &= np.isfinite(m.adj[i - back, c])
    return c[ok]


def percentile(x: np.ndarray) -> np.ndarray:
    """Average rank / number of names; higher value, higher percentile."""
    return rankdata(x, method="average") / len(x)


def raw_score(m: Market, i: int, c: np.ndarray) -> np.ndarray:
    """Mean of the percentile ranks of P(F-1-21)/P(F-1-L) - 1, L = 63, 126, 252."""
    end = m.adj[i - SKIP, c]
    ranks = [percentile(end / m.adj[i - lb, c] - 1.0) for lb in LOOKBACKS]
    return np.round(np.mean(ranks, axis=0), 12)       # rounding keeps exact ties exact


def residual_momentum(m: Market, i: int, c: np.ndarray) -> np.ndarray:
    """Sum / sample sd of the residuals of blocks 2..12; NaN without all 36 blocks."""
    out = np.full(len(c), np.nan)
    if i - BLOCK * N_BLOCKS < 0:
        return out
    edges = i - BLOCK * np.arange(N_BLOCKS + 1)       # edges[0] = F-1, block k = k-th back
    px = m.adj[np.ix_(edges, c)]
    full = np.isfinite(px).all(axis=0)
    if not full.any():
        return out
    bills = np.array([np.prod(1.0 + m.rf[edges[k + 1] + 1:edges[k] + 1]) - 1.0
                      for k in range(N_BLOCKS)])
    etf = m.etf[edges]
    assert np.isfinite(etf).all(), "ETF factor price missing"
    spy, iwm, iwd, iwf = (etf[:-1] / etf[1:] - 1.0).T
    x = np.column_stack([np.ones(N_BLOCKS), spy - bills, iwm - spy, iwd - iwf])
    y = px[:-1, full] / px[1:, full] - 1.0 - bills[:, None]
    resid = y - x @ np.linalg.lstsq(x, y, rcond=None)[0]
    used = resid[1:12]                                # blocks 2 to 12, the latest skipped
    out[full] = used.sum(axis=0) / used.std(axis=0, ddof=1)
    return out


def residual_percentile(resid: np.ndarray, *, valid_only: bool = False) -> np.ndarray:
    """Percentile of residual momentum; a name without it gets the median rank.

    Default: the missing names take the median score and all eligible names are ranked
    (average rank / eligible). ``valid_only`` (alternative reading): ranked among the names with
    a score, the others get the median of those percentiles.
    """
    have = np.isfinite(resid)
    if not have.any():
        return np.full(len(resid), 0.5)
    if valid_only:
        out = np.empty(len(resid))
        out[have] = percentile(resid[have])
        out[~have] = np.median(out[have])
        return out
    return percentile(np.where(have, resid, np.median(resid[have])))


def scores(m: Market, i: int, c: np.ndarray, *, valid_only: bool = False) -> dict:
    raw = raw_score(m, i, c)
    resid = residual_momentum(m, i, c)
    mix = 0.5 * percentile(raw) + 0.5 * residual_percentile(resid, valid_only=valid_only)
    return {"raw": raw, "raw_plus_residual": np.round(mix, 12), "residual_momentum": resid}


def ranking(score: np.ndarray, c: np.ndarray) -> list[int]:
    """Columns from best to worst; ties by ticker (columns are in ticker order)."""
    return [int(k) for k in c[np.lexsort((c, -score))]]


def renew(held: list[int], ranked: list[int], n: int) -> list[int]:
    """Keep a holding ranked within 2n, fill up with the best names not held."""
    band = set(ranked[:2 * n])
    keep = [k for k in held if k in band]
    have = set(keep)
    return keep + [k for k in ranked if k not in have][:n - len(keep)]


# -------------------------------------------------------------------------------- targets
def strategy_targets(m: Market, members_on, *, valid_only: bool = False) -> dict:
    """Targets of the six cells and of the equal-weight benchmark, all keyed by fill row."""
    cells = [(s, n) for s in SIGNALS for n in NAMES]
    lists = {c: {j: [] for j in range(1, len(FILL_SESSIONS) + 1)} for c in cells}
    targets = {f"{s}_n{n}": {} for s, n in cells} | {"ew": {}}
    list_rows, score_rows, elig_rows = [], [], []
    size = len(m.tickers)
    col = {t: k for k, t in enumerate(m.tickers)}
    has = np.isfinite(m.adj)
    last_price = len(m.dates) - 1 - np.argmax(has[::-1], axis=0)
    for t, tranche in fill_days(m.dates):
        i = t - 1
        members = members_on(m.dates[i])
        c = eligible(m, i, members)
        sc = scores(m, i, c, valid_only=valid_only)
        ranked = {s: ranking(sc[s], c) for s in SIGNALS}
        for s, n in cells:
            name = f"{s}_n{n}"
            new = renew(lists[s, n][tranche], ranked[s], n)
            lists[s, n][tranche] = new
            w = np.zeros(size)
            for held in lists[s, n].values():
                w[held] += 1.0 / (len(FILL_SESSIONS) * n)
            w[last_price < t] = 0.0                                # delisted: cash
            targets[name][t] = w
            pos = {k: r for r, k in enumerate(ranked[s], 1)}
            list_rows += [(name, m.dates[t], tranche, m.tickers[k], pos[k]) for k in new]
        w = np.zeros(size)
        if len(c):
            w[c] = 1.0 / len(c)
        targets["ew"][t] = w
        rank_raw = {k: r for r, k in enumerate(ranked["raw"], 1)}
        rank_mix = {k: r for r, k in enumerate(ranked["raw_plus_residual"], 1)}
        score_rows += [
            (m.dates[t], m.tickers[k], sc["raw"][a], sc["residual_momentum"][a],
             sc["raw_plus_residual"][a], rank_raw[int(k)], rank_mix[int(k)])
            for a, k in enumerate(c)]
        priced = sum(bool(has[i, col[x]]) for x in members if x in col)
        elig_rows.append((m.dates[t], tranche, len(members), priced, len(c),
                          int(np.isfinite(sc["residual_momentum"]).sum())))
    return {
        "targets": targets,
        "lists": pd.DataFrame(list_rows,
                              columns=["cell", "fill_date", "tranche", "ticker", "rank"]),
        "scores": pd.DataFrame(score_rows, columns=[
            "fill_date", "ticker", "raw", "residual_momentum", "raw_plus_residual",
            "rank_raw", "rank_raw_plus_residual"]),
        "eligibility": pd.DataFrame(elig_rows, columns=[
            "fill_date", "tranche", "members", "members_with_price", "eligible",
            "with_36_blocks"]),
    }


def five_name_targets(m: Market, members_on) -> tuple[dict, pd.DataFrame]:
    """``mom_rot_sp500`` at lag 1: month end, 6-1 return, top 5, inverse 63-day volatility."""
    ret = pd.DataFrame(m.adj).pct_change(fill_method=None)
    vol = ret.rolling(63, min_periods=40).std().to_numpy()
    col = {t: k for k, t in enumerate(m.tickers)}
    targets, rows = {}, []
    for t in month_end_days(m.dates):
        i = t - 1
        c = np.array(sorted(col[x] for x in members_on(m.dates[i]) if x in col), dtype=int)
        ok = np.isfinite(m.adj[i, c]) & np.isfinite(m.adj[i - 21, c])
        c = c[ok & np.isfinite(m.adj[i - 126, c])]
        top = ranking(m.adj[i - 21, c] / m.adj[i - 126, c] - 1.0, c)[:5]
        inv = 1.0 / vol[i, top]
        inv = np.where(np.isfinite(inv), inv, np.nanmean(inv))
        w = np.zeros(len(m.tickers))
        w[top] = inv / inv.sum() * (len(top) / 5)
        targets[t] = w
        rows += [("five_name", m.dates[t], 1, m.tickers[k], r) for r, k in enumerate(top, 1)]
    return targets, pd.DataFrame(rows, columns=["cell", "fill_date", "tranche", "ticker", "rank"])


# ---------------------------------------------------------------------------------- engine
def returns_and_delisting(adj: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Daily returns (a missing price is carried), has-a-price mask, delisting row per column.

    A series that ends before the last row books ``DELIST_RETURN`` on the next session
    (-1 = never).
    """
    has = np.isfinite(adj)
    px = pd.DataFrame(adj).ffill()
    ret = px.pct_change(fill_method=None).fillna(0.0).to_numpy().copy()
    last = len(adj) - 1 - np.argmax(has[::-1], axis=0)
    gone = np.where(has.any(axis=0) & (last < len(adj) - 1), last + 1, -1)
    for k in np.flatnonzero(gone >= 0):
        ret[gone[k], k] = DELIST_RETURN
    return ret, has, gone


def simulate(ret: np.ndarray, has: np.ndarray, gone: np.ndarray, rf: np.ndarray,
             targets: dict[int, np.ndarray], cost_bps: float,
             tolerance: float = 0.0) -> pd.DataFrame:
    """One path from the first fill on. Weights drift; a fill trades to target at the close.

    A name without a price on the fill day is not traded. Idle cash earns the T-bill, a debit
    pays T-bill plus the spread. ``tolerance`` (alternative reading of the five-name book): a
    name that stays held is resized only if off by more than this share of its target.
    """
    first = min(targets)
    w = np.zeros(ret.shape[1])
    out = np.full((len(ret), 6), np.nan)
    for t in range(first, len(ret)):
        long = w.sum()
        cash, debit = max(0.0, 1.0 - long), max(0.0, long - 1.0)
        gross = float(w @ ret[t]) + cash * rf[t]
        pre = gross - debit * (rf[t] + FINANCING_SPREAD / PPY)
        drifted = w * (1.0 + ret[t]) / (1.0 + pre)
        drifted[gone == t] = 0.0                      # proceeds to cash, no cost
        turn = 0.0
        if t in targets:
            new = np.where(has[t], targets[t], drifted)
            if tolerance:
                small = (new > 0) & (drifted > 0) & (np.abs(new - drifted) < tolerance * new)
                new = np.where(small, drifted, new)
            turn = float(np.abs(new - drifted).sum())
        else:
            new = drifted
        cost = turn * cost_bps / 1e4
        out[t] = ((1.0 + pre) * (1.0 - cost) - 1.0, gross, turn, cost, long,
                  np.count_nonzero(w > 1e-12))
        w = new
    cols = ["net", "gross", "turnover", "cost", "exposure", "n_pos"]
    return pd.DataFrame(out, columns=cols)


def run(m: Market, members_on, *, valid_only: bool = False, tolerance: float = 0.0) -> dict:
    res = strategy_targets(m, members_on, valid_only=valid_only)
    five, five_lists = five_name_targets(m, members_on)
    res["targets"]["five_name"] = five
    res["lists"] = pd.concat([res["lists"], five_lists], ignore_index=True)
    ret, has, gone = returns_and_delisting(m.adj)
    paths = {}
    for name, tg in res["targets"].items():
        sim = simulate(ret, has, gone, m.rf, tg, 0.0 if name == "ew" else COST_BPS,
                       tolerance if name == "five_name" else 0.0)
        sim.index = m.dates
        paths[name] = sim.loc[DEV_START:DEV_END]
    res["paths"] = paths
    res["delisted"] = [m.tickers[k] for k in np.flatnonzero(gone >= 0)]
    return res


def daily_frame(res: dict, m: Market) -> pd.DataFrame:
    rf = pd.Series(m.rf, index=m.dates).loc[DEV_START:DEV_END]
    cells = [f"{s}_n{n}" for s in SIGNALS for n in NAMES]
    net = pd.DataFrame({k: v["net"] for k, v in res["paths"].items()})
    net["grid_average"] = net[cells].mean(axis=1)
    order = [*cells, "grid_average", "five_name", "ew"]
    out = pd.DataFrame(index=rf.index)
    for name in order:
        out[f"net_{name}"] = net[name]
        out[f"excess_{name}"] = net[name] - rf
    out["rf"] = rf
    out.index.name = "date"
    return out


# ---------------------------------------------------------------------------------- report
def stats(daily: pd.DataFrame, res: dict, start: str | None = None) -> pd.DataFrame:
    d = daily.loc[start:] if start else daily
    rows = {}
    for col in [c for c in d.columns if c.startswith("net_")]:
        name = col[4:]
        net, ex = d[col], d[f"excess_{name}"]
        nav = np.concatenate([[1.0], np.cumprod(1.0 + net.to_numpy())])
        row = {"excess_sharpe": ex.mean() / ex.std() * np.sqrt(PPY),
               "vol": net.std() * np.sqrt(PPY),
               "max_drawdown": (nav / np.maximum.accumulate(nav) - 1.0).min(),
               "cagr": nav[-1] ** (PPY / len(net)) - 1.0}
        if name in res["paths"]:
            p = res["paths"][name].loc[d.index[0]:]
            row |= {"turnover_year": p["turnover"].sum() / (len(p) / PPY),
                    "positions": p["n_pos"].mean(), "exposure": p["exposure"].mean(),
                    "max_exposure": p["exposure"].max()}
        rows[name] = row
    return pd.DataFrame(rows).T


def targets_long(res: dict, m: Market) -> pd.DataFrame:
    parts = []
    for name, tg in res["targets"].items():
        for t, w in tg.items():
            k = np.flatnonzero(w)
            parts.append(pd.DataFrame({"cell": name, "fill_date": m.dates[t],
                                       "ticker": np.array(m.tickers)[k], "weight": w[k]}))
    return pd.concat(parts, ignore_index=True)


def compare(base: tuple, other: tuple) -> pd.DataFrame:
    """How far an alternative reading moves targets and daily returns (no performance)."""
    (tl0, d0), (tl1, d1) = base, other
    rows = {}
    for name in tl0["cell"].unique():
        key = ["fill_date", "ticker"]
        a = tl0[tl0.cell == name].set_index(key)["weight"]
        b = tl1[tl1.cell == name].set_index(key)["weight"]
        a, b = a.align(b, fill_value=0.0)
        diff = (a - b).abs()
        dev = diff.index.get_level_values("fill_date") >= DEV_START
        moved = diff[dev].groupby(level="fill_date").sum() / 2.0
        x, y = d0[f"net_{name}"], d1[f"net_{name}"]
        rows[name] = {"mean_weight_moved": moved.mean(), "max_weight_moved": moved.max(),
                      "daily_corr": x.corr(y), "tracking_sd_year": (x - y).std() * np.sqrt(PPY)}
    return pd.DataFrame(rows).T


def all_members(dates: pd.DatetimeIndex, *, recover: bool = True):
    """Cached point-in-time members of every decision date and the union of their tickers."""
    rows = sorted({t - 1 for t, _ in fill_days(dates)} | {t - 1 for t in month_end_days(dates)})
    cache = {dates[i]: audit.clean_members_on(dates[i], "sp500", recover=recover) for i in rows}
    union = sorted({t for v in cache.values() for t in v})
    return cache.__getitem__, union


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--variants", action="store_true",
                    help="also quantify the alternative readings (targets and tracking only)")
    ap.add_argument("--traded", action="store_true",
                    help="C11: liquidity filter on traded dollar volume; writes *_traded files")
    args = ap.parse_args(argv)

    members_on, union = all_members(session_calendar())
    tag, dollars = "", None
    OUT.mkdir(parents=True, exist_ok=True)
    if args.traded:
        tag = "_traded"
        dollars, factor, events, unresolved = traded_dollar_volume(union)
        dollars.to_parquet(OUT / "dollar_volume_traded.parquet")
        factor.to_parquet(OUT / "split_factor_traded.parquet")
        pd.DataFrame(events).to_csv(OUT / "splits_traded.csv", index=False)
        pd.DataFrame(unresolved).to_csv(OUT / "splits_unconfirmed_traded.csv", index=False)
    m = load_market(union, dollar_volume=dollars)
    res = run(m, members_on)
    daily = daily_frame(res, m)
    targets = targets_long(res, m)

    daily.to_parquet(OUT / f"daily{tag}.parquet")
    targets.to_parquet(OUT / f"targets{tag}.parquet", index=False)
    res["lists"].to_parquet(OUT / f"lists{tag}.parquet", index=False)
    res["scores"].to_parquet(OUT / f"scores{tag}.parquet", index=False)
    res["eligibility"].to_csv(OUT / f"eligibility{tag}.csv", index=False)
    pd.concat({k: v for k, v in res["paths"].items()}, names=["cell", "date"]).to_parquet(
        OUT / f"detail{tag}.parquet")
    tables = {start or "dev": stats(daily, res, start)
              for start in (None, "2010-01-01", "2019-01-01")}
    pd.concat(tables, names=["from", "path"]).to_csv(OUT / f"stats{tag}.csv")

    pd.set_option("display.width", 200)
    print(f"sessions {daily.index[0].date()}..{daily.index[-1].date()} ({len(daily)}), "
          f"member tickers {len(union)}, with a file {len(m.tickers)}, "
          f"series ending early: {res['delisted']}")
    for label, table in tables.items():
        print(f"\n== {label} ==\n{table.round(4).to_string()}")
    e = res["eligibility"]
    by_year = e.groupby(e.fill_date.dt.year)[
        ["members", "members_with_price", "eligible", "with_36_blocks"]].mean()
    mins = e.groupby(e.fill_date.dt.year)["eligible"].agg(["min", "max"])
    print("\n== names per fill day, mean by year ==")
    print(by_year.join(mins).round(1).to_string())

    if args.variants:
        base = (targets, daily)

        def show(label, market, fn, **kw):
            alt = run(market, fn, **kw)
            table = compare(base, (targets_long(alt, market), daily_frame(alt, market)))
            table.to_csv(OUT / f"variant_{label}.csv")
            print(f"\n== variant {label} ==\n{table.round(5).to_string()}")

        show("residual_valid_only", m, members_on, valid_only=True)
        show("five_name_tolerance", m, members_on, tolerance=0.05)
        show("blank_bad_ranges", load_market(union, blank_bad=True), members_on)
        show("no_corrections", load_market(union, corrections=False), members_on)
        fn2, union2 = all_members(m.dates, recover=False)
        show("no_recovery", load_market(union2), fn2)


if __name__ == "__main__":
    main()
