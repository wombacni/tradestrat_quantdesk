# The skeptic: result of the screen `ef_results_fall_short`

28 December 2026. [C] computed from the finished tables `result_cases.parquet` and `yard.parquet` (2017 to 2021), [R] read, [S] suspected. The bounds below are limits of error, not variants to choose from. Bp a signal after 7 bp of cost.

## Findings, worst first

1. **The sentence on the cause says more than the table shows.** The sum is right: 102 unfilled x 149.1 / 525 = 29.0, the filled add 0.3 [C]. But of those 149 bp, 98 fall **between 10:02 and 10:11**, while the order waits; not being filled selects them by construction.
   After that the unfilled fall 51 more (error 43), the filled 47 (error 20) [C]: no difference. So "the falls that go on" is not shown.
   *Changes:* the wording. *Settles it:* "Waiting costs 29 of 66 bp before cost (28 of 59 after): the fifth of the signals that never came back to the limit fell 98 bp in the ten minutes of waiting. Afterwards they fell no more than the filled ones."
2. **"A permitted fill" is not established.** 199 of the 423 fills are booked at a limit that lies under the open of that bar, on average 32 bp under it (all 200 such signals) [C] (`fall_common.py` 138, 143). If the bid stood there too, a sale at that price is what Rule 201 forbids: the order is refused (27.1, in the note) or moved up.
   *Changes:* say "with a waiting order as modelled". *Settles it:* quotes, not minute bars.
3. **That same booking is the one hard reading that matters.** All 199 at the open of 10:02 instead, a generous bound because it assumes every moved order fills [C]:

   | condition | reported | cents: all 35 unfilled filled | open instead of limit | both | asked |
   |---|---|---|---|---|---|
   | a signal | 31.1 | 41.0 | 43.2 | 53.2 | 50 |
   | each day once | 21.4 | 28.4 | 32.7 | 39.7 | 35 |
   | without ten best days | -5.3 | 2.6 | 6.2 | 14.2 | above 0 |

   Alone, each turns only the third condition. Both together would pass, but the cents column cannot be reached: the unfilled share is 19.7% with a limit between two cents and 19.3% without [C], so the next-cent test (line 98) costs well under 1 bp. Booking at the whole cent gives 31.5.
   *Changes:* two misses are firm, the third is not. "Three of six missed" should carry this limit. The plan fixed the booking beforehand, so it is no fault.
4. **What is left is mostly 2017.** 62% of the sum; 2018 to 2021: 14.7 a signal (error 18.8), account 2.4% a year [C]. S&P 500 and Nasdaq-100: 4.9 [R]. t 1.8 for a signal picked among twelve cuts in about 90 looks. "6% a year" must not stand without this.
5. **The count is nearly complete.** 38 rows in `trials.csv`, one run of the rule. Not in it: the twelve cuts and about 90 looks behind the signal (only in the plan), and mine: four bounds, the split at 10:11, the years 2018 to 2021. Add them.
6. **Traces.** `fall_run.py` was saved at 21:59:39, after the run of 21:58:53, so the code on disk is not provably the code that ran; the three missed figures and the easy-borrow one come out the same from the case table [C]. Step 0 reads another session's temporary folder (config, line 4) and cannot be repeated once that is cleared.

## Attacks that fail

- **Fault in limit, fill or exit:** two cases followed through their raw bars by hand agree, one with a limit between two cents. No look-ahead found; the fill is sought from 10:02, the limit is known at 10:01.
- **A lost pass through cost or exit:** auction exit costs 0.8 bp; before any cost the figure is 36.7, still under 50.

**What the drop does not say:** that the fall after bad results is absent. It says this order, on these bars, leaves too little to spend the unread years on.

**Verdict: stands with these limits** (wording of 1 and 2, the third condition open, 2017 named beside the 6%). "Dropped" is the right word.
