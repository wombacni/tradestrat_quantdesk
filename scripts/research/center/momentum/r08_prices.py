# ruff: noqa: E501, E731, UP031, B905
"""momentum-r08, count only: official auction prints of the cases, and which stored price could stand in for the opening auction from 2022 on.

On the cases only the SIZE of a difference between two entry prices is printed, never its sign (with the sign, the known 45 bp from the first
bar would turn into the rule's result). Signs are shown on falls without results, which `ef_gap_auction` has already tested."""

import glob

import numpy as np
import pandas as pd
from r08_build import OUT, S

LIM = pd.Timestamp("2022-01-01")
LISTS = {1: "S&P 500, Nasdaq-100", 2: "S&P 400", 3: "S&P 600"}


def prints():
    p = pd.concat([pd.read_parquet(f, columns=["label", "date", "side", "t", "x", "p", "s", "c"]) for f in glob.glob(str(S / "ext/alpaca_auctions/raw/*.parquet"))], ignore_index=True)
    p["date"] = pd.to_datetime(p.date).astype("datetime64[ns]")
    assert p.date.max() < LIM
    out = None
    for side, first, second in (("o", "O", "Q"), ("c", "6", "M")):
        q = p[(p.side == side) & p.c.isin([first, second]) & (p.p > 0)].copy()
        t = pd.to_datetime(q.t, utc=True, format="ISO8601").dt.tz_convert("America/New_York")
        q["min"] = t.dt.hour * 60 + t.dt.minute
        q["one"] = q.c == first
        q = q.sort_values(["one", "s", "min"], ascending=[False, False, True]).drop_duplicates(["label", "date"])
        q = q.rename(columns={"p": side + "_px", "s": side + "_size", "x": side + "_ex", "min": side + "_min"})[["label", "date", side + "_px", side + "_size", side + "_ex", side + "_min"]]
        out = q if out is None else out.merge(q, on=["label", "date"], how="outer")
    out = out.sort_values(["label", "date"])
    out["usual"] = out.groupby("label").o_size.transform(lambda v: v.rolling(20, min_periods=10).median().shift(1))
    out["small"] = out.o_size < .25 * out.usual
    return out


def sharadar():
    t = pd.read_parquet(S / "ext/sharadar/clean/tickers.parquet", columns=["table", "ticker", "exchange"])
    t = t.drop_duplicates("ticker").set_index("ticker").exchange
    d = pd.read_parquet(S / "ext/sharadar/clean/stocks.parquet", columns=["ticker", "date", "open", "close", "closeunadj"], filters=[("date", ">=", pd.Timestamp("2017-01-01"))])
    d["date"] = pd.to_datetime(d.date).astype("datetime64[ns]")
    d["sh_open"] = d.open * d.closeunadj / d.close                          # raw opening; no closing price of any day is kept
    d["sh_ex"] = d.ticker.map(t)
    d["label"] = d.ticker.str.replace(".", "-", regex=False)                # BRK.B there, BRK-B in the lists
    return d[["label", "date", "sh_open", "sh_ex"]].drop_duplicates(["label", "date"])


def main():
    a, h = prints(), sharadar()
    a.to_parquet(OUT / "auctions.parquet", index=False)
    x = pd.read_parquet(OUT / "cases.parquet")
    k = pd.read_parquet(S / "ext/databento/crosses.parquet", columns=["date", "ticker", "open_cross", "official", "split_factor"])
    k = k[k.official & (k.open_cross > 0)].rename(columns={"ticker": "label"}).drop_duplicates(["label", "date"]).drop(columns="official")
    x = x.merge(a, on=["label", "date"], how="left").assign(short=lambda v: v.label.str.split("@").str[0]).merge(h.rename(columns={"label": "short"}), on=["short", "date"], how="left").merge(k, on=["label", "date"], how="left")
    x["o_ex"], x["sh_ex"] = x.o_ex.astype(object).where(x.o_ex.notna(), None), x.sh_ex.astype(object).where(x.sh_ex.notna(), None)
    x["year"] = x.date.dt.year
    x["ex"] = np.where(x.o_ex.eq("N"), "NYSE", np.where(x.o_ex.isin(["T", "Q"]), "Nasdaq", np.where(x.o_ex.isna(), "none", "other")))
    x["exs"] = np.where(x.sh_ex.eq("NYSE"), "NYSE", np.where(x.sh_ex.eq("NASDAQ"), "Nasdaq", np.where(x.sh_ex.isna(), "none", "other")))
    x["list"] = x.grp.map(LISTS)
    x["cross"] = x.open_cross.notna()
    y = x.copy()
    y.loc[y.date >= LIM, ["o0", "sh_open", "open_cross"]] = np.nan             # nothing from after an opening of the closed years is kept
    y.to_parquet(OUT / "cases_prices.parquet", index=False)
    c = x[x.res & (x.form == "known") & (x.date < LIM)]
    for side in ("down", "up"):
        q = c[c.side == side]
        q = q.assign(both=q.o_px.notna() & q.c_px.notna(), late=q.o_min >= 572)
        print("\n==", side, len(q), "cases on", q.date.nunique(), "days; both official prints", int(q.both.sum()), "; opening under a quarter of its usual size", int(q.small.sum()), "; opened at 9:32 or later", int(q.late.sum()))
        print(pd.crosstab(q.year, q.ex, margins=True).to_string())
        print(pd.crosstab(q.list, q.ex, margins=True).to_string())
        print("exchange by print against today's list of the bought data:", pd.crosstab(q.ex, q.exs).to_string())
    print("\n== stand-ins for the official opening, 2017 to 2021, size of the difference in bp")
    q0 = x[(x.date < LIM) & x.o_px.notna() & (x.form == "known") & (x.side == "down")].copy()
    for n, col in (("first bar", "o0"), ("bought data, open", "sh_open"), ("Databento cross", "open_cross")):
        q0["d"] = (q0[col] / q0.o_px - 1) * 1e4
        for lab, w in (("cases", q0[q0.res]), ("falls without results", q0[~q0.res])):
            for e, z in w[w.ex.isin(["NYSE", "Nasdaq"])].groupby("ex"):
                z = z[z.d.notna() & (z.d.abs() < 3000)]
                if z.empty:
                    continue
                b = z.d.abs()
                s = "" if lab == "cases" else f"; signed mean {z.d.mean():.1f}, error {z.d.std() / len(z)**.5:.1f}"
                print(f"{n:20s} {lab:22s} {e:7s} n {len(z):5d}  equal within 1 bp {100 * (b <= 1).mean():.0f}%  mean {b.mean():.1f}  over 20 bp {100 * (b > 20).mean():.0f}%  over 100 bp {100 * (b > 100).mean():.1f}%{s}")
    print("\n== closed years, counted only")
    c = x[x.res & (x.form == "known") & (x.date >= LIM)]
    for side in ("down", "up"):
        q = c[c.side == side]
        print("\n", side, len(q), "cases on", q.date.nunique(), "days; Databento cross on", int(q.open_cross.notna().sum()), "cases,", q[q.open_cross.notna()].date.nunique(), "days; bought open on", int(q.sh_open.notna().sum()))
        print(pd.crosstab(q.year, q.exs, margins=True).to_string())
        print(pd.crosstab(q.list, q.exs, margins=True).to_string())
        n = q[q.exs == "Nasdaq"]
        print("Nasdaq: cases", len(n), "days", n.date.nunique(), "first bar at 9:30", int((n.m0 == 570).sum()))


if __name__ == "__main__":
    main()
