# ruff: noqa: E501, E731, UP031, B905
"""momentum-r08, count only: the cases of P05 with results, rebuilt; then the same signal as an order by 9:27 could see it, 2017 to 2026.

Two forms: `p05` as the old program (all bars before 9:30, full days only, results by ticker from the calendar) and `known` (bars ended by 9:27,
the true last session, results by ticker or company number, calendar or 8-K). No return after the opening is computed; the panel's later
years serve only for signal inputs of the day before. Writes store/nl_results/center/mo_r08/cases.parquet (not for git)."""

import glob
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from r08_build import OUT, S

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "scripts/research/search/intraday_stocks"))
import lib as il  # noqa: E402

START, END = pd.Timestamp("2017-02-01"), pd.Timestamp("2026-12-11")
RAW = S / "ext/sec_fundamentals/raw"
NY = "America/New_York"


def ny(t):
    return pd.to_datetime(t, utc=True).dt.tz_convert(NY).dt.tz_localize(None).astype("datetime64[ns]")


def results(days):
    """(by ticker, by company number): label or cik, day, and whether the filing stood in the register by 9:20 of the day."""
    e = pd.read_parquet(sorted((RAW / "ZipLime__earnings-calendar/data").rglob("*.parquet"))[0], columns=["cik", "ticker", "session", "first_tradeable_session", "announced_at"])
    e = e[e.session.isin(["pre_market", "after_close"])]
    e["date"], e["acc"] = pd.to_datetime(e.first_tradeable_session).astype("datetime64[ns]"), ny(e.announced_at)
    t = e.dropna(subset=["ticker", "date"]).sort_values("acc").drop_duplicates(["ticker", "date"])[["ticker", "date", "acc", "session"]].rename(columns={"ticker": "label"})
    k = []
    for p in sorted(glob.glob(str(RAW / "ZipLime__sec-8k-events/data/items/*.parquet"))):
        k.append(pd.read_parquet(p, columns=["cik", "item_code", "is_amendment", "accepted_at"], filters=[("item_code", "==", "2.02")]))
    k = pd.concat(k, ignore_index=True)
    k = k[~k.is_amendment.astype(bool)]
    k["acc"] = ny(k.accepted_at)
    i = (days + pd.Timedelta(hours=9, minutes=20)).searchsorted(k.acc)
    k = k[(i > 0) & (i < len(days))]
    i = i[(i > 0) & (i < len(days))]
    k["date"] = days[i]
    k = k[k.acc.to_numpy() >= (days[i - 1] + pd.Timedelta(hours=16)).to_numpy()]
    seen = e[~(e.acc > e.date + pd.Timedelta(hours=9, minutes=27))]
    k = pd.concat([k[["cik", "date"]], seen[["cik", "date"]]]).dropna()
    k["cik"] = k.cik.astype(str).str.zfill(10)
    return t, k.drop_duplicates()


def main():
    d = pd.read_parquet(OUT / "pre.parquet")
    ses = pd.read_parquet(S / "ext/alpaca_minutes/sessions.parquet").set_index("date").early_close.astype(bool)
    days = ses.index[ses.index <= END]
    d = d[d.date.isin(days)]
    names = sorted(d.label.unique())
    P = {}
    for f in ("close", "price", "low", "suspect"):
        t = pd.read_parquet(S / f"ext/us_panel/{f}.parquet")
        t = t if t.index.name == "date" else t.set_index("date")
        P[f] = t.reindex(index=days, columns=names).astype("float64")
    ret = P["close"] / P["close"].shift() - 1
    act = ((1 + ret) / (P["price"] / P["price"].shift()) - 1).abs()
    wide = lambda c: d.pivot(index="date", columns="label", values=c).reindex(index=days, columns=names)
    full = days[~ses.reindex(days).to_numpy()]
    grp = il.members(days).reindex(index=days, columns=names, fill_value=0)
    usd = wide("usd")
    out = []
    for form, idx, a, b in (("p05", full, "pre30", "dv30"), ("known", days, "pre27", "dv27")):
        sig = ret.reindex(idx).rolling(60, min_periods=42).std().shift(1)
        dv = usd.reindex(idx).rolling(20, min_periods=14).median().shift(1)
        yc = P["price"].reindex(idx).shift(1)
        pre, pdv = wide(a).reindex(idx), wide(b).reindex(idx)
        ok = (grp.reindex(idx) > 0) & (yc >= 5) & (dv >= 5e6) & (sig > 0) & (act.reindex(idx) <= .001) & ~(P["suspect"].reindex(idx).shift(1) != 0)
        ok &= wide("bars").reindex(idx) > 0
        gap = (pre / yc - 1).where(ok & (pre > 0))
        g, s = gap / sig, pdv / dv
        for side, q in (("down", (g <= -.75) & (s > .02)), ("up", (g >= .75) & (s > .02))):
            q = q.to_numpy()
            r, c = np.nonzero(q)
            x = pd.DataFrame({"form": form, "side": side, "date": idx[r], "label": np.array(names)[c]})
            for k, v in dict(gap=gap, g=g, share=s, sig=sig, dv=dv, yc=yc, grp=grp.reindex(idx), pdv=pdv).items():
                x[k] = v.to_numpy()[r, c]
            out.append(x)
        print(form, "eligible share-days", int(ok.to_numpy().sum()), "with a price before the bell", int(gap.notna().to_numpy().sum()), flush=True)
    x = pd.concat(out, ignore_index=True)
    x = x[x.date >= START]
    t, k = results(days)
    x = x.merge(t, on=["label", "date"], how="left")
    x["res_t"] = x.session.notna()
    m = pd.read_parquet(S / "ext/us_smid_universe/clean/membership.parquet", columns=["label", "cik"]).dropna().drop_duplicates()
    m["cik"] = m.cik.astype(str).str.zfill(10)
    iss = glob.glob(str(RAW / "ZipLime__security-master/data/issuers/*.parquet"))[0]
    i = pd.read_parquet(iss, columns=["cik", "primary_ticker"]).rename(columns={"primary_ticker": "label"}).dropna()
    i["cik"] = i.cik.astype(str).str.zfill(10)
    m = pd.concat([m, i[~i.label.isin(m.label)]]).drop_duplicates()
    q = k.merge(m, on="cik")[["label", "date"]].drop_duplicates().assign(res_c=True)
    x = x.merge(q, on=["label", "date"], how="left")
    x["res_c"] = x.res_c.eq(True)
    x["late"] = x.res_t & (x.acc > x.date + pd.Timedelta(hours=9, minutes=27))
    x["res"] = np.where(x.form == "p05", x.res_t, (x.res_t & ~x.late) | x.res_c)      # a row accepted after 9:27 was not known (checker)
    # Rule 201 from the day before: low of the last session a tenth or more under the close before it
    r201 = (P["low"] / P["close"].shift() - 1 <= -.10 + 1e-9).shift(1, fill_value=False)
    x["r201"] = r201.to_numpy()[days.get_indexer(x.date), pd.Index(names).get_indexer(x.label)]
    x = x.merge(d[["date", "label", "bar0931", "m0", "o0", "age27"]], on=["date", "label"], how="left")
    x.to_parquet(OUT / "cases.parquet", index=False)
    c = x[x.res]
    print(c.groupby(["form", "side", c.date.dt.year]).agg(n=("label", "size"), days=("date", "nunique"), bar=("bar0931", "sum"), late=("late", "sum"), r201=("r201", "sum")).to_string())


if __name__ == "__main__":
    main()
