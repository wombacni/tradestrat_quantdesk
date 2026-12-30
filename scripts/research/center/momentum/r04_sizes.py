# ruff: noqa: E501, B023, B905
"""momentum-r04, step 2: net assets of each single-share fund by day, July 2022 to December 2024.

Anchors: net assets at the reported quarter ends (N-PORT), up to report date 31 December 2024.
Between them: the fund's own daily return (its price with dividends) and the month's net flow from
N-PORT, spread over the days (a) evenly, (b) by the fund's dollars traded. Forward from each anchor;
the miss at the next anchor is printed and then closed evenly in logs. Statistics only.
"""

import glob
import os
import re
import sys

import numpy as np
import pandas as pd

END = pd.Timestamp("2024-12-31")
R = os.environ["QUANTDESK_STORE"] + "/ext/sec_nport_holdings/raw/data/"
OUT = sys.argv[1]
WORD = {
    "NVIDIA": "NVDA",
    "TESLA": "TSLA",
    "APPLE": "AAPL",
    "MICROSOFT": "MSFT",
    "ALPHABET": "GOOGL",
    "BRKB": "BRK.B",
}


def rd(kind):
    return pd.concat(
        [pd.read_parquet(f) for f in glob.glob(R + kind + "/**/*.parquet", recursive=True)],
        ignore_index=True,
    )


def key(name: str):
    n = str(name).upper()
    iss = next(
        (
            v
            for k, v in (
                ("DIREXION", "DIREXION"),
                ("GRANITE", "GRANITE"),
                ("REX", "T-REX"),
                ("DEFIANCE", "DEFIANCE"),
                ("TRADR", "TRADR"),
                ("AXS", "TRADR"),
                ("LEVERAGE SHARES", "LEVSH"),
            )
            if k in n
        ),
        None,
    )
    w = re.sub(r"[^A-Z0-9. ]", " ", n).split()
    side = 1 if {"BULL", "LONG"} & set(w) else -1 if {"BEAR", "SHORT", "INVERSE"} & set(w) else 0
    m = next((x for x in w if re.fullmatch(r"\d(\.\d+)?X|\d{2,3}X", x)), "")
    m = {"125X": "1.25X", "15X": "1.5X", "175X": "1.75X"}.get(m, m)
    return iss, side, m, [WORD.get(x, x) for x in w]


def main():
    F = pd.read_pickle(OUT + "/funds.pkl")
    F = F[F.share.ne("DATA")]
    fil, fl = rd("filings"), rd("flows")
    for d, c in ((fil, "report_date"), (fl, "month_end")):
        d[c] = pd.to_datetime(d[c])
    fil = fil[(fil.report_date <= END) & (fil.report_date >= "2022-07-01")]
    fl = fl[
        (fl.month_end <= END) & (fl.month_end >= "2022-07-01")
    ]  # rows of 2024 out of 2025 reports are kept
    neg = fl.redemption < 0
    print(
        "rows with a negative redemption since July 2022 (some issuers file it with a minus, net_flow then adds it):",
        int(neg.sum()),
        "of",
        len(fl),
        "series",
        fl[neg].series_id.nunique(),
    )
    fl["net_flow"] = fl.sales.fillna(0) + fl.reinvestment.fillna(0) - fl.redemption.abs().fillna(0)
    names = (
        pd.concat([fil[["series_id", "series_name"]], rd("filings")[["series_id", "series_name"]]])
        .dropna()
        .drop_duplicates()
    )
    ks = [(s, key(n)) for s, n in names.itertuples(index=False)]
    link = {}
    for r in F.itertuples():
        i, side, m, _ = key(r.name)
        hit = {s for s, (i2, sd2, m2, w2) in ks if i2 == i and i and sd2 == side and r.share in w2}
        # an issuer with two funds of one direction on one share: the multiple decides
        if len(hit) > 1:
            hit2 = {s for s, (i2, sd2, m2, w2) in ks if s in hit and m2 == m}
            hit = hit2 or hit
        link[r.fund] = sorted(hit)
    print(
        "funds",
        len(F),
        "linked to one series",
        sum(len(v) == 1 for v in link.values()),
        "to several",
        {k: v for k, v in link.items() if len(v) > 1},
        "to none",
        [k for k, v in link.items() if not v],
    )
    pf = pd.read_pickle(OUT + "/pf.pkl")
    out, miss = [], []
    for r in F.itertuples():
        ids = link[r.fund]
        if not ids:
            continue
        a = (
            fil[fil.series_id.isin(ids)]
            .sort_values("filed_date")
            .drop_duplicates("report_date", keep="last")
            .set_index("report_date")
            .net_assets.sort_index()
        )
        f = (
            fl[fl.series_id.isin(ids)]
            .sort_values("filed_date")
            .drop_duplicates("month_end", keep="last")
            .set_index("month_end")
            .net_flow.sort_index()
        )
        p = pf[pf.ticker.eq(r.fund)].set_index("date").sort_index()
        if a.empty or p.empty:
            continue
        ret, dv = p.closeadj.pct_change(fill_method=None).fillna(0), p.close * p.volume
        for way in ("even", "volume"):
            w = pd.Series(1.0, p.index) if way == "even" else dv.clip(lower=0)
            mon = p.index.to_period("M")
            sh = w / w.groupby(mon).transform("sum").replace(0, np.nan)
            flow = (
                sh
                * pd.Series(
                    mon.map(lambda q: f.get(q.to_timestamp("M").normalize(), 0.0)), p.index
                ).astype(float)
            ).fillna(0)
            lvl = pd.Series(np.nan, p.index)
            cur, marks, prev = 0.0, dict(a.items()), None
            anchors = {
                p.index[p.index <= d][-1]: v
                for d, v in marks.items()
                if (p.index <= d).any() and v > 0
            }
            for t in p.index:
                cur = cur * (1 + ret[t]) + flow[t]
                cur = max(cur, 0.0)
                lvl[t] = cur
                if t in anchors:
                    gap = np.log(anchors[t] / cur) if cur > 0 else np.nan
                    if way == "volume" or prev is not None:
                        miss.append((r.fund, r.share, way, t, prev is None, gap, anchors[t]))
                    seg = lvl.loc[prev:t].index if prev is not None else lvl.loc[:t].index
                    seg = seg[1:] if prev is not None else seg
                    if np.isfinite(gap):
                        lvl.loc[seg] = lvl.loc[seg] * np.exp(
                            gap * np.arange(1, len(seg) + 1) / len(seg)
                        )
                    cur, prev = anchors[t], t
            out.append(
                pd.DataFrame(
                    {
                        "fund": r.fund,
                        "share": r.share,
                        "way": way,
                        "date": p.index,
                        "na": lvl.values,
                        "flow": flow.values,
                        "dv": dv.values,
                        "ret": ret.values,
                    }
                )
            )
    D, X = (
        pd.concat(out),
        pd.DataFrame(miss, columns=["fund", "share", "way", "date", "first", "gap", "na"]),
    )
    x = X[~X["first"]]
    print("\nchain check, miss at the next reported quarter end, log points x100 (before closing):")
    for way, g in x.groupby("way"):
        for lab, h in (("all", g), ("over 20m", g[g.na > 2e7]), ("over 200m", g[g.na > 2e8])):
            print(
                f"  {way:7s}{lab:10s} n {len(h):4d}  median |miss| {100 * h.gap.abs().median():5.1f}  90th {100 * h.gap.abs().quantile(0.9):6.1f}  median {100 * h.gap.median():5.1f}"
            )
    e, v = (D[D.way.eq(w)].set_index(["fund", "date"]).na for w in ("even", "volume"))
    q = (np.log(e / v))[(v > 2e7) & (e > 0)].abs() * 100
    print(
        "two ways of spreading the flow, |log gap| x100: median",
        q.median().round(1),
        "90th",
        q.quantile(0.9).round(1),
        "99th",
        q.quantile(0.99).round(1),
    )
    z = D[D.way.eq("volume")].copy()
    z["m"] = z.date.dt.to_period("M")
    big = (
        z.sort_values("date")
        .groupby(["share", "fund", "m"])
        .na.last()
        .groupby(["share", "m"])
        .sum()
        .unstack("m")
        / 1e6
    )
    print("\nnet assets, all funds on a share, $m, end of month:")
    print(
        big[[c for c in big.columns if c.month in (6, 9, 12, 3)]]
        .round(0)
        .fillna(0)
        .astype(int)
        .sort_values(big.columns[-1], ascending=False)
        .to_string()
    )
    # what one day's flow can be: the month's net flow against size
    g = z.groupby(["fund", "m"]).agg(flow=("flow", "sum"), na=("na", "mean"))
    g = g[g.na > 2e7]
    print(
        "month's net flow / mean size: median |.|",
        (g.flow / g.na).abs().median().round(2),
        "90th",
        (g.flow / g.na).abs().quantile(0.9).round(2),
    )
    D.to_pickle(OUT + "/sizes.pkl")


if __name__ == "__main__":
    main()
