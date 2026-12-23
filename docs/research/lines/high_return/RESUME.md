# The strategy batch of 23 Dec 2026: final state and what is left

The batch is finished. Comparison: `BATCH_RESULT.md`; rules and links: `STRATEGY_QUEUE.md`. Owner's instructions for
it: `docs/research/department-review-2026-12/DECISION.md`, section 8, point 9. No test is running.

- Python: `/Users/wombacni/Documents/tradestrat_quantdesk/.venv/bin/python`; data:
  `export QUANTDESK_STORE=/Users/wombacni/Documents/tradestrat_quantdesk/data/store`.

## State of the ten tests

All are frozen (`docs/research/next-level/prereg/frozen.csv`) and published
(`docs/research/next-level/results/<id>/RESULT.md`).

| Id | Final state | Site record |
|---|---|---|
| `tech_energy_barbell` | Tier C | yes |
| `turning_point_lev` | Tier B at the cap, loss claim falsified | yes |
| `ndx_gold_mix` | Tier B at the cap, unproven | yes |
| `season_sectors` | Tier C | yes |
| `dip_overlay` | Tier C | yes |
| `ndx_leaders` | Tier C | yes |
| `learned_weights` | Stopped at its first check; no tier | no (no return path) |
| `same_month_stocks` | Tier C, falsified in development; locked years unread | yes, retired |
| `earn_reaction` | Tier C | yes, retired |
| `learned_weights_v2` | Tier C, falsified | yes, retired |

The record summaries carry hand-edited `audit`, `caveats` and, where retired, `stage`; rewriting a record with its
script drops them (`notes/04_record_integration.md`).

## What is left

1. **Independent re-implementation** (protocol step 5): owed for every test. Another agent works from the
   pre-registration text alone and writes `REIMPLEMENTATION.md`, as the earlier tests did. Criterion 9 is not shown
   until then.
2. **Queued rules, not designed:** `reversal_lowturn`, `ath_trend`, `pre_announce`, and all of wave 3. Ask the owner
   before starting. How a test is designed: `notes/03_test_brief.md`; freeze: commit, then `prereg.freeze`.
3. **Second versions named in the RESULT.md files** (none started; each needs its own pre-registration):
   - `turning_point_lev`: a weekly decision.
   - `ndx_gold_mix`: band reset, Treasuries as a third leg, inverse-volatility weights or exposure 1.5; or other data
     (euros, another market).
   - `tech_energy_barbell`: a third leg, bands, or the same two sectors in other markets.
   - `dip_overlay`: a larger overlay, more instruments, a next-open entry; forward paper results would add evidence.
   - `ndx_leaders`: more names (15).
   - `learned_weights_v2`: only with training data that holds failed companies; no third version on this panel.
   - `season_sectors`: variants named, none repairs the missing effect. `same_month_stocks`, `earn_reaction`: nothing
     asks for one.
4. **Owner's open decisions:** whether to take up any of the above; `PROPOSAL.md` section 9 here and in
   `../high_beta/`.
