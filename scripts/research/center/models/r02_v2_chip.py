# ruff: noqa: E501
"""models-r02: how much of the graphics chip do the networks of the read need? RANDOM NUMBERS of the size of the read (1,438,532 rows, 592 coins, 3,410 days);
no file of the read, no price, no outcome.   python .../r02_v2_chip.py <limit in GB> [batches of a pass: 523 is the fit of January 2026] [batches of a look] [passes] [odd]
"plain": the very functions that broke off (choose_net, fit_net) on as many rows as in January 2025 or 2026, without the sampler.
"odd": passes and looks end with an incomplete batch of another size each time, as in a real fit.
The peak is sampled every 20 milliseconds."""
import hashlib
import os
import sys
import threading
import time
from pathlib import Path

import numpy as np

if os.environ.get("MallocLargeCache") != "0":                    # as the programs of the read start themselves
    os.execve(sys.executable, [sys.executable, *sys.orig_argv[1:]], os.environ | {"MallocLargeCache": "0"})
sys.path[:0] = [str(Path(__file__).resolve().parent / x) for x in ("week_rank_v2", "week_rank")]
import v2_settings  # noqa: E402, F401, I001
import leak  # noqa: E402
import torch  # noqa: E402
import wr_settings as st  # noqa: E402
from tests_crypto_models import models as md  # noqa: E402

ROWS, COINS, DAYS, HOURS_KEPT = 1438532, 592, 3410, 3000
limit = float(sys.argv[1])
batches, looks, passes = (int(sys.argv[i]) if len(sys.argv) > i else x for i, x in ((2, 523), (3, 45), (4, 2)))
device = md.pick_device(None)
torch.mps.set_per_process_memory_fraction(limit * 1e9 / torch.mps.recommended_max_memory())
rng, s = np.random.default_rng(1), md.M["M2"]
tape = leak.FileTape.__new__(leak.FileTape)
n = len(md.CHANNELS)
tape.where, tape.columns = device, 61
tape.x = torch.from_numpy(rng.normal(size=(ROWS, 61)).astype(np.float32)).to(device)
tape.y = torch.from_numpy(rng.normal(size=(ROWS, 3)).astype(np.float32)).to(device)
tape.hours = rng.normal(size=(HOURS_KEPT, COINS, n)).astype(np.float32)
tape.days = tape._put(rng.normal(size=(DAYS, COINS, n)).astype(np.float32), s["days"])
tape.hour = torch.from_numpy(rng.integers(s["hours"], HOURS_KEPT, ROWS)).to(device)
tape.day = torch.from_numpy(rng.integers(s["days"], DAYS, ROWS)).to(device)
tape.coin = torch.from_numpy(rng.integers(0, COINS, ROWS)).to(device)
tape.vol = torch.from_numpy(np.full(ROWS, 0.05, np.float32)).to(device)
tape.back = {k: torch.arange(k - 1, -1, -1, device=device) for k in (s["hours"], s["days"])}
base, began = torch.mps.current_allocated_memory() / 1e9, time.time()
known = torch.ones((ROWS, 3), dtype=torch.bool, device=device)
rows = np.arange(ROWS)
word, peak, over = "enough", {"pass": 0.0, "look": 0.0}, []


def watch():
    while not over:
        now = torch.mps.driver_allocated_memory() / 1e9
        peak[phase[0]] = max(peak[phase[0]], now)
        time.sleep(0.02)


phase, peaks = ["pass"], []
if "plain" not in sys.argv:                                   # asking the chip all the time may slow it down
    threading.Thread(target=watch, daemon=True).start()
try:
    with leak.thrifty_fits():
        if "plain" in sys.argv:
            year = 2026 if "2026" in sys.argv else 2025
            seen = {2025: 1093867, 2026: 1340198}[year]
            moment = np.arange(ROWS) // 115                    # rows of a decision stand together
            early, late, k = rows[: int(seen * .8)], rows[int(seen * .8): seen], np.ones((ROWS, 3), bool)
            md.M["M2"] = md.M["M2"] | {"passes": passes, "patience": passes}
            if "fit" in sys.argv:
                net = md.fit_net("M2", tape, moment, rows[:seen], k, {"rate": 0.001, "passes": passes}, 1).net
            else:
                md.choose_net("M2", tape, moment, early, k, late, k)
                net = md.Learner("M2", tape, 0, 0.001).net
            peak["pass"] = torch.mps.driver_allocated_memory() / 1e9
            z = md.predict("M2", net, tape, rows[seen:])
            peak["look"] = torch.mps.driver_allocated_memory() / 1e9
            passes = 0
        own = md.Learner("M2", tape, 0, 0.001)
        for i in range(passes):                               # as choosing does: a pass, a look, a pass, a look
            more = (137 + 61 * i) % 512 if "odd" in sys.argv else 0
            phase[0] = "pass"
            own.one_pass(rng.permutation(rows)[: batches * s["batch"] + more], known)
            peaks.append(round(peak["pass"], 2))
            phase[0] = "look"
            z = md.predict("M2", own.net, tape, rows[: looks * 2048 + 3 * more])
except RuntimeError as e:
    word = "BROKE OFF: " + str(e)[:110]
    z = np.zeros(1)
over.append(1)
print(f"limit {limit} GB: {word} | tables on the chip {base:.2f} GB, at most {peak['pass']:.2f} in a pass, {peak['look']:.2f} in a look (after each pass {peaks}) | whole process {st.memory()[1]:.1f} GB | {time.time() - began:.0f} s | "
      f"result {hashlib.sha256(z.tobytes()).hexdigest()[:12]}")
