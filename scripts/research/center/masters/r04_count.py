# ruff: noqa: E501
"""masters-r04: what the store can carry for spreads inside a commodity chain. NO return of a rule.

Part 1  energy settlements by delivery month from the EIA files, against the last samples
Part 2  processing margins and grades: matched months, episodes, half-life (to 2005 only), swing
Part 3  near against far delivery: slope, episodes near the floor, swing
Part 4  noise of the samples, how independent the chains are
Signs of later moves are never tied to the state or the gap here; half-lives are of the LEVEL of a
rolled gap and are taken on years to 2005 only (order of the head).
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from r04_panel import END, common, wide  # noqa: E402

pd.set_option("display.width", 230, "display.max_columns", 40, "display.max_rows", 300)
BD = pd.offsets.CustomBusinessDay(calendar=__import__(
    "pandas.tseries.holiday", fromlist=["x"]).USFederalHolidayCalendar())


def eia_month(series: str, dates: pd.DatetimeIndex, n: int) -> np.ndarray:
    """Delivery month number of NYMEX contract n on each date, by the expiry rules."""
    out = []
    for d in dates:
        k = d.year * 12 + d.month  # month number of today; delivery k+1 expires in this month
        first = pd.Timestamp(d.year, d.month, 1)
        nxt = first + pd.offsets.MonthBegin(1)
        if series == "CL":
            x = pd.Timestamp(d.year, d.month, 25)
            if not BD.is_on_offset(x):
                x = x - BD
            exp = x - 3 * BD
        elif series == "NG":
            exp = nxt - 3 * BD
        else:
            exp = nxt - BD
        out.append(k + n + (1 if d > exp else 0))
    return np.array(out)


def eia_panel() -> dict[str, pd.DataFrame]:
    """Settlements, date x delivery month, for crude, heating oil, gasoline (RBOB) and gas."""
    e = common.read_clean("futures_proxies", "eia_futures")
    e = e[e.index <= END]
    ids = {"crude": ("CL", "PET.RCLC{}.D"), "heat": ("HO", "PET.EER_EPD2F_PE{}_Y35NY_DPG.D"),
           "gasoline": ("RB", "PET.EER_EPMRR_PE{}_Y35NY_DPG.D"), "gas": ("NG", "NG.RNGC{}.D")}
    res = {}
    for good, (k, pat) in ids.items():
        parts = []
        for n in range(1, 5):
            s = e[e.series == pat.format(n)].value.dropna()
            parts.append(pd.DataFrame({"date": s.index, "m": eia_month(k, s.index, n), "p": s.to_numpy()}))
        x = pd.concat(parts)
        res[good] = x.pivot_table(index="date", columns="m", values="p", aggfunc="first")
    return res


# ---- chains: name -> (legs with units to one common money unit, wanted lead of each leg over the first)
CH = {
    "crush": ("beans", {"beans": -0.01, "meal": 0.022, "soyoil": 0.11}, {"meal": (0, 2), "soyoil": (0, 2)}),
    "cattle": ("feeder", {"feeder": -7.5, "corn": -0.5, "live": 12.5}, {"corn": (-3, 3), "live": (3, 7)}),
    "hog feed": ("hogs", {"hogs": 2.0, "corn": -0.10, "meal": -0.075}, {"corn": (-6, 0), "meal": (-6, 0)}),
    "heat-crude": ("crude", {"crude": -1, "heat": 42}, {"heat": (0, 0)}),
    "gasoline-crude": ("crude", {"crude": -1, "gasoline": 42}, {"gasoline": (0, 0)}),
    "gasoil-brent": ("brent", {"brent": -1, "gasoil": 1 / 7.45}, {"gasoil": (0, 0)}),
    "brent-crude": ("crude", {"crude": -1, "brent": 1}, {"brent": (0, 0)}),
    "kansas-chicago": ("wheat", {"wheat": -1, "kwheat": 1}, {"kwheat": (0, 0)}),
    "wheat-corn": ("corn", {"corn": -1, "wheat": 1}, {"wheat": (0, 0)}),
    "gold-silver": ("gold", {"gold": -1, "silver": None}, {"silver": (-1, 1)}),
    "plat-gold": ("gold", {"gold": -1, "plat": None}, {"plat": (-1, 1)}),
    "pallad-plat": ("plat", {"plat": -1, "pallad": None}, {"pallad": (-1, 1)}),
}


def combos(w: dict[str, pd.DataFrame], name: str) -> pd.DataFrame:
    """For each day the delivery months of the legs: first leg's nearest month that finds partners."""
    base, coef, lead = CH[name]
    legs = [base, *lead]
    idx = w[base].index
    for g in lead:
        idx = idx.intersection(w[g].index)
    rows = []
    q = {g: {d: v[~np.isnan(v.to_numpy())] for d, v in w[g].loc[idx].iterrows()} for g in legs}
    for d in idx:
        today = d.year * 12 + d.month
        for m in q[base][d].index:
            if m <= today + (d.day > 15):  # out before notice and expiry
                continue
            pick = {base: m}
            for g, (lo, hi) in lead.items():
                c = [k for k in q[g][d].index if lo <= k - m <= hi and k > today]
                if c:
                    pick[g] = min(c, key=lambda k: abs(k - m - (lo + hi) / 2))
            if len(pick) == len(legs):
                rows.append({"date": d, **{f"m_{g}": pick[g] for g in legs},
                             **{f"p_{g}": q[g][d][pick[g]] for g in legs}})
                break
    return pd.DataFrame(rows).set_index("date") if rows else pd.DataFrame()


def gap_of(c: pd.DataFrame, name: str) -> pd.Series:
    """Margin over the value of the raw side; log ratio where two goods share only a use."""
    base, coef, lead = CH[name]
    if None in coef.values():
        o = next(iter(lead))
        return np.log(c[f"p_{o}"] / c[f"p_{base}"])
    plus = sum(v * c[f"p_{g}"] for g, v in coef.items() if v > 0)
    minus = -sum(v * c[f"p_{g}"] for g, v in coef.items() if v < 0)
    return plus / minus - 1


def held_change(w: dict[str, pd.DataFrame], c: pd.DataFrame, name: str, h: int) -> pd.Series:
    """Size of the move of the gap over h days within the SAME contracts (for swing and noise)."""
    base, coef, lead = CH[name]
    p0, p1 = c.copy(), c.copy()
    for g in [base, *lead]:
        a = w[g].reindex(c.index)
        s = a.shift(-h)
        col = [a.columns.get_loc(m) for m in c[f"m_{g}"]]
        p1[f"p_{g}"] = s.to_numpy()[np.arange(len(a)), col]
    if None in coef.values():
        return gap_of(p1, name) - gap_of(p0, name)
    minus = -sum(v * p0[f"p_{g}"] for g, v in coef.items() if v < 0)
    ch = sum(v * (p1[f"p_{g}"] - p0[f"p_{g}"]) for g, v in coef.items())
    return ch / minus


def season_z(g: pd.Series, years: int = 5) -> pd.Series:
    """Distance from the mean of the last five years within 45 days of the same date, in deviations."""
    out = pd.Series(np.nan, index=g.index)
    v, t = g.to_numpy(), g.index
    doy = t.day_of_year.to_numpy()
    for i in range(len(g)):
        lo = t.searchsorted(t[i] - pd.DateOffset(years=years))
        j = np.arange(lo, i)
        if i - lo < 750:
            continue
        near = np.abs((doy[j] - doy[i] + 182) % 365 - 182) <= 45
        x = v[j[near]]
        x = x[~np.isnan(x)]
        if len(x) > 150 and x.std() > 0:
            out.iloc[i] = (v[i] - x.mean()) / x.std()
    return out


def episodes(z: pd.Series, k: float = 1.0) -> list[tuple[pd.Timestamp, float]]:
    """Starts of separate wide gaps: |z| over k, a new one only after z has crossed zero."""
    out, side = [], 0
    for d, x in z.dropna().items():
        if side and np.sign(x) != side:
            side = 0
        if not side and abs(x) > k:
            side = np.sign(x)
            out.append((d, x))
    return out


def half_life(g: pd.Series) -> float:
    """Weekly first-order fit of the level less its season, in weeks. Level of a rolled gap, no return."""
    x = g.resample("W-WED").last().dropna()
    x = x - x.groupby(x.index.month).transform("mean")
    a, b = x.iloc[:-1].to_numpy(), x.iloc[1:].to_numpy()
    r = np.corrcoef(a, b)[0, 1] * b.std() / a.std()
    return np.log(0.5) / np.log(r) if 0 < r < 1 else np.inf


def slope_state(w: pd.DataFrame) -> pd.Series:
    """Per year ln(near/next quoted) on the two nearest unexpired months; above zero: empty store."""
    out = {}
    for d, v in w.iterrows():
        v = v.dropna()
        v = v[v.index > d.year * 12 + d.month + (d.day > 15)]
        if len(v) > 1 and v.iloc[0] > 0 and v.iloc[1] > 0:
            out[d] = np.log(v.iloc[0] / v.iloc[1]) * 12 / (v.index[1] - v.index[0])
    return pd.Series(out)



def level_fit(g: pd.Series, st: pd.Series | None = None, want: int = 0) -> float:
    """half_life on the weeks that begin with the store full (want -1) or empty (want 1)."""
    x = g.resample("W-WED").last().dropna()
    x = x - x.groupby(x.index.month).transform("mean")
    a, b = x.iloc[:-1], x.shift(-1).iloc[:-1]
    if want:
        k = np.sign(st.resample("W-WED").last().reindex(a.index)) == want
        a, b = a[k], b[k]
    r = np.polyfit(a, b, 1)[0]
    return np.log(0.5) / np.log(r) if 0 < r < 1 else np.inf


def pair_moves(ww: pd.DataFrame, h: int) -> pd.DataFrame:
    """Near less far over h rows inside the same two contracts, over the far price; pair known at the start."""
    rows = []
    arr, cols, dates = ww.to_numpy(), ww.columns.to_numpy(), ww.index
    for i in range(0, len(dates) - h, h if h > 1 else 1):
        d = dates[i]
        j = np.flatnonzero(~np.isnan(arr[i]) & (cols > d.year * 12 + d.month + (d.day > 15)))
        if len(j) < 2 or (dates[i + h] - d).days > 3 * h + 6:
            continue
        n, f = j[:2]
        rows.append((d, ((arr[i + h, n] - arr[i, n]) - (arr[i + h, f] - arr[i, f])) / arr[i, f],
                     cols[n], cols[f], arr[i, n], arr[i, f]))
    return pd.DataFrame(rows, columns=["date", "x", "n", "f", "pn", "pf"]).set_index("date")


# tick, dollars a tick, ticks for a round trip as ONE listed spread order, source of the ticks
COST = {
    "corn": (0.25, 12.5, 1.1, "m"), "beans": (0.25, 12.5, 1.2, "m"), "live": (0.025, 10, 1.7, "m"),
    "hogs": (0.025, 10, 2.2, "m"), "wheat": (0.25, 12.5, 2, "a"), "kwheat": (0.25, 12.5, 3, "a"),
    "meal": (0.1, 10, 2, "a"), "soyoil": (0.01, 6, 2, "a"), "feeder": (0.025, 12.5, 4, "a"),
    "crude": (0.01, 10, 1.5, "a"), "brent": (0.01, 10, 1.5, "a"), "heat": (0.0001, 4.2, 6, "a"),
    "gasoline": (0.0001, 4.2, 8, "a"), "gasoil": (0.25, 25, 1.5, "a"), "gas": (0.001, 10, 2, "a"),
    "sugar": (0.01, 11.2, 1.5, "a"), "cotton": (0.01, 5, 5, "a"), "cocoa": (1, 10, 2, "a"),
    "coffee": (0.05, 18.75, 2, "a"), "oj": (0.05, 7.5, 12, "a"), "copper": (0.0005, 12.5, 2, "a"),
    "gold": (0.1, 10, 2, "a"), "silver": (0.005, 25, 2, "a"), "plat": (0.1, 5, 8, "a"),
    "pallad": (0.5, 50, 6, "a"), "canola": (0.1, 2, 4, "a"), "oats": (0.25, 12.5, 6, "a"),
    "rice": (0.005, 10, 6, "a"), "milk": (0.01, 20, 5, "a"), "cocoa_ldn": (1, 10, 2, "a"),
    "robusta": (1, 10, 3, "a"), "millwheat": (0.25, 12.5, 2, "a"), "ukwheat": (0.05, 5, 5, "a"),
}
FEE = 2.0  # dollars a contract a side, exchange and broker, assumed


def main(panel_file: str, out_file: str) -> None:
    lg = pd.read_parquet(panel_file)
    w = {g: wide(lg, g) for g in lg.good.unique()}
    eia = eia_panel()
    print("PART 1. EIA settlement against last sample, same delivery month")
    for g in ("crude", "heat", "gasoline", "gas"):
        a, b = eia[g].align(w[g], join="inner")
        r = (np.log(a.where(a > 0) / b.where(b > 0))).stack().dropna()
        y = r.index.get_level_values(0).year
        for nm, s in (("to 2005", r[y <= 2005]), ("2006-21", r[y > 2005])):
            if len(s):
                print(f"  {g:9s} {nm} n {len(s):6d} median |d| {s.abs().median() * 1e4:6.1f} bp, 90% "
                      f"{s.abs().quantile(.9) * 1e4:6.1f}, over 3%: {(s.abs() > .03).mean():.3f}, "
                      f"equal {(s.abs() < 1e-4).mean():.2f}")
    print("  noise of the pair near less far, weekly swing a year and daily autocorrelation: settlement, sample")
    for g in ("crude", "heat", "gas"):
        c = eia[g].columns.intersection(w[g].columns)
        ix = eia[g].index.intersection(w[g].index)
        A, B = eia[g].loc[ix, c], w[g].loc[ix, c]
        ok = A.notna() & B.notna()
        A, B = A.where(ok), B.where(ok)
        for lo, hi in (("1983", "2005"), ("2006", "2021")):
            o = []
            for z in (A, B):
                p5, p1 = pair_moves(z[lo:hi], 5).x, pair_moves(z[lo:hi], 1).x
                o += [p5.std() * 52 ** .5, p1.clip(p1.quantile(.005), p1.quantile(.995)).autocorr(1)]
            both = pd.concat([pair_moves(A[lo:hi], 5).x, pair_moves(B[lo:hi], 5).x], axis=1).dropna()
            print(f"  {g:6s} {lo}-{hi}: {o[0]:.3f} {o[1]:.2f} | {o[2]:.3f} {o[3]:.2f} | weekly correlation {both.corr().iloc[0, 1]:.3f}")
    e = dict(w)
    for g in ("crude", "heat", "gas"):
        e[g] = eia[g]
    e["gasoline"] = eia["gasoline"].combine_first(w["gasoline"])

    print("\nPART 2. margins and grades with matched delivery months")
    keep, rows = {}, []
    for nm in CH:
        ww = e if nm in ("heat-crude", "gasoline-crude", "brent-crude") else w
        c = combos(ww, nm)
        base = CH[nm][0]
        g = gap_of(c, nm)
        z = season_z(g)
        st = slope_state(ww[base]).reindex(g.index).ffill(limit=5)
        ep = episodes(z)
        d5 = held_change(ww, c, nm, 5)
        d1 = held_change(ww, c, nm, 1)
        d1 = d1.clip(d1.quantile(.005), d1.quantile(.995))
        d5n = d5.iloc[::5].dropna()
        ses = len(pd.bdate_range(g.index[0], g.index[-1]))
        old = g[g.index < "2006"]
        cnt = lambda lo, hi, s, st=st, ep=ep: sum(lo <= d.year <= hi and np.sign(st.get(d, np.nan)) == s for d, _ in ep)  # noqa: E731
        sw = lambda x: x.std() * 52 ** .5  # noqa: E731
        q = np.sign(st.reindex(d5n.index))
        many = len(old) / max(1, len(pd.bdate_range(old.index[0], "2005-12-31"))) > .7
        rows.append({"chain": nm, "from": g.index[0].year, "share of days": len(g) / ses,
                     "days with full store": (st < 0).mean(),
                     "ep to05 full": cnt(0, 2005, -1), "ep to05 empty": cnt(0, 2005, 1),
                     "ep 06-21 full": cnt(2006, 2021, -1), "ep 06-21 empty": cnt(2006, 2021, 1),
                     "HL weeks to05": level_fit(old) if many else np.nan,
                     "HL full": level_fit(old, st, -1) if many else np.nan,
                     "HL empty": level_fit(old, st, 1) if many and (st[:"2005"] > 0).mean() > .1 else np.nan,
                     "swing to05": sw(d5n[:"2005"]), "swing 06-21": sw(d5n["2006":]),
                     "swing full": sw(d5n[q < 0]), "swing empty": sw(d5n[q > 0]),
                     "worst week": d5n.min(), "best week": d5n.max(),
                     "autocorr1 to05": d1[:"2005"].autocorr(1), "autocorr1 06-21": d1["2006":].autocorr(1)})
        keep[nm] = d5.resample("W-WED").first()
        yr = pd.Series([d.year // 5 * 5 for d, _ in ep], dtype=int).value_counts().sort_index().to_dict()
        print(f"  {nm:15s} days a year {g.groupby(g.index.year // 5 * 5).size().floordiv(5).to_dict()} wide gaps {yr}")
    print(pd.DataFrame(rows).set_index("chain").round(3).T.to_string())
    print("  how much of a wide margin the curve itself takes back, heating oil less crude, contracts 1 and 3, 1983 to 2005")
    m = {}
    for n in (1, 3):
        ee = common.read_clean("futures_proxies", "eia_futures")
        ho = ee[ee.series == f"PET.EER_EPD2F_PE{n}_Y35NY_DPG.D"].value * 42
        cl = ee[ee.series == f"PET.RCLC{n}.D"].value
        x = (ho / cl - 1).loc["1983":"2005"].resample("W-WED").last().dropna()
        m[n] = x - x.groupby(x.index.month).transform("mean")
    x = pd.concat(m, axis=1, sort=True).dropna()
    b = np.polyfit(x[1], x[3], 1)[0]
    r = np.polyfit(x[1].iloc[:-1], x[1].iloc[1:], 1)[0]
    lag9 = np.polyfit(x[1].iloc[:-9], x[1].iloc[9:], 1)[0]
    print(f"  of a gap of 1.00 in contract 1 contract 3 shows {b:.2f} the same day; the level of contract 1 nine weeks later {lag9:.2f} (weekly fit {r:.2f})")

    print("\nPART 3. near against far delivery of one good, near leg left before notice")
    rows3 = []
    for g in w:
        ww = e[g] if g in ("crude", "heat", "gas", "gasoline") else w[g]
        s = slope_state(ww)
        q, q1 = pair_moves(ww, 5), pair_moves(ww, 1).x
        if len(q) < 200:
            print("  too few:", g, len(q))
            continue
        lo = s.rolling(1260, min_periods=750).quantile(.10)
        mid = s.rolling(1260, min_periods=750).median()
        n, on = [], False
        for d, x, l0, m0 in zip(s.index, s, lo, mid, strict=True):
            if np.isnan(l0):
                continue
            if x <= l0 and not on:
                n.append(d)
                on = True
            elif on and x > m0:
                on = False
        x = q.x
        keep["cal " + g] = x.resample("W-WED").first()
        sq = np.sign(s.reindex(x.index))
        sw = lambda v: v.std() * 52 ** .5  # noqa: E731
        q1c = q1.clip(q1.quantile(.005), q1.quantile(.995))
        chg = (np.sign(s.rolling(20).mean()).diff().abs() > 0).sum() / ((s.index[-1] - s.index[0]).days / 365)
        roll = (q.n.diff() != 0).sum() / ((q.index[-1] - q.index[0]).days / 365)
        t, usd, ticks, src = COST[g]
        val = usd / t * q.pf["2006":].median()
        rt = (ticks * usd + 4 * FEE) / val
        rows3.append({"good": g, "from": s.index[0].year, "weeks a yr": len(x) / ((x.index[-1] - x.index[0]).days / 365) if len(x) else 0,
                      "months apart": (q.f - q.n).median(), "empty to05": (s[:"2005"] > 0).mean(), "empty 06-21": (s["2006":] > 0).mean(),
                      "floor to05": sum(d.year < 2006 for d in n), "floor 06-21": sum(d.year > 2005 for d in n),
                      "sw to05": sw(x[:"2005"]), "sw 06-21": sw(x["2006":]), "sw full": sw(x[sq < 0]), "sw empty": sw(x[sq > 0]),
                      "near dn": x.min() / x.std(), "near up": x.max() / x.std(),
                      "ac to05": q1c[:"2005"].autocorr(1), "ac 06-21": q1c["2006":].autocorr(1),
                      "rolls": roll, "sign chg": chg, "value $": val, "rt bp": rt * 1e4,
                      "cost/sw": rt * (roll + 1) / sw(x["2006":]), "src": src})
    t3 = pd.DataFrame(rows3).set_index("good")
    print(t3.round(3).to_string())

    print("\nPART 4. independence of weekly moves inside the same contracts")
    k = pd.DataFrame(keep)
    k = k.clip(k.quantile(.005), k.quantile(.995), axis=1)
    k.to_parquet(out_file)
    a = [c for c in k if not c.startswith("cal ")]
    b = [c for c in k if c.startswith("cal ")]
    good = ["cal " + g for g in t3.index[(t3["cost/sw"] < .15) & (t3["weeks a yr"] > 40)]]
    en = ["heat-crude", "gasoline-crude", "gasoil-brent", "brent-crude"]
    for lo, hi in (("1990", "2005"), ("2006", "2021")):
        for nm, cols in (("margins and grades", a), ("the four energy ones", en), ("near-far, all", b), ("near-far, cost under 0.15 of swing", good)):
            r = k.loc[lo:hi, cols].corr(min_periods=100).fillna(0).to_numpy()
            print(f"  {lo}-{hi} {nm}: {len(cols)}, worth {len(cols) ** 2 / (r ** 2).sum():.1f}; mean correlation {(r.sum() - len(r)) / (len(r) * (len(r) - 1)):.3f}")
    print("  cheap enough:", [c[4:] for c in good])
    print(k[a].corr(min_periods=100).round(2).to_string())


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
