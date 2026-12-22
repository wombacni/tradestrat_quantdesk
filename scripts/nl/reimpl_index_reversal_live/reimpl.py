"""Independent re-implementation of `index_reversal_live` (team T5, worker 3).

Written from the frozen pre-registration, clarifications C6 and C12, protocol section 3 with
amendment A1 and the accounting described at the top of the bench engine. pandas and numpy only.

    python reimpl.py dev    task A: SPY and QQQ, results 2016-01-04 .. 2021-12-31
    python reimpl.py dax    task B: DAX replication, real data (run only when told to)

Fill day F: the order fills at the close of F and the position earns from F+1. `x[F]` is the IBS
the order of F is based on: the 15:40 (DAX 17:10) value of F, or the full bar of F-1 (lag 1).
`ok[F]` is the volatility condition known at F-1; it is the same in both forms.
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[3]
STORE = Path("data/store")
OUT_JSON = REPO / "docs/research/next-level/results/reimpl_index_reversal_live"
OUT_DAILY = STORE / "nl_results/index_reversal_live"

PPY = 252
BPS = 2.0
SPREAD = 0.025  # amendment A1; never used, the book is never above 1x
TICKERS = ("SPY", "QQQ")
DEV_START = pd.Timestamp("2016-01-04")
DEV_END = pd.Timestamp("2021-12-31")
DAX_START = pd.Timestamp("2013-10-01")
DAX_END = pd.Timestamp("2026-12-11")
EARLY_CLOSES = pd.DatetimeIndex(
    [
        "2016-11-25", "2017-07-03", "2017-11-24", "2018-07-03", "2018-11-23", "2018-12-24",
        "2019-07-03", "2019-11-29", "2019-12-24", "2020-11-27", "2020-12-24", "2021-11-26",
    ]
)
CELLS = [
    (entry, exit_rule, vix)
    for entry in (0.10, 0.20)
    for exit_rule in ("one_day", "ibs_above_half")
    for vix in ("none", "above_median")
]


def cell_name(entry: float, exit_rule: str, vix: str) -> str:
    return f"e{entry:.2f}_{exit_rule}_{vix}"


# ---------------------------------------------------------------- rule and accounting


def ibs(last, low, high) -> np.ndarray:
    """(last - low) / (high - low); 0.5 if high == low; NaN if an input is missing."""
    last, low, high = (np.asarray(a, dtype=float) for a in (last, low, high))
    rng = high - low
    with np.errstate(invalid="ignore", divide="ignore"):
        out = np.where(rng > 0, (last - low) / np.where(rng > 0, rng, 1.0), 0.5)
    return np.where(np.isnan(last) | np.isnan(low) | np.isnan(high), np.nan, out)


def state_path(x, ok, entry: float, exit_rule: str, can_order=None) -> np.ndarray:
    """Target position (0 or 1) after the close of every fill day, starting flat.

    A missing `x` or a blocked day leaves the position as it is.
    """
    x = np.asarray(x, dtype=float)
    ok = np.asarray(ok, dtype=bool)
    can = np.ones(len(x), dtype=bool) if can_order is None else np.asarray(can_order, dtype=bool)
    pos, out = 0, np.zeros(len(x))
    for i in range(len(x)):
        if can[i] and not math.isnan(x[i]):
            if pos == 0:
                if x[i] < entry and ok[i]:
                    pos = 1
            elif exit_rule == "one_day":
                if not x[i] < entry:  # the volatility filter does not apply to staying in (C6.1)
                    pos = 0
            elif exit_rule == "ibs_above_half":
                if x[i] > 0.5:
                    pos = 0
            else:
                raise ValueError(exit_rule)
        out[i] = pos
    return out


def simulate(pos: np.ndarray, ret: np.ndarray, rf: np.ndarray, w_each: float,
             bps: float = BPS) -> dict[str, np.ndarray]:
    """Bench accounting. `pos` and `ret` are T x N. An order in one instrument rewrites the book."""
    n_days, n_inst = pos.shape
    w = np.zeros(n_inst)
    previous = np.zeros(n_inst)
    out = {k: np.zeros(n_days) for k in ("net", "net2x", "exposure", "turnover")}
    out["order"] = np.zeros(n_days, dtype=bool)
    for t in range(n_days):
        long = w.sum()
        income = max(0.0, 1.0 - long) * rf[t]
        financing = max(0.0, long - 1.0) * (rf[t] + SPREAD / PPY)
        pre = float(w @ ret[t]) + income - financing
        drifted = w * (1.0 + ret[t]) / (1.0 + pre)
        cost = 0.0
        if np.any(pos[t] != previous):
            target = w_each * pos[t]
            traded = float(np.abs(target - drifted).sum())
            cost = traded * bps / 1e4
            out["turnover"][t] = traded
            out["order"][t] = True
            w = target
        else:
            w = drifted
        previous = pos[t]
        out["exposure"][t] = long
        out["net"][t] = (1.0 + pre) * (1.0 - cost) - 1.0
        out["net2x"][t] = (1.0 + pre) * (1.0 - 2.0 * cost) - 1.0
    return out


def sharpe(x: np.ndarray) -> float:
    sd = float(np.std(x, ddof=1))
    return float(np.mean(x) / sd * math.sqrt(PPY)) if sd > 0 else float("nan")


def newey_west_t(x) -> float:
    """t of the mean, Bartlett weights, lags = floor(4 (n/100)^(2/9))."""
    x = np.asarray(x, dtype=float)
    n = len(x)
    lags = int(math.floor(4.0 * (n / 100.0) ** (2.0 / 9.0)))
    u = x - x.mean()
    s = float(u @ u) / n
    for lag in range(1, lags + 1):
        s += 2.0 * (1.0 - lag / (lags + 1.0)) * float(u[lag:] @ u[:-lag]) / n
    return float(x.mean() / math.sqrt(s / n))


def summarise(net, net2x, exposure, turnover, rf) -> dict[str, float]:
    excess, excess2x = net - rf, net2x - rf
    return {
        "sharpe": sharpe(excess),
        "sharpe_2x": sharpe(excess2x),
        "mean_excess_pa": float(excess.mean() * PPY),
        "mean_excess_pa_2x": float(excess2x.mean() * PPY),
        "vol_excess_pa": float(excess.std(ddof=1) * math.sqrt(PPY)),
        "avg_exposure": float(np.mean(exposure)),
        "turnover_pa": float(np.sum(turnover) / len(turnover) * PPY),
    }


def run_grid(dates: pd.DatetimeIndex, x: np.ndarray, ok: np.ndarray, ret: np.ndarray,
             rf: np.ndarray, start: pd.Timestamp, can_order=None) -> tuple[dict, pd.DataFrame]:
    """All cells over `dates` (flat before the first one), reported from `start`."""
    n_inst = x.shape[1]
    keep = dates >= start
    sims, cells = {}, {}
    for entry, exit_rule, vix in CELLS:
        gate = ok if vix == "above_median" else np.ones(len(dates), dtype=bool)
        pos = np.column_stack(
            [state_path(x[:, i], gate, entry, exit_rule, can_order) for i in range(n_inst)]
        )
        sim = {k: v[keep] for k, v in simulate(pos, ret, rf, 1.0 / n_inst).items()}
        name = cell_name(entry, exit_rule, vix)
        sims[name] = sim
        cells[name] = summarise(sim["net"], sim["net2x"], sim["exposure"], sim["turnover"],
                                rf[keep])
        cells[name]["order_days"] = int(sim["order"].sum())
    avg = {k: np.mean([s[k] for s in sims.values()], axis=0)
           for k in ("net", "net2x", "exposure", "turnover")}
    mean = summarise(avg["net"], avg["net2x"], avg["exposure"], avg["turnover"], rf[keep])
    mean["order_days_any_cell"] = int(np.any([s["order"] for s in sims.values()], axis=0).sum())
    mean["order_days_cell_average"] = float(np.mean([c["order_days"] for c in cells.values()]))
    sims["mean"] = avg
    cols: dict[str, np.ndarray] = {"rf": rf[keep]}
    for name, sim in sims.items():
        cols[f"{name}__excess"] = sim["net"] - rf[keep]
        cols[f"{name}__net"] = sim["net"]
    cols["mean__net2x"] = avg["net2x"]
    cols["mean__exposure"] = avg["exposure"]
    daily = pd.DataFrame(cols, index=pd.DatetimeIndex(dates[keep], name="date"))
    return {"cells": cells, "mean": mean, "days": int(keep.sum())}, daily


# ---------------------------------------------------------------- task A, SPY and QQQ


def read_daily(symbol: str, end: pd.Timestamp = DEV_END) -> pd.DataFrame:
    frame = pd.read_parquet(STORE / f"daily/{symbol}.parquet", filters=[("date", "<=", end)])
    if "date" in frame.columns:
        frame = frame.set_index("date")
    frame = frame.sort_index()
    assert frame.index.max() <= end and not frame.index.duplicated().any()
    return frame


def read_minute(symbol: str, first: int = 2016, last: int = 2021) -> pd.DataFrame:
    parts = []
    for year in range(first, last + 1):
        frame = pd.read_parquet(STORE / f"intraday/{symbol}/{year}.parquet")
        if "dt" in frame.columns:
            frame = frame.set_index("dt")
        parts.append(frame)
    out = pd.concat(parts).sort_index()
    assert not out.index.duplicated().any()
    return out


def read_dtb3(end: pd.Timestamp = DEV_END) -> pd.Series:
    """DTB3 in percent; lines after `end` are skipped before parsing."""
    limit = end.strftime("%Y-%m-%d")
    dates, values = [], []
    with open(STORE / "meta/rates.csv") as handle:
        header = handle.readline().strip().split(",")
        col = header.index("dtb3")
        for line in handle:
            if line[:10] > limit:
                continue
            parts = line.strip().split(",")
            if parts[col] not in ("", ".", "nan"):
                dates.append(parts[0])
                values.append(float(parts[col]))
    return pd.Series(values, index=pd.to_datetime(dates)).sort_index()


def tbill_on_sessions(dtb3: pd.Series, sessions: pd.DatetimeIndex) -> np.ndarray:
    """Last DTB3 dated on or before the previous session, /100/252; 0 for the first session."""
    out = np.zeros(len(sessions))
    where = np.searchsorted(dtb3.index.values, sessions[:-1].values, side="right") - 1
    out[1:] = np.where(where >= 0, dtb3.to_numpy()[np.maximum(where, 0)], 0.0) / 100.0 / PPY
    return out


def median_gate(series: pd.Series) -> pd.Series:
    """True on day F if series[F-1] is strictly above the median of the 252 values ending F-1."""
    above = series > series.rolling(252, min_periods=252).median()
    return above.shift(1, fill_value=False).astype(bool)


def ibs_1540(minute: pd.DataFrame, early_days: pd.DatetimeIndex = EARLY_CLOSES) -> pd.Series:
    """IBS from the bars stamped 09:30..15:39 (early closes 09:30..12:39), bar-start stamps."""
    tod = minute.index.hour * 60 + minute.index.minute
    early = minute.index.normalize().isin(early_days)
    cutoff = np.where(early, 12 * 60 + 40, 15 * 60 + 40)
    used = minute[(tod >= 9 * 60 + 30) & (tod < cutoff)]
    grouped = used.groupby(used.index.normalize())
    last = grouped["close"].last()
    values = ibs(last, grouped["low"].min(), grouped["high"].max())
    return pd.Series(values, index=last.index)


def dev_inputs() -> dict:
    daily = {t: read_daily(t) for t in TICKERS}
    sessions = daily["SPY"].index
    for t in TICKERS:
        assert daily[t].index.equals(sessions), f"{t} calendar differs from SPY"
    ret = np.column_stack([daily[t]["close"].astype(float).pct_change().fillna(0.0)
                           for t in TICKERS])
    full = np.column_stack(
        [ibs(daily[t]["close"], daily[t]["low"], daily[t]["high"]) for t in TICKERS]
    )
    x_lag1 = np.vstack([np.full((1, len(TICKERS)), np.nan), full[:-1]])
    signal = [ibs_1540(read_minute(t)) for t in TICKERS]
    x_1540 = np.column_stack([s.reindex(sessions).to_numpy() for s in signal])
    vix = read_daily("_iVIX")["close"].astype(float).reindex(sessions)
    assert not vix.isna().any(), "VIX missing on a SPY session"
    return {
        "sessions": sessions,
        "ret": ret,
        "rf": tbill_on_sessions(read_dtb3(), sessions),
        "ok": median_gate(vix).to_numpy(),
        "x_lag1": x_lag1,
        "x_1540": x_1540,
    }


def run_dev(inputs: dict | None = None) -> tuple[dict, pd.DataFrame]:
    d = inputs or dev_inputs()
    sessions = d["sessions"]
    out, frames = {}, []
    for form, key in (("f1540", "x_1540"), ("lag1", "x_lag1")):
        # 15:40 form: flat on the first day of minute data. Lag 1: full daily history as warm-up.
        first = sessions >= DEV_START if form == "f1540" else np.ones(len(sessions), dtype=bool)
        summary, daily = run_grid(sessions[first], d[key][first], d["ok"][first],
                                  d["ret"][first], d["rf"][first], DEV_START)
        out[form] = summary
        frames.append(daily.drop(columns="rf").add_prefix(f"{form}__"))
        rf_col = daily["rf"]
    return out, pd.concat([rf_col, *frames], axis=1)


# ---------------------------------------------------------------- task B, DAX

DAX_OPEN = 9 * 60
DAX_BLOCKED = pd.DatetimeIndex(["2014-07-31", "2024-12-17"])  # C6.9: no order, position held
DAX_NO_SESSION = pd.DatetimeIndex(["2014-08-01"])


def easter_sunday(year: int) -> pd.Timestamp:
    a, b, c = year % 19, year // 100, year % 100
    d, e = b // 4, b % 4
    g = (8 * b + 13) // 25
    h = (19 * a + b - d - g + 15) % 30
    i, k = c // 4, c % 4
    el = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 19 * el) // 433
    month = (h + el - 7 * m + 90) // 25
    day = (h + el - 7 * m + 33 * month + 19) % 32
    return pd.Timestamp(year, month, day)


def is_xetra_holiday(day: pd.Timestamp) -> bool:
    md = (day.month, day.day)
    easter = easter_sunday(day.year)
    moving = {easter - pd.Timedelta(days=2), easter + pd.Timedelta(days=1)}
    if 2015 <= day.year <= 2021:
        moving.add(easter + pd.Timedelta(days=50))
    return (
        md in {(12, 24), (12, 25), (12, 26), (12, 31), (1, 1), (5, 1)}
        or (md == (10, 3) and day.year <= 2019)
        or day == pd.Timestamp("2017-10-31")
        or day in moving
    )


def is_dax_day(day: pd.Timestamp) -> bool:
    return day.weekday() < 5 and not is_xetra_holiday(day)


def year_end_session(year: int) -> pd.Timestamp:
    """Last Xetra trading day of the year: closes at 14:00."""
    day = pd.Timestamp(year, 12, 31)
    while not is_dax_day(day):
        day -= pd.Timedelta(days=1)
    return day


def dax_day_table(minute: pd.DataFrame) -> pd.DataFrame:
    """One row per session: IBS at the cut-off, IBS of the whole session, fill price."""
    days = minute.index.normalize()
    good = [d for d in days.unique() if is_dax_day(d) and d not in DAX_NO_SESSION]
    short_days = pd.DatetimeIndex([year_end_session(y) for y in sorted({d.year for d in good})])
    tod = minute.index.hour * 60 + minute.index.minute
    short = days.isin(short_days)
    close_at = np.where(short, 14 * 60, 17 * 60 + 30)
    cut_at = np.where(short, 13 * 60 + 40, 17 * 60 + 10)
    in_session = days.isin(good) & (tod >= DAX_OPEN) & (tod < close_at)

    def bar(mask):
        used = minute[mask]
        grouped = used.groupby(used.index.normalize())
        last = grouped["close"].last()
        return last, grouped["low"].min(), grouped["high"].max()

    last_full, low_full, high_full = bar(in_session)
    table = pd.DataFrame(index=pd.DatetimeIndex(last_full.index, name="date"))
    table["fill"] = last_full.astype(float)
    table["ibs_full"] = ibs(last_full, low_full, high_full)
    last_cut, low_cut, high_cut = bar(in_session & (tod < cut_at))
    table["ibs_cut"] = pd.Series(ibs(last_cut, low_cut, high_cut), index=last_cut.index)
    stamp = pd.Series(tod[in_session], index=days[in_session])
    grouped = stamp.groupby(level=0)
    table["first_bar"], table["last_bar"] = grouped.min(), grouped.max()
    table["bars"] = grouped.size()
    table["short"] = table.index.isin(short_days)
    table.loc[table.index.isin(DAX_BLOCKED), ["ibs_cut", "ibs_full"]] = np.nan
    return table


def dax_vol_gate(official: pd.Series, sessions: pd.DatetimeIndex) -> np.ndarray:
    """20-day volatility of official closes through F-1 strictly above its 252-value median."""
    official = official.dropna().sort_index()
    official = official[[is_dax_day(d) for d in official.index]]
    vol = official.pct_change().rolling(20, min_periods=20).std(ddof=1)
    above = (vol > vol.rolling(252, min_periods=252).median()).to_numpy()
    where = np.searchsorted(official.index.values, sessions.values, side="left") - 1
    return np.where(where >= 0, above[np.maximum(where, 0)], False).astype(bool)


def call_money_on_sessions(monthly: pd.Series, sessions: pd.DatetimeIndex) -> np.ndarray:
    """Call money of the previous calendar month (percent a year), /100/252.

    `monthly` is indexed by observation month. A month not yet in the file: the latest earlier one.
    """
    monthly = monthly.dropna()
    monthly = pd.Series(monthly.to_numpy(), index=monthly.index.to_period("M")).sort_index()
    wanted = sessions.to_period("M") - 1
    where = monthly.index.searchsorted(wanted, side="right") - 1
    assert (where >= 0).all(), "call money starts too late"
    return monthly.to_numpy()[where] / 100.0 / PPY


def run_dax(minute: pd.DataFrame, official: pd.Series, call_money: pd.Series,
            start: pd.Timestamp = DAX_START, end: pd.Timestamp = DAX_END):
    """Returns (summary, daily frame, session table)."""
    minute = minute[(minute.index >= start) & (minute.index < end + pd.Timedelta(days=1))]
    table = dax_day_table(minute.sort_index())
    sessions = table.index
    index_ret = table["fill"].pct_change().fillna(0.0).to_numpy()
    rf = call_money_on_sessions(call_money, sessions)
    ok = dax_vol_gate(official[official.index <= end], sessions)
    can = ~sessions.isin(DAX_BLOCKED)
    signals = {"f1710": table["ibs_cut"].to_numpy(), "lag1": table["ibs_full"].shift(1).to_numpy()}
    out, frames = {}, []
    for form, x in signals.items():
        summary, daily = run_grid(sessions, x[:, None], ok, index_ret[:, None], rf,
                                  sessions[0], can_order=can)
        index_excess = index_ret - rf
        for suffix, column in (("", "mean__net"), ("_2x", "mean__net2x")):
            excess = daily[column].to_numpy() - rf
            exposure = summary["mean"]["avg_exposure"]
            versus = excess - exposure * index_excess
            t_index, t_plain = newey_west_t(versus), newey_west_t(excess)
            summary["mean"][f"t_vs_index{suffix}"] = t_index
            summary["mean"][f"t_plain{suffix}"] = t_plain
            summary["mean"][f"t_stricter{suffix}"] = min(t_index, t_plain)
            summary["mean"][f"vs_index_pa{suffix}"] = float(versus.mean() * PPY)
        summary["index_sharpe"] = sharpe(index_ret - rf)
        out[form] = summary
        frames.append(daily.drop(columns="rf").add_prefix(f"{form}__"))
    base = pd.DataFrame({"rf": rf, "index_ret": index_ret}, index=sessions)
    return out, pd.concat([base, *frames], axis=1), table


def load_dax_real() -> tuple[pd.DataFrame, pd.Series, pd.Series]:
    parts = []
    for year in range(DAX_START.year, DAX_END.year + 1):
        frame = pd.read_parquet(STORE / f"intraday/_iGDAXI/{year}.parquet")
        if "dt" in frame.columns:
            frame = frame.set_index("dt")
        parts.append(frame)
    minute = pd.concat(parts).sort_index()
    assert not minute.index.duplicated().any()
    official = pd.read_parquet(STORE / "ext/index_daily/clean/daily.parquet",
                               filters=[("symbol", "==", "^GDAXI"), ("date", "<=", DAX_END)])
    official = official["close"].astype(float).sort_index()
    assert len(official) and not official.index.duplicated().any()
    fred = pd.read_parquet(STORE / "ext/fx_rates/clean/fred.parquet",
                           filters=[("series", "==", "IRSTCI01DEM156N"), ("date", "<=", DAX_END)])
    call = fred["value"].astype(float).sort_index()
    assert len(call)
    return minute, official, call


# ---------------------------------------------------------------- output


def write_outputs(name: str, payload: dict, daily: pd.DataFrame) -> None:
    OUT_JSON.mkdir(parents=True, exist_ok=True)
    OUT_DAILY.mkdir(parents=True, exist_ok=True)
    with open(OUT_JSON / f"{name}.json", "w") as handle:
        json.dump(payload, handle, indent=1, allow_nan=False)
        handle.write("\n")
    stem = "reimpl_dev_daily" if name == "reimpl" else f"{name}_daily"
    daily.to_csv(OUT_DAILY / f"{stem}.csv", index_label="date", float_format="%.12g")


def print_summary(out: dict) -> None:
    for form, summary in out.items():
        print(f"== {form}  ({summary['days']} days)")
        print(f"{'cell':38s} {'SR':>7s} {'SR 2x':>7s} {'expo':>6s} {'turn':>7s} {'orders':>7s}")
        rows = list(summary["cells"].items()) + [("mean", summary["mean"])]
        for name, c in rows:
            orders = c.get("order_days", c.get("order_days_any_cell"))
            print(f"{name:38s} {c['sharpe']:7.3f} {c['sharpe_2x']:7.3f} "
                  f"{c['avg_exposure']:6.3f} {c['turnover_pa']:7.2f} {orders:7d}")
        if "t_stricter" in summary["mean"]:
            m = summary["mean"]
            print(f"t vs index {m['t_vs_index']:.3f}, t plain {m['t_plain']:.3f}, "
                  f"stricter {m['t_stricter']:.3f}; 2x cost stricter {m['t_stricter_2x']:.3f}")


def main(argv: list[str]) -> None:
    task = argv[1] if len(argv) > 1 else ""
    if task == "dev":
        out, daily = run_dev()
        meta = {"period": [str(DEV_START.date()), str(DEV_END.date())], "cost_bps": BPS}
        write_outputs("reimpl", {"meta": meta, **out}, daily)
        print_summary(out)
    elif task == "dax":
        out, daily, table = run_dax(*load_dax_real())
        cut = np.where(table["short"], 13 * 60 + 30, 17 * 60)
        thin = table[(table["last_bar"] < cut) | (table["first_bar"] > DAX_OPEN + 5)]
        meta = {
            "period": [str(table.index[0].date()), str(table.index[-1].date())],
            "cost_bps": BPS,
            "sessions": len(table),
            "shortened_days": [str(d.date()) for d in table.index[table["short"]]],
            "incomplete_sessions": {
                str(d.date()): [int(r.first_bar), int(r.last_bar), int(r.bars)]
                for d, r in thin.iterrows()
            },
        }
        write_outputs("reimpl_dax", {"meta": meta, **out}, daily)
        print(json.dumps(meta, indent=1))
        print_summary(out)
    else:
        raise SystemExit("usage: reimpl.py dev|dax")


if __name__ == "__main__":
    main(sys.argv)
