"""The look-ahead probe of the bench on the development panel: four cells, among them both
windows, both bucket sizes, both weightings and both dollar volumes. Weights only: no performance
is computed and no registry row is written.

    QUANTDESK_STORE=<store> <python> scripts/nl/tests_loser_eom/run_probes.py
"""

from __future__ import annotations

import functools
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
for _p in (str(HERE), str(ROOT / "scripts" / "nl" / "data"), str(ROOT / "scripts" / "nl"),
           str(ROOT), str(ROOT / "scripts" / "nl" / "tests_mom_div")):
    if _p not in sys.path:
        sys.path.append(_p)

import loser_data  # noqa: E402
import loser_eval  # noqa: E402
import loser_rule  # noqa: E402
from bench import guard, probes  # noqa: E402

CASES = [
    ({"losers": "decile", "weight": "dollar_volume", "window": "w9_4"}, "traded"),
    ({"losers": "quintile", "weight": "equal", "window": "w8_3"}, "traded"),
    ({"losers": "quintile", "weight": "dollar_volume", "window": "w9_4"}, "traded"),
    ({"losers": "decile", "weight": "dollar_volume", "window": "w8_3"}, "adjusted"),
]


def run(panel) -> dict:
    out = {}
    for cell, volume in CASES:
        label = f"{loser_eval.cell_name(cell)} ({volume} volume)"
        signal = functools.partial(loser_rule.weights, volume=volume)
        started = time.time()
        result = probes.lookahead(signal, panel, cell)
        out[label] = {
            "ok": result.ok, "passed": result.passed, "reacts": result.reacts,
            "message": result.message(), "cuts": result.cuts, "reacts_to": result.reacts_to,
            "not_probed": result.not_probed, "warnings": result.warnings,
            "errors": result.errors, "differences": result.differences,
            "seconds": round(time.time() - started),
        }
        print(f"{label}: ok={result.ok} passed={result.passed} reacts={result.reacts} "
              f"({out[label]['seconds']} s)\n  {result.message()}\n  cuts {result.cuts}\n"
              f"  reacts to {result.reacts_to}\n  not probed {result.not_probed}\n"
              f"  errors {result.errors[:4]} ({len(result.errors)})\n"
              f"  warnings {result.warnings}", flush=True)
    return out


def main() -> None:
    panel = guard.dev_panel(loser_eval.CANDIDATE, loser_data.fetch)
    out = run(panel)
    loser_eval.write_stats(loser_eval.results_root(), {"lookahead_probes": out}, "probes.json")
    if not all(v["ok"] for v in out.values()):
        raise SystemExit("look-ahead probe not ok")


if __name__ == "__main__":
    main()
