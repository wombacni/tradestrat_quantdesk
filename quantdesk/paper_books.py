"""Rule engines of the forward paper books that reuse research code (docs/PAPER_WORKFLOW.md).

Nothing here re-implements a research rule. The rotation books (S&P 500 momentum, sector and
industry ETF rotation, dual momentum) call ``strategies.momentum_rotation.decision_weights``, the
very function ``rotation_weights`` runs at every decision day of the backtest, on the last row of
the price history, with the scores of ``signals``. The core book calls ``portfolio.trailing_vol``,
the inverse-volatility rule of ``portfolio.target_weights``. Parameters come from the config
(``config/paper.yaml``), which is checked against the frozen research record
(``compose_research_params``; ``scripts/check_paper_change.py``).
"""

from __future__ import annotations

import json
import logging
from pathlib import Path

import pandas as pd
import yaml

from . import portfolio as pf
from . import signals as sg
from .strategies import momentum_rotation as mr

log = logging.getLogger("quantdesk.paper")

ROOT = Path(__file__).resolve().parent.parent
RESEARCH_CFG = ROOT / "config" / "research" / "momentum_rotation.yaml"
SNAPSHOTS = ROOT / "history" / "snapshots"
ROTATION_KEYS = ("signal", "top_n", "weighting", "rebalance", "buffer", "overlay", "abs_lookback",
                 "candidates", "defensive")


# ------------------------------------------------------------------- research parameters
def record_dir(record: str, run: str | None = None, root: Path | None = None) -> Path:
    """Folder of a frozen research record. ``run`` defaults to the run named in the research
    config (``config/research/momentum_rotation.yaml``)."""
    if run is None:
        run = yaml.safe_load(RESEARCH_CFG.read_text())["run"]
    return Path(root or SNAPSHOTS) / run / record


def compose_research_params(record: str, rcfg: dict | None = None, meta: dict | None = None,
                            root: Path | None = None) -> dict:
    """The COMPLETE parameter set of a record's final book, composed exactly as
    ``scripts/research_momentum_rotation.py`` composes it (``final_stage``: ``fixed`` = design
    answers minus the final-grid axes, overridden by the frozen choice; then
    ``Runner.full_params``: research ``base_params`` + the strategy's ``base`` + the above, the
    overlay's own settings, the risk set's candidates and the defensive asset)."""
    rcfg = rcfg or yaml.safe_load(RESEARCH_CFG.read_text())
    meta = meta or json.loads((record_dir(record, rcfg["run"], root) / "meta.json").read_text())
    spec = rcfg["strategies"][record]
    p = {**meta["design_answers"], **meta["frozen_params"]}
    q = {**rcfg["base_params"], **spec["base"], **p}
    q = {**q, **(rcfg["overlays"][q["overlay"]] if q.get("overlay") else {})}
    if "risk_set" in q:
        q["candidates"] = list(spec["risk_sets"][q["risk_set"]])
        q["defensive"] = spec.get("defensive")
    if q.get("abs_lookback") is None:
        q.pop("abs_lookback", None)
    return q


def paper_params(q: dict) -> dict:
    """The part of a composed set a rotation book needs (what ``paper.yaml`` ``params`` holds).
    Only rules the paper book implements: a record with an overlay is refused."""
    if q.get("overlay") not in (None, "none") or q.get("trend") or q.get("vol_target"):
        raise ValueError("overlays are not implemented in the paper book")
    out = {k: q[k] for k in ROTATION_KEYS if k in q and q[k] is not None}
    out["overlay"] = "none"
    return out


# --------------------------------------------------------------------------------- rotation
def signal_score(sd: dict, close: pd.DataFrame) -> pd.DataFrame:
    """Score frame of a research signal definition (same functions as ``Data.score``)."""
    k = sd["kind"]
    if k == "total_return":
        return sg.total_return(close, sd["lookback"], sd["skip"])
    if k == "vol_adjusted":
        return sg.vol_adjusted(close, sd["lookback"], sd["skip"], sd["vol_window"])
    if k == "high_proximity":
        return sg.high_proximity(close, sd["window"])
    raise ValueError(f"signal kind {k!r} is not implemented in the paper book")


def rotation_decision(close: pd.DataFrame, bcfg: dict, prev, rates: pd.Series | None = None,
                      members: list[str] | None = None) -> tuple[dict, list[str]]:
    """Target weights (shares of the sleeve) decided at the LAST row of ``close``, and the
    selected names. ``close``: adjusted closes of the universe (dates x tickers); ``prev``: names
    selected at the previous decision (buffer rule); ``rates``: T-bill rate in % p.a. by date
    (FRED DTB3; needed with ``abs_lookback``); ``members``: tickers eligible on that date
    (default: all columns)."""
    p = bcfg
    cols = list(close.columns)
    idx = close.index
    cand = list(p.get("candidates") or [c for c in cols if c != p.get("defensive")])
    cand_mask = pd.Series([c in set(cand) for c in cols], index=cols)
    mem = pd.Series([members is None or c in set(members) for c in cols], index=cols)
    score = signal_score(bcfg["signal_def"], close).iloc[-1]
    vol = None
    if p.get("weighting", "equal") == "inv_vol":
        vol = close.pct_change(fill_method=None).rolling(63, min_periods=40).std().iloc[-1]
    abs_ok = None
    lb = p.get("abs_lookback")
    if lb:
        if rates is None:
            raise ValueError("abs_lookback needs the T-bill series")
        rf = mr.tbill_daily(rates, idx)
        cum = (1.0 + rf.reindex(idx).fillna(0.0)).cumprod()
        abs_ok = (close / close.shift(lb) - 1.0).gt(cum / cum.shift(lb) - 1.0, axis=0).iloc[-1]
    w, hold = mr.decision_weights(score, mem, cand_mask, prev, p, cols, vol_row=vol,
                                  abs_ok_row=abs_ok)
    return {s: float(v) for s, v in w.items() if v > 1e-12}, hold


def seed_prev(close: pd.DataFrame, bcfg: dict, rates: pd.Series | None = None,
              members: list[str] | None = None) -> list[str]:
    """Names the research chain would carry into the first paper decision: the decisions of the
    month ends inside the loaded history, in order (only needed for ``buffer`` > 1; the chain
    in the research starts years earlier, so this is an approximation)."""
    if float(bcfg.get("buffer", 1.0)) <= 1.0:
        return []
    prev: list[str] = []
    for d in list(mr.rebalance_dates(close.index, "monthly"))[:-1]:
        try:
            _, prev = rotation_decision(close.loc[:d], bcfg, prev, rates, members)
        except Exception:
            continue
    return prev


# ----------------------------------------------------------------------------------- rates
def rf_daily(rates: pd.Series, idx: pd.DatetimeIndex) -> pd.Series:
    """Daily T-bill return as in the research (``tbill_daily``)."""
    return mr.tbill_daily(rates, idx)


def fetch_dtb3(get=None) -> pd.Series:
    """FRED DTB3 (the research's rate source), % p.a. by date; raises on failure."""
    from . import refdata

    df = refdata.fetch_rates("DTB3", **({"get": get} if get else {}))
    return df.set_index("date")["dtb3"].astype(float)


# --------------------------------------------------------------------------- S&P 500 members
def fetch_sp500_members(get=None, today: pd.Timestamp | None = None) -> tuple[list[str], str]:
    """Constituents of the S&P 500 today, from the membership history of the research data
    (``refdata.fetch_membership`` + ticker changes). Returns ([], reason) on failure."""
    from . import refdata

    try:
        m, _ = refdata.fetch_membership(**({"get": get} if get else {}))
        m = refdata.apply_ticker_changes(m)
        d = pd.Timestamp(today or pd.Timestamp.now().normalize())
        live = (m["start"] <= d) & (m["end"].isna() | (m["end"] > d))
        cur = sorted(set(m.loc[live, "ticker"]))
        if len(cur) >= 400:
            return cur, "membership file"
        log.warning("S&P 500 member list too short (%d)", len(cur))
    except Exception as exc:
        log.warning("could not fetch S&P 500 members: %s", exc)
    return [], "unavailable"


# -------------------------------------------------------------------------- core portfolio
def research_component_rets(core_cfg: dict, before: str, root: Path | None = None
                            ) -> tuple[dict, dict]:
    """(returns, oos flags) of the component records' ``returns.csv`` before ``before``.
    ``core_cfg["research_records"]`` maps a component book to its record folder."""
    rets, oos = {}, {}
    for comp, rel in core_cfg["research_records"].items():
        df = pd.read_csv(Path(root or ROOT) / rel / "returns.csv", parse_dates=["date"])
        df = df[df["date"] < pd.Timestamp(before)].set_index("date")
        rets[comp], oos[comp] = df["ret"], df["oos"]
    return rets, oos


def core_matrix(core_cfg: dict, start: str, model_rets: dict[str, pd.Series],
                root: Path | None = None) -> pd.DataFrame:
    """Return matrix of the components: research out-of-sample rows before ``start`` (the
    ``component_matrix`` rules), then the model books' own daily returns."""
    rets, oos = research_component_rets(core_cfg, start, root)
    R = pf.component_matrix(rets, oos)
    comps = list(core_cfg["components"])
    live = pd.DataFrame({c: pd.Series(model_rets[c]).astype(float) if c in model_rets
                         else pd.Series(dtype=float) for c in comps})
    live.index = pd.DatetimeIndex(live.index)
    live = live[live.index >= pd.Timestamp(start)]
    return pd.concat([R[comps], live[comps]]).sort_index()


def core_weights(R: pd.DataFrame, core_cfg: dict) -> dict:
    """Inverse-volatility weights (scheme P3) decided on the LAST row of ``R``: ``1 / trailing
    volatility`` among the components with a return that day and at least ``vol_min_obs`` returns
    in the trailing ``vol_window`` rows, normalised to sum to 1 (no leverage). The rule of
    ``portfolio.target_weights`` evaluated at one date."""
    vol = pf.trailing_vol(R, int(core_cfg["vol_window"]), int(core_cfg["vol_min_obs"]))
    d = R.index[-1]
    avail = [c for c in core_cfg["components"] if pd.notna(R.at[d, c]) and pd.notna(vol.at[d, c])]
    if not avail:
        return {}
    inv = 1.0 / vol.loc[d, avail].clip(lower=1e-8)
    w = inv / inv.sum()
    return {c: float(w[c]) for c in avail}


# ------------------------------------------------------------------------------- sizing
def rounding_deviation(targets: dict, prices: dict, sleeve_usd: float) -> float:
    """Whole-share rounding of one sleeve: the sum over positions of |actual weight - target
    weight| (shares are floored, as ``plan_sleeve_orders`` does; the leftover stays in cash, so
    a deviation of 0.02 means 2 percentage points of the sleeve are off in total)."""
    dev = 0.0
    for s, w in targets.items():
        p = float(prices[s])
        q = int(sleeve_usd * w // p)
        dev += abs(q * p / sleeve_usd - w)
    return dev
