"""Independent re-implementation of the frozen strategy ``xa_trend``: development period, ETFs.

Written from the text alone: prereg/xa_trend.md, prereg/README.md, CLARIFICATIONS.md C2,
PROTOCOL.md sections 3 and 4 with the amendments, and the "Conventions" section of
bench/DESIGN.md. pandas and numpy only, own day loop, no bench code. All prices are cut at
2018-12-31 right after loading. No futures.

Run: python scripts/nl/reimpl_xa_trend/reimpl.py
"""

from __future__ import annotations

import sys
from collections import deque
from pathlib import Path

import numpy as np
import pandas as pd
from numpy.lib.stride_tricks import sliding_window_view

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "data"))
import loaders_xasset  # noqa: E402

STORE = Path("data/store")
OUT = STORE / "nl_results" / "xa_trend"
DATA_END = pd.Timestamp("2018-12-31")
DEV_START = pd.Timestamp("2008-01-02")

CLASSES = {
    "equity": ["SPY", "IWM", "QQQ", "EFA", "EEM", "EWJ", "EWG", "EWU", "EWZ", "VNQ"],
    "rates_credit": ["IEI", "IEF", "TLT", "TIP", "LQD", "HYG", "EMB"],
    "commodity": ["GLD", "SLV", "DBC", "DBB", "DBA", "DBE", "USO", "UNG"],
    "currency": ["UUP", "FXE", "FXY", "FXB", "FXA", "FXF"],
}
BROAD31 = [t for names in CLASSES.values() for t in names]
CORE12 = "SPY EFA EEM VNQ IEF TLT TIP LQD HYG GLD DBC UUP".split()
UNIVERSES = {"broad31": BROAD31, "core12": CORE12}
COST_BPS = {t: 2.0 if t in ("SPY", "IWM", "QQQ", "TLT", "GLD") else 5.0 for t in BROAD31}
RULES = ("return_sign", "moving_average", "breakout")
SPEEDS = {"fast": (21, 63), "slow": (126, 252)}
MIN_RETURNS = 253
MIN_AVAILABLE = 8
VOL_COM = 60
BASKET_WINDOW = 252
TRANCHES = 4
FILL_SESSIONS = (1, 6, 11, 16)


# ---------------------------------------------------------------- data
def load_prices() -> pd.DataFrame:
    """Total-return prices on SPY sessions, cut at DATA_END; internal gaps are an error."""
    panel = loaders_xasset.load_etf_panel("adj_close", BROAD31, end=str(DATA_END.date()))
    panel = panel.loc[:DATA_END]
    panel = panel.loc[panel["SPY"].notna(), BROAD31]
    for name in BROAD31:
        own = panel[name].loc[panel[name].first_valid_index() :]
        if own.isna().any() or (own <= 0).any():
            raise ValueError(f"{name}: gap or non-positive price inside its history")
    return panel


def load_rate() -> pd.Series:
    """DTB3, percent a year, by observation date."""
    table = pd.read_csv(STORE / "meta" / "rates.csv", index_col="date", parse_dates=True)
    return table["dtb3"].dropna().sort_index().loc[:DATA_END]


def tbill_returns(rate: pd.Series, sessions: pd.DatetimeIndex) -> pd.Series:
    """Return of day t: last rate observed on or before the previous session x days / 360."""
    previous = sessions[:-1]
    observed = rate.asof(previous).to_numpy()
    days = (sessions[1:] - previous).days.to_numpy()
    return pd.Series(np.r_[np.nan, observed / 100.0 * days / 360.0], index=sessions)


def simple_returns(prices: pd.DataFrame) -> pd.DataFrame:
    return prices / prices.shift(1) - 1.0


# ---------------------------------------------------------------- states
def state_return_sign(prices: pd.DataFrame, rf: pd.Series, lookback: int) -> pd.DataFrame:
    """1 if P(t)/P(t-L) - 1 is above the compounded T-bill return of the same L sessions."""
    p = prices.to_numpy()
    out = np.zeros_like(p)
    if len(p) > lookback:
        growth = 1.0 + rf.fillna(0.0).to_numpy()
        # window i covers the returns of sessions i..i+L-1; the first one used ends at t = L
        hurdle = sliding_window_view(growth, lookback)[1:].prod(axis=1) - 1.0
        momentum = p[lookback:] / p[:-lookback] - 1.0
        out[lookback:] = momentum > hurdle[:, None]
    return pd.DataFrame(out, index=prices.index, columns=prices.columns)


def state_moving_average(prices: pd.DataFrame, lookback: int) -> pd.DataFrame:
    """1 if P(t) is above the mean of the last L closes (t included)."""
    p = prices.to_numpy()
    out = np.zeros_like(p)
    if len(p) >= lookback:
        mean = sliding_window_view(p, lookback, axis=0).mean(axis=-1)
        out[lookback - 1 :] = p[lookback - 1 :] > mean
    return pd.DataFrame(out, index=prices.index, columns=prices.columns)


def state_breakout(prices: pd.DataFrame, lookback: int) -> pd.DataFrame:
    """1 after a highest close of L, 0 after a lowest close of L//2; both on one day give 0."""
    half = lookback // 2
    high = prices.rolling(lookback, min_periods=lookback).max()
    low = prices.rolling(half, min_periods=half).min()
    event = pd.DataFrame(np.nan, index=prices.index, columns=prices.columns)
    event = event.mask(prices >= high, 1.0)
    event = event.mask(prices <= low, 0.0)  # written last: the exit wins
    return event.ffill().fillna(0.0)


def signal(
    prices: pd.DataFrame, rf: pd.Series, rule: str, lookbacks: tuple[int, ...]
) -> pd.DataFrame:
    """s = mean of the states of the lookbacks, at the close of every session."""
    if rule == "return_sign":
        states = [state_return_sign(prices, rf, n) for n in lookbacks]
    elif rule == "moving_average":
        states = [state_moving_average(prices, n) for n in lookbacks]
    elif rule == "breakout":
        states = [state_breakout(prices, n) for n in lookbacks]
    else:
        raise ValueError(rule)
    return sum(states) / len(states)


# ---------------------------------------------------------------- sizing
def ewm_vol(returns: pd.DataFrame, com: float = VOL_COM) -> pd.DataFrame:
    """Root of the exponentially weighted mean of squared returns, adjust=True."""
    return np.sqrt((returns**2).ewm(com=com, adjust=True).mean())


def availability(returns: pd.DataFrame, minimum: int = MIN_RETURNS) -> pd.DataFrame:
    return returns.notna().cumsum() >= minimum


def risk_weights(
    window: pd.DataFrame, vol: pd.Series, available: pd.Series, classes: dict[str, list[str]]
) -> pd.Series:
    """B_c * b_i for every name of ``vol``; ``window`` holds the last returns through F-1."""
    out = pd.Series(0.0, index=vol.index)
    inside: dict[str, pd.Series] = {}
    inverse_sd: dict[str, float] = {}
    for cls, names in classes.items():
        names = [n for n in names if n in vol.index and available[n]]
        if not names:
            continue  # a class without an available market has budget 0
        inverse = 1.0 / vol[names]
        b = inverse / inverse.sum()
        basket = window[names].to_numpy() @ b.to_numpy()
        if np.isnan(basket).any():
            raise ValueError(f"{cls}: missing return in the basket window")
        inside[cls] = b
        inverse_sd[cls] = 1.0 / basket.std(ddof=1)
    total = sum(inverse_sd.values())
    for cls, b in inside.items():
        out[b.index] = inverse_sd[cls] / total * b
    return out


def fill_days(sessions: pd.DatetimeIndex) -> pd.DatetimeIndex:
    """Sessions 1, 6, 11 and 16 of each calendar month."""
    number = pd.Series(1, index=sessions).groupby([sessions.year, sessions.month]).cumsum()
    return sessions[number.isin(FILL_SESSIONS).to_numpy()]


def risk_table(returns: pd.DataFrame) -> tuple[pd.DataFrame, pd.DatetimeIndex]:
    """Risk weights (s = 1) per fill day F from data through F-1, and the days F-1.

    Starts at the first fill day with MIN_AVAILABLE available names of this universe.
    """
    sessions = returns.index
    available = availability(returns)
    vol = ewm_vol(returns)
    position = {day: i for i, day in enumerate(sessions)}
    rows, fills, known = [], [], []
    for fill in fill_days(sessions):
        i = position[fill] - 1
        if i < 0 or (not fills and available.iloc[i].sum() < MIN_AVAILABLE):
            continue
        window = returns.iloc[max(0, i - BASKET_WINDOW + 1) : i + 1]
        rows.append(risk_weights(window, vol.iloc[i], available.iloc[i], CLASSES))
        fills.append(fill)
        known.append(sessions[i])
    table = pd.DataFrame(rows, index=pd.DatetimeIndex(fills, name="date"))
    return table, pd.DatetimeIndex(known)


def tranche_mean(targets: pd.DataFrame) -> pd.DataFrame:
    """Book target = mean of the four latest tranche targets; the first fill sets all four."""
    values = targets.to_numpy()
    held = deque([values[0]] * TRANCHES, maxlen=TRANCHES)
    book = [values[0]]
    for row in values[1:]:
        held.append(row)  # replaces the oldest tranche
        book.append(np.mean(held, axis=0))
    return pd.DataFrame(np.array(book), index=targets.index, columns=targets.columns)


def books(prices: pd.DataFrame, rf: pd.Series, members: list[str]) -> dict[str, pd.DataFrame]:
    """Book target per fill day F for the static mix and the six rule x speed cells."""
    own = prices[members]
    risk, known = risk_table(simple_returns(own))
    out = {"static": tranche_mean(risk)}
    for rule in RULES:
        for speed, lookbacks in SPEEDS.items():
            s = signal(own, rf, rule, lookbacks).loc[known]
            out[f"{rule}_{speed}"] = tranche_mean(risk * s.to_numpy())
    for name, book in out.items():
        if (book.to_numpy() < 0).any() or book.sum(axis=1).max() > 1 + 1e-9:
            raise ValueError(f"{name}: book outside long-only, gross at most 1")
    return out


# ---------------------------------------------------------------- day loop
def simulate(
    targets: pd.DataFrame, returns: pd.DataFrame, rf: pd.Series, bps: dict[str, float]
) -> pd.DataFrame:
    """Positions drift, fills at the close with cost, idle cash earns the T-bill.

    ``targets`` is dated by the fill day F; the new book earns from F+1.
    """
    names = list(targets.columns)
    days = returns.index[returns.index >= targets.index[0]]
    r = returns.loc[days, names].to_numpy()
    bill = rf.loc[days].to_numpy()
    wanted = dict(zip(targets.index, targets.to_numpy(), strict=True))
    rate = np.array([bps[n] for n in names]) / 1e4
    w = np.zeros(len(names))
    rows = []
    for n, day in enumerate(days):
        pre, exposure = 0.0, w.sum()
        if n > 0:
            held = w != 0
            if np.isnan(r[n][held]).any() or np.isnan(bill[n]):
                raise ValueError(f"{day.date()}: missing return")
            move = np.where(held, r[n], 0.0)
            pre = w @ move + max(0.0, 1.0 - exposure) * bill[n]
            w = w * (1.0 + move) / (1.0 + pre)
        cost = turnover = 0.0
        if day in wanted:
            trade = np.abs(wanted[day] - w)
            cost, turnover = trade @ rate, trade.sum()
            w = wanted[day].copy()
        net = (1.0 + pre) * (1.0 - cost) - 1.0
        rows.append((net, net - bill[n], cost, turnover, exposure))
    return pd.DataFrame(rows, index=days, columns=["net", "excess", "cost", "turnover", "exposure"])


def sharpe(x: pd.Series) -> float:
    return float(x.mean() / x.std(ddof=1) * np.sqrt(252))


def drawdown(net: pd.Series) -> float:
    total = (1.0 + net).cumprod()
    return float((total / total.cummax().clip(lower=1.0) - 1.0).min())


# ---------------------------------------------------------------- tests
def _column(values, name: str = "x") -> pd.DataFrame:
    index = pd.bdate_range("2021-01-04", periods=len(values))
    return pd.DataFrame({name: np.asarray(values, dtype=float)}, index=index)


def _same(got, want, tolerance: float = 1e-12) -> None:
    got, want = np.asarray(got, dtype=float), np.asarray(want, dtype=float)
    assert got.shape == want.shape, (got.shape, want.shape)
    assert np.allclose(got, want, rtol=0.0, atol=tolerance), (got, want)


def self_test() -> None:
    """Hand-computed toy cases; the look-ahead probe runs on a random panel."""
    # T-bill: Monday uses Friday's rate over 3 days, Tuesday Monday's rate over 1 day
    sessions = pd.DatetimeIndex(["2021-01-08", "2021-01-11", "2021-01-12"])
    rate = pd.Series(
        [3.6, 7.2, 10.8, 99.0],
        index=pd.DatetimeIndex(["2021-01-07", "2021-01-08", "2021-01-11", "2021-01-12"]),
    )
    _same(tbill_returns(rate, sessions).iloc[1:], [0.072 * 3 / 360, 0.108 / 360])
    _same(tbill_returns(rate.drop(sessions[1]), sessions).iloc[1:], [0.072 * 3 / 360, 0.072 / 360])

    # return_sign, L=2: day 3 has a positive return (0.99%) below the bill (1.0%), so state 0
    p = _column([100, 101, 103, 102, 102])
    bill = pd.Series([np.nan, 0.01, 0.01, 0.0, 0.0], index=p.index)
    _same(state_return_sign(p, bill, 2)["x"], [0, 0, 1, 0, 0])

    # moving_average, L=3: day 3 has close 12 = mean(11, 13, 12), strictness gives 0
    _same(state_moving_average(_column([10, 11, 13, 12, 12]), 3)["x"], [0, 0, 1, 0, 0])

    # breakout, L=7, exit window 7//2 = 3: no entry before 7 closes (day 3 is a high);
    # entry day 6; unchanged days 7, 8; exit day 9 (lowest of 3, not of 7); unchanged day 10
    path = [10, 11, 12, 13, 12.5, 12.8, 14, 13.5, 13.8, 13.0, 13.2]
    _same(state_breakout(_column(path), 7)["x"], [0, 0, 0, 0, 0, 0, 1, 1, 1, 0, 0])
    # a tie with the highest close counts
    _same(state_breakout(_column([10, 9, 8, 12, 11, 12]), 4)["x"], [0, 0, 0, 1, 0, 1])
    # day 4 is highest of 4 (tie) and lowest of 2 (tie) at once: state 0
    _same(state_breakout(_column([1, 2, 3, 4, 4]), 4)["x"], [0, 0, 0, 1, 0])
    # speed: mean of two states (moving average L=2 gives 1 on day 3, L=4 gives 0)
    mixed = _column([20, 10, 9, 10])
    _same(signal(mixed, mixed["x"] * 0, "moving_average", (2, 4))["x"], [0, 0, 0, 0.5])

    # EWMA of squares, com=1: weights 1, 1/2, 1/4 -> (16 + 0.5 + 1)e-4 / 1.75 = 0.001
    _same(ewm_vol(_column([0.02, -0.01, 0.04]), com=1)["x"].iloc[-1], np.sqrt(0.001))

    # availability counts returns, not prices
    returns = simple_returns(_column([np.nan, 1, 2, 3, 4]))
    _same(availability(returns, 3)["x"], [0, 0, 0, 0, 1])

    # class budgets: 1/v = 100 and 33.3 -> b = 0.75, 0.25; basket A = +-3%, B = +-1%,
    # so B_A : B_B = 1 : 3; class C has no available market and gets nothing
    flip = np.array([1.0, -1.0, 1.0, -1.0])
    window = pd.DataFrame(
        {"x": 0.04 * flip, "y": 0.0 * flip, "z": 0.01 * flip, "u": 0.05 * flip}
    )
    vol = pd.Series({"x": 0.01, "y": 0.03, "z": 0.02, "u": 0.02})
    classes = {"A": ["x", "y"], "B": ["z"], "C": ["u"]}
    have = pd.Series({"x": True, "y": True, "z": True, "u": False})
    w = risk_weights(window, vol, have, classes)
    _same(w[["x", "y", "z", "u"]], [0.1875, 0.0625, 0.75, 0.0])
    # y unavailable: b_x = 1, basket A = +-4%, B_A : B_B = 1 : 4
    have["y"] = False
    _same(risk_weights(window, vol, have, classes)[["x", "y", "z", "u"]], [0.2, 0.0, 0.8, 0.0])
    # target w * s, rest is cash
    target = w[["x", "y", "z", "u"]].to_numpy() * np.array([1.0, 0.5, 0.0, 1.0])
    _same(target, [0.1875, 0.03125, 0.0, 0.0])
    _same(1 - target.sum(), 0.78125)

    # fill days: February 2021 and March 2021, sessions 1, 6, 11, 16
    days = fill_days(pd.bdate_range("2021-02-01", "2021-03-31"))
    assert [f"{d:%m-%d}" for d in days] == [
        "02-01", "02-08", "02-15", "02-22", "03-01", "03-08", "03-15", "03-22"
    ]  # fmt: skip

    # tranches: first target sets all four, then the oldest is replaced
    book = tranche_mean(_column([0.4, 0.8, 0.0, 0.4, 1.0]))
    _same(book["x"], [0.4, 0.5, 0.4, 0.4, 0.55])

    # day loop: buy 50/25 on day 1, drift on day 2, sell all on day 3
    index = pd.bdate_range("2021-01-04", periods=4)
    r = pd.DataFrame({"a": [np.nan, 0.10, 0.0, 0.5], "b": [np.nan, -0.04, 0.0, 0.5]}, index=index)
    bill = pd.Series(0.001, index=index)
    orders = pd.DataFrame({"a": [0.5, 0.0], "b": [0.25, 0.0]}, index=index[[0, 2]])
    got = simulate(orders, r, bill, {"a": 2.0, "b": 5.0})
    day1 = -(0.5 * 2 + 0.25 * 5) / 1e4
    day2 = 0.5 * 0.10 + 0.25 * -0.04 + 0.25 * 0.001  # 0.04025
    wa, wb = 0.5 * 1.10 / (1 + day2), 0.25 * 0.96 / (1 + day2)
    pre3 = (1 - wa - wb) * 0.001
    cost3 = (wa / (1 + pre3) * 2 + wb / (1 + pre3) * 5) / 1e4
    day3 = (1 + pre3) * (1 - cost3) - 1
    day4 = 0.001  # all cash: the T-bill only
    _same(got["net"], [day1, day2, day3, day4])
    _same(got["excess"], [day1 - 0.001, day2 - 0.001, day3 - 0.001, 0.0])

    # look-ahead probe: change every price from session k on; books filled at F <= k stay
    random = np.random.default_rng(7)
    index = pd.bdate_range("2001-01-01", periods=700)
    steps = random.normal(0.0003, 0.01, (len(index), len(CORE12)))
    panel = pd.DataFrame(100 * np.exp(steps.cumsum(axis=0)), index=index, columns=CORE12)
    bill = pd.Series(0.0001, index=index)
    k = int(np.flatnonzero(index.isin(fill_days(index)))[-8])
    shocked = panel.copy()
    shocked.iloc[k:] *= np.exp(random.normal(0.0, 0.2, shocked.iloc[k:].shape))
    before, after = books(panel, bill, CORE12), books(shocked, bill, CORE12)
    for name in before:
        _same(after[name].loc[: index[k]], before[name].loc[: index[k]], 0.0)
        later = before[name].index > index[k]
        assert not np.allclose(after[name][later], before[name][later]), name
    print("self_test: all toy cases and the look-ahead probe passed")


# ---------------------------------------------------------------- run
def main() -> None:
    self_test()
    prices = load_prices()
    assert prices.index.max() <= DATA_END
    rf = tbill_returns(load_rate(), prices.index)
    returns = simple_returns(prices)

    runs: dict[str, pd.DataFrame] = {}
    rows, first_fills, fills = [], {}, {}
    for universe, members in UNIVERSES.items():
        made = books(prices, rf, members)
        # probe on real data: a panel cut in mid-2013 gives the same books up to that day
        cut = pd.Timestamp("2013-06-28")
        short = books(prices.loc[:cut], rf.loc[:cut], members)
        for name, book in made.items():
            _same(short[name], book.loc[:cut], 0.0)
            label = f"{name}_{universe}"
            runs[label] = simulate(book, returns[members], rf, COST_BPS)
            full = book.reindex(columns=BROAD31, fill_value=0.0)
            full.insert(0, "cell", label)
            rows.append(full)
            first_fills[label] = book.index[0]
            fills[label] = (len(book), int((book.index >= DEV_START).sum()))

    cells = [f"{a}_{b}_{u}" for a in RULES for b in SPEEDS for u in UNIVERSES]
    columns: dict[str, pd.Series] = {}
    for name in cells:
        for kind in ("excess", "net"):
            columns[f"{name}_{kind}"] = runs[name].loc[DEV_START:, kind]
    for kind in ("excess", "net"):
        columns[f"average_{kind}"] = sum(columns[f"{c}_{kind}"] for c in cells) / len(cells)
        statics = [runs[f"static_{u}"].loc[DEV_START:, kind] for u in UNIVERSES]
        columns[f"static_{kind}"] = sum(statics) / len(statics)
    daily = pd.DataFrame(columns)
    daily.index.name = "date"
    assert not daily.isna().any().any()

    OUT.mkdir(parents=True, exist_ok=True)
    daily.to_parquet(OUT / "reimpl_dev.parquet")
    weights = pd.concat(rows)
    weights.index.name = "date"
    weights.to_parquet(OUT / "reimpl_dev_weights.parquet")

    print(f"report window {daily.index[0].date()} to {daily.index[-1].date()}, {len(daily)} days")
    print(f"{'cell':38s} {'SR_exc':>7s} {'exc%/y':>7s} {'vol%':>6s} {'turn/y':>6s} "
          f"{'expo':>5s} {'first fill':>10s} {'fills':>5s} {'dev':>4s}")  # fmt: skip
    years = len(daily) / 252
    for name in cells + [f"static_{u}" for u in UNIVERSES]:
        x = runs[name].loc[DEV_START:]
        print(f"{name:38s} {sharpe(x.excess):7.4f} {x.excess.mean() * 25200:7.3f} "
              f"{x.excess.std() * np.sqrt(252) * 100:6.3f} {x.turnover.sum() / years:6.2f} "
              f"{x.exposure.mean():5.3f} {first_fills[name].date()} {fills[name][0]:5d} "
              f"{fills[name][1]:4d}")  # fmt: skip
    for name in ("average", "static"):
        x = daily[f"{name}_excess"]
        print(f"{name:38s} {sharpe(x):7.4f} {x.mean() * 25200:7.3f} "
              f"{x.std() * np.sqrt(252) * 100:6.3f}   net SR (mean/sd of net) "
              f"{sharpe(daily[f'{name}_net']):.4f}")  # fmt: skip
    print(f"max drawdown (net): average {drawdown(daily['average_net']):.4f}, "
          f"static {drawdown(daily['static_net']):.4f}")  # fmt: skip
    print("cells with positive net total return:",
          sum((1 + daily[f"{c}_net"]).prod() > 1 for c in cells), "of", len(cells))  # fmt: skip


if __name__ == "__main__":
    main()
