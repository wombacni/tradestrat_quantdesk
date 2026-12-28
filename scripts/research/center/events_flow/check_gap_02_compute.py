# ruff: noqa  (checker's own recomputation of ef_gap_auction: orders, fills, repairs, like stocks, lead, statistics, account)
import json
import os
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import norm

STORE = Path(os.environ["QUANTDESK_STORE"])
EXT = STORE / "ext"
OUT = STORE / "nl_results/center/ef_gap_auction_check"
CUT = pd.Timestamp("2021-12-31")
# own reading: a short sale held back by Rule 201 counts as "order wanted" (no like stock); the trace switches it
RULE201_IS_WANTED = True
RUNGS = (0.75, 1.0, 1.25, 1.5)
REPAIRS = ["i_small_print", "ii_outside_range", "iii_overnight_step", "iv_close_apart"]


def nw(x, lags=5):
    x = np.asarray(x, float)
    n = len(x)
    if n < 10:
        return dict(n=n, mean_bp=float(x.mean() * 1e4) if n else np.nan)
    m = x.mean()
    e = x - m
    v = e @ e / n
    for l in range(1, lags + 1):
        v += 2 * (1 - l / (lags + 1)) * (e[l:] @ e[:-l]) / n
    se = np.sqrt(v / n)
    return dict(n=n, mean_bp=round(m * 1e4, 3), se_bp=round(se * 1e4, 3), t=round(m / se, 3),
                p=float(norm.sf(m / se)), lo_bp=round((m - 1.96 * se) * 1e4, 2), hi_bp=round((m + 1.96 * se) * 1e4, 2))


def day_series(c, col):
    """date x (long, short, both): mean over filled cases of a side; both = mean of the legs that had a fill."""
    g = c.groupby(["date", "s"])[col].mean().unstack()
    g = g.reindex(columns=[1, -1])
    g.columns = ["long", "short"]
    g["both"] = g[["long", "short"]].mean(axis=1)
    return g


def figures(c):
    out = {}
    for name, col in (("net", "net"), ("gross", "lead"), ("net2x", "net2"), ("raw", "sr")):
        g = day_series(c, col)
        out[name] = {leg: nw(g[leg].dropna()) for leg in ("both", "long", "short")}
    return out


def build_cases(s=None):
    s = pd.read_parquet(OUT / "stockday.parquet") if s is None else s
    assert s.date.max() <= CUT
    s["age"] = (s.date - s.Cdate).dt.days
    base = (s.C.notna() & (s.age <= 5) & (s.A >= 5) & (s["T"] >= 5e6) & (s.atr >= 0.01) & s.ex_kind.isna() & ~s.false_day)
    print("base stock-days", int(base.sum()), "of", len(s), "| no auction data (out):", int((base & ~s.has_auction_data).sum()))
    s = s[base & s.has_auction_data].reset_index(drop=True)
    move = s.pre / s.A - 1
    s["dist"] = move / s.atr
    s["wanted"] = s.dist.abs() >= 0.5625
    s["side"] = np.where(~s.wanted, 0, np.where(s.dist < 0, 1, -1))
    s["order"] = s.wanted & (move.abs() <= 0.40) & ~s.results & ~((s.side == -1) & s.r201)
    if not RULE201_IS_WANTED:
        s.loc[(s.side == -1) & s.r201, "wanted"] = False
    # repairs, first that applies
    r1 = s.usual_size.notna() & s.oo.notna() & (s.oo_size < 0.25 * s.usual_size)
    r2 = s.hi2.notna() & s.oo.notna() & ((s.oo < s.lo2 * (1 - 0.001)) | (s.oo > s.hi2 * (1 + 0.001)))
    # corrected after the comparison (section 9, point 2: the dividend is taken off "for every use" of the last close)
    r3 = ((s.raw_open / (s.raw_close_prev - s["div"]) - 1) - s.pgap).abs() > 0.03
    r4 = ((s.oc / s.raw_close - 1).abs() > 0.01) | ((s.oc_prev / s.raw_close_prev - 1).abs() > 0.01)
    s["repair"] = np.select([r1, r2, r3, r4], REPAIRS, default="")
    # places: ten a side, largest distance, ties alphabetical
    o = s[s.order].assign(ad=lambda z: z.dist.abs()).sort_values(["date", "side", "ad", "label"],
                                                                 ascending=[True, True, False, True])
    rank = o.groupby(["date", "side"]).cumcount()
    s["in_ten"] = False
    s.loc[rank[rank < 10].index, "in_ten"] = True
    return s


def exit_fallback(s):
    """No close of the day: next official auction of either kind, else the panel's last payment (orders only)."""
    miss = s.order & s.oo.notna() & s.oc.isna()
    n = int(miss.sum())
    if n:
        import pyarrow.dataset as pads
        labs = sorted(set(s.label[miss]))
        a = pads.dataset(str(EXT / "alpaca_auctions/raw")).to_table(
            columns=["label", "date", "side", "t", "p", "c"],
            filter=(pads.field("date") <= "2021-12-31") & pads.field("label").isin(labs)).to_pandas()
        a["date"] = pd.to_datetime(a.date)
        a = a.sort_values(["label", "date", "side"], ascending=[True, True, False])   # opening before closing
        ends = pd.read_parquet(EXT / "us_panel/ends.parquet")
        for i in s.index[miss]:
            z = a[(a.label == s.label[i]) & (a.date > s.date[i])]
            if len(z):
                s.loc[i, "oc"] = z.p.iloc[0]
            else:
                e = ends[(ends.label == s.pcol[i]) & (ends["last"] <= CUT)]
                paid = e.paid.iloc[0] if len(e) else np.nan
                reason = e.reason.iloc[0] if len(e) else "unknown"
                if not np.isfinite(paid):
                    paid = {"distress": -0.55, "unknown": -0.30, "worthless": -1.0}.get(reason, 0.0)
                s.loc[i, "oc"] = s.oo[i] * (1 + paid)
    print("orders with an opening and no close that day:", n)
    return s


def cases_of(s0=None):
    s = build_cases(s0)
    s = exit_fallback(s)

    # ---- like stocks
    ret = s.oc / s.oo - 1
    pool = ~s.wanted & ~s.results & s.oo.notna() & s.oc.notna() & (s.repair == "")
    near = pool & (((s.oo / s.A - 1).abs() / s.atr) < 0.5)
    z = s[["date", "grp"]].assign(u=ret / s.atr)
    a = z[near].groupby(["date", "grp"]).u.agg(["mean", "size"])
    b = z[pool].groupby(["date", "grp"]).u.agg(["mean", "size"])
    idx = b.index
    a = a.reindex(idx)
    wide = a["size"].fillna(0) < 20
    u = a["mean"].where(~wide, b["mean"])
    print("list-days:", len(idx), "with the wider set:", int(wide.sum()))
    s["u"] = u.reindex(pd.MultiIndex.from_arrays([s.date, s.grp])).to_numpy()
    # list gap: median over all stocks of the list passing steps 1-3
    lg = ((s.oo / s.A - 1) / s.atr).groupby([s.date, s.grp]).median()
    s["listgap"] = lg.reindex(pd.MultiIndex.from_arrays([s.date, s.grp])).to_numpy()

    # ---- cases
    o = s[s.order].copy()
    print("orders (stock-days):", len(o), "buy", int((o.side == 1).sum()), "short", int((o.side == -1).sum()),
          "| without opening by 15:30:", int(o.oo.isna().sum()))
    parts = []
    for k in RUNGS:
        v = o.A * (1 - o.side * k * o.atr)
        hund = np.round(v * 100, 6)
        lim = np.where(o.side == 1, np.floor(hund), np.ceil(hund)) / 100
        L = np.round(lim * 1e4)
        P = np.round(o.oo * 1e4)
        fill = o.oo.notna() & np.where(o.side == 1, P <= L - 100, P >= L + 100)
        c = o[fill].copy()
        c["k"], c["limit"] = k, lim[fill.to_numpy()]
        parts.append(c)
    c = pd.concat(parts, ignore_index=True)
    c["s"] = c.side
    c["r"] = c.oc / c.oo - 1
    c["sr"] = c.s * c.r
    c["like"] = c.u * c.atr
    c["lead"] = c.s * (c.r - c["like"])
    q = 100 * 2500 / c["T"]
    c["cost_bp"] = np.maximum(7.0, 1 + 50 * np.sqrt(q))
    c["net"] = c.lead - c.cost_bp / 1e4
    c["net2"] = c.lead - 2 * c.cost_bp / 1e4
    counts = dict(orders=len(o), filled_cases=len(c), filled_cases_buy=int((c.s == 1).sum()),
                  filled_cases_short=int((c.s == -1).sum()),
                  filled_stockdays=int(c.drop_duplicates(["date", "label"]).shape[0]))
    counts["repaired_orders"] = o.repair.value_counts().to_dict()
    counts["repaired_cases"] = c.repair.value_counts().to_dict()
    nolike = c.lead.isna()
    counts["cases_without_like"] = int(nolike.sum())
    allc = c[~nolike]
    rep = allc[allc.repair == ""].copy()
    counts["cases_judged"] = len(rep)
    print(counts)

    return s, c, counts, allc, rep


def main():
    s, c, counts, allc, rep = cases_of()
    res = dict(counts=counts)
    res["main"] = figures(rep)
    res["without_repairs"] = figures(allc)
    res["cost_mean_of_days_bp"] = float(day_series(rep, "cost_bp")["both"].mean())
    res["cost_mean_cases_bp"] = float(rep.cost_bp.mean())
    g = day_series(rep, "net")
    gg = day_series(rep, "lead")

    # ---- conditions
    cond = {}
    m = res["main"]["net"]["both"]
    cond["1"] = dict(mean_bp=m["mean_bp"], p=m["p"], passed=bool(m["mean_bp"] > 0 and m["p"] < 0.05))
    w = nw(g.both[g.index.year != 2020].dropna())
    best = g.both.nlargest(10).index
    b10 = nw(g.both.drop(best).dropna())
    cond["2"] = dict(without_2020=w, without_10_best=b10, passed=bool(w["mean_bp"] > 0 and b10["mean_bp"] > 0))
    gap_case = ((rep.s == 1) & (rep.listgap < -0.5)) | ((rep.s == -1) & (rep.listgap > 0.5))
    f3 = figures(rep[~gap_case])
    cond["3"] = dict(net=f3["net"], gross=f3["gross"], cases_out=int(gap_case.sum()),
                     passed=bool(f3["net"]["both"]["mean_bp"] > 0))
    ex = {"NYSE": rep[rep.oo_x == "N"], "Nasdaq": rep[rep.oo_x.isin(["T", "Q"])], "other": rep[~rep.oo_x.isin(["N", "T", "Q"])]}
    res["by_exchange"] = {k: dict(cases=len(v), **figures(v)) for k, v in ex.items()}
    n4, q4 = res["by_exchange"]["NYSE"]["gross"]["both"]["mean_bp"], res["by_exchange"]["Nasdaq"]["gross"]["both"]["mean_bp"]
    cond["4"] = dict(nyse_gross_bp=n4, nasdaq_gross_bp=q4, passed=bool(n4 > 0 and q4 > 0))

    # ---- years, lists
    res["years"] = {}
    for y, v in rep.groupby(rep.date.dt.year):
        f = figures(v)
        res["years"][int(y)] = dict(cases=len(v), net=f["net"], gross=f["gross"])
    res["lists"] = {}
    for grp, name in ((1, "sp500_ndx"), (2, "sp400"), (3, "sp600")):
        v = rep[rep.grp == grp]
        f = figures(v)
        res["lists"][name] = dict(cases=len(v), net=f["net"], gross=f["gross"])

    # ---- account
    cal = pd.DatetimeIndex(pd.read_parquet(EXT / "us_panel/price.parquet", columns=["date"],
                                           filters=[("date", "<=", CUT)]).index)
    sessions = cal[(cal >= pd.Timestamp("2017-02-01")) & (cal <= CUT)]

    def account(cases, start):
        ten = cases[cases.in_ten]
        by = {d: (v.s.to_numpy(float), v.limit.to_numpy(), v.oo.to_numpy(), v.oc.to_numpy(), v["T"].to_numpy(),
                  v.label.to_numpy()) for d, v in ten.groupby("date")}
        E = float(start)
        rows = []
        for d in sessions:
            pnl = pnl0 = cost = 0.0
            fills = names = 0
            if d in by:
                sd, lim, oo, oc, T, lab = by[d]
                place = 0.1 * E
                sh = np.floor(0.25 * place / lim)
                bp = np.maximum(7.0, 1 + 50 * np.sqrt(100 * place / T))
                cost = float((sh * oo * bp / 1e4).sum())
                pnl0 = float((sd * sh * (oc - oo)).sum())
                pnl = pnl0 - cost
                fills = int((sh > 0).sum())
                names = len(set(lab[sh > 0]))
            rows.append((d, E, pnl / E, pnl0 / E, fills, names))
            E += pnl
        x = pd.DataFrame(rows, columns=["date", "equity", "ret", "ret_before_cost", "fills", "names"]).set_index("date")
        return x

    def stats(r, fills):
        eq = np.r_[1.0, np.cumprod(1 + r.to_numpy())]
        dd = eq / np.maximum.accumulate(eq) - 1
        return dict(end_multiple=round(float(eq[-1]), 4), cagr_pct=round(float(eq[-1] ** (252 / len(r)) - 1) * 100, 3),
                    mean_x252_pct=round(float(r.mean() * 252) * 100, 3), vol_pct=round(float(r.std() * 252 ** 0.5) * 100, 3),
                    sharpe=round(float(r.mean() / r.std() * 252 ** 0.5), 3), max_dd_pct=round(float(dd.min()) * 100, 3),
                    worst_day_pct=round(float(r.min()) * 100, 3), sessions=len(r), filled_limits=int(fills.sum()),
                    days_without_fill=int((fills == 0).sum()))

    # the account trades repaired cases only (cases without a like stock are traded too)
    traded = c[c.repair == ""]
    acc = account(traded, 25000)
    half = acc.ret / 2
    res["account"] = {
        "tenth_25000": stats(acc.ret, acc.fills),
        "fully_paid_25000_half_the_daily_return": stats(half, acc.fills),
        "tenth_25000_before_cost": stats(acc.ret_before_cost, acc.fills),
        "tenth_25000_unrepaired": stats(account(c, 25000).ret, account(c, 25000).fills),
        "years_tenth": {int(y): round(float((1 + v).prod() - 1) * 100, 3) for y, v in acc.ret.groupby(acc.index.year)},
        "years_fully_paid": {int(y): round(float((1 + v).prod() - 1) * 100, 3) for y, v in half.groupby(half.index.year)},
        "equity_end": float(acc.equity.iloc[-1] * (1 + acc.ret.iloc[-1])),
    }
    res["account_filled_stockdays"] = int(traded[traded.in_ten].drop_duplicates(["date", "label"]).shape[0])
    cond["5"] = dict(equity_end=res["account"]["equity_end"], passed=bool(res["account"]["equity_end"] > 25000))
    res["conditions"] = cond

    keep = ["date", "label", "pcol", "grp", "s", "k", "limit", "oo", "oc", "oo_x", "dist", "pre", "A", "atr", "T", "u",
            "r", "like", "lead", "cost_bp", "net", "repair", "in_ten", "listgap"]
    c[keep].to_parquet(OUT / "cases.parquet", index=False)
    d = g.add_prefix("net_").join(gg.add_prefix("gross_")).join(acc.add_prefix("acc_"), how="outer")
    d.rename_axis("date").to_csv(OUT / "daily.csv")
    s.to_parquet(OUT / "stockday_eligible.parquet", index=False)
    (OUT / "result.json").write_text(json.dumps(res, indent=1, default=float))
    print(json.dumps(res, indent=1, default=float))


if __name__ == "__main__":
    main()
