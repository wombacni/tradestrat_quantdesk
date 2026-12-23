"""The replication set ``osap_residual_momentum_1930_2025`` of ndx_leaders, for the one read.

The published cousin of the score, not the score: the value-weighted top decile of OSAP's
``ResidualMomentum`` (Blitz, Huij, Martens: residuals of a 36-month three-factor regression,
months t-12 to t-2, divided by their standard deviation) minus the market (Mkt-RF plus RF), less
1% a year, monthly, June 1930 to December 2025. Beside it: the same decile minus the top decile
of ``Mom12m``, and the volatility of both. The portfolios are bought at the close their sort is
dated (lag 0); the sort skips the latest month, so the set counts under amendment A5. Gross of
trading costs except the stated 1% a year. The years to 2009 are the paper's own sample.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from bench import engine, series, stats

from . import data, report

OSAP = data.OSAP
SET = "osap_residual_momentum_1930_2025"
NOTE = ("OSAP ports_decilesvw, portfolio 10, monthly; market = French Mkt-RF plus RF; returns "
        "computed outside the engine")


def monthly_returns(panel) -> pd.DataFrame:
    """The three monthly return series on the evaluation window."""
    returns = panel.prices.pct_change(fill_method=None)
    return returns.loc[panel.eval_start : panel.eval_end]


def run(panel, one, *, team: str = "reader", names: dict | None = None) -> dict:
    """``{"main", "beside"}`` as engine results (a real panel writes one registry row each) and
    the monthly returns they were made from. ``names``: the columns of a made-up panel."""
    returns = monthly_returns(panel)
    names = names or {"signal": OSAP["signal"], "beside": OSAP["beside"], "market": "Mkt"}
    signal, beside, market = names["signal"], names["beside"], names["market"]
    cost = pd.Series(float(OSAP["cost_a_year"]) / panel.ppy, index=returns.index)

    def info(hypothesis: str, params: dict):
        if panel.kind == "synthetic":
            return None
        return engine.RunInfo(team=team, candidate=report.CANDIDATE, hypothesis_id=hypothesis,
                              purpose="replication", params=params)

    main = series.run_series(
        panel, returns[signal] - returns[market], cost=cost, lag=one.lag, cash=one.cash,
        basis="excess", note=NOTE + "; top decile minus the market, less 1% a year",
        info=info("H1_published_cousin", {"book": f"{signal}_minus_market"}))
    other = series.run_series(
        panel, returns[signal] - returns[beside], lag=one.lag, cash=one.cash, basis="excess",
        note=NOTE + "; top decile minus the top decile of plain momentum, no cost",
        info=info("C3_plain", {"book": f"{signal}_minus_{beside}"}))
    return {"main": main, "beside": other, "returns": returns}


def _window(x: pd.Series, ppy: int) -> dict:
    t = stats.mean_t(x, ppy=ppy)
    return {"first": x.index[0], "last": x.index[-1], "months": len(x),
            "mean_a_year": t["mean_ann"], "t": t["t"],
            "volatility": float(x.std(ddof=1) * np.sqrt(ppy)),
            "largest_loss": stats.drawdown(x)["depth"]}


def statistics(out: dict, ppy: int = 12) -> dict:
    """Mean and Newey-West t of the two differences: whole set, the paper's sample, the years
    after it; volatility and largest loss of each leg."""
    main, beside = out["main"].daily["excess"], out["beside"].daily["excess"]
    cut = pd.Timestamp(OSAP["paper_sample_end"])
    numbers: dict = {"set": SET, "window": [main.index[0], main.index[-1]], "n": len(main),
                     "ppy": ppy, "errors": []}
    block = report.attempt

    def windows(x: pd.Series) -> dict:
        table = {"whole": _window(x, ppy)}
        if x.index[0] <= cut < x.index[-1]:
            table["paper_sample"] = _window(x.loc[:cut], ppy)
            table["after_the_paper"] = _window(x.loc[cut + pd.Timedelta(days=1):], ppy)
        return table
    block(numbers, "top_decile_minus_market_less_cost", lambda: windows(main))
    block(numbers, "minus_plain_momentum_top_decile", lambda: windows(beside))
    block(numbers, "criterion_6", lambda: {
        "t_whole": stats.mean_t(main, ppy=ppy)["t"],
        "t_after_the_paper": numbers["top_decile_minus_market_less_cost"]
        .get("after_the_paper", {}).get("t"),
        "note": "the published cousin of the score, at lag 0 (A5); 2010 to 2025 is what counts"})
    block(numbers, "legs", lambda: {
        name: {"mean_a_year": float(col.mean() * ppy),
               "volatility": float(col.std(ddof=1) * np.sqrt(ppy)),
               "largest_loss": stats.drawdown(col)["depth"]}
        for name, col in out["returns"].items()})
    return numbers


# ------------------------------------------------------- made-up data (tests and --check runs)
def made_up_osap(first: str = "1950-06-30", months: int = 720, seed: int = 0):
    """A synthetic panel with the shape of ``data.fetch_osap``: month ends, three columns, one
    row before the first return."""
    from bench.panel import synthetic_panel

    index = pd.date_range(first, periods=months, freq="ME")
    rng = np.random.default_rng(seed)
    market = rng.normal(0.008, 0.045, months)
    names = [f"SYN_{OSAP['signal']}", f"SYN_{OSAP['beside']}", "SYN_Mkt"]
    returns = pd.DataFrame({names[0]: market + rng.normal(0.002, 0.02, months),
                            names[1]: market + rng.normal(0.003, 0.03, months),
                            names[2]: market}, index=index)
    prices = data.osap_levels(returns)
    rf = pd.Series(0.003, index=prices.index)
    rf.iloc[0] = 0.0
    panel = synthetic_panel(prices, rf, eval_start=index[0], ppy=12)
    return panel, {"signal": names[0], "beside": names[1], "market": names[2]}
