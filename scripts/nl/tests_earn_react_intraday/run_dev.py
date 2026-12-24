"""Development run of earn_react_intraday, May 2018 to 2022-12-30.

    export QUANTDESK_STORE=<main checkout>/data/store
    <python> scripts/nl/tests_earn_react_intraday/run_dev.py

Order: frozen check, code committed, data (development only), look-ahead probe (stop if it
fails), then the readings and the registry rows.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
for _p in (ROOT / "scripts" / "nl" / "data", ROOT / "scripts" / "nl", ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from bench import guard, prereg, registry  # noqa: E402

from tests_earn_react_intraday import data, report  # noqa: E402


def main() -> None:
    pre, frozen = prereg.require_frozen(data.ID)
    folder = report.results_dir()
    if (folder / "result.json").exists():
        raise SystemExit("result.json exists: nothing run")
    state = report.code_state()
    if state["uncommitted"]:
        raise SystemExit(f"uncommitted code, nothing run: {state['uncommitted']}")
    panel = guard.dev_panel(data.ID, data.fetch)
    out, saved = report.evaluate(panel, "dev")
    private = report.private_dir()
    private.mkdir(parents=True, exist_ok=True)
    for key, frame in saved.items():
        frame.to_parquet(private / f"dev_{key}.parquet")
    frame = registry.read()
    report.write_json(folder / "result.json", {
        "id": data.ID, "stage": "development", "prereg_sha256": pre.sha256,
        "frozen_commit": frozen["commit"], "code": state, **out,
        "registry_rows": int((frame["candidate"] == data.ID).sum())})
    print(report.summary("development", out))
    print("counts:", report.rounded(out["counts"], 3))
    print("falsifiers:", out["falsifiers"])


if __name__ == "__main__":
    main()
