"""Independent recomputation of two cards of models-r10 (industry companies, cheap winners).

Own loader and own account, written from the sheets and the fixed readings only. Prints statistics
only; no name of a share leaves the program.
    python scripts/research_center.py run -- python \
        scripts/research/center/models/check/r10_check_shares.py OUT.json
"""

from __future__ import annotations

import glob
import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
from scipy import stats

STORE = Path(os.environ["QUANTDESK_STORE"])
EXT = STORE / "ext"
END = pd.Timestamp("2021-12-31")
JUMP, HUGE, NOVOL, OTC = 1, 4, 8, 16
BAD = JUMP | HUGE | NOVOL | OTC
CPI = dict(
    zip(
        range(1998, 2022),
        [163.0, 166.6, 172.2, 177.1, 179.9, 184.0, 188.9, 195.3, 201.6, 207.3, 215.3, 214.5]
        + [218.1, 224.9, 229.6, 233.0, 236.7, 237.0, 240.0, 245.1, 251.1, 255.7, 258.8, 271.0],
        strict=True,
    )
)
FF48 = dict(
    zip(
        [
            "Agriculture", "Food Products", "Candy & Soda", "Beer & Liquor", "Tobacco Products",
            "Recreation", "Entertainment", "Printing and Publishing", "Consumer Goods", "Apparel",
            "Healthcare", "Medical Equipment", "Pharmaceutical Products", "Chemicals",
            "Rubber and Plastic Products", "Textiles", "Construction Materials", "Construction",
            "Steel Works Etc", "Fabricated Products", "Machinery", "Electrical Equipment",
            "Automobiles and Trucks", "Aircraft", "Shipbuilding Railroad Equipment", "Defense",
            "Precious Metals", "Non-Metallic and Industrial Metal Mining", "Coal",
            "Petroleum and Natural Gas", "Utilities", "Communication", "Personal Services",
            "Business Services", "Computers", "Electronic Equipment",
            "Measuring and Control Equipment", "Business Supplies", "Shipping Containers",
            "Transportation", "Wholesale", "Retail", "Restaraunts Hotels Motels", "Banking",
            "Insurance", "Real Estate", "Trading", "Almost Nothing",
        ],
        "Agric Food Soda Beer Smoke Toys Fun Books Hshld Clths Hlth MedEq Drugs Chems Rubbr Txtls "
        "BldMt Cnstr Steel FabPr Mach ElcEq Autos Aero Ships Guns Gold Mines Coal Oil Util Telcm "
        "PerSv BusSv Comps Chips LabEq Paper Boxes Trans Whlsl Rtail Meals Banks Insur RlEst Fin "
        "Other".split(),
        strict=True,
    )
)  # fmt: skip


class Panel:
    def __init__(self):
        lines = pd.read_parquet(EXT / "sharadar/panel/lines.parquet")
        lines = lines[lines.common & ~lines.unit & ~lines.blank_cheque].sort_values("sec")
        self.L = lines.set_index("sec")
        self.secs = self.L.index.to_numpy()
        n = len(self.secs)
        days, blocks = [], []
        cols = ["date", "sec", "ret", "price", "usd", "mark", "primary", "exch"]
        for y in range(1998, 2022):
            x = pq.read_table(EXT / f"sharadar/panel/days/{y}.parquet", columns=cols).to_pandas(
                date_as_object=False
            )
            d = np.unique(x.date.to_numpy())
            x = x[np.isin(x.sec.to_numpy(), self.secs)]
            i = np.searchsorted(d, x.date.to_numpy())
            k = np.searchsorted(self.secs, x.sec.to_numpy())
            b = {
                "row": np.zeros((len(d), n), bool),
                "ret": np.full((len(d), n), np.nan, np.float32),
                "price": np.full((len(d), n), np.nan, np.float32),
                "usd": np.zeros((len(d), n), np.float32),
                "mark": np.zeros((len(d), n), np.uint8),
                "primary": np.zeros((len(d), n), bool),
                "exch": np.full((len(d), n), 3, np.int8),
            }
            b["row"][i, k] = True
            for c in ("ret", "price", "mark", "primary"):
                b[c][i, k] = x[c].to_numpy()
            b["usd"][i, k] = np.nan_to_num(x.usd.to_numpy())
            code = x.exch.map({"NYSE": 0, "NASDAQ": 1, "NYSEMKT": 2}).fillna(3)
            b["exch"][i, k] = code.to_numpy().astype(np.int8)
            days.append(d)
            blocks.append(b)
        self.days = pd.DatetimeIndex(np.concatenate(days))
        assert self.days[-1] <= END
        for c in list(blocks[0]):
            setattr(self, c, np.concatenate([b.pop(c) for b in blocks]))
        self.div = np.ones(len(self.days))
        for day, v in (("1990-01-01", 2.0), ("2001-02-01", 1.8), ("2002-01-01", 1.6),
                       ("2004-01-01", 1.0)):  # fmt: skip
            self.div[self.days >= day] = v
        s = pd.Series(np.arange(len(self.days)), self.days)
        self.ends = s.groupby([self.days.year, self.days.month]).last().to_numpy()
        e = pd.read_parquet(EXT / "sharadar/panel/ends.parquet").set_index("sec")
        self.paid = e.sharadar_reason_v1.reindex(self.secs).fillna(np.nan).to_numpy()
        self.last = np.array([self.days.searchsorted(d) for d in self.L["last"]])
        self.ended = self.L.ended.to_numpy(bool)
        self._dol, self._cost = {}, {}

    def dollars(self, t):
        if t not in self._dol:
            u = self.usd[t - 62 : t + 1].astype(np.float64)
            div = self.div[t - 62 : t + 1, None]
            u = np.where(self.exch[t - 62 : t + 1] == 1, u / div, u)
            self._dol[t] = np.median(u, axis=0)
        return self._dol[t]

    def pool(self, t):
        return self.row[t] & self.primary[t] & (self.exch[t] < 3)

    def cost(self, d):
        """Half spread a side (a fraction) of every line on day d, sheet rule R6."""
        if d not in self._cost:
            y = self.days[d].year
            usd = self.dollars(d)
            pool = np.flatnonzero(self.pool(d))
            rank = np.full(len(self.secs), 10**6)
            rank[pool[np.argsort(-usd[pool], kind="stable")]] = np.arange(1, len(pool) + 1)
            col = 0 if y <= 2000 else 1 if y <= 2002 else 2 if y <= 2005 else 3 if y <= 2007 else 4
            col = col if y <= 2009 else 5
            a = [20, 12, 5, 3.5, 6, 3][col]
            b = [35, 20, 8, 5.5, 10, 5][col]
            c = [60, 35, 15, 12, 22, 11][col]
            bp = np.where(rank <= 500, a, np.where(rank <= 1000, b, c)).astype(float)
            real = usd / (CPI[y] / CPI[2021])
            small = real < 2e6
            if y <= 2000:
                scaled = [133, 95, 71, 55]
            elif y <= 2002:
                scaled = [89, 68, 61, 49]
            else:
                scaled = [0, 0, 0, 0]
            band = np.searchsorted([2.5e5, 5e5, 1e6], real, side="right")
            bp = np.where(small, np.maximum(42.0, np.array(scaled)[band]), bp)
            self._cost[d] = bp / 1e4
        return self._cost[d]


def account(P, rf, targets, first, note=None):
    """targets: fill day -> (lines, part of the stake each). Daily lead and daily cost."""
    n = len(P.days)
    lead, cost = np.zeros(n), np.zeros(n)
    held, wait = {}, {}
    note = {} if note is None else note
    note.update(no_fill=0, moved=0, endings=0, otc_sales=0, gap=0, trades=0, traded=0.0, costed=0.0)

    def pay(d, s, money):
        c = money * P.cost(d)[s]
        lead[d] -= c
        cost[d] += c
        note["trades"] += 1
        note["traded"] += money
        note["costed"] += c

    for d in range(first, n):
        for s in list(held):
            v = held[s]
            if P.ended[s] and d == P.last[s] + 1:
                lead[d] += v * (np.nan_to_num(P.paid[s]) - rf[d])
                del held[s]
                note["endings"] += 1
                continue
            if not P.row[d, s]:
                note["gap"] += 1
            r = float(np.nan_to_num(P.ret[d, s]))
            lead[d] += v * (r - rf[d])
            held[s] = v * (1 + r)
            if P.row[d, s] and P.exch[d, s] == 3 and d < n - 1:
                pay(d, s, held[s])
                del held[s]
                note["otc_sales"] += 1
        if d == n - 1:
            for s, v in held.items():
                pay(d, s, v)
            break
        if d in targets:
            new, part = targets[d]
            wait = {}
            for s in list(held):
                if s not in set(new):
                    pay(d, s, held.pop(s))
            for s in new:
                if s in held:
                    pay(d, s, abs(part - held[s]))
                    held[s] = part
                else:
                    wait[s] = (part, d + 3)
        for s in list(wait):
            part, until = wait[s]
            if P.row[d, s] and not P.mark[d, s] & BAD:
                pay(d, s, part)
                held[s] = part
                del wait[s]
                note["moved"] += d not in targets
            elif d >= until or (P.ended[s] and d >= P.last[s]):
                del wait[s]
                note["no_fill"] += 1
    return lead, cost


def bills(days):
    f = pd.read_parquet(EXT / "fx_rates/clean/fred.parquet")
    x = f[f.series == "DGS3MO"].value.dropna().sort_index()
    x.index = pd.to_datetime(x.index)
    rate = x.reindex(x.index.union(days)).ffill().reindex(days).to_numpy() / 100
    gap = np.diff(days.to_numpy()).astype("timedelta64[D]").astype(float)
    return np.concatenate([[0.0], rate[:-1] * gap / 365])


def spy_lead(days, rf, fills, first):
    x = pq.read_table(
        EXT / "sharadar/clean/funds.parquet",
        columns=["date", "closeadj"],
        filters=[("ticker", "==", "SPY"), ("date", "<=", END.date())],
    ).to_pandas(date_as_object=False)
    px = pd.Series(x.closeadj.to_numpy(float), pd.to_datetime(x.date)).sort_index()
    r = px.reindex(days).pct_change().to_numpy()
    out, v = np.zeros(len(days)), 0.0
    for d in range(first, len(days)):
        out[d] = v * (r[d] - rf[d]) if v else 0.0
        v = v * (1 + r[d]) if v else 0.0
        if d in fills:
            v = 1.0
    return out


def fall(money):
    cum = np.concatenate([[0.0], np.cumsum(money)])
    return float(np.max(np.maximum.accumulate(cum) - cum))


def judge(y, x, per_year):
    """Intercept of y on x, plain error; lead a year, ratio a year, t and its point."""
    n = len(y)
    b = np.cov(y, x, ddof=1)[0, 1] / np.var(x, ddof=1)
    a = y.mean() - b * x.mean()
    res = y - a - b * x
    s = np.sqrt(res @ res / (n - 2))
    se = s * np.sqrt(1 / n + x.mean() ** 2 / ((x - x.mean()) ** 2).sum())
    return {
        "lead_a_year": a * per_year,
        "ratio": a / s * np.sqrt(per_year),
        "t": a / se,
        "point": float(stats.t.ppf(0.95, n - 2)),
        "slope": b,
        "periods": n,
    }


def holding_years(P, frame, first, fills):
    """Gains after one fill up to the next; cost from the fill on (lead is after cost)."""
    at = [f - first for f in fills] + [len(frame) - 1]
    rows = []
    for k, (a, z) in enumerate(zip(at[:-1], at[1:], strict=True)):
        stop = z if k < len(fills) - 1 else len(frame)
        row = {}
        for lead, cost in (("b", "bc"), ("r", "rc")):
            gross = (frame[lead] + frame[cost]).iloc[a + 1 : z + 1].sum()
            row[cost] = frame[cost].iloc[a:stop].sum()
            row[lead] = gross - row[cost]
        row["s"] = frame.s.iloc[a + 1 : z + 1].sum()
        rows.append(row)
    return pd.DataFrame(rows, index=[P.days[f].year for f in fills])


def figures(P, rf, lead, cost, rival, rcost, spy, first, yearly, fills=None):
    days = P.days[first:]
    frame = pd.DataFrame(
        {"b": lead[first:], "bc": cost[first:], "r": rival[first:], "rc": rcost[first:],
         "s": spy[first:], "f": rf[first:]},
        index=days,
    )  # fmt: skip
    m = frame.groupby([days.year, days.month]).sum()
    if yearly:
        year = holding_years(P, frame, first, fills)
        z, per = year, 1
    else:
        year = m.groupby(level=0).sum()
        z, per = m, 12
    out = judge(z.b.to_numpy(), z.s.to_numpy(), per)
    hurts = z.b - z.r
    out["second_line_a_year"] = float(hurts.mean() * per)
    out["first_line"] = bool(out["t"] > out["point"])
    out["pass"] = bool(out["first_line"] and out["second_line_a_year"] > 0)
    slope = out["slope"]
    tested = z.b - slope * z.s
    out["by_year"] = {int(k): round(float(v), 4) for k, v in (year.b - slope * year.s).items()}
    out["money_a_year"] = float((m.b + m.f).mean() * 12)
    out["plain_lead_a_year"] = float(m.b.mean() * 12)
    out["rival_lead_a_year"] = float(m.r.mean() * 12)
    out["spy_lead_a_year"] = float(m.s.mean() * 12)
    out["cost_a_year"] = float(m.bc.mean() * 12)
    out["fall_money_monthly"] = fall((m.b + m.f).to_numpy())
    out["fall_money_daily"] = fall((frame.b + frame.f).to_numpy())
    out["fall_lead_monthly"] = fall(m.b.to_numpy())
    out["fall_tested_monthly"] = fall((m.b - slope * m.s).to_numpy())
    out["fall_spy_money_monthly"] = fall((m.s + m.f).to_numpy())
    twice = judge((z.b - z.bc).to_numpy(), z.s.to_numpy(), per)
    out["double_cost"] = {k: twice[k] for k in ("lead_a_year", "t")}
    best = tested.groupby(level=0).sum().idxmax()
    keep = z.index.get_level_values(0) != best
    w = judge(z.b[keep].to_numpy(), z.s[keep].to_numpy(), per)
    out["without_best_year"] = {"year": int(best), "lead_a_year": w["lead_a_year"], "t": w["t"]}
    out["months"] = len(m)
    return out, m


def industry_card(P, rf):
    x = pd.read_parquet(EXT / "french/clean/48_industry_portfolios__vw_returns_monthly.parquet")
    order = list(dict.fromkeys(x.series))
    fr = x.pivot(columns="series", values="value")[order]
    fr.index = pd.PeriodIndex(pd.to_datetime(fr.index), freq="M")
    fr = fr.loc[:pd.Period("2021-12", "M")]
    t = pd.read_parquet(EXT / "sharadar/clean/tickers.parquet")
    t = t[t.table == "stocks"].drop_duplicates("permaticker").set_index("permaticker")
    name = t.famaindustry.reindex(P.secs)
    unknown = sorted(set(name.dropna()) - set(FF48))
    assert not unknown, unknown
    ind = np.array([order.index(FF48[v]) if isinstance(v, str) else -1 for v in name])
    rng = np.random.default_rng(20261231)
    book, rival, chosen, picks = {}, {}, {}, {}
    info = dict(ties=0, ties_at_edge=0, idle_parts=0)
    a, b = pd.Timestamp("1998-12-01"), pd.Timestamp("2021-12-01")
    ends = [e for e in P.ends if a <= P.days[e] < b]
    for e in ends:
        m = P.days[e].to_period("M")
        k = fr.index.get_loc(m)
        ranks = []
        for h in (1, 3, 6, 9, 12):
            comp = (1 + fr.iloc[k - h + 1 : k + 1]).prod(min_count=h) - 1
            ranks.append(comp.rank())
        score = pd.concat(ranks, axis=1).mean(axis=1).to_numpy()
        srt = np.sort(score)[::-1]
        info["ties_at_edge"] += bool(np.isclose(srt[4], srt[5]))
        top = np.lexsort((rng.random(48), -score))[:5]
        usd = P.dollars(e)
        ok = P.pool(e) & ((P.mark[e] & BAD) == 0)
        three = {}
        for j in range(48):
            u = np.flatnonzero(ok & (ind == j))
            three[j] = list(u[np.argsort(-usd[u], kind="stable")][:3])
        mine = []
        for j in top:
            if len(three[j]) < 3:
                info["idle_parts"] += 3
                continue
            mine += three[j]
        all_ = [s for j in range(48) if len(three[j]) == 3 for s in three[j]]
        book[e + 1] = (mine, 1 / 15)
        rival[e + 1] = (all_, 1 / len(all_))
        chosen[m] = list(top)
        picks[e] = (mine, all_)
    first = ends[0] + 1
    note, rnote = {}, {}
    lead, cost = account(P, rf, book, first, note)
    rlead, rcost = account(P, rf, rival, first, rnote)
    spy = spy_lead(P.days, rf, set(book), first)
    out, m = figures(P, rf, lead, cost, rlead, rcost, spy, first, yearly=False)
    sizes = [len(v[1]) for v in picks.values()]
    out.update(renewals=len(book), rival_names_mean=float(np.mean(sizes)))
    out["book_account"] = note
    out["mean_cost_bp"] = 1e4 * note["costed"] / note["traded"]
    out.update(info)
    out["look_ahead"] = industry_leak(P, fr, order, ind, t, chosen, picks)
    return out, m


def industry_leak(P, fr, order, ind, t, chosen, picks):
    """Diagnostics only: who carries no code, how often today's code differs from the code of the
    day, and how far the shares stand from their published industry."""
    out = {}
    miss = {"ended": [0, 0], "alive": [0, 0]}
    for e in picks:
        pool = np.flatnonzero(P.pool(e))
        top = pool[np.argsort(-P.dollars(e)[pool], kind="stable")][:500]
        for s in top:
            k = "ended" if P.ended[s] else "alive"
            miss[k][0] += ind[s] < 0
            miss[k][1] += 1
    out["top500_without_code"] = {k: a / b for k, (a, b) in miss.items()}

    # one industry a SIC code, as the ticker table's commonest answer
    z = t.dropna(subset=["siccode", "famaindustry"])
    modal = z.groupby(z.siccode.astype(int)).famaindustry.agg(lambda v: v.mode().iloc[0])
    out["shares_whose_code_is_not_the_commonest_of_their_sic"] = float(
        (z.famaindustry != z.siccode.astype(int).map(modal)).mean()
    )
    files = sorted(glob.glob(str(
        EXT / "sec_fundamentals/raw/ZipLime__company-fundamentals/data/filings/*/*.parquet"
    )))  # fmt: skip
    f = pd.concat(
        [pq.read_table(p, columns=["cik", "accepted_at", "sic", "form"]).to_pandas() for p in files]
    )
    f = f[f.form.isin(["10-K", "10-Q"]) & f.sic.notna()]
    f["when"] = f.accepted_at.dt.tz_localize(None)
    f = f[f.when <= END].sort_values("when")
    by = {int(c): (g.when.to_numpy(), g.sic.astype(int).to_numpy()) for c, g in f.groupby("cik")}
    today = pd.to_numeric(P.L.sic, errors="coerce").to_numpy()

    def sic_then(s, day):
        c = P.L.company.iloc[s]
        if not c.startswith("c") or int(c[1:]) not in by:
            return None
        when, sic = by[int(c[1:])]
        i = np.searchsorted(when, np.datetime64(day))
        return int(sic[i - 1]) if i else None

    rows = []
    for e, (mine, all_) in picks.items():
        day = P.days[e]
        nxt = day.to_period("M") + 1
        for who, lst in (("book", mine), ("rival", all_)):
            for s in lst:
                # the share's calendar month after the decision, against its published industry
                a = e + 1
                b = P.days.searchsorted(nxt.to_timestamp("M") + pd.Timedelta(days=1)) - 1
                r = np.nan_to_num(P.ret[a : b + 1, s].astype(float))
                got = np.prod(1 + r) - 1
                if P.ended[s] and P.last[s] < b:
                    got = (1 + got) * (1 + np.nan_to_num(P.paid[s])) - 1
                then = sic_then(s, day)
                differs = None
                if then is not None and np.isfinite(today[s]):
                    differs = bool(then != int(today[s]))
                other = None
                if then is not None and np.isfinite(today[s]) and then in modal.index:
                    now = modal.get(int(today[s]))
                    other = bool(now is not None and modal[then] != now)
                rows.append((who, day.year, e, got - fr.loc[nxt].iloc[ind[s]], differs, other))
    cols = ["who", "year", "day", "gap", "sic_differs", "ind_differs"]
    d = pd.DataFrame(rows, columns=cols)
    g = d.groupby(["who", "year"]).gap.mean()
    for who in ("book", "rival"):
        x = d[d.who == who]
        month = len(x) / len(picks)
        for a, b, label in ((1999, 2009, "t_1999_2009"), (1999, 2021, "t_all")):
            q = x[x.year.between(a, b)]
            by = q.groupby("day").gap.mean()
            out[f"{who}_gap_{label}"] = float(by.mean() / by.std() * np.sqrt(len(by)))
        out[f"{who}_shares_less_own_industry_a_year"] = float(x.gap.mean() * 12)
        out[f"{who}_shares_less_own_industry_1999_2009"] = float(g[who].loc[:2009].mean() * 12)
        out[f"{who}_shares_less_own_industry_2010_2021"] = float(g[who].loc[2010:].mean() * 12)
        late = x[x.year >= 2010]
        known = late.dropna(subset=["sic_differs"])
        out[f"{who}_2010on_with_sic_of_the_day"] = len(known) / len(late)
        out[f"{who}_2010on_sic_of_the_day_differs"] = float(known.sic_differs.astype(float).mean())
        kn = late.dropna(subset=["ind_differs"])
        out[f"{who}_2010on_industry_would_differ"] = float(kn.ind_differs.astype(float).mean())
        for flag, label in ((True, "differs"), (False, "same")):
            q = kn[kn.ind_differs == flag]
            out[f"{who}_2010on_gap_a_year_where_{label}"] = float(q.gap.mean() * 12)
        out[f"{who}_names_a_month"] = month
    french = pd.Series(
        {m + 1: fr.loc[m + 1].iloc[top].mean() - fr.loc[m + 1].mean() for m, top in chosen.items()}
    )
    out["published_five_less_all48_a_year"] = float(french.mean() * 12)
    out["published_five_less_all48_t"] = float(french.mean() / french.std() * np.sqrt(len(french)))
    return out


def figures_of_filings():
    base = EXT / "sec_fundamentals/raw/ZipLime__company-fundamentals/data/fundamentals_wide"
    cols = [
        "cik", "accession_number", "period_end", "period_kind", "form", "accepted_at", "currency",
        "shares_outstanding_quality", "revenue", "eps_basic", "eps_diluted", "shares_outstanding",
    ]  # fmt: skip
    parts = []
    for y in range(2008, 2022):
        for p in sorted(glob.glob(str(base / f"period_year={y}/*.parquet"))):
            x = pq.read_table(p, columns=cols).to_pandas()
            x = x[x.accepted_at < pd.Timestamp("2021-01-01", tz="UTC")]
            x = x[x.shares_outstanding.notna() | x.form.isin(["10-K", "10-K405"])]
            parts.append(x)
    x = pd.concat(parts, ignore_index=True)
    x["cik"] = x.cik.astype(int)
    x["when"] = x.accepted_at.dt.tz_convert("America/New_York").dt.tz_localize(None)
    x["end"] = pd.to_datetime(x.period_end)
    return x


def annual_of(g):
    """(revenue, eps now, eps before) from one filing's full-year rows, or None."""
    g = g[(g.currency == "USD") & (g.period_kind == "year")]
    if g.empty:
        return None
    last = g.end.max()
    now = g[g.end == last]
    gap = (last - g.end).dt.days
    old = g[(gap >= 345) & (gap <= 385)]
    if old.empty:
        return None

    def first(a, c):
        v = a[c].dropna()
        return float(v.iloc[0]) if len(v) else np.nan

    rev = first(now, "revenue")
    for c in ("eps_diluted", "eps_basic"):
        a, b = first(now, c), first(old, c)
        if np.isfinite(a) and np.isfinite(b):
            return (rev, a, b) if np.isfinite(rev) else None
    return None


def cheap_card(P, rf):
    x = figures_of_filings()
    ann = x[x.form.isin(["10-K", "10-K405"])]
    bad = ["invalid", "understated_1e3", "understated_1e6", "inconsistent"]
    sh = x[x.shares_outstanding.notna() & ~x.shares_outstanding_quality.isin(bad)]
    cik = np.array([int(c[1:]) if c.startswith("c") else -1 for c in P.L.company])
    symbols = P.L.symbol.to_numpy()
    known = set(x.cik)
    want = sorted({symbols[i] for i in np.flatnonzero(np.isin(cik, list(known)))})
    px = pq.read_table(
        EXT / "sharadar/clean/stocks.parquet",
        columns=["ticker", "date", "close", "closeunadj"],
        filters=[("ticker", "in", want), ("date", ">=", pd.Timestamp("2008-01-01").date()),
                 ("date", "<=", pd.Timestamp("2020-12-31").date())],
    ).to_pandas(date_as_object=False)  # fmt: skip
    px["factor"] = px.closeunadj / px.close
    px["date"] = px.date.astype("datetime64[ns]")
    factor = {
        k: (g.date.to_numpy(), g.factor.to_numpy())
        for k, g in px.sort_values("date").groupby("ticker", observed=True)
    }

    def at(s, day):
        d, f = factor[symbols[s]]
        i = np.searchsorted(d, np.datetime64(day, "ns"), side="right") - 1
        return f[max(i, 0)]

    book, rival, counts = {}, {}, {}
    for y in range(2012, 2021):
        t = P.ends[(P.days[P.ends].year == y) & (P.days[P.ends].month == 12)][0]
        cut = P.days[t] + pd.Timedelta(hours=16)
        a = ann[ann.when < cut]
        latest = a.sort_values("when").groupby("cik").accession_number.last()
        a = a[a.accession_number.isin(set(latest))]
        a = a[a.accession_number == a.cik.map(latest)]
        figs = {c: annual_of(g) for c, g in a.groupby("cik")}
        figs = {c: v for c, v in figs.items() if v is not None}
        s = sh[sh.when < cut].sort_values(["when", "end"]).groupby("cik").tail(1)
        s = dict(zip(s.cik, zip(s.shares_outstanding, s.when, strict=True), strict=True))
        u = np.flatnonzero(P.pool(t) & ((P.mark[t] & BAD) == 0))
        c = {"listed": len(u), "figures": 0, "shares": 0}
        rows = []
        for i in u:
            k = cik[i]
            c["figures"] += k in figs
            c["shares"] += k in s
            if k not in figs or k not in s or not all(P.row[t - h, i] for h in (63, 126, 252)):
                continue
            number, when = s[k]
            moved = number * at(i, when.normalize()) / at(i, P.days[t])
            value = moved * float(P.price[t, i])
            if not value > 175e6:
                continue
            rise = [np.prod(1 + np.nan_to_num(P.ret[t - h + 1 : t + 1, i].astype(float))) - 1
                    for h in (63, 126, 252)]  # fmt: skip
            rev, now, before = figs[k]
            ok = rev > 0 and value < 1.5 * rev and now > before and rise[0] > 0 and rise[1] > 0
            rows.append((i, ok, rise[2]))
        d = pd.DataFrame(rows, columns=["i", "ok", "rise"])
        top = d[d.ok].sort_values("rise", ascending=False, kind="stable").head(50)
        c.update(with_figures_over_175m=len(d), passing=int(d.ok.sum()), chosen=len(top))
        counts[y] = c
        book[t + 1] = (list(top.i), 1 / len(top))
        rival[t + 1] = (list(d.i), 1 / len(d))
    first = min(book)
    note, rnote = {}, {}
    lead, cost = account(P, rf, book, first, note)
    rlead, rcost = account(P, rf, rival, first, rnote)
    spy = spy_lead(P.days, rf, set(book), first)
    out, m = figures(P, rf, lead, cost, rlead, rcost, spy, first, True, sorted(book))
    out.update(counts=counts, book_account=note, mean_cost_bp=1e4 * note["costed"] / note["traded"])
    return out, m


def raw_check(P, rf):
    """A few values of the loader against the vendor's own file."""
    rng = np.random.default_rng(7)
    t = len(P.days) - 800
    some = rng.choice(np.flatnonzero(P.pool(t)), 25, replace=False)
    sym = P.L.symbol.to_numpy()[some]
    x = pq.read_table(
        EXT / "sharadar/clean/stocks.parquet",
        columns=["ticker", "date", "closeadj", "closeunadj", "close", "volume"],
        filters=[("ticker", "in", list(sym)), ("date", "<=", P.days[t].date()),
                 ("date", ">=", P.days[t - 5].date())],
    ).to_pandas(date_as_object=False)  # fmt: skip
    worst = dict(ret=0.0, price=0.0, usd=0.0, n=0)
    for i, s in zip(some, sym, strict=True):
        g = x[x.ticker == s].sort_values("date")
        if len(g) < 2:
            continue
        r = g.closeadj.iloc[-1] / g.closeadj.iloc[-2] - 1
        worst["ret"] = max(worst["ret"], abs(r - float(P.ret[t, i])))
        worst["price"] = max(worst["price"], abs(g.closeunadj.iloc[-1] / P.price[t, i] - 1))
        usd = g.close.iloc[-1] * g.volume.iloc[-1]
        worst["usd"] = max(worst["usd"], abs(usd / max(P.usd[t, i], 1) - 1))
        worst["n"] += 1
    return worst


def plain(o):
    if isinstance(o, dict):
        return {str(k): plain(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [plain(v) for v in o]
    if isinstance(o, np.generic):
        o = o.item()
    return round(o, 5) if isinstance(o, float) else o


def main():
    target = Path(sys.argv[1])
    P = Panel()
    rf = bills(P.days)
    out = {"raw_check": raw_check(P, rf)}
    for key, card in (("mo_industry_companies", industry_card),
                      ("ma_cheap_winners_fund", cheap_card)):  # fmt: skip
        out[key], months = card(P, rf)
        months.to_csv(target.parent / f"{key}_months.csv")
        target.write_text(json.dumps(plain(out), indent=1))
        print(key, json.dumps(plain(out[key]), indent=1))
    print("raw", out["raw_check"])


if __name__ == "__main__":
    main()
