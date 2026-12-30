"""Independent recomputation of the gate mo_semis_close (momentum-r04), written from the plan alone.

Reads nothing dated or filed after 2021. Prints statistics only. Argument: a folder for the output.
"""

from __future__ import annotations

import glob
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[4]))
from quantdesk import minute_store as ms  # noqa: E402
from quantdesk import store, universes  # noqa: E402

EXT = store.root(None) / "ext"
LAST = pd.Timestamp("2021-12-31")
SPRING = (pd.Timestamp("2020-02-20"), pd.Timestamp("2020-04-30"))


# ---------------------------------------------------------------- loading
def daily(kind: str, names: list[str]) -> dict[str, pd.DataFrame]:
    d = pd.read_parquet(
        EXT / f"sharadar/clean/{kind}.parquet",
        columns=["ticker", "date", "close", "closeadj", "closeunadj"],
        filters=[("ticker", "in", names)],
    )
    d["date"] = pd.to_datetime(d["date"])
    d = d[(d.date >= "2015-06-01") & (d.date <= LAST)]
    return {k: g.set_index("date").sort_index() for k, g in d.groupby("ticker")}


def reports() -> tuple[pd.DataFrame, pd.DataFrame]:
    """Filings and share lines of SOXL and SOXS, filing quarters up to 2021 only."""
    base = EXT / "sec_nport_holdings/raw/data"
    kinds = [f"{y}q{q}" for y in (2019, 2020, 2021) for q in (1, 2, 3, 4)]

    def read(folder, **kw):
        files = [f for k in kinds for f in glob.glob(str(base / folder / f"kind={k}/*.parquet"))]
        return pd.concat([pd.read_parquet(f, **kw) for f in files], ignore_index=True)

    f = read("filings")
    name = f.series_name.fillna("")
    f = f[name.str.contains("Direxion Daily Semiconductor (?:Bull|Bear) 3X")].copy()
    f["fund"] = np.where(f.series_name.str.contains("Bull"), "SOXL", "SOXS")
    for c in ("filed_date", "report_date"):
        f[c] = pd.to_datetime(f[c])
    f = f[f.filed_date <= LAST].sort_values("filed_date")
    f = f.drop_duplicates(["fund", "report_date"], keep="first")
    h = read("holdings", filters=[("accession_number", "in", list(f.accession_number))])
    h = h[h.asset_category.fillna("").str.startswith("EC") & (h.value_usd > 0)]
    h = h.merge(f[["accession_number", "fund", "net_assets", "filed_date"]], on="accession_number")
    return f, h[h.fund == "SOXL"].copy()


def bars_of(ticker: str, spans) -> pd.DataFrame:
    """One row per session: the few prices the rule needs, raw (as traded)."""
    out = []
    for a, b in spans:
        x = ms.read_bars(ticker, a, b, session="regular", adjusted=False, source="alpaca")
        if not len(x):
            continue
        day = x.index.normalize()
        mins = x.index.hour * 60 + x.index.minute
        x = x.assign(day=day, mins=mins, dv=x.close * x.volume)

        def pick(lo, hi, col, how, x=x):
            y = x[(x.mins >= lo) & (x.mins <= hi)].groupby("day")[col]
            return y.first() if how == "first" else y.last()

        t = lambda h, m: h * 60 + m  # noqa: E731
        r = pd.DataFrame(
            {
                "p1540": pick(0, t(15, 39), "close", "last"),
                "p1540_min": pick(0, t(15, 39), "mins", "last"),
                "entry": pick(t(15, 41), t(15, 45), "open", "first"),
                "entry_min": pick(t(15, 41), t(15, 45), "mins", "first"),
                # close of the 15:42 bar; if it is missing, of the next one up to 15:45
                "c1542": pick(t(15, 42), t(15, 45), "close", "first"),
                "lastbar": pick(0, t(15, 59), "close", "last"),
                "half": x[(x.mins >= t(15, 30)) & (x.mins <= t(15, 59))].groupby("day").dv.sum(),
            },
            index=pd.DatetimeIndex(sorted(set(day)), name="date"),
        )
        out.append(r)
    return pd.concat(out) if out else pd.DataFrame()


def panel(names, sharadar_name, day, cal) -> pd.DataFrame:
    """Long panel date x ticker with move, official close, usual half hour and identity flag."""
    spans = [("2015-12-01", "2019-08-31"), ("2019-09-01", "2021-12-31")]
    out = []
    for tk in names:
        d = day.get(sharadar_name(tk))
        r = bars_of(tk, spans)
        if d is None or not len(r):
            continue
        idx = cal.index
        r = r.reindex(idx)
        d = d.reindex(idx)
        r["off"] = d.closeunadj
        r["prev"] = d.close.shift(1) * d.closeunadj / d.close
        half = r.half.where(~cal.early_close.astype(bool))
        r["usual"] = half.rolling(20, min_periods=10).median().shift(1)
        # identity: did the bars of the evening before end near the daily close of that evening?
        gap = (r.lastbar / r.off - 1).abs()
        r["bad"] = gap.shift(1) > 0.10
        r["ticker"] = tk
        out.append(r.reset_index().rename(columns={"index": "date"}))
    p = pd.concat(out, ignore_index=True)
    p["move"] = p.p1540 / p.prev - 1
    return p


# ---------------------------------------------------------------- statistics
def mean_t(v: pd.Series) -> dict:
    v = v.dropna()
    se = v.std(ddof=1) / np.sqrt(len(v))
    return {"bp": v.mean(), "err": se, "t": v.mean() / se, "days": len(v)}


def demean(a: np.ndarray, w: np.ndarray, g1: np.ndarray, g2: np.ndarray) -> np.ndarray:
    """Weighted two-way demeaning by alternating projections."""
    a = a.astype(float).copy()
    s1, s2 = np.bincount(g1, w), np.bincount(g2, w)
    for _ in range(20000):
        step = 0.0
        for g, s in ((g1, s1), (g2, s2)):
            m = np.stack([np.bincount(g, w * a[:, j]) / s for j in range(a.shape[1])], axis=1)
            a -= m[g]
            step = max(step, np.abs(m).max())
        if step < 1e-12:
            return a
    raise RuntimeError("demeaning did not converge")


def slope(c: pd.DataFrame, weighted=True, thin_term=True) -> dict:
    g1 = pd.factorize(c.date)[0]
    g2 = pd.factorize(c.ticker)[0]
    w = c.day_w.to_numpy() if weighted else np.ones(len(c))
    w = w / w.mean()
    cols = ["r", "ord_n"] + (["thinmove"] if thin_term else [])
    z = demean(c[cols].to_numpy(), w, g1, g2)
    y, x = z[:, 0], z[:, 1:]
    bread = np.linalg.inv(x.T @ (w[:, None] * x))
    beta = bread @ (x.T @ (w * y))
    e = y - x @ beta
    score = np.stack([np.bincount(g1, w * e * x[:, j]) for j in range(x.shape[1])], axis=1)
    v = bread @ (score.T @ score) @ bread
    return {"bp": beta[0], "err": np.sqrt(v[0, 0]), "t": beta[0] / np.sqrt(v[0, 0])}


def normalise(c: pd.DataFrame) -> pd.DataFrame:
    c = c.copy()
    cut = np.minimum(c.order, c.order.quantile(0.99))
    c["ord_n"] = cut / cut.mean()
    thin = c.w / c.usual
    mv = c.groupby("date").move.transform(lambda s: s.abs().mean())
    c["thinmove"] = (thin / thin.mean()) * (mv / mv.mean())
    return c


# ---------------------------------------------------------------- the rule
def signed(p: pd.DataFrame, entry="entry", exit_="off") -> pd.Series:
    return p.sig * (p[exit_] / p[entry] - 1) * 1e4


def cases(p, days, held_of, entry="entry", exit_="off"):
    """Member cases; ``held_of(day)`` gives a frame ticker -> weight."""
    out = []
    by_day = {d: g.set_index("ticker") for d, g in p[p.date.isin(days.index)].groupby("date")}
    for d, row in days.iterrows():
        held = held_of(d)
        g = by_day[d].reindex(held.index).join(held)
        g = g.assign(date=d, sig=row.sig)
        out.append(g.reset_index().rename(columns={"index": "ticker"}))
    c = pd.concat(out, ignore_index=True)
    c["r"] = signed(c, entry, exit_)
    return c.dropna(subset=["r", "move"])[lambda x: ~x.bad.astype(bool)].copy()


def main_by_day(c, q, days, entry="entry", exit_="off", how="mean") -> pd.Series:
    x = q[q.date.isin(days.index)].set_index("date")
    hedge = days.sig * (x[exit_] / x[entry] - 1).reindex(days.index) * 1e4
    return c.groupby("date").r.agg(how) - 1.2 * hedge


def matched(c, p, pool_member, days) -> tuple[pd.Series, float]:
    pp = p[p.date.isin(days.index)].dropna(subset=["move", "entry", "off"])
    pp = pp[~pp.bad.astype(bool)]
    by_day = {d: g.sort_values("ticker") for d, g in pp.groupby("date")}
    out, gaps = {}, []
    for d, m in c.groupby("date"):
        g = by_day[d]
        g = g[g.ticker.isin(pool_member(d))]
        mv = g.move.to_numpy()
        rr = (days.sig[d] * (g.off / g.entry - 1) * 1e4).to_numpy()
        diff = []
        for mm, r in zip(m.move, m.r, strict=True):
            dist = np.abs(mv - mm)
            k = np.argsort(dist, kind="stable")[:3]
            gaps.extend(dist[k])
            diff.append(r - rr[k].mean())
        out[d] = np.mean(diff)
    return pd.Series(out), float(np.median(gaps) * 100)


def no_spring(x):
    idx = x.index if isinstance(x, pd.Series) else x.date
    keep = ~((idx >= SPRING[0]) & (idx <= SPRING[1]))
    return x[np.asarray(keep)]


def main(outdir: str) -> None:
    cal = ms.sessions("2015-12-01", "2021-12-31", source="alpaca")
    filings, hold = reports()
    tk = pd.read_parquet(EXT / "sharadar/clean/tickers.parquet")
    tk = tk[tk.table == "stocks"]
    cus = {c: r.ticker for r in tk.itertuples() for c in str(r.cusips).split()}
    hold["ticker"] = hold.cusip.map(cus)
    assert hold.ticker.notna().all()
    held_ever = set(hold.ticker)
    sic = dict(zip(tk.ticker, tk.siccode, strict=True))

    members = {n: universes.membership(n, cal.index) for n in ("sp500", "ndx100")}
    both = members["sp500"].join(members["ndx100"], how="outer", lsuffix="_a", rsuffix="_b")
    both.columns = [c.removesuffix("_a").removesuffix("_b") for c in both.columns]
    both = both.fillna(False).astype(bool).T.groupby(level=0).any().T
    shar = lambda t: t.replace("-", ".")  # noqa: E731
    have = set(ms.tickers(source="alpaca"))
    pool = [
        t
        for t in both.columns[both.any()]
        if t in have
        and t not in held_ever
        and str(sic.get(shar(t), "")).split(".")[0] not in ("3674", "3559")
    ]
    names = sorted((held_ever & have) | set(pool))
    day = daily("stocks", sorted({shar(t) for t in names}))
    fday = daily("funds", ["SOXX", "QQQ", "SOXL", "SOXS"])

    p = panel(names, shar, day, cal)
    q = panel(["QQQ"], shar, fday, cal)
    s = panel(["SOXX"], shar, fday, cal)

    poolset = set(pool)
    pool_member = lambda d: [t for t in both.columns[both.loc[d]] if t in poolset]  # noqa: E731

    def event_days(a, b):
        x = s.set_index("date").loc[a:b]
        x = x[(x.move.abs() > 0.02) & ~cal.early_close.astype(bool).reindex(x.index)]
        return pd.DataFrame({"sig": np.sign(x.move), "soxx": x.move})

    days = event_days("2020-01-01", "2021-12-31")

    ret = fday["SOXX"].closeadj.pct_change()
    day_w = 1 / (ret**2).rolling(20).mean().shift(1)

    def report_of(fund, d):
        f = filings[(filings.fund == fund) & (filings.filed_date < d)]
        return f.iloc[-1]

    def size(fund, d):
        r = report_of(fund, d)
        c = fday[fund].close
        return r.net_assets * c[c.index < d].iloc[-1] / c[: r.report_date].iloc[-1]

    def make_held(weights):
        def held_of(d):
            r = report_of("SOXL", d)
            h = hold[hold.accession_number == r.accession_number]
            h = h.groupby("ticker").value_usd.sum()
            w = h / (r.net_assets if weights == "nav" else h.sum())
            return w.rename("w").to_frame()

        return held_of

    res: dict = {}

    def gate(weights, label):
        c = cases(p, days, make_held(weights))
        money = pd.Series({d: 6 * size("SOXL", d) + 12 * size("SOXS", d) for d in days.index})
        c["order"] = c.date.map(money) * c.w * c.date.map(days.soxx.abs()) / c.usual
        c["day_w"] = c.date.map(day_w)
        dropped = len(c) - len(c.dropna(subset=["order", "usual", "day_w"]))
        c = normalise(c.dropna(subset=["order", "usual", "day_w"]))
        m = main_by_day(c, q, days)
        md, gap = matched(c, p, pool_member, days)
        sp = c.date.between(*SPRING)
        o = {
            "days": int(c.date.nunique()),
            "days_by_year": {int(y): int(n) for y, n in m.groupby(m.index.year).size().items()},
            "spring_days": int(c[sp].date.nunique()),
            "cases": len(c),
            "cases_dropped_no_usual": dropped,
            "shares": int(c.ticker.nunique()),
            "shares_per_day": float(c.groupby("date").size().mean()),
            "order_median": float(c.order.median()),
            "order_mean": float(c.order.mean()),
            "order_median_by_year": c.groupby(c.date.dt.year).order.median().to_dict(),
            "match_gap_points": gap,
            "main": mean_t(m),
            "slope": slope(c),
            "matched": mean_t(md),
            "main_ns": mean_t(no_spring(m)),
            "slope_ns": slope(c[~sp]),
            "slope_ns_renormalised": slope(normalise(c[~sp])),
            "matched_ns": mean_t(no_spring(md)),
        }
        o["conditions"] = [
            bool(o["main"]["bp"] >= 5 and o["main"]["t"] > 1.65),
            bool(o["slope"]["t"] > 1.65),
            bool(o["matched"]["bp"] > 0),
            bool(min(o["main_ns"]["bp"], o["slope_ns"]["bp"], o["matched_ns"]["bp"]) > 0),
        ]
        res[label] = o
        return c, m, md

    gate("nav", "weights_of_net_assets")  # not taken: order median 13%, the plan says 22%
    c, m, md = gate("shares", "weights_of_share_lines")

    # described lines
    d_ = {}
    for y in (2020, 2021):
        d_[f"main_{y}"] = mean_t(m[m.index.year == y])
        d_[f"matched_{y}"] = mean_t(md[md.index.year == y])

    def halves(g):
        g = g.sort_values("order")
        k = len(g) // 2
        return g.r.iloc[-k:].mean() - g.r.iloc[:k].mean()

    d_["large_less_small"] = mean_t(pd.Series({d: halves(g) for d, g in c.groupby("date")}))
    d_["without_five_best"] = mean_t(m.sort_values().iloc[:-5])
    first = filings[(filings.fund == "SOXL")].iloc[0]
    old = hold[hold.accession_number == first.accession_number]
    old = old.groupby("ticker").value_usd.sum().rename("w").to_frame() / first.net_assets
    days_old = event_days("2016-01-01", "2019-08-31")
    co = cases(p, days_old, lambda d: old)
    mo = main_by_day(co, q, days_old)
    mdo, _ = matched(co, p, pool_member, days_old)
    d_["early_report_date"] = str(first.report_date.date())
    d_["early_cases"] = len(co)
    d_["early_main"] = mean_t(mo)
    d_["early_matched"] = mean_t(mdo)
    res["described"] = d_

    # attacks on the data, after the fact
    a = {}
    for label, en, ex in (
        ("entry_close_1542", "c1542", "off"),
        ("exit_last_bar", "entry", "lastbar"),
        ("both", "c1542", "lastbar"),
    ):
        x = cases(p, days, make_held("nav"), en, ex)
        a[label] = mean_t(main_by_day(x, q, days, en, ex))
    fresh = c[(c.entry_min == 941) & (c.p1540_min == 939)]
    a["only_fresh_bars"] = mean_t(main_by_day(fresh, q, days))
    a["share_of_cases_entry_after_1541"] = float((c.entry_min > 941).mean())
    a["share_of_cases_last_price_before_1539"] = float((c.p1540_min < 939).mean())
    a["median_of_members"] = mean_t(main_by_day(c, q, days, how="median"))
    loo = {t: main_by_day(c[c.ticker != t], q, days).mean() for t in c.ticker.unique()}
    a["leave_one_share_out_min_max"] = [float(min(loo.values())), float(max(loo.values()))]
    order = sorted(loo, key=loo.get)  # leaving out these lowers the figure most
    for k in (1, 3, 5):
        a[f"without_{k}_most_helpful_shares"] = mean_t(
            main_by_day(c[~c.ticker.isin(order[:k])], q, days)
        )
    per = c.groupby(["date"]).r.transform("mean")
    by_share = (c.r - per).groupby(c.ticker).mean()
    a["shares_above_day_mean"] = f"{int((by_share > 0).sum())} of {len(by_share)}"
    a["gap_last_bar_to_official_bp_median_abs"] = float(
        ((c.off / c.lastbar - 1).abs() * 1e4).median()
    )
    a["signed_last_bar_to_official_bp"] = float((c.sig * (c.off / c.lastbar - 1) * 1e4).mean())
    res["attacks"] = a

    # data checks: identity flags and daily close against the bars
    u = p[p.date.between("2016-01-01", LAST)]
    gap = (u.lastbar / u.off - 1).abs()
    res["data"] = {
        "pool_shares": len(pool),
        "ticker_days_flagged_identity": int((u.bad == True).sum()),  # noqa: E712
        "share_of_days_last_bar_within_1pct_of_close": float((gap.dropna() < 0.01).mean()),
        "member_cases_flag_free_gap_over_2pct": int(((c.off / c.lastbar - 1).abs() > 0.02).sum()),
    }
    out = Path(outdir)
    out.mkdir(parents=True, exist_ok=True)
    text = json.dumps(res, indent=1, default=float)
    (out / "recheck.json").write_text(text)
    pd.DataFrame({"main": m, "matched": md}).to_parquet(out / "my_days.parquet")
    c.to_parquet(out / "my_cases.parquet")
    print(text)


if __name__ == "__main__":
    main(sys.argv[1])
