"""Corrected records of the five sector-relative stock rules (sector_rel_*).

    python scripts/corrections/sector_relative.py             # history/snapshots/local-2026-12-22/
    python scripts/corrections/sector_relative.py --dry DIR   # writes into DIR, registers nothing

Signals, targets, grids, folds, plateau choice, switch cost and the choice frozen for the years
from 2022 are those of ``scripts/research_sector_relative.py`` with
``config/research/sector_relative.yaml`` (imported, not copied). What changes:

- positions are fractions of the CURRENT value of the book: they drift with prices between
  rebalances, are divided by the book's value, and cost is paid only on real trades (target minus
  drifted weight). The old code held share-like weights on a fixed capital of 1 and charged costs
  on every price move;
- one calendar (NYSE sessions), current price corrections and ticker changes;
- idle cash earns the T-bill rate and the Sharpe ratio is measured above the T-bill;
- the size filter (and the turnover condition of a3) use the dollars traded at the time
  (``store.dollar_volume``), not adjusted close x volume, which shrinks with every later dividend.

The yearly choice of settings still uses what the original rule used, the Sharpe ratio of the
positions' profit after trading cost (no interest), so interest on idle cash cannot steer it.

Step 1 of every run reproduces the published figures with the old code and the old data handling.
"""

from __future__ import annotations

import argparse
import contextlib
import gc
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]

import research_sector_relative as rsr  # noqa: E402

from quantdesk import evidence as ev  # noqa: E402
from quantdesk import refdata  # noqa: E402
from quantdesk import store as st  # noqa: E402
from quantdesk import validation as va  # noqa: E402
from quantdesk.strategies import sector_relative as sr  # noqa: E402

OLD_COMMIT = "c1ee3cb"                 # ticker changes as they were when the records were made
OLD_RUN = ROOT / "history" / "snapshots" / "local-2026-12-21"
CANDS = ("b2", "b1", "a1", "a3", "a2")
CFG = rsr.CFG
DEV_END, HOLD_START = rsr.DEV_END, rsr.HOLD_START
COST = float(CFG["cost_bps"]) / 1e4
BORROW = float(CFG["borrow_bps_year"]) / 1e4 / rsr.TD
TD = rsr.TD

NAMES = {
    "b2": "Stocks that beat their own sector over the past year (S&P 500)",
    "b1": "Stocks near their 52-week high within their sector (S&P 500)",
    "a1": "Monthly: buy sector laggards, sell sector leaders (S&P 500)",
    "a2": "Buy stocks that fall far behind their sector, hedged (S&P 500)",
    "a3": "Buy laggards, sell leaders, in selected stocks only (S&P 500)",
}


# ------------------------------------------------------------------------------ data modes
@contextlib.contextmanager
def data_mode(old: bool, nyse: bool, traded: bool = True):
    """``old``: stored prices without corrections and the ticker changes of ``OLD_COMMIT``.
    ``nyse``: every daily frame on NYSE sessions only (no holiday or foreign rows).
    ``traded=False``: the earlier dollar volume, adjusted close x volume (only to show the steps
    that lead from the published figures)."""
    days = ev.nyse_days()
    read_daily, read_membership = st.read_daily, st.read_membership
    dollar_volume = st.dollar_volume

    def daily(*a, **k):
        if old:
            k["corrected"] = False
        out = read_daily(*a, **k)
        if nyse:
            for f, v in out.items():
                if len(v):
                    out[f] = v.reindex(days[(days >= v.index[0]) & (days <= v.index[-1])])
        return out

    if old:
        text = subprocess.run(["git", "show", f"{OLD_COMMIT}:config/ticker_changes.yaml"],
                              cwd=ROOT, capture_output=True, text=True, check=True).stdout
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "ticker_changes.yaml"
            p.write_text(text)
            changes, reuse = refdata.load_ticker_changes(p)

        def membership(store=None, raw=False):
            m = read_membership(store, raw=True)
            return m if raw else refdata.apply_ticker_changes(m.drop(columns="orig"), changes,
                                                              reuse)

        st.read_membership = membership
    st.read_daily = daily
    if not traded:
        st.dollar_volume = lambda close, close_raw, volume: close * volume
    try:
        yield
    finally:
        st.read_daily, st.read_membership = read_daily, read_membership
        st.dollar_volume = dollar_volume


def context(old: bool = False, nyse: bool = True, traded: bool = True) -> rsr.Ctx:
    """The research panel, rebuilt from the store (never from an earlier run's cache)."""
    with tempfile.TemporaryDirectory() as tmp, data_mode(old, nyse, traded):
        rsr.CACHE = Path(tmp)
        return rsr.Ctx()


# ------------------------------------------------------------------------------ book accounting
def replay(R: np.ndarray, P: np.ndarray, rows: np.ndarray, targets: np.ndarray, lag: int,
           rf: np.ndarray, days: np.ndarray, cost: float = COST, borrow: float = BORROW) -> dict:
    """One book of target weights set at ``rows`` and traded at the close of ``rows + lag``.

    Weights are fractions of the book's current value. Between trades a position drifts with its
    price and the book's value (positions, interest on idle cash, borrow fee); ``cost`` is paid
    on |target - drifted weight| only. ``R``: daily returns (T x M), ``P``: prices used to decide
    whether a name can be traded. A name without a price keeps its value and earns nothing until
    the next rebalance sells it. ``rf``: daily T-bill return (zeros: cash earns nothing).
    Returns the weights held DURING each day, the P&L of the positions (net of borrow fee) and
    the trading cost."""
    T, M = R.shape
    R = np.nan_to_num(R, nan=0.0, posinf=0.0, neginf=0.0)
    ex = {int(r) + int(lag): j for j, r in enumerate(rows) if int(r) + int(lag) < T}
    held = np.zeros((T, M))
    gross, fee = np.zeros(T), np.zeros(T)
    w = np.zeros(M)
    for t in range(T):
        held[t] = w
        short = -w[w < 0].sum()
        idle = 1.0 - w[w > 0].sum()
        gross[t] = w @ R[t] - short * borrow
        interest = idle * rf[t] + min(idle, 0.0) * ev.FINANCING_SPREAD * days[t] / 360.0
        w = w * (1.0 + R[t]) / (1.0 + gross[t] + interest)
        if t in ex:
            tradable = np.isfinite(P[t]) & (P[t] > 0)
            new = np.where(tradable, targets[ex[t]], 0.0)
            fee[t] = cost * np.abs(new - w).sum()
            w = new
    return {"held": held, "gross": gross, "cost": fee}


def event_rows(C: np.ndarray, E: np.ndarray, z, crash, gap, ok, eidx, params: dict,
               lag: int) -> list[dict]:
    """The entries and exits of the event rule, taken from the unchanged ``sr.a2_simulate`` run on
    flat prices (its decisions depend on whether a price exists, never on its level). Per row:
    ``{"in": [(name, etf)], "out": [name]}``; a name held longer than the time stop was closed
    and reopened on that day, which is again an entry at full size."""
    T, N = C.shape
    flat_c = np.where(np.isfinite(C), 1.0, np.nan)
    flat_e = np.where(np.isfinite(E), 1.0, np.nan)
    is_open = sr.a2_simulate(flat_c, flat_e, z, crash, gap, ok, eidx, params, lag)[:, :N] > 0
    H = int(params["H"])
    age = np.zeros(N, dtype=int)
    out = []
    prev = np.zeros(N, dtype=bool)
    for t in range(T):
        now = is_open[t]
        age = np.where(now & prev, age + 1, 0)
        again = now & prev & (age % H == 0) & (age > 0)
        entries = np.nonzero((now & ~prev) | again)[0]
        sig = max(t - int(lag), 0)
        kk = eidx if eidx.ndim == 1 else eidx[sig]
        out.append({"in": [(int(i), int(kk[i])) for i in entries],
                    "out": [int(i) for i in np.nonzero(prev & ~now)[0]]})
        prev = now
    return out


def replay_events(R: np.ndarray, RE: np.ndarray, events: list[dict], size: float, rf: np.ndarray,
                  days: np.ndarray, cost: float = COST, borrow: float = BORROW) -> dict:
    """Book of the event rule: each entry buys ``size`` of the current book value of a stock and
    sells the same amount of its sector fund short; both drift until the exit. Cost on real
    trades only, fund trades netted per fund as in the original. Columns of ``held``: the stocks,
    then the sector funds."""
    T, N = R.shape
    K = RE.shape[1]
    R = np.nan_to_num(R, nan=0.0, posinf=0.0, neginf=0.0)
    RE = np.nan_to_num(RE, nan=0.0, posinf=0.0, neginf=0.0)
    held = np.zeros((T, N + K))
    gross, fee = np.zeros(T), np.zeros(T)
    s, h = np.zeros(N), np.zeros(N)          # stock and hedge weight per name
    k = np.zeros(N, dtype=int)

    def funds(h_, k_):
        return np.bincount(k_, weights=h_, minlength=K)

    for t in range(T):
        held[t, :N], held[t, N:] = s, funds(h, k)
        rh = RE[t, k]
        short = -h.sum()
        idle = 1.0 - s.sum()
        gross[t] = s @ R[t] + h @ rh - short * borrow
        interest = idle * rf[t] + min(idle, 0.0) * ev.FINANCING_SPREAD * days[t] / 360.0
        grow = 1.0 + gross[t] + interest
        s = s * (1.0 + R[t]) / grow
        h = h * (1.0 + rh) / grow
        if events[t]["in"] or events[t]["out"]:
            s_new, h_new, k_new = s.copy(), h.copy(), k.copy()
            for i in events[t]["out"]:
                s_new[i], h_new[i] = 0.0, 0.0
            for i, kk in events[t]["in"]:
                s_new[i], h_new[i], k_new[i] = size, -size, kk
            fee[t] = cost * (np.abs(s_new - s).sum()
                             + np.abs(funds(h_new, k_new) - funds(h, k)).sum())
            s, h, k = s_new, h_new, k_new
    return {"held": held, "gross": gross, "cost": fee}


def as_path(c: rsr.Ctx, held: np.ndarray, gross: np.ndarray, cost: np.ndarray,
            columns: list[str]) -> ev.BookPath:
    a = np.abs(held)
    stocks = a[:, :c.N]
    frame = pd.DataFrame(held, index=c.idx, columns=columns)
    return ev.BookPath(
        pd.Series(gross, c.idx), pd.Series(cost, c.idx),
        pd.Series(np.where(held > 0, held, 0.0).sum(axis=1), c.idx),
        pd.Series(a.sum(axis=1), c.idx), pd.Series((stocks > 1e-9).sum(axis=1), c.idx),
        ev.dominant(frame))


def book(c: rsr.Ctx, cand: str, params: dict, lag: int, rf: pd.Series,
         variant: str = "static") -> ev.BookPath:
    """One parameter set of one candidate on the whole panel with correct weights."""
    r = rf.to_numpy()
    days = pd.Series(c.idx, index=c.idx).diff().dt.days.fillna(1.0).to_numpy()
    if cand == "a2":
        pan = c.panel(variant)
        key = ("a2", variant)
        if key not in c._sig:
            c._sig[key] = sr.a2_signals(c.C, pan["ok"], c.labels_for(variant), params)
        z, crash = c._sig[key]
        eidx = c.etf_idx_static if variant == "static" else c.etf_idx_r2
        gap = c.gap if CFG["common"]["gap_screen"] else np.zeros_like(c.gap)
        events = event_rows(c.C, c.E, z, crash, gap, pan["ok"], eidx, params, lag)
        out = replay_events(c.rets[c.cols].to_numpy(dtype=float),
                            c.rets_all[c.etfs].to_numpy(dtype=float), events,
                            float(params["pos_size"]), r, days)
        return as_path(c, out["held"], out["gross"], out["cost"], [*c.cols, *c.etfs])
    rows, targets = rsr.targets_for(c, cand, params, variant)
    prices = pd.DataFrame(np.hstack([c.C, c.spy.reshape(-1, 1)])).ffill(limit=5).to_numpy()
    out = replay(c.rets.to_numpy(dtype=float), prices, rows, targets, lag, r, days)
    return as_path(c, out["held"], out["gross"], out["cost"], c.rets_cols)


# ------------------------------------------------------------------------------ walk-forward
def grid_of(cand: str) -> tuple[dict, list[dict], list[str]]:
    spec = CFG["candidates"][cand]
    combos = rsr.combos_of(spec["grid"])
    return spec, combos, [va.combo_key(cb) for cb in combos]


def walk_args(spec: dict) -> dict:
    v = CFG["validation"]
    return {"grid": spec["grid"], "train_years": v["train_years"], "test_years": v["test_years"],
            "expanding": v["expanding"], "embargo_days": v["embargo_days"],
            "selection": v["selection"], "plateau_stat": v["plateau_stat"],
            "switch_cost_bps": v["switch_cost_bps"]}


def frozen(cand: str) -> dict:
    return json.loads((OLD_RUN / rsr.spec_id(cand) / "frozen.json").read_text())


def frozen_grid_of(spec: dict, fz: dict) -> dict:
    return {k: fz["params"][k] for k in spec["grid"]}


def walk(c: rsr.Ctx, cand: str, lag: int, rf: pd.Series, frozen_params: dict,
         select_on: str = "pnl") -> dict:
    """Walk-forward on the corrected books: the yearly choice of the original rule on the earlier
    years, then the test year; from 2022 the frozen choice. ``rf`` zeros: cash earns nothing.
    ``select_on="pnl"`` chooses on profit after cost, as the original did; ``"ret"`` on the
    return including interest (reported for comparison only)."""
    spec, combos, keys = grid_of(cand)
    paths = {k: book(c, cand, {**spec["fixed"], **cb}, lag, rf)
             for k, cb in zip(keys, combos, strict=True)}

    def series(p):
        return p.ret() if select_on == "ret" else p.gross - p.cost

    ms, de = CFG["matrix_start"], CFG["dev_end"]
    M = pd.DataFrame({k: series(paths[k]).loc[ms:de] for k in keys})
    G = pd.DataFrame({k: paths[k].exposure.loc[ms:de] for k in keys})
    wf = va.walk_forward(M, combos, gross=G, **walk_args(spec))
    pieces, switch, prev = [], [], None
    for f in wf.folds.itertuples():
        i = combos.index(f.params)
        pieces.append(paths[keys[i]].loc(f.test_start, f.test_end))
        fee = 0.0
        if f.switched:
            lo = M.index.get_loc(f.test_start)
            fee = (CFG["validation"]["switch_cost_bps"] / 2 / 1e4
                   * (G.iloc[max(lo - 1, 0), prev] + G.iloc[lo, i]))
        switch.append(float(fee))
        prev = i
    hold = book(c, cand, frozen_params, lag, rf).loc(HOLD_START, None)
    path = ev.concat([*pieces, hold], [*switch, 0.0])
    if not np.allclose(series(path).loc[:DEV_END], wf.returns, atol=1e-6):
        raise SystemExit(f"{cand}: stitched path differs from the walk-forward")
    return {"path": path, "folds": wf.folds, "paths": paths, "M": M}


def original(c: rsr.Ctx, cand: str) -> dict:
    """The original accounting (share-like weights, cash earns nothing), as research_sector_
    relative.py computed it, without writing anything."""
    spec, combos, keys = grid_of(cand)
    res = {k: rsr.run_combo(c, cand, {**spec["fixed"], **cb}, 1)
           for k, cb in zip(keys, combos, strict=True)}
    ms, de = CFG["matrix_start"], CFG["dev_end"]
    M = pd.DataFrame({k: res[k]["net"][rsr.BASE] for k in keys}).loc[ms:de]
    G = pd.DataFrame({k: res[k]["exposure"] for k in keys}).loc[ms:de]
    wf = va.walk_forward(M, combos, gross=G, **walk_args(spec))
    f = rsr.run_combo(c, cand, frozen(cand)["params"], 1)
    hold = f["net"][rsr.BASE].loc[HOLD_START:]
    return {"dev": va.annual_sharpe(wf.returns), "holdout": va.annual_sharpe(hold),
            "choices": [p for p in wf.folds["params"]],
            "long_min_max": [float(f["long"].loc["2013":].min()),
                             float(f["long"].loc["2013":].max())]}


def sharpes(r: pd.Series, rf: pd.Series) -> dict:
    ex = r - rf.reindex(r.index)
    out = {}
    for tag, sel in (("dev", r.index <= DEV_END), ("holdout", r.index >= HOLD_START)):
        out[tag] = {"total": va.annual_sharpe(r[sel]), "excess": va.annual_sharpe(ex[sel])}
    return out


# ------------------------------------------------------------------------------ facts for texts
PERIODS = (("before 2010", None, "2009-12-31"), ("2010-2019", "2010-01-01", "2019-12-31"),
           ("2020 on", "2020-01-01", None))


def eligibility_change(index: pd.DatetimeIndex, before: np.ndarray, after: np.ndarray) -> dict:
    """Member-days per period that pass the price and size floor, before and after a change."""
    out = {}
    for tag, a, b in PERIODS:
        m = np.ones(len(index), dtype=bool)
        if a:
            m &= index >= pd.Timestamp(a)
        if b:
            m &= index <= pd.Timestamp(b)
        x, y = before[m], after[m]
        out[tag] = {"before": int(x.sum()), "after": int(y.sum()),
                    "become_eligible": int((y & ~x).sum()), "drop_out": int((x & ~y).sum())}
    return out


def book_steps(c: rsr.Ctx, cand: str) -> dict:
    """Corrected weights without and with interest on idle cash, on the panel ``c``."""
    rf = ev.tbill(c.idx)
    fz = frozen(cand)["params"]
    plain = walk(c, cand, 1, pd.Series(0.0, index=c.idx), fz)["path"]
    return {"plain": sharpes(plain.gross - plain.cost, rf),
            "full": sharpes(walk(c, cand, 1, rf, fz)["path"].ret(), rf)}


def label_coverage(c: rsr.Ctx, years=range(2013, 2027)) -> list[dict]:
    """Share of S&P 500 members (mid-year) left out because they have no sector label today."""
    mem = st.read_membership()
    pos = {t: i for i, t in enumerate(c.cols)}
    out = []
    for y in years:
        d = c.idx[c.idx.year == y]
        if not len(d):
            continue
        mid = d[len(d) // 2]
        on = st.members_on(mid, mem)
        priced = [t for t in on if t in pos and np.isfinite(c.C[c.idx.get_loc(mid), pos[t]])]
        no_label = [t for t in priced if c.labels[pos[t]] < 0]
        out.append({"year": int(y), "members": len(on), "with_price": len(priced),
                    "without_label": len(no_label),
                    "share_without_label": len(no_label) / max(len(priced), 1)})
    return out


def caveat_texts(cand: str, cov: dict, ex: dict, rebate: dict, repick: bool) -> list[str]:
    long_only = cand in ("b1", "b2")
    a, b = cov["2013"], cov["2021"]
    share = max(x["share_without_label"] for y, x in cov.items() if "2013" <= y <= "2021")
    out = [
        f"Stocks that later left the market are largely missing (prices for {a['with_price']} "
        f"of {a['members']} index members in 2013, {b['with_price']} of {b['members']} in "
        "2021), which flatters results.",
        f"Sector labels are today's, not those of the time; at most {share:.0%} of members with "
        "prices have none and are left out.",
        f"On the same test days all members in equal parts had Sharpe {ex['ew']:.2f} and SPY "
        f"{ex['spy']:.2f}."
        if long_only else
        f"On the same test days SPY had Sharpe {ex['spy']:.2f}.",
        "There is no earnings calendar; large overnight price jumps are screened out instead.",
    ]
    if not long_only:
        out.append(
            f"Money from short sales earns no interest here; if it earned the T-bill rate the "
            f"Sharpe would be {rebate['dev']:.2f} (since 2022: {rebate['holdout']:.2f}).")
        out.append("Short positions assume that any stock or fund can be borrowed at 0.5% a year.")
    if cand == "a2":
        out.append("Each position is 1% of the book, so most of the money sits in cash.")
    if cand == "b2":
        out.append("A deflated Sharpe near 1 does not show skill here: the book moves with the "
                   "market (beta about 1) and earned a little less than that alone explains.")
    if repick:
        out.append("The setting used since 2022 was frozen earlier; on today's corrected data the "
                   "same rule would pick another one.")
    return out


# ------------------------------------------------------------------------------ one record
def record(c: rsr.Ctx, cand: str, facts: dict, out: Path | None, log: bool) -> dict:
    sid = rsr.spec_id(cand)
    spec, combos, keys = grid_of(cand)
    old = ev.previous(sid)["summary"]
    rf = ev.tbill(c.idx)
    zero = pd.Series(0.0, index=c.idx)
    fz = frozen(cand)

    plain = walk(c, cand, 1, zero, fz["params"])                 # weights right, cash earns 0
    w = walk(c, cand, 1, rf, fz["params"])                       # final
    other = walk(c, cand, 1, rf, fz["params"], select_on="ret")  # comparison only
    path = w["path"]
    idx = path.index
    dev = idx[idx <= DEV_END]
    holdout = pd.Series((idx >= HOLD_START).astype(int), index=idx)
    oos = pd.Series(1, index=idx)
    ret = path.ret()
    ex = ret - rf[idx]

    def excess(p: ev.BookPath, a, b) -> float:
        q = p.loc(a, b)
        return va.annual_sharpe(q.ret() - rf[q.index])

    trials = [{"params": cb, "sharpe": excess(w["paths"][k], dev[0], dev[-1])}
              for k, cb in zip(keys, combos, strict=True)]
    grid_only = [t["sharpe"] for t in trials]
    frozen_grid = frozen_grid_of(spec, fz)
    r2 = book(c, cand, fz["params"], 1, rf, variant="r2")
    trials.append({"params": {**frozen_grid, "labels": "r2 (sector fund chosen by fit)"},
                   "sharpe": excess(r2, dev[0], dev[-1])})

    same = walk(c, cand, 0, rf, fz["lag0_params"])
    same_sh = sharpes(same["path"].ret(), rf)
    short = path.exposure - path.long
    rb = ex + short * rf[idx]
    rebate = {"dev": va.annual_sharpe(rb[dev]), "holdout": va.annual_sharpe(rb[HOLD_START:])}

    base = "base_a" if cand.startswith("a") else "base_b"
    bparams = {k: v for k, v in CFG["baselines"][base[-1]].items() if k != "name"}
    bpath = book(c, base, bparams, 1, rf)
    ew = rsr.bench_ew(c)
    spy = ev.tearsheet.align_benchmark(ev.benchmark("SPY"), c.idx)
    against = {}
    for tag, a, b in (("dev", dev[0], dev[-1]), ("holdout", HOLD_START, idx[-1])):
        d = idx[(idx >= a) & (idx <= b)]
        against[tag] = {"ew": va.annual_sharpe(ew[d] - rf[d]),
                        "spy": va.annual_sharpe(spy[d] - rf[d]),
                        "plain_baseline": excess(bpath, a, b),
                        "sector_fund_labels": excess(r2, a, b)}

    old_folds = json.loads((OLD_RUN / sid / "folds.json").read_text())
    new_choice = list(w["folds"]["params"])
    changed = [{"year": int(f.test_start.year), "old": o["params"], "new": p}
               for f, o, p in zip(w["folds"].itertuples(), old_folds, new_choice, strict=True)
               if o["params"] != p]
    full_train = va._col_sharpes(w["M"].iloc[:-int(CFG["validation"]["embargo_days"])]
                                 .to_numpy(dtype=float), TD)
    now_i, _ = va.select(full_train, combos, CFG["validation"]["selection"], spec["grid"],
                         CFG["validation"]["plateau_stat"])

    s = facts["steps"][cand]
    p_sh = sharpes(plain["path"].gross - plain["path"].cost, rf)
    f_sh = sharpes(ret, rf)
    b_sh, a_sh = s["book"]["plain"], s["book"]["full"]      # earlier dollar volume
    steps = [
        {"step": "old published", "dev": old["point"], "holdout": old["holdout"]["point"],
         "basis": "total return, old data handling"},
        {"step": "current price corrections and ticker changes", "dev": s["data"]["dev"],
         "holdout": s["data"]["holdout"], "basis": "total return"},
        {"step": "NYSE sessions only", "dev": s["calendar"]["dev"],
         "holdout": s["calendar"]["holdout"], "basis": "total return"},
        {"step": "weights as shares of book value, cost on real trades only",
         "dev": b_sh["dev"]["total"], "holdout": b_sh["holdout"]["total"],
         "basis": "total return, cash earns nothing"},
        {"step": "idle cash earns the T-bill rate", "dev": a_sh["dev"]["total"],
         "holdout": a_sh["holdout"]["total"], "basis": "total return"},
        {"step": "Sharpe above the T-bill", "dev": a_sh["dev"]["excess"],
         "holdout": a_sh["holdout"]["excess"], "basis": "excess return"},
        {"step": "size measured in the dollars traded at the time (final)",
         "dev": f_sh["dev"]["excess"], "holdout": f_sh["holdout"]["excess"],
         "basis": "excess return"},
    ]
    n_trials = int(CFG["programme_trials"])
    sh = ex[dev]
    compare = {
        "steps": steps,
        "old_figures_reproduced": s["old"],
        "eligible_member_days": facts["eligibility"],
        "same_close": same_sh,
        "against": against,
        "fold_choices_changed": changed,
        "frozen_choice_used_from_2022": frozen_grid,
        "choice_on_all_development_years_now": combos[now_i],
        "with_short_rebate": rebate,
        "choice_with_interest_in_the_selection_series": {
            **sharpes(other["path"].ret(), rf),
            "choices": list(other["folds"]["params"])},
        "deflated_sharpe_grid_trials_only": va.deflated_sharpe(sh, grid_only, n_trials=n_trials),
        "old_deflated_sharpe_note": facts["dsr_note"].get(cand),
        "label_coverage": facts["coverage"],
        "invested_share_old_min_max": s["calendar"]["long_min_max"],
        "invested_share_new_min_max": [float(path.long.min()), float(path.long.max())],
    }
    cov = {str(x["year"]): x for x in facts["coverage"]}
    spec_ = ev.Spec(
        id=sid, name=NAMES[cand], family="sector_relative",
        universe="S&P 500 members at each date, each compared with the other stocks of its sector",
        metric="sharpe", benchmark="SPY", selection="walk_forward",
        out_of_sample=(
            "Settings were re-chosen every year from earlier years only. The rules and short lists "
            "of settings were written by someone who knew the market history, and the years since "
            "2022 have been read before."),
        execution=("Signals use prices up to one day's close; the orders are filled at the close "
                   "of the next trading day."),
        n_trials=n_trials,
        correction=("Position sizes and trading costs now follow the book's value; data errors and "
                    "a size filter that saw later dividends are fixed; cash earns T-bills and "
                    "Sharpe is above them."),
        command="python scripts/corrections/sector_relative.py",
        caveats=caveat_texts(cand, cov, against["dev"], rebate,
                             combos[now_i] != frozen_grid),
        data_source=("Local store: Yahoo daily bars (adjusted, corrected), point-in-time S&P 500 "
                     "membership, iShares sector labels, T-bill rate FRED DTB3"),
    )
    folds = []
    for f in w["folds"].itertuples():
        k = va.combo_key(f.params)
        folds.append({
            "train": [str(f.train_start.date()), str(f.train_end.date())],
            "test": [str(f.test_start.date()), str(f.test_end.date())], "params": f.params,
            "train_metric": excess(w["paths"][k], f.train_start, f.train_end),
            "test_metric": va.annual_sharpe(ex.loc[f.test_start:f.test_end]),
            "metric": "sharpe"})
    ms = CFG["matrix_start"]
    sensitivity = {
        "metric": "sharpe", "period": [ms, CFG["dev_end"]], "axes": spec["grid"],
        "chosen": frozen_grid, "n_trials_total": n_trials,
        "rows": [{"params": cb, "is": excess(w["paths"][k], ms, CFG["dev_end"]),
                  "oos": excess(w["paths"][k], dev[0], dev[-1]), "cagr": None, "max_dd": None,
                  "trades": None} for k, cb in zip(keys, combos, strict=True)]}
    meta = {
        "config": "config/research/sector_relative.yaml",
        "costs": ("5 bp per side on real trades (target minus drifted weight); a change of "
                  "settings pays 5 bp on each book exchanged as before; borrow 0.5% a year on "
                  "shorts, taken out of the gross return (double cost doubles trading costs "
                  "only)"),
        "frozen_params": fz["params"], "selection_note": (
            "the yearly choice uses the plateau rule on the Sharpe ratio of profit after cost, "
            "without interest, as in the original research; figures shown include interest on "
            "idle cash and are measured above the T-bill"),
    }
    summary = ev.write(
        spec_, path, oos=oos, holdout=holdout, trials=trials,
        upper_bound={"point": same_sh["dev"]["excess"], "metric": "sharpe", "basis": "excess",
                     "holdout": same_sh["holdout"]["excess"],
                     "label": "same-close fill, cannot be traded"},
        bench_ew=ew, folds=folds, sensitivity=sensitivity, meta=meta, compare=compare,
        out=out, log=log)
    if log:
        rows = [{"candidate": sid, "params": {"lag": 1, "cash": "earns nothing"}, "period": p,
                 "result_sharpe": p_sh[t]["total"],
                 "note": "[sharpe, total return] comparison run, weights corrected"}
                for t, p in (("dev", "dev"), ("holdout", "holdout (read before)"))]
        rows.append({"candidate": sid, "params": bparams, "period": "dev",
                     "result_sharpe": against["dev"]["plain_baseline"],
                     "note": "[sharpe] plain baseline, same accounting"})
        rows.append({"candidate": sid, "params": {"lag": 0}, "period": "holdout (read before)",
                     "result_sharpe": same_sh["holdout"]["excess"],
                     "note": "[sharpe] same-close upper bound, not tradable"})
        ev.register(rows)
    return {"summary": summary, "compare": compare}


# ------------------------------------------------------------------------------ main
def reproduce(c: rsr.Ctx, cand: str) -> dict:
    old = ev.previous(rsr.spec_id(cand))["summary"]
    got = original(c, cand)
    for k, want in (("dev", old["point"]), ("holdout", old["holdout"]["point"])):
        if abs(got[k] - want) > 0.01:
            raise SystemExit(f"{cand} {k}: old figure {want:.4f} not reproduced ({got[k]:.4f})")
    return got


def old_dsr_note(cand: str) -> str:
    d = OLD_RUN / rsr.spec_id(cand)
    v = json.loads((d / "validation.json").read_text())
    r = pd.read_csv(d / "returns.csv", index_col=0, parse_dates=True)
    sh = list(v["trial_sharpes"].values())
    got = va.deflated_sharpe(r[r["holdout"] == 0]["ret"], n_trials=30,
                             trial_sharpe_var=float(np.var(sh)))
    want = json.loads((d / "summary.json").read_text())["deflated_sharpe"]
    return (f"old deflated Sharpe {want:.3f}, recomputed {got:.3f} from the trial Sharpes of the "
            "walk-forward window in validation.json (the audit had used the 2010-2021 column of "
            "sensitivity.json)")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dry", type=Path, help="write into this folder and register nothing")
    ap.add_argument("--only", nargs="+", choices=CANDS, default=list(CANDS))
    a = ap.parse_args()
    facts: dict = {"steps": {k: {} for k in a.only}}
    for mode, old, nyse in (("old", True, False), ("data", False, False),
                            ("calendar", False, True)):
        c = context(old, nyse, traded=False)
        for cand in a.only:
            facts["steps"][cand][mode] = (reproduce(c, cand) if mode == "old"
                                          else original(c, cand))
            print(mode, cand, {k: facts["steps"][cand][mode][k] for k in ("dev", "holdout")},
                  flush=True)
        if mode == "calendar":
            for cand in a.only:
                facts["steps"][cand]["book"] = book_steps(c, cand)
            earlier = (c.idx, c.cols, c.elig)
        del c
        gc.collect()
    c = context()
    if not (c.idx.equals(earlier[0]) and list(c.cols) == list(earlier[1])):
        raise SystemExit("the two panels differ in days or names")
    facts["eligibility"] = eligibility_change(c.idx, earlier[2], c.elig)
    print("eligible member-days", json.dumps(facts["eligibility"]), flush=True)
    facts["coverage"] = label_coverage(c)
    facts["dsr_note"] = {cand: old_dsr_note(cand) for cand in a.only}
    for cand in a.only:
        report(record(c, cand, facts, a.dry, log=a.dry is None))


def report(r: dict) -> None:
    s, c = r["summary"], r["compare"]
    h, u = s["holdout"], s["upper_bound"]
    print(f"{s['id']}: {s['point']:.3f} [{s['lo']:.2f},{s['hi']:.2f}] 2x {s['double_cost']:.3f} "
          f"holdout {h['point']:.3f} [{h['lo']:.2f},{h['hi']:.2f}] dsr {s['deflated_sharpe']:.3f} "
          f"total {s['total_sharpe']:.3f} verdict {s['verdict']} same-close {u['point']:.3f}/"
          f"{u['holdout']:.3f} daily_file {s['daily_file']} alpha {s['alpha_ann']:.4f} "
          f"t {s['alpha_t']:.2f} beta {s['beta']:.2f}")
    for st_ in c["steps"]:
        print(f"   {st_['step']:58s} dev {st_['dev']:.4f} holdout {st_['holdout']:.4f}")
    print("   choices changed:", c["fold_choices_changed"])
    print("   with short rebate:", c["with_short_rebate"])
    o = c["choice_with_interest_in_the_selection_series"]
    print("   interest in selection:", {k: o[k] for k in ("dev", "holdout")}, o["choices"])
    print("   now:", c["choice_on_all_development_years_now"], "frozen:",
          c["frozen_choice_used_from_2022"])
    print("   against:", json.dumps({k: {n: round(v, 3) for n, v in x.items()}
                                     for k, x in c["against"].items()}))
    print("   invested old", c["invested_share_old_min_max"], "new",
          c["invested_share_new_min_max"])
    print("   dsr grid only", c["deflated_sharpe_grid_trials_only"], "|",
          c["old_deflated_sharpe_note"])


if __name__ == "__main__":
    main()
