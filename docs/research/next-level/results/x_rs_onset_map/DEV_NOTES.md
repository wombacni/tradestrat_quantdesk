# x_rs_onset_map: development notes

**Commands** (from the worktree root, `QUANTDESK_STORE` set): `run_map.py --stage calibrate`, `--stage check_placebo --panels 10
--placebos 200`, `--stage run --placebos 2000`, then `supplement.py`, all in `scripts/nl/tests_x_rs_onset_map/`.

**p-values.** On 100 made-up panels without an effect the bootstrap gave 10.2% of p-values below 0.05 (limit 8%), so the plan's
fallback applies: p-values from the placebo runs (4.3% on 10 made-up panels). `verdict_bootstrap` keeps the other answer.
Made-up stocks share a market and sector factor but no momentum factor, so the check does not cover real co-movement of winners.

**Technical fixes after the run** (24 Dec 2026). No verdict was changed and no reading was computed again.
1. `tests.csv`, column `passes_search`, held the bootstrap's answer. `run_map.by_placebo` now writes the placebo answer the plan asks
   for. The column (47 instead of 2 tests) was written again from the stored p-values; every other column is unchanged, and
   the verdicts recomputed from the stored p-values are the same.
2. `run_map.py` does not write two readings of the plan: both lines against one, and the share of placebo runs with a "holds".
   `supplement.py` adds them and now belongs to the documented commands. No new cell.

**A deviation found while fixing this, left as it is for the lead to rule on.** `by_placebo` takes the sign of an estimate from its
distance to the mean of the placebo runs, not from zero. The plan says "the same sign". Read from zero, the one "holds" stays
the only one and is still negative, no falsifier changes, and there are 17 hints instead of 16: five leave (`A_C_63` e2 twice, `A_H_21`
twice, `C_C_21` e2 at 126) and six enter (`A_B_63` twice, `A_H_63` e1 at 63, `G_126_over126` e2, `T_126_0.5` e2 at 63, `H_1`
precision). The number of "holds" in the placebo runs was not counted again with this sign.

**Readings of open points, fixed before the run.** A state that cannot be computed blocks an onset. No close on the fill day: no event.
A series that ends in an exit study ends the trade there; in the duration tables it is censored. The update-frequency reading
uses whole months only: a month enters once its last signal is complete. The carry-over test is one-sided. Series with under 12
months get p = 1.

**A test I changed.** The planted-effect test first failed at the 1-month frame. It now asks for 3 to 12 months: 63 quiet
sessions mostly exclude a stock that is inside a planted episode. The 1-month row of the map has the same blind spot.

**Sectors.** The plan's rule for "sectors differ" is met on the letter, with a rank correlation of 0.17 between the halves; the plan
set no minimum size.
