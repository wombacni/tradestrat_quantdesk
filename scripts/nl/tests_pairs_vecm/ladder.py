"""Extra 1 (Q15): the ladder from the thesis's code to our rule. Report only. No data is loaded
here: prices, sectors, member lists and the T-bill come in as arguments.

Steps, each on top of the one before:

a  the printed code: speeds of both stocks below -0.01 (the sign error), VECM without a constant,
   p lagged differences, ADF p-values rounded to 3 digits, rank = number of trace statistics above
   their critical value, ``coint_johansen`` as it is; one leg for "weak" pairs, legs 1 : 1; open
   above k standard deviations, close below k, same close; today's members
b  the second stock must correct with a positive speed
c  every pair trades x against beta times y
d  members as of the end of each formation window
e  entry and exit one session later; the forced exit stays on the last day
f  5 bp a side on each leg and 50 bp a year borrow
g  close when the spread crosses its mean

A period's return is the mean, over the pairs that traded, of the pair's summed log returns;
0 where none traded. From c on it is shown per unit of x (their convention, ``unit``) and per
dollar of gross exposure (``gross``). Sharpe as theirs: (mean - mean T-bill of a period) / sd of
the periods; ``sharpe_annual`` = that times sqrt(12 / months of a period), which is the annual
figure of back-to-back periods; the periods overlap, so ``newey_west_t`` (months - 1 lags) says
how sure the mean is.

**Where the printed code does something unexpected** (kept in step a, ``PRINTED_ODDITIES``), and
**what our data cannot reproduce** (``NOT_REPRODUCIBLE``), are listed below.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from tests_pairs_vecm import rule as decide
from tests_pairs_vecm import vecstats

STEPS = "abcdefg"
THRESHOLDS = (0.5, 1.0, 1.5, 2.0, 2.5, 3.0)
FORMATION_MONTHS = 12
COST_SIDE, BORROW_YEAR = 0.0005, 0.005

PRINTED_ODDITIES = (
    "filter: both speeds must be below -0.01; for the second stock correction is a positive speed",
    "rank = number of trace statistics above critical: 'rank 1' also when only r<=1 is rejected",
    "VAR order p is passed as the number of lagged differences (textbook: p - 1)",
    "VECM without a constant: beta depends on the price level, so on later dividends",
    "VAR order 0 is possible; coint_johansen then takes the price of the same day as the level",
    "a period that starts beyond the threshold gives no entry until the spread has been back "
    "inside; the first exit signal has no entry and is dropped",
    "entry and exit at the same threshold, filled at the close that gave the signal",
    "weak pairs trade one leg, chosen by the p-value alone; 'strong' means both p < 0.05, "
    "whatever the signs",
    "both legs count 1 : 1 whatever beta is",
    "a trade with zero profit is dropped, among them the entry on the last day with its forced "
    "exit, which therefore does not count as forced",
    "an ADF p-value is rounded to 3 digits before '> 0.05' (0.0504 fails)",
    "a series with one missing day gets p = 0 and is out for the period",
    "formation = Start_test to Start_trade - 1 day; the trading window includes the same day of "
    "the month 6 months later; Start_test is the first weekday of a month even if a holiday",
    "the listing keeps dates from 2024-01-01 only: that is the 2025 test (with one-month "
    "periods), the 102 periods need data from 2015-01",
    "its cut of periods (End_trade <= last date + 1 month) lets the last windows be truncated; "
    "for the 102 periods we take those that end by 31 December 2024",
    "the listing does not show how a period is averaged or how the Sharpe ratio is computed; "
    "taken from the text",
)
NOT_REPRODUCIBLE = (
    "their Yahoo download of 30 April 2025: our adjusted series differ (later dividends, "
    "single-day corrections) and names without a price file are missing",
    "their sector file: today's labels of meta/universe.csv",
    "their member list: our membership table on 30 April 2025, wrong-company series removed: "
    "503 members, 9 without a price file, 11 more without a sector label here (mostly gone since)",
    "the column order of their file (assumed alphabetical; it decides which stock is 'one')",
    "their statsmodels version (same functions, 0.15 here)",
)


@dataclass(frozen=True)
class Step:
    corrected: bool      # b
    beta_legs: bool      # c
    as_of: bool          # d
    delay: int           # e
    costs: bool          # f
    at_mean: bool        # g


def step_of(letter: str) -> Step:
    k = STEPS.index(letter)
    return Step(k >= 1, k >= 2, k >= 3, int(k >= 4), k >= 5, k >= 6)


# ------------------------------------------------------------------ dates
def periods(days: pd.DatetimeIndex, first, trade_months: int, last_end=None) -> list[tuple]:
    """``(start_test, end_test, start_trade, end_trade)`` as ``test_trade_intervals`` of the
    printed code, both ends inclusive. ``last_end``: keep periods that end by it; None: the
    printed cut, End_trade <= last date + 1 month."""
    days = days[days >= pd.Timestamp(first)]
    starts = pd.DatetimeIndex([pd.offsets.BMonthBegin().rollback(x) for x in days]).unique()
    out = []
    for start in starts:
        trade = start + pd.DateOffset(months=FORMATION_MONTHS)
        end = trade + pd.DateOffset(months=trade_months)
        limit = days.max() + pd.DateOffset(months=1) if last_end is None else pd.Timestamp(last_end)
        if end <= limit:
            out.append((start, trade - pd.Timedelta(days=1), trade, end))
    return out


# ------------------------------------------------------------------ pair selection
def find_pairs(window: pd.DataFrame, sectors: pd.Series) -> pd.DataFrame:
    """The pairs of one formation window that pass the printed filter or the corrected one.

    ``window``: log prices (days x names). Columns: x, y, beta, mean, sd, alpha_x, alpha_y, p_x,
    p_y, printed, corrected. A name with a missing day is out."""
    complete = window.columns[window.notna().all()]
    rows = []
    labels = sectors.reindex(complete).fillna("")
    for _, group in labels[labels != ""].groupby(labels[labels != ""]):
        names = sorted(group.index)
        if len(names) < 2:
            continue
        values = window[names].to_numpy(float)
        p_unit = np.round(vecstats.adf(values, None)["pvalue"], 3)
        pairs = np.stack(np.triu_indices(len(names), k=1), axis=1)
        with np.errstate(invalid="ignore"):
            pairs = pairs[(p_unit[pairs] > 0.05).all(axis=1)]
        if not len(pairs):
            continue
        order = vecstats.var_order(vecstats.var_bic(values, pairs, 10), 0)
        trace = vecstats.johansen_trace(values, pairs, order, literal=True)
        one = (order >= 0) & (decide.rank_counted(trace) == 1)
        pairs, order = pairs[one], order[one]
        if not len(pairs):
            continue
        fit = vecstats.reduced_rank(values, pairs, order, constant=False)
        alpha, p = fit["alpha"], fit["p_alpha"]
        printed = decide.printed_filter(alpha, p)
        with np.errstate(invalid="ignore"):
            corrected = ((p[:, 0] < 0.05) & (alpha[:, 0] < -0.01)) | (
                (p[:, 1] < 0.05) & (alpha[:, 1] > 0.01))
        for k in np.flatnonzero(printed | corrected):
            i, j = pairs[k]
            beta = float(-fit["beta2"][k])
            spread = values[:, i] - beta * values[:, j]
            rows.append((names[i], names[j], beta, float(spread.mean()),
                         float(spread.std(ddof=1)), float(alpha[k, 0]), float(alpha[k, 1]),
                         float(p[k, 0]), float(p[k, 1]), bool(printed[k]), bool(corrected[k])))
    return pd.DataFrame(rows, columns=["x", "y", "beta", "mean", "sd", "alpha_x", "alpha_y",
                                       "p_x", "p_y", "printed", "corrected"])


# ------------------------------------------------------------------ trades
def signals(gap: np.ndarray, sd: float, k: float, at_mean: bool) -> list[tuple]:
    """``(entry signal row, exit signal row, forced)`` in one trading window; ``gap`` = spread
    minus its formation mean. Entry where |gap| rises above k sd. Exit where it falls back below
    (printed) or where the gap crosses zero (``at_mean``); without one, on the last row."""
    with np.errstate(invalid="ignore"):
        outside = (np.abs(gap) > sd * k).astype(int)
    change = np.diff(outside, prepend=outside[0])
    if not (change == 1).any():
        return []
    n, out = len(gap), []
    if not at_mean:
        events = np.flatnonzero(change)
        kinds = change[events]
        forced = [False] * len(events)
        if kinds[-1] != -1:
            events, kinds = np.append(events, n - 1), np.append(kinds, -1)
            forced.append(True)
        for j in range(1, len(events)):
            if kinds[j] == -1:
                out.append((int(events[j - 1]), int(events[j]), forced[j]))
        return out
    free = 0
    for entry in np.flatnonzero(change == 1):
        if entry < free:
            continue
        side = np.sign(gap[entry])
        later = np.flatnonzero(side * gap[entry + 1 :] <= 0)
        leave = entry + 1 + int(later[0]) if len(later) else n - 1
        out.append((int(entry), leave, not len(later)))
        free = leave + 1
    return out


def delayed(trade: tuple, delay: int, n: int) -> tuple | None:
    """``(signal row, entry, exit, forced)`` after ``delay`` sessions; None if nothing is left.
    A forced exit stays on the last day, and a delayed one cannot leave the window."""
    signal, leave, forced = trade
    entry = signal + delay
    if not forced:
        forced = leave + delay > n - 1
        leave = min(leave + delay, n - 1)
    if entry >= n or entry >= leave:
        return None
    return signal, entry, leave, forced


def profit(x: np.ndarray, y: np.ndarray, gap: np.ndarray, pair, trade: tuple,
           step: Step) -> tuple | None:
    """``(per unit of x, per dollar of gross)`` of one trade, None if the printed code would
    drop it (no price, or no profit at all before costs)."""
    signal, entry, leave, _ = trade
    side = np.sign(gap[signal])
    leg_x = (x[leave] - x[entry]) * (-1.0 if side == 1 else 1.0)
    leg_y = (y[leave] - y[entry]) * (1.0 if side == 1 else -1.0)
    if step.beta_legs:
        total = leg_x + pair.beta * leg_y
    elif pair.p_x > 0.05:
        total = leg_y
    elif pair.p_y > 0.05:
        total = leg_x
    else:
        total = leg_x + leg_y
    if not np.isfinite(total) or total == 0:
        return None
    size = 1.0 + abs(pair.beta)
    if step.costs:
        sign_y = (1.0 if side == 1 else -1.0) * pair.beta
        short = (1.0 if side == 1 else 0.0) + (abs(pair.beta) if sign_y < 0 else 0.0)
        total -= 2 * COST_SIDE * size + short * BORROW_YEAR / 252 * (leave - entry)
    return float(total), float(total / size)


def trade_pair(x: np.ndarray, y: np.ndarray, pair, k: float, step: Step) -> list[dict]:
    """Every kept trade of one pair in one window: entry and exit rows, forced, returns."""
    gap = x - pair.beta * y - pair.mean
    out = []
    for one in signals(gap, pair.sd, k, step.at_mean):
        moved = delayed(one, step.delay, len(gap))
        if moved is None:
            continue
        value = profit(x, y, gap, pair, moved, step)
        if value is not None:
            out.append({"entry": moved[1], "exit": moved[2], "forced": moved[3],
                        "unit": value[0], "gross": value[1]})
    return out


# ------------------------------------------------------------------ the ladder
def _members(member: pd.DataFrame, day) -> set:
    row = member.loc[: pd.Timestamp(day)].iloc[-1]
    return set(row.index[row.to_numpy(dtype=float) > 0.5])


def ladder(prices: pd.DataFrame, sectors: pd.Series, today: list[str], member: pd.DataFrame,
           rf: pd.Series, *, first, trade_months: int, last_end=None, steps: str = STEPS,
           thresholds=THRESHOLDS) -> dict:
    """Run the steps over all periods of one data span.

    ``prices``: adjusted closes (days x names); ``today``: the list used as "today's members"
    (a to c); ``member``: bool days x names, read at the end of each formation window (d on).
    Returns ``{"periods": table of one row per period, step, threshold: return (unit, gross),
    pairs that traded, trades, forced trades, T-bill of the period; "pairs": selected pairs per
    period}``."""
    prices = prices.loc[prices.index >= pd.Timestamp(first)]
    logs = np.log(prices)
    wanted = {letter: step_of(letter) for letter in steps}
    table, chosen = [], []
    for start, end, open_day, close_day in periods(prices.index, first, trade_months, last_end):
        window = logs.loc[start:end]
        as_of = _members(member, end) if any(s.as_of for s in wanted.values()) else set()
        universe = sorted((set(today) | as_of) & set(logs.columns))
        found = find_pairs(window[universe], sectors)
        inside = found["x"].isin(today) & found["y"].isin(today)
        then = found["x"].isin(as_of) & found["y"].isin(as_of)
        found = found.assign(today=inside, as_of=then, period=open_day)
        chosen.append(found)
        trading = logs.loc[open_day:close_day]
        bills = rf.loc[trading.index]
        cash = float(np.prod(1.0 + bills.to_numpy()[1:]) - 1.0)
        column = {name: k for k, name in enumerate(trading.columns)}
        values = trading.to_numpy(float)
        cache: dict = {}
        for letter, step in wanted.items():
            keep = (found["corrected" if step.corrected else "printed"]
                    & found["as_of" if step.as_of else "today"])
            for k in thresholds:
                sums, trades, forced = [], 0, 0
                for pair in found[keep].itertuples():
                    key = (pair.Index, k, step.delay, step.at_mean)
                    x, y = values[:, column[pair.x]], values[:, column[pair.y]]
                    if key not in cache:
                        gap = x - pair.beta * y - pair.mean
                        moved = [delayed(t, step.delay, len(gap))
                                 for t in signals(gap, pair.sd, k, step.at_mean)]
                        cache[key] = (gap, [t for t in moved if t is not None])
                    gap, moved = cache[key]
                    kept = []
                    for one in moved:
                        value = profit(x, y, gap, pair, one, step)
                        if value is not None:
                            kept.append(value)
                            forced += one[3]
                    if kept:
                        trades += len(kept)
                        sums.append((sum(v[0] for v in kept), sum(v[1] for v in kept)))
                unit, gross = np.mean(sums, axis=0) if sums else (0.0, 0.0)
                table.append({"period": open_day, "step": letter, "threshold": k,
                              "unit": float(unit), "gross": float(gross), "pairs": len(sums),
                              "trades": trades, "forced": int(forced), "rf": cash})
    return {"periods": pd.DataFrame(table),
            "pairs": pd.concat(chosen, ignore_index=True) if chosen else pd.DataFrame()}


# ------------------------------------------------------------------ summary
def measures(returns: pd.Series, cash: pd.Series, months: int) -> dict:
    """Accumulated, mean, sd and the Sharpe ratios of a series of period returns."""
    from bench import stats

    excess = returns - cash
    sd = float(returns.std(ddof=1))
    theirs = float(excess.mean() / sd) if sd > 0 else None
    out = {"periods": int(len(returns)), "accumulated": float(returns.sum()),
           "mean": float(returns.mean()), "sd": sd, "rf_mean": float(cash.mean()),
           "sharpe": theirs,
           "sharpe_annual": None if theirs is None else theirs * float(np.sqrt(12 / months)),
           "newey_west_t": None}
    if sd > 0 and len(returns) >= 10:
        out["newey_west_t"] = stats.mean_t(excess.to_numpy(), lags=months - 1,
                                           ppy=12 // months if months <= 12 else 1)["t"]
    return out


def summary(table: pd.DataFrame, months: int) -> dict:
    """Per step and threshold, and the mean over the thresholds, for both conventions. Before
    step c only ``unit`` (their sum of legs) means anything."""
    out: dict = {}
    for letter, block in table.groupby("step"):
        step = step_of(letter)
        entry: dict = {}
        for name in ("unit", "gross") if step.beta_legs else ("unit",):
            per = {}
            for k, one in block.groupby("threshold"):
                one = one.set_index("period")
                per[str(float(k))] = {
                    **measures(one[name], one["rf"], months), "trades": int(one["trades"].sum()),
                    "forced_share": (float(one["forced"].sum() / one["trades"].sum())
                                     if one["trades"].sum() else None),
                    "periods_without_a_trade": int((one["trades"] == 0).sum())}
            together = block.groupby("period")[[name, "rf"]].mean()
            means = {key: _mean([v[key] for v in per.values()])
                     for key in ("accumulated", "mean", "sharpe", "sharpe_annual",
                                 "forced_share", "trades")}
            entry[name] = {"thresholds": per, "mean_over_thresholds": means,
                           "series_of_the_mean": measures(together[name], together["rf"], months),
                           "sharpe_order": sorted(
                               per, key=lambda k: -(per[k]["sharpe"] or -np.inf))}
        out[letter] = entry
    return out


def _mean(values: list) -> float | None:
    kept = [v for v in values if v is not None]
    return float(np.mean(kept)) if kept else None


def both_spans(prices: pd.DataFrame, sectors: pd.Series, today: list[str], member: pd.DataFrame,
               rf: pd.Series, steps: str = STEPS) -> dict:
    """The two periods of the frozen text: the 102 half-year periods that trade from January 2016
    to December 2024 (data from 2015-01), and January to April 2025 (four one-month periods,
    data from 2024-01 to 30 April 2025)."""
    main = ladder(prices.loc[:"2024-12-31"], sectors, today, member, rf, first="2015-01-01",
                  trade_months=6, last_end="2024-12-31", steps=steps)
    late = ladder(prices.loc[:"2025-04-30"], sectors, today, member, rf, first="2024-01-01",
                  trade_months=1, steps=steps)
    return {"2016-2024": {**main, "months": 6, "summary": summary(main["periods"], 6)},
            "2025": {**late, "months": 1, "summary": summary(late["periods"], 1)}}
