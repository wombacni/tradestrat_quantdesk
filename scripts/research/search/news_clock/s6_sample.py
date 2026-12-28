# ruff: noqa  (exploratory search code)
"""Input for the lead's quote check of NC09 D: a blind random sample (seed 20261227, 48 trades a year) with the outcomes in a separate file. No new rule, no new look."""
import resource
import pyarrow as pa
pa.set_cpu_count(1); pa.set_io_thread_count(1)
from nc import *
from quantdesk import minute_store as ms, universes
from build import sessions
d = pd.read_parquet(OUT / "day.parquet", columns=["date", "t", "sess", "grp", "prevc", "rawprev", "atr", "dv20", "R_0935", "F1_1000", "nofile"])
night = d.assign(r=(d.F1_1000 / d.prevc - 1) * 1e4).groupby(["date", "grp"]).r.mean()
e = pd.concat([pd.read_parquet(p) for p in sorted(OUT.glob("after_*.parquet"))]); y = e.merge(d, on=["t", "sess"]); del d
y = y[~y.nofile & y.ah_in.notna()]; y["mv"] = (y.ah - y.prevc) / y.atr; y = y[y.mv >= 1].sort_values(["date", "t"]).reset_index(drop=True)
sd = sessions().date.to_numpy(); y["evening"] = pd.to_datetime(sd[y.sess - 1]); h = np.full(len(y), np.nan)
for t, g in y.groupby("t"):
    for i, w in zip(g.index, g.evening):
        b = ms.read_bars(t, w, w, session="post", source="alpaca"); assert b.index.max() < pd.Timestamp("2022-01-01")
        z = b[w + pd.Timedelta("18:01:00"):w + pd.Timedelta("18:30:00")]; h[i] = z.high.iloc[0] if len(z) else np.nan
y["h1"] = h; hc = il.half(y, np.full(len(y), 31.)); L = night.reindex(pd.MultiIndex.from_arrays([y.date, y.grp])).to_numpy()
y["gross_ex"] = (y.F1_1000 / y.h1 - 1) * 1e4 - L; y["net"] = y.gross_ex - hc
m, t = ct(y.net, y.date); print("trades", len(y), "with an outcome", y.net.notna().sum(), "net", round(m, 1), round(t, 1), "(write-up: 42.7, 2.9)")
y = y[y.net.notna()].reset_index(drop=True)
days = pd.DatetimeIndex(sorted(y.date.unique())); sp = universes.interval_mask(universes.intervals("sp500"), days)
in500 = np.array([bool(sp.at[a, b]) if b in sp.columns else False for a, b in zip(y.date, y.t)])
y["size_list"] = np.where(y.grp == 2, "400", np.where(y.grp == 3, "600", np.where(in500, "500", "other")))
y["symbol"] = y.t.str.split("@").str[0]; y["raw"] = y.ah * y.rawprev / y.prevc; y["year"] = y.evening.dt.year
print(y.year.value_counts().sort_index().to_dict())
s = pd.concat([g.sample(48, random_state=20261227 + k) for k, g in y.groupby("year")]).sample(frac=1, random_state=20261227).reset_index(drop=True); s.index.name = "row"
s.assign(date=s.evening.dt.strftime("%Y-%m-%d"), last_price_1800=s.ah.round(4), last_price_1800_as_traded=s.raw.round(4))[["symbol", "date", "size_list", "last_price_1800", "last_price_1800_as_traded"]].to_csv(OUT / "nc09d_sample.csv")
s[["net"]].round(2).rename(columns={"net": "net_bp"}).to_csv(OUT / "nc09d_sample_outcomes.csv")
big = y.mv >= 2; f = lambda c: f"{y[c][big].sum() / y[c].sum():.0%}"
with open(OUT / "nc09d_all_counts.txt", "w") as o:
    print(f"NC09 D, all trades with an outcome: {len(y)}\nby year of the evening:\n{y.year.value_counts().sort_index().to_string()}\nby size list (other = Nasdaq-100 only):\n{y.size_list.value_counts().to_string()}\nyear x list:\n{pd.crosstab(y.year, y.size_list).to_string()}\n"
          f"moves of 2 ATR or more: {big.sum()} trades ({big.mean():.0%}); share of the summed net gain {f('net')}, of the gain before costs less the list {f('gross_ex')}\nmean net bp: 2 ATR or more {y.net[big].mean():.1f}, 1 to 2 ATR {y.net[~big].mean():.1f}, all {y.net.mean():.1f}", file=o)
print("labels with @ or punctuation:", sorted(set(y.t[~y.t.str.fullmatch(r'[A-Z]+')])), "| in the sample:", sorted(set(s.t[~s.t.str.fullmatch(r'[A-Z]+')])))
print("split-adjusted price differs from the traded one in the sample:", int(((s.raw / s.ah - 1).abs() > .001).sum()), "| FB/META in sample", s.t.isin(["FB", "META"]).sum(), "| peak MB", resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6)
