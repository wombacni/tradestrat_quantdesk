"""Made-up data for the tests: synthetic panels for the probes, and a fake data store with the
same files and layouts as the real one for the end-to-end self-test. No real data is read."""

from __future__ import annotations

from pathlib import Path

import _paths  # noqa: F401
import data
import numpy as np
import pandas as pd
import rule
from bench.panel import synthetic_panel

from quantdesk import store

US_SLOTS = ("09:30", "09:31", "11:00", "12:38", "12:39", "12:40", "12:59", "14:00", "15:38",
            "15:39", "15:40", "15:59")
DAX_SLOTS = ("09:00", "09:01", "11:00", "13:38", "13:39", "13:40", "13:59", "14:00", "15:00",
             "16:00", "16:23", "17:08", "17:09", "17:10", "17:29")


def walk(days: pd.DatetimeIndex, slots: tuple, rng: np.random.Generator,
         level: float = 100.0) -> pd.DataFrame:
    """1-minute bars (index ``time``) at ``slots`` of every day: a random walk with gaps."""
    offsets = pd.to_timedelta([f"{s}:00" for s in slots])
    times = pd.DatetimeIndex((days.to_numpy()[:, None] + offsets.to_numpy()[None, :]).ravel(),
                             name="time").as_unit("ns")
    steps = rng.normal(0.0, 0.004, (len(days), len(slots)))
    gap = rng.normal(0.0, 0.004, len(days))
    jumps = steps.copy()
    jumps[:, 0] += gap
    close = level * np.exp(np.cumsum(jumps.ravel()))
    previous = np.r_[level, close[:-1]].reshape(len(days), len(slots))
    opening = previous.copy()
    opening[:, 0] *= np.exp(gap)
    opening = opening.ravel()
    wick = np.abs(rng.normal(0.0, 0.001, (2, len(close))))
    return pd.DataFrame({"open": opening, "high": np.maximum(opening, close) * (1 + wick[0]),
                         "low": np.minimum(opening, close) * (1 - wick[1]), "close": close},
                        index=times)


def vix_like(days: pd.DatetimeIndex, rng: np.random.Generator) -> pd.Series:
    x = np.zeros(len(days))
    for i in range(1, len(x)):
        x[i] = 0.97 * x[i - 1] + rng.normal(0.0, 0.07)
    return pd.Series(18.0 * np.exp(x), index=days, name="vix")


def us_inputs(seed: int = 0, start: str = "2013-01-02", bars_from: str = "2014-06-02",
              end: str = "2016-12-30", names: tuple = ("SYN_A", "SYN_B")) -> dict:
    """The dict of ``data.fetch_us`` on made-up data."""
    rng = np.random.default_rng(seed)
    days = pd.bdate_range(start, end).as_unit("ns")
    early = data.us_early_closes(days[0], days[-1])
    parts, daily = {}, {}
    for name in names:
        bars = walk(days, US_SLOTS, rng)
        day = bars.index.normalize()
        bars = bars[~(day.isin(early) & (bars.index.hour >= 13))]
        g = bars.groupby(bars.index.normalize())
        daily[name] = pd.DataFrame({"high": g["high"].max(), "low": g["low"].min(),
                                    "close": g["close"].last()})
        parts[name] = bars[bars.index >= pd.Timestamp(bars_from)]
    wide = {f: pd.DataFrame({n: daily[n][f] for n in names}) for f in ("high", "low", "close")}
    bar_days = days[days >= pd.Timestamp(bars_from)]
    vix = vix_like(days, rng)
    fred = (vix * (1.0 + rng.normal(0.0, 0.03, len(vix)))).rename("vix_fred")
    return {"prices": wide["close"], "rf": pd.Series(5e-5, index=days),
            "extra": {"bars": pd.concat(parts, names=["symbol", "time"]).sort_index(),
                      "closes": data.us_closes(bar_days), "vix": vix, "vix_fred": fred,
                      "high": wide["high"], "low": wide["low"], "close": wide["close"].copy()}}


def us_panel(seed: int = 0, **kwargs):
    d = us_inputs(seed, **kwargs)
    first_bar = d["extra"]["bars"].index.get_level_values("time").min().normalize()
    return synthetic_panel(d["prices"], d["rf"], d["extra"], eval_start=first_bar)


def dax_days(start: str, end: str) -> pd.DatetimeIndex:
    days = pd.bdate_range(start, end).as_unit("ns")
    closed = set()
    for year in range(days[0].year, days[-1].year + 1):
        closed |= store.xetra_holidays([year])
    return days[~days.isin(list(closed))]


def dax_inputs(seed: int = 0, start: str = "2013-06-03", end: str = "2015-03-31",
               name: str = "SYN_DAX") -> dict:
    """The dict of ``data.fetch_dax`` on made-up data; the bars of the short sessions run on
    until 17:29, as in the real CFD file."""
    rng = np.random.default_rng(seed)
    days = dax_days("2011-06-01", end)
    bars = walk(days, DAX_SLOTS, rng)
    closes = data.dax_closes(days)
    inside = bars.index + pd.Timedelta(minutes=1) <= pd.DatetimeIndex(
        closes.reindex(bars.index.normalize()).to_numpy())
    last = bars[inside]["close"].groupby(bars[inside].index.normalize()).last()
    official = (last * np.exp(rng.normal(0.0, 0.0005, len(last)))).rename("official")
    wanted = days[days >= pd.Timestamp(start)]
    broken = bars.index.normalize().isin(rule.DAX_NO_ORDER) & (bars.index.hour >= 16)
    bars = bars[(bars.index >= pd.Timestamp(start)) & ~broken]
    bars.index = pd.MultiIndex.from_arrays([[name] * len(bars), bars.index],
                                           names=["symbol", "time"])
    prices = pd.DataFrame({name: rule.session_bars(bars, closes.loc[wanted])["last"].to_numpy()},
                          index=wanted)
    return {"prices": prices, "rf": pd.Series(2e-5, index=wanted),
            "extra": {"bars": bars, "closes": closes.loc[wanted], "official": official}}


def dax_panel(seed: int = 0, **kwargs):
    d = dax_inputs(seed, **kwargs)
    return synthetic_panel(d["prices"], d["rf"], d["extra"])


# ------------------------------------------------------------------------------ a fake store
def _put(frame: pd.DataFrame, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    frame.to_parquet(path, engine="pyarrow")


#: oddities that real files have (or could have), planted on purpose in the made-up store
FUND_STARTS = ("2000-01-03", "2000-05-26", "2003-05-01", "2001-06-15")  # RSP: on eval start
FUND_MISSING = ("IJR", ("2005-03-15", "2010-03-15", "2010-03-16", "2018-06-20"))
FUND_FLAT = ("MDY", "2007-02-14")  # high = low
VIX_MISSING = ("2003-05-01", "2012-05-03", "2021-08-11", "2022-06-01", "2022-06-02")
VIX_CONSTANT_FROM = "2020-06-01"  # later no VIX is above its median: cells without a trade
DAX_FLAT_SESSION = "2013-10-07"
DAX_NO_OFFICIAL = "2015-03-10"  # a CFD session without an official close


def fake_store(root: Path, seed: int = 0) -> None:
    """Files of data/store (and ext/) under ``root`` with made-up numbers. Some sets run past
    the ends of the periods on purpose, so that the date filters have something to cut, and
    carry the oddities listed above; the T-bill and call-money rates are negative for years."""
    rng = np.random.default_rng(seed)
    days = pd.bdate_range("2000-01-03", "2026-12-11").as_unit("ns")

    def daily_frame(close: pd.Series, high: pd.Series, low: pd.Series,
                    raw: pd.Series) -> pd.DataFrame:
        out = pd.DataFrame({"open": close, "high": high, "low": low, "close": close,
                            "volume": 1e6, "close_raw": raw}).astype("float32")
        out.index.name = "date"
        return out

    payouts = pd.Series(0.0, index=days)
    payouts.iloc[60::63] = 0.3
    etf_rows = []
    for symbol in data.US:
        bars = walk(days[days >= "2016-01-04"], US_SLOTS, rng)
        for year, part in bars.groupby(bars.index.year):
            frame = part.assign(volume=1000.0).astype("float32")
            frame.index.name = "dt"
            _put(frame, root / "intraday" / symbol / f"{year}.parquet")
        g = bars[~(bars.index.normalize().isin(list(store.us_early_closes(range(2016, 2027))))
                   & (bars.index.hour >= 13))].groupby(lambda t: t.normalize())
        old = walk(days[days < "2016-01-04"], ("09:30", "11:00", "15:59"), rng)
        og = old.groupby(old.index.normalize())
        high = pd.concat([og["high"].max(), g["high"].max()]).reindex(days)
        low = pd.concat([og["low"].min(), g["low"].min()]).reindex(days)
        close = pd.concat([og["close"].last(), g["close"].last()]).reindex(days)
        if symbol == "QQQ":  # starts later than SPY, as the real files do
            high, low, close = (x.where(x.index >= "2001-01-01") for x in (high, low, close))
        frame = daily_frame(close, high, low, close * 1.02).dropna(subset=["close"])
        _put(frame, store.daily_path(symbol, root))
        etf_rows.append(pd.DataFrame(
            {"ticker": symbol, "high": high, "low": low, "close": close, "adj_close": close,
             "dividend": payouts, "split": 0.0}, index=days).dropna(subset=["close"]))
    vix_days = pd.bdate_range("2000-01-03", "2026-12-21").as_unit("ns")
    vix = vix_like(vix_days, rng)
    constant = vix.index >= VIX_CONSTANT_FROM
    vix[constant] = 17.76
    fred_vix = vix * (1.0 + np.where(constant, 0.0, rng.normal(0.0, 0.03, len(vix))))
    vix[pd.Timestamp("2026-02-06")] = 20.37  # the store's wrong close; FRED has 17.76
    vix = vix.drop(pd.DatetimeIndex(VIX_MISSING))
    _put(daily_frame(vix, vix * 1.03, vix * 0.97, vix), store.daily_path(data.VIX, root))

    tbill_rate = 1.5 + np.sin(np.arange(len(days)) / 500)
    tbill_rate[(days.year >= 2014) & (days.year <= 2015)] = -0.05
    tbill_rate[(days >= "2020-03-20") & (days <= "2020-04-30")] = -0.10
    rates = pd.DataFrame({"date": days.strftime("%Y-%m-%d"), "dtb3": tbill_rate})
    (root / "meta").mkdir(parents=True, exist_ok=True)
    rates.to_csv(root / "meta" / "rates.csv", index=False)

    later = pd.bdate_range("2000-01-03", "2026-12-21").as_unit("ns")
    for ticker, start in zip(data.FUNDS, FUND_STARTS, strict=True):
        own = later[later >= start]
        bars = walk(own, ("09:30", "11:00", "15:59"), rng)
        g = bars.groupby(bars.index.normalize())
        close = g["close"].last()
        frame = pd.DataFrame(
            {"ticker": ticker, "high": g["high"].max(), "low": g["low"].min(), "close": close,
             "adj_close": close * np.linspace(0.8, 1.0, len(close)), "dividend": 0.0,
             "split": 0.0}, index=own)
        if ticker == FUND_MISSING[0]:
            frame = frame.drop(pd.DatetimeIndex(FUND_MISSING[1]))
        if ticker == FUND_FLAT[0]:
            day = pd.Timestamp(FUND_FLAT[1])
            frame.loc[day, ["high", "low"]] = frame.at[day, "close"]
        etf_rows.append(frame)
    table = pd.concat(etf_rows).sort_index(kind="stable")
    table["ticker"] = table["ticker"].astype("category")
    table.index = table.index.as_unit("us")
    table.index.name = "date"
    _put(table, root / "ext" / "etf_daily" / "clean" / "daily.parquet")

    dax = pd.bdate_range("2013-10-01", "2026-12-11").as_unit("ns")  # holidays are filtered
    bars = walk(dax, DAX_SLOTS, rng, level=9000.0)
    for day, stop in (("2014-07-31", "16:24"), ("2024-12-17", "16:06")):
        bars = bars[~((bars.index.normalize() == pd.Timestamp(day))
                      & (bars.index >= pd.Timestamp(f"{day} {stop}")))]
    flat = bars.index.normalize() == pd.Timestamp(DAX_FLAT_SESSION)
    bars.loc[flat, ["open", "high", "low", "close"]] = 9000.0
    early = np.flatnonzero((bars.index < "2013-11-01") & ~flat)[::5]  # flat single bars
    values = bars.iloc[early]["close"].to_numpy()
    bars.iloc[early, :4] = np.repeat(values[:, None], 4, axis=1)
    for year, part in bars.groupby(bars.index.year):
        frame = part.assign(volume=1.0).astype("float32")
        frame.index.name = "dt"
        _put(frame, store.intraday_dir(data.DAX, root) / f"{year}.parquet")
    official_days = dax_days("2011-01-03", "2026-12-21").difference(
        pd.DatetimeIndex([DAX_NO_OFFICIAL]))
    values = 9000.0 * np.exp(np.cumsum(rng.normal(0.0, 0.01, len(official_days))))
    official = pd.DataFrame({"open": values, "high": values, "low": values, "close": values,
                             "adj_close": values, "volume": 0.0,
                             "symbol": pd.Categorical([data.DAX] * len(values))},
                            index=official_days.as_unit("us"))
    official.index.name = "date"
    _put(official, root / "ext" / "index_daily" / "clean" / "daily.parquet")

    months = pd.date_range("2000-01-01", "2026-10-01", freq="MS").as_unit("us")
    call = 1.0 + np.cos(np.arange(len(months)))
    call[(months.year >= 2015) & (months.year <= 2021)] = -0.45
    observed = fred_vix.index.as_unit("us")
    fred = pd.concat([
        pd.DataFrame({"series": data.CALL_MONEY, "value": call,
                      "available": months + pd.offsets.MonthBegin(2)}, index=months),
        pd.DataFrame({"series": data.FRED_VIX, "value": fred_vix.to_numpy(),
                      "available": observed + pd.offsets.BDay(1)}, index=observed)])
    fred.index.name = "date"
    _put(fred, root / "ext" / "fx_rates" / "clean" / "fred.parquet")
