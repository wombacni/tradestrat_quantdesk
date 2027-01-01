# ruff: noqa: E501
"""crypto-r11, the bill of the weekend twins: how large are the gaps, what does a round trip cost, how much trades.

    python r11_bill.py            writes the note to stdout, tables to <store>/nl_results/center/crypto/r11

Definitions: docs/research/center/departments/crypto/rounds/crypto-r11.md (split and lines, written before any bar
was opened). No price after Sunday 20:00 UTC of a weekend is set against an earlier one: the program cannot say
whether a gap closes. Gold: sizes only. No file of 2025 or later.
"""
import os
import sys
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

STORE = Path(os.environ.get("QUANTDESK_STORE", "."))
RAW, OUT = STORE / "ext/cr_weekend_twins/raw/data/spot/monthly/klines", STORE / "nl_results/center/crypto/r11"
LARGE = ["EURUSDT", "GBPUSDT", "AUDUSDT", "PAXGUSDT"]
EMERGING = ["USDTTRY", "USDTBRL", "USDTZAR", "USDTPLN", "USDTRON", "USDTMXN", "USDTCZK", "USDTCOP"]
DOLLARS = ["USDCUSDT", "BUSDUSDT", "USDTDAI"]
CONTROLLED = ["USDTARS", "USDTUAH", "USDTRUB", "USDTNGN", "USDTIDRT", "USDTBIDR", "USDTBKRW", "USDTBVND"]
SISTERS = ["EURBUSD", "GBPBUSD", "AUDBUSD", "PAXGBUSD", "BUSDTRY", "BUSDBRL", "BUSDZAR"]
FREE = LARGE + EMERGING
FEE, FEE_LOW, FOLD = 0.0020, 0.0015, 2.0  # fee in and out; the gap must exceed the round trip so many times
COLS = ["t", "o", "h", "lo", "c", "vol", "end", "quote", "n", "buy_vol", "buy_quote", "x"]
END = pd.Timestamp("2025-01-01")


def read(pair: str) -> pd.DataFrame:
    """Minute bars as sums, by start of the minute (UTC, no zone)."""
    parts = []
    for f in sorted((RAW / pair / "1m").glob("*.zip")):
        assert f.stem[-7:] < "2025"
        with zipfile.ZipFile(f) as z:
            parts.append(pd.read_csv(z.open(z.namelist()[0]), header=None, names=COLS, usecols=["t", "vol", "quote", "n", "buy_vol", "buy_quote"]))
    d = pd.concat(parts).drop_duplicates("t")
    d.index = pd.to_datetime(d.pop("t"), unit="ms")
    assert d.index.max() < END
    return d.sort_index()


def sides(vol, quote, buy_vol, buy_quote, inverse: bool):
    """Logs of what hurried buyers and sellers of the MONEY paid on average, in dollar coins for one unit."""
    with np.errstate(divide="ignore", invalid="ignore"):
        up = np.log(buy_quote / buy_vol)  # buyers of the base
        down = np.log((quote - buy_quote) / (vol - buy_vol))
    up, down = (np.where((buy_vol > 0) & (vol - buy_vol > 1e-9), x, np.nan) for x in (up, down))
    return (-down, -up) if inverse else (up, down)


def moment(cum: pd.DataFrame, until: pd.DatetimeIndex, minutes: int, inverse: bool) -> np.ndarray:
    """Middle between buyers' and sellers' mean price of the minutes before `until`; empty without both."""
    a = cum.index.searchsorted(until - pd.Timedelta(minutes=minutes))  # first bar at or after the start
    b = cum.index.searchsorted(until)
    v = np.vstack([np.zeros(cum.shape[1]), cum.to_numpy()])
    s = pd.DataFrame(v[b] - v[a], columns=cum.columns)
    buy, sell = sides(s.vol.to_numpy(), s.quote.to_numpy(), s.buy_vol.to_numpy(), s.buy_quote.to_numpy(), inverse)
    return np.where(s.n.to_numpy() >= 5, (buy + sell) / 2, np.nan)


def spans(start="2020-01-03", end="2024-12-27", weekday=4) -> tuple[pd.DatetimeIndex, pd.DatetimeIndex]:
    """Fridays (or Tuesdays) and the moment of 17:00 New York on them, in UTC."""
    days = pd.date_range(start, end, freq="D")
    days = days[days.day_of_week == weekday]
    return days, (days + pd.Timedelta("17h")).tz_localize("America/New_York").tz_convert("UTC").tz_localize(None)


HOURS = np.arange(0, 45)  # from Saturday 00:00 to Sunday 20:00 UTC


def gaps(d: pd.DataFrame, inverse: bool, weekday=4) -> pd.DataFrame:
    days, close = spans(weekday=weekday)
    cum = d[["vol", "quote", "n", "buy_vol", "buy_quote"]].cumsum()
    base = moment(cum, close, 60, inverse)
    return pd.DataFrame({h: moment(cum, days + pd.Timedelta(days=1, hours=int(h)), 30, inverse) - base for h in HOURS}, index=days)


def split(g: dict[str, pd.DataFrame]) -> dict[str, pd.DataFrame]:
    """The part one may act on, by pair: what is left after USDT itself and after news for the group; 0 if the signs differ."""
    def middle(names, least):
        if len(names) < least:
            return None
        a = np.stack([g[n].to_numpy() for n in names])
        few = np.isfinite(a).sum(0) < least
        with np.errstate(all="ignore"):
            m = np.nanmedian(np.where(few, 0.0, a), axis=0) if a.size else None
        return np.where(few, np.nan, m)

    part_a = {p: g[p] - middle([q for q in g if q != p and q in FREE + DOLLARS], 3) for p in g}
    out = {}
    for p in g:
        group = LARGE if p in LARGE else EMERGING if p in EMERGING else []
        others = [part_a[q].to_numpy() for q in group if q != p and q in g]
        one = part_a[p].to_numpy()
        news = np.zeros_like(one)
        if len(others) >= 2:
            a = np.stack(others)
            enough = np.isfinite(a).sum(0) >= 2
            news = np.where(enough, np.nanmedian(np.where(enough, a, 0.0), axis=0), 0.0)
        two = one - news
        act = np.where(np.sign(one) == np.sign(two), np.sign(one) * np.minimum(abs(one), abs(two)), 0.0)
        out[p] = pd.DataFrame(np.where(np.isfinite(one), act, np.nan), index=g[p].index, columns=g[p].columns)
    return out


def weekend(d: pd.DataFrame) -> pd.DataFrame:
    return d[d.index.day_of_week >= 5]


def spread(d: pd.DataFrame, inverse: bool) -> pd.Series:
    buy, sell = sides(d.vol.to_numpy(), d.quote.to_numpy(), d.buy_vol.to_numpy(), d.buy_quote.to_numpy(), inverse)
    return pd.Series(buy - sell, index=d.index).dropna()


def level(x, q) -> float:
    x = np.abs(np.asarray(x, float)).ravel()
    x = x[np.isfinite(x)]
    return float(np.quantile(x, q)) if len(x) else np.nan


def bp(x) -> str:
    return "     -" if not np.isfinite(x) else f"{1e4 * x:6.1f}"


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    names = [p for p in FREE + DOLLARS + CONTROLLED + SISTERS if list((RAW / p / "1m").glob("*.zip"))]
    g, week, sp, sp_year, money = {}, {}, {}, {}, {}
    for p in names:
        d, inv = read(p), p not in LARGE + ["USDCUSDT", "BUSDUSDT", "EURBUSD", "GBPBUSD", "AUDBUSD", "PAXGBUSD"]
        g[p], week[p] = gaps(d, inv), gaps(d, inv, weekday=1)
        w = weekend(d)
        s = spread(w, inv)
        sp[p], sp_year[p] = float(s.median()), s.groupby(s.index.year).median()
        usd = (w.vol if inv else w.quote).reindex(pd.date_range(w.index.min(), w.index.max(), freq="min"))
        usd = usd[usd.index.day_of_week >= 5].fillna(0.0)
        month = usd.groupby(usd.index.to_period("M")).sum()
        usd = usd[month.reindex(usd.index.to_period("M")).to_numpy() > 0]
        money[p] = (usd.median(), usd.mean(), float((usd > 0).mean()))
        print("read", p, file=sys.stderr, flush=True)
    act, act_week = split(g), split(week)
    pd.concat(g).to_parquet(OUT / "gaps.parquet")
    pd.concat(act).to_parquet(OUT / "act.parquet")
    line = {p: FOLD * (FEE + sp[p]) for p in names}

    print("crypto-r11, the bill. Basis points. 'fifth' = the value one hour in five exceeds, without sign. act = the part one may act on.")
    print(f"{'pair':9s} {'weekends':>8s} {'hours':>6s} | {'spread':>6s} {'trip':>6s} {'2xtrip':>6s} {'0.15%':>6s} | gap {'middle':>6s} {'fifth':>6s} {'largest':>7s} | act {'middle':>6s} {'fifth':>6s} {'largest':>7s} | week {'gap':>6s} {'act':>6s} | $ a minute {'middle':>8s} {'mean':>8s} {'traded':>6s}")
    passed = {"gap": [], "act": [], "gap_low": [], "act_low": []}
    for p in names:
        x, y = g[p].to_numpy(), act[p].to_numpy()
        ok = np.isfinite(x)
        top = [np.nanmedian(np.nanmax(np.abs(v[np.isfinite(v).any(1)]), axis=1)) for v in (x, y)]
        mine = FOLD * (FEE_LOW + sp[p])
        print(f"{p:9s} {ok.any(1).sum():8d} {ok.sum() / max(1, ok.any(1).sum() * len(HOURS)):6.0%} | {bp(sp[p])} {bp(FEE + sp[p])} {bp(line[p])} {bp(mine)} |     {bp(level(x, .5))} {bp(level(x, .8))} {bp(top[0]):>7s} |     {bp(level(y, .5))} {bp(level(y, .8))} {bp(top[1]):>7s} |      {bp(level(week[p], .8))} {bp(level(act_week[p], .8))} |            {money[p][0]:8,.0f} {money[p][1]:8,.0f} {money[p][2]:6.0%}")
        if p in FREE:
            for k, v, li in (("gap", x, line[p]), ("act", y, line[p]), ("gap_low", x, mine), ("act_low", y, mine)):
                if level(v, .8) > li:
                    passed[k].append(p)
    print("\nLine 1, pairs of free money whose fifth exceeds twice the round trip (four needed):")
    for k, v in passed.items():
        print(f"  {k:8s} {len(v)}: {', '.join(v) or 'none'}")
    hit = {p: (np.abs(act[p].to_numpy()) > line[p]).any(1) for p in FREE if p in act}
    hit_gap = {p: (np.abs(g[p].to_numpy()) > line[p]).any(1) for p in FREE if p in act}
    full = np.stack([np.isfinite(g[p].to_numpy()).any(1) for p in FREE if p in g]).any(0).sum()
    print(f"\nLine 2, separate weekends (150 needed): on file {full}")
    for k, h, names_ in (("act, pairs that passed on act", hit, passed["act"]), ("act, all free pairs", hit, list(hit)), ("gap, pairs that passed on gap", hit_gap, passed["gap"])):
        n = np.stack([h[p] for p in names_]).any(0).sum() if names_ else 0
        print(f"  {k}: {n}")
    print("  by pair (act):", ", ".join(f"{p} {h.sum()}" for p, h in hit.items()))

    print("\nBy year: spread / fifth of gap / fifth of act / share of hours with act above twice the round trip of that year")
    for p in names:
        row = []
        for y_ in range(2020, 2025):
            m = g[p].index.year == y_
            if np.isfinite(g[p].to_numpy()[m]).sum() < 45 or y_ not in sp_year[p].index:
                continue
            a = act[p].to_numpy()[m]
            share = (np.abs(a[np.isfinite(a)]) > FOLD * (FEE + sp_year[p][y_])).mean()
            row.append(f"{y_}: {1e4 * sp_year[p][y_]:.1f}/{1e4 * level(g[p].to_numpy()[m], .8):.0f}/{1e4 * level(a, .8):.0f}/{share:.0%}")
        print(f"  {p:9s}", "  ".join(row))


if __name__ == "__main__":
    import warnings

    warnings.filterwarnings("ignore", message="All-NaN|Mean of empty")
    main()
