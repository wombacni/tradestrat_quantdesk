"""masters-r12: the rule "price rose although the funds sold", its comparisons and its lines.

Second, independent build, from ``masters-r12_plan.md`` alone. ``load(mode)`` is the only part that
touches the store. ``workshop`` goes through ``r12_door``; ``first_check`` and ``test`` raise until
the head has written the word into ``opened`` of ``ma_positions_rule.yaml``. All else are pure
functions of two tables a good: contracts by day and the weekly report.

    python scripts/research_center.py run -- python scripts/research/center/masters/r12_rule.py MODE

Timing: a report with the count of day c is known on ``available``; the part is filled at the close
of the first trading day after that day and earns from the next day on. Reports counted before 2001
make no part. Built to draft 3 of the plan. Readings of unclear points are marked ``Reading`` here
and listed in ``notes/masters-r12_build.md``.
"""

from __future__ import annotations

import importlib.util
import os
import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[4]
RULE_FILE = ROOT / "config/research/ma_positions_rule.yaml"
GROUND_FILE = ROOT / "config/research/ma_positions_ground.yaml"
HALVES_FILE = ROOT / "config/research/ma_positions_halves.yaml"
COST_FILE = ROOT / "config/research/ma_positions_costs.csv"

START = pd.Timestamp("1992-10-01")
START_YEAR = 2000  # no gain is counted up to here
LAST_DAY = {"first_check": pd.Timestamp("2014-12-31"), "test": pd.Timestamp("2021-12-31")}
CONTRACT = ["price", "price_contract", "carry", "carry_contract", "forward", "forward_contract"]
REPORT = ["market_code", "open_interest", "comm_long", "comm_short", "available"]

FOUR = ["past move alone", "trend of 250 days", "slope of the curve", "all goods held long"]
BESIDE = {  # what the rule is set against for "left over"; line 2b is the one with four books
    "past move alone": FOUR[:1],
    "trend of 20 days": ["trend of 20 days"],
    "trend of 250 days": ["trend of 250 days"],
    "the four of line 2b": FOUR,
    "all five together": [*FOUR, "trend of 20 days"],
}
MEMORY = 4  # weeks, section 3 of the plan
# Only for the table: how many of the best months and biggest goods are left out, days looked ahead.
BEST_MONTHS, BIG_GOODS, AHEAD = 5, 3, 15


class Closed(Exception):
    """The head has not opened this mode."""


def settings() -> dict:
    return yaml.safe_load(RULE_FILE.read_text())


def ground() -> dict:
    return yaml.safe_load(GROUND_FILE.read_text())["goods"]


def halves() -> dict:
    return yaml.safe_load(HALVES_FILE.read_text())


def costs() -> pd.DataFrame:
    return pd.read_csv(COST_FILE).set_index("good")


def not_thin() -> list[str]:
    c = costs()
    return sorted(c.index[c.thin == 0])


# ------------------------------------------------------------------------------------- loader


def _door():
    if "r12_door" not in sys.modules:
        spec = importlib.util.spec_from_file_location(
            "r12_door", Path(__file__).with_name("r12_door.py")
        )
        sys.modules["r12_door"] = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(sys.modules["r12_door"])
    return sys.modules["r12_door"]


def _file(name: str) -> Path:
    return Path(os.environ["QUANTDESK_STORE"]) / "ext/futures_proxies/clean" / f"{name}.parquet"


def one_row_a_day(d: pd.DataFrame) -> pd.DataFrame:
    """Weekdays only, last row of a date."""
    d = d[d.index.day_of_week < 5].sort_index(kind="stable")
    return d[~d.index.duplicated(keep="last")]


def join_codes(c: pd.DataFrame, codes: list[str], end: pd.Timestamp) -> pd.DataFrame:
    """An older code is used until the first report of the next one."""
    first = [c.report_date[c.market_code == k].min() for k in codes]
    until = [*first[1:], end + pd.Timedelta(days=1)]
    parts = [
        c[(c.market_code == k) & (c.report_date < (u if pd.notna(u) else until[-1]))]
        for k, u in zip(codes, until, strict=True)
    ]
    return pd.concat(parts).set_index("report_date").sort_index()[REPORT]


def load(mode: str) -> tuple[dict, dict]:
    """Contracts and reports by good. Dates are cut while reading, before anything is computed."""
    goods = ground()
    if mode == "workshop":
        door = _door()
        prices = {g: door.curve(g)[CONTRACT] for g in door.LEARN}
        reports = {g: door.positions(g)[REPORT] for g in door.LEARN}
        return prices, {g: r[r.index >= START] for g, r in reports.items()}
    if mode not in LAST_DAY:
        raise ValueError(f"unknown mode {mode!r}")
    if mode not in (settings().get("opened") or []):
        raise Closed(f"{mode} is not in 'opened' of {RULE_FILE.name}: only the head opens it")
    end = LAST_DAY[mode]
    first = pd.Timestamp(settings()["first_check"]["run"][0])  # no older price is read
    p = pd.read_parquet(
        _file("carver_multiple"),
        columns=[*CONTRACT, "market"],
        filters=[("market", "in", list(goods)), ("date", ">=", first), ("date", "<=", end)],
    )
    codes = [k for s in goods.values() for k in s["codes"]]
    c = pd.read_parquet(
        _file("cot_legacy"),
        filters=[
            ("market_code", "in", codes),
            ("report_date", ">=", START),
            ("report_date", "<=", end),
            ("available", "<=", end),
        ],
    ).reset_index()
    p.index, c["report_date"] = pd.to_datetime(p.index), pd.to_datetime(c.report_date)
    c["available"] = pd.to_datetime(c.available)
    if not (p.index.min() >= first and p.index.max() <= end and c.available.max() <= end):
        raise Closed("the cut of the dates failed")
    prices = {g: one_row_a_day(p[p.market == g])[CONTRACT] for g in goods}
    return prices, {g: join_codes(c, s["codes"], end) for g, s in goods.items()}


# ------------------------------------------------------------------- one good: returns and parts


def daily(d: pd.DataFrame, apart: bool) -> pd.DataFrame:
    """Return within one contract and the flag of a roll. ``apart``: years are not joined."""
    y = d.shift(1)
    same = (d.price_contract == y.price_contract).to_numpy(bool)
    linked = ~same & (d.price_contract == y.forward_contract).to_numpy(bool)
    base = np.where(same, y.price, np.where(linked, y.forward, np.nan)).astype(float)
    now = d.price.to_numpy(float)
    ok = (base > 0) & (now > 0)  # Reading: a price of zero or less has no log, so no return
    r = np.full(len(d), np.nan)
    r[ok] = now[ok] / base[ok] - 1
    roll = ~same
    if len(d):
        roll[0] = False
        if apart:
            new_year = np.r_[True, d.index.year[1:] != d.index.year[:-1]]
            r[new_year], roll[new_year] = np.nan, False
    return pd.DataFrame({"r": r, "roll": roll}, index=d.index)


def _months(contract: pd.Series) -> pd.Series:
    c = pd.to_numeric(contract.astype("string").str.slice(0, 6), errors="coerce")
    return (c // 100) * 12 + c % 100


def parts_of_good(d: pd.DataFrame, rep: pd.DataFrame, apart: bool, rule: dict) -> pd.DataFrame:
    """One row a report: push (first part), past (second part), known, fill, and beside the rule
    trend (250 days), month (20 days), slope."""
    rep = rep[rep.index >= START]
    out = pd.DataFrame(index=rep.index)
    out["known"] = pd.to_datetime(rep.available).cummax()
    # first part: the hedgers' change over its usual size
    net = (rep.comm_long - rep.comm_short).astype(float)
    gap = rep.index.to_series().diff().dt.days
    oi = rep.open_interest.shift(1).astype(float)
    good = gap.between(*rule["report_gap_days"]) & rep.market_code.eq(rep.market_code.shift(1))
    q = (net.diff() / oi.where(oi > 0)).where(good)
    usual = q.abs().expanding(min_periods=rule["usual_size_least"]).mean().shift(1)
    # older reports serve for the usual size only
    out["push"] = (q / usual.where(usual > 0)).where(rep.index >= rule["first_report"])
    out["past"] = out["trend"] = out["month"] = out["slope"] = np.nan
    out["fill"] = pd.NaT
    if d.empty or rep.empty:
        return out
    # second part: the move between the two counts over its known scale
    x = np.log1p(daily(d, apart).r)
    window = x.rolling(rule["scale_days"], min_periods=rule["scale_least"])
    scale, long_move = window.std().to_numpy(), window.sum().to_numpy()
    filled = np.r_[0.0, x.fillna(0).cumsum()]
    missing = np.r_[0, x.isna().cumsum()]
    hi = d.index.searchsorted(rep.index, side="right")  # days up to and with the count
    lo = np.r_[0, hi[:-1]]
    past = np.where((hi > lo) & (missing[hi] - missing[lo] < 2), filled[hi] - filled[lo], np.nan)
    past[0] = np.nan
    if apart:
        past[rep.index.year != rep.index.to_series().shift(1).dt.year] = np.nan
    at = np.maximum(hi - 1, 0)
    s = np.where((hi > 0) & (scale[at] > 0), scale[at], np.nan)
    out["past"] = past / s
    # beside the rule: long trend and slope of the curve on the same day
    fresh = ~np.isnan(past)
    out["trend"] = np.where(fresh, long_move[at] / s, np.nan)
    # Reading: 20 days as in the past move, less than two empty; years are not joined
    month = x.rolling(20, min_periods=19).sum()
    if apart:
        month = month.where(d.index.year == d.index.to_series().shift(19).dt.year)
    out["month"] = np.where(fresh, month.to_numpy()[at] / s, np.nan)
    months = _months(d.carry_contract) - _months(d.price_contract)
    both = (d.price > 0) & (d.carry > 0) & (months != 0)
    lean = (np.log(d.price.where(both) / d.carry.where(both)) * 12 / months.where(both)).to_numpy()
    out["slope"] = np.where(fresh, lean[at].astype(float), np.nan)
    nxt = d.index.searchsorted(out.known, side="right")
    days = np.append(d.index.to_numpy(), np.array("NaT", dtype=d.index.dtype))
    out["fill"] = days[np.minimum(nxt, len(d))]
    return out


# ------------------------------------------------------------------ all goods: weeks and the book


@dataclass
class Weeks:
    """Reports x goods (alphabetical). Ranked only where both parts exist and goods suffice."""

    push: pd.DataFrame
    past: pd.DataFrame
    trend: pd.DataFrame
    month: pd.DataFrame
    slope: pd.DataFrame
    fill: pd.Series
    n: pd.Series


def weeks(prices: dict, reports: dict, goods: list[str], apart: bool, rule: dict) -> Weeks:
    goods = sorted(goods)
    each = {g: parts_of_good(prices[g], reports[g], apart, rule) for g in goods}

    def wide(name: str) -> pd.DataFrame:
        # Reading: "this report" = the same day of count
        return pd.DataFrame({g: e[name] for g, e in each.items()}).sort_index()

    push, past, fills = wide("push"), wide("past"), wide("fill")
    both = push.notna() & past.notna()
    enough = both.sum(axis=1) >= rule["least_goods"]
    both = both.mul(enough, axis=0).astype(bool)
    # The latest first day of all ranked goods; if one never trades again, no fill (known late).
    stuck = (fills.isna() & both).any(axis=1)
    # Reading: a week without a part takes its empty place on the first day anything trades.
    fill = fills.where(both).max(axis=1).where(~stuck).where(enough, fills.min(axis=1))
    fill = pd.to_datetime(fill)
    if apart:  # positions end with the year
        fill = fill.where(fill.dt.year == fill.index.year)
    return Weeks(
        push.where(both),
        past.where(both),
        wide("trend").where(both),
        wide("month").where(both),
        wide("slope").where(both),
        fill,
        both.sum(axis=1),
    )


def rank(t: pd.DataFrame) -> pd.DataFrame:
    """Rank in a row from -1 to +1, ties shared."""
    n = t.notna().sum(axis=1)
    return (2 * t.rank(axis=1) - 1).sub(n, axis=0).div((n - 1).where(n > 1), axis=0)


def targets(score: np.ndarray, share: float) -> np.ndarray:
    """Equal stakes, one unit a side. Goods with the same score share the places left for them."""
    n = (~np.isnan(score)).sum(axis=1)
    k = np.array([round(share * int(v)) for v in n])[:, None]  # halves to even
    v = np.round(score, 9)
    a, b = v[:, :, None], v[:, None, :]  # an empty score is neither above, below nor equal
    same = np.maximum((a == b).sum(axis=2), 1)
    long = np.clip(k - (b > a).sum(axis=2), 0, same) / same
    short = np.clip(k - (b < a).sum(axis=2), 0, same) / same
    return np.where(np.isnan(v), 0.0, long - short) / np.maximum(k, 1)


@dataclass
class Market:
    """Days x goods: returns (empty = 0), rolls, cost, and which three parts are in the book.

    ``trip``: a round trip as a fraction of the stake, at the last price before the day.
    ``usual``: the round trip of the cost file, for the guard.
    """

    days: pd.DatetimeIndex
    goods: list[str]
    r: np.ndarray
    there: np.ndarray
    empty: np.ndarray
    roll: np.ndarray
    slots: np.ndarray
    flat: np.ndarray
    trip: np.ndarray
    usual: np.ndarray


def round_trip(d: pd.DataFrame, c: pd.Series) -> pd.Series:
    """Spread and fee over the value of one contract at each day's own price."""
    return (c.spread_ticks * c.tick + c.fee_usd / c.multiplier) / d.price.where(d.price > 0)


def market(prices: dict, w: Weeks, apart: bool, parts: int, cost: pd.DataFrame) -> Market:
    goods = list(w.push.columns)
    if missing := [g for g in goods if g not in cost.index]:
        raise ValueError(f"no cost for {missing}")
    one = {g: daily(prices[g], apart) for g in goods}
    r = pd.DataFrame({g: o.r for g, o in one.items()}).sort_index()
    roll = pd.DataFrame({g: o.roll for g, o in one.items()}).reindex(r.index)
    empty = pd.DataFrame({g: o.r.isna() for g, o in one.items()}).reindex(r.index)
    trip = pd.DataFrame({g: round_trip(prices[g], cost.loc[g]) for g in goods}).reindex(r.index)
    days, fills = r.index, w.fill.to_numpy()
    by_day: dict = {}
    for i, f in enumerate(fills):
        if not pd.isna(f):
            by_day.setdefault(pd.Timestamp(f), []).append(i)
    slots, now, year = np.full((len(days), parts), -1), [], None
    for t, day in enumerate(days):
        if apart and day.year != year:
            now, year = [], day.year
        if day in by_day:
            now = sorted([*now, *by_day[day]])[-parts:]  # newest by the day of the count
        slots[t, : len(now)] = now
    flat = np.zeros(len(days), bool)
    if apart:  # out at the last close of the year
        flat = np.r_[days.year[1:] != days.year[:-1], True]
    return Market(
        days,
        goods,
        r.fillna(0).to_numpy(float),
        r.notna().to_numpy(),
        empty.eq(True).to_numpy(),
        roll.eq(True).to_numpy(),
        slots,
        flat,
        trip.ffill().shift(1).to_numpy(float),
        cost.round_trip_bp[goods].to_numpy(float) / 1e4,
    )


def book(part: np.ndarray, m: Market) -> np.ndarray:
    """Share of each good held after the close of each day: mean of the three newest parts."""
    with_none = np.vstack([part, np.zeros(part.shape[1])])
    w = with_none[m.slots].sum(axis=1) / m.slots.shape[1]
    w[m.flat] = 0.0
    return w


def drifted(w: np.ndarray, m: Market) -> np.ndarray:
    """Other reading of 'the shares stay as they are': the number of contracts stays."""
    new = np.r_[True, (m.slots[1:] != m.slots[:-1]).any(axis=1) | m.flat[1:] | m.flat[:-1]]
    grown = np.cumprod(1 + m.r, axis=0)
    since = np.maximum.accumulate(np.where(new, np.arange(len(w)), 0))
    return w * grown / grown[since]


@dataclass
class Account:
    """Gain of each day in units of one unit a side."""

    gross: pd.Series
    trade: pd.Series
    rolls: pd.Series
    upper: pd.Series
    turnover: pd.Series
    held: np.ndarray
    by_good: pd.DataFrame

    def net(self, rolls: bool = True) -> pd.Series:
        return self.gross - self.trade - (self.rolls if rolls else 0)

    def net_upper(self) -> pd.Series:
        return self.gross - self.upper


def charged(m: Market, where: np.ndarray, guard: list) -> np.ndarray:
    """Cost of a round trip where one is paid. Far from the usual one: a price in another unit."""
    times = m.trip / m.usual
    wrong = where & ~((times >= guard[0]) & (times <= guard[1]))
    if wrong.any():
        t, g = np.argwhere(wrong)[0]
        raise ValueError(
            f"cost guard: {m.goods[g]} on {m.days[t].date()} {times[t, g]:.2f} times the usual"
        )
    return np.where(where, m.trip, 0.0)


def account(w: np.ndarray, m: Market, rule: dict) -> Account:
    before = np.vstack([np.zeros(w.shape[1]), w[:-1]])
    gain, change = before * m.r, np.abs(w - before)
    change[change < 1e-12] = 0.0
    rolled = m.roll & (np.abs(before) > 1e-12)
    trip = charged(m, (change > 0) | rolled, rule["cost_guard"])
    trade, rolls = change * trip / 2, np.abs(before) * rolled * trip

    def s(x) -> pd.Series:
        return pd.Series(x.sum(axis=1), index=m.days)

    by_good = pd.DataFrame(gain - trade - rolls, index=m.days, columns=m.goods)
    upper = s(trade + rolls) * rule["upper_cost"]
    return Account(s(gain), s(trade), s(rolls), upper, s(change), before, by_good)


def plain_mean(m: Market, rule: dict) -> Account:
    """All goods of the table, equal stakes among those with a return that day, one unit long.

    It pays for rolls only.
    """
    w = m.there / np.maximum(m.there.sum(axis=1), 1)[:, None]
    gain = w * m.r
    rolls = w * charged(m, m.roll & m.there, rule["cost_guard"])

    def s(x) -> pd.Series:
        return pd.Series(x.sum(axis=1), index=m.days)

    by_good = pd.DataFrame(gain - rolls, index=m.days, columns=m.goods)
    return Account(s(gain), s(0 * w), s(rolls), s(rolls) * rule["upper_cost"], s(0 * w), w, by_good)


# ------------------------------------------------------------------------- an account of a size


def contracts_of(cost: pd.DataFrame) -> pd.DataFrame:
    """Smallest contract of each good: today's value, its round trip over that of the book."""
    small = cost.small_contract_usd.notna()
    return pd.DataFrame(
        {
            "usd": cost.small_contract_usd.where(small, cost.contract_usd),
            "times": (cost.small_round_trip_bp / cost.round_trip_bp).where(small, 1.0),
        }
    )


@dataclass
class Whole:
    """An account in whole contracts; gains as a fraction of the capital."""

    gross: pd.Series
    net: pd.Series
    at_work: pd.Series
    goods: pd.Series


def whole_contracts(w: np.ndarray, m: Market, value: np.ndarray, times, capital: float) -> Whole:
    """Wanted stakes in whole contracts, fully paid: one unit a side is half of the capital.

    ``value``: dollars of one contract at the last price before each day. ``times``: its round trip
    over that of the book. The number changes only when the wanted stake does. If rounding up asks
    for more than the capital, the contract that overshoots its wanted stake most is left out.
    """
    want = w * capital / 2
    n, held, trade = np.zeros(w.shape[1]), np.zeros_like(w), np.zeros(len(w))
    change = np.abs(np.diff(w, axis=0, prepend=0)) > 1e-12
    for t in np.flatnonzero(change.any(axis=1)):
        new = np.where(change[t], np.round(want[t] / value[t]), n)
        while (stake := np.abs(new) * value[t]).sum() > capital:
            over = np.where((new != 0) & change[t], stake - np.abs(want[t]), -np.inf)
            i = int(np.argmax(over if np.isfinite(over).any() else stake))
            new[i] -= np.sign(new[i])
        paid = np.abs(new - n) * value[t]
        trade[t] = np.nansum(np.where(paid > 0, paid * m.trip[t] * times / 2, 0.0))
        n, held[t:] = new, new
    before = np.vstack([np.zeros(w.shape[1]), held[:-1]])
    stake = np.where(before != 0, before * value, 0.0)
    rolls = np.where(m.roll & (stake != 0), np.abs(stake) * m.trip * times, 0.0).sum(axis=1)
    gross = (stake * m.r).sum(axis=1)

    def s(x) -> pd.Series:
        return pd.Series(x, index=m.days)

    return Whole(
        s(gross / capital),
        s((gross - trade - rolls) / capital),
        s(np.abs(stake).sum(axis=1) / capital),
        s((stake != 0).sum(axis=1)),
    )


# ---------------------------------------------------------------------------- figures and lines


def figures(x: pd.Series, years: int) -> dict:
    """Gain a year (sum, not compounded), swing, ratio with its error, largest loss."""
    a_year = len(x) / years
    gain, swing = x.sum() / years, x.std() * np.sqrt(a_year)
    ratio = gain / swing if swing > 0 else np.nan
    level = np.r_[0.0, x.cumsum()]
    return {
        "gain": gain,
        "swing": swing,
        "ratio": ratio,
        "error": np.sqrt((1 + ratio**2 / 2) / years),
        "loss": (level - np.maximum.accumulate(level)).min(),
    }


def lead(a: pd.Series, b: pd.Series, years: int) -> tuple[float, float]:
    """Gain a year of a above b and its error."""
    f = figures(a - b, years)
    return f["gain"], f["swing"] / np.sqrt(years)


def left_over(y: pd.Series, books: pd.DataFrame, years: int) -> dict:
    """Weekly gain that the books beside it do not explain, a year, and its error.

    Least squares; the error allows for a tie over four weeks. A week holds its counted days only.
    """
    monday = y.index - pd.to_timedelta(y.index.day_of_week, unit="D")
    v, x = y.groupby(monday).sum().to_numpy(), books.groupby(monday).sum().to_numpy()
    x = np.column_stack([np.ones(len(v)), x])
    inverse = np.linalg.pinv(x.T @ x)
    beta = inverse @ x.T @ v
    z = x * (v - x @ beta)[:, None]
    middle = z.T @ z
    for k in range(1, MEMORY + 1):
        c = z[k:].T @ z[:-k]
        middle += (1 - k / (MEMORY + 1)) * (c + c.T)
    error = np.sqrt((inverse @ middle @ inverse)[0, 0])
    a_year = len(v) / years
    ties = dict(zip(books.columns, beta[1:], strict=True))
    return {"gain": beta[0] * a_year, "error": error * a_year, "ties": ties}


def by_lot(w: Weeks, inside: np.ndarray, draws: int, seed: int):
    """Scores with positions dealt out by lot at equal tie to the past move.

    Reading: b is one number, from all weeks of the run together.
    """
    q, p = rank(w.push).to_numpy(), rank(w.past).to_numpy()
    use = inside[:, None] & ~np.isnan(q)
    b = (q[use] * p[use]).sum() / (p[use] ** 2).sum() if use.any() else 0.0
    rest = q - b * p
    rows = [np.flatnonzero(~np.isnan(v)) for v in q]
    for i in range(draws):
        rng = np.random.default_rng([seed, i])
        dealt = np.full_like(q, np.nan)
        for t, c in enumerate(rows):
            if len(c):
                dealt[t, c] = b * p[t, c] + rest[t, rng.permutation(c)]
        yield rank(pd.DataFrame(dealt)).to_numpy() + p


def tie(q: np.ndarray, p: np.ndarray) -> float:
    use = ~np.isnan(q) & ~np.isnan(p)
    return float(np.corrcoef(q[use], p[use])[0, 1]) if use.sum() > 2 else np.nan


def weekly_tie(score: pd.DataFrame, w: Weeks, m: Market, apart: bool) -> pd.Series:
    """Rank correlation of the score with the move of the days after the fill, one a week."""
    grown = np.vstack([np.zeros(len(m.goods)), np.cumsum(np.log1p(m.r), axis=0)])
    out = {}
    for c, f in w.fill[w.n > 0].dropna().items():
        t = m.days.get_loc(f) + 1
        end = t + AHEAD
        if end > len(m.days) or (apart and m.days[end - 1].year != f.year):
            continue
        move = pd.Series(grown[end] - grown[t], index=m.goods).where(score.loc[c].notna())
        out[c] = score.loc[c].rank().corr(move.rank())
    return pd.Series(out, dtype=float)


def evaluate(
    prices: dict,
    reports: dict,
    goods: list[str],
    counted: list[int],
    *,
    apart: bool,
    cfg: dict,
    cost: pd.DataFrame,
    draws: int | None = None,
    full: bool = True,
) -> dict:
    """The rule, everything beside it, and the figures on the counted years."""
    rule = cfg["rule"]
    w = weeks(prices, reports, goods, apart, rule)
    m = market(prices, w, apart, rule["parts"], cost)
    on = m.days.year.isin(counted)
    years = len(counted)
    q, p = rank(w.push), rank(w.past)
    scores = {
        "rule": q + p,
        "past move alone": p,
        "trend of 20 days": rank(w.month),
        "trend of 250 days": rank(w.trend),
        "slope of the curve": rank(w.slope),
        "hedgers' change alone": q,
    }
    books, parts = {}, {}
    for name, s in scores.items():
        parts[name] = targets(s.to_numpy(float), rule["share"])
        books[name] = account(book(parts[name], m), m, rule)
    books["all goods held long"] = plain_mean(m, rule)
    held = book(parts["rule"], m)
    if full:
        for name, side in (("rule, long side", 1), ("rule, short side", -1)):
            books[name] = account(np.where(held * side > 0, held, 0.0), m, rule)
    main = books["rule"]
    n_draws = rule["draws"] if draws is None else draws
    last = pd.Timestamp(f"{max(counted)}-12-31")
    inside = np.asarray((w.fill >= f"{min(counted)}-01-01") & (w.fill <= last))
    lot, lot_tie = [], []
    for s in by_lot(w, inside, n_draws, rule["seed"]):
        g = (np.vstack([np.zeros(len(m.goods)), book(targets(s, rule["share"]), m)[:-1]]) * m.r)[on]
        lot.append(figures(pd.Series(g.sum(axis=1)), years)["ratio"])
        lot_tie.append(tie(s - p.to_numpy(), p.to_numpy()))
    lot = np.array(lot)
    res = {
        "weeks": w,
        "market": m,
        "book": held,
        "parts": parts,
        "accounts": books,
        "on": on,
        "years": years,
        "counted": counted,
        "lot": lot,
        "tie": (tie(q.to_numpy(), p.to_numpy()), float(np.mean(lot_tie)) if lot_tie else np.nan),
    }
    gross = main.gross[on]
    rule_ratio = figures(gross, years)["ratio"]
    res["place"] = float(np.mean(lot <= rule_ratio)) if len(lot) else np.nan
    res["figures"] = {
        name: {
            "gross": figures(a.gross[on], years),
            "net without rolls": figures(a.net(False)[on], years),
            "net": figures(a.net()[on], years),
            "upper": figures(a.net_upper()[on], years),
            "turnover": a.turnover[on].sum() / years,
        }
        for name, a in books.items()
    }
    res["left over"] = {
        name: left_over(gross, pd.DataFrame({k: books[k].gross[on] for k in names}), years)
        for name, names in BESIDE.items()
    }
    past = books["past move alone"]
    res["lead gross"] = lead(gross, past.gross[on], years)
    res["lead net"] = lead(main.net()[on], past.net()[on], years)
    res["score"] = scores["rule"]
    return res


def first_lines(res: dict, check: dict) -> dict[str, bool]:
    """Section 4, the lines on part one. ``check`` is ``first_check`` of the yaml."""
    f, lines, rest = res["figures"]["rule"], check["lines"], res["left over"]["the four of line 2b"]
    return {
        "1 ratio after cost": bool(f["net"]["ratio"] >= lines["ratio_net"]),
        "2a against draws by lot": bool(res["place"] >= lines["better_than_lot"]),
        "2b left over beside four books": bool(
            rest["gain"] > lines["left_over_errors"] * rest["error"]
        ),
        "3 above zero at twice the cost": bool(f["upper"]["gain"] > lines["upper_cost_gain"]),
    }


def test_lines(res: dict, lines: dict) -> dict[str, bool]:
    """Section 5, the head's lines. Fully paid = half of one unit a side; bills are beside it."""
    f = res["figures"]["rule"]
    gain, error = res["lead net"]
    return {
        "gain fully paid": bool(f["net"]["gain"] / 2 >= lines["paid_gain_net"]),
        "ratio after cost": bool(f["net"]["ratio"] >= lines["ratio_net"]),
        "above zero at twice the cost": bool(f["upper"]["gain"] > lines["upper_cost_gain"]),
        "ahead of past move in gain": bool(gain > lines["lead_errors"] * error),
    }


test_lines.__test__ = False  # not a test for pytest


# ------------------------------------------------------------------------------------- printing


def table(res: dict, title: str, apart: bool) -> str:
    on, years, m, w = res["on"], res["years"], res["market"], res["weeks"]
    pct = lambda v: f"{100 * v:7.1f}"  # noqa: E731
    o = [f"== {title}", f"goods {len(m.goods)}: {' '.join(m.goods)}"]
    o.append(
        f"years counted {years}, days {int(on.sum())}; weeks ranked {(w.n > 0).sum()} of {len(w.n)}"
    )
    o.append("one unit a side; gain and swing in % a year, not compounded; net = with rolls")
    o.append(
        f"{'':23}{'gross':>7}{'no roll':>8}{'net':>7}{'upper':>7}{'swing':>7}"
        f"{'r gross':>8}{'r noroll':>9}{'r net':>7}{'r upper':>8}{'loss':>7}{'turn':>6}{'paid':>6}"
    )
    for name, f in res["figures"].items():
        g, k, n, u = (f[x] for x in ("gross", "net without rolls", "net", "upper"))
        o.append(
            f"{name:23}{pct(g['gain'])}{pct(k['gain']):>8}{pct(n['gain'])}{pct(u['gain'])}"
            f"{pct(n['swing'])}{g['ratio']:8.2f}{k['ratio']:9.2f}{n['ratio']:7.2f}{u['ratio']:8.2f}"
            f"{pct(n['loss'])}{f['turnover']:6.1f}{100 * n['gain'] / 2:6.1f}"
        )
    main = res["accounts"]["rule"]
    f = res["figures"]["rule"]["net"]
    o.append(f"error of the rule's ratio after cost: {f['error']:.2f}")
    for x in ("gross", "net"):
        a, e = res[f"lead {x}"]
        o.append(
            f"lead over past move alone, {x}: {100 * a:.1f} points a year, error {100 * e:.1f}"
        )
    o.append("left over, gross, a year (error) beside")
    for name, rest in res["left over"].items():
        o.append(
            f"  {name:20} {100 * rest['gain']:5.1f} ({100 * rest['error']:.1f}); ties "
            + ", ".join(f"{k} {v:.2f}" for k, v in rest["ties"].items())
        )
    if len(res["lot"]):
        q = np.quantile(res["lot"], [0.1, 0.5, 0.9])
        o.append(
            f"draws by lot: {len(res['lot'])}, ratio gross 10/50/90%: {q[0]:.2f} {q[1]:.2f} "
            f"{q[2]:.2f}; rule as good or better than {100 * res['place']:.1f}%; "
            f"tie to past move {res['tie'][0]:.2f}, draws {res['tie'][1]:.2f}"
        )
    net, gross = main.net()[on], main.gross[on]
    past = res["accounts"]["past move alone"].net()[on]
    follow = weekly_tie(res["score"], w, m, apart)
    o.append("year     gross    net  upper  past net  rank tie")
    for y in res["counted"]:
        at = net.index.year == y
        t = follow[follow.index.year == y].mean()
        o.append(
            f"{y}  {pct(gross[at].sum())}{pct(net[at].sum())}{pct(main.net_upper()[on][at].sum())}"
            f"{pct(past[at].sum()):>10}{t:10.3f}"
        )
    inside = follow[follow.index.year.isin(res["counted"])]
    o.append(f"rank tie of score and the next {AHEAD} days, mean of weeks: {inside.mean():.3f}")
    month = net.groupby([net.index.year, net.index.month]).sum().sort_values()
    o.append(
        f"net gain a year without the best {BEST_MONTHS} months: "
        f"{pct(month.iloc[:-BEST_MONTHS].sum() / years).strip()}"
    )
    good = main.by_good[on].sum().sort_values(ascending=False) / years
    o.append(f"... without the {BIG_GOODS} best goods: {pct(good.iloc[BIG_GOODS:].sum()).strip()}")
    o.append("by good: " + ", ".join(f"{g} {100 * v:.1f}" for g, v in good.items()))
    held = main.held[on]
    o.append(
        f"days with a position {100 * (np.abs(held).sum(axis=1) > 0).mean():.0f}%, mean stake a "
        f"side {np.abs(held).sum(axis=1).mean() / 2:.2f}; "
        f"empty returns while held {int((m.empty[on] & (held != 0)).sum())}"
    )
    paid = np.abs(np.diff(main.held, axis=0, prepend=0)) > 1e-12
    paid = np.where(paid & on[:, None], np.vstack([m.trip[:1], m.trip[:-1]]) * 1e4, np.nan)
    o.append(
        "round trip paid, bp, low/mid/high: "
        + ", ".join(
            f"{g} {np.nanmin(v):.0f}/{np.nanmedian(v):.0f}/{np.nanmax(v):.0f}"
            for g, v in zip(m.goods, paid.T, strict=True)
            if not np.isnan(v).all()
        )
    )
    wait = (w.fill - pd.Series(w.fill.index, w.fill.index)).dt.days[w.n > 0]
    o.append(
        f"days from count to fill: median {wait.median():.0f}, longest {wait.max():.0f}; "
        f"ranked weeks never filled {int(wait.isna().sum())}"
    )
    return "\n".join(o)


def beside(one: dict, wide: dict) -> str:
    """What section 4 wants in the first lines of the report. It decides nothing."""
    f, o = one["figures"], ["beside the lines, without a say (% a year, one unit a side):"]
    for x in ("gross", "net"):
        gain, error = one[f"lead {x}"]
        o.append(f"  lead over past move alone, {x}: {100 * gain:.1f}, error {100 * error:.1f}")
    good = one["accounts"]["rule"].by_good[one["on"]].sum().sort_values() / one["years"]
    o.append(
        f"  net: long side {100 * f['rule, long side']['net']['gain']:.1f}, short side "
        f"{100 * f['rule, short side']['net']['gain']:.1f}, without the {BIG_GOODS} best goods "
        f"{100 * good.iloc[:-BIG_GOODS].sum():.1f}, with the thin goods in "
        f"{100 * wide['figures']['rule']['net']['gain']:.1f}"
    )
    o.append("  forms tried before: see trials.csv")
    return "\n".join(o)


def run(mode: str) -> None:
    prices, reports = load(mode)
    cfg, cost, clean = settings(), costs(), not_thin()
    learn = [y for y in halves()["years_learning"] if y > START_YEAR]
    apart = mode == "workshop"

    def go(goods, counted, title) -> dict:
        res = evaluate(prices, reports, goods, counted, apart=apart, cfg=cfg, cost=cost)
        print(table(res, title, apart), "\n")
        return res

    if mode == "workshop":
        go([g for g in clean if g in prices], learn, "workshop, goods that are not thin")
        go(list(prices), learn, "workshop, all learning goods")
    elif mode == "first_check":
        check = cfg["first_check"]
        one = go(clean, check["counted_years"], "PART ONE: 20 goods, closed years")
        units = halves()["units_withheld"]
        withheld = [g for g in clean if ground()[g]["unit"] in units]
        every = list(range(2001, 2015))
        go(withheld, every, "PART TWO, decides nothing: withheld goods, all years")
        wide = go(list(prices), check["counted_years"], "beside it: all 26 goods, closed years")
        print(beside(one, wide))
        for name, ok in first_lines(one, check).items():
            print(f"line {name}: {'met' if ok else 'MISSED'}")
    else:
        first, last = (pd.Timestamp(d).year for d in cfg["test"]["run"])
        counted = list(range(first, last + 1))
        one = go(clean, counted, "THE TEST: 20 goods, 2015 to 2021")
        wide = go(list(prices), counted, "beside it: all 26 goods, 2015 to 2021")
        print(beside(one, wide))
        lines = test_lines(one, cfg["test"]["lines"])
        for name, ok in lines.items():
            print(f"line {name}: {'met' if ok else 'MISSED'}")
        if not all(lines.values()):
            against = one["figures"]["rule"]["net"]["gain"] < 0
            print("verdict:", "against" if against else "not shown")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("mode: workshop, first_check or test")
    run(sys.argv[1])
