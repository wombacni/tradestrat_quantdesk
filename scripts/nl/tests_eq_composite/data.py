"""eq_composite: loaders and the fetch functions that ``bench.guard`` calls. No statistics here.

Sources (data sheets ``docs/research/next-level/data/{jkp,osap,french,etf_daily}.md``):

- JKP tercile portfolios ``portfolios__usa_all_factors_monthly_vw_cap`` and capped market
  ``usa_mkt_monthly_vw_cap``: returns in **excess** of the T-bill.
- OSAP ``ports_decilesvw``: **total** returns. Market: French FF3 ``mkt_rf + rf``.
- French FF3 ``rf``: the T-bill return of the panel, also used to make JKP returns total.
- Replication: JKP ``all_countries_all_factors_monthly_vw_cap``, already signed long-short factors.
- French six factors and SPY monthly total return: reported-only regressions.

All dates are calendar month ends; row m is the return of month m.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

_ROOT = Path(__file__).resolve().parents[3]
for _p in (_ROOT / "scripts" / "nl" / "data", _ROOT / "scripts" / "nl", _ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import common  # noqa: E402
import loaders_factors as lf  # noqa: E402
import loaders_xasset as lx  # noqa: E402
from bench import series as bench_series  # noqa: E402

from tests_eq_composite import composite  # noqa: E402

COUNTRIES = ("gbr", "jpn", "deu", "fra", "can", "aus", "che", "ita", "swe", "nld", "hkg")
SIX_FACTORS = ("mkt_rf", "smb", "hml", "rmw", "cma", "mom")


def results_dir() -> Path:
    """Local output folder (never committed): ``<store>/nl_results/eq_composite``."""
    return common.ext_root().parent / "nl_results" / "eq_composite"


def _monthly(frame, end, what: str):
    """Sorted, unique calendar month ends, cut at ``end``."""
    out = frame.copy()
    out.index = pd.DatetimeIndex(out.index).as_unit("ns").rename("date")
    out = out.sort_index()
    if end is not None:
        out = out[out.index <= pd.Timestamp(end)]
    if not out.index.is_unique:
        raise ValueError(f"{what}: a month appears twice")
    if len(out) and not out.index.is_month_end.all():
        raise ValueError(f"{what}: dates that are not calendar month ends")
    return out


def _wide(long: pd.DataFrame, column: pd.Series) -> pd.DataFrame:
    out = long.assign(_col=column.to_numpy()).pivot(columns="_col", values="ret")
    out.columns = [str(c) for c in out.columns]
    return out.astype("float64")


def _check_signs(factors: pd.DataFrame, what: str) -> None:
    """The file's ``direction`` (sign of the original paper) must be the sign of the table."""
    wanted = factors["name"].map(composite.JKP_SIGNS)
    wrong = factors[factors["direction"].astype(float) != wanted.astype(float)]
    if len(wrong):
        raise ValueError(f"{what}: direction differs from the frozen table for "
                         f"{sorted(set(wrong['name']))}")


# ------------------------------------------------------------------------------- JKP
def jkp_ports(end=None) -> pd.DataFrame:
    """US terciles of the 21 characteristics, columns "name|pf" (excess returns)."""
    d = lf.load_jkp("portfolios__usa_all_factors_monthly_vw_cap", location="usa",
                    name=list(composite.JKP_SIGNS), end=end)
    return _monthly(_wide(d, d["name"] + "|" + d["pf"].astype(int).astype(str)), end, "jkp ports")


def jkp_market(end=None) -> pd.Series:
    """US capped value-weighted market, excess of the T-bill."""
    d = lf.load_jkp("usa_mkt_monthly_vw_cap", location="usa", end=end)
    return _monthly(d["ret"].astype("float64").rename("jkp_mkt_excess"), end, "jkp market")


def jkp_us_factors(end=None) -> pd.DataFrame:
    """US factors of the 21 characteristics (for the sign check), columns = names."""
    d = lf.load_jkp("usa_all_factors_monthly_vw_cap", location="usa",
                    name=list(composite.JKP_SIGNS), end=end)
    _check_signs(d, "jkp us factors")
    return _monthly(_wide(d, d["name"]), end, "jkp us factors")


def country_factors(end=None) -> pd.DataFrame:
    """Replication: factors of the eleven countries, columns "location|name", signed long-short."""
    d = lf.load_jkp("all_countries_all_factors_monthly_vw_cap", location=list(COUNTRIES),
                    name=list(composite.JKP_SIGNS), end=end)
    _check_signs(d, "jkp country factors")
    return _monthly(_wide(d, d["location"] + "|" + d["name"]), end, "jkp country factors")


# ------------------------------------------------------------------------------- OSAP, French, SPY
def osap_ports(end=None, ports: tuple[str, ...] = composite.OSAP_LONG,
               signals: tuple[str, ...] = composite.OSAP_SIGNALS) -> pd.DataFrame:
    """Value-weighted decile portfolios, columns "signal|port" (total returns)."""
    parts = []
    for signal in signals:
        wide = lf.load_osap_ports(signal, variant="decilesvw")
        absent = [p for p in ports if p not in wide.columns]
        if absent:
            raise KeyError(f"{signal}: no portfolio {absent}")
        parts.append(wide[list(ports)].rename(columns=lambda p, s=signal: f"{s}|{p}"))
    return _monthly(pd.concat(parts, axis=1, sort=True), end, "osap ports")


def french_ff3(end=None) -> pd.DataFrame:
    """Columns mkt_rf, rf (monthly, decimal)."""
    d = lf.french_us_factors("monthly", "ff3")[["mkt_rf", "rf"]]
    return _monthly(d, end, "french ff3")


def french_six(end=None) -> pd.DataFrame:
    parts = [lf.french_us_factors("monthly", "ff5"), lf.french_us_factors("monthly", "mom")]
    d = pd.concat(parts, axis=1, sort=True)[list(SIX_FACTORS)]
    return _monthly(d, end, "french six factors").dropna()


def spy_monthly(end=None) -> pd.Series:
    """SPY total return per calendar month (adjusted closes)."""
    p = lx.load_etf_panel("adj_close", ["SPY"], end=None if end is None else str(end))["SPY"]
    r = p.dropna().resample("ME").last().pct_change(fill_method=None).dropna()
    return _monthly(r.rename("spy"), end, "spy")


# ------------------------------------------------------------------------------- guard fetchers
def fetch_main(start, end) -> dict:
    """Development and locked periods. ``prices``: the two market total-return levels (their dates
    are the calendar; nothing is traded on them). Everything is cut at ``end``."""
    ff = french_ff3(end)
    markets = pd.concat([jkp_market(end), ff["mkt_rf"].rename("ff_mkt_rf"), ff["rf"]], axis=1,
                        sort=True).dropna()
    totals = pd.DataFrame({"JKP_US_MKT": markets["jkp_mkt_excess"] + markets["rf"],
                           "FF_US_MKT": markets["ff_mkt_rf"] + markets["rf"]})
    return {"prices": bench_series.levels(totals), "rf": markets["rf"].rename("rf"),
            "extra": {"jkp_ports": jkp_ports(end), "osap_ports": osap_ports(end),
                      "markets": markets, "factors": french_six(end),
                      "spy": spy_monthly(end).to_frame()}}


def fetch_replication(start, end) -> dict:
    """The set ``developed_outside_us``. The US market level only gives the monthly calendar."""
    ff = french_ff3(end)
    prices = bench_series.levels(pd.DataFrame({"FF_US_MKT": ff["mkt_rf"] + ff["rf"]}))
    return {"prices": prices, "rf": ff["rf"].rename("rf"),
            "extra": {"country_factors": country_factors(end)}}
