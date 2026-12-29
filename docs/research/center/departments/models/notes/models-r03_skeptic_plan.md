# models-r03, the skeptic on the plan `ml_coin_week_rank_forward`

29 December 2026, before the freeze. **Verdict: STANDS WITH THESE LIMITS. Freeze after lines 1 to 8.** The limits of t are right. The table of chances is not that of this plan, one sentence on the programs is untrue, and five places leave the maker of a look a choice.
*Computed* = `scripts/research/center/models/skeptic/r03_*.py`, seen days to 30 November 2026 or made-up ones. *Read* = plan and code. *Judged* = reasoning.

## Faults, worst first, each with its line

**1. The lower table of section 6 is wrong for this plan, and so is its conclusion.** *Computed.* It counts as if AGAINST at the first look ended nothing; "less than one case" holds for CONFIRMED only. As the plan runs (own draw, 20,000; the plan's figure in brackets):

| True Sharpe ratio | 0 | 0.5 | 1.0 | 1.6 |
|---|---|---|---|---|
| CONFIRMED | 4 (4) | 16 (17) | 40 (42) | 76 (76) |
| WORTH WATCHING | 5 (9) | 13 (18) | 19 (22) | 12 (13) |
| **AGAINST** | **66** (54) | **40** (25) | **18** (7) | **5** (1) |
| NOT SHOWN | 25 (33) | 32 (40) | 24 (29) | 7 (10) |

*Line:* the table as the plan runs, from the lead's program, without the sentence before it, and: **"At the fair expectation (near 0.5) the likeliest end is AGAINST, in 40 of 100 cases, 32 of them after the first year; a yes comes in one of six. AGAINST says that the rule did not earn, not that it is worthless."**

**2. "Sets other dates and changes nothing else" is not true.** *Computed.* With other dates alone `v2_verdict.figures` stops: 10 and 11 October 2025 are not among the days. It also asks p of 0.05 and knows no limit of t, so it would confirm at 1.65 at either look. And 2.37 is not 2.373, 1.68 not 1.678.
*Line (7):* **"The look changes these settings and no other: the dates; `left_out` is empty; p at most 0.00909 at the first and 0.04689 at the last look, that is t of 2.373 and 1.678 by `bench.stats.mean_t`, 10 lags, not rounded; a folder of its own; forecasts from the kept models. 2.37 and 1.68 are these limits rounded for reading."**

**3. NOT DECIDABLE is said in two ways.** *Read.* Section 5 has it under "what ends it early", section 7 lets the plan go on. An archive that ends on 31 December 2027 leaves 358 days, below the 365 asked, though the first look was due.
*Lines:* (5) **"What gives no word"**, with **"At the first look the plan goes on, at the last it ends."** (7, settings) **"at least 358"**; **"The archive has ended when prices, funding or positioning are no longer published; its last day is the last that all three cover."** An early last look keeps the joint error at 4.7 to 4.9% (*computed*).
*Judged:* no rare case. The median number of coins fell from 89.5 in November 2025 to 39.5 in November 2026; one more such fall is below 20. Say so in section 1.

**4. The edges of the book and the parent's settled points are open.** *Read.*
*Line (4):* **"One book runs from 1 January 2027, empty at its start, to the end of the look. Last decision 31 December, 20:00; last mark 1 January, 00:00; open parts are marked, not closed; the funding stamp of that instant counts zero. Parts of 2027 live on into January 2028. The last look computes 2027 anew; days that differ are named, the first word stays."**
*Line (5):* **"The parent's table 'What the reader may not decide' holds where this page says nothing else. Return: mean daily net return times 365. Sharpe ratio: mean over standard deviation (n - 1) times the root of 365, no interest taken off. Without the three best coins: net contributions summed by asset over all judged days of the look, the three largest sums taken off. The second run with held jumps is made, the worse word counts. The rest book is shown; below half of the return the parent's sentence opens the page."**

**5. The right judge, but it can know too much, and the depot check would not see it.** *Judged.* Files corrected or added after a decision are read by the judge and were not there for the depot. A steady gift of 2 points a year passes the check and is a quarter of what is expected. A fault that both share passes too: the parent's comparison with a panel cut by other code ends in November 2026.
*Line (3):* **"The depot's picks are stored on the day. At a look they are compared with the judge's, decision by decision; below 95% equal coins on a side the cause is named. A value that was not published at the decision is a fault of the judge: both figures, the worse word counts. Closes and funding of 20 contracts, drawn by a fixed number, are compared with a source other than the archive's files."**

**6. The frozen code will not stay as it is.** *Read.* `v2_settings.require_go` refuses when a line differs in `crypto_archive.py` or its settings, `crypto_base`, `scripts/research/neutral`, `bench/stats.py` and others that other work uses, or when a new file lies in `week_rank_v2/`. The fit of January 2028 hangs on the same check.
*Line (7):* **"Looks and January fits run in a checkout of their own at the frozen commit, with the package versions of its `uv.lock`. Newer are only `frozen.csv`, `locked_reads.csv`, `trials.csv` and the program of the look, which lies outside the frozen folders. The models, the tables to 2024 and the tables, forecasts and series of the read are kept in a second place to the end of the plan, their sums in `trials.csv`."**

**7. A stop has no end.** *Read.* After "report to the head" nothing follows, and the limit for the agreement with the tables of the read stands nowhere (the January program takes 0.01% of the cells, 2% of the coins).
*Line (7):* **"Limits: the parent's counts of quality; 0.01% of the cells and 2% of the coins against the tables of the read. After a stop a fault of ours is mended and named and the look begins anew; otherwise it is NOT DECIDABLE. No limit is moved, no coin or day taken out by hand."**

**8. No date for a look, no rule for a bad or lost set.** *Read.*
*Line (7):* **"A look is made between 10 January and 31 March after its period; later only with the reason named, on the same days. Until then nobody joins the judge's forecasts to outcomes from 1 January 2027 on; a January fit learns from them and shows none. Every start of a fit is entered before it runs. A set found faulty after its sum was entered still counts; a mended one is shown beside it, the worse word counts. A lost set is made again and named."**

## What the conditions cost, in cases of 100 (computed)

| | true 0.5 | true 1.6 |
|---|---|---|
| Two looks instead of one at the end: CONFIRMED lost | under 1 | 1 |
| AGAINST ends the plan at the first look: CONFIRMED lost; WORTH WATCHING lost | 0.2; 1.5 | 0.7; 1.1 |
| WORTH WATCHING missed by the three coins alone; by the ratio alone; by both | 6; 2; 24 | 3; 1; 4 |
| by 10 bp alone | 0 | 0 |

The 10 bp clause never decides. Ratio and three coins stack, but only on a word that is no proof. No cost worth a change.

## Attacks that failed

- **The limits** (*computed*): joint error 5.0% at the true share of days, 358 of 724; 4.9% when AGAINST ends the plan. With 10 lags 5.3% on normal days, 5.5% on fat-tailed ones, 3.5 to 4.6% on the seen days.
- **CONFIRMED in the table** (*computed*): my four kinds of days give 3.5 to 5.5, 16 to 18, 41 to 44, 73 to 81. Right in kind.
- **1 to 7 January 2027** (*read*): the last part of 2026 ends on 7 January, 21:00. Clean.
