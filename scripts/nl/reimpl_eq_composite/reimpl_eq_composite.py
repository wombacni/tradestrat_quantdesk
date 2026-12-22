"""Independent re-implementation of ``eq_composite`` stage 1, development period 2006-01..2018-12.

Written from docs/research/next-level/prereg/eq_composite.md and CLARIFICATIONS C5.14-17 / C11.
Own code in pandas/numpy, no bench engine. Published monthly portfolios, lag 0: an upper bound.
No row dated after 2018-12-31 is returned by any loader in this file.

Run: ``python scripts/nl/reimpl_eq_composite/reimpl_eq_composite.py``
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "data"))

import loaders_factors as L  # noqa: E402
from common import dataset_dir  # noqa: E402

DEV_START = pd.Timestamp("2006-01-31")
DEV_END = pd.Timestamp("2018-12-31")
CHECK_END = pd.Timestamp("2005-12-31")  # sign and basis checks see nothing later
COST_BPS = 5.0
NW_LAGS = 4  # floor(4 * (156 / 100) ** (2 / 9))

# group: (JKP [(name, sign)], OSAP [names], assumed one-way turnover a year)
GROUPS: dict[str, tuple[list[tuple[str, int]], list[str], float]] = {
    "momentum": ([("ret_12_1", 1)], ["Mom12m"], 3.0),
    "residual_momentum": ([("resff3_12_1", 1)], ["ResidualMomentum"], 3.0),
    "low_risk": ([("ivol_capm_252d", -1), ("beta_60m", -1)], ["IdioVol3F", "RealizedVol"], 1.0),
    "lt_reversal": ([("ret_60_12", -1)], ["LRreversal"], 1.0),
    "seasonality": ([("seas_1_1an", 1), ("seas_2_5an", 1)], ["MomSeasonShort", "MomSeason"], 10.0),
    "value": ([("be_me", 1), ("ni_me", 1), ("ocf_me", 1), ("ebitda_mev", 1)],
              ["BM", "EP", "cfp", "EntMult"], 0.5),
    "profitability": ([("cop_at", 1), ("gp_at", 1), ("ope_be", 1)],
                      ["CBOperProf", "GP", "OperProfRD"], 0.5),
    "issuance": ([("chcsho_12m", -1), ("eqnpo_12m", 1), ("netis_at", -1)],
                 ["ShareIss1Y", "NetPayoutYield", "XFIN"], 0.5),
    "investment": ([("at_gr1", -1), ("noa_at", -1)], ["AssetGrowth", "NOA"], 0.5),
    "accruals": ([("oaccruals_at", -1), ("taccruals_at", -1)], ["Accruals", "TotalAccruals"], 0.5),
}
PRICE = ["momentum", "residual_momentum", "low_risk", "lt_reversal", "seasonality"]
FUNDAMENTAL = ["value", "profitability", "issuance", "investment", "accruals"]
SETS = {"all_ten": PRICE + FUNDAMENTAL, "fundamental_five": FUNDAMENTAL, "price_five": PRICE}
SOURCES = ("jkp", "osap")
RESETS = ("monthly", "quarterly")
TOP_DECILES = ("08", "09", "10")

JKP_PORTS = "portfolios__usa_all_factors_monthly_vw_cap"
JKP_NAMES = [n for g in GROUPS.values() for n, _ in g[0]]
JKP_SIGN = {n: s for g in GROUPS.values() for n, s in g[0]}
OSAP_NAMES = [n for g in GROUPS.values() for n in g[1]]
# signal pairs that measure the same thing in the two sources (for the direction check)
TWIN = {o: j for g in GROUPS.values() for o, j in zip(g[1], [n for n, _ in g[0]], strict=False)}
TWIN["RealizedVol"] = "ivol_capm_252d"


# ---------------------------------------------------------------- data

def jkp_ports(start: pd.Timestamp | None, end: pd.Timestamp) -> pd.DataFrame:
    """Tercile returns (excess of bills), date x (name, pf)."""
    x = L.load_jkp(JKP_PORTS, location="usa", name=JKP_NAMES,
                   start=None if start is None else str(start.date()), end=str(end.date()))
    return x.reset_index().pivot(index="date", columns=["name", "pf"], values="ret")


def jkp_long_legs(ports: pd.DataFrame) -> pd.DataFrame:
    """Long leg of each JKP signal: tercile 3 for (+), tercile 1 for (-)."""
    return pd.DataFrame({n: ports[(n, 3 if JKP_SIGN[n] > 0 else 1)] for n in JKP_NAMES})


def osap_ports(start: pd.Timestamp | None, end: pd.Timestamp) -> pd.DataFrame:
    """Value-weighted decile returns (total) and LS, date x (signalname, port)."""
    filters = [("signalname", "in", OSAP_NAMES), ("date", "<=", end)]
    if start is not None:
        filters.append(("date", ">=", start))
    x = pd.read_parquet(dataset_dir("osap") / "clean" / "ports_decilesvw.parquet",
                        columns=["signalname", "port", "date", "ret"], filters=filters)
    return x.pivot(index="date", columns=["signalname", "port"], values="ret")


def osap_long_legs(ports: pd.DataFrame) -> pd.DataFrame:
    """Long leg of each OSAP signal: equal mean of the deciles 8, 9 and 10."""
    out = {}
    for n in OSAP_NAMES:
        top = ports[n][list(TOP_DECILES)]
        out[n] = top.mean(axis=1, skipna=False)
    return pd.DataFrame(out)


def jkp_market(start: pd.Timestamp | None, end: pd.Timestamp) -> pd.Series:
    """Capped value-weighted US market, excess of bills."""
    x = L.load_jkp("usa_mkt_monthly_vw_cap", start=None if start is None else str(start.date()),
                   end=str(end.date()))
    return x["ret"].rename("jkp_mkt_rf")


def french(start: pd.Timestamp | None, end: pd.Timestamp) -> pd.DataFrame:
    """French ``mkt_rf`` and ``rf``, truncated at once."""
    x = L.french_us_factors("monthly", "ff3").loc[start:end, ["mkt_rf", "rf"]]
    x.index = x.index + pd.offsets.MonthEnd(0)
    return x


# ---------------------------------------------------------------- checks before 2006

def checks_before_2006() -> list[str]:
    """Verify long side, return basis and month alignment on months to 2005-12 only."""
    notes = []
    pj, po = jkp_ports(None, CHECK_END), osap_ports(None, CHECK_END)
    mj, fr = jkp_market(None, CHECK_END), french(None, CHECK_END)
    tot = fr["mkt_rf"] + fr["rf"]
    for x in (pj, po, mj, fr):
        assert x.index.max() <= CHECK_END
        assert (x.index == x.index + pd.offsets.MonthEnd(0)).all()

    fac = L.load_jkp("usa_all_factors_monthly_vw_cap", location="usa", name=JKP_NAMES,
                     end=str(CHECK_END.date()))
    direction = fac.groupby("name")["direction"].unique()
    fac = L.jkp_wide(fac)
    worst = 0.0
    for n in JKP_NAMES:
        assert list(direction[n]) == [JKP_SIGN[n]], (n, direction[n])
        d = (JKP_SIGN[n] * (pj[(n, 3)] - pj[(n, 1)]) - fac[n]).dropna().abs()
        worst = max(worst, float(d.max()))
    assert worst < 1e-10
    notes.append(f"JKP: factor = sign x (pf3 - pf1) for all 21 signals, max error {worst:.1e}; "
                 "signs equal the table")

    def basis(series: pd.Series) -> tuple[float, float]:
        """Median absolute gap to the French market, excess and total, 1975-1989 (high bills)."""
        j = pd.concat([series, fr["mkt_rf"], tot], axis=1, join="inner").loc["1975":"1989"]
        return (float((j.iloc[:, 0] - j.iloc[:, 1]).abs().median()),
                float((j.iloc[:, 0] - j.iloc[:, 2]).abs().median()))

    avg_j = pj.mean(axis=1)
    gap_exc = float((avg_j - mj).loc["1975":"1989"].abs().median())
    gap_tot = float((avg_j - fr["rf"].reindex(avg_j.index) - mj).loc["1975":"1989"].abs().median())
    assert gap_exc < 0.3 * gap_tot
    exc, total = basis(mj)
    assert exc < total
    mean_mj = float(mj.loc["1975":"1989"].mean())
    f7589 = fr.loc["1975":"1989"]
    notes.append(f"JKP is excess of bills: 1975-89 capped market mean {mean_mj:.4f} against French "
                 f"excess {f7589.mkt_rf.mean():.4f}, total {(f7589.mkt_rf + f7589.rf).mean():.4f}; "
                 f"median |tercile average - market| {gap_exc:.4f}, with bills removed again "
                 f"{gap_tot:.4f}")

    deciles = [f"{i:02d}" for i in range(1, 11)]
    ls_means, corrs, gaps = {}, {}, []
    for n in OSAP_NAMES:
        p = po[n]
        assert (p["10"] - p["01"] - p["LS"]).abs().max() < 1e-10
        ls_means[n] = float(p["LS"].mean())
        corrs[n] = float(p["LS"].corr(fac[TWIN[n]]))
        exc, total = basis(p[deciles].mean(axis=1))
        assert total < exc, (n, total, exc)
        gaps.append((total, exc))
    assert min(ls_means.values()) > 0 and min(corrs.values()) > 0
    notes.append(f"OSAP: LS = port10 - port01; all 21 LS means before 2006 positive (lowest "
                 f"{min(ls_means, key=ls_means.get)} {min(ls_means.values()):.4f}); correlation "
                 f"with the signed JKP twin {min(corrs.values()):.2f} to {max(corrs.values()):.2f}")
    notes.append(f"OSAP is total return: median gap of the decile average to French total "
                 f"{np.mean([g[0] for g in gaps]):.4f}, to French excess "
                 f"{np.mean([g[1] for g in gaps]):.4f} (mean over signals)")

    pairs = {"JKP market / French": (mj, fr["mkt_rf"]),
             "JKP terciles / JKP market": (avg_j, mj),
             "OSAP deciles / French": (po.drop(columns="LS", level=1).mean(axis=1), tot)}
    for label, (a, b) in pairs.items():
        j = pd.concat([a.rename("a"), b.rename("b")], axis=1, join="inner")
        c = {k: float(j["a"].corr(j["b"].shift(k))) for k in (-1, 0, 1)}
        assert c[0] > 0.9 > max(abs(c[-1]), abs(c[1]))
        notes.append(f"months line up, {label}: corr {c[0]:.3f} (shifted {c[-1]:.2f}, {c[1]:.2f})")
    return notes


# ---------------------------------------------------------------- rule

def group_returns(legs: pd.DataFrame, source: str) -> pd.DataFrame:
    """Each group = equal mean of its signals' long legs, rebalanced monthly."""
    i = 0 if source == "jkp" else 1
    out = {}
    for g, spec in GROUPS.items():
        names = [n for n, _ in spec[0]] if i == 0 else spec[1]
        out[g] = legs[names].mean(axis=1, skipna=False)
    return pd.DataFrame(out)


def group_weights(drift_returns: pd.DataFrame, reset: str) -> pd.DataFrame:
    """Weights held during each month (row = month earned).

    Equal weights in the first month, every month (``monthly``) or in the month after the end of
    March, June, September and December (``quarterly``). Otherwise last month's weights drifted by
    ``drift_returns``. A row uses returns of earlier months only.
    """
    if reset not in RESETS:
        raise ValueError(reset)
    r = drift_returns.to_numpy(float)
    assert np.isfinite(r).all()
    n = r.shape[1]
    w = np.empty_like(r)
    for t, date in enumerate(drift_returns.index):
        previous_month = (date - pd.offsets.MonthEnd(1)).month
        if t == 0 or reset == "monthly" or previous_month in (3, 6, 9, 12):
            w[t] = 1.0 / n
        else:
            v = w[t - 1] * (1.0 + r[t - 1])
            w[t] = v / v.sum()
    return pd.DataFrame(w, index=drift_returns.index, columns=drift_returns.columns)


def monthly_cost(groups: list[str]) -> float:
    """Mean turnover of the groups x 2 sides x 5 bp / 12."""
    return float(np.mean([GROUPS[g][2] for g in groups])) * 2 * COST_BPS * 1e-4 / 12


def build_cells(legs: dict[str, pd.DataFrame], market: dict[str, pd.Series], rf: pd.Series,
                drift_on: str = "total") -> dict[str, pd.DataFrame]:
    """All 12 cells. ``legs``/``market`` per source in the source's own basis (JKP excess, OSAP
    total). ``drift_on``: returns that move the group weights between quarterly resets.
    """
    cells = {}
    for groups_name, groups in SETS.items():
        for source in SOURCES:
            g = group_returns(legs[source], source)[groups]
            add = {"jkp": {"total": rf, "excess": 0.0 * rf},
                   "osap": {"total": 0.0 * rf, "excess": -rf}}[source][drift_on]
            drift = g.add(add.reindex(g.index), axis=0)
            for reset in RESETS:
                w = group_weights(drift, reset)
                comp = (w * g).sum(axis=1)
                gross = comp - market[source]
                cost = monthly_cost(groups)
                total = comp + (rf if source == "jkp" else 0.0)
                cells[f"{groups_name}|{source}|{reset}"] = pd.DataFrame(
                    {"gross": gross, "net": gross - cost, "total_net": total - cost,
                     "cost": cost})
    return cells


# ---------------------------------------------------------------- statistics

def newey_west(y: np.ndarray, x: np.ndarray, lags: int) -> tuple[float, float, float]:
    """OLS of y on [1, x] with Bartlett HAC errors, no small-sample factor: (alpha, t, beta)."""
    X = np.column_stack([np.ones(len(y)), np.asarray(x, float)])
    y = np.asarray(y, float)
    bread = np.linalg.inv(X.T @ X)
    b = bread @ X.T @ y
    u = X * (y - X @ b)[:, None]
    meat = u.T @ u
    for lag in range(1, lags + 1):
        g = u[lag:].T @ u[:-lag]
        meat += (1 - lag / (lags + 1)) * (g + g.T)
    V = bread @ meat @ bread
    return float(b[0]), float(b[0] / np.sqrt(V[0, 0])), float(b[1])


def stats(active: pd.Series, market_excess: pd.Series) -> dict[str, float]:
    a = active.to_numpy()
    x = market_excess.reindex(active.index).to_numpy()
    assert np.isfinite(a).all() and np.isfinite(x).all()
    alpha, t, beta = newey_west(a, x, NW_LAGS)
    return {"months": len(a), "active_pa": 12 * a.mean(), "te_pa": a.std(ddof=1) * np.sqrt(12),
            "sharpe": a.mean() / a.std(ddof=1) * np.sqrt(12), "alpha_pa": 12 * alpha, "t": t,
            "beta": beta, "t_nw6": newey_west(a, x, 6)[1], "t_nw12": newey_west(a, x, 12)[1]}


def cagr(r: pd.Series) -> float:
    return float(np.prod(1 + r.to_numpy()) ** (12 / len(r)) - 1)


def drifted_average(cells: dict[str, pd.DataFrame], names: list[str]) -> pd.Series:
    """Alternative grid average: equal sub-accounts at the start, never rebalanced."""
    total = pd.DataFrame({c: cells[c]["total_net"] for c in names})
    active = pd.DataFrame({c: cells[c]["net"] for c in names})
    value = (1 + total).cumprod().shift(1).fillna(1.0)
    return (active * value.div(value.sum(axis=1), axis=0)).sum(axis=1)


# ---------------------------------------------------------------- run

def load_dev() -> tuple[dict[str, pd.DataFrame], dict[str, pd.Series], pd.DataFrame]:
    pj, po = jkp_ports(DEV_START, DEV_END), osap_ports(DEV_START, DEV_END)
    mj, fr = jkp_market(DEV_START, DEV_END), french(DEV_START, DEV_END)
    months = pd.date_range(DEV_START, DEV_END, freq="ME")
    legs = {"jkp": jkp_long_legs(pj), "osap": osap_long_legs(po)}
    for x in (*legs.values(), mj, fr):
        assert list(x.index) == list(months)  # same 156 month ends in every input
        assert np.isfinite(x.to_numpy()).all()
    market = {"jkp": mj, "osap": fr["mkt_rf"] + fr["rf"]}
    return legs, market, fr


def output_path() -> Path:
    store = os.environ.get("QUANTDESK_STORE",
                           "data/store")
    return Path(store) / "ext" / "_reimpl" / "eq_composite" / "monthly.parquet"


def show(title: str, rows: dict[str, dict]) -> None:
    t = pd.DataFrame(rows).T
    for c in ("active_pa", "te_pa", "alpha_pa", "gross_pa", "double_cost_pa", "cagr_diff"):
        if c in t:
            t[c] = (100 * t[c].astype(float)).round(3)
    for c in ("sharpe", "t", "beta", "t_nw6", "t_nw12"):
        t[c] = t[c].astype(float).round(3)
    t["months"] = t["months"].astype(int)
    print(f"\n{title} (returns in % a year)\n{t.to_string()}")


def main() -> None:
    pd.set_option("display.width", 250)
    for note in checks_before_2006():
        print("check:", note)

    legs, market, fr = load_dev()
    rf = fr["rf"]
    market_excess = {"jkp": market["jkp"], "osap": fr["mkt_rf"]}
    cells = build_cells(legs, market, rf)
    names = list(cells)
    net = pd.DataFrame({c: cells[c]["net"] for c in names})
    gross = pd.DataFrame({c: cells[c]["gross"] for c in names})
    total = pd.DataFrame({c: cells[c]["total_net"] for c in names})
    net["average"] = net[names].mean(axis=1)
    gross["average"] = gross[names].mean(axis=1)

    def extra(cols: list[str], source: str) -> dict[str, float]:
        mkt_total = market["jkp"] + rf if source == "jkp" else market["osap"]
        cost = float(np.mean([cells[c]["cost"].iloc[0] for c in cols]))
        return {"gross_pa": 12 * gross[cols].mean(axis=1).mean(),
                "double_cost_pa": 12 * (net[cols].mean(axis=1).mean() - cost),
                "cagr_diff": float(np.mean([cagr(total[c]) - cagr(mkt_total) for c in cols]))}

    rows = {c: stats(net[c], market_excess[c.split("|")[1]]) | extra([c], c.split("|")[1])
            for c in names}
    show("12 cells, alpha against the own source market", rows)

    halves = {}
    for source in SOURCES:
        cols = [c for c in names if c.split("|")[1] == source]
        series = net[cols].mean(axis=1)
        halves[f"half {source}"] = stats(series, market_excess[source]) | extra(cols, source)
    show("source halves, alpha against the own market", halves)

    top = {f"average vs {s} market": stats(net["average"], market_excess[s]) for s in SOURCES}
    mean_cost = float(np.mean([cells[c]["cost"].iloc[0] for c in names]))
    for v in top.values():
        v["gross_pa"] = 12 * gross["average"].mean()
        v["double_cost_pa"] = 12 * (net["average"].mean() - mean_cost)
        v["cagr_diff"] = float(np.mean([halves[f"half {s}"]["cagr_diff"] for s in SOURCES]))
    show("grid average", top)

    time = {}
    for label, a, b in (("2006-01..2012-06", DEV_START, "2012-06-30"),
                        ("2012-07..2018-12", "2012-07-31", DEV_END)):
        for s in SOURCES:
            time[f"{label} vs {s}"] = stats(net["average"].loc[a:b], market_excess[s])
    show("grid average by time half (extra)", time)

    t_low = min(v["t"] for v in top.values())
    active = top["average vs jkp market"]["active_pa"]
    print(f"\nfalsifier 1: net active {100 * active:.3f}% a year (needs 1%), lower alpha t "
          f"{t_low:.3f} (needs 2): {'FALSIFIED' if active < 0.01 or t_low < 2 else 'passes'}")

    # alternative readings
    alt = build_cells(legs, market, rf, drift_on="excess")
    alt_net = pd.DataFrame({c: alt[c]["net"] for c in names})
    diff = (alt_net - net[names]).abs()
    print(f"\nalternative: drift on excess returns: max monthly difference {diff.max().max():.2e}, "
          f"average active {100 * 12 * alt_net.mean(axis=1).mean():.4f}% "
          f"against {100 * 12 * net['average'].mean():.4f}%")
    sub = drifted_average(cells, names)
    s = stats(sub, market_excess["jkp"]), stats(sub, market_excess["osap"])
    print(f"alternative: grid average as drifting sub-accounts: active "
          f"{100 * s[0]['active_pa']:.4f}%, sharpe {s[0]['sharpe']:.3f}, t {s[0]['t']:.3f} (jkp) "
          f"{s[1]['t']:.3f} (osap), max monthly difference "
          f"{(sub - net['average']).abs().max():.2e}")
    vol = legs["osap"][["IdioVol3F", "RealizedVol"]].sub(market["osap"], axis=0)
    print(f"note: OSAP IdioVol3F and RealizedVol active legs correlate {vol.corr().iloc[0, 1]:.3f}")
    print("correlation of the two half averages:",
          round(float(net[[c for c in names if "|jkp|" in c]].mean(axis=1).corr(
              net[[c for c in names if "|osap|" in c]].mean(axis=1))), 3))

    out = output_path()
    out.parent.mkdir(parents=True, exist_ok=True)
    frame = pd.concat([net, gross.add_prefix("gross|")], axis=1)
    frame.index.name = "date"
    frame.to_parquet(out)
    print(f"\nwrote {out}: {frame.shape[0]} months, {frame.shape[1]} columns")


if __name__ == "__main__":
    main()
