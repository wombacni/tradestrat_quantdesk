"""Look-ahead probes on the real bars of a panel, and the checks before a one-time read."""

from __future__ import annotations

import pandas as pd
from bench import prereg

from . import data, probe, report


def run_probes(panel, cube, days, funds: bool = False) -> dict:
    end = panel.eval_end
    cal = data.closes_of(panel.extra["calendar"])
    member = panel.extra["member"]

    def load(day, first):
        names = [n for n in member.columns if member.loc[day, n]]
        return {n: data.name_inputs(n, max(first, pd.Timestamp(data.FIRST)), min(day, end))
                for n in names}

    chosen = report.probe_days(cube, days)
    if funds:
        books = {"funds": (len(data.FUNDS), "long")}
    else:
        books = {"slots_5": (5, "long"), "slots_20_long_short": (20, "both")}
    return {label: probe.probe(load, member, cal, chosen, slots, side)
            for label, (slots, side) in books.items()}


def preflight(args, kind: str, output: str, check_only: bool) -> dict:
    """None of these reads a price."""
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
    from quantdesk import minute_store
    if not minute_store.available():
        raise SystemExit("the minute data is missing: nothing read")
    state = report.code_state()
    if state["uncommitted"]:
        note = f"uncommitted code: {state['uncommitted']}"
        if not check_only:
            raise SystemExit(f"{note}: commit before the read; nothing read")
        print(f"note: {note} (the real run refuses)")
    return state
