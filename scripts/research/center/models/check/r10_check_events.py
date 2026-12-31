"""models-r10, blind recomputation of sheet 12 (home market shut) and sheet 2 (deposit rank).

    python r10_check_events.py home|coins

Own loaders (store files read directly), no import from r10_*.py. US data end 2021, coins 2024.
"""

from __future__ import annotations

import ast
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parents[5]
STORE = Path(os.environ["QUANTDESK_STORE"])
EXT = STORE / "ext"
OUT = Path(os.environ.get("CHECK_OUT", "/tmp"))
ASIA = "EWJ EWH EWY EWT EWA EWS INDA EWM EIDO FXI".split()
AMERICA = "EWZ EWW EWC".split()


def bills() -> pd.Series:
    f = pd.read_parquet(EXT / "fx_rates/clean/fred.parquet")
    s = f[f.series == "DGS3MO"].value.dropna() / 100 / 365
    return s.reindex(pd.date_range(s.index.min(), "2024-12-31")).ffill()


def home_list() -> dict:
    src = (ROOT / "scripts/research/center/cross_asset/r01_scatter.py").read_text()
    for n in ast.parse(src).body:
        if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "HOME":
            return ast.literal_eval(n.value)
    raise KeyError("HOME")


def stat(x: np.ndarray, per_year: float) -> tuple[float, float, float]:
    """t, ratio a year, one-sided 5% point."""
    m, s = x.mean(), x.std(ddof=1)
    return m / s * np.sqrt(len(x)), m / s * np.sqrt(per_year), stats.t.ppf(0.95, len(x) - 1)


def fall(x: pd.Series) -> float:
    c = np.concatenate([[0.0], x.cumsum().to_numpy()])
    return float((np.maximum.accumulate(c) - c).max())


# ------------------------------------------------------------------------------ home market
def minutes(ticker: str, splits: pd.Series, sessions: pd.DataFrame) -> pd.DataFrame:
    """Per US session: price at 11:30, 20 minutes before the end, last and first regular price."""
    rows = []
    for year in range(2016, 2022):
        b = pd.read_parquet(
            EXT / f"alpaca_minutes/bars/{ticker}/{year}.parquet", columns=["ts", "open", "close"]
        )
        day = b.ts.dt.normalize()
        minute = b.ts.dt.hour * 60 + b.ts.dt.minute
        end = day.map(sessions.end)
        reg = (minute >= 570) & (minute < end)
        b, day, minute, end = b[reg], day[reg], minute[reg], end[reg]
        g = pd.DataFrame(index=sessions.index[sessions.index.year == year])
        g["p1130"] = b[minute < 690].groupby(day[minute < 690]).close.last()
        early = minute < end - 20
        g["p1540"] = b[early].groupby(day[early]).close.last()
        g["last"] = b.groupby(day).close.last()
        first = b.groupby(day).head(1)
        g["first"] = pd.Series(first.open.to_numpy(), day.loc[first.index].to_numpy())
        g["first_min"] = pd.Series(
            minute.loc[first.index].to_numpy(), day.loc[first.index].to_numpy()
        )
        rows.append(g)
    m = pd.concat(rows)
    # raw -> one unit of shares: every split after a day divides that day's price
    f = pd.Series(1.0, index=m.index)
    for d, r in splits.items():
        f[f.index < d] *= r
    for c in ("p1130", "p1540", "last", "first"):
        m[c] = m[c] / f
    m["rawclose_factor"] = f
    return m


def home_data():
    ses = pd.read_parquet(EXT / "alpaca_minutes/sessions.parquet")
    ses = ses[ses.date <= "2021-12-31"].set_index(
        pd.DatetimeIndex(ses[ses.date <= "2021-12-31"].date)
    )
    ses["end"] = ses.close.dt.hour * 60 + ses.close.dt.minute
    homes = home_list()
    ix = pd.read_parquet(EXT / "index_daily/clean/daily.parquet", columns=["close", "symbol"])
    ix = ix[(ix.index >= "2015-06-01") & (ix.index <= "2021-12-31")].dropna(subset=["close"])
    etf = pd.read_parquet(EXT / "etf_daily/clean/daily.parquet")
    etf = etf[
        etf.ticker.isin([*homes, "SPY"]) & (etf.index >= "2015-06-01") & (etf.index <= "2021-12-31")
    ]
    daily = {t: g.sort_index() for t, g in etf.groupby("ticker")}
    mins = {}
    for t in [*homes, "SPY"]:
        sp = daily[t].split
        mins[t] = minutes(t, sp[(sp > 0) & (sp != 1)], ses)
    hd = {f: pd.DatetimeIndex(sorted(ix[ix.symbol == s].index.unique())) for f, s in homes.items()}
    sp = pd.read_parquet(STORE / "nl_results/center/ml_funds_wide/spread_estimates.parquet")
    spread = sp.set_index(["ticker", "year"]).half
    return ses, homes, daily, mins, hd, spread


def events(ses, hd, f):
    """(kind, H, d) for closed spells and (ordinary) normal days of one fund."""
    us = ses.index
    h = hd[f]
    closed, nocase = [], 0
    for a, b in zip(h[:-1], h[1:], strict=False):
        gap = pd.bdate_range(a + pd.Timedelta(days=1), b - pd.Timedelta(days=1))
        if not len(gap):
            continue
        i = us.searchsorted(b) - 1
        if i < 0 or b <= us[0]:
            continue
        d = us[i]
        if d < a:
            nocase += 1
            continue
        closed.append((a, d))
    hs = set(h)
    ordinary = []
    for i in range(1, len(us)):
        d = us[i]
        nxt = d + pd.offsets.BDay(1)
        if d in hs and nxt in hs and (f not in AMERICA or us[i - 1] in hs):
            ordinary.append((d if f not in AMERICA else us[i - 1], d))
    return closed, ordinary, nocase


def signals(ses, daily, mins, hd, spread, rf, rule: str):
    us = ses.index
    pos = pd.Series(range(len(us)), index=us)
    spy = mins["SPY"].reindex(us)
    s_end, s_start = spy.p1540.to_numpy(), {"close": spy["last"], "1130": spy.p1130}
    s_start = {k: v.to_numpy() for k, v in s_start.items()}
    out, drop = [], {"history": 0, "noprice": 0, "nocase": 0, "nospread": 0}
    cache = {}
    for f in hd:
        m, day = mins[f].reindex(us), daily[f]
        dollars = (day.close * day.volume).rolling(63, min_periods=20).median().shift(1)
        closed, ordinary, nocase = events(ses, hd, f)
        drop["nocase"] += nocase if rule == "closed" else 0
        for a, d in closed if rule == "closed" else ordinary:
            i = pos[d]
            before = us.searchsorted(a) - 1  # last US session before the home date
            if f in ASIA:
                start, kind = before, "close"
            elif f in AMERICA:
                if a < d:
                    start = us.searchsorted(a, side="right") - 1
                else:  # home close of d itself is not yet known
                    start = i - 1
                kind = "close"
            else:
                if a in pos.index and np.isfinite(m.p1130.iat[pos[a]]):
                    start, kind = pos[a], "1130"
                else:
                    start, kind = before, "close"
            if start < 0 or i + 1 >= len(us):
                continue
            k = i - start
            key = (k, kind)
            if key not in cache:
                base = s_start[kind]
                v = np.full(len(us), np.nan)
                v[k:] = s_end[k:] / base[: len(us) - k] - 1
                cache[key] = v
            v = cache[key]
            if i < 250 + k or not np.isfinite(v[i]) or np.isfinite(v[i - 250 : i]).sum() < 240:
                drop["history"] += 1
                continue
            past = v[i - 250 : i]
            past = past[np.isfinite(past)]
            p0 = (m["last"] if kind == "close" else m.p1130).iat[start]
            move = m.p1540.iat[i] / p0 - 1
            if not np.isfinite(move):
                drop["noprice"] += 1
                continue
            if (past < v[i]).mean() >= 0.8 and move > 0:
                side = -1
            elif (past > v[i]).mean() >= 0.8 and move < 0:
                side = 1
            else:
                continue
            x = us[i + 1]
            if d not in day.index or x not in day.index:
                drop["noprice"] += 1
                continue
            r = day.adj_open[x] / day.adj_close[d] - 1
            sd, sx = daily["SPY"].adj_close[d], daily["SPY"].adj_open[x]
            rm = sx / sd - 1
            nights = (x - d).days
            price = day.close[d] * m.rawclose_factor.iat[i]
            tick = 1e4 * 0.005 / price
            est = spread.get((f, d.year), np.nan)
            drop["nospread"] += int(not np.isfinite(est))
            side_bp = np.nanmax([2.1, tick, est])
            usd = dollars.get(d, np.nan)
            loan = 0.01 if usd >= 1e8 else 0.02 if usd >= 2e7 else 0.035
            bill = rf[d] * nights
            loan_cost = loan / 365 * nights if side < 0 else 0.0
            raw = side * (r - rm) - bill - loan_cost
            cost = 2 * side_bp / 1e4
            mf = mins[f]
            out.append(
                dict(
                    fund=f,
                    H=a,
                    d=d,
                    x=x,
                    side=side,
                    r=r,
                    rm=rm,
                    raw=raw,
                    cost=cost,
                    lead=raw - cost,
                    side_bp=side_bp,
                    loan=loan_cost,
                    k=k,
                    etf_open=day.open[x],
                    min_open=mf["first"].get(x, np.nan),
                    min_first=mf.first_min.get(x, np.nan),
                )
            )
    return pd.DataFrame(out), drop


def places(c: pd.DataFrame, n: int = 10) -> tuple[pd.DataFrame, int]:
    rng = np.random.default_rng(20261231)
    lot = pd.Series(rng.random(len(c)), index=c.index)
    keep = lot.groupby(c.d).rank(method="first") <= n
    return c[keep], int((~keep).sum())


def monthly(c: pd.DataFrame, column: pd.Series) -> pd.Series:
    idx = pd.period_range("2017-01", "2021-12", freq="M")
    m = (0.1 * column).groupby(c.x.dt.to_period("M")).sum()
    assert m.index.isin(idx).all(), m.index.difference(idx)
    return m.reindex(idx, fill_value=0.0)


def run_home() -> None:
    ses, homes, daily, mins, hd, spread = home_data()
    rf = bills()
    for t in [*homes, "SPY"]:
        ratio = mins[t]["last"] / daily[t].close.reindex(mins[t].index)
        bad = ((ratio - 1).abs() > 0.02).sum()
        if bad:
            print("minute close vs daily close off by 2%:", t, int(bad))
    c, drop = signals(ses, daily, mins, hd, spread, rf, "closed")
    c, refused = places(c)
    o, odrop = signals(ses, daily, mins, hd, spread, rf, "ordinary")
    oplaced, orefused = places(o)
    c.to_csv(OUT / "home_cases.csv", index=False)
    m = monthly(c, c.lead)
    t, ratio, crit = stat(m.to_numpy(), 12)
    years = m.groupby(m.index.year).sum()
    print("cases", len(c), "refused", refused, "drop", drop)
    print(
        "by year",
        c.groupby(c.d.dt.year).size().to_dict(),
        "by side",
        c.side.value_counts().to_dict(),
    )
    print(
        "region",
        c.fund.map(lambda f: "asia" if f in ASIA else "america" if f in AMERICA else "europe")
        .value_counts()
        .to_dict(),
    )
    print(
        f"lead a year {m.mean() * 12:.4%} t {t:.3f} point {crit:.3f} ratio {ratio:.3f} "
        f"months {len(m)} with position {int((m != 0).sum())} fall {fall(m):.4%}"
    )
    daily_book = (0.1 * c.lead).groupby(c.x).sum()
    print(f"fall by day {fall(daily_book.sort_index()):.4%}")
    print("lead by year", (years * 100).round(3).to_dict())
    print(
        f"mean case closed {c.lead.mean() * 1e4:.3f} bp, ordinary placed "
        f"{oplaced.lead.mean() * 1e4:.3f} bp (n {len(oplaced)}, refused {orefused}), all "
        f"{o.lead.mean() * 1e4:.3f} bp (n {len(o)})"
    )
    print(f"second line (closed - ordinary) {(c.lead.mean() - oplaced.lead.mean()) * 1e4:.3f} bp")
    print(
        f"before cost: mean case {c.raw.mean() * 1e4:.3f} bp; cost a side "
        f"{c.side_bp.mean():.3f} bp; loan a night sold {c[c.side < 0].loan.mean() * 1e4:.3f} bp"
    )
    dm = monthly(c, c.raw - 2 * c.cost)
    print(f"double cost: lead a year {dm.mean() * 12:.4%}")
    best = years.idxmax()
    print(f"without best year {best}: {m[m.index.year != best].mean() * 12:.4%}")
    print("months 2016-21 (72) lead a year", f"{m.sum() / 6:.4%}")
    m.to_csv(OUT / "home_monthly.csv")

    # the opening price: daily file against the first regular minute bar of the exit day
    both = c.dropna(subset=["min_open"]).copy()
    fac = pd.Series(
        [mins[f].rawclose_factor.get(x, 1.0) for f, x in zip(both.fund, both.x, strict=True)],
        index=both.index,
    )
    # min_open is already in the split units of the daily file
    both["gap_bp"] = (both.etf_open / both.min_open - 1) * 1e4
    both["gain_bp"] = both.side * both.gap_bp  # + : the daily open flatters the position
    print("opening price: cases", len(both), "of", len(c), "| splits", int((fac != 1).sum()))
    print(
        f"  absolute distance bp: mean {both.gap_bp.abs().mean():.2f} "
        f"middle {both.gap_bp.abs().median():.2f} p90 {both.gap_bp.abs().quantile(0.9):.2f}"
    )
    print(
        f"  signed in favour of the position, daily open: mean {both.gain_bp.mean():.2f} "
        f"middle {both.gain_bp.median():.2f} bp | equal within 0.5 bp "
        f"{(both.gap_bp.abs() < 0.5).mean():.0%}"
    )
    print(
        "  first bar minute after 09:30: share",
        f"{(both.min_first > 570).mean():.1%}",
        "latest",
        int(both.min_first.max()),
    )
    print(
        "  lead a year if the lead loses the signed mean:",
        f"{(m.sum() - 0.1 * both.gain_bp.sum() / 1e4) / 5:.4%}",
    )

    # are the closed days holidays? ten cases drawn by lot
    pick = c.sample(10, random_state=20261231).sort_values("d")
    for r in pick.itertuples():
        h = hd[r.fund]
        nxt = h[h.searchsorted(r.H, side="right")]
        gap = pd.bdate_range(r.H + pd.Timedelta(days=1), nxt - pd.Timedelta(days=1))
        print(
            f"  {r.fund} {homes[r.fund]} d={r.d.date()} closed:",
            ",".join(f"{x.date()}({x.day_name()[:3]})" for x in gap),
            "reopens",
            nxt.date(),
        )
    # closed weekdays per index and year: holes show as far too many
    tab = {}
    for f, h in hd.items():
        w = pd.bdate_range("2016-01-01", "2021-12-31").difference(h)
        tab[homes[f]] = pd.Series(w.year).value_counts().sort_index()
    print(pd.DataFrame(tab).T.fillna(0).astype(int).to_string())
    runs = []
    for f, h in hd.items():
        for a, b in zip(h[:-1], h[1:], strict=False):
            n = len(pd.bdate_range(a + pd.Timedelta(days=1), b - pd.Timedelta(days=1)))
            if n >= 3 and a >= pd.Timestamp("2016-01-01"):
                runs.append((homes[f], str(a.date()), str(b.date()), n))
    print("closed runs of 3+ weekdays:", sorted(set(runs)))


# ------------------------------------------------------------------------------ deposits
def tables(market: str, start: str):
    d = STORE / f"nl_results/crypto_base/dev/{market}_60"
    close = np.load(d / "close.npy", mmap_mode="r")
    trades = np.load(d / "trades.npy", mmap_mode="r")
    times = pd.date_range(pd.Timestamp(start) + pd.Timedelta(hours=1), "2025-01-01", freq="h")
    coins = pd.read_csv(STORE / "nl_results/crypto_base/dev/coins.csv")
    coins = coins[coins.market == market].reset_index(drop=True)
    assert close.shape == (len(coins), len(times)), (close.shape, len(coins), len(times))
    fund = np.load(d / "funding.npy", mmap_mode="r") if market == "um" else None
    return close, trades, fund, times, coins


HOLES = (("2022-02-26 01:00", 72), ("2022-04-01 01:00", 48))


def series(sym: str, um, spot, when: pd.Timestamp):
    """Price and trade flag by hour of one perpetual, holes of 2022 filled from spot."""
    close, trades, fund, times, coins = um
    rows = coins.index[coins.symbol == sym]
    at = times.get_loc(when)
    live = [i for i in rows if np.nan_to_num(trades[i, at]) > 0]
    i = live[0] if live else rows[0]
    p = pd.Series(np.asarray(close[i], float), times)
    t = pd.Series(np.nan_to_num(np.asarray(trades[i], float)) > 0, times)
    sc, st, _, stimes, scoins = spot
    srow = scoins.index[scoins.symbol == sym]
    filled = 0
    if len(srow):
        s = pd.Series(np.asarray(sc[srow[0]], float), stimes).reindex(times)
        for first, n in HOLES:
            h = pd.date_range(first, periods=n, freq="h")
            h = h[~t.reindex(h, fill_value=False).to_numpy()]
            a = pd.Timestamp(first) - pd.Timedelta(hours=1)
            if len(h) and t[a] and np.isfinite(s[a]):
                use = h[np.isfinite(s[h].to_numpy())]
                p[use] = s[use] * p[a] / s[a]
                t[use] = True
                filled += len(use)
    return p, t, pd.Series(np.asarray(fund[i], float), times), filled


def position(sym, side, d, um, spot, rf, cost=6.6e-4):
    """Daily lead of one dollar from 01:00 of d+1 for seven days, or None."""
    entry = d + pd.Timedelta(days=1, hours=1)
    out_at = entry + pd.Timedelta(days=7)
    p, t, f, _ = series(sym, um, spot, entry)
    if not t[entry]:
        return None
    p0 = p[entry]
    stamps = [entry] + [d + pd.Timedelta(days=k) for k in range(2, 9)] + [out_at]
    day_lead, prev, ended = {}, p0, False
    pa = p.where(t)
    for a, b in zip(stamps[:-1], stamps[1:], strict=False):
        seg = pa[a:b]
        now = seg.dropna().iloc[-1] if seg.notna().any() else prev
        day = (b - pd.Timedelta(hours=1)).normalize() if b == out_at else b - pd.Timedelta(days=1)
        hours = (b - a) / pd.Timedelta(days=1)
        fpay = f[(f.index > a) & (f.index <= b)].sum()
        x = side * (now - prev) / p0 - side * fpay
        if side > 0 and not ended:
            x -= rf[a.normalize()] * hours
        if a == entry:
            x -= cost
        if b == out_at:
            x -= cost
        day_lead[day] = day_lead.get(day, 0.0) + x
        prev = now
        if not t[b] and not t[b : b + pd.Timedelta(hours=24)].any():
            ended = True
    total_price = prev / p0 - 1
    return pd.Series(day_lead), total_price, ended


def pick_sides(score: pd.Series) -> pd.Series:
    """-1 the highest fifth, +1 the lowest, 0 else."""
    n = int(round(len(score) / 5))
    r = score.sort_values(kind="mergesort")
    s = pd.Series(0, index=score.index)
    s[r.index[:n]] = 1
    s[r.index[-n:]] = -1
    return s


def readings() -> pd.DataFrame:
    x = pd.read_parquet(EXT / "ef_eth_flows/step2_drawn_.parquet")
    x = x[(x.kind == "one-way") & (x.day <= "2024-12-31")]
    g = x.groupby(["day", "coin"]).agg(
        senders=("who", "nunique"),
        usd=("usd", "sum"),
        trade=("trade", "first"),
        med=("med", "first"),
        ret=("ret", "first"),
        past=("past", "first"),
        sd=("sd", "first"),
        n=("n", "first"),
    )
    g = g[g.senders >= 3].reset_index()
    g["y"], g["busy"] = g.usd / g.med, g.trade / g.med
    return g


def run_coins() -> None:
    um, spot, rf = tables("um", "2020-01-01"), tables("spot", "2017-08-01"), bills()
    g = readings()
    days = sorted(g.day.unique())
    print(
        "days",
        len(days),
        "coin-days",
        len(g),
        "per day min/median/max",
        g.groupby("day").size().agg(["min", "median", "max"]).tolist(),
        "nan inputs",
        int(g[["y", "ret", "busy", "past", "sd"]].isna().any(axis=1).sum()),
    )
    books = {"rule": {}, "past": {}}
    npos, dropped, ended_n, rows = 0, 0, 0, []
    for d in days:
        q = g[g.day == d].set_index("coin").dropna(subset=["y", "ret", "busy", "past", "sd"])
        r = q[["y", "ret", "busy", "past", "sd"]].rank()
        a = np.column_stack([np.ones(len(r)), r[["ret", "busy", "past", "sd"]].to_numpy()])
        res = pd.Series(
            r.y.to_numpy() - a @ np.linalg.lstsq(a, r.y.to_numpy(), rcond=None)[0], index=r.index
        )
        for name, score in (("rule", res), ("past", q.past)):
            sides = pick_sides(score)
            legs = {1: [], -1: []}
            for sym, side in sides[sides != 0].items():
                got = position(sym, side, pd.Timestamp(d), um, spot, rf)
                if got is None:
                    dropped += name == "rule"
                    continue
                legs[side].append(got[0])
                if name == "rule":
                    npos += 1
                    ended_n += got[2]
                    rows.append((d, sym, side, got[1], got[0].sum()))
            book = sum(0.5 * pd.concat(v, axis=1).mean(axis=1) for v in legs.values() if v)
            books[name][pd.Timestamp(d)] = book
    pd.DataFrame(rows, columns=["d", "coin", "side", "price_ret", "lead"]).to_csv(
        OUT / "coin_cases.csv", index=False
    )
    start = {
        pd.Timestamp(d): pd.Timestamp(d) - pd.Timedelta(days=int(g[g.day == d].n.iat[0]))
        for d in days
    }
    res = {}
    for name, book in books.items():
        blocks, daily = {}, {}
        for b in sorted(set(start.values())):
            members = [book[d] for d in book if start[d] == b]
            whole = pd.concat(members, axis=1).fillna(0.0).mean(axis=1)
            assert not whole.isna().any()
            blocks[b] = whole.sum()
            for k, v in whole.items():
                daily[k] = daily.get(k, 0.0) + v
        res[name] = (pd.Series(blocks), pd.Series(daily).sort_index())
    blocks, daily = res["rule"]
    t, ratio, crit = stat(blocks.to_numpy(), 52)
    first, last = daily.index.min(), daily.index.max()
    months = pd.period_range(pd.Timestamp(days[0]).to_period("M"), last.to_period("M"), freq="M")
    m = daily.groupby(daily.index.to_period("M")).sum().reindex(months, fill_value=0.0)
    print("positions", npos, "left out without a trade", dropped, "ended", ended_n)
    print(
        f"blocks {len(blocks)} mean block {blocks.mean():.4%} t {t:.3f} point {crit:.3f} "
        f"ratio {ratio:.3f}"
    )
    print(
        f"lead a year (months {len(m)}) {m.mean() * 12:.4%} | block mean x 52 "
        f"{blocks.mean() * 52:.4%} | first/last mark {first.date()} {last.date()}"
    )
    print(f"fall, daily marks {fall(daily):.4%} | by block {fall(blocks):.4%}")
    print("lead by year", (daily.groupby(daily.index.year).sum() * 100).round(3).to_dict())
    pb = res["past"][0]
    print(
        f"hurts (past alone) mean block {pb.mean():.4%}; rule less past {(blocks - pb).mean():.4%}"
    )
    year = blocks.groupby(blocks.index.year).sum()
    best = year.idxmax()
    print(f"without best year {best}: block mean {blocks[blocks.index.year != best].mean():.4%}")
    print(f"double cost: block mean {blocks.mean() - 13.2e-4:.4%}")
    pd.DataFrame({"rule": blocks, "past": pb}).to_csv(OUT / "coin_blocks.csv")


if __name__ == "__main__":
    {"home": run_home, "coins": run_coins}[sys.argv[1]]()
