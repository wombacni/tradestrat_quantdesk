"""Checker's own recount of models-r12 from ``models-r12_recount_plan.md`` alone.

Of funding and prices only the eight learning quarters are kept: they are cut out of the arrays
before anything is calculated. Trade (``quote``) is read for all days to 2024. Statistics only.

Readings chosen where the plan is silent (each is a switch in ``Opt`` so that it can be cut):
- list: median over the days with trade among the last 30 calendar days (at least 20 of them);
- the payment interval: the sum of the intervals of the payments found, over the hours of the span
  (so a change from 8 to 4 hours inside a quarter is counted as it was); payments a year are the
  payments found over the hours they cover;
- gap rows need their own condition and a funding file (for the interval), not the 95% rule;
- usual trade: the median, over the quarter before plus the first 31 days of the quarter, of the
  list's own 30-day middle; where a coin has none, the median of its daily dollars there;
- error clustered by asset (CR1); the dealt range is slope + middle 95% of the dealt slopes;
- a dealt path with a hole is filled from that coin's nearest quarter with a rate;
- B(a): the rows of the quarter (45 days listed, funding 95% complete on the listed span), the
  funding then averaged over all hours of the quarter, hours without a payment as 0.
"""

from __future__ import annotations

import argparse
import io
import json
import sys
import zipfile
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[1]))
from r12_classes import kind  # noqa: E402

STORE = Path("/Users/wombacni/Documents/tradestrat_quantdesk/data/store")
DEV = STORE / "nl_results/crypto_base/dev"
FUND = STORE / "ext/crypto_archive/raw/data/futures/um/monthly/fundingRate"
QUARTERS = ("2021Q1", "2021Q3", "2022Q1", "2022Q3", "2023Q2", "2023Q3", "2024Q2", "2024Q4")
BILL = {2021: 8.5, 2022: 12.4, 2023: 18.5, 2024: 18.3}
UM0 = pd.Timestamp("2020-01-01")
SPOT0 = pd.Timestamp("2017-08-01")
HOUR_MS = 3_600_000


@dataclass
class Opt:
    window_traded: bool = False  # list: the last 30 days WITH trade instead of 30 calendar days
    age: int = 30  # days with trade since the start
    on_days: int = 45  # days on the list in the quarter
    trade: str = "usual"  # usual | daily | none
    thin: bool = True  # keep rates that are not from chain or rule
    factor: float = 0.9
    draws: int = 2000
    held_listed_day30: bool = False  # B(b): only coins on the list on day 30
    drop: str = ""  # asset left out


def qdates(q: str) -> tuple[pd.Timestamp, pd.Timestamp]:
    p = pd.Period(q, freq="Q")
    return p.start_time.normalize(), p.end_time.normalize()


def multiplier(symbol: str) -> float:
    for pre, m in (("1000000", 1e6), ("1000", 1e3), ("1M", 1e6)):
        if symbol.startswith(pre):
            return m
    return 1.0


class Data:
    def __init__(self) -> None:
        coins = pd.read_csv(DEV / "coins.csv")
        self.um = coins[coins.market == "um"].reset_index(drop=True)
        self.spot = coins[coins.market == "spot"].reset_index(drop=True)
        f = np.load(DEV / "um_60/funding.npy", mmap_mode="r")
        c = np.load(DEV / "um_60/close.npy", mmap_mode="r")
        s = np.load(DEV / "spot_60/close.npy", mmap_mode="r")
        # the lock: only these slices of funding and prices ever enter memory
        self.fund, self.perp, self.spx = {}, {}, {}
        for q in QUARTERS:
            a, b = qdates(q)
            n = ((b - a).days + 1) * 24
            i = (a - UM0).days * 24
            j = (a - SPOT0).days * 24
            self.fund[q] = np.array(f[:, i : i + n], dtype=np.float64)
            self.perp[q] = np.array(c[:, i : i + n], dtype=np.float64)
            self.spx[q] = np.array(s[:, j : j + n], dtype=np.float64)
        del f, c, s
        quote = np.load(DEV / "um_60/quote.npy", mmap_mode="r")
        days = quote.shape[1] // 24
        self.daily = np.array(quote, dtype=np.float64).reshape(len(quote), days, 24).sum(axis=2)
        rates = pd.read_parquet(STORE / "ext/ml_staking_rates/rates.parquet")
        self.rates = rates.dropna(subset=["reward_pct_gross"])
        self.usual: dict = {}
        self.files: dict = {}

    def usual_trade(self, window_traded: bool) -> np.ndarray:
        if window_traded not in self.usual:
            d = pd.DataFrame(np.where(self.daily > 0, self.daily, np.nan).T)
            if window_traded:
                out = np.full(d.shape, np.nan)
                for k in range(d.shape[1]):
                    x = d[k].dropna()
                    m = x.rolling(30, min_periods=20).median()
                    out[x.index, k] = m.to_numpy()
                self.usual[window_traded] = out.T
            else:
                self.usual[window_traded] = d.rolling(30, min_periods=20).median().to_numpy().T
        return self.usual[window_traded]

    def payments(self, symbol: str, q: str) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """(hour index in the quarter, interval hours, rate) from the raw files of the quarter."""
        key = (symbol, q)
        if key not in self.files:
            a, b = qdates(q)
            months = pd.period_range(a, b, freq="M")
            # the payment of 00:00 after the last day lies in the next month's file and belongs
            # to a closed quarter's file: taken from the table, not read here
            parts = []
            for m in months:
                p = FUND / symbol / f"{symbol}-fundingRate-{m}.zip"
                if p.exists():
                    with zipfile.ZipFile(p) as z:
                        parts.append(pd.read_csv(io.BytesIO(z.read(z.namelist()[0]))))
            if parts:
                t = pd.concat(parts)
                ms = t.calc_time.to_numpy()
                stamp = np.round(ms / HOUR_MS).astype(np.int64)
                base = int((a - pd.Timestamp("1970-01-01")).total_seconds() // 3600)
                idx = stamp - base - 1  # a payment at hour h lies in the bar that ends at h
                self.files[key] = (
                    idx,
                    t.funding_interval_hours.to_numpy(dtype=float),
                    t.last_funding_rate.to_numpy(dtype=float),
                )
            else:
                e = np.array([])
                self.files[key] = (e.astype(int), e, e)
        return self.files[key]


def reward_of(data: Data, opt: Opt):
    r = data.rates
    if not opt.thin:
        r = r[r.basis.isin(["chain", "rule"])]
    by = r.assign(q=pd.PeriodIndex(r.month, freq="M").asfreq("Q").astype(str))
    means = by.groupby(["asset", "q"]).reward_pct_gross.mean().to_dict()

    def get(asset: str, q: str) -> float | None:
        prev = str(pd.Period(q, freq="Q") - 1)
        v = means.get((asset, prev), means.get((asset, q)))
        return None if v is None else v * opt.factor

    return get


def build_rows(data: Data, opt: Opt) -> pd.DataFrame:
    usual = data.usual_trade(opt.window_traded)
    traded = data.daily > 0
    age = np.cumsum(traded, axis=1)
    listed = (np.nan_to_num(usual) >= 5e6) & (age >= opt.age) & traded
    reward = reward_of(data, opt)
    rows = []
    for q in QUARTERS:
        a, b = qdates(q)
        d0, d1 = (a - UM0).days, (b - UM0).days
        hours = (d1 - d0 + 1) * 24
        prev_start = (qdates(str(pd.Period(q, freq="Q") - 1))[0] - UM0).days
        for i, c in data.um.iterrows():
            on = np.flatnonzero(listed[i, d0 : d1 + 1])
            if len(on) < opt.on_days or c.asset == opt.drop:
                continue
            k = kind(c.asset, q)
            nothing = 0.0 if k in ("chain", "app", "joke") else None
            rw = reward(c.asset, q) if k == "pays" else nothing
            u = usual[i, max(prev_start, 0) : d0 + 31]
            dd = data.daily[i, max(prev_start, 0) : d0 + 31]
            fallback = False
            if opt.trade == "daily" or not np.isfinite(u).any():
                fallback = opt.trade != "daily"
                trade = np.log(np.median(dd[dd > 0]))
            else:
                trade = np.log(np.nanmedian(u))
            first, last = int(on[0]) * 24, (int(on[-1]) + 1) * 24
            idx, iv, rate = data.payments(c.symbol, q)
            m = (idx >= first) & (idx < last)
            n_pay = int(m.sum())
            span = last - first
            # the last payment of the quarter (00:00 of the next quarter) is not in these files
            end_extra = 0.0
            if last == hours and n_pay and data.fund[q][i, hours - 1] != 0:
                end_extra = float(np.median(iv[m][-3:]))
            covered = float(iv[m].sum()) + end_extra
            cover = covered / span
            f = data.fund[q][i]
            funding = f[first:last].mean() * 24 * 365 * 100
            a_year = 8760 * (n_pay + (end_extra > 0)) / covered if covered else np.nan
            # spot pair of the same asset with the most common hours
            perp = data.perp[q][i, first:last] / multiplier(c.symbol) if "/" in c.coin else (
                data.perp[q][i, first:last]
            )
            best, ratio, spot_name = 0, None, ""
            for j in data.spot.index[data.spot.asset == c.asset]:
                s = data.spx[q][j, first:last]
                if "/" in data.spot.coin[j]:
                    s = s / multiplier(data.spot.symbol[j])
                ok = np.isfinite(perp) & np.isfinite(s)
                if ok.sum() > best:
                    best, spot_name = int(ok.sum()), data.spot.coin[j]
                    ratio = np.log(perp[ok] / s[ok])
            share = best / span
            gap = ratio.mean() * a_year * 100 if share >= 0.9 and n_pay else np.nan
            # funding check: table against the raw files, without the shared last hour
            inner = (idx >= first) & (idx < min(last, hours - 1))
            diff = abs(rate[inner].sum() - f[first : min(last, hours - 1)].sum())
            d30 = f[: 30 * 24].mean() * 24 * 365 * 100
            held = f[31 * 24 :].mean() * 24 * 365 * 100
            rows.append(
                dict(
                    q=q, coin=c.coin, asset=c.asset, kind=k, days=len(on), reward=rw,
                    trade=trade, fallback=fallback, cover=cover, ok=cover >= 0.95,
                    funding=funding, gap=gap, share=share, spot=spot_name,
                    raw_gap=float(ratio.mean()) if ratio is not None else np.nan,
                    full=f.mean() * 24 * 365 * 100, d30=d30, held=held,
                    on30=bool(listed[i, d0 + 29]), diff=diff,
                )
            )
    return pd.DataFrame(rows)


def ols(y: np.ndarray, x: np.ndarray, groups: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    inv = np.linalg.pinv(x.T @ x)
    b = inv @ x.T @ y
    e = y - x @ b
    ids = np.unique(groups)
    meat = np.zeros((x.shape[1], x.shape[1]))
    for g in ids:
        s = x[groups == g].T @ e[groups == g]
        meat += np.outer(s, s)
    n, k, gn = len(y), np.linalg.matrix_rank(x), len(ids)
    v = gn / (gn - 1) * (n - 1) / (n - k) * inv @ meat @ inv
    return b, np.sqrt(np.diag(v))


def design(s: pd.DataFrame, var: np.ndarray, opt: Opt) -> np.ndarray:
    cols = [(s.q == q).to_numpy(float) for q in QUARTERS if (s.q == q).any()]
    cols.append(np.asarray(var, float))
    if opt.trade != "none":
        cols.append(s.trade.to_numpy(float))
    return np.column_stack(cols)


def dealt(y: np.ndarray, s: pd.DataFrame, paths: np.ndarray, pos: tuple, opt: Opt) -> np.ndarray:
    """Slopes after the paths (coin x quarter) are dealt out anew among the coins."""
    rng = np.random.default_rng(12)
    ci, qi = pos
    x = design(s, paths[ci, qi], opt)
    slot = x.shape[1] - (1 if opt.trade == "none" else 2)
    others = np.delete(x, slot, axis=1)
    q_, _ = np.linalg.qr(others)
    ry = y - q_ @ (q_.T @ y)
    out = np.empty(opt.draws)
    for d in range(opt.draws):
        v = paths[rng.permutation(len(paths))[ci], qi]
        rv = v - q_ @ (q_.T @ v)
        out[d] = rv @ ry / (rv @ rv)
    return out


def verdict(lo: float, hi: float) -> str:
    if hi < 0 or lo > 1:
        return "another difference is at work"
    if lo <= 0 <= hi and hi < 0.5:
        return "nothing"
    if lo > 0 and hi < 1:
        return "a part"
    if lo <= 1 <= hi and lo > 0.5:
        return "all"
    return "cannot be told"


def slope_test(s: pd.DataFrame, y: str, var: str, paths: np.ndarray, coins: list, opt: Opt) -> dict:
    x = design(s, s[var].to_numpy(), opt)
    slot = x.shape[1] - (1 if opt.trade == "none" else 2)
    groups = s.asset.to_numpy()
    yy = s[y].to_numpy(float)
    b, se = ols(yy, x, groups)
    b, se = float(b[slot]), float(se[slot])
    ci = np.array([coins.index(a) for a in groups])
    qi = np.array([QUARTERS.index(q) for q in s.q])
    null = dealt(yy - b * s[var].to_numpy(float), s, paths, (ci, qi), opt)
    p_lo, p_hi = np.quantile(null, [0.025, 0.975])
    err = (b - 2 * se, b + 2 * se)
    deal = (b + p_lo, b + p_hi)
    wide = err if err[1] - err[0] >= deal[1] - deal[0] else deal
    return dict(slope=b, error=se, two_errors=err, dealt=deal, range=wide,
                coins=len(set(groups)), rows=len(s))


def part_a(data: Data, rows: pd.DataFrame, opt: Opt, measure: str) -> dict:
    s = rows[rows.kind.isin(["pays", "chain"]) & rows.reward.notna()]
    s = s[~((s.asset == "SOL") & (s.q == "2021Q1"))]
    s = s[s.ok] if measure == "funding" else s[s.gap.notna()]
    s = s.reset_index(drop=True)
    reward = reward_of(data, opt)
    coins = sorted(s.asset.unique())
    paths = np.zeros((len(coins), len(QUARTERS)))
    for i, a in enumerate(coins):
        if s[s.asset == a].kind.iloc[0] != "pays":
            continue
        v = [reward(a, q) for q in QUARTERS]
        have = [k for k, z in enumerate(v) if z is not None]
        paths[i] = [v[min(have, key=lambda h: abs(h - k))] for k in range(len(v))]
    out = slope_test(s, measure, "reward", paths, coins, opt)
    lo, hi = -out["range"][1], -out["range"][0]
    out.update(lost=-out["slope"], lost_range=(lo, hi), word=verdict(lo, hi),
               payers=int(s[s.kind == "pays"].asset.nunique()),
               chain=int(s[s.kind == "chain"].asset.nunique()),
               payer_rows=int((s.kind == "pays").sum()))
    return out


def placebo(rows: pd.DataFrame, group: str, opt: Opt) -> dict:
    s = rows[rows.kind.isin(["chain", group]) & rows.ok].copy().reset_index(drop=True)
    s["yes"] = (s.kind == group).astype(float)
    coins = sorted(s.asset.unique())
    paths = np.zeros((len(coins), len(QUARTERS)))
    for i, a in enumerate(coins):
        paths[i] = float(s[s.asset == a].yes.max())
    t = slope_test(s, "funding", "yes", paths, coins, opt)
    return dict(lower=-t["slope"], error=t["error"], range=(-t["range"][1], -t["range"][0]),
                two_errors=t["two_errors"], dealt=t["dealt"], coins=t["coins"], rows=t["rows"],
                group_coins=int(s[s.yes == 1].asset.nunique()))


def part_b(rows: pd.DataFrame, opt: Opt) -> dict:
    s = rows[(rows.kind == "pays") & rows.reward.notna() & rows.ok]
    a_rows, b_rows = [], []
    for q in QUARTERS:
        g = s[s.q == q].copy()
        bill = BILL[int(q[:4])]
        g["all"] = g.reward + g.full
        v = float(g["all"].mean())
        a_rows.append(dict(q=q, n=len(g), reward=float(g.reward.mean()),
                           funding=float(g.full.mean()), value=v, bill=bill, cleared=v > bill,
                           coins=sorted(g.asset)))
        if opt.held_listed_day30:
            g = g[g.on30]
        g["rank"] = g.reward + g.d30
        top = g.sort_values("rank", ascending=False).head(int(np.ceil(len(g) / 4)))
        v = float((top.reward + top.held).mean())
        b_rows.append(dict(q=q, n=len(top), value=v, bill=bill + 1.14, cleared=v > bill + 1.14,
                           coins=list(top.asset)))
    return {"a": a_rows, "b": b_rows}


def bill_recount() -> dict:
    r = pd.read_csv(STORE / "meta/rates.csv", parse_dates=["date"])
    r = r[(r.date.dt.year >= 2021) & (r.date.dt.year <= 2024)]
    t = r.groupby(r.date.dt.year).dtb3.mean()
    return {int(y): dict(tbill=float(v), bill=float(2 * (v + 4) + 0.38)) for y, v in t.items()}


def run(data: Data, opt: Opt, full: bool = True) -> dict:
    rows = build_rows(data, opt)
    out = {"opt": asdict(opt)}
    out["funding"] = part_a(data, rows, opt, "funding")
    if full:
        out["gap"] = part_a(data, rows, opt, "gap")
        out["app"] = placebo(rows, "app", opt)
        out["joke"] = placebo(rows, "joke", opt)
        out["b"] = part_b(rows, opt)
        out["bill"] = bill_recount()
    out["_rows"] = rows
    return out


def cuts(data: Data) -> None:
    """The three cuts run after the comparison, and one side check of B(b)."""
    opt = Opt()
    rows = build_rows(data, opt)
    # 1: one coin left out at a time
    for measure in ("funding", "gap"):
        sample = rows[rows.kind.isin(["pays", "chain"]) & rows.reward.notna()]
        full = part_a(data, rows, opt, measure)["rows"]
        got = []
        for a in sorted(sample.asset.unique()):
            d = part_a(data, rows[rows.asset != a], Opt(drop=a), measure)
            if d["rows"] < full:
                got.append((d["lost"], a, d["word"]))
        words = pd.Series([w for _, _, w in got]).value_counts().to_dict()
        print("left out", measure, len(got), min(got), max(got), words)
    # 2: 180 days with trade in place of 30
    old = build_rows(data, Opt(age=180))
    for measure in ("funding", "gap"):
        d = part_a(data, old, Opt(age=180), measure)
        print("age 180", measure, d["lost"], d["lost_range"], d["word"], d["coins"], d["rows"])
    # 3: a level for each coin beside the level for each quarter (two errors only)
    for measure in ("funding", "gap"):
        s = rows[rows.kind.isin(["pays", "chain"]) & rows.reward.notna()]
        s = s[~((s.asset == "SOL") & (s.q == "2021Q1"))]
        s = s[s.ok] if measure == "funding" else s[s.gap.notna()]
        x = np.column_stack(
            [
                pd.get_dummies(s.q).to_numpy(float),
                pd.get_dummies(s.asset).to_numpy(float)[:, 1:],
                s.reward.to_numpy(float),
                s.trade.to_numpy(float),
            ]
        )
        y, g = s[measure].to_numpy(float), s.asset.to_numpy()
        inv = np.linalg.pinv(x.T @ x)
        b = inv @ x.T @ y
        e = y - x @ b
        meat = sum(np.outer(x[g == a].T @ e[g == a], x[g == a].T @ e[g == a]) for a in np.unique(g))
        n = len(np.unique(g))
        se = float(np.sqrt((n / (n - 1) * inv @ meat @ inv)[-2, -2]))
        lost = float(-b[-2])
        print("coin levels", measure, lost, se, verdict(lost - 2 * se, lost + 2 * se))
    # side check: B(b) choosing only among coins on the list on day 30
    for r in part_b(rows, Opt(held_listed_day30=True))["b"]:
        print("day 30", r["q"], r["value"], r["cleared"])


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True, help="scratch folder")
    ap.add_argument("--set", default="{}", help="json of Opt fields (a cut)")
    ap.add_argument("--name", default="primary")
    ap.add_argument("--cuts", action="store_true", help="the sensitivity cuts instead")
    args = ap.parse_args()
    data = Data()
    if args.cuts:
        cuts(data)
        return
    res = run(data, Opt(**json.loads(args.set)))
    rows = res.pop("_rows")
    where = Path(args.out)
    rows.to_csv(where / f"rows_{args.name}.csv", index=False)
    (where / f"figures_{args.name}.json").write_text(json.dumps(res, indent=1, default=float))
    print(json.dumps(res, default=lambda z: round(float(z), 4)))


if __name__ == "__main__":
    main()
