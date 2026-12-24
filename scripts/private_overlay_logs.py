"""Second half of the private overlay (docs/HOSTING.md): what public records leave out besides the
daily file, namely the cost columns and the trade logs with prices, sizes and costs.

    export QUANTDESK_STORE=<main checkout>/data/store
    python scripts/private_overlay_logs.py [--clone $QUANTDESK_STORE/private_site] [--only ID ...]
        [--corrections <folder of the corrected paths>] [--dry-run]

Runs on the laptop only, after ``private_overlay_build.py``.

- Cost columns: a record with a public ``returns.csv`` that lacks ``ret_2x`` or ``ret_gross`` gets
  the full table from its saved path, if its net returns equal the public ones and its cost levels
  equal the published ``costs.json``.
- Trade logs: the walk-forward of the correction run is repeated with the simulator's fill prices
  kept, or the saved log of the test is priced from the store. A log is written only if it has the
  same trades and results as the published one, or, where none is published, if the path it belongs
  to equals the record's daily returns. A price that does not explain the result of its trade is
  left empty and counted.

Prices are as traded, adjusted for later splits. Nothing is committed; ids and counts are printed.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
from functools import cache
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
for extra in (ROOT, ROOT / "scripts"):
    if str(extra) not in sys.path:
        sys.path.insert(0, str(extra))

from private_overlay_build import corrections_folder  # noqa: E402

from quantdesk import evidence, lab, private_overlay, report  # noqa: E402
from quantdesk import store as st  # noqa: E402

TOL = 1e-5                # results in trades.csv are printed to six significant digits
PRICE_TOL = 5e-4          # a price pair must explain the trade's result this closely


class Mismatch(ValueError):
    """The rebuilt data are not those of the record."""


# ------------------------------------------------------------------------------------ prices
@cache
def bars(ticker: str) -> pd.DataFrame | None:
    try:
        f = st.read_daily_one(ticker)
    except (OSError, KeyError, ValueError):
        return None
    return f if f is not None and len(f) else None


def as_traded(ticker: str, day, price: float) -> float:
    """A dividend-adjusted price on the basis of that day's quoted close."""
    f = bars(ticker)
    day = pd.Timestamp(day)
    if f is None or day not in f.index:
        return np.nan
    return float(price * f.at[day, "close_raw"] / f.at[day, "close"])


def add_prices(log: pd.DataFrame, field: str, bps, tol: float = PRICE_TOL) -> pd.DataFrame:
    """Entry and exit at the store's ``field`` ("open" or "close") of the two dates, kept where
    they explain ``ret`` (net of ``bps`` a side); also the cost of the round trip."""
    entry, exit_ = np.full(len(log), np.nan), np.full(len(log), np.nan)
    side = np.where(log["side"] == "short", -1.0, 1.0)
    for i, t in enumerate(log.itertuples()):
        f = bars(t.symbol)
        a, b = pd.Timestamp(t.entry_date), pd.Timestamp(t.exit_date)
        if f is None or a not in f.index or b not in f.index:
            continue
        move = side[i] * (f.at[b, field] / f.at[a, field] - 1.0)
        if abs(move - 2 * bps(t.symbol) / 1e4 - t.ret) > tol + 1e-3 * abs(t.ret):
            continue
        entry[i] = f.at[a, field] * f.at[a, "close_raw"] / f.at[a, "close"]
        exit_[i] = f.at[b, field] * f.at[b, "close_raw"] / f.at[b, "close"]
    return log.assign(entry_price=entry, exit_price=exit_,
                      cost=[2 * bps(s) / 1e4 for s in log["symbol"]])


def same_as_public(folder: Path, log: pd.DataFrame) -> pd.DataFrame:
    """The public log plus the columns it lacks; raises when the trades differ."""
    public = report.read_record(folder)["trades"]
    key = ["entry_date", "symbol", "exit_date"]
    log = log.assign(**{c: pd.to_datetime(log[c]).dt.strftime("%Y-%m-%d")
                        for c in ("entry_date", "exit_date")})
    if len(public) != len(log):
        raise Mismatch(f"{len(log)} trades, published {len(public)}")
    a = public.sort_values([*key, "ret"], kind="stable")
    b = log.sort_values([*key, "ret"], kind="stable")
    if not (a[key].to_numpy() == b[key].to_numpy()).all():
        raise Mismatch("other trades than the published ones")
    if not np.allclose(a["ret"], b["ret"], rtol=TOL, atol=TOL):
        raise Mismatch("other results per trade than the published ones")
    extra = [c for c in ("entry_price", "exit_price", "weight", "cost") if c in b]
    return a.assign(**{c: b[c].to_numpy() for c in extra}).sort_index()


def daily_returns(folder: Path, clone: Path) -> pd.Series:
    rec = report.read_record(folder)
    if "returns" not in rec:
        rec = report.read_record(private_overlay.folder_of(clone, folder))
    return rec["returns"]["ret"]


def same_path(folder: Path, clone: Path, ret: pd.Series) -> None:
    want = daily_returns(folder, clone)
    if not want.index.equals(ret.index) or not np.allclose(want, ret, atol=1e-7):
        raise Mismatch("the rebuilt path is not that of the record")


# -------------------------------------------------------------------------------- cost columns
def cost_table(sid: str, cache: Path) -> pd.DataFrame:
    """The record's daily table with all cost columns."""
    if sid == "mom_fill":       # saved at 5 and 10 bp a side; a day's return is linear in the cost
        saved = pd.read_parquet(st.root() / "nl_results" / sid / "daily_locked.parquet")
        return pd.DataFrame({"ret": saved["a_5bp"], "ret_2x": saved["a_10bp"],
                             "ret_gross": 2 * saved["a_5bp"] - saved["a_10bp"]})
    evidence.CACHE = cache
    path, _, _ = evidence.load_path(sid)
    return pd.DataFrame({"ret": path.ret(), "ret_2x": path.ret(2.0), "ret_gross": path.ret(0.0)})


def check_costs(rec: dict, table: pd.DataFrame) -> None:
    """The figures at zero and double cost equal the published cost levels."""
    s = rec["summary"]
    head = table.loc[s["period"][0]:s["period"][1]]
    rf = rec["returns"]["rf"].reindex(head.index)
    for level in rec.get("costs") or []:
        col = {0: "ret_gross", 1: "ret", 2: "ret_2x"}.get(level.get("cost_mult"))
        if col is None:
            continue
        got = evidence.va.annual_sharpe(head[col] - rf)
        if level.get("sharpe") is not None and abs(got - level["sharpe"]) > 5e-4:
            raise Mismatch(f"another Sharpe ratio at cost x{level['cost_mult']} than published")


def full_table(folder: Path, cache: Path) -> pd.DataFrame:
    rec = report.read_record(folder)
    table = cost_table(folder.name, cache)
    public = rec["returns"]
    if not public.index.equals(table.index) or not np.allclose(
            public["ret"], table["ret"], rtol=1e-6, atol=1e-9):
        raise Mismatch("the saved path is not the published one")
    check_costs(rec, table)
    return public.assign(ret=table["ret"], ret_2x=table["ret_2x"], ret_gross=table["ret_gross"])


# ---------------------------------------------------------------------------- logs, repeated
def index_reversal(sid: str) -> pd.DataFrame:
    from scripts.corrections import reversal as rv

    if sid == "meanrev_etf_opt":
        w = rv.walk(rv.load(rv.ext.ORIG), 1)
        weights, rets, costs, window = w["stitched"], w["rets"], rv.COSTS4, (None, None)
        rets = rets.reindex(weights.index)
    else:
        window = rv.ext.CFG["fresh_oos"]["window"]
        if sid == "meanrev_etf_fresh":
            _, names, costs = rv.ext.fresh_universe()
            weights, rets = rv.fresh_weights(names, False, 1)
        else:
            _, costs = rv.book_universe()
            weights, rets = rv.book_weights(False, 1)
    log = rv.ext.trade_table(weights, rets, costs, "", "", *window)
    sizes = {(t["ticker"], t["entry"]): t["size"] for t in rv.mi.trade_list(weights, rets)}
    log["weight"] = [sizes[k] for k in zip(log["symbol"], log["entry_date"], strict=True)]
    return add_prices(log, "close", lambda s: float(costs[s]))


def short_swing(sid: str) -> tuple[pd.DataFrame, pd.Series]:
    from scripts.corrections import swing as cs

    universe, table = sid.removeprefix("swing_"), cs.swing.trade_table

    def with_fills(sim: dict, b) -> pd.DataFrame:
        last, rows = len(b.index) - 1, []
        for q in sim["trades"] + sim["open"]:
            closed = q["exit"] is not None
            rows.append({"symbol": b.cols[q["j"]],
                         "entry_date": b.index[q["entry"]].strftime("%Y-%m-%d"),
                         "entry_px": q["px"],
                         "exit_px": q["exit_px"] if closed else sim["lastc"][last, q["j"]],
                         "cost": q["costs"] / q["notional0"]})
        fills = pd.DataFrame(rows, columns=["symbol", "entry_date", "entry_px", "exit_px", "cost"])
        fills = fills.sort_values(["entry_date", "symbol"]).reset_index(drop=True)
        return table(sim, b).join(fills[["entry_px", "exit_px", "cost"]])

    cs.swing.trade_table = with_fills
    try:
        dev, full = cs.context(universe, cs.DEV_END), cs.context(universe, None)
        w, held, path = cs.tested_path(universe, dev, full)
    finally:
        cs.swing.trade_table = table
    parts = []
    for res, a, b in cs.fold_slices(w):
        t = res["trades"]
        parts.append(t[t["entry_date"].between(a.strftime("%Y-%m-%d"), b.strftime("%Y-%m-%d"))])
    t = held["trades"]
    parts.append(t[t["entry_date"] >= cs.HOLD_START])
    return _quoted(pd.concat(parts, ignore_index=True)), path.ret()


def _quoted(log: pd.DataFrame) -> pd.DataFrame:
    """Simulated fills (dividend-adjusted) as prices of their day."""
    for side in ("entry", "exit"):
        log[f"{side}_price"] = [as_traded(*x) for x in zip(
            log["symbol"], log[f"{side}_date"], log[f"{side}_px"], strict=True)]
    return log


def breakout(sid: str, cache: Path) -> tuple[pd.DataFrame, pd.Series]:
    """The yearly choices come from the cached runs; the chosen settings are simulated again."""
    from scripts.corrections import breakout as bo

    bo.WORK = cache / "work_stocks"
    cfg, lag, runner = bo.config(sid), bo.fill_lag(sid), bo.Lab("new")
    runs = bo.combo_runs(runner, cfg, lag)
    wf = bo.walk(runs, cfg, bo.excess)
    path, _ = bo.stitch(runs, wf)
    rows_of = bo.qm.trade_rows

    def with_fills(sim: dict, panel) -> list[dict]:
        last = len(panel.index) - 1
        fills = {}
        for q in [*sim["trades"], *sim["open"]]:
            px = q["exit_px"] if q.get("exit") is not None else sim["lastc"][last, q["j"]]
            key = (panel.cols[q["j"]], panel.index[q["entry"]].strftime("%Y-%m-%d"))
            fills[key] = {"entry_px": float(q["px"]), "exit_px": float(px),
                          "cost": float(q["costs"] / q["notional0"])}
        return [{**r, **fills[(r["ticker"], r["entry"])]} for r in rows_of(sim, panel)]

    keys = {bo.va.combo_key(f.params) for f in wf.folds.itertuples()}
    combos = {bo.va.combo_key(c): c for c in cfg["combos"]}
    bo.qm.trade_rows, work = with_fills, bo.WORK
    try:
        with tempfile.TemporaryDirectory() as tmp:       # the shared cache is only read
            bo.WORK = Path(tmp)
            again = {k: runner.run({**cfg["params"], **bo._expand(combos[k])}, lag) for k in keys}
    finally:
        bo.qm.trade_rows, bo.WORK = rows_of, work
        runner.close()
    _, trades = bo.stitch({**runs, **again}, wf)
    last = str(path.index[-1].date())
    log = bo.trade_table(trades, last)
    extra = pd.DataFrame([{"symbol": t["ticker"], "entry_date": t["entry"],
                           "weight": abs(t["weight"]), "entry_px": t["entry_px"],
                           "exit_px": t["exit_px"], "cost": t["cost"]} for t in trades])
    log = log.merge(extra, on=["symbol", "entry_date"], how="left", validate="one_to_one")
    return _quoted(log), path.ret()


def pullback(sid: str, cache: Path) -> tuple[pd.DataFrame, pd.Series]:
    from scripts.corrections import pullback as pu

    pu.WORK = cache / "work_stocks"
    cfg = pu.config()
    runner = pu.Lab(cfg, "new")
    runs = pu.runs_of(runner, cfg)
    wf, path = pu.walk(runs, cfg, runner, pu.book_ret)
    rows = []
    for f in wf.folds.itertuples():
        a, b = str(f.test_start.date()), str(f.test_end.date())
        for t in runs[pu.va.combo_key(f.params)]["trades"]:
            if a <= t["entry"] <= b:
                rows.append({"symbol": t["ticker"], "side": "long", "entry_date": t["entry"],
                             "exit_date": t["exit"] or str(path.index[-1].date()),
                             "days": t["days"], "ret": t["ret"] - 2 * cfg["cost_bps"] / 1e4,
                             "r_multiple": t["r_mult"], "exit_reason": t["reason"],
                             "weight": t["weight"]})
    log = pd.DataFrame(rows).sort_values(["entry_date", "symbol"]).reset_index(drop=True)
    return add_prices(log, "close", lambda s: cfg["cost_bps"]), path.ret()


def opening_range(sid: str) -> tuple[pd.DataFrame, pd.Series]:
    from scripts.corrections import opening_range as op

    c = op.setup(sid)
    _, combos, logs = op.simulate_grid(c["ticker"], c["market"], c["params"], c["grid"])
    _, wf, log = op.walk(logs, combos, c["grid"])
    t = log[log["side"] != 0]
    days = t.index.strftime("%Y-%m-%d")
    table = pd.DataFrame({
        "symbol": "FDXM-like" if sid == "orb_dax_futures" else c["ticker"],
        "side": np.where(t["side"] > 0, "long", "short"), "entry_date": days, "exit_date": days,
        "days": 0, "entry_price": t["entry"].to_numpy(), "exit_price": t["exit"].to_numpy(),
        "weight": 1.0, "cost": t["cost_unit"].to_numpy(),
        "ret": (t["gross_unit"] - t["cost_unit"]).to_numpy(), "r_multiple": t["r_net"].to_numpy(),
        "exit_reason": t["reason"].to_numpy(),
        "setup": op.per_day_label(wf).reindex(t.index).to_numpy()})
    return table, op.book(log).ret()


# ------------------------------------------------------------------------------- logs, saved
def _delisted(symbols: list[str]) -> dict:
    """Quoted closes of the delisted set, by the test's name of the series (``S:<symbol>``)."""
    path = st.root() / "ext" / "us_stocks_delisted" / "clean" / "prices.parquet"
    table = pd.read_parquet(path, columns=["date", "symbol", "close"],
                            filters=[("symbol", "in", [s[2:] for s in symbols])])
    return {f"S:{s}": g.set_index("date")["close"].sort_index()
            for s, g in table.groupby(table["symbol"].astype(str))}


def saved_log(sid: str, name: str, cell: str, field: str) -> pd.DataFrame:
    folder = st.root() / "nl_results" / sid
    log = pd.concat([pd.read_parquet(folder / f"{p}_{name}.parquet") for p in ("dev", "locked")],
                    ignore_index=True)
    meta = json.loads(next((ROOT / "history" / "snapshots").glob(f"*/{sid}/meta.json")).read_text())
    cost = meta["costs"]["bps"]

    def bps(symbol: str) -> float:
        return float(cost.get(symbol, cost.get("*", 0.0)))

    out = add_prices(log, field, bps)
    gone = sorted({s for s in log["symbol"].unique() if s.startswith("S:")})
    if gone:                             # stocks that left the exchange are not in the store
        closes = _delisted(gone)
        for i, t in enumerate(log.itertuples()):
            c = closes.get(t.symbol)
            a, b = pd.Timestamp(t.entry_date), pd.Timestamp(t.exit_date)
            if c is None or a not in c.index or b not in c.index:
                continue
            if abs(c[b] / c[a] - 1 - 2 * bps(t.symbol) / 1e4 - t.ret) <= PRICE_TOL + 1e-3 * abs(
                    t.ret):
                out.loc[i, ["entry_price", "exit_price"]] = [c[a], c[b]]
    out["setup"] = log[cell].astype(str)
    out = out.sort_values(["entry_date", "symbol", "setup"], kind="stable").reset_index(drop=True)
    return out.assign(id=range(1, len(out) + 1))


SCOPE = {
    "pullback_stocks_st": "Trades entered in each test year with that year's settings. The exit is "
                          "that of the setting the trade was opened with; where the settings "
                          "changed at a year end, the book itself switched on that day.",
    "ath_trend": "Trades of every setting in the grid (column setup), so a trade can appear once "
                 "per setting; the headline is the average of the settings.",
}
SPLIT_NOTE = "Prices are as traded, adjusted for later splits."
PARTIAL_NOTE = ("The exit price is that of the last sale; parts sold earlier are in the result "
                "but not in that price.")
LOGS = ("meanrev_etf_opt", "meanrev_etf_fresh", "meanrev_etf_book", "swing_ndx100", "swing_sp500",
        "qm_breakout", "qm_episodic_pivot", "qm_parabolic_short", "pullback_stocks_st",
        "orb_dax_futures", "open_us_orb", "open_eu_orb", "earn_reaction", "reversal_open_funds",
        "ath_trend")


def build_log(folder: Path, clone: Path, cache: Path) -> pd.DataFrame:
    sid, ret = folder.name, None
    if sid.startswith("meanrev_"):
        log = index_reversal(sid)
    elif sid.startswith("swing_"):
        log, ret = short_swing(sid)
    elif sid.startswith("qm_"):
        log, ret = breakout(sid, cache)
    elif sid == "pullback_stocks_st":
        log, ret = pullback(sid, cache)
    elif sid in ("orb_dax_futures", "open_us_orb", "open_eu_orb"):
        log, ret = opening_range(sid)
    else:
        name, cell, field = {"earn_reaction": ("cells_trades", "cell", "close"),
                             "ath_trend": ("cells_trades", "cell", "close"),
                             "reversal_open_funds": ("cells_trades", "book", "open")}[sid]
        return saved_log(sid, name, cell, field)
    if ret is not None:
        same_path(folder, clone, ret)
    if (folder / "trades.csv").exists():
        return same_as_public(folder, log)
    return log.assign(id=range(1, len(log) + 1))


# ------------------------------------------------------------------------------------- main
def write_log(folder: Path, target: Path, log: pd.DataFrame) -> None:
    first = [c for c in ("id", "symbol", "side", "entry_date", "exit_date", "days", "entry_price",
                         "exit_price", "weight", "cost", "ret", "r_multiple", "exit_reason",
                         "setup") if c in log and log[c].notna().any()]
    log[first].to_csv(target / "trades.csv", index=False, float_format="%.6g")
    public = json.loads((folder / "meta.json").read_text())
    path = target / "meta.json"
    meta = json.loads(path.read_text()) if path.exists() else {}
    scope = SCOPE.get(folder.name) or meta.get("trades_scope") or public.get("trades_scope") or ""
    notes = [SPLIT_NOTE, *([PARTIAL_NOTE] if folder.name.startswith(("qm_", "swing_")) else [])]
    for note in (SPLIT_NOTE, PARTIAL_NOTE):
        scope = scope.replace(note, "").strip()
    scope = f"{scope[:1].upper()}{scope[1:].rstrip('.')}. " if scope else ""
    meta["trades_scope"] = scope + " ".join(notes)
    path.write_text(json.dumps(meta, indent=1, ensure_ascii=False) + "\n")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--clone", default=os.environ.get(private_overlay.WRITE_ENV)
                    or str(st.root() / "private_site"))
    ap.add_argument("--corrections", type=Path, default=corrections_folder())
    ap.add_argument("--only", nargs="*", default=None)
    ap.add_argument("--dry-run", action="store_true", help="check, write nothing")
    a = ap.parse_args()
    os.environ[private_overlay.WRITE_ENV] = a.clone
    clone = private_overlay.write_root()
    counts: dict[str, int] = {}

    def attempt(what: str, sid: str, fn) -> None:
        try:
            state, note = "written", fn()
        except Mismatch as exc:
            state, note = "mismatch", str(exc)
        except Exception as exc:               # the message could hold a value
            state, note = "failed", type(exc).__name__
        counts[state] = counts.get(state, 0) + 1
        print(f"{state:9} {what:6} {sid}: {note}", flush=True)

    folders = {sid: runs[-1]["folder"].resolve()
               for sid, runs in lab.scan_runs(ROOT / "history" / "snapshots").items()}
    for sid, folder in sorted(folders.items()):
        if a.only is not None and sid not in a.only:
            continue
        target = private_overlay.folder_of(clone, folder)
        header = (folder / "returns.csv").open().readline().strip().split(",") \
            if (folder / "returns.csv").exists() else None

        def costs(folder=folder, target=target):
            table = full_table(folder, a.corrections)
            if not a.dry_run:
                private_overlay.save(clone, folder, table)
            return f"{len(table)} days"

        def log(folder=folder, target=target, header=header):
            t = build_log(folder, clone, a.corrections)
            if not a.dry_run:
                if not (target / "returns.csv").exists():
                    private_overlay.save(clone, folder, report.read_record(folder)["returns"])
                write_log(folder, target, t)
            priced = int(t["entry_price"].notna().sum())
            return f"{len(t)} trades, {priced} with prices"

        if header is not None and not {"ret_2x", "ret_gross"} <= set(header):
            attempt("costs", sid, costs)
        if sid in LOGS:
            attempt("trades", sid, log)
    print(", ".join(f"{k} {v}" for k, v in counts.items()), "(dry run)" if a.dry_run else "")


if __name__ == "__main__":
    main()
