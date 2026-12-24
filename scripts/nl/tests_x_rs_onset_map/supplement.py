"""Two readings the plan names (sections 5 and 8) that ``run_map.py`` does not write: block A
against block B at L = 126 (does the second line add anything), and how many placebo runs have a
"holds". Also the number of tests that pass the search half on the placebo p-values, by sign.

    export QUANTDESK_STORE=<main checkout>/data/store
    <python> scripts/nl/tests_x_rs_onset_map/supplement.py        # after run_map.py --stage run

No new cell and no test: differences of cells already counted, on the frozen development panel.
Writes ``supplement.json`` beside ``result.json``.
"""

from __future__ import annotations

import json

import numpy as np
import pandas as pd
import run_map

from tests_x_rs_onset_map import build, core, stats


def both_lines(study: build.Study) -> list[dict]:
    """Monthly mean e2 (h = 126) of the joint onset minus that of one line alone."""
    by = {c.name: c for c in study.cells}
    h, rows = core.CONFIG["contrast_horizon"], []
    for sample in ("all", "late"):
        ok = study.periods.ok(sample, h)
        for kind in core.CONFIG["types"]:
            for leg in ("M", "S"):
                series = []
                for name in (f"A_{kind}_126", f"B_{kind}_{leg}"):
                    c = by[name]
                    use = ok[c.t]
                    value = study.o.e2[h][c.t, c.i][use]
                    series.append(pd.Series(*reversed(stats.month_means(
                        value, study.f.month[c.t[use]]))))
                gap = (series[0] - series[1]).dropna().sort_index().to_numpy()
                got = stats.estimate(gap, stats.block_length(h))
                rows.append({"sample": sample, "type": kind, "one_line": leg,
                             **{k: got[k] for k in ("mean", "low", "high", "months")}})
    return rows


def main() -> None:
    folder, private = run_map.results_dir(), run_map.private_dir()
    data, _ = run_map.real_data(guarded=True)
    study = build.Study(data, horizons=[63, 126, 252], beside=False)
    tests = pd.read_csv(folder / "tests.csv").assign(verdict="noise")
    placebo = pd.read_csv(private / "placebo_tests.csv")
    passes = {}
    judged, holds = run_map.by_placebo(tests, placebo)
    for family, own in judged.groupby("family"):
        good = own["passes_search"].to_numpy(dtype=bool)
        up = own["mean_search"].to_numpy() > 0
        same = np.sign(own["mean_search"]) == np.sign(own["mean_held"])
        passes[str(family)] = {"positive": int((good & up).sum()),
                               "negative": int((good & ~up).sum()),
                               "positive_same_sign_held": int((good & up & same).sum()),
                               "negative_same_sign_held": int((good & ~up & same).sum())}
    out = {"both_lines_minus_one": both_lines(study),
           "passes_search_placebo": passes, "real_holds": int((judged["verdict"] == "holds").sum()),
           "placebo_runs": len(holds), "placebo_runs_with_a_holds": float((holds > 0).mean()),
           "placebo_holds_quantiles": {str(q): float(np.quantile(holds, q))
                                       for q in (0.5, 0.95, 0.99, 1.0)}}
    (folder / "supplement.json").write_text(json.dumps(run_map.plain(out), indent=1) + "\n")
    print(json.dumps(run_map.plain(out), indent=1))


if __name__ == "__main__":
    main()
