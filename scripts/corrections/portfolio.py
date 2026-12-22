#!/usr/bin/env python3
"""Corrected records of the two strategy books: ``portfolio_core`` and ``portfolio_multi``.

    .venv/bin/python scripts/corrections/portfolio.py              # both records
    .venv/bin/python scripts/corrections/portfolio.py --dry DIR    # write to DIR, register nothing

Same parts, same three weighting schemes, same windows and rebalancing cost as
``config/research/portfolio.yaml`` (imported through ``scripts/research_portfolio.py``). Changed:

- the parts are the corrected records of 22 Dec 2026 (``evidence.load_path``: walk-forward, trade a
  day after the signal, corrected prices), each including interest on its own idle cash;
- month-end weights are decided on returns through the day BEFORE the rebalance day;
- a part that held no position for a whole year gets no weight;
- the book is accounted for by looking through to the parts, so interest is paid once;
- the Sharpe ratio is measured in excess of the T-bill.

Run the parts' correction scripts first: this one reads their cached paths.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
for p in (ROOT, ROOT / "scripts"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import research_portfolio as RP  # noqa: E402

from quantdesk import evidence as ev  # noqa: E402
from quantdesk import portfolio as pf  # noqa: E402
from quantdesk import validation as va  # noqa: E402

# key in portfolio.yaml -> record id
PARTS = {"mom_ndx": "mom_rot_ndx100", "mom_sp": "mom_rot_sp500", "etf_rev": "meanrev_etf_opt",
         "dax_orb": "orb_dax_futures", "pairs": "pairs_coint"}
BOOKS = {"portfolio_core": "P3", "portfolio_multi": "P2"}
N_TRIALS = 554                      # as on 14 Dec: 3 schemes plus the parts' own counters
HOLDOUT_START, DEV_END = RP.HOLDOUT_START, RP.DEV_END
WINDOW, MIN_OBS = 252, 126
COST_BP = float(RP.CFG["rules"]["rebalance_cost_bp_per_unit"])
# parts that already earned interest on idle cash in their old records
OLD_INTEREST = ("mom_ndx", "mom_sp")
OLD_RUNS = {"14dec": "local-2026-12-14", "21dec": "local-2026-12-21-lag1"}


# ------------------------------------------------------------------------------------ parts
def on_sessions(path: ev.BookPath, oos: pd.Series,
                sessions: pd.DatetimeIndex) -> tuple[ev.BookPath, pd.Series]:
    """A part's path on NYSE sessions. P&L of days without an NYSE session (DAX) is compounded
    into the next session, its cost added; a session on which the part has no row is flat."""
    sessions = pd.DatetimeIndex(sessions)
    i = sessions.searchsorted(path.index)
    ok = i < len(sessions)
    key = sessions[i[ok]]

    def grouped(s):
        return s[ok].groupby(key)

    gross = (1 + path.gross[ok]).groupby(key).prod() - 1
    single = path.gross[ok].groupby(key).size() == 1      # keep single days bit-identical
    gross[single] = path.gross[ok].groupby(key).first()[single]
    idx = sessions[(sessions >= key[0]) & (sessions <= key[-1])]

    def full(s):
        return s.reindex(idx).fillna(0.0)

    names = None
    if path.reveals is not None:
        names = grouped(path.reveals).agg(lambda x: x.iloc[0] if x.nunique() == 1 else "")
        names = names.reindex(idx).fillna("")
    out = ev.BookPath(full(gross), full(grouped(path.cost).sum()), full(grouped(path.long).max()),
                      full(grouped(path.exposure).max()), full(grouped(path.n_pos).max()), names)
    flags = grouped(oos).max().reindex(idx).fillna(1).astype(int)
    return out, flags


def load_parts() -> tuple[dict, dict, dict]:
    parts, oos, notes = {}, {}, {}
    cal = ev.nyse_days()
    for k, sid in PARTS.items():
        path, flag, _ = ev.load_path(sid)
        parts[k], oos[k] = on_sessions(path, flag, cal)
        direct = ev.to_nyse(path.ret())
        gap = (parts[k].ret() - direct.reindex(parts[k].index)).abs()
        notes[sid] = {
            "first_day": str(path.index[0].date()), "last_day": str(path.index[-1].date()),
            "days_without_nyse_session": int((~path.index.isin(cal)).sum()),
            "sessions_without_a_row": int(len(parts[k].index.difference(path.index))),
            "max_gap_to_compounded_returns": float(gap.iloc[1:].max()),
        }
    return parts, oos, notes


# ------------------------------------------------------------------------------------- book
def part_matrix(parts: dict, oos: dict, what) -> pd.DataFrame:
    """Union-calendar matrix of ``what(part)``; NaN before a part's first out-of-sample day."""
    return pf.component_matrix({k: what(p) for k, p in parts.items()}, oos)


def month_targets(R: pd.DataFrame, expo: pd.DataFrame, scheme: str, members=None,
                  lag: int = 1) -> tuple[pd.DataFrame, int]:
    """Month-end target weights decided on returns through ``lag`` sessions before the decision
    date. A part without any position in the whole trailing window gets no weight. Returns the
    targets and the number of (date, part) pairs dropped for that reason."""
    name, cols = RP.SCHEMES[scheme] if scheme in RP.SCHEMES else (scheme, members)
    T = pf.target_weights(R.shift(lag), name, cols, WINDOW, MIN_OBS)
    traded = expo.rolling(WINDOW, min_periods=1).max().shift(lag)
    idle = (traded.reindex(T.index) <= 0) & (T > 0)
    T = T.where(~idle, 0.0)
    total = T.sum(axis=1)
    return T.div(total.where(total > 0), axis=0).fillna(0.0), int(idle.to_numpy().sum())


def look_through_names(W: pd.DataFrame, E: pd.DataFrame, parts: dict) -> pd.Series:
    """Per day the instrument behind at least 90% of the book's exposure, else ''."""
    held = W * E
    total = held.sum(axis=1)
    names = pd.DataFrame({k: parts[k].reveals.reindex(W.index).fillna("")
                          if parts[k].reveals is not None else "" for k in W.columns},
                         index=W.index)
    out = pd.Series("", index=W.index)
    for n in sorted({x for x in pd.unique(names.to_numpy().ravel()) if x}):
        share = held.where(names == n, 0.0).sum(axis=1)
        out[(total > 1e-9) & (share >= ev.DOMINANT * total)] = n
    return out


def build_book(parts: dict, oos: dict, scheme: str, *, lag: int = 1,
               cost_bp: float = COST_BP) -> dict:
    """The book of ``scheme``: ``path`` (a BookPath from its first active day), weights held
    during each day, turnover, and the number of idle parts dropped."""
    R = part_matrix(parts, oos, lambda p: p.ret())
    E = part_matrix(parts, oos, lambda p: p.exposure)
    T, dropped = month_targets(R, E, scheme, lag=lag)
    bk = pf.run_book(R, T, cost_bp)
    W, turnover = bk["weights"], bk["turnover"]

    def through(what):
        M = part_matrix(parts, oos, what).fillna(0.0)
        return (W * M).sum(axis=1)

    start = bk["active"][bk["active"]].index[0]
    path = ev.BookPath(
        through(lambda p: p.gross), through(lambda p: p.cost) + turnover * cost_bp / 1e4,
        through(lambda p: p.long), through(lambda p: p.exposure), through(lambda p: p.n_pos),
        look_through_names(W, E.fillna(0.0), parts)).loc(start)
    # interest is paid once on the book: the same as the weighted parts less rebalancing cost
    want = (W * R.fillna(0.0)).sum(axis=1) - turnover * cost_bp / 1e4
    gap = float((path.ret() - want.loc[start:]).abs().max())
    if gap > 1e-9:
        raise AssertionError(f"{scheme}: book differs from the weighted parts by {gap:.1e}")
    return {"path": path, "weights": W.loc[start:], "turnover": turnover.loc[start:],
            "returns": R, "identity_gap": gap, "idle_dropped": dropped}


def three_part_start(multi_weights: pd.DataFrame) -> pd.Timestamp:
    """First day with at least three parts in the all-parts book (the 14 Dec window rule)."""
    n = (multi_weights > 0).sum(axis=1)
    return n[n >= 3].index[0]


# ------------------------------------------------------------------------------- old figures
def old_rows(run: str, key: str) -> pd.DataFrame:
    """A part's returns as the old record of ``run`` published them."""
    rel = RP.CFG["components"][key]["record"]
    folder = ROOT / rel
    if run == "21dec":
        alt = ROOT / "history" / "snapshots" / OLD_RUNS["21dec"] / PARTS[key]
        folder = alt if (alt / "returns.csv").exists() else folder
    return pd.read_csv(folder / "returns.csv", parse_dates=["date"]).set_index("date")


def raw_stats(ret: pd.Series, active: pd.Series, a_start) -> dict:
    out = {}
    for name, a, b in (("sharpe", a_start, DEV_END), ("holdout_sharpe", HOLDOUT_START, None)):
        x = RP.sl(ret, a, b)[RP.sl(active, a, b)]
        out[name] = va.annual_sharpe(x)
        out["excess_" + name] = va.annual_sharpe(x - ev.tbill(x.index))
    return out


def old_book(R: pd.DataFrame, schemes=("P2", "P3")) -> dict:
    """The 14 Dec book code: same-day weights, raw Sharpe."""
    books = {}
    for s in schemes:
        name, cols = RP.SCHEMES[s]
        books[s] = pf.run_book(R, pf.target_weights(R, name, cols), COST_BP)
    a_start = three_part_start(books["P2"]["weights"])
    return {s: {**raw_stats(b["ret"], b["active"], a_start), "start": str(a_start.date())}
            for s, b in books.items()}


def reproduce() -> dict:
    """The published 14 Dec and 21 Dec figures from the old records' own return files."""
    out = {}
    d14 = {k: old_rows("14dec", k) for k in PARTS}
    R = pf.component_matrix({k: d["ret"] for k, d in d14.items()},
                            {k: d["oos"] for k, d in d14.items()})
    out["14dec"] = old_book(R)
    d21 = {k: old_rows("21dec", k) for k in ("mom_ndx", "mom_sp", "etf_rev")}
    R = pf.component_matrix({k: d["ret"] for k, d in d21.items()},
                            {k: d14[k]["oos"] for k in d21})
    name, cols = RP.SCHEMES["P3"]
    b = pf.run_book(R, pf.target_weights(R, name, cols), COST_BP)
    a_start = pd.Timestamp(out["14dec"]["P3"]["start"])
    out["21dec"] = {"P3": raw_stats(b["ret"], b["active"], a_start)}
    for sid, scheme in BOOKS.items():
        for run, run_id in OLD_RUNS.items():
            f = ROOT / "history" / "snapshots" / run_id / sid / "summary.json"
            if not f.exists():
                continue
            s = json.loads(f.read_text())
            got = out[run][scheme]
            for label, pub, mine in (("headline", s["point"], got["sharpe"]),
                                     ("holdout", s["holdout"]["point"], got["holdout_sharpe"])):
                if abs(pub - mine) > 0.01:
                    raise AssertionError(f"{sid} {run} {label}: published {pub:.4f}, "
                                         f"rebuilt {mine:.4f}")
            out[run][scheme]["published"] = {"sharpe": s["point"],
                                             "holdout_sharpe": s["holdout"]["point"]}
    return out


def step_table(parts: dict, oos: dict, old: dict, scheme: str) -> list[dict]:
    """One change at a time from the published figure to the corrected one."""
    interest = part_matrix(parts, oos, lambda p: p.ret())
    before = part_matrix(parts, oos, lambda p: p.gross - p.cost)
    mixed = pd.DataFrame({k: interest[k] if k in OLD_INTEREST else before[k] for k in parts})
    E = part_matrix(parts, oos, lambda p: p.exposure)

    def run(R, lag):
        books = {}
        for s in ("P2", scheme):
            T, _ = month_targets(R, E, s, lag=lag)
            books[s] = pf.run_book(R, T, COST_BP)
        a = three_part_start(books["P2"]["weights"])
        b = books[scheme]
        return {**raw_stats(b["ret"], b["active"], a), "start": str(a.date())}

    steps = [{"step": "published 14 Dec (raw Sharpe)", **old["14dec"][scheme]["published"]}]
    if "21dec" in old and scheme in old["21dec"]:
        steps.append({"step": "published 21 Dec, frozen parts one day later (raw Sharpe)",
                      **old["21dec"][scheme]["published"]})
    steps += [
        {"step": "corrected parts, old book rules (same-day weights, old cash)", **run(mixed, 0)},
        {"step": "weights from returns through the day before", **run(mixed, 1)},
        {"step": "interest on all idle cash (final path)", **run(interest, 1)},
    ]
    return steps


def one_part_swapped(parts: dict, oos: dict, a_start) -> list[dict]:
    """The core book with its momentum or reversal part replaced by the version the audit
    rebuilt it from (momentum: 14 Dec walk-forward to 2021 and the 21 Dec frozen run after;
    reversal: the 21 Dec frozen run). Idle cash is paid in every case; excess Sharpe."""
    keys = RP.SCHEMES["P3"][1]
    d14 = {k: old_rows("14dec", k) for k in keys}
    d21 = {k: old_rows("21dec", k) for k in keys}
    before = HOLDOUT_START - pd.Timedelta(days=1)
    audit = {k: pd.concat([d14[k]["ret"].loc[:before], d21[k]["ret"].loc[HOLDOUT_START:]])
             for k in ("mom_ndx", "mom_sp")}
    rev = d21["etf_rev"]
    audit["etf_rev"] = rev["ret"] + (1 - rev["exposure"].clip(0, 1)) * ev.tbill(rev.index)
    new = {k: parts[k].ret() for k in keys}
    rows = []
    for mom in ("audit", "corrected"):
        for reversal in ("audit", "corrected"):
            rets = {k: (audit if (reversal if k == "etf_rev" else mom) == "audit" else new)[k]
                    for k in keys}
            R = pf.component_matrix(rets, {k: d14[k]["oos"] for k in keys})
            T, _ = month_targets(R, R.abs(), "P3")
            bk = pf.run_book(R, T, COST_BP)
            st = raw_stats(bk["ret"], bk["active"], a_start)
            rows.append({"momentum_part": mom, "reversal_part": reversal,
                         "sharpe": st["excess_sharpe"],
                         "holdout_sharpe": st["excess_holdout_sharpe"]})
    return rows


# --------------------------------------------------------------------------------- analysis
def excess(path: ev.BookPath, a=None, b=None) -> pd.Series:
    r = path.ret()
    x = r - ev.tbill(r.index)
    return RP.sl(x, a, b)


def description(books: dict, parts: dict, oos: dict, a_start) -> dict:
    """Weights, correlation and share of risk on the headline window (for the reader)."""
    R = part_matrix(parts, oos, lambda p: p.ret())
    rf = ev.tbill(R.index)
    X = R.sub(rf, axis=0)
    out = {"correlation_excess_returns": RP.sl(X, a_start, DEV_END).corr(min_periods=WINDOW)
           .rename(index=PARTS, columns=PARTS).round(3).to_dict()}
    for s, b in books.items():
        W = RP.sl(b["weights"], a_start, DEV_END)
        rets = RP.sl(b["returns"], a_start, DEV_END)
        rc = pf.risk_contributions(W, rets, (W * rets.fillna(0)).sum(axis=1))
        out[s] = {
            "avg_weight": W.mean().rename(PARTS).round(4).to_dict(),
            "risk_share": rc.rename(PARTS).round(4).to_dict(),
            "avg_weight_holdout": RP.sl(b["weights"], HOLDOUT_START).mean().rename(PARTS)
            .round(4).to_dict(),
        }
    return out


def part_sharpes(parts: dict, oos: dict, a_start) -> dict:
    R = part_matrix(parts, oos, lambda p: p.ret())
    out = {}
    for k in R.columns:
        x = RP.sl(R[k], a_start, DEV_END).dropna()
        out[k] = va.annual_sharpe(x - ev.tbill(x.index))
    return out


# ------------------------------------------------------------------------------------ texts
def texts(sid: str, old: dict, facts: dict) -> dict:
    core = sid == "portfolio_core"
    pub = old["14dec" if not core else "21dec"][BOOKS[sid]]["published"]["sharpe"]
    if core:
        name = "Core book: momentum and ETF reversal (inverse volatility)"
        universe = ("Nasdaq-100 and S&P 500 momentum rotation and index ETF reversal (their "
                    "corrected records), monthly inverse-volatility weights")
        correction = (f"The 21 Dec figure ({pub:.2f}) used parts with settings chosen on the test "
                      "years and no interest on idle cash. Parts are now walk-forward and the "
                      "Sharpe is over T-bills.")
        caveats = [
            "The parts were picked after their results were seen, so the combination is too "
            "optimistic.",
            "Two of the three parts are momentum books that move together (correlation "
            f"{facts['mom_corr']:.2f}).",
            "The reversal part here trades the day after the signal. The paper account trades it "
            "shortly before the close of the same day, which cannot be tested before 2016.",
            f"The reversal part gets about {facts['rev_weight']:.0%} of the money but holds a "
            f"position on only {facts['rev_invested']:.0%} of days.",
        ]
    else:
        name = "Strategy book: momentum, reversal, DAX and pairs (inverse volatility)"
        universe = ("Five corrected records combined: Nasdaq-100 and S&P 500 momentum rotation, "
                    "index ETF reversal, DAX opening range (futures costs), cointegration pairs; "
                    "monthly inverse-volatility weights")
        correction = (f"The old figure ({pub:.2f}) filled at the closing price that gave the "
                      "signal and ignored interest on idle cash. Parts now trade a day later and "
                      "the Sharpe is over T-bills.")
        caveats = [
            "The parts were picked after their results were seen, so the combination is too "
            "optimistic.",
            f"The pairs part gets about {facts['pairs_weight']:.0%} of the money and barely "
            "moves, so the book is mostly interest on idle cash plus very little.",
            "The DAX part uses a broker quote at assumed futures costs, and the paper broker used "
            "here does not offer the DAX.",
            "The pairs part assumes shares can always be borrowed for free.",
        ]
    caveats += [
        f"The count of {N_TRIALS} trials adds up the parts' own counters, some of which are "
        "shared; rejected ideas outside these parts are not counted.",
        "The years from 2022 had already been read before, for the parts and for the book.",
    ]
    return {
        "name": name, "universe": universe, "correction": correction, "caveats": caveats,
        "known_biases": [
            "Delisted shares are missing from the price data of the momentum parts"
            + ("." if core else " and the pairs part."),
            "Which parts and which weighting form the book was chosen with their results known.",
        ],
    }


# -------------------------------------------------------------------------------------- run
def git_sha() -> str | None:
    try:
        return subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT,
                              capture_output=True, text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return None


def main(argv=None) -> dict:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--dry", type=Path, help="write into this folder and register nothing")
    ap.add_argument("--report", type=Path, help="write all results to this JSON file")
    args = ap.parse_args(argv)

    old = reproduce()
    parts, oos, notes = load_parts()
    books = {s: build_book(parts, oos, s) for s in ("P1", "P2", "P3")}
    a_start = three_part_start(books["P2"]["weights"])

    def scheme_sharpe(s):
        return va.annual_sharpe(excess(books[s]["path"], a_start, DEV_END))

    sh = part_sharpes(parts, oos, a_start)
    trials = [{"params": {"scheme": s, "weights": RP.SCHEMES[s][0],
                          "parts": RP.SCHEMES[s][1] or "all"}, "sharpe": scheme_sharpe(s)}
              for s in ("P1", "P2", "P3")]
    trials += [{"params": {"part": PARTS[k]}, "sharpe": v} for k, v in sh.items()]

    desc = description(books, parts, oos, a_start)
    R = books["P2"]["returns"]
    rev = parts["etf_rev"].exposure
    facts = {
        "mom_corr": float(desc["correlation_excess_returns"]["mom_rot_ndx100"]["mom_rot_sp500"]),
        "rev_weight": desc["P3"]["avg_weight"]["meanrev_etf_opt"],
        "rev_invested": float((RP.sl(rev, a_start, DEV_END) > 1e-9).mean()),
        "pairs_weight": desc["P2"]["avg_weight"]["pairs_coint"],
    }

    swapped = one_part_swapped(parts, oos, a_start)
    results = {}
    for sid, scheme in BOOKS.items():
        bk = books[scheme]
        path = bk["path"]
        ix = path.index
        flags = pd.Series((ix >= a_start).astype(int), index=ix)
        hold = pd.Series((ix >= HOLDOUT_START).astype(int), index=ix)
        t = texts(sid, old, facts)
        spec = ev.Spec(
            id=sid, name=t["name"], family="portfolio", universe=t["universe"], metric="sharpe",
            hide_costs=("The daily cost columns are left out: the DAX part pays a fixed number of "
                        "index points, so they could give away entry prices.")
            if sid == "portfolio_multi" else None,
            benchmark="SPY", selection="walk_forward",
            out_of_sample="Each part re-chose its settings every year from earlier years only. "
                          "Which parts and which weighting make the book was decided after their "
                          "results were seen.",
            execution="Weights are set on the last trading day of each month from returns up to "
                      "the day before and traded at that close; each part trades as in its own "
                      "record.",
            n_trials=N_TRIALS, correction=t["correction"],
            command="python scripts/corrections/portfolio.py", caveats=t["caveats"],
            known_biases=t["known_biases"],
            data_source="Corrected component records of 22 Dec 2026; SPY and T-bill rate (FRED "
                        "DTB3) from the local store",
            holdout_reads=3)
        rows = []
        for s in ("P1", "P2", "P3"):
            p = books[s]["path"]
            h = ev.block(p.loc(a_start, DEV_END), "sharpe", ev.benchmark("SPY"), "SPY")
            o = ev.block(p.loc(HOLDOUT_START), "sharpe", ev.benchmark("SPY"), "SPY")
            rows.append({"params": {"scheme": s}, "is": va.annual_sharpe(excess(p, None, DEV_END)),
                         "oos": h["point"], "cagr": h["cagr"], "vol": h["vol_ann"],
                         "max_dd": h["max_drawdown"], "holdout_sharpe": o["point"]})
        sens = {"metric": "sharpe", "period": [str(a_start.date()), str(DEV_END.date())],
                "axes": {"scheme": ["P1", "P2", "P3"]}, "rows": rows,
                "chosen": {"scheme": scheme}, "n_trials_total": N_TRIALS,
                "note": "Sharpe in excess of T-bills. oos = headline window (three or more parts, "
                        "to 2021); is = every day the scheme holds something up to 2021. P1 equal "
                        "weight, P2 inverse volatility of all parts, P3 inverse volatility of the "
                        "two momentum books and the reversal."}
        steps = step_table(parts, oos, old, scheme)
        compare = {
            "steps": steps,
            "old_reproduction": {run: v[scheme] for run, v in old.items() if scheme in v},
            "parts_sharpe_headline_window": {PARTS[k]: v for k, v in sh.items()},
            "weights_and_risk": {"correlation_excess_returns": desc["correlation_excess_returns"],
                                 **desc[scheme]},
            "not_built": "A version with the reversal decided at 15:40 is not possible before "
                         "2016 (no minute data), so it was not built.",
        }
        if sid == "portfolio_core":
            compare["one_part_swapped"] = swapped
        meta = {
            "git_sha": git_sha(), "design": "config/research/portfolio.yaml",
            "parts": {PARTS[k]: notes[PARTS[k]] for k in
                      (RP.SCHEMES[scheme][1] or list(PARTS))},
            "windows": {"headline": [str(a_start.date()), str(DEV_END.date())],
                        "holdout_from": str(HOLDOUT_START.date())},
            "costs": "Each part's own trading cost plus 5 bp per unit of weight moved between "
                     "parts; double cost doubles both.",
            "look_through": "gross, cost, long, exposure and n_pos are the weighted sums of the "
                            "parts, so interest on idle cash is paid once.",
            "idle_parts_dropped": bk["idle_dropped"],
        }
        log = args.dry is None
        summary = ev.write(spec, path, oos=flags, holdout=hold, trials=trials, sensitivity=sens,
                           meta=meta, compare=compare, out=args.dry, log=log)
        if log:
            extra = [{"candidate": sid, "params": {"step": x["step"]}, "period": "dev",
                      "result_sharpe": x["sharpe"], "note": "[raw sharpe] step table"}
                     for x in steps if not x["step"].startswith("published")]
            extra += [{"candidate": sid, "params": {"step": x["step"]},
                       "period": "holdout (read before)", "result_sharpe": x["holdout_sharpe"],
                       "note": "[raw sharpe] step table"}
                      for x in steps if not x["step"].startswith("published")]
            if sid == "portfolio_core":
                extra += [{"candidate": sid,
                           "params": {k: x[k] for k in ("momentum_part", "reversal_part")},
                           "period": p, "result_sharpe": x[col],
                           "note": "[excess sharpe] comparison with the audit, not a headline"}
                          for x in swapped
                          for p, col in (("dev", "sharpe"),
                                         ("holdout (read before)", "holdout_sharpe"))]
            ev.register(extra)
        results[sid] = {
            "summary": summary, "steps": steps, "identity_gap": bk["identity_gap"],
            "idle_dropped": bk["idle_dropped"], "weights": compare["weights_and_risk"],
            "swapped": compare.get("one_part_swapped"),
            "disclosure": ev.disclosure(path), "a_start": str(a_start.date()),
            "rows": len(ix), "max_long": float(path.long.max()),
            "avg_turnover_per_year": float(bk["turnover"].mean() * 252),
        }
        h = summary["holdout"]
        print(f"== {sid}: Sharpe {summary['point']:.3f} [{summary['lo']:.2f}, "
              f"{summary['hi']:.2f}], double cost {summary['double_cost']:.3f}, holdout "
              f"{h['point']:.3f}, DSR {summary['deflated_sharpe']:.3f}, {summary['verdict']}",
              flush=True)
    results["parts"] = notes
    results["part_sharpes"] = {PARTS[k]: v for k, v in sh.items()}
    results["trials"] = trials
    results["first_day_of_weights"] = {
        PARTS[k]: str(v.index[v.to_numpy() > 0][0].date()) if (v > 0).any() else None
        for k, v in books["P2"]["weights"].items()}
    results["union_days"] = [str(R.index[0].date()), str(R.index[-1].date())]
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(json.dumps(va.json_safe(results), indent=1, allow_nan=False,
                                          default=str))
    return results


if __name__ == "__main__":
    main()
