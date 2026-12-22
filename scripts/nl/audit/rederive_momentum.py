"""Independent re-implementation of the five momentum / rotation paper books (audit task A).

Written from text only (config/paper.yaml, docs/STRATEGIES.md 3f and 5, docs/research/realism-lag1.md,
the records' meta.json, config/research/momentum_rotation.yaml). Plain pandas/numpy, no quantdesk
import. FIRST_PASS holds the rule as read from the text; its comparison was saved before any
original code was opened. SECOND_PASS adds the details taken from the original code (each is
marked "from code" below); the script then attributes the differences, checks the data of every
held stock spell and shifts the rebalance day (diagnosis only, nothing is chosen).

Run:  QUANTDESK_STORE=/path/to/data/store python scripts/nl/audit/rederive_momentum.py
"""
# ruff: noqa: E501
from __future__ import annotations

import json
import os
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[3]
STORE = Path(os.environ.get("QUANTDESK_STORE", ROOT / "data" / "store"))
OUT = ROOT / "docs" / "research" / "next-level" / "audit" / "rederive_momentum.json"
SNAP = ROOT / "history" / "snapshots"
RUN_LAG1, RUN_LAG0 = "local-2026-12-21-lag1", "local-2026-12-14"
LAST_DAY = pd.Timestamp("2026-12-11")
COST = 0.0005
ANN = 252

SECTOR_ETFS = ("XLK XLF XLE XLV XLY XLP XLI XLU XLB XLRE XLC SMH SOXX XBI IBB KRE ITB XHB XRT "
               "OIH GDX IYT IYR KBE XME XOP").split()

BOOKS = {
    "mom_rot_ndx100": dict(universe="ndx100", start="2007-03-01", signal="mom_6_1", top_n=5,
                           weighting="equal", buffer=1.0),
    "mom_rot_sp500": dict(universe="sp500", start="2002-01-01", signal="mom_6_1", top_n=5,
                          weighting="inv_vol", buffer=1.0),
    "mom_rot_sectors": dict(universe="sectors", start="2002-01-01", signal="mom_6", top_n=3,
                            weighting="equal", buffer=2.0),
    "dual_momentum_etf": dict(universe="gem", start="2005-01-01", signal="voladj_12", top_n=1,
                              weighting="equal", buffer=1.0, abs_lookback=126, defensive="AGG"),
}
COMPONENTS = ["mom_rot_ndx100", "mom_rot_sp500", "meanrev_etf_opt"]

# Rule details as read from the text (first pass).
FIRST_PASS = dict(
    member_end_exclusive=True,   # end date in the membership file = first day no longer a member
    cost_day="next",             # cost of a trade at close f is charged in the return of f+1
    partial_month_rebalance=False,
    first_decision="month_end_on_or_after_start",
    ffill_signal_prices=False,   # a missing price on an endpoint -> no score
    vol_min_periods=63,
)

# The details that had to be taken from the original code (quantdesk/strategies/
# momentum_rotation.py, signals.py, universes.py, portfolio.py, config/ticker_changes.yaml).
SECOND_PASS = dict(
    FIRST_PASS,
    lag_mode="signal_previous_day",  # lag 1: decide on month end - 1, fill AT the month end
    cost_day="same",                 # cost booked on the fill day
    apply_renames=True,              # sp500/ndx100 labels through config/ticker_changes.yaml
    gap_returns="drop",              # pct_change(fill_method=None): move across a price gap is lost
    vol_min_periods=40,              # inverse-volatility weights (voladj signal: 50)
    voladj_min_periods=50,
    partial_month_rebalance=True,    # 11 Dec 2026, the last bar, counts as a month end
    core_union_calendar=True,        # lag-0 core: union calendar of all five P2 components
    core_like_code=True,             # core: a component is 0 (not absent) on union days without its
                                     # own row; the 252-day window counts calendar rows
)
FIRST_PASS.update(lag_mode="fill_next_day", apply_renames=False, gap_returns="ffill",
                  voladj_min_periods=63, core_union_calendar=False, core_like_code=False)


# ------------------------------------------------------------------ data

def load_prices(tickers):
    cal = pd.read_parquet(STORE / "daily" / "SPY.parquet").index
    cal = cal[cal <= LAST_DAY]
    cols = {"close": {}, "close_raw": {}, "volume": {}}
    for t in sorted(set(tickers)):
        f = STORE / "daily" / f"{t}.parquet"
        if not f.exists():
            continue
        d = pd.read_parquet(f, columns=["close", "close_raw", "volume"])
        d = d[~d.index.duplicated()].reindex(cal)
        for k in cols:
            cols[k][t] = d[k]
    return {k: pd.DataFrame(v, index=cal) for k, v in cols.items()}


def load_membership(name, renames=False):
    m = pd.read_csv(STORE / "meta" / f"{name}_membership.csv", parse_dates=["start", "end"],
                    keep_default_na=False, na_values=[""])
    return rename(m) if renames else m


def rename(m):
    """config/ticker_changes.yaml: drop the ranges of reused symbols, then give the part of a
    membership interval inside [from, to) the symbol the store serves."""
    cfg = yaml.safe_load((ROOT / "config" / "ticker_changes.yaml").read_text())
    far = pd.Timestamp("2200-01-01")
    rows = [(r.ticker, r.start, far if pd.isna(r.end) else r.end) for r in m.itertuples()]

    def split(rows, sym, lo, hi, new):
        out = []
        for t, s, e in rows:
            if t != sym:
                out.append((t, s, e))
                continue
            a, b = max(s, lo), min(e, hi)
            if s < lo:
                out.append((t, s, min(e, lo)))
            if e > hi:
                out.append((t, max(s, hi), e))
            if a < b and new is not None:
                out.append((new, a, b))
        return out

    for c in cfg.get("symbol_reuse") or []:
        rows = split(rows, c["ticker"], pd.Timestamp(c["from"]), pd.Timestamp(c["to"]), None)
    for c in cfg.get("changes") or []:
        rows = split(rows, c["old"], pd.Timestamp(c["from"]), pd.Timestamp(c["to"]), c["new"])
    out = pd.DataFrame(rows, columns=["ticker", "start", "end"])
    out["end"] = out["end"].where(out["end"] < far)
    return out.sort_values(["ticker", "start"]).reset_index(drop=True)


def member_matrix(mem, cal, cols, end_exclusive=True, excluded=()):
    """Boolean day x ticker. `excluded` = (ticker, from, to) ranges (to exclusive) made ineligible."""
    pos = {t: i for i, t in enumerate(cols)}
    out = np.zeros((len(cal), len(cols)), dtype=bool)
    for r in mem.itertuples():
        if r.ticker not in pos:
            continue
        m = cal >= r.start
        if pd.notna(r.end):
            m &= (cal < r.end) if end_exclusive else (cal <= r.end)
        out[m, pos[r.ticker]] = True
    for t, lo, hi in excluded:
        if t in pos:
            out[(cal >= pd.Timestamp(lo)) & (cal < pd.Timestamp(hi)), pos[t]] = False
    return out


def cash_daily(cal):
    """T-bill return of day t: rate observed on the previous trading day, act/360 over calendar days.
    (Day count read off the first three rows of the records' returns.csv, not off the code.)"""
    r = pd.read_csv(STORE / "meta" / "rates.csv", parse_dates=["date"]).set_index("date")["dtb3"]
    r = r.reindex(r.index.union(cal)).ffill().reindex(cal)
    days = pd.Series(cal, index=cal).diff().dt.days
    return (r.shift(1) / 100.0 * days / 360.0).fillna(0.0).to_numpy()


# ------------------------------------------------------------------ signals and selection

class Panel:
    def __init__(self, px, opt):
        self.px = px
        self.cal = px["close"].index
        self.cols = list(px["close"].columns)
        p = px["close"]
        pf = p.ffill()
        rets = (pf if opt["gap_returns"] == "ffill" else p).pct_change(fill_method=None)
        self.ret = rets.fillna(0.0).to_numpy()
        self.has = p.notna().to_numpy()
        q = pf.where(pf.notna()) if opt["ffill_signal_prices"] else p
        vol = rets.rolling(63, min_periods=opt["vol_min_periods"]).std()
        vol_sig = rets.rolling(63, min_periods=opt["voladj_min_periods"]).std()
        self.vol = vol.to_numpy()
        self.sig = {
            "mom_6_1": (q.shift(21) / q.shift(126) - 1).to_numpy(),
            "mom_6": (q / q.shift(126) - 1).to_numpy(),
            "voladj_12": ((q / q.shift(252) - 1) / vol_sig).to_numpy(),
        }
        self.q = q.to_numpy()


def month_end_positions(cal, start, partial):
    s = pd.Series(np.arange(len(cal)), index=cal)
    last = s.groupby(cal.to_period("M")).max().to_numpy()
    if not partial:   # the sample ends inside December 2026: not a month end
        last = last[last < len(cal) - 1]
    return [int(i) for i in last if cal[i] >= pd.Timestamp(start)]


def decide(panel, cfg, i, elig, held, cash):
    """Target weights (dict column -> weight) from data up to and including day i."""
    cols = panel.cols
    score = panel.sig[cfg["signal"]][i]
    idx = [j for j in np.flatnonzero(elig) if np.isfinite(score[j]) and panel.has[i, j]]
    if cfg["universe"] == "gem":
        cand = [j for j in idx if cols[j] != cfg["defensive"]]
    else:
        cand = idx
    ranked = sorted(cand, key=lambda j: (-score[j], cols[j]))
    n = cfg["top_n"]
    if cfg["buffer"] > 1.0 and held:
        band = set(ranked[: int(round(n * cfg["buffer"]))])
        keep = [j for j in ranked if j in held and j in band][:n]
        chosen = keep + [j for j in ranked if j not in keep][: n - len(keep)]
    else:
        chosen = ranked[:n]
    if not chosen:
        return {}, set()
    if cfg["weighting"] == "inv_vol":
        iv = np.array([1.0 / panel.vol[i, j] for j in chosen])
        iv = np.where(np.isfinite(iv), iv, np.nanmean(iv) if np.isfinite(iv).any() else 1.0)
        w = iv / iv.sum() * (len(chosen) / n)
    else:
        w = np.full(len(chosen), 1.0 / n)
    target = {j: float(x) for j, x in zip(chosen, w, strict=True)}
    if cfg.get("abs_lookback"):
        look = cfg["abs_lookback"]
        hurdle = float(np.prod(1.0 + cash[i - look + 1: i + 1]) - 1.0)
        d = cols.index(cfg["defensive"])
        out = {}
        for j, x in target.items():
            own = panel.q[i, j] / panel.q[i - look, j] - 1.0
            k = j if (np.isfinite(own) and own > hurdle) else d
            if k == d and not panel.has[i, d]:
                continue
            out[k] = out.get(k, 0.0) + x
        target = out
    return target, set(chosen)


def fills_for(panel, cfg, elig, cash, opt, lag, offset=0):
    """{fill day position: target}. "Offset" shifts the trading schedule by trading days after
    the month end; the offset-0 schedule of the records trades at the month end (second pass)."""
    ends = month_end_positions(panel.cal, cfg["start"], opt["partial_month_rebalance"])
    out, held = {}, set()
    for i in ends:
        if opt["lag_mode"] == "fill_next_day":
            info = i + offset
            fill = info + lag
        else:
            fill = i + offset
            info = fill - lag
        if fill >= len(panel.cal) or info >= len(panel.cal):
            continue
        out[fill], held = decide(panel, cfg, info, elig[info], held, cash)
    return out


# ------------------------------------------------------------------ engine

def simulate(panel, fills, start, cash, cost, opt):
    """Drifting weights; fills = {day position: target traded at that day's close}."""
    cal = panel.cal
    i0 = int(np.searchsorted(cal, pd.Timestamp(start)))
    n = len(panel.cols)
    w = np.zeros(n)
    pending = None
    rows, holdings = [], []
    for i in range(i0, len(cal)):
        fee = 0.0
        if pending is not None:          # "next": traded at the previous close, charged today
            fee = cost * np.abs(pending - w).sum()
            turnover = np.abs(pending - w).sum()
            w = pending
            pending = None
        else:
            turnover = 0.0
        r = panel.ret[i]
        nz = np.flatnonzero(w)
        gross = float(w[nz] @ r[nz]) + (1.0 - float(w[nz].sum())) * cash[i]
        net = gross - fee
        rows.append((net, gross, float(np.abs(w).sum()), len(nz), turnover))
        holdings.append([(int(j), float(w[j]), float(w[j] * r[j])) for j in nz])
        w = w.copy()
        w[nz] = w[nz] * (1.0 + r[nz]) / (1.0 + gross)
        if i in fills:
            tgt = np.zeros(n)
            for j, x in fills[i].items():
                tgt[j] = x
            if opt["cost_day"] == "same" and rows:
                fee_now = cost * np.abs(tgt - w).sum()
                net0, g0, e0, p0, _ = rows[-1]
                rows[-1] = (net0 - fee_now, g0, e0, p0, np.abs(tgt - w).sum())
                w = tgt
            else:
                pending = tgt
    out = pd.DataFrame(rows, columns=["ret", "ret_gross", "exposure", "n_pos", "turnover"], index=cal[i0:])
    return out, holdings


class Books:
    def __init__(self, opt):
        self.opt = opt
        self.mem = {k: load_membership(k, opt["apply_renames"]) for k in ("ndx100", "sp500")}
        need = set(SECTOR_ETFS) | {"SPY", "EFA", "AGG", "QQQ"}
        for m in self.mem.values():
            need |= set(m.ticker)
        self.prices = load_prices(need)
        cal = self.prices["close"].index
        self.cash = cash_daily(cal)
        self.panels = {}
        for u in ("ndx100", "sp500", "sectors", "gem"):
            names = (sorted(set(self.mem[u].ticker)) if u in self.mem
                     else SECTOR_ETFS if u == "sectors" else ["SPY", "EFA", "AGG"])
            names = [t for t in names if t in self.prices["close"].columns]
            self.panels[u] = Panel({k: v[names] for k, v in self.prices.items()}, opt)

    def eligibility(self, universe, excluded=()):
        p = self.panels[universe]
        if universe in self.mem:
            return member_matrix(self.mem[universe], p.cal, p.cols, self.opt["member_end_exclusive"], excluded)
        return np.ones((len(p.cal), len(p.cols)), dtype=bool)

    def run(self, book, lag=1, offset=0, excluded=(), cost=COST):
        cfg = BOOKS[book]
        p = self.panels[cfg["universe"]]
        elig = self.eligibility(cfg["universe"], excluded)
        fills = fills_for(p, cfg, elig, self.cash, self.opt, lag, offset)
        return simulate(p, fills, cfg["start"], self.cash, cost, self.opt)


# ------------------------------------------------------------------ portfolio_core

def record(run, sid):
    return pd.read_csv(SNAP / run / sid / "returns.csv", parse_dates=["date"]).set_index("date")


def component_streams(run, union=False, like_code=False, streams=None):
    """Component net returns, out-of-sample days only (absent before the first one)."""
    recs = {c: record(run, c) for c in COMPONENTS}
    if streams is not None:          # variant: own re-derived paths, flags of the records
        recs = {c: r.assign(ret=streams.get(c, r["ret"])) for c, r in recs.items()}
    comp = pd.DataFrame({c: r.query("oos == 1")["ret"] for c, r in recs.items()}).sort_index()
    if not (union or like_code):
        return comp
    # (from code) a component is 0 on days of the union calendar on which it has no row of its own;
    # the 14 Dec book was also built on the union calendar of all five P2 components
    cal = comp.index
    if union:
        for extra in (SNAP / RUN_LAG0 / "orb_dax_futures", SNAP / "local-2026-12" / "pairs_coint"):
            d = pd.read_csv(extra / "returns.csv", parse_dates=["date"])
            cal = cal.union(pd.DatetimeIndex(d["date"]))
    cols = {}
    for c, r in recs.items():
        col = r["ret"].where(r.oos == 1).reindex(cal)
        first = r.index[r.oos == 1][0]
        col[cal < first] = np.nan
        col[(cal >= first) & ~cal.isin(r.index)] = 0.0
        cols[c] = col
    return pd.DataFrame(cols, index=cal)


def portfolio_core(run, opt, union=False, weight_lag=0, cost=COST, streams=None):
    """Inverse-volatility book over the component records, month-end weights decided from data up
    to the month end (minus weight_lag days), effective from the next day, drifting in between."""
    comp = component_streams(run, union, opt["core_like_code"], streams)
    cal = comp.index
    ends = set(month_end_positions(cal, cal[0], opt["partial_month_rebalance"]))
    n = len(COMPONENTS)
    w, pending, rows, weights = np.zeros(n), None, [], {}
    for i in range(len(cal)):
        fee, turnover = 0.0, 0.0
        if pending is not None:
            turnover = np.abs(pending - w).sum()
            fee, w, pending = cost * turnover, pending, None
        if w.sum() > 0:
            r = np.nan_to_num(comp.iloc[i].to_numpy())
            gross = float(w @ r)
            rows.append((cal[i], gross - fee, turnover))
            w = w * (1 + r) / (1 + gross)
        if i in ends:
            vols = []
            for c in COMPONENTS:
                h = comp[c].iloc[: i + 1 - weight_lag]
                h = h.iloc[-252:].dropna() if opt["core_like_code"] else h.dropna().iloc[-252:]
                vols.append(h.std() if len(h) >= 126 else np.nan)
            iv = 1.0 / np.array(vols)
            iv = np.where(np.isfinite(iv), iv, 0.0)
            if iv.sum() > 0:
                pending = iv / iv.sum()
                weights[str(cal[i].date())] = {c: round(float(x), 4) for c, x in zip(COMPONENTS, pending, strict=True)}
    out = pd.DataFrame(rows, columns=["date", "ret", "turnover"]).set_index("date")
    return out, weights


# ------------------------------------------------------------------ statistics

def stats(r, cash=None):
    r = r.dropna()
    if len(r) < 2:
        return {"n": int(len(r))}
    nav = (1 + r).cumprod()
    out = {"n": int(len(r)),
           "sharpe": float(r.mean() / r.std() * np.sqrt(ANN)),
           "cagr": float(nav.iloc[-1] ** (ANN / len(r)) - 1),
           "max_dd": float((nav / np.maximum(nav.cummax(), 1.0) - 1).min()),
           "vol": float(r.std() * np.sqrt(ANN))}
    if cash is not None:
        x = r - cash.reindex(r.index)
        out["sharpe_excess"] = float(x.mean() / x.std() * np.sqrt(ANN))
    return out


def windows(flags):
    return {"headline": flags.index[(flags.oos == 1) & (flags.holdout == 0)],
            "holdout": flags.index[flags.holdout == 1]}


def compare(mine, rec, cash):
    """Daily comparison of my net returns with the record's `ret`, plus stats per window."""
    both = pd.concat([mine["ret"].rename("mine"), rec["ret"].rename("rec")], axis=1)
    missing = {"only_in_record": int(both["mine"].isna().sum()), "only_in_mine": int(both["rec"].isna().sum())}
    both = both.dropna()
    w = windows(rec)
    w["all"] = both.index
    out = {"missing_days": missing}
    for k, idx in w.items():
        idx = idx.intersection(both.index)
        if len(idx) < 2:
            continue
        b = both.loc[idx]
        d = (b.mine - b.rec).abs()
        out[k] = {"n": int(len(b)), "corr": float(b.corr().iloc[0, 1]), "max_abs_diff": float(d.max()),
                  "date_of_max": str(d.idxmax().date()), "days_off_gt_1bp": int((d > 1e-4).sum()),
                  "mine": stats(b.mine, cash), "record": stats(b.rec, cash)}
        if "exposure" in rec and "exposure" in mine and k == "all":
            e = (mine["exposure"].reindex(idx) - rec["exposure"].reindex(idx)).abs()
            out[k]["days_exposure_off_gt_0.001"] = int((e > 1e-3).sum())
    return out


def reproduce(opt):
    """Comparison of all five books at lag 1 and lag 0 under one set of rule details."""
    books = Books(opt)
    cal = books.panels["gem"].cal
    cash = pd.Series(books.cash, index=cal)
    res, series = {}, {}
    for sid in BOOKS:
        for lag, run in ((1, RUN_LAG1), (0, RUN_LAG0)):
            mine, hold = books.run(sid, lag=lag)
            rec = record(run, sid)
            series[(sid, lag)] = mine
            res[f"{sid}|lag{lag}"] = compare(mine, rec, cash)
            lc = json.loads((SNAP / RUN_LAG1 / sid / "lag_comparison.json").read_text())
            flags = windows(record(RUN_LAG0, sid))
            res[f"{sid}|lag{lag}"]["vs_frozen_record_stats"] = {
                k: {"mine_sharpe": stats(mine.ret.reindex(v))["sharpe"],
                    "record_sharpe": lc[f"lag{lag}"][k]["sharpe"],
                    "mine_cagr": stats(mine.ret.reindex(v))["cagr"],
                    "record_cagr": lc[f"lag{lag}"][k]["cagr"]} for k, v in flags.items()}
    for lag, run in ((1, RUN_LAG1), (0, RUN_LAG0)):
        mine, weights = portfolio_core(run, opt, union=(lag == 0 and opt["core_union_calendar"]))
        series[("portfolio_core", lag)] = mine
        res[f"portfolio_core|lag{lag}"] = compare(mine, record(run, "portfolio_core"), cash)
    return books, cash, res, series


def save(update):
    data = json.loads(OUT.read_text()) if OUT.exists() else {}
    data.update(update)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(data, indent=1, default=float))


def summary(res):
    for k, v in res.items():
        for w in ("headline", "holdout", "all"):
            if w not in v:
                continue
            x = v[w]
            print(f"{k:28s} {w:8s} n={x['n']:5d} corr={x['corr']:.5f} max={x['max_abs_diff']*1e4:8.1f}bp "
                  f"off={x['days_off_gt_1bp']:5d} SR {x['mine']['sharpe']:.3f}/{x['record']['sharpe']:.3f} "
                  f"CAGR {x['mine']['cagr']*100:.2f}/{x['record']['cagr']*100:.2f}")


# ------------------------------------------------------------------ attribution

REVERTS = {
    "timing: signal at month end, filled next day (first-pass reading)": {"lag_mode": "fill_next_day"},
    "cost booked the day after the fill": {"cost_day": "next"},
    "no ticker renames / symbol-reuse drops": {"apply_renames": False},
    "returns across a price gap kept (ffill)": {"gap_returns": "ffill"},
    "volatility needs all 63 days": {"vol_min_periods": 63, "voladj_min_periods": 63},
    "partial December 2026 not a month end": {"partial_month_rebalance": False},
    "component_matrix zero-fill not applied (core only)": {"core_like_code": False},
}


def attribution(cash_series):
    """Revert one code detail at a time from the exact reproduction and compare with the lag-1 record."""
    out, rows = {}, []
    for label, change in REVERTS.items():
        opt = dict(SECOND_PASS, **change)
        books = Books(opt)
        res = {}
        for sid in BOOKS:
            mine, _ = books.run(sid, lag=1)
            res[sid] = compare(mine, record(RUN_LAG1, sid), cash_series)
        mine, _ = portfolio_core(RUN_LAG1, opt)
        res["portfolio_core"] = compare(mine, record(RUN_LAG1, "portfolio_core"), cash_series)
        out[label] = {}
        for sid, v in res.items():
            a = v["all"]
            out[label][sid] = {"days_off_gt_1bp": a["days_off_gt_1bp"], "corr": a["corr"],
                               "max_abs_diff": a["max_abs_diff"],
                               **{f"sharpe_{w}": v[w]["mine"]["sharpe"] for w in ("headline", "holdout")}}
            if a["days_off_gt_1bp"]:
                for w in ("headline", "holdout"):
                    rows.append(registry(sid, "audit-A-attribution", {"revert": label, "lag": 1}, w,
                                         v[w]["mine"], "one code detail reverted: " + label))
    return out, rows


def registry(candidate, hyp, params, period, st, note, dataset="local store (Yahoo daily)"):
    return {"candidate": candidate, "hypothesis_id": hyp, "params": params, "dataset": dataset,
            "period": period, "purpose": "robustness",
            "result_sharpe": round(float(st.get("sharpe_excess", st["sharpe"])), 4),
            "note": f"{note}; Sharpe in excess of T-bill (raw {st['sharpe']:.4f})"}


def period_stats(ret, flags, cash_series):
    return {k: stats(ret.reindex(v), cash_series) for k, v in windows(flags).items()}


# ------------------------------------------------------------------ data check of held spells

def spell_of(mem, ticker, day):
    m = mem[(mem.ticker == ticker) & (mem.start <= day) & (mem.end.isna() | (mem.end > day))]
    return m.iloc[0] if len(m) else None


def held_spells(books, sid, holdings, index):
    """(ticker, membership spell) -> holding days, contribution and first/last day held."""
    cfg = BOOKS[sid]
    p = books.panels[cfg["universe"]]
    mem = books.mem[cfg["universe"]]
    out, current = {}, {}
    for k, day_rows in enumerate(holdings):
        day = index[k]
        now = set()
        for j, _, contrib in day_rows:
            t = p.cols[j]
            now.add(t)
            if t not in current:  # entry: decided on the day before the fill (2 bars earlier)
                i = p.cal.get_loc(day)
                sp = spell_of(mem, t, p.cal[i - 2])
                key = (t, sp.start.strftime("%Y-%m-%d"))
                current[t] = key
                out.setdefault(key, {"ticker": t, "spell_start": key[1],
                                     "spell_end": None if pd.isna(sp.end) else sp.end.strftime("%Y-%m-%d"),
                                     "first_held": day, "last_held": day, "days_held": 0,
                                     "contrib": 0.0, "contrib_headline": 0.0, "contrib_holdout": 0.0,
                                     "holdings": 0, "days": []})
                out[key]["holdings"] += 1
            rec = out[current[t]]
            rec["last_held"] = day
            rec["days_held"] += 1
            rec["contrib"] += contrib
            rec["days"].append((day, contrib))
        for t in [t for t in current if t not in now]:
            del current[t]
    flags = record(RUN_LAG0, sid)
    w = windows(flags)
    for rec in out.values():
        c = pd.Series(dict(rec.pop("days")))
        rec["contrib_headline"] = float(c.reindex(w["headline"]).sum())
        rec["contrib_holdout"] = float(c.reindex(w["holdout"]).sum())
    return out


def data_checks(prices, rec, uni):
    """Mechanical checks on the price series behind one held membership spell."""
    t = rec["ticker"]
    cal = prices["close"].index
    c, raw, vol = (prices[k][t] for k in ("close", "close_raw", "volume"))
    i0 = max(cal.get_loc(rec["first_held"]) - 130, 0)
    i1 = min(cal.get_loc(rec["last_held"]) + 1, len(cal) - 1)
    w = slice(cal[i0], cal[i1])
    cw, rw, vw = c[w], raw[w], vol[w]
    r = c.ffill().pct_change(fill_method=None)[w]
    same = (rw.dropna().diff() == 0).astype(int)
    stale = int(same.groupby((same == 0).cumsum()).sum().max()) if len(same) else 0
    first = c.first_valid_index()
    spell_start = pd.Timestamp(rec["spell_start"])
    late = int((first - spell_start).days) if first > spell_start and spell_start >= cal[0] else 0
    q = (c / raw).dropna()
    f = (q / q.shift(1))[w].dropna()
    cr = c.ffill().pct_change(fill_method=None)
    jumps = []
    for d, x in f[(f - 1).abs() > 0.05].items():
        simple = any(abs(x / (n / m) - 1) < 0.02 for n in range(1, 26) for m in range(1, 11) if n != m)
        explained = simple and abs(cr[d]) < 0.25
        jumps.append({"date": str(d.date()), "looks_like_split": bool(explained)})
    name = uni.name.get(t, "")
    # two bases: adjusted close x volume understates after large spin-offs, raw close x volume
    # overstates before splits. A name is "thin" only if both are under 5M. (No price levels are
    # written to the outputs: the repository is public.)
    dollar = max(float((cw * vw).median()), float((rw * vw).median()))
    out = {
        "name_in_store": str(name),
        "raw_price_below_3": bool(rw.min() < 3),
        "median_dollar_volume_below_5m": bool(dollar < 5e6),
        "date_max_abs_return": str(r.abs().idxmax().date()),
        "n_returns_above_40pct": int((r.abs() > 0.4).sum()),
        "longest_unchanged_close_days": stale,
        "zero_volume_days": int((vw == 0).sum()),
        "missing_days": int(cw[first:].isna().sum()),
        "series_start": str(first.date()),
        "series_starts_days_after_membership": late,
        "ratio_jumps": jumps,
    }
    flags = []
    if out["raw_price_below_3"]:
        flags.append("raw<3")
    if out["median_dollar_volume_below_5m"]:
        flags.append("dollar_volume<5m")
    if out["n_returns_above_40pct"]:
        flags.append("return>40%")
    if stale >= 5:
        flags.append("stale>=5d")
    if out["zero_volume_days"]:
        flags.append("zero_volume")
    if out["missing_days"]:
        flags.append("gaps")
    if late > 10:
        flags.append("series_starts_late")
    if any(not j["looks_like_split"] for j in jumps):
        flags.append("unexplained_ratio_jump")
    out["flags"] = flags
    return out


def held_report(books, sid, excluded=()):
    sim, holdings = books.run(sid, lag=1, excluded=excluded)
    uni = pd.read_csv(STORE / "meta" / "universe.csv").drop_duplicates("ticker").set_index("ticker")
    spells = held_spells(books, sid, holdings, sim.index)
    prices = {k: books.prices[k] for k in books.prices}
    rows = []
    for _, rec in sorted(spells.items()):
        rec.update(data_checks(prices, rec, uni))
        for k in ("first_held", "last_held"):
            rec[k] = str(rec[k].date())
        for k in ("contrib", "contrib_headline", "contrib_holdout"):
            rec[k] = round(float(rec[k]), 4)
        rows.append(rec)
    return sim, rows


def gap_diagnostics(books, sid):
    """Held days without a price (their return is silently 0) and fills at a missing price."""
    cfg = BOOKS[sid]
    p = books.panels[cfg["universe"]]
    sim, holdings = books.run(sid, lag=1)
    pos = p.cal.get_indexer(sim.index)
    held_nan, fill_nan, names = 0, 0, {}
    prev = set()
    for k, rows in enumerate(holdings):
        i = pos[k]
        cur = {j for j, _, _ in rows}
        for j in cur:
            if not p.has[i, j]:
                held_nan += 1
                names.setdefault(p.cols[j], []).append(str(p.cal[i].date()))
            if j not in prev and i > 0 and not p.has[i - 1, j]:
                fill_nan += 1
        prev = cur
    return {"held_days_without_price": held_nan, "entries_filled_without_price": fill_nan,
            "names": {k: [v[0], v[-1], len(v)] for k, v in names.items()}}


# ------------------------------------------------------------------ suspicious spells (judgement)

# (ticker, from, to): identity judgement from the company name in the store, the price level and
# the author's knowledge of the companies; not decided from the contribution to the book.
WRONG_COMPANY = [
    ("EP", "1999-10-26", "2012-05-25",
     "member was El Paso Corp; the store series is Empire Petroleum (penny stock, ~800 zero-volume days)"),
    ("WEN", "1996-01-02", "2008-09-30",
     "member was Wendy's International; the store series before the 29 Sep 2008 merger is Triarc"),
    ("CB", "1996-01-02", "2016-01-15",
     "member was Chubb Corp; the store series before the Jan 2016 acquisition is ACE Ltd"),
]
# spin-off handled wrongly in the adjusted series: a one-day move above 30% that the raw close
# does not show (Danaher/Fortive, Xerox/Conduent, Expedia/TripAdvisor)
BAD_ADJUSTMENT = [("DHR", "2016-07-05"), ("XRX", "2017-01-03"), ("EXPE", "2011-12-21")]


def exclusion_variants(books, held):
    cal = books.panels["sp500"].cal
    wrong = [(t, a, b) for t, a, b, _ in WRONG_COMPANY]
    window = []
    for t, day in BAD_ADJUSTMENT:            # while the bad day sits in the 6-1 score / vol window
        i = cal.get_loc(pd.Timestamp(day))
        window.append((t, day, str(cal[min(i + 127, len(cal) - 1)].date())))
    whole = wrong + [(t, "1990-01-01", "2200-01-01") for t, _ in BAD_ADJUSTMENT]
    mech = [(r["ticker"], r["spell_start"], r["spell_end"] or "2200-01-01")
            for rows in held.values() for r in rows if r["flags"]]
    return {"A_wrong_company": wrong,
            "B_wrong_company_and_bad_adjustment_while_in_signal": wrong + window,
            "C_all_suspicious_names_whole": whole,
            "D_every_mechanically_flagged_spell": mech}


def held_and_exclusions(books, cash):
    out, rows, held = {}, [], {}
    for sid in ("mom_rot_ndx100", "mom_rot_sp500"):
        sim, spells = held_report(books, sid)
        held[sid] = spells
        out[sid] = {"n_spells": len(spells), "n_tickers": len({r["ticker"] for r in spells}),
                    "sum_contribution_all": round(sum(r["contrib"] for r in spells), 4),
                    "n_flagged": sum(bool(r["flags"]) for r in spells),
                    "gaps": gap_diagnostics(books, sid), "spells": spells, "variants": {}}
        base = sim.ret
        flags = record(RUN_LAG0, sid)
        out[sid]["base"] = period_stats(base, flags, cash)
    variants = exclusion_variants(books, held)
    for sid in held:
        flags = record(RUN_LAG0, sid)
        base_keys = {(r["ticker"], r["spell_start"]) for r in held[sid]}
        for name, excl in variants.items():
            sim, spells = held_report(books, sid, excluded=excl)
            st = period_stats(sim.ret, flags, cash)
            new = [{"ticker": r["ticker"], "spell_start": r["spell_start"], "flags": r["flags"]}
                   for r in spells if (r["ticker"], r["spell_start"]) not in base_keys and r["flags"]]
            changed = int((sim.ret - books.run(sid, lag=1)[0].ret).abs().gt(1e-4).sum())
            out[sid]["variants"][name] = {"stats": st, "days_changed_gt_1bp": changed,
                                          "newly_held_flagged": new}
            for w in ("headline", "holdout"):
                rows.append(registry(sid, "audit-A-data-" + name[0], {"lag": 1, "excluded": name}, w,
                                     st[w], "held-spell data check, " + name))
    return out, variants, rows


# ------------------------------------------------------------------ rebalance-day sensitivity

def offsets(books, cash):
    out, rows = {}, []
    for sid in BOOKS:
        flags = record(RUN_LAG0, sid)
        paths = {k: books.run(sid, lag=1, offset=k)[0].ret for k in range(21)}
        per = {k: period_stats(r, flags, cash) for k, r in paths.items()}
        mix = period_stats(pd.DataFrame(paths).mean(axis=1), flags, cash)
        res = {"per_offset": per, "equal_mix_of_21": mix, "distribution": {}}
        for w in ("headline", "holdout"):
            res["distribution"][w] = {}
            for m in ("sharpe", "sharpe_excess", "cagr", "max_dd"):
                v = np.array([per[k][w][m] for k in range(21)])
                res["distribution"][w][m] = {
                    "min": float(v.min()), "median": float(np.median(v)), "max": float(v.max()),
                    "mean": float(v.mean()), "record_offset_0": float(v[0]),
                    "rank_of_offset_0_of_21": int(1 + (v > v[0]).sum()), "mix": mix[w][m]}
            for k in range(21):
                rows.append(registry(sid, "audit-A-offset", {"lag": 1, "offset_days": k}, w, per[k][w],
                                     "rebalance shifted after month end"
                                     + (" (the record's own)" if k == 0 else "")))
            rows.append(registry(sid, "audit-A-offset-mix", {"lag": 1, "offsets": "0..20 equal"}, w,
                                 mix[w], "equal mix of the 21 offsets, rebalanced daily"))
        out[sid] = res
    return out, rows


# ------------------------------------------------------------------ cost, benchmark, portfolio

def cost_and_benchmark(books, cash):
    out = {}
    close = books.prices["close"]
    raw = books.prices["close_raw"]
    for sid, bench in (("mom_rot_ndx100", "QQQ"), ("mom_rot_sp500", "SPY"), ("mom_rot_sectors", "SPY"),
                       ("dual_momentum_etf", "SPY")):
        sim = books.run(sid, lag=1)[0]
        rec = record(RUN_LAG1, sid)
        lc = json.loads((SNAP / RUN_LAG1 / sid / "lag_comparison.json").read_text())["lag1"]
        w = windows(record(RUN_LAG0, sid))
        o = {"trading_days": int((sim.turnover > 0).sum()),
             "turnover_per_year": float(sim.turnover.mean() * ANN),
             "cost_per_year": float(sim.turnover.mean() * ANN * COST),
             "max_exposure": float(sim.exposure.max())}
        for k, idx in w.items():
            b = close[bench].pct_change(fill_method=None).reindex(idx).fillna(0.0)
            price_only = raw[bench].pct_change(fill_method=None).reindex(idx).fillna(0.0)
            x = sim.ret.reindex(idx) - b
            o[k] = {"ir_mine": float(x.mean() / x.std() * np.sqrt(ANN)), "ir_record": lc[k]["ir"],
                    "bench_cagr_adjusted": stats(b)["cagr"], "bench_cagr_record": lc[k]["bench_cagr"],
                    "bench_cagr_price_only": stats(price_only)["cagr"],
                    "sharpe_raw": stats(sim.ret.reindex(idx), cash)["sharpe"],
                    "sharpe_excess": stats(sim.ret.reindex(idx), cash)["sharpe_excess"],
                    "bench_sharpe_raw": stats(b, cash)["sharpe"],
                    "bench_sharpe_excess": stats(b, cash)["sharpe_excess"]}
        if BOOKS[sid]["universe"] in books.mem:
            p = books.panels[BOOKS[sid]["universe"]]
            elig = books.eligibility(BOOKS[sid]["universe"])
            live_days = (p.cal >= BOOKS[sid]["start"])[:, None]
            m = pd.DataFrame(elig & p.has & live_days, index=p.cal, columns=p.cols)
            r = pd.DataFrame(p.px["close"].pct_change(fill_method=None), index=p.cal, columns=p.cols)
            ok = m.shift(1, fill_value=False) & r.notna()
            ew = r.where(ok).mean(axis=1).fillna(0.0).reindex(rec.index)
            o["bench_ew_max_abs_diff_vs_record"] = float((ew - rec.bench_ew).abs().max())
            mem = books.mem[BOOKS[sid]["universe"]]
            cov = {}
            for d in p.cal[month_end_positions(p.cal, BOOKS[sid]["start"], False)]:
                live = mem[(mem.start <= d) & (mem.end.isna() | (mem.end > d))].ticker
                have = sum(t in p.cols and bool(p.has[p.cal.get_loc(d), p.cols.index(t)]) for t in live)
                cov.setdefault(d.year, []).append(have / len(live))
            o["share_of_members_with_price_by_year"] = {int(y): round(float(np.mean(v)), 3)
                                                        for y, v in cov.items()}
        out[sid] = o
    return out


def core_checks(cash):
    out, rows = {}, []
    base, weights = portfolio_core(RUN_LAG1, SECOND_PASS)
    alt, _ = portfolio_core(RUN_LAG1, SECOND_PASS, weight_lag=1)
    flags = record(RUN_LAG1, "portfolio_core")
    out["base"] = period_stats(base.ret, flags, cash)
    out["weights_from_data_through_previous_day"] = period_stats(alt.ret, flags, cash)
    out["max_abs_daily_diff"] = float((base.ret - alt.ret).abs().max())
    for w in ("headline", "holdout"):
        rows.append(registry("portfolio_core", "audit-A-core-weight-lag", {"lag": 1, "weight_lag": 1}, w,
                             out["weights_from_data_through_previous_day"][w],
                             "component weights from returns through d-1 (live paper rule)",
                             dataset="component records local-2026-12-21-lag1"))
    # the reversal component earns nothing on idle cash (its meta.json), the momentum components do
    mr = record(RUN_LAG1, "meanrev_etf_opt")
    rf = pd.Series(cash, index=books_cal()).reindex(mr.index).fillna(0.0)
    paid = mr.ret + (1.0 - mr.exposure).clip(lower=0) * rf
    with_cash, _ = portfolio_core(RUN_LAG1, SECOND_PASS, streams={"meanrev_etf_opt": paid})
    out["reversal_idle_cash_at_tbill"] = period_stats(with_cash.ret, flags, cash)
    out["reversal_component"] = {"as_recorded": period_stats(mr.ret, flags, cash),
                                 "idle_cash_at_tbill": period_stats(paid, flags, cash),
                                 "mean_exposure": float(mr.exposure.mean())}
    for w in ("headline", "holdout"):
        rows.append(registry("portfolio_core", "audit-A-core-idle-cash", {"lag": 1, "reversal_idle_cash": "tbill"},
                             w, out["reversal_idle_cash_at_tbill"][w],
                             "reversal sleeve's idle cash earns the T-bill rate like the momentum sleeves",
                             dataset="component records local-2026-12-21-lag1"))
        rows.append(registry("meanrev_etf_opt", "audit-A-core-idle-cash", {"lag": 1, "idle_cash": "tbill"}, w,
                             out["reversal_component"]["idle_cash_at_tbill"][w],
                             "component on its own with idle cash at T-bill",
                             dataset="record local-2026-12-21-lag1/meanrev_etf_opt"))
    w = pd.DataFrame(weights).T
    out["weights_2010_on_mean"] = {c: round(float(w.loc["2010-09":, c].mean()), 3) for c in w.columns}
    e = component_streams(RUN_LAG1, like_code=True)
    cal = books_cal()
    extra = [str(d.date()) for d in record(RUN_LAG1, "meanrev_etf_opt").index.difference(cal)]
    out["meanrev_record_rows_on_market_holidays"] = extra
    r = record(RUN_LAG1, "meanrev_etf_opt")
    out["meanrev_holiday_trade_days"] = [d for d in extra if abs(float(r.ret.get(pd.Timestamp(d), 0))) > 0]
    out["component_rows"] = int(len(e))
    return out, rows


def books_cal():
    cal = pd.read_parquet(STORE / "daily" / "SPY.parquet").index
    return cal[cal <= LAST_DAY]


def main():
    registry_rows = []
    books1, cash, res, series1 = reproduce(FIRST_PASS)
    save({"first_pass": {"rule_details": FIRST_PASS, "comparison": res}})
    print("--- first pass")
    summary(res)
    for sid in BOOKS:
        flags = record(RUN_LAG0, sid)
        for lag in (1, 0):
            if lag == 0 and sid != "mom_rot_sp500":
                continue                      # equals the frozen lag-0 stats in lag_comparison.json
            st = period_stats(series1[(sid, lag)].ret, flags, cash)
            for w in (("headline", "holdout") if lag else ("headline",)):
                registry_rows.append(registry(sid, "audit-A-first-pass", {"lag": lag, "text_only": True},
                                              w, st[w], "text-only reading of the rule"))
    del books1

    books, cash, res2, _ = reproduce(SECOND_PASS)
    save({"second_pass": {"rule_details": SECOND_PASS, "comparison": res2}})
    print("--- second pass")
    summary(res2)

    attr, rows = attribution(cash)
    registry_rows += rows
    save({"attribution_lag1": attr})
    data, variants, rows = held_and_exclusions(books, cash)
    registry_rows += rows
    save({"data_check": {"wrong_company": WRONG_COMPANY, "bad_adjustment": BAD_ADJUSTMENT,
                         "variants": variants, "books": data}})
    off, rows = offsets(books, cash)
    registry_rows += rows
    save({"rebalance_offsets_lag1": off})
    save({"cost_benchmark_coverage": cost_and_benchmark(books, cash)})
    core, rows = core_checks(cash)
    registry_rows += rows
    save({"portfolio_core_checks": core, "registry_rows": registry_rows})
    print("registry rows:", len(registry_rows))


if __name__ == "__main__":
    main()
