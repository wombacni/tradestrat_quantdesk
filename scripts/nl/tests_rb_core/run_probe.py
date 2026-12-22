"""The bench's look-ahead probe on the real development panel: the six cells of the rule and the
six without gold. No performance is computed.

    QUANTDESK_STORE=<main checkout>/data/store <python> scripts/nl/tests_rb_core/run_probe.py
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from bench import guard, prereg, probes, validate  # noqa: E402

from tests_rb_core import load, rule, stages  # noqa: E402
from tests_rb_core.run_dev import write_json  # noqa: E402


def probe_all(panel, universe: rule.Universe, first_fill, grid: dict) -> list[dict]:
    out = []
    for book, asset_sets in stages.GRID_BOOKS.items():
        signal = rule.risk_signal(universe, first_fill, asset_sets)
        for cell in validate.grid_cells(grid):
            result = probes.lookahead(signal, panel, cell)
            out.append({"book": book, **cell, "ok": result.ok, "passed": result.passed,
                        "reacts": result.reacts, "message": result.message(),
                        "cuts": result.cuts, "reacts_to": result.reacts_to,
                        "warnings": result.warnings, "errors": result.errors})
    return out


def main() -> None:
    pre, _ = prereg.require_frozen(stages.CANDIDATE)
    panel = guard.dev_panel(stages.CANDIDATE, load.fetch_etf)
    out = probe_all(panel, rule.ETF, pre.dev_start, pre.grid)
    write_json(stages.results_dir() / "probe.json", {
        "panel": {"dataset": panel.dataset, "kind": panel.kind,
                  "first": str(panel.prices.index[0].date()),
                  "last": str(panel.prices.index[-1].date())},
        "cells": out})
    for one in out:
        print(one["book"], one["assets"], one["vol"], "ok" if one["ok"] else "NOT OK",
              one["message"], f"warnings={one['warnings']}")


if __name__ == "__main__":
    main()
