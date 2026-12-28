# ruff: noqa: E501, E731, UP031, B023, B905, I001
"""Skeptic, plan cr_delisting_short: what does the plan's lead show for coins WITHOUT a notice, 2022 to 2024? Panel cut at 2024-12-31.

Looks at returns: gross lead (matched five less the coin, so + is a gain of the short) over 2, 4, 6 days, by depth of the two-day fall and by year.
Also: last positioning file against last hour of trading for contracts that ended to 2024; two-day fall of the 12 events against their five matches (before entry only).
"""
import os
from pathlib import Path

import numpy as np
import pandas as pd

S = Path(os.environ["QUANTDESK_STORE"])
H = Path(__file__).resolve().parents[1]
PAN = S / "nl_results/coin_neutral/panel/h00"
END = "2024-12-31"


def nw(x, lags=10):
    x = np.asarray(x, float)
    u = x - x.mean()
    v = u @ u + 2 * sum((1 - k / (lags + 1)) * (u[k:] @ u[:-k]) for k in range(1, min(lags, len(x) - 1) + 1))
    return x.mean(), max(v, 0) ** 0.5 / len(x)


def main():
    c, q, f = (pd.read_parquet(PAN / f"{k}.parquet").loc[:END] for k in ("close", "quote", "fill_last"))
    assert c.index.max() <= pd.Timestamp(END)
    # 1. settlement
    z = pd.read_csv(S / "ext/crypto_archive/plan/files_A.csv.gz", dtype=str)
    m = z[(z.market == "um") & (z.kind == "metrics")].groupby("symbol").date.apply(lambda d: sorted(d))
    rows = []
    for s in c.columns:
        v = q[s][q[s] > 0]
        if s in m.index and len(v) and v.index[-1] < pd.Timestamp("2024-12-20"):
            d = [x for x in m[s] if x <= END]
            rows.append((s, d[-1] if d else None, (v.index[-1] - pd.Timedelta(days=1)).date()))      # row is the bar end: 00:00 of the day after
    k = pd.DataFrame(rows, columns=["coin", "last file", "last day with trading"])
    k["days file after trading"] = (pd.to_datetime(k["last file"]) - pd.to_datetime(k["last day with trading"])).dt.days
    print("contracts that stopped to 20 Dec 2024:", len(k), "| last file minus last trading day:", k["days file after trading"].value_counts().sort_index().to_dict())
    print(k[k["days file after trading"] != 0].to_string())
    for s in ("IDEXUSDT", "SNTUSDT", "MDTUSDT", "GLMRUSDT"):
        if s in q:
            v = q[s][q[s] > 0]
            print(s, "last day with trading in the panel (to 2024)", v.index[-1].date() if len(v) else None)
    # 2. placebo with the plan's matching
    lr = np.log(c).diff()
    vol = np.log(lr.rolling(30, min_periods=25).std().shift(2))
    med = q.rolling(30, min_periods=25).median().shift(2)
    two = np.log(c / c.shift(2))
    old = c.notna().cumsum() >= 60
    ok = old & (med >= 1e6) & vol.notna() & two.notna() & (q > 0) & c.notna()
    for x in ("BTCUSDT", "ETHUSDT"):
        ok[x] = False
    t = pd.read_csv(H / "delisting_notices.csv")
    t = t[t.notice_utc.notna()]
    col = {x: x.split("USDT")[0].lstrip("10").removeprefix("M") if x.startswith(("1000", "1M")) else x.split("USDT")[0] for x in c.columns}
    ban = pd.DataFrame(False, c.index, c.columns)
    for r in t.itertuples():
        d = pd.Timestamp(r.notice_utc).normalize()
        for x in [x for x, b in col.items() if b == r.coin]:
            ban.loc[d - pd.Timedelta(days=30): d + pd.Timedelta(days=90), x] = True                # no pseudo-event near a real notice
    lm = np.log(med)
    out = {n: f.shift(-n) / f - 1 for n in (2, 4, 6)}

    def match(d, coin, cols):
        X = np.column_stack([lm.loc[d, cols], two.loc[d, cols], vol.loc[d, cols]]).astype(float)
        sd = X.std(axis=0, ddof=1)
        i = cols.index(coin)
        u = ((X - X[i]) / sd) ** 2
        dist = u.sum(axis=1)
        dist[i] = np.inf
        near = np.argsort(dist)[:5]
        return [cols[j] for j in near], X[i] - X[near].mean(axis=0), X[i, 1] - np.median(X[:, 1])
    rows = []
    for d in c.loc["2022-01-01":"2024-12-24"].index:
        g = (ok.loc[d] & ~ban.loc[d])
        cols = list(g.index[g])
        if len(cols) < 30:
            continue
        rel = two.loc[d, cols] - two.loc[d, cols].median()
        for x in rel.index[rel < -0.08]:
            near, gap, fall = match(d, x, cols)
            rows.append({"day": d, "coin": x, "fall": fall, "gap": gap[1], **{n: float(out[n].loc[d, near].mean() - out[n].loc[d, x]) for n in out},
                         **{f"abs{n}": float(-out[n].loc[d, x]) for n in out}, **{f"btc{n}": float(out[n].loc[d, "BTCUSDT"] - out[n].loc[d, x]) for n in out}})
    r = pd.DataFrame(rows).dropna()
    r.to_pickle(Path(os.environ.get("TMPDIR", "/tmp")) / "placebo.pkl")
    print("\npseudo-events", len(r), "days", r.day.nunique(), "coins", r.coin.nunique())
    r["band"] = pd.cut(r.fall, [-9, -0.3, -0.2, -0.15, -0.10, -0.08])
    print("gross lead of the short over five matched coins (day means, error by Newey-West over the days with an event)")
    for name, g in [(str(b), g) for b, g in r.groupby("band", observed=True)] + [("all under -0.10", r[r.fall < -0.10]), ("all under -0.15", r[r.fall < -0.15])] + [(f"under -0.10, {y}", g) for y, g in r[r.fall < -0.10].groupby(r.day.dt.year)]:
        print(f"{name:24s} n {len(g):5d} days {g.day.nunique():4d} return gap to matches {g.gap.mean():+.3f}", {n: "%+.3f (%.3f)" % nw(g.groupby("day")[n].mean()) for n in (2, 4, 6)}, "median", {n: round(g[n].median(), 3) for n in (2, 4, 6)},
              "| sd", {n: round(g[n].std(), 3) for n in (2, 4, 6)}, "| short alone", {n: round(g[f"abs{n}"].mean(), 3) for n in (2, 4, 6)}, "| against BTC", {n: round(g[f"btc{n}"].mean(), 3) for n in (2, 4, 6)})
    # better and worse matched half by the return feature
    g = r[r.fall < -0.10]
    h = g.gap > g.gap.median()
    print("better matched half", {n: "%+.3f (%.3f)" % nw(g[h].groupby("day")[n].mean()) for n in (2, 4, 6)}, "worse", {n: "%+.3f (%.3f)" % nw(g[~h].groupby("day")[n].mean()) for n in (2, 4, 6)}, "| fall", round(g[h].fall.mean(), 3), round(g[~h].fall.mean(), 3))
    # 3. the 12 events: only what was known at entry
    e = pd.read_csv(H / "delisting_events.csv")
    e = e[e["in"] & (e.notice < "2025")]
    for x in e.itertuples():
        d = pd.Timestamp(x.entry)
        cols = [y for y in ok.columns if ok.loc[d, y] and (not ban.loc[d, y] or y == x.contract)]
        if x.contract not in cols:
            print(x.coin, "not matchable: million a day", None if x.contract not in med else round(med.loc[d, x.contract] / 1e6, 2))
            continue
        near, gap, fall = match(d, x.contract, cols)
        print(x.coin, "candidates", len(cols), "two-day fall against the median coin", round(fall, 3), "| gap to its five: log volume, return, log deviation", np.round(gap, 3), "| million a day", round(med.loc[d, x.contract] / 1e6, 1), near)


if __name__ == "__main__":
    main()
