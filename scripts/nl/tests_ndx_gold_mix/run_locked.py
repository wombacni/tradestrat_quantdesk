"""The one read of the locked period of ndx_gold_mix (2019-01-02 to 2026-12-18). FOR THE READER,
who did not develop the rule; the developer never runs it on real data.

    export QUANTDESK_STORE=<main checkout>/data/store
    <python> scripts/nl/tests_ndx_gold_mix/run_locked.py \\
        --reader "<name>" --hash <frozen sha256 of prereg/ndx_gold_mix.md> --check
    ... then the same without --check

``--check`` does everything that needs no read (hash, committed code, the loader and the probe on
the development window, a full run on made-up data) and reads nothing. Without it the locked
period is read ONCE: the guard logs the read before the data is loaded, so a failure counts too.
The weights k of comparison 2 are the development estimates in result.json, frozen. All rows
carry the registry purpose "locked", because the bench takes no other on a locked panel (the 1.3
family and the comparisons are "robustness rows" of the pre-registration: their note says so).
Numbers: results/ndx_gold_mix/locked.json; daily paths: data/store/nl_results/ndx_gold_mix/.
"""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
for _p in (ROOT / "scripts" / "nl" / "data", ROOT / "scripts" / "nl", ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from bench import engine, guard, prereg  # noqa: E402

from tests_ndx_gold_mix import data, report  # noqa: E402

ROBUSTNESS = "1.3 family or comparison row of the pre-registration"
PLAIN, LEVERED = report.PLAIN, report.LEVERED


def frozen_k(dev: dict) -> dict:
    """The two weights of comparison 2 as the development run stored them."""
    k = dev.get("k") or {}
    if not all(isinstance(k.get(label), float) and k[label] > 0 for label in (PLAIN, LEVERED)):
        raise SystemExit("result.json holds no development k for comparison 2: nothing read")
    return {PLAIN: k[PLAIN], LEVERED: k[LEVERED]}


def run_period(panel, pre, uni, k: dict, *, team: str, costs=None, save=None) -> dict:
    """Every book of the locked period: the frozen grid at both exposures, all comparison rows,
    and the plain mix held from the period's first fill."""
    books = report.run_books(
        panel, uni, grid=pre.grid, costs=costs or engine.Costs(**pre.costs), cash=pre.cash,
        lag=pre.lag, team=team, purpose="locked", other_purpose="locked", k=k,
        period_book=True, other_note=ROBUSTNESS, on_result=save)
    out = report.statistics(books, uni, ppy=panel.ppy, factors=panel.extra.get("factors"))
    out["mix_path"] = books["cells"].average.daily
    return out


def judge(dev: dict, locked: dict) -> dict:
    """The pre-registered falsifiers that the two fund periods decide, and criterion 5."""
    gap = {name: d["falsifiers"]["sharpe_difference_1x_to_index"]
           for name, d in (("development", dev), ("locked", locked))}
    loss = {name: {"mix_13": d["falsifiers"]["largest_loss_13"],
                   "index": d["falsifiers"]["largest_loss_index"]}
            for name, d in (("development", dev), ("locked", locked))}
    sharpe_dev = dev[f"headline_{PLAIN}"]["sharpe"]
    sharpe_locked = locked[f"headline_{PLAIN}"]["sharpe"]
    return {
        "sharpe_difference_1x_to_index": gap,
        "falsified_sharpe_not_above_index_in_both": not all(v > 0 for v in gap.values()),
        "largest_loss": loss,
        "falsified_13_loses_more_than_index_in_either":
            any(v["mix_13"] < v["index"] for v in loss.values()),
        "criterion_5_same_sign_and_half": bool(
            sharpe_dev * sharpe_locked > 0 and abs(sharpe_locked) >= 0.5 * abs(sharpe_dev)),
        "sharpe_1x": {"development": sharpe_dev, "locked": sharpe_locked},
    }


def smoke_test(pre) -> None:
    """The whole path on made-up data: probe, engine, statistics, verdict, saving."""
    panel, uni = report.made_up_daily(eval_start="2011-01-03")
    if not all(p["ok"] for p in report.probe_all(panel, uni, pre.grid, pre.lag, cuts=3)):
        raise SystemExit("the probe fails on made-up data: nothing read")
    with tempfile.TemporaryDirectory() as tmp:
        out = run_period(
            panel, pre, uni, {PLAIN: 0.6, LEVERED: 0.8}, team="smoke", costs=engine.Costs(bps=2),
            save=lambda name, got: report.save_paths(Path(tmp), "smoke", name, got))
        mix = out.pop("mix_path")
        refs = report.reference_block("locked", mix, panel.ppy, store=Path(tmp), register=False)
        if out["errors"] or not all("error" in r for r in refs.values()):
            raise SystemExit(f"statistics fail on made-up data: {out['errors']}; nothing read")
        report.write_json(Path(tmp) / "smoke.json", {**out, "verdict": judge(out, out)})


def preflight(pre, folder: Path, private: Path, check_only: bool) -> dict:
    """Everything that can fail without a read. Raises before the read."""
    state = report.code_state()
    if state["uncommitted"]:
        text = "uncommitted changes in the frozen code:\n  " + "\n  ".join(state["uncommitted"])
        if not check_only:
            raise SystemExit(text + "\nnothing read")
        print("WARNING, the read itself will refuse this: " + text)
    if any(r["kind"] == "locked" for r in prereg.locked_reads(report.CANDIDATE)):
        raise SystemExit("the locked period was already read (locked_reads.csv): nothing read")
    if not (folder / "result.json").exists():
        raise SystemExit("no development result.json: k and the development figures are missing")
    frozen_k(json.loads((folder / "result.json").read_text()))
    for place in (folder, private):   # both writable, checked before the read
        place.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryFile(dir=place):
            pass
    if (folder / "locked.json").exists():
        raise SystemExit("locked.json exists already: nothing read")
    panel = guard.dev_panel(report.CANDIDATE, data.fetch)   # the loader, on development data
    probe = report.probe_all(panel, report.FUNDS, pre.grid, pre.lag)
    if not all(p["ok"] for p in probe):
        raise SystemExit("the look-ahead probe fails on the development window: nothing read")
    if not len(data.tbill_rates(pre.locked_end).loc[str(pre.locked_start):]):
        raise SystemExit("the T-bill rates do not reach the locked period: nothing read")
    smoke_test(pre)
    return state


def main(argv: list[str] | None = None) -> dict:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--reader", required=True, help="who reads (not the developer)")
    parser.add_argument("--hash", required=True, help="frozen sha256 of the pre-registration")
    parser.add_argument("--check", action="store_true", help="preflight only, reads nothing")
    args = parser.parse_args(argv)

    pre, _ = prereg.require_frozen(report.CANDIDATE)
    if args.hash != pre.sha256:
        raise SystemExit(f"--hash is not the frozen pre-registration ({pre.sha256[:12]}...): "
                         "nothing read")
    if not args.reader.strip():
        raise SystemExit("--reader is empty: nothing read")
    folder, private = report.results_dir(), report.private_dir()
    state = preflight(pre, folder, private, args.check)
    print(f"preflight ok: commit {state['commit'][:12]}")
    if args.check:
        print("--check: nothing was read")
        return {}
    dev = json.loads((folder / "result.json").read_text())
    meta = {"id": report.CANDIDATE, "stage": "locked", "reader": args.reader,
            "prereg_sha256": pre.sha256, "code": state}

    panel = guard.locked_panel(report.CANDIDATE, args.hash, data.fetch, args.reader)
    print(f"locked: {panel.prices.shape}, results {panel.eval_start.date()} to "
          f"{panel.eval_end.date()}")
    locked = run_period(
        panel, pre, report.FUNDS, frozen_k(dev), team=args.reader,
        save=lambda name, got: report.save_paths(private, "locked", name, got))
    mix = locked.pop("mix_path")
    for key, how in (("verdict", lambda: judge(dev, locked)),
                     ("references", lambda: report.reference_block(
                         "locked", mix, panel.ppy, team=args.reader, purpose="locked"))):
        try:
            locked[key] = how()
        except Exception as exc:   # the read is spent: the statistics must not be lost
            locked[key] = {"error": f"{type(exc).__name__}: {exc}"}
    report.write_json(folder / "locked.json", {**meta, **locked})
    print(report.summary_lines("locked", locked))
    print(f"verdict: {locked['verdict']}")
    print(f"numbers: {folder}\ndaily paths: {private}")
    return locked


if __name__ == "__main__":
    main()
