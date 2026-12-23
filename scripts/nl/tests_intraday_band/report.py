"""Books, statistics, registry rows and files of intraday_band; the same for development, the
locked period and the DAX set.

Every row is a daily series of excess returns over T-bills, equity flat overnight:
gross - cost rate x traded value (bp models) or x size/open x sides (per share, DAX points),
averaged over the funds of the book. Net = rf + excess.
"""

from __future__ import annotations

import json
import subprocess
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd
from bench import engine, registry, stats

from quantdesk.validation import json_safe

from . import data, probe, rule

ROOT = Path(__file__).resolve().parents[3]
TEAM = "intraday_band developer"
COSTS = rule.CONFIG["costs"]
BOOT = rule.CONFIG["bootstrap"]
CODE = ("scripts/nl/tests_intraday_band", "config/research/intraday_band.yaml",
        "scripts/nl/bench")


# ----------------------------------------------------------------------------- places, files
def results_dir() -> Path:
    return registry.research_dir() / "results" / data.ID


def private_dir() -> Path:
    return data.store_dir() / "nl_results" / data.ID


def rounded(obj, digits: int = 6):
    if isinstance(obj, dict):
        return {str(k): rounded(v, digits) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [rounded(v, digits) for v in obj]
    return round(obj, digits) if isinstance(obj, float) else obj


def write_json(path: Path, obj, overwrite: bool = False) -> None:
    if path.exists() and not overwrite:
        raise FileExistsError(f"{path} exists: results are not overwritten")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(rounded(json_safe(obj)), indent=1) + "\n")


def code_state() -> dict:
    def git(*args):
        return subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True,
                              check=True).stdout.strip()
    return {"commit": git("rev-parse", "HEAD"),
            "uncommitted": git("status", "--porcelain", "--", *CODE).splitlines()}


# ------------------------------------------------------------------------------------- specs
def specs(market: str) -> dict[str, rule.Spec]:
    base = rule.Spec() if market == "us" else rule.Spec(open=rule.CONFIG["dax"]["open"],
                                                        vwap=rule.CONFIG["dax"]["vwap"])
    paper = rule.CONFIG["rule"]["paper_cap"]
    return {"headline": base, "long_short": replace(base, side="both"),
            "paper_long_short": replace(base, side="both", cap=paper),
            "paper_long_flat": replace(base, cap=paper), "plain": replace(base, cap=None)}


def cost_models(market: str) -> dict[str, tuple[str, float]]:
    """label -> (column of the simulator's days, rate). "traded": bp of traded value; "units":
    dollars a share (or index points) a side."""
    if market == "dax":
        return {"base": ("units", float(COSTS["dax_points"]))}
    return {"base": ("traded", COSTS["base_bps"] / 1e4),
            "best_case": ("traded", COSTS["best_bps"] / 1e4),
            "per_share": ("units", float(COSTS["per_share"])),
            "paper": ("units", float(COSTS["paper_per_share"]))}


def names_of(market: str) -> tuple[str, ...]:
    return data.US if market == "us" else (data.DAX,)


def run_sims(panel, market: str, names=None) -> dict:
    out = {}
    for label, spec in specs(market).items():
        out[label] = {name: rule.simulate(panel.extra["bars"].loc[name], panel.extra["closes"],
                                          panel.prices[name], spec)
                      for name in names_of(market)}
    return out


def run_probes(panel, market: str) -> dict:
    out = {}
    for label in ("headline", "long_short"):
        for name in names_of(market):
            out[f"{label} {name}"] = probe.probe(
                panel.extra["bars"].loc[name], panel.extra["closes"], panel.prices[name],
                specs(market)[label], panel.eval_start)
    return out


# ------------------------------------------------------------------------------------ series
def window(panel, sims: dict) -> pd.DatetimeIndex:
    """From the first session on which every fund has its band and size, inside the window."""
    first = max(d.index[d["ready"]].min() for d, _ in sims["headline"].values())
    days = next(iter(sims["headline"].values()))[0].index
    return days[(days >= max(first, panel.eval_start)) & (days <= panel.eval_end)]


def excess_of(days: pd.DataFrame, column: str, rate: float) -> pd.Series:
    return days["gross"] - rate * days[column]


def fund_excess(panel, name: str, index) -> pd.Series:
    """Buy and hold of one fund, close to close, over T-bills."""
    r = panel.prices[name].pct_change(fill_method=None).reindex(index)
    if r.isna().any():
        raise ValueError(f"{name}: no daily return on {int(r.isna().sum())} session(s)")
    return r - panel.rf.reindex(index)


def book(sims: dict, label: str, index, column: str, rate: float) -> pd.Series:
    return pd.concat([excess_of(d, column, rate).reindex(index)
                      for d, _ in sims[label].values()], axis=1).mean(axis=1)


def rows_of(panel, sims: dict, market: str, index) -> list[dict]:
    """Every registered row: label, hypothesis id, params, excess at base and double cost."""
    models = cost_models(market)
    column, rate = models["base"]
    names = names_of(market)
    rows = []

    def add(label, hypothesis, params, one, two=None):
        rows.append({"label": label, "hypothesis": hypothesis, "params": params,
                     "excess": one, "excess_2x": one if two is None else two})

    def ruled(label, hypothesis, spec_label, col, c, params):
        add(label, hypothesis, params, book(sims, spec_label, index, col, c),
            book(sims, spec_label, index, col, 2 * c))

    ruled("headline", "H1_book", "headline", column, rate, {"cost": "base"})
    if len(names) > 1:
        for name in names:
            days = sims["headline"][name][0].reindex(index)
            add(f"cell_{name}", "H1_cell", {"fund": name},
                excess_of(days, column, rate), excess_of(days, column, 2 * rate))
    ruled("gross", "C1_cost_zero", "headline", column, 0.0, {"cost": "none"})
    for name, (col, c) in models.items():
        if name != "base":
            ruled(f"cost_{name}", f"C1_cost_{name}", "headline", col, c, {"cost": name})
    for label, hypothesis in (("long_short", "C2_long_short"),
                              ("paper_long_short", "C3_paper_long_short"),
                              ("paper_long_flat", "C3_paper_long_flat"), ("plain", "C4_plain")):
        ruled(label, hypothesis, label, column, rate, {"cost": "base"})
    held = pd.concat([fund_excess(panel, n, index) for n in names], axis=1)
    add("buy_and_hold", "C5_buy_and_hold", {"funds": list(names)}, held.mean(axis=1))
    if len(names) > 1:
        add("buy_and_hold_SPY", "C5_buy_and_hold_spy", {"funds": [names[0]]},
            fund_excess(panel, names[0], index))
    level = exposures(sims, index)
    twin = pd.concat([level[n] * fund_excess(panel, n, index) for n in names], axis=1)
    add("twin", "C6_twin", {"exposure": {n: round(level[n], 6) for n in names}},
        twin.mean(axis=1))
    return rows


def exposures(sims: dict, index) -> dict[str, float]:
    """Time-weighted exposure of the headline, per fund: size x share of session minutes held."""
    return {n: float(d["exposure"].reindex(index).mean())
            for n, (d, _) in sims["headline"].items()}


# -------------------------------------------------------------------------------- statistics
def mean_interval(x: pd.Series) -> dict:
    v = x.to_numpy(dtype=float)
    block = stats.block_length(v)["block"] if np.ptp(v) > 0 else 1.0
    starts, lengths = stats.draw_blocks(len(v), BOOT["draws"], block,
                                        np.random.default_rng(BOOT["seed"]))
    total = np.concatenate([[0.0], np.cumsum(np.concatenate([v, v]))])
    means = (total[starts + lengths] - total[starts]).sum(axis=1) / len(v) * 252
    lo, hi = np.percentile(means, [2.5, 97.5])
    return {"mean_excess_ann": float(v.mean() * 252), "lo": float(lo), "hi": float(hi),
            "share_le_zero": float((means <= 0).mean())}


def period_stats(x: pd.Series, rf: pd.Series) -> dict:
    net = x + rf
    wealth = float(np.prod(1.0 + net.to_numpy()))
    out = mean_interval(x)
    if x.std() > 0:
        s = stats.bootstrap_sharpe(x, n_boot=BOOT["draws"], seed=BOOT["seed"])
        out |= {"sharpe": s["sharpe"], "sharpe_lo": s["lo"], "sharpe_hi": s["hi"]}
    fall = stats.drawdown(net)
    out |= {"cagr": wealth ** (252 / len(net)) - 1.0, "volatility": float(x.std() * 252 ** 0.5),
            "largest_loss": fall["depth"], "largest_loss_trough": fall["trough"],
            "worst_day": float(net.min()), "best_day": float(net.max()), "days": len(net)}
    return out


def break_even(gross: pd.Series, traded: pd.Series, other: pd.Series | None = None) -> dict:
    """Cost per side (bp of traded value) at which the mean excess return is zero, or equal to
    ``other``'s; a round trip is two sides."""
    left = gross.mean() - (0.0 if other is None else other.mean())
    side = float(left / traded.mean() * 1e4) if traded.mean() > 0 else float("nan")
    return {"bp_per_side": side, "bp_per_round_trip": 2 * side}


def diagnostics(panel, sims: dict, market: str, index, rows: dict) -> dict:
    names = names_of(market)
    years = len(index) / 252
    head = {n: sims["headline"][n][0].reindex(index) for n in names}
    traded = sum(d["traded"] for d in head.values()) / len(names)
    x, gross = rows["headline"]["excess"], rows["gross"]["excess"]
    rf = panel.rf.reindex(index)
    out = {"trades": {n: {"trades_a_year": float(d["entries"].sum() / years),
                          "trades_a_day": float(d["entries"].mean()),
                          "days_with_a_trade": float((d["entries"] > 0).mean()),
                          "time_in_market": float(d["time_in"].mean()),
                          "mean_exposure": float(d["exposure"].mean()),
                          "mean_size": float(d["size"].mean())} for n, d in head.items()},
           "traded_value_over_equity_a_year": float(traded.sum() / years),
           "cost_drag_ann": float((gross - x).mean() * 252),
           "gross_ann": float(gross.mean() * 252),
           "break_even": {"zero": break_even(gross, traded),
                          "twin": break_even(gross, traded, rows["twin"]["excess"]),
                          "buy_and_hold": break_even(gross, traded,
                                                     rows["buy_and_hold"]["excess"])}}
    for other in ("twin", "buy_and_hold"):
        y = rows[other]["excess"]
        diff = mean_interval(x - y)
        entry = {"mean_diff_ann": diff["mean_excess_ann"], "lo": diff["lo"], "hi": diff["hi"]}
        if x.std() > 0 and y.std() > 0:
            s = stats.bootstrap_sharpe_diff(x, y, n_boot=BOOT["draws"], seed=BOOT["seed"])
            entry |= {"sharpe_diff": s["diff"], "sharpe_lo": s["lo"], "sharpe_hi": s["hi"]}
        out[f"against_{other}"] = entry
    market_row = rows.get("buy_and_hold_SPY", rows["buy_and_hold"])["excess"]
    fit = stats.newey_west_alpha(x, market_row)
    out["against_market"] = {"alpha_ann": fit["alpha_ann"], "t_alpha": fit["t_alpha"],
                             "beta": next(iter(fit["betas"].values()))}
    column, rate = cost_models(market)["base"]
    legs = {}
    for side in ("long", "short"):
        parts = []
        for n in names:
            d = sims["long_short"][n][0].reindex(index)
            gross_leg = d[f"{side}_gross"]
            parts.append(pd.DataFrame({"gross": gross_leg,
                                       "net": gross_leg - rate * d[f"{side}_{column}"]}))
        mean = sum(parts) / len(names)
        legs[side] = {"gross_ann": float(mean["gross"].mean() * 252),
                      "net_ann": float(mean["net"].mean() * 252)}
    out["legs_of_long_short"] = legs
    table = pd.DataFrame({k: rows[k]["excess"] for k in
                          ("headline", "gross", "long_short", "twin", "buy_and_hold")})
    by_year = {}
    for year, part in table.groupby(table.index.year):
        net = part.add(rf.reindex(part.index), axis=0)
        by_year[str(year)] = {k: float(np.prod(1 + net[k]) - 1) for k in net}
        by_year[str(year)]["days"] = len(part)
    out["net_return_by_year"] = by_year
    return out


def falsifiers(rows: dict, diag: dict) -> dict:
    x = rows["headline"]
    return {"not_above_twin_at_base": bool(x["excess"].mean() <= rows["twin"]["excess"].mean()),
            "negative_at_double_cost": bool(x["excess_2x"].mean() < 0),
            "break_even_below_1bp": bool(diag["break_even"]["zero"]["bp_per_side"]
                                         < COSTS["base_bps"])}


def evaluate(panel, market: str, purpose: str, *, team: str = TEAM, register: bool = True,
             sims: dict | None = None) -> tuple[dict, dict]:
    """(the numbers for result.json, the daily series and decisions for the store)."""
    sims = run_sims(panel, market) if sims is None else sims
    index = window(panel, sims)
    listed = rows_of(panel, sims, market, index)
    rows = {r["label"]: r for r in listed}
    rf = panel.rf.reindex(index)
    out = {"window": [str(index[0].date()), str(index[-1].date())], "sessions": len(index),
           "rows": {}}
    for r in listed:
        entry = {"hypothesis": r["hypothesis"], "base": period_stats(r["excess"], rf)}
        if not r["excess_2x"].equals(r["excess"]):
            entry["double_cost"] = period_stats(r["excess_2x"], rf)
        out["rows"][r["label"]] = entry
    out["diagnostics"] = diagnostics(panel, sims, market, index, rows)
    if market == "us":
        out["falsifiers"] = falsifiers(rows, out["diagnostics"])
    if register:
        register_rows(panel, listed, index, purpose, team, market)
    saved = {"daily": pd.DataFrame({**{r["label"]: r["excess"] for r in listed},
                                    **{f"{r['label']}__2x": r["excess_2x"] for r in listed},
                                    "rf": rf}),
             "decisions": pd.concat({f"{s}|{n}": dec for s, per in sims.items()
                                     for n, (_, dec) in per.items()}, names=["book", "row"])}
    return out, saved


def register_rows(panel, listed, index, purpose: str, team: str, market: str) -> None:
    made = []
    for r in listed:
        own = purpose if purpose != "dev" or r["hypothesis"].startswith("H1") else "robustness"
        x = r["excess"]
        sharpe = float(x.mean() / x.std() * 252 ** 0.5) if x.std() > 0 else None
        info = engine.RunInfo(team=team, candidate=data.ID, hypothesis_id=r["hypothesis"],
                              purpose=own, params={**r["params"], "market": market})
        made.append((info, panel.dataset, (index[0], index[-1]), sharpe))
    registry.record_many(made)


def save(folder: Path, name: str, saved: dict) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    for key, frame in saved.items():
        frame.to_parquet(folder / f"{name}_{key}.parquet")


def summary(label: str, out: dict) -> str:
    lines = [f"{label}: {out['window'][0]} to {out['window'][1]}, {out['sessions']} sessions"]
    for name, entry in out["rows"].items():
        b = entry["base"]
        lines.append(f"  {name:22s} excess {b['mean_excess_ann']:+.4f} [{b['lo']:+.4f} "
                     f"{b['hi']:+.4f}] sharpe {b.get('sharpe', float('nan')):+.2f} "
                     f"loss {b['largest_loss']:.3f}"
                     + (f" | 2x {entry['double_cost']['mean_excess_ann']:+.4f}"
                        if "double_cost" in entry else ""))
    return "\n".join(lines)
