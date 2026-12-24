"""Readings, checks, registry rows and files of earn_react_intraday; the same for development and
the locked period."""

from __future__ import annotations

import subprocess

import numpy as np
import pandas as pd
from bench import engine, registry, stats
from tests_intraday_band import report as band

from . import data, rule

ROOT = rule.ROOT
TEAM = "earn_react_intraday developer"
GRID = {"entry_time": list(rule.TIMES)}
CODE = ("scripts/nl/tests_earn_react_intraday", "scripts/nl/tests_intraday_band",
        "scripts/nl/tests_earn_reaction", "config/research/earn_react_intraday.yaml",
        "scripts/nl/bench", "quantdesk/minute_store.py")
write_json, rounded, period_stats = band.write_json, band.rounded, band.period_stats


def results_dir():
    return registry.research_dir() / "results" / data.ID


def private_dir():
    return data.store_dir() / "nl_results" / data.ID


def code_state() -> dict:
    def git(*args):
        return subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True,
                              check=True).stdout
    return {"commit": git("rev-parse", "HEAD").strip(),
            "uncommitted": git("status", "--porcelain", "--", *CODE).splitlines()}


# ------------------------------------------------------------------------------------ events
def day_arrays(table: pd.DataFrame, key: str) -> dict:
    """key -> (minute, close), ascending in minute."""
    out = {}
    for k, part in table.groupby(key, sort=False):
        order = np.argsort(part["minute"].to_numpy(), kind="stable")
        out[k] = (part["minute"].to_numpy(dtype=int)[order],
                  part["close"].to_numpy(dtype=float)[order])
    return out


def event_table(events: pd.DataFrame, bars: pd.DataFrame, spy: pd.DataFrame,
                times=None) -> pd.DataFrame:
    """One row per event: why it is dropped (``drop``), and for each entry time the fill, the
    day-1 close, the SPY return over the same minutes and the fallback flag."""
    times = times or sorted(set(rule.TIMES) | set(rule.CONFIG["path_times"]))
    stock = day_arrays(bars, "event")
    market = {d: (p["minute"].to_numpy(dtype=int), p["close"].to_numpy(dtype=float))
              for d, p in spy.sort_values("minute", kind="stable").groupby(spy.index.name)}
    rows = []
    for i, e in enumerate(events.reset_index().itertuples()):
        row = {"event": i, "id": e.id, "date": e.date, "day0": e.day0, "symbol": e.symbol,
               "session": e.session, "week": pd.Timestamp(e.day0).strftime("%G-%V"),
               "drop": ""}
        if i not in stock:
            row["drop"] = "no bar on day 1"
        elif not np.isfinite(e.last0):
            row["drop"] = "no bar on day 0"
        else:
            row["drop"] = rule.identity(e.last0, e.raw0, stock[i][1][-1], e.raw1, e.split)
        if not row["drop"]:
            sm, sc = market.get(e.date, (np.empty(0, int), np.empty(0)))
            if not len(sm):
                raise ValueError(f"SPY: no minute bars on {e.date}")
            for t in times:
                f = rule.fill(*stock[i], t, int(e.close_min))
                j = min(int(np.searchsorted(sm, f["minute"])), len(sm) - 1)
                row |= {f"price {t}": f["price"], f"fallback {t}": f["fallback"],
                        f"delay {t}": f["delay"],
                        f"spy {t}": 0.0 if f["fallback"] else sc[-1] / sc[j] - 1.0}
            row["close1"] = float(stock[i][1][-1])
        rows.append(row)
    return pd.DataFrame(rows)


def differences(table: pd.DataFrame, time: str, double: bool = False, costs: bool = True,
                market: bool = True) -> np.ndarray:
    fallback = table[f"fallback {time}"].to_numpy(dtype=bool)
    d = rule.difference(table["close1"], table[f"price {time}"], fallback, time, double, costs)
    return d - table[f"spy {time}"].to_numpy(dtype=float) if market else d


def grid_average(table: pd.DataFrame, **kw) -> np.ndarray:
    return np.mean([differences(table, t, **kw) for t in rule.TIMES], axis=0)


def reading(table: pd.DataFrame, values: np.ndarray) -> dict:
    return rule.week_interval(values, table["week"].to_numpy())


def block(table: pd.DataFrame, average) -> dict:
    """Base, double, raw and gross of one entry time (or of the grid average)."""
    return {"base": reading(table, average()),
            "double_cost": reading(table, average(double=True)),
            "base_raw": reading(table, average(market=False)),
            "gross": reading(table, average(costs=False)),
            "gross_raw": reading(table, average(costs=False, market=False))}


def path(table: pd.DataFrame) -> dict:
    """Return from the entry at each half hour to the close of day 1, raw and against SPY."""
    out = {}
    for t in rule.CONFIG["path_times"]:
        raw = table["close1"] / table[f"price {t}"] - 1.0
        out[t] = {"raw": float(raw.mean()), "market_adjusted": float(
            (raw - table[f"spy {t}"]).mean())}
    return out


# ------------------------------------------------------------------------------------- books
def moved_books(book: pd.DataFrame, taken: pd.DataFrame, table: pd.DataFrame) -> pd.DataFrame:
    """The parent's three books and their average with the entry price moved: on the entry day
    each taken trade adds 1/30 of its raw difference, averaged over the four times. Trades of
    dropped events stay as they are. Columns: ``parent``, ``parent_2x``, ``moved``,
    ``moved_2x`` (excess over T-bills)."""
    slot = 1.0 / rule.CONFIG["slot"]
    kept = table.set_index("event")
    cells = sorted({c for c in taken["cell"]})
    extra = {}
    for double in (False, True):
        d = pd.Series(grid_average(kept, double=double, market=False), index=kept.index)
        per = []
        for cell in cells:
            t = taken[taken["cell"] == cell]
            add = d.reindex(t["event"].to_numpy()).fillna(0.0)
            add.index = t.index
            per.append(add.groupby(level=0).sum().reindex(book.index).fillna(0.0) * slot)
        extra[double] = sum(per) / len(per)
    base, two = book["average|excess"], book["average|excess_2x"]
    return pd.DataFrame({"parent": base, "parent_2x": two, "moved": base + extra[False],
                         "moved_2x": two + extra[True]})


# ----------------------------------------------------------------------------- probes, checks
def probe(events: pd.DataFrame, bars: pd.DataFrame, sample: int = 200, seed: int = 0) -> dict:
    """Look-ahead probe on real day-1 bars: changing or removing bars after the bar of the fill,
    or before the entry time, changes no fill; changing the bar of the fill does."""
    rng = np.random.default_rng(seed)
    stock = day_arrays(bars, "event")
    close_min = events["close_min"].to_numpy(dtype=int)
    chosen = rng.choice(sorted(stock), size=min(sample, len(stock)), replace=False)
    differences_found, reacts, cuts = [], False, 0
    for i in chosen:
        minute, close = stock[i]
        for t in rule.TIMES:
            f = rule.fill(minute, close, t, close_min[i])
            if f["fallback"]:
                continue
            cuts += 1
            wanted = rule.entry_minute(t, close_min[i])
            altered = close * rng.uniform(3.0, 10.0, len(close))
            later, earlier = minute > f["minute"], minute < wanted
            for kind, c, keep in (
                    ("after", np.where(later, altered, close), slice(None)),
                    ("before", np.where(earlier, altered, close), slice(None)),
                    ("cut", close, ~later)):
                g = rule.fill(minute[keep], c[keep], t, close_min[i])
                if (g["price"], g["minute"]) != (f["price"], f["minute"]):
                    differences_found.append({"event": int(i), "time": t, "kind": kind})
            g = rule.fill(minute, np.where(minute == f["minute"], altered, close), t,
                          close_min[i])
            reacts = reacts or g["price"] != f["price"]
    return {"ok": not differences_found and reacts, "passed": not differences_found,
            "reacts": bool(reacts), "cuts": cuts, "events": len(chosen),
            "differences": differences_found[:10]}


def counts(table: pd.DataFrame, events: pd.DataFrame, missing: pd.DataFrame) -> dict:
    kept = table[table["drop"] == ""]
    fills = {}
    for t in rule.TIMES:
        delay = kept[f"delay {t}"].dropna()
        fills[t] = {"fallback": int(kept[f"fallback {t}"].sum()), "delayed": int((delay > 0).sum()),
                    "mean_delay_min": float(delay.mean()),
                    "p95_delay_min": float(delay.quantile(0.95))}
    return {"events": len(table), "kept": len(kept),
            "dropped": {str(k): int(v) for k, v in
                        table.loc[table["drop"] != "", "drop"].value_counts().items()},
            "by_year": {str(y): int(v) for y, v in
                        kept.groupby(kept["day0"].dt.year).size().items()},
            "announcement": {str(k): int(v) for k, v in
                             kept["session"].fillna("unknown").value_counts().items()},
            "set_series": int(kept["symbol"].str.startswith("S:").sum()),
            "day1_not_the_next_session": int((~events["next_session"]).sum()),
            "early_close_events": int((events["close_min"] < 16 * 60).sum()),
            "files_missing": len(missing), "fills": fills}


# ---------------------------------------------------------------------------------- evaluate
def rows_of(table: pd.DataFrame, books: pd.DataFrame, index) -> list[dict]:
    """Every registered row: label, hypothesis, params (all carry the grid), and for the books
    the daily excess series."""
    listed = []

    def add(label, hypothesis, params=None, series=None):
        listed.append({"label": label, "hypothesis": hypothesis,
                       "params": {**(params or {}), "grid": GRID}, "excess": series})

    add("headline", "H1_grid_average")
    for t in rule.TIMES:
        add(f"entry_{t}", "H1_cell", {"entry_time": t})
    add("gross", "C0_cost_zero", {"cost": "none"})
    add("parent_fill", "C1_parent_fill")
    add("spy_same_minutes", "C3_spy")
    add("after_close", "C4_after_close")
    add("before_open", "C4_before_open")
    add("book_parent", "C5_book_parent", series=books["parent"].reindex(index))
    add("book_moved", "C5_book_moved", series=books["moved"].reindex(index))
    return listed


def infos(listed: list, purpose: str, team: str) -> list:
    return [engine.RunInfo(team=team, candidate=data.ID, hypothesis_id=r["hypothesis"],
                           purpose=purpose, params=r["params"]) for r in listed]


def register(panel, listed, index, purpose: str, team: str) -> None:
    made = []
    for r, info in zip(listed, infos(listed, purpose, team), strict=True):
        engine.check_run(panel, info, True)
        x = r["excess"]
        sharpe = None if x is None or x.std() == 0 else float(x.mean() / x.std() * 252 ** 0.5)
        made.append((info, panel.dataset, (index[0], index[-1]), sharpe))
    registry.record_many(made)


def falsifiers(headline: dict, years: dict) -> dict:
    positive = sum(v > 0 for v in years.values())
    return {"gross_adjusted_not_above_zero": bool(headline["gross"]["mean"] <= 0),
            "difference_at_base_not_above_zero_decides": bool(headline["base"]["mean"] <= 0),
            "gross_positive_in_fewer_than_two_years": bool(positive < 2),
            "years_positive": positive, "years": len(years)}


def evaluate(panel, purpose: str, *, team: str = TEAM, record: bool = True) -> tuple[dict, dict]:
    """(the numbers for the result file, the tables for the store). The probe runs first; no
    performance is computed if it fails."""
    x = panel.extra
    start, end = panel.eval_start, panel.eval_end
    index = panel.prices.index[(panel.prices.index >= start) & (panel.prices.index <= end)]
    all_events = x["events"].reset_index()
    inside = (all_events["day0"] >= start).to_numpy()
    # bars and trades carry the event's number in ``all_events``
    number = pd.Series(np.cumsum(inside) - 1, index=all_events.index)[inside]
    events = x["events"][inside]
    bars = x["bars"][x["bars"]["event"].isin(number.index)]
    bars = bars.assign(event=number.reindex(bars["event"]).to_numpy(dtype=int))
    taken = x["taken"][x["taken"]["event"].isin(number.index)]
    taken = taken.assign(event=number.reindex(taken["event"]).to_numpy(dtype=int))

    probes = probe(events, bars)
    if not probes["ok"]:
        raise SystemExit(f"look-ahead probe failed, no performance is computed: {probes}")
    table = event_table(events, bars, x["spy"])
    kept = table[table["drop"] == ""].reset_index(drop=True)
    books = moved_books(x["book"], taken, kept)
    listed = rows_of(kept, books, index)
    for info in infos(listed, purpose, team):      # refused rows stop the run before any output
        engine.check_run(panel, info, True)

    headline = block(kept, lambda **kw: grid_average(kept, **kw))
    cells = {}
    for t in rule.TIMES:
        cells[t] = block(kept, lambda t=t, **kw: differences(kept, t, **kw))
        cells[t]["break_even_entry_bp"] = rule.break_even_bp(cells[t]["gross"]["mean"])
        cells[t]["break_even_entry_bp_raw"] = rule.break_even_bp(cells[t]["gross_raw"]["mean"])
    gross = pd.Series(grid_average(kept, costs=False), index=kept["day0"])
    years = {str(y): float(v) for y, v in gross.groupby(gross.index.year).mean().items()}
    base = pd.Series(grid_average(kept), index=kept["day0"])
    by_year = {str(y): {"events": len(g), "gross_adjusted": years[str(y)],
                        "base_adjusted": float(g.mean())}
               for y, g in base.groupby(base.index.year)}
    by_session = {}
    for name, label in (("after_close", "after_close"), ("pre_market", "before_open")):
        part = kept[kept["session"] == name].reset_index(drop=True)
        if len(part):
            by_session[label] = block(part, lambda part=part, **kw: grid_average(part, **kw))
    spy_mean = float(np.mean([kept[f"spy {t}"].mean() for t in rule.TIMES]))
    rf = panel.rf.reindex(index)
    book_stats = {name: {"base": period_stats(books[name].reindex(index), rf),
                         "double_cost": period_stats(books[f"{name}_2x"].reindex(index), rf)}
                  for name in ("parent", "moved")}
    diff = stats.bootstrap_sharpe_diff(books["moved"].reindex(index),
                                       books["parent"].reindex(index),
                                       n_boot=rule.CONFIG["bootstrap"]["draws"],
                                       seed=rule.CONFIG["bootstrap"]["seed"])
    trials = (registry.own_trial_sharpes("earn_reaction")
              + registry.own_trial_sharpes(data.ID))
    moved = books["moved"].reindex(index)
    out = {"window": [str(index[0].date()), str(index[-1].date())], "sessions": len(index),
           "deciding": headline["base"], "headline": headline, "entry_times": cells,
           "announcement": by_session, "spy_same_minutes_mean": spy_mean,
           "parent_fill": {"difference": 0.0, "entry_cost_bp": rule.PARENT_BP},
           "path_to_close": path(kept), "by_year": by_year,
           "books": {**book_stats, "moved_minus_parent_sharpe": diff},
           "falsifiers": falsifiers(headline, years),
           "counts": counts(table, events.reset_index(), x["missing_files"])}
    if len(trials) >= 2:
        out["deflated_sharpe_moved_book"] = {"trials_before_this_run": len(trials),
                                             **stats.dsr(moved, trial_sharpes=trials)}
    if record:
        register(panel, listed, index, purpose, team)
    saved = {"events": table, "books": books}
    return {**out, "probe": probes}, saved


def summary(label: str, out: dict) -> str:
    def bp(r):
        return f"{1e4 * r['mean']:+6.1f} bp [{1e4 * r['lo']:+.1f} {1e4 * r['hi']:+.1f}]"
    lines = [f"{label}: {out['window'][0]} to {out['window'][1]}, "
             f"{out['counts']['kept']} of {out['counts']['events']} events",
             f"  deciding (grid average, base, against SPY) {bp(out['deciding'])}"]
    for name, b in {"grid average": out["headline"], **out["entry_times"]}.items():
        lines.append(f"  {name:13s} base {bp(b['base'])} | 2x {bp(b['double_cost'])} | "
                     f"gross {bp(b['gross'])}")
    return "\n".join(lines)
