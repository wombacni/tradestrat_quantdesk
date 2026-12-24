# The strategy batch of 23 Dec 2026: final state and what is left

Waves 1 to 4 are finished. Comparison: `BATCH_RESULT.md`; rules and links: `STRATEGY_QUEUE.md`. Owner's instructions:
`docs/research/department-review-2026-12/DECISION.md`, section 8, points 9 to 11. Nothing is running.

- Python: `/Users/wombacni/Documents/tradestrat_quantdesk/.venv/bin/python`; data:
  `export QUANTDESK_STORE=/Users/wombacni/Documents/tradestrat_quantdesk/data/store`.

## State of the ten tests of waves 1 and 2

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

## State of the twelve tests of wave 3

| Id | Final state | Site record |
|---|---|---|
| `state_switch` | Tier C: beat T-bills below the average, not the five momentum names held throughout | yes |
| `reversal_open_funds` | Tier C: lost money from 2022, all three falsifiers fired | yes, retired |
| `crypto_trend_slow` | Tier C: less than half the cost of its parent, not shown to earn more; no falsifier fired | yes |
| `trend_factor` | Tier C, falsified: the score did not rank stocks from 2019 | yes, retired |
| `slope_rank` | Tier C by its own falsifier (B by the nine criteria): behind SPY with T-bills from 2019 | yes, retired |
| `short_term_mix` | Tier C, falsified: no ranking, behind the equal weight | yes, retired |
| `turnover_continuation` | Tier C, falsified: not ahead of the same heavily traded stocks | yes, retired |
| `path_shape` | Tier C, falsified abroad; nothing shown in the US | yes, retired |
| `intraday_band` | Tier C: passed its three falsifiers, lead within chance; advice hold | yes |
| `reversal_lowturn` | Tier C, falsified: no difference from the same quiet stocks at double cost | yes, retired |
| `ath_trend` | Tier C, falsified: random entries did better from 2019 | yes, retired |
| `pre_announce` | Tier C: behind the same stocks at equal weight | yes, retired |

The record summaries carry hand-edited `audit`, `caveats` and, where retired, `stage`; rewriting a record with its
script drops them (`notes/04_record_integration.md`).

## State of the five ids of wave 4 (minute bars)

| Id | Final state | Site record |
|---|---|---|
| `mom_fill` | Measurement: no difference between the fills beyond chance; no change to the paper account | yes |
| `orb_in_play` | Tier C: lost money 2018 to 2022, a little over T-bills from 2023, nothing at double cost | yes |
| `night_day` | Tier C: holding the winners all day earned more than holding them overnight | yes, retired |
| `band_stocks` | Tier C: trades too much; lost after costs in both periods | yes, retired |
| `earn_react_intraday` | Tier C: buying during the following day was within chance of buying at its close (first stopped on Nasdaq-100 names, then run on the parent's universe) | yes, retired |

Brief: `notes/07_wave4_brief.md`. The minute bars stay outside git (licence: internal use).

## What is left

1. **Independent re-implementation** (protocol step 5): owed for every test. Another agent works from the
   pre-registration text alone and writes `REIMPLEMENTATION.md`, as the earlier tests did. Criterion 9 is not shown
   until then.
2. **Queued rules, not designed:** the rows of wave 3 without a result in `STRATEGY_QUEUE.md`. Ask the owner before
   starting. How a test is designed: `notes/03_test_brief.md`; freeze: commit, then `prereg.freeze`.
3. **Second versions named in the RESULT.md files** (none started; each needs its own pre-registration):
   - `turning_point_lev`: a weekly decision.
   - `ndx_gold_mix`: band reset, Treasuries as a third leg, inverse-volatility weights or exposure 1.5; or other data
     (euros, another market).
   - `tech_energy_barbell`: a third leg, bands, or the same two sectors in other markets.
   - `dip_overlay`: a larger overlay, more instruments, a next-open entry; forward paper results would add evidence.
   - `ndx_leaders`: more names (15).
   - `learned_weights_v2`: only with training data that holds failed companies; no third version on this panel.
   - `slope_rank`: equal weights in place of range sizing (only if the owner asks).
   - `path_shape`: the small network, only if the paper's documentation shows its gain to come from non-linearity.
   - `crypto_trend_slow`: orders only on state changes and on the first day of a month (little reason for it).
   - The other nine of wave 3 name none.
   - `orb_in_play`: resting stop orders with a stated slippage per fill; named, not started, owner decides.
   - `night_day`: rank on last month's overnight return (only if asked). `mom_fill`, `band_stocks`: none.
   - `season_sectors`: variants named, none repairs the missing effect. `same_month_stocks`, `earn_reaction`: nothing
     asks for one.
4. **Owner's open decisions:** whether to take up any of the above; `PROPOSAL.md` section 9 here and in
   `../high_beta/`.
5. **Two repairs** in `docs/WORKPLAN.md`, open points 11 and 12: reused tickers in the stock series, and the bench's
   `--check`.
6. **From wave 4**, `docs/WORKPLAN.md`, open points 13 to 16.
