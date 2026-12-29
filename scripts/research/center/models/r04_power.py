# ruff: noqa: E501
"""models-r04, table G: how much would a book of v2's form swing on N coins, and what could it show? Returns to 31 December 2024 only.
Every return is taken less the mean of its day before anything is kept; printed are deviations, correlations and chances, no mean, no ranking.

Swing a year of a book of 2 k names (k = N / 5 a side), half the money long, half short:
    c * s * sqrt(1 - rho) * sqrt(365 / (2 k)),   s = root mean square of a coin's daily return less the day's mean, corrected by sqrt(n / (n - 1)).
c is set so that v2's own daily series (2022 to 2024) comes out: it takes in the 42 parts, the choice of calm or wild coins and the leftover market.
Chance of p <= 0.05, one-sided: Phi(m / (v * sqrt(q) * sqrt(365 / T)) - 1.645); q = long-run over plain variance, Newey-West with 10 lags, from v2's series."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import norm

sys.path[:0] = [str(Path(__file__).parent)]
from r04_count import DAY, DEV, HL, LAST, OUT, S, binance_live  # noqa: E402
from r04_names import canon_all  # noqa: E402

Z, NS = 1.645, (10, 15, 20, 30, 40, 60, 100)
UNIT = 3.0                       # a price that moves beyond threefold in a day is listed: a change of its unit? All found are real falls and rises, so none is left out


def ratio(x: np.ndarray, lags: int = 10) -> float:
    u = x - x.mean()
    return 1 + 2 * sum((1 - k / (lags + 1)) * (u[k:] @ u[:-k]) / (u @ u) for k in range(1, lags + 1))


def changes(p: pd.DataFrame) -> tuple[pd.DataFrame, list]:
    """Change during the day AFTER the label, so that a coin's place in the set is known before it."""
    r = p.shift(-1) / p - 1
    odd = (r > UNIT - 1) | (r < 1 / UNIT - 1)
    return r, [(c, str(d.date())) for d, c in odd.stack()[odd.stack()].index]


def scatter(r: pd.DataFrame, m: pd.DataFrame) -> dict:
    x = r.where(m.reindex(index=r.index, columns=r.columns, fill_value=False))
    n = x.notna().sum(axis=1)
    x = x[n >= 5]
    n = n[n >= 5]
    e = x.sub(x.mean(axis=1), axis=0).mul((n / (n - 1)) ** .5, axis=0)
    v = e.stack()
    enough = e.columns[e.notna().sum() >= 60]
    c = e[enough].corr(min_periods=60).to_numpy()
    c = c[np.triu_indices(len(enough), 1)]
    return {"days": len(e), "coins a day": n.median(), "coins with 60 days": len(enough), "s": float((v**2).mean() ** .5), "middle coin": float(e[enough].std().median()),
            "rho": float(np.nanmean(c)) if np.isfinite(c).any() else np.nan, "pairs": int(np.isfinite(c).sum()), "s, tails cut at 1 and 99%": float((v.clip(v.quantile(.01), v.quantile(.99)) ** 2).mean() ** .5)}


def raw(sd: float, rho: float, n: float) -> float:
    return sd * (1 - max(rho, 0)) ** .5 * (365 / (2 * n / 5)) ** .5


def chance(m: float, v: float, q: float, days: float) -> float:
    return 100 * norm.cdf(m / (v * (q * 365 / days) ** .5) - Z)


def main() -> None:
    keep = pd.read_pickle(OUT / "keep.pkl")
    grid = pd.date_range("2021-01-01", LAST)
    by = {}
    for f in sorted((S / "ext/bybit_perps").glob("*_day.parquet")):
        x = pd.read_parquet(f, columns=["close"]).close
        x.index = pd.DatetimeIndex(x.index) - DAY
        by[f.name[:-12]] = x[x.index <= LAST]
    by = pd.DataFrame(by).reindex(grid)
    rb, odd = changes(by)
    # one column a coin; a change of contract inside a coin gives no return across it
    rb = rb.stack().rename("r").rename_axis(["day", "coin"]).reset_index()
    rb["name"] = canon_all("bybit", rb.coin, rb.day)
    rb = rb.groupby(["day", "name"]).r.first().unstack().reindex(grid)
    h = pd.concat([pd.read_parquet(f, columns=["coin", "hour", "mid_px", "open_interest"]) for f in sorted((HL / "state").glob("*.parquet"))])
    h["day"] = (h.hour - pd.Timedelta(seconds=1)).dt.normalize()
    h = h[(h.open_interest > 0) & (h.mid_px > 0) & (h.day <= LAST)].sort_values("hour").groupby(["coin", "day"]).mid_px.last().unstack(0).reindex(grid)
    rh, odd_h = changes(h)
    rh = rh.stack().rename("r").rename_axis(["day", "coin"]).reset_index()
    rh["name"] = canon_all("hyperliquid", rh.coin, rh.day)
    rh = rh.groupby(["day", "name"]).r.first().unstack().reindex(grid)
    both = rb.combine_first(rh)
    c = pd.read_csv(DEV / "coins.csv").query("market == 'um'").reset_index(drop=True)
    u = pd.DataFrame(np.asarray(np.load(DEV / "um_60/close.npy", mmap_mode="r")[:, 23::24]).T.astype(float), index=pd.date_range("2020-01-01", LAST), columns=c.coin).reindex(grid)
    ru, odd_u = changes(u)
    ru = ru.stack().rename("r").rename_axis(["day", "coin"]).reset_index()
    ru["name"] = canon_all("binance", ru.coin.str.split("/").str[0], ru.day)
    ru = ru.groupby(["day", "name"]).r.first().unstack().reindex(grid)
    print("changes beyond threefold in a day, kept: Bybit", odd, "Hyperliquid", odd_h, "Binance", odd_u)
    x = pd.read_parquet(OUT / "spot_eligible.parquet").loc["2021-01-01":].stack()
    x = x[x].reset_index()
    x.columns = ["day", "coin", "on"]
    x["name"] = canon_all("spot", x.coin.str.split("/").str[0], x.day)
    ok = x.groupby(["day", "name"])["on"].any().unstack().reindex(grid).fillna(0).astype(float) > 0
    ok &= binance_live(grid).reindex(columns=ok.columns, fill_value=False)

    rows = {}
    for y in ("2022", "2023", "2024"):
        rows[f"Binance, the rule's coins, {y}"] = scatter(ru.loc[y], ok.loc[y])
    rows["Binance, the rule's coins, 2022-24"] = scatter(ru.loc["2022":], ok.loc["2022":])
    rows["Binance, the rule's coins, from 20 May 2023"] = scatter(ru.loc["2023-05-20":], ok.loc["2023-05-20":])
    for f in (5e6, 2e6, 1e6, 5e5):
        rows[f"D without Binance, {f / 1e6:g} million, 2022-24"] = scatter(both.loc["2022":], keep["D", 30, f].loc["2022":])
    rows["D without Binance, 1 million, from 20 May 2023"] = scatter(both.loc["2023-05-20":], keep["D", 30, 1e6].loc["2023-05-20":])
    rows["D without Binance, 0.5 million, April to December 2024"] = scatter(both.loc["2024-04":], keep["D", 30, 5e5].loc["2024-04":])
    t = pd.DataFrame(rows).T
    show = t.copy()
    for k in ("s", "middle coin", "s, tails cut at 1 and 99%"):
        show[k] = (100 * t[k]).map("{:.1f}%".format)
    print("\nScatter of one coin a day, less the day's mean\n" + show.round(3).to_string())

    d = pd.read_parquet(S / "nl_results/center/ml_coin_week_rank_v2/daily_check_and_read.parquet", columns=["date", "part", "form", "net"])
    d["date"] = pd.to_datetime(d.date)
    print("\nforms in v2's file:", d.groupby("part").form.unique().map(list).to_dict())
    n_day = ok.sum(axis=1)
    cal, q = {}, {}
    for form in d.form.unique():
        for part in ("check", "read"):
            v = d[(d.form == form) & (d.part == part)].set_index("date").net
            if len(v):
                q[form, part] = (v.std() * 365**.5, ratio(v.to_numpy()), len(v))
        v = d[(d.form == form) & (d.part == "check")].set_index("date").net
        for y in ("2022", "2023", "2024") if len(v) else ():
            k = f"Binance, the rule's coins, {y}"
            n = 1 / (1 / n_day.loc[y].clip(lower=20)).mean()
            cal[form, y] = (n, v.loc[y].std() * 365**.5, v.loc[y].std() * 365**.5 / raw(t.at[k, "s"], t.at[k, "rho"], n))
    print("\nv2's series: swing a year, long-run over plain variance (10 lags), days\n" + pd.DataFrame(q, index=["swing", "q", "days"]).T.round(3).to_string())
    C = pd.DataFrame(cal, index=["coins", "swing", "c"]).T
    print("\nc by form and year\n" + C.round(3).to_string())
    pd.to_pickle({"t": t, "C": C, "q": q}, OUT / "power.pkl")


def chances(form: str) -> None:
    p = pd.read_pickle(OUT / "power.pkl")
    t, C, q = p["t"], p["C"], p["q"]
    c = C.loc[form].c.mean()
    ratio_q = max(1.0, np.mean([q[form, k][1] for k in ("check", "read")]))
    kinds = {"Binance's coins (2022-24)": "Binance, the rule's coins, 2022-24", "coins without Binance (D, 1 million, 2022-24)": "D without Binance, 1 million, 2022-24", "coins without Binance (D, 0.5 million, Apr-Dec 2024)": "D without Binance, 0.5 million, April to December 2024"}
    v = {k: {n: c * raw(t.at[r, "s"], t.at[r, "rho"], n) for n in NS} for k, r in kinds.items()}
    print(f"form {form}: c {c:.3f}, q {ratio_q:.2f}\nswing of the book a year, %\n" + (100 * pd.DataFrame(v).T).round(1).to_string())
    n = 2 / (1 / 102 + 1 / 49)                          # middle number of coins in 2025 and in 2026, from the published page
    b = t.loc[kinds["Binance's coins (2022-24)"]]
    print(f"beside it: formula at {n:.0f} coins (2025 and 2026) {100 * c * raw(b.s, b.rho, n):.1f}%, seen {100 * q[form, 'read'][0]:.1f}%, the known part {100 * q['known part', 'read'][0]:.1f}%")
    keep = pd.read_pickle(OUT / "keep.pkl")
    own = v["coins without Binance (D, 1 million, 2022-24)"]
    rows = []
    for name, m in [(f"D {f / 1e6:g} million, {a} days old", keep["D", a, f]) for a in (30, 60) for f in (2e6, 1e6, 5e5)] + [(f"Bybit {f / 1e6:g} million, {a} days old", keep["by", a, f]) for a in (30, 60) for f in (2e6, 1e6, 5e5)]:
        n = m.sum(axis=1)
        n = n[n >= 20]
        if len(n):
            mid = 1 / (1 / n).mean()
            vol = c * raw(t.at["D without Binance, 1 million, 2022-24", "s"], t.at["D without Binance, 1 million, 2022-24", "rho"], mid)
            rows.append({"set": name, "days with 20": len(n), "first": n.index[0].date(), "last": n.index[-1].date(), "coins": round(mid, 1), "swing %": round(100 * vol, 1), **{f"{r}%": round(chance(r / 100, vol, ratio_q, len(n))) for r in (22, 15, 7.5, 0)}})
    print("\nchance in 100 of p <= 0.05 on the days with 20 coins\n" + pd.DataFrame(rows).to_string(index=False))
    rows = []
    for kind, vv in (("coins like these", own), ("Binance's coins", v["Binance's coins (2022-24)"])):
        for n in (20, 30, 40, 60, 100):
            for years in (1, 2, 3, 5):
                rows.append({"coins of": kind, "N": n, "years": years, "swing %": round(100 * vv[n], 1), **{f"{r}%": round(chance(r / 100, vv[n], ratio_q, 365 * years)) for r in (22, 15, 7.5, 0)}})
    print("\nwhat if\n" + pd.DataFrame(rows).to_string(index=False))
    need = {k: {n: ((Z + norm.ppf(.8)) * vv[n] * ratio_q**.5 / .075) ** 2 for n in (20, 30, 40, 60, 100)} for k, vv in v.items()}
    print("\nyears until 7.5% is told from 0 in 80 of 100 cases\n" + pd.DataFrame(need).T.round(0).to_string())


if __name__ == "__main__":
    main() if len(sys.argv) == 1 else chances(sys.argv[1])
