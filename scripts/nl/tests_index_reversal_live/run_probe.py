"""Before any performance number: data checks and look-ahead probes. Compares weights only; no
return, Sharpe or profit of the rule is computed and no registry row is written.

Real data: the development panel (guard.dev_panel) with both US forms, all 8 cells.
Made-up data: the DAX signals, with short sessions whose bars run on after 14:00.
Writes results/index_reversal_live/probe.json.

    QUANTDESK_STORE=... python run_probe.py
"""

from __future__ import annotations

import sys

import _paths  # noqa: F401
import analysis
import checks
import data
import numpy as np
import rule
import synthetic
from bench import guard, shares


def traded_check(panel) -> dict:
    """Do close_raw with the ETF dividends and splits give the store's adjusted returns (SPY and
    QQQ)? A check of the whole-share inputs, on the evaluation window."""
    close, dividends, splits = data.fetch_traded(panel.eval_end, panel.prices.index)
    total = shares.total_return_prices(close.to_numpy(float), dividends.to_numpy(float),
                                       np.where(splits.to_numpy(float) == 0, 1.0,
                                                splits.to_numpy(float)))
    window = panel.prices.index >= panel.eval_start
    out = {}
    for j, symbol in enumerate(close.columns):
        a = total[1:, j] / total[:-1, j] - 1.0
        b = panel.prices[symbol].to_numpy()[1:] / panel.prices[symbol].to_numpy()[:-1] - 1.0
        gap = np.abs(a - b)[window[1:]]
        out[symbol] = {"max_abs_daily_return_gap": float(gap.max()),
                       "days_over_5bp": int((gap > 5e-4).sum()),
                       "ex_dividend_days": int((dividends[symbol][window] != 0).sum()),
                       "splits": int(((splits[symbol] != 0) & (splits[symbol] != 1))[window].sum())}
    return out


def main() -> bool:
    pre, _ = analysis.frozen()
    panel = guard.dev_panel(data.ID, data.fetch_us)
    out = {"candidate": data.ID, "code": analysis.code_hashes(),
           "data_checks": {**checks.us_checks(panel), "traded_prices": traded_check(panel)}}
    print("data checks done", flush=True)
    out["intraday_1540"] = analysis.probe_intraday(rule.signal_1540, panel, pre.grid)
    print("intraday probe:", analysis.all_ok(out["intraday_1540"]), flush=True)
    out["lookahead_lag1"] = analysis.probe_lag1(rule.signal_lag1, panel, pre.grid)
    print("lag-1 probe:", analysis.all_ok(out["lookahead_lag1"]), flush=True)
    out["intraday_1540_fredvix"] = analysis.probe_intraday(rule.signal_1540_fredvix, panel,
                                                           pre.grid)
    out["lookahead_lag1_fredvix"] = analysis.probe_lag1(rule.signal_lag1_fredvix, panel, pre.grid)
    print("FRED-VIX variant probes:", analysis.all_ok(out["intraday_1540_fredvix"],
                                                      out["lookahead_lag1_fredvix"]), flush=True)
    out["orders_per_year_1540"] = analysis.orders_per_year(rule.signal_1540, panel, pre.grid)
    out["orders_per_year_lag1"] = analysis.orders_per_year(rule.signal_lag1, panel, pre.grid)
    made_up = synthetic.dax_panel()
    out["dax_synthetic_1540"] = analysis.probe_intraday(rule.signal_dax_1540, made_up, pre.grid)
    out["dax_synthetic_lag1"] = analysis.probe_lag1(rule.signal_dax_lag1, made_up, pre.grid)
    groups = [out[k] for k in ("intraday_1540", "lookahead_lag1", "intraday_1540_fredvix",
                               "lookahead_lag1_fredvix", "dax_synthetic_1540",
                               "dax_synthetic_lag1")]
    out["ok"] = analysis.all_ok(*groups)
    analysis.write_json(analysis.results_dir() / "probe.json", out)
    print("all probes ok:", out["ok"], flush=True)
    return out["ok"]


if __name__ == "__main__":
    sys.exit(0 if main() else 1)
