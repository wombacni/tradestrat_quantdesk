"""Checks before a one-time read: none of them reads a price."""

from __future__ import annotations

from types import SimpleNamespace

from bench import engine, prereg

from . import data, report, rule


def expected_params(grid: dict, pick: str, stage: str) -> list[dict]:
    """The registry params of every row of the stage, from a made-up panel."""
    from . import synthetic
    books = report.Books(synthetic.panel(), grid)
    return [r["params"] for r in report.rows_of(books, 2e-4, pick, stage)]


def rows_pass(kind: str, grid: dict, panel_grid: dict, pick: str) -> int:
    """Runs the bench's own row check for a panel of ``kind`` on every row to come."""
    fake = SimpleNamespace(kind=kind, grid=panel_grid, candidate=data.ID,
                           assert_unchanged=lambda: None)
    params = expected_params(grid, pick, kind)
    for p in params:
        engine.check_run(fake, engine.RunInfo("reader", data.ID, "x", kind, p), True)
    return len(params)


def preflight(args, kind: str, output: str, files: list) -> tuple[dict, str]:
    """(code state, picked part)."""
    pre, _ = prereg.require_frozen(data.ID)
    if args.hash != pre.sha256:
        raise SystemExit(f"--hash is not the frozen pre-registration ({pre.sha256[:12]}...): "
                         "nothing read")
    if not args.reader.strip() or "developer" in args.reader.lower():
        raise SystemExit("--reader must name someone who did not develop the test: nothing read")
    folder = report.results_dir()
    if not (folder / "result.json").exists():
        raise SystemExit("no development result.json: nothing read")
    if (folder / output).exists():
        raise SystemExit(f"{output} exists: the {kind} data is read once; nothing read")
    missing = [str(f) for f in files if not f.exists()]
    if missing:
        raise SystemExit(f"data files are missing, nothing read: {missing}")
    pick = report.read_pick(pre.sha256)
    state = report.code_state()
    if state["uncommitted"]:
        raise SystemExit(f"uncommitted code: {state['uncommitted']}; nothing read")
    if pick not in rule.FORMS:
        raise SystemExit("unknown part: nothing read")
    grid = dict(pre.grid) if kind == "locked" else dict(pre.replication[0].grid)
    state["rows_checked"] = rows_pass(kind, dict(pre.grid), grid, pick)
    return state, pick
