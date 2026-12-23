"""Books, statistics, registry rows and files of night_day; the same for development, the locked
period and the replication set.

A row is a daily series from close to close. Net = gross - rate x traded value, plus the T-bill
for the session form (in cash overnight); the night form and stocks held all day earn no T-bill on
invested money. Excess = net - T-bill. The headline is the daily mean of the three cells.
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import numpy as np
import pandas as pd
from bench import engine, prereg, registry, stats
from tests_intraday_band.report import mean_interval, period_stats, write_json

from . import data, probe, rule

ROOT = Path(__file__).resolve().parents[3]
TEAM = "night_day developer"
CONFIG = rule.CONFIG
CODE = ("scripts/nl/tests_night_day", "config/research/night_day.yaml", "scripts/nl/bench",
        "scripts/nl/tests_intraday_band", "scripts/nl/tests_ndx_leaders/stock_join.py",
        "quantdesk/minute_store.py")
OTHER = {"night": "session", "session": "night"}


# ----------------------------------------------------------------------------- places, files
def results_dir() -> Path:
    return registry.research_dir() / "results" / data.ID


def pick_file() -> Path:
    return results_dir() / "PICK.json"


def git(*args) -> str:
    return subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True,
                          check=True).stdout.strip()


def code_state() -> dict:
    return {"commit": git("rev-parse", "HEAD"),
            "uncommitted": git("status", "--porcelain", "--", *CODE).splitlines()}


def read_pick(sha256: str) -> str:
    """The committed pick of development; refuses anything else."""
    path = pick_file()
    if not path.exists():
        raise SystemExit("PICK.json is missing: nothing read")
    inside = str(path.relative_to(ROOT))
    if git("status", "--porcelain", "--", inside) or not git("ls-files", "--", inside):
        raise SystemExit("PICK.json is not committed: nothing read")
    pick = json.loads(path.read_text())
    if pick["prereg_sha256"] != sha256 or pick["part"] not in rule.FORMS:
        raise SystemExit("PICK.json does not belong to the frozen pre-registration: nothing read")
    return pick["part"]


# ------------------------------------------------------------------------------------ series
def frozen_terms() -> tuple[dict, float]:
    pre = prereg.load(data.ID)
    return dict(pre.grid), float(pre.costs["bps"]) / 1e4


def interest(form: str, rf: pd.Series) -> pd.Series:
    return rf if form == "session" else 0.0 * rf


class Books:
    """Every simulated path of one panel, on the evaluation days."""

    def __init__(self, panel, grid: dict, delist: float = CONFIG["delisting"]["headline"]):
        self.panel, self.grid = panel, grid
        self.m = rule.market_of(panel)
        self.lists = rule.rankings(self.m, panel.eval_start, panel.eval_end)
        days = panel.prices.index
        self.index = days[(days >= panel.eval_start) & (days <= panel.eval_end)]
        self.rf = panel.rf.reindex(self.index)
        self.delist = delist
        self.forms = {f: {n: self._sim(rule.top(self.lists, n), f) for n in grid["names"]}
                      for f in rule.FORMS}
        self.all_day = {n: self._cut(rule.hold(self.m, rule.top(self.lists, n), delist=delist))
                        for n in grid["names"]}
        self.members = {f: self._sim(rule.everyone(self.lists), f) for f in rule.FORMS}

    def _cut(self, frame: pd.DataFrame) -> pd.DataFrame:
        out = frame.reindex(self.index)
        if out["gross"].isna().any():
            raise ValueError("a book has no return on some evaluation day")
        return out

    def _sim(self, book: dict, form: str, **more) -> pd.DataFrame:
        return self._cut(rule.simulate(self.m, book, form, delist=self.delist, **more)[0])

    def cell(self, form: str, n: int, rate: float) -> pd.Series:
        """Excess return of one cell."""
        d = self.forms[form][n]
        return d["gross"] - rate * d["traded"] + interest(form, self.rf) - self.rf

    def headline(self, form: str, rate: float) -> pd.Series:
        return pd.concat([self.cell(form, n, rate) for n in self.grid["names"]],
                         axis=1).mean(axis=1)

    def held_all_day(self, rate: float) -> pd.Series:
        return pd.concat([d["gross"] - rate * d["traded"] + d["cash"] * self.rf - self.rf
                          for d in self.all_day.values()], axis=1).mean(axis=1)

    def mean_of(self, frames, column: str) -> pd.Series:
        return pd.concat([d[column] for d in frames.values()], axis=1).mean(axis=1)

    def spread(self, form: str) -> pd.Series:
        """Winners minus all eligible members in one part, gross."""
        return self.mean_of(self.forms[form], "gross") - self.members[form]["gross"]

    def groups(self) -> dict[str, list[pd.Series]]:
        of = CONFIG["groups"]
        return {f: [self._sim(rule.group(self.lists, i, of), f)["gross"] for i in range(of)]
                for f in rule.FORMS}

    def fund(self, form: str, rate: float) -> pd.Series:
        q = self.panel.extra["qqq"].reindex(self.panel.prices.index)
        gross = (q["open"] * q["g"] / q["close"].shift(1) if form == "night"
                 else q["close"] / q["open"]) - 1.0
        gross = gross.reindex(self.index)
        return gross - 2 * rate + interest(form, self.rf) - self.rf

    def fund_all_day(self) -> pd.Series:
        return self.panel.extra["qqq"]["held"].reindex(self.index) - self.rf

    def account(self, form: str, rate: float) -> pd.Series:
        """Whole shares of 100,000 USD in three equal sub-accounts, ticket minimum included."""
        cfg, cells = CONFIG["account"], self.grid["names"]
        rf = self.panel.rf.to_numpy(dtype=float)
        one = rule.Account(cfg["equity"] / len(cells), rate, cfg["min_ticket"], rf)
        net = [self._sim(rule.top(self.lists, n), form, account=one)["net"] for n in cells]
        return pd.concat(net, axis=1).mean(axis=1) - self.rf


# -------------------------------------------------------------------------------------- rows
def rows_of(books: Books, rate: float, pick: str, stage: str) -> list[dict]:
    """The registered rows. ``stage``: dev (both forms with cells), locked, replication."""
    whole = {"grid": books.grid}
    rows = []

    def add(label, hypothesis, params, one, two=None):
        rows.append({"label": label, "hypothesis": hypothesis, "params": params, "excess": one,
                     "excess_2x": one if two is None else two})

    for form in rule.FORMS:
        add(form, f"H1_{form}" if form == pick or stage == "dev" else f"C2_{form}",
            {**whole, "part": form}, books.headline(form, rate), books.headline(form, 2 * rate))
        for n in books.grid["names"] if stage == "dev" or form == pick else ():
            add(f"{form}_{n}", "H1_cell", {"names": n, "part": form}, books.cell(form, n, rate),
                books.cell(form, n, 2 * rate))
    if stage != "replication":
        for name in ("low_bps", "high_bps"):
            c = CONFIG["costs"][name]
            add(f"cost_{c:g}bp", "C0_cost", {**whole, "part": pick, "bps": c},
                books.headline(pick, c / 1e4))
    add("all_day", "C1_all_day", {**whole, "part": "all_day"}, books.held_all_day(rate),
        books.held_all_day(2 * rate))
    for form in rule.FORMS:
        add(f"members_{form}", f"C3_members_{form}", {**whole, "names": "all", "part": form,
                                                     "bps": 0},
            books.members[form]["gross"] + interest(form, books.rf) - books.rf)
    if stage != "replication":
        c = CONFIG["costs"]["fund_bps"] / 1e4
        add("qqq", "C4_qqq", {**whole, "fund": data.FUND, "part": "all_day"},
            books.fund_all_day())
        add("qqq_part", "C4_qqq_part", {**whole, "fund": data.FUND, "part": pick},
            books.fund(pick, c), books.fund(pick, 2 * c))
        add("whole_shares", "C5_whole_shares",
            {**whole, "part": pick, "equity": CONFIG["account"]["equity"]},
            books.account(pick, rate), books.account(pick, 2 * rate))
    g = books.groups()
    tops = {f: g[f][0] - g[f][-1] for f in rule.FORMS}
    add("sort_night_minus_session", "R1_sort", {**whole, "groups": CONFIG["groups"]},
        tops["night"] - tops["session"])
    rows[-1]["groups"] = g
    return rows


def register(panel, rows: list[dict], index, purpose: str, team: str) -> int:
    """Checks every row with the bench's own rule for the panel, then writes them all."""
    made = []
    for r in rows:
        info = engine.RunInfo(team=team, candidate=data.ID, hypothesis_id=r["hypothesis"],
                              purpose=purpose, params=r["params"])
        engine.check_run(panel, info, True)
        made.append((info, panel.dataset, (index[0], index[-1]),
                     engine.excess_sharpe(r["excess"].to_numpy(), 252)))
    registry.record_many(made)
    return len(made)


# -------------------------------------------------------------------------------- statistics
def yearly(x: pd.Series) -> dict:
    b = mean_interval(x)
    return {"ann": b["mean_excess_ann"], "lo": b["lo"], "hi": b["hi"]}


def diagnostics(books: Books, rows: dict, rate: float, pick: str) -> dict:
    x, held = rows[pick]["excess"], rows["all_day"]["excess"]
    traded = books.mean_of(books.forms[pick], "traded")
    traded_all = books.mean_of(books.all_day, "traded")
    gross, gross_all = books.headline(pick, 0.0), books.held_all_day(0.0)
    zero = float(gross.mean() / traded.mean() * 1e4)
    even = float((gross - gross_all).mean() / (traded - traded_all).mean() * 1e4)
    fit = stats.newey_west_alpha(x, rows["qqq"]["excess"] if "qqq" in rows
                                 else books.fund_all_day())
    out = {"deciding_picked_minus_all_day": yearly(x - held),
           "deciding_at_double_cost": yearly(rows[pick]["excess_2x"]
                                             - rows["all_day"]["excess_2x"]),
           "spread_picked": yearly(books.spread(pick)),
           "spread_other": yearly(books.spread(OTHER[pick])),
           "spread_picked_minus_other": yearly(books.spread(pick) - books.spread(OTHER[pick])),
           "gross_part_ann": {f: yearly(books.mean_of(books.forms[f], "gross"))
                              for f in rule.FORMS},
           "volatility_of_part": {f: float(books.mean_of(books.forms[f], "gross").std()
                                           * 252 ** 0.5) for f in rule.FORMS},
           "break_even_bp_per_side": {"zero_excess": zero, "all_day": even},
           "cost_drag_ann": float(rate * traded.mean() * 252),
           "traded_over_equity_a_year": {"picked": float(traded.mean() * 252),
                                         "all_day": float(traded_all.mean() * 252)},
           "against_qqq": {"alpha_ann": fit["alpha_ann"], "t_alpha": fit["t_alpha"],
                           "beta": next(iter(fit["betas"].values()))},
           "series_ends_held": {f: {str(n): int(d["ended"].sum())
                                    for n, d in books.forms[f].items()} for f in rule.FORMS}
           | {"all_day": {str(n): int(d["ended"].sum()) for n, d in books.all_day.items()}},
           "late_exits": {f: {str(n): int(d["late"].sum()) for n, d in books.forms[f].items()}
                          for f in rule.FORMS}}
    g = rows["sort_night_minus_session"]["groups"]
    out["sort"] = {f: {"groups_best_first_ann": [float(s.mean() * 252) for s in g[f]],
                       "top_minus_bottom": yearly(g[f][0] - g[f][-1])} for f in rule.FORMS}
    table = {k: rows[k]["excess"] for k in ("night", "session", "all_day", "qqq") if k in rows}
    by_year = {}
    for year in sorted(set(books.index.year)):
        at = books.index.year == year
        by_year[str(year)] = {k: float(np.prod(1 + (v + books.rf)[at]) - 1)
                              for k, v in table.items()} | {"days": int(at.sum())}
    out["net_return_by_year"] = by_year
    return out


def falsifiers(rows: dict, diag: dict, pick: str) -> dict:
    return {"below_all_day": bool(diag["deciding_picked_minus_all_day"]["hi"] < 0),
            "spread_reversed": bool(diag["spread_picked_minus_other"]["hi"] < 0),
            "net_excess_below_zero": bool(mean_interval(rows[pick]["excess"])["hi"] < 0)}


def choose(books: Books, rate: float) -> dict:
    """The pick: higher mean daily net excess return of the headline; a tie means night."""
    means = {f: float(books.headline(f, rate).mean()) for f in rule.FORMS}
    return {"part": "session" if means["session"] > means["night"] else "night",
            "mean_daily_net_excess": means}


def evaluate(panel, stage: str, pick: str, *, team: str = TEAM, write: bool = True,
             books: Books | None = None) -> tuple[dict, pd.DataFrame]:
    grid, rate = frozen_terms()
    books = Books(panel, grid) if books is None else books
    listed = rows_of(books, rate, pick, stage)
    rows = {r["label"]: r for r in listed}
    out = {"window": [str(books.index[0].date()), str(books.index[-1].date())],
           "sessions": len(books.index), "picked_part": pick, "rows": {}}
    for r in listed:
        entry = {"hypothesis": r["hypothesis"], "base": period_stats(r["excess"], books.rf)}
        if not r["excess_2x"].equals(r["excess"]):
            entry["double_cost"] = period_stats(r["excess_2x"], books.rf)
        out["rows"][r["label"]] = entry
    out["diagnostics"] = diagnostics(books, rows, rate, pick)
    out["falsifiers"] = falsifiers(rows, out["diagnostics"], pick)
    zero = Books(panel, grid, delist=CONFIG["delisting"]["beside"])
    out["series_end_at_zero_percent"] = {
        **{f: float(zero.headline(f, rate).mean() * 252) for f in rule.FORMS},
        "all_day": float(zero.held_all_day(rate).mean() * 252),
        "picked_minus_all_day": yearly(zero.headline(pick, rate) - zero.held_all_day(rate))}
    if write:
        out["registry_rows_written"] = register(panel, listed, books.index, stage, team)
    daily = pd.DataFrame({**{r["label"]: r["excess"] for r in listed},
                          **{f"{r['label']}__2x": r["excess_2x"] for r in listed},
                          "rf": books.rf})
    return out, daily


def run_probes(panel, bars: bool = True) -> dict:
    m = rule.market_of(panel)
    out = {"orders": probe.probe(m, panel.eval_start, panel.eval_end)}
    if bars:
        from quantdesk import minute_store
        early = minute_store.sessions(None, panel.eval_end, data.store_dir())["early_close"]
        inside = early[(early.index >= panel.eval_start)]
        days = [*inside.index[inside][:2], *inside.index[~inside][[5, len(inside) // 2]]]
        for name in ("AAPL", "MSFT"):
            x = minute_store.read_bars(name, panel.eval_start, panel.eval_end,
                                       store=data.store_dir())
            out[f"bars {name}"] = probe.bar_probe(x, early, days)
    return out


def save(name: str, daily: pd.DataFrame) -> None:
    data.private_dir().mkdir(parents=True, exist_ok=True)
    daily.to_parquet(data.private_dir() / f"{name}_daily.parquet")


def summary(label: str, out: dict) -> str:
    lines = [f"{label}: {out['window'][0]} to {out['window'][1]}, {out['sessions']} sessions, "
             f"part {out['picked_part']}"]
    for name, entry in out["rows"].items():
        b = entry["base"]
        lines.append(f"  {name:26s} excess {b['mean_excess_ann']:+.4f} [{b['lo']:+.4f} "
                     f"{b['hi']:+.4f}] sharpe {b.get('sharpe', float('nan')):+.2f} "
                     f"loss {b['largest_loss']:.3f}"
                     + (f" | 2x {entry['double_cost']['mean_excess_ann']:+.4f}"
                        if "double_cost" in entry else ""))
    return "\n".join(lines)


__all__ = ["Books", "evaluate", "choose", "write_json"]
