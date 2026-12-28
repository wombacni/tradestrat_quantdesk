"""Steps 0 to 5 on the stored tables: counts, shapes, seconds, memory. No return, no later price.

    python scripts/research_center.py run -- <python> \
        scripts/research/center/models/week_rank/steps_only.py
"""

from __future__ import annotations

import time

import numpy as np
import wr_inputs as wi
import wr_settings as st


def main() -> None:
    st.quiet()
    cfg, began = st.config(), time.time()

    def say(*x):
        print(f"{time.time() - began:5.0f} s", *x, flush=True)
    for h in wi.holes(cfg):
        say(f"hole of {h.rows.stop - h.rows.start} hours: {len(h.contracts)} contracts filled")
    um = wi.filled(cfg)
    s = wi.steps(cfg, um)
    say("steps 1, 2, 4:", s.use.shape, "coin-decisions", int(s.use.sum()), int(s.step4.sum()))
    score = s.score(s.mix("yearly"))
    top, low = wi.fifths(score, s.step4, cfg)
    say("steps 3, 5")
    print(wi.counts(s, top, low).round(1).to_string())
    m = wi.market(um, "2021-12-31 01:00")
    o = wi.orders(s, top, low, m, cfg["hours"])
    say("orders", len(o), "bars", m.open.shape, "marks missing at orders",
        int(sum(np.isnan(m.mark[x.row, np.r_[x.long, x.short]]).sum() for x in o)))
    more = [np.random.default_rng(k).random(s.use.shape, dtype=np.float32) for k in range(8)]
    s.score(s.mix("yearly"), s.step4, more)
    say("the regression of the rest book, with random numbers for the eight signals")
    say("memory now {:.1f}, largest {:.1f} GB".format(*st.memory()))


if __name__ == "__main__":
    st.give_memory_back()
    main()
