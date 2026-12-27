# ruff: noqa  (exploratory search code)
"""Third round: IN35 the fear entry one step earlier (15:45, bought at the close), IN36 oil fund within the day,
IN37 fear by the index's own realised volatility instead of the VIX (US and foreign indices)."""
import sys

from lib import *
from s09_replicate import vix


def in35():
    F = Funds()
    f2 = ["SPY", "QQQ"]
    s = F.at("15:45")[f2] / F.x("open", 0)[f2] - 1
    sd = (F.C[f2] / F.x("open", 0)[f2] - 1).rolling(60, min_periods=40).std().shift(1)
    V = vix.reindex(F.days).shift(1)                                      # yesterday's close
    k = (s < -.5 * sd).mul(V > 20, axis=0)
    bill1 = F.bill.shift(-1).fillna(0)
    nxd = F.cc[f2].shift(-1).reindex(F.days)
    ngt = F.night_to("09:35")[f2]
    w = k.astype(float) / 2
    log("IN35", "A bought at the close, sold 09:36", "2016-02..2021-12", book(w, ngt.sub(bill1, axis=0), 2.0, F.spy.shift(-1)))
    o, r = swing(w, F.next_cc[f2], bill1, close_bps(f2), F.spy.shift(-1))
    o["years"] = (r.groupby(r.index.year).sum() * 100).round(1).to_dict()
    log("IN35", "B bought at the close, sold at the next close", "2016-02..2021-12", o)


def in36():
    F = Funds()
    u = "USO"
    r1 = F.at("10:00")[u] / F.prev[u] - 1
    a = np.sign(r1) * (F.fill("15:55")[u] / F.fill("15:30")[u] - 1)
    rod = F.at("15:30")[u] / F.prev[u] - 1
    b = np.sign(rod) * (F.fill("15:55")[u] / F.fill("15:30")[u] - 1)
    wed = F.days.day_of_week == 2
    m = F.at("11:00")[u] / F.at("10:30")[u] - 1
    c = np.sign(m) * (F.fill("15:55")[u] / F.fill("11:00")[u] - 1)
    c0 = c[~wed]
    c = c[wed]
    log("IN36", "USO: A first half hour to last, B rest of day to last, C Wednesday stocks report followed to the close", "2016-02..2021-12",
        {k: (round(x.mean() * 1e4, 1), round(x.mean() / x.std() * x.count()**.5, 2), int(x.count())) for k, x in (("A", a), ("B", b), ("C", c), ("C other weekdays", c0))}, "bp gross, t, days; round trip 4 to 6 bp")


def in37():
    d = pd.read_parquet(EXT / "index_daily/clean/daily.parquet")
    d = d if "date" in d.columns else d.reset_index()
    d = d[d.date <= CUT]
    meta = pd.read_parquet(EXT / "index_daily/clean/meta.parquet").set_index("symbol")["open_real_from"].dropna().astype(int)
    e = etf(("adj_close", "adj_open"), tick=["SPY", "QQQ", "IWM", "DIA"])
    ser = {f: (e["adj_close"][f].dropna(), e["adj_open"][f].dropna()) for f in ("SPY", "QQQ", "IWM", "DIA")}
    for t in ("^GDAXI", "^FCHI", "^AEX", "^SSMI", "^IBEX", "^STOXX50E", "^N225", "^HSI", "^KS11", "^TWII", "^BSESN"):
        g = d[d.symbol == t].set_index("date").sort_index()
        g = g[g.index.year >= max(meta.get(t, 2100), 2001)]
        if len(g) > 750:
            ser[t] = (g.close, g.open)
    rows = {}
    for t, (c, o) in ser.items():
        ss = c / o - 1
        sd = ss.rolling(60, min_periods=40).std()
        rv = c.pct_change().rolling(20).std() * 252**.5
        hi = rv > rv.rolling(750, min_periods=250).quantile(.7)
        k, k0, u = ((ss < -.5 * sd) & hi).shift(1, fill_value=False), ((ss < -.5 * sd) & ~hi).shift(1, fill_value=False), ((ss > .5 * sd) & hi).shift(1, fill_value=False)
        x = ss["2001":"2021"][k["2001":"2021"]]
        rows[t] = (len(x), round(x.mean() * 1e4, 1), round(x.mean() / x.std() * len(x)**.5, 2), round(ss["2001":"2021"][u["2001":"2021"]].mean() * 1e4, 1), round(ss["2001":"2021"][k0["2001":"2021"]].mean() * 1e4, 1))
    log("IN37", "sessions, bp, t after down in high own volatility / bp after up / bp after down in calm", "2001..2021", rows)


if __name__ == "__main__":
    for f in sys.argv[1:] or ("in35", "in36", "in37"):
        globals()[f]()
