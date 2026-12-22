"""eq_composite: identification checks of the data, on months BEFORE 2006 only (C5 point 16).

    PYTHONPATH=scripts/nl:.:scripts/nl/data <python> scripts/nl/tests_eq_composite/checks.py

Every return read here is cut at 2005-12 (asserted). From 2006 on only names and dates are read
(availability counts). Output: ``<store>/nl_results/eq_composite/checks_pre2006.json``.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

_ROOT = Path(__file__).resolve().parents[3]
for _p in (_ROOT / "scripts" / "nl" / "data", _ROOT / "scripts" / "nl", _ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import common  # noqa: E402
import loaders_factors as lf  # noqa: E402
from bench import prereg, validate  # noqa: E402

from tests_eq_composite import composite, data, run_dev  # noqa: E402

CUT = pd.Timestamp("2005-12-31")
PROBE_FROM = pd.Timestamp("1975-01-31")  # from here all 21 signals exist in both sources
HIGH_RF = 0.006                          # a month; about 7.4% a year
TOP3, BOTTOM3 = ("08", "09", "10"), ("01", "02", "03")
DECILES = tuple(f"{i:02d}" for i in range(1, 11))


def _old(frame):
    if len(frame) and frame.index.max() > CUT:
        raise AssertionError(f"data after {CUT.date()} in a pre-2006 check")
    return frame


def _corr(a: pd.Series, b: pd.Series) -> float:
    both = pd.concat([a, b], axis=1, sort=True).dropna()
    return float(np.corrcoef(both.iloc[:, 0], both.iloc[:, 1])[0, 1])


def lead_lag(a: pd.Series, b: pd.Series) -> dict:
    """Correlation of a_t with b_{t+k}: the largest must be at k = 0 if both stamp month t."""
    both = pd.concat([a, b], axis=1, sort=True).dropna()
    x, y = both.iloc[:, 0], both.iloc[:, 1]
    return {f"k={k:+d}": _corr(x, y.shift(-k)) for k in (-1, 0, 1)} | {"months": len(both)}


def load() -> dict:
    ports = _old(data.jkp_ports(CUT))
    osap = _old(data.osap_ports(CUT, ports=DECILES))
    ls = lf.load_osap_ls()
    ls.index = pd.DatetimeIndex(ls.index).as_unit("ns")
    ls = _old(ls[ls.index <= CUT])
    lt = lf.french_us_factors("monthly", "lt_rev")["lt_rev"]
    lt.index = pd.DatetimeIndex(lt.index).as_unit("ns")
    return {"ports": ports, "jkp_market": _old(data.jkp_market(CUT)),
            "jkp_factors": _old(data.jkp_us_factors(CUT)), "ff3": _old(data.french_ff3(CUT)),
            "six": _old(data.french_six(CUT)), "lt_rev": _old(lt[lt.index <= CUT]),
            "osap": osap, "osap_ls": ls}


# ------------------------------------------------------------------------------- JKP
def jkp_signs(d: dict) -> dict:
    """Is the factor ``ret`` already signed? factor against direction x (tercile 3 - tercile 1)."""
    out = {}
    for name, sign in composite.JKP_SIGNS.items():
        raw = d["ports"][f"{name}|3"] - d["ports"][f"{name}|1"]
        factor = d["jkp_factors"][name]
        both = pd.concat([factor, raw], axis=1, sort=True).dropna()
        out[name] = {
            "sign_in_table": sign, "months": len(both),
            "max_abs_factor_minus_signed": float((both.iloc[:, 0] - sign * both.iloc[:, 1])
                                                 .abs().max()),
            "max_abs_factor_minus_unsigned": float((both.iloc[:, 0] - both.iloc[:, 1])
                                                   .abs().max()),
        }
    return out


def jkp_tercile_order(d: dict) -> dict:
    """Tercile 3 holds the HIGH values: tercile 3 - 1 against known French factors."""
    six = d["six"]
    known = {"ret_12_1": ("mom", 1, six["mom"]), "be_me": ("hml", 1, six["hml"]),
             "ope_be": ("rmw", 1, six["rmw"]), "at_gr1": ("cma", -1, six["cma"]),
             "ret_60_12": ("lt_rev", -1, d["lt_rev"]), "beta_60m": ("mkt_rf", 1, six["mkt_rf"]),
             "ivol_capm_252d": ("mkt_rf", 1, six["mkt_rf"])}
    out = {}
    for name, (factor, expected, series) in known.items():
        rho = _corr(d["ports"][f"{name}|3"] - d["ports"][f"{name}|1"], series)
        out[name] = {"factor": factor, "expected_sign": expected, "correlation": rho,
                     "ok": bool(np.sign(rho) == expected)}
    return out


# ------------------------------------------------------------------------------- OSAP
def osap_order(d: dict) -> dict:
    """Is decile 10 the paper's long side? Against the signed original-paper long-short series."""
    path = common.dataset_dir("osap") / "clean" / "ports_decilesvw.parquet"
    lag = pd.read_parquet(path, columns=["signalname", "port", "date", "signallag"],
                          filters=[("signalname", "in", list(composite.OSAP_SIGNALS)),
                                   ("port", "in", ["01", "10"]), ("date", "<=", CUT)])
    # median: a few characteristics hold infinite values in single months
    middle = lag.groupby(["signalname", "port"], observed=True)["signallag"].median()
    doc = lf.osap_signaldoc().set_index("Acronym")
    out = {}
    for name in composite.OSAP_SIGNALS:
        cols = d["osap"]
        ten_one = cols[f"{name}|10"] - cols[f"{name}|01"]
        three = (cols[[f"{name}|{p}" for p in TOP3]].mean(axis=1, skipna=False)
                 - cols[[f"{name}|{p}" for p in BOTTOM3]].mean(axis=1, skipna=False))
        original = d["osap_ls"][name]
        out[name] = {
            "months": int(pd.concat([ten_one, original], axis=1, sort=True).dropna().shape[0]),
            "corr_10_minus_01_with_original_ls": _corr(ten_one, original),
            "corr_top3_minus_bottom3_with_original_ls": _corr(three, original),
            "mean_10_minus_01_ann_pre2006": float(ten_one.mean() * 12),
            "sign_in_signaldoc": float(doc.loc[name, "Sign"]),
            "median_signal_port01": float(middle[(name, "01")]),
            "median_signal_port10": float(middle[(name, "10")]),
        }
    return out


def cross_source_groups(d: dict) -> dict:
    """Group by group, OSAP top3 - bottom3 against the signed JKP factors (same long side?)."""
    out = {}
    for name in composite.GROUPS:
        osap = pd.concat([d["osap"][[f"{s}|{p}" for p in TOP3]].mean(axis=1, skipna=False)
                          - d["osap"][[f"{s}|{p}" for p in BOTTOM3]].mean(axis=1, skipna=False)
                          for s in composite.signals_of(name, "osap")], axis=1,
                         sort=True).mean(axis=1)
        jkp = d["jkp_factors"][composite.signals_of(name, "jkp")].mean(axis=1)
        out[name] = _corr(osap, jkp)
    return out


# ------------------------------------------------------------------------------- basis, dates
def basis(d: dict) -> dict:
    """Total or excess? In months with a high T-bill rate the two differ by about 0.6 to 1.4%."""
    mkt_rf, rf = d["ff3"]["mkt_rf"], d["ff3"]["rf"]
    osap = d["osap"].mean(axis=1)   # equal mean of all deciles of all 21 signals
    jkp = d["ports"].mean(axis=1)   # equal mean of all terciles of all 21 characteristics
    series = {"osap_all_deciles": osap, "jkp_all_terciles": jkp,
              "jkp_capped_market": d["jkp_market"]}
    high = rf.index[rf >= HIGH_RF]
    out = {"high_rf_threshold_a_month": HIGH_RF}
    for label, s in series.items():
        both = pd.concat([s, mkt_rf, rf], axis=1, sort=True).dropna()
        both.columns = ["s", "mkt_rf", "rf"]
        hi = both.loc[both.index.intersection(high)]
        out[label] = {
            "high_rf_months": len(hi), "mean_rf_in_them": float(hi["rf"].mean()),
            "mean_minus_mkt_rf": float((hi["s"] - hi["mkt_rf"]).mean()),
            "mean_minus_mkt_rf_plus_rf": float((hi["s"] - hi["mkt_rf"] - hi["rf"]).mean()),
        }
    gap = pd.concat([osap - jkp, rf], axis=1, sort=True).dropna()
    slope, intercept = np.polyfit(gap.iloc[:, 1], gap.iloc[:, 0], 1)
    out["osap_minus_jkp_on_rf"] = {"slope": float(slope), "intercept_a_month": float(intercept),
                                   "months": len(gap)}
    return out


def dates(d: dict) -> dict:
    mkt = d["ff3"]["mkt_rf"]
    momentum = d["osap"]["Mom12m|10"] - d["osap"]["Mom12m|01"]
    return {
        "first_month": {k: str(v.index.min().date()) for k, v in d.items()},
        "last_month": {k: str(v.index.max().date()) for k, v in d.items()},
        "jkp_terciles_vs_french_market": lead_lag(d["ports"].mean(axis=1), mkt),
        "osap_deciles_vs_french_market": lead_lag(d["osap"].mean(axis=1), mkt),
        "jkp_market_vs_french_market": lead_lag(d["jkp_market"], mkt),
        "jkp_momentum_factor_vs_french_mom": lead_lag(d["jkp_factors"]["ret_12_1"],
                                                      d["six"]["mom"]),
        "osap_momentum_10_1_vs_french_mom": lead_lag(momentum, d["six"]["mom"]),
    }


# ------------------------------------------------------------------- probe on old data, counts
class _Old:
    """Just enough of a panel for ``run_dev.lookahead_probe``; no engine can run it."""

    def __init__(self, prices, extra):
        self.prices, self.extra = prices, extra
        self.eval_start, self.eval_end = PROBE_FROM, CUT

    def with_prices(self, prices, extra=None):
        return _Old(prices, self.extra if extra is None else extra)


def probe_old_data() -> dict:
    fetched = data.fetch_main(None, CUT)
    _old(fetched["prices"])
    pre = prereg.load(run_dev.CANDIDATE)
    return run_dev.lookahead_probe(_Old(fetched["prices"], fetched["extra"]),
                                   validate.grid_cells(pre.grid))


def counts() -> dict:
    """Availability from 2006 on: names and dates only, no return column is read."""
    names = list(composite.JKP_SIGNS)

    def table(dataset, name, columns, filters):
        path = common.dataset_dir(dataset) / "clean" / f"{name}.parquet"
        return pd.read_parquet(path, columns=columns, filters=filters)

    ports = table("jkp", "portfolios__usa_all_factors_monthly_vw_cap", ["name", "pf", "date"],
                  [("name", "in", names), ("pf", "in", [1, 3])])
    ports = ports[ports["date"].between("2006-01-01", "2018-12-31")]
    ports["leg"] = [3 if composite.JKP_SIGNS[n] > 0 else 1 for n in ports["name"]]
    jkp = ports[ports["pf"] == ports["leg"]].groupby("date").size()
    osap = table("osap", "ports_decilesvw", ["signalname", "port", "date"],
                 [("signalname", "in", list(composite.OSAP_SIGNALS)),
                  ("port", "in", list(TOP3))])
    osap = osap[osap["date"].between("2006-01-01", "2018-12-31")]
    full = osap.groupby(["date", "signalname"], observed=True).size() == 3
    osap_n = full.groupby(level="date").sum()
    countries = table("jkp", "all_countries_all_factors_monthly_vw_cap",
                      ["location", "name", "date"],
                      [("location", "in", list(data.COUNTRIES)), ("name", "in", names)])
    countries = countries[countries["date"].between("2006-01-01", "2025-12-31")]
    per = countries.groupby(["date", "location"], observed=True).size()
    return {
        "us_2006_2018_months": [int(len(jkp)), int(len(osap_n))],
        "us_jkp_signals_per_month_min_max": [int(jkp.min()), int(jkp.max())],
        "us_osap_signals_per_month_min_max": [int(osap_n.min()), int(osap_n.max())],
        "countries_2006_2025_months": int(countries["date"].nunique()),
        "countries_per_month_min_max": [int(per.groupby(level="date").size().min()),
                                        int(per.groupby(level="date").size().max())],
        "signals_per_country_month_min_max": [int(per.min()), int(per.max())],
        "signals_by_country_min": {c: int(per.xs(c, level="location").min())
                                   for c in data.COUNTRIES},
    }


def main() -> None:
    d = load()
    out = {"cut": str(CUT.date()), "dates": dates(d), "jkp_sign_identity": jkp_signs(d),
           "jkp_tercile_order": jkp_tercile_order(d), "osap_decile_order": osap_order(d),
           "osap_vs_jkp_long_side_by_group": cross_source_groups(d), "return_basis": basis(d),
           "lookahead_probe_1975_2005": probe_old_data(), "availability_counts": counts()}
    folder = data.results_dir()
    folder.mkdir(parents=True, exist_ok=True)
    run_dev.write_json(folder / "checks_pre2006.json", out)
    flat = {k: v for k, v in out.items() if k != "dates"}
    flat |= {f"dates: {k}": v for k, v in out["dates"].items()}
    for name, block in flat.items():
        print(f"== {name}")
        if isinstance(block, dict) and block and all(isinstance(v, dict) for v in block.values()):
            print(pd.DataFrame(block).T.to_string())
        else:
            print(block)


if __name__ == "__main__":
    main()
