"""Perturbation tests for look-ahead: call the ORIGINAL strategy functions on the full data and on
data cut at (or scrambled after) a random date T, and compare everything decided up to T.

    export PYTHONDONTWRITEBYTECODE=1 QUANTDESK_STORE=<repo>/data/store
    python scripts/nl/audit/lookahead_probe.py [group ...]

Groups: pairs pullback opening qm swing resid sector vix portfolio (default: all).
Small universes and date ranges (speed); the code paths are the ones the records use. Nothing is
logged as a trial: only weights, orders and fills are compared, no performance figure of a new
configuration is computed. The results are merged into
docs/research/next-level/audit/recompute_headlines.json under "lookahead_probe" (no prices are
written). Run recompute_headlines.py first; it keeps this section on later runs.
"""

from __future__ import annotations

import contextlib
import importlib
import json
import sys
import time
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
warnings.filterwarnings("ignore")

from quantdesk import store as st  # noqa: E402

OUT = ROOT / "docs" / "research" / "next-level" / "audit" / "recompute_headlines.json"
SNAP = ROOT / "history" / "snapshots"
RNG = np.random.default_rng(7)
TOL = 1e-9
N_DATES = 6

_read_daily, _list_daily, _read_membership = st.read_daily, st.list_daily, st.read_membership


# ------------------------------------------------------------------------- store patches
@contextlib.contextmanager
def store_view(end=None, tickers=None, scramble_after=None):
    """Temporarily restrict the store (never written): ``end`` truncates every daily series,
    ``scramble_after`` keeps the calendar but multiplies all later prices and volumes by noise,
    ``tickers`` limits which names exist."""

    def read_daily(symbols, *a, **k):
        x = _read_daily(symbols, *a, **k)
        out = {}
        items = x.items() if isinstance(x, dict) else [(None, x)]
        for name, df in items:
            if end is not None:
                df = df[df.index <= pd.Timestamp(end)]
            if scramble_after is not None:
                df = scramble(df, scramble_after)
            out[name] = df
        return out if isinstance(x, dict) else out[None]

    st.read_daily = read_daily
    if tickers is not None:
        keep = set(tickers)
        st.list_daily = lambda *a, **k: [t for t in _list_daily(*a, **k) if t in keep]
    try:
        yield
    finally:
        st.read_daily, st.list_daily = _read_daily, _list_daily


def scramble(df: pd.DataFrame, after, seed: int = 11) -> pd.DataFrame:
    """Same index and NaN pattern; values after ``after`` multiplied by lognormal noise."""
    later = df.index > pd.Timestamp(after)
    if not later.any():
        return df
    out = df.copy().astype(float)
    g = np.random.default_rng(seed)
    out.loc[later] = out.loc[later].to_numpy() * np.exp(g.normal(0.0, 0.2, out.loc[later].shape))
    return out


def pick_dates(index: pd.DatetimeIndex, n: int = N_DATES, lo: float = 0.4, hi: float = 0.97):
    pos = RNG.choice(np.arange(int(len(index) * lo), int(len(index) * hi)), n, replace=False)
    return [index[i] for i in sorted(pos)]


def members_sample(n: int, a: str, b: str, seed: int = 3) -> list[str]:
    m = _read_membership()
    on = m[(m["start"] <= pd.Timestamp(b)) & (m["end"].isna() | (m["end"] > pd.Timestamp(a)))]
    names = sorted(set(on["ticker"]) & set(_list_daily()))
    g = np.random.default_rng(seed)
    return sorted(g.choice(names, min(n, len(names)), replace=False).tolist())


class Acc:
    """Accumulates the comparison of one strategy over all T."""

    def __init__(self, name: str, mode: str):
        self.name, self.mode = name, mode
        self.before, self.at, self.nonzero, self.dates, self.notes = 0.0, 0.0, 0, [], []

    def add(self, full: pd.DataFrame, part: pd.DataFrame, T):
        T = pd.Timestamp(T)
        a = full.loc[:T]
        b = part.reindex(index=a.index, columns=a.columns)
        a = a.fillna(0.0).to_numpy(dtype=float)
        b = b.fillna(0.0).to_numpy(dtype=float)
        d = np.abs(a - b)
        if len(d) > 1:
            self.before = max(self.before, float(d[:-1].max(initial=0.0)))
        self.at = max(self.at, float(d[-1].max(initial=0.0))) if len(d) else self.at
        self.nonzero += int((np.abs(a) > TOL).sum())
        self.dates.append(str(T.date()))

    def result(self) -> dict:
        r = {"strategy": self.name, "mode": self.mode, "n_dates": len(self.dates),
             "dates": self.dates, "max_abs_diff_before_T": self.before,
             "max_abs_diff_at_T": self.at, "nonzero_cells_compared": self.nonzero,
             "look_ahead_found": bool(self.before > TOL or self.at > TOL),
             "vacuous": self.nonzero == 0}
        if self.notes:
            r["notes"] = self.notes
        print(f"{self.name:38s} {self.mode:9s} dates={len(self.dates)} before={self.before:.2e} "
              f"at={self.at:.2e} nonzero={self.nonzero}", flush=True)
        return r


def meta(run: str, sid: str) -> dict:
    return json.loads((SNAP / run / sid / "meta.json").read_text())


# ------------------------------------------------------------------------------- groups
def g_pairs() -> list[dict]:
    from quantdesk.strategies import pairs_auto as pa

    uni = st.read_universe()
    mem = members_sample(400, "2008-01-01", "2015-12-31")
    sec = uni[uni["ticker"].isin(mem) & uni["sector"].isin(["Utilities", "Energy", "Financials"])]
    names = sec["ticker"].tolist()[:70] + ["EWA", "EWC", "EWG", "EWU", "XLE", "XLF", "XLU", "SPY",
                                           "GLD", "SLV"]
    end = "2015-12-31"
    out = []
    for sid in ("pairs_coint", "pairs_distance"):
        p = meta("local-2026-12", sid)["base_params"]

        def build(cut=None, scr=None, p=p):
            pa._CACHE.clear()
            with store_view(end=cut or end, tickers=names, scramble_after=scr):
                px, u, _ = pa.research_data(p, "local", "2008-01-01")
                return pa.run(px, p, universe=u).weights

        full = build()
        acc, acs = Acc(sid, "truncate"), Acc(sid, "scramble")
        for T in pick_dates(full.index, N_DATES):
            acc.add(full, build(cut=T), T)
        for T in pick_dates(full.index, 3):
            acs.add(full, build(scr=T), T)
        out += [acc.result(), acs.result()]
    return out


def g_pullback() -> list[dict]:
    from quantdesk.strategies import pullback as pb

    names = [*members_sample(150, "2010-01-01", "2018-12-31"), "SPY"]
    p = meta("local-2026-12", "pullback_stocks_st")["base_params"]
    end = "2018-12-31"
    out = []
    for label, pp in (("pullback_stocks_st", p),
                      ("pullback (unused option vol_target=0.15)", {**p, "vol_target": 0.15})):
        def build(cut=None, scr=None, pp=pp):
            pb._CACHE.clear()
            with store_view(end=cut or end, tickers=names, scramble_after=scr):
                px, u, _ = pb.research_data(pp, "local", "2009-01-01")
                return pb.run(px, pp, universe=u).weights

        full = build()
        acc, acs = Acc(label, "truncate"), Acc(label, "scramble")
        dates = pick_dates(full.index, N_DATES)
        for T in dates:
            acc.add(full, build(cut=T), T)
        for T in dates[:3]:
            acs.add(full, build(scr=T), T)
        if "vol_target" in label:            # the backfill acts where the book starts
            for T in full.index[[25, 30, 40]]:
                acc.add(full, build(cut=T), T)
        out += [acc.result(), acs.result()]
    return out


def g_opening() -> list[dict]:
    from quantdesk.strategies import opening as orb

    out = []
    cases = []
    base_us = {"market": "US", "costs": {"spread": 0.01, "slip_market": 0.005, "slip_stop": 0.01,
                                         "commission": 0.0035}}
    base_eu = {"market": "EU", "costs": {"spread": 1.5, "slip_market": 0.5, "slip_stop": 1.0,
                                         "commission": 0.0}}
    fut = {**base_eu, "costs": {"spread": 1.0, "slip_market": 0.0, "slip_stop": 0.0,
                                "commission": 0.25}}
    cases.append(("open_us_orb", "QQQ", "US", [
        {**base_us, "or_minutes": 30, "entry": "open", "stop_atr": 0.5, "exit": "target"},
        {**base_us, "or_minutes": 5, "entry": "break", "stop_atr": 0.1, "exit": "eod"}]))
    cases.append(("open_eu_orb", "^GDAXI", "EU", [
        {**base_eu, "or_minutes": 60, "entry": "either", "stop_atr": 0.5, "exit": "trail"},
        {**base_eu, "or_minutes": 15, "entry": "break", "stop_atr": 0.1, "exit": "eod"}]))
    cases.append(("orb_dax_futures", "^GDAXI", "EU", [
        {**fut, "or_minutes": 60, "entry": "either", "stop_atr": 0.5, "exit": "trail"}]))
    cols = ["side", "entry_bar", "entry", "stop", "exit", "ret_unit", "ret_risk"]
    for sid, tk, mkt, plist in cases:
        bars = st.read_intraday_1min(tk, start="2018-01-01", end="2021-12-31 23:59")
        g = orb.build_grid(bars, mkt)
        full = [orb.simulate(g, p)[cols] for p in plist]
        acc = Acc(sid, "truncate")
        for T in pick_dates(g.days, N_DATES):
            gt = orb.build_grid(bars[bars.index < T + pd.Timedelta(days=1)], mkt)
            for p, f in zip(plist, full, strict=True):
                acc.add(f, orb.simulate(gt, p)[cols], T)
        out.append(acc.result())
        # intraday: scramble every bar AFTER the entry bar of a traded day; side/entry/stop
        # must not move
        acs = Acc(sid + " (bars after entry bar scrambled)", "intraday")
        for p, f in zip(plist, full, strict=True):
            traded = f[f["side"] != 0]
            for d in traded.index[RNG.choice(len(traded), 15, replace=False)]:
                k = int(f.at[d, "entry_bar"])
                g2 = orb.Grid(**{**g.__dict__})
                i = g.days.get_loc(d)
                for name in ("Op", "H", "L", "C"):
                    a = getattr(g, name).copy()
                    a[i, k + 1:] = a[i, k + 1:] * np.exp(RNG.normal(0, 0.01, a.shape[1] - k - 1))
                    setattr(g2, name, a)
                got = orb.simulate(g2, p)
                head = ["side", "entry_bar", "entry", "stop"]
                acs.add(f.loc[[d], head], got.loc[[d], head], d)
        out.append(acs.result())
        # the day filter (holes in the session) looks at bars after the entry: count its reach
        allbars = st.read_intraday_1min(tk)
        ga = orb.build_grid(allbars, mkt)
        why = pd.Series(ga.skip_reason[~ga.valid]).value_counts()
        out.append({"strategy": sid + " (day filter)", "mode": "data",
                    "sessions_all_years": int(len(ga.days)),
                    "skipped_all_years": int((~ga.valid).sum()),
                    "skip_reasons": {str(a): int(b) for a, b in why.items()},
                    "note": "opening.py:218-224 drops a whole day for holes that occur after the "
                            "entry (first hour, session end): selection on later bars, disclosed "
                            "in KNOWN_BIASES",
                    "look_ahead_found": True, "vacuous": False})
        print(out[-1], flush=True)
    return out


def g_qm() -> list[dict]:
    from quantdesk.strategies import qullamaggie as qm

    uni = st.read_universe()
    stocks = sorted(set(uni.loc[uni["type"] == "stock", "ticker"]) & set(_list_daily()))
    g = np.random.default_rng(5)
    names = sorted(g.choice(stocks, 900, replace=False).tolist()) + ["SPY", "QQQ"]
    with store_view(tickers=names):
        panel = qm.research_data("2012-01-01")

    def cut(n):
        return qm.Panel(panel.index[:n], panel.cols, panel.O[:n], panel.H[:n], panel.L[:n],
                        panel.C[:n], panel.V[:n], panel.R[:n],
                        {k: v[:n] for k, v in panel.market.items()})

    def scr(n):
        noise = np.exp(np.random.default_rng(9).normal(0, 0.2, panel.C[n:].shape))
        arrs = {}
        for k in ("O", "H", "L", "C", "V", "R"):
            a = getattr(panel, k).copy()
            a[n:] = a[n:] * noise.astype(np.float32)
            arrs[k] = a
        return qm.Panel(panel.index, panel.cols, market=panel.market, **arrs)

    out = []
    for sid in ("qm_breakout", "qm_episodic_pivot", "qm_parabolic_short"):
        p = qm._p(meta("local-2026-12", sid)["base_params"])

        def run(pan, p=p):
            qm.clear_cache()
            s = qm.simulate(pan, p)
            W = np.zeros((len(pan.index), len(pan.cols)))
            for t, a in s["weights"].items():
                W[t, a[:, 0].astype(int)] = a[:, 1]
            f = pd.DataFrame(W, index=pan.index, columns=pan.cols)
            f["_ret"] = s["returns"]
            return f, s

        full, sim = run(panel)
        acc, acs = Acc(sid, "truncate"), Acc(sid, "scramble")
        for k, T in enumerate(pick_dates(panel.index, N_DATES)):
            n = panel.index.get_loc(T) + 1
            acc.add(full, run(cut(n))[0], T)
            if k < 3:
                acs.add(full, run(scr(n))[0], T)
        # fills sized with the same-day close of open positions (gross cap) and same-close entries
        capped = same_close = 0
        for q in sim["trades"] + sim["open"]:
            want = min(p["risk_pct"] / (q["risk"] / q["px"]), p["pos_cap"])
            capped += int(q["w0"] < want - 1e-9)
            same_close += int(bool(q.get("closed_entry")))
        acc.notes.append({"trades": len(sim["trades"]) + len(sim["open"]),
                          "trades_sized_by_gross_cap": capped,
                          "trades_filled_at_signal_close": same_close})
        out += [acc.result(), acs.result()]
        out[-2]["notes"] = acc.notes
    return out


def g_swing() -> list[dict]:
    rms = importlib.import_module("research_momentum_swing")
    out = []
    for universe, sid in (("sp500", "swing_sp500"), ("ndx100", "swing_ndx100")):
        frozen = json.loads((SNAP / "local-2026-12-14" / sid / "frozen.json").read_text())["frozen"]
        mem = rms.membership(universe)
        names = sorted(set(mem["ticker"]) & set(_list_daily()))
        g = np.random.default_rng(13)
        names = sorted(g.choice(names, min(220, len(names)), replace=False).tolist())
        names += ["SPY", "QQQ"]
        end = "2019-12-31"

        def run(cut, universe=universe, frozen=frozen, names=names):
            with store_view(tickers=names):
                ctx = rms.Ctx(universe, str(pd.Timestamp(cut).date()))
            res = ctx.run(frozen)
            f = pd.DataFrame({k: res[k] for k in ("ret", "ret_bench_idle", "exposure")})
            f["n_pos"] = res["n_pos"]
            return f

        full = run(end)
        acc = Acc(sid, "truncate")
        for T in pick_dates(full.index, N_DATES):
            acc.add(full, run(T), T)
        out.append(acc.result())
    return out


def g_resid() -> list[dict]:
    from quantdesk.strategies import residual_reversal as rr

    rm = importlib.import_module("research_meanrev")
    cfg = yaml.safe_load((ROOT / "config" / "strategies.yaml").read_text())
    s = next(x for x in cfg["strategies"] if x["id"] == "resid_reversal_sp500")
    p = {**rr.DEFAULTS, **s["params"], **s["research_local"].get("params", {})}
    mem = members_sample(160, "2010-01-01", "2018-12-31")
    names = [*mem, p["market"], *p["sector_etfs"], p["vix"]]
    end = "2018-12-31"

    def build(cut=None, scr=None):
        with store_view(end=cut or end, tickers=names, scramble_after=scr):
            close, open_, cols, elig, _ = rm.b_data(p, "2009-01-01")
        fac = close[[c for c in [p["market"], *p["sector_etfs"]] if c in close.columns]]
        prep = rr.prepare(close[cols], fac, p, open_.reindex(columns=cols))
        res = rr.build(prep, {**p, "variant": "b1"}, elig,
                       close[p["market"]].to_numpy(dtype=float),
                       close[p["vix"]].to_numpy(dtype=float))
        W = pd.DataFrame(res["W"], index=close.index, columns=cols)
        W["_mkt"] = res["Wm"]
        return W

    full = build()
    acc, acs = Acc("resid_reversal_sp500", "truncate"), Acc("resid_reversal_sp500", "scramble")
    dates = pick_dates(full.index, N_DATES)
    for T in dates:
        acc.add(full, build(cut=T), T)
    for T in dates[:3]:
        acs.add(full, build(scr=T), T)
    return [acc.result(), acs.result()]


def g_sector() -> list[dict]:
    from quantdesk.strategies import residual_reversal as rr
    from quantdesk.strategies import sector_relative as sr

    rm = importlib.import_module("research_meanrev")
    rs = importlib.import_module("research_sector_relative")
    cfg = yaml.safe_load((ROOT / "config" / "strategies.yaml").read_text())
    s = next(x for x in cfg["strategies"] if x["id"] == "resid_reversal_sp500")
    rrp = {**rr.DEFAULTS, **s["params"]}
    mem = members_sample(330, "2011-01-01", "2018-12-31")
    names = [*mem, rrp["market"], *rrp["sector_etfs"], rrp["vix"]]
    uni = pd.read_csv(st.meta_dir() / "universe.csv").set_index("ticker")["sector"]
    end = "2018-12-31"

    def ctx(cut=None, scr=None):
        """The fields of ``research_sector_relative.Ctx``, built without its cache file."""
        with store_view(end=cut or end, tickers=names, scramble_after=scr):
            close, open_, cols, elig, info = rm.b_data(rrp, "2010-01-01")
            vol = st.read_daily(cols, fields=("close", "volume"), start="2010-01-01")
        fac = close[[c for c in [rrp["market"], *rrp["sector_etfs"]] if c in close.columns]]
        prep = rr.prepare(close[cols], fac, rrp, open_.reindex(columns=cols))
        c = rs.Ctx.__new__(rs.Ctx)
        dv = (vol["close"] * vol["volume"]).reindex(index=close.index, columns=cols)
        c.dv = dv.rolling(60, min_periods=40).median().to_numpy()
        c.close_df, c.cols, c.elig, c.info = close, cols, elig, info
        c.gap, c.choice, c.etf_secs, c.rrp = prep["gap"], prep["choice"], prep["sectors"], rrp
        c.idx, c.mk = close.index, rrp["market"]
        C0 = close[cols].to_numpy(dtype=float)
        c.C = np.where(C0 > 0, C0, np.nan)
        c.spy = close[c.mk].to_numpy(dtype=float)
        c.T, c.N = c.C.shape
        c.sector_names = sorted(x for x in uni.dropna().unique() if x != "Other")
        lab = np.array([c.sector_names.index(uni.get(x)) if uni.get(x) in c.sector_names else -1
                        for x in cols])
        c.labels = lab
        c.labels_r2 = np.where(c.choice >= 0, c.choice, -1)
        c.etfs = [e for e in c.etf_secs if e in close.columns]
        ex = close[c.etfs]
        c.E = ex.where(ex > 0).to_numpy(dtype=float)
        c.etf_idx_static = np.array([
            c.etfs.index(sr.SECTOR_ETF[c.sector_names[g]])
            if g >= 0 and sr.SECTOR_ETF[c.sector_names[g]] in c.etfs else -1 for g in lab])
        c.etf_idx_r2 = np.where(c.choice >= 0, c.choice, -1)
        c.rows = sr.month_end_rows(c.idx)
        c._panel, c._sig = {}, {}
        return c

    cands = {"b2": "sector_rel_resid_mom", "b1": "sector_rel_high_leaders",
             "a1": "sector_rel_reversal_monthly", "a3": "sector_rel_reversal_conditioned",
             "a2": "sector_rel_reversal_event"}

    def weights(c, cand):
        spec = rs.CFG["candidates"][cand]
        p = {**spec["fixed"], **{k: v[0] for k, v in spec["grid"].items()}}
        if cand == "a2":
            z, crash = sr.a2_signals(c.C, c.panel("static")["ok"], c.labels, p)
            W = sr.a2_simulate(c.C, c.E, z, crash, c.gap, c.panel("static")["ok"],
                               c.etf_idx_static, p, 1)
            return pd.DataFrame(W, index=c.idx, columns=[*c.cols, *c.etfs])
        rows, tg = rs.targets_for(c, cand, p)
        W = sr.hold_weights(np.hstack([c.C, c.spy.reshape(-1, 1)]), rows, tg, 1)
        return pd.DataFrame(W, index=c.idx, columns=[*c.cols, c.mk])

    full_c = ctx()
    full = {k: weights(full_c, k) for k in cands}
    accs = {k: Acc(v, "truncate") for k, v in cands.items()}
    scrs = {k: Acc(v, "scramble") for k, v in cands.items()}
    dates = pick_dates(full_c.idx, N_DATES)
    for i, T in enumerate(dates):
        c = ctx(cut=T)
        for k in cands:
            accs[k].add(full[k], weights(c, k), T)
        if i < 3:
            c = ctx(scr=T)
            for k in cands:
                scrs[k].add(full[k], weights(c, k), T)
    out = [a.result() for a in accs.values()] + [a.result() for a in scrs.values()]
    # label availability: today's sector file versus point-in-time membership
    rows = []
    m = _read_membership()
    files = set(_list_daily())
    current = set(m.loc[m["end"].isna(), "ticker"])
    for y in (2010, 2013, 2017, 2021):
        d = pd.Timestamp(f"{y}-06-30")
        on = set(m.loc[(m["start"] <= d) & (m["end"].isna() | (m["end"] > d)), "ticker"]) & files
        lab_ok = {t for t in on if isinstance(uni.get(t), str) and uni.get(t) != "Other"}
        left, stay = on - current, on & current
        rows.append({"year": y, "priced_members": len(on), "left_later": len(left),
                     "left_later_without_label": len(left - lab_ok), "still_members": len(stay),
                     "still_members_without_label": len(stay - lab_ok)})
    out.append({"strategy": "sector_rel (static labels)", "mode": "data", "label_coverage": rows,
                "look_ahead_found": True, "vacuous": False})
    print(rows, flush=True)
    return out


def g_vix() -> list[dict]:
    from quantdesk import vix_signals as vs

    cfg = yaml.safe_load((ROOT / "config" / "research" / "vix.yaml").read_text())
    base = pd.read_csv(SNAP / "local-2026-12-14" / "mom_rot_ndx100" / "returns.csv",
                       index_col="date", parse_dates=["date"])["ret"]
    panel, _ = vs.load_panel()

    def combos(grid):
        import itertools
        return [dict(zip(grid, v, strict=True)) for v in itertools.product(*grid.values())]

    specs = [("overlay o1", "o1", cfg["overlays"]["o1"]),
             ("overlay o2", "o2", cfg["overlays"]["o2"]),
             ("overlay o3", "o3", cfg["overlays"]["o3"]),
             ("vix_term_regime", "s1", cfg["standalone"]["s1"]),
             ("vix_spike_spy", "s2", cfg["standalone"]["s2"]),
             ("vix_vrp_spy", "s3", cfg["standalone"]["s3"])]

    def w(rule, sc, pan, ret):
        frames = {}
        for i, c in enumerate(combos(sc["grid"])):
            d = vs.decided(rule, pan, c, 1, ret=ret, cfg=sc)
            frames[f"c{i}"] = vs.held(d, fill=-7.0)
        return pd.DataFrame(frames)

    out = []
    for name, rule, sc in specs:
        full = w(rule, sc, panel, base)
        acc, acs = Acc(name, "truncate"), Acc(name, "scramble")
        dates = pick_dates(full.index, N_DATES)
        for i, T in enumerate(dates):
            pan_t, _ = vs.load_panel(end=T)
            acc.add(full, w(rule, sc, pan_t, base.loc[:T]), T)
            if i < 3:
                b2 = scramble(base.to_frame(), T)["ret"]
                acs.add(full, w(rule, sc, scramble(panel, T), b2), T)
        out += [acc.result(), acs.result()]
    return out


def g_portfolio() -> list[dict]:
    from quantdesk import portfolio as pf

    rp = importlib.import_module("research_portfolio")
    rets, oos, _, _ = rp.load_components()

    def build(cut=None, scr=None):
        r = {k: (v.loc[:cut] if cut is not None else v) for k, v in rets.items()}
        o = {k: (v.loc[:cut] if cut is not None else v) for k, v in oos.items()}
        if scr is not None:
            r = {k: scramble(v.to_frame(), scr).iloc[:, 0] for k, v in r.items()}
        R = pf.component_matrix(r, o)
        out = {}
        for sid, (scheme, members) in rp.SCHEMES.items():
            book = pf.run_book(R, pf.target_weights(R, scheme, members), 5.0)
            f = book["weights"].copy()
            f["_ret"] = book["ret"]
            f["_lev"] = pf.leverage_path(book["ret"], book["active"], book["ret"])
            out[sid] = f
        return pd.concat(out, axis=1)

    full = build()
    name = "portfolio_multi (P1-P3)"
    acc, acs = Acc(name, "truncate"), Acc(name, "scramble")
    dates = pick_dates(full.index, N_DATES)
    for T in dates:
        acc.add(full, build(cut=T), T)
    for T in dates[:3]:
        acs.add(full, build(scr=T), T)
    return [acc.result(), acs.result()]


def g_folds() -> list[dict]:
    """Walk-forward choice: overwrite every return from a fold's test start on and check that the
    choices up to that fold stay the same. Synthetic returns, no strategy performance."""
    from itertools import product

    from quantdesk import validation as va

    rng = np.random.default_rng(1)
    grid = {"a": [1, 2, 3], "b": [1, 2, 3]}
    combos = [{"a": a, "b": b} for a, b in product(*grid.values())]
    idx = pd.bdate_range("2004-01-01", "2021-12-31")
    m = pd.DataFrame(rng.normal(0, 0.01, (len(idx), len(combos))), index=idx,
                     columns=[va.combo_key(c) for c in combos])
    res = []
    for sel, expanding in product(("plateau", "best"), (False, True)):
        kw = dict(grid=grid, selection=sel, expanding=expanding)
        base = va.walk_forward(m, combos, **kw).folds
        bad = 0
        for k, row in base.iterrows():
            other = m.copy()
            mask = other.index >= row["test_start"]
            other.loc[mask] = rng.normal(0, 0.05, (int(mask.sum()), len(combos)))
            new = va.walk_forward(other, combos, **kw).folds
            bad += int(any(new.params.iloc[i] != base.params.iloc[i] for i in range(k + 1)))
        res.append({"strategy": f"validation.walk_forward ({sel}, expanding={expanding})",
                    "mode": "scramble test folds (synthetic)", "n_folds": len(base),
                    "folds_with_changed_choice": bad})
    return res


GROUPS = {"pairs": g_pairs, "pullback": g_pullback, "opening": g_opening, "qm": g_qm,
          "swing": g_swing, "resid": g_resid, "sector": g_sector, "vix": g_vix,
          "portfolio": g_portfolio, "folds": g_folds}


def main(argv: list[str]) -> None:
    names = argv or list(GROUPS)
    doc = json.loads(OUT.read_text()) if OUT.exists() else {}
    probe = doc.get("lookahead_probe", {})
    for n in names:
        t0 = time.time()
        seed = 7 + list(GROUPS).index(n)
        RNG.bit_generator.state = np.random.default_rng(seed).bit_generator.state
        try:
            probe[n] = GROUPS[n]()
        except Exception as e:                      # report, never hide
            probe[n] = [{"strategy": n, "error": f"{type(e).__name__}: {e}"}]
            import traceback
            traceback.print_exc()
        print(f"-- {n} done in {time.time() - t0:.0f}s", flush=True)
        doc = json.loads(OUT.read_text()) if OUT.exists() else {}
        doc["lookahead_probe"] = {**doc.get("lookahead_probe", {}), n: probe[n]}
        OUT.write_text(json.dumps(doc, indent=1, default=str) + "\n")


if __name__ == "__main__":
    main(sys.argv[1:])
