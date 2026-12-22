"""Blind re-implementation of ``pairs_vecm`` (team T7) from the text of its frozen rule.

Sources: ``docs/research/next-level/prereg/pairs_vecm.md``, the rulings Q1 to Q14 of
``docs/research/pairs/QUESTIONS.md``, CLARIFICATIONS C5 and C11. Stocks only, development period
only: no price after 2016-12-30 enters a signal or a result. The one exception is the split factor
of C11, which needs ``close`` and ``close_raw`` of the whole file (``splits.py``).

No code of the test bench or of the developer is used. The constants below repeat the frozen text
and are not to be tuned.

Run (from the repository root):
    QUANTDESK_STORE=<store> python scripts/nl/reimpl_pairs_vecm/reimpl.py select
    QUANTDESK_STORE=<store> python scripts/nl/reimpl_pairs_vecm/reimpl.py check
    QUANTDESK_STORE=<store> python scripts/nl/reimpl_pairs_vecm/reimpl.py lookahead
    QUANTDESK_STORE=<store> python scripts/nl/reimpl_pairs_vecm/reimpl.py run
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import sys
import time
import warnings
from dataclasses import asdict, dataclass, field
from itertools import combinations, product
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

REPO = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(REPO), str(REPO / "scripts" / "nl" / "data")]

import loaders_store_audit as audit  # noqa: E402
from statsmodels.tsa.stattools import adfuller  # noqa: E402

from quantdesk import store  # noqa: E402
from quantdesk.strategies.momentum_rotation import tbill_daily  # noqa: E402

CORRECTIONS = REPO / "scripts" / "nl" / "tests_mom_div" / "price_corrections.yaml"
SPLITS_PY = REPO / "scripts" / "nl" / "reimpl_mom_div" / "splits.py"

DEV_START = pd.Timestamp("2005-01-03")
DEV_END = pd.Timestamp("2016-12-30")
FIRST_COHORT = pd.Period("2004-08", freq="M")       # Q7: six cohorts run on the first day

WINDOW = 252
MIN_RAW_CLOSE = 5.0
MIN_DOLLAR_VOLUME = 20e6
DV_WINDOW = 60
ADF_P = 0.05
MAX_VAR_ORDER = 10
CV_R0, CV_R1 = 15.4943, 3.8415                      # trace test, constant, 5 per cent
Z_CRIT = 1.959963984540054                          # two-sided 5 per cent, normal
BETA_MIN, BETA_MAX = 0.2, 5.0
HL_MIN, HL_MAX = 2.0, 63.0
MAX_PAIRS, MAX_PER_STOCK = 20, 2
N_SLOTS = 6                                         # cohorts side by side, months each
PAIR_WEIGHT = 1.0 / 20.0
Z_MAX = 4.0
HALF_EXIT = 0.5
COST = 5.0 / 1e4
BORROW = 50.0 / 1e4 / 252
FINANCING_SPREAD = 0.025 / 252
MAX_MISSING = 5                                     # sessions without a price
DELIST_LONG, DELIST_SHORT = -0.30, 0.0

GRID = [{"entry": e, "exit": x, "stop": s}
        for e, x, s in product((1.5, 2.0, 2.5), ("zero", "half"), ("none", "four"))]


def cell_name(cell: dict) -> str:
    return f"e{cell['entry']:.1f}_{cell['exit']}_{cell['stop']}"


def store_root() -> Path:
    return audit.ext_root().parent


def out_dir() -> Path:
    return store_root() / "nl_reimpl" / "pairs_vecm"


# ------------------------------------------------------------------------------------- data
@dataclass
class Panel:
    """Arrays on the session calendar (date x ticker); NaN = no value."""

    dates: pd.DatetimeIndex
    tickers: list[str]
    close: np.ndarray       # adjusted close, corrected
    raw: np.ndarray         # close as traded
    dollars: np.ndarray     # dollar volume a trader saw (C11)
    rf: np.ndarray          # T-bill return earned from the previous close to this one
    col: dict[str, int] = field(init=False)

    def __post_init__(self):
        self.col = {t: k for k, t in enumerate(self.tickers)}


def load_split_module():
    spec = importlib.util.spec_from_file_location("splits_c11", SPLITS_PY)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


def apply_corrections(df: pd.DataFrame, ticker: str, rows: list[dict]) -> pd.DataFrame:
    """Frozen single-day corrections on the loaded (already cut) frame.

    ``set_return`` / ``neutral``: the close-to-close return of the date becomes the value, earlier
    adjusted closes are scaled by one constant. ``set_value``: the level of the date. ``drop_row``.
    A date that is not in the frame is skipped.
    """
    out = df
    for r in rows:
        day = pd.Timestamp(r["date"])
        if r["ticker"] != ticker or day not in out.index:
            continue
        out = out.copy()
        k = out.index.get_loc(day)
        if r["action"] in ("set_return", "neutral"):
            if k == 0:
                continue
            value = float(r["value"]) if r["action"] == "set_return" else 0.0
            scale = (out["close"].iat[k] / out["close"].iat[k - 1]) / (1.0 + value)
            out.iloc[:k, out.columns.get_loc("close")] *= scale
        elif r["action"] == "set_value":
            out.iloc[k, out.columns.get_loc("close")] = float(r["value"])
            out.iloc[k, out.columns.get_loc("close_raw")] = float(r["value"])
        elif r["action"] == "drop_row":
            out = out.drop(index=day)
        else:
            raise ValueError(f"unknown action {r['action']}")
    return out


def session_calendar() -> pd.DatetimeIndex:
    spy = pd.read_parquet(store.daily_path("SPY", store_root()), columns=["close"],
                          filters=[("date", "<=", DEV_END)])
    idx = pd.DatetimeIndex(spy.index)
    assert idx.max() <= DEV_END
    return idx


def members_on(day: pd.Timestamp) -> list[str]:
    return audit.clean_members_on(day, "sp500", recover=True, store_root=store_root())


def load_panel(tickers: list[str]) -> tuple[Panel, dict]:
    splits = load_split_module()
    rows = yaml.safe_load(CORRECTIONS.read_text())["corrections"]
    dates = session_calendar()
    close, raw, dollars = {}, {}, {}
    notes: dict = {"no_file": [], "split_unresolved": []}
    for t in tickers:
        path = store.daily_path(t, store_root())
        if not path.exists():
            notes["no_file"].append(t)
            continue
        cut = pd.read_parquet(path, columns=["close", "close_raw", "volume"],
                              filters=[("date", "<=", DEV_END)]).astype(float)
        if not len(cut):
            notes["no_file"].append(t)
            continue
        assert cut.index.max() <= DEV_END
        # C11 exception: the split factor needs close and close_raw of the whole file
        px = pd.read_parquet(path, columns=["close", "close_raw"]).astype(float)
        assert cut.index.equals(px.index[: len(cut)])
        res = splits.split_factor(px.index.to_numpy(), px["close"].to_numpy(),
                                  px["close_raw"].to_numpy(), cut["volume"].to_numpy())
        notes["split_unresolved"] += [
            {"ticker": t, "from": str(pd.Timestamp(u["from"]).date()), "share": u["share"]}
            for u in res.unresolved if pd.Timestamp(u["from"]) <= DEV_END]
        dv = cut["close_raw"] * cut["volume"] / res.factor
        fixed = apply_corrections(cut, t, rows)
        close[t] = fixed["close"]
        raw[t] = fixed["close_raw"]
        dollars[t] = dv.reindex(fixed.index)
    names = sorted(close)

    def wide(d):
        return pd.DataFrame(d).reindex(index=dates, columns=names).to_numpy(float)

    rates = pd.read_csv(store.meta_dir(store_root()) / "rates.csv", parse_dates=["date"],
                        index_col="date")["dtb3"]
    rf = tbill_daily(rates[rates.index <= DEV_END], dates).to_numpy(float)
    return Panel(dates, names, wide(close), wide(raw), wide(dollars), rf), notes


def sector_labels() -> dict[str, str]:
    u = pd.read_csv(store.meta_dir(store_root()) / "universe.csv", keep_default_na=False)
    return {t: s for t, s in zip(u["ticker"], u["sector"], strict=True) if s}


# --------------------------------------------------------------------------------- calendar
@dataclass
class Schedule:
    fill: int               # F, first session of the month
    last: int | None        # last session of the cohort; None = after the end of the data


def cohort_schedule(dates: pd.DatetimeIndex, first: pd.Period = FIRST_COHORT) -> list[Schedule]:
    """One cohort per month from ``first``. The data must end with the last session of a month."""
    month = dates.to_period("M")
    start = {}
    for i, m in enumerate(month):
        start.setdefault(m, i)
    out = []
    for m in sorted(start):
        if m < first:
            continue
        after = m + N_SLOTS
        if after in start:
            last = start[after] - 1
        elif after == month[-1] + 1:
            last = len(dates) - 1
        else:
            last = None
        out.append(Schedule(start[m], last))
    return out


# -------------------------------------------------------------------------------- statistics
def adf_pvalue(x: np.ndarray) -> float:
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", FutureWarning)
        return float(adfuller(x, maxlag=10, regression="c", autolag="BIC")[1])


def _scaled_cholesky(z: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Cholesky factor of the column-scaled Gram matrices of ``z`` (n x rows x cols).
    A singular window gets NaN."""
    g = z.transpose(0, 2, 1) @ z
    d = np.sqrt(np.einsum("nii->ni", g))
    with np.errstate(invalid="ignore", divide="ignore"):
        g = g / (d[:, :, None] * d[:, None, :])
    try:
        return np.linalg.cholesky(g), d
    except np.linalg.LinAlgError:
        low = np.full_like(g, np.nan)
        for i in range(len(g)):
            try:
                low[i] = np.linalg.cholesky(g[i])
            except np.linalg.LinAlgError:
                pass
        return low, d


def var_bic(x: np.ndarray, y: np.ndarray) -> np.ndarray:
    """BIC of VAR(p) in levels with a constant, p = 1..10, all on the same 242 days (n x 10).

    VAR(p) in levels spans the same space as constant, level of t-1 and p-1 lagged differences,
    so the models are nested and one Cholesky factor gives all of them."""
    n, length = x.shape
    lv = [x - x[:, :1], y - y[:, :1]]
    dv = [np.diff(a, axis=1) for a in (x, y)]           # dv[k][:, t-1] = change of day t
    t = np.arange(MAX_VAR_ORDER, length)
    cols = [np.ones((n, len(t))), lv[0][:, t - 1], lv[1][:, t - 1]]
    for lag in range(1, MAX_VAR_ORDER):
        cols += [dv[0][:, t - 1 - lag], dv[1][:, t - 1 - lag]]
    cols += [dv[0][:, t - 1], dv[1][:, t - 1]]
    low, d = _scaled_cholesky(np.stack(cols, axis=2))
    nobs = len(t)
    out = np.empty((n, MAX_VAR_ORDER))
    dep = d[:, -2:]
    for p in range(1, MAX_VAR_ORDER + 1):
        m = 2 * p + 1
        r = low[:, -2:, m:]
        s = (r @ r.transpose(0, 2, 1)) * (dep[:, :, None] * dep[:, None, :]) / nobs
        with np.errstate(invalid="ignore"):
            det = s[:, 0, 0] * s[:, 1, 1] - s[:, 0, 1] * s[:, 1, 0]
            out[:, p - 1] = np.log(det) + np.log(nobs) / nobs * (4 * p + 2)
    return out


def vecm_stats(x: np.ndarray, y: np.ndarray, p: int) -> dict[str, np.ndarray]:
    """Johansen and VECM of rank 1 with p-1 lagged differences, constant outside the relation,
    level of day t-1 (ruling Q1). Spread x - beta y."""
    n, length = x.shape
    k = p - 1
    lv = [x - x[:, :1], y - y[:, :1]]
    dv = [np.diff(a, axis=1) for a in (x, y)]
    t = np.arange(p, length)
    cols = [np.ones((n, len(t)))]
    for lag in range(1, k + 1):
        cols += [dv[0][:, t - 1 - lag], dv[1][:, t - 1 - lag]]
    cols += [lv[0][:, t - 1], lv[1][:, t - 1], dv[0][:, t - 1], dv[1][:, t - 1]]
    low, d = _scaled_cholesky(np.stack(cols, axis=2))
    nobs = len(t)
    m = 2 * k + 1
    r = low[:, m:, m:]
    tail = d[:, m:]
    s = (r @ r.transpose(0, 2, 1)) * (tail[:, :, None] * tail[:, None, :]) / nobs
    s11, s10, s01, s00 = s[:, :2, :2], s[:, :2, 2:], s[:, 2:, :2], s[:, 2:, 2:]
    with np.errstate(invalid="ignore", divide="ignore"):
        a = _solve2(s11, s10) @ _solve2(s00, s01)
        half = (a[:, 0, 0] + a[:, 1, 1]) / 2.0
        det = a[:, 0, 0] * a[:, 1, 1] - a[:, 0, 1] * a[:, 1, 0]
        lam1 = half + np.sqrt(np.maximum(half**2 - det, 0.0))
        lam2 = det / lam1
        trace1 = -nobs * np.log1p(-lam2)
        trace0 = -nobs * np.log1p(-lam1) + trace1
        # eigenvector (1, b) of the largest eigenvalue, from the better conditioned row
        u1, l1 = a[:, 0, 1], lam1 - a[:, 0, 0]
        u2, l2 = lam1 - a[:, 1, 1], a[:, 1, 0]
        first = np.hypot(u1, l1) >= np.hypot(u2, l2)
        b = np.where(first, l1 / u1, l2 / u2)
        v = np.stack([np.ones(n), b], axis=1)[:, :, None]
        q = (v.transpose(0, 2, 1) @ s11 @ v)[:, 0, 0]
        alpha = (s01 @ v)[:, :, 0] / q[:, None]
        sig = np.stack([s00[:, 0, 0], s00[:, 1, 1]], axis=1) - alpha**2 * q[:, None]
        se = np.sqrt(sig / (nobs * q[:, None]))
    return {"trace0": trace0, "trace1": trace1, "lam1": lam1, "lam2": lam2, "beta": -b,
            "alpha_x": alpha[:, 0], "alpha_y": alpha[:, 1], "se_x": se[:, 0], "se_y": se[:, 1]}


def _solve2(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """a^-1 b for stacks of 2 x 2 matrices; singular gives inf or NaN instead of an error."""
    det = a[:, 0, 0] * a[:, 1, 1] - a[:, 0, 1] * a[:, 1, 0]
    inv = np.empty_like(a)
    inv[:, 0, 0], inv[:, 1, 1] = a[:, 1, 1], a[:, 0, 0]
    inv[:, 0, 1], inv[:, 1, 0] = -a[:, 0, 1], -a[:, 1, 0]
    return (inv / det[:, None, None]) @ b


def apply_rules(st: dict[str, np.ndarray]) -> dict[str, np.ndarray]:
    """Steps 3 and 4 of the text: adds kappa, half_life and the pass flags."""
    with np.errstate(invalid="ignore", divide="ignore"):
        rank1 = (st["trace0"] > CV_R0) & (st["trace1"] <= CV_R1)
        beta_ok = (st["beta"] >= BETA_MIN) & (st["beta"] <= BETA_MAX)
        sig_x = np.abs(st["alpha_x"] / st["se_x"]) > Z_CRIT
        sig_y = np.abs(st["alpha_y"] / st["se_y"]) > Z_CRIT
        right = (sig_x & (st["alpha_x"] < 0)) | (sig_y & (st["alpha_y"] > 0))
        wrong = (sig_x & (st["alpha_x"] > 0)) | (sig_y & (st["alpha_y"] < 0))
        kappa = st["beta"] * st["alpha_y"] - st["alpha_x"]
        inside = (kappa > 0) & (kappa < 1)
        hl = np.where(inside, np.log(2.0) / -np.log1p(-np.where(inside, kappa, 0.5)), np.nan)
        hl_ok = inside & (hl >= HL_MIN) & (hl <= HL_MAX)
    st.update(kappa=kappa, half_life=hl, rank1=rank1,
              keep=rank1 & beta_ok & right & ~wrong & hl_ok)
    return st


def pair_statistics(x: np.ndarray, y: np.ndarray, chunk: int = 2000) -> dict[str, np.ndarray]:
    """Steps 2 to 4 for stacks of log price windows (n x 252)."""
    parts: list[dict] = []
    for a in range(0, len(x), chunk):
        xx, yy = x[a: a + chunk], y[a: a + chunk]
        bic = var_bic(xx, yy)
        order = np.argmin(np.where(np.isfinite(bic), bic, np.inf), axis=1) + 1
        got = None
        for p in np.unique(order):
            sel = np.flatnonzero(order == p)
            st = vecm_stats(xx[sel], yy[sel], int(p))
            if got is None:
                got = {key: np.full(len(xx), np.nan) for key in st}
            for key, val in st.items():
                got[key][sel] = val
        got["p"] = order.astype(float)
        parts.append(got)
    out = {key: np.concatenate([part[key] for part in parts]) for key in parts[0]}
    return apply_rules(out)


def rank_pairs(x: list[str], y: list[str], trace: np.ndarray, max_pairs: int = MAX_PAIRS,
               per_stock: int = MAX_PER_STOCK) -> list[int]:
    """Step 5: from the top by trace statistic, ties by ticker."""
    order = sorted(range(len(x)), key=lambda i: (-trace[i], x[i], y[i]))
    used: dict[str, int] = {}
    out: list[int] = []
    for i in order:
        if len(out) == max_pairs:
            break
        if used.get(x[i], 0) >= per_stock or used.get(y[i], 0) >= per_stock:
            continue
        used[x[i]] = used.get(x[i], 0) + 1
        used[y[i]] = used.get(y[i], 0) + 1
        out.append(i)
    return out


# ---------------------------------------------------------------------------------- selection
def eligible(panel: Panel, i: int, members: list[str], sectors: dict[str, str]) -> list[str]:
    """Names that pass the universe filters with data through row ``i`` (= F-1)."""
    if i < WINDOW - 1:
        return []
    out = []
    for t in sorted(set(members)):
        j = panel.col.get(t)
        if j is None or t not in sectors:
            continue
        if not np.isfinite(panel.close[i - WINDOW + 1: i + 1, j]).all():
            continue
        if not panel.raw[i, j] > MIN_RAW_CLOSE:
            continue
        dv = panel.dollars[i - DV_WINDOW + 1: i + 1, j]
        if not (np.isfinite(dv).all() and np.median(dv) > MIN_DOLLAR_VOLUME):
            continue
        out.append(t)
    return out


def formation_logs(panel: Panel, i: int, names: list[str]) -> np.ndarray:
    cols = [panel.col[t] for t in names]
    return np.log(panel.close[i - WINDOW + 1: i + 1, cols].T)


def select_cohort(panel: Panel, i: int, members: list[str], sectors: dict[str, str]
                  ) -> tuple[list[dict], list[dict], dict]:
    """Pairs of one cohort from data through row ``i``: (selected, survivors, counts)."""
    names = eligible(panel, i, members, sectors)
    counts = {"members": len(set(members)), "eligible": len(names), "pairs": 0,
              "adf_names": 0, "pairs_adf": 0, "survivors": 0, "selected": 0}
    if not names:
        return [], [], counts
    logs = formation_logs(panel, i, names)
    groups: dict[str, list[int]] = {}
    for k, t in enumerate(names):
        groups.setdefault(sectors[t], []).append(k)
    counts["pairs"] = sum(len(v) * (len(v) - 1) // 2 for v in groups.values())
    passed = np.array([adf_pvalue(logs[k]) > ADF_P for k in range(len(names))])
    counts["adf_names"] = int(passed.sum())
    pairs = [(a, b, sec) for sec, v in sorted(groups.items())
             for a, b in combinations([k for k in v if passed[k]], 2)]
    counts["pairs_adf"] = len(pairs)
    if not pairs:
        return [], [], counts
    a = np.array([q[0] for q in pairs])
    b = np.array([q[1] for q in pairs])
    assert all(names[i0] < names[i1] for i0, i1 in zip(a, b, strict=True))
    st = pair_statistics(logs[a], logs[b])
    counts["singular"] = int(np.isnan(st["trace0"]).sum())
    survivors = []
    for n in np.flatnonzero(st["keep"]):
        s = logs[a[n]] - st["beta"][n] * logs[b[n]]
        survivors.append({
            "x": names[a[n]], "y": names[b[n]], "sector": pairs[n][2], "p": int(st["p"][n]),
            "trace0": st["trace0"][n], "trace1": st["trace1"][n], "beta": st["beta"][n],
            "alpha_x": st["alpha_x"][n], "alpha_y": st["alpha_y"][n], "se_x": st["se_x"][n],
            "se_y": st["se_y"][n], "kappa": st["kappa"][n], "half_life": st["half_life"][n],
            "mu": s.mean(), "sd": s.std(ddof=1)})
    counts["survivors"] = len(survivors)
    top = rank_pairs([r["x"] for r in survivors], [r["y"] for r in survivors],
                     np.array([r["trace0"] for r in survivors]))
    selected = [{**survivors[n], "rank": k + 1} for k, n in enumerate(top)]
    counts["selected"] = len(selected)
    return selected, survivors, counts


# ------------------------------------------------------------------------------------ trading
@dataclass
class Cohort:
    fill: int
    last: int | None
    pairs: list[dict]       # x, y, beta, mu, sd


@dataclass
class Trade:
    cohort: int             # row of the cohort's fill day
    x: str
    y: str
    beta: float
    side: int               # +1: spread high, short x and long y
    signal: int             # row of the day whose z opened the trade
    entry: int
    px_x: float
    px_y: float
    sh_x: float             # signed shares
    sh_y: float
    z_entry: float
    capital: float          # cohort capital at the close before the entry
    exit: int = -1
    exit_px_x: float = np.nan
    exit_px_y: float = np.nan
    reason: str = "open"
    pnl: float = 0.0        # price result before costs and borrow
    cost: float = 0.0
    borrow: float = 0.0


@dataclass
class PairState:
    jx: int
    jy: int
    x: str
    y: str
    beta: float
    mu: float
    sd: float
    cohort: int
    last: int | None
    trade: Trade | None = None
    blocked: bool = False
    pending: str | None = None


def missing_runs(close: np.ndarray) -> np.ndarray:
    """Consecutive sessions without a close up to and including each row."""
    out = np.zeros(close.shape, dtype=np.int32)
    run = np.zeros(close.shape[1], dtype=np.int32)
    for t, row in enumerate(np.isnan(close)):
        run = np.where(row, run + 1, 0)
        out[t] = run
    return out


def simulate(panel: Panel, cohorts: list[Cohort], cell: dict) -> tuple[dict, list[Trade], list]:
    """One grid cell on one account. Returns daily arrays, trades and the price-gap cases."""
    close = panel.close
    mark = pd.DataFrame(close).ffill().to_numpy()
    gaps = missing_runs(close)
    with np.errstate(invalid="ignore", divide="ignore"):
        logc = np.log(close)
    n_days = len(panel.dates)
    daily = {k: np.full(n_days, np.nan)
             for k in ("net", "gross", "cost", "borrow", "cash", "financing", "pnl", "open")}
    trades: list[Trade] = []
    cases: list[dict] = []
    starting = {c.fill: (k, c) for k, c in enumerate(cohorts)}
    slots: list[dict | None] = [None] * N_SLOTS
    leftovers: list[PairState] = []          # positions whose cohort slot has been reset
    nav = 1.0
    first = min(starting) if starting else n_days

    for t in range(first, n_days):
        if t in starting:
            k, c = starting[t]
            old = slots[k % N_SLOTS]
            if old is not None:
                for st in old["pairs"]:
                    if st.trade is not None:
                        leftovers.append(st)
                        cases.append({"date": t, "case": "open_at_reset", "x": st.x, "y": st.y})
            states = [PairState(panel.col[p["x"]], panel.col[p["y"]], p["x"], p["y"], p["beta"],
                                p["mu"], p["sd"], c.fill, c.last) for p in c.pairs]
            slots[k % N_SLOTS] = {"capital": nav / N_SLOTS, "pairs": states}

        books = [(s, s["pairs"]) for s in slots if s is not None] + [(None, leftovers)]
        total = dict.fromkeys(("pnl", "borrow", "long", "cost"), 0.0)
        per_book = []
        for _, states in books:                           # positions held over night
            acc = dict.fromkeys(("pnl", "borrow", "long", "cost"), 0.0)
            for st in states:
                tr = st.trade
                if tr is None:
                    continue
                vx, vy = tr.sh_x * mark[t - 1, st.jx], tr.sh_y * mark[t - 1, st.jy]
                pnl = (tr.sh_x * (mark[t, st.jx] - mark[t - 1, st.jx])
                       + tr.sh_y * (mark[t, st.jy] - mark[t - 1, st.jy]))
                borrow = BORROW * (max(-vx, 0.0) + max(-vy, 0.0))
                tr.pnl += pnl
                tr.borrow += borrow
                acc["pnl"] += pnl
                acc["borrow"] += borrow
                acc["long"] += max(vx, 0.0) + max(vy, 0.0)
            per_book.append(acc)

        rf = panel.rf[t]
        cash = max(0.0, nav - sum(a["long"] for a in per_book)) * rf
        financing = max(0.0, sum(a["long"] for a in per_book) - nav) * (rf + FINANCING_SPREAD)

        for (book, states), acc in zip(books, per_book, strict=True):      # orders at close t
            capital = book["capital"] if book is not None else None
            for st in states:
                _orders(panel, st, t, cell, capital, mark, gaps, logc, acc, trades, cases)
            if book is not None:
                idle = max(0.0, capital - acc["long"]) * rf
                fin = max(0.0, acc["long"] - capital) * (rf + FINANCING_SPREAD)
                book["capital"] = capital + acc["pnl"] - acc["borrow"] + idle - fin - acc["cost"]
        leftovers = [st for st in leftovers if st.trade is not None]

        for key in total:
            total[key] = sum(a[key] for a in per_book)
        new_nav = nav + total["pnl"] - total["borrow"] + cash - financing - total["cost"]
        daily["net"][t] = new_nav / nav - 1.0
        daily["cost"][t] = total["cost"] / nav
        daily["borrow"][t] = total["borrow"] / nav
        daily["pnl"][t] = total["pnl"] / nav
        daily["cash"][t] = cash / nav
        daily["financing"][t] = financing / nav
        nav = new_nav
        held = [st for s in slots if s is not None for st in s["pairs"]] + leftovers
        held = [st for st in held if st.trade is not None]
        daily["gross"][t] = sum(abs(st.trade.sh_x * mark[t, st.jx])
                                + abs(st.trade.sh_y * mark[t, st.jy]) for st in held) / nav
        daily["open"][t] = len(held)
    return daily, trades, cases


def _orders(panel, st, t, cell, capital, mark, gaps, logc, acc, trades, cases) -> None:
    """What happens to one pair at the close of t. The signal is z of t-1."""
    z = (logc[t - 1, st.jx] - st.beta * logc[t - 1, st.jy] - st.mu) / st.sd
    seen = np.isfinite(z)
    stopped = False
    if cell["stop"] == "four" and seen:
        if abs(z) > Z_MAX:
            st.blocked = stopped = True
        elif st.blocked and abs(z) < cell["entry"]:
            st.blocked = False
    priced = np.isfinite(panel.close[t, st.jx]) and np.isfinite(panel.close[t, st.jy])
    tr = st.trade

    if tr is not None:
        gx, gy = gaps[t, st.jx], gaps[t, st.jy]
        if gx >= MAX_MISSING or gy >= MAX_MISSING:
            _delist(st, t, mark, gaps, acc, cases)
            return
        reason = st.pending
        if reason is None and st.last is not None and t >= st.last:
            reason = "end"
        if reason is None and stopped:
            reason = "stop"
        if reason is None and seen:
            if cell["exit"] == "zero":
                back = z == 0 or np.sign(z) != tr.side
            else:
                back = z * tr.side < HALF_EXIT
            reason = "exit" if back else None
        if reason is None:
            return
        if not priced:
            if st.pending is None:
                cases.append({"date": t, "case": "exit_waits", "x": st.x, "y": st.y})
            st.pending = reason
            return
        _close(st, t, mark[t, st.jx], mark[t, st.jy], reason, acc)
        return

    # flat; no entry on or after the cohort's last session
    if capital is None or (st.last is not None and t >= st.last):
        return
    if st.blocked or not seen or not cell["entry"] < abs(z) < Z_MAX:
        return
    if not priced:
        cases.append({"date": t, "case": "entry_not_made", "x": st.x, "y": st.y})
        return
    side = 1 if z > 0 else -1
    value = capital * PAIR_WEIGHT
    px_x, px_y = mark[t, st.jx], mark[t, st.jy]
    sh_x = -side * value / (1.0 + st.beta) / px_x
    sh_y = side * value * st.beta / (1.0 + st.beta) / px_y
    st.trade = Trade(st.cohort, st.x, st.y, st.beta, side, t - 1, t, px_x, px_y, sh_x, sh_y,
                     float(z), capital)
    st.trade.cost = COST * value
    acc["cost"] += st.trade.cost
    trades.append(st.trade)


def _close(st: PairState, t: int, px_x: float, px_y: float, reason: str, acc: dict) -> None:
    tr = st.trade
    cost = COST * (abs(tr.sh_x) * px_x + abs(tr.sh_y) * px_y)
    tr.cost += cost
    acc["cost"] += cost
    tr.exit, tr.exit_px_x, tr.exit_px_y, tr.reason = t, px_x, px_y, reason
    st.trade, st.pending = None, None


def _delist(st: PairState, t: int, mark, gaps, acc: dict, cases: list) -> None:
    """No price for five sessions: the dead leg at its last price (-30% long, 0% short)."""
    tr = st.trade
    px = []
    for j, sh in ((st.jx, tr.sh_x), (st.jy, tr.sh_y)):
        price = mark[t, j]
        if gaps[t, j] >= MAX_MISSING:
            hit = DELIST_LONG if sh > 0 else DELIST_SHORT
            loss = sh * price * hit
            tr.pnl += loss
            acc["pnl"] += loss
            price *= 1.0 + hit
        px.append(price)
    cases.append({"date": t, "case": "no_price_close", "x": st.x, "y": st.y})
    _close(st, t, px[0], px[1], "no_price", acc)


# ------------------------------------------------------------------------------------ pipeline
def universe_members(dates: pd.DatetimeIndex, sched: list[Schedule]) -> list[list[str]]:
    return [members_on(dates[s.fill - 1]) for s in sched]


def select_all(panel: Panel, sched: list[Schedule], members: list[list[str]],
               sectors: dict[str, str], verbose: bool = False):
    selected, survivors, counts = [], [], []
    for k, (s, mem) in enumerate(zip(sched, members, strict=True)):
        day = panel.dates[s.fill]
        sel, sur, cnt = select_cohort(panel, s.fill - 1, mem, sectors)
        selected += [{"cohort": day, **r} for r in sel]
        survivors += [{"cohort": day, **r} for r in sur]
        counts.append({"cohort": day, **cnt})
        if verbose and (k % 12 == 0 or k == len(sched) - 1):
            print(f"{day.date()} {cnt}", flush=True)
    return pd.DataFrame(selected), pd.DataFrame(survivors), pd.DataFrame(counts)


def build_cohorts(panel: Panel, sched: list[Schedule], pairs: pd.DataFrame) -> list[Cohort]:
    by_day: dict = {}
    for r in pairs.to_dict("records"):
        by_day.setdefault(r["cohort"], []).append(r)
    return [Cohort(s.fill, s.last, by_day.get(panel.dates[s.fill], [])) for s in sched]


def trades_frame(panel: Panel, trades: list[Trade]) -> pd.DataFrame:
    df = pd.DataFrame([asdict(t) for t in trades])
    if not len(df):
        return df
    days = panel.dates
    for col in ("cohort", "signal", "entry", "exit"):
        df[col] = [days[i] if i >= 0 else pd.NaT for i in df[col]]
    return df


def load_inputs(verbose: bool = True):
    start = time.time()
    dates = session_calendar()
    sched = cohort_schedule(dates)
    members = universe_members(dates, sched)
    tickers = sorted(set().union(*map(set, members)))
    panel, notes = load_panel(tickers)
    if verbose:
        print(f"panel: {len(panel.tickers)} tickers of {len(tickers)}, {len(panel.dates)} days, "
              f"{len(sched)} cohorts, {time.time() - start:.0f} s", flush=True)
    return panel, notes, sched, members, sector_labels()


def cmd_select() -> None:
    start = time.time()
    panel, notes, sched, members, sectors = load_inputs()
    selected, survivors, counts = select_all(panel, sched, members, sectors, verbose=True)
    out = out_dir()
    out.mkdir(parents=True, exist_ok=True)
    selected.to_parquet(out / "pairs.parquet", index=False)
    survivors.to_parquet(out / "survivors.parquet", index=False)
    counts.to_parquet(out / "cohorts.parquet", index=False)
    miss = [sum(t in panel.col and t not in sectors
                and np.isfinite(panel.close[s.fill - 1, panel.col[t]]) for t in mem)
            for s, mem in zip(sched, members, strict=True)]
    notes["priced_members_without_sector_mean"] = float(np.mean(miss))
    notes["select_seconds"] = round(time.time() - start)
    (out / "load_notes.json").write_text(json.dumps(notes, indent=1, default=str))
    print(counts.drop(columns="cohort").sum().to_dict())
    print(f"done in {time.time() - start:.0f} s")


def summarise(net: pd.Series, rf: pd.Series) -> dict:
    ex = net - rf
    return {"sharpe_excess": float(ex.mean() / ex.std(ddof=1) * np.sqrt(252)),
            "volatility": float(net.std(ddof=1) * np.sqrt(252)),
            "mean_excess_annual": float(ex.mean() * 252), "days": int(len(net))}


def cmd_run() -> None:
    start = time.time()
    panel, notes, sched, _, _ = load_inputs()
    out = out_dir()
    pairs = pd.read_parquet(out / "pairs.parquet")
    counts = pd.read_parquet(out / "cohorts.parquet")
    cohorts = build_cohorts(panel, sched, pairs)
    window = (panel.dates >= DEV_START) & (panel.dates <= DEV_END)
    index = panel.dates[window]
    rf = pd.Series(panel.rf[window], index=index, name="rf")
    net, cells = {}, {}
    for cell in GRID:
        name = cell_name(cell)
        daily, trades, cases = simulate(panel, cohorts, cell)
        net[name] = pd.Series(daily["net"][window], index=index)
        assert np.isfinite(net[name]).all()
        frame = trades_frame(panel, trades)
        frame.to_parquet(out / f"trades_{name}.parquet", index=False)
        inside = int(((frame["entry"] >= DEV_START)).sum())
        cells[name] = {
            "trades": inside, "trades_with_warmup": len(frame),
            "exit_reasons": frame["reason"].value_counts().to_dict(),
            "max_gross": float(np.nanmax(daily["gross"][window])),
            "mean_gross": float(np.nanmean(daily["gross"][window])),
            "max_open_pairs": int(np.nanmax(daily["open"][window])),
            "financing_days": int((daily["financing"][window] > 0).sum()),
            "price_gap_cases": [{**c, "date": str(panel.dates[c["date"]].date())}
                                for c in cases]}
    net = pd.DataFrame(net)
    net["grid_average"] = net.mean(axis=1)
    excess = net.sub(rf, axis=0)
    net.to_parquet(out / "net.parquet")
    excess.to_parquet(out / "excess.parquet")
    rf.to_frame().to_parquet(out / "rf.parquet")
    reported = counts[counts["cohort"] >= DEV_START]
    summary = {
        "candidate": "pairs_vecm", "period": [str(index[0].date()), str(index[-1].date())],
        "cells": {n: {**summarise(net[n], rf), **cells[n]} for n in cells},
        "grid_average": summarise(net["grid_average"], rf),
        "trades_mean_per_cell": float(np.mean([c["trades"] for c in cells.values()])),
        "cohorts": int(len(counts)),
        "pairs_selected": int(len(pairs)),
        "mean_pairs_per_cohort": float(counts["selected"].mean()),
        "mean_pairs_per_cohort_from_2005": float(reported["selected"].mean()),
        "pairs_passing_adf": int(counts["pairs_adf"].sum()),
        "same_company_pairs": int(sum(
            {r.x, r.y} in ({"GOOG", "GOOGL"}, {"DISCA", "DISCK"}, {"FOX", "FOXA"},
                           {"NWS", "NWSA"}, {"UA", "UAA"}) for r in pairs.itertuples())),
        "load_notes": notes, "run_seconds": round(time.time() - start)}
    (out / "summary.json").write_text(json.dumps(summary, indent=1, default=str))
    print("trades per cell:", {n: c["trades"] for n, c in cells.items()})
    print("max gross:", max(c["max_gross"] for c in cells.values()))
    print("price gap cases:", {n: len(c["price_gap_cases"]) for n, c in cells.items()})
    print(f"done in {time.time() - start:.0f} s")


# ------------------------------------------------------------------------- checks on real data
def statsmodels_pair(x: np.ndarray, y: np.ndarray) -> dict:
    """Steps 2 to 4 by statsmodels alone, for the comparison with the fast formulas."""
    from statsmodels.tsa.api import VAR
    from statsmodels.tsa.vector_ar import vecm

    data = np.column_stack([x, y])
    bic = VAR(data).select_order(maxlags=MAX_VAR_ORDER, trend="c").ics["bic"][1:]
    p = int(np.argmin(bic)) + 1
    mats = vecm._endog_matrices(data.T, None, None, p - 1, "co")
    _, dy, ylag, dx = mats
    lam = np.real(vecm._sij(dx, dy, ylag)[5])
    nobs = dy.shape[1]
    trace1 = -nobs * np.log1p(-lam[1])
    trace0 = -nobs * np.log1p(-lam[0]) + trace1
    if p > 1:
        other = vecm.coint_johansen(data, 0, p - 1)
        assert np.allclose(other.lr1, [trace0, trace1], rtol=1e-6)
    res = vecm.VECM(data, k_ar_diff=p - 1, coint_rank=1, deterministic="co").fit()
    return {"p": p, "bic": np.array(bic), "trace0": trace0, "trace1": trace1,
            "beta": -float(np.real(res.beta[1, 0])),
            "alpha_x": float(np.real(res.alpha[0, 0])),
            "alpha_y": float(np.real(res.alpha[1, 0])),
            "se_x": float(np.real(res.stderr_alpha[0, 0])),
            "se_y": float(np.real(res.stderr_alpha[1, 0])),
            "p_x": float(np.real(res.pvalues_alpha[0, 0])),
            "p_y": float(np.real(res.pvalues_alpha[1, 0]))}


def keep_by_statsmodels(s: dict) -> bool:
    rank1 = s["trace0"] > CV_R0 and s["trace1"] <= CV_R1
    sig_x, sig_y = s["p_x"] < 0.05, s["p_y"] < 0.05
    right = (sig_x and s["alpha_x"] < 0) or (sig_y and s["alpha_y"] > 0)
    wrong = (sig_x and s["alpha_x"] > 0) or (sig_y and s["alpha_y"] < 0)
    kappa = s["beta"] * s["alpha_y"] - s["alpha_x"]
    if not (rank1 and BETA_MIN <= s["beta"] <= BETA_MAX and right and not wrong):
        return False
    return 0 < kappa < 1 and HL_MIN <= np.log(2) / -np.log1p(-kappa) <= HL_MAX


def compare_windows(x: np.ndarray, y: np.ndarray) -> dict:
    """Largest relative differences and the number of different decisions on the windows."""
    fast = pair_statistics(x, y)
    bic = var_bic(x, y)
    worst: dict[str, float] = {}
    wrong_p = wrong_keep = wrong_rank = 0
    for n in range(len(x)):
        ref = statsmodels_pair(x[n], y[n])
        wrong_p += int(ref["p"] != fast["p"][n])
        wrong_keep += int(keep_by_statsmodels(ref) != bool(fast["keep"][n]))
        wrong_rank += int((ref["trace0"] > CV_R0 and ref["trace1"] <= CV_R1)
                          != bool(fast["rank1"][n]))
        if ref["p"] != fast["p"][n]:
            continue
        worst["bic"] = max(worst.get("bic", 0.0), float(np.max(np.abs(ref["bic"] - bic[n]))))
        for key in ("trace0", "trace1", "beta", "alpha_x", "alpha_y", "se_x", "se_y"):
            diff = abs(fast[key][n] - ref[key]) / max(abs(ref[key]), 1e-3)
            worst[key] = max(worst.get(key, 0.0), float(diff))
    return {"windows": len(x), "p_differs": wrong_p, "rank_differs": wrong_rank,
            "keep_differs": wrong_keep, "kept": int(fast["keep"].sum()),
            "p_above_1": int((fast["p"] > 1).sum()), "max_rel_diff": worst}


def cmd_check() -> None:
    panel, _, sched, members, sectors = load_inputs()
    out = out_dir()
    survivors = pd.read_parquet(out / "survivors.parquet")
    pairs = pd.read_parquet(out / "pairs.parquet")
    rng = np.random.default_rng(1)
    row = {panel.dates[s.fill]: (s, m) for s, m in zip(sched, members, strict=True)}

    def windows(frame):
        xs, ys = [], []
        for r in frame.itertuples():
            i = row[r.cohort][0].fill - 1
            logs = formation_logs(panel, i, [r.x, r.y])
            xs.append(logs[0])
            ys.append(logs[1])
        return np.array(xs), np.array(ys)

    anyp = []
    for day in rng.choice(list(row), size=60, replace=False):
        s, mem = row[pd.Timestamp(day)]
        names = eligible(panel, s.fill - 1, mem, sectors)
        same = [(a, b) for a, b in combinations(names, 2) if sectors[a] == sectors[b]]
        for k in rng.choice(len(same), size=10, replace=False):
            anyp.append({"cohort": pd.Timestamp(day), "x": same[k][0], "y": same[k][1]})
    report = {}
    for label, frame in (("random_pairs", pd.DataFrame(anyp)),
                         ("random_survivors", survivors.sample(400, random_state=2)),
                         ("all_selected", pairs)):
        x, y = windows(frame)
        report[label] = compare_windows(x, y)
        print(label, report[label], flush=True)
    (out / "check_statsmodels.json").write_text(json.dumps(report, indent=1))


def cmd_lookahead(cut: str = "2010-06-30") -> None:
    """Scramble every price after ``cut``; pairs and trades decided before must not change."""
    panel, _, sched, members, sectors = load_inputs()
    day = pd.Timestamp(cut)
    k = int(panel.dates.searchsorted(day, side="right")) - 1
    rng = np.random.default_rng(3)
    noisy = {}
    for name in ("close", "raw", "dollars"):
        arr = getattr(panel, name).copy()
        arr[k + 1:] *= np.exp(rng.normal(0.0, 0.3, arr[k + 1:].shape))
        noisy[name] = arr
    other = Panel(panel.dates, panel.tickers, noisy["close"], noisy["raw"], noisy["dollars"],
                  panel.rf)
    pairs = pd.read_parquet(out_dir() / "pairs.parquet")
    before = [s for s in sched if s.fill - 1 <= k]
    again, _, _ = select_all(other, before, members[: len(before)], sectors)
    saved = pairs[pairs["cohort"].isin([panel.dates[s.fill] for s in before])]
    pd.testing.assert_frame_equal(again.reset_index(drop=True), saved.reset_index(drop=True),
                                  check_dtype=False, rtol=1e-12)
    full = build_cohorts(panel, sched, pairs)
    n_trades = 0
    for cell in GRID:
        a, ta, _ = simulate(panel, full, cell)
        b, tb, _ = simulate(other, full, cell)
        np.testing.assert_array_equal(a["net"][: k + 1], b["net"][: k + 1])
        left, right = [], []
        for trades, dest in ((ta, left), (tb, right)):
            for tr in trades:
                if tr.signal <= k:                      # entry decided before the cut
                    exit_known = 0 <= tr.exit <= k + 1
                    dest.append((tr.cohort, tr.x, tr.y, tr.side, tr.entry,
                                 tr.exit if exit_known else None,
                                 tr.reason if exit_known and tr.exit <= k else None))
        assert left == right
        n_trades += len(left)
    print(f"look-ahead check at {cut}: {len(saved)} pairs and {n_trades} trades (12 cells) "
          "unchanged")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("step", choices=["select", "check", "lookahead", "run"])
    step = ap.parse_args().step
    {"select": cmd_select, "check": cmd_check, "lookahead": cmd_lookahead, "run": cmd_run}[step]()


if __name__ == "__main__":
    main()
