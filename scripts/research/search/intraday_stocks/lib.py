# ruff: noqa  (exploratory search code)
"""Shared tools of the area `intraday_stocks`: reduced table, members of the day, earnings sessions, cost model, statistics."""
import csv
import datetime as dt
import json
import os
from pathlib import Path

import numpy as np
import pandas as pd

from quantdesk import minute_store as ms
from quantdesk import universes, us_panel

STORE = Path(os.environ["QUANTDESK_STORE"])
SCR = Path("/private/tmp/claude-501/s/458681496549/scratchpad/search/intraday_stocks")
HERE = Path(__file__).resolve().parent
START, CUT = pd.Timestamp("2017-02-01"), pd.Timestamp("2021-12-31")
SLOTS = 20


def members(days):
    """date x label: 1 S&P 500 or Nasdaq-100, 2 S&P 400, 3 S&P 600 (the larger list wins), 0 none."""
    big = universes.interval_mask(pd.concat([universes.intervals("sp500"), universes.intervals("ndx100")]), days)
    f = STORE / "ext/us_panel/price.parquet"
    cal = pd.DatetimeIndex(pd.read_parquet(f, columns=["date"]).index)
    from quantdesk import alpaca_daily
    m = pd.read_parquet(STORE / alpaca_daily.load_config()["universe"] / "membership.parquet", columns=["index", "date", "label", "known_from"])
    nm = us_panel.load_config()["indexes"]
    out = {}
    for code, k in ((2, "sp400"), (3, "sp600")):
        sp = us_panel.member_days(m[m["index"] == nm[k]], cal)[nm[k]]
        rows = [(l, cal[a], cal[b] if b < len(cal) else pd.NaT) for a, b, l in sp[["start", "stop", "label"]].itertuples(index=False)]
        out[code] = universes.interval_mask(pd.DataFrame(rows, columns=["ticker", "start", "end"]), days)
    cols = sorted(set(big) | set(out[2]) | set(out[3]))
    r = pd.DataFrame(0, index=days, columns=cols, dtype="int8")
    for code in (3, 2):
        r = r.mask(out[code].reindex(columns=cols, fill_value=False), code)
    return r.mask(big.reindex(columns=cols, fill_value=False), 1).astype("int8")


def build_key():
    """One small table: which rows of the parts are eligible (member of the day, price, no event), with an earnings flag."""
    base = ["date", "t", "seg", "rawprev", "atr", "dv20", "gapdays"]
    d = pd.concat([pd.read_parquet(p, columns=base).assign(part=p.name, row=lambda x: np.arange(len(x))) for p in sorted((SCR / "parts").glob("*.parquet"))], ignore_index=True)
    d = d[(d.date >= START) & (d.date <= CUT)]
    days = pd.DatetimeIndex(sorted(d.date.unique()))
    m = members(days)
    s = m.stack()
    s = s[s > 0].rename("grp").rename_axis(["date", "t"]).reset_index()
    d = d.merge(s, on=["date", "t"], how="left")
    print("member days without bars", len(s) - d.grp.notna().sum(), "of", len(s))
    ev = ms.read_events(source="alpaca")[["ticker", "date"]].drop_duplicates().rename(columns={"ticker": "t"}).assign(event=True)
    d = d.merge(ev, on=["date", "t"], how="left")
    e = pd.read_parquet(sorted((STORE / "ext/sec_fundamentals/raw/ZipLime__earnings-calendar/data").rglob("*.parquet"))[0],
                        columns=["ticker", "first_tradeable_session", "session"])
    e = e[e.session.isin(["pre_market", "after_close"])]
    e = pd.DataFrame({"t": e.ticker, "date": pd.to_datetime(e.first_tradeable_session)}).dropna().drop_duplicates().assign(earn=True)
    d = d.merge(e, on=["date", "t"], how="left")
    d["ok"] = d.event.isna() & ~d.seg & (d.rawprev >= 5) & (d.gapdays <= 5) & (d.atr > 0)
    d["earn"] = d.earn.notna()
    d["grp"] = d.grp.fillna(0).astype("int8")
    d[["date", "t", "part", "row", "grp", "ok", "earn"]].to_parquet(SCR / "key.parquet")
    print(d.groupby([d.date.dt.year, "grp"]).ok.sum().unstack())


def load(cols, member=True, liquid=True):
    key = pd.read_parquet(SCR / "key.parquet")
    key = key[key.ok & ((key.grp > 0) | (not member))]
    need = list(dict.fromkeys(["date", "t", "rawprev", "atr", "rawatr", "dv20", "av14", "close", "prevc", "R_0935"] + list(cols)))
    out = []
    for p, k in key.groupby("part"):
        x = pd.read_parquet(SCR / "parts" / p, columns=need).iloc[k.row.to_numpy()].reset_index(drop=True)
        x["grp"], x["earn"] = k.grp.to_numpy(), k.earn.to_numpy()
        out.append(x[x.dv20 >= 20e6] if liquid else x)
    d = pd.concat(out, ignore_index=True)
    assert d.date.max() <= CUT
    return d


# ------------------------------------------------------------------------------------ costs
T_COST = {"09:35": 5, "10:00": 30, "12:00": 150, "15:40": 370}


def fit_cost():
    q = pd.DataFrame([json.loads(l) for l in open(STORE / "nl_results/cost_check/full.jsonl")])
    q = q[(q.day <= "2021-12-31") & q.half_bp.notna() & q.time.isin(T_COST)]
    q = q[["symbol", "day", "time", "half_bp"]].assign(date=lambda x: pd.to_datetime(x.day)).drop(columns="day").rename(columns={"symbol": "t"})
    d = load([], member=False, liquid=False)
    d = d[d.date.isin(q.date.unique())]
    q = q.merge(d, on=["date", "t"])
    X = xmat(q, q.time.map(T_COST).to_numpy())
    y = np.log(q.half_bp.clip(lower=.05).to_numpy())
    ok = np.isfinite(X).all(1)
    X, y = X[ok], y[ok]
    b, *_ = np.linalg.lstsq(X, y, rcond=None)
    u = y - X @ b
    smear = float(np.exp(u).mean())
    print("readings", len(y), "R2", round(1 - u.var() / y.var(), 2), "sd", round(u.std(), 2), "smear", round(smear, 2), "coef", np.round(b, 3))
    z = q[ok].assign(fit=np.exp(X @ b) * smear)
    print(z.groupby("time")[["half_bp", "fit"]].agg(["median", "mean"]).round(2))
    print("RV over 3:", z[z.R_0935 > 3].groupby("time")[["half_bp", "fit"]].agg(["median", "mean", "size"]).round(2))
    json.dump({"b": b.tolist(), "smear": smear}, open(SCR / "cost.json", "w"))


def xmat(d, minute):
    lt = np.log(np.clip(np.asarray(minute, float), 5, 370))
    kn = np.log(list(T_COST.values()))
    w = np.stack([np.interp(lt, kn, np.eye(4)[i]) for i in range(4)], 1)
    rv = np.log(d.R_0935.clip(.3, 30).fillna(1)).to_numpy()
    return np.c_[w, np.log(d.dv20) - np.log(1e8), np.log(d.rawprev) - np.log(50), np.log(d.atr / d.prevc) - np.log(.025), rv, rv * w[:, 0]]


def half(d, minute):
    """Mean half-spread in bp for each row at a minute of the day (at least half a cent)."""
    c = json.load(open(SCR / "cost.json"))
    f = np.exp(xmat(d, np.broadcast_to(minute, len(d))) @ np.array(c["b"])) * c["smear"]
    return np.maximum(f, .005 / d.rawprev * 1e4).to_numpy() if hasattr(f, "to_numpy") else np.maximum(f, (.005 / d.rawprev * 1e4).to_numpy())


# ------------------------------------------------------------------------------------ statistics
def cap(x, by, n=SLOTS, ascending=False):
    """At most n rows a day, largest `by` first."""
    return x.sort_values(["date", by, "t"], ascending=[True, ascending, True]).groupby("date", sort=False).head(n)


def days_all():
    f = SCR / "days.csv"
    if not f.exists():
        k = pd.read_parquet(SCR / "key.parquet", columns=["date"])
        pd.Series(sorted(k.date.unique())).to_csv(f, index=False, header=["date"])
    return pd.DatetimeIndex(pd.read_csv(f, parse_dates=["date"]).date)


def ct(x, date):
    """Mean and t with errors clustered by day."""
    x, date = np.asarray(x, float), np.asarray(date)
    ok = np.isfinite(x); x, date = x[ok], date[ok]
    if len(x) < 5: return np.nan, np.nan
    u = pd.Series(x - x.mean()).groupby(date).sum()
    return x.mean(), x.mean() / (np.sqrt((u**2).sum()) / len(x))


def report(idea, var, x, side, pin, pout, k_in, k_out, placebo=None, delay=None, other=None, note="", log=True, slots=SLOTS, show=True, cost=None):
    """x: rows (date, t, ...); side +1/-1; prices in and out; minutes for the cost. placebo: return in bp of random entries (same rows);
    delay: entry price later; other: return in bp of matched other stocks. Book: 1/slots each, flat overnight."""
    r = side * (pout / pin - 1) * 1e4
    ok = np.isfinite(r.to_numpy(float))
    c = (half(x, k_in) + half(x, k_out)) if cost is None else np.asarray(cost, float)
    ok &= np.isfinite(c)                                          # no turnover history yet, no cost estimate: no trade
    x, r, c = x[ok], r[ok], c[ok]
    n = r - c
    days = days_all()
    g, tg = ct(r, x.date); m, tn = ct(n, x.date)
    bk = (n / 1e4).groupby(x.date.to_numpy()).sum().div(slots).reindex(days, fill_value=0)
    b2 = ((r - 2 * c) / 1e4).groupby(x.date.to_numpy()).sum().div(slots).reindex(days, fill_value=0)
    sh = lambda b: b.mean() / b.std() * 252**.5 if b.std() > 0 else np.nan
    o = dict(n_year=round(len(r) / (len(days) / 252)), gross=round(g, 1), t=round(tg, 1), cost=round(float(np.mean(c)), 1), net=round(m, 1), t_net=round(tn, 1),
             net2x=round(float(np.mean(r - 2 * c)), 1), win=round(float((r > 0).mean()), 2), median=round(float(r.median()), 1), ann=round(bk.mean() * 25200, 1), sharpe=round(sh(bk), 2), sharpe2x=round(sh(b2), 2))
    if delay is not None:
        q = side * (pout / delay - 1)[ok] * 1e4
        o["gross_later"] = round(float(q.mean()), 1)
    if placebo is not None:
        p = placebo[ok]
        dm, dtt = ct(r - p, x.date)
        o["placebo"] = round(float(np.nanmean(p)), 1); o["over_placebo_t"] = round(dtt, 1)
    if other is not None:
        p = other[ok]
        dm, dtt = ct(r - p, x.date)
        o["others"] = round(float(np.nanmean(p)), 1); o["over_others_t"] = round(dtt, 1)
    yr = r.groupby(x.date.dt.year.to_numpy()).mean().round(0).astype(int)
    o["gross_by_year"] = "/".join(map(str, yr.reindex(range(2017, 2022)).fillna(0).astype(int)))
    if log:
        write(idea, var, o, note)
    if show:
        print(f"{idea} {var} {note}\n    ", "; ".join(f"{k}={v}" for k, v in o.items()))
    return o, r, n, x


def write(idea, var, o, note=""):
    p = HERE / "trials.csv"; new = not p.exists()
    with open(p, "a", newline="") as f:
        w = csv.writer(f)
        if new: w.writerow(["idea", "variant", "period", "figure", "note", "date"])
        w.writerow([idea, var, "2017-02..2021-12", "; ".join(f"{k}={v}" for k, v in o.items()) if isinstance(o, dict) else o, note, dt.datetime.now().strftime("%Y-%m-%d %H:%M")])


def matched(d, x, ret, seed=5, draws=3):
    """For each row of x the mean of `ret` (a column of d) over other stocks of the same day and liquidity third."""
    r = d.groupby("date").dv20.rank(pct=True)
    d = d.assign(third=np.minimum((r * 3).astype(int), 2))
    m = d.groupby(["date", "third"])[ret].mean()
    xt = d.third.reindex(x.index)
    return pd.Series(m.reindex(pd.MultiIndex.from_arrays([x.date, xt])).to_numpy(), index=x.index)


if __name__ == "__main__":
    build_key(); fit_cost()
