# ruff: noqa: E501
"""Why the equal weight of the members and RSP correlate 0.994 and not 0.995 (tests fixed by the lead
before the first run). Statistics only; nothing in the panel is changed.

    QUANTDESK_STORE=... PYTHONPATH=. python scripts/research/sharadar/panel_rsp.py
"""
from __future__ import annotations

import json
import sys

import numpy as np
import pandas as pd
import panel
import pyarrow.parquet as pq

ROOT = panel.ROOT
FIRST, LAST = "2003-05-01", "2021-12-31"
FEE = 0.0040                                     # a year, as the config


def matrices():
    """Sessions x lines ever in the index: return (NaN without a row), member; the ending returns."""
    p = panel.folder()
    ever = set()
    for f in sorted((p / "days").glob("*.parquet")):
        t = pq.read_table(f, columns=["sec"], filters=[("member", "=", True)])
        ever |= set(np.unique(t["sec"].to_numpy()).tolist())
    x = []
    for f in sorted((p / "days").glob("*.parquet")):
        x.append(pq.read_table(f, columns=["date", "sec", "ret", "member"], filters=[("sec", "in", list(ever))]).to_pandas(date_as_object=False))
    x = pd.concat(x)
    days = pd.DatetimeIndex(np.sort(x.date.unique()))
    secs = np.array(sorted(ever))
    i, j = days.searchsorted(x.date), np.searchsorted(secs, x.sec)
    R, M, H = np.full((len(days), len(secs)), np.nan), np.zeros((len(days), len(secs)), bool), np.zeros((len(days), len(secs)), bool)
    R[i, j], M[i, j], H[i, j] = x.ret, x.member, True
    E = np.full_like(R, np.nan)
    e = pd.read_parquet(p / "ends.parquet")
    e = e[e.sec.isin(ever)]
    E[days.searchsorted(pd.to_datetime(e.book)), np.searchsorted(secs, e.sec)] = e.sharadar_reason_v1
    return days, secs, R, M, H, E


def resets(days: pd.DatetimeIndex, after: bool = False) -> set:
    third = pd.date_range(days[0], days[-1], freq="WOM-3FRI")
    third = third[third.month.isin([3, 6, 9, 12])]
    return set(days.searchsorted(third, "right") - (0 if after else 1))


def port(days, R, M, H, E, swap: str = "same day", reset: set | None = None, daily: bool = False, keep: bool = False):
    """The equal weight of the members, as `panel_check.rsp`. swap: 'same day' (a change is made before
    the day's return), 'next day' (one day later), 'hold' (only at the rebalance)."""
    reset = resets(days) if reset is None else reset
    Mu = M if swap != "next day" else np.vstack([M[:1], M[:-1]]) & H
    start = max(t for t in resets(days) if days[t] < pd.Timestamp(FIRST))
    w = np.zeros(R.shape[1])
    out, parts = np.full(len(days), np.nan), {}
    for s in range(start, len(days)):
        now = Mu[s] & H[s]
        ended = ~np.isnan(E[s])
        if s > start:
            if swap != "hold":
                gone = (w > 0) & ~now & ~ended
                new = now & (w == 0)
                freed = w[gone].sum()
                w[gone] = 0
                if new.any():
                    w[new] = freed / new.sum() if freed > 0 else 1.0 / max((w > 0).sum(), 1)
                w /= w.sum()
            r = np.where(H[s], np.nan_to_num(R[s]), np.nan_to_num(E[s]))
            r = np.where(w > 0, r, 0.0)
            out[s] = w @ r
            if keep:
                parts[s] = (np.flatnonzero(w > 0), (w * (r - out[s]))[w > 0])
            w = w * (1 + r) / (1 + out[s])
            w[ended] = 0
        if daily or s in reset or s == start:
            w = now / max(now.sum(), 1)
    y = pd.Series(out, days)
    return (y, parts) if keep else y


def fund(ticker: str) -> tuple[pd.Series, pd.Series]:
    f = pq.read_table(panel.store() / "clean/funds.parquet", columns=["ticker", "date", "close", "closeadj", "volume"],
                      filters=[("ticker", "=", ticker)]).to_pandas(date_as_object=False)
    f = f[f.date <= pd.Timestamp(LAST)].set_index("date").sort_index()
    return f.closeadj.pct_change(), f.close * f.volume


def stats(a: pd.Series, b: pd.Series) -> dict:
    """a against the yardstick b on the days both have."""
    q = pd.DataFrame({"a": a, "b": b}).loc[FIRST:LAST].dropna()
    d = q.a - q.b
    g = float(np.cov(d.to_numpy()[1:], d.to_numpy()[:-1])[0, 1])
    res = {"days": len(q), "lag1_autocov_of_difference_bp2": round(g * 1e8, 2), "lag1_autocorr": round(float(d.autocorr()), 3),
           "sd_difference_bp": round(float(d.std()) * 1e4, 2)}
    for h in (1, 2, 5, 21):
        k = q.add(1).groupby(np.arange(len(q)) // h).prod().sub(1)
        res[f"corr_{h}d"] = round(float(k.a.corr(k.b)), 5)
    # if b's close were its value plus independent noise, its return variance holds -2*autocov too much
    clean = q.b.var() + 2 * min(g, 0.0)
    res["corr_1d_without_bounce"] = round(float(q.a.cov(q.b) / np.sqrt(q.a.var() * clean)), 5)
    return res


def by_year(pairs: dict) -> pd.DataFrame:
    q = pd.DataFrame({k: v for k, v in pairs["series"].items()}).loc[FIRST:LAST].dropna()
    return pd.DataFrame({f"{a} ~ {b}": q.groupby(q.index.year).apply(lambda x, a=a, b=b: x[a].corr(x[b])) for a, b in pairs["of"]}).round(5)


def matched(days, secs, R, M, W: pd.DataFrame) -> tuple[np.ndarray, int]:
    """The witness's returns laid on the panel's lines: each witness column goes to the line with which
    its returns agree (within 0.2 points) on the most member days, if on 60% of the common ones."""
    W = W.reindex(days)
    out = np.full_like(R, np.nan)
    mine = np.where(M, R, np.nan)
    used = 0
    for c in W.columns:
        w = W[c].to_numpy()
        at = np.flatnonzero(np.isfinite(w))
        if len(at) < 20:
            continue
        sub = mine[at]
        both = np.isfinite(sub).sum(axis=0)
        agree = (np.abs(sub - w[at, None]) < 0.002).sum(axis=0)
        k = int(agree.argmax())
        if agree[k] >= 20 and agree[k] >= 0.6 * both[k]:
            put = at[np.isnan(out[at, k])]
            out[put, k] = w[put]
            used += 1
    return out, used


def witnesses(days):
    """Returns of the desk's other prices, column by name."""
    sys.path[:0] = [str(ROOT / "scripts/research/best_stock"), str(ROOT / "scripts/nl")]
    import run

    d = run.load(LAST)
    out = {"store": d["close"].pct_change(fill_method=None)}
    close = pd.read_parquet(panel.store().parents[1] / "ext/us_panel/close.parquet").loc[:LAST]
    out["us_panel"] = close.pct_change(fill_method=None)
    return out


def b_test(days, secs, R, M, H, E, rsp: pd.Series) -> dict:
    res = {}
    for name, W in witnesses(days).items():
        X, used = matched(days, secs, R, M, W)
        both = M & H & np.isfinite(X) & np.isfinite(R)
        # the same names and days for both; a line without the other source's return is left out that day
        have = np.where(both, R, np.nan), np.where(both, X, np.nan)
        ours = port(days, have[0], both, both, E)
        theirs = port(days, have[1], both, both, E)
        first = pd.Timestamp(FIRST) if name == "store" else max(pd.Timestamp("2016-02-01"), pd.Timestamp(FIRST))
        series = {k: s.loc[first:LAST] for k, s in (("panel", ours), ("witness", theirs), ("rsp", rsp))}
        share = both.sum(axis=1) / np.maximum((M & H).sum(axis=1), 1)
        year = pd.Series(share, days).loc[first:LAST]
        res[name] = {"columns_matched": used, "share_of_members_both_have_by_year": year.groupby(year.index.year).mean().round(3).to_dict(),
                     "panel~witness": stats(series["panel"], series["witness"]), "witness~rsp": stats(series["witness"], series["rsp"]),
                     "panel~rsp": stats(series["panel"], series["rsp"])}
        print(f"\n== B. WITNESS {name}", json.dumps(res[name]))
        print(by_year({"series": series, "of": [("panel", "witness"), ("witness", "rsp"), ("panel", "rsp")]}).to_string())
    return res


def main() -> None:
    days, secs, R, M, H, E = matrices()
    rsp, dollars = fund("RSP")
    base, parts = port(days, R, M, H, E, keep=True)
    out = {"a": stats(base, rsp)}
    print("== A. PANEL EQUAL WEIGHT ~ RSP", json.dumps(out["a"]))

    out["b"] = b_test(days, secs, R, M, H, E, rsp)

    spy, _ = fund("SPY")
    idx = pd.read_parquet(panel.store().parents[1] / "ext/index_daily/clean/daily.parquet", columns=["close", "symbol"])
    tr = idx[idx.symbol == "^SP500TR"].close
    tr.index = pd.to_datetime(tr.index)
    tr = tr.loc[:LAST].sort_index().pct_change()
    out["c"] = {"spy~sp500tr": stats(spy, tr)}
    print("\n== C. SPY ~ S&P 500 total return index", json.dumps(out["c"]))
    print(by_year({"series": {"spy": spy, "index": tr}, "of": [("spy", "index")]}).T.to_string())
    nav = pd.read_csv(panel.store().parents[1] / "ext/etf_daily/clean/second_source_nav.csv")
    print("funds in second_source_nav:", ", ".join(nav.ticker), "| RSP among them:", "RSP" in set(nav.ticker))
    print(nav[["ticker", "median_abs_premium_bp", "median_abs_return_diff_bp", "p99_abs_return_diff_bp"]].round(1).to_string(index=False))

    q = pd.DataFrame({"a": base, "b": rsp, "usd": dollars}).loc[FIRST:LAST].dropna()
    q["third"] = pd.qcut(q.usd, 3, labels=["least traded", "middle", "most traded"])
    g = q.groupby("third", observed=True)
    out["d"] = {str(k): {"days": len(x), "median_usd_m": round(x.usd.median() / 1e6, 1), "corr": round(x.a.corr(x.b), 5),
                         "sd_difference_bp": round(float((x.a - x.b).std()) * 1e4, 2)} for k, x in g}
    y = q.groupby(q.index.year)
    print("\n== D. BY RSP's DOLLARS TRADED", json.dumps(out["d"]))
    print(pd.DataFrame({"median USD m": y.usd.median() / 1e6, "corr": y.apply(lambda x: x.a.corr(x.b)),
                        "sd diff bp": y.apply(lambda x: (x.a - x.b).std() * 1e4)}).round(4).to_string())

    def line(y_, fee=0.0):
        s = y_ - fee / 252
        z = pd.DataFrame({"a": s, "b": rsp}).loc[FIRST:LAST].dropna()
        ann = (1 + z).prod() ** (252 / len(z)) - 1
        return {"corr": round(float(z.a.corr(z.b)), 6), "gap_pts": round(float(100 * (ann.a - ann.b) - (0 if fee else 100 * FEE)), 3)}

    out["e"] = {"base": line(base), "fee_as_daily_deduction": line(base, FEE),
                "changes_one_day_later": line(port(days, R, M, H, E, swap="next day")),
                "changes_only_at_rebalance_(checker)": line(port(days, R, M, H, E, swap="hold")),
                "rebalance_first_session_after_third_friday": line(port(days, R, M, H, E, reset=resets(days, after=True))),
                "daily_equal_weight": line(port(days, R, M, H, E, daily=True))}
    print("\n== E. READINGS\n" + pd.DataFrame(out["e"]).T.to_string())

    d = (base - rsp).loc[FIRST:LAST].dropna()
    top = d.abs().sort_values(ascending=False).head(20).index
    change = np.zeros(len(days), bool)
    change[1:] = ((M[1:] != M[:-1]) & H[1:]).any(axis=1)
    near = resets(days)
    back = reb = chg = one = before = 0
    for day in top:
        k = days.get_loc(day)
        nxt, prv = d.get(days[k + 1], 0.0) if k + 1 < len(days) else 0.0, d.get(days[k - 1], 0.0)
        back += bool(nxt * d[day] < 0 and abs(nxt) >= 0.5 * abs(d[day]))
        before += bool(prv * d[day] < 0 and abs(prv) >= 0.5 * abs(d[day]))
        reb += bool({k, k - 1} & near)
        chg += bool(change[k])
        one += bool(np.abs(parts[k][1]).max() >= 0.5 * abs(d[day]))
    out["f"] = {"days": 20, "come_back_next_session": back, "undo_the_day_before": before,
                "either": int(sum(1 for day in top if _bounce(d, days, day))), "rebalancing_day_or_the_next": reb, "index_change_that_day": chg,
                "one_member_moves_it_by_half": one, "by_year": pd.Series(top.year).value_counts().sort_index().to_dict(),
                "median_abs_difference_top20_pts": round(float(100 * d.abs().loc[top].median()), 2)}
    print("\n== F. THE 20 DAYS FARTHEST APART", json.dumps(out["f"]))
    z = pd.DataFrame({"a": base, "b": rsp}).loc[FIRST:LAST].dropna()
    rest = z.drop(top)
    out["f"]["corr_without_these_20_days"] = round(float(rest.a.corr(rest.b)), 5)
    print("correlation without these 20 days:", out["f"]["corr_without_these_20_days"])
    out["g_added_after_a_to_f"] = other_closes(base, rsp, spy, tr)
    (panel.store() / "panel_rsp.json").write_text(json.dumps(out, indent=1, default=str))


def other_closes(base, rsp, spy, tr) -> dict:
    """ADDED AFTER a to f had been seen: the same two funds' closes from the desk's other vendor
    (data/store/daily). It asks whether the fault is the fund or this vendor's fund table."""
    res = {}
    for name, mine in (("RSP", rsp), ("SPY", spy)):
        x = pd.read_parquet(panel.store().parents[1] / "daily" / f"{name}.parquet")
        x.index = pd.to_datetime(x.index if isinstance(x.index, pd.DatetimeIndex) else x["date"])
        other = x.loc[:LAST, "adj_close" if "adj_close" in x else "close"].pct_change(fill_method=None)
        ref, lab = (base, "panel") if name == "RSP" else (tr, "sp500tr")
        res[name] = {f"store {name} ~ {lab}": stats(other, ref), f"sharadar {name} ~ store {name}": stats(mine, other)}
        print(f"\n== G (added). {name}", json.dumps(res[name]))
        print(by_year({"series": {"store": other, "sharadar": mine, lab: ref}, "of": [("store", lab), ("sharadar", lab), ("sharadar", "store")]}).T.to_string())
    return res


def _bounce(d, days, day) -> bool:
    k = days.get_loc(day)
    return any(0 <= j < len(days) and d.get(days[j], 0.0) * d[day] < 0 and abs(d.get(days[j], 0.0)) >= 0.5 * abs(d[day]) for j in (k - 1, k + 1))


if __name__ == "__main__":
    main()
