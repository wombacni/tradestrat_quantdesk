"""Shared tools of the area `volatility`. Development only: every loader cuts at 2021-12-31."""

import csv
import datetime as dt
from pathlib import Path

import numpy as np
import pandas as pd

CUT = pd.Timestamp("2021-12-31")
STORE = Path("/Users/wombacni/Documents/tradestrat_quantdesk/data/store")
EXT = STORE / "ext"
SCR = Path("/private/tmp/claude-501/s/458681496549/scratchpad/search/volatility")
HERE = Path(__file__).resolve().parent
CHANGE = pd.Timestamp("2018-02-28")  # SVXY -1x before, -0.5x from here on
COST = {"SPY": 5, "TLT": 5, "BOOK": 5, "SVXY": 10, "VIXY": 10, "VIXM": 10}


def _daily(path, key, syms, col):
    d = pd.read_parquet(
        path, columns=["date", key, col], filters=[("date", "<=", CUT), (key, "in", syms)]
    )
    d = d if "date" in d.columns else d.reset_index()
    out = d.pivot(index="date", columns=key, values=col).sort_index()
    assert out.index.max() <= CUT
    return out


def funds() -> pd.DataFrame:
    """Daily total returns on the SPY calendar."""
    px = _daily(
        EXT / "etf_daily/clean/daily.parquet",
        "ticker",
        ["SPY", "TLT", "SVXY", "VIXY", "VIXM"],
        "adj_close",
    )
    px = px.loc[px.SPY.notna()]
    return px.pct_change(fill_method=None)


def indices(cal) -> pd.DataFrame:
    """Cboe index closes on the calendar; VIX3M before its Cboe start from the daily store."""
    syms = ["VIX", "VIX3M", "VIX9D", "VVIX", "SKEW", "VXTLT", "COR3M"]
    x = _daily(EXT / "cboe_indices/clean/indices.parquet", "symbol", syms, "close")
    old = pd.read_parquet(STORE / "daily/_iVIX3M.parquet", columns=["close"])["close"]
    x["VIX3M"] = x.VIX3M.combine_first(old[old.index <= CUT])
    return x.reindex(cal)


def rf(cal) -> pd.Series:
    d = pd.read_parquet(EXT / "french/clean/f-f_research_data_factors_daily__factors_daily.parquet")
    d = d[d.index <= CUT]
    s = d[d.series == "RF"]["value"]
    return s.reindex(s.index.union(cal)).ffill().reindex(cal)


def svxy_const(r: pd.Series, lev: float) -> pd.Series:
    """SVXY at one leverage throughout: the other regime is scaled (daily reset product)."""
    was = pd.Series(np.where(r.index < CHANGE, 1.0, 0.5), r.index)
    return r * (lev / was)


def held(signal: pd.DataFrame) -> pd.DataFrame:
    """Lag 1: a weight decided on closes of t is filled at the close of t+1 and earns from t+2."""
    return signal.shift(2)


def run(w: pd.DataFrame, r: pd.DataFrame, cash: pd.Series, mult=1.0, start=None) -> pd.Series:
    """Net daily return of held weights w (already lagged); rest in bills; costs on changes."""
    w = w.fillna(0.0)
    if start is not None:
        w, r, cash = w.loc[start:], r.loc[start:], cash.loc[start:]
    rr = r[w.columns].fillna(0.0)
    gross = (w * rr).sum(axis=1) + (1 - w.sum(axis=1)) * cash
    cost = sum(w[c].diff().abs().fillna(0.0) * COST[c] * 1e-4 * mult for c in w.columns)
    return gross - cost


def turnover(w: pd.DataFrame) -> float:
    return float(w.fillna(0).diff().abs().sum(axis=1).mean() * 252)


def nw_alpha(y: pd.Series, x: pd.Series, lags=10):
    """Alpha a year, beta and Newey-West t of excess returns y on excess returns x."""
    z = pd.concat([y, x], axis=1).dropna()
    X = np.column_stack([np.ones(len(z)), z.iloc[:, 1].values])
    b = np.linalg.lstsq(X, z.iloc[:, 0].values, rcond=None)[0]
    u = X * (z.iloc[:, 0].values - X @ b)[:, None]
    S = u.T @ u
    for k in range(1, lags + 1):
        g = u[k:].T @ u[:-k]
        S += (1 - k / (lags + 1)) * (g + g.T)
    inv = np.linalg.inv(X.T @ X)
    se = np.sqrt((inv @ S @ inv)[0, 0])
    return float(b[0] * 252), float(b[1]), float(b[0] / se)


def stats(r: pd.Series, cash: pd.Series) -> dict:
    r = r.dropna()
    ex = r - cash.reindex(r.index)
    wealth = (1 + r).cumprod()
    dd = wealth / np.maximum(wealth.cummax(), 1.0) - 1
    return {
        "cagr": wealth.iloc[-1] ** (252 / len(r)) - 1,
        "vol": r.std() * np.sqrt(252),
        "sr": ex.mean() / ex.std() * np.sqrt(252),
        "dd": dd.min(),
        "dd_date": str(dd.idxmin().date()),
    }


def without(r: pd.Series, month: str) -> pd.Series:
    return r[r.index.to_period("M") != pd.Period(month, "M")]


def report(idea, variant, r, cash, spy, w=None, extra=None) -> dict:
    """One row: the rule, then SPY/bills at the same volatility over the same days."""
    r = r.dropna()
    s = stats(r, cash)
    bills = cash.reindex(r.index)
    mkt = spy.reindex(r.index).fillna(0.0)
    k = (r - bills).std() / (mkt - bills).std()
    same = bills + k * (mkt - bills)
    m = stats(same, cash)
    a, b, t = nw_alpha(r - bills, mkt - bills)
    half = r.index[len(r) // 2]
    row = {
        "idea": idea,
        "variant": variant,
        "from": str(r.index[0].date()),
        "to": str(r.index[-1].date()),
        **s,
        "same_vol_cagr": m["cagr"],
        "same_vol_sr": m["sr"],
        "same_vol_dd": m["dd"],
        "alpha": a,
        "beta": b,
        "t": t,
        "sr_h1": stats(r[r.index < half], cash)["sr"],
        "sr_h2": stats(r[r.index >= half], cash)["sr"],
        "spy_h1": stats(mkt[mkt.index < half], cash)["sr"],
        "spy_h2": stats(mkt[mkt.index >= half], cash)["sr"],
    }
    for tag, month in (("x0218", "2018-02"), ("x0320", "2020-03")):
        q = without(r, month)
        row[f"sr_{tag}"] = stats(q, cash)["sr"]
        row[f"t_{tag}"] = nw_alpha(
            q - cash.reindex(q.index), without(mkt, month) - cash.reindex(q.index)
        )[2]
    if w is not None:
        x = w.loc[r.index].fillna(0)
        row["turnover"] = turnover(x)
        row["exposure"] = float(x.sum(axis=1).mean())
    row.update(extra or {})
    return row


def log(rows, name):
    """Write the result table of one script and add its rows to trials.csv."""
    d = pd.DataFrame(rows)
    d.round(4).to_csv(HERE / f"{name}.csv", index=False)
    path = HERE / "trials.csv"
    new = not path.exists()
    with path.open("a", newline="") as f:
        out = csv.writer(f)
        if new:
            out.writerow(["idea", "variant", "period", "figure", "date"])
        for x in rows:
            fig = (
                f"cagr {x['cagr']:.3f} sr {x['sr']:.2f} dd {x['dd']:.2f} "
                f"same-vol sr {x['same_vol_sr']:.2f} "
                f"alpha {x['alpha']:.3f} t {x['t']:.1f}"
            )
            out.writerow(
                [x["idea"], x["variant"], f"{x['from']} to {x['to']}", fig, dt.date.today()]
            )
    cols = [
        c
        for c in (
            "idea",
            "variant",
            "cagr",
            "vol",
            "sr",
            "dd",
            "dd_date",
            "same_vol_sr",
            "same_vol_dd",
            "t",
            "sr_h1",
            "sr_h2",
            "sr_x0218",
            "sr_x0320",
            "exposure",
            "turnover",
        )
        if c in d
    ]
    print(d[cols].round(3).to_string(index=False))
