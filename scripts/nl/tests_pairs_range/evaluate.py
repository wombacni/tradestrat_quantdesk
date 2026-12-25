"""Books, tests and tables of the plan (sections 6 and 7), on one panel, real or made up."""

from __future__ import annotations

import numpy as np
import pandas as pd
from bench import engine, stats

from . import formation, reversal, rule, states
from .data import KINDS, Panel
from .settings import CELLS, CONFIG, ID

S = CONFIG["stats"]
EVERY = CONFIG["formation"]["every"]
TESTS = {
    "T1": "industry pairs earn more than T-bills after costs",
    "T2": "trades opened while the market is quiet earn more than all trades",
    "T3": "trades opened while the market is trendless earn more than all trades",
    "T4": "trades opened while the pair's industry is in a range earn more than all trades",
    "T5": "industry pairs beat pairs without a tie",
    "T6": "something is left beside plain reversal and the market",
    "T7": "deciding at 15:30 beats deciding at the close before",
    "T8": "share classes earn more than T-bills after costs",
    "T9": "a cheap stock against its peers earns more than T-bills after costs",
    "T10": "forming pairs monthly beats forming them yearly"}


class World:
    """The panel with everything that several books share. ``free``: no costs and no borrow (the
    harder form of the noise check). ``register``: every engine run writes its registry row."""

    def __init__(self, panel: Panel, *, free: bool = False, team: str | None = None,
                 register: bool = False):
        self.panel, self.free, self.team, self.register = panel, free, team, register
        self.market = states.market(panel.market, panel.days)
        self.industry = states.industry(panel)
        self.industry_raw = states.industry(panel, raw=True)
        self._formed: dict = {}

    def formed(self, window: int, family: str, every: str = "monthly") -> list:
        key = (window, family)
        if key not in self._formed:
            self._formed[key] = formation.all_formations(self.panel, window, family, 1)
        month = self.panel.days.month.to_numpy()
        return [f for f in self._formed[key] if month[f.row] % EVERY[every] == 0]

    def in_industry_range(self, row: int, groups: np.ndarray) -> np.ndarray:
        return np.array([g in self.industry and self.industry[g][row] for g in groups],
                        dtype=bool)

    def gate(self, name: str | None):
        quiet = self.market["quiet"].to_numpy()
        if name is None:
            return None
        if name == "quiet, raw":
            raw = self.market["quiet_raw"].to_numpy()
            return lambda row, g: np.full(len(g), raw[row])
        if name == "quiet":
            return lambda row, g: np.full(len(g), quiet[row])
        if name == "not quiet":
            return lambda row, g: np.full(len(g), not quiet[row])
        if name == "quiet market and industry":
            return lambda row, g: quiet[row] & self.in_industry_range(row, g)
        raise ValueError(f"unknown gate {name!r}")

    def grid(self, family: str, *, every: str = "monthly", gate: str | None = None,
             timing: str = "lag1", universe=None, table: str = "headline",
             delisting: str | None = None, stops: bool = True, borrow: float | None = None,
             run: bool = True) -> Book:
        cells, results = [], []
        for cell in CELLS:
            trades = rule.schedule(self.panel, self.formed(cell["window"], family, every),
                                   cell["entry"], allow=self.gate(gate), timing=timing,
                                   universe=universe, stops=stops)
            bps = rule.leg_costs(self.panel, trades, table)
            rate = borrow
            if self.free:
                bps, rate = np.zeros_like(bps), 0.0
            got = rule.results(self.panel, trades, bps, borrow=rate, delisting=delisting)
            cells.append(got.assign(window=cell["window"], k=cell["entry"]))
            if run:
                headline = (family == "industry" and every == "monthly" and gate is None
                            and table == "headline" and delisting is None and stops
                            and borrow is None)
                info = None if not self.register else engine.RunInfo(
                    team=self.team, candidate=ID, hypothesis_id=family,
                    purpose="dev" if headline else "robustness",
                    params={**cell, "every": every, "gate": gate or "none", "costs": table,
                            "delisting": delisting or KINDS[0], "stop": stops,
                            "borrow_bps": borrow or CONFIG["costs"]["borrow_bps"]})
                results.append(rule.book(self.panel, trades, bps=bps, info=info,
                                         register=self.register, table=delisting, borrow=rate))
        whole = engine.collect(CELLS, results) if run else None
        return Book(family, pd.concat(cells, ignore_index=True), whole)


class Book:
    def __init__(self, family: str, trades: pd.DataFrame, grid):
        self.family, self.trades, self.grid = family, trades, grid

    @property
    def daily(self) -> pd.DataFrame:
        return self.grid.average.daily


# ------------------------------------------------------------------------------- statistics
def flat(x) -> bool:
    return len(x) < 30 or float(np.ptp(np.asarray(x, dtype=float))) < 1e-12


def sharpe(x: pd.Series, draws: int, seed: int) -> dict:
    if flat(x):
        return {"sharpe": None, "low": None, "high": None, "p": 1.0}
    b = stats.bootstrap_sharpe(x, n_boot=draws, seed=seed)
    return {"sharpe": b["sharpe"], "low": b["lo"], "high": b["hi"], "p": b["p_le_zero"]}


def sharpe_gap(a: pd.Series, b: pd.Series, draws: int, seed: int) -> dict:
    if flat(a) or flat(b):
        return {"estimate": None, "low": None, "high": None, "p": 1.0}
    d = stats.bootstrap_sharpe_diff(a, b, n_boot=draws, seed=seed)
    return {"estimate": d["diff"], "low": d["lo"], "high": d["hi"], "p": d["p_le_zero"]}


def alpha(y: pd.Series, x: pd.DataFrame) -> dict:
    if flat(y) or any(flat(x[c]) for c in x):
        return {"alpha": None, "t": None, "p": 1.0, "betas": {}}
    fit = stats.newey_west_alpha(y, x)
    t = fit["t_alpha"]
    return {"alpha": fit["alpha_ann"], "t": t, "betas": fit["betas"],
            "p": fit["p_alpha"] / 2 if t > 0 else 1 - fit["p_alpha"] / 2}


def month_draws(months: int, draws: int, seed: int) -> np.ndarray:
    """draws x months: blocks of consecutive months, wrapped at the end."""
    size, rng = S["block_months"], np.random.default_rng(seed)
    start = rng.integers(0, months, (draws, -(-months // size)))
    return ((start[:, :, None] + np.arange(size)) % months).reshape(draws, -1)[:, :months]


def interval(got: float, drawn: np.ndarray) -> dict:
    drawn = drawn[np.isfinite(drawn)]
    if not np.isfinite(got) or len(drawn) < 100:
        return {"estimate": None, "low": None, "high": None, "p": 1.0}
    low, high = np.quantile(drawn, [0.025, 0.975])
    return {"estimate": float(got), "low": float(low), "high": float(high),
            "p": float((1 + (drawn <= 0).sum()) / (1 + len(drawn)))}


def month_of(panel: Panel, rows: np.ndarray) -> np.ndarray:
    first = int(panel.days.searchsorted(pd.Timestamp(CONFIG["first_signal"])))
    m = panel.days.year.to_numpy() * 12 + panel.days.month.to_numpy()
    return m[rows] - m[first]


def group_gap(panel: Panel, trades: pd.DataFrame, flag: np.ndarray, column: str, draws: int,
              seed: int) -> dict:
    """Mean of ``column`` over the flagged trades minus the mean over all trades. Unit of the
    bootstrap: the month of the entry, in blocks of three; both means are drawn together."""
    if not flag.any() or flag.all():
        return {**interval(np.nan, np.zeros(0)), "flagged": int(flag.sum()), "all": len(flag)}
    months = int(month_of(panel, np.array([len(panel.days) - 1]))[0]) + 1
    at, v = month_of(panel, trades["entry"].to_numpy()), trades[column].to_numpy()
    sums = [np.bincount(at, w, minlength=months) for w in (v * flag, flag * 1.0, v,
                                                           np.ones(len(v)))]
    pick = month_draws(months, draws, seed)
    a, b, c, d = (s[pick].sum(axis=1) for s in sums)
    with np.errstate(invalid="ignore", divide="ignore"):
        drawn = a / b - c / d
    got = interval(v[flag].mean() - v.mean(), drawn)
    return {**got, "flagged": int(flag.sum()), "all": len(flag),
            "mean_flagged": float(v[flag].mean()), "mean_others": float(v[~flag].mean())}


def path_gap(panel: Panel, a: np.ndarray, b: np.ndarray, draws: int, seed: int) -> dict:
    """Yearly difference of two daily paths, from monthly sums in blocks of three months."""
    if flat(a) or flat(b):
        return interval(np.nan, np.zeros(0))
    first = int(panel.days.searchsorted(pd.Timestamp(CONFIG["first_signal"])))
    x = pd.Series((a - b)[first:]).groupby(month_of(panel, np.arange(first, len(a)))).sum()
    x = x.to_numpy()
    return interval(12 * x.mean(), 12 * x[month_draws(len(x), draws, seed)].mean(axis=1))


# ------------------------------------------------------------------------------------- readings
def covered(panel: Panel) -> np.ndarray | None:
    """Stocks with 15:30 prices on most of the last sessions (day x instrument)."""
    if panel.p1530 is None:
        return None
    c = CONFIG["minutes"]
    has = pd.DataFrame(np.isfinite(panel.p1530) & np.isfinite(panel.last))
    return has.rolling(c["window"], min_periods=c["window"]).mean().to_numpy() >= c["covered"]


def flags(world: World, trades: pd.DataFrame, raw: bool = False) -> dict:
    row, end = trades["signal"].to_numpy(), "_raw" if raw else ""
    state = world.industry_raw if raw else world.industry
    own = np.array([g in state and state[g][r]
                    for g, r in zip(trades["group"], row, strict=True)], dtype=bool)
    return {"quiet": world.market["quiet" + end].to_numpy()[row],
            "trendless": world.market["trendless" + end].to_numpy()[row], "industry": own}


def beside_reversal(book: Book, plain: dict, market: pd.Series, free: bool,
                    held_only: bool = False) -> dict:
    """Alpha of the grid average on the reversal books and the market, all series before costs and
    all after costs; the worse of the two decides. ``held_only``: on the days on which the book
    held something, for a book that trades in one state only."""
    versions, d = {}, book.daily
    use = d["exposure"] > 0 if held_only else pd.Series(True, index=d.index)
    for name, mult in (("before_costs", 0), ("after_costs", 0 if free else 1)):
        x = pd.DataFrame({f"reversal_{k}": r.at_cost(mult) - r.daily["rf"]
                          for k, r in plain.items()})
        x["market"] = market.reindex(x.index)
        versions[name] = alpha((book.grid.average.at_cost(mult) - d["rf"])[use], x[use])
    worst = max(versions.values(), key=lambda v: v["p"])
    return {"estimate": worst["alpha"], "t": worst["t"], "p": worst["p"], "days": int(use.sum()),
            **versions}


def routes(tests: dict, quiet: Book, plain: dict, market: pd.Series, free: bool, draws: int,
           seed: int) -> dict:
    """The two ways to a locked read (plan, section 9). Route B is no test of the family; it needs
    T2, which is."""
    net = sharpe(quiet.daily["excess"], draws, seed)
    rest = beside_reversal(quiet, plain, market, free, held_only=True)
    t6 = tests["T6"]
    return {"A": bool((tests["T1"]["low"] or 0) > 0 and t6["passes"] and (t6["t"] or 0) >= 2),
            "B": bool(tests["T2"]["passes"] and (net["low"] or 0) > 0 and (rest["t"] or 0) >= 2),
            "quiet_book": net, "quiet_book_beside_reversal": rest}


def summary(book: Book, market: pd.Series, draws: int, seed: int) -> dict:
    """One book in numbers: the grid average."""
    d, avg, t = book.daily, book.grid.average, book.trades
    closed = t[t["reason"] != "open"]
    free = avg.at_cost(0) - d["rf"]
    out = {"net": sharpe(d["excess"], draws, seed),
           "excess_a_year": float(d["excess"].mean() * 252),
           "volatility": float(d["excess"].std() * np.sqrt(252)),
           "before_costs": sharpe(free, draws, seed),
           "before_costs_and_borrow": sharpe(free + d["borrow"], draws, seed),
           "double_costs": sharpe(d["excess_2x"], draws, seed),
           "cost_a_year": float(d["cost"].mean() * 252),
           "borrow_a_year": float(d["borrow"].mean() * 252),
           "gross_exposure": float(d["exposure"].mean()), "trades": len(t),
           "cells_positive": float(np.mean([(r.daily["excess"].mean() > 0)
                                            for r in book.grid.results])),
           "market": alpha(d["excess"], pd.DataFrame({"market": market.reindex(d.index)}))}
    harsh = CONFIG["costs"]["borrow_harsh_bps"] / CONFIG["costs"]["borrow_bps"] - 1
    out["harsh_borrow"] = sharpe(d["excess"] - harsh * d["borrow"], draws, seed)
    if len(closed):
        mean = closed[closed["reason"] == "mean"]
        out |= {"converged": float((closed["reason"] == "mean").mean()),
                "sessions_to_converge": float(mean["sessions"].median()) if len(mean) else None,
                "by_reason": {k: {"share": len(g) / len(closed), "net": float(g["net"].mean())}
                              for k, g in closed.groupby("reason")},
                "net_a_trade": float(closed["net"].mean()),
                "price_a_trade": float(closed["price"].mean())}
        for name in ("ended", "ends_soon"):
            g = closed[closed[name]]
            out[name] = {"trades": len(g), "net": float(g["net"].mean()) if len(g) else None,
                         "sum_of_nav": float((g["net"] * g["gross"]).sum() / len(CELLS))}
    x = d["excess"]
    out["by_year"] = {int(y): float(v) for y, v in x.groupby(x.index.year).sum().items()}
    out["best_ten_days"] = float(x.nlargest(10).sum())
    total = avg.contributions
    out["five_best_names"] = float(total.nlargest(5).sum())
    return out


def run(panel: Panel, *, draws: int | None = None, seed: int | None = None, free: bool = False,
        lean: bool = False, team: str | None = None, register: bool = False) -> dict:
    """All tests; with ``lean`` only what they need."""
    draws, seed = draws or S["bootstrap_draws"], CONFIG["seed"] if seed is None else seed
    w = World(panel, free=free, team=team, register=register)
    level = panel.market.reindex(panel.days).ffill()
    market = (level.pct_change(fill_method=None) - panel.rf).fillna(0.0)
    books = {f: w.grid(f) for f in formation.FAMILIES}
    head = books["industry"]
    yearly = w.grid("industry", every="yearly")
    tests: dict = {}

    def level_test(book: Book) -> dict:
        x = book.daily["excess"]
        got = sharpe(x, draws, seed)
        fit = alpha(x, pd.DataFrame({"market": market.reindex(x.index)}))
        return {"estimate": got["sharpe"], "low": got["low"], "high": got["high"],
                "p": max(got["p"], fit["p"]), "alpha": fit["alpha"], "t": fit["t"]}

    tests["T1"] = level_test(head)
    f = flags(w, head.trades)
    for name, key in (("T2", "quiet"), ("T3", "trendless"), ("T4", "industry")):
        tests[name] = group_gap(panel, head.trades, f[key], "net", draws, seed)
    tests["T5"] = sharpe_gap(head.daily["excess"], books["statistical"].daily["excess"], draws,
                             seed)
    plain = {}
    for k in CONFIG["reversal"]["windows"]:
        info = None if not register else engine.RunInfo(
            team=team, candidate=ID, hypothesis_id="reversal", purpose="robustness",
            params={"window": k})
        plain[k] = reversal.run(panel, k, info=info, register=register)
    tests["T6"] = beside_reversal(head, plain, market, free)
    cover = covered(panel)
    if cover is None:
        tests["T7"] = {**interval(np.nan, np.zeros(0)), "note": "no minute bars"}
        close_form = None
    else:
        close_form = w.grid("industry", universe=cover, run=False)
        early = w.grid("industry", universe=cover, timing="at_1530", run=False)
        paths = [sum(rule.daily_path(panel, g, _bps(panel, g, free))
                     for _, g in b.trades.groupby(["window", "k"]))
                 + np.zeros(len(panel.days))
                 for b in (early, close_form)]
        tests["T7"] = {**path_gap(panel, *(x / len(CELLS) for x in paths), draws, seed),
                       "trades_1530": len(early.trades),
                       "trades_close": len(close_form.trades)}
    tests["T8"], tests["T9"] = level_test(books["classes"]), level_test(books["peers"])
    tests["T10"] = sharpe_gap(head.daily["excess"], yearly.daily["excess"], draws, seed)
    found = stats.benjamini_hochberg({k: t["p"] for k, t in tests.items()},
                                     q=S["false_discovery"])
    for k in tests:
        tests[k] |= {"text": TESTS[k], "passes": bool(found["rejected"][k])}
    quiet = w.grid("industry", gate="quiet")
    out = {"tests": tests, "falsifiers": falsifiers(tests, head, draws, seed),
           "routes": routes(tests, quiet, plain, market, free, draws, seed)}
    first = head.daily.index[0]
    out["headline"] = {"sharpe": tests["T1"]["estimate"], "low": tests["T1"]["low"],
                       "before_costs": sharpe(head.grid.average.at_cost(0) - head.daily["rf"],
                                              draws, seed)["sharpe"]}
    if lean:
        return out
    out["books"] = {k: summary(b, market, draws, seed) for k, b in books.items()}
    more = {"formed yearly": yearly, "formed quarterly": w.grid("industry", every="quarterly"),
            "only: quiet": quiet,
            **{f"only: {g}": w.grid("industry", gate=g)
               for g in ("not quiet", "quiet market and industry", "quiet, raw")},
            "measured spreads": w.grid("industry", table="measured"),
            "no stop": w.grid("industry", stops=False),
            **{f"delisting {k}": w.grid("industry", delisting=k) for k in KINDS[1:]}}
    out["beside"] = {k: summary(b, market, draws, seed) for k, b in more.items()}
    out["range_minus_other_states"] = sharpe_gap(
        more["only: quiet"].daily["excess"], more["only: not quiet"].daily["excess"], draws, seed)
    out["raw_states"] = {k: group_gap(panel, head.trades, v, "net", draws, seed)
                         for k, v in flags(w, head.trades, raw=True).items()}
    out["reversal"] = {k: {"net": sharpe(r.daily["excess"], draws, seed),
                           "before_costs": sharpe(r.at_cost(0) - r.daily["rf"], draws, seed)}
                       for k, r in plain.items()}
    if close_form is not None:
        t = close_form.trades
        parts = rule.session_and_night(panel, t)
        out["session_and_night"] = {k: float(parts[k].mean()) for k in parts}
        out["session_and_night"]["night_minus_session"] = _parts_gap(panel, t, parts, draws, seed)
    start = int(panel.days.searchsorted(first))
    out["range_days"] = range_days(w, start)
    out["power"] = stats.min_detectable_sharpe(float(np.sqrt(252 / len(head.daily))))["mds"]
    out["deflated_sharpe"] = _deflated(head)
    return out


def _deflated(head: Book) -> dict | None:
    """On the trials of the line: the parent's 16 and the six cells here (A13)."""
    x = head.daily["excess"]
    if flat(x):
        return None
    own = [engine.excess_sharpe(r.daily["excess"].to_numpy(), 252) or 0.0
           for r in head.grid.results]
    d = stats.dsr(x, trial_sharpes=own, n_trials=16 + len(own))
    return {k: d[k] for k in ("dsr", "n_trials") if k in d}


def _bps(panel, trades, free) -> np.ndarray:
    bps = rule.leg_costs(panel, trades)
    return np.zeros_like(bps) if free else bps


def _parts_gap(panel, trades, parts, draws, seed) -> dict:
    months = month_of(panel, trades["entry"].to_numpy())
    n = int(months.max()) + 1 if len(months) else 0
    if n < 6:
        return interval(np.nan, np.zeros(0))
    total = np.bincount(months, (parts["night"] - parts["session"]).to_numpy(), minlength=n)
    count = np.bincount(months, minlength=n)
    pick = month_draws(n, draws, seed)
    with np.errstate(invalid="ignore", divide="ignore"):
        drawn = total[pick].sum(axis=1) / count[pick].sum(axis=1)
    return interval(total.sum() / count.sum(), drawn)


def falsifiers(tests: dict, head: Book, draws: int, seed: int) -> dict:
    """True: the claim named is falsified."""
    def above(k):
        return tests[k]["low"] is not None and tests[k]["low"] > 0

    free = sharpe(head.grid.average.at_cost(0) - head.daily["rf"] + head.daily["borrow"], draws,
                  seed)
    return {"no_return_after_costs": not above("T1"),
            "the_range_filter_adds_nothing": not any(tests[k]["passes"]
                                                     for k in ("T2", "T3", "T4")),
            "the_economic_tie_adds_nothing": not tests["T5"]["passes"],
            "what_is_left_is_plain_reversal": not (tests["T6"]["passes"]
                                                   and (tests["T6"]["t"] or 0) >= 2),
            "costs_and_borrow_take_it": bool((free["low"] or 0) > 0 and not above("T1")),
            "deciding_at_1530_adds_nothing": not tests["T7"]["passes"],
            "forming_more_often_adds_nothing": not tests["T10"]["passes"],
            "share_classes_earn_nothing": not tests["T8"]["passes"],
            "one_against_its_peers_earns_nothing": not tests["T9"]["passes"]}


def range_days(w: World, start: int) -> dict:
    """Counts from dates and index levels: how often is it a range, and for how long?"""
    rows, years = slice(start, None), w.panel.days.year.to_numpy()
    out = {}
    for end, industries in (("", w.industry), ("_raw", w.industry_raw)):
        one = {k: w.market[k + end].to_numpy() for k in ("quiet", "trendless")}
        for k, v in one.items():
            by = {int(y): float(v[years == y].mean()) for y in np.unique(years[rows])}
            out[k + end] = {**states.share(v, rows), "by_year": by}
        out["both" + end] = states.share(one["quiet"] & one["trendless"], rows)
        own = [states.share(v, rows) for v in industries.values() if v[rows].any()]
        out["industry" + end] = {
            "industries": len(own),
            "share_mean": float(np.mean([x["share"] for x in own])) if own else None,
            "median_spell": float(np.median([x["median_spell"] for x in own])) if own else None}
    return out
