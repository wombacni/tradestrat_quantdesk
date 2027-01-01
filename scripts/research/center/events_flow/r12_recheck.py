# ruff: noqa: E501, E741
"""events_flow-r12: blind recount of the first check, written from the plan and its annex alone.

Reads the hourly perpetual tables (bars to 31 December 2024) and the window files of the map. Prints
and saves statistics only. Run:
    r12_recheck.py --out DIR              the eight quarters left alone
    r12_recheck.py --out DIR --invented   the same on random-walk prices with the same holes
    r12_recheck.py --out DIR --trade      one trade from the transfers to the gain
    r12_recheck.py --out DIR --theirs     with the readings of the first check, to close the gap
Numbers refer to the annex of the plan. Where the plan is open the choice is marked CHOICE.
"""

import argparse
import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import sparse
from scipy.stats import norm, rankdata

ROOT = Path(__file__).resolve().parents[4]
STORE = Path(os.environ["QUANTDESK_STORE"])
TABLES = STORE / "nl_results/crypto_base/dev"
PEOPLE = STORE / "nl_results/center/ef_linked_coins/people"
sys.path[:0] = [str(ROOT / "scripts/nl"), str(ROOT / "scripts/data"),
                str(ROOT / "scripts/research/center/events_flow")]
from crypto_base import tables as ct  # noqa: E402
from r05_count import homes  # noqa: E402

NOT_ASSETS = {"USDC", "BUSD", "TUSD", "FDUSD", "USDT", "DAI", "USDP", "UST"}
BASKETS = {"DEFIUSDT", "BTCDOMUSDT", "FOOTBALLUSDT", "BLUEBIRDUSDT"}
QUARTERS = ["2021Q2", "2021Q3", "2022Q2", "2022Q4", "2023Q1", "2023Q4", "2024Q1", "2024Q4"]
SPANS = (24, 48, 72)
FEE, SHARE, HELD, LEAST, TWINS, SEED = 0.0005, 0.2, 72, 20, 200, 7_100_401
HOUR, DAY = pd.Timedelta(hours=1), pd.Timedelta(days=1)
# The readings the first check took where they differ from those chosen blind (found after my figures
# were saved, by reading r12_check.py and what it calls). Empty: the blind recount.
THEIRS: set[str] = set()
ALL_THEIRS = {"people", "trade", "age", "first_life", "open_set", "linked_only", "beta", "spread", "lots"}


class Bars:
    def __init__(self, invented: bool, seed: int = 99):
        self.t = ct.grid("um", 60)
        self.coins = pd.read_csv(TABLES / "coins.csv").query("market == 'um'").reset_index(drop=True)

        def table(k):
            return np.load(TABLES / "um_60" / f"{k}.npy").astype(float)

        self.close, self.quote, self.hs, self.fund = (table(k) for k in
                                                      ("close", "quote", "hs", "funding"))
        assert self.close.shape == (len(self.coins), len(self.t))
        assert self.t[-1] == pd.Timestamp("2025-01-01"), self.t[-1]
        if invented:
            rng = np.random.default_rng(seed)
            n, m = self.close.shape
            step = 0.008 * rng.standard_normal(m)[None, :] + 0.01 * rng.standard_normal((n, m))
            walk = np.exp(np.cumsum(step - 0.5 * (0.008**2 + 0.01**2), axis=1))
            self.close = np.where(np.isfinite(self.close), walk, np.nan)
        self.hs_missing = np.nanpercentile(self.hs, 99)                                   # annex 10
        # annex 1, 3: day d holds the bars that end in (d 00:00, d+1 00:00]
        nd = len(self.t) // 24
        self.days = pd.date_range("2020-01-01", periods=nd)
        dq = np.nan_to_num(self.quote).reshape(len(self.coins), nd, 24).sum(axis=2)
        self.day_close = self.close[:, 23::24]
        pos = pd.DataFrame(np.where(dq > 0, dq, np.nan).T)
        self.med = pos.rolling(30, min_periods=20).median().to_numpy().T
        out = (self.coins.asset.isin(NOT_ASSETS) | self.coins.symbol.isin(BASKETS)).to_numpy()
        self.on = ((self.med > 1e7) & (np.cumsum(dq > 0, axis=1) >= 30) & (dq > 0)
                   & ~out[:, None])
        self.traded = dq > 0
        self.first = [self.t[np.argmax(np.isfinite(self.close[i]))] - HOUR
                      for i in range(len(self.coins))]
        self.rows = {s: list(g.index) for s, g in self.coins.groupby("symbol")}

    def day(self, d) -> int:
        return (pd.Timestamp(d) - self.days[0]).days

    def lives(self, symbol: str) -> list[int]:
        rows = self.rows.get(symbol, [])
        return rows[:1] if "first_life" in THEIRS else rows

    def row_on(self, symbol: str, d: int):
        """The table row of the symbol that stands on the list at the end of day d, or None."""
        for i in self.lives(symbol):
            if self.on[i, d]:
                return i
        return None


# ------------------------------------------------------------------------------------- the map
def chance(m: np.ndarray) -> np.ndarray:
    """Pair weights that the row sums alone would give: a_i a_j, empty diagonal, row sums m."""
    a = m / np.sqrt(max(m.sum(), 1.0))
    for _ in range(200):
        a = np.where(m > 0, np.sqrt(a * m / np.maximum(a.sum() - a, 1e-12)), 0.0)
    e = np.outer(a, a)
    np.fill_diagonal(e, 0.0)
    return e


def windows(bars: Bars, kind: pd.Series) -> list[dict]:
    out = []
    for f in sorted(PEOPLE.glob("month_*.parquet")):
        days = [pd.Timestamp(d) for d in json.loads(f.with_suffix(".json").read_text())["d"]]
        x = pd.read_parquet(f)
        x["coin"] = x.coin.astype(str)
        x = x[x.side.isin([0, 1])]
        names = []
        for s in sorted(x.coin.unique()):
            if not str(kind.get(s, "D")).startswith(("A", "B")):
                continue
            listed = sum(bars.row_on(s, bars.day(d)) is not None for d in days)
            if listed >= len(days) / 2:
                names.append(s)
        x = x[x.coin.isin(names)]
        who = pd.factorize(x.who)[0]
        col = pd.Categorical(x.coin, categories=names).codes
        ones = np.ones(len(x))
        any_side = sparse.csr_matrix((ones, (who, col)), shape=(who.max() + 1, len(names)))
        any_side.data[:] = 1.0                       # a person holds a coin or does not
        keep = np.arange(len(names))
        while True:   # CHOICE: a person's coins are counted over both sides together
            m = any_side[:, keep]
            multi = np.asarray(m.sum(axis=1)).ravel() >= 2
            people = np.asarray(m[multi].sum(axis=0)).ravel()
            if (people >= 50).all():
                break
            keep = keep[people >= 50]
        n = len(keep)
        O, E = np.zeros((n, n)), np.zeros((n, n))
        for side in (0, 1):
            h = (x.side == side).to_numpy()
            m = sparse.csr_matrix((ones[h], (who[h], col[h])), shape=any_side.shape)
            m.data[:] = 1.0
            m = m[:, keep]
            k = np.asarray(m.sum(axis=1)).ravel()
            m, k = m[k >= 2], k[k >= 2]
            o = (m.T @ sparse.diags(1.0 / (k - 1)) @ m).toarray()
            np.fill_diagonal(o, 0.0)
            O += o
            E += chance(o.sum(axis=1))
        names = [names[i] for i in keep]
        last = max(days)
        d = bars.day(last)
        trade, age, home, row = [], [], [], []
        for s in names:
            rows = bars.lives(s)
            alive = [i for i in rows if bars.first[i] <= last and bars.traded[i, :d + 1].any()]
            i = max(alive, key=lambda r: bars.first[r])
            row.append(i)
            # CHOICE: size and age as they stand on the last day of the window
            value = bars.med[i, d]
            if not np.isfinite(value):
                value = np.nanmedian([bars.med[i, bars.day(v)] for v in days])
            trade.append(value)
            age.append(max((last - bars.first[i].normalize()).days, 1))
            home.append(1.0 if kind[s].startswith("A") else 0.0)
        if "people" in THEIRS:       # all holders of a coin, plus one
            held = x[x.coin.isin(names)].drop_duplicates(["who", "coin"]).groupby("coin").size()
            people = held.reindex(names).to_numpy() + 1.0
        if "trade" in THEIRS:        # mean over the window's days of the 30-day middle
            trade = [np.nanmean([bars.med[i, bars.day(v)] for v in days]) for i in row]
        if "age" in THEIRS:          # from the end of the first bar of the symbol
            age = [max((last - bars.first[bars.rows[s][0]] - HOUR).days, 1) for s in names]
        out.append(dict(file=f.name, days=days, end=last, names=names, O=O, E=E,
                        people=people, trade=np.array(trade), age=np.array(age, float),
                        home=np.array(home)))
    return sorted(out, key=lambda w: w["end"])


def residual_links(O, E, w: dict) -> np.ndarray:
    """Annex 4: what log size and log age and the home of the pair leave of log((O+1)/(E+1))."""
    n = len(w["names"])
    i, j = np.triu_indices(n, 1)
    y = np.log((O[i, j] + 1) / (E[i, j] + 1))
    cols = [np.ones(len(i))]
    for v in (np.log(w["people"]), np.log(w["trade"]), np.log(w["age"])):
        cols += [v[i] + v[j], np.abs(v[i] - v[j])]
    h = w["home"]
    cols += [((h[i] == 1) & (h[j] == 1)).astype(float), (h[i] != h[j]).astype(float)]
    a = np.column_stack(cols)
    rest = y - a @ np.linalg.lstsq(a, y, rcond=None)[0]
    W = np.zeros((n, n))
    W[i, j] = W[j, i] = np.maximum(rest, 0.0)
    return W


class Map:
    def __init__(self, ws: list[dict], day: pd.Timestamp):
        used = [w for w in ws if w["end"] <= day][-3:]   # CHOICE: fewer than three are allowed
        new = used[-1]
        self.used, self.new, self.names = [w["file"] for w in used], new, new["names"]
        at = {s: k for k, s in enumerate(self.names)}
        n = len(self.names)
        O, E = np.zeros((n, n)), np.zeros((n, n))
        for w in used:
            mine = np.array([k for k, s in enumerate(w["names"]) if s in at])
            there = np.array([at[w["names"][k]] for k in mine])
            O[np.ix_(there, there)] += w["O"][np.ix_(mine, mine)]
            E[np.ix_(there, there)] += w["E"][np.ix_(mine, mine)]
        self.O, self.E = O, E
        self.W = residual_links(O, E, new)


def betas(bars: Bars, m: int) -> np.ndarray:
    """Annex 5: daily log moves of the 180 days ending on the map's day."""
    with np.errstate(invalid="ignore"):
        r = np.diff(np.log(bars.day_close[:, m - 180:m + 1]), axis=1)
    listed = np.flatnonzero(bars.on[:, m])
    part = r[listed]
    count = np.isfinite(part).sum(axis=0)
    market = np.where(count > 0, np.nansum(part, axis=0) / np.maximum(count, 1), np.nan)
    out = np.ones(len(bars.coins))
    for i in range(len(bars.coins)):
        ok = np.isfinite(r[i]) & np.isfinite(market)
        if ok.sum() >= 60 and "beta" in THEIRS:     # centred on all 180 days, not the coin's own
            x, y = market - np.nanmean(market), r[i] - np.nanmean(r[i])
            out[i] = np.clip(np.nansum(x * y) / np.nansum(np.where(np.isfinite(y), x * x, 0.0)), 0.0, 3.0)
        elif ok.sum() >= 60:
            x, y = market[ok] - market[ok].mean(), r[i][ok] - r[i][ok].mean()
            out[i] = np.clip((x @ y) / (x @ x), 0.0, 3.0)
    return out


# --------------------------------------------------------------------------------- the ranking
def lots(bars: Bars, ws) -> list[dict]:
    if "lots" in THEIRS:            # their draws, so that the twins can be compared one by one
        n = bars.coins.groupby("symbol").cumcount()
        cols = [s if k == 0 else f"{s}#{k}" for s, k, a in zip(bars.coins.symbol, n, bars.coins.asset, strict=True)
                if s.removesuffix("USDT") not in NOT_ASSETS and s not in BASKETS]
        return [dict(zip(cols, np.random.default_rng(20270102 + j).random(len(cols)), strict=True))
                for j in range(TWINS)]
    rng = np.random.default_rng(SEED)
    names = sorted({s for w in ws for s in w["names"]})
    return [dict(zip(names, rng.random(len(names)), strict=True)) for _ in range(TWINS)]


def exchanged(bars: Bars, mp: Map, m: int, lot: list[dict]) -> np.ndarray:
    """Annex 11: for each twin, the coin whose links each coin takes."""
    usual = []
    for k, s in enumerate(mp.names):
        vals = [bars.med[i, m] for i in bars.lives(s) if np.isfinite(bars.med[i, m])
                and bars.traded[i, m]]
        usual.append(vals[-1] if vals else mp.new["trade"][k])
    thirds = np.array_split(np.argsort(usual, kind="stable"), 3)
    if "lots" in THEIRS:
        usual = [bars.med[bars.lives(s)[0], m] for s in mp.names]
        third = np.ceil(rankdata(np.nan_to_num(usual), "ordinal") / len(usual) * 3).astype(int)
        thirds = [np.flatnonzero(third == j) for j in (1, 2, 3)]
    perm = np.tile(np.arange(len(mp.names)), (len(lot), 1))
    for t, one in enumerate(lot):
        for third in thirds:
            order = sorted(third, key=lambda k: one[mp.names[k]])
            perm[t, order] = order[1:] + order[:1]
    return perm


def places(x: np.ndarray) -> np.ndarray:
    """Annex 7. Rows of x; +inf marks a coin without a value, it gets NaN."""
    n = np.isfinite(x).sum(axis=-1, keepdims=True)
    r = rankdata(x, axis=-1)
    with np.errstate(invalid="ignore"):
        return np.where(np.isfinite(x), norm.ppf((r - 0.5) / n), np.nan)


def reaches(bars: Bars, past: int, qstart: int) -> bool:
    """May a move start at bar ``past``?"""
    if "open_set" in THEIRS:     # the bar itself must end inside one of the eight quarters
        return str((bars.t[past] - pd.Timedelta(seconds=1)).to_period("Q")) in QUARTERS
    return past >= qstart        # CHOICE: a move must lie inside the ranking's quarter


def scores(bars: Bars, rows, k: int, qstart: int, beta, W: np.ndarray, want_detail=False):
    """W: (books, n, n). Returns circle score (books, n), own score (books, n)."""
    n = len(rows)
    total = np.zeros((len(W), n))
    own_total = np.zeros((len(W), n))
    count = np.zeros((len(W), n))
    detail = {}
    for h in SPANS:
        if not reaches(bars, k - h, qstart):
            continue
        have = np.isfinite(bars.close[rows, k - h])
        if "linked_only" in THEIRS:      # own move over the coins with a link only
            have = have & (W[0].sum(axis=1) > 0)
        if have.sum() < LEAST:
            continue
        idx = np.flatnonzero(have)
        y = np.log(bars.close[rows[idx], k] / bars.close[rows[idx], k - h])
        a = np.column_stack([np.ones(len(idx)), beta[rows[idx]]])
        e = y - a @ np.linalg.lstsq(a, y, rcond=None)[0]
        lim = 5 * 1.48 * np.median(np.abs(e))
        e = np.clip(e, -lim, lim)
        sub = W[:, idx][:, :, idx]
        den = sub.sum(axis=2)
        # CHOICE: a coin that fell counts as a rise of zero and keeps its weight
        num = sub @ np.maximum(e, 0.0)
        circle = np.where(den > 0, num / np.where(den > 0, den, 1.0), np.inf)
        pc = places(circle)
        po = places(e[None, :])[0]
        got = np.isfinite(pc)
        part = np.where(got, pc - po, 0.0)
        total[:, idx] += part
        own_total[:, idx] += np.where(got, -po, 0.0)
        count[:, idx] += got
        if want_detail:
            detail[h] = dict(idx=idx, e=e, raw=np.expm1(y), circle=circle[0], pc=pc[0], po=po,
                             beta=beta[rows[idx]])
    with np.errstate(invalid="ignore"):
        s = np.where(count > 0, total / np.maximum(count, 1), np.nan)
        o = np.where(count > 0, own_total / np.maximum(count, 1), np.nan)
    return s, o, detail


def stakes(score: np.ndarray) -> np.ndarray:
    """Annex 9: signed stake of one part, in account units."""
    have = np.isfinite(score)
    n = have.sum()
    out = np.zeros(len(score))
    if n == 0:
        return out
    s = np.round(score[have], 10)
    weight = np.zeros(n)
    for sign in (1.0, -1.0):
        values, inverse, sizes = np.unique(-sign * s, return_inverse=True, return_counts=True)
        before = np.cumsum(sizes) - sizes
        filled = np.clip(SHARE * n - before, 0.0, sizes)
        weight += sign * (filled / sizes)[inverse]
    out[have] = weight / (SHARE * n) / 24.0
    return out


# ------------------------------------------------------------------------------------ the book
class Quarter:
    def __init__(self, bars: Bars, name: str):
        p = pd.Period(name, freq="Q")
        self.start = p.start_time
        self.stop = (p + 1).start_time
        self.a = bars.t.get_loc(self.start)          # the bar that ends at 00:00: day before
        self.b = bars.t.get_loc(self.stop) if self.stop in bars.t else len(bars.t) - 1
        self.close = bars.close[:, self.a:self.b + 1]
        self.P = pd.DataFrame(self.close.T).ffill().to_numpy().T
        seg = bars.hs[:, self.a:self.b + 1]
        missing = bars.hs_missing
        if "spread" in THEIRS:       # 99th percentile of the open bars only
            open_ = (bars.t - pd.Timedelta(seconds=1)).to_period("Q").astype(str).isin(QUARTERS)
            coin = ~(bars.coins.symbol.isin(BASKETS) | bars.coins.symbol.str.removesuffix("USDT").isin(NOT_ASSETS))
            missing = np.nanpercentile(bars.hs[coin.to_numpy()][:, open_], 99)
        self.price_cost = FEE + np.where(np.isfinite(seg), seg, missing)
        self.fund = np.nan_to_num(bars.fund[:, self.a:self.b + 1])
        L = self.b - self.a + 1
        nxt = np.full((len(bars.coins), L), L - 1)
        seen = np.full(len(bars.coins), L - 1)
        for j in range(L - 1, -1, -1):
            seen = np.where(np.isfinite(self.close[:, j]), j, seen)
            nxt[:, j] = seen
        self.next_bar = nxt
        self.L = L


def order(q: Quarter, delta: np.ndarray, book, rows, stake, fill: int):
    """One part into the array of unit changes (books, coins, hours); fill is counted from q.a."""
    held = (stake != 0) & np.isfinite(q.close[rows, fill])       # no bar, no order
    r = rows[held]
    units = stake[held] / q.close[r, fill]
    out = min(fill + HELD, q.L - 1)
    ex = q.next_bar[r, out]                                       # no bar at the end: next bar
    np.add.at(delta[book], (r, np.full(len(r), fill)), units)
    np.add.at(delta[book], (r, ex), -units)
    return r, units, ex


def account(q: Quarter, delta: np.ndarray) -> dict[str, np.ndarray]:
    """Hourly gain before cost, cost, funding for one book: delta is coins x hours."""
    units = np.cumsum(delta, axis=1)
    before = np.zeros_like(units)
    before[:, 1:] = units[:, :-1]
    P = np.nan_to_num(q.P)
    move = np.zeros_like(P)
    move[:, 1:] = np.where(np.isfinite(q.P[:, :-1]), np.nan_to_num(np.diff(q.P, axis=1)), 0.0)
    gross = (before * move).sum(axis=0)
    traded = np.where(np.abs(delta) > 1e-15, np.abs(delta), 0.0)
    cost = (traded * P * q.price_cost).sum(axis=0)
    fund = (before * P * q.fund).sum(axis=0)
    return dict(gross=gross, cost=cost, fund=fund)


def run(bars: Bars, ws, quarter: str, maps: dict, lot, cache: dict):
    q = Quarter(bars, quarter)
    books = TWINS + 2                                # 0 rule, 1 own move, then the twins
    delta = np.zeros((books, len(bars.coins), q.L))
    n_rank, n_coins = 0, []
    t = q.start
    while t < q.stop:
        k = bars.t.get_loc(t) if t in bars.t else None
        skip = "open_set" in THEIRS and t == q.start          # its last hour lies in the quarter before
        if k is None or k + 1 >= q.b or skip:        # annex 9: no fill on or after the last bar
            t += 6 * HOUR
            continue
        last_hour = (t - HOUR).normalize()
        day = last_hour - pd.Timedelta(days=last_hour.day_of_week + 8)                     # annex 2
        if day not in maps:
            mp = Map(ws, day)
            m = bars.day(day)
            maps[day] = (mp, betas(bars, m), exchanged(bars, mp, m, lot))
        mp, beta, perm = maps[day]
        m, d2 = bars.day(day), bars.day(last_hour - DAY)                                  # annex 3
        pick, rows = [], []
        for c, s in enumerate(mp.names):
            i = bars.row_on(s, m)
            if (i is None or not bars.on[i, d2] or not np.isfinite(bars.close[i, k])
                    or k < 24 or not np.isfinite(bars.close[i, k - 24])):
                continue
            pick.append(c)
            rows.append(i)
        pick, rows = np.array(pick, int), np.array(rows, int)
        if len(rows) >= LEAST and reaches(bars, k - 24, q.a):
            W = np.empty((TWINS + 1, len(pick), len(pick)))
            W[0] = mp.W[np.ix_(pick, pick)]
            for j in range(TWINS):
                to = perm[j][pick]
                W[j + 1] = mp.W[np.ix_(to, to)]
            s, o, _ = scores(bars, rows, k, q.a, beta, W)
            fill = k + 1 - q.a
            order(q, delta, 0, rows, stakes(s[0]), fill)
            order(q, delta, 1, rows, stakes(o[0]), fill)
            for j in range(TWINS):
                order(q, delta, j + 2, rows, stakes(s[j + 1]), fill)
            n_rank += 1
            n_coins.append(int(np.isfinite(s[0]).sum()))
        t += 6 * HOUR
    results = [account(q, delta[b]) for b in range(books)]
    hours = bars.t[q.a:q.b + 1][1:]                  # the first bar belongs to the day before
    for r in results:
        assert abs(r["gross"][0]) + r["cost"][0] + abs(r["fund"][0]) == 0
        for key in r:
            r[key] = r[key][1:]
    cache[quarter] = dict(rankings=n_rank, coins=[min(n_coins), float(np.median(n_coins)),
                                                  max(n_coins)])
    return hours, results


# ----------------------------------------------------------------------------------- figures
def yearly(x: np.ndarray, days: int) -> float:
    return float(100 * x.sum() / days * 365)


def ratio(daily: np.ndarray) -> float:
    return float(daily.mean() / daily.std(ddof=1) * np.sqrt(365))


def drawdown(x: np.ndarray) -> tuple[float, float]:
    eq = 1.0 + np.cumsum(x)
    peak = np.maximum.accumulate(np.maximum(eq, 1.0))
    return float(100 * (eq - peak).min()), float(100 * (eq / peak - 1).min())


def figures(bars, ws, out: Path, tag: str) -> None:
    kind_maps, info = {}, {}
    lot = lots(bars, ws)
    series = []                                          # per quarter: (hours, results)
    for quarter in QUARTERS:
        series.append(run(bars, ws, quarter, kind_maps, lot, info))
        print(quarter, info[quarter], flush=True)
    hours = series[0][0]
    for h, _ in series[1:]:
        hours = hours.append(h)
    day = (hours - HOUR).normalize()
    books = TWINS + 2
    flat = [{k: np.concatenate([res[b][k] for _, res in series]) for k in ("gross", "cost", "fund")}
            for b in range(books)]
    net = [f["gross"] - f["cost"] - f["fund"] for f in flat]
    daily = [pd.Series(x).groupby(day).sum() for x in net]
    days = len(daily[0])
    assert days == 731, days
    twice = [f["gross"] - 2 * f["cost"] - f["fund"] for f in flat]
    quarter_of = day.to_period("Q").astype(str)
    report = {"days": days, "info": info, "hs_missing_bp": float(bars.hs_missing * 1e4)}
    for b, name in ((0, "rule"), (1, "own")):
        f = flat[b]
        tw = pd.Series(twice[b]).groupby(day).sum()
        report[name] = dict(
            gross=yearly(f["gross"], days), cost=yearly(f["cost"], days),
            funding=yearly(-f["fund"], days), net=yearly(net[b], days),
            twice=yearly(twice[b], days), ratio=ratio(daily[b].to_numpy()),
            ratio_twice=ratio(tw.to_numpy()),
            drawdown_hour_account=drawdown(net[b])[0], drawdown_hour_of_peak=drawdown(net[b])[1],
            worst_day=float(100 * daily[b].min()),
            quarters={k: float(100 * v) for k, v in
                      pd.Series(net[b]).groupby(quarter_of).sum().items()},
            quarters_gross={k: float(100 * v) for k, v in
                            pd.Series(f["gross"]).groupby(quarter_of).sum().items()})
    twin_net = np.array([yearly(net[b], days) for b in range(2, books)])
    twin_gross = np.array([yearly(flat[b]["gross"], days) for b in range(2, books)])
    twin_cost = np.array([yearly(flat[b]["cost"], days) for b in range(2, books)])
    twin_ratio = np.array([ratio(daily[b].to_numpy()) for b in range(2, books)])
    r = report["rule"]
    report["twins"] = dict(
        net_mean=float(twin_net.mean()), net_sd=float(twin_net.std(ddof=1)),
        net_q05=float(np.quantile(twin_net, .05)), net_q50=float(np.median(twin_net)),
        net_q95=float(np.quantile(twin_net, .95)), net_max=float(twin_net.max()),
        gross_mean=float(twin_gross.mean()), cost_mean=float(twin_cost.mean()),
        ratio_mean=float(twin_ratio.mean()), beaten=float((twin_net < r["net"]).mean()))
    diff = daily[0] - daily[1]
    week = diff.groupby(diff.index - pd.to_timedelta(diff.index.day_of_week, unit="D")).sum()
    errors = float(week.mean() / (week.std(ddof=1) / np.sqrt(len(week))))
    lead = float(r["net"] - report["own"]["net"])
    above = sum(v > 0 for v in r["quarters"].values())
    lines = {"1 ratio >= 0.7": [r["ratio"], r["ratio"] >= 0.7],
             "2 above zero at twice the cost": [r["twice"], r["twice"] > 0],
             "3 share of twins beaten": [report["twins"]["beaten"],
                                         report["twins"]["beaten"] >= 0.95],
             "4 lead over own move in errors": [errors, errors > 1.0],
             "5 quarters above zero": [above, above >= 5]}
    ok = {k[0]: bool(v[1]) for k, v in lines.items()}
    if all(ok.values()):
        word = "HELD"
    elif ok["1"] and ok["2"] and ok["5"] and not (ok["3"] and ok["4"]):
        word = "PAYS, CIRCLE NOT SHOWN"
    elif ok["3"] and ok["4"] and not (ok["1"] and ok["2"] and ok["5"]):
        word = "CIRCLE HINTED, MONEY MISSED"
    else:
        word = "NOT SHOWN"
    report["lines"] = {k: [float(v[0]), bool(v[1])] for k, v in lines.items()}
    report["word"] = word
    report["lead_net"], report["weeks"] = lead, len(week)
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{tag}.json").write_text(json.dumps(report, indent=1))
    frame = pd.DataFrame({"rule": daily[0], "own": daily[1],
                          "twin_mean": np.mean([d.to_numpy() for d in daily[2:]], axis=0)})
    for name, b in (("rule", 0), ("own", 1)):
        for key in ("gross", "cost", "fund"):
            frame[f"{name}_{key}"] = pd.Series(flat[b][key]).groupby(day).sum()
    frame.to_csv(out / f"{tag}_daily.csv")
    np.save(out / f"{tag}_twin_net.npy", twin_net)
    print(json.dumps(report, indent=1))


# -------------------------------------------------------------------------------- one trade
def one_trade(bars, ws, when: str) -> None:
    t = pd.Timestamp(when)
    q = Quarter(bars, str(t.to_period("Q")))
    k = bars.t.get_loc(t)
    last_hour = (t - HOUR).normalize()
    day = last_hour - pd.Timedelta(days=last_hour.day_of_week + 8)
    mp = Map(ws, day)
    m, d2 = bars.day(day), bars.day(last_hour - DAY)
    beta = betas(bars, m)
    pick, rows = [], []
    for c, s in enumerate(mp.names):
        i = bars.row_on(s, m)
        if i is None or not bars.on[i, d2] or not np.isfinite(bars.close[i, [k, k - 24]]).all():
            continue
        pick.append(c)
        rows.append(i)
    pick, rows = np.array(pick), np.array(rows)
    s, o, det = scores(bars, rows, k, q.a, beta, mp.W[np.ix_(pick, pick)][None], True)
    stake = stakes(s[0])
    j = int(np.nanargmax(s[0]))                   # the coin with the highest score: bought
    c = int(pick[j])
    coin = mp.names[c]
    print("ranking", t, "| map day", day.date(), "| windows", mp.used, "| second list day",
          (last_hour - DAY).date(), "| coins on map", len(mp.names), "| ranked", len(rows))
    print("coin", coin, "| score", round(float(s[0, j]), 3), "| rank from top: 1 | stake",
          f"{stake[j]:.6f} of the account (a full place is {1 / 24 / (SHARE * len(rows)):.6f})")
    links = mp.W[c, pick]
    top = np.argsort(-links)[:5]
    print("links to coins present above zero:", int((links > 0).sum()), "| sum of weights",
          round(float(links.sum()), 3))
    for p in top:
        other = int(pick[p])
        share = links[p] / links.sum()
        moves = ", ".join(f"{h}h {100 * det[h]['e'][list(det[h]['idx']).index(p)]:+.1f}%"
                          for h in det if p in det[h]["idx"])
        print(f"  {mp.names[other]:12s} weight {links[p]:.3f} ({100 * share:.1f}% of the sum) | "
              f"shared owners O {mp.O[c, other]:.1f}, by chance E {mp.E[c, other]:.1f} | "
              f"own moves {moves}")
    for h, d in det.items():
        a = list(d["idx"]).index(j)
        print(f"  {h}h: move {100 * d['raw'][a]:+.2f}%, beta {d['beta'][a]:.2f}, own move "
              f"{100 * d['e'][a]:+.2f}%, circle's rises {100 * d['circle'][a]:.2f}%, place of "
              f"circle {d['pc'][a]:+.3f}, place of own {d['po'][a]:+.3f}, score "
              f"{d['pc'][a] - d['po'][a]:+.3f}")
    fill = k + 1
    ex = int(q.next_bar[rows[j], min(fill - q.a + HELD, q.L - 1)]) + q.a
    units = stake[j] / bars.close[rows[j], fill]
    hs_in = bars.hs[rows[j], fill]
    hs_out = bars.hs[rows[j], ex]
    price = pd.Series(bars.close[rows[j], fill:ex + 1]).ffill().to_numpy()
    gain = units * (price[-1] - price[0])
    cost = units * (price[0] * (FEE + hs_in) + price[-1] * (FEE + hs_out))
    fund = units * np.sum(price[1:] * bars.fund[rows[j], fill + 1:ex + 1])
    paid = int(np.count_nonzero(bars.fund[rows[j], fill + 1:ex + 1]))
    print(f"fill {bars.t[fill]} exit {bars.t[ex]} | half-spread in {hs_in * 1e4:.1f} bp, out "
          f"{hs_out * 1e4:.1f} bp, fee 5 bp | price move {100 * (price[-1] / price[0] - 1):+.2f}% | "
          f"funding payments {paid}")
    print(f"in basis points of the account: gain {gain * 1e4:+.3f}, cost {cost * 1e4:.3f} (before "
          f"netting with other parts), funding {-fund * 1e4:+.3f}, after all "
          f"{(gain - cost - fund) * 1e4:+.3f}")
    print_people(bars, mp, coin, [mp.names[int(pick[p])] for p in top[:3]])


def print_people(bars, mp, coin, partners) -> None:
    w = mp.new
    x = pd.read_parquet(PEOPLE / w["file"])
    x["coin"] = x.coin.astype(str)
    x = x[x.coin.isin(w["names"])]
    for side in (0, 1):
        g = x[x.side == side].drop_duplicates(["who", "coin"])
        k = g.groupby("who").size()
        for other in partners:
            both = sorted(set(g.who[g.coin == coin]) & set(g.who[g.coin == other]))
            few = sorted(both, key=lambda p: (k[p], p))[:3]
            shown = "; ".join(f"person {p} holds {k[p]} coins, gives the pair {1 / (k[p] - 1):.3f}"
                              for p in few)
            total = sum(1 / (k[p] - 1) for p in both)
            print(f"side {'got' if side == 0 else 'sent'}, {coin}-{other}: {len(both)} people in "
                  f"window {w['file']}, together {total:.1f}. {shown}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--invented", action="store_true")
    ap.add_argument("--trade", default="")
    ap.add_argument("--theirs", action="store_true")
    a = ap.parse_args()
    if a.theirs:
        THEIRS.update(ALL_THEIRS)
    bars = Bars(a.invented)
    ws = windows(bars, homes())
    print("windows", len(ws), "| coins per window", [len(w["names"]) for w in ws])
    if a.trade:
        one_trade(bars, ws, a.trade)
    else:
        figures(bars, ws, Path(a.out), "theirs" if a.theirs else "invented" if a.invented else "left_alone")


if __name__ == "__main__":
    main()
