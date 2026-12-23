"""Checks before a one-time read: none of them reads a price."""

from __future__ import annotations

from bench import prereg

from quantdesk import minute_store

from . import data, report


def preflight(args, kind: str, output: str, market, check_only: bool) -> dict:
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
    if not minute_store.available(data.store_dir()):
        raise SystemExit("the minute store is not here: nothing read")
    grid = pre.grid if kind == "locked" else pre.replication[0].grid
    if dict(grid) != market.grid:
        raise SystemExit(f"the code's grid {market.grid} is not the frozen one {grid}")
    report.refuse_bad_rows(report.infos(report.expected_rows(market), kind, args.reader), kind,
                           dict(grid))
    state = report.code_state()
    if state["uncommitted"]:
        note = f"uncommitted code: {state['uncommitted']}"
        if not check_only:
            raise SystemExit(f"{note}: commit before the read; nothing read")
        print(f"note: {note} (the real run refuses)")
    return state
