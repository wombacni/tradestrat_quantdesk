"""VIX research per docs/research/vix-plan.md (pre-registered, amended 21 Dec: lag 1 for all inputs).

    python scripts/research_vix.py o1 dev      # walk-forward on development data only (<= 2021-12-31),
                                               # freezes the choice in config/research/vix_frozen.json
    python scripts/research_vix.py o1 final    # reads the holdout once with the frozen choice, writes
                                               # records and docs/research/vix-data/o1.json
    python scripts/research_vix.py report      # docs/research/vix-results.md from vix-data/*.json

Rules: o1 o2 o3 (overlays on six targets) and s1 s2 s3 (standalone SPY/cash). Parameters, grids and
criteria are in ``config/research/vix.yaml``. ``--base-dir`` is the folder with the six base
``<id>/returns.csv`` files (default: the 14 Dec records; pass the lag-1 versions when they exist).

Overlay return = m * ret + (1 - m) * cash return (BIL, SHY before BIL) less 5 bp per side on |change
in m| (10 bp at 2x); exact for long-only fully invested books up to costs. Variants (2x cost, lag 0,
lag 2, zero cash) reuse the headline fold choices and the frozen parameters.
"""

from __future__ import annotations

import argparse
import itertools
import json
import logging
import subprocess
import sys
import warnings
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

warnings.filterwarnings("ignore", message="Sorting by default")
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from quantdesk import validation as va  # noqa: E402
from quantdesk import vix_signals as vs  # noqa: E402
from quantdesk.report import write_record  # noqa: E402

log = logging.getLogger("research_vix")
CFG = yaml.safe_load((ROOT / "config" / "research" / "vix.yaml").read_text())
FROZEN = ROOT / "config" / "research" / "vix_frozen.json"
DATA_DIR = ROOT / "docs" / "research" / "vix-data"
RUN = CFG["run"]
RUN_DATE = RUN.removeprefix("local-")
DEV_END = pd.Timestamp(CFG["dev_end"])
HOLD_START = pd.Timestamp(CFG["holdout_start"])
N_POOLED = CFG["pooled_trials"]["overlays"] + CFG["pooled_trials"]["standalone"]
OV_COST = CFG["costs"]["overlay_bps_per_side"]
SA_COST = CFG["costs"]["spy_bps_per_side"] + CFG["costs"]["cash_bps_per_side"]
NAMES = {"o1": "term structure", "o2": "VIX percentile", "o3": "volatility targeting"}


# ------------------------------------------------------------------------------ helpers
def grid_combos(grid: dict) -> list[dict]:
    keys = list(grid)
    return [dict(zip(keys, v, strict=True)) for v in itertools.product(*(grid[k] for k in keys))]


def git_sha() -> str:
    try:
        return subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=True,
        ).stdout.strip()
    except Exception:
        return "unknown"


def sharpe(r: pd.Series) -> float:
    return va.annual_sharpe(r)


def load_base(base_dir: Path, ids: list[str], end: pd.Timestamp | None) -> dict[str, pd.DataFrame]:
    out = {}
    for sid in ids:
        d = pd.read_csv(base_dir / sid / "returns.csv", index_col="date", parse_dates=["date"])
        if end is not None:
            d = d.loc[:end]
        if "exposure" not in d:
            d["exposure"] = 1.0
        out[sid] = d
    return out


def window_bounds(index: pd.DatetimeIndex, first_year: int, dev_end: pd.Timestamp, embargo: int):
    """Calendar-year test folds as date bounds [start, end_excl) plus training end (inclusive)."""
    out = []
    for f in vs.calendar_folds(index, first_year, str(dev_end.date()), embargo):
        y = f["year"]
        out.append(
            {
                "year": y,
                "start": pd.Timestamp(f"{y}-01-01"),
                "end": pd.Timestamp(f"{y + 1}-01-01"),
                "train_end": index[f["train_hi"] - 1],
            }
        )
    return out


def choose(
    matrix: pd.DataFrame, combos: list[dict], grid: dict, upto: pd.Timestamp
) -> tuple[int, float]:
    """Plateau choice on the rows up to ``upto`` (inclusive): index of the combination and its
    training Sharpe."""
    x = matrix.loc[:upto]
    sh = va._col_sharpes(x.to_numpy(dtype=float), vs.TRADING_DAYS)
    i, _ = va.select(sh, combos, "plateau", grid, "mean")
    return i, float(sh[i])


def cmp_stats(over: pd.Series, base: pd.Series, n_boot: int, block: float) -> dict:
    """Overlay against the unchanged strategy over the same days."""
    d = pd.concat([over, base], axis=1).dropna()
    o, b = d.iloc[:, 0], d.iloc[:, 1]
    if len(d) < 30:
        return {"n": len(d)}
    ci = vs.paired_sharpe_ci(o, b, n_boot, block, seed=CFG["seed"])
    dd_o, dd_b = vs.max_drawdown(o), vs.max_drawdown(b)
    return {
        "n": len(d),
        "start": str(d.index[0].date()),
        "end": str(d.index[-1].date()),
        "sharpe_base": sharpe(b),
        "sharpe_over": sharpe(o),
        "sharpe_diff": ci["diff"],
        "diff_lo": ci["lo"],
        "diff_hi": ci["hi"],
        "dd_base": dd_b,
        "dd_over": dd_o,
        "dd_rel_reduction": (abs(dd_b) - abs(dd_o)) / abs(dd_b) if dd_b < 0 else 0.0,
        "dd_improved": bool(abs(dd_o) < abs(dd_b)),
        "cagr_base": vs.cagr(b),
        "cagr_over": vs.cagr(o),
        "cagr_cost": vs.cagr(b) - vs.cagr(o),
        "avg_exposure": None,
    }


def days_of(sets: dict, sids: list[str]) -> pd.DatetimeIndex:
    """Days that are true in every strategy's mask."""
    idx = None
    for s in sids:
        i = sets[s][sets[s]].index
        idx = i if idx is None else idx.intersection(i)
    return idx


def window_dd(r: pd.Series, lo: str, hi: str) -> float | None:
    x = r.loc[lo:hi].dropna()
    return vs.max_drawdown(x) if len(x) >= 5 else None


def verify_frozen(rule: str, stage: str, entry: dict | None, digest: dict) -> None:
    """In the final stage the dev part is recomputed on the full data (causal, so identical) and must
    reproduce what was frozen."""
    if stage != "final":
        return
    if entry is None:
        raise SystemExit(f"no frozen entry for {rule}: run '{rule} dev' first")
    for k, v in digest.items():
        if not np.isclose(entry["digest"][k], v, atol=1e-9):
            raise SystemExit(
                f"{rule}: dev result changed since freezing ({k}: {entry['digest'][k]} vs {v})"
            )


def load_frozen() -> dict:
    return json.loads(FROZEN.read_text()) if FROZEN.exists() else {}


def save_frozen(rule: str, entry: dict) -> None:
    d = load_frozen()
    d[rule] = entry
    FROZEN.write_text(json.dumps(d, indent=1, default=str) + "\n")


# ------------------------------------------------------------------------------- overlays
def run_overlay(rule: str, stage: str, base_dir: Path) -> dict:
    oc = CFG["overlays"][rule]
    grid, combos = oc["grid"], grid_combos(oc["grid"])
    keys = [va.combo_key(c) for c in combos]
    end = DEV_END if stage == "dev" else None
    panel, cash = vs.load_panel(end=end)
    ids = CFG["targets"]
    base = load_base(base_dir, ids, end)
    pool_ids = CFG["pool"]
    embargo = CFG["embargo_days"]

    def m_held(c: dict, lag: int, sid: str) -> pd.Series:
        b = base[sid]
        if rule == "o3":
            w = vs.decided(rule, None, c, lag, ret=b["ret"], cfg=oc)
            return vs.held(w)
        h = vs.held(vs.decided(rule, panel, c, lag, cfg=oc))
        return h.reindex(b.index, method="ffill").fillna(1.0)

    cache: dict = {}

    def mp(lag: int) -> dict:
        if lag not in cache:
            cache[lag] = {
                k: {sid: m_held(c, lag, sid) for sid in ids}
                for k, c in zip(keys, combos, strict=True)
            }
        return cache[lag]

    def cash_for(sid: str, idx, zero: bool = False) -> pd.Series:
        return cash.reindex(idx).fillna(0.0) * (0.0 if zero else 1.0)

    def overlay(sid: str, m: pd.Series, mult: float = 1.0, zero: bool = False) -> pd.DataFrame:
        b = base[sid]["ret"].reindex(m.index)
        return vs.path_returns(b, cash_for(sid, m.index, zero), m, OV_COST, mult)

    # pooled selection matrix (headline: lag 1, 1x cost, equal weight of the pool)
    m1 = mp(CFG["lag"])
    pooled = pd.DataFrame(
        {
            k: pd.concat([overlay(s, m1[k][s])["ret"] for s in pool_ids], axis=1).mean(axis=1)
            for k in keys
        }
    ).sort_index()

    def pick(first_year: int, supplement: bool = False):
        folds = window_bounds(pooled.index, first_year, DEV_END, embargo)
        ch = []
        for f in folds:
            i, tr = choose(pooled, combos, grid, f["train_end"])
            ch.append({**f, "i": i, "params": combos[i], "train_sharpe": tr})
        fi, ftr = choose(pooled, combos, grid, DEV_END)
        return ch, fi, ftr

    chosen, fi, ftr = pick(oc["first_test_year"])
    frozen_params = combos[fi]
    share = float(np.mean([f["i"] == fi for f in chosen]))

    def stitched(sid: str, lag: int, ch: list, fi_: int, with_holdout: bool) -> pd.Series:
        m = mp(lag)
        parts = [m[keys[f["i"]]][sid].loc[f["start"] : f["end"] - pd.Timedelta(days=1)] for f in ch]
        if with_holdout:
            parts.append(m[keys[fi_]][sid].loc[HOLD_START:])
        return pd.concat(parts)

    def masks(sid: str, first_year: int):
        b = base[sid]
        dev = (
            (b["oos"] == 1)
            & (b["holdout"] == 0)
            & (b.index >= pd.Timestamp(f"{first_year}-01-01"))
            & (b.index <= DEV_END)
        )
        return dev, b["holdout"] == 1

    # ---- development digest (frozen / verified)
    dev_paths = {s: overlay(s, stitched(s, CFG["lag"], chosen, fi, False)) for s in ids}
    dev_days = {s: masks(s, oc["first_test_year"])[0] for s in ids}
    pool_dev = (
        pd.concat([dev_paths[s]["ret"] for s in pool_ids], axis=1)
        .reindex(days_of(dev_days, pool_ids))
        .mean(axis=1)
    )
    digest = {
        "pool_dev_sharpe": sharpe(pool_dev),
        "frozen_i": float(fi),
        "n_folds": float(len(chosen)),
    }
    entry = load_frozen().get(rule)
    verify_frozen(rule, stage, entry, digest)
    if stage == "dev":
        save_frozen(
            rule,
            {
                "params": frozen_params,
                "frozen_index": fi,
                "digest": digest,
                "folds": [{"year": f["year"], "params": f["params"]} for f in chosen],
                "plateau_share": share,
                "frozen_at": datetime.now(UTC).isoformat(),
            },
        )
    elif entry["params"] != frozen_params:
        raise SystemExit("frozen parameters differ from the recomputed development choice")

    nb, blk = CFG["n_boot"], CFG["boot_block"]
    acc = CFG["acceptance"]

    def evaluate(
        lag: int,
        mult: float,
        zero: bool = False,
        ch=chosen,
        with_holdout: bool = True,
        first_year: int = oc["first_test_year"],
        supplement: bool = False,
    ) -> dict:
        res = {s: overlay(s, stitched(s, lag, ch, fi, with_holdout), mult, zero) for s in ids}
        basec = {s: base[s]["ret"] for s in ids}
        out: dict = {"per": {}, "pool": {}, "stress": {}}
        dev_sets, hold_sets = {}, {}
        for s in ids:
            dm, hm = masks(s, first_year)
            dev_sets[s], hold_sets[s] = dm, hm
            out["per"][s] = {
                "dev": cmp_stats(
                    res[s]["ret"][dm.reindex(res[s].index, fill_value=False)], basec[s][dm], nb, blk
                )
            }
            out["per"][s]["dev"]["avg_exposure"] = float(
                res[s]["exposure"][dm.reindex(res[s].index, fill_value=False)].mean()
            )
            if with_holdout:
                hh = hm.reindex(res[s].index, fill_value=False)
                out["per"][s]["hold"] = cmp_stats(res[s]["ret"][hh], basec[s][hm], nb, blk)
        for tag, sets in (("dev", dev_sets), ("hold", hold_sets)):
            if tag == "hold" and not with_holdout:
                continue
            days = days_of(sets, pool_ids)
            o = pd.concat([res[s]["ret"] for s in pool_ids], axis=1).reindex(days).mean(axis=1)
            bb = pd.concat([basec[s] for s in pool_ids], axis=1).reindex(days).mean(axis=1)
            out["pool"][tag] = cmp_stats(o, bb, nb, blk)
        # stress windows on the pool basket: 2008 from the frozen full-history path (in-sample)
        frozen_full = {s: overlay(s, mp(lag)[keys[fi]][s], mult, zero)["ret"] for s in ids}
        for name, (lo, hi) in CFG["stress_windows"].items():
            if name == "2022" and not with_holdout:
                continue
            in_s = name.startswith("2008") and not supplement
            src = frozen_full if in_s else {s: res[s]["ret"] for s in ids}
            row = {"in_sample": in_s}
            for tag, sids in (("pool", pool_ids), ("per", ids)):
                dd = {}
                for s in sids:
                    a, b_ = window_dd(src[s], lo, hi), window_dd(basec[s], lo, hi)
                    if a is not None and b_ is not None:
                        dd[s] = {"base": b_, "over": a, "improved": bool(abs(a) < abs(b_))}
                if tag == "pool" and len(dd) == len(pool_ids):
                    pa = (
                        pd.concat([src[s].loc[lo:hi] for s in pool_ids], axis=1)
                        .dropna()
                        .mean(axis=1)
                    )
                    pb = (
                        pd.concat([basec[s].loc[lo:hi] for s in pool_ids], axis=1)
                        .dropna()
                        .mean(axis=1)
                    )
                    row["pool"] = {
                        "base": vs.max_drawdown(pb),
                        "over": vs.max_drawdown(pa),
                        "improved": bool(abs(vs.max_drawdown(pa)) < abs(vs.max_drawdown(pb))),
                    }
                elif tag == "per":
                    row["per"] = dd
            out["stress"][name] = row
        out["criteria"] = criteria(out, with_holdout)
        return out

    def criteria(a: dict, with_holdout: bool) -> dict:
        d = a["pool"]["dev"]
        c1 = {
            "dd_rel_reduction": d["dd_rel_reduction"],
            "diff_lo": d["diff_lo"],
            "pass": bool(
                d["dd_rel_reduction"] >= acc["dd_reduction_rel"]
                and d["diff_lo"] >= acc["sharpe_diff_ci_lo"]
            ),
        }
        good = {
            s: bool(p["dev"]["dd_improved"] and p["dev"]["cagr_cost"] <= acc["cagr_cost_pp"])
            for s, p in a["per"].items()
        }
        c2 = {
            "n_improved": int(sum(good.values())),
            "of": len(good),
            "per": good,
            "pass": bool(sum(good.values()) >= acc["min_strategies"]),
        }
        st = {k: v["pool"]["improved"] for k, v in a["stress"].items() if "pool" in v}
        rest = {k: v for k, v in st.items() if not k.startswith(("2008", "2020"))}
        c3 = {
            "windows": st,
            "n_improved": int(sum(st.values())),
            "remaining_after_dropping_2008_2020": rest,
            "pass": bool(
                len(st) == 4
                and sum(st.values()) >= acc["stress_min"]
                and len(rest) == 2
                and all(rest.values())
            ),
        }
        if with_holdout:
            h = a["pool"]["hold"]
            c4 = {
                "dd_improved": h["dd_improved"],
                "sharpe_diff": h["sharpe_diff"],
                "pass": bool(h["dd_improved"] and h["sharpe_diff"] >= acc["holdout_sharpe_diff"]),
            }
        else:
            c4 = {"pass": None}
        return {"C1": c1, "C2": c2, "C3": c3, "C4": c4}

    def all_pass(a: dict) -> bool:
        return all(v["pass"] for v in a["criteria"].values())

    head = evaluate(CFG["lag"], 1.0, with_holdout=stage == "final")
    out = {
        "rule": rule,
        "name": oc["name"],
        "stage": stage,
        "grid": grid,
        "n_combos": len(combos),
        "frozen": frozen_params,
        "plateau_share": share,
        "folds": [
            {"year": f["year"], "params": f["params"], "train_sharpe": f["train_sharpe"]}
            for f in chosen
        ],
        "headline": head,
        "stable": share >= 0.7,
    }
    if stage == "final":
        v2x = evaluate(CFG["lag"], 2.0)
        v_l2 = evaluate(2, 1.0)
        out["variants"] = {
            "cost_2x": v2x,
            "lag_2": v_l2,
            "lag_0_upper_bound": evaluate(0, 1.0),
            "zero_cash": evaluate(CFG["lag"], 1.0, zero=True),
        }
        c5, c6 = all_pass(v2x), all_pass(v_l2)
        out["acceptance"] = {
            **{k: v["pass"] for k, v in head["criteria"].items()},
            "C5_cost_2x": c5,
            "C6_lag_2": c6,
            "stable_70pct_of_folds": share >= 0.7,
            "rule_pass": bool(all_pass(head) and c5 and c6),
        }
        # supplement: walk-forward from the earliest fold with enough training data
        sch, sfi, _ = pick(2000)
        sup = evaluate(
            CFG["lag"], 1.0, ch=sch, with_holdout=False, first_year=sch[0]["year"], supplement=True
        )
        out["supplement_earliest_folds"] = {
            "first_year": sch[0]["year"] if sch else None,
            "pool": sup["pool"],
            "stress": sup["stress"],
        }
        write_overlay_records(
            rule,
            oc,
            out,
            base,
            base_dir,
            res_fn=lambda s: overlay(s, stitched(s, CFG["lag"], chosen, fi, True)),
            combos=combos,
            keys=keys,
            overlay_fn=overlay,
            stitched_fn=lambda s, lag, mult: overlay(s, stitched(s, lag, chosen, fi, True), mult),
            mp=mp,
            masks=masks,
            pooled=pooled,
            chosen=chosen,
            fi=fi,
        )
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        (DATA_DIR / f"{rule}.json").write_text(json.dumps(out, indent=1, default=_js) + "\n")
    return out


def _js(o):
    if isinstance(o, (np.floating, np.integer)):
        return o.item()
    if isinstance(o, (pd.Timestamp, datetime)):
        return str(o.date()) if isinstance(o, pd.Timestamp) else o.isoformat()
    if isinstance(o, np.bool_):
        return bool(o)
    return str(o)


def clean(o):
    """NaN/inf to None, numpy to python, recursively (write_record rejects NaN)."""
    return json.loads(json.dumps(va.json_safe(o), default=_js))


def write_overlay_records(
    rule,
    oc,
    out,
    base,
    base_dir,
    *,
    res_fn,
    combos,
    keys,
    overlay_fn,
    stitched_fn,
    mp,
    masks,
    pooled,
    chosen,
    fi,
):
    head = out["headline"]
    rp = out["acceptance"]["rule_pass"]
    nb = CFG["n_boot"]
    for sid in CFG["targets"]:
        res = res_fn(sid)
        dm, hm = masks(sid, oc["first_test_year"])
        res = res.reindex(base[sid].index).dropna(subset=["ret"])
        dmask = dm.reindex(res.index, fill_value=False)
        hmask = hm.reindex(res.index, fill_value=False)
        keep = dmask | hmask
        r = res[keep].copy()
        ret_df = pd.DataFrame(
            {
                "ret": r["ret"],
                "oos": 1,
                "holdout": hmask[keep].astype(int),
                "exposure": (r["exposure"] * base[sid]["exposure"].reindex(r.index).fillna(1.0)),
                "ret_2x": r["ret_2x"],
                "ret_gross": r["ret_gross"],
            }
        )
        dev_r = r["ret"][dmask[keep]]
        hold_r = r["ret"][hmask[keep]]
        per = head["per"][sid]
        pd_, ph = per["dev"], per["hold"]
        trial_sh = []
        for k in keys:
            ov = overlay_fn(sid, mp(CFG["lag"])[k][sid])["ret"]
            trial_sh.append(sharpe(ov[dm.reindex(ov.index, fill_value=False)]))
        ci = va.sharpe_ci(dev_r, n_boot=CFG["sharpe_boot"], seed=CFG["seed"])
        hci = va.sharpe_ci(hold_r, n_boot=CFG["sharpe_boot"], seed=CFG["seed"])
        x2 = sharpe(r["ret_2x"][dmask[keep]])
        dsr = va.deflated_sharpe(dev_r, trial_sh, n_trials=N_POOLED)
        strat_ok = bool(
            pd_["dd_improved"]
            and pd_["cagr_cost"] <= CFG["acceptance"]["cagr_cost_pp"]
            and pd_["diff_lo"] >= CFG["acceptance"]["sharpe_diff_ci_lo"]
            and ph["dd_improved"]
            and ph["sharpe_diff"] >= CFG["acceptance"]["holdout_sharpe_diff"]
        )
        proposed = bool(rp and strat_ok)
        if proposed:
            verdict = "pass"
        elif pd_["sharpe_diff"] < 0:
            verdict = "lags_benchmark"
        else:
            verdict = "no_edge"
        txt = (
            f"Overlay {oc['name']} ({', '.join(f'{k}={v}' for k, v in out['frozen'].items())}) on "
            f"{sid} against the unchanged strategy on the same days (lag 1): Sharpe "
            f"{pd_['sharpe_base']:.2f} to {pd_['sharpe_over']:.2f} (diff {pd_['sharpe_diff']:+.2f}, 95% CI "
            f"{pd_['diff_lo']:+.2f} to {pd_['diff_hi']:+.2f}), max drawdown {pd_['dd_base']:.1%} to "
            f"{pd_['dd_over']:.1%}, CAGR cost {pd_['cagr_cost'] * 100:+.1f} pp. Rule acceptance "
            f"{'passed' if rp else 'not passed'} (see docs/research/vix-results.md); "
            f"{'recommended for owner approval' if proposed else 'not proposed'}."
        )
        summary = {
            "id": f"{sid}__ov_{rule}",
            "name": f"{sid} with VIX overlay {rule.upper()} ({oc['name']})",
            "family": "vix_overlay",
            "parent": sid,
            "stage": "research",
            "verdict": verdict,
            "verdict_text": txt,
            "metric": "sharpe",
            "benchmark": None,
            "point": ci["sharpe"],
            "lo": ci["lo"],
            "hi": ci["hi"],
            "double_cost": x2,
            "deflated_sharpe": dsr,
            "n_trials": N_POOLED,
            "period": [str(dev_r.index[0].date()), str(dev_r.index[-1].date())],
            "run_date": RUN_DATE,
            "universe": f"overlay on the stored daily returns of {sid}",
            "source": "Local store (SPY, VIX, VIX3M, BIL/SHY) and the base record returns",
            "holdout": {
                "period": [str(hold_r.index[0].date()), str(hold_r.index[-1].date())],
                "point": hci["sharpe"],
                "lo": hci["lo"],
                "hi": hci["hi"],
                "read_count": 1,
            },
            "vs_base": {
                "dev": pd_,
                "holdout": ph,
                "rule_pass": rp,
                "proposed": proposed,
                "frozen_params": out["frozen"],
            },
            "caveats": [
                "Overlay applied to stored daily returns: m * ret + (1 - m) * BIL, exact for "
                "long-only fully invested books up to costs",
                "Lag 1: weight at the close of t uses SPY, VIX and VIX3M through t-1",
                "Parameters from the pooled five momentum/book targets, one set for all six",
                "Not applied to the strategy: recommendation only",
            ],
        }
        meta = {
            "strategy_id": summary["id"],
            "parent": sid,
            "family": "vix_overlay",
            "run_at": datetime.now(UTC).isoformat(),
            "git_sha": git_sha(),
            "command": f"python scripts/research_vix.py {rule} final --base-dir {base_dir}",
            "config": "config/research/vix.yaml",
            "base_returns": str(
                base_dir.relative_to(ROOT) if base_dir.is_relative_to(ROOT) else base_dir
            ),
            "data_source": "local store (Yahoo daily adjusted close): SPY, ^VIX, ^VIX3M, BIL (SHY before 2007-05)",
            "run_date": RUN_DATE,
            "cash": "overlay's cash share earns BIL (SHY before 2007-05-30)",
            "execution": "weight m decided at the close of t from inputs through t-1, entered at the close of t, "
            "earns from t+1 (lag 1); cost 5 bp per side on |change in m| (ret_2x: 10 bp)",
            "returns_csv": "ret = overlay path on out-of-sample days (walk-forward choice per calendar year, "
            "pooled over the five momentum/book targets); holdout rows use the frozen choice",
            "known_biases": [
                "Base returns are the stored records of the 14 Dec run, not re-run",
                "Per-fold parameter choice pooled over the five books; meanrev_etf_opt is evaluated with it",
                "Overlay exposure column = m x base exposure",
            ],
        }
        sens = {
            "metric": "sharpe",
            "period": [str(dev_r.index[0].date()), CFG["dev_end"]],
            "axes": oc["grid"],
            "chosen": out["frozen"],
            "n_trials_total": N_POOLED,
            "rows": [
                {
                    "params": c,
                    "is": float(s),
                    "oos": None,
                    "cagr": None,
                    "max_dd": None,
                    "trades": None,
                }
                for c, s in zip(combos, trial_sh, strict=True)
            ],
        }
        folds = []
        for f in chosen:
            m_ = pooled.index
            a = m_[m_.searchsorted(f["start"])]
            rr = r["ret"].loc[f["start"] : f["end"] - pd.Timedelta(days=1)]
            rr = rr[dmask[keep].reindex(rr.index, fill_value=False)]
            folds.append(
                {
                    "train": [str(m_[0].date()), str(f["train_end"].date())],
                    "test": [str(a.date()), str((f["end"] - pd.Timedelta(days=1)).date())],
                    "params": f["params"],
                    "train_metric": f["train_sharpe"],
                    "test_metric": sharpe(rr) if len(rr) > 20 else None,
                    "metric": "sharpe",
                }
            )
        costs = []
        for mult in (0.0, 1.0, 2.0, 4.0):
            rr = stitched_fn(sid, CFG["lag"], mult)["ret"]
            rr = rr[dm.reindex(rr.index, fill_value=False)]
            costs.append(
                {"bps_per_side": OV_COST * mult, "sharpe": sharpe(rr), "cagr": vs.cagr(rr)}
            )
        write_record(
            ROOT / "history" / "snapshots" / RUN / summary["id"],
            clean(summary),
            ret_df,
            clean(meta),
            sensitivity=clean(sens),
            folds=clean(folds),
            costs=clean(costs),
        )
    _ = nb


# ------------------------------------------------------------------------------ standalone
def run_standalone(rule: str, stage: str) -> dict:
    sc = CFG["standalone"][rule]
    grid, combos = sc["grid"], grid_combos(sc["grid"])
    keys = [va.combo_key(c) for c in combos]
    end = DEV_END if stage == "dev" else None
    panel, cash = vs.load_panel(end=end)
    spy = panel["spy"].pct_change().fillna(0.0)
    extra = {k: v for k, v in sc.items() if k in ("min_hist",)}
    lag = CFG["lag"]

    def w_held(c: dict, lg: int) -> pd.Series:
        return vs.held(vs.decided(rule, panel, c, lg, cfg=extra), fill=0.0)

    def sig_live() -> pd.Timestamp:
        firsts = [vs.signal(rule, panel, c, cfg=extra).first_valid_index() for c in combos]
        return max(firsts) + pd.Timedelta(days=lag + 3)

    live = sig_live()
    cache = {
        lg: {k: w_held(c, lg) for k, c in zip(keys, combos, strict=True)} for lg in (lag, 0, 2)
    }

    def rets(w: pd.Series, mult: float = 1.0, zero: bool = False):
        cs = cash * (0.0 if zero else 1.0)
        return vs.path_returns(spy, cs, w, SA_COST, mult)

    mat = pd.DataFrame({k: rets(cache[lag][k])["ret"] for k in keys}).loc[live:]
    folds = window_bounds(mat.index, sc["first_test_year"], DEV_END, CFG["embargo_days"])
    chosen = []
    for f in folds:
        i, tr = choose(mat, combos, grid, f["train_end"])
        chosen.append({**f, "i": i, "params": combos[i], "train_sharpe": tr})
    fi, ftr = choose(mat, combos, grid, DEV_END)
    share = float(np.mean([f["i"] == fi for f in chosen]))

    def stitched(lg: int, with_holdout: bool) -> pd.Series:
        parts = [
            cache[lg][keys[f["i"]]].loc[f["start"] : f["end"] - pd.Timedelta(days=1)]
            for f in chosen
        ]
        if with_holdout:
            parts.append(cache[lg][keys[fi]].loc[HOLD_START:])
        return pd.concat(parts)

    w_dev = stitched(lag, False)
    dev_ret = rets(w_dev)["ret"].loc[:DEV_END]
    digest = {"dev_sharpe": sharpe(dev_ret), "frozen_i": float(fi), "n_folds": float(len(chosen))}
    entry = load_frozen().get(rule)
    verify_frozen(rule, stage, entry, digest)
    if stage == "dev":
        save_frozen(
            rule,
            {
                "params": combos[fi],
                "frozen_index": fi,
                "digest": digest,
                "folds": [{"year": f["year"], "params": f["params"]} for f in chosen],
                "plateau_share": share,
                "frozen_at": datetime.now(UTC).isoformat(),
            },
        )
    elif entry["params"] != combos[fi]:
        raise SystemExit("frozen parameters differ from the recomputed development choice")

    nb, blk = CFG["n_boot"], CFG["boot_block"]

    def bench(w: pd.Series, zero: bool = False) -> dict:
        idx = w.index
        wbar = float(w.mean())
        cs = cash.reindex(idx) * (0.0 if zero else 1.0)
        matched = wbar * spy.reindex(idx) + (1 - wbar) * cs
        return {"spy": spy.reindex(idx), "matched": matched, "wbar": wbar}

    def analyse(lg: int, mult: float, with_holdout: bool, zero: bool = False) -> dict:
        w = stitched(lg, with_holdout)
        df = rets(w, mult, zero)
        dev_m = df.index <= DEV_END
        o: dict = {}
        for tag, sel in (("dev", dev_m), ("hold", ~dev_m)):
            if tag == "hold" and not with_holdout:
                continue
            x = df[sel]
            bm = bench(x["exposure"], zero)
            csx = cash.reindex(x.index).fillna(0.0)
            ci = va.sharpe_ci(x["ret"], n_boot=CFG["sharpe_boot"], seed=CFG["seed"])
            diff = vs.paired_sharpe_ci(x["ret"], bm["matched"], nb, blk, seed=CFG["seed"])
            o[tag] = {
                "sharpe": ci["sharpe"],
                "lo": ci["lo"],
                "hi": ci["hi"],
                "cagr": vs.cagr(x["ret"]),
                "max_dd": vs.max_drawdown(x["ret"]),
                "time_in_market": float((x["exposure"] > 0).mean()),
                "avg_exposure": bm["wbar"],
                "turnover_per_year": float(x["turnover"].mean() * 252),
                "sharpe_2x": sharpe(x["ret_2x"]),
                "cagr_2x": vs.cagr(x["ret_2x"]),
                "ex_sharpe": sharpe(x["ret"] - csx),
                "spy_ex_sharpe": sharpe(bm["spy"] - csx),
                "matched_ex_sharpe": sharpe(bm["matched"] - csx),
                "spy_sharpe": sharpe(bm["spy"]),
                "spy_cagr": vs.cagr(bm["spy"]),
                "spy_max_dd": vs.max_drawdown(bm["spy"]),
                "matched_sharpe": sharpe(bm["matched"]),
                "matched_cagr": vs.cagr(bm["matched"]),
                "matched_max_dd": vs.max_drawdown(bm["matched"]),
                "diff_vs_matched": diff["diff"],
                "diff_lo": diff["lo"],
                "diff_hi": diff["hi"],
                "start": str(x.index[0].date()),
                "end": str(x.index[-1].date()),
                "n": int(len(x)),
            }
        return {"df": df, "stats": o}

    head = analyse(lag, 1.0, stage == "final")
    out = {
        "rule": rule,
        "id": sc["id"],
        "name": sc["name"],
        "stage": stage,
        "grid": grid,
        "frozen": combos[fi],
        "plateau_share": share,
        "stable": share >= 0.7,
        "folds": [
            {"year": f["year"], "params": f["params"], "train_sharpe": f["train_sharpe"]}
            for f in chosen
        ],
        "headline": head["stats"],
    }
    d = head["stats"]["dev"]
    # in-sample optimum on development data (reported next to the walk-forward result)
    full_dev = mat.loc[:DEV_END]
    sh_all = va._col_sharpes(full_dev.to_numpy(dtype=float), 252)
    out["in_sample"] = {
        "best_params": combos[int(np.argmax(sh_all))],
        "best_sharpe": float(sh_all.max()),
        "frozen_sharpe": float(sh_all[fi]),
        "trial_sharpes": [float(s) for s in sh_all],
    }
    if stage == "dev":
        return out
    # --- final: variants, stress, episodes, records
    out["variants"] = {}
    for name, (lg, mult, zero) in {
        "cost_2x": (lag, 2.0, False),
        "lag_2": (2, 1.0, False),
        "lag_0_upper_bound": (0, 1.0, False),
        "zero_cash": (lag, 1.0, True),
    }.items():
        out["variants"][name] = analyse(lg, mult, True, zero)["stats"]
    # stress windows on the frozen path over the whole history (flags where in or out of sample)
    wf = cache[lag][keys[fi]]
    full = rets(wf)
    bm_w = float(wf.loc[d["start"] : CFG["dev_end"]].mean())
    st = {}
    for name, (lo, hi) in CFG["stress_windows"].items():
        a = window_dd(full["ret"], lo, hi)
        s_dd = window_dd(spy, lo, hi)
        mt = window_dd(bm_w * spy + (1 - bm_w) * cash, lo, hi)
        oos_cover = pd.Timestamp(lo) >= pd.Timestamp(d["start"])
        st[name] = {
            "strategy": a,
            "spy": s_dd,
            "matched": mt,
            "out_of_sample": bool(oos_cover),
            "strategy_return": float((1 + full["ret"].loc[lo:hi]).prod() - 1),
            "spy_return": float((1 + spy.loc[lo:hi]).prod() - 1),
        }
    out["stress"] = st
    if rule == "s2":
        out["episodes"] = episode_bootstrap(head["df"].loc[:DEV_END], cash)
    costs = []
    for mult in (0.0, 1.0, 2.0, 4.0, 8.0, 16.0):
        x = analyse(lag, mult, False)["stats"]["dev"]
        costs.append(
            {
                "bps_per_side": CFG["costs"]["spy_bps_per_side"] * mult,
                "sharpe": x["sharpe"],
                "cagr": x["cagr"],
            }
        )
    df = head["df"]
    hold_m = df.index >= HOLD_START
    ret_df = pd.DataFrame(
        {
            "ret": df["ret"],
            "oos": 1,
            "holdout": hold_m.astype(int),
            "exposure": df["exposure"],
            "ret_2x": df["ret_2x"],
            "ret_gross": df["ret_gross"],
        }
    )
    h = head["stats"]["hold"]
    trial_sh = out["in_sample"]["trial_sharpes"]
    dsr = va.deflated_sharpe(dev_ret, trial_sh, n_trials=N_POOLED)
    x2 = d["sharpe_2x"]
    if d["sharpe"] <= 0:
        verdict = "loses"
    elif d["sharpe"] < d["matched_sharpe"]:
        verdict = "lags_benchmark"
    elif (
        d["lo"] > 0
        and d["diff_lo"] > 0
        and x2 > d["matched_sharpe"]
        and dsr is not None
        and dsr >= 0.95
    ):
        verdict = "pass"
    elif d["diff_vs_matched"] > 0 and d["lo"] > 0:
        verdict = "inconclusive"
    else:
        verdict = "no_edge"
    out["verdict"] = verdict
    out["dsr"] = dsr
    txt = (
        f"Walk-forward {d['start'][:4]}-{d['end'][:4]} (lag 1): Sharpe {d['sharpe']:.2f} (95% CI {d['lo']:.2f} to "
        f"{d['hi']:.2f}) against {d['spy_sharpe']:.2f} for SPY and {d['matched_sharpe']:.2f} for a matched-exposure "
        f"SPY/cash blend ({d['avg_exposure']:.0%} in SPY on average); paired difference to the blend "
        f"{d['diff_vs_matched']:+.2f} (CI {d['diff_lo']:+.2f} to {d['diff_hi']:+.2f}); deflated Sharpe "
        f"{dsr if dsr is None else round(dsr, 2)} over {N_POOLED} pooled trials; holdout Sharpe {h['sharpe']:.2f}."
    )
    summary = {
        "id": sc["id"],
        "name": sc["name"],
        "family": sc["family"],
        "stage": "research",
        "verdict": verdict,
        "verdict_text": txt,
        "metric": "sharpe",
        "benchmark": "SPY",
        "point": d["sharpe"],
        "lo": d["lo"],
        "hi": d["hi"],
        "double_cost": x2,
        "deflated_sharpe": dsr,
        "n_trials": N_POOLED,
        "period": [d["start"], d["end"]],
        "run_date": RUN_DATE,
        "universe": "SPY and cash (BIL), long only, no leverage",
        "source": "Local store (SPY, VIX, VIX3M, BIL/SHY), lag 1",
        "holdout": {
            "period": [h["start"], h["end"]],
            "point": h["sharpe"],
            "lo": h["lo"],
            "hi": h["hi"],
            "read_count": 1,
        },
        "matched_exposure": {
            "avg_exposure": d["avg_exposure"],
            "sharpe": d["matched_sharpe"],
            "diff": d["diff_vs_matched"],
            "diff_lo": d["diff_lo"],
            "diff_hi": d["diff_hi"],
        },
        "caveats": [
            "Weight at the close of t uses SPY, VIX and VIX3M through t-1 (lag 1); same-close results are an "
            "upper bound only",
            "SPY and cash only; no VIX products, no futures basis",
            "Few independent volatility episodes: confidence intervals are wide",
            f"Walk-forward from {d['start'][:4]}, holdout from 2022 read once with the frozen choice",
        ],
    }
    meta = {
        "strategy_id": sc["id"],
        "family": sc["family"],
        "run_at": datetime.now(UTC).isoformat(),
        "git_sha": git_sha(),
        "command": f"python scripts/research_vix.py {rule} final",
        "config": "config/research/vix.yaml",
        "data_source": "local store (Yahoo daily adjusted close): SPY, ^VIX, ^VIX3M, BIL (SHY before 2007-05)",
        "run_date": RUN_DATE,
        "cash": "idle weight earns BIL (SHY before 2007-05-30)",
        "execution": "weight decided at the close of t from inputs through t-1, entered at the close of t, earns from t+1",
        "costs": f"{CFG['costs']['spy_bps_per_side']} bp per side on SPY and {CFG['costs']['cash_bps_per_side']} bp on BIL, "
        "on |change in weight|; ret_2x at double",
        "returns_csv": "ret = walk-forward out-of-sample path (calendar-year folds, plateau choice); holdout rows use the frozen choice",
        "known_biases": [
            "VIX/VIX3M ratio is a cash-index proxy for term structure, not a futures basis",
            "Daily-return realised variance proxy for VRP (S3)",
            "Few independent stress episodes",
        ],
    }
    sens = {
        "metric": "sharpe",
        "period": [str(live.date()), CFG["dev_end"]],
        "axes": grid,
        "chosen": combos[fi],
        "n_trials_total": N_POOLED,
        "rows": [
            {"params": c, "is": float(s), "oos": None, "cagr": None, "max_dd": None, "trades": None}
            for c, s in zip(combos, trial_sh, strict=True)
        ],
    }
    fl = []
    for f in chosen:
        x = dev_ret.loc[f["start"] : f["end"] - pd.Timedelta(days=1)]
        fl.append(
            {
                "train": [str(mat.index[0].date()), str(f["train_end"].date())],
                "test": [str(x.index[0].date()), str(x.index[-1].date())],
                "params": f["params"],
                "train_metric": f["train_sharpe"],
                "test_metric": sharpe(x),
                "metric": "sharpe",
            }
        )
    write_record(
        ROOT / "history" / "snapshots" / RUN / sc["id"],
        clean(summary),
        ret_df,
        clean(meta),
        sensitivity=clean(sens),
        folds=clean(fl),
        costs=clean(costs),
    )
    out["costs"] = costs
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    (DATA_DIR / f"{rule}.json").write_text(json.dumps(clean(out), indent=1) + "\n")
    return out


def episode_bootstrap(df: pd.DataFrame, cash: pd.Series, gap: int = 21, n_boot: int = 5000) -> dict:
    """Episodes = runs of in-market days separated by more than ``gap`` flat days. Per episode: sum of
    daily excess return over cash while in the market. Bootstrap over episodes (with replacement)."""
    on = (df["exposure"] > 0).to_numpy()
    ex = (df["ret"] - cash.reindex(df.index).fillna(0.0)).to_numpy()
    ep, cur, last = [], 0.0, None
    for i, o in enumerate(on):
        if o:
            if last is not None and i - last > gap and cur != 0.0:
                ep.append(cur)
                cur = 0.0
            cur += ex[i]
            last = i
    if last is not None:
        ep.append(cur)
    e = np.array(ep)
    if len(e) < 3:
        return {"n_episodes": len(e)}
    rng = np.random.default_rng(CFG["seed"])
    bs = rng.choice(e, size=(n_boot, len(e)), replace=True).mean(axis=1)
    return {
        "n_episodes": int(len(e)),
        "mean_excess": float(e.mean()),
        "share_positive": float((e > 0).mean()),
        "lo": float(np.quantile(bs, 0.025)),
        "hi": float(np.quantile(bs, 0.975)),
        "t_stat": float(e.mean() / (e.std(ddof=1) / np.sqrt(len(e)))) if e.std() > 0 else None,
    }


# ------------------------------------------------------------------------------------ main
def main() -> None:
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    ap.add_argument("rule", help="o1 o2 o3 s1 s2 s3 | report")
    ap.add_argument("stage", nargs="?", default="dev", choices=["dev", "final"])
    ap.add_argument("--base-dir", default=str(ROOT / "history" / "snapshots" / CFG["base_run"]))
    a = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    if a.rule == "report":
        import vix_report  # noqa: PLC0415

        vix_report.main()
        return
    base_dir = Path(a.base_dir)
    res = (
        run_overlay(a.rule, a.stage, base_dir)
        if a.rule in CFG["overlays"]
        else run_standalone(a.rule, a.stage)
    )
    show(res)


def show(res: dict) -> None:
    """Compact console summary."""
    h = res["headline"]
    if "per" in h:
        for tag in ("dev", "hold"):
            if tag in h["pool"]:
                p = h["pool"][tag]
                print(
                    f"POOL {tag}: sharpe {p['sharpe_base']:.2f}->{p['sharpe_over']:.2f} diff {p['sharpe_diff']:+.2f} "
                    f"[{p['diff_lo']:+.2f},{p['diff_hi']:+.2f}] dd {p['dd_base']:.1%}->{p['dd_over']:.1%} "
                    f"({p['dd_rel_reduction']:+.0%}) cagr cost {p['cagr_cost'] * 100:+.2f}pp"
                )
        for sid, v in h["per"].items():
            for tag in ("dev", "hold"):
                if tag in v:
                    p = v[tag]
                    print(
                        f"  {sid:20s} {tag:4s} sharpe {p['sharpe_base']:.2f}->{p['sharpe_over']:.2f} "
                        f"diff {p['sharpe_diff']:+.2f} [{p['diff_lo']:+.2f},{p['diff_hi']:+.2f}] "
                        f"dd {p['dd_base']:.1%}->{p['dd_over']:.1%} cagr cost {p['cagr_cost'] * 100:+.2f}pp"
                    )
        for k, v in h["stress"].items():
            if "pool" in v:
                print(
                    f"  stress {k}: pool dd {v['pool']['base']:.1%}->{v['pool']['over']:.1%}"
                    f" improved={v['pool']['improved']} in_sample={v['in_sample']}"
                )
        print("criteria:", {k: v["pass"] for k, v in h["criteria"].items()})
        if "acceptance" in res:
            print("acceptance:", res["acceptance"])
        for name, v in res.get("variants", {}).items():
            print(
                f"variant {name}:",
                {k: c["pass"] for k, c in v["criteria"].items()},
                "pool dev dd rel",
                round(v["pool"]["dev"]["dd_rel_reduction"], 3),
                "diff",
                round(v["pool"]["dev"]["sharpe_diff"], 3),
            )
    else:
        for tag in ("dev", "hold"):
            if tag in h:
                print(
                    tag,
                    {k: (round(v, 3) if isinstance(v, float) else v) for k, v in h[tag].items()},
                )
        for name, v in res.get("variants", {}).items():
            print("variant", name, {t: round(v[t]["sharpe"], 3) for t in v})
        if "verdict" in res:
            print("verdict", res["verdict"], "dsr", res.get("dsr"))
    print("frozen:", res["frozen"], "plateau share:", round(res["plateau_share"], 2))
    print("folds:", [(f["year"], list(f["params"].values())) for f in res["folds"]])


if __name__ == "__main__":
    main()
