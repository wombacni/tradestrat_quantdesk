"""Look-ahead probe of the bench on the development panel (three grid cells and the distance
method), and a check of our own: the adjusted prices of every stock times a constant of its own
change nothing. Weights and pair lists only: no performance is computed, no registry row written.

    QUANTDESK_STORE=<store> <python> scripts/nl/tests_pairs_vecm/run_probes.py

The weights that are probed are the order intent: row t is the book wanted for the close of t+1
(``simulate.weights``), so a rule that used anything after t would show. Result:
``docs/research/next-level/results/pairs_vecm/checks/probes.json`` (written after every case).
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import numpy as np

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tests_pairs_vecm import ROOT, data, distance, select_pairs, simulate  # noqa: E402

OUT = ROOT / "docs/research/next-level/results/pairs_vecm/checks/probes.json"
CUTS = 8
CASES = [
    ("cell entry=1.5 exit=zero stop=none", simulate.weights,
     {"entry": 1.5, "exit": "zero", "stop": "none"}),
    ("cell entry=2.0 exit=half stop=four", simulate.weights,
     {"entry": 2.0, "exit": "half", "stop": "four"}),
    ("cell entry=2.5 exit=zero stop=four", simulate.weights,
     {"entry": 2.5, "exit": "zero", "stop": "four"}),
    ("distance method", distance.weights, {}),
]
#: why each warning of the probe is harmless here
EXPLAINED = {
    "member": "index membership of day t: changes are announced before they take effect",
    "close_raw": "the close of day t, known at that close",
    "dollar_volume_traded": "close x volume of day t; the split factor that stockpanel takes from "
                            "later rows only undoes the vendor's later adjustment (C11) and is "
                            "applied inside the loader, where the probe cannot reach",
    "dollar_volume": "not read by this rule",
    "factors": "not read by this rule",
    "tbill": "not read by this rule (the T-bill comes as panel.rf)",
    "sector": "static: today's labels for every date, a stated limit, not probed",
}


def probe(panel, signal, params: dict) -> dict:
    from bench import probes

    started = time.perf_counter()
    result = probes.lookahead(signal, panel, params, cuts=CUTS)
    return {
        "ok": result.ok, "passed": result.passed, "reacts": result.reacts,
        "message": result.message(), "cuts": result.cuts, "scrambles": list(probes.KINDS),
        "reacts_to": result.reacts_to, "not_probed": result.not_probed,
        "warnings": result.warnings, "errors": result.errors,
        "differences": result.differences, "seconds": round(time.perf_counter() - started)}


def constant_factor(panel, params: dict, seed: int = 0) -> dict:
    """Every column of the adjusted prices times its own constant: the pairs, their signals and
    the order intent must stay (beta, z and weights to rounding). Eligibility uses the price as
    traded and its volume, which stay as they are."""
    rng = np.random.default_rng(seed)
    factor = np.exp(rng.uniform(np.log(0.2), np.log(5.0), panel.prices.shape[1]))
    other = panel.with_prices(panel.prices * factor)
    out = {"cohorts": 0, "pairs": 0, "cohorts_with_other_pairs": 0, "max_beta_difference": 0.0,
           "max_z_difference": 0.0, "max_weight_difference": 0.0}
    for label, one, two in (("rule", simulate.prepare(panel), simulate.prepare(other)),
                            ("distance", distance.prepare(panel), distance.prepare(other))):
        for a, b in zip(one[3], two[3], strict=True):
            out["cohorts"] += 1
            out["pairs"] += len(a.pairs)
            if [(p.x, p.y) for p in a.pairs] != [(p.x, p.y) for p in b.pairs]:
                out["cohorts_with_other_pairs"] += 1
                continue
            for p, q in zip(a.pairs, b.pairs, strict=True):
                if label == "rule":
                    out["max_beta_difference"] = max(
                        out["max_beta_difference"], abs(p.info["beta"] - q.info["beta"]))
                out["max_z_difference"] = max(
                    out["max_z_difference"],
                    float(np.nanmax(np.abs(p.z - q.z), initial=0.0)))
    for signal, args in ((simulate.weights, params), (distance.weights, {})):
        gap = np.abs(signal(panel, **args).to_numpy() - signal(other, **args).to_numpy())
        out["max_weight_difference"] = max(out["max_weight_difference"], float(np.nanmax(gap)))
    out["ok"] = (out["cohorts_with_other_pairs"] == 0 and out["max_z_difference"] < 1e-6
                 and out["max_weight_difference"] < 1e-9)
    return out


def main() -> None:
    from bench import guard

    started = time.perf_counter()
    panel = guard.dev_panel(select_pairs.CANDIDATE, data.fetch_stocks)
    out: dict = {"data_to": str(panel.prices.index[-1].date()), "warnings_explained": EXPLAINED}

    def save() -> None:
        OUT.parent.mkdir(parents=True, exist_ok=True)
        OUT.write_text(json.dumps(out, indent=1) + "\n")

    out["constant_factor"] = constant_factor(panel, CASES[0][2])
    print("constant factor", out["constant_factor"], flush=True)
    save()
    out["probes"] = {}
    for label, signal, params in CASES:
        one = probe(panel, signal, params)
        out["probes"][label] = one
        print(f"{label}: ok={one['ok']} passed={one['passed']} reacts={one['reacts']} "
              f"({one['seconds']} s)\n  {one['message']}\n  cuts {one['cuts']}\n"
              f"  reacts to {one['reacts_to']}\n  errors {one['errors'][:4]} "
              f"({len(one['errors'])})\n  warnings {one['warnings']}", flush=True)
        save()
    out["seconds"] = round(time.perf_counter() - started)
    save()
    print(f"done in {out['seconds']} s: {OUT}")


if __name__ == "__main__":
    main()
