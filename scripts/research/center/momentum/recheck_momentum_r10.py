# ruff: noqa: E501, E731
"""Recomputation of `mo_results_auction_short_later` (momentum-r10) by a second person, own code from the plan.

Taken from the build: only the saved list of eligible share-days (date, share, list, third, signal inputs, results flag; no price of the day).
Prices, matching, like shares, cost, deduction, counting and account are written here.
Run: python recheck_momentum_r10.py later|old|rebuild|hand|compare   (QUANTDESK_STORE set; SCRATCH = folder for the figures, not for git)."""

import hashlib
import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

from quantdesk.store import ticker_to_file

S = Path(os.environ["QUANTDESK_STORE"])
OUT = Path(os.environ["SCRATCH"])
BUILD = S / "nl_results/center/mo_r10"
SPAN = {"old": ("2017-02-01", "2021-12-31"), "later": ("2022-01-03", "2026-12-11")}
DEDUCT = {"exchange": {"NYSE": 0, "Nasdaq": 0}, "bought": {"NYSE": 20, "Nasdaq": 11}, "first": {"NYSE": 19, "Nasdaq": 13}}
EARLY = ["date", "label"]


def ns(v):
    return pd.to_datetime(v).astype("datetime64[ns]")


def frame(window):
    """Saved list -> cases and like shares (only on the days and lists that hold a case)."""
    z = pd.read_parquet(BUILD / f"frame_{window}.parquet")
    z["date"] = ns(z.date)
    signal = (z.g.abs() >= .75) & (z.share > .02)
    z["case"] = (z.g <= -.75) & (z.share > .02) & z.res & ~z.r201.astype(bool)
    z["like"] = ~signal & ~z.res
    keys = z.loc[z.case, ["date", "grp"]].drop_duplicates()
    z = z.merge(keys, on=["date", "grp"])
    return z[z.case | z.like].reset_index(drop=True)


def fingerprint(c):
    t = "\n".join(sorted(c.date.dt.strftime("%Y-%m-%d") + " " + c.label.astype(str)))
    return [len(c), int(c.date.nunique()), hashlib.sha256(t.encode()).hexdigest()[:16]]


def nearest(z, other):
    """For each row of z the line of `other` (date, ticker, cik, before, ...) of the same company number or letters whose raw close of the day before is nearest, within 2%."""
    x = z[["date", "label", "cik", "yc"]].copy()
    x["row"] = np.arange(len(z))
    x["ticker"] = x.label.str.split("@").str[0]
    by_letters = x.drop(columns="cik").merge(other.drop(columns="cik"), on=["date", "ticker"])
    have = x.dropna(subset=["cik"])
    by_number = have.drop(columns="ticker").merge(other.dropna(subset=["cik"]), on=["date", "cik"])
    c = pd.concat([by_letters, by_number], ignore_index=True)
    c["off"] = (c.before / c.yc - 1).abs()
    c = c[c.off <= .02].sort_values(["row", "off", "ticker"]).drop_duplicates("row").set_index("row")
    return c.reindex(range(len(z)))


def bought(z, a, b):
    names = None
    t = pd.read_parquet(S / "ext/sharadar/clean/tickers.parquet", columns=["table", "ticker", "exchange", "secfilings"])
    t = t[t.table == "stocks"].drop_duplicates("ticker").set_index("ticker")
    cik = t.secfilings.str.extract(r"CIK=(\d+)")[0].str.zfill(10)
    letters = set(z.label.str.split("@").str[0])
    short = pd.Series(t.index.str.replace(".", "-", regex=False), index=t.index)
    names = sorted(set(short.index[short.isin(letters)]) | set(cik.index[cik.isin(set(z.cik.dropna()))]))
    d = pq.read_table(S / "ext/sharadar/clean/stocks.parquet", columns=["ticker", "date", "open", "close", "closeunadj"],
                      filters=[("date", ">=", pd.Timestamp(a) - pd.Timedelta(days=12)), ("date", "<=", pd.Timestamp(b)), ("ticker", "in", names)]).to_pandas()
    d["date"] = ns(d.date)
    d["ticker"] = d.ticker.astype(str)
    d = d.sort_values(["ticker", "date"])
    d["before"] = d.groupby("ticker").closeunadj.shift(1)
    d["px"] = d.open * d.closeunadj / d.close
    d["cik"] = d.ticker.map(cik)
    d["exch"] = d.ticker.map(t.exchange).map({"NYSE": "NYSE", "NASDAQ": "Nasdaq"})
    d["ticker"] = d.ticker.str.replace(".", "-", regex=False)
    return d[["date", "ticker", "cik", "before", "px", "exch"]]


def nasdaq_crosses(a, b):
    k = pd.read_parquet(S / "ext/databento/crosses.parquet")
    k["date"] = ns(k.date)
    k = k[(k.date >= pd.Timestamp(a) - pd.Timedelta(days=12)) & (k.date <= pd.Timestamp(b)) & k.official].drop_duplicates(["ticker", "date"]).sort_values(["ticker", "date"])
    k["before"] = k.groupby("ticker").close_cross.shift(1)
    k["cik"] = None
    return k[["date", "ticker", "cik", "before", "open_cross", "close_cross"]]


def auctions_2017_2021():
    """Raw official prints: opening = largest `O`, else `Q`; closing = largest `6`, else `M`."""
    p = pd.concat([pd.read_parquet(f, columns=["label", "date", "side", "p", "s", "c"]) for f in sorted((S / "ext/alpaca_auctions/raw").glob("*.parquet"))], ignore_index=True)
    p["date"] = ns(p.date)
    out = []
    for side, first, second, name in (("o", "O", "Q", "open_cross"), ("c", "6", "M", "close_cross")):
        q = p[(p.side == side) & p.c.isin([first, second]) & (p.p > 0)].assign(rank=lambda v, top=first: (v.c == top).astype(int))
        q = q.sort_values(["rank", "s"], ascending=False, kind="stable").drop_duplicates(["label", "date"])
        out.append(q.set_index(["label", "date"]).p.rename(name))
    return pd.concat(out, axis=1).reset_index()


def first_bars(need, years):
    """Open of the first minute bar of the regular session, for the (label, date) asked for."""
    out = []
    for label, w in need.groupby("label"):
        for y in sorted(set(w.date.dt.year) & set(years)):
            f = S / "ext/alpaca_minutes/bars" / ticker_to_file(label) / f"{y}.parquet"
            if not f.exists():
                continue
            d = pq.read_table(f, columns=["ts", "open"]).to_pandas()
            m = d.ts.dt.hour * 60 + d.ts.dt.minute
            d = d[(m >= 570) & (m < 960)].sort_values("ts")
            d = d.assign(date=ns(d.ts.dt.normalize())).drop_duplicates("date")
            d = d[d.date.isin(set(w.date))]
            out.append(pd.DataFrame({"label": label, "date": d.date, "first": d.open}))
    return pd.concat(out, ignore_index=True) if out else pd.DataFrame({"label": [], "date": ns([]), "first": []})


def daily_close(z, b):
    """Raw close of the panel; `later`: the next one within 20 sessions where the day has none."""
    names = sorted(z.label.unique())
    p = pq.read_table(S / "ext/us_panel/price.parquet", columns=["date", *names]).to_pandas()
    p = p.set_index("date") if "date" in p.columns else p
    p.index = ns(p.index)
    p = p[p.index <= pd.Timestamp(b)].sort_index().astype(float)
    r, c = p.index.get_indexer(z.date), p.columns.get_indexer(z.label)
    assert (r >= 0).all() and (c >= 0).all()
    return p.to_numpy()[r, c], p.bfill(limit=19).shift(-1).to_numpy()[r, c]


def priced(window):
    a, b = SPAN[window]
    z = frame(window)
    sh = nearest(z, bought(z, a, b))
    z["bought_px"], z["exch"] = sh.px.to_numpy(), sh.exch.to_numpy()
    if window == "later":
        cr = nearest(z, nasdaq_crosses(a, b))
        z["off_o"], z["off_c"] = cr.open_cross.to_numpy(float), cr.close_cross.to_numpy(float)
    else:
        o = auctions_2017_2021()
        z = z.merge(o, on=["label", "date"], how="left").rename(columns={"open_cross": "off_o", "close_cross": "off_c"})
    need = z[~(z.off_o > 0) & ~(z.bought_px > 0)][["label", "date"]]
    z = z.merge(first_bars(need, range(int(a[:4]), int(b[:4]) + 1)), on=["label", "date"], how="left")
    z["source"] = np.select([z.off_o > 0, z.bought_px > 0, z["first"] > 0], ["exchange", "bought", "first"], "none")
    z["opening"] = np.select([z.off_o > 0, z.bought_px > 0, z["first"] > 0], [z.off_o, z.bought_px, z["first"]], np.nan)
    close, nxt = daily_close(z, b)
    z["panel_close"] = close
    z["closing"] = np.where(z.off_c > 0, z.off_c, np.where(np.isfinite(close), close, nxt))
    z["exchange"] = z.exch.where(z.exch.isin(["NYSE", "Nasdaq"]), "NYSE")
    return z


def short_gain_bp(opening, closing):
    """Sold at the opening, bought back at the closing: a falling share gives a gain."""
    return (opening - closing) / opening * 1e4


def cost_bp(place_dollars, usual):
    return np.maximum(7.0, 1.0 + 50.0 * np.sqrt(100.0 * place_dollars / usual))


def table(z):
    """Cases with a price and like shares: gain, mean of like shares (at least five of the third, else the whole list), cost, deduction."""
    z = z.assign(gain=short_gain_bp(z.opening, z.closing))
    like = z[z.like & z.gain.notna()]
    third = like.groupby(["date", "grp", "third"]).gain.agg(["mean", "size"])
    whole = like.groupby(["date", "grp"]).gain.mean()
    c = z[z.case].copy()
    q = third.reindex(pd.MultiIndex.from_frame(c[["date", "grp", "third"]]))
    w = whole.reindex(pd.MultiIndex.from_frame(c[["date", "grp"]]))
    enough = q["size"].to_numpy() >= 5
    c["like_mean"] = np.where(enough, q["mean"].to_numpy(), w.to_numpy())
    c["whole_list"] = ~enough
    c["n_day"] = c.groupby("date").label.transform("size")
    c["cost"] = cost_bp(2500.0, c.usual)
    c["deduct"] = [DEDUCT[s][e] if s != "none" else np.nan for s, e in zip(c.source, c.exchange, strict=True)]
    return c


def two_ways(c, col):
    q = c[["date", col]].dropna()
    n, days = len(q), q.date.nunique()
    m = q[col].mean()
    s = (q[col] - m).groupby(q.date).sum()
    se1 = float(np.sqrt((s**2).sum() * days / (days - 1)) / n)
    d = q.groupby("date")[col].mean()
    return {"cases": [round(float(m), 2), round(se1, 2)], "days": [round(float(d.mean()), 2), round(float(d.std(ddof=1) / np.sqrt(days)), 2)], "n": int(n), "d": int(days)}


def sessions(a, b):
    d = ns(pd.read_parquet(S / "ext/alpaca_minutes/sessions.parquet").date)
    return pd.DatetimeIndex(d[(d >= a) & (d <= b)])


def tbill(days):
    r = pd.read_csv(S / "meta/rates.csv", parse_dates=["date"]).set_index("date").dtb3.dropna() / 100
    r.index = ns(r.index)
    return r.reindex(r.index.union(days)).ffill().shift(1).reindex(days) / 252


def summary(r, rf, years=True):
    eq = (1 + r).cumprod()
    dd = eq / np.maximum(eq.cummax(), 1.0) - 1
    o = {"a_year": round(float(eq.iloc[-1] ** (252 / len(r)) - 1) * 100, 2), "largest_loss": round(float(dd.min()) * 100, 2),
         "ratio_strict": round(float((r - rf).mean() / (r - rf).std() * np.sqrt(252)), 3), "ratio_other": round(float(r.mean() / r.std() * np.sqrt(252)), 3),
         "end": round(float(eq.iloc[-1]), 4), "worst_day": round(float(r.min()) * 100, 2)}
    if years:
        o["years"] = {int(k): round(float((1 + v).prod() - 1) * 100, 2) for k, v in r.groupby(r.index.year)}
    return o


def account(c, days, times=1.0, compounding_cost=False):
    q = c.dropna(subset=["gain"]).copy()
    q["places"] = np.maximum(10, q.n_day)
    if not compounding_cost:
        q["net"] = (q.gain - times * q.cost - q.deduct) / 1e4 / q.places
        return q.groupby("date").net.sum().reindex(days, fill_value=0.0)
    value, out, by = 25000.0, pd.Series(0.0, index=days), dict(tuple(q.groupby("date")))
    for d in days:
        if d in by:
            w = by[d]
            k = cost_bp(value / w.places, w.usual)
            out[d] = float(((w.gain - times * k - w.deduct) / 1e4 / w.places).sum())
            value *= 1 + out[d]
    return out


def spy(account_returns, days, rf):
    p = pd.read_parquet(S / "daily/SPY.parquet").close
    p.index = ns(p.index)
    r = p.sort_index().pct_change().reindex(days)
    assert r.notna().all()
    x, y = r - rf, account_returns - rf
    beta = float(np.cov(y, x)[0, 1] / x.var())
    o = summary(r, rf)
    o.update(beta_of_account=round(beta, 4), gain_beyond_beta_a_year=round(float(y.mean() - beta * x.mean()) * 252 * 100, 2))
    return o


def figures(window):
    a, b = SPAN[window]
    z = priced(window)
    c = table(z)
    days = sessions(a, b)
    rf = tbill(days)
    res = {"fingerprint": fingerprint(z[z.case]), "no_price": int(c.gain.isna().sum()), "no_like": int(c.like_mean.isna().sum()), "whole_list": int(c.whole_list.sum()),
           "sources": {f"{s}/{e}": int(n) for (s, e), n in c.groupby(["source", "exchange"]).size().items()},
           "like_sources": {s: int(n) for s, n in z[z.like].source.value_counts().items()}, "mean_deduct": round(float(c.deduct.mean()), 2), "mean_cost": round(float(c.cost.mean()), 2)}
    c["lead"] = c.gain - c.like_mean - c.cost - c.deduct
    c["lead_gross"] = c.gain - c.like_mean
    c["lead_twice"] = c.gain - c.like_mean - 2 * c.cost - c.deduct
    for n in ("lead", "lead_gross", "lead_twice"):
        res[n] = two_ways(c, n)
    res["lead_by_year"] = {int(y): two_ways(w, "lead") for y, w in c.groupby(c.date.dt.year)}
    res["lead_by_exchange"] = {e: two_ways(w, "lead") for e, w in c.groupby("exchange")}
    r = account(c, days)
    res["account"] = summary(r, rf)
    res["account_twice"] = summary(account(c, days, times=2), rf)
    res["account_cost_on_running_value"] = summary(account(c, days, compounding_cost=True), rf, years=False)
    res["spy"] = spy(r, days, rf)
    m, se = zip(res["lead"]["cases"], res["lead"]["days"], strict=True)
    res["word"] = "AGAINST" if (all(v <= 0 for v in m) or res["account"]["end"] <= 1) else "CONFIRMED" if all(v > 1.645 * s for v, s in zip(m, se, strict=True)) else "NOT SHOWN"
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"figures_{window}.json").write_text(json.dumps(res, indent=1))
    c.to_parquet(OUT / f"cases_{window}.parquet", index=False)
    r.rename("net").to_frame().to_parquet(OUT / f"daily_{window}.parquet")
    print(json.dumps(res, indent=1))


# ------------------------------------------------------------------ attack (a): sign and order
def made_up():
    """Invented prices: a share that falls after the opening gives a short seller a gain, one that rises a loss; lead and account keep the sign."""
    assert short_gain_bp(100.0, 90.0) == 1000.0 and short_gain_bp(100.0, 110.0) == -1000.0
    d = pd.Timestamp("2022-03-01")
    base = dict(date=d, grp=1, third=1, usual=1e8, exchange="NYSE", source="exchange")
    rows = [dict(base, label="CASE", case=True, like=False, opening=50.0, closing=49.0)]
    rows += [dict(base, label=f"L{i}", case=False, like=True, opening=20.0, closing=20.0) for i in range(5)]
    c = table(pd.DataFrame(rows))
    assert abs(c.gain.iloc[0] - 200) < 1e-9 and abs((c.gain - c.like_mean).iloc[0] - 200) < 1e-9 and c.cost.iloc[0] == 7.0
    r = account(c, pd.DatetimeIndex([d]))
    assert abs(r.iloc[0] - (200 - 7) / 1e4 / 10) < 1e-12
    print("made-up data: falling share = gain, lead and account keep the sign: passed")


def minute(label, years):
    d = [pq.read_table(f, columns=["ts", "open", "high", "low", "close", "volume"]).to_pandas() for y in years
         if (f := S / "ext/alpaca_minutes/bars" / ticker_to_file(label) / f"{y}.parquet").exists()]
    d = pd.concat(d).sort_values("ts")
    d["date"], d["m"] = ns(d.ts.dt.normalize()), d.ts.dt.hour * 60 + d.ts.dt.minute
    return d


def raw_daily(label, kind):
    d = pd.read_parquet(S / f"ext/alpaca_daily/bars/{kind}" / f"{ticker_to_file(label)}.parquet")
    d.index = ns(d.ts)
    return d


def hand(n=20):
    made_up()
    c = pd.read_parquet(OUT / "cases_later.parquet").sample(n, random_state=2718).sort_values("date")
    rows = []
    for q in c.itertuples():
        m = minute(q.label, [q.date.year])
        m = m[(m.date == q.date) & (m.m >= 570) & (m.m < 960)]
        rows.append(dict(label=q.label, date=q.date.date(), source=q.source, opening=round(q.opening, 3), first_bar_at=int(m.m.iloc[0]), first_bar=round(m.open.iloc[0], 3),
                         closing=round(q.closing, 3), last_bar_at=int(m.m.iloc[-1]), last_bar=round(m.close.iloc[-1], 3), raw_daily=round(raw_daily(q.label, "raw").close[q.date], 3),
                         gain_bp=round(q.gain, 1), by_hand_bars=round((m.open.iloc[0] - m.close.iloc[-1]) / m.open.iloc[0] * 1e4, 1)))
    t = pd.DataFrame(rows)
    pd.set_option("display.width", 250)
    print(t.to_string(index=False))
    print("same sign as first bar to last bar:", int((np.sign(t.gain_bp) == np.sign(t.by_hand_bars)).sum()), "of", n, "| median size of the gap, bp:", round(float((t.gain_bp - t.by_hand_bars).abs().median()), 1),
          "| opening/first bar off, median bp:", round(float(((t.opening / t.first_bar - 1).abs() * 1e4).median()), 1), "| closing/raw daily off, max bp:", round(float(((t.closing / t.raw_daily - 1).abs() * 1e4).max()), 1))


# ------------------------------------------------------------------ the list, rebuilt from the raw files for drawn share-days
def rebuild(n=200):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "search/intraday_stocks"))
    import lib

    z = frame("later")
    draw = pd.concat([z[z.case].sample(n, random_state=31122026), z[z.like].sample(n, random_state=11)]).reset_index(drop=True)
    days = sessions("2021-01-04", "2026-12-11")
    pos = pd.Series(range(len(days)), index=days)
    member = lib.members(days)
    act = pd.read_parquet(S / "ext/alpaca_daily/corporate_actions.parquet", columns=["type", "symbol", "source_symbol", "ex_date", "rate", "special"])
    act["symbol"] = act.symbol.where(act.symbol.notna() & (act.symbol != ""), act.source_symbol)
    act["ex_date"] = act.ex_date.astype(str).str[:10]
    ev = pd.read_parquet(S / "ext/alpaca_minutes/events.parquet", columns=["ticker", "date"])
    ev = set(zip(ev.ticker, ns(ev.date), strict=True))
    raw = S / "ext/sec_fundamentals/raw"
    cal = pd.read_parquet(sorted((raw / "ZipLime__earnings-calendar/data").rglob("*.parquet"))[0], columns=["cik", "ticker", "form", "session", "first_tradeable_session", "announced_at"])
    cal["day"] = ns(cal.first_tradeable_session)
    cal["cik"] = cal.cik.astype(str).str.zfill(10)
    cal["at"] = ns(pd.to_datetime(cal.announced_at, utc=True).dt.tz_convert("America/New_York").dt.tz_localize(None))
    cal = cal[cal.session.isin(["pre_market", "after_close"]) & ~cal.form.astype(str).str.endswith("/A") & ~(cal["at"] > cal.day + pd.Timedelta("09:27:00"))]
    k = pd.concat([pd.read_parquet(p, columns=["cik", "item_code", "is_amendment", "accepted_at"], filters=[("item_code", "==", "2.02")]) for p in sorted((raw / "ZipLime__sec-8k-events/data/items").glob("*.parquet"))])
    k = k[~k.is_amendment.astype(bool)]
    k["at"] = ns(pd.to_datetime(k.accepted_at, utc=True).dt.tz_convert("America/New_York").dt.tz_localize(None))
    k["cik"] = k.cik.astype(str).str.zfill(10)
    lines = bought(draw, "2022-01-03", "2026-12-11")
    number = lines.drop_duplicates("ticker").set_index("ticker").cik           # the bought data's own company number of the line matched by price
    own_cik = nearest(draw, lines).ticker.map(number).to_numpy()
    rows = []
    for i, q in enumerate(draw.itertuples()):
        t, j, sym = q.date, pos[q.date], q.label.split("@")[0]
        m = minute(q.label, [t.year - 1, t.year])
        today = m[(m.date == t) & (m.m + 1 <= 567)]
        usd = m[(m.m >= 570) & (m.m < 970)]
        usd = (usd.volume * (usd.open + usd.high + usd.low + usd.close) / 4).groupby(usd.date).sum().reindex(days[j - 20:j])
        usual = usd.median() if usd.notna().sum() >= 14 else np.nan
        before = (today.volume * (today.open + today.high + today.low + today.close) / 4).sum()
        r, a = raw_daily(q.label, "raw"), raw_daily(q.label, "adj")
        yc = r.close.get(days[j - 1], np.nan)
        close = a.close.reindex(days[j - 62:j])
        sig = (close / close.shift() - 1).iloc[-60:]
        sig = sig.std() if sig.notna().sum() >= 42 else np.nan
        gap = today.close.iloc[-1] / yc - 1 if len(today) else np.nan
        low = a.low.get(days[j - 1], np.nan) / a.close.get(days[j - 2], np.nan) - 1
        e = act[(act.ex_date == str(t.date())) & (act.symbol == sym)]
        special = e.special.astype(str).str.lower().eq("true")
        cash = e.type == "cash_dividends"
        own = e.type.str.contains("split|spin|stock_dividend|rights", case=False)
        out_day = bool(own.any() or (cash & special).any() or (q.label, t) in ev or e[cash & ~special].rate.sum() > .001 * yc)
        start, end = days[j - 1] + pd.Timedelta("16:00:00"), t + pd.Timedelta("09:20:00")
        filed = k[(k["at"] >= start) & (k["at"] <= end)]
        announced = cal[cal.day == t]
        mine = bool(((announced.ticker == sym) | (announced.cik == own_cik[i])).any() or (filed.cik == own_cik[i]).any())
        theirs = bool((announced.cik == q.cik).any() or (filed.cik == q.cik).any())
        g = gap / sig
        rows.append(dict(case=bool(q.case), member=int(member[q.label].get(t, 0)) if q.label in member else 0, grp=q.grp, yc=yc, yc_saved=q.yc, usual=usual, usual_saved=q.usual, g=g, g_saved=q.g,
                         share=before / usual, share_saved=q.share, r201=bool(low <= -.10 + 1e-9), r201_saved=bool(q.r201), out_day=out_day, res_mine=mine, res_by_saved_number=theirs))
    x = pd.DataFrame(rows)
    x.to_parquet(OUT / "rebuild.parquet", index=False)
    for name, w in (("cases", x[x.case]), ("like shares", x[~x.case])):
        ok = (w.member == w.grp) & (w.yc >= 5) & (w.usual >= 5e6) & ~w.out_day
        same = lambda u, v, tol: int((((u - v).abs() <= tol * v.abs().clip(lower=1e-9)) | (u.isna() & v.isna())).sum())
        print(f"{name}: drawn {len(w)} | eligible from raw {int(ok.sum())} (list differs {int((w.member != w.grp).sum())}, out-day {int(w.out_day.sum())}) | last close equal {same(w.yc, w.yc_saved, 1e-4)}, usual day within 0.1% {same(w.usual, w.usual_saved, 1e-3)}, gap in swings within 2% {same(w.g, w.g_saved, .02)}, volume share within 1% {same(w.share, w.share_saved, .01)}")
        signal = (w.g.abs() >= .75) & (w.share > .02)
        if name == "cases":
            print(f"   signal down from raw {int(((w.g <= -.75) & (w.share > .02)).sum())}, Rule 201 the day before {int(w.r201.sum())}, results found by own identity {int(w.res_mine.sum())}, by the saved number {int(w.res_by_saved_number.sum())}, by either {int((w.res_mine | w.res_by_saved_number).sum())}")
        else:
            print(f"   carrying a signal from raw {int(signal.sum())}, results found by own identity {int(w.res_mine.sum())}, by the saved number {int(w.res_by_saved_number.sum())}")


if __name__ == "__main__":
    {"later": lambda: figures("later"), "old": lambda: figures("old"), "hand": hand, "rebuild": rebuild}[sys.argv[1]]()
