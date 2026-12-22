"""The bench's look-ahead probe on the real development panel: every cell, the static and the
long-short versions. Signals only: no portfolio is simulated and nothing is registered.

    python scripts/nl/tests_xa_trend/probe_lookahead.py
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import tests_xa_trend  # noqa: E402, F401  (first: puts bench, loaders and this worktree on the path)

# isort: split
from bench import engine, guard, prereg, probes, validate  # noqa: E402

from tests_xa_trend import load, output, stages  # noqa: E402
from tests_xa_trend.settings import load_settings  # noqa: E402


def books(grid: dict) -> list[tuple[str, dict]]:
    """(version, parameters) of every signal the runners use."""
    cells = validate.grid_cells(dict(grid))
    static = [{"universe": u} for u in grid["universe"]]
    return ([("long", c) for c in cells] + [("static", c) for c in static]
            + [("long_short", c) for c in cells])


def main() -> dict:
    pre, _ = prereg.require_frozen(stages.CANDIDATE)
    settings = load_settings()
    stages.check_prereg(settings, pre)
    panel = guard.dev_panel(stages.CANDIDATE,
                            load.etf_fetch(settings.universes["broad31"].markets))
    report = {}
    for version, params in books(pre.grid):
        name = f"{version} {engine.combo_key(params)}"
        got = probes.lookahead(stages.etf_signal(settings, version), panel, params)
        report[name] = {"passed": got.passed, "reacts": got.reacts, "ok": got.ok,
                        "warnings": list(got.warnings), "errors": list(got.errors)}
        print(name, "ok" if got.ok else "NOT OK", *got.warnings, *got.errors, flush=True)
    folder = output.repo_folder()
    folder.mkdir(parents=True, exist_ok=True)
    output.write_json(folder / "lookahead.json", {
        "panel": {"first": str(panel.prices.index[0].date()),
                  "last": str(panel.prices.index[-1].date()),
                  "eval_start": str(panel.eval_start.date())},
        "books": report})
    return report


if __name__ == "__main__":
    main()
