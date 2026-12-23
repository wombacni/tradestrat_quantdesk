"""Data of short_term_mix. The main panel is that of reversal_lowturn (``data.fetch``: joined S&P
500 panel with rule R2, company numbers, industries, results filings, factors). Here are the data
check (coverage counts only) and the two replication fetches (for the reader).
"""

from __future__ import annotations

import loaders_factors
import numpy as np
import pandas as pd
from bench import series
from tests_mom_div import nyse_calendar
from tests_reversal_lowturn import data as rl_data

fetch = rl_data.fetch
store_dir = rl_data.store_dir

FACTORS = ("ret_1_0", "ivol_ff3_21d", "seas_1_1an", "seas_2_5an", "seas_6_10an")
JKP_PORTS = "portfolios__usa_all_factors_monthly_vw_cap"
JKP_REGION = "all_regions_all_factors_monthly_vw_cap"


def check(panel, m, crosses: list) -> dict:
    days = m.days
    planned = nyse_calendar.planned_sessions(days[0], days[-1])
    table = pd.DataFrame([{"date": days[c.row], **c.counts} for c in crosses]) \
        .set_index("date").fillna(0)
    judged = table[table["universe"] > 0]

    def spread(x: pd.Series) -> dict:
        return {"min": int(x.min()), "median": float(x.median()), "max": int(x.max())}

    has = np.isfinite(m.close)
    missing = rl_data.LAST.get("missing", pd.DataFrame())
    years = {}
    for year in sorted(set(days.year)):
        if year < 2011:
            continue
        part = days.year == year
        flag = m.member[part]
        absent = 0
        for one in missing.itertuples():
            stop = days[-1] + pd.Timedelta(days=1) if pd.isna(one.end) else one.end
            absent += int(((days >= one.start) & (days < stop) & part).sum())
        at = judged[judged.index.year == year]
        years[str(year)] = {
            "member_days_with_a_price": float((flag & has[part]).sum())
            / max(flag.sum() + absent, 1),
            "universe_median": float(at["universe"].median()),
            "share_with_seasonality": float((at["with_seasonality"] / at["universe"]).mean())}
    return {
        "first": str(days[0].date()), "last": str(days[-1].date()), "sessions": len(days),
        "planned_but_absent": [str(d.date()) for d in planned.difference(days)
                               if str(d.date()) not in rl_data.UNFORESEEN],
        "decisions": len(table), "decisions_with_a_universe": len(judged),
        "names_a_month": {k: spread(judged[k]) for k in judged.columns},
        "by_year": years,
        "columns": int(len(m.names)),
        "rf_mean_a_year": float(panel.rf.mean() * 252),
    }


def problems(checked: dict) -> list[str]:
    out = []
    if checked["planned_but_absent"]:
        out.append(f"sessions absent: {checked['planned_but_absent'][:5]}")
    if not checked["decisions_with_a_universe"]:
        out.append("no decision with a universe")
    elif checked["names_a_month"]["universe"]["min"] < 50:
        out.append("a decision has fewer than 50 names in the universe")
    return out


# ------------------------------------------------------------------------------ replication
def _panel_dict(returns: pd.DataFrame) -> dict:
    """Levels of monthly returns (a column may start late; no hole inside)."""
    first = returns.index[0] - pd.offsets.MonthEnd(1)
    prices = series.levels(returns.reindex(returns.index.insert(0, first)))
    prices.index.name = "date"
    return {"prices": prices, "rf": pd.Series(0.0, index=prices.index, name="rf"), "extra": {}}


def _months(frame: pd.DataFrame) -> pd.DataFrame:
    frame = frame.sort_index()
    frame.index = frame.index + pd.offsets.MonthEnd(0)
    frame.index.name = "date"
    return frame


def fetch_us(start, end) -> dict:
    """For ``guard.replication_panel`` only: JKP US terciles ("name|pf") and the 49 French
    industries ("ind|name"), value weighted."""
    end = pd.Timestamp(end)
    d = loaders_factors.load_jkp(JKP_PORTS, location="usa", name=list(FACTORS), end=end)
    d = d.assign(column=d["name"] + "|" + d["pf"].astype(int).astype(str))
    jkp = _months(d.pivot(columns="column", values="ret").astype(float))
    french = _months(loaders_factors.load_french("49_industry_portfolios", "vw_returns_monthly"))
    # from 1945: "Rubbr" has a hole from July 1943 to June 1944, which series.levels refuses; the
    # set is evaluated from July 1951
    french = french.loc["1945-01-01":end].rename(columns=lambda c: "ind|" + str(c)).astype(float)
    both = jkp.join(french, how="outer").loc[:end]
    return _panel_dict(both)


def fetch_developed(start, end) -> dict:
    """For ``guard.replication_panel`` only: the five JKP factors of the region "developed"."""
    end = pd.Timestamp(end)
    d = loaders_factors.load_jkp(JKP_REGION, location="developed", name=list(FACTORS), end=end)
    return _panel_dict(_months(d.pivot(columns="name", values="ret").astype(float)))
