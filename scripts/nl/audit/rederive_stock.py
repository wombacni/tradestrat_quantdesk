# ruff: noqa: E501  (audit script, long report lines)
"""Independent re-implementation of two stock-level strategies (audit task C).

sector_rel_resid_mom (lag 1) and qm_parabolic_short, written in plain pandas/numpy from the
documents only (docs/research/sector-relative-plan.md, config/research/sector_relative.yaml,
docs/STRATEGIES.md 3b, config/strategies.yaml). Nothing is imported from quantdesk.

Stages (run from the repo root, QUANTDESK_STORE set, price store read only):
  python scripts/nl/audit/rederive_stock.py first    # text-only reading, writes "first_pass"
  python scripts/nl/audit/rederive_stock.py second   # details taken from the code, "second_pass"
  python scripts/nl/audit/rederive_stock.py diag     # look-ahead, tradability, data checks

The rule details that the text leaves open are parameters (B2_TEXT, PS_TEXT). Output holds no
prices: only dates, symbols, returns of trades/portfolios and aggregates.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
STORE = Path(os.environ.get("QUANTDESK_STORE", "data/store"))
OUT = ROOT / "docs/research/next-level/audit/rederive_stock.json"
SCRATCH = Path(os.environ.get("REDERIVE_SCRATCH", "/private/tmp/claude-501/s/519547233580/scratchpad/rs"))
B2_REC = ROOT / "history/snapshots/local-2026-12-21/sector_rel_resid_mom"
PS_REC = ROOT / "history/snapshots/local-2026-12/qm_parabolic_short"

# Readings of the text where it is silent or ambiguous (first pass).
B2_TEXT = dict(
    theta=0.75,
    theta_exit=0.0,
    cap=0.05,
    drift="shares",  # "positions hold shares and weights drift": w = value / equity
    gap_days=6,  # t-5..t
    min_dv=20e6,
    min_price=5.0,
    min_hist=252,
    min_sector=15,
)
PS_TEXT = dict(
    move_small=3.0,
    move_large=0.5,
    large_dv=2.5e8,
    up_days=3,
    window=20,
    move_end="prev_close",  # move = close(t-1) / lowest low of the 20 days to t-1
    red="down_close",  # first down day: close(t) < close(t-1)
    adr_lag=0,  # ADR through day t
    min_price=5.0,
    min_dv=5e6,
    adr_min=5.0,
    guard_days=60,
    max_stop_adr=1.0,
    min_stop_adr=0.25,
    ma=10,
    risk=0.005,
    pos_cap=0.2,
    max_gross=1.0,
    max_pos=10,
    capital=1e5,
    borrow=0.30,
    priority="mom_pct",
)


# --------------------------------------------------------------------------------- helpers


def sharpe(r) -> float | None:
    r = np.asarray(r, float)
    r = r[~np.isnan(r)]
    if len(r) < 2 or r.std(ddof=1) == 0:
        return None
    return float(r.mean() / r.std(ddof=1) * np.sqrt(252))


def cagr(r) -> float | None:
    r = np.asarray(r, float)
    r = r[~np.isnan(r)]
    if not len(r):
        return None
    return float(np.prod(1 + r) ** (252 / len(r)) - 1)


def max_dd(r) -> float:
    eq = np.cumprod(1 + np.asarray(r, float))
    return float((eq / np.maximum.accumulate(eq) - 1).min())


def compare(mine: pd.Series, rec: pd.Series) -> dict:
    j = pd.concat([mine.rename("m"), rec.rename("r")], axis=1, join="inner").dropna()
    d = j.m - j.r
    return dict(
        n_days=int(len(j)),
        n_record_days_missing=int(len(rec) - len(j)),
        corr=float(np.corrcoef(j.m, j.r)[0, 1]) if len(j) > 2 and j.m.std() and j.r.std() else None,
        max_abs_diff=float(d.abs().max()),
        mean_abs_diff=float(d.abs().mean()),
        sharpe_mine=sharpe(j.m),
        sharpe_record=sharpe(j.r),
        cagr_mine=cagr(j.m),
        cagr_record=cagr(j.r),
    )


_RAW: dict = {}
_KEEP_RAW = False  # later stages run several variants: keep the frames in memory (float32)


def read_daily(t: str) -> pd.DataFrame | None:
    if t in _RAW:
        return _RAW[t].astype("float64")
    p = STORE / "daily" / f"{t}.parquet"
    if not p.exists():
        return None
    d = pd.read_parquet(p)
    if _KEEP_RAW:
        _RAW[t] = d.astype("float32")
    return d.astype("float64")


def load_json() -> dict:
    return json.loads(OUT.read_text()) if OUT.exists() else {}


def _clean(o):
    if isinstance(o, dict):
        return {k: _clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_clean(v) for v in o]
    if isinstance(o, (float, np.floating)) and not np.isfinite(o):
        return None
    return o


def save_json(d: dict) -> None:
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(_clean(d), indent=1, default=_js, allow_nan=False) + "\n")


def _js(o):
    if isinstance(o, (np.floating,)):
        return None if np.isnan(o) else float(o)
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.bool_,)):
        return bool(o)
    if isinstance(o, pd.Timestamp):
        return o.strftime("%Y-%m-%d")
    raise TypeError(type(o))


# ------------------------------------------------------------- B2: sector-relative momentum


def translate_membership(m: pd.DataFrame) -> pd.DataFrame:
    """Code (refdata.apply_ticker_changes): relabel renamed members with the ticker the store
    serves and drop rows of reused symbols, from config/ticker_changes.yaml."""
    import yaml

    cfg = yaml.safe_load((ROOT / "config/ticker_changes.yaml").read_text())
    far = pd.Timestamp("2200-01-01")
    out = [dict(ticker=r.ticker, start=r.start, end=far if pd.isna(r.end) else r.end) for r in m.itertuples()]

    def cut(rows, name, lo, hi, new):
        res = []
        for x in rows:
            if x["ticker"] != name:
                res.append(x)
                continue
            if x["start"] < lo:
                res.append(dict(x, end=min(x["end"], lo)))
            if x["end"] > hi:
                res.append(dict(x, start=max(x["start"], hi)))
            a, b = max(x["start"], lo), min(x["end"], hi)
            if a < b and new is not None:
                res.append(dict(ticker=new, start=a, end=b))
        return res

    for r in cfg["symbol_reuse"]:
        out = cut(out, r["ticker"], pd.Timestamp(r["from"]), pd.Timestamp(r["to"]), None)
    for r in cfg["changes"]:
        out = cut(out, r["old"], pd.Timestamp(r["from"]), pd.Timestamp(r["to"]), r["new"])
    res = pd.DataFrame(out)
    res["end"] = res["end"].where(res["end"] != far)
    return res.sort_values(["ticker", "start"]).reset_index(drop=True)


def b2_load(cal_mode: str = "spy", ffill: int = 0, translate: bool = False) -> dict:
    mem = pd.read_csv(STORE / "meta/sp500_membership.csv", parse_dates=["start", "end"])
    if translate:
        mem = translate_membership(mem)
    uni = pd.read_csv(STORE / "meta/universe.csv")
    sector = dict(zip(uni.ticker, uni.sector, strict=True))
    cal = read_daily("SPY").index
    if cal_mode == "union":  # code: union of the dates of members, sector ETFs, SPY and ^VIX
        for t in [
            *sorted(mem.ticker.unique()),
            "XLB",
            "XLC",
            "XLE",
            "XLF",
            "XLI",
            "XLK",
            "XLP",
            "XLRE",
            "XLU",
            "XLV",
            "XLY",
            "_iVIX",
        ]:
            d = read_daily(t)
            if d is not None:
                cal = cal.union(d.index[d.index >= "2000-01-01"])
    cols: dict[str, dict] = {k: {} for k in ("open", "close", "close_raw", "volume")}
    for t in sorted(mem.ticker.unique()):
        d = read_daily(t)
        if d is None:
            continue
        d = d.reindex(cal)
        for k in cols:
            cols[k][t] = d[k]
    w = {k: pd.DataFrame(v, index=cal) for k, v in cols.items()}
    names = list(w["close"].columns)
    member = pd.DataFrame(False, index=cal, columns=names)
    for row in mem.itertuples():
        if row.ticker not in member.columns:
            continue
        m = cal >= row.start
        if pd.notna(row.end):
            m &= cal < row.end
        member.loc[m, row.ticker] = True
    w["member"] = member
    w["dv"] = w["close"] * w["volume"]  # dollar volume before any forward fill
    if ffill:
        w["close"] = w["close"].where(w["close"] > 0).ffill(limit=ffill)
        w["close_raw"] = w["close_raw"].ffill(limit=ffill)
    sec = pd.Series([sector.get(t) for t in names], index=names)
    w["sector"] = sec.where(sec.notna() & (sec != "Other"))
    w["n_member_tickers"] = len(names)
    return w


def loo_median(v: np.ndarray) -> np.ndarray:
    """Median of all other elements, for each element of v (no NaN)."""
    n = len(v)
    if n < 2:
        return np.full(n, np.nan)
    order = np.argsort(v, kind="stable")
    s = v[order]
    rank = np.empty(n, int)
    rank[order] = np.arange(n)
    m = n - 1
    out = np.zeros(n)
    for i in ((m - 1) // 2, m // 2):
        out += s[np.where(i < rank, i, i + 1)]
    return out / 2


def peer_median(values: np.ndarray, elig: np.ndarray, sec_cols: list[np.ndarray]) -> np.ndarray:
    """values, elig: (T, N). For each day and labelled stock: median of the OTHER eligible names."""
    out = np.full(values.shape, np.nan)
    for idx in sec_cols:
        v = values[:, idx]
        e = elig[:, idx] & ~np.isnan(v)
        for t in range(v.shape[0]):
            m = e[t]
            if not m.any():
                continue
            x = v[t, m]
            row = np.full(len(idx), np.median(x))
            row[m] = loo_median(x)
            out[t, idx] = row
    return out


def b2_run(data: dict, p: dict) -> dict:
    close, opn = data["close"], data["open"]
    cal, names = close.index, list(close.columns)
    sec = data["sector"]
    dv = data["dv"]
    ret = close / close.shift(1) - 1
    elig = (
        data["member"]
        & (data["close_raw"] > p["min_price"])
        & (dv.rolling(60, min_periods=p.get("dv_min_periods", 60)).median() > p["min_dv"])
        & (close.notna().cumsum() >= p["min_hist"])
        & close.notna()
        & pd.DataFrame(np.tile(sec.notna().to_numpy(), (len(cal), 1)), index=cal, columns=names)
    )
    E = elig.to_numpy()
    labels = sorted(sec.dropna().unique())
    sec_cols = [np.flatnonzero((sec == s).to_numpy()) for s in labels]
    R = (close.shift(21) / close.shift(p.get("start_lag", 252)) - 1).to_numpy()
    daily = ret.to_numpy()
    if p.get("daily_peers") == "no_history":  # code: peers of the daily difference need no history
        E_daily = (
            data["member"]
            & (data["close_raw"] > p["min_price"])
            & (dv.rolling(60, min_periods=p.get("dv_min_periods", 60)).median() > p["min_dv"])
            & close.notna()
        ).to_numpy() & sec.notna().to_numpy()[None, :]
    else:
        E_daily = E
    med_daily = peer_median(daily, E_daily, sec_cols)
    diff = pd.DataFrame(daily - med_daily, index=cal, columns=names)
    te = (diff.shift(21).rolling(231, min_periods=p.get("te_min", 231)).std() * np.sqrt(231)).to_numpy()

    gap = opn / close.shift(1) - 1
    vol60 = ret.rolling(60, min_periods=p.get("vol_min", 60)).std().shift(1)
    flag = gap.abs() > 3.0 * vol60
    blocked = flag.rolling(p["gap_days"], min_periods=1).max().fillna(0).to_numpy() > 0

    month = pd.Series(cal, index=cal).dt.to_period("M")
    month_end = (month != month.shift(-1)).to_numpy().copy()
    month_end[-1] = False
    T, N = daily.shape
    z_all: dict[int, np.ndarray] = {}
    targets: dict[int, np.ndarray] = {}
    held = np.zeros(N, bool)
    n_sig: dict[int, int] = {}
    for t in np.flatnonzero(month_end):
        z = np.full(N, np.nan)
        for idx in sec_cols:
            m = E[t, idx] & ~np.isnan(R[t, idx])
            if m.sum() < p["min_sector"]:
                continue
            j = idx[m]
            z[j] = (R[t, j] - loo_median(R[t, j])) / te[t, j]
        with np.errstate(invalid="ignore"):
            keep = held & (z >= p["theta_exit"])
            enter = ~held & (z >= p["theta"]) & ~blocked[t]
        held = keep | enter
        w = np.zeros(N)
        if held.sum():
            w[held] = min(1.0 / held.sum(), p["cap"])
        targets[t + 1] = w  # lag 1: filled at the close of the next day
        z_all[t] = z
        n_sig[t] = int(held.sum())

    r = np.nan_to_num(daily)
    missing = close.isna().to_numpy()
    costs_on = p.get("costs_on", "trades")
    w = np.zeros(N)
    out = np.zeros((T, 6))  # ret, ret2x, gross, exposure, npos, turnover
    hold_w = np.zeros((T, N), np.float32)
    for d in range(T):
        hold_w[d] = w
        port = float(w @ r[d])
        expo = float(w.sum())
        npos = int((w > 0).sum())
        before = w
        if p["drift"] == "shares":
            w = w * (1 + r[d]) / (1 + port)
        else:  # code: value of the shares per unit of capital at the last rebalance
            w = np.where(missing[d], 0.0, w * (1 + r[d]))
        turn = 0.0
        if d in targets:
            if costs_on == "trades":
                turn = float(np.abs(targets[d] - w).sum())
            w = targets[d].copy()
        if costs_on == "drift":  # code: cost on every change of the weight matrix, price drift included
            turn = float(np.abs(w - before).sum())
        out[d] = (port - turn * 5e-4, port - turn * 10e-4, port, expo, npos, turn)
    path = pd.DataFrame(out, index=cal, columns=["ret", "ret_2x", "ret_gross", "exposure", "n_pos", "turnover"])
    return dict(
        path=path, elig=elig, weights=hold_w, z=z_all, n_sig=n_sig, names=names, ret=r, targets=targets, dv=dv
    )


def b2_compare(path: pd.DataFrame) -> dict:
    rec = pd.read_csv(B2_REC / "returns.csv", parse_dates=["date"]).set_index("date")
    mine = path.reindex(rec.index)
    out = {}
    for label, mask in (
        ("headline_2013_2021", rec.holdout == 0),
        ("holdout_2022_on", rec.holdout == 1),
        ("all_record_days", rec.holdout >= 0),
    ):
        c = compare(mine.ret[mask], rec.ret[mask])
        c["ret_2x_max_abs_diff"] = float((mine.ret_2x - rec.ret_2x)[mask].abs().max())
        c["exposure_mean_mine"] = float(mine.exposure[mask].mean())
        c["exposure_mean_record"] = float(rec.exposure[mask].mean())
        c["n_pos_mean_mine"] = float(mine.n_pos[mask].mean())
        c["n_pos_mean_record"] = float(rec.n_pos[mask].mean())
        c["n_pos_max_abs_diff"] = float((mine.n_pos - rec.n_pos)[mask].abs().max())
        out[label] = c
    return out


# ---------------------------------------------------------------- parabolic short


def ps_tickers(exclude_etn: bool = True) -> list[str]:
    # "NA" is a ticker, not a missing value
    uni = pd.read_csv(STORE / "meta/universe.csv", keep_default_na=False)
    s = uni[uni.type == "stock"]
    etn = s.name.fillna("").str.contains(r"\bETNs?\b|Exchange[- ]Traded Notes?", case=False, regex=True)
    etn &= exclude_etn
    return [t for t in sorted(s.ticker[~etn]) if (STORE / "daily" / f"{t}.parquet").exists()]


def ps_calendar(tick: list[str]) -> pd.DatetimeIndex:
    """Code: union of the dates of every stock with at least 60 rows plus SPY and QQQ, weekdays."""
    days = set()
    for t in [*tick, "SPY", "QQQ"]:
        d = read_daily(t)
        d = d[d.index >= "2000-01-01"]
        if len(d) >= 60:
            days.update(d.index)
    idx = pd.DatetimeIndex(sorted(days))
    return idx[idx.day_of_week < 5]


def _streak(up: pd.Series, j: int) -> int:
    """Consecutive up closes ending the day before position j."""
    n = 0
    while j - 1 - n >= 0 and bool(up.iloc[j - 1 - n]):
        n += 1
    return n


def ps_prepare(p: dict, keep_all: bool = False, cal: pd.DatetimeIndex | None = None) -> dict:
    """One pass over all stocks: indicators, candidate entries (keyed by the entry day) and
    momentum returns of eligible names (for the cross-sectional percentile).

    Flags not present in PS_TEXT default to the first-pass reading:
    grid=own (rolling windows over the stock's valid bars) | calendar (code: windows over the
    panel calendar, a missing or bad bar voids the window)."""
    on_cal = p.get("grid", "own") == "calendar"
    if cal is None:
        cal = ps_calendar(ps_tickers()) if on_cal else read_daily("SPY").index
    tick = ps_tickers(p.get("exclude_etn", True))
    T, N = len(cal), len(tick)
    use_pct = p["priority"] == "mom_pct"
    mom = {k: np.full((T, N), np.nan, np.float32) for k in (21, 63, 126)} if use_pct else {}
    bars: dict[str, pd.DataFrame] = {}
    cands: list[dict] = []
    n_dropped = n_lock_removed = 0
    tol = p.get("bar_tol", 1e-4)
    for i, t in enumerate(tick):
        d = read_daily(t)
        if on_cal:
            d = d[d.index >= "2000-01-01"]
            if len(d) < 60:
                continue
        ok = (
            (d.volume > 0)
            & (d[["open", "high", "low", "close"]] > 0).all(axis=1)
            & (d.high >= d.low)
            & (d.open <= d.high * (1 + tol))
            & (d.close <= d.high * (1 + tol))
            & (d.open >= d.low * (1 - tol))
            & (d.close >= d.low * (1 - tol))
        )
        n_dropped += int((~ok).sum())
        if on_cal:
            raw_all = d.close_raw.reindex(cal)
            adj_all = d.close.reindex(cal)
            d = d.where(ok).reindex(cal)
            d["close_raw"] = raw_all.fillna(adj_all)
            ok = d.close.notna()
            if not ok.any():
                continue
        else:
            d = d[ok]
            d = d[d.index.isin(cal)]
            if len(d) < 25:
                continue
            ok = pd.Series(True, index=d.index)
        c, h, lo, v = d.close, d.high, d.low, d.volume
        if p.get("float32"):
            c, h, lo, v = (x.astype("float32") for x in (c, h, lo, v))
        if p.get("guard_def", "mine") == "orig":
            last = c.ffill(limit=5)
            r1 = c / last.shift(1) - 1
            avgv = v.rolling(50, min_periods=50).mean().shift(1)
            big = np.log1p(r1.fillna(0)).abs() > np.log(1.5)
            unconf = big & ~(v.fillna(0) >= 2 * avgv.fillna(np.inf))
            nxt = r1.shift(-1)
            spike = (
                (r1.fillna(0).abs() > 0.25)
                & (np.sign(r1) != np.sign(nxt))
                & (nxt.fillna(0).abs() > 0.7 * r1.fillna(0).abs())
            )
            flag = unconf | spike.shift(1, fill_value=False)
        else:
            r1 = c / c.shift(1) - 1
            unconf = (r1.abs() > 0.5) & (v < 2 * v.rolling(50, min_periods=20).mean().shift(1))
            # spike-and-reverse print: a large move undone the next day, known that next day
            back = (c / c.shift(2) - 1).abs() < 0.2
            flag = unconf | (back & (r1.shift(1).abs() > 0.4) & (r1.abs() > 0.3))
        locked = flag.astype(float).rolling(p["guard_days"], min_periods=1).max() > 0
        dvol = (c * v).rolling(50, min_periods=50).mean()
        adr = (h / lo).rolling(20, min_periods=20).mean().shift(p["adr_lag"]) - 1
        low_w = lo.rolling(p["window"], min_periods=p["window"]).min()
        if p["move_end"] == "prev_close":
            move = c.shift(1) / low_w.shift(1) - 1
        elif p["move_end"] == "prev_high":
            move = h.rolling(p["window"]).max().shift(1) / low_w.shift(1) - 1
        else:  # "close": move measured to the close of day t
            move = c / low_w - 1
        up = c > c.shift(1)
        run = pd.Series(True, index=d.index)
        for k in range(1, p["up_days"] + 1):
            run &= up.shift(k, fill_value=False)
        red = c < c.shift(1) if p["red"] == "down_close" else c < d.open
        base = (d.close_raw >= p["min_price"]) & (dvol >= p["min_dv"]) & ok
        if p.get("min_history", 0):
            base &= ok.cumsum() >= p["min_history"]
        if p.get("adr_floor", True):
            base &= adr * 100 >= p["adr_min"]
        else:
            base &= adr.notna()
        lag = 1 if p.get("setup_day", "entry") == "run" else 0  # code: filters on the last up day
        elig = base.shift(lag, fill_value=False) & ok
        large = dvol.shift(lag) >= p["large_dv"]
        thr = np.where(large, p["move_large"], p["move_small"])
        sig = red & run & (move >= thr) & elig
        lk = locked.shift(lag, fill_value=False)
        n_lock_removed += int((sig & lk).sum())
        sig &= ~lk
        pos = cal.get_indexer(d.index)
        if use_pct:
            e = elig.to_numpy()
            for k in mom:
                mom[k][pos[e], i] = (c / c.shift(k) - 1).to_numpy()[e]
        if sig.any() or keep_all:
            x = d.copy()
            x["ma"] = c.rolling(p["ma"], min_periods=p["ma"]).mean()
            x["dv50"] = dvol
            bars[t] = x[x.close.notna()]
        if sig.any():
            for j in np.flatnonzero(sig.to_numpy()):
                cands.append(
                    dict(
                        i=i,
                        ticker=t,
                        t=int(pos[j]),
                        date=d.index[j],
                        close=float(c.iloc[j]),
                        high=float(h.iloc[j]),
                        adr=float(adr.iloc[j]),
                        dv=float(dvol.iloc[j]),
                        raw=float(d.close_raw.iloc[j]),
                        move=float(move.iloc[j]),
                        large=bool(large.iloc[j]),
                        low=float(lo.iloc[j]),
                        prev_close=float(c.iloc[j - 1]),
                        prev_low=float(lo.iloc[j - 1]),
                        prev2_close=float(c.iloc[j - 2]),
                        streak=_streak(up, j),
                    )
                )
    ranks: dict[int, list] = {}
    for c_ in cands:
        best = 0.0
        if use_pct:
            for k in mom:
                row = mom[k][c_["t"]]
                x = mom[k][c_["t"], c_["i"]]
                m = ~np.isnan(row)
                if not np.isnan(x) and m.any():
                    best = max(best, float((row[m] <= x).mean()))
        c_["pct"] = best if use_pct else c_["move"]  # sort key of the day's orders
        ranks.setdefault(c_["t"], []).append(c_)
    return dict(
        cal=cal,
        tickers=tick,
        bars=bars,
        cands=cands,
        by_day=ranks,
        n_bars_dropped=n_dropped,
        n_signals_locked=n_lock_removed,
    )


def half_spread(dv: float, raw: float) -> float:
    hs = max(0.005 / raw, 10e-4 * (dv / 1e7) ** -0.5)
    return float(min(max(hs, 1e-4), 50e-4))


def half_spread_code(dv: float, raw: float) -> float:
    """Code: the liquidity term is clipped to 1-50 bp, then floored by half a cent (not capped)."""
    liq = min(max(10e-4 * (max(dv, 1.0) / 1e7) ** -0.5, 1e-4), 50e-4)
    return float(max(0.005 / raw, liq))


def commission(notional: float, raw_px: float) -> float:
    shares = notional / raw_px
    return float(min(max(0.005 * shares, 1.0), 0.01 * notional))


def ps_sim(pre: dict, p: dict, start: str = "2000-01-03", cost_mult: float = 1.0, skip=None, only=None) -> dict:
    """Event loop: exits of open positions, mark to close, new shorts at the close."""
    cal, bars = pre["cal"], pre["bars"]
    arrs: dict[str, tuple] = {}

    def get(t):
        if t not in arrs:
            x = bars[t]
            look = np.full(len(cal), -1)
            look[cal.get_indexer(x.index)] = np.arange(len(x))
            arrs[t] = (
                look,
                x.open.to_numpy(float),
                x.high.to_numpy(float),
                x.low.to_numpy(float),
                x.close.to_numpy(float),
                x.close_raw.to_numpy(float),
                x.ma.to_numpy(float),
                x.dv50.to_numpy(float),
            )
        return arrs[t]

    equity = p["capital"]
    book: list[dict] = []
    trades: list[dict] = []
    T = len(cal)
    ret = np.zeros(T)
    expo = np.zeros(T)
    npos = np.zeros(T)
    for d in range(cal.searchsorted(pd.Timestamp(start)), T):
        prev_eq = equity
        for pos in list(book):
            look, o, h, lo, c, raw, ma, dvv = get(pos["ticker"])
            k = look[d]
            if k < 0:
                pos["stale"] += 1
                ended = pos["stale"] > 5 if p.get("stale_exit") else d > pos["last_bar"]
                if ended:  # the stock's data ended: cover at the last close
                    trades.append(_close(pos, pos["mark"], pos["mark_raw"], cal[d], d, "data_end", p, cost_mult, 0.0))
                    equity -= trades[-1]["_exit_cost"]
                    book.remove(pos)
                continue
            pos["stale"] = 0
            if p.get("borrow_mode", "after") == "after":
                borrow = pos["shares"] * pos["mark"] * p["borrow"] / 252 * cost_mult
                pos["borrow"] += borrow
                equity -= borrow
            px = why = None
            slip = 0.0
            tgt = ma[k - 1]
            if o[k] >= pos["stop"]:
                px, why, slip = o[k], "stop", 0.03 * pos["adr"]
            elif h[k] >= pos["stop"]:
                px, why, slip = pos["stop"], "stop", 0.03 * pos["adr"]
            elif o[k] <= tgt:
                px, why = o[k], "target"
            elif lo[k] <= tgt:
                px, why = tgt, "target"
            new = px if px is not None else c[k]
            if why == "target":
                slip += p.get("limit_slip", 0.0)
            if p.get("exit_dv") == "day" and not np.isnan(dvv[k]):
                pos["dv"] = dvv[k]
            equity += pos["shares"] * (pos["mark"] - new)
            pos["mark"] = new
            pos["mark_raw"] = new * raw[k] / c[k]
            if px is not None:
                tr = _close(pos, px, pos["mark_raw"], cal[d], d, why, p, cost_mult, slip)
                equity -= tr["_exit_cost"]
                trades.append(tr)
                book.remove(pos)
        gross = sum(x["shares"] * x["mark"] for x in book)
        size_eq = prev_eq if p.get("equity_ref", "current") == "prev" else None
        for cd in sorted(pre["by_day"].get(d, []), key=lambda x: (-x["pct"], x["ticker"])):
            if len(book) >= p["max_pos"]:
                break
            if any(x["ticker"] == cd["ticker"] for x in book):
                continue
            if skip is not None and skip(cd):
                continue
            entry = cd["close"]
            width = cd["high"] / entry - 1
            if p.get("zero_width") == "skip" and not width > 0:
                continue
            width = max(width, p["min_stop_adr"] * cd["adr"])
            if not width <= p["max_stop_adr"] * cd["adr"]:
                continue
            eq = equity if size_eq is None else size_eq
            notional = min(eq * p["risk"] / width, p["pos_cap"] * eq, p["max_gross"] * eq - gross)
            if notional <= 1e-6 * eq or notional < p.get("min_pos", 0.0) * eq:
                continue
            raw = cd["raw"]
            hs = half_spread_code if p.get("tick_uncapped") else half_spread
            cost = (notional * (hs(cd["dv"], raw) + 2e-4) + commission(notional, raw)) * cost_mult
            equity -= cost
            look = get(cd["ticker"])[0]
            book.append(
                dict(
                    ticker=cd["ticker"],
                    entry=entry,
                    stop=entry * (1 + width),
                    width=width,
                    adr=cd["adr"],
                    dv=cd["dv"],
                    raw=raw,
                    shares=notional / entry,
                    notional=notional,
                    mark=entry,
                    mark_raw=raw,
                    borrow=0.0,
                    entry_cost=cost,
                    entry_date=cd["date"],
                    entry_d=d,
                    last_bar=int(np.flatnonzero(look >= 0)[-1]),
                    move=cd["move"],
                    large=cd["large"],
                    equity=eq,
                    width_raw=cd["high"] / entry - 1,
                    stale=0,
                    cand=cd,
                )
            )
            gross += notional
        if p.get("borrow_mode") == "from_entry":  # code: charged at every close while open
            for pos in book:
                borrow = pos["shares"] * pos["mark"] * p["borrow"] / 252 * cost_mult
                pos["borrow"] += borrow
                equity -= borrow
        ret[d] = equity / prev_eq - 1
        expo[d] = sum(x["shares"] * x["mark"] for x in book) / equity
        npos[d] = len(book)
    if p.get("report_open"):  # code: positions still open are listed, marked at the last close
        for pos in book:
            tr = _close(pos, pos["mark"], pos["mark_raw"], cal[T - 1], T - 1, "open", p, cost_mult, 0.0)
            cost = tr["_exit_cost"] / pos["notional"]  # no exit cost on an open trade
            tr["ret"] += cost
            tr["r_multiple"] = tr["ret"] / pos["width"]
            tr["pnl_eq"] = tr["ret"] * pos["notional"] / pos["equity"]
            trades.append(tr)
    path = pd.DataFrame(dict(ret=ret, exposure=expo, n_pos=npos), index=cal)
    return dict(path=path, trades=pd.DataFrame(trades), open=len(book))


def _close(pos, px, raw_px, date, d, why, p, cost_mult, slip) -> dict:
    notional_out = pos["shares"] * px
    hs = half_spread_code if p.get("tick_uncapped") else half_spread
    cost = (notional_out * (hs(pos["dv"], raw_px) + slip) + commission(notional_out, raw_px)) * cost_mult
    gross = (pos["entry"] - px) / pos["entry"]
    net = gross - (pos["entry_cost"] + cost + pos["borrow"]) / pos["notional"]
    return dict(
        symbol=pos["ticker"],
        entry_date=pos["entry_date"],
        exit_date=date,
        days=d - pos["entry_d"],
        exit_reason=why,
        ret=net,
        ret_gross=gross,
        r_multiple=net / pos["width"],
        stop_frac=pos["width"],
        weight=pos["notional"] / pos["equity"],
        borrow_frac=pos["borrow"] / pos["notional"],
        cost_frac=(pos["entry_cost"] + cost) / pos["notional"],
        raw_entry=pos["raw"],
        dv=pos["dv"],
        move=pos["move"],
        large=pos["large"],
        width_raw=pos["width_raw"],
        _exit_cost=cost,
        pnl_eq=net * pos["notional"] / pos["equity"],
        **{k: pos["cand"][k] for k in ("close", "high", "low", "prev_close", "prev_low", "prev2_close", "adr")},
    )


def ps_match(mine: pd.DataFrame, rec: pd.DataFrame) -> dict:
    m = mine.copy()
    m["entry_date"] = pd.to_datetime(m.entry_date)
    j = rec.merge(m, on=["symbol", "entry_date"], how="outer", suffixes=("_rec", ""), indicator=True)
    both = j[j._merge == "both"]
    dr = both.r_multiple - both.r_multiple_rec
    dret = dr * both.stop_frac
    return dict(
        n_record=int(len(rec)),
        n_mine=int(len(m)),
        n_matched=int(len(both)),
        share_of_record_matched=float(len(both) / len(rec)),
        share_of_mine_matched=float(len(both) / len(m)),
        same_exit_date=float((both.exit_date == both.exit_date_rec).mean()),
        same_exit_reason=float((both.exit_reason == both.exit_reason_rec).mean()),
        r_abs_diff_mean=float(dr.abs().mean()),
        r_abs_diff_median=float(dr.abs().median()),
        r_abs_diff_p95=float(dr.abs().quantile(0.95)),
        r_abs_diff_max=float(dr.abs().max()),
        r_within_0_01=float((dr.abs() <= 0.01).mean()),
        ret_abs_diff_mean=float(dret.abs().mean()),
        ret_abs_diff_max=float(dret.abs().max()),
        expectancy_r_mine=float(m.r_multiple.mean()),
        expectancy_r_record=float(rec.r_multiple.mean()),
    )


def ps_record() -> dict:
    rec = pd.read_csv(PS_REC / "trades.csv", parse_dates=["entry_date", "exit_date"])
    series = pd.read_csv(PS_REC / "series.csv", parse_dates=["date"]).set_index("date")
    rets = pd.read_csv(PS_REC / "returns.csv", parse_dates=["date"]).set_index("date")
    return dict(trades=rec, series=series, returns=rets)


def ps_path_compare(path: pd.DataFrame, rec: dict) -> dict:
    s = rec["series"]
    chosen = s.chosen_net_base.dropna()
    mine = path.ret.reindex(chosen.index)
    out = {}
    for label, a, b in (
        ("headline_days_2004_2023", "2004-01-01", "2023-12-31"),
        ("holdout_2024_on", "2024-01-01", "2026-12-31"),
        ("all_2001_2026", "2001-01-01", "2026-12-31"),
    ):
        c = compare(mine[a:b], chosen[a:b])
        c["exposure_mean_mine"] = float(path.exposure.reindex(chosen.index)[a:b].mean())
        c["exposure_mean_record"] = float(s.chosen_gross_exposure.reindex(chosen.index)[a:b].mean())
        out[label] = c
    return out


def ps_walk_forward(pre_by_params: dict, rec: dict, switch: str = "incoming") -> dict:
    """Stitch the walk-forward path from the fold parameters in folds.json (ret of returns.csv).
    Switch cost: 10 bp x gross exposure on the first day of a fold with new parameters."""
    folds = json.loads((PS_REC / "folds.json").read_text())
    pieces, prev = [], None
    for f in folds:
        key = (f["params"]["ps_move_small"], f["params"]["ps_up_days"], f["params"]["ps_move_large"])
        sim = pre_by_params[key]
        piece = sim["path"].ret[f["test"][0] : f["test"][1]].copy()
        if prev is not None and key != prev:
            incoming = sim["path"].exposure[f["test"][0] : f["test"][1]].iloc[0]
            if switch == "code":  # 5 bp x (outgoing gross on the previous day + incoming gross)
                out_exp = pre_by_params[prev]["path"].exposure
                before = out_exp.iloc[out_exp.index.searchsorted(piece.index[0]) - 1]
                piece.iloc[0] -= 5e-4 * (before + incoming)
            else:
                piece.iloc[0] -= 10e-4 * incoming
        prev = key
        pieces.append(piece)
    wf = pd.concat(pieces)
    r = rec["returns"]
    out = {}
    for label, mask in (("headline_2004_2023", r.holdout == 0), ("holdout_2024_on", r.holdout == 1)):
        out[label] = compare(wf.reindex(r.index)[mask], r.ret[mask])
    return out


def wf_params() -> list[tuple]:
    folds = json.loads((PS_REC / "folds.json").read_text())
    return sorted(
        {(f["params"]["ps_move_small"], f["params"]["ps_up_days"], f["params"]["ps_move_large"]) for f in folds}
    )


# ------------------------------------------------------------------------------- stages


def run_b2(params: dict, data=None) -> tuple[dict, dict, dict]:
    data = data or b2_load()
    res = b2_run(data, params)
    return res, b2_compare(res["path"]), data


def run_ps(params: dict) -> tuple[dict, dict]:
    rec = ps_record()
    pre = ps_prepare(params)
    sim = ps_sim(pre, params)
    sims = {}
    for key in wf_params():
        q = dict(params, move_small=key[0], up_days=int(key[1]), move_large=key[2])
        sims[key] = ps_sim(ps_prepare(q), q)
    out = dict(
        universe_tickers=len(pre["tickers"]),
        bars_dropped=pre["n_bars_dropped"],
        signals=len(pre["cands"]),
        signals_removed_by_locks=pre["n_signals_locked"],
        trades=ps_match(sim["trades"], rec["trades"]),
        daily_path_chosen=ps_path_compare(sim["path"], rec),
        daily_path_walk_forward=ps_walk_forward(sims, rec),
    )
    return dict(pre=pre, sim=sim), out


# ------------------------------------------------------- second pass (after reading the code)

B2_DATA = dict(cal="union", ffill=5, dv_min_periods=40, vol_min=45)
B2_CODE = dict(B2_TEXT, dv_min_periods=40, vol_min=45, daily_peers="no_history", drift="fixed", costs_on="drift")
PS_STEPS = [
    (
        "1_setup_day_and_priority",
        dict(setup_day="run", priority="move"),
        "universe, size threshold and guard judged on the last up day; orders ranked by size of the run",
    ),
    (
        "2_no_adr_floor",
        dict(adr_floor=False),
        "the code applies the ADR >= 5% floor to the breakout only, not to this setup",
    ),
    (
        "3_calendar_and_history",
        dict(grid="calendar", min_history=130, bar_tol=1e-3, float32=True),
        "rolling windows on the union calendar (a bad bar voids them), 130 valid bars needed",
    ),
    (
        "4_guard_definition",
        dict(guard_def="orig"),
        "guard: |log move| > log 1.5 without 2x volume; spike > 25% undone by > 70% next day",
    ),
    (
        "5_sizing_fill_details",
        dict(
            zero_width="skip",
            equity_ref="prev",
            min_pos=0.01,
            borrow_mode="from_entry",
            limit_slip=2e-4,
            tick_uncapped=True,
            stale_exit=True,
            exit_dv="day",
        ),
        "close == high skipped, size on yesterday's equity, 1% minimum position, borrow from the "
        "entry day, 2 bp slip on the cover, spread floor uncapped, exit cost on the exit day's volume",
    ),
    (
        "6_universe_every_stock_type",
        dict(exclude_etn=False, report_open=True),
        "every ticker the store types as stock is traded, ETNs (VXX) and a leveraged ETF (SDS) included; "
        "trades still open at the end are listed",
    ),
]
PS_CODE = dict(PS_TEXT)
for _n, _f, _t in PS_STEPS:
    PS_CODE.update(_f)

PERIODS_B2 = (("headline_2013_2021", "2013-01-04", "2021-12-31"), ("holdout_2022_on", "2022-01-01", "2026-12-31"))
PERIODS_PS = (("headline_2004_2023", "2004-01-01", "2023-12-31"), ("holdout_2024_on", "2024-01-01", "2026-12-31"))


def stats(r: pd.Series) -> dict:
    return dict(
        sharpe=sharpe(r),
        cagr=cagr(r),
        max_dd=max_dd(r.fillna(0)),
        vol=float(r.std() * np.sqrt(252)),
        n_days=int(r.notna().sum()),
    )


def add_rows(rows: list, candidate: str, hyp: str, params: dict, r: pd.Series, periods, note: str) -> None:
    for label, a, b in periods:
        rows.append(
            dict(
                candidate=candidate,
                hypothesis_id=hyp,
                params=json.dumps(params, sort_keys=True),
                dataset="local store (Yahoo daily)",
                period=label,
                purpose="robustness",
                result_sharpe=sharpe(r[a:b]),
                note=note,
            )
        )


def b2_ladder(doc: dict) -> None:
    spy_data = b2_load()
    union = b2_load("union", 5)
    named = b2_load("union", 5, translate=True)
    data_flags = {k: v for k, v in B2_DATA.items() if k not in ("cal", "ffill")}
    steps = [
        ("0_text", spy_data, B2_TEXT),
        ("1_code_data_handling", union, dict(B2_TEXT, **data_flags)),
        ("2_ticker_changes", named, dict(B2_TEXT, **data_flags)),
        ("3_daily_peers_without_history", named, dict(B2_CODE, drift="shares", costs_on="trades")),
        ("4a_drift_costs_only", named, dict(B2_CODE, drift="shares")),
        ("4b_unnormalised_weights_only", named, dict(B2_CODE, costs_on="trades")),
        ("5_code_exact", named, B2_CODE),
    ]
    out, paths = {}, {}
    for name, data, params in steps:
        res = b2_run(data, params)
        paths[name] = res
        c = b2_compare(res["path"])
        out[name] = {
            k: {
                m: v[m]
                for m in (
                    "corr",
                    "max_abs_diff",
                    "sharpe_mine",
                    "sharpe_record",
                    "cagr_mine",
                    "cagr_record",
                    "n_pos_mean_mine",
                    "n_pos_mean_record",
                    "exposure_mean_mine",
                )
            }
            for k, v in c.items()
        }
        for label, a, b in PERIODS_B2:
            x = res["path"][a:b]
            out[name][label]["turnover_per_year"] = float(x.turnover.sum() / len(x) * 252)
        if name != "5_code_exact":
            add_rows(
                doc["registry_rows"],
                "sector_rel_resid_mom",
                name,
                params,
                res["path"].ret,
                PERIODS_B2,
                "audit variant, lag 1, frozen theta 0.75 / exit 0",
            )
    exact = paths["5_code_exact"]["path"]
    rec = pd.read_csv(B2_REC / "returns.csv", parse_dates=["date"]).set_index("date")
    fixed = paths["3_daily_peers_without_history"]["path"]
    spy = read_daily("SPY").close.pct_change()
    bench = {}
    for label, a, b in PERIODS_B2:
        days = rec[a:b].index
        bench[label] = dict(spy=stats(spy.reindex(days)), ew_universe=stats(rec.bench_ew.reindex(days)))
    cal = read_daily("SPY").index
    doc["second_pass"]["sector_rel_resid_mom"] = dict(
        steps=out,
        exact_compare=b2_compare(exact),
        record_days_that_are_not_nyse_sessions=[d.strftime("%Y-%m-%d") for d in rec.index.difference(cal)],
        record_exposure=dict(
            mean=float(rec.exposure.mean()),
            min=float(rec.exposure.min()),
            max=float(rec.exposure.max()),
            share_days_above_1_01=float((rec.exposure > 1.01).mean()),
        ),
        corrected_share_holding={label: stats(fixed.ret[a:b]) for label, a, b in PERIODS_B2},
        record_stats={label: stats(rec.ret[a:b]) for label, a, b in PERIODS_B2},
        benchmarks_same_days=bench,
    )
    pd.to_pickle(
        dict(exact=paths["5_code_exact"], fixed=paths["3_daily_peers_without_history"]), SCRATCH / "b2_second.pkl"
    )


def ps_ladder(doc: dict) -> None:
    rec = ps_record()
    params = dict(PS_TEXT)
    out, cal_cache = {}, {}

    def prep(q):
        key = q.get("grid", "own")
        if key not in cal_cache:
            cal_cache[key] = ps_calendar(ps_tickers()) if key == "calendar" else read_daily("SPY").index
        return ps_prepare(q, cal=cal_cache[key])

    sim = None
    for name, flags, text in [("0_text", {}, "reading of the text"), *PS_STEPS]:
        params.update(flags)
        pre = prep(params)
        sim = ps_sim(pre, params)
        m = ps_match(sim["trades"], rec["trades"])
        c = ps_path_compare(sim["path"], rec)
        out[name] = dict(
            what=text,
            signals=len(pre["cands"]),
            n_mine=m["n_mine"],
            n_matched=m["n_matched"],
            share_of_record_matched=m["share_of_record_matched"],
            share_of_mine_matched=m["share_of_mine_matched"],
            r_abs_diff_mean=m["r_abs_diff_mean"],
            r_abs_diff_max=m["r_abs_diff_max"],
            **{f"{k}_{x}": c[k][x] for k in c for x in ("corr", "sharpe_mine", "max_abs_diff")},
        )
        print(name, m["n_mine"], m["n_matched"], c["holdout_2024_on"]["corr"], flush=True)
        if name != PS_STEPS[-1][0]:
            add_rows(
                doc["registry_rows"],
                "qm_parabolic_short",
                name,
                params,
                sim["path"].ret,
                PERIODS_PS,
                "audit variant, lag 0 as the record, chosen set 3.0/3/0.5",
            )
    sims = {}
    for key in wf_params():
        q = dict(params, move_small=key[0], up_days=int(key[1]), move_large=key[2])
        sims[key] = ps_sim(prep(q), q)
    exact_m = ps_match(sim["trades"], rec["trades"])
    doc["second_pass"]["qm_parabolic_short"] = dict(
        steps=out,
        exact_trades=exact_m,
        exact_daily_path_chosen=ps_path_compare(sim["path"], rec),
        exact_daily_path_walk_forward=ps_walk_forward(sims, rec, "code"),
    )
    pre = prep(params)
    pd.to_pickle(dict(sim=sim, cands=pre["cands"], cal=pre["cal"], tickers=pre["tickers"]), SCRATCH / "ps_second.pkl")


DETAILS_FROM_CODE = {
    "sector_rel_resid_mom": [
        "membership labels translated with config/ticker_changes.yaml (store.read_membership, refdata.py)",
        "calendar = union of member, sector-ETF, SPY and ^VIX dates (research_meanrev.py b_data)",
        "close and close_raw forward-filled 5 days; dollar-volume median needs 40 of 60 days (b_data)",
        "gap volatility needs 45 of 60 days (residual_reversal.py prepare)",
        "peers of the daily return difference need no 252-day history (sector_relative.py sector_panel base)",
        "weights = target x price / price at last rebalance, never divided by portfolio value "
        "(sector_relative.py hold_weights)",
        "cost charged on |W(t) - W(t-1)| every day, price drift included (research_meanrev.py backtest)",
    ],
    "qm_parabolic_short": [t for _n, _f, t in PS_STEPS]
    + [
        "minimum 130 valid bars and 1% minimum position are code defaults not in the config or STRATEGIES.md",
        "walk-forward switch cost = 5 bp x (outgoing + incoming gross) (validation.py walk_forward)",
    ],
}


def second() -> None:
    global _KEEP_RAW
    _KEEP_RAW = True
    doc = load_json()
    if "first_pass" not in doc:
        raise SystemExit("run the first stage first")
    doc["registry_rows"] = []
    doc["second_pass"] = dict(original_code_opened=True, details_taken_from_code=DETAILS_FROM_CODE)
    b2_ladder(doc)
    # the refactored code must still give the first-pass numbers
    old = doc["first_pass"]["sector_rel_resid_mom"]["compare"]["headline_2013_2021"]["sharpe_mine"]
    new = doc["second_pass"]["sector_rel_resid_mom"]["steps"]["0_text"]["headline_2013_2021"]["sharpe_mine"]
    assert abs(old - new) < 1e-9, (old, new)
    ps_ladder(doc)
    old = doc["first_pass"]["qm_parabolic_short"]["trades"]
    new = doc["second_pass"]["qm_parabolic_short"]["steps"]["0_text"]
    assert (old["n_mine"], old["n_matched"]) == (new["n_mine"], new["n_matched"]), (old, new)
    doc["second_pass"]["first_pass_reproduced_by_refactored_code"] = dict(
        b2=True, ps_n_mine=[old["n_mine"], new["n_mine"]], ps_n_matched=[old["n_matched"], new["n_matched"]]
    )
    save_json(doc)
    print(json.dumps(doc["second_pass"], indent=1, default=_js))


# --------------------------------------------------------- diagnosis (look-ahead, tradability)


def path_stats(path: pd.DataFrame, periods=PERIODS_PS) -> dict:
    return {
        label: dict(sharpe=sharpe(path.ret[a:b]), cagr=cagr(path.ret[a:b]), max_dd=max_dd(path.ret[a:b]))
        for label, a, b in periods
    }


def trade_block(tr: pd.DataFrame) -> dict:
    if not len(tr):
        return dict(n=0)
    return dict(
        n=int(len(tr)),
        expectancy_r=float(tr.r_multiple.mean()),
        mean_ret=float(tr.ret.mean()),
        win_rate=float((tr.ret > 0).mean()),
        sum_pnl_eq=float(tr.pnl_eq.sum()),
    )


def lag1_prep(pre: dict, stop_rule: str) -> dict:
    """Signal known after the close of the red day d, short at the close of d+1 (lag 1).
    Stop: high of day d ("red_high"), or the higher of the highs of d and d+1 ("both_high")."""
    by_day: dict[int, list] = {}
    for c in pre["cands"]:
        x = pre["bars"][c["ticker"]]
        j = x.index.get_loc(c["date"]) + 1
        if j >= len(x):
            continue
        day = x.index[j]
        t = int(pre["cal"].get_loc(day))
        if t != c["t"] + 1:  # no bar on the next session: order not filled
            continue
        hi = c["high"] if stop_rule == "red_high" else max(c["high"], float(x.high.iloc[j]))
        adr = float((x.high / x.low).iloc[max(j - 19, 0) : j + 1].mean() - 1)
        n = dict(
            c,
            t=t,
            date=day,
            close=float(x.close.iloc[j]),
            high=hi,
            adr=adr,
            dv=float(x.dv50.iloc[j]) if np.isfinite(x.dv50.iloc[j]) else c["dv"],
            raw=float(x.close_raw.iloc[j]),
        )
        by_day.setdefault(t, []).append(n)
    return dict(pre, by_day=by_day)


def grid_prep(pre: dict, small: float, up: int, large: float) -> dict:
    """Candidates of one grid cell from the lenient set (2.0 / 3 / 0.5)."""
    by_day: dict[int, list] = {}
    for t, lst in pre["by_day"].items():
        keep = [c for c in lst if c["streak"] >= up and c["move"] >= (large if c["large"] else small)]
        if keep:
            by_day[t] = keep
    return dict(pre, by_day=by_day)


def data_flags(x: pd.DataFrame, a: int, b: int, entry: int) -> dict:
    """Split and bad-print checks on the stock's own bars, rows a..b (signal window to exit)."""
    w = x.iloc[max(a, 0) : b + 1]
    ratio = w.close_raw / w.close
    split = (ratio / ratio.shift(1) - 1).abs() > 0.2
    r = w.close / w.close.shift(1) - 1
    gap = w.open / w.close.shift(1)
    avgv = x.volume.rolling(50, min_periods=10).mean().shift(1).iloc[max(a, 0) : b + 1]
    vr = w.volume / avgv
    near_int = pd.Series(False, index=w.index)
    for k in (2, 3, 4, 5, 6, 8, 10, 15, 20, 25, 30, 40, 50):
        for g in (k, 1 / k):
            near_int |= (gap / g - 1).abs() < 0.03
    big = np.log1p(r)
    pre = big.iloc[: max(entry - max(a, 0), 0)]
    total = float(pre.iloc[-20:].clip(lower=0).sum())
    jump_day = pre.iloc[-20:].idxmax() if len(pre.dropna()) else None
    bad_tick = (w.high > 1.6 * w[["open", "close"]].max(axis=1)) | (w.low < w[["open", "close"]].min(axis=1) / 1.6)
    return dict(
        split_in_window=int(split.sum()),
        split_day_adj_move_gt_25pct=int((split & (r.abs() > 0.25)).sum()),
        integer_gap_low_volume=int((near_int & (vr < 2)).sum()),
        one_day_share_of_rise=float(pre.iloc[-20:].max() / total) if total > 0 else 0.0,
        jump_day_volume_ratio=float(vr.get(jump_day, np.nan)) if jump_day is not None else np.nan,
        jump_day_move=float(np.expm1(pre.iloc[-20:].max())) if total > 0 else 0.0,
        max_abs_day_move=float(r.abs().max()),
        bad_tick_bars=int(bad_tick.sum()),
    )


def ps_data_check(sim: dict, pre: dict) -> dict:
    uni = pd.read_csv(STORE / "meta/universe.csv", keep_default_na=False).set_index("ticker")
    rows = []
    for tr in sim["trades"].itertuples():
        full = read_daily(tr.symbol)
        j = full.index.get_loc(pd.Timestamp(tr.entry_date))
        end = pd.Timestamp(tr.exit_date)
        k = full.index.get_loc(end) if end in full.index else len(full) - 1
        f = data_flags(full, j - 25, k, j)
        hist = full.index[max(j - 252, 0) : j + 1]
        f["history_gap_days"] = int(len(pre["cal"][(pre["cal"] >= hist[0]) & (pre["cal"] <= hist[-1])]) - len(hist))
        rows.append(
            dict(
                symbol=tr.symbol,
                entry_date=pd.Timestamp(tr.entry_date).strftime("%Y-%m-%d"),
                ret=tr.ret,
                name=str(uni["name"].get(tr.symbol, "")),
                **f,
            )
        )
    d = pd.DataFrame(rows)
    big = d[d.ret.abs() > 0.20]
    crit = {
        "split_in_window": lambda x: x.split_in_window > 0,
        "split_day_with_adjusted_move_over_25pct": lambda x: x.split_day_adj_move_gt_25pct > 0,
        "gap_near_integer_factor_without_volume": lambda x: x.integer_gap_low_volume > 0,
        "one_day_is_over_70pct_of_rise_on_low_volume": lambda x: (
            (x.one_day_share_of_rise > 0.7) & (x.jump_day_volume_ratio < 2) & (x.jump_day_move > 0.3)
        ),
        "bar_with_high_or_low_60pct_outside_open_close": lambda x: x.bad_tick_bars > 0,
        "missing_history_over_10_sessions": lambda x: x.history_gap_days > 10,
    }
    out = dict(
        n_trades_checked=int(len(d)),
        n_abs_ret_over_20pct=int(len(big)),
        abs_ret_over_20pct_wins=int((big.ret > 0).sum()),
        flags={},
    )
    for name, fn in crit.items():
        a, b = d[fn(d)], big[fn(big)]
        out["flags"][name] = dict(
            all_trades=int(len(a)),
            big_trades=int(len(b)),
            sum_ret_all_flagged=float(a.ret.sum()),
            examples=[f"{r.symbol} {r.entry_date} ret {r.ret:+.3f}" for r in b.head(12).itertuples()],
        )
    d.to_csv(SCRATCH / "ps_data_check.csv", index=False)
    return out


def ps_diag(doc: dict) -> None:
    rows = doc["registry_rows"]
    lenient = dict(PS_CODE, move_small=2.0, up_days=3, move_large=0.5)
    base_pre = ps_prepare(lenient, keep_all=False)
    pre = grid_prep(base_pre, 3.0, 3, 0.5)
    pre["cands"] = [c for lst in pre["by_day"].values() for c in lst]
    sim = ps_sim(pre, PS_CODE)
    check = ps_match(sim["trades"], ps_record()["trades"])
    assert check["n_matched"] == 1209 and check["n_mine"] == 1209, check
    tr = sim["trades"].copy()
    tr["entry_date"] = pd.to_datetime(tr.entry_date)
    base = path_stats(sim["path"])
    out: dict = dict(base=base)

    def variant(name, hyp, q, pr, note, skip=None):
        x = ps_sim(pr, q, skip=skip)
        st = path_stats(x["path"])
        add_rows(rows, "qm_parabolic_short", hyp, dict(variant=name), x["path"].ret, PERIODS_PS, note)
        closed = x["trades"]
        return dict(**st, n_trades=int(len(closed)), expectancy_r=float(closed.r_multiple.mean()))

    # 3. look-ahead and documented-rule variants
    look = {}
    look["lag1_stop_red_day_high"] = variant(
        "lag1_stop_red_day_high",
        "lag1",
        PS_CODE,
        lag1_prep(pre, "red_high"),
        "signal at close of red day, short at next close; stop = red-day high",
    )
    look["lag1_stop_higher_high"] = variant(
        "lag1_stop_higher_high",
        "lag1",
        PS_CODE,
        lag1_prep(pre, "both_high"),
        "as above; stop = higher of the two days' highs",
    )
    q = dict(PS_CODE, adr_lag=1)
    p_adr = ps_prepare(q)
    look["adr_through_previous_day"] = variant(
        "adr_through_previous_day", "adr_lag", q, p_adr, "ADR excludes the entry day"
    )
    q = dict(PS_CODE, adr_floor=True)
    look["documented_adr_floor_applied"] = variant(
        "documented_adr_floor", "adr_floor", q, ps_prepare(q), "ADR >= 5% as the documents state"
    )
    look["etps_excluded"] = variant(
        "etps_excluded", "etp", PS_CODE, pre, "SDS and VXX removed", skip=lambda c: c["ticker"] in ("SDS", "VXX")
    )
    moves = tr.close / tr.prev_close - 1
    look["red_day_move"] = dict(
        median=float(moves.median()),
        share_smaller_than_0_5pct=float((moves > -0.005).mean()),
        share_smaller_than_1pct=float((moves > -0.01).mean()),
        share_smaller_than_2pct=float((moves > -0.02).mean()),
    )
    look["stop_floor_binding_share"] = float((tr.stop_frac > tr.width_raw + 1e-12).mean())
    both = touched = 0
    entry_volume_note = None
    for t in tr[tr.exit_reason.isin(["stop", "target"])].itertuples():
        x = pre["bars"][t.symbol]
        j = x.index.get_loc(pd.Timestamp(t.exit_date))
        stop = x.close.loc[t.entry_date] * (1 + t.stop_frac)
        tgt = x.ma.iloc[j - 1]
        if x.high.iloc[j] >= stop * (1 - 1e-6) and x.low.iloc[j] <= tgt:
            both += 1
        touched += 1
    look["exit_bars_touching_stop_and_target"] = dict(n=both, of=touched, rule="stop taken (conservative)")
    look["raw_price_missing_fallbacks"] = int(
        sum(1 for c in pre["cands"] if not np.isfinite(read_daily(c["ticker"]).close_raw.get(c["date"], np.nan)))
    )
    del entry_volume_note
    out["look_ahead"] = look

    # grid: every cell, to see what the walk-forward depends on
    cells, mats = [], {}
    for small in (2.0, 3.0, 4.0):
        for up in (3, 4, 5):
            for large in (0.5, 1.0):
                x = ps_sim(grid_prep(base_pre, small, up, large), PS_CODE)
                mats[(small, up, large)] = x["path"].ret
                cells.append(
                    dict(
                        small=small,
                        up=up,
                        large=large,
                        dev_2001_2023=sharpe(x["path"].ret["2001-01-01":"2023-12-31"]),
                        headline_2004_2023=sharpe(x["path"].ret["2004-01-01":"2023-12-31"]),
                        holdout_2024_on=sharpe(x["path"].ret["2024-01-01":]),
                        n_trades=int(len(x["trades"])),
                    )
                )
                add_rows(
                    rows,
                    "qm_parabolic_short",
                    "grid_cell",
                    dict(ps_move_small=small, ps_up_days=up, ps_move_large=large),
                    x["path"].ret,
                    PERIODS_PS,
                    "grid cell path (dev Sharpe is in sensitivity.json)",
                )
    sens = json.loads((PS_REC / "sensitivity.json").read_text())["rows"]
    diffs = []
    for r in sens:
        k = (r["params"]["ps_move_small"], r["params"]["ps_up_days"], r["params"]["ps_move_large"])
        diffs.append(abs(sharpe(mats[k]["2001-01-01":"2023-12-31"]) - r["is"]))
    avg = sum(mats.values()) / len(mats)
    add_rows(rows, "qm_parabolic_short", "grid_average", dict(cells=18), avg, PERIODS_PS, "equal average of 18 cells")
    half = {
        f"large_{lg}": {
            lab: float(np.mean([c[lab] for c in cells if c["large"] == lg]))
            for lab in ("headline_2004_2023", "holdout_2024_on")
        }
        for lg in (0.5, 1.0)
    }
    out["grid"] = dict(
        cells=cells,
        max_abs_diff_vs_sensitivity_json=float(max(diffs)),
        average_path=path_stats(pd.DataFrame(dict(ret=avg))),
        mean_cell_sharpe_by_large_threshold=half,
    )

    # 4. tradability
    closed = tr[tr.exit_reason != "open"].sort_values("pnl_eq")
    years = closed.entry_date.dt.year
    srt_r = closed.r_multiple.sort_values()
    tot = float(closed.pnl_eq.sum())
    best10, worst10 = closed.tail(10), closed.head(10)
    trad = dict(
        trades_total=int(len(closed)),
        trades_per_year_mean_2001_2026=float(len(closed[closed.entry_date >= "2001-01-01"]) / 25.95),
        trades_by_year={int(y): int(n) for y, n in years.value_counts().sort_index().items()},
        holding_days_mean=float(closed.days.mean()),
        holding_days_median=float(closed.days.median()),
        sum_pnl_eq_all=tot,
        sum_pnl_eq_best10=float(best10.pnl_eq.sum()),
        sum_pnl_eq_worst10=float(worst10.pnl_eq.sum()),
        best10=[
            f"{r.symbol} {r.entry_date:%Y-%m-%d} ret {r.ret:+.3f} equity {r.pnl_eq:+.4f}"
            for r in best10.iloc[::-1].itertuples()
        ],
        worst10=[
            f"{r.symbol} {r.entry_date:%Y-%m-%d} ret {r.ret:+.3f} equity {r.pnl_eq:+.4f}"
            for r in worst10.itertuples()
        ],
        expectancy_r=float(srt_r.mean()),
        expectancy_r_without_best5=float(srt_r.iloc[:-5].mean()),
        expectancy_r_without_best10=float(srt_r.iloc[:-10].mean()),
        expectancy_r_without_worst10=float(srt_r.iloc[10:].mean()),
        sum_pnl_eq_without_best5=float(closed.pnl_eq.iloc[:-5].sum()),
    )
    top5 = set(zip(closed.tail(5).symbol, closed.tail(5).entry_date, strict=True))
    trad["path_without_best5_trades"] = variant(
        "without_best5_trades",
        "drop_best5",
        PS_CODE,
        pre,
        "5 largest trades by equity P&L not entered (ex post)",
        skip=lambda c: (c["ticker"], c["date"]) in top5,
    )
    dv, raw = closed.dv, closed.raw_entry
    trad["dollar_volume_musd_quantiles"] = {str(k): float(dv.quantile(k) / 1e6) for k in (0.1, 0.25, 0.5, 0.75, 0.9)}
    trad["raw_price_quantiles"] = {str(k): float(raw.quantile(k).round(0)) for k in (0.1, 0.25, 0.5, 0.75, 0.9)}
    trad["by_raw_price"] = {
        "under_10": trade_block(closed[raw < 10]),
        "10_to_20": trade_block(closed[(raw >= 10) & (raw < 20)]),
        "20_plus": trade_block(closed[raw >= 20]),
    }
    trad["by_dollar_volume"] = {
        "under_20M": trade_block(closed[dv < 2e7]),
        "20M_to_100M": trade_block(closed[(dv >= 2e7) & (dv < 1e8)]),
        "100M_to_1B": trade_block(closed[(dv >= 1e8) & (dv < 1e9)]),
        "1B_plus": trade_block(closed[dv >= 1e9]),
    }
    trad["borrow_cost_per_trade_at_30pct_mean"] = float(closed.borrow_frac.mean())
    trad["borrow"] = {}
    for b in (0.0, 0.30, 1.0, 3.0):
        x = ps_sim(pre, dict(PS_CODE, borrow=b))
        if b != 0.30:
            add_rows(
                rows,
                "qm_parabolic_short",
                "borrow",
                dict(borrow_a_year=b),
                x["path"].ret,
                PERIODS_PS,
                "borrow cost sensitivity (1.0 is also in validation.json)",
            )
        trad["borrow"][f"{int(b * 100)}pct"] = dict(
            **path_stats(x["path"]), expectancy_r=float(x["trades"].r_multiple.mean())
        )
    trad["path_without_rule201_entries"] = variant(
        "without_rule201_entries",
        "ssr",
        PS_CODE,
        pre,
        "no short entry on a day the uptick rule is in force",
        skip=lambda c: c["low"] <= 0.9 * c["prev_close"] or c["prev_low"] <= 0.9 * c["prev2_close"],
    )
    g = sim["trades"]
    stops = g[g.exit_reason == "stop"]
    trad["stops"] = dict(
        n=int(len(stops)),
        trades_losing_over_2x_planned_risk=int((g.r_multiple < -2).sum()),
        worst_r=float(g.r_multiple.min()),
        worst_return=float(g.ret.min()),
    )
    wick_stops, wick_targets, gapped = 0, 0, []
    for trade in g[g.exit_reason.isin(["stop", "target"])].itertuples():
        d = read_daily(trade.symbol)
        bar = d.loc[pd.Timestamp(trade.exit_date)]
        if trade.exit_reason == "target":
            wick_targets += bool(bar.low < min(bar.open, bar.close) / 1.6)
            continue
        wick_stops += bool(bar.high > 1.6 * max(bar.open, bar.close))
        if bar.open >= d.close.loc[pd.Timestamp(trade.entry_date)] * (1 + trade.stop_frac):
            gapped.append(trade.ret)
    trad["stops"].update(
        exits_on_bar_with_high_60pct_above_open_close=wick_stops,
        target_exits_on_bar_with_low_60pct_below_open_close=wick_targets,
        gapped_through_stop=len(gapped),
        gapped_through_stop_mean_return=float(np.mean(gapped)),
    )
    today = closed.low <= 0.9 * closed.prev_close
    yday = closed.prev_low <= 0.9 * closed.prev2_close
    trad["rule201"] = dict(
        share_triggered_on_entry_day=float(today.mean()),
        share_triggered_previous_day=float(yday.mean()),
        share_restricted_at_entry=float((today | yday).mean()),
        restricted=trade_block(closed[today | yday]),
        not_restricted=trade_block(closed[~(today | yday)]),
    )
    member = pd.concat(
        [
            pd.read_csv(STORE / "meta/sp500_membership.csv", parse_dates=["start", "end"]),
            pd.read_csv(STORE / "meta/ndx100_membership.csv", parse_dates=["start", "end"]),
        ]
    )
    is_idx = np.array(
        [
            bool(
                (
                    (member.ticker == r.symbol)
                    & (member.start <= r.entry_date)
                    & (member.end.isna() | (member.end > r.entry_date))
                ).any()
            )
            for r in closed.itertuples()
        ]
    )
    trad["easy_to_borrow_proxies"] = dict(
        note="borrow status is not in our data; proxies only",
        index_member_sp500_or_ndx100=dict(share=float(is_idx.mean()), **trade_block(closed[is_idx])),
        price_10_and_dv_100M=dict(
            share=float(((raw >= 10) & (dv >= 1e8)).mean()), **trade_block(closed[(raw >= 10) & (dv >= 1e8)])
        ),
        price_10_and_dv_500M=dict(
            share=float(((raw >= 10) & (dv >= 5e8)).mean()), **trade_block(closed[(raw >= 10) & (dv >= 5e8)])
        ),
        rest_not_price_10_dv_100M=trade_block(closed[~((raw >= 10) & (dv >= 1e8))]),
    )
    fwd = []
    for r in closed.itertuples():
        x = pre["bars"][r.symbol]
        j = x.index.get_loc(pd.Timestamp(r.exit_date)) if pd.Timestamp(r.exit_date) in x.index else len(x) - 1
        fwd.append(float(x.close.iloc[j + 252] / x.close.iloc[j] - 1) if j + 252 < len(x) else np.nan)
    fwd = np.array(fwd)
    trad["survivorship_proxy"] = dict(
        note="trades grouped by the stock's return in the 252 bars after the exit (ex post, survivors only)",
        later_down_over_60pct=trade_block(closed[fwd <= -0.6]),
        later_minus60_to_0=trade_block(closed[(fwd > -0.6) & (fwd <= 0)]),
        later_up=trade_block(closed[fwd > 0]),
        no_full_year_after=int(np.isnan(fwd).sum()),
    )
    trad["by_period"] = {}
    for label, a, b in (
        ("2000-2007", "2000-01-01", "2007-12-31"),
        ("2008-2009", "2008-01-01", "2009-12-31"),
        ("2010-2019", "2010-01-01", "2019-12-31"),
        ("2020-2023", "2020-01-01", "2023-12-31"),
        ("2024-2026", "2024-01-01", "2026-12-31"),
    ):
        x = sim["path"].ret[max(a, "2001-01-01") : b]
        trad["by_period"][label] = dict(
            path_sharpe=sharpe(x),
            path_sum_ret=float(x.sum()),
            **trade_block(closed[(closed.entry_date >= a) & (closed.entry_date <= b)]),
        )
    trad["trades_by_symbol_top10"] = {k: int(v) for k, v in closed.symbol.value_counts().head(10).items()}
    trad["days_with_position_share"] = float((sim["path"].n_pos["2001-01-01":] > 0).mean())
    out["tradability"] = trad

    # 5. wrong-company / bad-price check
    out["data_check"] = ps_data_check(sim, pre)
    doc.setdefault("diagnostics", {})["qm_parabolic_short"] = out


def b2_decompose(res: dict, names: list, path: pd.DataFrame) -> dict:
    W, r = res["weights"].astype(float), res["ret"]
    idx = path.index
    contrib = pd.DataFrame(W * r, index=idx, columns=names)
    out = {}
    for label, a, b in PERIODS_B2:
        c, x = contrib[a:b], path.ret[a:b]
        tot = c.sum().sort_values(ascending=False)
        top5 = list(tot.index[:5])
        ex = x - c[top5].sum(axis=1)
        best = x.sort_values(ascending=False)
        wo = x.drop(best.index[:10])
        held = pd.DataFrame(W > 0, index=idx, columns=names)[a:b]
        out[label] = dict(
            sum_daily_returns=float(x.sum()),
            sum_gross_contrib=float(c.sum().sum()),
            top5_names={k: float(tot[k]) for k in top5},
            bottom5_names={k: float(tot[k]) for k in tot.index[-5:]},
            top5_share_of_gross=float(tot.iloc[:5].sum() / c.sum().sum()),
            sharpe=sharpe(x),
            sharpe_without_top5_names=sharpe(ex),
            cagr=cagr(x),
            cagr_without_top5_names=cagr(ex),
            best10_days_sum=float(best.iloc[:10].sum()),
            sharpe_without_best10_days=sharpe(wo),
            cagr_without_best10_days=float(np.prod(1 + wo) ** (252 / len(x)) - 1),
            names_ever_held=int(held.any().sum()),
            n_pos_mean=float(held.sum(axis=1).mean()),
            largest_weight=float(W[(idx >= a) & (idx <= b)].max()),
            turnover_per_year=float(path.turnover[a:b].sum() / len(x) * 252),
        )
    years = {}
    rec = pd.read_csv(B2_REC / "returns.csv", parse_dates=["date"]).set_index("date")
    spy = read_daily("SPY").close.pct_change()
    for y, g in rec.groupby(rec.index.year):
        years[int(y)] = dict(
            record=float(np.prod(1 + g.ret) - 1),
            spy=float(np.prod(1 + spy.reindex(g.index).fillna(0)) - 1),
            ew_universe=float(np.prod(1 + g.bench_ew) - 1),
        )
    out["years"] = years
    return out, contrib


def b2_diag(doc: dict) -> None:
    data = b2_load("union", 5, translate=True)
    names = list(data["close"].columns)
    exact = b2_run(data, B2_CODE)
    fixed = b2_run(data, dict(B2_CODE, drift="shares", costs_on="trades"))
    dec_rec, contrib = b2_decompose(exact, names, exact["path"])
    dec_fix, _ = b2_decompose(fixed, names, fixed["path"])
    out = dict(record_engine=dec_rec, corrected_engine=dec_fix)

    # 5. data check: the 50 names with the largest absolute contribution 2013 to the end, all names held
    c = contrib["2013-01-04":]
    top = c.sum().abs().sort_values(ascending=False).head(50).index
    held = exact["weights"] > 0
    cal = data["close"].index
    mem = translate_membership(pd.read_csv(STORE / "meta/sp500_membership.csv", parse_dates=["start", "end"]))
    rows, big_moves = [], []
    for i, t in enumerate(names):
        h = held[:, i] & (cal >= "2013-01-04")
        if not h.any():
            continue
        x = read_daily(t)
        r = x.close / x.close.shift(1) - 1
        ratio = x.close_raw / x.close
        split = (ratio / ratio.shift(1) - 1).abs() > 0.2
        days = cal[h]
        # signal window of the holding: from 252 bars before the first held day to the last held day
        a = max(x.index.searchsorted(days[0]) - 273, 0)
        b = x.index.searchsorted(days[-1], side="right")
        vr = x.volume / x.volume.rolling(50, min_periods=10).mean().shift(1)
        huge = r.iloc[a:b][r.iloc[a:b].abs() > 0.4]
        for day, mv in huge.items():
            big_moves.append(
                dict(
                    ticker=t,
                    date=day.strftime("%Y-%m-%d"),
                    move=float(mv),
                    volume_ratio=float(vr.get(day, np.nan)),
                    split_that_day=bool(split.get(day, False)),
                    top50=t in top,
                )
            )
        if t in top:
            own = x.index[(x.index >= days[0]) & (x.index <= days[-1])]
            span = cal[(cal >= days[0]) & (cal <= days[-1])]
            rows.append(
                dict(
                    ticker=t,
                    contribution=float(c[t].sum()),
                    held_days=int(h.sum()),
                    first=days[0].strftime("%Y-%m-%d"),
                    last=days[-1].strftime("%Y-%m-%d"),
                    min_raw_price_over_5=bool(x.close_raw.reindex(days).min() > 4.0),
                    median_dollar_volume_musd=float((x.close * x.volume).reindex(days).median() / 1e6),
                    splits=int(split.iloc[a:b].sum()),
                    split_days_adj_move_gt_25pct=int((split & (r.abs() > 0.25)).iloc[a:b].sum()),
                    max_abs_day_move_held=float(r.reindex(days).abs().max()),
                    missing_sessions_inside=int(len(span) - len(own)),
                    membership_rows=int((mem.ticker == t).sum()),
                )
            )
    out["data_check"] = dict(
        n_names_held_2013_on=int((held[cal >= "2013-01-04"].any(axis=0)).sum()),
        top50=rows,
        moves_over_40pct_in_signal_or_holding_window=big_moves,
        n_split_days_with_adj_move_over_25pct_top50=int(sum(r["split_days_adj_move_gt_25pct"] for r in rows)),
    )
    doc.setdefault("diagnostics", {})["sector_rel_resid_mom"] = out


# days found by hand on which the adjusted series is inconsistent with a spin-off / distribution
SUSPECT_ADJ = [
    ("DHR", "2016-07-05"),
    ("XRX", "2017-01-03"),
    ("ITT", "2011-11-01"),
    ("NC", "2017-10-02"),
    ("VTR", "2015-08-18"),
    ("GNRC", "2012-07-02"),
    ("DD", "2019-06-03"),
    ("EXPE", "2011-12-21"),
]


def spinoff_scan(data: dict) -> pd.DataFrame:
    """Member stocks, 2010 on: days where raw/adjusted jumps by more than 5% AND the adjusted return
    exceeds 15% in size. A correct adjustment leaves an ordinary day."""
    rows = []
    for t in data["close"].columns:
        x = read_daily(t)
        factor = (x.close_raw / x.close).shift(1) / (x.close_raw / x.close)
        r = x.close / x.close.shift(1) - 1
        hit = (np.log(factor).abs() > np.log(1.05)) & (r.abs() > 0.15)
        for day in x.index[hit]:
            if day >= pd.Timestamp("2010-01-01"):
                rows.append(
                    dict(
                        ticker=t,
                        date=day.strftime("%Y-%m-%d"),
                        adj_factor=float(factor[day]),
                        adj_return=float(r[day]),
                        raw_return=float(x.close_raw[day] / x.close_raw.shift(1)[day] - 1),
                        member_that_day=bool(data["member"].at[day, t]) if day in data["member"].index else False,
                    )
                )
    return pd.DataFrame(rows)


def neutralise(data: dict, days: list, value: dict) -> dict:
    """Copy of the panel in which the adjusted return of each (ticker, day) becomes value (default 0):
    all earlier adjusted prices of that stock are rescaled. A sensitivity, not a correction."""
    close, opn = data["close"].copy(), data["open"].copy()
    for t, day in days:
        if t not in close.columns:
            continue
        i = close.index.get_loc(pd.Timestamp(day))
        prev = close[t].iloc[:i].dropna()
        if not len(prev) or np.isnan(close[t].iloc[i]):
            continue
        k = close[t].iloc[i] / (prev.iloc[-1] * (1 + value.get((t, day), 0.0)))
        col = close.columns.get_loc(t)
        close.iloc[:i, col] *= k
        opn.iloc[:i, col] *= k
    return dict(data, close=close, open=opn)


def b2_quality(doc: dict) -> None:
    rows = doc["registry_rows"]
    data = b2_load("union", 5, translate=True)
    names = list(data["close"].columns)
    exact = b2_run(data, B2_CODE)
    held = exact["weights"] > 0
    cal = data["close"].index
    out: dict = {}
    scan = spinoff_scan(data)
    out["adjustment_scan"] = dict(
        n_days=int(len(scan)), n_on_member_days=int(scan.member_that_day.sum()), rows=scan.round(3).to_dict("records")
    )
    # DHR 2016-07-05: true total return from raw prices including 0.5 Fortive share per share
    d, f = read_daily("DHR"), read_daily("FTV")
    true_dhr = float((d.close_raw["2016-07-05"] + 0.5 * f.close_raw["2016-07-05"]) / d.close_raw["2016-07-01"] - 1)
    i, j = cal.get_loc(pd.Timestamp("2016-07-05")), names.index("DHR")
    h = held[:, j]
    out["dhr_2016_07_05"] = dict(
        adjusted_return_in_store=float(d.close["2016-07-05"] / d.close["2016-07-01"] - 1),
        total_return_from_raw_prices=true_dhr,
        b2_weight=float(exact["weights"][i, j]),
        contribution_to_b2_that_day=float(exact["weights"][i, j] * exact["ret"][i, j]),
        b2_held_days_2016_07_to_2017_07=int(h[(cal >= "2016-07-05") & (cal <= "2017-07-31")].sum()),
    )
    for label, days, vals, note in (
        (
            "dhr_corrected",
            [("DHR", "2016-07-05")],
            {("DHR", "2016-07-05"): true_dhr},
            "DHR spin-off day set to the raw total return",
        ),
        (
            "suspect_days_zeroed",
            SUSPECT_ADJ,
            {("DHR", "2016-07-05"): true_dhr},
            "8 suspect spin-off days neutralised",
        ),
    ):
        fixed = neutralise(data, days, vals)
        out[label] = {}
        for engine, params in (
            ("record_engine", B2_CODE),
            ("corrected_engine", dict(B2_CODE, drift="shares", costs_on="trades")),
        ):
            res = b2_run(fixed, params)
            out[label][engine] = {
                lab: dict(sharpe=sharpe(res["path"].ret[a:b]), cagr=cagr(res["path"].ret[a:b]))
                for lab, a, b in PERIODS_B2
            }
            add_rows(
                rows,
                "sector_rel_resid_mom",
                "data_fix",
                dict(variant=label, engine=engine),
                res["path"].ret,
                PERIODS_B2,
                note,
            )
    # wrong-company screen over every name held from 2013
    spy = read_daily("SPY").close.pct_change()
    flags, n = [], 0
    for k, t in enumerate(names):
        h = held[:, k] & (cal >= "2013-01-04")
        if not h.any():
            continue
        n += 1
        x = read_daily(t).reindex(cal[h])
        r = read_daily(t).close.pct_change().reindex(cal[h])
        corr = float(r.corr(spy.reindex(cal[h]))) if h.sum() >= 60 else np.nan
        dv = float((x.close * x.volume).median() / 1e6)
        if (not np.isnan(corr) and corr < 0.2) or dv < 30 or x.close_raw.max() > 10000:
            flags.append(dict(ticker=t, held_days=int(h.sum()), corr_with_spy=corr, median_dv_musd=round(dv, 1)))
    out["wrong_company_screen"] = dict(
        names_screened=n, rule="corr with SPY < 0.2, median dollar volume < $30M or raw price > 10000", flagged=flags
    )
    doc["diagnostics"]["sector_rel_resid_mom"]["data_quality"] = out


def ps_extra(doc: dict) -> None:
    """Groupings of the parabolic-short trades that came out of the data check (no rule is changed)."""
    d = pd.read_csv(SCRATCH / "ps_data_check.csv")
    news = d[(d.one_day_share_of_rise > 0.7) & (d.jump_day_move > 0.5)]
    rest = d.drop(news.index)
    doc["diagnostics"]["qm_parabolic_short"]["data_check"]["one_day_news_gap_entries"] = dict(
        note="one day gives over 70% of the 20-day rise and is over +50% (buyout or trial news, not a run)",
        n=int(len(news)),
        mean_ret=float(news.ret.mean()),
        sum_ret=float(news.ret.sum()),
        others_n=int(len(rest)),
        others_mean_ret=float(rest.ret.mean()),
        others_sum_ret=float(rest.ret.sum()),
    )
    doc["diagnostics"]["qm_parabolic_short"]["data_check"]["manual_review"] = (
        "Bars of TXMD 2022-06-03, FRMM 2023-01-04, WETO 2026-08-19 (split with an adjusted move over 25% in the window) "
        "read by hand: real reverse splits, correctly factored, moves carried by 9x to 160x volume. No entry signal "
        "found that a split or a bad price created."
    )


def replication(doc: dict) -> dict:
    """PROTOCOL.md section 6.9: daily correlation at least 0.99 and Sharpe within 0.05."""

    def judge(c):
        return dict(
            corr=c["corr"],
            sharpe_diff=c["sharpe_mine"] - c["sharpe_record"],
            passes=bool(c["corr"] >= 0.99 and abs(c["sharpe_mine"] - c["sharpe_record"]) <= 0.05),
        )

    f, s2 = doc["first_pass"], doc["second_pass"]
    a, b = "sector_rel_resid_mom", "qm_parabolic_short"
    keys = ("headline_2013_2021", "holdout_2022_on")
    return {
        a: {
            "text_only": {k: judge(f[a]["compare"][k]) for k in keys},
            "with_code_details": {k: judge(s2[a]["exact_compare"][k]) for k in keys},
        },
        b: {
            "text_only_chosen_path": {
                k: judge(f[b]["daily_path_chosen"][k]) for k in ("headline_days_2004_2023", "holdout_2024_on")
            },
            "text_only_walk_forward": {k: judge(v) for k, v in f[b]["daily_path_walk_forward"].items()},
            "with_code_details": {
                k: judge(s2[b]["exact_daily_path_chosen"][k]) for k in ("headline_days_2004_2023", "holdout_2024_on")
            },
        },
    }


def diag() -> None:
    global _KEEP_RAW
    _KEEP_RAW = True
    doc = load_json()
    if "second_pass" not in doc:
        raise SystemExit("run the second stage first")
    own = {
        "grid_cell",
        "grid_average",
        "borrow",
        "drop_best5",
        "lag1",
        "adr_lag",
        "adr_floor",
        "etp",
        "data_fix",
        "ssr",
        "text_walk_forward",
    }
    doc["registry_rows"] = [r for r in doc["registry_rows"] if r["hypothesis_id"] not in own]
    b2_diag(doc)
    save_json(doc)
    ps_diag(doc)
    ps_extra(doc)
    b2_quality(doc)
    for label, v in doc["first_pass"]["qm_parabolic_short"]["daily_path_walk_forward"].items():
        doc["registry_rows"].append(
            dict(
                candidate="qm_parabolic_short",
                hypothesis_id="text_walk_forward",
                params=json.dumps("fold params of folds.json, rules read from text"),
                dataset="local store (Yahoo daily)",
                period=label,
                purpose="robustness",
                result_sharpe=v["sharpe_mine"],
                note="first pass, not an exact reproduction",
            )
        )
    doc["independent_replication"] = replication(doc)
    save_json(doc)
    print("done")


def main() -> None:
    stage = sys.argv[1] if len(sys.argv) > 1 else "first"
    if stage == "second":
        return second()
    if stage == "diag":
        return diag()
    if stage != "first":
        raise SystemExit("unknown stage")
    doc = load_json()
    if "first_pass" in doc:
        raise SystemExit("first_pass already saved; not overwriting")
    res, cmp_b2, _ = run_b2(B2_TEXT)
    ps_res, ps_out = run_ps(PS_TEXT)
    ps_res["sim"]["trades"].drop(columns=["_exit_cost"]).to_pickle(SCRATCH / "ps_trades_first.pkl")
    res["path"].to_pickle(SCRATCH / "b2_path_first.pkl")
    doc["first_pass"] = dict(
        saved_at=pd.Timestamp.now(tz="UTC").strftime("%Y-%m-%dT%H:%M:%SZ"),
        original_code_opened=False,
        sector_rel_resid_mom=dict(readings=B2_TEXT, compare=cmp_b2),
        qm_parabolic_short=dict(readings=PS_TEXT, **ps_out),
    )
    save_json(doc)
    print(json.dumps(doc["first_pass"], indent=1, default=_js))


if __name__ == "__main__":
    main()
