# ruff: noqa: E501
"""best_stock_d1: the best three of the past half year on the bought prices, the companies that disappeared among them.

Plan (frozen): docs/research/next-level/prereg/best_stock_d1.md. Settings: config/research/best_stock_d1.yaml. The rule is run.py, imported and unchanged.

    export QUANTDESK_STORE=<main checkout>/data/store
    P="python scripts/research_center.py run -- python scripts/research/best_stock/rerun_d1.py --work <scratch>"
    $P check 1 ... $P check 7        section 7 of the plan, each on its own
    $P old                           B and B mended against the record (A)
    $P new --released <commit>       C and C cut, once; refuses unless the head has entered this commit in prereg/released.csv, and code, plan and data are the ones named

Path C on real prices is closed until then: `load_new` hands out a place that refuses every return. Only statistics are printed.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import importlib.util
import json
import os
import subprocess
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[3]
CFG = yaml.safe_load((ROOT / "config/research/best_stock_d1.yaml").read_text())
END = pd.Timestamp(CFG["end"])
W, H, N, LAG = (CFG["rule"][k] for k in ("watch_months", "hold_months", "names", "lag"))
RATE = CFG["costs"]["side"][0]
T = pd.Timestamp
sys.path[:0] = [p for p in (str(ROOT), str(ROOT / "scripts/nl"), str(ROOT / "scripts/research/center/momentum"), str(ROOT / "scripts/research/sharadar")) if p not in sys.path]


def _module(name: str, path: str):
    """By file, not by name: `run` is the name of many scripts."""
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, ROOT / path)
        sys.modules[name] = m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
    return sys.modules[name]


q = _module("best_stock_run", "scripts/research/best_stock/run.py")
_r = q.CFG["three_half_year"]
assert (_r["watch_months"], _r["hold_months"], _r["names"], q.CFG["cost_bp_side"]) == (W, H, N, RATE * 1e4), "the settings are not the frozen rule"


def store() -> Path:
    return Path(os.environ["QUANTDESK_STORE"])


# ---------------------------------------------------------------- places
@dataclass
class Place:
    """One path: the market of run.py, SPY and T-bills as daily returns, and what a report needs."""

    name: str
    mk: object
    first: str
    spy: pd.Series
    rf: pd.Series
    dataset: str
    ended: dict = field(default_factory=dict)                                     # column -> reason, for lines that ended
    open: bool = True                                                             # False: no return may be computed
    tables: dict | None = None
    _kept: dict = field(default_factory=dict)

    def record(self, cost: float = RATE) -> pd.Series:
        """The record's form: mean of the daily returns of the six starts (run.mean_book)."""
        self._check()
        if cost not in self._kept:
            self._kept[cost] = q.mean_book(self.mk, W, H, N, T(self.first), END, lag=LAG, cost=cost)
        return self._kept[cost][0]

    def starts(self) -> list[pd.Series]:
        self.record()
        return [v.pct_change().iloc[1:] for v in self._kept[RATE][1]]

    def parts(self) -> list[tuple[pd.Series, list, np.ndarray]]:
        """Per start: value without cost, the trades, and what was traded at each (share of the part), read off run.book at two costs."""
        self._check()
        if "parts" not in self._kept:
            out = []
            for p in range(H):
                v0, log = q.book(self.mk, W, H, N, T(self.first), END, p, lag=LAG, cost=0.0)
                v1, _ = q.book(self.mk, W, H, N, T(self.first), END, p, lag=LAG, cost=1e-3)
                k = (v1 / v0).loc[[x[0] for x in log]].to_numpy()
                out.append((v0, log, (1 - k / np.append(1.0, k[:-1])) / 1e-3))
            self._kept["parts"] = out
        return self._kept["parts"]

    def record_at(self, rate_on) -> pd.Series:
        """The record's form with a cost that depends on the day of the fill."""
        legs = []
        for v0, log, traded in self.parts():
            f = pd.Series(1.0, v0.index)
            for x, u in zip(log, traded, strict=True):
                f.loc[x[0] :] *= 1 - rate_on(x[0]) * u
            legs.append(v0 * f)
        start = max(x.index[0] for x in legs)
        return pd.concat([(x.loc[start:] / x.loc[start]).pct_change() for x in legs], axis=1).mean(axis=1).iloc[1:]

    def depot(self, a: pd.Timestamp, b: pd.Timestamp, cost: float = RATE) -> pd.Series:
        """The depot's form over a..b: a sixth of the money in each part at the close before `a`, each left alone, at its renewal wholly sold and bought."""
        legs = []
        for v0, log, _ in self.parts():
            f = pd.Series(1.0, v0.index)
            for x in log[1:]:
                f.loc[x[0] :] *= 1 - 2 * cost
            v = v0 * f
            i = v.index.searchsorted(a) - 1
            legs.append(v.iloc[i:].loc[:b] / v.iloc[i])
        return pd.concat(legs, axis=1).mean(axis=1).pct_change().iloc[1:]

    def _check(self):
        if not self.open:
            raise PermissionError(f"path {self.name} on real prices is closed: `new --released <commit>` opens it, once")


def picks(mk) -> dict[int, list[int]]:
    """The names chosen at every month end, by the line of run.book that chooses them; the last one has no fill any more. Nothing after the month end is read."""
    return {m: choice(mk, m) for m in range(W, len(mk.ends))}


def choice(mk, m: int) -> list[int]:
    r = mk.past(m, W, False)
    return [int(k) for k in np.argsort(-np.where(np.isfinite(r), r, -np.inf), kind="stable")[: min(N, int(np.isfinite(r).sum()))]]


def first_day(mk, first: str) -> pd.Timestamp:
    """The first day with a return of all six starts, from the calendar alone: the day after the sixth fill."""
    ms = [m for m in range(W, len(mk.ends)) if mk.days[mk.ends[m]] >= T(first) - pd.Timedelta(days=5)]
    return mk.days[mk.ends[ms[H - 1]] + LAG + 1]


# ---------------------------------------------------------------- path C's own loader
def tables(rows: pd.DataFrame, ends: pd.DataFrame, table: str, spy: pd.Series, cash: pd.Series) -> dict:
    """From the panel's rows (date, sec, ret, member) to what run.Market takes. Returns are taken over a hole, as the panel gives them; keys are text
    everywhere (run.Market books 0% without a word when a key does not match)."""
    days = pd.DatetimeIndex(np.unique(rows.date.to_numpy()))
    if days[-1] > END:
        raise ValueError(f"a day after {END.date()}")
    secs = np.unique(rows.sec.to_numpy())
    i, k = np.searchsorted(days, rows.date.to_numpy()), np.searchsorted(secs, rows.sec.to_numpy())
    r, there, member = np.zeros((len(days), len(secs))), np.zeros((len(days), len(secs)), bool), np.zeros((len(days), len(secs)), bool)
    r[i, k], there[i, k], member[i, k] = np.nan_to_num(rows.ret.to_numpy(np.float64)), True, rows.member.to_numpy(bool)
    level = np.where(there, np.cumprod(1 + r, axis=0), np.nan)
    names = [str(s) for s in secs]
    paid = {str(s): float(v) for s, v in zip(ends.sec, ends[table], strict=True)}
    out = {"close": pd.DataFrame(level, days, names), "member": pd.DataFrame(member, days, names), "bench": spy.reindex(days), "cash": cash.reindex(days, method="ffill"), "paid": paid}
    over = [n for j, n in enumerate(names) if there[-1, j] < 1 and n not in paid]
    if over:
        raise KeyError(f"{len(over)} lines end before the data do and stand in no table of endings")
    if not out["bench"].notna().all():
        raise ValueError("SPY without a price on a session")
    return out


def _until(path: Path, columns: list[str], extra=()) -> pd.DataFrame:
    import pyarrow.parquet as pq

    x = pq.read_table(path, columns=columns, filters=[("date", "<=", END.date()), *extra]).to_pandas(ignore_metadata=True)
    if pd.to_datetime(x["date"]).max() > END:
        raise ValueError(f"{path.name}: a day after {END.date()}")
    return x


def bills(index: pd.DatetimeIndex) -> pd.Series:
    """evidence.tbill, with no rate after the last day."""
    from quantdesk import store as s
    from quantdesk.strategies.momentum_rotation import tbill_daily

    pre = pd.DatetimeIndex([index[0] - pd.offsets.BDay(1)])
    return tbill_daily(s.read_rates().loc[:END], pre.append(index)).iloc[1:]


def versions() -> None:
    from quantdesk import data_version

    now = {n: data_version.current(n).code for n in CFG["versions"]}
    if now != CFG["versions"]:
        raise SystemExit(f"the store holds other data than the plan names: {now}")


def load_old() -> tuple[Place, Place]:
    """B, untouched, and B with the seven false days set right."""
    import r03_count_rerun as count

    versions()
    d = q.load(str(END.date()))
    out = []
    for name, x in (("B", d), ("B mended", count.mend(d))):
        mk = q.Market(x)
        assert mk.days[-1] == END
        spy = x["bench"].ffill().pct_change()
        out.append(Place(name, mk, CFG["first"]["old"], spy, bills(mk.days), CFG["datasets"][name], tables=x))
    return out[0], out[1]


def load_new(released: bool = False, table: str = CFG["endings"]["table"]) -> Place:
    """C. Closed for returns unless released."""
    import panel

    got = hashlib.sha256((panel.store() / "panel/meta.json").read_bytes()).hexdigest()[:12]
    if got != CFG["panel"]["meta_sha256_12"]:
        raise SystemExit(f"the panel is {got}, not the one the plan names")
    ever, parts = set(), []
    for y in range(1997, END.year + 1):
        x = panel.load(["member"], start=f"{y}-01-01", end=f"{y}-12-31")
        ever |= set(x.sec[x.member].unique())
    for y in range(1997, END.year + 1):
        x = panel.load(["ret", "member"], start=f"{y}-01-01", end=f"{y}-12-31")
        parts.append(x[x.sec.isin(ever)])
    f = _until(panel.store() / "clean/funds.parquet", ["date", "closeadj"], [("ticker", "==", "SPY")])
    spy = pd.Series(f.closeadj.to_numpy(float), pd.to_datetime(f.date)).sort_index()
    cash = pd.read_csv(store() / "meta/rates.csv", parse_dates=["date"]).set_index("date").dtb3.loc[:END] / 100
    ends = pd.read_parquet(panel.store() / "panel/ends.parquet")
    d = tables(pd.concat(parts, ignore_index=True), ends[ends.sec.isin(ever)], table, spy, cash)
    mk = q.Market(d)
    why = {str(s): (r, p) for s, r, p in zip(ends.sec, ends.reason, ends.payment, strict=True)}
    return Place("C", mk, CFG["first"]["new"], d["bench"].pct_change(), bills(mk.days), CFG["datasets"]["C"], {n: why[n] for n in mk.names if n in why}, open=released, tables=d)


def cut_to(c: Place, b: Place) -> Place:
    """C with the member table masked at the month ends: a line stays if B ranks its match, found by equal daily returns of the half year before
    (r03_count_rerun.alike). Two lines that claim one old series: the better match stays."""
    import r03_count_rerun as count

    mk, old = c.mk, b.mk
    of_old = {(x.year, x.month): m for m, x in enumerate(old.days[old.ends])}
    at = old.days.get_indexer(mk.days)
    ret_old = np.vstack([np.full(old.px.shape[1], np.nan), np.where(old.real[1:] & old.real[:-1], old.px[1:] / old.px[:-1] - 1, np.nan)])
    ret_new = np.vstack([np.full(mk.px.shape[1], np.nan), np.where(mk.real[1:] & mk.real[:-1], mk.px[1:] / mk.px[:-1] - 1, np.nan)])
    member = mk.member.copy()
    for m in range(W, len(mk.ends)):
        t, s = mk.ends[m], mk.ends[m - W]
        mo = of_old.get((mk.days[t].year, mk.days[t].month), -1)
        keep = np.zeros(member.shape[1], bool)
        if mo >= W:
            ranked = np.isfinite(old.past(mo, W, False))
            Y = ret_old[at[s + 1 : t + 1]]
            near = np.flatnonzero(np.isfinite(Y).sum(axis=0) >= count.C["min_days"])
            best: dict[int, tuple[float, int]] = {}
            for k in np.flatnonzero(np.isfinite(mk.past(m, W, False))):
                j, how = count.alike(ret_new[s + 1 : t + 1, k], Y[:, near])
                if j >= 0 and ranked[near[j]]:
                    best[near[j]] = max(best.get(near[j], (-1.0, -1)), (how, int(k)))
            keep[[k for _, k in best.values()]] = True
        member[t] &= keep
    x = q.Market(c.tables)
    x.member = member
    return Place("C cut", x, CFG["first"]["cut"], c.spy, c.rf, CFG["datasets"]["C cut"], c.ended, open=c.open, tables=c.tables)


# ---------------------------------------------------------------- figures
def figures(r: pd.Series, spy: pd.Series, rf: pd.Series) -> dict:
    """As the record: Sharpe ratio, alpha and beta from daily returns above the T-bill (evidence.py), return and largest loss as run.figures."""
    from quantdesk import evidence

    b, f = spy.reindex(r.index), rf.reindex(r.index)
    x, y = r - f, b - f
    fit = evidence.nw_alpha(x, y)

    def grow(z):
        return float((1 + z).prod() ** (252 / len(z)) - 1)

    def loss(z):
        e = (1 + z).cumprod()
        return float((e / e.cummax()).min() - 1)

    lead = (np.log1p(r) - np.log1p(b)).groupby(r.index.to_period("M")).sum().to_numpy()
    return {"first": str(r.index[0].date()), "last": str(r.index[-1].date()), "days": len(r), "return": grow(r), "money": float(1e4 * (1 + r).prod()), "sharpe": float(x.mean() / x.std() * 252**0.5), "loss": loss(r),
            "alpha": fit["alpha_ann"], "alpha_t": fit["alpha_t"], "beta": fit["beta"], "vol": float(r.std() * 252**0.5),
            "SPY return": grow(b), "SPY money": float(1e4 * (1 + b).prod()), "SPY sharpe": float(y.mean() / y.std() * 252**0.5), "SPY loss": loss(b),
            "lead t": q.nwt(lead) if len(lead) > 13 else float("nan")}


def span(r: pd.Series, name: str) -> pd.Series:
    """The days of a span; its first and last day are the plan's or the run stops."""
    a, b = (T(x) for x in CFG["spans"][name])
    x = r.loc[a:b]
    if x.index[0] != a or x.index[-1] != b or not np.isfinite(x.to_numpy()).all():
        raise ValueError(f"{name}: {x.index[0].date()} to {x.index[-1].date()} instead of {a.date()} to {b.date()}, or a day without a return")
    return x


def difference(x: pd.Series, y: pd.Series, months: int = CFG["bootstrap"]["months"], draws: int = CFG["bootstrap"]["draws"], seed: int = CFG["bootstrap"]["seed"]) -> dict:
    """Return a year of x less that of y, compounded, with the interval from drawn whole calendar months, the same for both."""
    if not x.index.equals(y.index):
        raise ValueError("the two paths do not have the same days")
    M = pd.DataFrame({"x": np.log1p(x), "y": np.log1p(y)}).groupby(x.index.to_period("M")).sum().to_numpy()
    yrs = len(x) / 252
    k = len(M) // months
    Z = M[: k * months].reshape(k, months, 2).sum(axis=1)
    yrs_drawn = yrs * k * months / len(M)
    i = np.random.default_rng(seed).integers(0, k, (draws, k))
    s = Z[i].sum(axis=1)
    g = np.expm1(s[:, 0] / yrs_drawn) - np.expm1(s[:, 1] / yrs_drawn)
    tail = (1 - CFG["bootstrap"]["level"]) / 2
    return {"d": float(np.expm1(M[:, 0].sum() / yrs) - np.expm1(M[:, 1].sum() / yrs)), "lo": float(np.quantile(g, tail)), "hi": float(np.quantile(g, 1 - tail)), "error": float(g.std())}


def word(d: float, lo: float, hi: float) -> str:
    """Section 5 of the plan, unrounded."""
    s = CFG["words"]["step"]
    if d <= -s:
        return "flattered" if hi < 0 else "lower, not separable from chance"
    if d >= s:
        return "understated" if lo > 0 else "higher, not separable from chance"
    return "no sign of flattery"


def conditions(p4: dict, p5: dict, later: dict) -> dict:
    """P2, P4 and P5 of A17 as section 6 of the plan reads them; `later` = the recorded years from 2022."""
    lead_later = later["alpha"] > 0 and later["beats SPY"]
    return {"P2": bool(p4["sharpe"] > 0 and later["sharpe"] > 0 and later["sharpe"] >= p4["sharpe"] / 2),
            "P4": bool(p4["alpha"] > 0 and p4["sharpe"] >= p4["SPY sharpe"] and lead_later),
            "P5": bool(p5["sharpe"] > 0 and p5["sharpe"] >= p5["SPY sharpe"])}


def recorded() -> dict:
    """Path A's unrounded figures, and the years from 2022 as the record states them (nothing is computed)."""
    from quantdesk import passed

    path = ROOT / CFG["recorded"]["summary"]
    s = json.loads(path.read_text())
    return {"sharpe": s["excess_sharpe"], "alpha": s["alpha_ann"], "beta": s["beta"],
            "later": {"sharpe": s["holdout"]["excess_sharpe"], "alpha": s["holdout"]["alpha_ann"], "beats SPY": bool(passed.benchmark_lead(path.parent)[1] >= 0)}}


def period_rate(day) -> float:
    return [v for k, v in CFG["costs"]["period"].items() if T(k) <= T(day)][-1]


# ---------------------------------------------------------------- printing and the register
def pct(x: float, digits: int = 1) -> str:
    return f"{100 * x:.{digits}f}"


def show(head: list, body: list) -> None:
    print("\n| " + " | ".join(map(str, head)) + " |\n|" + "---|" * len(head))
    for r in body:
        print("| " + " | ".join(map(str, r)) + " |")


class Register:
    """Every figure looked at is a row, written by the code that computes it, in the form of bench.registry. The file is the head's to enter."""

    def __init__(self, path: Path | None, plan: str):
        self.path, self.plan, self.rows = path, plan, []

    def add(self, place: Place, r_first: str, r_last: str, params: dict, sharpe: float | None, note: str) -> None:
        from bench import engine, registry

        info = engine.RunInfo(CFG["team"], CFG["id"], CFG["id"], "robustness", {"path": place.name, **params}, f"plan {self.plan[:12]}")
        row = registry._row(info, place.dataset, (r_first, r_last), sharpe, note)
        self.rows.append(row)
        if self.path:
            new = not self.path.exists()
            with self.path.open("a", newline="") as f:
                w = csv.DictWriter(f, registry.HEADER, lineterminator="\n")
                if new:
                    w.writeheader()
                w.writerow(row)

    def figure(self, place: Place, name: str, form: str, cost, f: dict, more: str = "") -> None:
        self.add(place, f["first"], f["last"], {"span": name, "form": form, "cost": cost},
                 f["sharpe"], f"return {f['return']:+.4f} a year, SPY {f['SPY return']:+.4f}, SPY Sharpe {f['SPY sharpe']:.4f}, largest loss {f['loss']:.4f}{more}")


HEAD = ["Span", "Path", "Form", "Cost a side", "Return a year, %", "10,000 became", "Sharpe ratio", "Largest loss, %", "Alpha, % (t)", "Beta", "Lead t", "SPY: return", "10,000", "Sharpe", "loss"]


def cells(name: str, path: str, form: str, cost: str, f: dict) -> list:
    return [name, path, form, cost, pct(f["return"], 2), f"{f['money']:,.0f}", f"{f['sharpe']:.3f}", pct(f["loss"]), f"{pct(f['alpha'])} ({f['alpha_t']:.1f})", f"{f['beta']:.2f}", f"{f['lead t']:.2f}",
            pct(f["SPY return"], 2), f"{f['SPY money']:,.0f}", f"{f['SPY sharpe']:.3f}", pct(f["SPY loss"])]


def forms(places: list[Place], names: dict[str, list[str]], reg: Register, depot_costs: dict, period: tuple = ()) -> dict:
    """The big table: every span, path, form and cost; each a row of the register."""
    got, body = {}, []
    for name in CFG["spans"]:
        for p in places:
            if name not in names[p.name]:
                continue
            a, b = (T(x) for x in CFG["spans"][name])
            for c in CFG["costs"]["side"]:
                f = got[p.name, name, "record", c] = figures(span(p.record(c), name), p.spy, p.rf)
                reg.figure(p, name, "record", c, f)
                body.append(cells(name, p.name, "record", f"{c * 1e4:.0f} bp", f))
            if p.name in period:
                f = got[p.name, name, "record", "period"] = figures(span(p.record_at(period_rate), name), p.spy, p.rf)
                reg.figure(p, name, "record", "half spread of the time", f)
                body.append(cells(name, p.name, "record", "of the time", f))
            for c in depot_costs.get(p.name, []):
                f = got[p.name, name, "depot", c] = figures(span(p.depot(a, b, c), name), p.spy, p.rf)
                reg.figure(p, name, "depot", c, f)
                body.append(cells(name, p.name, "depot", f"{c * 1e4:.0f} bp", f))
    show(HEAD, body)
    return got


def compare(pairs: list[tuple[Place, Place]], names: list[str], reg: Register) -> dict:
    out, body = {}, []
    for name in names:
        for x, y in pairs:
            rx, ry = span(x.record(), name), span(y.record(), name)
            e = out[x.name, y.name, name] = difference(rx, ry)
            six = difference(rx, ry, months=CFG["bootstrap"]["beside_months"])
            body.append([name, f"{x.name} less {y.name}", pct(e["d"], 2), f"{pct(e['lo'])} to {pct(e['hi'])}", pct(e["error"]), f"{pct(six['lo'])} to {pct(six['hi'])}"])
            reg.add(x, *CFG["spans"][name], {"span": name, "less": y.name, "form": "record", "cost": RATE}, None, f"difference {e['d']:+.4f} a year, interval {e['lo']:+.4f} to {e['hi']:+.4f}")
    show(["Span", "Difference, record form", "points a year", "95% interval (months)", "its error", "beside it: blocks of six months"], body)
    return out


def doubtful(c: Place) -> int:
    """Picks with a mark in the half year, on the signal or the fill day (jump, spike, huge, no volume on the fill, over the counter); or without a row at the fill."""
    import r03_wide as w

    P = w.Wide(np.array([int(n) for n in c.mk.names]), need=("mark",))
    assert P.days.equals(c.mk.days)
    bad = 0
    for m, ks in picks(c.mk).items():
        t, s = c.mk.ends[m], c.mk.ends[m - W]
        bad += int(((P.mark[s + 1 : t + 2][:, ks] & (w.JUMP | w.SPIKE | w.HUGE | w.OTC)) > 0).any(axis=0).sum())
        if t + 1 < len(P.days):
            bad += int(((P.mark[t + 1, ks] & w.NOVOL) > 0).sum() + (~P.row[t + 1, ks]).sum())
    return bad


def turned(got: dict, k: str) -> list[str]:
    """Spans in which C's lead over SPY in figure `k` has another sign at the half spread of the time than at the deciding cost."""
    a, b = ({n: got["C", n, "record", c] for n in CFG["spans"]} for c in (RATE, "period"))
    return [n for n in CFG["spans"] if np.sign(a[n][k] - a[n][f"SPY {k}"]) != np.sign(b[n][k] - b[n][f"SPY {k}"])]


BESIDE = ("Beside the word: with an error of 4.2 points a year, -1.0 or lower comes in 41 of 100 cases without any flattery, and 'flattered' in 2, 4, 7, 11, 15 of 100 at a true 0, -1, -2, -3, -4. "
          "The other side: when 2 points were flattered, 'no sign of flattery' or better comes in 41 of 100 cases, -1.0 or lower in 59.")


# ---------------------------------------------------------------- all tables of `new`
def report(b: Place, bm: Place, c: Place, cut: Place, later: dict, reg: Register, extra=None) -> dict:
    """Everything the plan lists for C. The words and the conditions come from unrounded figures."""
    old, every = CFG["old_spans"], list(CFG["spans"])
    five, ten = CFG["costs"]["side"]
    print("\n## Figures")
    got = forms([b, bm, c, cut], {"B": [], "B mended": [], "C": every, "C cut": old}, reg, {"C": [five]}, period=("C",))
    beside = [cells(n, p.name, "record", "5 bp", figures(span(p.record(), n), p.spy, p.rf)) for n in old for p in (b, bm)]
    print("\nB and B mended beside them (register rows of `old`)")
    show(HEAD, beside)
    for k, text in (("return", "in return a year"), ("sharpe", "in Sharpe ratio, on which P4 and P5 rest")):
        print(f"Spans in which the half spread of the time turns the sign of the lead over SPY {text}:", turned(got, k) or "none")
    gap = pd.concat([c.spy, b.spy], axis=1).loc["2001-06-04":].dropna()
    print(f"SPY of the two sources from June 2001: largest daily gap {pct((gap.iloc[:, 0] - gap.iloc[:, 1]).abs().max(), 3)} points, return a year {pct(figures(gap.iloc[:, 0], c.spy, c.rf)['return'], 3)} and {pct(figures(gap.iloc[:, 1], c.spy, c.rf)['return'], 3)}")

    print("\n## Differences")
    dif = compare([(c, bm), (c, b), (c, cut), (cut, bm)], [CFG["roles"]["word"], CFG["roles"]["P4"]], reg)
    e = dif["C", "B mended", CFG["roles"]["word"]]
    says = word(e["d"], e["lo"], e["hi"])
    step = CFG["words"]["step"]
    print(f"\n**d = {pct(e['d'], 2)} points a year ({pct(e['lo'], 2)} to {pct(e['hi'], 2)}): {says}.** The claim that the figure was flattered is {'falsified' if e['lo'] > -step else 'not falsified'} (whole interval above {pct(-step)}: {'yes' if e['lo'] > -step else 'no'}).")
    print(BESIDE)
    p4, p5 = (got["C", CFG["roles"][k], "record", five] for k in ("P4", "P5"))
    ok = conditions(p4, p5, later)
    print("\n## Conditions of Passed, C, record form, 5 bp")
    show(["", "Figures", "Result"], [["P2", f"Sharpe ratio {p4['sharpe']:.4f}; later, recorded, {later['sharpe']:.4f}", "met" if ok["P2"] else "missed"],
                                      ["P4", f"{CFG['roles']['P4']}: alpha {pct(p4['alpha'], 2)}%, Sharpe ratio {p4['sharpe']:.4f} against {p4['SPY sharpe']:.4f}; later years as recorded: {'met' if later['beats SPY'] and later['alpha'] > 0 else 'missed'}", "met" if ok["P4"] else "missed"],
                                      ["P5", f"{CFG['roles']['P5']}: Sharpe ratio {p5['sharpe']:.4f} against {p5['SPY sharpe']:.4f}", "met" if ok["P5"] else "missed"]])

    print("\n## Calendar years, return in %")
    r, body, ahead = c.record(), [], 0
    for y in range(r.index[0].year, END.year + 1):
        x = r.loc[str(y)]
        f = figures(x, c.spy, c.rf)
        reg.figure(c, str(y), "record", RATE, f)
        more = [pct(float((1 + z).prod() - 1)) if len(z) > 200 else "-" for z in (z[z.index.year == y] for z in (bm.record(), cut.record()))]
        won, spy = float((1 + x).prod() - 1), float((1 + c.spy.reindex(x.index)).prod() - 1)
        ahead += won > spy
        body.append([y, pct(won), *more, pct(spy), pct(won - spy)])
    show(["Year", "C", "B mended", "C cut", "SPY", "C less SPY, points"], body)
    print("Years ahead of SPY:", ahead, "of", len(body))

    print("\n## Every first year to 2021, and the same without the year with the largest lead over SPY")
    body = []
    for y in range(CFG["first_years"][0], CFG["first_years"][1] + 1):
        x = r.loc[str(y) :]
        lead = (np.log1p(x) - np.log1p(c.spy.reindex(x.index))).groupby(x.index.year).sum()
        z = x[x.index.year != lead.idxmax()]
        f, g = figures(x, c.spy, c.rf), figures(z, c.spy, c.rf)
        if f"{y} to {END.year}" not in CFG["spans"]:                               # 2015 to 2021 has its row in the big table
            reg.figure(c, f"{y} to {END.year}", "record", RATE, f)
        reg.figure(c, f"{y} to {END.year} without {lead.idxmax()}", "record", RATE, g)
        body.append([y, pct(f["return"]), pct(f["SPY return"]), f"{f['sharpe']:.2f}", f"{f['SPY sharpe']:.2f}", int(lead.idxmax()), pct(g["return"]), pct(g["SPY return"]), f"{g['sharpe']:.2f}", f"{g['SPY sharpe']:.2f}"])
    show(["First year", "C", "SPY", "Sharpe ratio", "SPY", "without", "C", "SPY", "Sharpe ratio", "SPY"], body)

    print(f"\n## Each starting month alone, {CFG['roles']['P4']}")
    body = []
    for v, (_, log, _) in zip(c.starts(), c.parts(), strict=True):
        f = figures(span(v, CFG["roles"]["P4"]), c.spy, c.rf)
        reg.figure(c, CFG["roles"]["P4"], f"start {log[0][0]:%b}", RATE, f)
        body.append([f"{log[0][0]:%B}", pct(f["return"]), f"{f['money']:,.0f}", f"{f['sharpe']:.2f}", pct(f["loss"]), pct(f["SPY return"])])
    show(["First fill in", "Return a year, %", "10,000 became", "Sharpe ratio", "Largest loss, %", "SPY"], body)

    print("\n## Without the name that helped most")
    body = []
    for name in (CFG["roles"]["word"], CFG["roles"]["P4"]):
        help_, a, b_ = {}, *(T(x) for x in CFG["spans"][name])
        for _, log, _ in c.parts():
            for i, (day, names, *_rest) in enumerate(log):
                if a <= day <= b_:
                    at = c.mk.days.get_loc(day)
                    to = c.mk.days.get_loc(log[i + 1][0]) if i + 1 < len(log) else len(c.mk.days) - 1
                    for n in names:
                        k = c.mk.names.index(n)
                        help_[n] = help_.get(n, 0.0) + float(c.mk.px[to, k] / c.mk.px[at, k] - 1) / N / H
        top = max(help_, key=help_.get)
        x = q.Market(c.tables)
        x.member = c.mk.member.copy()
        x.member[:, x.names.index(top)] = False
        f = figures(span(Place(c.name, x, c.first, c.spy, c.rf, c.dataset).record(), name), c.spy, c.rf)
        label = extra["symbol"](top) if extra and "symbol" in extra else top
        reg.figure(c, name, f"record without {label}", RATE, f)
        body.append([name, label, pct(help_[top], 0), pct(f["return"], 2), f"{f['sharpe']:.3f}", pct(f["SPY return"], 2), f"{f['SPY sharpe']:.3f}"])
    show(["Span", "Without", "its gains, % of the money", "Return a year, %", "Sharpe ratio", "SPY", "Sharpe ratio"], body)

    print("\n## The names")
    other = {}
    for p in (c, cut):
        held, ended = {}, {}
        for _, log, _ in p.parts():
            for i, (day, names, *_rest) in enumerate(log):
                to = log[i + 1][0] if i + 1 < len(log) else p.mk.days[-1]
                for n in names:
                    held[n] = held.get(n, 0) + 1
                    k = p.mk.names.index(n)
                    last = p.mk.days[np.flatnonzero(p.mk.real[:, k])[-1]]
                    if day <= last < to:
                        why = p.ended.get(n, ("unknown", ""))
                        ended[why[0]] = ended.get(why[0], 0) + 1
        print(f"{p.name}: {sum(held.values())} picks, {len(held)} names, most often held {max(held.values())} times; ended while held {ended or 'none'}")
        if set(ended) - {"paid"}:
            other[p.name] = p
    for p in other.values():
        for table in CFG["endings"]["beside"]:
            alt = extra["other_table"](p, table)
            name = CFG["roles"]["P4"]                                             # holds the span of the word
            f = figures(span(alt.record(), name), alt.spy, alt.rf)
            reg.figure(alt, name, f"record, endings {table}", RATE, f)
            print(f"{p.name} with endings {table}, {name}: {pct(f['return'], 2)}% a year, Sharpe ratio {f['sharpe']:.3f}")
    print("\nRegister rows of this command:", len(reg.rows))
    return {"d": e, "word": says, "conditions": ok, "figures": {" | ".join(map(str, k)): v for k, v in got.items()}, "differences": {" | ".join(k): v for k, v in dif.items()}, "rows": len(reg.rows)}


# ---------------------------------------------------------------- made-up markets
def sessions(first: str, last: str) -> pd.DatetimeIndex:
    d = pd.bdate_range(first, last)
    return d[~((d.month == 1) & (d.day == 1)) & ~((d.month == 12) & (d.day == 25)) & ~((d.month == 7) & (d.day == 4))]


def made_up(names: int, seed: int, members: int | None = None, holes: float = 0.0, ends: float = 0.3, planted: float | None = None) -> dict:
    """A market without order, in the form of the panel (rows, ends) and as true levels: lines that end, holes, spells of membership."""
    rng = np.random.default_rng(seed)
    days = sessions("1997-12-31", CFG["end"])
    D = len(days)
    m = CFG["checks"]["markets"]
    market = rng.normal(m["market_drift"] / 252, m["market_swing"] / 252**0.5, (D, 1))
    r = rng.normal(0, m["swing"] / 252**0.5, (D, names)) + market
    last = np.full(names, D - 1)
    gone = rng.random(names) < ends
    last[gone] = rng.integers(300, D - 40, gone.sum())
    there = np.arange(D)[:, None] <= last
    hole = (rng.random((D, names)) < holes) & (np.arange(D)[:, None] < last - 5)
    hole[0] = False
    real = there & ~hole
    level = np.cumprod(1 + np.where(there, r, 0), axis=0)
    level[0] = 1.0
    member = real.copy()
    if members and members < names:
        # rolling membership: about `members` of the lines at a time
        a = rng.integers(0, D, names)
        length = int(D * members / names)
        t = np.arange(D)[:, None]
        member &= (t >= a - length // 2) & (t < a + length // 2) | (rng.random(names) < members / names / 2)
    secs = np.sort(rng.choice(np.arange(100001, 900000), names, replace=False))
    o = pd.DataFrame(np.where(real, level, np.nan), days)
    ret = (o / o.ffill().shift() - 1).to_numpy()
    i, k = np.nonzero(real)
    rows = pd.DataFrame({"date": days[i], "sec": secs[k].astype(np.int32), "ret": ret[i, k], "member": member[i, k]})
    loss = np.where(rng.random(names) < 0.8, rng.normal(0, 0.02, names), -0.55) if planted is None else np.full(names, planted)
    e = pd.DataFrame({"sec": secs[gone], "reason": np.where(np.abs(loss[gone]) < 0.3, "paid", "bankruptcy"), "payment": "known"})
    e[CFG["endings"]["table"]] = loss[gone]
    e[CFG["endings"]["beside"][0]], e[CFG["endings"]["beside"][1]] = np.where(loss[gone] < -0.3, -1.0, loss[gone]), 0.0
    mkt = pd.Series(np.cumprod(1 + market[:, 0]), days)
    return {"days": days, "rows": rows, "ends": e, "secs": secs, "level": np.where(real, level, np.nan), "member": member, "spy": mkt, "cash": pd.Series(0.02, days), "last": last, "gone": gone, "loss": loss}


def direct(u: dict, names: list[str] | None = None) -> dict:
    """The same market as run.load would hand it over: true levels, no way through returns."""
    names = names or [f"N{s}" for s in u["secs"]]
    return {"close": pd.DataFrame(u["level"], u["days"], names), "member": pd.DataFrame(u["member"], u["days"], names), "bench": u["spy"], "cash": u["cash"],
            "paid": {n.split(".")[0]: v for n, v, g in zip(names, u["loss"], u["gone"], strict=True) if g}}


def one_market(args: tuple[int, float]) -> tuple[float, float, float, float]:
    """One made-up market of the size of June 2001 to 2014, once with all names (C) and once with a share of them (B): d, its interval, the swing between them."""
    seed, plant = args
    m = CFG["checks"]["markets"]
    rng = np.random.default_rng([CFG["bootstrap"]["seed"], seed])
    days = sessions(m["first"], m["last"])
    D, n = len(days), m["names"]
    have = rng.random(n) < m["cover"]
    x = rng.normal(0, m["swing"] / 252**0.5, (D, n)) + rng.normal(m["market_drift"] / 252, m["market_swing"] / 252**0.5, (D, 1))
    x[:, ~have] += plant / 252
    level, names = pd.DataFrame(np.cumprod(1 + x, axis=0), days, [str(i) for i in range(n)]), np.ones((D, n), bool)
    out = []
    for h in (np.ones(n, bool), have):
        mk = q.Market({"close": level, "member": pd.DataFrame(names & h, days, level.columns), "bench": pd.Series(1.0, days), "cash": pd.Series(0.0, days), "paid": {}})
        out.append(span(q.mean_book(mk, W, H, N, T("2000-12-01"), T(m["last"]), lag=LAG, cost=RATE)[0].loc[CFG["spans"][CFG["roles"]["word"]][0] :], CFG["roles"]["word"]))
    e = difference(out[0], out[1], seed=seed)
    return e["d"], e["lo"], e["hi"], float((out[0] - out[1]).std() * 252**0.5)


def many(n: int, plant: float, offset: int) -> np.ndarray:
    with ProcessPoolExecutor(2) as pool:
        return np.array(list(pool.map(one_market, [(offset + i, plant) for i in range(n)], chunksize=10)))


# ---------------------------------------------------------------- the seven checks
def say(n: int, ok: bool, text: str) -> bool:
    print(f"\nCHECK {n}: {'PASSED' if ok else 'FAILED'}. {text}")
    return ok


def check_1() -> bool:
    c = CFG["checks"]["loader"]
    u = made_up(c["names"], c["seed"], members=c["names"] // 2, holes=c["holes"])
    gaps = {}
    for kind in (np.float64, np.float32):
        d = tables(u["rows"].assign(ret=u["rows"].ret.astype(kind)), u["ends"], CFG["endings"]["table"], u["spy"], u["cash"])
        a, b = q.Market(d), q.Market(direct(u))
        assert picks(a) == picks(b)
        x, y = (q.mean_book(m, W, H, N, T(CFG["first"]["new"]), END, lag=LAG, cost=RATE)[0] for m in (a, b))
        assert x.index.equals(y.index)
        gaps[kind.__name__] = float((x - y).abs().max())
    v = made_up(c["names"], c["seed"] + 1, ends=0.8, planted=c["planted"])
    d = tables(v["rows"], v["ends"], CFG["endings"]["table"], v["spy"], v["cash"])
    mk = q.Market(d)
    steps = [mk.px[v["last"][k] + 1, k] / mk.px[v["last"][k], k] - 1 for k in np.flatnonzero(v["gone"])]
    off = max(abs(s - c["planted"]) for s in steps)
    held = len(held_endings(Place("made-up", mk, CFG["first"]["new"], v["spy"], v["spy"], "made-up")))
    ok = gaps["float64"] <= c["tolerance"] and off <= c["tolerance"] and held > 0
    return say(1, ok, f"Largest daily gap to B's code on the same market: {gaps['float64']:.1e} (allowed {c['tolerance']:.0e}). {len(steps)} planted endings of {c['planted']:.0%} booked, largest error {off:.1e}; {held} of them in held picks. "
                      f"Beside it, no part of the check: returns stored short, as the panel does, move a day by at most {gaps['float32']:.1e}.")


def held_endings(c: Place) -> list[tuple[int, int]]:
    """(pick's column, its last row) for picks whose series ends while held."""
    mk, out = c.mk, []
    for m, ks in picks(mk).items():
        a = mk.ends[m] + LAG
        b = mk.ends[m + H] + LAG if m + H < len(mk.ends) and mk.ends[m + H] + LAG < len(mk.days) else len(mk.days) - 1
        for k in ks:
            last = int(np.flatnonzero(mk.real[:, k])[-1])
            if a <= last < b:
                out.append((k, last))
    return out


def check_2() -> bool:
    """Reads one step a pick: the value on the session after the end over the last value. Never a pick's way from fill to end."""
    import panel

    c, e = load_new(), CFG["checks"]["endings"]
    want = pd.read_parquet(panel.store() / "panel/ends.parquet").set_index("sec")
    n, known, missing, off, other = sum(map(len, picks(c.mk).values())), 0, 0, 0.0, 0
    for k, last in held_endings(c):
        step = c.mk.px[last + 1, k] / c.mk.px[last, k] - 1
        x = want.loc[int(c.mk.names[k])]
        off = max(off, abs(step - x[CFG["endings"]["table"]]))
        known += x.reason == "paid" and x.payment == "known"
        missing += x.reason == "paid" and x.payment != "known"
        other += x.reason != "paid"
    ok = known == e["known"] and missing == e["missing"] and other == 0 and n == e["picks"] and off <= e["tolerance"]
    return say(2, ok, f"{n} picks; ended while held: {known} with a known payment, {missing} without, {other} for another reason. Largest gap between the booked step and ends.parquet: {off:.1e} (allowed {e['tolerance']:.0e}).")


def check_3() -> bool:
    c = CFG["checks"]["no_order"]
    x = many(c["markets"], 0.0, 0)
    low, flat = float((x[:, 0] <= -CFG["words"]["step"]).mean()), float(np.mean([word(*r[:3]) == "flattered" for r in x]))
    ok = abs(x[:, 0].mean()) <= c["mean_within"] and abs(low - c["share_low"]) <= c["share_within"] and abs(flat - c["share_flattered"]) <= c["share_within"]
    words = pd.Series([word(*r[:3]) for r in x]).value_counts(normalize=True).round(3).to_dict()
    return say(3, ok, f"{len(x)} markets without order: d {pct(x[:, 0].mean(), 2)} points on average (allowed {pct(c['mean_within'])}), scatter {pct(x[:, 0].std(), 2)}, swing between the books {pct(x[:, 3].mean())}%; "
                      f"-1.0 or lower in {pct(low)} of 100 (table {pct(c['share_low'], 0)}), 'flattered' in {pct(flat)} (table {pct(c['share_flattered'], 0)}), allowed {pct(c['share_within'], 0)} either way. Words: {words}")


def check_4() -> bool:
    c = CFG["checks"]["planted"]
    x = many(c["markets"], c["a_year"], 100_000)
    flat = float(np.mean([word(*r[:3]) == "flattered" for r in x]))
    return say(4, flat >= c["flattered_at_least"], f"{len(x)} markets with {pct(c['a_year'], 0)} points a year on the names B lacks: 'flattered' in {pct(flat)} of 100 (needed {pct(c['flattered_at_least'], 0)}); d {pct(x[:, 0].mean(), 2)} points on average.")


def destroyed(d: dict, t: int, rng) -> dict:
    """The tables with every price, membership and payment after row t replaced by nonsense."""
    close, member = d["close"].to_numpy().copy(), d["member"].to_numpy().copy()
    close[t + 1 :] = np.where(rng.random(close[t + 1 :].shape) < 0.5, rng.uniform(0.01, 1e4, close[t + 1 :].shape), np.nan)
    member[t + 1 :] = rng.random(member[t + 1 :].shape) < 0.5
    return {**d, "close": pd.DataFrame(close, d["close"].index, d["close"].columns), "member": pd.DataFrame(member, d["member"].index, d["member"].columns), "paid": {k: float(rng.uniform(-1, 1)) for k in d["paid"]}}


def moved(d: dict, seed: int) -> tuple[int, int]:
    mk, rng = q.Market(d), np.random.default_rng(seed)
    want, bad = picks(mk), 0
    for m, ks in want.items():
        bad += choice(q.Market(destroyed(d, mk.ends[m], rng)), m) != ks
    return bad, len(want)


def check_5() -> bool:
    c = CFG["checks"]["ahead"]
    u = made_up(c["names"], c["seed"], members=c["names"] // 2, holes=0.002)
    # through the loader: rows after the month end destroyed before they become levels
    d = tables(u["rows"], u["ends"], CFG["endings"]["table"], u["spy"], u["cash"])
    a, na = moved(d, 1)
    rng, mk, want, b, nb = np.random.default_rng(2), q.Market(d), None, 0, 0
    want = picks(mk)
    for m in list(want)[::12]:
        t = mk.days[mk.ends[m]]
        x = u["rows"].copy()
        late = (x.date > t).to_numpy()
        x.loc[late, "ret"] = rng.uniform(-0.9, 3, late.sum())
        x.loc[late, "member"] = rng.random(late.sum()) < 0.5
        b += picks(q.Market(tables(x, u["ends"], CFG["endings"]["table"], u["spy"], u["cash"])))[m] != want[m]
        nb += 1
    p, np_ = moved(load_new().tables, 3)
    return say(5, a + b + p == 0, f"Choices that change when all days after the month end are destroyed: made-up {a} of {na} (tables) and {b} of {nb} (rows, through the loader); panel {p} of {np_} month ends.")


def check_6() -> bool:
    import r03_count_rerun as count
    import r03_wide as w

    c, e = load_new(), CFG["checks"]["endings"]
    P = w.Wide(np.array([int(n) for n in c.mk.names]), need=("ret", "member"))
    same = total = 0
    mine = picks(c.mk)
    for m, ks in mine.items():
        r = P.past(P.ends[m], P.ends[m - W])
        r[~P.member[P.ends[m]]] = np.nan
        theirs = [int(k) for k in count.best(r, N)]
        same, total = same + sum(x == y for x, y in zip(ks, theirs, strict=True)), total + len(ks)
    bad = doubtful(c)
    old = load_old()[0]
    days = {"C": first_day(c.mk, CFG["first"]["new"]), "C cut": first_day(c.mk, CFG["first"]["cut"]), "B": first_day(old.mk, CFG["first"]["old"])}
    s = CFG["spans"]
    want = {"C": T(s[CFG["roles"]["P5"]][0]), "C cut": T(s[CFG["roles"]["word"]][0]), "B": T(s[CFG["roles"]["word"]][0])}
    cal = all(T(a) in c.mk.days and T(b) in c.mk.days for a, b in s.values()) and c.mk.days[c.mk.days.searchsorted(T("2015-01-01"))] == T(s["2015 to 2021"][0]) and c.mk.days[c.mk.days >= old.mk.days[0]].equals(old.mk.days)
    # the calendar rule against a real run, on made-up prices
    u = q.Market(direct(made_up(40, 5)))
    rule = all(q.mean_book(u, W, H, N, T(f), END, lag=LAG, cost=RATE)[0].index[0] == first_day(u, f) for f in CFG["first"].values())
    ok = same == total == e["picks"] and bad == 0 and days == want and cal and rule
    return say(6, ok, f"Picks alike with the count's own code: {same} of {total}. Panel hash as named. Picks with a mark or no price or volume at the fill: {bad}. First days: " + ", ".join(f"{k} {v.date()}" for k, v in days.items()) + f"; spans begin and end on sessions, both calendars alike: {cal}; the rule for the first day agrees with a run on made-up prices: {rule}.")


def dress(names: int, members: int, seed: int) -> dict:
    """The whole path of `new` on a made-up market: rows of a panel, an old source that lacks names and holds a false halving."""
    u = made_up(names, seed, members=members, holes=0.0005)
    d = tables(u["rows"].assign(ret=u["rows"].ret.astype(np.float32)), u["ends"], CFG["endings"]["table"], u["spy"], u["cash"])
    rng = np.random.default_rng(seed + 1)
    mk = q.Market(d)
    why = {str(s): (r, p) for s, r, p in zip(u["ends"].sec, u["ends"].reason, u["ends"].payment, strict=True)}
    rf = pd.Series(0.02 / 252, u["days"])
    c = Place("C", mk, CFG["first"]["new"], u["spy"].pct_change(), rf, "made-up", why, tables=d)
    have = rng.random(names) < 0.7
    from_ = u["days"] >= "2000-01-03"
    x = direct(u, [f"N{s}.up" if i % 7 == 0 else f"N{s}" for i, s in enumerate(u["secs"])])
    good = {**x, "close": x["close"].loc[from_, have], "member": x["member"].loc[from_, have], "bench": x["bench"][from_], "cash": x["cash"][from_], "paid": {}}
    # a false halving in a name the old source holds in the summer of 2008
    m0 = q.Market(good)
    k = next(ks[0] for m, ks in picks(m0).items() if m0.days[m0.ends[m]] >= T("2008-05-01"))
    wrong = good["close"].copy()
    wrong.iloc[: wrong.index.searchsorted(T("2008-08-01")), k] *= 2
    bad = {**good, "close": wrong}
    b, bm = (Place(n, q.Market(z), CFG["first"]["old"], z["bench"].pct_change(), rf[from_], "made-up", tables=z) for n, z in (("B", bad), ("B mended", good)))
    return {"b": b, "bm": bm, "c": c, "cut": cut_to(c, b), "u": u}


def other_table(ends: pd.DataFrame):
    def make(p: Place, table: str) -> Place:
        x = q.Market({**p.tables, "paid": {str(s): float(v) for s, v in zip(ends.sec, ends[table], strict=True)}})
        x.member = p.mk.member
        return Place(p.name, x, p.first, p.spy, p.rf, p.dataset, p.ended, open=p.open, tables=p.tables)
    return make


def check_7() -> bool:
    c = CFG["checks"]["dress"]
    t0 = time.time()
    w = dress(c["names"], c["members"], c["seed"])
    t1 = time.time()
    reg = Register(None, CFG["plan_sha256"])
    out = report(w["b"], w["bm"], w["c"], w["cut"], {"sharpe": 0.8, "alpha": 0.1, "beats SPY": True}, reg, {"other_table": other_table(w["u"]["ends"])})
    lines = sum(1 for r in reg.rows if "endings" not in r["params"])
    all_ = lines + 24                                                             # `old` writes 24
    ok = all_ <= CFG["rows_at_most"] and out["word"] in str(out) and all(np.isfinite(v["return"]) for v in out["figures"].values())
    mask = [int(w["cut"].mk.member[e].sum()) for e in w["cut"].mk.ends[W + 30 :: 60]]
    return say(7, ok, f"MADE-UP PRICES ONLY, no figure above means anything. Whole path to the finished tables in {time.time() - t0:.0f} s (mask of C cut {t1 - t0:.0f} s; members it keeps at some month ends {mask}). Register rows {lines} and 24 of `old`: {all_} (at most {CFG['rows_at_most']}).")


# ---------------------------------------------------------------- B against A
def old(work: Path) -> bool:
    from bench import prereg

    prereg.require_frozen(CFG["id"])
    out = store() / CFG["folders"]["old"]
    b, bm = load_old()
    for p in (b, bm):
        if first_day(p.mk, p.first) != p.record().index[0]:
            raise SystemExit(f"{p.name} does not begin on the plan's day")
    R = CFG["recorded"]
    a = _until(store() / R["daily"], ["date", "plain"])
    a = pd.Series(a["plain"].to_numpy(float), pd.DatetimeIndex(a["date"])).sort_index()
    rec, printed, tol = recorded(), R["printed"], R["tolerance"]
    f14 = {k: figures(span(r, CFG["roles"]["word"]), b.spy, b.rf) for k, r in (("A", a), ("B", b.record()))}
    f21 = {k: figures(span(r, CFG["roles"]["P4"]), b.spy, b.rf) for k, r in (("A", a), ("B", b.record()))}
    x = b.record()
    print(f"## B against A\n\nDaily returns of the record's saved run (to {END.date()}) against B: {len(a.index.intersection(x.index))} of {len(x)} days common, days with another return (above 1e-9): {int(((a - x).abs() > 1e-9).sum())}, largest gap {float((a - x).abs().max()):.1e}")
    body, ok = [], True
    for name, k, pr, u, v, z in (
        ("June 2001 to 2014", "return", printed["return"], f14["A"]["return"], f14["B"]["return"], tol["return"]), ("June 2001 to 2014", "largest loss", printed["loss"], f14["A"]["loss"], f14["B"]["loss"], tol["loss"]),
        ("June 2001 to 2014", "Sharpe ratio, daily, above the bill", printed["sharpe"], f14["A"]["sharpe"], f14["B"]["sharpe"], tol["sharpe"]),
        ("June 2001 to 2021", "Sharpe ratio", rec["sharpe"], f21["A"]["sharpe"], f21["B"]["sharpe"], tol["sharpe"]), ("June 2001 to 2021", "alpha", rec["alpha"], f21["A"]["alpha"], f21["B"]["alpha"], tol["return"]),
        ("June 2001 to 2021", "beta", rec["beta"], f21["A"]["beta"], f21["B"]["beta"], tol["sharpe"])):
        good = abs(u - v) <= z
        ok &= good
        body.append([name, k, f"{pr:.10g}", f"{u:.6f}", f"{v:.6f}", f"{v - u:+.1e}", f"{v - pr:+.6f}", z, "yes" if good else "NO"])
    show(["Span", "Figure", "A, printed or in the record", "A, from its saved days", "B", "B less A's days", "B less printed", "allowed", "within"], body)
    six = {p.name: 1e4 * float((1 + p.depot(*(T(z) for z in CFG["spans"][CFG["roles"]["P4"]]))).prod()) for p in (b, bm)}
    print(f"\nDepot form, June 2001 to 2021, 10,000 became: B {six['B']:,.0f} (r01: {R['depot']['untouched']:,}), B mended {six['B mended']:,.0f} (r01: {R['depot']['mended']:,})")
    reg = Register(work / "rows.csv", CFG["plan_sha256"])
    print("\n## B and B mended")
    names = {p.name: CFG["old_spans"] for p in (b, bm)}
    got = forms([b, bm], names, reg, {p.name: CFG["costs"]["side"] for p in (b, bm)})
    print("\n## B mended less B")
    body = []
    for name in CFG["old_spans"]:
        e = difference(span(bm.record(), name), span(b.record(), name))
        dep = got["B mended", name, "depot", RATE]["return"] - got["B", name, "depot", RATE]["return"]
        body.append([name, pct(e["d"], 2), f"{pct(e['lo'], 2)} to {pct(e['hi'], 2)}", pct(dep, 2)])
    show(["Span", "record form, points a year", "95% interval", "depot form"], body)
    d = (bm.record() - b.record()).abs()
    print("Days on which the two differ:", int((d > 1e-9).sum()), "; months:", sorted({str(z) for z in d[d > 1e-3].index.to_period("M")}))
    out.mkdir(parents=True, exist_ok=True)
    pd.DataFrame({f"{p.name} {k}": v for p in (b, bm) for k, v in (("record", p.record()), ("record 10 bp", p.record(CFG["costs"]["side"][1])))} | {"SPY": b.spy.reindex(b.record().index), "bill": b.rf.reindex(b.record().index)}).to_parquet(out / "old_daily.parquet")
    (work / "old.json").write_text(json.dumps({"figures": {" | ".join(map(str, k)): v for k, v in got.items()}, "A": f14["A"] | {"span": "June 2001 to 2014"}}, indent=1))
    print(f"\nB REPEATS A: {'YES' if ok else 'NO'}. Rows for the register: {len(reg.rows)} in {reg.path}. Daily series: {out}")
    return ok


# ---------------------------------------------------------------- the lock before C
def released(commit: str | None, root: Path | None = None) -> str:
    """The head's word. All of it must hold, else SystemExit: the commit is on this branch; the committed table CFG["released"] names it for this id in its
    latest row (a save is no release, and a line that is not committed is none); every file of the run equals it; the plan is the frozen one."""
    root = root or ROOT
    if not commit:
        raise SystemExit("REFUSED: path C is closed. It needs --released with the commit the head has released.")

    def git(*a: str) -> subprocess.CompletedProcess:
        return subprocess.run(["git", "-C", str(root), *a], capture_output=True, text=True)

    def full(c: str) -> str:
        x = git("rev-parse", "--verify", "--quiet", f"{c}^{{commit}}")
        return x.stdout.strip() if len(c) >= 7 and x.returncode == 0 else ""

    want = full(commit)
    if not want:
        raise SystemExit(f"REFUSED: {commit!r} is no commit of this repository (at least seven characters).")
    if git("merge-base", "--is-ancestor", want, "HEAD").returncode:
        raise SystemExit("REFUSED: the released commit is not part of the branch that is checked out.")
    marks = git("show", f"HEAD:{CFG['released']}")
    rows = [r for r in csv.DictReader(marks.stdout.splitlines()) if r.get("id") == CFG["id"]] if marks.returncode == 0 else []
    if not rows or not (rows[-1].get("by") or "").strip() or full(rows[-1].get("commit") or "") != want:
        raise SystemExit(f"REFUSED: the head has not released {want[:12]}: no such line for {CFG['id']} in the committed {CFG['released']}.")
    for f in CFG["code"]:
        there, here = git("rev-parse", "--verify", "--quiet", f"{want}:{f}"), git("hash-object", f)
        if there.returncode or here.returncode or there.stdout != here.stdout:
            raise SystemExit(f"REFUSED: {f} differs from the released commit {want[:12]}, or is not in it.")
    from bench import prereg

    try:
        pre, row = prereg.require_frozen(CFG["id"])
    except prereg.PreregError as exc:
        raise SystemExit(f"REFUSED: {exc}") from exc
    if pre.sha256 != CFG["plan_sha256"] or row["sha256"] != CFG["plan_sha256"]:
        raise SystemExit("REFUSED: the frozen plan is not the one named in the settings.")
    return want


def labels() -> tuple:
    """What the tables of C need beside prices: the symbol of a line and the table of endings."""
    import panel

    sym = pd.read_parquet(panel.store() / "panel/lines.parquet").set_index("sec").symbol
    return lambda n: str(sym.loc[int(n)]), pd.read_parquet(panel.store() / "panel/ends.parquet")


def new(work: Path, commit: str | None) -> bool:
    head = released(commit)
    out = store() / CFG["folders"]["new"]
    if (out / "finished.json").exists():
        raise SystemExit(f"REFUSED: {out} holds a finished run. Path C is opened once.")
    if out.exists():
        raise SystemExit(f"REFUSED: {out} exists: path C was opened and did not finish. The head decides.")
    versions()
    b, bm = load_old()
    c = load_new(released=True)
    cut = cut_to(c, b)
    bad = doubtful(c), doubtful(cut)                                              # section 3.5 of the plan, for both paths, before any return
    if any(bad) or sum(map(len, picks(c.mk).values())) != CFG["checks"]["endings"]["picks"]:
        raise SystemExit(f"STOPPED: picks with a doubtful day, C {bad[0]}, C cut {bad[1]}, or other picks than counted. No return was computed.")
    symbol, ends = labels()
    out.mkdir(parents=True)                                                       # from here on C counts as opened
    reg = Register(work / "rows.csv", CFG["plan_sha256"])
    print(f"# best_stock_d1, path C, code {head[:12]}, plan {CFG['plan_sha256'][:12]}, panel {CFG['panel']['meta_sha256_12']}")
    pd.DataFrame({"C": c.record(), "C 10 bp": c.record(CFG["costs"]["side"][1]), "C cut": cut.record(), "SPY": c.spy.reindex(c.record().index), "bill": c.rf.reindex(c.record().index)}).to_parquet(out / "new_daily.parquet")
    res = report(b, bm, c, cut, recorded()["later"], reg, {"symbol": symbol, "other_table": other_table(ends)})
    (work / "new.json").write_text(json.dumps(res | {"code": head}, indent=1, default=str))
    (out / "finished.json").write_text(json.dumps({"code": head, "plan": CFG["plan_sha256"], "rows": res["rows"]}))
    return True


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", type=Path, required=True)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("check").add_argument("n", type=int, choices=range(1, 8))
    sub.add_parser("old")
    sub.add_parser("new").add_argument("--released")
    a = ap.parse_args(argv)
    a.work.mkdir(parents=True, exist_ok=True)
    if a.cmd == "check":
        ok = globals()[f"check_{a.n}"]()
    elif a.cmd == "old":
        ok = old(a.work)
    else:
        ok = new(a.work, a.released)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
