# ruff: noqa: E501
"""Checker's own recomputation of reruns_wave3 (momentum-r09), written from the plan's text alone.

Path C only (bought prices). Own loader, rules, simulator and statistics: nothing of the desk's strategy or engine code.
Of path B only the columns net and rf of the daily files are read. Statistics are printed; no price, no holding, no list of picks.
"""

import json
import os
import re
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.compute as pc
import pyarrow.dataset as ds
import yaml

ROOT = Path(__file__).resolve().parents[4]
STORE = Path(os.environ["QUANTDESK_STORE"])
SH = STORE / "ext/sharadar"
RES = SH / "results/reruns_wave3"
SCRATCH = Path("/private/tmp/claude-501/s/873273256953/scratchpad/momentum/checker")
CFG = yaml.safe_load((ROOT / "config/research/reruns_wave3.yaml").read_text())
END = pd.Timestamp("2021-12-31")
COST = 0.0005

WORD = {"mom_rot_sp500": ("2002-02-01", "2016-07-29"), "mom_rot_ndx100": ("2007-04-02", "2016-07-29"),
        "mom_div": ("2005-01-03", "2017-02-01"), "top_sp500": ("2002-02-01", "2016-07-29"), "top_ndx100": ("2007-04-02", "2016-07-29"),
        "ew_sp500": ("2002-02-01", "2016-07-29"), "ew_ndx100": ("2007-04-02", "2016-07-29")}
WHOLE = {"sp500": ("1999-02-02", "2021-12-31"), "ndx100": ("2007-03-02", "2021-12-31")}
HEADLINE = {"mom_rot_sp500": ("2005-01-03", "2016-07-29"), "mom_rot_ndx100": ("2010-03-01", "2016-07-29")}
INDEX = {"mom_rot_sp500": "sp500", "mom_rot_ndx100": "ndx100", "mom_div": "sp500", "top_sp500": "sp500", "top_ndx100": "ndx100", "ew_sp500": "sp500", "ew_ndx100": "ndx100"}
BFILE = {"mom_rot_sp500": "mom_rot_sp500_d2/B_daily.parquet", "mom_rot_ndx100": "mom_rot_ndx100_d2/B_daily.parquet", "mom_div": "mom_div_d2/B_daily.parquet",
         "top_sp500": "compare_sp500/top_tenth_B_daily.parquet", "top_ndx100": "compare_ndx100/top_tenth_B_daily.parquet",
         "ew_sp500": "compare_sp500/equal_B_daily.parquet", "ew_ndx100": "compare_ndx100/equal_B_daily.parquet"}


# ---------------------------------------------------------------- data
def load():
    days = []
    for y in range(1997, 2022):
        p = SH / f"panel/days/{y}.parquet"
        if p.exists():
            days.append(pd.read_parquet(p, columns=["date", "sec", "member"]))
    days = pd.concat(days, ignore_index=True)
    days["date"] = pd.to_datetime(days.date)
    days = days[days.date <= END]
    cal = pd.DatetimeIndex(np.sort(days.date.unique()))

    tick = pd.read_parquet(SH / "clean/tickers.parquet", columns=["table", "permaticker", "ticker", "category"])
    tick = tick[tick["table"] == "stocks"]
    sec_of = dict(zip(tick.ticker, tick.permaticker, strict=False))
    sym_of = dict(zip(tick.permaticker, tick.ticker, strict=False))

    act = pd.read_parquet(SH / "clean/actions.parquet")
    act["date"] = pd.to_datetime(act.date)

    ndx = pd.read_csv(STORE / "meta/ndx100_membership.csv")
    ndx["start"] = pd.to_datetime(ndx.start)
    ndx["end"] = pd.to_datetime(ndx.end).fillna(pd.Timestamp("2100-01-01"))

    # symbol history: (old symbol, from, to) per line
    chg = act[(act.action == "tickerchangefrom") & act.ticker.isin(sec_of)].sort_values(["ticker", "date"])
    carried = {}  # symbol -> list of (ticker_last, from, to)
    changes = {t: list(zip(g.date, g.contraticker, strict=False)) for t, g in chg.groupby("ticker")}
    for t in sec_of:
        prev = pd.Timestamp("1900-01-01")
        for d, old in changes.get(t, []):
            carried.setdefault(old, []).append((t, prev, d))
            prev = d
        carried.setdefault(t, []).append((t, prev, pd.Timestamp("2100-01-01")))

    hand = CFG["ndx100"]["by_hand"]
    labels = sorted(set(ndx.ticker))
    cand = set()
    for lab in labels:
        cand.update(hand.get(lab, []))
        if lab not in hand:
            cand.update(t for t, _, _ in carried.get(lab, []))
            if lab in sec_of:
                cand.add(lab)
    sp_secs = set(days.sec[days.member].unique())
    need = sorted({sym_of[s] for s in sp_secs} | {c for c in cand if c in sec_of})

    tab = ds.dataset(SH / "clean/stocks.parquet").to_table(columns=["ticker", "date", "close", "volume", "closeadj", "closeunadj"],
                                                            filter=pc.field("ticker").isin(need))
    px = tab.to_pandas()
    px["date"] = pd.to_datetime(px.date)
    px = px[px.date <= END]
    px["sec"] = px.ticker.map(sec_of)
    px["usd"] = px.close.astype(float) * px.volume.astype(float)
    wide = {k: px.pivot(index="date", columns="sec", values=k).reindex(cal).astype(float) for k in ["closeadj", "closeunadj", "usd"]}
    secs = wide["closeadj"].columns
    member = days[days.member].assign(v=True).pivot(index="date", columns="sec", values="v").reindex(index=cal, columns=secs).eq(True)

    # ndx membership matrix
    close = wide["closeadj"]
    ndx_m = pd.DataFrame(False, index=cal, columns=secs)
    stats = {"label_days": 0, "no_line": 0, "two_lines": 0, "how": {}, "labels_without": [], "intervals_below_cover": []}
    have = close.notna()
    for _, r in ndx.iterrows():
        lab = r.ticker
        span = cal[(cal >= max(r.start, pd.Timestamp("2007-02-01"))) & (cal < r.end)]
        if not len(span):
            continue
        pos = cal.get_indexer(span)
        chosen = np.full(len(span), -1, dtype=np.int64)
        how = np.array([""] * len(span), dtype=object)

        def take(tk, lo, hi, tag, pos=pos, span=span, chosen=chosen, how=how):
            s = sec_of.get(tk)
            if s is None or s not in have.columns:
                return
            ok = have[s].to_numpy()[pos] & (span >= lo) & (span < hi)
            new = ok & (chosen < 0)
            stats["two_lines"] += int((ok & (chosen >= 0) & (chosen != s)).sum()) if tag == "day" else 0
            chosen[new] = s
            how[new] = tag

        far = (pd.Timestamp("1900-01-01"), pd.Timestamp("2100-01-01"))
        if lab in hand:
            for tk in hand[lab]:
                take(tk, *far, "hand")
        else:
            for tk, lo, hi in carried.get(lab, []):
                take(tk, lo, hi, "day")
            take(lab, *far, "last")
        for s in np.unique(chosen[chosen >= 0]):
            ndx_m.loc[span[chosen == s], s] = True
        stats["label_days"] += len(span)
        stats["no_line"] += int((chosen < 0).sum())
        for tag in ("day", "last", "hand"):
            stats["how"][tag] = stats["how"].get(tag, 0) + int((how == tag).sum())
        cover = (chosen >= 0).mean()
        if cover == 0:
            stats["labels_without"].append(lab)
        elif cover < CFG["ndx100"]["min_cover"]:
            stats["intervals_below_cover"].append((lab, str(r.start.date()), round(float(cover), 3)))
    return cal, wide, member, ndx_m, sym_of, act, stats


def own_ending(sec, sym, last_i, cal, close, unadj, act, sec_of_sym, strict):
    """Panel specification rule 6 and the config's table, for a line the panel does not hold."""
    cfg = yaml.safe_load((ROOT / "config/research/sharadar_panel.yaml").read_text())["ending"]
    tab = cfg["tables"]["sharadar_strict_v1" if strict else "sharadar_reason_v1"]
    d = cal[last_i]
    a = act[(act.ticker == sym) & (act.date >= d + pd.Timedelta(days=cfg["action_days"][0])) & (act.date <= d + pd.Timedelta(days=cfg["action_days"][1]))]
    kinds = set(a.action)
    last_raw = unadj.iat[last_i, unadj.columns.get_loc(sec)]
    if "bankruptcyliquidation" in kinds:
        return tab["bankruptcy"], "bankruptcy"
    if "regulatorydelisting" in kinds:
        return tab["regulatory"], "regulatory"
    cash = a[a.action == "acquisitioncash"].value.sum()
    stock = a[a.action == "acquisitionstock"]
    elect = a[a.action.isin(["acquisitionelectcash", "acquisitionelectstock"])]
    if len(elect):
        raise RuntimeError("elective payment for a line outside the panel: not implemented")
    paid = float(cash) if np.isfinite(cash) else 0.0
    ok = True
    for _, r in stock.iterrows():
        b = sec_of_sym.get(r.contraticker)
        if b is None or b not in unadj.columns or not np.isfinite(unadj.at[d, b]):
            ok = False
            break
        paid += float(r.value) * unadj.at[d, b]
    if (paid > 0 or len(stock)) and ok and abs(paid / last_raw - 1) <= cfg["payment_range"]:
        return paid / last_raw - 1, "payment"
    if kinds & {"acquisitionby", "mergerto", "acquisitioncash", "acquisitionstock"}:
        return tab["deal_terms_unknown"], "merger_no_terms"
    if "voluntarydelisting" in kinds:
        return tab["voluntary"], "voluntary"
    c = close[sec].iloc[: last_i + 1].dropna()
    ten = c.iloc[-10:]
    half = c.iloc[-126:]
    if len(ten) == 10 and ten.max() / ten.min() - 1 <= 0.03:
        return tab["deal_pattern"], "deal_pattern"
    if last_raw < 1 or c.iloc[-1] / half.max() - 1 <= -0.70:
        return tab["distress"], "distress"
    if last_raw >= 5 and c.iloc[-1] >= 0.5 * half.max():
        return tab["good_standing"], "good_standing"
    return tab["unknown"], "unknown"


def returns_matrix(cal, wide, sym_of, act, strict):
    close = wide["closeadj"]
    R = (close / close.ffill().shift(1) - 1).to_numpy().copy()
    R[~np.isfinite(R)] = 0.0
    ends = pd.read_parquet(SH / "panel/ends.parquet")
    ends = ends.set_index("sec")
    col = "sharadar_strict_v1" if strict else "sharadar_reason_v1"
    n = len(cal)
    last_i = np.array([np.flatnonzero(close[s].notna().to_numpy())[-1] for s in close.columns])
    ended_at = np.full(len(close.columns), n + 10)  # session on which the ending is booked
    info = {"panel": 0, "own": 0, "own_reasons": {}, "book_mismatch": 0, "panel_line_no_end": 0}
    sec_of_sym = {v: k for k, v in sym_of.items()}
    lines = set(pd.read_parquet(SH / "panel/lines.parquet", columns=["sec"]).sec)
    for j, s in enumerate(close.columns):
        li = last_i[j]
        if cal[li] >= END:
            continue
        b = li + 1
        if s in ends.index:
            e = ends.at[s, col]
            info["panel"] += 1
            info["book_mismatch"] += int(pd.Timestamp(ends.at[s, "book"]) != cal[b])
        elif s in lines:
            info["panel_line_no_end"] += 1
            continue
        else:
            e, why = own_ending(s, sym_of[s], li, cal, close, wide["closeunadj"], act, sec_of_sym, strict)
            info["own"] += 1
            info["own_reasons"][why] = info["own_reasons"].get(why, 0) + 1
        R[b, j] = e
        ended_at[j] = b
    return R, ended_at, last_i, info


# ---------------------------------------------------------------- simulator
def simulate(R, rf, ended_at, targets):
    """targets: {fill session index: weight vector}. Fill at the close; first return and cost on the next session."""
    n, m = R.shape
    w = np.zeros(m)
    cash = 1.0
    net = np.full(n, np.nan)
    pending = 0.0
    started = False
    turn = {}
    for d in range(n):
        if started:
            g = float(w @ R[d]) + cash * rf[d]
            net[d] = g - pending
            pending = 0.0
            w = w * (1 + R[d]) / (1 + g)
            cash = cash * (1 + rf[d]) / (1 + g)
            gone = (ended_at <= d) & (w != 0)
            if gone.any():
                cash += w[gone].sum()
                w[gone] = 0.0
        if d in targets:
            t = targets[d].copy()
            t[ended_at <= d] = 0.0  # no price left at the fill: that share stays in cash
            traded = np.abs(t - w).sum()
            turn[d] = traded
            pending += COST * traded
            w = t
            cash = 1.0 - t.sum()
            started = True
    return net, turn


# ---------------------------------------------------------------- signals
def month_ends(cal):
    s = pd.Series(np.arange(len(cal)), index=cal)
    last = s.groupby([cal.year, cal.month]).max().to_numpy()
    return [int(i) for i in last]


def rotation_targets(cal, C, member, kind, top_n, first_day):
    out = {}
    held = []
    M = member.to_numpy()
    rets = C / C.shift(1) - 1
    vol = rets.rolling(63, min_periods=40).std().to_numpy()
    A = C.to_numpy()
    lookback = 126 if kind == "rot" else 252
    for F in month_ends(cal):
        t = F - 1
        if cal[F] < pd.Timestamp(first_day) or t < lookback:
            continue
        elig = M[t] & np.isfinite(A[t])
        if kind == "ew":
            sel = np.flatnonzero(elig)
        else:
            with np.errstate(invalid="ignore", divide="ignore"):
                sc = A[t - 21] / A[t - lookback] - 1
            ok = elig & np.isfinite(sc)
            idx = np.flatnonzero(ok)
            sel = idx[np.argsort(-sc[idx], kind="stable")][:top_n]
        if not len(sel):
            continue
        w = np.zeros(A.shape[1])
        if kind == "rot" and top_n and INVVOL[0]:
            iv = 1.0 / vol[t, sel]
            iv[~np.isfinite(iv)] = 0.0
            w[sel] = iv / iv.sum()
        else:
            w[sel] = 1.0 / len(sel)
        out[F] = w
        held.append(len(sel))
    return out, held


INVVOL = [False]


def pct(x):
    return pd.Series(x).rank(method="average").to_numpy() / len(x)


def momdiv_targets(cal, C, unadj, usd, member, etf, rf, sym_of):
    A = C.to_numpy()
    U = unadj.to_numpy()
    M = member.to_numpy()
    count = np.cumsum(np.isfinite(A), axis=0)
    med = usd.rolling(60, min_periods=60).median().to_numpy()
    E = etf.reindex(cal).to_numpy()  # SPY, QQQ, IWM, IWD, IWF
    cash_idx = np.cumprod(1 + rf)
    sym = np.array([sym_of[s] for s in C.columns])
    order_by_symbol = np.argsort(sym)
    tie = np.empty(len(sym), dtype=int)
    tie[order_by_symbol] = np.arange(len(sym))
    num_in_month = pd.Series(np.arange(len(cal)), index=cal).groupby([cal.year, cal.month]).cumcount().to_numpy() + 1
    fill_no = {1: 0, 6: 1, 11: 2, 16: 3}
    cells = [(sig, n) for sig in ("raw", "rps") for n in (30, 50, 100)]
    lists = {c: [[], [], [], []] for c in cells}
    targets = {c: {} for c in cells}
    info = {"fills": 0, "eligible": [], "residual_share": []}
    for F in range(1, len(cal)):
        k = fill_no.get(int(num_in_month[F]))
        if k is None or cal[F] < pd.Timestamp("1999-01-01"):
            continue
        t = F - 1
        if t < 252:
            continue
        ok = M[t] & np.isfinite(A[t]) & (count[t] >= 253) & (U[t] > 5.0) & (med[t] > 20e6)
        for L in (21, 63, 126, 252):
            ok &= np.isfinite(A[t - L])
        idx = np.flatnonzero(ok)
        if not len(idx):
            continue
        idx = idx[np.argsort(tie[idx])]
        raw = np.mean([pct(A[t - 21, idx] / A[t - L, idx] - 1) for L in (63, 126, 252)], axis=0)
        # residual momentum: 36 blocks of 21 sessions ending at F-1
        res = np.full(len(idx), np.nan)
        pts = t - 21 * np.arange(36, -1, -1)
        if pts[0] >= 0:
            e = E[pts]
            bill = cash_idx[pts][1:] / cash_idx[pts][:-1] - 1
            fr = e[1:] / e[:-1] - 1
            X = np.column_stack([np.ones(36), fr[:, 0] - bill, fr[:, 2] - fr[:, 0], fr[:, 3] - fr[:, 4]])
            if np.isfinite(X).all():
                P = A[np.ix_(pts, idx)]
                full = np.isfinite(P).all(axis=0)
                Y = P[1:, full] / P[:-1, full] - 1 - bill[:, None]
                beta = np.linalg.lstsq(X, Y, rcond=None)[0]
                eps = Y - X @ beta
                part = eps[-12:-1]  # blocks 2..12 counted back from the latest
                res[full] = part.sum(axis=0) / part.std(axis=0, ddof=1)
        info["residual_share"].append(float(np.isfinite(res).mean()))
        fill = np.where(np.isfinite(res), res, np.nanmedian(res) if np.isfinite(res).any() else 0.0)
        raw = np.round(raw, 12)  # equal rank sums must tie exactly, so that the ticker decides
        rps = np.round((pct(raw) + pct(fill)) / 2, 12)
        score = {"raw": raw, "rps": rps}
        ranked = {s: idx[np.argsort(-score[s], kind="stable")] for s in score}
        info["fills"] += 1
        info["eligible"].append(len(idx))
        for c in cells:
            sig, n = c
            r = ranked[sig]
            keep_zone = set(r[: 2 * n].tolist())
            held = [i for i in lists[c][k] if i in keep_zone]
            have = set(held)
            for i in r.tolist():
                if len(held) >= n:
                    break
                if i not in have:
                    held.append(i)
                    have.add(i)
            lists[c][k] = held
            w = np.zeros(A.shape[1])
            for q in range(4):
                for i in lists[c][q]:
                    w[i] += 1.0 / (4 * n)
            targets[c][F] = w
    return targets, info


# ---------------------------------------------------------------- statistics
def stats(r, rf):
    r = np.asarray(r, float)
    eq = np.concatenate([[1.0], np.cumprod(1 + r)])
    x = r - rf
    return {"ann": float(eq[-1] ** (252 / len(r)) - 1), "money": float(10000 * eq[-1]), "sharpe": float(x.mean() / x.std(ddof=1) * np.sqrt(252)),
            "mdd": float((eq / np.maximum.accumulate(eq) - 1).min()), "days": len(r)}


def boot(diff, dates, seed=0, n=10000):
    key = dates.year * 12 + dates.month
    _, inv = np.unique(key, return_inverse=True)
    s = np.bincount(inv, weights=diff)
    c = np.bincount(inv)
    rng = np.random.default_rng(seed)
    draw = rng.integers(0, len(s), size=(n, len(s)))
    m = s[draw].sum(1) / c[draw].sum(1) * 252
    return [float(np.quantile(m, 0.025)), float(np.quantile(m, 0.975))]


def nw_t(net, fund, dates, lags=12):
    x = pd.Series(np.log1p(net) - np.log1p(fund), index=dates).groupby([dates.year, dates.month]).sum().to_numpy()
    u = x - x.mean()
    T = len(x)
    v = u @ u / T
    for k in range(1, lags + 1):
        v += 2 * (1 - k / (lags + 1)) * (u[k:] @ u[:-k]) / T
    return float(x.mean() / np.sqrt(v / T))


def word(d, s, ci):
    if d <= -0.01 and s <= -0.05:
        return "flattered" if ci[1] < 0 else "weaker"
    return "stands, higher" if (d >= 0.01 and s >= 0.05) else "stands"


def main():
    SCRATCH.mkdir(parents=True, exist_ok=True)
    cal, wide, member, ndx_m, sym_of, act, nstats = load()
    C = wide["closeadj"]
    print("sessions", len(cal), cal[0].date(), cal[-1].date(), "lines", C.shape[1])
    print("ndx matching:", json.dumps(nstats))

    rates = pd.read_csv(STORE / "meta/rates.csv", parse_dates=["date"]).set_index("date").dtb3
    rates = rates.reindex(rates.index.union(cal)).ffill().reindex(cal)
    rf = (rates.shift(1) / 100 / 252).fillna(0).to_numpy()

    ed = pd.read_parquet(STORE / "ext/etf_daily/clean/daily.parquet", columns=["ticker", "date", "adj_close"],
                         filters=[("ticker", "in", ["SPY", "QQQ", "IWM", "IWD", "IWF"])])
    ed = ed.reset_index() if "date" not in ed.columns else ed
    ed["date"] = pd.to_datetime(ed.date)
    ed = ed[ed.date <= END]
    etf = ed.pivot(index="date", columns="ticker", values="adj_close")[["SPY", "QQQ", "IWM", "IWD", "IWF"]]
    missing = {c: int(etf[c].reindex(cal)[cal >= etf[c].first_valid_index()].isna().sum()) for c in etf}
    print("etf sessions missing:", missing, "first:", {c: str(etf[c].first_valid_index().date()) for c in etf})
    funds = (etf.reindex(cal).ffill() / etf.reindex(cal).ffill().shift(1) - 1).rename(columns=str)

    out, series = {}, {}
    for variant in ("reason", "strict"):
        R, ended_at, last_i, einfo = returns_matrix(cal, wide, sym_of, act, strict=variant == "strict")
        if variant == "reason":
            print("endings:", json.dumps(einfo))
            md_noprice = int((member.to_numpy() & ~C.notna().to_numpy()).sum())
            print("sp500 member days without a price:", md_noprice, "of", int(member.to_numpy().sum()))
        books = {}
        for idx, mem, first in (("sp500", member, "1999-01-01"), ("ndx100", ndx_m, "2007-02-01")):
            INVVOL[0] = idx == "sp500"
            top = 50 if idx == "sp500" else 10
            for name, kind, k in ((f"mom_rot_{idx}", "rot", 5), (f"top_{idx}", "top", top), (f"ew_{idx}", "ew", 0)):
                if kind != "rot":
                    INVVOL[0] = False
                tg, held = rotation_targets(cal, C, mem, kind, k, first)
                books[name], turn = simulate(R, rf, ended_at, tg)
                if variant == "reason":
                    print(name, "fills", len(tg), "names min/median/max", min(held), int(np.median(held)), max(held),
                          "turnover a year %.2f" % (sum(turn.values()) / (len(turn) / 12)))
        tg, minfo = momdiv_targets(cal, C, wide["closeunadj"], wide["usd"], member, etf, rf, sym_of)
        cells = {}
        for c, t in tg.items():
            cells[c], _ = simulate(R, rf, ended_at, t)
        books["mom_div"] = np.mean(np.array(list(cells.values())), axis=0)
        if variant == "reason":
            print("mom_div fills", minfo["fills"], "eligible min/median/max", min(minfo["eligible"]), int(np.median(minfo["eligible"])), max(minfo["eligible"]))
            for c in cells:
                m = (cal >= WORD["mom_div"][0]) & (cal <= WORD["mom_div"][1])
                st = stats(cells[c][m], rf[m])
                print("  cell", c, "word span ann {:.2f} sharpe {:.3f}".format(100 * st["ann"], st["sharpe"]))
        for name, net in books.items():
            series[(variant, name)] = pd.Series(net, index=cal)

    pd.DataFrame({f"{v}__{n}": s for (v, n), s in series.items()}).assign(rf=rf).to_parquet(SCRATCH / "own_daily.parquet")

    for name in WORD:
        idx = INDEX[name]
        fundname = "SPY" if idx == "sp500" else "QQQ"
        f = funds[fundname]
        res = {}
        b = pd.read_parquet(RES / BFILE[name])
        if "date" in b.columns:
            b = b.set_index("date")
        b.index = pd.to_datetime(b.index)
        for label, (lo, hi) in (("word", WORD[name]), ("whole", WHOLE[idx]), ("headline", HEADLINE.get(name, (None, None)))):
            if lo is None:
                continue
            s = series[("reason", name)].loc[lo:hi]
            m = (cal >= lo) & (cal <= hi)
            res[label] = {"C": stats(s.to_numpy(), rf[m]), "fund": stats(f.to_numpy()[m], rf[m]), "from": str(s.index[0].date()), "to": str(s.index[-1].date())}
            for variant in ("reason", "strict"):
                sv = series[(variant, name)].loc[lo:hi]
                if label == "whole":
                    if variant == "strict":
                        res[label]["C_strict"] = stats(sv.to_numpy(), rf[m])
                    continue
                common = sv.index.intersection(b.index)
                cc, bb = sv.reindex(common), b.reindex(common)
                diff = (cc - bb.net).to_numpy()
                rfb = bb.rf.to_numpy()
                d = float(252 * diff.mean())
                sh_c, sh_b = stats(cc, rfb)["sharpe"], stats(bb.net, rfb)["sharpe"]
                ci = boot(diff, common)
                key = "vsB" if variant == "reason" else "vsB_strict"
                res[label][key] = {"d": d, "s": sh_c - sh_b, "ci": ci, "word": word(d, sh_c - sh_b, ci), "common": len(common), "days_C": len(sv), "days_B": len(b.loc[lo:hi])}
                if variant == "reason":
                    res[label]["B"] = stats(bb.net, rfb)
                    res[label]["B_fund_same_days"] = stats(f.reindex(common).to_numpy(), rfb)
                    res[label]["rf_gap_ann"] = float(252 * np.mean(rfb - rf[cal.get_indexer(common)]))
                    res[label]["corr_C_B"] = float(np.corrcoef(cc, bb.net)[0, 1])
        lo, hi = WHOLE[idx]
        m = (cal >= lo) & (cal <= hi)
        net = series[("reason", name)].to_numpy()[m]
        fr, dates = f.to_numpy()[m], cal[m]
        res["t_vs_fund"] = nw_t(net, fr, dates)
        ew = series[("reason", f"ew_{idx}")].to_numpy()[m]
        rr = rf[m]
        me, fu, eq = stats(net, rr), stats(fr, rr), stats(ew, rr)
        ahead_f = bool(me["ann"] > fu["ann"] and me["sharpe"] > fu["sharpe"])
        ahead_e = bool(me["ann"] > eq["ann"] and me["sharpe"] > eq["sharpe"])
        yr = pd.DataFrame({"n": np.log1p(net), "f": np.log1p(fr), "e": np.log1p(ew)}, index=dates).groupby(dates.year).sum()
        wo = {}
        for other, arr, col in (("fund", fr, "f"), ("equal", ew, "e")):
            best = int((yr.n - yr[col]).idxmax())
            k = dates.year != best
            a, o = stats(net[k], rr[k]), stats(arr[k], rr[k])
            wo[other] = {"best_year": best, "ahead": bool(a["ann"] > o["ann"] and a["sharpe"] > o["sharpe"])}
        half = len(net) // 2
        halves = [bool(stats(net[q], rr[q])["ann"] > stats(fr[q], rr[q])["ann"]) for q in (slice(0, half), slice(half, None))]
        res["second"] = {"ahead_fund": ahead_f, "ahead_equal": ahead_e, "word": "ahead" if ahead_f and ahead_e else "ahead in one of two" if ahead_f or ahead_e else "behind",
                         "without_best_year": wo, "halves_higher_than_fund": halves,
                         "stands_out": bool(ahead_f and ahead_e and res["t_vs_fund"] >= 2.8 and wo["fund"]["ahead"] and wo["equal"]["ahead"] and all(halves))}
        # lead over the fund from the common start of an index
        lo2 = CFG["compare"]["span_common"][idx]
        m2 = (cal >= lo2) & (cal <= hi)
        res["from_common"] = {"C": stats(series[("reason", name)].to_numpy()[m2], rf[m2]), "fund": stats(f.to_numpy()[m2], rf[m2])}
        out[name] = res

    (SCRATCH / "figures.json").write_text(json.dumps(out, indent=1))
    for name, r in out.items():
        print("=====", name)
        for label in ("word", "whole", "headline"):
            if label not in r:
                continue
            x = r[label]
            line = lambda z: f"ann {100 * z['ann']:.2f}% money {z['money']:.0f} sharpe {z['sharpe']:.3f} mdd {100 * z['mdd']:.1f}% n {z['days']}"  # noqa: E731
            print(f" {label} {x['from']}..{x['to']}\n   C    {line(x['C'])}\n   fund {line(x['fund'])}")
            if "B" in x:
                print(f"   B    {line(x['B'])}  corr(C,B) {x['corr_C_B']:.4f} rf gap {100 * x['rf_gap_ann']:.3f} pt")
                for key in ("vsB", "vsB_strict"):
                    v = x[key]
                    print(f"   {key} d {100 * v['d']:.2f} s {v['s']:.3f} ci [{100 * v['ci'][0]:.2f}, {100 * v['ci'][1]:.2f}] {v['word']} (days common {v['common']}, C {v['days_C']}, B {v['days_B']})")
            if "C_strict" in x:
                print(f"   C strict {line(x['C_strict'])}")
        print(" t of monthly log lead over fund (whole): {:.2f}".format(r["t_vs_fund"]))
        print(" second:", r["second"])
        print(" from common start: C {:.2f}% {:.3f}, fund {:.2f}% {:.3f}".format(100 * r["from_common"]["C"]["ann"], r["from_common"]["C"]["sharpe"], 100 * r["from_common"]["fund"]["ann"], r["from_common"]["fund"]["sharpe"]))


if __name__ == "__main__":
    assert re.match(r"^2021-12-31$", CFG["end"])
    main()
