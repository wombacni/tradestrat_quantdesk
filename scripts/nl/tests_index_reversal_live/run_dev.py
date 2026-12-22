"""Development period (2016-01-04 to 2021-12-31): both forms, all cells and the grid average,
the statistics of PROTOCOL section 4 and the whole-share run. Writes dev.json and dev_daily.csv
under results/index_reversal_live/ and the registry rows (through the bench).

Refuses to start unless probe.json is ok and was written by this code.

    QUANTDESK_STORE=... python run_dev.py
"""

from __future__ import annotations

import json

import _paths  # noqa: F401
import analysis
import data
import numpy as np
import rule
from bench import engine, guard, registry, stats
from bench import shares as whole

CAPITAL = 100_000.0


def require_probe() -> None:
    path = analysis.results_dir() / "probe.json"
    if not path.exists():
        raise SystemExit("no probe.json: run run_probe.py first (no probe, no performance)")
    record = json.loads(path.read_text())
    if not record["ok"]:
        raise SystemExit("probe.json is not ok: no performance may be computed")
    analysis.require_same_code(record, "probe.json")


def share_run(panel, grid: dict, costs) -> dict:
    """Whole shares on 100,000 USD on the average target book of all cells (15:40 form)."""
    cells = analysis.cells_of(grid)
    book = rule.average_book([rule.states_1540(panel, **c) for c in cells])
    close, dividends, splits = data.fetch_traded(panel.eval_end, panel.prices.index)
    info = analysis.info("dev", "shares", "whole shares, average book of the 8 cells",
                         book="average of the grid")
    r = whole.run_shares(close, book, costs, rf=panel.rf, cash="tbill", capital=CAPITAL, lag=0,
                         dividends=dividends, splits=splits, panel=panel, info=info)
    return {"capital": CAPITAL, "sharpe": analysis.sharpe_ci(r.daily["excess"]),
            "return_ann_net": float(np.prod(1.0 + r.daily["net"]) ** (252 / len(r.daily)) - 1.0),
            "final_nav": float(r.nav.iloc[-1]), "comparison_with_fractions": r.comparison}


def deflated(headline, cell_sharpes: list[float]) -> dict:
    """On the candidate's own registered trials (as tier.from_results counts them), on all
    trials of the programme so far (PROTOCOL section 4) and on the grid's cells alone."""
    own_n, own = registry.own_trials(data.ID), registry.own_trial_sharpes(data.ID)
    return {
        "own_trials": analysis.safe(stats.dsr, headline, trial_sharpes=own, n_trials=own_n),
        "all_programme_trials": analysis.safe(stats.dsr, headline,
                                              trial_sharpes=registry.trial_sharpes(),
                                              n_trials=registry.count_trials()),
        "grid_cells_only": analysis.safe(stats.dsr, headline, trial_sharpes=cell_sharpes),
    }


def main() -> None:
    pre, frozen = analysis.frozen()
    require_probe()
    panel = guard.dev_panel(data.ID, data.fetch_us)
    costs = engine.Costs(**pre.costs)
    same, nxt = analysis.runs(panel, pre.grid, costs, "dev", rule.signal_1540, rule.signal_lag1,
                              missing="error")
    shares_result = share_run(panel, pre.grid, costs)
    robust = analysis.fred_variant(panel, rule.signal_1540_fredvix, pre.grid, costs,
                                   "robustness", "1540_fredvix", lag=0, missing="error",
                                   execution="intraday_1540")

    days = same.average.daily.index
    rf = same.average.daily["rf"]
    totals = analysis.benchmark_returns(panel.prices)
    benches = analysis.excess_of(totals, rf)
    out_dir = analysis.results_dir()
    table = analysis.daily_table({"1540": same.average.daily, "lag1": nxt.average.daily,
                                  "1540_fredvix": robust.average.daily}, totals, rf)
    table.to_csv(out_dir / "dev_daily.csv", float_format="%.12g")

    a, b = same.average.daily["excess"], nxt.average.daily["excess"]
    form_1540, form_lag1 = analysis.form(same, benches), analysis.form(nxt, benches)
    paired = analysis.safe(stats.bootstrap_sharpe_diff, a, b, n_boot=2000, seed=0)
    head = form_1540["average"]
    out = {
        "candidate": data.ID, "code": analysis.code_hashes(),
        "prereg_sha256": pre.sha256, "frozen_commit": frozen["commit"],
        "period": [str(days[0].date()), str(days[-1].date())], "n_days": len(days),
        "vix_source": data.VIX_SOURCE,
        "blend_days_with_fewer_instruments": analysis.blend_partial_days(panel.prices, days),
        "grid": pre.grid, "headline": "grid_average, 15:40 form",
        "form_1540": form_1540, "form_lag1": form_lag1,
        "benchmarks": {name: {"sharpe": analysis.sharpe_ci(x),
                              "return_ann": float(np.prod(1.0 + totals[name].reindex(days))
                                                  ** (252 / len(days)) - 1.0),
                              "drawdown": analysis.safe(stats.drawdown, totals[name].reindex(days)),
                              "year_table": analysis.safe(stats.year_table, x, rf)}
                       for name, x in benches.items()},
        "paired_1540_minus_lag1": paired,
        "criterion_3_alpha_t": analysis.lower_alpha_t(head),
        "daily_correlation_1540_lag1": float(np.corrcoef(a, b)[0, 1]),
        "deflated_sharpe": deflated(
            a, [c["sharpe"].get("sharpe") for c in form_1540["cells"].values()]),
        "whole_shares": shares_result,
        "robustness_fred_vix": analysis.variant_block(robust, same, benches),
        "falsifiers_development_part": {  # alpha against SPY decides (C6.5)
            "alpha_vs_SPY_positive": head["alpha"]["SPY"]["cost_1x"].get("alpha_ann", 0) > 0,
            "sharpe_above_lag1": head["sharpe"].get("sharpe", float("-inf"))
            > form_lag1["average"]["sharpe"].get("sharpe", float("inf")),
            "alpha_vs_SPY_positive_at_2x_cost":
                head["alpha"]["SPY"]["cost_2x"].get("alpha_ann", 0) > 0,
        },
        "blend_beside_does_not_decide": {
            "alpha_vs_blend_positive":
                head["alpha"]["blend"]["cost_1x"].get("alpha_ann", 0) > 0,
            "alpha_vs_blend_positive_at_2x_cost":
                head["alpha"]["blend"]["cost_2x"].get("alpha_ann", 0) > 0,
        },
    }
    analysis.write_json(out_dir / "dev.json", out)
    for name, f in (("15:40", form_1540), ("lag 1", form_lag1)):
        s = f["average"]["sharpe"]
        print(f"{name}: grid average Sharpe {s.get('sharpe'):.2f} "
              f"[{s.get('lo'):.2f}, {s.get('hi'):.2f}]")
    print("written:", out_dir / "dev.json")


if __name__ == "__main__":
    main()
