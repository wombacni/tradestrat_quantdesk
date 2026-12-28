# ruff: noqa: E501
"""Second pass, step 5 first: where the SW14 c names sit in the published size fifths, their size and trading volume, and the
turnover of 12-1 winners by size bucket. ``python p2_bridge.py`` prints no return; ``returns`` adds the seen years 2017 to 2021."""

import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from lib import END, STORE, Data, blocks, log
from signals import past

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "us_stocks"))
warnings.filterwarnings("ignore")
OUT = Path("/private/tmp/claude-501/s/458681496549/scratchpad/search/smid_weekly")
F = STORE / "ext/french/clean"


def fr(name):
    x = pd.read_parquet(F / f"{name}.parquet", filters=[("date", "<=", pd.Timestamp(END))])
    return x.set_index("series", append=True)["value"].unstack().astype(float)


def fifth(k):
    if k == 1:
        return ["SMALL LoPRIOR", "ME1 PRIOR2", "ME1 PRIOR3", "ME1 PRIOR4", "SMALL HiPRIOR"]
    if k == 5:
        return ["BIG LoPRIOR", "ME5 PRIOR2", "ME5 PRIOR3", "ME5 PRIOR4", "BIG HiPRIOR"]
    return [f"ME{k} PRIOR{j}" for j in range(1, 6)]


def breakpoints():
    """Month (formation = end of the month before) x four limits, USD million."""
    n, s = fr("25_portfolios_me_prior_12_2__n_firms_monthly"), fr("25_portfolios_me_prior_12_2__avg_firm_size_monthly")
    a = pd.DataFrame({k: (n[fifth(k)] * s[fifth(k)]).sum(axis=1) / n[fifth(k)].sum(axis=1) for k in range(1, 6)})
    b2, b3, b4 = ((a[k] * a[k + 1]) ** 0.5 for k in (2, 3, 4))
    return pd.DataFrame({1: 2 * a[2] - b2, 2: b2, 3: b3, 4: b4}), a


def values(d):
    """Month-end rows of the weekly panel and market values in USD million, from the us_stocks area's shares."""
    from engine import Sample
    m = d.days.year * 12 + d.days.month
    rows = np.flatnonzero(np.r_[m[1:] != m[:-1], False])
    rows = rows[d.days[rows] >= pd.Timestamp("2016-12-30")]
    at = {n: j for j, n in enumerate(d.names)}
    cap = np.full((len(rows), len(d.names)), np.nan)
    big = np.zeros_like(cap, bool)
    for tag in ("L", "S", "R"):
        s = Sample(tag)
        j = np.array([at.get(n, -1) for n in s.names])
        i = pd.Index(s.dates).get_indexer(d.days[rows])
        v = s.mcap[i] * 1.0
        v[i < 0] = np.nan
        mem = s.member[s.rows[i]]
        ok = j >= 0
        new = np.where(mem[:, ok], v[:, ok], np.nan)
        cap[:, j[ok]] = np.where(np.isfinite(new), new, cap[:, j[ok]])
        if tag == "L":
            big[:, j[ok]] |= mem[:, ok]
        del s
    unit = np.nanmedian(cap[big])
    return rows, cap / (1e6 if unit > 1e8 else 1.0), big


def main():
    d = Data()
    rows, cap, big = values(d)
    lim, avg = breakpoints()
    dates = d.days[rows]
    L = np.array([lim.loc[(t + pd.offsets.MonthEnd(1) if t.is_month_end else t + pd.offsets.MonthEnd(2)).strftime("%Y-%m")].iloc[0].to_numpy()
                  if (t + pd.offsets.MonthBegin(1)) <= pd.Timestamp("2021-12-01") else lim.iloc[-1].to_numpy() for t in dates])
    ok = d.good[rows] & (d.smid[rows] | big)
    q = np.where(np.isfinite(cap), (cap[:, :, None] >= L[:, None, :]).sum(2) + 1, 0)
    mom = past(d, 231, 20)[rows]
    R = d.ok[rows] & (d.group[rows] == 2)
    print("published limits, USD million, mean by year:")
    print(pd.DataFrame(L, index=dates).groupby(dates.year).mean().round(0).to_string())
    j = pd.read_csv(STORE / "ext/jkp/raw/nyse_cutoffs.csv", parse_dates=["eom"])
    j = j[(j.eom >= "2016-12-31") & (j.eom <= END)].set_index("eom")
    print("jkp 20th percentile by year", j["nyse_p20"].groupby(j.index.year).mean().round(0).to_dict())
    pick = np.zeros_like(R)
    for i in range(len(rows)):
        c = np.flatnonzero(R[i] & np.isfinite(mom[i]))
        if len(c) >= 20:
            pick[i, c[np.argsort(-mom[i, c], kind="stable")[: round(len(c) * 0.2)]]] = True
    use = pick.any(1)
    dv = d.dv[rows]
    for nm, s in (("SW14 c names", pick), ("Russell rest, all eligible", R & use[:, None]), ("S&P 600", d.ok[rows] & (d.group[rows] == 1)), ("S&P 400", d.ok[rows] & (d.group[rows] == 0))):
        v, w, f = cap[s], dv[s], q[s]
        k = np.isfinite(v)
        print(f"{nm}: {s.sum() / max(1, s.any(1).sum()):.0f} a month, value known {k.mean():.0%}; share by published fifth "
              + " ".join(f"{x}:{(f[k] == x).mean():.0%}" for x in range(1, 6))
              + f"; market value 10/25/50/75/90% {np.percentile(v[k], [10, 25, 50, 75, 90]).round(0).tolist()} M; volume a day 5/10/50/90% "
              + f"{(np.percentile(w, [5, 10, 50, 90]) / 1e6).round(1).tolist()} M; under the jkp limit {(cap < j['nyse_p20'].reindex(dates + pd.offsets.MonthEnd(0)).to_numpy()[:, None])[s][k].mean():.0%}")
    v = dv[pick]
    for capital in (25_000, 50_000, 100_000):
        o = capital / 40
        print(f"account {capital}: order {o:.0f}, share of a day's volume median {np.median(o / v):.5%}, worst twentieth {np.percentile(o / v, 95):.4%}")
    # turnover of the winners inside each published bucket, monthly
    out = {}
    from lib import Data as _  # noqa: F401
    for k in range(1, 6):
        for how in ("ew", "vw"):
            w0, tu, nn, act, dd = np.zeros(ok.shape[1]), [], [], [], []
            for i in range(len(rows)):
                c = np.flatnonzero(ok[i] & (q[i] == k) & np.isfinite(mom[i]))
                if len(c) < 20:
                    continue
                t = c[np.argsort(-mom[i, c], kind="stable")[: round(len(c) * 0.2)]]
                x = np.ones(len(c)) if how == "ew" else cap[i, c]
                g, w = np.zeros(ok.shape[1]), np.zeros(ok.shape[1])
                g[c] = x / x.sum()
                w[t] = (np.ones(len(t)) if how == "ew" else cap[i, t])
                w /= w.sum()
                if nn:
                    tu.append(np.abs(w - w0).sum() / 2)
                nn.append((len(t), len(c)))
                a, b = rows[i] + 1, (rows[i + 1] + 1 if i + 1 < len(rows) else len(d.days) - 1)
                cum = np.cumprod(1 + d.ret[a + 1: b + 1], axis=0)
                r = cum[-1]
                act.append(w @ r - g @ r)
                dd.append(d.days[a])
                w0 = w * r
                w0 /= w0.sum()
            out[k, how] = (np.mean(tu) * 12, np.mean(nn, 0), np.array(act), pd.DatetimeIndex(dd))
            print(f"fifth {k} {how}: winners' turnover {np.mean(tu) * 12:.2f} a year one way; names {np.mean(nn, 0).round(0).tolist()}")
    pd.DataFrame([{"fifth": k, "weights": h, "turnover": v[0]} for (k, h), v in out.items()]).to_csv(OUT / "p2_turnover.csv", index=False)
    if "returns" not in sys.argv:
        return
    pub = {h: fr(f"25_portfolios_me_prior_12_2__{h}_returns_monthly").loc["2017-02":] for h in ("ew", "vw")}
    n, s = fr("25_portfolios_me_prior_12_2__n_firms_monthly").loc["2017-02":], fr("25_portfolios_me_prior_12_2__avg_firm_size_monthly").loc["2017-02":]
    for (k, h), (tu, nn, a, dd) in out.items():
        c = fifth(k)
        w = n[c] * (s[c] if h == "vw" else 1)
        p = (pub[h][c[-1]] - (pub[h][c] * w).sum(axis=1) / w.sum(axis=1))
        se, sp = blocks(a, dd, 5000) * 12 / 252, blocks(p.to_numpy(), p.index, 5000) * 12 / 252
        log("P2 bridge", f"own stocks, published fifth {k}, {h}, winners less bucket, gross", "2017-02 to 2021-12",
            f"{a.mean() * 12:+.1%} (t {a.mean() * 12 / se:.1f}), names {nn[0]:.0f} of {nn[1]:.0f}, turnover {tu:.1f}x; published {p.mean() * 12:+.1%} (t {p.mean() * 12 / sp:.1f}); tracking {a.std(ddof=1) * 12 ** 0.5:.1%}", "check")


if __name__ == "__main__":
    main()
