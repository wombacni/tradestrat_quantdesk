"""The one read of the locked period of earn_react_intraday, 2023-01-03 to 2026-10-02. Run by
someone who did not develop the test; ``--check`` reads nothing.

    <python> scripts/nl/tests_earn_react_intraday/run_locked.py --reader NAME --hash SHA [--check]

No replication set exists (pre-registration).
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
for _p in (ROOT / "scripts" / "nl" / "data", ROOT / "scripts" / "nl", ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from bench import guard, prereg  # noqa: E402

from tests_earn_react_intraday import data, report  # noqa: E402


def preflight(args) -> dict:
    """Reads no price."""
    pre, _ = prereg.require_frozen(data.ID)
    if args.hash != pre.sha256:
        raise SystemExit(f"--hash is not the frozen pre-registration ({pre.sha256[:12]}...): "
                         "nothing read")
    if not args.reader.strip() or "developer" in args.reader.lower():
        raise SystemExit("--reader must name someone who did not develop the test: nothing read")
    folder = report.results_dir()
    if not (folder / "result.json").exists():
        raise SystemExit("no development result.json: nothing read")
    if (folder / "result_locked.json").exists():
        raise SystemExit("result_locked.json exists: the locked data is read once; nothing read")
    from quantdesk import minute_store
    if not minute_store.available() or not data.raw_dir().is_dir():
        raise SystemExit("the minute data is missing: nothing read")
    state = report.code_state()
    if state["uncommitted"]:
        note = f"uncommitted code: {state['uncommitted']}"
        if not args.check:
            raise SystemExit(f"{note}: commit before the read; nothing read")
        print(f"note: {note} (the real run refuses)")
    return state


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--reader", required=True)
    parser.add_argument("--hash", required=True)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)
    state = preflight(args)
    if args.check:
        print(f"preflight ok (commit {state['commit'][:12]}); --check: nothing was read")
        return
    pre, _ = prereg.require_frozen(data.ID)
    panel = guard.locked_panel(data.ID, args.hash, data.fetch, args.reader)
    out, saved = report.evaluate(panel, "locked", team=args.reader)
    private = report.private_dir()
    private.mkdir(parents=True, exist_ok=True)
    for key, frame in saved.items():
        frame.to_parquet(private / f"locked_{key}.parquet")
    report.write_json(report.results_dir() / "result_locked.json", {
        "id": data.ID, "stage": "locked", "reader": args.reader, "prereg_sha256": pre.sha256,
        "code": state, **out})
    print(report.summary("locked", out))
    print("counts:", report.rounded(out["counts"], 3))
    print("falsifiers:", out["falsifiers"])


if __name__ == "__main__":
    main()
