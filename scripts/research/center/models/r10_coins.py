"""models-r10, sheets 2 and 3: deposits ranked across coins, and the Korean arrival short.

    python r10_coins.py ef_deposit_rank --count | --run
    python r10_coins.py ca_korea_arrival --count | --run

Signals, cases and gains are pure functions; only the loaders at the end read the store. `--count`
never calls a function that turns a price into a gain.

Readings (the plainest, where a sheet leaves something open)

Both cards
- Hourly bars and funding: the desk's perpetual tables, which end with 31 December 2024. The two
  holes of 2022 in them are filled from the same coin's spot bars, scaled by the ratio of the last
  hour before the hole (data sheet: fill from spot or shut out).
- R2 holds for coins too: money held long pays the T-bill for the time held, money sold short earns
  nothing. Funding is charged on the stake at entry. A contract that has ended leaves at its last
  traded price. Positions are marked at 00:00 UTC.
- "Return a year in money of the account" is the lead plus the T-bill on the whole account.

ef_deposit_rank
- A coin without a trade in the entry hour is left out; its side's money is spread over the others.
- A block's figure is the mean of its days that hold a position; a block without one counts as zero.
- Calendar months run from the month of the first day d to the month of the last exit.

ca_korea_arrival
- "First won market anywhere" as r07_count.py builds it: of the arrivals whose perpetual is old
  enough, the first one of each coin.
- Two differences from case(): funding stops with the position (case() summed three days even after
  a stop), and a contract ending inside the hold stays a case (case() dropped it). An entry needs a
  trade in the entry hour.
- Market leg: perpetuals above the middle of 10 million dollars that trade in the entry hour, equal
  money at entry. When the short is stopped in an hour, the basket is sold at that hour's end (the
  stop is not known before). It pays funding and the T-bill, no trading cost.
- Comparison: from the same list, without the coin itself and coins with an arrival within seven
  days; each gets the rule's own measure (short plus its market leg). Fewer than five: those there.
- "Bithumb alone" = the cases whose first won market was Bithumb.
"""

from __future__ import annotations

import sys
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
import r10_common as c

DAY = pd.Timedelta(days=1)
# windows (hours begun) that hold the two holes of 2022 in the perpetual bars
HOLES = (
    ("2022-02-26 00:00", "2022-03-01 02:00"),
    ("2022-04-01 00:00", "2022-04-03 02:00"),
)


# ------------------------------------------------------------------------------- hourly bars
def ffill(a: np.ndarray) -> np.ndarray:
    """Each row's last finite value up to each column."""
    at = np.where(np.isfinite(a), np.arange(a.shape[1]), 0)
    np.maximum.accumulate(at, axis=1, out=at)
    return a[np.arange(a.shape[0])[:, None], at]


@dataclass
class Hours:
    """Coins x hours; an hour is named by its start, `hours[0]` is a midnight. `fund[i, t]` is the
    rate settled at the moment `hours[t]`. Hours without a trade are NaN."""

    symbol: np.ndarray
    hours: pd.DatetimeIndex
    open: np.ndarray
    high: np.ndarray
    close: np.ndarray
    quote: np.ndarray
    fund: np.ndarray

    def __post_init__(self):
        assert self.hours[0].hour == 0 and self.hours[-1] < c.COIN_END + DAY
        traded = np.isfinite(self.open)
        self.first = np.where(traded.any(1), traded.argmax(1), len(self.hours))
        self.last = len(self.hours) - 1 - traded[:, ::-1].argmax(1)
        self.asof = ffill(self.open)
        before = ffill(self.close)
        self.at = np.full_like(before, np.nan)  # price at the start of hour t
        self.at[:, 1:] = before[:, :-1]

    def index(self, moment: pd.Timestamp) -> int:
        return int((moment - self.hours[0]) // pd.Timedelta(hours=1))

    def fill(self, rows, x: int) -> np.ndarray:
        """Price at hour x: its open, or the last traded close if nothing trades then."""
        return np.where(np.isfinite(self.open[rows, x]), self.open[rows, x], self.at[rows, x])


def fill_holes(
    um: dict, spot: dict, pairs: list[tuple[int, int]], hours: pd.DatetimeIndex, windows=HOLES
) -> int:
    """Puts spot bars, scaled, where a perpetual has none inside a window although it trades before
    and after. `um`, `spot`: open, high, close as coins x hours on the same hours."""
    filled = 0
    for i, j in pairs:
        have = np.flatnonzero(np.isfinite(um["open"][i]))
        for lo, hi in windows:
            a = hours.searchsorted(pd.Timestamp(lo))
            b = hours.searchsorted(pd.Timestamp(hi))
            if not len(have) or have[0] >= a or have[-1] < b:
                continue
            both = np.flatnonzero(np.isfinite(um["close"][i, :a] * spot["close"][j, :a]))
            if not len(both):
                continue
            ratio = um["close"][i, both[-1]] / spot["close"][j, both[-1]]
            gap = a + np.flatnonzero(
                ~np.isfinite(um["open"][i, a:b]) & np.isfinite(spot["open"][j, a:b])
            )
            for k in ("open", "high", "close"):
                um[k][i, gap] = spot[k][j, gap] * ratio
            filled += len(gap)
    return filled


def legs(h: Hours, rows, e: int, x: int, out, money, cost: float, bill: pd.Series, fund_to=None):
    """Gain by calendar day of positions entered at the open of hour e and left at the moment of
    hour x at the price `out`. `money`: dollars, negative sold short. Cost a side on the money at
    entry, funding on it up to the moment `fund_to`, the T-bill on the money held long."""
    rows, money = np.asarray(rows, int), np.asarray(money, float)
    marks = np.r_[e, np.arange(e // 24 * 24 + 24, x, 24), x]
    p = np.empty((len(rows), len(marks)))
    p[:, 0] = h.open[rows, e]
    p[:, 1:-1] = h.at[np.ix_(rows, marks[1:-1])]
    p[:, -1] = out
    assert np.isfinite(p).all(), "a position without a price"
    gain = (money / p[:, 0]) @ np.diff(p, axis=1)
    ends = np.minimum(marks, x if fund_to is None else fund_to)
    for i in range(len(marks) - 1):
        gain[i] -= money @ h.fund[rows, ends[i] + 1 : ends[i + 1] + 1].sum(axis=1)
    days = h.hours[marks[:-1]].normalize()
    rate = bill.reindex(days).to_numpy()
    assert np.isfinite(rate).all(), "a day without a bill rate"
    gain -= rate * np.diff(marks) / 24 * money[money > 0].sum()
    gain[0] -= cost * np.abs(money).sum()
    gain[-1] -= cost * np.abs(money).sum()
    return pd.Series(gain, days)


def add_days(parts: list[pd.Series]) -> pd.Series:
    if not parts:
        return pd.Series(dtype=float, index=pd.DatetimeIndex([]))
    return pd.concat(parts).groupby(level=0).sum().sort_index()


def beside(daily: pd.Series, first: str, last: str, bill: pd.Series) -> tuple[pd.Series, dict]:
    """The account's monthly gains and what every look shows of them."""
    month = c.monthly(daily, first, last)
    years = len(month) / 12
    return month, {
        "lead_a_year_account": float(month.sum() / years),
        "money_a_year": float((month.sum() + bill.loc[first:last].sum()) / years),
        "largest_loss": c.drop(daily) if len(daily) else 0.0,
        "without_best_year": c.without_best_year(month),
        "by_year": {int(y): float(v) for y, v in month.groupby(month.index.year).sum().items()},
    }


# ------------------------------------------------------------------- card 2: deposits, ranked
DEPOSIT_COST = 6.6e-4
CONTROLS = ["ret", "busy", "past", "sd"]


def readings(dep: pd.DataFrame) -> pd.DataFrame:
    """One row a day and coin with at least three senders of kind one-way."""
    d = dep[dep.kind == "one-way"]
    g = d.groupby(["day", "coin"], as_index=False).agg(
        usd=("usd", "sum"),
        senders=("who", "nunique"),
        med=("med", "first"),
        trade=("trade", "first"),
        ret=("ret", "first"),
        past=("past", "first"),
        sd=("sd", "first"),
    )
    g["reading"], g["busy"] = g.usd / g.med, g.trade / g.med
    return g[g.senders >= 3].reset_index(drop=True)


def residual(q: pd.DataFrame) -> np.ndarray:
    """Rank of the reading, less what one regression across the day's coins explains of it."""
    r = q[["reading", *CONTROLS]].rank()
    x = np.column_stack([np.ones(len(r)), r[CONTROLS].to_numpy()])
    y = r.reading.to_numpy()
    return y - x @ np.linalg.lstsq(x, y, rcond=None)[0]


def fifth_sides(score: np.ndarray, k: int) -> np.ndarray:
    """-1 (sold) for the k highest, +1 (bought) for the k lowest."""
    side = np.zeros(len(score), int)
    order = np.argsort(score, kind="stable")
    side[order[:k]], side[order[-k:]] = 1, -1
    return side


def deposit_sides(table: pd.DataFrame) -> tuple[pd.DataFrame, Counter]:
    """Sides of the rule (`side`) and of the comparison by the seven days before (`rival`)."""
    why: Counter = Counter()
    out = []
    for _, q in table.groupby("day"):
        q = q.sort_values("coin")
        ok = np.isfinite(q[["reading", *CONTROLS]].to_numpy(float)).all(axis=1)
        why["coin-days with a gap in an input"] += int((~ok).sum())
        why["coin-days with three senders"] += len(q)
        q = q[ok]
        k = len(q) // 5
        if k < 5:
            why["days with fewer than five a side"] += 1
            continue
        out.append(
            q[["day", "coin"]].assign(
                side=fifth_sides(residual(q), k),
                rival=fifth_sides(q.past.rank().to_numpy(), k),
            )
        )
    cols = ["day", "coin", "side", "rival"]
    return pd.concat(out, ignore_index=True) if out else pd.DataFrame(columns=cols), why


def rows_of(h: Hours, symbol: str) -> list[int]:
    return np.flatnonzero(h.symbol == symbol).tolist()


def deposit_books(sides: pd.DataFrame, h: Hours, column: str) -> tuple[list[dict], Counter]:
    """One book a day d: in at 01:00 of d+1, out 168 hours later."""
    why: Counter = Counter()
    books = []
    for day, q in sides[sides[column] != 0].groupby("day"):
        e = h.index(day + DAY + pd.Timedelta(hours=1))
        x = e + 168
        if x >= len(h.hours):
            why["days whose week runs past the end"] += 1
            continue
        picked = []
        for coin, side in zip(q.coin, q[column], strict=True):
            row = next((i for i in rows_of(h, coin) if np.isfinite(h.open[i, e])), None)
            if row is None:
                why["positions without a trade in the entry hour"] += 1
                continue
            why["contracts ending inside the week"] += int(h.last[row] < x)
            picked.append((row, int(side)))
        if not picked:
            continue
        rows = np.array([r for r, _ in picked])
        side = np.array([s for _, s in picked])
        money = np.where(side > 0, 0.5 / max((side > 0).sum(), 1), -0.5 / max((side < 0).sum(), 1))
        books.append(dict(day=day, rows=rows, e=e, x=x, money=money))
    return books, why


def blocks_of(days: pd.DatetimeIndex) -> dict:
    """Days that follow each other are one block."""
    days = pd.DatetimeIndex(days).unique().sort_values()
    number = np.cumsum(np.r_[0, np.diff(days) > np.timedelta64(1, "D")])
    return dict(zip(days, number.tolist(), strict=True))


def deposit_score(books: list[dict], blocks: dict, h: Hours, bill: pd.Series, cost: float):
    """Figures of the blocks and the account's gain by day (half the money in each of two days)."""
    n = len(set(blocks.values()))
    figures, count = np.zeros(n), np.zeros(n)
    daily = []
    for b in books:
        out = h.fill(b["rows"], b["x"])
        daily.append(legs(h, b["rows"], b["e"], b["x"], out, b["money"], cost, bill))
        figures[blocks[b["day"]]] += daily[-1].sum()
        count[blocks[b["day"]]] += 1
    share = [d / count[blocks[b["day"]]] for b, d in zip(books, daily, strict=True)]
    return figures / np.maximum(count, 1), add_days(share), count


def deposit_cases(dep: pd.DataFrame, h: Hours) -> dict:
    sides, why = deposit_sides(readings(dep))
    books, more = deposit_books(sides, h, "side")
    rivals, _ = deposit_books(sides, h, "rival")
    blocks = blocks_of(dep.day)
    return dict(sides=sides, books=books, rivals=rivals, blocks=blocks, why=why + more)


def look_deposits(dep: pd.DataFrame, h: Hours, bill: pd.Series) -> dict:
    k = deposit_cases(dep, h)
    books, blocks = k["books"], k["blocks"]
    figures, daily, count = deposit_score(books, blocks, h, bill, DEPOSIT_COST)
    rival = deposit_score(k["rivals"], blocks, h, bill, DEPOSIT_COST)[0]
    double = deposit_score(books, blocks, h, bill, 2 * DEPOSIT_COST)[0]
    hurts, active = float(figures.mean() - rival.mean()), int((count > 0).sum())
    first = f"{books[0]['day']:%Y-%m-01}"
    last = f"{h.hours[books[-1]['x']] + pd.offsets.MonthEnd(0):%Y-%m-%d}"
    _, extra = beside(daily, first, last, bill)
    twice = c.judge(double, hurts=hurts, active=active, a_year=52)
    return dict(
        kind="N",
        marked=False,
        tested=c.judge(figures, hurts=hurts, active=active, a_year=52, lags=0),
        beside=extra
        | {
            "double_cost": twice,
            "comparison_lead_a_year": float(rival.mean() * 52),
            "blocks": len(figures),
            "blocks_with_a_position": active,
            "days": len(books),
            "positions": int(sum(len(b["rows"]) for b in books)),
        },
    )


def count_deposits(dep: pd.DataFrame, h: Hours) -> dict:
    k = deposit_cases(dep, h)
    books = k["books"]
    days = pd.DatetimeIndex([b["day"] for b in books])
    per_day = k["sides"].groupby("day").size()
    ranked = k["why"]["coin-days with three senders"]
    return {
        "days with a book by year": days.year.value_counts().sort_index().to_dict(),
        "blocks": len(set(k["blocks"].values())),
        "blocks with a position": len({k["blocks"][d] for d in days}),
        "coins ranked a day, least, middle, most": [
            int(per_day.min()),
            float(per_day.median()),
            int(per_day.max()),
        ],
        "positions": int(sum(len(b["rows"]) for b in books)),
        "positions a side a day, middle": float(np.median([(b["money"] > 0).sum() for b in books])),
        "share of coin-days with a gap in an input": k["why"]["coin-days with a gap in an input"]
        / ranked,
        "dropped and noted": dict(k["why"]),
        "cost a side, bp": round(DEPOSIT_COST * 1e4, 2),
        "first day d": f"{days.min():%Y-%m-%d}",
        "last day d": f"{days.max():%Y-%m-%d}",
    }


# ------------------------------------------------------------------ card 3: the Korean arrival
KOREA_COST = 11.3e-4
PLACES, HOLD, STOP = 5, 72, 1.25


def upbit_arrivals(dates: pd.DataFrame, bars: dict, known: set) -> pd.DataFrame:
    """First won notice at Upbit, or the first won bar where none is listed (r07_count.py)."""
    u = dates[
        (dates.venue == "upbit") & dates.kind.isin(["listing", "trading-start", "pair-added"])
    ]
    u = u[u["quote"].str.contains("KRW") | u["quote"].eq("")]
    u = u.assign(day=pd.to_datetime(u.first_day_utc)).sort_values("day").drop_duplicates("coin")
    u = u[~u.coin.isin(known)]
    first_bar = pd.Series(bars, name="bar", dtype="datetime64[ns]") - DAY  # labelled by their end
    both = u.set_index("coin").day.to_frame().join(first_bar, how="outer")
    day = both.day.astype("datetime64[ns]").fillna(both.bar)
    day = day.where(~(both.bar < both.day - 3 * DAY), both.bar)
    return pd.DataFrame({"coin": day.index, "day": day.to_numpy(), "venue": "upbit"})


def arrivals(bithumb: pd.DataFrame, upbit: pd.DataFrame, state) -> pd.DataFrame:
    """One arrival a coin among those whose perpetual was old enough on the day.
    `state(coin, day)` gives ('old' | 'young' | 'none', name of the perpetual, age)."""
    a = pd.concat([bithumb[["coin", "day"]].assign(venue="bithumb"), upbit], ignore_index=True)
    a = a[a.day >= "2020-01-01"].sort_values(["day", "venue"]).reset_index(drop=True)
    got = [state(r.coin, r.day) for r in a.itertuples()]
    a["state"], a["perp"] = [g[0] for g in got], [g[1] for g in got]
    a = a[a.state == "old"].drop_duplicates("coin")
    return a[["coin", "day", "venue", "perp"]].reset_index(drop=True)


def stretches(days: pd.DatetimeIndex) -> list[list]:
    """Stretches of days with a trade; a week without one ends a stretch (bithumb_dates.py)."""
    cut = np.flatnonzero(np.diff(days) > np.timedelta64(7, "D")) + 1
    return [[part[0], part[-1]] for part in np.split(days, cut)]


def coin_row(h: Hours, symbol: str, h0: int):
    """The life of this symbol that had begun at hour h0 (a symbol can have two)."""
    begun = [i for i in rows_of(h, symbol) if h.first[i] <= h0]
    return max(begun, key=lambda i: h.first[i]) if begun else None


def leave(h: Hours, row: int, h0: int, t: int) -> dict:
    """Short from the open of hour t: stop at the highest price since hour h0, at most 25% above
    the entry, else out after 72 hours. `end`: the moment the position is closed."""
    p = h.open[row, t]
    stop = min(np.nanmax(h.high[row, h0:t]), STOP * p)
    hit = np.flatnonzero(h.high[row, t : t + HOLD] >= stop)
    if len(hit):
        j = t + int(hit[0])
        return dict(
            t=t, end=j + 1, price=max(stop, h.open[row, j]), fund_to=j, stopped=True, stop=stop
        )
    end = t + HOLD
    price = float(h.fill(row, end))
    return dict(t=t, end=end, price=price, fund_to=end, stopped=False, stop=stop)


def korea_entry(h: Hours, row, h0: int):
    """The hour of the entry, or why there is none."""
    if row is None:
        return "no hourly bars"
    n = len(h.hours)
    for i in (1, 2, 3):  # the three closes at 00:00
        if h0 + 24 * i >= n:
            return "ends after 2024"
        if h.asof[row, h0 + 24 * i] < h.asof[row, h0 + 24 * (i - 1)]:
            break
    else:
        return "no lower close"
    t = h0 + 24 * i + 1
    if t + HOLD > n - 1:
        return "ends after 2024"
    if not np.isfinite(h.open[row, t]):
        return "no trade in the entry hour"
    return t


def liquid(h: Hours, floor: float = 10e6) -> np.ndarray:
    """Days x coins: the 30-day middle of the daily dollar volume to the day before."""
    n = len(h.hours) // 24
    daily = np.nan_to_num(h.quote[:, : n * 24]).reshape(len(h.symbol), n, 24).sum(axis=2)
    d = pd.DataFrame(daily.T)
    med = d.where(d > 0).rolling(30, min_periods=20).median().shift(1)
    return (med >= floor).to_numpy()


def rise(h: Hours, row: int, h0: int, t: int) -> float:
    """Highest price from the start of the listing day to the entry over the day's first price."""
    if h.first[row] > h0:
        return np.nan
    first = h.open[row, h0:t]
    first = first[np.isfinite(first)]
    return np.nanmax(h.high[row, h0:t]) / first[0] if len(first) else np.nan


def nearest_five(h: Hours, basket: np.ndarray, out: set, row: int, h0: int, t: int) -> list[int]:
    mine = rise(h, row, h0, t)
    cand = [int(i) for i in basket if i != row and h.symbol[i] not in out]
    gap = np.array([abs(rise(h, i, h0, t) - mine) for i in cand])
    order = np.argsort(gap, kind="stable")
    return [cand[i] for i in order[:5] if np.isfinite(gap[i])]


def korea_cases(found: pd.DataFrame, h: Hours) -> tuple[list[dict], Counter]:
    """Cases from 2021 with entry, exit, place, basket and comparison. No gain is computed."""
    ok = liquid(h)
    why: Counter = Counter()
    cases = []
    for a in found[(found.day >= "2021-01-01") & (found.day <= c.COIN_END)].itertuples():
        why["arrivals"] += 1
        h0 = h.index(a.day)
        row = coin_row(h, a.perp + "USDT", h0)
        t = korea_entry(h, row, h0)
        if isinstance(t, str):
            why[t] += 1
            continue
        near = found[(found.day - a.day).abs() <= 7 * DAY]
        basket = np.flatnonzero(ok[t // 24] & np.isfinite(h.open[:, t]))
        if not len(basket):
            why["no perpetual for the market leg"] += 1
            continue
        five = nearest_five(h, basket, set(near.perp + "USDT"), row, h0, t)
        cases.append(
            dict(
                leave(h, row, h0, t),
                day=a.day,
                venue=a.venue,
                row=row,
                basket=basket,
                five=[(i, leave(h, i, h0, t)) for i in five],
            )
        )
        why["contracts ending inside the hold"] += int(h.last[row] < t + HOLD)
    if cases:
        cases.sort(key=lambda k: (k["t"], k["row"]))
        taken = c.places([k["t"] for k in cases], [k["end"] for k in cases], PLACES)
        why["places refused"] = int((~taken).sum())
        cases = [k for k, keep in zip(cases, taken, strict=True) if keep]
    return cases, why


def against_market(
    h: Hours, row: int, ex: dict, basket: np.ndarray, bill: pd.Series, cost: float, stake: float
) -> pd.Series:
    """Gain by day of the short and the same money long in the basket."""
    t, end = ex["t"], ex["end"]
    short = legs(h, [row], t, end, [ex["price"]], [-stake], cost, bill, fund_to=ex["fund_to"])
    out = h.at[basket, end] if ex["stopped"] else h.fill(basket, end)
    money = np.full(len(basket), stake / len(basket))
    return short.add(legs(h, basket, t, end, out, money, 0.0, bill), fill_value=0.0)


def korea_score(cases: list[dict], h: Hours, bill: pd.Series, cost: float):
    """Each case's lead (per dollar of its stake), the mean lead of its five, the account by day."""
    lead, five, daily = [], [], []
    for k in cases:
        gain = against_market(h, k["row"], k, k["basket"], bill, cost, 1 / PLACES)
        daily.append(gain)
        lead.append(gain.sum() * PLACES)
        others = [
            against_market(h, i, ex, k["basket"], bill, cost, 1.0).sum() for i, ex in k["five"]
        ]
        five.append(float(np.mean(others)) if others else np.nan)
    return np.array(lead), np.array(five), add_days(daily)


def look_korea(found: pd.DataFrame, h: Hours, bill: pd.Series) -> dict:
    cases, _ = korea_cases(found, h)
    lead, five, daily = korea_score(cases, h, bill, KOREA_COST)
    first, last = "2021-01-01", "2024-12-31"
    month, extra = beside(daily, first, last, bill)
    have = np.isfinite(five)
    hurts = float((lead - five)[have].mean()) if have.any() else np.nan
    active = daily.index.to_period("M").nunique()
    twice = c.monthly(korea_score(cases, h, bill, 2 * KOREA_COST)[2], first, last)
    bithumb = np.array([k["venue"] == "bithumb" for k in cases])
    return dict(
        kind="N",
        marked=True,
        tested=c.judge(month.to_numpy(), hurts=hurts, active=active),
        beside=extra
        | {
            "double_cost": c.judge(twice.to_numpy(), hurts=hurts, active=active),
            "cases": len(cases),
            "mean_case": float(lead.mean()) if len(lead) else np.nan,
            "mean_comparison_case": float(five[have].mean()) if have.any() else np.nan,
            "stopped": int(sum(k["stopped"] for k in cases)),
            "bithumb_alone": {
                "cases": int(bithumb.sum()),
                "mean_case": float(lead[bithumb].mean()) if bithumb.any() else np.nan,
                "lead_a_year_account": float(lead[bithumb].sum() / PLACES / 4),
            },
        },
    )


def count_korea(found: pd.DataFrame, h: Hours) -> dict:
    cases, why = korea_cases(found, h)
    span = found[(found.day >= "2021-01-01") & (found.day <= c.COIN_END)]
    days = pd.DatetimeIndex([k["day"] for k in cases])
    held = {h.hours[i].to_period("M") for k in cases for i in range(k["t"], k["end"], 1)}
    basket = [len(k["basket"]) for k in cases]
    return {
        "arrivals by year": span.day.dt.year.value_counts().sort_index().to_dict(),
        "arrivals by venue": span.venue.value_counts().to_dict(),
        "cases with a place by year": days.year.value_counts().sort_index().to_dict(),
        "cases by venue": dict(Counter(k["venue"] for k in cases)),
        "months with a position": len(held),
        "dropped and noted": dict(why),
        "perpetuals in the market leg, least, middle, most": [
            int(np.min(basket)),
            float(np.median(basket)),
            int(np.max(basket)),
        ],
        "cases with fewer than five comparisons": sum(len(k["five"]) < 5 for k in cases),
        "cost a side on the short, bp": round(KOREA_COST * 1e4, 2),
        "first entry": f"{h.hours[cases[0]['t']]:%Y-%m-%d}",
        "last entry": f"{h.hours[cases[-1]['t']]:%Y-%m-%d}",
    }


# ------------------------------------------------------------------------------------ loaders
def load_hours() -> tuple[Hours, int]:
    """The perpetuals of the desk's tables, holes of 2022 filled from spot; hours filled."""
    base = c.store() / "nl_results/crypto_base/dev"
    coins = pd.read_csv(base / "coins.csv")
    um = coins[coins.market == "um"].reset_index(drop=True)
    spot = coins[coins.market == "spot"].reset_index(drop=True)
    hours = pd.date_range("2020-01-01", "2024-12-31 23:00", freq="h")
    early = int((hours[0] - pd.Timestamp("2017-08-01")) // pd.Timedelta(hours=1))

    def table(market: str, name: str) -> np.ndarray:
        x = np.load(base / f"{market}_60/{name}.npy", mmap_mode="r")
        rows, skip = (um, 0) if market == "um" else (spot, early)
        # the tables end with the last hour of 2024: nothing later is on them
        assert x.shape == (len(rows), skip + len(hours)), (name, x.shape)
        return np.array(x[:, skip:], dtype=np.float64)

    bars = {k: table("um", k) for k in ("open", "high", "close")}
    other = {k: table("spot", k) for k in ("open", "high", "close")}
    at = {a: j for j, a in reversed(list(enumerate(spot.asset)))}
    pairs = [(i, at[a]) for i, a in enumerate(um.asset) if a in at]
    filled = fill_holes(bars, other, pairs, hours)
    del other
    fund = np.zeros_like(bars["open"])
    fund[:, 1:] = table("um", "funding")[:, :-1]  # the table names a rate by the bar's end
    h = Hours(um.symbol.to_numpy(str), hours, **bars, quote=table("um", "quote"), fund=fund)
    return h, filled


def load_deposits() -> pd.DataFrame:
    """The saved deposits. The column that looks two days ahead is not read."""
    d = pd.read_parquet(
        c.store() / "ext/ef_eth_flows/step2_drawn_.parquet",
        columns=["coin", "who", "kind", "usd", "day", "trade", "med", "ret", "past", "sd"],
        filters=[("day", "<=", c.COIN_END)],
    )
    assert d.day.max() <= c.COIN_END and d.med.min() >= 10e6
    return d


def load_arrivals(h: Hours) -> pd.DataFrame:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "cross_asset"))
    import bithumb_dates as b  # reads QUANTDESK_STORE on import

    dates = pd.read_parquet(
        c.store() / "ext/ca_listing_dates/dates.parquet",
        filters=[("first_day_utc", "<=", "2024-12-31")],
    )
    assert dates.first_day_utc.max() <= "2024-12-31"
    bars, known = {}, set()
    for f in (c.store() / "ext/upbit_daily_full").glob("*.parquet"):
        i = pd.read_parquet(f, columns=[], filters=[("day", "<=", c.COIN_END)]).index
        if not len(i):
            continue
        first = (i.tz_localize(None) if i.tz is not None else i).min().normalize()
        if first > pd.Timestamp("2021-01-10"):
            bars[f.stem] = first
        else:
            known.add(f.stem)
    perp: dict = {}
    days = h.hours[::24]
    traded = np.isfinite(h.open).reshape(len(h.symbol), len(days), 24).any(axis=2)
    for symbol in np.unique(h.symbol):
        if symbol.endswith("USDT"):
            seen = traded[h.symbol == symbol].any(axis=0)
            if seen.any():
                perp[symbol[:-4]] = stretches(days[seen])
    return arrivals(
        b.firsts(dates),
        upbit_arrivals(dates, bars, known),
        lambda coin, day: b.state(coin, day, perp),
    )


CARDS = ["ef_deposit_rank", "ca_korea_arrival"]


def main(argv: list[str]) -> None:
    card, run, further = c.mode(argv, CARDS)
    commit = c.release(card, __file__, further) if run else ""
    h, filled = load_hours()
    print("hours filled from spot in the holes of 2022:", filled)
    deposits = card == "ef_deposit_rank"
    data = load_deposits() if deposits else load_arrivals(h)
    if not run:
        counts = count_deposits(data, h) if deposits else count_korea(data, h)
        for k, v in counts.items():
            print(f"{k}: {v}")
        return
    bill = c.bill_days(pd.date_range("2020-12-01", c.COIN_END, freq="D"))
    look = look_deposits if deposits else look_korea
    years = "2021-02 to 2024-11" if deposits else "2021-01 to 2024-12"
    source = (
        "ef_eth_flows step2_drawn_, crypto_archive hourly perpetuals and funding"
        if deposits
        else "ca_listing_dates, upbit_daily_full, crypto_archive hourly perpetuals and funding"
    )
    c.record(card, commit, years, source, look(data, h, bill), further)


if __name__ == "__main__":
    main(sys.argv[1:])
