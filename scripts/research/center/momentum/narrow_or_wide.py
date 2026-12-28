# ruff: noqa: E501
"""What it costs and risks to hold only a few of the winners (screen mo_narrow_or_wide, round momentum-r01).

    python narrow_or_wide.py made-up      the whole path on made-up markets without any order, to the finished tables
    python narrow_or_wide.py counts       loads the real data and prints numbers of names only
    python narrow_or_wide.py real [place] the real run; appends its rows to trials.csv. Only after the lead's release.

Settings: config/research/mo_narrow_or_wide.yaml. Plan: docs/research/center/departments/momentum/rounds/momentum-r01.md.
One engine for all places: a price table (stocks by day, industries and countries by month), dates of choice, books that
buy equal shares of their names and leave them alone until the next date. Value of a book at the "marks", the days on which
some part trades (one a month) and the last day; largest losses from every row of the price table.
"""

from __future__ import annotations

import csv
import datetime as dt
import os
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import yaml
from scipy.stats import norm

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path[:0] = [str(ROOT / "scripts/research/best_stock")]
CFG = yaml.safe_load((ROOT / "config/research/mo_narrow_or_wide.yaml").read_text())
END = pd.Timestamp(CFG["end"])
STORE = Path(os.environ["QUANTDESK_STORE"])
OUT = STORE / "nl_results/center/mo_narrow_or_wide"
Z = 1.645 + 0.842                                                  # one-sided 5%, power 80%
# members with two share classes at once (skeptic, point 12); a fact about companies, not a setting
CLASSES = [("GOOG", "GOOGL"), ("NWS", "NWSA"), ("FOX", "FOXA"), ("UA", "UAA"), ("DISCA", "DISCK")]
# Days on which the delisted set shows a fall that no holder had: a split or a spin-off without its row. Found after the first real run in the raw closes, each
# confirmed by the company's own report (SEC). Return of the day set to zero, as stock_join does with a split it recognises (its tolerance of 1% missed these).
FALSE_DAYS = [tuple(x) for x in CFG["false_days"]]
# section 7 of the plan, copied: cost in points, behind after 1 and 10 years, tenths after 1 year, unlucky tenth after 10
EXPECTED = {("stocks", "six parts"): (0.8, 0.53, 0.58, -0.16, 0.17, -0.45), ("stocks", "one start"): (1.9, 0.54, 0.62, -0.23, 0.26, -0.62),
            ("industries", "monthly"): (0.4, 0.52, 0.56, -0.11, 0.12, -0.34), ("countries", "monthly"): (0.2, 0.51, 0.54, -0.07, 0.08, -0.22)}


# ---------------------------------------------------------------- places
class Place:
    """Prices by row, dates of choice, and what is needed to describe a book. ``past(m)``: the ranking at date m, nan = not rankable."""

    def __init__(self, name, days, px, real, ends, lag, names, bench, cash, past, first_m, cfg, sector=None, company=None):
        self.name, self.days, self.px, self.real, self.ends, self.lag, self.names = name, days, px, real, np.asarray(ends), lag, list(names)
        self.bench, self.cash, self.past, self.cfg, self.sector = bench, cash, past, cfg, sector
        self.company = np.arange(len(self.names)) if company is None else company
        self.hold = cfg["hold_months"]
        self.signals = [m for m in range(first_m, len(self.ends)) if self.ends[m] + lag < len(days) - 1]
        self.fills = np.array([self.ends[m] + lag for m in self.signals])
        self.marks = np.append(self.fills[self.hold - 1 :], len(days) - 1)          # the first day on which all parts run, ..., the last day
        mid = days[self.marks[:-1]] + (days[self.marks[1:]] - days[self.marks[:-1]]) / 2
        self.year = np.array(mid.year)
        self.groups = {"six parts": [list(range(self.hold))], "one start": [[p] for p in range(self.hold)]} if self.hold > 1 else {"monthly": [[0]]}
        self.main = next(iter(self.groups))

    def period(self, a, b) -> tuple[int, int]:
        """The marks nearest to two dates."""
        d = self.days[self.marks]
        return int(np.abs(d - pd.Timestamp(a)).argmin()), int(np.abs(d - pd.Timestamp(b)).argmin())

    def periods(self) -> dict[str, tuple[int, int]]:
        spans = [(self.cfg["first"], str(END.date())), *self.cfg.get("apart", [])]
        return {f"{str(a)[:4]}-{str(b)[:4]}": self.period(a, b) for a, b in spans}


def match_ends(days, real, names, ends: pd.DataFrame) -> pd.DataFrame:
    """Every series that ends before the data does, with its entry in ``ends`` (label, last, reason, loss): same ticker, dates within ten days. No entry: 0."""
    D, rows = CFG["dead_series"], []
    label = ends.label.str.split("@").str[0]                                       # VIA@2019: a ticker used twice
    for k, n in enumerate(names):
        at = np.flatnonzero(real[:, k])
        if not len(at) or at[-1] >= len(days) - 1:
            continue
        x = ends[(label == n.split(".")[0]) & ((ends["last"] - days[at[-1]]).abs() <= pd.Timedelta(days=D["match_days"]))]
        x = x.iloc[(x["last"] - days[at[-1]]).abs().argsort()[:1]]
        loss = float(x["loss"].iloc[0]) if len(x) and np.isfinite(x["loss"].iloc[0]) else D["no_entry"]
        rows.append({"k": k, "name": n, "last": at[-1], "reason": x.reason.iloc[0] if len(x) else "no entry", "loss": loss})
    return pd.DataFrame(rows, columns=["k", "name", "last", "reason", "loss"]).set_index("k")


def stock_place(d: dict, sector=None, ends=None) -> Place:
    """``d`` as the loader of best_stock returns it (or made up in the same form). ``ends``: the whole table of losses; without it that code's own (check viii)."""
    import run as bs

    c = CFG["places"]["stocks"]
    assert d["close"].index[-1] <= END
    mk = bs.Market(d)
    first = pd.Timestamp(c["first"]) - pd.Timedelta(days=5)                        # as in book of best_stock
    m0 = next(m for m in range(c["watch_months"], len(mk.ends)) if mk.days[mk.ends[m]] >= first)
    base = [n.split(".")[0] for n in mk.names]
    company = np.arange(len(base))
    for a, b in CLASSES:
        both = [k for k, n in enumerate(base) if n in (a, b)]
        company[both] = both[0] if both else 0
    cash = np.cumprod(1 + np.nan_to_num(mk.cash) / 252)
    sec = None if sector is None else np.array([sector.get(n) if isinstance(sector.get(n), str) else "" for n in base])
    dead = None
    if ends is not None:
        mk.px = mk.px.copy()
        dead = match_ends(mk.days, mk.real, mk.names, ends)
        for k, x in dead.iterrows():
            mk.px[x["last"] + 1 :, k] = mk.px[x["last"], k] * (1 + x["loss"])
    pl = Place("stocks", mk.days, mk.px, mk.real, mk.ends, c["lag_days"], mk.names, mk.bench, cash, lambda m: mk.past(m, c["watch_months"], False), m0, c, sec, company)
    pl.market, pl.dead = mk, dead
    return pl


def month_place(name: str, d: dict) -> Place:
    """``d``: ret (months x names, nan = no return), n (number of shares or None), index and bill (monthly returns)."""
    c = CFG["places"][name]
    r = d["ret"]
    assert r.index[-1] <= END and (np.diff(r.index.to_period("M").astype("int64")) == 1).all()
    base = r.index[:1] - pd.offsets.MonthEnd(1)
    real = np.vstack([np.zeros((1, r.shape[1]), bool), r.notna().to_numpy()])
    px = np.vstack([np.ones((1, r.shape[1])), np.cumprod(1 + r.fillna(0).to_numpy(), axis=0)])     # a month without a return earns zero
    held = r.index >= pd.Timestamp(c["first"])

    def lvl(x):
        x = x.reindex(r.index)
        assert x[held].notna().all(), f"{name}: index or bill without a value while a book runs"    # the JKP region begins a month after the first watch month
        return np.append(1.0, np.cumprod(1 + x.fillna(0).to_numpy(float)))

    w, s = c["watch_months"], c["skip_months"]
    n = None if d.get("n") is None else np.vstack([np.zeros((1, r.shape[1])), d["n"].reindex(index=r.index, columns=r.columns).fillna(0).to_numpy()])

    def past(m):
        x = px[m - s] / px[m - w] - 1
        ok = real[m - w + 1 : m - s + 1].all(axis=0)
        if n is not None:
            ok = ok & (n[m] >= c["min_shares"])
        return np.where(ok, x, np.nan)

    days = base.append(r.index)
    m0 = int(np.flatnonzero(days >= pd.Timestamp(c["first"]) - pd.offsets.MonthEnd(1))[0])
    sec = None
    if name == "industries":
        of = {i: g for g, x in CFG["sector_groups"].items() for i in x}
        sec = np.array([of.get(i, "") for i in r.columns])
    return Place(name, days, px, real, np.arange(len(days)), 0, r.columns, lvl(d["index"]), lvl(d["bill"]), past, m0, c, sec)


# ---------------------------------------------------------------- real data, cut at the end of development while reading
def _read(path: str) -> pd.DataFrame:
    x = pd.read_parquet(STORE / "ext" / path, filters=[("date", "<=", END)]).reset_index()
    x["date"] = pd.to_datetime(x["date"]).astype("datetime64[ns]")
    assert x["date"].max() <= END
    return x


def end_table() -> pd.DataFrame:
    """Why every series of us_panel ended and what a holder got: paid where known, else the assumption of the table."""
    sys.path.insert(0, str(ROOT))
    from quantdesk import us_panel

    e = pd.read_parquet(STORE / "ext/us_panel/ends.parquet")
    e = e[e["last"] <= END + pd.Timedelta(days=CFG["dead_series"]["match_days"])]
    table = us_panel.load_config()["delisting"]["tables"][CFG["dead_series"]["table"]]
    return e.assign(loss=e.paid.where(e.paid.notna(), e.reason.map(table).astype(float))).reset_index(drop=True)


def mend(d: dict) -> dict:
    """The false days of FALSE_DAYS: every earlier close scaled to the close of the day."""
    c = d["close"].copy()
    for n, day, _ in FALSE_DAYS:
        t = c.index.get_loc(pd.Timestamp(day))
        before = c[n].iloc[:t].dropna()
        c.iloc[:t, c.columns.get_loc(n)] = c[n].iloc[:t] * (c[n].iloc[t] / before.iloc[-1])
    return {**d, "close": c}


def load_real(name: str, own_table: bool = False) -> Place:
    if name == "stocks":
        import run as bs

        u = pd.read_csv(STORE / "meta/universe.csv").drop_duplicates("ticker").set_index("ticker").sector
        d = bs.load(str(END.date()))
        return stock_place(d if own_table else mend(d), u.to_dict(), None if own_table else end_table())
    c = CFG["places"][name]
    f = _read("french/clean/f-f_research_data_factors__factors_monthly.parquet").pivot(index="date", columns="series", values="value")
    if name == "industries":
        r = _read("french/clean/49_industry_portfolios__vw_returns_monthly.parquet").pivot(index="date", columns="series", values="value")
        r.columns = [str(x).strip() for x in r.columns]
        return month_place(name, {"ret": r, "index": f["Mkt-RF"] + f["RF"], "bill": f["RF"]})
    d = _read("jkp/clean/all_countries_mkt_monthly_vw_cap.parquet")
    d = d[d.location.isin(c["members"]) & (d.date >= pd.Timestamp(c["first"]) - pd.DateOffset(months=13))]
    months = pd.date_range(d.date.min(), END, freq="ME")
    bill = f["RF"].reindex(months)
    r = d.pivot(index="date", columns="location", values="ret").reindex(index=months, columns=c["members"]).add(bill, axis=0)
    n = d.pivot(index="date", columns="location", values="n_stocks").reindex(index=months, columns=c["members"])
    g = _read("jkp/clean/all_regions_mkt_monthly_vw_cap.parquet")
    g = g[g.location == c["index"].split(",")[-1].strip()].set_index("date").ret.reindex(months) + bill
    return month_place(name, {"ret": r, "n": n, "index": g, "bill": bill})


# ---------------------------------------------------------------- made-up data in the form of the real loaders
def load_made_up(name: str, seed: int = 1, spread: float = 0.4) -> Place:
    """No order: every name has the same expected return at every time. Own volatility differs (log spread ``spread``)."""
    rng = np.random.default_rng([seed, {"stocks": 1, "industries": 2, "countries": 3}[name]])
    if name == "stocks":
        d = made_up_stocks(rng, spread)
        return stock_place(d, d["sector"], d["reasons"])
    c = CFG["places"][name]
    names = [i for g in CFG["sector_groups"].values() for i in g] if name == "industries" else c["members"]
    months = pd.date_range(pd.Timestamp(c["first"]) - pd.DateOffset(months=12), END, freq="ME")
    own = {"industries": 0.166, "countries": 0.130}[name] / 12**0.5
    v = np.exp(spread * rng.standard_normal(len(names)))
    v = own * v / (v**2).mean() ** 0.5
    f = 0.006 + 0.045 * rng.standard_normal(len(months))
    r = pd.DataFrame(np.maximum(0.003 + f[:, None] + v * rng.standard_normal((len(months), len(names))), -0.95), months, names)
    r.iloc[: len(r) // 4, :5] = np.nan                                              # some begin later
    r.iloc[len(r) // 2 : len(r) // 2 + 2, 7] = np.nan                               # an exchange closed for two months
    n = pd.DataFrame(50.0, months, names)
    n.iloc[: len(n) // 6, 9] = 5                                                    # too few shares at first
    return month_place(name, {"ret": r, "n": n if name == "countries" else None, "index": pd.Series(f + 0.003, months), "bill": pd.Series(0.003, months)})


def made_up_stocks(rng, spread: float, names: int = 380) -> dict:
    """Days 2000 to 2021. From 2016 some series end (some with a loss), some closes are missing, two columns are one company."""
    days = pd.bdate_range("2000-01-03", END)
    U = names + 40
    v = np.exp(spread * rng.standard_normal(U))
    v = 0.285 * v / (v**2).mean() ** 0.5 if spread else np.full(U, 0.35)            # the winners' own volatility is then about 35%
    f = 0.08 / 252 + 0.16 / 252**0.5 * rng.standard_normal(len(days))
    c = pd.DataFrame(100 * np.cumprod(1 + f[:, None] + v / 252**0.5 * rng.standard_normal((len(days), U)), axis=0), days, [f"N{i:03d}" for i in range(U)])
    c = c.rename(columns={"N010": "GOOG", "N011": "GOOGL"})
    c["GOOGL"] = c["GOOG"] * np.exp(0.002 * rng.standard_normal(len(days)).cumsum() / 10)
    member = pd.DataFrame(True, days, c.columns)
    late = pd.Timestamp("2016-01-04")
    for i in range(names, U):                                                       # joiners of 2016 and later
        t = days.searchsorted(late) + int(rng.integers(0, 1400))
        c.iloc[:t, i] = np.nan
        member.iloc[:t, i] = False
    paid, why = {}, []
    for k, i in enumerate(rng.choice(np.arange(20, names), 40, replace=False)):     # leavers of 2016 and later
        t = days.searchsorted(late) + int(rng.integers(0, 1500))
        c.iloc[t:, i] = np.nan
        member.iloc[t:, i] = False
        paid[c.columns[i]] = -0.55 if k % 8 == 0 else 0.0
        why.append({"label": c.columns[i], "last": days[t - 1], "reason": "distress" if k % 8 == 0 else "renamed" if k % 8 == 1 else "cash_merger", "loss": paid[c.columns[i]]})
    c = c.mask(pd.DataFrame(rng.random(c.shape) < 0.0005, days, c.columns))
    sec = {n: ["", "Tech", "Energy", "Health", "Banks", "Retail"][int(k)] for n, k in zip(c.columns, rng.integers(0, 6, U), strict=True)}
    return {"close": c, "member": member, "bench": pd.Series(100 * np.cumprod(1 + f), days), "cash": pd.Series(0.015, days), "paid": paid, "sector": sec, "reasons": pd.DataFrame(why)}


# ---------------------------------------------------------------- the choices
def choices(pl: Place, share: float, draws: int, seed, most: int, redraw: bool = False) -> list[dict]:
    """For every date the slice (strongest first, so the real best three are places 0, 1, 2) and for every book its names as places in the slice.

    A name draws a number when it enters the monthly slice and keeps it until it leaves; the book holds the highest. ``redraw``: new numbers at every date."""
    rng = np.random.default_rng(seed)
    U = pl.px.shape[1]
    num, inside, out = np.zeros((draws, U)), np.zeros(U, bool), []
    for m, a in zip(pl.signals, pl.fills, strict=True):
        r = pl.past(m)
        can = int(np.isfinite(r).sum())
        M = int(np.floor(can * share + 0.5))
        cols = np.argsort(-np.where(np.isfinite(r), r, -np.inf), kind="stable")[:M]
        now = np.zeros(U, bool)
        now[cols] = True
        new = np.flatnonzero(now if redraw else now & ~inside)
        num[:, new] = rng.random((draws, len(new)))
        inside = now
        top = np.argsort(-num[:, cols], axis=1)[:, : min(most, M)].astype(np.int16)
        out.append({"a": int(a), "cols": cols, "top": top, "can": can, "day": pl.days[pl.ends[m]]})
    for j, s in enumerate(out):
        s["b"] = out[j + pl.hold]["a"] if j + pl.hold < len(out) else len(pl.days) - 1
    return out


def places_held(s: dict, who: str, N: int, d: slice) -> np.ndarray:
    if who == "slice":
        return np.arange(len(s["cols"]))[None, :]
    return np.arange(min(N, len(s["cols"])))[None, :] if who == "real" else s["top"][d, :N]


# ---------------------------------------------------------------- the books
def run(pl: Place, sel: list[dict], who: str, N: int = 3, cost: float = 0.0, spans=None, draws: int = 1, chunk: int = 500, best: bool = False, ban=None, keep_daily: bool = False) -> dict:
    """Value of every book at the marks, before costs, part by part: V[part, mark, book]; and the share it traded there.

    ``loss``: largest loss by row of the price table after ``cost`` a side, for every span and group of parts. ``best``: the name that helped each book
    most (sum over holding times and parts of its return less the slice's, over N). ``ban``: that name's money earns the slice's return instead."""
    P, T, K = pl.hold, len(pl.days), len(pl.marks)
    at = {int(x): k for k, x in enumerate(pl.marks)}
    V, turn = np.full((P, K, draws), np.nan), np.zeros((P, K, draws))
    loss = {(s, g): np.zeros((len(x), draws)) for s in (spans or {}) for g, x in pl.groups.items()}
    helped = np.zeros(draws, int)
    daily = None
    for lo in range(0, draws, chunk):
        d = slice(lo, min(draws, lo + chunk))
        n_d = d.stop - d.start
        ix = np.arange(n_d)
        net = np.full((P, T, n_d), np.nan) if spans or keep_daily else None
        C = np.zeros((n_d, pl.px.shape[1])) if best else None
        for p in range(P):
            gross, paid = np.ones(n_d), np.ones(n_d)
            old = None
            for s in sel[p::P]:
                a, b, cols = s["a"], s["b"], s["cols"]
                M = len(cols)
                pos = places_held(s, who, N, d)
                if len(pos) != n_d:
                    pos = np.repeat(pos, n_d, axis=0)
                n = pos.shape[1]
                rel = pl.px[a : b + 1, cols] / pl.px[a, cols]
                rel = np.column_stack([rel, rel.mean(axis=1)])
                if ban is not None:
                    pos = np.where(cols[pos] == ban[d][:, None], M, pos)
                W = np.zeros((M + 1, n_d))
                W[pos, ix[:, None]] = 1 / n
                path = rel @ W
                held, end = np.append(cols, -1)[pos], rel[-1][pos]
                if old is None:
                    tr = np.ones(n_d)
                else:
                    common = np.minimum(old[1][:, None, :], 1 / n) * (held[:, :, None] == old[0][:, None, :])
                    tr = 2 * (1 - common.sum(axis=(1, 2)))
                old = (held, end / end.sum(axis=1, keepdims=True))
                paid = paid * (1 - cost * tr)
                if a in at:
                    turn[p, at[a], d] = tr
                i, j = np.searchsorted(pl.marks, a), np.searchsorted(pl.marks, b, side="right")
                V[p, i:j, d] = gross * path[pl.marks[i:j] - a]
                if net is not None:
                    net[p, a : b + 1] = gross * paid * path
                if best:
                    np.add.at(C, (ix[:, None], held), (end - rel[-1][-1]) / n)
                gross = gross * path[-1]
        if best:
            helped[d] = C.argmax(axis=1)
        for (sp, g), out in loss.items():
            s0, s1 = pl.marks[spans[sp][0]], pl.marks[spans[sp][1]]
            for q, parts in enumerate(pl.groups[g]):
                x = sum(net[p, s0 : s1 + 1] / net[p, s0] for p in parts) / len(parts)
                out[q, d] = (x / np.maximum.accumulate(x, axis=0)).min(axis=0) - 1
        if keep_daily:
            daily = net
    return {"V": V, "turn": turn, "loss": loss, "best": helped, "daily": daily}


def after_cost(b: dict, c: float) -> np.ndarray:
    """Values at the marks after paying ``c`` on every traded share. What was paid before the first mark is the same factor in every later value."""
    return b["V"] * np.cumprod(1 - c * b["turn"], axis=1)


def group_path(V: np.ndarray, parts: list[int], s: int, e: int) -> np.ndarray:
    """One dollar, an equal share in every part at mark s, then left alone."""
    x = V[parts, s : e + 1]
    return (x / x[:, :1]).mean(axis=0)


# ---------------------------------------------------------------- figures
def nw_se(x: np.ndarray, lags: int = 12) -> float:
    """Standard error of a mean, Newey-West, the form of nwt in best_stock."""
    u = x - x.mean()
    s = u @ u + 2 * sum((1 - k / (lags + 1)) * (u[k:] @ u[:-k]) for k in range(1, lags + 1))
    return float(s**0.5 / len(x))


def figures(V: np.ndarray, S: np.ndarray, groups, span, bench=None, cash=None, falls=None) -> dict[str, np.ndarray]:
    """One row a group of parts, one column a book. Monthly figures between marks; growth is the mean yearly logarithm."""
    s, e = span
    y = (e - s) / 12
    out: dict[str, list] = {}
    for parts in groups:
        v, sl = group_path(V, parts, s, e), group_path(S, parts, s, e)
        r, rs = v[1:] / v[:-1] - 1, sl[1:] / sl[:-1] - 1
        o = {"growth": np.log(v[-1]) / y, "mean": r.mean(axis=0) * 12, "active": (r - rs).std(axis=0, ddof=1) * 12**0.5}
        o["behind slice"] = np.log(sl[-1]) / y - o["growth"]
        if bench is not None:
            sd = r.std(axis=0, ddof=1)
            o |= {"vol": sd * 12**0.5, "skew": ((r - r.mean(axis=0)) ** 3).mean(axis=0) / r.std(axis=0) ** 3}
            b, c = bench[s + 1 : e + 1] / bench[s:e] - 1, cash[s + 1 : e + 1] / cash[s:e] - 1
            x, z = r - c[:, None], b - c
            o["sharpe"] = x.mean(axis=0) / x.std(axis=0, ddof=1) * 12**0.5
            o["beta"] = ((x - x.mean(axis=0)) * (z - z.mean())[:, None]).sum(axis=0) / ((z - z.mean()) ** 2).sum()
            o["not index"] = 1 - o["beta"] ** 2 * z.var() / x.var(axis=0)
            w = np.minimum(1, rs.std(axis=0, ddof=1) / sd)
            mix = w * r + (1 - w) * c[:, None]
            o |= {"equal risk share": w, "equal risk growth": np.log1p(mix).sum(axis=0) / y}
            o["ahead of index"] = o["growth"] - np.log(bench[e] / bench[s]) / y
            for q, (i, j) in enumerate(falls):
                o[f"fall {q + 1}"] = v[j - s] / v[i - s] - 1
        for k, a in o.items():
            out.setdefault(k, []).append(np.broadcast_to(a, v.shape[1:]))
    return {k: np.array(a) for k, a in out.items()}


def worst_falls(level: np.ndarray, span, n: int = 5) -> list[tuple[int, int]]:
    """The deepest separate falls of the index between marks: from a peak to the lowest mark before the peak is reached again."""
    s, e = span
    out, i = [], s
    while i < e:
        j = i + 1
        while j <= e and level[j] < level[i]:
            j += 1
        if j > i + 1:
            low = i + int(np.argmin(level[i:j]))
            out.append((level[low] / level[i] - 1, i, low))
        i = j
    return [(a, b) for _, a, b in sorted(out)[:n]]


def windows(V: np.ndarray, S: np.ndarray, groups, span, years: int) -> tuple[np.ndarray, np.ndarray]:
    """Book over slice for every window of so many years (rows, groups below one another) and book; and the slice's own money. Each window begins with equal parts."""
    s, e = span
    h = 12 * years
    q, m = [], []
    for parts in groups:
        t = np.arange(s, e - h + 1)
        sl = (S[parts][:, t + h] / S[parts][:, t]).mean(axis=0)
        q.append((V[parts][:, t + h] / V[parts][:, t]).mean(axis=0) / sl)
        m.append(sl[:, 0])
    return np.concatenate(q).astype(np.float32), np.concatenate(m)


def place_of(x: np.ndarray, r: float) -> float:
    return float((x < r).mean() + (x == r).mean() / 2)


def order_score(book: dict, real: dict, q: int = 0) -> dict:
    """The real three among the random threes, on mean yearly return: (real - median) / (their standard deviation x k), k at least 1."""
    x = book["mean"][q]
    k = float(real["active"][q, 0] / np.median(book["active"][q]))
    lead = float(real["mean"][q, 0] - np.median(x))
    return {"lead over median": lead, "sd": float(x.std(ddof=1)), "k": k, "score": lead / (float(x.std(ddof=1)) * max(1.0, k)),
            "place mean": place_of(x, real["mean"][q, 0]), "place growth": place_of(book["growth"][q], real["growth"][q, 0])}


def spread_table(pl: Place, sel: list[dict]) -> pd.DataFrame:
    """Per date: names in the slice, how far they drift apart until the next choice, and the arithmetic of the cost of N names."""
    rows = []
    for s in sel:
        r = pl.px[s["b"], s["cols"]] / pl.px[s["a"], s["cols"]] - 1
        full = s["b"] < len(pl.days) - 1 or pl.hold == 1
        rows.append({"day": s["day"], "a": s["a"], "M": len(s["cols"]), "can": s["can"], "S2": r.var(ddof=1), "R": r.mean(), "full": full})
    return pd.DataFrame(rows)


def arithmetic(t: pd.DataFrame, N: int, hold: int) -> float:
    """S2/2 x (1/N - 1/M) / (1 + R)^2 for a holding time, a year; S2 with divisor M - 1. Whole holding times only."""
    x = t[t.full]
    return float((x.S2 / 2 * (1 / N - 1 / x.M) / (1 + x.R) ** 2).mean() * 12 / hold)


def ended(pl: Place, sel: list[dict], since="2015-12-31") -> pd.DataFrame:
    """Names whose series ended while held (choices from ``since`` on), slice and real three, with the loss charged; one line a case."""
    rows = []
    for s in sel:
        if s["day"] < pd.Timestamp(since):
            continue
        for i, k in enumerate(s["cols"]):
            if k in pl.dead.index and pl.dead.at[k, "last"] < s["b"]:
                x = pl.dead.loc[k]
                rows.append({"signal": s["day"].date(), "name": x["name"], "last price": pl.days[x["last"]].date(), "reason": x["reason"], "real three": i < 3, "charged": x["loss"]})
    return pd.DataFrame(rows, columns=["signal", "name", "last price", "reason", "real three", "charged"])


def held_now(pl: Place, sel: list[dict], who: str, V: np.ndarray, N: int = 3) -> dict[str, np.ndarray]:
    """Six parts: by mark and book the number of different companies, the largest one's weight, and whether two share classes of one company are held."""
    P, K, D = V.shape
    n_co, big, two = np.zeros((K - 1, D)), np.zeros((K - 1, D)), np.zeros((K - 1, D), bool)
    U = pl.px.shape[1]
    w0 = V / V[:, :1]
    row = np.arange(D)[:, None]
    for k in range(K - 1):
        co, nm, w = [], [], []
        for p in range(P):
            s = next(x for x in reversed(sel[p::P]) if x["a"] <= pl.marks[k])
            cols = s["cols"][places_held(s, who, N, slice(0, D))]
            x = pl.px[pl.marks[k], cols] / pl.px[s["a"], cols]
            nm.append(cols)
            co.append(pl.company[cols])
            w.append(x / x.sum(axis=1, keepdims=True) * w0[p, k][:, None])
        nm, co, w = (np.concatenate(z, axis=1) for z in (nm, co, w))
        A = np.bincount((row * U + co).ravel(), w.ravel(), D * U).reshape(D, U)
        n_co[k], big[k] = (A > 0).sum(axis=1), A.max(axis=1) / A.sum(axis=1)
        s1 = np.sort(nm, axis=1)
        two[k] = 1 + (np.diff(s1, axis=1) > 0).sum(axis=1) > n_co[k]
    return {"companies": n_co, "largest": big, "two classes": two}


def one_sector(pl: Place, sel: list[dict], who: str, D: int) -> dict:
    """Share of holding times in which all three names are in one sector, among those whose three sectors are known."""
    same, known = 0, 0
    for s in sel:
        x = pl.sector[s["cols"]][places_held(s, who, 3, slice(0, D))]
        ok = (x != "").all(axis=1)
        known += ok.sum()
        same += (ok & (x == x[:, :1]).all(axis=1)).sum()
    return {"one sector": same / max(1, known), "sectors known": known / sum(len(places_held(s, who, 3, slice(0, D))) for s in sel)}


# ---------------------------------------------------------------- the whole path of one place
def q3(x) -> tuple[float, float, float]:
    return tuple(float(v) for v in np.quantile(x, [0.05, 0.5, 0.95]))


class Report:
    def __init__(self, folder: Path, only: str = ""):
        folder.mkdir(parents=True, exist_ok=True)
        self.folder, self.text = folder, (folder / f"tables{only and '_' + only}.txt").open("w")
        self.trials: list[dict] = []

    def say(self, *x) -> None:
        print(*x, flush=True)
        print(*x, file=self.text, flush=True)

    def table(self, name: str, t: pd.DataFrame, title: str) -> None:
        t.to_csv(self.folder / f"{name}.csv", index=False)
        self.say(f"\n### {title}\n" + t.to_string(index=False, float_format=lambda v: f"{v:.3f}"))

    def trial(self, place, params, period, purpose, result, note="") -> None:
        self.trials.append({"idea": "mo_narrow_or_wide", "params": params, "dataset": place, "period": period, "purpose": purpose, "result": result, "note": note})


LIMIT = {"stocks": "index SPY; before 2016 later leavers are missing from book and slice", "industries": "index: all US stocks (French)",
         "countries": "index: world by size, US included, emerging markets too; the books hold 24 developed markets at equal weights"}


def returns(pl: Place, rep: Report, R: np.ndarray, S: np.ndarray, books: dict, spans: dict) -> dict:
    """First of all: did the real three earn more than the slice and the index, after costs once. One start: mean over the starts, money of the middle one."""
    B, C = pl.bench[pl.marks], pl.cash[pl.marks]
    level, lead = [], []
    for k, (s, e) in spans.items():
        y, c = (e - s) / 12, C[s + 1 : e + 1] / C[s:e] - 1
        for kind, g in pl.groups.items():
            paths = {"real 3": [group_path(R, p, s, e)[:, 0] for p in g], "slice": [group_path(S, p, s, e)[:, 0] for p in g], "index": [B[s : e + 1] / B[s]]}
            m, r, cagr = {}, {}, {}
            for who, v in paths.items():
                v = np.array(v)
                r[who] = v[:, 1:] / v[:, :-1] - 1
                x = r[who] - c
                m[who], cagr[who] = 10_000 * v[:, -1], v[:, -1] ** (1 / y) - 1
                if who == "index":
                    z = pl.bench[pl.marks[s] : pl.marks[e] + 1]
                    loss = (z / np.maximum.accumulate(z)).min() - 1
                else:
                    loss = books[{"real 3": "real"}.get(who, who)]["loss"][k, kind].mean()
                level.append({"period": k, "book": kind, "who": who, "10,000 became": float(np.median(m[who])), "lowest start": m[who].min(), "highest start": m[who].max(), "compound % a year": 100 * cagr[who].mean(),
                              "mean % a year": 1200 * r[who].mean(), "volatility %": 100 * (r[who].std(axis=1, ddof=1) * 12**0.5).mean(), "largest loss %": 100 * loss,
                              "Sharpe above T-bills": float((x.mean(axis=1) / x.std(axis=1, ddof=1) * 12**0.5).mean())})
            for who in ("slice", "index"):
                x = (r["real 3"] - r[who]).mean(axis=0)
                se = 1200 * nw_se(x)
                lead.append({"period": k, "book": kind, "real 3 less": who, "compound, points": 100 * (cagr["real 3"].mean() - cagr[who].mean()), "mean, points": 1200 * x.mean(), "interval from": 1200 * x.mean() - 1.96 * se,
                             "to": 1200 * x.mean() + 1.96 * se, "t": 1200 * x.mean() / se, "visible at 80%": Z * se})
    rep.table(f"{pl.name}_returns", pd.DataFrame(level), f"{pl.name}: WHAT IT EARNED, after costs once ({LIMIT[pl.name]})")
    rep.table(f"{pl.name}_leads", pd.DataFrame(lead), f"{pl.name}: real best three less slice and index, points a year; 95% confidence interval of the mean difference from months (Newey-West, 12)")
    return {(z["period"], z["book"], z["real 3 less"]): z for z in lead} | {(z["period"], z["book"], z["who"], "level"): z for z in level}


def screen(pl: Place, rep: Report, draws: int, seed: int) -> dict:
    c, name = pl.cfg, pl.name
    cost = c["cost_bp_side"] / 1e4
    spans = pl.periods()
    full = next(iter(spans))
    B, C = pl.bench[pl.marks], pl.cash[pl.marks]
    sel = choices(pl, c["slice"], draws, seed, max(c["names"]))
    sp = spread_table(pl, sel)
    falls = {k: worst_falls(B, v) for k, v in spans.items()}
    rep.say(f"\n\n=================== {name.upper()}: {len(sel)} dates of choice, {pl.days[pl.marks[0]].date()} to {pl.days[pl.marks[-1]].date()}, {draws} random books; "
            f"rankable {sp.can.min()} to {sp.can.max()}, slice {sp.M.min()} to {sp.M.max()}")
    gap = sum(int((~pl.real[s["a"], s["cols"]]).sum()) for s in sel)
    rep.say(f"names of the slice without a price or return on the day of the fill (filled at the last close): {gap}; held months of the slice without a return: "
            + (str(sum(int((~pl.real[s['b'], s['cols']]).sum()) for s in sel)) if pl.hold == 1 else "see the ended series"))

    books = {"slice": run(pl, sel, "slice", cost=cost, spans=spans), "real": run(pl, sel, "real", 3, cost, spans, best=True)}
    S0, S1 = books["slice"]["V"], after_cost(books["slice"], cost)
    R0, R1 = books["real"]["V"], after_cost(books["real"], cost)
    first = returns(pl, rep, R1, S1, books, spans)

    half = sp.day.dt.year.astype(str) + np.where(sp.day.dt.month < 7, " H1", " H2") if pl.hold > 1 else (sp.day.dt.year // 10 * 10).astype(str) + "s"
    x = sp[sp.full].groupby(half[sp.full]).agg(slice_names=("M", "mean"), spread=("S2", lambda v: v.mean() ** 0.5)).reset_index(names="choices of")
    x["spread a year"] = x.spread * (12 / pl.hold) ** 0.5
    dead = ended(pl, sel) if name == "stocks" else None
    if dead is not None:
        cnt = dead.assign(h=[f"{d.year} H{1 + (d.month > 6)}" for d in dead.signal]).groupby("h").size() if len(dead) else pd.Series(dtype=int)
        x["ended while held"] = x["choices of"].map(cnt).fillna(0).astype(int)
    rep.table(f"{name}_spread", x, f"{name}: spread of single names in the slice over a holding time (standard deviation, divisor M-1)")
    if dead is not None:
        for lab, x in (("slice", dead), ("real three", dead[dead["real three"]])):
            bad = x[x.charged < -0.05]
            rep.say(f"choices from December 2015 on, {lab}: {len(x)} cases, {x.name.nunique()} names; charged other than 0: {int((x.charged != 0).sum())} cases, sum {x.charged.sum():+.3f}; worse than -5%: "
                    + (", ".join(f"{n} {g.charged.iloc[0]:.0%} ({g.reason.iloc[0]}, {g['last price'].iloc[0]}, {len(g)} cases)" for n, g in bad.groupby("name")) or "none"))
        rep.table(f"{name}_ended", dead.groupby(["reason", "real three"]).agg(cases=("name", "size"), names=("name", "nunique"), charged=("charged", "sum")).reset_index(), "ended while held, by reason")
        rep.say("tickers changed (renamed):", sorted(set(dead[dead.reason == "renamed"].name)))

    main, luck, chance, order, verdict, compare, risk = [], [], [], [], [], [], []
    real_fig = {}
    kinds = pl.groups
    yrs = {k: (b - a) / 12 for k, (a, b) in spans.items()}

    def line(kind, who, k, f, f0, loss, turn):
        g = pl.groups[kind]
        s, e = spans[k]
        t = np.array([turn[ps][:, s:e].sum(axis=1).mean(axis=0) for ps in g]) / yrs[k]                 # share of the book traded a year, bought plus sold
        o = {"period": k, "book": kind, "who": who}
        for lab, a in (("cost before", 100 * f0["behind slice"]), ("cost after", 100 * f["behind slice"]), ("growth", 100 * f["growth"]), ("mean", 100 * f["mean"]), ("vol", 100 * f["vol"]),
                       ("loss", 100 * loss), ("skew", f["skew"]), ("sharpe", f["sharpe"]), ("eq risk less slice", 100 * (f["equal risk growth"] - f_slice[k, kind]["growth"])), ("traded", t)):
            lo, mid, hi = q3(a)
            o |= {lab: mid, f"{lab} 5%": lo, f"{lab} 95%": hi} if who.startswith("random") else {lab: float(a.mean())}
        main.append(o)
        z = {"period": k, "book": kind, "who": who, "beta": float(np.median(f["beta"])), "not from index": float(np.median(f["not index"]))}
        for q, (i, j) in enumerate(falls[k]):
            z[f"fall {q + 1}"] = float(np.median(f[f"fall {q + 1}"]))
            if who == "slice":
                z[f"index {q + 1}"] = f"{B[j] / B[i] - 1:.2f} {pl.days[pl.marks[i]]:%y-%m}/{pl.days[pl.marks[j]]:%y-%m}"
        if name == "industries" or (name == "stocks" and k == "2016-2021"):
            z["ahead of index"] = float(100 * np.median(f["ahead of index"]))
        risk.append(z)

    f_slice = {(k, kind): figures(S1, S1, g, v, B, C, falls[k]) for k, v in spans.items() for kind, g in kinds.items()}
    for k, v in spans.items():
        for kind, g in kinds.items():
            line(kind, "slice", k, f_slice[k, kind], figures(S0, S0, g, v), books["slice"]["loss"][k, kind], books["slice"]["turn"])
            real_fig[k, kind] = figures(R1, S1, g, v, B, C, falls[k])
            line(kind, "real 3", k, real_fig[k, kind], figures(R0, S0, g, v), books["real"]["loss"][k, kind], books["real"]["turn"])

    scores, keep3 = {}, None
    for N in c["names"]:
        b = run(pl, sel, "random", N, cost, spans, draws)
        V0, V1 = b["V"], after_cost(b, cost)
        for k, v in spans.items():
            inside = sp[(sp.a >= pl.marks[v[0]]) & (sp.a < pl.marks[v[1]])]
            ar = 100 * arithmetic(inside, N, pl.hold)
            for kind, g in kinds.items():
                f, f0 = figures(V1, S1, g, v, B, C, falls[k]), figures(V0, S0, g, v)
                line(kind, f"random {N}", k, f, f0, b["loss"][k, kind], b["turn"])
                act = float(np.median(f0["active"]))
                sim, half_a2 = float(100 * f0["behind slice"].mean()), 50 * act**2
                med = main[-1]["cost before"]
                deeper = 100 * (float(np.median(b["loss"][k, kind])) - float(books["slice"]["loss"][k, kind].mean()))
                for h in CFG["horizons_years"]:
                    if 12 * h > v[1] - v[0]:
                        continue
                    (w0, _), (w1, m1) = windows(V0, S0, g, v, h), windows(V1, S1, g, v, h)
                    wr = windows(R1, S1, g, v, h)[0]
                    by = (w0 < 1).mean(axis=1)
                    lo, mid, hi = (float(z) for z in np.quantile(w1, [0.1, 0.5, 0.9]))
                    l0, h0 = (float(z) for z in np.quantile(w0, [0.1, 0.9]))
                    chance.append({"period": k, "book": kind, "names": N, "years": h, "behind, before costs": float((w0 < 1).mean()), "arithmetic": norm.cdf(act / 2 * h**0.5), "lowest window": by.min(),
                                   "highest window": by.max(), "behind, after costs": float((w1 < 1).mean()), "windows": len(by) // len(g), "separate": int(yrs[k] // h),
                                   "unlucky tenth": l0 - 1, "its arithmetic": np.exp(-(act**2) * h / 2 - 1.2816 * act * h**0.5) - 1, "lucky tenth": h0 - 1, "arithmetic ": np.exp(-(act**2) * h / 2 + 1.2816 * act * h**0.5) - 1})
                    luck.append({"period": k, "book": kind, "names": N, "years": h, "unlucky tenth": 10_000 * np.median(m1) * lo, "middle": 10_000 * np.median(m1) * mid, "lucky tenth": 10_000 * np.median(m1) * hi,
                                 "slice": 10_000 * np.median(m1), "slice worst window": 10_000 * m1.min(), "slice best window": 10_000 * m1.max(), "real three": 10_000 * np.median(m1) * float(np.median(wr)),
                                 "real / slice worst": float(wr.min()), "real / slice best": float(wr.max()), "separate windows": int(yrs[k] // h)})
                ten = next((z for z in chance[::-1] if (z["period"], z["book"], z["names"], z["years"]) == (k, kind, N, 10)), None)
                verdict.append({"period": k, "book": kind, "names": N, "cost before, median": med, "cost before, mean": sim, "formula": ar if kind != "six parts" else np.nan, "half active^2": half_a2,
                                "costs nothing worth naming": med < CFG["reading"]["growth_cost_points"],
                                "within a quarter of the formula": "" if kind == "six parts" else str(abs(sim / ar - 1) <= CFG["reading"]["arithmetic_within_share"]) + (" (open question)" if ar > 0.3 else " (check of the code)"),
                                "unlucky tenth 10 years": np.nan if ten is None else ten["unlucky tenth"], "loss deeper by": -deeper,
                                "risks nothing worth naming": "" if ten is None else str(ten["unlucky tenth"] > -CFG["reading"]["unlucky_tenth_less_money"] and -deeper < CFG["reading"]["largest_loss_deeper_points"])})
                if N == 3:
                    many = [order_score(f, real_fig[k, kind], q) for q in range(len(g))]
                    r_, s_ = (np.array([group_path(z, p, *v)[1:, 0] / group_path(z, p, *v)[:-1, 0] - 1 for p in g]) for z in (R1, S1))
                    lead = (r_ - s_).mean(axis=0)
                    se = nw_se(lead) * 12
                    av = float(real_fig[k, kind]["active"].mean())
                    o = {"period": k, "book": kind, **{z: float(np.mean([m[z] for m in many])) for z in many[0]}, "place mean, lowest start": min(m["place mean"] for m in many), "highest start": max(m["place mean"] for m in many),
                         "lead over slice": 100 * lead.mean() * 12, "interval from": 100 * (lead.mean() * 12 - 1.96 * se), "to": 100 * (lead.mean() * 12 + 1.96 * se), "visible at 80%": 100 * Z * se, "active vol": 100 * av, "years for 5 points": (Z * av / 0.05) ** 2}
                    order.append(o)
                    scores[k, kind] = o
                    if k == full and (name, kind) in EXPECTED:
                        compare += against_plan(name, kind, med, chance, full)
        if N == 3:
            keep3 = {"V0": V0, "turn": b["turn"]}
        for kind in kinds:
            m = next(z for z in main if (z["period"], z["book"], z["who"]) == (full, kind, f"random {N}"))
            rep.trial(name, f"random {N}; {kind}; {draws} books", full, "main", f"growth cost before {m['cost before']:.2f}, after {m['cost after']:.2f} points; vol {m['vol']:.1f}; largest loss {m['loss']:.0f}", "median of the books")
        del b, V0, V1
    for kind in kinds:
        m = {z["who"]: z for z in main if (z["period"], z["book"]) == (full, kind)}
        rep.trial(name, f"slice; {kind}", full, "main", f"{first[full, kind, 'slice', 'level']['compound % a year']:.2f}% a year compound; vol {m['slice']['vol']:.1f}; largest loss {m['slice']['loss']:.0f}", "yardstick")
        o = scores[full, kind]
        rep.trial(name, f"real best 3; {kind}", full, "main", f"{first[full, kind, 'real 3', 'level']['compound % a year']:.2f}% a year compound; mean lead over slice {first[full, kind, 'slice']['mean, points']:.2f} (t {first[full, kind, 'slice']['t']:.2f}), over index {first[full, kind, 'index']['mean, points']:.2f} (t {first[full, kind, 'index']['t']:.2f}); place in mean {o['place mean']:.2f}, in growth {o['place growth']:.2f}; score {o['score']:.2f}", "")

    head = ["period", "book", "who"]
    M = pd.DataFrame(main)
    rep.table(f"{name}_luck", pd.DataFrame(luck).round(2), f"{name}: 10,000 after costs once. Spread of the books (luck of names), not an interval; times the middle window of the slice")
    rep.table(f"{name}_main", M[head + [z for z in M if z.startswith(("cost", "growth", "mean", "eq", "traded"))]], f"{name}: cost of narrowness in points of growth a year; median, 5th and 95th percentile = spread of the books")
    rep.table(f"{name}_swing", M[head + [z for z in M if z.startswith(("vol", "loss", "skew", "sharpe"))]], f"{name}: swing, after costs once; spread of the books")
    rep.table(f"{name}_chance", pd.DataFrame(chance), f"{name}: share of books behind the slice, all windows")
    rep.table(f"{name}_order", pd.DataFrame(order), f"{name}: the real best three. Places among the books; confidence interval of the lead from months (Newey-West)")
    rep.table(f"{name}_risk", pd.DataFrame(risk), f"{name}: named risk, medians. Falls of the index with peak and trough")
    rep.table(f"{name}_reading", pd.DataFrame(verdict), f"{name}: the readings fixed in section 6")

    if pl.sector is not None:
        rep.table(f"{name}_sector", pd.DataFrame([{"who": w, **one_sector(pl, sel, w if w == "real" else "random", draws)} for w in ("real", "random")]), f"{name}: share of holding times with all three names in one sector")
    if name == "stocks":
        rows = []
        for w, V in (("real", R0), ("random", keep3["V0"])):
            h = held_now(pl, sel, w, V)
            for k, (s, e) in spans.items():
                z = {i: a[s:e] for i, a in h.items()}
                rows.append({"who": w, "period": k, "companies": float(z["companies"].mean()), "fewest": float(z["companies"].min()), "most": float(z["companies"].max()), "largest weight, middle": float(np.median(z["largest"])),
                             "largest weight, 95%": float(np.quantile(z["largest"], 0.95)), "months with two classes": float(z["two classes"].sum(axis=0).mean())})
        rep.table("stocks_held", pd.DataFrame(rows), "stocks, six parts of three: what is really held")
        for w, V in (("real", R0), ("random", keep3["V0"]), ("slice", S0)):
            x = V[:, -1] / V[:, 0]
            rep.say(f"largest part's share of the money at the end, left alone since {pl.days[pl.marks[0]].date()}, {w}: {float(np.median(x.max(axis=0) / x.sum(axis=0))):.2f}")

    s, e = spans[full]
    g = kinds[pl.main][0]
    V3 = keep3["V0"] * np.cumprod(1 - cost * keep3["turn"], axis=1)
    yr = lambda V: pd.DataFrame(np.log(group_path(V, g, s, e)[1:] / group_path(V, g, s, e)[:-1])).groupby(pl.year).sum().pipe(np.expm1)   # noqa: E731
    rep.table(f"{name}_years", pd.DataFrame({"year": np.unique(pl.year), "slice": yr(S1)[0].to_numpy(), "real three": yr(R1)[0].to_numpy(), "random three, middle": yr(V3).median(axis=1).to_numpy()}), f"{name}: year by year, {pl.main}, after costs")
    checks(pl, rep, sel, books, keep3, scores, spans, full, draws, seed)
    return {"score": scores[full, pl.main], "scores": scores, "compare": compare}


def against_plan(name, kind, cost, chance, full) -> list[dict]:
    """Section 7, cell by cell: named when the cost, the distance from 50% or the logarithm of the money ratio is off by more than a third."""
    at = lambda h, k: next(z[k] for z in chance if (z["period"], z["book"], z["names"], z["years"]) == (full, kind, 3, h))   # noqa: E731
    e = EXPECTED[name, kind]
    got = (cost, at(1, "behind, before costs"), at(10, "behind, before costs"), at(1, "unlucky tenth"), at(1, "lucky tenth"), at(10, "unlucky tenth"))
    form = (lambda x: x,) + (lambda x: x - 0.5,) * 2 + (np.log1p,) * 3
    lab = ("growth cost, points", "behind after 1 year", "behind after 10 years", "unlucky tenth, 1 year", "lucky tenth, 1 year", "unlucky tenth, 10 years")
    return [{"place": name, "book": kind, "cell": a, "expected": x, "found": float(y), "off by": float(f(y) / f(x) - 1), "named": abs(f(y) / f(x) - 1) > 1 / 3} for a, x, y, f in zip(lab, e, got, form, strict=True)]


def checks(pl, rep, sel, books, keep3, scores, spans, full, draws, seed) -> None:
    """Section 9: beside the main figures, none replaces one."""
    c, name, kind = pl.cfg, pl.name, pl.main
    cost, g, v = c["cost_bp_side"] / 1e4, pl.groups[pl.main], spans[full]
    S0, R0 = books["slice"]["V"], books["real"]["V"]
    S1, R1 = after_cost(books["slice"], cost), after_cost(books["real"], cost)
    rows = []

    def add(what, V, S, R, V0, S00):
        f, r, f0 = figures(V, S, g, v), figures(R, S, g, v), figures(V0, S00, g, v)
        o = order_score(f, r)
        w = windows(V0, S00, g, v, 10)[0]
        rows.append({"check": what, "cost before": 100 * float(np.median(f0["behind slice"])), "cost after": 100 * float(np.median(f["behind slice"])), "behind after 10 years": float((w < 1).mean()),
                     "unlucky tenth 10 years": float(np.quantile(w, 0.1)) - 1, "place mean": o["place mean"], "place growth": o["place growth"], "score": o["score"]})
        if not what.startswith("as planned"):
            rep.trial(name, f"random 3 and real 3; {kind}; {what}", full, "check", f"cost before {rows[-1]['cost before']:.2f}; place in mean {o['place mean']:.2f}; score {o['score']:.2f}", "cannot replace a main figure")

    pay = lambda b, x: b["V"] * np.cumprod(1 - x * b["turn"], axis=1)                 # noqa: E731
    b3 = {"V": keep3["V0"], "turn": keep3["turn"]}
    add("as planned", pay(b3, cost), S1, R1, b3["V"], S0)
    add("as planned, before costs", b3["V"], S0, R0, b3["V"], S0)
    if CFG["checks"]["redraw_every_date"]:
        b = run(pl, choices(pl, c["slice"], draws, [seed, 1], 3, redraw=True), "random", 3, draws=draws)
        add("redrawn at every date, before costs", b["V"], S0, R0, b["V"], S0)        # these books trade far more: after costs the real three would look good for that alone
    if name in CFG["checks"]["double_cost"]:
        add("double cost", pay(b3, 2 * cost), pay(books["slice"], 2 * cost), pay(books["real"], 2 * cost), b3["V"], S0)
    if name in CFG["checks"]["slice_fifth"]:
        s5 = choices(pl, CFG["checks"]["slice_fifth"][name], draws, [seed, 2], 3)
        b, w = run(pl, s5, "random", 3, draws=draws), run(pl, s5, "slice")
        add("slice of a fifth", pay(b, cost), pay(w, cost), R1, b["V"], w["V"])
    if CFG["checks"]["without_best_name"]:
        hb = run(pl, sel, "random", 3, draws=draws, best=True)["best"]
        b, r = run(pl, sel, "random", 3, draws=draws, ban=hb), run(pl, sel, "real", 3, ban=books["real"]["best"])
        add("without the most helpful name, before costs", b["V"], S0, r["V"], b["V"], S0)
    rep.table(f"{name}_checks", pd.DataFrame(rows), f"{name}: checks after the figures, three names, {kind}, {full}")


def joined(rep: Report, res: dict) -> None:
    rep.table("against_plan", pd.DataFrame([x for r in res.values() for x in r["compare"]]), "against section 7 of the plan; named = off by more than a third")
    sc = {k: r["score"]["score"] for k, r in res.items()}
    j = sum(sc.values()) / len(sc) ** 0.5
    R = CFG["reading"]
    rep.say(f"\n### the order inside the slice\nscores {({k: round(x, 2) for k, x in sc.items()})}; joined {j:.2f}, needed {R['joined_score']}: {'more than luck' if j >= R['joined_score'] else 'not shown'}; "
            f"single places from {R['single_place_score']}: {[k for k, x in sc.items() if x >= R['single_place_score']] or 'none'}")


def version(name: str) -> str:
    """The state of the data a real run read, for its rows."""
    if name != "stocks":
        return {"industries": "ext/french, CRSP vintage 202610", "countries": "ext/jkp, files of 2026-11"}[name]
    sys.path.insert(0, str(ROOT))
    from quantdesk import data_version

    return "S&P 500 members (stock_join and us_panel), " + " ".join(data_version.current(x, None).code for x in ("daily", "us_stocks_delisted", "us_panel"))


def counts() -> None:
    """Numbers of names only; ranks nothing and prints no return."""
    for name in CFG["places"]:
        pl = load_real(name)
        n = pd.DataFrame({"year": [pl.days[pl.ends[m]].year for m in pl.signals], "can": [int(np.isfinite(pl.past(m)).sum()) for m in pl.signals]})
        x = n.groupby("year").can.agg(["min", "max"])
        print(name, "dates", len(pl.signals), pl.days[pl.fills[0]].date(), "first mark", pl.days[pl.marks[0]].date(), "last", pl.days[pl.marks[-1]].date(), "marks", len(pl.marks), "| spans", pl.periods())
        print("  rankable by year", {int(i): (int(a), int(b)) for i, a, b in x.itertuples() if i % 5 == 1 or i == 2021})
        if name == "stocks":
            last = np.array([np.flatnonzero(z)[-1] if z.any() else -1 for z in pl.real.T])
            dead: dict[int, int] = {}
            for j, m in enumerate(pl.signals):
                b = pl.fills[j + 6] if j + 6 < len(pl.fills) else len(pl.days) - 1
                k = int((np.isfinite(pl.past(m)) & (last < b) & (last < len(pl.days) - 1)).sum())
                dead[pl.days[pl.ends[m]].year] = dead.get(pl.days[pl.ends[m]].year, 0) + k
            print("  rankable names whose series ends while a book of that date runs, by year of the choice", dead)
            print("  sectors known", int((pl.sector != "").sum()), "of", len(pl.sector), "| loss table of the loader:", pl.paid)
        elif pl.sector is not None:
            print("  groups known", int((pl.sector != "").sum()), "of", len(pl.sector))


def main() -> None:
    source = sys.argv[1]
    if source == "counts":
        return counts()
    if source not in ("made-up", "real"):
        raise SystemExit(__doc__)
    made = source == "made-up"
    only = sys.argv[2] if len(sys.argv) > 2 else ""                                    # one place again, after a fault in it alone
    rep = Report(OUT / ("made_up" if made else "real"), only)
    res = {}
    for name in [only] if only else CFG["places"]:
        t = time.time()
        pl = load_made_up(name) if made else load_real(name)
        res[name] = screen(pl, rep, CFG["draws"], CFG["seed"])
        print(f"[{name} took {time.time() - t:.0f} s]", flush=True)
    for name in CFG["places"]:
        if name not in res:                                                             # finished before, read back
            o, a = pd.read_csv(rep.folder / f"{name}_order.csv"), pd.read_csv(rep.folder / "against_plan.csv")
            res[name] = {"score": {"score": float(o.score.iloc[0])}, "compare": a[a.place == name].to_dict("records")}
    joined(rep, {k: res[k] for k in CFG["places"]})
    rows = pd.DataFrame(rep.trials)
    rows["dataset"] = rows["dataset"] + ": " + rows["dataset"].map(lambda x: "made up" if made else version(x))
    now = dt.datetime.now(dt.UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    rows.insert(0, "member", "quant")
    rows.insert(0, "round", "momentum-r01")
    rows.insert(0, "timestamp", now)
    rows.to_csv(rep.folder / f"trial_rows{only and '_' + only}.csv", index=False)
    rep.say(f"\nrows: {int((rows.purpose == 'main').sum())} main, {int((rows.purpose == 'check').sum())} checks")
    if not made:
        with (HERE / "trials.csv").open("a", newline="") as f:
            csv.writer(f, lineterminator="\n").writerows(rows.to_numpy().tolist())


if __name__ == "__main__":
    main()
