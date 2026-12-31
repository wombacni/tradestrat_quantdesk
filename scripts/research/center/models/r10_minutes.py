"""models-r10, sheets 6 and 12: the day of the short-sale ban, and the home market that is shut.

    python r10_minutes.py ca_short_ban --count | --run
    python r10_minutes.py ca_home_market_closed --count | --run

Signals, cases and gains are pure functions; only the loaders at the end read the store. `--count`
never calls a function that turns a price into a gain. Times are New York, minutes of the day.

Readings (the plainest, where a sheet leaves something open)

Both cards
- A position bought and sold the same day pays no T-bill. "Return a year in money of the account"
  is the account's own gain (without the yardstick) plus the T-bill on the whole account.

ca_short_ban
- Yesterday's close: last regular minute bar of the session before. The day is used only if it is
  within 2% of the daily file's close in the share units of the day, after any distribution: a split
  day and a distribution above 2% drop out (r08_ban.py let special dividends and spin-offs pass).
- 20 sessions of dollars: the mean, at least 15 of them, as r08_ban.py; price from the day before.
- The signal bar may begin at 15:55 at the latest (five minutes before an early end alike).
- The lead tested and both sides of "hurts" are the case's gain less SPY over the same minutes.
  SPY carries no cost.
- Share to minute series: its symbol, former symbols and the lists' symbols of the same company
  number; of those the one whose close of the day before agrees best with the daily file.

ca_home_market_closed
- The months run from January 2017: the threshold needs 250 sessions of minutes, and by the round
  page (section 3) the first month is the first in which the rule could trade. The cases of
  30 December 2016 are booked in January.
- US closes and prices of the move are raw minute bars (last regular bar; last bar begun before
  11:30 or 15:40), splits between the two days taken from the daily file. On an early close the
  price is the last bar 20 minutes before the end.
- Europe without a price at 11:30, or without a US session, on the home date: the close before.
  America on the day d itself (ordinary days): the close before d, the last one known at 15:40.
- A fund without a spread estimate in a year pays the larger of the other two figures.
- A closed day whose last US session lies before the last home session is no case.
- Threshold: share of the 250 sessions before whose move lies below (above) today's, at least 0.8.
- The sheet's N: the position, less SPY over the same night in the same direction, less the T-bill
  of the night on whichever of the two legs is long (every case one night's bill on one leg).
- A case's gain is booked on the day of the exit.
"""

from __future__ import annotations

import re
import sys
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd
import r10_common as c

PLACES_BAN, PLACES_HOME = 5, 10


def month_table(daily: pd.Series, own: pd.Series, bill: pd.Series, first: str, last: str):
    """Monthly lead of the account and what every look shows beside it. `daily`: tested lead by
    day; `own`: the account's gain without the yardstick."""
    month = c.monthly(daily, first, last)
    years = len(month) / 12
    return month, {
        "lead_a_year_account": float(month.sum() / years),
        "money_a_year": float((own.loc[first:last].sum() + bill.loc[first:last].sum()) / years),
        "largest_loss": c.drop(daily) if len(daily) else 0.0,
        "without_best_year": c.without_best_year(month),
        "by_year": {int(y): float(v) for y, v in month.groupby(month.index.year).sum().items()},
    }


def by_day(gain: np.ndarray, days) -> pd.Series:
    s = pd.Series(np.asarray(gain, float), pd.DatetimeIndex(days))
    return s.groupby(level=0).sum().sort_index()


# ------------------------------------------------------------------ card 6: the day of the ban
BAN_IN, BAN_OUT = 22.2e-4, 3.5e-4
LEVELS = {"rule": 0.90, "rival": 0.91}


def daily_candidates(d: pd.DataFrame, first="2017-01-01", last="2021-12-31") -> pd.DataFrame:
    """Share-days worth opening the minutes for, from the daily file: a low at least 8.5% under
    the close before (the minutes decide), 5 dollars and 5 million dollars a day before it.
    `ref`: that close in the day's share units, after a distribution; `plain`: before it."""
    d = d.sort_values(["ticker", "date"]).reset_index(drop=True)
    g = d.groupby("ticker")
    prev, price = g.close.shift(1), g.closeunadj.shift(1)
    carry = d.closeadj / d.close
    change = carry.groupby(d.ticker).shift(1) / carry
    usd = (d.close * d.volume).groupby(d.ticker).rolling(20, min_periods=15).mean()
    usd = usd.groupby(level=0).shift(1).droplevel(0).sort_index()
    plain = prev * d.closeunadj / d.close
    day = pd.to_datetime(d.date)
    keep = (
        (d.low / prev - 1 <= -0.085)
        & (price >= 5)
        & (usd >= 5e6)
        & (day >= pd.Timestamp(first))
        & (day <= pd.Timestamp(last))
    )
    return pd.DataFrame(dict(ticker=d.ticker, day=day, ref=plain * change, plain=plain, usd=usd))[
        keep
    ].reset_index(drop=True)


def first_touch(m, open_, low, close, prev: float, level: float, end: int):
    """(entry minute, entry price, exit price) of the first minute at `level` of `prev`, None if
    it never trades there, or why there is no case. `end`: the minute the session closes."""
    hit = np.flatnonzero(low <= level * prev)
    if not len(hit):
        return None
    m0 = m[hit[0]]
    if m0 > end - 5:
        return "signal too late"
    j = int(np.searchsorted(m, m0 + 2))
    if j == len(m):
        return "no bar two minutes later"
    return int(m[j]), float(open_[j]), float(close[-1])


def ban_cases(items: list[dict], spy: dict) -> tuple[pd.DataFrame, Counter]:
    """`items`: day, label, prev (minute close before), ref, plain, end, bars (m, open, low,
    close). `spy`: day -> (m, open, close)."""
    why: Counter = Counter()
    rows = []
    for it in items:
        prev = it["prev"]
        if not abs(prev / it["ref"] - 1) <= 0.02:
            split_free = abs(prev / it["plain"] - 1) <= 0.02
            why["distribution above 2%" if split_free else "daily file disagrees (split)"] += 1
            continue
        why["share-days checked"] += 1
        m, open_, low, close = it["bars"]
        for group, level in LEVELS.items():
            got = first_touch(m, open_, low, close, prev, level, it["end"])
            if got is None:
                continue
            if isinstance(got, str):
                why[f"{group}: {got}"] += 1
                continue
            minute, entry, out = got
            sm, so, sc = spy[it["day"]]
            j = int(np.searchsorted(sm, minute))
            rows.append(
                dict(
                    day=it["day"],
                    label=it["label"],
                    group=group,
                    minute=minute,
                    entry=entry,
                    exit=out,
                    spy_in=so[j],
                    spy_out=sc[-1],
                    short_of_ten=bool(low.min() > 0.9 * prev),
                )
            )
    cols = ["day", "label", "group", "minute", "entry", "exit", "spy_in", "spy_out"]
    cases = pd.DataFrame(rows) if rows else pd.DataFrame(columns=[*cols, "short_of_ten"])
    return cases, why


def ban_places(cases: pd.DataFrame) -> pd.DataFrame:
    """Five places a day for each group by itself, in the order of the entry minute."""
    out = []
    for group in LEVELS:
        g = cases[cases.group == group].sort_values(["day", "minute", "label"])
        if not len(g):
            continue
        night = pd.DatetimeIndex(g.day).to_numpy().astype("datetime64[D]").astype(np.int64) * 10000
        start = night + g.minute.to_numpy(np.int64)
        out.append(g[c.places(start, night + 9999, PLACES_BAN)])
    return pd.concat(out, ignore_index=True) if out else cases


def ban_gains(t: pd.DataFrame, times: float = 1.0) -> tuple[np.ndarray, np.ndarray]:
    """Per case: its own gain after costs, and that less SPY over the same minutes."""
    own = (t.exit / t.entry - 1 - times * (BAN_IN + BAN_OUT)).to_numpy(float)
    return own, own - (t.spy_out / t.spy_in - 1).to_numpy(float)


def look_ban(items: list[dict], spy: dict, bill: pd.Series) -> dict:
    cases, _ = ban_cases(items, spy)
    taken = ban_places(cases)
    rule, rival = taken[taken.group == "rule"], taken[taken.group == "rival"]
    own, rel = ban_gains(rule)
    other = ban_gains(rival)[1]
    daily, mine = by_day(rel / PLACES_BAN, rule.day), by_day(own / PLACES_BAN, rule.day)
    first, last = "2017-01-01", "2021-12-31"
    month, extra = month_table(daily, mine, bill, first, last)
    hurts = float(rel.mean() - other.mean()) if len(rel) and len(other) else np.nan
    active = daily.index.to_period("M").nunique()
    twice = c.monthly(by_day(ban_gains(rule, 2.0)[1] / PLACES_BAN, rule.day), first, last)
    short = rival.short_of_ten.to_numpy(bool)
    return dict(
        kind="L",
        marked=False,
        tested=c.judge(month.to_numpy(), hurts=hurts, active=active),
        beside=extra
        | {
            "double_cost": c.judge(twice.to_numpy(), hurts=hurts, active=active),
            "own_lead_a_year_account": float(mine.sum() / (len(month) / 12)),
            "cases": len(rule),
            "comparison_cases": len(rival),
            "mean_case": float(rel.mean()) if len(rel) else np.nan,
            "mean_comparison_case": float(other.mean()) if len(other) else np.nan,
            "stopped_between_9_and_10": {
                "cases": int(short.sum()),
                "mean_case": float(other[short].mean()) if short.any() else np.nan,
            },
        },
    )


def count_ban(items: list[dict], spy: dict) -> dict:
    cases, why = ban_cases(items, spy)
    taken = ban_places(cases)
    rule = taken[taken.group == "rule"]
    year = lambda t: pd.DatetimeIndex(t.day).year.value_counts().sort_index().to_dict()  # noqa: E731
    signals = {g: int((cases.group == g).sum()) for g in LEVELS}
    return {
        "signals by year, rule": year(cases[cases.group == "rule"]),
        "signals by year, comparison": year(cases[cases.group == "rival"]),
        "cases with a place by year, rule": year(rule),
        "cases with a place by year, comparison": year(taken[taken.group == "rival"]),
        "places refused": {g: signals[g] - int((taken.group == g).sum()) for g in LEVELS},
        "comparison cases that stopped short of 10%": int(
            taken[taken.group == "rival"].short_of_ten.sum()
        ),
        "months with a position": pd.DatetimeIndex(rule.day).to_period("M").nunique(),
        "days with a case": int(rule.day.nunique()),
        "cases on the ten fullest days": int(rule.day.value_counts().head(10).sum()),
        "dropped and noted": dict(why),
        "cost a side, mean, bp": round((BAN_IN + BAN_OUT) / 2 * 1e4, 2),
        "first day": f"{rule.day.min():%Y-%m-%d}",
        "last day": f"{rule.day.max():%Y-%m-%d}",
    }


# --------------------------------------------------------------- card 12: the home market shut
REGIONS = {
    "asia": ["^N225", "^HSI", "^KS11", "^TWII", "^AXJO", "^STI", "^BSESN", "^KLSE", "^JKSE"],
    "europe": ["^GDAXI", "^FTSE", "^FCHI", "^IBEX", "^SSMI", "^AEX", "^ATX"],
    "america": ["^BVSP", "^MXX", "^GSPTSE"],
}
WINDOW, FIFTH, STAKE = 250, 0.2, 1 / PLACES_HOME


def session_prices(bars: pd.DataFrame, sessions: pd.DataFrame) -> pd.DataFrame:
    """Per session: `mclose` last regular close, `p1130` last one of a bar begun before 11:30,
    `pcut` last one begun 20 minutes before the end (15:40)."""
    day = bars.index.normalize()
    end = pd.DatetimeIndex(sessions.close.reindex(day))
    last = lambda keep: bars.close[keep].groupby(day[keep]).last()  # noqa: E731
    return pd.DataFrame(
        {
            "mclose": bars.close.groupby(day).last(),
            "p1130": last(bars.index < day + pd.Timedelta("11:30:00")),
            "pcut": last(bars.index < end - pd.Timedelta(minutes=20)),
        }
    )


def closed_cases(home: pd.DatetimeIndex, us: pd.DatetimeIndex) -> tuple[list, int]:
    """(row of d, last home session h): d the last US session before the home market opens again
    after at least one weekday without a price. Second: gaps with no such session."""
    home = home.unique().sort_values()
    out, lost = [], 0
    ten = pd.Timedelta(days=10)
    for h, r in zip(home[:-1], home[1:], strict=True):
        between = pd.date_range(h, r, inclusive="neither")
        if not any(w.weekday() < 5 and w - h <= ten and r - w <= ten for w in between):
            continue
        i = int(us.searchsorted(r)) - 1
        if i < 0 or us[i] < h:
            lost += 1
            continue
        out.append((i, h))
    return out, lost


def ordinary_days(home: pd.DatetimeIndex, us: pd.DatetimeIndex) -> list:
    """(row of d, d): home open on d and on the next weekday."""
    nxt = us + pd.offsets.BDay(1)
    keep = us.isin(home) & nxt.isin(home)
    return [(int(i), us[i]) for i in np.flatnonzero(keep)]


def start_of(region: str, i_d: int, h: pd.Timestamp, us: pd.DatetimeIndex, p1130: np.ndarray):
    """(kind of price, row) from which the move since the last home close runs."""
    before = int(us.searchsorted(h)) - 1
    here = before + 1 if before + 1 < len(us) and us[before + 1] == h else None
    if region == "europe" and here is not None and np.isfinite(p1130[here]):
        return "1130", here
    if region == "america" and here is not None and here < i_d:
        return "close", here
    return ("close", before) if before >= 0 else None


def move(px: dict, cum: np.ndarray, kind: str, i_s, i_d):
    """From the 11:30 price or the close of row i_s to the 15:40 price of row i_d; `cum` is the
    product of the split ratios to each row."""
    base = px["p1130" if kind == "1130" else "mclose"]
    return px["pcut"][i_d] / base[i_s] * cum[i_d] / cum[i_s] - 1


def spy_rank(px: dict, cum: np.ndarray, kind: str, i_s: int, i_d: int):
    """Shares of the 250 sessions before whose move of the same length lies below and above."""
    n = i_d - i_s
    if i_d - WINDOW - n < 0:
        return None
    j = np.arange(i_d - WINDOW, i_d)
    past = move(px, cum, kind, j - n, j)
    past = past[np.isfinite(past)]
    now = move(px, cum, kind, i_s, i_d)
    if len(past) < 240 or not np.isfinite(now):
        return None
    return float((past < now).mean()), float((past > now).mean())


def home_signals(m: dict, days: dict) -> tuple[pd.DataFrame, Counter]:
    """`days`: fund -> [(row of d, last home date)]. side -1: sell the fund, +1: buy."""
    why: Counter = Counter()
    rows = []
    spy, scum = m["px"]["SPY"], m["cum"]["SPY"]
    for fund, pairs in days.items():
        px, cum, region = m["px"][fund], m["cum"][fund], m["region"][fund]
        for i, h in pairs:
            why["fund-days"] += 1
            start = start_of(region, i, h, m["us"], px["p1130"])
            rank = None if start is None else spy_rank(spy, scum, *start, i)
            if rank is None:
                why["without 250 sessions behind it or without SPY's price"] += 1
                continue
            own = move(px, cum, *start, i)
            if not np.isfinite(own):
                why["without the fund's price"] += 1
                continue
            below, above = rank
            side = -1 if below >= 1 - FIFTH and own > 0 else 0
            side = 1 if above >= 1 - FIFTH and own < 0 else side
            if side:
                rows.append(dict(fund=fund, i=i, side=side))
    return pd.DataFrame(rows, columns=["fund", "i", "side"]), why


def home_cases(m: dict, signals: pd.DataFrame) -> tuple[pd.DataFrame, Counter]:
    """Fills, costs, loan and places. No gain is computed."""
    why: Counter = Counter()
    us, rows = m["us"], []
    for s in signals.sort_values(["i", "fund"]).itertuples():
        i, x = s.i, s.i + 1
        price = m["px"][s.fund]["pcut"][i]
        usd = m["dollars"][s.fund][i]
        if x >= len(us):
            why["no next session in the data"] += 1
            continue
        fills = [m["adj_close"][s.fund][i], m["adj_open"][s.fund][x]]
        if not (np.isfinite(fills).all() and np.isfinite(usd)):
            why["without a daily price or volume"] += 1
            continue
        half = m["half"].get((s.fund, us[i].year))
        if half is None:
            why["no spread estimate of the year: the larger of the other two charged"] += 1
            half = 0.0
        loan = 0.01 if usd >= 100e6 else 0.02 if usd >= 20e6 else 0.035
        rows.append(
            dict(
                fund=s.fund,
                i=i,
                x=x,
                side=s.side,
                cost=max(2.1e-4, 0.005 / price, half / 1e4),
                dear=5e-4 if usd >= 20e6 else 8e-4,
                loan=loan * (us[x] - us[i]).days / 365 if s.side < 0 else 0.0,
            )
        )
    cols = ["fund", "i", "x", "side", "cost", "dear", "loan"]
    t = pd.DataFrame(rows, columns=cols)
    if len(t):
        taken = c.places(t.i.to_numpy(), t.x.to_numpy(), PLACES_HOME)
        why["places refused"] += int((~taken).sum())
        t = t[taken].reset_index(drop=True)
    return t, why


def home_gains(m: dict, t: pd.DataFrame, bill: pd.Series, cost: str = "cost", times: float = 1.0):
    """Per case: the fund's side after cost and loan (`own`, less the night's bill when long), and
    that less SPY in the same direction, whose other leg pays the bill when it is the long one."""
    own, rel = np.zeros(len(t)), np.zeros(len(t))
    for n, s in enumerate(t.itertuples()):
        fund = m["adj_open"][s.fund][s.x] / m["adj_close"][s.fund][s.i] - 1
        spy = m["adj_open"]["SPY"][s.x] / m["adj_close"]["SPY"][s.i] - 1
        night = bill[m["us"][s.x]]
        own[n] = s.side * fund - 2 * times * getattr(s, cost) - s.loan - night * (s.side > 0)
        rel[n] = own[n] - s.side * spy - night * (s.side < 0)
    return own, rel


def home_both(m: dict) -> dict:
    """Cases of the rule and of the same rule on ordinary days, with what was noted."""
    out = {}
    us = m["us"]
    lost = 0
    shut, open_ = {}, {}
    for fund, home in m["home"].items():
        shut[fund], n = closed_cases(home, us)
        lost += n
        open_[fund] = ordinary_days(home, us)
    for name, days in (("rule", shut), ("ordinary", open_)):
        signals, why = home_signals(m, days)
        cases, more = home_cases(m, signals)
        out[name] = dict(days=days, signals=signals, cases=cases, why=why + more)
    out["rule"]["why"]["closed spells without a US session"] += lost
    return out


def exit_days(m: dict, t: pd.DataFrame) -> pd.DatetimeIndex:
    return m["us"][t.x.to_numpy(int)]


def look_home(m: dict, bill: pd.Series) -> dict:
    k = home_both(m)
    t, o = k["rule"]["cases"], k["ordinary"]["cases"]
    own, rel = home_gains(m, t, bill)
    other = home_gains(m, o, bill)[1]
    days = exit_days(m, t)
    daily, mine = by_day(rel * STAKE, days), by_day(own * STAKE, days)
    first, last = "2017-01-01", "2021-12-31"
    month, extra = month_table(daily, mine, bill, first, last)
    hurts = float(rel.mean() - other.mean()) if len(rel) and len(other) else np.nan
    active = daily.index.to_period("M").nunique()

    def again(column: str, times: float) -> dict:
        gain = home_gains(m, t, bill, column, times)[1]
        mo = c.monthly(by_day(gain * STAKE, days), first, last)
        return c.judge(mo.to_numpy(), hurts=hurts, active=active)

    return dict(
        kind="N",
        marked=False,
        tested=c.judge(month.to_numpy(), hurts=hurts, active=active),
        beside=extra
        | {
            "double_cost": again("cost", 2.0),
            "cost_5_or_8_bp": again("dear", 1.0),
            "cases": len(t),
            "ordinary_cases": len(o),
            "sold": int((t.side < 0).sum()),
            "mean_case": float(rel.mean()) if len(rel) else np.nan,
            "mean_ordinary_case": float(other.mean()) if len(other) else np.nan,
        },
    )


def count_home(m: dict) -> dict:
    k = home_both(m)
    us = m["us"]
    t, o = k["rule"]["cases"], k["ordinary"]["cases"]
    closed = [us[i].year for pairs in k["rule"]["days"].values() for i, _ in pairs]
    plain = sum(len(v) for v in k["ordinary"]["days"].values())
    year = lambda x: pd.Series(us[x.i.to_numpy(int)].year).value_counts().sort_index().to_dict()  # noqa: E731
    region = dict(Counter(m["region"][f] for f in t.fund))
    return {
        "closed-day fund-days by year": dict(sorted(Counter(closed).items())),
        "cases with a place by year": year(t),
        "cases by side (-1 sold)": t.side.value_counts().to_dict(),
        "cases by region": region,
        "ordinary fund-days": plain,
        "ordinary cases by year": year(o),
        "months with a position": exit_days(m, t).to_period("M").nunique(),
        "dropped and noted, rule": dict(k["rule"]["why"]),
        "dropped and noted, ordinary": dict(k["ordinary"]["why"]),
        "cost a side, mean, bp": round(float(t.cost.mean()) * 1e4, 2),
        "loan a night on the sold, mean, bp": round(float(t.loan[t.side < 0].mean()) * 1e4, 3),
        "first day": f"{us[t.i.min()]:%Y-%m-%d}",
        "last day": f"{us[t.i.max()]:%Y-%m-%d}",
    }


# ------------------------------------------------------------------------------------ loaders
def us_sessions() -> pd.DataFrame:
    from quantdesk import minute_store

    s = minute_store.sessions("2016-01-01", c.US_END, source="alpaca")
    assert s.index.max() <= c.US_END
    return s


def minute_bars(label: str, start, end) -> pd.DataFrame:
    from quantdesk import minute_store

    assert pd.Timestamp(end) <= c.US_END
    b = minute_store.read_bars(label, start, end, adjusted=False, source="alpaca")
    assert not len(b) or b.index.max() < c.US_END + pd.Timedelta(days=1)
    return b[["open", "high", "low", "close"]]


def day_slices(b: pd.DataFrame) -> dict:
    """day -> (minute of the day, open, low, close) of one series' regular bars."""
    day = b.index.normalize()
    m = (b.index.hour * 60 + b.index.minute).to_numpy()
    cut = np.r_[0, np.flatnonzero(np.diff(day.asi8)) + 1, len(b)]
    cols = [b[n].to_numpy() for n in ("open", "low", "close")]
    return {
        day[i]: (m[i:j].copy(), *(x[i:j].copy() for x in cols))
        for i, j in zip(cut[:-1], cut[1:], strict=True)
        if j > i
    }


def bar_labels(names: list[str], have: set[str]) -> list[str]:
    """Stored series under these symbols, an earlier company's `SYM@year` included."""
    later: dict = {}
    for x in have:
        later.setdefault(x.split("@")[0], []).append(x)
    out: dict = {}
    for n in names:
        for x in sorted(later.get(n, [])):
            out[x] = None
    return list(out)


def load_ban() -> tuple[list[dict], dict, Counter]:
    """The share-days of members with their minutes, SPY's minutes, and what was lost on the way."""
    from quantdesk import minute_store, us_panel

    store = c.store() / "ext"
    end = c.US_END.date()
    tk = pd.read_parquet(store / "sharadar/clean/tickers.parquet")
    tk = tk[(tk.table == "stocks") & tk.category.str.contains("Common Stock", na=False)]
    lines = pd.read_parquet(
        store / "sharadar/panel/lines.parquet", columns=["sec", "symbol", "company"]
    )
    cik = {
        s: int(x[1:])
        for s, x in zip(lines.symbol, lines.company, strict=True)
        if re.fullmatch(r"c\d+", str(x))
    }
    symbol = dict(zip(lines.sec, lines.symbol, strict=True))
    big = []
    for year in range(2017, 2022):
        p = pd.read_parquet(
            store / f"sharadar/panel/days/{year}.parquet", columns=["date", "sec", "member"]
        )
        big.append(p[p.member])
    big = pd.concat(big)
    sp500 = set(zip(pd.to_datetime(big.date), big.sec.map(symbol), strict=True))
    lists = pd.read_parquet(
        store / "us_smid_universe/clean/membership.parquet",
        columns=["index", "date", "known_from", "label", "ticker", "cik"],
        filters=[
            ("index", "in", ["S&P MidCap 400", "S&P SmallCap 600"]),
            ("known_from", "<=", c.US_END),
        ],
    )
    assert lists.known_from.max() <= c.US_END
    days = us_sessions()
    calendar = days.index
    with_cik = lists[lists.cik.notna()]
    by_number = with_cik.assign(label="cik:" + with_cik.cik.astype(int).astype(str))
    spans = us_panel.member_days(pd.concat([lists, by_number]), calendar)
    spans = pd.concat(spans.values(), ignore_index=True)
    cuts = np.unique(np.r_[spans.start, spans.stop])
    inforce = [set(spans.label[(spans.start <= a) & (spans.stop > a)]) for a in cuts]
    listed: dict = {}
    for r in with_cik.itertuples():
        listed.setdefault(int(r.cik), set()).update([str(r.label).split("@")[0], str(r.ticker)])
    smid = {str(x).split("@")[0] for x in pd.concat([lists.label, lists.ticker]).dropna()}

    have = set(minute_store.tickers(source="alpaca"))
    related = dict(zip(tk.ticker, tk.relatedtickers.fillna(""), strict=True))

    def names(t: str) -> list[str]:
        own = [t, t.rstrip("0123456789"), *str(related[t]).split()]
        return [*own, *sorted(listed.get(cik.get(t), ()))]

    members = {s for _, s in sp500}
    wanted = [
        t for t in related if t in members or cik.get(t) in listed or set(names(t)[:2]) & smid
    ]
    daily = pd.read_parquet(
        store / "sharadar/clean/stocks.parquet",
        columns=["ticker", "date", "low", "close", "volume", "closeunadj", "closeadj"],
        filters=[
            ("ticker", "in", wanted),
            ("date", ">=", pd.Timestamp("2016-10-01").date()),
            ("date", "<=", end),
        ],
    )
    assert daily.date.max() <= end
    cand = daily_candidates(daily)
    del daily
    print("share-days at 8.5% under the close before, from the daily file:", len(cand), flush=True)

    lost: Counter = Counter()
    position = {d: i for i, d in enumerate(calendar)}
    need: dict = {}  # label -> days
    asks = []
    for r in cand.itertuples():
        i = position.get(r.day)
        if not i:
            lost["not a session of the minute calendar"] += 1
            continue
        keys = (
            inforce[max(int(np.searchsorted(cuts, i, side="right")) - 1, 0)]
            if i >= cuts[0]
            else set()
        )
        labels = bar_labels(names(r.ticker), have)
        in500 = (r.day, r.ticker) in sp500
        number = f"cik:{cik.get(r.ticker)}" in keys
        if not (in500 or number or keys.intersection(labels)):
            lost["not a member on the day"] += 1
            continue
        lost["member share-days"] += 1
        member = [x for x in labels if in500 or number or x in keys]
        lost["member only by company number"] += not (in500 or keys.intersection(labels))
        asks.append((r, calendar[i - 1], member))
        for x in member:
            need.setdefault(x, set()).update([r.day, calendar[i - 1]])
    bars: dict = {}
    for n, (label, wanted_days) in enumerate(sorted(need.items())):
        got = day_slices(minute_bars(label, min(wanted_days), max(wanted_days)))
        for d in wanted_days & got.keys():
            bars[label, d] = got[d]
        if n % 200 == 0:
            print(f"  minutes: series {n} of {len(need)}", flush=True)

    end_minute = (days.close.dt.hour * 60 + days.close.dt.minute).to_dict()
    picks: dict = {}
    for r, before, labels in asks:
        own = {r.ticker, r.ticker.rstrip("0123456789")}
        choice = []
        for x in labels:
            if (x, r.day) in bars and (x, before) in bars:
                gap = abs(bars[x, before][3][-1] / r.ref - 1)
                # the share's own symbol first: two classes of a company trade close together
                choice.append((0 if x.split("@")[0] in own and gap <= 0.02 else 1, gap, x))
        if not choice:
            lost["member share-days without minute bars"] += 1
            continue
        rank, gap, label = min(choice)
        if (label, r.day) in picks:
            lost["one series twice on a day"] += 1
            if picks[label, r.day][0] <= (rank, gap):
                continue
        picks[label, r.day] = (rank, gap), r, before
    items = []
    for (label, day), (_, r, before) in picks.items():
        lost["series under another symbol than the daily file's"] += label.split("@")[0] != r.ticker
        items.append(
            dict(
                day=day,
                label=label,
                prev=float(bars[label, before][3][-1]),
                ref=r.ref,
                plain=r.plain,
                end=end_minute[day],
                bars=bars[label, day],
            )
        )
    spy_bars = day_slices(minute_bars("SPY", "2017-01-01", c.US_END))
    spy = {d: (v[0], v[1], v[3]) for d, v in spy_bars.items()}
    return items, spy, lost


def load_home() -> tuple[dict, dict]:
    """Inputs of card 12 and a few checks of them."""
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "cross_asset"))
    from r01_scatter import HOME  # reads QUANTDESK_STORE on import

    store = c.store()
    funds = [*HOME, "SPY"]
    daily = pd.read_parquet(
        store / "ext/etf_daily/clean/daily.parquet",
        columns=["ticker", "date", "close", "volume", "split", "adj_close", "adj_open"],
        filters=[("ticker", "in", funds), ("date", "<=", c.US_END)],
    ).reset_index()  # the file keeps the date as its index
    assert daily.date.max() <= c.US_END
    cal = us_sessions()
    index = pd.read_parquet(
        store / "ext/index_daily/clean/daily.parquet",
        columns=["symbol", "date", "close"],
        filters=[("symbol", "in", sorted(set(HOME.values()))), ("date", "<=", c.US_END)],
    ).reset_index()
    assert index.date.max() <= c.US_END
    index = index[index.close.notna() & (index.date >= "2015-12-01")]
    by = {t: g.set_index("date").sort_index() for t, g in daily.groupby("ticker", observed=True)}
    us = cal.index.intersection(by["SPY"].index)
    spread = pd.read_parquet(
        store / "nl_results/center/ml_funds_wide/spread_estimates.parquet",
        columns=["ticker", "year", "half"],
        filters=[("year", "<=", 2021)],
    )
    region = {s: r for r, v in REGIONS.items() for s in v}
    m = dict(
        us=us,
        home={f: pd.DatetimeIndex(index.date[index.symbol == HOME[f]]) for f in HOME},
        region={f: region[HOME[f]] for f in HOME},
        half={(r.ticker, r.year): r.half for r in spread.itertuples()},
        px={},
        cum={},
        adj_close={},
        adj_open={},
        dollars={},
    )
    checks = {"split days in the window": 0, "jumps of minute over daily close without a split": 0}
    for t in funds:
        d = by[t]
        usd = (d.close * d.volume).rolling(63, min_periods=63).median().shift(1)
        d = d.reindex(us)
        px = session_prices(minute_bars(t, us[0], us[-1]), cal).reindex(us)
        m["px"][t] = {k: px[k].to_numpy(float) for k in px}
        ratio = d.split.where(d.split > 0, 1.0).fillna(1.0)
        m["cum"][t] = ratio.cumprod().to_numpy(float)
        m["adj_close"][t], m["adj_open"][t] = (
            d.adj_close.to_numpy(float),
            d.adj_open.to_numpy(float),
        )
        m["dollars"][t] = usd.reindex(us).to_numpy(float)
        basis = (px.mclose / d.close * m["cum"][t]).dropna()
        checks["split days in the window"] += int((ratio != 1).sum())
        jumps = (basis / basis.shift(1) - 1).abs() > 0.2
        checks["jumps of minute over daily close without a split"] += int(jumps.sum())
        checks.setdefault("sessions without a 15:40 price", 0)
        checks["sessions without a 15:40 price"] += int(px.pcut.isna().sum())
    checks["share of fund-sessions without a 15:40 price"] = round(
        checks["sessions without a 15:40 price"] / (len(funds) * len(us)), 5
    )
    return m, checks


CARDS = ["ca_short_ban", "ca_home_market_closed"]


def main(argv: list[str]) -> None:
    card, run, further = c.mode(argv, CARDS)
    commit = c.release(card, __file__, further) if run else ""
    if card == "ca_short_ban":
        items, spy, noted = load_ban()
        for k, v in noted.items():
            print(f"{k}: {v}")
    else:
        m, noted = load_home()
        for k, v in noted.items():
            print(f"{k}: {v}")
    if not run:
        counts = count_ban(items, spy) if card == "ca_short_ban" else count_home(m)
        for k, v in counts.items():
            print(f"{k}: {v}")
        return
    sessions = us_sessions().index
    bill = c.bill_days(sessions)
    if card == "ca_short_ban":
        source = "alpaca_minutes, sharadar (daily, S&P 500), us_smid_universe (S&P 400, 600)"
        c.record(card, commit, "2017 to 2021", source, look_ban(items, spy, bill), further)
    else:
        source = "alpaca_minutes, etf_daily, index_daily, spread estimates of ml_funds_wide"
        c.record(card, commit, "2017 to 2021", source, look_home(m, bill), further)


if __name__ == "__main__":
    main(sys.argv[1:])
