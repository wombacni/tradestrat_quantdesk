"""models-r10, five looks on US shares (cards 1, 5, 7, 9, 10 of notes/models-r10_sheets.md).

    python r10_shares.py <card> --count | --run [--further '<the fault>']

Here: loader, the renewed book, the result, thin, industry, cheap and the command line. Offering
and breakouts are in r10_share_cases.py. Every function but the loaders works on arrays; no store
needed.

Readings (the plainest, where the sheets leave it open):
 1. No signal and no purchase on a day marked JUMP, HUGE, NOVOL or OTC (`BAD` of r05_count). A new
    purchase marked at t+1 moves up to three sessions on, else it is dropped. Sales and the
    re-weighting of shares already held are done at t+1 as they come.
 2. An ending paid by the panel is no trade (no cost); a line gone over the counter is sold at that
    close with cost; what is still held on the last day of the look is sold there with cost.
 3. Rank and dollars for a cost are those of the day of the trade.
 4. Money of the account = lead + the T-bill on the whole stake; its largest loss is by `drop`.
 5. thin: decisions December 2011 to November 2021. "January" is the renewal filled in January
    (decided in December). Best sixth = the list's count / 6, rounded. The list to compare with is
    renewed in January and only the difference of each share's weight is traded. The 1.3 bp of the
    hedge is charged in every month with a position, on the full amount.
 6. industry: ties in the mean rank of industries by lot (seed 20261231); an industry with fewer
    than three shares leaves its part idle; today's industry code, lines without one are never
    bought.
 7. cheap: decisions December 2012 to December 2020. Annual figures: latest 10-K or 10-K405 (no
    amendment) accepted before 16:00 New York on the decision day; its latest full year and the one
    345 to 385 days before, both in USD; diluted earnings a share, else basic. Shares outstanding:
    latest filing of any kind with a figure not flagged invalid, understated or inconsistent; moved
    over splits from the day of acceptance. 175 million in dollars of the day. Fewer than 50
    passing: equal parts of those. Trading at a renewal is booked in the year that begins there.
    SPY is held the way the book is: bought at each January fill and left for the year.
    "Have the figures" includes a price 63, 126 and 252 sessions back, for the comparison too.
"""

from __future__ import annotations

import json
import sys
from collections import defaultdict
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.compute as pac
import pyarrow.parquet as pq

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]
import r05_count as c5  # noqa: E402
import r05_thin as t5  # noqa: E402
import r10_common as c  # noqa: E402

w = c5.w
BAD = c5.BAD
HEDGE = 1.3e-4
CASES_FILE = HERE / "r10_share_cases.py"
CARDS = [
    "ml_us_thin_shares",
    "mo_industry_companies",
    "ma_offering_short",
    "ma_cheap_winners_fund",
    "ma_sold_breakouts",
]

# the codes of the sharadar ticker table (its spelling) and of the 48 published industries
FRENCH = {
    "Agriculture": "Agric",
    "Food Products": "Food",
    "Candy & Soda": "Soda",
    "Beer & Liquor": "Beer",
    "Tobacco Products": "Smoke",
    "Recreation": "Toys",
    "Entertainment": "Fun",
    "Printing and Publishing": "Books",
    "Consumer Goods": "Hshld",
    "Apparel": "Clths",
    "Healthcare": "Hlth",
    "Medical Equipment": "MedEq",
    "Pharmaceutical Products": "Drugs",
    "Chemicals": "Chems",
    "Rubber and Plastic Products": "Rubbr",
    "Textiles": "Txtls",
    "Construction Materials": "BldMt",
    "Construction": "Cnstr",
    "Steel Works Etc": "Steel",
    "Fabricated Products": "FabPr",
    "Machinery": "Mach",
    "Electrical Equipment": "ElcEq",
    "Automobiles and Trucks": "Autos",
    "Aircraft": "Aero",
    "Shipbuilding Railroad Equipment": "Ships",
    "Defense": "Guns",
    "Precious Metals": "Gold",
    "Non-Metallic and Industrial Metal Mining": "Mines",
    "Coal": "Coal",
    "Petroleum and Natural Gas": "Oil",
    "Utilities": "Util",
    "Communication": "Telcm",
    "Personal Services": "PerSv",
    "Business Services": "BusSv",
    "Computers": "Comps",
    "Electronic Equipment": "Chips",
    "Measuring and Control Equipment": "LabEq",
    "Business Supplies": "Paper",
    "Shipping Containers": "Boxes",
    "Transportation": "Trans",
    "Wholesale": "Whlsl",
    "Retail": "Rtail",
    "Restaraunts Hotels Motels": "Meals",
    "Banking": "Banks",
    "Insurance": "Insur",
    "Real Estate": "RlEst",
    "Trading": "Fin",
    "Almost Nothing": "Other",
}
assert len(FRENCH) == len(set(FRENCH.values())) == 48


# ---------------------------------------------------------------- the panel
class Data(c5.Data):
    """r05_count's panel as matrices with what these looks need; `dollars` is inherited. P has days,
    row, ret, price, usd, mark, primary, exch, ends and, where asked, member."""

    def __init__(self, P, ended, last, paid, sector=None, industry=None, cik=None, symbol=None):
        n = P.row.shape[1]
        self.P = P
        self.ended, self.last = np.asarray(ended, bool), np.asarray(last, int)
        self.paid = np.asarray(paid, float)
        self.sector = np.zeros(n, int) if sector is None else np.asarray(sector)
        self.industry = np.full(n, "", object) if industry is None else np.asarray(industry)
        self.cik = np.full(n, -1) if cik is None else np.asarray(cik)
        self.symbol = None if symbol is None else np.asarray(symbol)
        self.div = np.ones(len(P.days))
        for d, v in c5.DIV:
            self.div[P.days >= d] = v
        self._usd: dict = {}

    def usd63(self, t: int) -> np.ndarray:
        """Middle dollars of 63 sessions to t, Nasdaq divided before 2004."""
        return self._ranked(t)[0]

    def _ranked(self, t: int):
        if t not in self._usd:
            assert t >= 62, "no 63 sessions before this day"
            usd = self.dollars(t).astype(np.float32)
            self._usd[t] = usd, np.sort(usd[self.listed(t)])
        return self._usd[t]

    def listed(self, t: int) -> np.ndarray:
        P = self.P
        return P.row[t] & P.primary[t] & (P.exch[t] < 3)

    def clean(self, t: int) -> np.ndarray:
        return self.P.mark[t] & BAD == 0

    def deflator(self, t: int) -> float:
        return c5.CPI[self.P.days[t].year] / c5.CPI[2021]

    def rank(self, t: int, cols) -> np.ndarray:
        """1 + the number of common primary lines on an exchange that trade more dollars."""
        usd, pool = self._ranked(t)
        return 1 + len(pool) - np.searchsorted(pool, usd[cols], side="right")

    def side(self, t: int, cols) -> np.ndarray:
        """Cost of one side of these lines on day t."""
        usd21 = self.usd63(t)[cols] / self.deflator(t)
        return c.side_cost(self.P.days[t].year, self.rank(t, cols), usd21)

    def fill_day(self, col: int, f: int, most: int = 3) -> int:
        """The first day from f, at most `most` later, with a price and no mark; -1: none."""
        P = self.P
        for d in range(f, min(f + most + 1, len(P.days))):
            if P.row[d, col] and not P.mark[d, col] & BAD:
                return d
        return -1

    def booked(self, cols) -> np.ndarray:
        """The session on which the ending of a line is paid; -1: no ending inside the data."""
        cols = np.asarray(cols)
        inside = self.ended[cols] & (self.last[cols] < len(self.P.days) - 1)
        return np.where(inside, self.last[cols] + 1, -1)

    def returns(self, cols) -> np.ndarray:
        """Daily returns without gaps, the ending booked the session after the last price."""
        R = np.nan_to_num(self.P.ret[:, cols]).astype(np.float32)
        b = self.booked(cols)
        k = np.flatnonzero(b >= 0)
        R[b[k], k] = np.nan_to_num(self.paid[np.asarray(cols)[k]])
        return R


def load(first: str, end: str = "2021-12-31", member: bool = False) -> Data:
    """Common shares of the checked panel from `first` to `end`; nothing later is read."""
    assert pd.Timestamp(end) <= c.US_END
    L = w.lines()
    L = L[L.common & ~L.unit & ~L.blank_cheque]
    L = L[(L["last"] >= pd.Timestamp(first)) & (L["first"] <= pd.Timestamp(end))]
    need = ("ret", "price", "usd", "mark", "primary", "exch") + (("member",) if member else ())
    P = w.Wide(L.sec.to_numpy(), first=first, last=end, need=need)
    assert P.days[-1] <= pd.Timestamp(end)
    L = L.set_index("sec").loc[P.secs]
    e = pd.read_parquet(
        w.panel.store() / "panel/ends.parquet", columns=["sec", "last", "sharadar_reason_v1"]
    )
    e = e[e["last"] <= pd.Timestamp(end)].set_index("sec")
    t = pd.read_parquet(
        w.panel.store() / "clean/tickers.parquet",
        columns=["table", "permaticker", "famaindustry"],
    )
    t = t[t.table == "stocks"].drop_duplicates("permaticker").set_index("permaticker")
    names = t.famaindustry.reindex(P.secs)
    assert set(names.dropna()) <= set(FRENCH), "an industry without a name in FRENCH"
    cik = L.company.str.extract(r"^c(\d+)$")[0]
    return Data(
        P,
        ended=L.ended.to_numpy(bool) & (L["last"] <= pd.Timestamp(end)).to_numpy(),
        last=np.searchsorted(P.days.to_numpy(), L["last"].to_numpy().astype("datetime64[ns]")),
        paid=e.sharadar_reason_v1.reindex(P.secs).to_numpy(),
        sector=c5.sectors(L.sic),
        industry=names.map(FRENCH).fillna("").to_numpy(object),
        cik=pd.to_numeric(cik).fillna(-1).astype(np.int64).to_numpy(),
        symbol=L.symbol.to_numpy(object),
    )


def stock_rows(columns: list[str], symbols, first: str, last):
    """Rows of the split-adjusted price table for these symbols, one row group after the other."""
    f = pq.ParquetFile(w.panel.store() / "clean/stocks.parquet")
    want = pa.array(sorted(set(symbols)))
    lo, hi = pd.Timestamp(first).date(), pd.Timestamp(last).date()
    assert hi <= c.US_END.date()
    for g in range(f.num_row_groups):
        x = f.read_row_group(g, columns=["ticker", "date", *columns])
        keep = pac.and_(pac.greater_equal(x["date"], lo), pac.less_equal(x["date"], hi))
        x = x.filter(pac.and_(keep, pac.is_in(x["ticker"], value_set=want)))
        if x.num_rows:
            yield x.to_pandas(date_as_object=False)


# ---------------------------------------------------------------- the renewed book
def rebalance(t: int, names, weights=None) -> dict:
    """Decided at the close of t, filled at t+1. weights None: kept shares stay as they are and new
    ones get the mean stake of the book; else a weight for each name."""
    return {"t": t, "f": t + 1, "names": np.asarray(names, int), "w": weights}


def simulate(D: Data, rebals: list[dict]) -> dict:
    """A book of fixed stake 1, long only. Daily: gain, money held at the close before, cost, lines
    held at the close."""
    n_days = len(D.P.days)
    cols = np.unique(np.concatenate([r["names"] for r in rebals]))
    n = len(cols)
    R = D.returns(cols)
    row, exch, booked = D.P.row[:, cols], D.P.exch[:, cols], D.booked(cols)
    gain, long, cost = np.zeros(n_days), np.zeros(n_days), np.zeros(n_days)
    count = np.zeros(n_days, int)
    v, on = np.zeros(n), np.zeros(n, bool)
    out = {"entries": 0, "exits": 0, "dropped": 0}
    at = {r["f"]: r for r in rebals if r["f"] < n_days}
    pending: dict = defaultdict(list)

    def charge(d, k, money):
        if len(k):
            cost[d] += float(np.dot(money, D.side(d, cols[k])))

    def sell(d, mask):
        k = np.flatnonzero(mask)
        charge(d, k, v[k])
        v[k], on[k] = 0.0, False
        out["exits"] += len(k)

    def buy(d, k, stake):
        charge(d, k, stake)
        v[k], on[k] = stake, True
        out["entries"] += len(k)

    for d in range(min(at), n_days):
        if on.any():
            long[d] = v.sum()
            r = R[d].astype(float)
            gain[d] = v @ r
            v *= 1 + r
            ended = on & (booked == d)  # paid out, the money lies idle: no trade
            v[ended], on[ended] = 0.0, False
            sell(d, on & row[d] & (exch[d] == 3))
        for k, stake in pending.pop(d, []):
            if not on[k]:
                buy(d, np.array([k]), np.array([stake]))
        if d in at:
            rb = at[d]
            k = np.searchsorted(cols, rb["names"])
            target, want = np.zeros(n), np.zeros(n, bool)
            want[k] = True
            if rb["w"] is None:
                kept = want & on
                mean = v[kept].mean() if kept.any() else 1 / max(len(k), 1)
                target[k] = np.where(on[k], v[k], mean)
            else:
                target[k] = rb["w"]
            sell(d, on & ~want)
            stay = np.flatnonzero(on & want)
            moved = np.abs(target[stay] - v[stay])
            charge(d, stay[moved > 1e-12], moved[moved > 1e-12])
            v[stay] = target[stay]
            new = np.flatnonzero(want & ~on)
            fill = np.array([D.fill_day(cols[j], d) for j in new], int)
            now = new[fill == d]
            buy(d, now, target[now])
            for j, f in zip(new[fill > d], fill[fill > d], strict=True):
                pending[int(f)].append((j, target[j]))
            out["dropped"] += int((fill < 0).sum())
        count[d] = on.sum()
    k = np.flatnonzero(on)
    charge(n_days - 1, k, v[k])
    return out | {"gain": gain, "long": long, "cost": cost, "count": count}


def yard_days(days, fund, bill, first_fill: int) -> np.ndarray:
    """The yardstick's daily lead (a dollar long) on the days the book is held."""
    y = np.zeros(len(days))
    a = first_fill + 1
    y[a:] = np.asarray(fund, float)[a:] - np.asarray(bill, float)[a:]
    assert np.isfinite(y).all(), "a gap in the fund"
    return y


# ---------------------------------------------------------------- the result
def by_year(x: pd.Series) -> dict:
    return {int(k): float(v) for k, v in x.groupby(x.index.year).sum().items()}


def brief(t: dict) -> dict:
    return {k: t[k] for k in ("lead_a_year", "ratio", "t") if k in t}


def money_of(days, lead, cost, bill, span) -> pd.Series:
    """Daily gains in money of the account: lead after cost and the bill on the whole stake."""
    x = pd.Series(np.asarray(lead) - np.asarray(cost) + np.asarray(bill), days)
    return x.loc[span[0] : span[1]]


def summary(
    days,
    bill,
    lead,
    cost,
    invested,
    span,
    *,
    kind,
    marked,
    hurts,
    yard=None,
    lags=0,
    hedge=0.0,
    extra=None,
) -> dict:
    """`lead`: daily lead before trading cost (bill and loan fee already off); `cost`: daily."""
    act = c.monthly(pd.Series(np.asarray(invested, float), days), *span) > 0
    ym = None if yard is None else c.monthly(pd.Series(yard, days), *span)

    def months(mult):
        m = c.monthly(pd.Series(lead - mult * cost, days), *span)
        return m - mult * hedge * act

    m = months(1)
    tested = c.judge(m, ym, hurts, int(act.sum()), 12, lags)
    money = money_of(days, lead, cost, bill, span)
    years = len(m) / 12
    beside = {
        "double_cost": brief(c.judge(months(2), ym, hurts, int(act.sum()), 12, lags)),
        "without_best_year": c.without_best_year(m, ym),
        "largest_loss_money": c.drop(money),
        "money_a_year": float(money.sum() / years),
        "lead_by_year": by_year(m),
    }
    if ym is not None:
        beside["yardstick_by_year"] = by_year(ym)
        beside["over_yardstick_by_year"] = by_year(m - tested.get("slope", 0.0) * ym)
    return {"kind": kind, "marked": marked, "tested": tested, "beside": beside | (extra or {})}


def month_mean(days, lead, cost, span) -> float:
    return float(c.monthly(pd.Series(lead - cost, days), *span).mean())


def decisions(D: Data, first: str, last: str) -> list[int]:
    """Last sessions of the months from `first` to `last` that have a next session."""
    P = D.P
    return [
        int(t)
        for t in P.ends
        if pd.Timestamp(first) <= P.days[t] <= pd.Timestamp(last) and t + 1 < len(P.days)
    ]


def mean_side(D: Data, rebals: list[dict]) -> float:
    """Average cost a side over the lines that come in or go out from one renewal to the next."""
    old, out = set(), []
    for r in rebals:
        new = set(r["names"].tolist())
        moved = sorted(new ^ old)
        if moved:
            out.extend(D.side(r["f"], moved))
        old = new
    return float(np.mean(out)) if out else np.nan


def months_held(D: Data, rebals: list[dict], span) -> int:
    held = np.zeros(len(D.P.days))
    for r, nxt in zip(rebals, [*rebals[1:], None], strict=True):
        if len(r["names"]):
            held[r["f"] : (nxt["f"] if nxt else len(held))] = 1
    return int((c.monthly(pd.Series(held, D.P.days), *span) > 0).sum())


def per_year(D: Data, rebals: list[dict], key=len) -> dict:
    """Mean over the renewals of a year of `key(names)`."""
    x = pd.Series([key(r["names"]) for r in rebals], [D.P.days[r["t"]].year for r in rebals])
    return {int(k): round(float(v), 1) for k, v in x.groupby(level=0).mean().items()}


# ---------------------------------------------------------------- 1. thin shares
def thin_select(D: Data, ts: list[int]) -> tuple[list, list, dict]:
    """Renewals of the book and of the whole list. Uses data to the close of t, and the marks of the
    fill days to drop a purchase that cannot be filled."""
    book, whole, held = [], [], []
    missing, cases, dropped = 0, 0, 0
    for t in ts:
        u = t5.thin(D, t)
        each = c5.inputs(D, t, u)
        assert len(each) == 8, "three years of sessions are needed for the eight inputs"
        score = np.mean([v / v.std() for v in each.values()], axis=0)
        pct = pd.Series(score).rank(pct=True).to_numpy()
        place = {int(j): i for i, j in enumerate(u)}
        n = int(round(len(u) / 6))
        keep = [j for j in held if j in place and pct[place[j]] > 0.5]
        add = []
        for i in np.argsort(-score, kind="stable"):
            if len(keep) + len(add) >= n:
                break
            j = int(u[i])
            if j not in keep:
                add.append(j)
        filled = [j for j in add if D.fill_day(j, t + 1) >= 0]
        dropped += len(add) - len(filled)
        held = keep + filled
        january = D.P.days[t].month == 12
        first = not book
        weights = 1 / len(held) if held and (january or first) else None
        book.append(rebalance(t, held, weights))
        if january:
            whole.append(rebalance(t, u, 1 / len(u)))
        old = ~D.P.row[t - 3 * c5.YEAR + 1 : t - c5.YEAR + 1][:, u].all(axis=0)
        missing += int(old.sum())
        cases += len(u)
    stats = {"missing_share_years_2_3": round(missing / max(cases, 1), 4), "dropped": dropped}
    return book, whole, stats


def thin_look(
    D: Data, bill, iwm, first="2011-12-01", last="2021-11-30", span=("2012-01-01", "2021-12-31")
) -> dict:
    book, whole, stats = thin_select(D, decisions(D, first, last))
    a, b = simulate(D, book), simulate(D, whole)
    lead = a["gain"] - bill * a["long"]
    other = b["gain"] - bill * b["long"]
    days = D.P.days
    hurts = month_mean(days, lead, a["cost"], span) - month_mean(days, other, b["cost"], span)
    return summary(
        days,
        bill,
        lead,
        a["cost"],
        (a["long"] > 0) | (a["count"] > 0),
        span,
        kind="L",
        marked=False,
        hurts=hurts,
        yard=yard_days(days, iwm, bill, book[0]["f"]),
        hedge=HEDGE,
        extra={
            "purchases": a["entries"],
            "sales": a["exits"],
            "purchases_dropped": a["dropped"] + stats["dropped"],
        },
    )


def thin_count(D: Data, first="2011-12-01", last="2021-11-30", span=("2012-01-01", "2021-12-31")):
    book, whole, stats = thin_select(D, decisions(D, first, last))
    sold, bought, old = 0, 0, set()
    for r in book:
        new = set(r["names"].tolist())
        sold, bought, old = sold + len(old - new), bought + len(new - old), new
    return {
        "shares_in_book_mean_by_year": per_year(D, book),
        "shares_in_list_by_year": per_year(D, whole),
        "renewals": len(book),
        "months_with_position": months_held(D, book, span),
        "purchases": bought,
        "sales": sold,
        "purchases_dropped_no_fill": stats["dropped"],
        "missing_share_years_2_3_inputs": stats["missing_share_years_2_3"],
        "mean_cost_a_side_bp": round(1e4 * mean_side(D, book), 2),
        "first_day": str(D.P.days[book[0]["f"]].date()),
        "last_day": str(D.P.days[-1].date()),
    }


# ---------------------------------------------------------------- 5. industry
def read_french(last: str = "2021-12-31") -> pd.DataFrame:
    """Value-weighted monthly returns of the 48 industries, months x codes, to `last`."""
    f = c.store() / "ext/french/clean/48_industry_portfolios__vw_returns_monthly.parquet"
    x = pd.read_parquet(f, filters=[("date", "<=", pd.Timestamp(last))]).reset_index()
    out = x.pivot(index="date", columns="series", values="value")
    assert out.index.max() <= c.US_END and set(out.columns) == set(FRENCH.values())
    out.index = out.index.to_period("M")
    return out


def best_industries(F: pd.DataFrame, month: pd.Period, n: int = 5) -> list[str]:
    """By the mean of the ranks over 1, 3, 6, 9 and 12 months to `month`; ties by lot."""
    x = F.loc[month - 11 : month]
    assert len(x) == 12 and x.notna().all().all(), "a gap in the published returns"
    ranks = [(1 + x.iloc[-k:]).prod().rank() for k in (1, 3, 6, 9, 12)]
    mean = sum(ranks) / len(ranks)
    lot = np.random.default_rng(c.SEED + month.ordinal).random(len(mean))
    return list(mean.index[np.lexsort((lot, -mean.to_numpy()))][:n])


def industry_select(D: Data, F: pd.DataFrame, ts: list[int]) -> tuple[list, list]:
    """Renewals of the book (three largest by dollars of the best five) and of all 48."""
    book, rival = [], []
    for t in ts:
        ok = D.listed(t) & D.clean(t)
        usd = D.usd63(t)
        three = {}
        for code in F.columns:
            u = np.flatnonzero(ok & (D.industry == code))
            three[code] = u[np.argsort(-usd[u], kind="stable")][:3]
        best = best_industries(F, D.P.days[t].to_period("M"))
        book.append(rebalance(t, np.concatenate([three[k] for k in best]), 1 / 15))
        rival.append(rebalance(t, np.concatenate(list(three.values())), 1 / (3 * len(three))))
    return book, rival


def industry_look(
    D: Data,
    F,
    bill,
    spy,
    first="1998-12-01",
    last="2021-11-30",
    span=("1999-01-01", "2021-12-31"),
) -> dict:
    book, rival = industry_select(D, F, decisions(D, first, last))
    a, b = simulate(D, book), simulate(D, rival)
    days = D.P.days
    lead = a["gain"] - bill * a["long"]
    other = b["gain"] - bill * b["long"]
    hurts = month_mean(days, lead, a["cost"], span) - month_mean(days, other, b["cost"], span)
    return summary(
        days,
        bill,
        lead,
        a["cost"],
        (a["long"] > 0) | (a["count"] > 0),
        span,
        kind="L",
        marked=False,
        hurts=hurts,
        yard=yard_days(days, spy, bill, book[0]["f"]),
        extra={"purchases": a["entries"], "sales": a["exits"], "purchases_dropped": a["dropped"]},
    )


def industry_count(
    D: Data, F, first="1998-12-01", last="2021-11-30", span=("1999-01-01", "2021-12-31")
):
    ts = decisions(D, first, last)
    book, rival = industry_select(D, F, ts)
    short = [15 - len(r["names"]) for r in book]
    nocode = defaultdict(list)
    for t in ts:
        ok = D.listed(t) & D.clean(t)
        nocode[D.P.days[t].year].append((D.industry[ok] == "").mean())
    dropped = sum(D.fill_day(int(j), r["f"]) < 0 for r in book for j in r["names"])
    return {
        "shares_held_mean_by_year": per_year(D, book),
        "parts_left_idle_in_all": int(sum(short)),
        "rival_shares_mean_by_year": per_year(D, rival),
        "months_with_position": months_held(D, book, span),
        "renewals": len(book),
        "picks_without_fill": int(dropped),
        "missing_share_industry_code_by_year": {
            int(y): round(float(np.mean(v)), 4) for y, v in nocode.items()
        },
        "mean_cost_a_side_bp": round(1e4 * mean_side(D, book), 2),
        "first_day": str(D.P.days[book[0]["f"]].date()),
        "last_day": str(D.P.days[-1].date()),
    }


# ---------------------------------------------------------------- 9. cheap winners
def accepted_new_york(x: pd.Series) -> pd.Series:
    return x.dt.tz_convert("America/New_York").dt.tz_localize(None)


def annual_figures(rows: pd.DataFrame) -> pd.DataFrame:
    """One line a 10-K: acceptance, sales of its latest full year, earnings a share of that year and
    of the one before, both from this filing."""
    k = rows[rows.form.isin(["10-K", "10-K405"])]
    filing = k.drop_duplicates("accession_number")[["accession_number", "cik", "accepted_at"]]
    y = k[(k.period_kind == "year") & (k.currency == "USD")].sort_values("period_end")
    cur = y.drop_duplicates("accession_number", keep="last")
    pair = y.merge(
        cur[["accession_number", "period_end"]], on="accession_number", suffixes=("", "0")
    )
    gap = (pd.to_datetime(pair.period_end0) - pd.to_datetime(pair.period_end)).dt.days
    prev = pair[(gap >= 345) & (gap <= 385)].drop_duplicates("accession_number", keep="last")
    x = filing.merge(cur[["accession_number", "revenue", "eps_basic", "eps_diluted"]], how="left")
    x = x.merge(
        prev[["accession_number", "eps_basic", "eps_diluted"]],
        how="left",
        on="accession_number",
        suffixes=("", "_before"),
    )
    diluted = x.eps_diluted.notna() & x.eps_diluted_before.notna()
    basic = x.eps_basic.notna() & x.eps_basic_before.notna()
    eps = np.where(diluted, x.eps_diluted, np.where(basic, x.eps_basic, np.nan))
    before = np.where(diluted, x.eps_diluted_before, np.where(basic, x.eps_basic_before, np.nan))
    return pd.DataFrame(
        {
            "cik": pd.to_numeric(x.cik).astype(np.int64),
            "accepted": accepted_new_york(x.accepted_at),
            "sales": x.revenue.astype(float),
            "eps": eps.astype(float),
            "before": before.astype(float),
        }
    ).sort_values("accepted", kind="stable")


def share_figures(rows: pd.DataFrame) -> pd.DataFrame:
    """One line a filing with shares outstanding: the figure of its latest date."""
    bad = ["invalid", "understated_1e3", "inconsistent"]
    k = rows[(rows.shares_outstanding > 0) & ~rows.shares_outstanding_quality.isin(bad)]
    k = k.sort_values("period_end").drop_duplicates("accession_number", keep="last")
    return pd.DataFrame(
        {
            "cik": pd.to_numeric(k.cik).astype(np.int64),
            "accepted": accepted_new_york(k.accepted_at),
            "shares": k.shares_outstanding.astype(float),
        }
    ).sort_values("accepted", kind="stable")


def read_filings(before: str = "2021-01-01") -> pd.DataFrame:
    """Rows of the fundamentals accepted before `before`."""
    assert pd.Timestamp(before) <= c.US_END + pd.Timedelta(days=1)
    base = c.store() / (
        "ext/sec_fundamentals/raw/ZipLime__company-fundamentals/data/fundamentals_wide"
    )
    files = [str(f) for y in range(2008, 2022) for f in sorted(base.glob(f"period_year={y}/*"))]
    assert files, "no fundamentals on file"
    cols = ["cik", "accession_number", "period_end", "period_kind", "form", "accepted_at"]
    cols += ["currency", "revenue", "eps_basic", "eps_diluted", "shares_outstanding"]
    cols += ["shares_outstanding_quality"]
    cut = ("accepted_at", "<", pd.Timestamp(before, tz="UTC"))
    # only the annual reports and the rows with a share count, to stay small in memory
    wanted = [[cut, ("form", "in", ["10-K", "10-K405"])], [cut, ("shares_outstanding", ">", 0)]]
    return pq.read_table(files, columns=cols, filters=wanted, partitioning=None).to_pandas(
        date_as_object=False
    )


def split_factors(D: Data, pairs: pd.DataFrame) -> np.ndarray:
    """Price as traded over the split-adjusted price of each (col, day): the last row to that day
    (up to ten days back), else the first after it."""
    col = pairs.col.to_numpy(int)
    at = {D.symbol[j]: j for j in np.unique(col)}
    p = pd.DataFrame({"col": col.astype(np.int32), "i": np.arange(len(pairs))})
    p["date"] = pd.to_datetime(pairs.day.to_numpy()).astype("datetime64[ms]")
    parts = []
    for x in stock_rows(["close", "closeunadj"], at, "2008-12-01", "2020-12-31"):
        x = x[(x.close > 0) & (x.closeunadj > 0)]
        parts.append(
            pd.DataFrame(
                {
                    "col": x.ticker.astype("str").map(at).to_numpy(np.int32),
                    "date": x.date.to_numpy().astype("datetime64[ms]"),
                    "f": (x.closeunadj / x.close).to_numpy(np.float64),
                }
            )
        )
    x = pd.concat(parts, ignore_index=True).sort_values("date")
    p = p.sort_values("date")
    a = pd.merge_asof(p, x, on="date", by="col", tolerance=pd.Timedelta(days=10))
    b = pd.merge_asof(p, x, on="date", by="col", direction="forward")
    f = a.f.to_numpy()
    f = np.where(np.isfinite(f), f, b.f.to_numpy())
    out = np.full(len(pairs), np.nan)
    out[a.i.to_numpy()] = f
    return out


def past(D: Data, t: int, k: int) -> np.ndarray:
    """Total return of the k sessions to t; nan unless the line has a price at both ends."""
    r = np.nan_to_num(D.P.ret[t - k + 1 : t + 1].astype(float))
    x = np.prod(1 + r, axis=0) - 1
    x[~(D.P.row[t] & D.P.row[t - k])] = np.nan
    return x


def cheap_select(D: Data, annual, shares, factors, ts: list[int]) -> tuple[list, list, dict]:
    """Renewals of the 50 and of all that have the figures. `factors(pairs)` gives the split factor
    of (col, day) pairs. Only filings accepted before 16:00 New York on day t are used."""
    book, whole, stats = [], [], {}
    for t in ts:
        day = D.P.days[t]
        cut = day + pd.Timedelta(hours=16)
        u = np.flatnonzero(D.listed(t) & D.clean(t))
        x = pd.DataFrame({"col": u, "cik": D.cik[u]})
        a = annual[annual.accepted < cut].sort_values("accepted", kind="stable")
        s = shares[shares.accepted < cut].sort_values("accepted", kind="stable")
        a, s = (z.drop_duplicates("cik", keep="last") for z in (a, s))
        x = x.merge(a.rename(columns={"accepted": "annual_at"}), on="cik", how="left")
        x = x.merge(s.rename(columns={"accepted": "shares_at"}), on="cik", how="left")
        has = x.shares.notna()
        x["cap"] = np.nan
        pairs = pd.concat(
            [
                pd.DataFrame({"col": x.col[has], "day": x.shares_at[has].dt.normalize()}),
                pd.DataFrame({"col": x.col[has], "day": day}),
            ],
            ignore_index=True,
        )
        f = factors(pairs)
        n = int(has.sum())
        x.loc[has, "cap"] = (
            D.P.price[t, x.col[has].to_numpy()].astype(float)
            * x.shares[has].to_numpy()
            * f[:n]
            / f[n:]
        )
        for k in (63, 126, 252):
            x[f"r{k}"] = past(D, t, k)[x.col.to_numpy()]
        figures = x.sales.gt(0) & x.eps.notna() & x.before.notna()
        rise = x[["r63", "r126", "r252"]].notna().all(axis=1)
        big = x.cap > 175e6
        have = x[figures & rise & big]
        ok = have[
            (have.cap < 1.5 * have.sales)
            & (have.eps > have.before)
            & (have.r63 > 0)
            & (have.r126 > 0)
        ]
        pick = ok.sort_values("r252", ascending=False, kind="stable").head(50)
        for side, names in ((book, pick), (whole, have)):
            u_ = names.col.to_numpy(int)
            side.append(rebalance(t, u_, 1 / max(len(u_), 1)))
        old = (day - have.annual_at).dt.days > 456
        stats[int(day.year)] = {
            "companies_listed": len(x),
            "with_annual_figures": int(figures.sum()),
            "with_shares": int(has.sum()),
            "over_175m_with_figures": len(have),
            "passing": len(ok),
            "chosen": len(pick),
            "annual_report_over_15_months_old": int(old.sum()),
            "missing_share_figures": round(1 - float((figures & has).mean()), 4),
        }
    return book, whole, stats


def year_ends(D: Data, first: str, last: str) -> list[int]:
    """The last session of every December from `first` to `last`."""
    return [t for t in decisions(D, first, last) if D.P.days[t].month == 12]


def yearly(D: Data, sim: dict, bill, fills: list[int], mult: float = 1.0) -> pd.Series:
    """Lead by holding year: gains after one fill up to the next, trading from the fill on."""
    d = np.arange(len(D.P.days))
    held = np.searchsorted(fills, d, side="left") - 1
    trade = np.searchsorted(fills, d, side="right") - 1
    n = len(fills)
    lead = sim["gain"] - bill * sim["long"]
    g = np.bincount(held[held >= 0], lead[held >= 0], n)
    k = np.bincount(trade[trade >= 0], sim["cost"][trade >= 0], n)
    return pd.Series(g - mult * k, pd.PeriodIndex([str(D.P.days[f].year) for f in fills], freq="Y"))


def cheap_look(
    D: Data, annual, shares, factors, bill, spy, first="2012-12-01", last="2020-12-31"
) -> dict:
    book, whole, stats = cheap_select(D, annual, shares, factors, year_ends(D, first, last))
    a, b = simulate(D, book), simulate(D, whole)
    days = D.P.days
    fills = [r["f"] for r in book]
    lead = yearly(D, a, bill, fills)
    other = yearly(D, b, bill, fills)
    # the index is bought at each fill and held a year, as the book is
    yard_days(days, spy, bill, fills[0])  # stops at a gap in the fund
    yard_d = np.zeros(len(days))
    for a_, z_ in zip(fills, [*fills[1:], len(days) - 1], strict=True):
        level = np.concatenate([[1.0], np.cumprod(1 + np.asarray(spy, float)[a_ + 1 : z_ + 1])])
        yard_d[a_ + 1 : z_ + 1] = np.diff(level) - level[:-1] * bill[a_ + 1 : z_ + 1]
    zero = {"gain": yard_d, "long": np.zeros(len(days)), "cost": np.zeros(len(days))}
    yard = yearly(D, zero, bill, fills)
    hurts = float(lead.mean() - other.mean())
    active = int(sum(len(r["names"]) > 0 for r in book))
    tested = c.judge(lead, yard, hurts, active, a_year=1, lags=0)
    span = (str(days[fills[0]].date()), str(days[-1].date()))
    daily = a["gain"] - bill * a["long"]
    money = money_of(days, daily, a["cost"], bill, span)
    month = summary(
        days,
        bill,
        daily,
        a["cost"],
        a["count"] > 0,
        span,
        kind="L",
        marked=True,
        hurts=hurts,
        yard=yard_d,
    )
    beside = {
        "double_cost": brief(
            c.judge(yearly(D, a, bill, fills, 2.0), yard, hurts, active, a_year=1)
        ),
        "without_best_year": c.without_best_year(lead, yard),
        "largest_loss_money": c.drop(money),
        "money_a_year": float(money.sum() / len(fills)),
        "lead_by_year": by_year(lead),
        "yardstick_by_year": by_year(yard),
        "over_yardstick_by_year": by_year(lead - tested.get("slope", 0.0) * yard),
        "monthly_view": brief(month["tested"]) | {"periods": month["tested"]["periods"]},
        "companies_by_year": {y: s["chosen"] for y, s in stats.items()},
        "companies_compared_by_year": {y: s["over_175m_with_figures"] for y, s in stats.items()},
        "purchases": a["entries"],
        "purchases_dropped": a["dropped"],
    }
    return {"kind": "L", "marked": True, "tested": tested, "beside": beside}


def cheap_count(D: Data, annual, shares, factors, first="2012-12-01", last="2020-12-31") -> dict:
    book, _, stats = cheap_select(D, annual, shares, factors, year_ends(D, first, last))
    dropped = sum(D.fill_day(int(j), r["f"]) < 0 for r in book for j in r["names"])
    span = (str(D.P.days[book[0]["f"]].date()), str(D.P.days[-1].date()))
    return {
        "by_year_of_decision": stats,
        "years_with_position": int(sum(len(r["names"]) > 0 for r in book)),
        "months_with_position": months_held(D, book, span),
        "picks_without_fill": int(dropped),
        "mean_cost_a_side_bp": round(1e4 * mean_side(D, book), 2),
        "first_day": span[0],
        "last_day": span[1],
    }


# ---------------------------------------------------------------- the command line
def us_inputs(D: Data, fund: str) -> tuple[np.ndarray, np.ndarray]:
    days = D.P.days
    return c.bill_days(days).to_numpy(), c.fund_days(fund, days).to_numpy()


def main(argv: list[str]) -> None:
    card, run, further = c.mode(argv, CARDS)
    if run:
        commit = c.release(card, __file__, further)
        c.release(card, str(CASES_FILE), further)
    if card == "ml_us_thin_shares":
        D = load("2008-01-01")
        years, data = "2012-2021", "sharadar/panel, sharadar funds IWM"
        out = thin_look(D, *us_inputs(D, "IWM")) if run else thin_count(D)
    elif card == "mo_industry_companies":
        D, F = load("1998-01-01"), read_french()
        years, data = "1999-2021", "french 48 industries, sharadar/panel, funds SPY"
        out = industry_look(D, F, *us_inputs(D, "SPY")) if run else industry_count(D, F)
    elif card == "ma_cheap_winners_fund":
        D = load("2011-01-01")
        rows = read_filings()
        annual, shares = annual_figures(rows), share_figures(rows)

        def factors(pairs):
            return split_factors(D, pairs)

        years, data = "2013-2021", "sec_fundamentals, sharadar/panel, sharadar stocks, funds SPY"
        if run:
            out = cheap_look(D, annual, shares, factors, *us_inputs(D, "SPY"))
        else:
            out = cheap_count(D, annual, shares, factors)
    else:
        import r10_share_cases as cases

        out, years, data = cases.work(card, run)
    if run:
        c.record(card, commit, years, data, out, further)
    else:
        print(json.dumps(out, indent=1, default=str))


def fake_panel(days, row, ret, price, usd, mark=None, primary=None, exch=None, member=None):
    """A panel of made-up lines for the tests."""
    n = row.shape[1]
    m = pd.Series(np.arange(len(days)), days)
    return SimpleNamespace(
        days=days,
        secs=np.arange(n),
        row=row,
        ret=ret,
        price=price,
        usd=usd,
        mark=np.zeros(row.shape, np.uint8) if mark is None else mark,
        primary=row.copy() if primary is None else primary,
        exch=np.zeros(row.shape, np.int8) if exch is None else exch,
        member=np.zeros(row.shape, bool) if member is None else member,
        ends=m.groupby([days.year, days.month]).last().to_numpy(),
    )


if __name__ == "__main__":
    main(sys.argv[1:])
