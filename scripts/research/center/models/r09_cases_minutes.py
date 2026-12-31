# ruff: noqa: B023, B905, C408, E402, E501, E731, UP031
"""models-r09, count only: the cases of the parts that need minute bars or news, 2017 to 2021. Signals as in the old programs
(`search/news_clock`, `intraday_stocks`, `pressure`, `momentum-r08`), read from the old programs' own reduced tables, rebuilt on 31 December 2026
by momentum-r08 (folder R09_OLD, copy of the parts). No later price is joined and no outcome is computed.
Writes store/nl_results/center/ml_small_occasions/cases_minutes.parquet (not for git)."""
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve()
SEARCH = HERE.parents[2] / "search"
OLD = Path(os.environ.get("R09_OLD", "/private/tmp/claude-501/s/873273256953/scratchpad/momentum/oldp/search"))
WORK = Path(os.environ.get("R09_WORK", "/private/tmp/claude-501/s/873273256953/scratchpad/models/r09"))
sys.path.insert(0, str(SEARCH / "intraday_stocks"))
sys.path.insert(1, str(SEARCH / "news_clock"))
import lib as il

il.SCR = OLD / "intraday_stocks"
import build as nb

nb.OUT = WORK
from quantdesk import minute_store as ms

S = Path(os.environ["QUANTDESK_STORE"])
OUT = S / "nl_results/center/ml_small_occasions"
CUT = pd.Timestamp("2021-12-31")


def day_table():
    """The table of `news_clock` without its later prices: one row per eligible stock-day."""
    key = pd.read_parquet(il.SCR / "key.parquet")
    key = key[key.ok & (key.grp > 0)]
    need = ["date", "t", "rawprev", "atr", "dv20", "prevc", "open", "R_1000", "P_1000"]
    out = []
    for p, k in key.groupby("part"):
        x = pd.read_parquet(il.SCR / "parts" / p, columns=need).iloc[k.row.to_numpy()].reset_index(drop=True)
        x["grp"] = k.grp.to_numpy()
        out.append(x[x.dv20 >= 5e6])
    d = pd.concat(out, ignore_index=True)
    s = nb.sessions()
    d["sess"] = pd.Series(s.index, s.date).reindex(d.date).to_numpy()
    n = pd.read_parquet(WORK / "news.parquet").rename(columns={"label": "t"})
    for q, name in ((n.earn, "m_earn"), (~n.earn, "m_oth")):
        d = d.merge(n[q].groupby(["t", "sess"]).m.min().rename(name).reset_index(), on=["t", "sess"], how="left")
        d[name] = d[name].fillna(9999).astype("int32")
    before = n[["t", "sess"]].drop_duplicates().assign(sess=lambda x: x.sess + 1, prev8k=True)
    d = d.merge(before, on=["t", "sess"], how="left")
    d["prev8k"] = d.prev8k.eq(True)
    d["nofile"] = ~d.t.isin(n.t.unique())
    return d, n, s


def evening(d, n, s):
    """Price at 18:00 after results filed 16:00 to 17:30 of the evening before, as `extra.py` part (b); only the evening before is read."""
    n = n.merge(d[["t", "sess"]], on=["t", "sess"])
    sd = s.date.to_numpy()
    early = (s.close.dt.hour < 16).to_numpy()
    h = (n.kt - pd.Series(sd[n.sess - 1], n.index)).dt.total_seconds() / 60
    e = n[n.earn & (h >= 960) & (h <= 1050) & ~early[n.sess - 1]].sort_values("kt").drop_duplicates(["t", "sess"])
    o = []
    for t, g in e.groupby("t"):
        b = ms.read_bars(t, "2016-12-15", "2021-12-31", session="all", source="alpaca")
        assert b.index.max() < pd.Timestamp("2022-01-01")
        day, m = b.index.normalize(), (b.index.hour * 60 + b.index.minute - 570).to_numpy()
        C = b.close.to_numpy()
        at = pd.Series(np.arange(len(b))).groupby(day.to_numpy()).agg(["min", "max"])
        for r in g.itertuples():
            w = pd.Timestamp(sd[r.sess - 1])
            if w not in at.index or pd.Timestamp(r.date) not in at.index:
                continue
            z = slice(int(at.at[w, "min"]), int(at.at[w, "max"]) + 1)
            mm, c = m[z], C[z]
            ka = (r.kt - w).total_seconds() / 60 - 570
            reg, q = (mm >= 0) & (mm < 390), (mm >= ka) & (mm < 510)
            if reg.any() and q.any():                       # a trade after 18:01 is not asked for, as in the old rule
                o.append((t, r.sess, c[reg][-1], c[q][-1]))
    return pd.DataFrame(o, columns=["t", "sess", "c_prev", "ah"])


def main():
    if not (WORK / "news.parquet").exists():
        nb.news()
    d, n, s = day_table()
    sd = s.date.to_numpy()
    out = []

    def add(part, x, side, hold, moment):
        i = x.sess.to_numpy().astype(int)
        ok = i + hold < len(sd)
        out.append(pd.DataFrame({"part": part, "signal": x.date.to_numpy()[ok], "label": x.t.to_numpy()[ok], "side": side, "entry": sd[i[ok]], "exit": sd[i[ok] + hold], "moment": moment}))

    gap = (d.open - d.prevc) / d.atr
    f10 = (d.m_earn < 30) | (d.m_oth < 30)
    none10 = ~f10 & ~d.prev8k
    over = d.P_1000 > d.open
    own = gap - gap.groupby([d.date, d.grp]).transform("median")
    add("NC01C", d[(gap <= -1) & none10 & ~d.nofile], 1, 3, "close")
    add("NC01B2", d[(own >= 1) & (gap >= 1) & over & none10 & ~d.nofile], -1, 3, "close")
    # small peers of a reporter that gapped up
    m = pd.read_parquet(S / "ext/us_smid_universe/clean/membership.parquet", columns=["label", "date", "industry", "known_from"]).dropna().sort_values("known_from").drop_duplicates(["label", "known_from"]).rename(columns={"label": "t"})
    m["known_from"], d["date"] = m.known_from.astype("datetime64[ns]"), d.date.astype("datetime64[ns]")
    z = pd.merge_asof(d[["date", "t"]].assign(i=d.index).sort_values("date"), m[["known_from", "t", "industry"]], left_on="date", right_on="known_from", by="t")
    d["ind"] = z.set_index("i").industry
    rep = d[d.m_earn < 30]
    g = gap[rep.index]
    hit = rep[(g >= 1) & (rep.R_1000 >= 3) & (rep.P_1000 > rep.open)]
    bad = rep[g <= -1].groupby(["date", "ind"]).size()
    k = hit.groupby(["date", "ind"]).size()
    k = k[~k.index.isin(bad.index)]
    q = pd.MultiIndex.from_arrays([d.date, d.ind]).isin(k.index) & (d.grp > 1) & none10 & (own.abs() < .25) & ~d.nofile
    add("NC08", d[q], 1, 3, "close")
    # good results in the evening, opens under the evening price
    f = WORK / "evening.parquet"
    e = pd.read_parquet(f) if f.exists() else evening(d, n, s)
    e.to_parquet(f)
    y = e.merge(d, on=["t", "sess"])
    y = y[~y.nofile & ((y.c_prev / y.prevc - 1).abs() < .02)]
    add("NC09C", y[((y.ah - y.prevc) / y.atr >= 1) & (y.open < y.ah)], -1, 3, "close")
    # gap up that turned by 10:00, the 20 largest of a day, from 20 million dollars a day; news play no part
    a = d[d.dv20 >= 20e6]
    ga = (a.open - a.prevc) / a.atr
    x = a[(a.R_1000 >= 3) & (ga >= 1) & ((a.P_1000 - a.open) / a.atr < 0)]
    add("IS02B", il.cap(x.assign(_b=ga[x.index]), "_b"), -1, 0, "10:01")
    # bad results, sold in the opening auction: the 1,701 cases of momentum-r08
    r = pd.read_parquet(S / "nl_results/center/mo_r08/look_cases.parquet", columns=["date", "label"]).rename(columns={"label": "t"})
    r["sess"] = pd.Series(s.index, s.date).reindex(r.date).to_numpy()
    add("results", r, -1, 0, "9:28")
    x = pd.concat(out, ignore_index=True)
    assert x.exit.max() <= CUT
    x.to_parquet(OUT / "cases_minutes.parquet", index=False)
    print(x.groupby(["part", "side", x.signal.dt.year]).size().unstack().to_string())


if __name__ == "__main__":
    main()
