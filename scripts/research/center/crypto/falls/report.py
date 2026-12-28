# ruff: noqa: E501
"""Plan `cr_fall_goes_on`: the figures of section 7, the gates of steps 1 and 2 and the verdict of step 3.

``python report.py step1|step2|step3``: each needs its tables (build.py), the frozen plan and the step before it saved and passed, and runs once.
Text goes to docs/research/center/departments/crypto/notes, daily series and the result to the store.
"""

from __future__ import annotations

import json
import sys

import build
import numpy as np
import pandas as pd
from book import Book, Run
from build import ROOT, STEPS, home, store
from cases import CFG, HOLDS, SETTINGS, Cases, Market
from scipy.stats import norm

E = CFG["evidence"]
LAGS, BLOCK, YEAR = E["newey_west_lags"], E["bootstrap_block_days"], 365
FIVE = {b for b in CFG["collapses"]} | {"LUNA2"}                                 # both lives of LUNA; RAYSOL and LUNC are others
NOTES = ROOT / "docs/research/center/departments/crypto/notes"


# ------------------------------------------------------------------ statistics

def error(x: np.ndarray, lags: int = LAGS) -> float:
    """Newey-West error of the mean, Bartlett weights."""
    u = x - x.mean()
    s = u @ u + 2 * sum((1 - k / (lags + 1)) * (u[k:] @ u[:-k]) for k in range(1, min(lags, len(x) - 1) + 1))
    return max(s, 0.0) ** 0.5 / len(x)


def p_above(x: np.ndarray) -> float:
    e = error(x)
    return float(1 - norm.cdf(x.mean() / e)) if e > 0 else 1.0


def fortnights(x: np.ndarray, weight: np.ndarray | None = None, draws: int = E["draws"]) -> np.ndarray:
    """Means of the draws from circular blocks of fourteen days, always the same draws; with weights: sum(x) / sum(weight)."""
    n, rng = len(x), np.random.default_rng(E["seed"])
    m = -(-n // BLOCK)
    rest = n - (m - 1) * BLOCK
    st = rng.integers(0, n, (draws, m))

    def total(v: np.ndarray) -> np.ndarray:
        c = np.r_[0, np.cumsum(np.r_[v, v[:BLOCK]])]
        full, part = c[BLOCK : BLOCK + n] - c[:n], c[rest : rest + n] - c[:n]
        return full[st[:, :-1]].sum(axis=1) + part[st[:, -1]]
    a = total(x)
    b = total(weight) if weight is not None else np.full(draws, n)
    with np.errstate(divide="ignore", invalid="ignore"):
        return a / b


def interval(x: np.ndarray, weight: np.ndarray | None = None) -> tuple[float, float]:
    """90% interval of the mean from those draws."""
    got = fortnights(x, weight)
    lo, hi = np.quantile(got[np.isfinite(got)], [0.05, 0.95])
    return float(lo), float(hi)


def loss(x: np.ndarray) -> float:
    c = np.cumsum(x)
    return float((c - np.maximum(np.maximum.accumulate(c), 0)).min())


def without_best_fortnight(x: np.ndarray) -> np.ndarray:
    c = np.r_[0, np.cumsum(x)]
    s = c[BLOCK:] - c[:-BLOCK]
    a = int(np.argmax(s))
    y = x.copy()
    y[a : a + BLOCK] = 0
    return y


# ------------------------------------------------------------------ one period

class Period:
    def __init__(self, M: Market, first: str, last: str, series: str | None = None):
        self.M, self.C = M, Cases(M)
        plain = Book(M, self.C)
        self.main: Run = plain.run(first, last, series)
        harsh = Book(M, self.C, stress=True)
        harsh.paths, harsh.live = plain.paths, plain.live
        self.harsh: Run = harsh.run(first, last, series)
        self.args, self.plain = (first, last, series), plain
        self.x = self.main.money().mean(axis=1)
        self.fall = self.main.falls()
        self.one = self.main.cases.groupby(["i", "k"]).ngroup().to_numpy(int)    # one coin on one day of decision, all settings together

    def against_bitcoin(self) -> Run:
        b = Book(self.M, self.C, hedge="bitcoin")
        b.paths, b.live, b.outs = self.plain.paths, self.plain.live, self.plain.outs
        return b.run(*self.args)

    def best_cases(self, n: int = 3) -> np.ndarray:
        """Numbers (`one`) of the best cases, a case being one coin on one day of decision, by net money of the pair over all settings."""
        s = np.bincount(self.one, self.main.by_case()) if len(self.one) else np.zeros(0)
        return np.argsort(-s, kind="stable")[:n]

    def figures(self) -> dict:
        """What the gates and the verdict need."""
        R, x = self.main, self.x
        G = R.money()
        five = R.cases.base.isin(FIVE).to_numpy(bool)
        in24 = R.days.year == 2024
        out = {"mean": x.mean(), "error": error(x), "p": p_above(x), "p of the draws": (fortnights(x) <= 0).mean(), "loss": loss(x), "settings": int((G.sum(axis=0) > 1e-15).sum()),
               "without five": R.money(keep=~five).mean(), "without three cases": R.money(keep=~np.isin(self.one, self.best_cases())).mean(),
               "2024": x[in24].mean() if in24.any() else np.nan, "stress": self.harsh.money().mean(),
               "10 bp, twice the spread": R.money(fee=10, spread=2).mean(), "without the best fortnight": without_best_fortnight(x).mean()}
        return {k: float(v) if k != "settings" else v for k, v in out.items()}


def step1(f: dict) -> dict[str, bool]:
    return {"net mean above zero at a one-sided p of at most 0.10": f["mean"] > 0 and f["p of the draws"] <= CFG["step1_p"], f"largest loss at most {CFG['step1_largest_loss']:.0%}": f["loss"] >= -CFG["step1_largest_loss"], "above zero without LUNA, FTT, SRM, ANC, RAY": f["without five"] > 0,
            "above zero without the three best cases": f["without three cases"] > 0, "2024 alone above zero": f["2024"] > 0, "at least 12 of 18 settings above zero": f["settings"] >= 12,
            "stress line above zero": f["stress"] > 0}


def step2(f: dict) -> dict[str, bool]:
    return {"net money not more than one error below zero": f["mean"] >= -f["error"]}


def step3(f: dict) -> tuple[str, dict[str, bool]]:
    c = {"p at most 0.05": f["p"] <= 0.05, "(1) above zero at 10 bp and twice the spread": f["10 bp, twice the spread"] > 0, "(2) above zero without the three best cases": f["without three cases"] > 0,
         "(3) above zero without the best fortnight": f["without the best fortnight"] > 0, "(4) stress line above zero": f["stress"] > 0, "(5) largest loss at most 50%": f["loss"] >= -0.5}
    return ("AGAINST" if f["mean"] <= 0 else "SHOWN" if all(c.values()) else "NOT SHOWN"), c


# ------------------------------------------------------------------ the page

def pct(x: float, n: int = 1) -> str:
    return f"{100 * x:+.{n}f}%"


def line(name: str, x: np.ndarray) -> str:
    lo, hi = interval(x)
    v = x.std(ddof=1) * YEAR**0.5
    return f"{name:44s} {pct(x.mean() * YEAR):>8s} a year ({pct(lo * YEAR)} to {pct(hi * YEAR)}), deviation {v:5.1%}, ratio {x.mean() * YEAR / v if v else 0:+.2f}, largest loss {pct(loss(x))}"


def show(P: Period, trend: pd.Series | None = None, table: bool = True) -> dict:
    R, M, x, f = P.main, P.M, P.x, P.figures()
    G, c, days = R.money(), R.cases, R.days
    print(f"days {days[0].date()} to {days[-1].date()}, 18 settings; a daily return is dated by the day of the decision; 100,000 dollars, 5 bp unless said; idle money earns nothing\n")
    print(line("MAIN FORM, net", x), f"\n   one-sided p {f['p']:.3f} (Newey-West, {LAGS} lags), error of the mean {pct(f['error'] * YEAR)} a year; share of the {E['draws']:,} draws of fortnights with a mean of zero or below {f['p of the draws']:.3f}")
    size = CFG["account"]["case_share"] * 0.25 / -f["loss"] if f["loss"] < 0 else np.nan
    print(f"size at which the largest loss would be 25%, as arithmetic: {size:.1%} of a setting's money a case, {pct(x.mean() * YEAR * size / CFG['account']['case_share'])} a year")
    print(line("before fees, spread and impact", R.money(costs=False).mean(axis=1)))
    for name, kw in {"10 bp a side": {"fee": 10}, "25 bp a side": {"fee": 25}, "twice the spread": {"spread": 2}, "10 bp and twice the spread": {"fee": 10, "spread": 2}, "account of 10,000 dollars": {"usd": 10000}}.items():
        print(line(name, R.money(**kw).mean(axis=1)))
    print(line("twice the size, by arithmetic", 2 * x))
    print(line("STRESS LINE", P.harsh.money().mean(axis=1)), f"| shorts closed by force {int((P.harsh.cases.why == 'stress').sum())}")
    print(line("without LUNA, FTT, SRM, ANC, RAY", R.money(keep=~c.base.isin(FIVE).to_numpy(bool)).mean(axis=1)))
    best = P.best_cases()
    print(line("without the three best cases", R.money(keep=~np.isin(P.one, best)).mean(axis=1)), "|", [f"{c.coin[P.one == b].iloc[0]} {c.day[P.one == b].min().date()}" for b in best])
    print(line("without the best fortnight", without_best_fortnight(x)))
    print("\nWhich leg earns (no verdict)")
    short, long, btc = R.money(legs=(0,)).mean(axis=1), R.money(legs=(1,)).mean(axis=1), P.against_bitcoin().money().mean(axis=1)
    for name, y in (("short leg alone", short), ("the five alone", long), ("pair against Bitcoin", btc)):
        print(line(name, y))
    g = R.by_case(costs=False, funding=False)
    n = np.bincount(P.fall) if len(g) else np.zeros(1)
    lead = np.bincount(P.fall, g) / np.maximum(n, 1) if len(g) else np.zeros(1)
    at = np.array([(c.k[P.fall == i].min() - R.a) for i in range(len(n))]) if len(g) else np.zeros(1, int)
    w = np.bincount(at, lead, len(days)), np.bincount(at, minlength=len(days)).astype(float)
    lo, hi = interval(*w)
    print(f"lead of a fall before costs and funding: {pct(lead.mean())} ({pct(lo)} to {pct(hi)}), {len(lead)} falls, middle {pct(np.median(lead))}, above zero {np.mean(lead > 0):.0%}")
    if short.mean() <= 0:
        print('   "the coins lag, they do not fall; the money needs the other leg, and weeks in which small coins recover"')
    if short.mean() > 0 >= x.mean():
        print("   only the short earns and the pair does not: the coins fell with their like, and the claim has failed")
    k = np.arange(R.a, R.z + 1)
    who = P.C.who[1]
    hop = np.array([np.nanmean((M.last[min(24 * (d + 1), M.T - 1)] / M.last[24 * d] - 1)[who[d]]) if who[d].any() and 24 * d < M.T else 0.0 for d in k])
    W = pd.DataFrame({"pair": x, "short": short, "five": long, "coin": hop}, index=days).resample("W").sum()
    for name, y in (("rising", W[W.coin > 0]), ("falling", W[W.coin <= 0])):
        print(f"   weeks with the mean coin {name}: {len(y)}, a week: pair {pct(y.pair.mean(), 2)}, short {pct(y.short.mean(), 2)}, five {pct(y.five.mean(), 2)}")
    print("\nThe 18 settings, net a year (cases)")
    m = G.mean(axis=0) * YEAR
    for i, (n_, d, h) in enumerate(SETTINGS):
        print(f"   fall over {n_} days, {d:.0%}, held {h}: {pct(m[i]):>8s} ({int((c.setting == i).sum())})", end="\n" if i % 3 == 2 else " |")
    top = int(np.argmax(m))
    print(f"   above zero {f['settings']} of 18, middle {pct(np.median(m))}, best {pct(m[top])} {SETTINGS[top]}")
    print("\nBy year:", {int(y): f"{pct(x[days.year == y].sum())}, {int((c.day.dt.year == y).sum())} entries, {len(set(P.one[(c.day.dt.year == y).to_numpy()]))} cases on {c.day[c.day.dt.year == y].nunique()} days, {len(set(P.fall[(c.day.dt.year == y).to_numpy()]))} falls" for y in sorted(set(days.year))})
    if (days.year == 2024).any():
        print("   2024: one member of the team knew a relative figure of 2024 before the freeze")
    if len(c):
        net = R.by_case()
        t = c.assign(net=net, funding=R.by_case(costs=False) - g, fall_no=P.fall)
        t["why"] = np.where(t.forced, t.why + ", margin lost", t.why)
        o = t.why.str.startswith("stop").to_numpy()
        print(f"\nCases {len(t)}, mean net {pct(net.mean())}, middle {pct(np.median(net))}, gains {np.mean(net > 0):.0%}; ends:", t.why.value_counts().to_dict())
        print(f"   stops {o.mean():.0%} of the cases; of them the bar opened above the stop {t.above[o].mean() if o.any() else 0:.0%}, paid more than 25% above entry {(t.paid[o] >= 0.25).mean() if o.any() else 0:.0%}, most paid {pct(t.paid[o].max()) if o.any() else '-'}")
        print(f"   funding of a case, both legs: mean {pct(t.funding.mean(), 2)}, worst {pct(t.funding.min(), 2)}; half-spread at the fills: middle {np.median(R.hs) * 1e4:.1f} bp, none known {R.no_spread}; dollars in the book from the archive {R.from_book:.0%} of the fills, else 36,000")
        print("   worst ten cases:")
        for r in t.sort_values("net").head(10).itertuples():
            print(f"      {r.coin:16s} {r.day.date()} {SETTINGS[r.setting]}: {pct(r.net)}, {r.why}, paid {pct(r.paid)} against entry")
        if table:
            print("\nAll falls: coin, first entry, entries, net money of the pair over all settings (share of the account), ends")
            for _, y in t.groupby("fall_no"):
                print(f"   {y.coin.iloc[0]:16s} {y.day.min().date()} {len(y):3d} {pct(y.net.sum() * CFG['account']['case_share'] / len(SETTINGS), 2):>8s}  {y.why.value_counts().to_dict()}")
    if trend is not None:
        print("\ncorrelation with the coin trend:", round(float(pd.Series(x, days).corr(trend.reindex(days))), 2))
    b = np.array([M.last[min(24 * (d + 1), M.T - 1), M.btc] / M.last[min(24 * d, M.T - 1), M.btc] - 1 for d in k])
    print("correlation with Bitcoin:", round(float(np.corrcoef(x, b)[0, 1]), 2) if x.std() > 0 else "-")
    print("\nCases not taken:", R.skipped.groupby("why").size().to_dict())
    for r in R.skipped[~R.skipped.why.str.contains("open|three")].itertuples():
        print("  ", r.coin, r.day, SETTINGS[r.setting], r.why)
    print("fills without a 5-minute bar at 01:00:", R.missing or "none")
    print("notes:", *(R.notes or ["none"]), sep="\n   ")
    return f


# ------------------------------------------------------------------ the steps

class Tee:
    def __init__(self, path):
        self.f, self.out = path.open("w"), sys.stdout

    def write(self, s: str) -> None:
        self.f.write(s)
        self.out.write(s)

    def flush(self) -> None:
        self.f.flush()
        self.out.flush()


def may_start(step: str, saved, is_frozen=build.frozen, is_entered=build.entered) -> None:
    """`saved(step)` -> None, or whether that step passed."""
    if step not in STEPS:
        raise SystemExit("step1, step2 or step3")
    if not is_frozen():
        raise SystemExit("the plan is not frozen")
    if saved(step) is not None:
        raise SystemExit(f"{step} has been run; it runs once")
    for s in ("step1", "step2")[: int(step[-1]) - 1]:
        if not saved(s):
            raise SystemExit(f"{s} has not been saved and passed")
    if step == "step3" and not is_entered():
        raise SystemExit("the read is not entered in locked_reads.csv")


def saved(step: str) -> bool | None:
    f = home() / f"{step}.json"
    return json.loads(f.read_text())["passed"] if f.exists() else None


def main() -> None:
    step = sys.argv[1] if len(sys.argv) > 1 else ""
    may_start(step, saved)
    s = STEPS[step]
    M = build.load(*s["tables"])
    pd.set_option("display.width", 250)
    sys.stdout = Tee(NOTES / f"crypto-r01_falls_{step}.txt")
    print(f"cr_fall_goes_on, {step}: {s['first']} to {s['last']}")
    if step == "step1":
        print("A miss refutes the seen size of the effect (2.7% net a case), not half of it.")
    P = Period(M, s["first"], s["last"], s["series"])
    trend = pd.read_parquet(store() / "nl_results/coin_neutral/books.parquet", columns=["trend"])["trend"]
    f = show(P, trend)
    if step == "step3":
        v, c = step3(f)
        ok = v == "SHOWN"
    else:
        c = {"step1": step1, "step2": step2}[step](f)
        ok = all(c.values())
        v = "goes on" if ok else "stopped in development" if step == "step1" else "ends: the older years speak against it"
    print("\nConditions")
    for k, x in c.items():
        print(f"   {'yes' if x else 'NO ':3s} {k}")
    print(f"{step}: {v}")
    pd.DataFrame(P.main.money(), P.main.days, [str(x) for x in SETTINGS]).assign(main=P.x, stress=P.harsh.money().mean(axis=1)).to_parquet(home() / f"{step}_daily.parquet")
    (home() / f"{step}.json").write_text(json.dumps({"passed": bool(ok), "result": v, "figures": f, "conditions": {k: bool(x) for k, x in c.items()}, "holds": HOLDS}, indent=1))


if __name__ == "__main__":
    main()
