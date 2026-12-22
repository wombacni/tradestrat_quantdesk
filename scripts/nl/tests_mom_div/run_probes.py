"""The look-ahead probe of the bench on the development panel: two cells and both comparison
books. Weights only; no performance is computed and no registry row is written.

    QUANTDESK_STORE=<store> <python> scripts/nl/tests_mom_div/run_probes.py
"""

from __future__ import annotations

import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
for _p in (str(ROOT / "scripts" / "nl" / "data"), str(ROOT / "scripts" / "nl"), str(ROOT),
           str(HERE)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import books  # noqa: E402
import evaluate  # noqa: E402
import mom_signal  # noqa: E402
import stockpanel  # noqa: E402
from bench import guard, probes  # noqa: E402

CASES = [
    ("cell raw n=30", mom_signal.mom_weights, {"signal": "raw", "n": 30}),
    ("cell raw_plus_residual n=50", mom_signal.mom_weights,
     {"signal": "raw_plus_residual", "n": 50}),
    ("equal-weight benchmark", books.ew_weights, {}),
    ("five-name book", books.five_name_weights, {}),
]


def main() -> None:
    panel = guard.dev_panel(evaluate.CANDIDATE, stockpanel.fetch)
    out = {}
    for label, signal, params in CASES:
        started = time.time()
        result = probes.lookahead(signal, panel, params)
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
    folder = evaluate.results_root()
    folder.mkdir(parents=True, exist_ok=True)
    evaluate.write_stats(folder, {"lookahead_probes": out})
    (folder / "stats.json").rename(folder / "probes.json")


if __name__ == "__main__":
    main()
