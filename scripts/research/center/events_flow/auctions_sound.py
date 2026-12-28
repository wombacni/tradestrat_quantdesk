# ruff: noqa
"""Is the opening print an auction? Sizes and minutes only, no price after the print's own minute.
Official opening = the largest print with code O (else Q) of any exchange that day. Nasdaq names are the ruler: there the print is known to be true (0 of 89,737 days differ from the cross),
so what a rule throws out there is false alarm."""
import glob, os
import numpy as np, pandas as pd
S = os.environ["QUANTDESK_STORE"]; R = S + "/nl_results/center/ef_r01/"
p = pd.concat([pd.read_parquet(f, columns=["label", "date", "side", "t", "x", "p", "s", "c"]) for f in glob.glob(S + "/ext/alpaca_auctions/raw/*.parquet")], ignore_index=True)
assert p.date.max() <= "2021-12-31"
p = p[(p.side == "o") & p.c.isin(["O", "Q"])]
p["m"] = ((pd.to_datetime(p.t, utc=True, format="ISO8601").dt.tz_convert("America/New_York") - pd.to_datetime(p.date).dt.tz_localize("America/New_York")).dt.total_seconds() / 60 - 570)
p["isO"] = p.c == "O"
a = p.sort_values(["isO", "s"]).drop_duplicates(["label", "date"], keep="last").rename(columns={"p": "op", "s": "osize", "m": "om", "x": "ox"})
a["date"] = pd.to_datetime(a.date); a["nas"] = a.ox.isin(["T", "Q"]); a["om"] = np.floor(a.om)
second = p[p.isO].sort_values("s").groupby(["label", "date"]).s.apply(lambda v: v.iloc[-2] if len(v) > 1 else 0)
d = pd.read_parquet(R + "day.parquet", columns=["date", "label", "grp", "big_m", "big_volume", "f_m", "f_volume", "big_low", "big_high", "prevc", "atr_rel", "d_volume", "split_day", "early_close"], filters=[("date", "<=", pd.Timestamp("2021-12-31")), ("date", ">=", pd.Timestamp("2017-02-01"))])
z = d[(d.grp > 0) & ~d.split_day & ~d.early_close & (d.atr_rel >= .01)].merge(a[["label", "date", "op", "osize", "om", "ox", "nas", "c"]], on=["label", "date"])
pre = pd.read_parquet(R + "pre.parquet", columns=["date", "label", "pre_last"]); z = z.merge(pre, on=["date", "label"], how="left")
z["order"] = ((z.pre_last / z.prevc - 1) / z.atr_rel).abs() >= .5625
z["calm"] = ((z.op / z.prevc - 1) / z.atr_rel).abs() < .5
z["ex"] = np.where(z.nas, "Nasdaq", np.where(z.ox == "N", "NYSE", "other")); z["year"] = z.date.dt.year
z["same"] = z.om == z.big_m
for k in (2, 4, 5, 10): z[f"u{k}"] = ~z.same & (z.osize < z.big_volume / k)
z["dv"] = z.d_volume
z["in"] = np.where(z.same, (z.op >= z.big_low * .9999) & (z.op <= z.big_high * 1.0001), np.nan)
def show(q, by): return (q.groupby(by).agg(days=("same", "size"), same=("same", "mean"), u2=("u2", "mean"), u4=("u4", "mean"), u5=("u5", "mean"), u10=("u10", "mean"), in_range=("in", "mean"), over100=("osize", lambda v: (v < 100).mean()), med=("osize", "median")).mul({"days": 1, "same": 100, "u2": 100, "u4": 100, "u5": 100, "u10": 100, "in_range": 100, "over100": 100, "med": 1})).round(2)
print("share in %; same = print's minute is the largest of 9:30-9:44; uK = it is not, and the print is under 1/K of the largest minute; over100 = print under 100 shares")
for nm, q in (("calm days", z[z.calm]), ("ORDER days", z[z.order])): print("\n", nm); print(show(q, "ex")); print(show(q[q.ex != "other"], ["ex", "year"]))
late = z[(z.f_m >= 0) & (z.big_m > z.f_m) & (z.big_volume >= 5 * z.f_volume) & (z.big_volume >= .01 * z.d_volume)]
print("\nDays of the known fault (large minute later, 5 times the first bar, 1% of the day): the print's minute is the large minute, %")
for nm, q in (("all", late), ("order days", late[late.order])): print(nm, show(q, "ex"))
z.loc[z.order & (z.ex != "other"), ["label", "date", "ex", "grp", "u5", "same"]].to_parquet(R + "sound.parquet")
