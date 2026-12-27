"""Step 1: what the first engine detected and forecast, in one place outside the repository.

The run kept its networks, not its detections. The recheck of the run (scripts/nl/
tests_crypto_engine_recheck) made both again, bar by bar, with the run's own detectors and stored
networks; its forecasts agree with the run's viewer records within 0.001. This step copies those
tables into the audit folder (scratch folders are cleared) and compares every signal in the 1,152
viewer records with them.

    export QUANTDESK_STORE=<store>
    export RECHECK_WORK=<map recheck folder> ENGINE_WORK=<engine recheck folder>
    python scripts/nl/tests_crypto_engine2/audit/inputs.py
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from tests_crypto_engine2.audit.data import FOLDER, HOURS, LAST, LEVELS, SHAPES, STORE, WARM  # noqa: E402

TABLES = ("open", "high", "low", "close", "quote", "buy", "hs", "traded", "use", "no_btc", "span",
          "length", "top", "bottom", "zone_low", "zone_high", "zone_side", "mark_accumulation",
          "mark_buying", "mark_surge", "late", "volume_at")
FIRST_DAY = 577                                     # row of 1 Mar 2019 in the universe's days


def copy(size: str, work: Path, universe: dict) -> None:
    there, here = work / size, FOLDER / "inputs" / size
    here.mkdir(parents=True, exist_ok=True)
    use = np.load(there / "use.npy")
    rows = np.arange(1, len(use) + 1) * HOURS[size]
    assert WARM + pd.Timedelta(hours=int(rows[-1])) <= LAST, "a bar of the locked years"
    for k in TABLES:
        x = np.load(there / f"{k}.npy")
        np.save(here / f"{k}.npy", x.astype(np.float16) if k == "volume_at" else x)
    np.savez_compressed(here / "hits.npz", **{
        k: np.load(there / f"hit_{k}.npy") for k in (*SHAPES, *LEVELS)})
    # forecasts of the used bars of the test years only
    z = np.load(there / "z_engine.npy", mmap_mode="r")
    known = use & np.isfinite(np.array(z[:, :, 0]))
    t, i = np.nonzero(known)
    p = np.concatenate([np.array(z[a: a + 1000])[known[a: a + 1000]]
                        for a in range(0, len(z), 1000)])
    np.savez(here / "forecasts.npz", t=t.astype(np.int32), i=i.astype(np.int16),
             p=p.astype(np.float32), names=np.load(work / "outputs.npy"))
    day = FIRST_DAY + rows // 24 - 1
    np.savez(here / "world.npz", cls=universe["cls"][day], sigma=universe["sigma"][day],
             beta=universe["beta"][day], names=universe["names"])
    print(size, use.shape, "forecasts", p.shape, flush=True)


def agrees(size: str) -> dict:
    """Signals of the run's viewer records against the copied tables."""
    here, at = FOLDER / "inputs" / size, {}
    hits = np.load(here / "hits.npz")
    names = np.load(here / "world.npz")["names"].tolist()
    for j, n in enumerate(names):
        parts = n.split("/")
        at[parts[0] if len(parts) < 3 or parts[2] == "0" else f"{parts[0]}-{parts[2]}"] = j
    hits = {k: hits[k] for k in hits.files}
    seen = found = extra = 0
    for f in sorted((STORE / "nl_results/crypto_engine/explain/records").glob(f"{size}_*.json")):
        r = json.loads(f.read_text())
        i = at[r["stock"]]
        t = int((pd.Timestamp(r["day"]) - WARM) / pd.Timedelta(hours=HOURS[size])) - 1
        own = {(p["rule"], int((pd.Timestamp(p["day"]) - WARM) / pd.Timedelta(hours=HOURS[size]))
                - 1) for p in r["patterns"]}
        mine = {(k, int(a) + t - 20) for k, v in hits.items()
                for a in np.flatnonzero(v[t - 20: t + 1, i])}
        seen, found, extra = seen + len(own), found + len(own & mine), extra + len(mine - own)
    return {"signals_in_records": seen, "found_here": found, "here_only": extra}


if __name__ == "__main__":
    d = np.load(Path(os.environ["RECHECK_WORK"]) / "spot_days.npz")
    ever = d["use"][FIRST_DAY:].any(axis=0)
    ever[int(d["btc"])] = True
    cols = np.flatnonzero(ever)
    coins = pd.read_csv(STORE / "nl_results/crypto_base/dev/coins.csv", dtype=str,
                        keep_default_na=False)
    got = {k: np.array(d[k][:, cols]) for k in ("cls", "sigma", "beta")}
    got["names"] = coins.loc[coins["market"] == "spot", "coin"].to_numpy()[cols].astype(str)
    out = {}
    for s in HOURS:
        copy(s, Path(os.environ["ENGINE_WORK"]), got)
        out[s] = agrees(s)
        print(s, out[s], flush=True)
    (FOLDER / "inputs" / "agreement.json").write_text(json.dumps(out, indent=1) + "\n")
