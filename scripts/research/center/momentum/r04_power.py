# ruff: noqa: E501, B023, B905
"""momentum-r04, step 4: could the size have been known on the day, and what can the sample show.

No direction is revealed: every day's returns get one random sign, so only the scatter is seen. To 31 Dec 2024.
"""

import glob
import os
import sys

import numpy as np
import pandas as pd

from quantdesk import minute_store as ms

sys.path.insert(0, os.path.dirname(__file__))
OUT = sys.argv[1]
S = os.environ["QUANTDESK_STORE"] + "/ext/"
END = pd.Timestamp("2024-12-31")


def size_known(floor=2e7):
    """three sizes a trader could have had: last FILED net assets rolled with the fund's return; the same scaled by the change of fund turnover; turnover alone"""
    Z = pd.read_pickle(OUT + "/sizes.pkl")
    Z = Z[Z.way.eq("volume")].sort_values(["fund", "date"]).reset_index(drop=True)
    from r04_sizes import R, key

    F = pd.read_pickle(OUT + "/funds.pkl")
    fil = pd.concat(
        [
            pd.read_parquet(
                f, columns=["series_id", "series_name", "report_date", "filed_date", "net_assets"]
            )
            for f in glob.glob(R + "filings/**/*.parquet", recursive=True)
        ]
    )
    fil["report_date"], fil["filed_date"] = (
        pd.to_datetime(fil.report_date),
        pd.to_datetime(fil.filed_date),
    )
    fil = fil[(fil.filed_date <= END) & (fil.report_date >= "2022-07-01")]
    ks = [
        (s, key(n))
        for s, n in fil[["series_id", "series_name"]].drop_duplicates().itertuples(index=False)
    ]
    out = []
    for r in F[F.share.ne("DATA")].itertuples():
        i, sd, m, _ = key(r.name)
        ids = {s for s, (i2, s2, m2, w2) in ks if i2 == i and s2 == sd and r.share in w2}
        g = Z[Z.fund.eq(r.fund)].set_index("date")
        a = (
            fil[fil.series_id.isin(ids)]
            .sort_values("filed_date")
            .drop_duplicates("report_date", keep="last")
        )
        idx = (1 + g.ret).cumprod()
        dv = g.dv.rolling(20, min_periods=5).mean()
        e = pd.DataFrame(
            {
                "fund": r.fund,
                "share": r.share,
                "na": g.na,
                "roll": np.nan,
                "turn": np.nan,
                "dv20": dv.shift(),
            }
        )
        for x in a.itertuples():
            at = g.index[g.index <= x.report_date]
            live = g.index > x.filed_date
            if len(at):
                e.loc[live, "roll"] = x.net_assets * idx[live] / idx[at[-1]]
                if dv[at[-1]] > 0:
                    e.loc[live, "turn"] = x.net_assets * dv.shift()[live] / dv[at[-1]]
        out.append(e.reset_index())
    E = pd.concat(out)
    E = E[E.na > floor]
    print(
        "size known on the day against the rebuilt size, funds over $",
        int(floor),
        "fund-days",
        len(E),
    )
    E["mix"] = np.sqrt(E.roll * E.turn)
    for c in ("roll", "turn", "mix"):
        d = np.log(E[c] / E.na).replace([np.inf, -np.inf], np.nan)
        print(
            f"  {c:5s} known on {100 * d.notna().mean():3.0f}% of fund-days; |log miss| median {d.abs().median():.2f} 90th {d.abs().quantile(0.9):.2f}; median {d.median():.2f}"
        )
    t = np.log(E.na / E.dv20).replace([np.inf, -np.inf], np.nan)
    print(
        "  turnover alone: size / 20-day turnover, median",
        round(np.exp(t.median()), 2),
        "sd of log",
        round(t.std(), 2),
    )
    big = E.assign(m=E.date.dt.to_period("Q")).groupby(["share", "m"])[["na", "mix"]].sum()
    b = big[big.na > 2e8]
    print(
        "  a share's funds together, quarters over 200m: known / rebuilt, quantiles",
        (b["mix"] / b.na).quantile([0.1, 0.25, 0.5, 0.75, 0.9]).round(2).tolist(),
    )
    return E


def main():
    X = pd.read_pickle(OUT + "/orders.pkl")
    size_known()
    q = pd.concat(
        [
            ms.read_bars(
                "QQQ",
                "2022-07-14",
                "2024-12-31",
                session="regular",
                adjusted=False,
                source="alpaca",
            )
        ]
    )
    m, d = q.index.hour * 60 + q.index.minute, q.index.normalize()
    qq = pd.DataFrame(
        {"a": q.close[m < 940].groupby(d[m < 940]).last(), "b": q.close.groupby(d).last()}
    )
    X["q"] = X.date.map(np.log(qq.b / qq.a) * 1e4)
    X["r"] = np.log(X.closeunadj / X.p1540) * 1e4  # to the official close, i.e. the auction
    X = X[X.half20.notna() & X.r.notna() & X.q.notna()].sort_values(["share", "date"]).copy()
    print(
        "days where the official close is over 5% from the 15:40 price:",
        int((X.r.abs() > 500).sum()),
    )
    cv = X.groupby("share", group_keys=False).apply(
        lambda g: (
            (g.r * g.q).rolling(60, min_periods=30).mean().shift()
            / (g.q**2).rolling(60, min_periods=30).mean().shift()
        ),
        include_groups=False,
    )
    X["beta"] = cv
    X["h"] = X.r - X.beta.fillna(1.5) * X.q
    X["dir"] = np.sign(X.move)
    X["w"] = X.order / X.half20
    rng = np.random.default_rng(4)
    print(
        "\nscatter of the trade 15:40 to the auction, and the smallest mean seen with 80 in 100 (2.8 errors), bp; days weighted equally, one random sign a day"
    )
    for t in (0.02, 0.05, 0.10, 0.20):
        h = X[X.w > t].copy()
        for nm, c in (("plain", "r"), ("hedged with QQQ", "h")):
            day = (h[c] * h.dir).groupby(h.date).mean()
            day = day * rng.choice([-1, 1], len(day))
            se = np.sqrt((day**2).mean() / len(day))
            print(
                f"  order >{int(t * 100):2d}%  {nm:16s} share-days {len(h):4d} days {len(day):3d}  sd a trade {np.sqrt((h[c] ** 2).mean()):5.0f}  sd a day {np.sqrt((day**2).mean()):5.0f}  error {se:4.1f}  smallest {2.8 * se:5.1f}   without the five wildest days {2.8 * np.sqrt((day[day.abs().rank(ascending=False) > 5] ** 2).mean() / len(day)):5.1f}"
            )
    h = X[X.w > 0.05]
    print(
        "  order / usual half hour on days over 5%: median",
        h.w.median().round(3),
        "mean",
        h.w.mean().round(3),
        "; order / day's dollars median",
        (h.order / h.usd20).median().round(4),
    )
    print(
        "  days with one share only",
        int((h.groupby("date").size() == 1).sum()),
        "two",
        int((h.groupby("date").size() == 2).sum()),
        "three or more",
        int((h.groupby("date").size() >= 3).sum()),
    )
    bh = X[(X.w <= 0.01) & (X.move.abs() > 0.02)]
    print(
        "  controls in the same shares: move over 2%, order under 1% of the half hour: share-days",
        len(bh),
        "days",
        bh.date.nunique(),
        bh.date.dt.year.value_counts().to_dict(),
    )
    late = (np.log(X.p1540 / X.closeunadj.groupby(X.share).shift())).abs()
    print("  move to 15:40 over 2% of all share-days:", int((late > 0.02).sum()))

    # breadth of the read years: names only
    from r04_funds import fund_list

    L = fund_list()
    one = L[L.share.notna() & L.share.ne("DATA")]
    al, db = set(ms.tickers(source="alpaca")), set(ms.tickers())
    for y in (2024, 2025, 2026):
        s = set(one[one["first"].dt.year <= y].share)
        print(
            f"shares with a fund by end of {y}: {len(s)}, with Alpaca minute bars {len(s & al)}, with Nasdaq auctions {len(s & db)}"
        )
    print("without minute bars:", ", ".join(sorted(set(one.share) - al)))


if __name__ == "__main__":
    main()
