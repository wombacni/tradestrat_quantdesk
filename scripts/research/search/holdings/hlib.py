# ruff: noqa: E501
"""Shared code of the `holdings` search area: the stock panel cut at the end of development, 13F books as they were
public on a day, quarterly books of stocks, comparisons, trials log.

Timing. ``t`` is the signal session: filings public up to the end of day t (New York) are used, orders are filled at the
close of session t+1, the first return earned is that of t+2. Everything is cut at 2021-12-31 before any figure is computed."""
from __future__ import annotations

import csv
import datetime as dt
import functools
import os
import sys
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "2")
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3]))
from quantdesk import us_panel  # noqa: E402

CUT = pd.Timestamp("2021-12-31")                       # locked from 2022-01-03
STORE = Path(os.environ["QUANTDESK_STORE"])
OUT = Path("/private/tmp/claude-501/s/458681496549/scratchpad/search/holdings")
TRIALS = HERE / "trials.csv"
LISTS = {"r1000": "Russell 1000", "r2000": "Russell 2000", "sp400": "S&P MidCap 400", "sp600": "S&P SmallCap 600"}
FUNDS = ["SPY", "IWM"]


# ------------------------------------------------------------------------------------ stocks
@functools.lru_cache(None)
def stocks() -> dict:
    """Panel with dead names 2016-01-04 to 2021-12-31: returns with delisting payment, eligibility, size group."""
    p = us_panel.load(list(LISTS), start="2016-01-04", end=str(CUT.date()), lookback=0, extra=FUNDS, verify=False)
    assert p.close.index[-1] <= CUT
    names = [c for c in p.close.columns if c not in FUNDS]
    days = p.close.index
    close = p.close[names]
    r = close.ffill(limit=5).pct_change(fill_method=None).to_numpy().copy()
    v = close.notna().to_numpy()
    last = len(v) - 1 - v[::-1].argmax(axis=0)
    pay = pd.Series(p.delisting("by_reason_v1")).reindex(names).to_numpy(float)
    for j in np.flatnonzero(last + 1 < len(days)):
        r[last[j] + 1:, j] = np.nan
        r[last[j] + 1, j] = pay[j] if np.isfinite(pay[j]) else 0.0
    dv = p.dollar_volume[names].rolling(60, min_periods=20).median().to_numpy()
    big = us_panel.load("r1000", start="2016-01-04", end=str(CUT.date()), lookback=0, verify=False).member
    big = big.reindex(columns=names, fill_value=False).to_numpy()
    price = p.price[names].to_numpy()
    member, suspect = p.member[names].to_numpy(), p.suspect[names].to_numpy()
    fr = p.close[FUNDS].pct_change(fill_method=None)
    x = pd.read_csv(STORE / "meta/rates.csv")
    rf = x.set_index(pd.to_datetime(x[x.columns[0]])).iloc[:, 1].astype(float)
    rf = (rf.reindex(days, method="ffill") / 100 / 252).fillna(0).to_numpy()
    return dict(days=days, names=np.array(names), r=r, last=last, dv=dv, big=big & member, member=member, price=price,
                suspect=suspect, funds=fr, rf=rf, close=close.to_numpy())


@functools.lru_cache(None)
def lists() -> pd.DataFrame:
    m = pd.read_parquet(STORE / "ext/us_smid_universe/clean/membership.parquet",
                        columns=["index", "date", "cik", "cusip", "label", "sector"])
    return m[pd.to_datetime(m["date"]) <= CUT]


@functools.lru_cache(None)
def link() -> pd.DataFrame:
    """13F security code -> column of the panel. By the CUSIP of the index lists, else company number and symbol, else
    company number alone where the company has one line in the panel. An identity key only."""
    names = pd.Index(stocks()["names"])
    c = pd.read_parquet(OUT / "cusips.parquet")
    a = pd.read_parquet(OUT / "sec_map.parquet")
    m = lists().dropna(subset=["label"])
    m = m[m["label"].isin(names)]
    k = m.dropna(subset=["cusip"]).drop_duplicates(["cusip", "label"], keep="last").drop_duplicates("cusip", keep="last")
    one = c.merge(k[["cusip", "label"]], on="cusip")[["sec", "label"]].assign(how="cusip")
    sym = pd.read_csv(STORE / "ext/us_smid_universe/clean/symbols.csv", dtype=str, keep_default_na=False).set_index("label")["symbol"]
    w = m.dropna(subset=["cik"]).drop_duplicates(["cik", "label"])[["cik", "label"]]
    w = w.assign(cik=pd.to_numeric(w["cik"]), sym=w["label"].map(sym).fillna(w["label"]).str.replace(r"\W", "", regex=True))
    a = a[~a["sec"].isin(one["sec"])].assign(cik=pd.to_numeric(a["cik"], errors="coerce"),
                                             sym=a["ticker"].str.replace(r"\W", "", regex=True))
    two = a.merge(w, on=["cik", "sym"]).drop_duplicates("sec")[["sec", "label"]].assign(how="symbol")
    # labels still without a code: the symbol alone, if both were in use in the same quarters; then a lone company number
    have = set(one["label"]) | set(two["label"])
    span = m[~m["label"].isin(have)].assign(d=lambda x: pd.to_datetime(x["date"])).groupby("label")["d"].agg(["min", "max"]).reset_index()
    span["sym"] = span["label"].map(sym).fillna(span["label"]).str.replace(r"\W", "", regex=True)
    b = a.rename(columns={"min": "x0", "max": "x1"}).merge(span, on="sym")
    b["both"] = (np.minimum(b["x1"], b["max"]) - np.maximum(b["x0"], b["min"])).dt.days
    b = b[(b["both"] >= 0) & (b["size"] >= 20)].sort_values("both").drop_duplicates("label", keep="last").drop_duplicates("sec")
    three = b[["sec", "label"]].assign(how="symbol only")
    z = pd.concat([one, two, three])
    z["col"] = names.get_indexer(z["label"])
    return z.drop_duplicates("sec")


# ------------------------------------------------------------------------------------ 13F
def quarter_of(day: pd.Timestamp) -> pd.Timestamp:
    """Latest quarter end whose filing deadline (45 days, 48 with weekend and holiday) has passed."""
    e = day + pd.Timedelta(days=1) - pd.offsets.QuarterEnd(1)
    return e if (day - e).days >= 48 else e - pd.offsets.QuarterEnd(1)


@functools.lru_cache(2)
def raw_quarter(per: pd.Timestamp) -> pd.DataFrame:
    return pd.concat([pd.read_parquet(f) for f in sorted((OUT / "q13" / f"{per:%Y%m%d}").glob("*.parquet"))], ignore_index=True)


def book(per: pd.Timestamp, day: pd.Timestamp) -> pd.DataFrame:
    """Every manager's long positions of quarter ``per`` as public at the end of ``day``: mgr, sec, shares, value, flag."""
    d = raw_quarter(per)
    d = d[d["day"] <= (day - pd.Timestamp("1970-01-01")).days]
    d = d.sort_values(["mgr", "sec", "rev", "day"], kind="stable").drop_duplicates(["mgr", "sec"], keep="last")
    return d[d["up"] & (d["shares"] > 0)][["mgr", "sec", "shares", "value", "flag"]].reset_index(drop=True)


@functools.lru_cache(None)
def _companies() -> tuple:
    names = pd.Index(stocks()["names"])
    m = lists().dropna(subset=["cik", "label"])
    m = m[m["label"].isin(names)]
    a = pd.read_parquet(OUT / "sec_map.parquet")
    a = a.assign(cik=pd.to_numeric(a["cik"], errors="coerce")).dropna(subset=["cik"])
    return m.assign(col=names.get_indexer(m["label"]), cik=pd.to_numeric(m["cik"]), date=pd.to_datetime(m["date"])), a.sort_values("size").drop_duplicates("sec", keep="last").set_index("sec")["cik"]


def columns(b: pd.DataFrame, t: int) -> pd.Series:
    """Security code -> panel column for one book. A member that no holder matches gets the most held line of its own
    company (CUSIP changed, symbol changed), unless that line belongs to another member of the same day."""
    z = link()
    col = pd.Series(z["col"].to_numpy(), z["sec"].to_numpy())
    n = b["sec"].value_counts()
    member = stocks()["member"][t]
    hit = np.zeros(len(member))
    c = col.reindex(n.index)
    np.add.at(hit, c.dropna().astype(int).to_numpy(), n[c.notna()].to_numpy())
    m, cik = _companies()
    day = stocks()["days"][t]
    m = m[(m["date"] <= day) & (m["date"] >= day - pd.Timedelta(days=200))].drop_duplicates("col", keep="last").set_index("col")["cik"]
    lost = [j for j in np.flatnonzero(member & (hit < 10)) if j in m.index]
    k = cik.reindex(n.index)
    extra = {}
    for j in lost:
        for sec in n.index[(k == m[j]).to_numpy()][:3]:
            o = col.get(sec, -1)
            if n[sec] >= 10 and (o < 0 or not member[int(o)]) and sec not in extra:
                extra[sec] = j
                break
    if extra:
        col = pd.concat([col[~col.index.isin(extra)], pd.Series(extra)])
    return col


# ------------------------------------------------------------------------------------ dates
def signal_rows(rule: str = "deadline", first: str = "2016-02-01") -> list[int]:
    """Session index of the quarterly signals. ``deadline``: first session at least 48 days after the quarter end."""
    days = stocks()["days"]
    out = []
    for q in pd.date_range("2015-12-31", "2021-09-30", freq="QE"):
        lag = {"deadline": 48, "late": 60, "later": 75}[rule]
        i = int(days.searchsorted(q + pd.Timedelta(days=lag)))
        if days[i] >= pd.Timestamp(first) and i + 2 < len(days):
            out.append(i)
    return out


def eligible(t: int, dollars: float = 5e6, price: float = 5.0) -> np.ndarray:
    s = stocks()
    return (s["member"][t] & (s["price"][t] >= price) & (s["dv"][t] >= dollars) & np.isfinite(s["close"][t])
            & ~s["suspect"][t] & np.isfinite(s["close"][t + 1]))


# ------------------------------------------------------------------------------------ books
def cost_bp(t: int) -> np.ndarray:
    v = np.nan_to_num(stocks()["dv"][t])
    return np.where(v >= 1e8, 5.0, np.where(v >= 1.5e7, 15.0, 20.0)) * 1e-4


def run(rows: list[int], weights: list[np.ndarray], double: float = 1.0) -> dict:
    """Drifting book, traded at the close of rows+1; missing weight in T-bills."""
    s = stocks()
    n, r, rf, last = len(s["days"]), s["r"], s["rf"], s["last"]
    net, old, turn, held = np.full(n, np.nan), np.zeros(r.shape[1]), [], []
    for i, (t, w) in enumerate(zip(rows, weights, strict=True)):
        a, b = t + 1, (rows[i + 1] + 1 if i + 1 < len(rows) else n - 1)
        move = np.abs(w - old)
        c = double * float((move * cost_bp(t)).sum())
        turn.append(move.sum() / 2)
        held.append((w > 0).sum())
        cols = np.flatnonzero(w)
        g = np.cumprod(1 + np.nan_to_num(r[a + 1:b + 1, cols]), axis=0)
        level = g @ w[cols] + (1 - w.sum()) * np.cumprod(1 + rf[a + 1:b + 1])
        step = level / np.r_[1.0, level[:-1]] - 1
        step[0] = (1 + step[0]) * (1 - c) - 1
        net[a + 1:b + 1] = step
        old = np.zeros(r.shape[1])
        old[cols] = w[cols] * g[-1] / level[-1] * (last[cols] >= b)
    f = rows[0] + 2
    yrs = (n - f) / 252
    return {"r": pd.Series(net[f:], index=s["days"][f:]), "turn": sum(turn[1:]) / yrs, "names": float(np.mean(held)), "w": weights}


def equal(mask: np.ndarray) -> np.ndarray:
    return mask / max(mask.sum(), 1)


def group_match(rows: list[int], weights: list[np.ndarray], elig: list[np.ndarray]) -> list[np.ndarray]:
    """Equal weight of the eligible stocks of each size group (fifths of dollar volume), groups weighted as in the book."""
    out = []
    for t, w, e in zip(rows, weights, elig, strict=True):
        v = np.where(e, stocks()["dv"][t], np.nan)
        b = np.floor(pd.Series(v).rank(pct=True).to_numpy() * 4.9999)
        o = np.zeros(len(w))
        for k in range(5):
            o += equal((b == k).astype(float)) * w[b == k].sum()
        out.append(o * w.sum() / max(o.sum(), 1e-12))
    return out


# ------------------------------------------------------------------------------------ statistics
def monthly(r: pd.Series) -> pd.Series:
    return (1 + r).groupby(r.index.to_period("M")).prod() - 1


def tstat(x, lags: int = 3) -> float:
    x = np.asarray(x, float)
    e = x - x.mean()
    s = e @ e / len(x)
    for k in range(1, lags + 1):
        s += 2 * (1 - k / (lags + 1)) * (e[k:] @ e[:-k]) / len(x)
    return float(x.mean() / np.sqrt(s / len(x)))


def cagr(r: pd.Series) -> float:
    return float((1 + r).prod() ** (252 / len(r)) - 1)


def loss(r: pd.Series) -> float:
    v = np.r_[1.0, (1 + r).cumprod()]
    return float((v / np.maximum.accumulate(v) - 1).min())


def versus(r: pd.Series, b: pd.Series) -> dict:
    s = stocks()
    f = monthly(pd.Series(s["rf"], s["days"]).reindex(r.index))
    x, y = monthly(r), monthly(b.reindex(r.index))
    d = x - y
    ex, ey = (x - f).to_numpy(), (y - f).to_numpy()
    beta = np.cov(ex, ey)[0, 1] / ey.var(ddof=1)
    a = ex - beta * ey
    return {"ex": d.mean() * 12, "t": tstat(d), "beta": beta, "alpha": a.mean() * 12, "at": tstat(a), "d": d}


def log(idea: str, variant: str, period: str, figure: str) -> None:
    new = not TRIALS.exists()
    with TRIALS.open("a", newline="") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["idea", "variant", "period", "figure", "date"])
        w.writerow([idea, variant, period, figure, dt.date.today().isoformat()])


def screen(idea: str, variant: str, rows: list[int], weights: list[np.ndarray], elig: list[np.ndarray], save: bool = True) -> dict:
    """One line: the book net, against the equal weight of all eligible stocks, its size-group match, SPY."""
    a, dbl = run(rows, weights), run(rows, weights, 2.0)
    r = a["r"]
    ew = run(rows, [equal(e.astype(float)) for e in elig], 0.0)["r"]
    grp = run(rows, group_match(rows, weights, elig), 0.0)["r"]
    spy = stocks()["funds"]["SPY"].reindex(r.index)
    f = pd.Series(stocks()["rf"], stocks()["days"]).reindex(r.index)
    ex = monthly(r) - monthly(f)
    e, g, m = versus(r, ew), versus(r, grp), versus(r, spy)
    d = g["d"]
    yr = d.groupby(d.index.year).sum()
    h = len(d) // 2
    fig = (f"net {cagr(r):.1%} vol {r.std() * 252 ** .5:.1%} Sharpe {ex.mean() / ex.std() * 12 ** .5:.2f} loss {loss(r):.0%} "
           f"turn {a['turn']:.1f}x n {a['names']:.0f}; vs group {g['ex']:+.1%} (t {g['t']:.1f}) 2x cost {versus(dbl['r'], grp)['ex']:+.1%} "
           f"beta {g['beta']:.2f} alpha {g['alpha']:+.1%} (t {g['at']:.1f}); vs EW {e['ex']:+.1%} (t {e['t']:.1f}); vs SPY {m['ex']:+.1%} "
           f"beta {m['beta']:.2f} alpha {m['alpha']:+.1%} (t {m['at']:.1f}); halves {d.iloc[:h].mean() * 12:+.1%} {d.iloc[h:].mean() * 12:+.1%}; "
           f"years {int((yr > 0).sum())}/{len(yr)}, without best {yr.drop(yr.idxmax()).mean():+.1%}")
    print(f"{idea} {variant}: {fig}", flush=True)
    if save:
        log(idea, variant, f"{r.index[0].date()} to {r.index[-1].date()}", fig)
    return {"r": r, "grp": grp, "ew": ew, "years": yr, "w": weights, "g": g, "m": m}


def base(rows: list[int], elig: list[np.ndarray]) -> None:
    for k, x in {"EW all": [e for e in elig], "EW big": [e & stocks()["big"][t] for t, e in zip(rows, elig, strict=True)],
                 "EW small": [e & ~stocks()["big"][t] for t, e in zip(rows, elig, strict=True)]}.items():
        r = run(rows, [equal(e.astype(float)) for e in x], 0.0)["r"]
        print(f"{k}: {np.mean([e.sum() for e in x]):.0f} names, {cagr(r):.1%} vol {r.std() * 252 ** .5:.1%} loss {loss(r):.0%}")
    for k in FUNDS:
        q = stocks()["funds"][k].reindex(r.index)
        print(f"{k}: {cagr(q):.1%} vol {q.std() * 252 ** .5:.1%} loss {loss(q):.0%}")
