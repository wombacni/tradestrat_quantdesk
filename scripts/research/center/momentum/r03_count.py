# ruff: noqa: E501
"""Count for momentum-r03: strong momentum below the S&P 500, few names, long only. COUNTS AND SCATTER ONLY.

No return of the rule, no mean of a ranking, no lead and no sign is computed for output: monthly returns live inside `Secret`, the only way out is
`scatter`, which takes the mean of every calendar year out first and hands back positive spreads. Settings config/research/mo_small_leaders_count.yaml.

    QUANTDESK_STORE=... python scripts/research_center.py run -- python scripts/research/center/momentum/r03_count.py
"""
from __future__ import annotations

from collections import Counter
from math import sqrt

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
import r03_wide as w
import yaml
from scipy.stats import norm

ALL = yaml.safe_load((w.ROOT / "config/research/mo_small_leaders_count.yaml").read_text())
C, SPANS = ALL["form"], ALL["spans"]
DIV = [(np.datetime64(k), v) for k, v in C["nasdaq_volume_divided_by"].items()]
BADDAY = w.JUMP | w.HUGE | w.NOVOL | w.OTC


# ---------------------------------------------------------------- the guard
class Secret:
    """A monthly return series nobody may look at: no printing, no mean, no sum, no export."""

    __slots__ = ("_Secret__x", "years", "months")

    def __init__(self, x: np.ndarray, years: np.ndarray, months: np.ndarray):
        self.__x, self.years, self.months = np.asarray(x, float), np.asarray(years), np.asarray(months)

    def __repr__(self) -> str:
        return "<returns, closed>"

    def _refuse(self, *a, **k):
        raise PermissionError("a return, a mean or a sum of this series must not leave the count")

    __array__ = __iter__ = __getitem__ = __len__ = mean = sum = __float__ = _refuse

    def centred_less(self, other: Secret | None) -> np.ndarray:
        d = self.__x - (0 if other is None else other._Secret__x)
        out = d - pd.Series(d).groupby(self.years).transform("mean").to_numpy()
        if not np.isfinite(out).all():
            raise ValueError("a month without a return")
        for y in np.unique(self.years):                                           # the guard itself
            if abs(out[self.years == y].mean()) > 1e-12:
                raise PermissionError(f"the mean of {y} is still in the series")
        return out


def scatter(a: Secret, b: Secret | None = None, use: np.ndarray | None = None, sums=(1, 3, 6)) -> dict:
    """Yearly spread of a less b, each calendar year's mean taken out; from single months and from sums within the year. Never a mean, never a sign."""
    x, yr, mo = a.centred_less(b), a.years, a.months
    use = np.ones(len(x), bool) if use is None else use
    out = {}
    for k in sums:
        t = pd.DataFrame({"x": x, "u": use, "b": (mo - 1) // k, "y": yr}).groupby(["y", "b"]).agg(s=("x", "sum"), u=("u", "all"))
        s = t.s[t.u].to_numpy()
        out[k] = sqrt((s**2).mean() / (k * (1 - k / 12)) * 12)
    out["years"] = float(use.sum() / 12)
    if set(out) != {*sums, "years"} or any(v < 0 for v in out.values()):
        raise PermissionError("only spreads may leave")
    return out


def error(s: dict) -> float:
    return s[1] * ALL["error_times"] / sqrt(s["years"])


def chance(size: float, se: float) -> float:
    return float(norm.cdf(size / se - norm.ppf(0.95)))


# ---------------------------------------------------------------- the choice at a close
class Market:
    def __init__(self):
        L = w.lines()
        self.P = P = w.Wide(L.sec.to_numpy())
        self.L = L = L.set_index("sec").loc[P.secs]
        self.kind = L.common.to_numpy(bool) & ~L.unit.to_numpy(bool)
        self.blank = L.blank_cheque.to_numpy(bool)
        self.fund = pq.read_table(w.panel.store() / "clean/funds.parquet", columns=["date", "closeadj"], filters=[("ticker", "==", "SPY"), ("date", "<=", pd.Timestamp("2021-12-31").date())]).to_pandas()
        self.spy = pd.Series(self.fund.closeadj.to_numpy(float), pd.to_datetime(self.fund.date)).sort_index().reindex(P.days).to_numpy()
        assert np.isfinite(self.spy).all()
        e = pd.read_parquet(w.panel.store() / "panel/ends.parquet")
        self.paid = dict(zip(e.sec, e.sharadar_reason_v1, strict=True))
        self.reason = dict(zip(e.sec, e.reason, strict=True))
        self.usd = P.usd                                                          # divided once, in place of a second matrix
        self.div = np.ones(len(P.days))
        for d, v in DIV:
            self.div[P.days.to_numpy() >= d] = v

    def dollars(self, t: int, divide: bool = True) -> np.ndarray:
        """Median dollars traded over the last sessions; a day without a row counts as zero."""
        a = max(0, t - C["usd_sessions"] + 1)
        x = np.nan_to_num(self.usd[a : t + 1])
        if divide:
            x = np.where(self.P.exch[a : t + 1] == 1, x / self.div[a : t + 1, None], x)
        return np.median(x, axis=0)

    def filters(self, t: int, s: int, divide: bool = True) -> tuple[dict, np.ndarray]:
        """Every condition of the class on its own, from data through the close of t."""
        P, usd = self.P, self.dollars(t, divide)
        big = np.median(usd[P.member[t]])
        W, S = P.mark[s + 1 : t + 1], P.mark[t]
        return {"common, no unit": self.kind & P.row[t], "no blank cheque": ~self.blank, "primary class": P.primary[t].copy(), "on NYSE, Nasdaq, NYSE American": P.exch[t] < 3, "not in the S&P 500": ~P.member[t],
                "price from 5 dollars": np.nan_to_num(P.price[t]) >= C["price_from"], "2 million dollars a day": usd >= C["usd_from"], "below the members' median": usd < big,
                "full half year": P.row[s : t + 1].all(axis=0), "no huge, no known spike in the half year": ~((W & w.HUGE) > 0).any(axis=0) & ~((W[:-1] & w.SPIKE) > 0).any(axis=0),
                "no mark on the signal day": S & BADDAY == 0}, usd


def choose(M: Market, t: int, s: int) -> dict:
    """The class and the ranking at the close of t. Nothing after t is touched."""
    f, usd = M.filters(t, s)
    ok = np.logical_and.reduce(list(f.values()))
    el = np.flatnonzero(ok)
    R = np.nan_to_num(M.P.ret[s + 1 : t + 1][:, el].astype(np.float64))
    past = np.prod(1 + R, axis=0) - 1
    vol = R.std(axis=0, ddof=1)
    n = int(round(C["slice"] * len(el)))
    top = np.argsort(-past, kind="stable")[:n]
    wild = np.argsort(-vol[top], kind="stable")[: int(round(C["volatile_left_out"] * n))]
    calm = np.delete(top, np.sort(wild))
    return {"class": el, "slice": el[top], "calm": el[calm], "usd": usd, "f": f}


def held_values(M: Market, cols: np.ndarray, marks: np.ndarray) -> tuple[np.ndarray, list]:
    """What one dollar in each line is worth at the marks, bought at the close of marks[0]: sold at the first over-the-counter close with volume, an
    ending paid as booked, then idle. And what happened: (column, kind)."""
    P, a, b = M.P, marks[0], marks[-1]
    R = np.nan_to_num(P.ret[a + 1 : b + 1][:, cols].astype(np.float64))
    row, mk = P.row[a + 1 : b + 1][:, cols], P.mark[a + 1 : b + 1][:, cols]
    otc = (mk & w.OTC > 0) & row
    seen = []
    X = ALL["leaves_exchange"]
    for k in np.flatnonzero(otc.any(axis=0) | ~row.all(axis=0)):
        c = cols[k]
        o = int(otc[:, k].argmax()) if otc[:, k].any() else len(R)
        gone = np.flatnonzero(row[:, k])
        z = int(gone[-1]) + 1 if len(gone) else 0                                 # first session without a price for good, if the line ended
        ended = z < len(R) and M.L.ended.iloc[c]
        if o < len(R):
            sale = [j for j in range(o, min(o + X["first_otc_close_within"], len(R))) if row[j, k] and not mk[j, k] & w.NOVOL]
            if sale:
                R[sale[0] + 1 :, k] = 0
            elif o + X["first_otc_close_within"] <= len(R) or ended:
                R[o:, k] = 0
                R[o, k] = X[w.EXCH[P.exch[a + o, c]]] if P.exch[a + o, c] < 3 else X["NASDAQ"]
            seen.append((c, "leaves the exchange"))
        elif ended:
            R[z:, k] = 0
            R[z, k] = M.paid[P.secs[c]]
            seen.append((c, M.reason[P.secs[c]]))
    V = np.vstack([np.ones(len(cols)), np.cumprod(1 + R, axis=0)])
    return V[np.asarray(marks) - a], seen


def groups(rank: np.ndarray) -> np.ndarray:
    return np.searchsorted(ALL["half_spread"]["ranks"], rank, side="left")


def spread_table(day) -> list:
    return [v for k, v in ALL["half_spread"]["from"].items() if np.datetime64(k) <= np.datetime64(day)][-1]


def fifth_bounds() -> pd.DataFrame:
    """Rank by value at which the value fifths of French's 25 portfolios end, by year, from their numbers of companies (no return is read)."""
    x = pd.read_parquet(w.panel.store().parent / "french/clean/25_portfolios_me_prior_12_2__n_firms_monthly.parquet").reset_index()
    x = x[(x.date >= "1998-01-01") & (x.date <= "2021-12-31")]
    x["me"] = x.series.str.replace("SMALL", "ME1").str.replace("BIG", "ME5").str[2].astype(int)
    n = x.groupby(["date", "me"]).value.sum().unstack().groupby(lambda d: d.year).mean()
    return n[[5, 4, 3, 2]].cumsum(axis=1)                                          # columns 5, 4, 3, 2: last rank of that fifth


def rows(head: list, body: list) -> None:
    print("\n| " + " | ".join(map(str, head)) + " |\n|" + "---|" * len(head))
    for r in body:
        print("| " + " | ".join(str(x) for x in r) + " |")


def probe(M: Market, ends) -> str:
    """The choice at three dates with everything after the signal day destroyed."""
    P, bad = M.P, 0
    for m in (30, 131, 250):
        t, s = ends[m], ends[m - C["watch_months"]]
        a = choose(M, t, s)
        keep = {c: getattr(P, c)[t + 1 : t + 200].copy() for c in ("row", "ret", "price", "usd", "mark", "member", "primary", "exch")}
        last = P.mark[t].copy()
        P.mark[t] &= ~np.uint8(w.SPIKE)                                           # a spike is known one session later
        for c in keep:
            getattr(P, c)[t + 1 : t + 200] = 0
        b = choose(M, t, s)
        P.mark[t] = last
        for c, v in keep.items():
            getattr(P, c)[t + 1 : t + 200] = v
        bad += sum(not np.array_equal(a[k], b[k]) for k in ("class", "slice", "calm"))
    return f"{bad} differences"


def self_test() -> None:
    """The scatter must not move when a lead is planted, must find a known spread, and the closed series must refuse."""
    rng = np.random.default_rng(3)
    yr, mo = np.repeat(np.arange(1700, 2100), 12), np.tile(np.arange(1, 13), 400)
    x = rng.normal(0, 0.10 / sqrt(12), 4800)
    a, b = scatter(Secret(x, yr, mo)), scatter(Secret(x + 0.02 + 0.01 * (yr % 7), yr, mo))
    assert all(abs(a[k] - b[k]) < 1e-12 for k in a) and all(abs(a[k] - 0.10) < 0.006 for k in (1, 3, 6))
    for f in (lambda z: z.mean(), lambda z: float(z), lambda z: np.asarray(z), lambda z: list(z), lambda z: z[0]):
        try:
            f(Secret(x, yr, mo))
        except PermissionError:
            continue
        raise AssertionError("the closed series can be opened")
    print("Self-test: a planted lead does not change the scatter; a known 10% comes out as", " / ".join(f"{a[k]:.1%}" for k in (1, 3, 6)), "; the closed series refuses.")


def main() -> None:
    self_test()
    M = Market()
    P, L = M.P, M.L
    ends = P.ends
    print("Panel:", w.stamp(), "| unit:", w.lines().attrs["unit"], int(L.unit.sum()), "lines | sessions", len(P.days), "to", P.days[-1].date())
    print("Look-ahead, choice at three dates with later days destroyed:", probe(M, ends))
    W, H, N = C["watch_months"], C["hold_months"], C["names"]
    F = np.minimum(ends + 1, len(P.days) - 1)                                      # fills; the last mark is the last session
    sig = range(W, len(ends) - 1)
    of = {(d.year): None for d in P.days}
    fifth = fifth_bounds()
    shape = ("main", *[f"{k} names" for k in C["also_names"]], "volatile left in", "whole tenth", "class")
    part = {k: np.full((len(ends), len(ends)), np.nan) for k in shape}             # cohort x interval, closed below
    cnt = {y: Counter() for y in of}
    lone, book, slots, ending, clsfif = Counter(), [], [], {y: Counter() for y in of}, {y: np.zeros(5) for y in of}
    ranks, nsig = {y: [] for y in of}, 0
    sic2 = L.sic.str.zfill(4).str[:2].to_numpy()
    sic3 = L.sic.str.zfill(4).str[:3].to_numpy()
    top_sic = {y: [] for y in of}
    before, jumps = {}, Counter()
    for m in sig:
        t, s, a = ends[m], ends[m - W], F[m]
        y = P.days[t].year
        ch = choose(M, t, s)
        c = cnt[y]
        c["n"] += 1
        f = ch["f"]
        A = np.array(list(f.values()))
        fails = (~A).sum(axis=0)
        for i, k in enumerate(f):
            lone[k, y] += int(((fails == 1) & ~A[i]).sum())
        raw = np.logical_and.reduce(list(M.filters(t, s, divide=False)[0].values()))
        now = np.logical_and.reduce(A)
        c["class"] += len(ch["class"])
        c["only with the divisor"] += int((now & ~raw).sum())
        c["only without it"] += int((raw & ~now).sum())
        c["slice"] += len(ch["slice"])
        c["least"] = min(c["least"] or 10**6, len(ch["class"]))
        # places by dollars traded among all common shares, one line a company
        pool = np.flatnonzero(f["common, no unit"] & f["primary class"] & (P.exch[t] < 3))
        rank = np.full(len(P.secs), 10**6)
        rank[pool[np.argsort(-ch["usd"][pool], kind="stable")]] = np.arange(1, len(pool) + 1)
        c["pool"] += len(pool)
        early = M.dollars(s)
        rank0 = np.full(len(P.secs), 10**6)
        rank0[pool[np.argsort(-early[pool], kind="stable")]] = np.arange(1, len(pool) + 1)
        ranks[y].append(np.quantile(rank[ch["class"]], [0.05, 0.5, 0.95]))
        bound = fifth.loc[y].to_numpy()
        clsfif[y] += np.bincount(np.searchsorted(bound, rank[ch["class"]], side="left"), minlength=5)
        # fills: next close, volume, no mark; else the next name
        good = P.row[a] & (P.mark[a] & BADDAY == 0)
        fill = {"class": ch["class"][good[ch["class"]]], "whole tenth": ch["slice"][good[ch["slice"]]]}
        cal = ch["calm"][good[ch["calm"]]]
        fill["main"], fill["volatile left in"] = cal[:N], fill["whole tenth"][:N]
        for k in C["also_names"]:
            fill[f"{k} names"] = cal[:k]
        c["passed over at the fill"] += int((~good[ch["calm"][:N]]).sum())
        c["calm left"] = min(c["calm left"] or 10**6, len(cal))
        marks = np.unique(F[m : min(m + H, len(ends) - 1) + 1])
        for k in shape:
            V, seen = held_values(M, fill[k], marks)
            v = V.mean(axis=1)
            part[k][m, m : m + len(marks) - 1] = v[1:] / v[:-1] - 1
            if k == "main":
                hm = P.mark[a + 1 : marks[-1] + 1][:, fill[k]]
                jumps["slots with a jump while held"] += int(((hm & (w.JUMP | w.HUGE)) > 0).any(axis=0).sum())
                jumps["slots with a spike while held"] += int(((hm & w.SPIKE) > 0).any(axis=0).sum())
                jumps["slots with a jump or spike on a day the book is valued"] += int(((P.mark[marks[1:]][:, fill[k]] & (w.JUMP | w.HUGE | w.SPIKE)) > 0).any(axis=0).sum())
                for col, kind in seen:
                    ending[P.days[a].year][kind] += 1
                    before.setdefault(kind, set()).add(int(col))
            elif k == "class":
                cnt[P.days[a].year]["class held"] += len(fill[k])
                cnt[P.days[a].year]["class ends"] += len(seen)
        for col in fill["main"]:
            slots.append((m, int(col), P.days[a], int(P.exch[t, col]), int(rank[col]), int(rank0[col]), float(ch["usd"][col]), int(np.searchsorted(bound, rank[col], side="left")), int(np.searchsorted(bound, rank0[col], side="left"))))
        c["class NYSE"] += int((P.exch[t, ch["class"]] == 0).sum())
        c["class Nasdaq"] += int((P.exch[t, ch["class"]] == 1).sum())
        top_sic[y].append((sic2[ch["class"]], sic3[ch["class"]], sic2[fill["main"]], sic3[fill["main"]]))
        book.append(fill["main"])
        nsig += 1
    S = pd.DataFrame(slots, columns=["m", "col", "day", "exch", "rank", "rank0", "usd", "fifth", "fifth0"])
    S["year"] = S.day.dt.year

    # ---- 1
    print("\n## 1. The class, month-end means")
    rows(["Year", "Names", "fewest in a month", "all listed shares", "place by dollars: 5%, middle, 95%", "in only through the divisor", "out only through it", "Nasdaq share", "tenth", "calm names left, fewest"],
         [[y, round(c["class"] / c["n"]), c["least"], round(c["pool"] / c["n"]), ", ".join(f"{v:.0f}" for v in np.mean(ranks[y], axis=0)), f"{c['only with the divisor'] / c['n']:.0f}", f"{c['only without it'] / c['n']:.0f}",
           f"{c['class Nasdaq'] / c['class']:.0%}", round(c["slice"] / c["n"]), c["calm left"]] for y, c in cnt.items() if c["n"] and y >= ALL["first_year"]])
    print("\nNames a month kept out by one filter alone (they pass every other)")
    per = [(1999, 2005), (2006, 2015), (2016, 2021)]
    rows(["Filter", *[f"{a}-{b}" for a, b in per]], [[k, *[f"{sum(lone[k, y] for y in range(a, b + 1)) / sum(cnt[y]['n'] for y in range(a, b + 1)):.0f}" for a, b in per]] for k in f])

    # ---- 2
    print("\n## 2. The names held (main form)")
    full = S[S.year >= ALL["first_year"]]
    run = []
    for _, g in S.groupby("col"):
        ms = np.sort(g.m.to_numpy())
        run += [len(x) for x in np.split(ms, np.flatnonzero(np.diff(ms) > 1) + 1)]
    at_once = [len(set(np.concatenate(book[i - H + 1 : i + 1]))) for i in range(H - 1, len(book))]
    months_in = [len({j for q in g.m for j in range(q, q + H)}) for _, g in S.groupby("col")]
    print(f"Slots {len(S)} in {nsig} months ({len(full)} from {ALL['first_year']}), different names {S.col.nunique()}; chosen in a row: middle {np.median(run):.0f}, mean {np.mean(run):.1f}, longest {max(run)} months; in the book middle {np.median(months_in):.0f} months; "
          f"different names held at once: middle {np.median(at_once):.0f}, fewest {min(at_once)}; dollars a day of a held name: tenth {S.usd.quantile(.1) / 1e6:.1f}, middle {S.usd.median() / 1e6:.1f} million")
    rows(["Span", "slots", "different names", "NYSE, Nasdaq, American: slots", "NYSE, Nasdaq: class"],
         [[f"{a}-{b}", len(g := S[S.year.between(a, b)]), g.col.nunique(), " / ".join(f"{(g.exch == e).mean():.0%}" for e in range(3)),
           " / ".join(f"{sum(cnt[y][k] for y in range(a, b + 1)) / sum(cnt[y]['class'] for y in range(a, b + 1)):.0%}" for k in ("class NYSE", "class Nasdaq"))] for a, b in per])
    kinds = sorted({k for c in ending.values() for k in c})
    print("\nHeld slots whose line ends or leaves the exchange, by year of purchase")
    rows(["Year", "slots", *kinds, "class: share ending"], [[y, int((S.year == y).sum()), *[ending[y][k] for k in kinds], f"{cnt[y]['class ends'] / max(cnt[y]['class held'], 1):.1%}"] for y in cnt if (S.year == y).any()])
    print("different names:", {k: len(v) for k, v in before.items()}, "| slots passed over at the fill (no volume or a mark):", sum(c["passed over at the fill"] for c in cnt.values()))

    print(dict(jumps))

    # ---- 3
    first = next(i for i in range(len(ends)) if P.days[F[i]].year == ALL["first_year"])
    iv = np.arange(first, len(ends) - 1)
    yr, mo = np.array([P.days[F[i]].year for i in iv]), np.array([P.days[F[i]].month for i in iv])
    assert len(iv) == 12 * (2022 - ALL["first_year"]) and (np.bincount(mo)[1:] == 2022 - ALL["first_year"]).all()
    closed = {k: Secret(np.array([np.mean([part[k][c, i] for c in range(i - H + 1, i + 1)]) for i in iv]), yr, mo) for k in shape}
    del part
    closed["SPY"] = Secret(np.array([M.spy[F[i + 1]] / M.spy[F[i]] - 1 for i in iv]), yr, mo)
    span = {k: (yr >= a) & (yr <= b) for k, (a, b) in SPANS.items()}
    label = {"main": "5 names", "whole tenth": "whole tenth", "class": "class"}
    out = {}
    print("\n## 3. Scatter of the monthly difference, points a year (months | sums of 3 | of 6), and the error of a mean lead (months x 1.25)")
    for ref in ("class", "SPY"):
        print(f"\nless {ref}")
        body = []
        for k in ("main", "3 names", "10 names", "volatile left in", "whole tenth", *(("class",) if ref == "SPY" else ())):
            r = [label.get(k, k)]
            for q, u in span.items():
                z = out[k, ref, q] = scatter(closed[k], closed[ref], u)
                r.append(f"{z[1]:.1%} / {z[3]:.1%} / {z[6]:.1%}; {error(z):.1%}")
            body.append(r)
        rows(["Form", *span], body)
    print("\nError from the sums themselves, main form, no multiplier (3 | 6 months):", {ref: {q: " / ".join(f"{out['main', ref, q][k] / sqrt(out['main', ref, q]['years']):.1%}" for k in (3, 6)) for q in span} for ref in ("class", "SPY")})
    x2 = {ref: np.sort(closed["main"].centred_less(closed[ref]) ** 2)[::-1] for ref in ("class", "SPY")}
    print("Share of all squares that the 5 and the 20 widest of 276 months carry, main form:", {k: f"{v[:5].sum() / v.sum():.0%}, {v[:20].sum() / v.sum():.0%}" for k, v in x2.items()})
    swing = {k: {q: scatter(closed[k], None, u)[1] for q, u in span.items()} for k in ("main", "class", "SPY")}
    drag = {ref: {q: (swing["main"][q] ** 2 - swing[ref][q] ** 2) / 2 for q in span} for ref in ("class", "SPY")}
    rows(["Own swing a year", *span], [[label.get(k, k), *[f"{v:.1%}" for v in d.values()]] for k, d in swing.items()])
    rows(["Money lost to the larger swing, points a year (half the difference of the squares)", *span], [[f"against {k}", *[f"{v * 100:.1f}" for v in d.values()]] for k, d in drag.items()])

    # ---- 4
    print("\n## 4. Cost")
    hs = np.array([spread_table(d) for d in S.day])
    S["g"], S["g0"] = groups(S["rank"].to_numpy()), groups(S.rank0.to_numpy())
    S["half"], S["half0"] = hs[np.arange(len(S)), S.g], hs[np.arange(len(S)), S.g0]
    sides = ALL["half_spread"]["sides_a_year"]
    cost, body = {}, []
    for q, (a, b) in SPANS.items():
        g = S[S.year.between(a, b)]
        cost[q] = g.half.mean() * sides / 100
        body.append([q, " / ".join(f"{(g.g == i).mean():.0%}" for i in range(3)), f"{g.half.mean():.2f}", f"{cost[q] * 100:.2f}", f"{cost[q] * 200:.2f}", " / ".join(f"{(g.g0 == i).mean():.0%}" for i in range(3)), f"{g.half0.mean() * sides:.2f}"])
    rows(["Span", "ranks to 1,000 / to 2,500 / rest", "half spread, %", "cost a year, once", "twice", "the same by the rank before the rise", "cost a year by it"], body)
    chl(M, S, F)

    # ---- 5
    print("\n## 5. Expected size and chance")
    X = ALL["size"]
    les = np.array(X["lesmond_top30_less_group"])[::-1]                            # from the largest fifth, as `fifth` counts
    z10, z20, z30 = (norm.pdf(norm.ppf(1 - p)) / p for p in (0.10, 0.20, 0.30))
    mix = {q: np.bincount(S[S.year.between(a, b)].fifth, minlength=5) / S.year.between(a, b).sum() for q, (a, b) in SPANS.items()}
    fr = {q: np.mean([X["french_top20_less_group_second_fifth"]["until_2009" if y <= 2009 else "from_2010"] for y in range(a, b + 1)]) for q, (a, b) in SPANS.items()}
    big = {q: float(mix[q] @ les) * z10 / z30 / 100 for q in SPANS}
    new = {q: float(mix[q] @ les) / les[3] * fr[q] * z10 / z20 / 100 for q in SPANS}
    print(f"steps from top 30% and top 20% to the top tenth: {z10 / z30:.2f}, {z10 / z20:.2f}; rank at which the fifths end:", {int(y): [int(v) for v in fifth.loc[y]] for y in (1999, 2008, 2021)})
    rows(["Span", "held names by value fifth, largest to smallest", "class", "size of 1980-98 for this contrast", "size of these years"],
         [[q, " / ".join(f"{v:.0%}" for v in mix[q]), " / ".join(f"{v:.0%}" for v in sum(clsfif[y] for y in range(a, b + 1)) / sum(clsfif[y].sum() for y in range(a, b + 1))), f"{big[q] * 100:.1f}", f"{new[q] * 100:.1f}"] for q, (a, b) in SPANS.items()])
    for ref in ("class", "SPY"):
        print(f"\nChance in 100 to see the lead over {'the class' if ref == 'class' else 'SPY (class taken as level with SPY)'}: before cost > after cost once > twice")
        body = []
        for q in SPANS:
            se = error(out["main", ref, q])
            cell = [" > ".join(f"{100 * chance(v - k * cost[q], se):.0f}" for k in (0, 1, 2)) for v in (big[q], big[q] / 2, new[q], new[q] / 2)]
            if ref == "SPY":
                cell.append(f"{100 * chance(new[q] - cost[q] - drag['SPY'][q], se):.0f}")
            body.append([q, f"{se * 100:.1f}", f"{2.487 * se * 100:.1f}", *cell])
        rows(["Span", "error", "seen in 80 of 100", "size of 1980-98", "half", "size of these years", "half", *(["these years, in money, after cost"] if ref == "SPY" else [])], body)

    print("\nThe price of few names, against the class, 1999-2015 and 1999-2021: chance at the size of 1980-98 / of these years, after cost once (every form given the same size and cost)")
    body = []
    for k in ("main", "3 names", "10 names", "volatile left in", "whole tenth"):
        body.append([label.get(k, k), *[f"{error(out[k, 'class', q]) * 100:.1f}: {100 * chance(big[q] - cost[q], error(out[k, 'class', q])):.0f} / {100 * chance(new[q] - cost[q], error(out[k, 'class', q])):.0f}" for q in ("1999-2015", "1999-2021")]])
    rows(["Form", "1999-2015", "1999-2021"], body)
    print("\nThe kindest reading, main form: error from the 6-month sums, no multiplier; after cost once, size of 1980-98 / half / of these years / half")
    body = []
    for ref in ("class", "SPY"):
        for q in ("1999-2015", "1999-2021"):
            se = out["main", ref, q][6] / sqrt(out["main", ref, q]["years"])
            body.append([ref, q, f"{se * 100:.1f}", " / ".join(f"{100 * chance(v - cost[q], se):.0f}" for v in (big[q], big[q] / 2, new[q], new[q] / 2))])
    rows(["Against", "Span", "error", "chance"], body)
    z5 = norm.pdf(norm.ppf(1 - 5 / 1500)) / (5 / 1500)
    q = "1999-2021"
    up = [big[q] / z10 * z5, new[q] / z10 * z5]
    print(f"If the lead went on rising in a straight line to the 5 strongest of 1,500 (step {z5 / z10:.2f} from the tenth; no source supports it): sizes {up[0] * 100:.1f} and {up[1] * 100:.1f}, chances {100 * chance(up[0] - cost[q], error(out['main', 'class', q])):.0f} and {100 * chance(up[1] - cost[q], error(out['main', 'class', q])):.0f} over the class, {q}")

    # ---- 6
    print("\n## 6. Splits of 1999 to 2015, after cost, chance in 100: not stopped | decides | both")
    first_half = mo <= 6
    dev = span["1999-2015"]
    cuts = {k: [(yr >= a) & (yr <= b) for a, b in v] for k, v in ALL["splits"].items()}
    cuts["odd / even half years (January to June / July to December)"] = [dev & first_half, dev & ~first_half]
    flip = first_half ^ (yr % 2 == 0)
    cuts["half years in turn, order changed every year"] = [dev & flip, dev & ~flip]
    for ref in ("class", "SPY"):
        body = []
        for name, us in cuts.items():
            se = [error(scatter(closed["main"], closed[ref], u, sums=(1,))) for u in us]
            co = [np.average([cost_year(S, y) for y in yr[u]]) for u in us]
            r = [name, " / ".join(f"{x * 100:.1f}" for x in se)]
            for size in (big["1999-2015"], new["1999-2015"], new["1999-2015"] / 2, None, 0.0):
                net = [0.0, 0.0] if size is None else [size - x for x in co]
                p1, p2 = norm.cdf(net[0] / se[0]), chance(net[1], se[1])
                r.append(f"{100 * p1:.0f} · {100 * p2:.0f} · {100 * p1 * p2:.1f}")
            body.append(r)
        print(f"\nagainst {ref}")
        rows(["Split", "errors", "size of 1980-98", "size of these years", "half of it", "no lead after cost", "no lead before cost"], body)
    print("\nNew years")
    body = []
    for ref in ("class", "SPY"):
        z = out["main", ref, "2016-2021"]
        se, se5 = error(z), z[1] * ALL["error_times"] / sqrt(5)
        n = new["2016-2021"] - cost["2016-2021"]
        both = 1 / sqrt(1 / error(out["main", ref, "1999-2015"]) ** 2 + 1 / se**2)
        body.append([ref, f"{se * 100:.1f}", f"{100 * norm.cdf(n / se):.0f}", f"{100 * chance(n, se):.0f}", f"{se5 * 100:.1f}", f"{1.645 * se5 * 100:.1f}", f"{2.487 * se5 * 100:.1f}", f"{100 * chance(n, se5):.0f}", f"{100 * chance(n / 2, se5):.0f}", f"{100 * norm.cdf(n / se5):.0f}", f"{both * 100:.1f}"])
    rows(["Against", "2016-21: error", "above zero after cost at the size of these years", "seen", "60 months: error", "seen in 50 of 100", "in 80 of 100", "chance at the size of these years", "at half", "above zero", "1999-2021 weighted: error"], body)

    # ---- 7
    print("\n## 7. One industry? Largest group of today's SIC codes among the picks (share of the picks; share of the same group in the class)")
    body = []
    for y in range(ALL["first_year"], 2022):
        q = [np.concatenate([x[i] for x in top_sic[y]]) for i in range(4)]
        r = [y]
        for cls, pick in ((q[0], q[2]), (q[1], q[3])):
            v, n = np.unique(pick, return_counts=True)
            k = n.argmax()
            r.append(f"{v[k]}: {n[k] / len(pick):.0%}; {(cls == v[k]).mean():.0%}")
        body.append([*r, len(set(S[S.year == y].col))])
    rows(["Year", "two digits", "three digits", "different names bought"], body)
    clump(fr)


def cost_year(S: pd.DataFrame, y: int) -> float:
    return float(S.half[S.year == y].mean()) * ALL["half_spread"]["sides_a_year"] / 100


def chl(M: Market, S: pd.DataFrame, F) -> None:
    """Close-high-low estimate (Abdi, Ranaldo, two-day form, negative products as zero) of the half spread of the names held, over the months held.
    Order of size only. Over the watch window the plain form gives zero: a rising price makes the products negative."""
    P = M.P
    sym = M.L.symbol.to_numpy()
    want = sorted(set(sym[S.col.unique()]))
    x = pq.read_table(w.panel.store() / "clean/stocks.parquet", columns=["ticker", "date", "high", "low", "close"], filters=[("ticker", "in", want), ("date", "<=", pd.Timestamp("2021-12-31").date())]).to_pandas()
    x["date"] = pd.to_datetime(x.date)
    by = {k: g.sort_values("date") for k, g in x.groupby("ticker")}
    est = []
    for m, col in zip(S.m, S.col, strict=True):
        g = by[sym[col]]
        g = g[(g.date > P.days[F[m]]) & (g.date <= P.days[F[min(m + C["hold_months"], len(F) - 1)]]) & (g.low > 0)]
        c, h = np.log(g.close.to_numpy(float)), (np.log(g.high.to_numpy(float)) + np.log(g.low.to_numpy(float))) / 2
        est.append(np.sqrt(np.maximum(0.0, 4 * (c[:-1] - h[:-1]) * (c[:-1] - h[1:]))).mean() / 2 * 100 if len(c) > 5 else np.nan)
    e = pd.Series(est, S.index)
    rows(["Half spread %, names held", *range(1999, 2022)], [["close-high-low estimate, middle name", *[f"{e[S.year == y].median():.2f}" for y in range(1999, 2022)]], ["table used, mean", *[f"{S.half[S.year == y].mean():.2f}" for y in range(1999, 2022)]]])


def clump(_) -> None:
    """Is 1.25 enough? On published portfolios known to the desk: spread of sums over years against single months, whole-sample mean out. Ratios only."""
    x = pd.read_parquet(w.panel.store().parent / "french/clean/25_portfolios_me_prior_12_2__ew_returns_monthly.parquet").reset_index()
    x = x[x.date <= "2021-12-31"].pivot_table(index="date", columns="series", values="value")
    out = []
    for k in (2, 3):
        d = x[f"ME{k} PRIOR5"] - x[[f"ME{k} PRIOR{i}" for i in range(1, 6)]].mean(axis=1)
        d = (d - d.mean()).dropna()
        out.append(f"fifth {k}: " + ", ".join(f"{n} months {d.rolling(n).sum().iloc[n - 1 :: n].std() / (d.std() * sqrt(n)):.2f}" for n in (6, 12, 36)))
    print("\nSpread of sums over the spread if months were independent, French's winners less their size fifth, 1927-2021:", "; ".join(out))


if __name__ == "__main__":
    main()
