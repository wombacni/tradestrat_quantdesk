"""Corrected records of the opening range breakout (22 Dec 2026): open_us_orb, open_eu_orb,
orb_dax_futures.

    python scripts/corrections/opening_range.py                    # all three records
    python scripts/corrections/opening_range.py orb_dax_futures    # one of them
    python scripts/corrections/opening_range.py --dry DIR          # writes into DIR only

The simulator, the grid, the yearly walk-forward, the filters and the futures cost model are those
of ``scripts/orb_research.py``, ``research_meanrev_ext.run_dax`` and ``config/strategies.yaml``,
imported and not copied. The trades are the same as before. What changes: double cost and the cost
table follow the trades of the headline (no new choice of settings per cost level), the deflated
Sharpe describes the headline series, all capital earns the T-bill rate (the book is flat every
night, so the Sharpe above the T-bill equals the old price-only figure) and the years from 2024
are a holdout block of their own.

The cost of a trade is a fixed number of index points or dollars, so cost divided by the return
would give back the entry price. The daily file therefore has no columns at double and at zero
cost, and the trade list no result in units of risk (results only, never prices).

Orders are placed after the opening range and every position is closed the same day; no closing
price takes part in a decision, so there is no same-close figure.
"""

from __future__ import annotations

import argparse
import json
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]

import orb_research as orb  # noqa: E402
import research_meanrev_ext as ext  # noqa: E402

from quantdesk import evidence as ev  # noqa: E402
from quantdesk import validation as va  # noqa: E402

SNAP = ROOT / "history" / "snapshots"
COMMAND = "python scripts/corrections/opening_range.py"
OLD_RUN = {"open_us_orb": "local-2026-12", "open_eu_orb": "local-2026-12",
           "orb_dax_futures": "local-2026-12-14"}
EXECUTION = ("It watches the first minutes after the open, then buys or sells with a market or "
             "stop order and closes the same day; no closing price is used to decide.")


def setup(sid: str) -> dict:
    """Parameters, grid, filters and holdout start from ``config/strategies.yaml``; the DAX
    futures record is ``open_eu_orb`` at the futures cost scenario."""
    base_id = "open_eu_orb" if sid == "orb_dax_futures" else sid
    cfg = yaml.safe_load((ROOT / "config" / "strategies.yaml").read_text())
    st = next(x for x in cfg["strategies"] if x["id"] == base_id)
    loc = st["research"]["local"]
    market = st["params"]["market"]
    params = orb.apply_cost_scenario(dict(st["params"]),
                                     "futures" if sid == "orb_dax_futures" else "cfd")
    return {"market": market, "ticker": st["params"]["ticker"], "params": params,
            "grid": loc["grid"], "hold": pd.Timestamp(loc["holdout_start"]),
            "robustness": loc.get("robustness") or [],
            "filters": {k: v for k, v in (loc.get("filters") or {}).items()
                        if not (k == "rvol_min" and market != "US")}}


@lru_cache(maxsize=4)
def instrument(ticker: str, market: str) -> orb.Instrument:
    return orb.Instrument(ticker, market, {}, None)


def simulate_grid(ticker: str, market: str, params: dict, grid: dict) -> tuple:
    """``(instrument with these params, settings, trade log per setting)``."""
    inst = orb.Instrument.__new__(orb.Instrument)
    inst.__dict__.update(instrument(ticker, market).__dict__)
    inst.base = {**params, "ticker": ticker, "market": market, "cost_mult": 1.0}
    combos = orb._grid(grid)
    return inst, combos, inst.grid_logs(combos)


def walk(logs: dict, combos: list, grid: dict, sizing: str = "unit") -> tuple:
    """Yearly walk-forward of ``orb_research`` at base cost: ``(matrix, result, trade log of the
    chosen settings)``."""
    keys = [va.combo_key(c) for c in combos]
    mat = pd.DataFrame({k: orb.returns_from_log(logs[k], sizing, 1.0) for k in keys})
    wf = orb.run_wf(mat, combos, grid, orb.wf_settings())
    return mat, wf, orb.oos_log(wf, logs)


def book(log: pd.DataFrame) -> ev.BookPath:
    """One unlevered position, flat every night: no capital is tied up overnight (``long`` = 0,
    everything earns the T-bill). ``reveals`` is empty, see :func:`revealed`."""
    held = (log["side"] != 0).astype(float)
    return ev.BookPath(log["gross_unit"], log["cost_unit"], held * 0.0, held, held,
                       pd.Series("", index=log.index))


def revealed(log: pd.DataFrame, or_minutes: pd.Series, step: int) -> dict:
    """What the daily file gives away: on days with an entry right after the opening range that is
    held to the close, the return is the instrument's move over that part of the day."""
    first_bar = np.ceil(or_minutes.reindex(log.index) / step)
    spans = (log["side"] != 0) & (log["entry_bar"] == first_bar) & (log["reason"] == "close")
    return {"share_of_days_from_end_of_range_to_close": float(spans.mean()),
            "share_of_days_with_a_trade": float((log["side"] != 0).mean()),
            "note": "no day shows a full open-to-close move: the overnight move and the opening "
                    "range are never in the return, so prices cannot be rebuilt"}


def per_day(wf, key: str) -> pd.Series:
    """A setting of the fold in force, per test day."""
    out = [pd.Series(f["params"][key], index=wf.returns.loc[f["test_start"]:f["test_end"]].index)
           for _, f in wf.folds.iterrows()]
    return pd.concat(out)


def excess(path: ev.BookPath) -> float | None:
    return va.annual_sharpe(path.ret() - ev.tbill(path.index))


def price_only(r: pd.Series) -> float | None:
    return va.annual_sharpe(r)


def split(path: ev.BookPath, hold: pd.Timestamp) -> tuple[ev.BookPath, ev.BookPath]:
    return path.loc(None, hold - pd.Timedelta(days=1)), path.loc(hold, None)


def chosen_again_at_double_cost(logs: dict, combos: list, grid: dict, window: tuple) -> float:
    """The old records' double cost: the yearly choice was made again on the double-cost returns,
    so it described other trades than the headline."""
    mat = pd.DataFrame({k: orb.returns_from_log(v, "unit", 2.0) for k, v in logs.items()})
    wf = orb.run_wf(mat, combos, grid, orb.wf_settings())
    return price_only(wf.returns.loc[window[0]:window[1]])


def steps_and_check(sid: str, path: ev.BookPath, hold: pd.Timestamp, old: dict,
                    old_double_rebuilt: float) -> tuple:
    """Old published figures -> reproduced -> each change. ``old``: dev, holdout, double_cost."""
    dev, ho = split(path, hold)
    net = lambda p, m=1.0: price_only(p.gross - m * p.cost)  # noqa: E731
    got = {"dev": net(dev), "holdout": net(ho), "double_cost": old_double_rebuilt}
    for k, v in got.items():
        if abs(v - old[k]) > 0.01:
            raise SystemExit(f"{sid} {k}: old figure not reproduced ({old[k]} vs {v})")
    steps = [
        {"step": "old published", **old},
        {"step": "old method rebuilt, price only", **got},
        {"step": "double cost on the same trades as the headline", "dev": got["dev"],
         "holdout": got["holdout"], "double_cost": net(dev, 2.0)},
        {"step": "T-bill interest on all capital (total return)",
         "dev": price_only(dev.ret()), "holdout": price_only(ho.ret()),
         "double_cost": price_only(dev.ret(2.0))},
        {"step": "Sharpe above the T-bill (final)", "dev": excess(dev), "holdout": excess(ho),
         "double_cost": va.annual_sharpe(dev.ret(2.0) - ev.tbill(dev.index))}]
    return steps, {k: {"published": old[k], "reproduced": got[k]} for k in got}


def fold_rows(mat: pd.DataFrame, wf, path: ev.BookPath, hold: pd.Timestamp) -> list:
    rows = []
    for _, f in wf.folds.iterrows():
        rows.append({"train": [str(f["train_start"].date()), str(f["train_end"].date())],
                     "test": [str(f["test_start"].date()), str(f["test_end"].date())],
                     "params": f["params"], "metric": "sharpe",
                     "train_metric": f["train_sharpe"],
                     "test_metric": excess(path.loc(f["test_start"], f["test_end"])),
                     "holdout": bool(f["test_start"] >= hold)})
    return rows


def grid_rows(combos: list, logs: dict, window: tuple) -> list:
    """Every setting held fixed over the headline window (price return net of cost; for a book
    that is flat overnight this is the Sharpe above the T-bill)."""
    rows = []
    for c in combos:
        lg = logs[va.combo_key(c)].loc[window[0]:window[1]]
        r = orb.returns_from_log(lg, "unit", 1.0)
        rows.append({"params": c, "is": price_only(r), "oos": None,
                     "cagr": ev.tearsheet.cagr(r),
                     "max_dd": float(ev.tearsheet.drawdown_series(r).min()),
                     "trades": int((lg["side"] != 0).sum())})
    return rows


def plateau_choice(mat: pd.DataFrame, combos: list, grid: dict, hold: pd.Timestamp) -> dict:
    """The fixed set of the original study: plateau choice on all days before the holdout."""
    dev = mat.loc[:hold - pd.Timedelta(days=1)]
    s = np.array([va.annual_sharpe(dev[va.combo_key(c)]) for c in combos])
    i, _ = va.select(s, combos, "plateau", grid)
    return combos[i]


def fixed_figures(log: pd.DataFrame, window: tuple, hold: pd.Timestamp) -> dict:
    r = orb.returns_from_log(log, "unit", 1.0)
    return {"dev": price_only(r.loc[window[0]:window[1]]), "holdout": price_only(r.loc[hold:])}


def run(sid: str, dry: Path | None) -> dict:
    c = setup(sid)
    grid, hold, futures = c["grid"], c["hold"], sid == "orb_dax_futures"
    old_sum = json.loads((SNAP / OLD_RUN[sid] / sid / "summary.json").read_text())
    inst, combos, logs = simulate_grid(c["ticker"], c["market"], c["params"], grid)
    mat, wf, log = walk(logs, combos, grid)
    if not np.allclose(wf.returns, log["gross_unit"] - log["cost_unit"]):
        raise SystemExit(f"{sid}: trade log and walk-forward returns differ")
    path = book(log)
    idx = path.index
    window = (idx[0], hold - pd.Timedelta(days=1))
    oos = pd.Series(1, index=idx)
    holdout = pd.Series((idx >= hold).astype(int), index=idx)

    old_val = None
    if futures:
        old = {"dev": old_sum["point"], "holdout": old_sum["holdout"]["point"],
               "double_cost": old_sum["double_cost"]}
    else:
        old_val = json.loads((SNAP / "local-2026-12" / sid / "validation.json").read_text())
        sec = old_val["instruments"][c["ticker"]]
        old = {"dev": old_sum["point"],
               "holdout": sec["holdout"]["unit_base"]["walk_forward"]["stats"]["sharpe"],
               "double_cost": old_sum["double_cost"]}
    rebuilt = (price_only(split(path, hold)[0].gross - 2 * split(path, hold)[0].cost) if futures
               else chosen_again_at_double_cost(logs, combos, grid, window))
    steps, reproduced = steps_and_check(sid, path, hold, old, rebuilt)

    chosen = dict(ext.DAX_FROZEN) if futures else plateau_choice(mat, combos, grid, hold)
    if not futures and chosen != old_val["instruments"][c["ticker"]]["development"]["chosen"]:
        raise SystemExit(f"{sid}: fixed plateau choice differs from the old run: {chosen}")
    rows = grid_rows(combos, logs, window)
    trials = [{"params": r["params"], "sharpe": r["is"]} for r in rows]
    _, wf_risk, log_risk = walk(logs, combos, grid, "risk")
    compare = {
        "steps": steps, "old_figures_reproduced": reproduced,
        "in_sample_fixed_setting_chosen_on_all_years_before_2024": {
            "params": chosen, **fixed_figures(logs[va.combo_key(chosen)], window, hold)},
        "position_sized_by_risk_instead": {
            "note": "yearly choice redone on the risk-sized returns (up to 4 times the capital)",
            "dev": price_only(wf_risk.returns.loc[window[0]:window[1]]),
            "holdout": price_only(wf_risk.returns.loc[hold:])},
    }
    register = [{"params": {"sizing": "risk", "walk_forward": True}, "period": p,
                 "result_sharpe": compare["position_sized_by_risk_instead"][k],
                 "note": "[sharpe] risk sized, comparison"}
                for k, p in (("dev", "dev"), ("holdout", "holdout (read before)"))]
    register.append({"params": {**chosen, "fixed": True}, "period": "holdout (read before)",
                     "result_sharpe":
                     compare["in_sample_fixed_setting_chosen_on_all_years_before_2024"]["holdout"],
                     "note": "[sharpe] fixed setting, comparison"})

    if futures:
        slip = orb.apply_cost_scenario(dict(c["params"]), "futures_slip")
        _, combos_s, logs_s = simulate_grid(c["ticker"], c["market"], slip, grid)
        for name, lg in (("same_settings", orb.oos_log(wf, logs_s)),
                         ("settings_chosen_again", walk(logs_s, combos_s, grid)[2])):
            a, b = split(book(lg), hold)
            key = f"extra_half_tick_of_slippage_on_stops_{name}"
            compare[key] = {"dev": excess(a), "holdout": excess(b)}
            register += [{"params": {"costs": "futures_slip", "choice": name}, "period": p,
                          "result_sharpe": compare[key][k],
                          "note": "[sharpe] cost scenario, comparison"}
                         for k, p in (("dev", "dev"), ("holdout", "holdout (read before)"))]
    else:
        # the switches of the original study, each on the chosen design
        switches = {k: {k: v} for k, v in c["filters"].items()}
        switches.update({"long_only": {"side": "long"}, "short_only": {"side": "short"}})
        for name, over in switches.items():
            lg = inst.sim({**chosen, **over}).loc[window[0]:window[1]]
            trials.append({"params": {**chosen, **over, "switch": name},
                           "sharpe": price_only(orb.returns_from_log(lg, "unit", 1.0))})
    for t in c["robustness"]:
        _, cb, lb = simulate_grid(t, c["market"], c["params"], grid)
        _, _, lg = walk(lb, cb, grid)
        a, b = split(book(lg), hold)
        compare[f"same_test_on_{t}"] = {"dev": excess(a), "holdout": excess(b)}
        register += [{"params": {"ticker": t, "walk_forward": True}, "period": p,
                      "result_sharpe": compare[f"same_test_on_{t}"][k],
                      "note": "[sharpe] second instrument, comparison"}
                     for k, p in (("dev", "dev"), ("holdout", "holdout (read before)"))]

    spec = text(sid, compare, hold)
    meta = {
        "config": "config/strategies.yaml (" + ("open_eu_orb, futures cost scenario"
                                                if futures else sid) + ")",
        "calendar": "Xetra sessions of the data" if c["market"] == "EU" else "NYSE sessions",
        "costs": {**c["params"]["costs"], "unit": "index points per side" if c["market"] == "EU"
                  else "dollars per share and side"},
        "sizing": "one unlevered position, notional = capital",
        "exposure_note": "exposure = 1 on days with a trade; the position is open for part of "
                         "the day only and never overnight, so all capital earns the T-bill",
        "disclosure_note": revealed(log, per_day(wf, "or_minutes"), inst.g.step),
        "returns_source": "ret = positions + interest on idle cash - trading cost. No columns at "
                          "double or zero cost: with a fixed cost per trade their difference to "
                          "ret would give away the entry price.",
        "walk_forward": wf.summary,
    }
    sensitivity = {"metric": "sharpe", "period": [str(idx[0].date()), str(window[1].date())],
                   "axes": grid, "rows": rows, "chosen": chosen,
                   "n_trials_total": spec.n_trials,
                   "note": "every setting held fixed over the test years; the years from 2024 "
                           "were not read for the single settings"}
    trades = None
    if futures:
        t = log[log["side"] != 0]
        label = per_day_label(wf)
        trades = pd.DataFrame({
            "symbol": "FDXM-like", "side": np.where(t["side"] > 0, "long", "short"),
            "entry_date": t.index, "exit_date": t.index, "days": 0,
            "ret": (t["gross_unit"] - t["cost_unit"]).to_numpy(),
            "r_multiple": np.nan,      # with the return it would give away the entry price
            "exit_reason": t["reason"].to_numpy(), "setup": label.reindex(t.index).to_numpy()})
    s = ev.write(spec, path, oos=oos, holdout=holdout, trials=trials,
                 folds=fold_rows(mat, wf, path, hold), sensitivity=sensitivity, trades=trades,
                 meta=meta, compare=compare, out=dry, log=dry is None)
    if dry is None:
        ev.register([{"candidate": sid, **r} for r in register])
    report(s, compare, meta["disclosure_note"])
    return s


def per_day_label(wf) -> pd.Series:
    out = []
    for _, f in wf.folds.iterrows():
        p = f["params"]
        out.append(pd.Series(
            f"{p['or_minutes']}min {p['entry']} stop {p['stop_atr']} {p['exit']}",
            index=wf.returns.loc[f["test_start"]:f["test_end"]].index))
    return pd.concat(out)


def text(sid: str, compare: dict, hold: pd.Timestamp) -> ev.Spec:
    """The words of each record."""
    trade_bias = [
        "No market impact or queue position; stop orders are assumed to fill at the trigger "
        "price, or at the bar's open if it jumps through, plus a fixed slippage.",
        "Days with holes in the data are skipped, decided with the whole day's data."]
    dax_bias = ("Prices are a broker's bid quote for a contract on the DAX (CFD), not the Xetra "
                "index or the future.")
    common = {"hide_costs": "The daily cost columns are left out: the cost is a fixed number of "
                      "points, so cost divided by price would give away the entry price.",
        "metric": "sharpe", "benchmark": None, "selection": "walk_forward",
              "execution": EXECUTION, "command": COMMAND, "lag": 1, "tradable": True}
    year = hold.year
    if sid == "open_us_orb":
        spy = compare["same_test_on_SPY"]
        return ev.Spec(
            id=sid, name="Opening range breakout, Nasdaq 100 fund (QQQ)", family="Opening range",
            universe="QQQ, at most one trade a day with all the capital, long or short, closed "
                     "the same day",
            out_of_sample="Settings were re-chosen every year from earlier years only. Two "
                          "choices (a 60-minute range and a wider stop) were added after a first "
                          f"look at these years; the years from {year} had been read before.",
            n_trials=185, holdout_reads=2,
            correction="Double cost and the deflated Sharpe now describe the same trades as "
                       "the headline, spare cash earns T-bills, the years from 2024 stand alone.",
            caveats=[f"The same test on the S&P 500 fund (SPY) gives {spy['dev']:.2f} in the "
                     f"test years and {spy['holdout']:.2f} from {year}.",
                     "Bars are trade prices, not quotes; the closing auction is not in them."],
            known_biases=trade_bias,
            data_source="Local store: 1-minute trade bars of all US exchanges for QQQ "
                        "(split-adjusted, regular session), T-bill rate FRED DTB3", **common)
    if sid == "open_eu_orb":
        return ev.Spec(
            id=sid, name="Opening range breakout, DAX", family="Opening range",
            universe="DAX, at most one trade a day with all the capital, long or short, closed "
                     "the same day",
            out_of_sample="Settings were re-chosen every year from earlier years only. Two "
                          "choices (a 60-minute range and a wider stop) were added after a first "
                          f"look at these years; the years from {year} had been read before.",
            n_trials=184, holdout_reads=2,
            correction="Double cost and the deflated Sharpe now describe the same trades as "
                       "the headline, spare cash earns T-bills, the years from 2024 stand alone.",
            caveats=[dax_bias, "Costs are those of a CFD account, about 3 index points for a "
                               "buy and a sale."],
            known_biases=trade_bias,
            data_source="Local store: Dukascopy Germany 40 CFD 1-minute bid quotes, T-bill rate "
                        "FRED DTB3", **common)
    return ev.Spec(
        id=sid, name="Opening range breakout, DAX at futures costs", family="opening",
        parent="open_eu_orb",
        universe="DAX at the assumed costs of a small DAX future, at most one trade a day with "
                 "all the capital, closed the same day",
        out_of_sample="Settings were re-chosen every year from earlier years only, but the lower "
                      "cost level was tried after the result at higher cost was known, and the "
                      f"years from {year} had been read before.",
        n_trials=364, holdout_reads=3,
        correction="The cost table now follows the same trades as the headline, spare cash earns "
                   "T-bills, and the deflated Sharpe now uses the spread of the settings tried.",
        caveats=[dax_bias, "The future's price gap to the index, its roll and its longer trading "
                           "day are not modelled.",
                 "Costs are an assumption (about 1.5 index points for a buy and a sale); the "
                 "broker fee was not verified.",
                 "The paper broker used here (Alpaca) does not offer the DAX."],
        known_biases=trade_bias,
        data_source="Local store: Dukascopy Germany 40 CFD 1-minute bid quotes, T-bill rate "
                    "FRED DTB3", **common)


def report(s: dict, compare: dict, disc: dict) -> None:
    keys = ("point", "lo", "hi", "double_cost", "total_sharpe", "alpha_ann", "alpha_t")
    print(f"\n== {s['id']}: " + " ".join(f"{k}={s[k]:.4f}" for k in keys))
    print(f"   dsr={s['deflated_sharpe']:.4g} dsr_null={s['deflated_sharpe_null_variance']:.4g} "
          f"verdict={s['verdict']} daily_file={s['daily_file']} period={s['period']}")
    h = s["holdout"]
    print("   holdout " + " ".join(f"{k}={h[k]:.4f}" for k in keys))
    for st in compare["steps"]:
        print(f"   {st['step']:48s}" + " ".join(f"{k}={v:.4f}" for k, v in st.items()
                                               if k != "step"))
    for k, v in compare.items():
        if k not in ("steps", "old_figures_reproduced"):
            print(f"   {k}: {v}")
    print(f"   disclosure: {disc}")


RECORDS = ("orb_dax_futures", "open_us_orb", "open_eu_orb")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", nargs="*", help=f"any of {', '.join(RECORDS)} (default: all)")
    ap.add_argument("--dry", type=Path, help="write into this folder and register nothing")
    a = ap.parse_args()
    for sid in a.what or RECORDS:
        run(sid, a.dry)


if __name__ == "__main__":
    main()
