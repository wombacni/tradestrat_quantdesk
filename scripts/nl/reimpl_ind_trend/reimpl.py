"""Independent re-implementation of ``ind_trend`` (team T4, worker 3), development period only.

Written from prereg/ind_trend.md, prereg/README.md, PROTOCOL.md and CLARIFICATIONS.md C4 alone.
Only numpy, pandas and the French data loader are used: no bench, no engine, no developer code.
The constants are the numbers of the pre-registration text, on purpose not shared with any config.

Row indices: ``t`` / ``d`` count sessions, row 0 is the first warm-up session (first close).
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

DEV_START = pd.Timestamp("2000-01-03")
DEV_END = pd.Timestamp("2018-12-31")
WARMUP = 261
COST = 5e-4
MIN_RETURNS = 260
VOL_N = 63
BAND = 0.2
K = 2.8
LOOKBACKS = (21, 63, 126, 252)
MA_N = 200
CHANNELS = {"channel_20_40": (20, 40), "channel_40_80": (40, 80), "channel_80_160": (80, 160)}
RULES = [*CHANNELS, "return_signs", "average_200"]
SIZINGS = ["inverse_vol", "equal"]
OUT = Path("data/store/nl_reimpl/ind_trend")


def load() -> tuple[pd.DataFrame, pd.Series, pd.Series]:
    """Industry returns, market total return and rf; cut at DEV_END right after loading."""
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "data"))
    import loaders_factors as lf

    ind = lf.load_french("48_industry_portfolios_daily", "vw_returns_daily").loc[:DEV_END]
    ff = lf.french_us_factors("daily", "ff3").loc[:DEV_END]
    first = ind.index.searchsorted(DEV_START)
    ind = ind.iloc[first - WARMUP:]
    ff = ff.reindex(ind.index)
    assert ind.shape[1] == 48 and ind.index[WARMUP] == DEV_START
    assert ind.index[0] == pd.Timestamp("1998-12-18")
    assert ff[["mkt_rf", "rf"]].notna().all().all()
    return ind, ff["mkt_rf"] + ff["rf"], ff["rf"]


def level(returns: np.ndarray) -> np.ndarray:
    """Chained level. Row 0 is the first close; a missing return carries the level."""
    growth = 1.0 + np.nan_to_num(returns)
    growth[0] = 1.0
    return np.cumprod(growth, axis=0)


def channel_state(p: np.ndarray, n: int, m: int, k: float = K) -> np.ndarray:
    """0/1 state of the channel rule for one level series."""
    s = pd.Series(p)
    change = s.diff().abs()  # row 0 has no change, so n changes need n + 1 closes
    upper = np.minimum(s.rolling(n).max(),
                       s.ewm(span=n, adjust=False).mean() + k * change.rolling(n).mean())
    lower = np.maximum(s.rolling(m).min(),
                       s.ewm(span=m, adjust=False).mean() - k * change.rolling(m).mean())
    upper, lower = upper.to_numpy(), lower.to_numpy()
    state = np.zeros(len(p))
    held, stop = False, np.nan
    for t in range(1, len(p)):
        if held:
            if p[t] <= stop:
                held = False  # one change a day: entry again from the next day
            else:
                stop = max(stop, lower[t])  # this is stop(t+1)
        elif p[t] >= upper[t - 1] and not np.isnan(lower[t]):  # NaN upper compares False
            held, stop = True, lower[t]
        state[t] = held
    return state


def return_signs_state(p: np.ndarray, rf: np.ndarray,
                       lookbacks: tuple[int, ...] = LOOKBACKS) -> np.ndarray:
    """Share of lookbacks whose price return beats the compounded T-bill return."""
    bill = np.cumprod(1.0 + rf)
    state = np.zeros(len(p))
    for n in lookbacks:
        state[n:] += p[n:] / p[:-n] > bill[n:] / bill[:-n]
    return state / len(lookbacks)


def average_state(p: np.ndarray, n: int = MA_N) -> np.ndarray:
    return (p > pd.Series(p).rolling(n).mean().to_numpy()).astype(float)


def rule_states(rule: str, levels: np.ndarray, rf: np.ndarray) -> np.ndarray:
    """States (T x series) of one rule."""
    def one(p: np.ndarray) -> np.ndarray:
        if rule in CHANNELS:
            return channel_state(p, *CHANNELS[rule])
        if rule == "return_signs":
            return return_signs_state(p, rf)
        if rule == "average_200":
            return average_state(p)
        raise ValueError(rule)

    return np.column_stack([one(levels[:, i]) for i in range(levels.shape[1])])


def base_weights(returns: pd.DataFrame, sizing: str, min_returns: int = MIN_RETURNS,
                 vol_n: int = VOL_N) -> tuple[np.ndarray, np.ndarray]:
    """Weight at state 1 (T x N) and availability (T x N)."""
    have = returns.notna().to_numpy().copy()
    have[0] = False  # row 0 is the first close, not a return
    avail = np.cumsum(have, axis=0) >= min_returns
    if sizing == "equal":
        raw = avail.astype(float)
    elif sizing == "inverse_vol":
        sd = returns.rolling(vol_n).std().to_numpy()  # sample sd, through d
        assert np.isfinite(sd[avail]).all() and (sd[avail] > 0).all()
        raw = np.divide(1.0, sd, out=np.zeros_like(sd), where=avail)
    else:
        raise ValueError(sizing)
    total = raw.sum(axis=1, keepdims=True)
    return np.divide(raw, total, out=np.zeros_like(raw), where=total > 0), avail


def order_rows(state: np.ndarray, base: np.ndarray, avail: np.ndarray, returns: np.ndarray,
               band: float = BAND) -> dict[int, np.ndarray]:
    """Weights rows by signal row d. ``returns`` must be free of NaN (carried = 0).

    ``book`` is the weight the signal computes itself at close d: a row dated d-1 fills at close
    d as written; otherwise the book drifts with the return of d, costs and T-bill ignored.
    """
    rows: dict[int, np.ndarray] = {}
    book = np.zeros(state.shape[1])
    for d in range(len(state)):
        if d - 1 in rows:
            book = rows[d - 1].copy()
        else:
            book = book * (1.0 + returns[d]) / (1.0 + book @ returns[d])
        target = state[d] * base[d]
        changed = state[d] != state[d - 1] if d else np.zeros(state.shape[1], dtype=bool)
        trigger = avail[d] & (changed | (np.abs(target - book) > band * target))
        if not trigger.any():
            continue
        row = np.where(trigger, target, book)
        if row.sum() > 1.0:
            row = row / row.sum()
        rows[d] = row
    return rows


def simulate(rows: dict[int, np.ndarray], returns: np.ndarray, rf: np.ndarray,
             cost: float = COST) -> tuple[np.ndarray, np.ndarray]:
    """One account: daily net return and traded value (share of NAV) per session."""
    w = np.zeros(returns.shape[1])
    net, turnover = np.zeros(len(returns)), np.zeros(len(returns))
    for t in range(len(returns)):
        pre = w @ returns[t] + (1.0 - w.sum()) * rf[t]
        w = w * (1.0 + returns[t]) / (1.0 + pre)
        net[t] = pre
        if t - 1 in rows:  # row dated t-1 fills at the close of t, earns from t+1
            turnover[t] = np.abs(rows[t - 1] - w).sum()
            net[t] = (1.0 + pre) * (1.0 - cost * turnover[t]) - 1.0
            w = rows[t - 1].copy()
    return net, turnover


def sharpe(excess: pd.Series) -> float:
    return float(excess.mean() / excess.std(ddof=1) * np.sqrt(252))


def run(ind: pd.DataFrame, market: pd.Series, rf_s: pd.Series):
    """All cells, B1, B2. Returns net returns (DataFrame) and a statistics table."""
    returns, rf = np.nan_to_num(ind.to_numpy()), rf_s.to_numpy()
    levels = level(ind.to_numpy())
    market_level = level(market.to_numpy())[:, None]
    sizes = {s: base_weights(ind, s) for s in SIZINGS}
    period = ind.index >= DEV_START
    fillable = len(ind) - 1  # a row dated the last session would fill after the cut

    net, stats = {}, {}

    def one(name: str, state: np.ndarray, sizing: str) -> None:
        base, avail = sizes[sizing]
        rows = order_rows(state, base, avail, returns)
        r, turn = simulate(rows, returns, rf)
        net[name] = r[period]
        stats[name] = {
            "turnover_a_year": turn[period].sum() / period.sum() * 252,
            "order_days": sum(d < fillable for d in rows),
            "rows_written": len(rows),
            "first_row": ind.index[min(rows)].date(),
        }

    for rule in RULES:
        own = rule_states(rule, levels, rf)
        mkt = np.repeat(rule_states(rule, market_level, rf), ind.shape[1], axis=1)
        for sizing in SIZINGS:
            one(f"{rule}__{sizing}", own, sizing)
            one(f"B2_{rule}__{sizing}", mkt, sizing)
    for sizing in SIZINGS:
        one(f"B1_{sizing}", np.ones_like(returns), sizing)

    net = pd.DataFrame(net, index=ind.index[period])
    cells = [f"{r}__{s}" for r in RULES for s in SIZINGS]
    groups = {"average": cells, "B1_average": [f"B1_{s}" for s in SIZINGS],
              "B2_average": [f"B2_{c}" for c in cells]}
    for name, members in groups.items():
        net[name] = net[members].mean(axis=1)
        stats[name] = {k: np.mean([stats[m][k] for m in members])
                       for k in ("turnover_a_year", "order_days")}
    order = [*cells, "average", "B1_inverse_vol", "B1_equal", "B1_average",
             *groups["B2_average"], "B2_average"]
    net = net[order]
    table = pd.DataFrame(stats).T.loc[order]
    excess = net.sub(rf_s[period], axis=0)
    table.insert(0, "excess_sharpe", [sharpe(excess[c]) for c in order])
    return net, excess, table


def main() -> None:
    net, excess, table = run(*load())
    OUT.mkdir(parents=True, exist_ok=True)
    net.to_parquet(OUT / "net.parquet")
    excess.to_parquet(OUT / "excess.parquet")
    table.astype({"first_row": str}).to_parquet(OUT / "stats.parquet")
    with pd.option_context("display.width", 200):
        print(table.to_string(float_format=lambda x: f"{x:.4f}"))
    print(f"days {len(net)}: {net.index[0].date()} to {net.index[-1].date()}; saved to {OUT}")


if __name__ == "__main__":
    main()
