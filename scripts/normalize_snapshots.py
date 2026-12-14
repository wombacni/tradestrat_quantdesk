"""Convert the research snapshots of ``history/snapshots/local-2026-12`` to the file contract of
docs/RESULTS.md (returns.csv, trades.csv, sensitivity.json, folds.json, costs.json).

    python scripts/normalize_snapshots.py [--run history/snapshots/local-2026-12] [--only ID ...]
                                          [--rebuild-pullback]

Re-runnable and idempotent: the authors' original files (series.csv, trials.csv, validation.json,
meta.json values, summary.json values) are kept; the contract files are (re)written next to them.
The qm_* authors' ``trades.csv`` (columns ticker, setup, entry, exit, ...) is kept as
``trades_original.csv`` and ``trades.csv`` becomes the contract format. Only two additive
edits are made to existing files: ``summary.json`` gains the absent keys
``stage`` and ``universe``, and ``meta.json`` gains ``returns_source`` / ``trades_scope`` /
``normalised`` notes. No existing value changes.

Which column of each author's ``series.csv`` is ``ret`` (the path the headline is computed on):
see ``SPECS``. Afterwards every headline is recomputed from ``returns.csv`` and compared with
``summary.json`` (``verify``); mismatches are printed with the cause, never hidden.

``pullback_stocks_st``: its headline (information ratio vs SPY) is computed on the walk-forward
path whose parameters are selected on the *active* return (strategy minus SPY). That path is not in
its ``series.csv`` (which holds the Sharpe-selected path), so it is rebuilt from the research module
(``scripts/research_pullback.py``, read-only use, needs the local store): the same folds and
parameters as ``validation.json`` ``active_vs_spy_5bp`` and the same fold-boundary switch cost.
The result is cached in ``returns.csv``; pass ``--rebuild-pullback`` to recompute it.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from quantdesk import report, validation  # noqa: E402

RUN = ROOT / "history/snapshots/local-2026-12"
TD = 252

# id -> how to build the record. `ret`, `ret2x`, `exposure`: series.csv columns. `oos_from`:
# first day flagged out of sample (None: the first row, the series then starts at the first
# walk-forward test day). `holdout_from`: first untouched-holdout day. `levels`: cost levels of
# (ret, ret_2x) for costs.json.
SPECS: dict[str, dict] = {
    "pairs_coint": dict(
        ret="oos_net_5bp",
        ret2x="oos_net_10bp",
        oos_from=None,
        holdout_from=None,
        levels=("bps_per_side", 5, 10),
        side="long_short",
        universe="S&P 500 members as of each date plus theme ETFs; pairs formed "
        "within sector or theme groups",
        folds=("validate", "5bp"),
        src="series.csv: oos_net_5bp (walk-forward "
        "out-of-sample path, 5 bp per side), oos_net_10bp (10 bp)",
    ),
    "pairs_distance": dict(
        ret="oos_net_5bp",
        ret2x="oos_net_10bp",
        oos_from=None,
        holdout_from=None,
        levels=("bps_per_side", 5, 10),
        side="long_short",
        universe="S&P 500 members as of each date plus theme ETFs; pairs formed "
        "within sector or theme groups",
        folds=("validate", "5bp"),
        src="series.csv: oos_net_5bp (walk-forward "
        "out-of-sample path, 5 bp per side), oos_net_10bp (10 bp)",
    ),
    "pullback_stocks_st": dict(
        ret="__reconstruct__",
        oos_from=None,
        holdout_from=None,
        levels=("bps_per_side", 5, 10),
        side="long",
        universe="S&P 500 members as of each date (large caps)",
        folds=("validate", "active_vs_spy_5bp"),
        src="rebuilt walk-forward path selected on the active return "
        "(strategy minus SPY), see scripts/normalize_snapshots.py",
    ),
    "open_us_orb": dict(
        ret="QQQ_oos_unit_base",
        ret2x="QQQ_oos_unit_double",
        oos_from=None,
        holdout_from="2024-01-01",
        levels=("cost_mult", 1, 2),
        side="long_short",
        universe="Nasdaq-100 ETF (QQQ), 1-minute bars, one unlevered position",
        folds=("instruments", "QQQ", "development", "validate", "unit_base"),
        src="series.csv: QQQ_oos_unit_base (walk-forward out-of-sample path, one "
        "unlevered position, base costs), QQQ_oos_unit_double (double costs)",
    ),
    "open_eu_orb": dict(
        ret="^GDAXI_oos_unit_base",
        ret2x="^GDAXI_oos_unit_double",
        oos_from=None,
        holdout_from="2024-01-01",
        levels=("cost_mult", 1, 2),
        side="long_short",
        universe="DAX index CFD (^GDAXI), 1-minute quotes, one unlevered position",
        folds=("instruments", "^GDAXI", "development", "validate", "unit_base"),
        src="series.csv: ^GDAXI_oos_unit_base (walk-forward out-of-sample path, "
        "one unlevered position, base costs), ^GDAXI_oos_unit_double (double)",
    ),
    "meanrev_index_etf": dict(
        ret="A1_net_1x",
        ret2x="A1_net_2x",
        exposure="A1_exposure",
        oos_from="2008-01-01",
        holdout_from=None,
        levels=("cost_mult", 1, 2),
        side="long",
        universe="US index ETFs: SPY, QQQ, IWM, DIA",
        folds=None,
        src="series.csv: A1_net_1x, A1_net_2x, A1_exposure "
        "(pre-specified rule IBS < 0.2; idle cash earns nothing; rows before "
        "2008 are outside the evaluation window)",
    ),
    "resid_reversal_sp500": dict(
        ret="B1_net_5bp",
        ret2x="B1_net_10bp",
        exposure="B1_exposure",
        oos_from="2012-01-01",
        holdout_from=None,
        levels=("bps_per_side", 5, 10),
        side="long_short",
        universe="S&P 500 members as of each date, long-short weekly residual reversal",
        folds=None,
        src="series.csv: B1_net_5bp, B1_net_10bp, B1_exposure "
        "(pre-specified rule; rows before 2012 are warm-up / "
        "survivorship-biased)",
    ),
}
for _id, _side in (
    ("qm_breakout", "long"),
    ("qm_episodic_pivot", "long"),
    ("qm_parabolic_short", "short"),
):
    SPECS[_id] = dict(
        ret="oos_net_base",
        ret2x="oos_net_double",
        oos_from=None,
        holdout_from="2024-01-01",
        levels=("cost_mult", 1, 2),
        side=_side,
        universe="US common stocks in the local store, filtered point-in-time by "
        "price, dollar volume and average daily range",
        folds=("validate", "full_base_cost"),
        src="series.csv: oos_net_base (walk-forward out-of-sample path), "
        "oos_net_double (all costs doubled)",
        trades_scope="trades of the chosen (full-sample) parameter set over the "
        "whole period; not the walk-forward path that `ret` follows",
    )


def _sharpe(r: pd.Series) -> float:
    return validation.annual_sharpe(r)


def _cagr(r: pd.Series) -> float:
    tot = float((1 + r).prod())
    return float(tot ** (TD / len(r)) - 1) if tot > 0 and len(r) else float("nan")


def _get(d: dict, path):
    for k in path:
        d = d[k]
    return d


# ------------------------------------------------------------- pullback reconstruction
def reconstruct_pullback() -> pd.DataFrame:
    """ret, ret_2x, exposure of the IR-selected walk-forward path (see module docstring)."""
    sys.path.insert(0, str(ROOT / "scripts"))
    import research_pullback as rp  # noqa: PLC0415
    import yaml  # noqa: PLC0415

    cfg = yaml.safe_load((ROOT / "config/strategies.yaml").read_text())
    s = next(x for x in cfg["strategies"] if x["id"] == "pullback_stocks_st")
    import tempfile  # noqa: PLC0415

    lab = rp.Lab({**s["params"]}, 5.0, Path(tempfile.mkdtemp()))  # nothing is logged or saved
    val = json.loads((RUN / "pullback_stocks_st/validation.json").read_text())["validate"]
    folds = val["active_vs_spy_5bp"]["folds"]
    res = {}
    for f in folds:
        k = validation.combo_key(f["params"])
        if k not in res:
            res[k] = lab.run(f["params"], label="recon", question="recon", log_trial=False)
    start = rp.DESIGN_START
    idx = res[validation.combo_key(folds[0]["params"])]["r1"].loc[start:].index
    out = {}
    for name, key in (("ret", "r1"), ("ret_2x", "r2"), ("exposure", "gross")):
        pieces, prev = [], None
        for f in folds:
            k = validation.combo_key(f["params"])
            te = res[k][key].loc[start:].loc[f["test_start"] : f["test_end"]].copy()
            if name != "exposure" and prev is not None and k != prev:
                lo = idx.get_loc(te.index[0])  # same switch charge as validation.walk_forward
                turn = (
                    res[prev]["gross"].loc[start:].iloc[lo - 1]
                    + res[k]["gross"].loc[start:].iloc[lo]
                )
                te.iloc[0] -= 10 / 2 / 1e4 * turn
            pieces.append(te)
            prev = k
        out[name] = pd.concat(pieces)
    return pd.DataFrame(out)


# ------------------------------------------------------------------- builders
def build_returns(
    sid: str, folder: Path, spec: dict, summary: dict, meta: dict, rebuild: bool
) -> pd.DataFrame:
    if spec["ret"] == "__reconstruct__":
        cached = folder / "returns.csv"
        if cached.exists() and not rebuild:
            df = pd.read_csv(cached, index_col="date", parse_dates=["date"])[
                ["ret", "ret_2x", "exposure"]
            ]
        else:
            df = reconstruct_pullback()
    else:
        s = pd.read_csv(folder / "series.csv", index_col=0, parse_dates=True).sort_index()
        df = pd.DataFrame({"ret": s[spec["ret"]]})
        if spec.get("ret2x"):
            df["ret_2x"] = s[spec["ret2x"]]
        if spec.get("exposure"):
            df["exposure"] = s[spec["exposure"]]
    df.index.name = "date"
    df = df[df["ret"].notna()]
    if spec["oos_from"] is None:  # walk-forward: rows start at the first out-of-sample day
        df["oos"] = 1
    else:
        df["oos"] = (df.index >= pd.Timestamp(spec["oos_from"])).astype(int)
    hf = spec.get("holdout_from")
    df["holdout"] = (df.index >= pd.Timestamp(hf)).astype(int) if hf else 0
    return df[["ret", "oos", "holdout"] + [c for c in ("exposure", "ret_2x") if c in df.columns]]


def build_costs(df: pd.DataFrame, spec: dict, period) -> list[dict]:
    key, lo_lvl, hi_lvl = spec["levels"]
    w = df.loc[period[0] : period[1]]
    rows = [{key: lo_lvl, "sharpe": _sharpe(w["ret"]), "cagr": _cagr(w["ret"])}]
    if "ret_2x" in w.columns:
        rows.append({key: hi_lvl, "sharpe": _sharpe(w["ret_2x"]), "cagr": _cagr(w["ret_2x"])})
    return [
        {k: (None if isinstance(v, float) and not np.isfinite(v) else v) for k, v in r.items()}
        for r in rows
    ]


def build_folds(sid: str, folder: Path, spec: dict, series_index: pd.DatetimeIndex):
    if not spec.get("folds"):
        return None
    v = json.loads((folder / "validation.json").read_text())
    node = _get(v, spec["folds"])
    folds = node["folds"] if "folds" in node else None
    st = node.get("settings") or {}
    if not folds:
        return None
    pos = validation.make_folds(
        series_index,
        st.get("train_years", 3),
        st.get("test_years", 1),
        bool(st.get("expanding", False)),
        st.get("embargo_days", 5),
        st.get("min_train_obs", 126),
        st.get("min_test_obs", 21),
    )
    by_test = {series_index[p["test_lo"]].strftime("%Y-%m-%d"): p for p in pos}
    out = []
    for f in folds:
        p = by_test.get(f["test_start"])
        train = (
            [
                series_index[p["train_lo"]].strftime("%Y-%m-%d"),
                series_index[p["train_hi"] - 1].strftime("%Y-%m-%d"),
            ]
            if p
            else [series_index[0].strftime("%Y-%m-%d"), f["test_start"]]
        )
        out.append(
            {
                "train": train,
                "test": [f["test_start"], f["test_end"]],
                "params": f["params"],
                "train_metric": f["train_sharpe"],
                "test_metric": f["test_sharpe"],
                "metric": "sharpe",
            }
        )
    return out


def _sens(metric, period, axes, rows, chosen, n_trials):
    return {
        "metric": metric,
        "period": period,
        "axes": axes,
        "rows": rows,
        "chosen": chosen,
        "n_trials_total": n_trials,
    }


def _axes_from(rows: list[dict]) -> dict:
    axes: dict[str, list] = {}
    for r in rows:
        for k, v in r["params"].items():
            axes.setdefault(k, [])
            if v not in axes[k]:
                axes[k].append(v)
    return {
        k: sorted(v, key=lambda x: (x is None, str(type(x)), x if x is not None else 0))
        for k, v in axes.items()
    }


def _f(x):
    return None if x is None or (isinstance(x, float) and not np.isfinite(x)) else float(x)


def build_sensitivity(sid: str, folder: Path, summary: dict, last: str):
    t = pd.read_csv(folder / "trials.csv")
    v = json.loads((folder / "validation.json").read_text())
    n = summary.get("n_trials")
    rows: list[dict] = []
    if sid in ("pairs_coint", "pairs_distance"):
        for _, r in t.iterrows():
            rows.append(
                {
                    "params": json.loads(r["params"]),
                    "is": _f(r["sharpe_5bp"]),
                    "oos": None,
                    "cagr": _f(r["cagr_5bp"]),
                    "max_dd": _f(r["max_dd_5bp"]),
                    "trades": int(r["n_trades"]),
                }
            )
        return _sens(
            "sharpe",
            ["2001-01-02", last],
            _axes_from(rows),
            rows,
            v["validate"]["5bp"]["chosen"],
            n,
        )
    if sid == "pullback_stocks_st":
        for _, r in t.iterrows():
            rows.append(
                {
                    "params": json.loads(r["params"]),
                    "is": _f(r["full_sharpe"]),
                    "oos": None,
                    "cagr": _f(r["full_cagr"]),
                    "max_dd": _f(r["full_max_dd"]),
                    "trades": int(r["n_trades"]),
                }
            )
        return _sens("sharpe", ["2001-01-01", last], _axes_from(rows), rows, v["chosen"], n)
    if sid in ("open_us_orb", "open_eu_orb"):
        tk = "QQQ" if sid == "open_us_orb" else "^GDAXI"
        first = pd.read_csv(folder / "series.csv", usecols=[0]).iloc[0, 0]
        for _, r in t[t["ticker"] == tk].iterrows():
            rows.append(
                {
                    "params": json.loads(r["params"]),
                    "is": _f(r["sharpe_unit_base"]),
                    "oos": None,
                    "trades": int(r["trades"]),
                }
            )
        return _sens(
            "sharpe",
            [first, "2023-12-31"],
            _axes_from(rows),
            rows,
            v["instruments"][tk]["development"]["chosen"],
            n,
        )
    if sid == "meanrev_index_etf":
        for _, r in t[t["cost_mult"] == 1].iterrows():
            rows.append(
                {
                    "params": {"variant": r["variant"].split("-")[0], "execution": r["execution"]},
                    "is": _f(r["sharpe_no_cash_2008_2026"]),
                    "oos": None,
                    "alpha_t": _f(r["alpha_t"]),
                }
            )
        return _sens(
            "sharpe",
            ["2008-01-01", last],
            _axes_from(rows),
            rows,
            {"variant": "A1", "execution": "close"},
            n,
        )
    if sid == "resid_reversal_sp500":
        for _, r in t[t["cost_bps"] == 5].iterrows():
            rows.append(
                {
                    "params": {
                        "variant": r["variant"],
                        "gap_screen": bool(r["gap_screen"]),
                        "skip": int(r["skip"]),
                    },
                    "is": _f(r["sharpe_2012_2026"]),
                    "oos": None,
                    "cagr": _f(r["cagr"]),
                    "max_dd": _f(r["max_dd"]),
                }
            )
        return _sens(
            "sharpe",
            ["2012-01-01", last],
            _axes_from(rows),
            rows,
            {"variant": "b1", "gap_screen": True, "skip": 0},
            n,
        )
    if sid.startswith("qm_"):
        for _, r in t.iterrows():
            rows.append(
                {
                    "params": json.loads(r["params"]),
                    "is": _f(r["dev_sharpe"]),
                    "oos": None,
                    "cagr": _f(r["dev_cagr"]),
                    "max_dd": _f(r["dev_max_dd"]),
                    "trades": int(r["n_trades"]),
                }
            )
        return _sens("sharpe", ["2001-01-01", "2023-12-31"], _axes_from(rows), rows, v["chosen"], n)
    return None


def build_trades(sid: str, folder: Path, spec: dict):
    orig = folder / "trades_original.csv"  # the author's file; trades.csv becomes the contract's
    if not orig.exists():
        p = folder / "trades.csv"
        if not p.exists():
            return None
        t = pd.read_csv(p)
        if "ticker" not in t.columns:  # already converted and the original is lost
            raise SystemExit(f"{sid}: trades.csv is already in contract format, no original")
        p.rename(orig)
    t = pd.read_csv(orig)
    out = pd.DataFrame(
        {
            "id": range(1, len(t) + 1),
            "symbol": t["ticker"],
            "side": spec["side"],
            "entry_date": t["entry"],
            "exit_date": t["exit"],
            "days": t["days"],
            "r_multiple": t["r_mult"],
            "exit_reason": t["reason"],
            "setup": t["setup"],
        }
    )
    return out


# ------------------------------------------------------------------------ verify
def spy_returns() -> pd.Series:
    from quantdesk import store  # noqa: PLC0415

    c = store.read_daily(["SPY"], start="1999-01-01", fields=("close",))["close"]["SPY"]
    return c.pct_change(fill_method=None)


def verify(sid: str, rec_df: pd.DataFrame, summary: dict, spy: pd.Series | None) -> dict:
    a, b = summary["period"]
    w = rec_df.loc[a:b]
    if summary["metric"] == "information_ratio":
        if spy is None:
            return {
                "id": sid,
                "summary": summary["point"],
                "recomputed": None,
                "match": None,
                "cause": "SPY not available",
            }
        x = w["ret"] - spy.reindex(w.index).fillna(0.0)
        got = _sharpe(x)
    else:
        got = _sharpe(w["ret"])
    ok = abs(got - summary["point"]) <= 0.02
    return {
        "id": sid,
        "summary": summary["point"],
        "recomputed": got,
        "match": ok,
        "n": len(w),
        "period": [a, b],
        "cause": "",
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("--run", default=str(RUN))
    ap.add_argument("--only", nargs="*", default=None)
    ap.add_argument("--rebuild-pullback", action="store_true")
    a = ap.parse_args(argv)
    run = Path(a.run)
    try:
        spy = spy_returns()
    except Exception as exc:  # noqa: BLE001
        print(f"SPY unavailable ({exc}); information-ratio check skipped")
        spy = None
    results = []
    for sid, spec in SPECS.items():
        if a.only and sid not in a.only:
            continue
        folder = run / sid
        if not (folder / "summary.json").exists():
            print(f"skip {sid}: no summary.json")
            continue
        summary = json.loads((folder / "summary.json").read_text())
        meta = json.loads((folder / "meta.json").read_text())
        df = build_returns(sid, folder, spec, summary, meta, a.rebuild_pullback)
        last = df.index[-1].strftime("%Y-%m-%d")
        series_idx = pd.DatetimeIndex(
            pd.read_csv(folder / "series.csv", usecols=[0], parse_dates=[0]).iloc[:, 0]
        )
        new_summary = {**summary}
        new_summary.setdefault("stage", "research")
        new_summary.setdefault("universe", spec["universe"])
        new_meta = {**meta}
        new_meta.setdefault("returns_source", spec["src"])
        if spec.get("trades_scope") and (
            (folder / "trades.csv").exists() or (folder / "trades_original.csv").exists()
        ):
            new_meta.setdefault("trades_scope", spec["trades_scope"])
        new_meta.setdefault(
            "normalised",
            "contract files written by scripts/normalize_snapshots.py "
            "from the files next to them; originals are kept",
        )
        report.write_record(
            folder,
            new_summary,
            df,
            new_meta,
            trades=build_trades(sid, folder, spec),
            sensitivity=build_sensitivity(sid, folder, summary, last),
            folds=build_folds(sid, folder, spec, series_idx),
            costs=build_costs(df, spec, summary["period"]),
        )
        results.append(verify(sid, df, summary, spy))
    print(f"{'strategy':24s} {'summary':>9s} {'recomputed':>11s} match")
    for r in results:
        rc = "n/a" if r["recomputed"] is None else f"{r['recomputed']:.4f}"
        print(f"{r['id']:24s} {r['summary']:9.4f} {rc:>11s} {r['match']} {r['cause']}")
    return 0 if all(r["match"] for r in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
