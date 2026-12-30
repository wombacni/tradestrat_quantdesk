# models-r07, the skeptic: two clocks

**Verdict: the NO stands after named repairs. "1.8 at the kindest setting" falls: the page did not try the best form of its own idea.**
A trade that waits *until the day ranking agrees* reaches 1.7 points within three days and 2.7 within a week at 2024's strength, by the page's own arithmetic. Three things still carry the stop: that arithmetic is too kind to long waits, at half strength nothing passes 2 except waits without any limit, and a read would see these forms in about 30 of 100 cases.

Marks: [C] computed by me, [R] read, [S] suspected. All gains are arithmetic from published spreads. No return of a timed book, and none sorted by both ranks, was formed; from prices only standard deviations of waits by lot. Nothing of 2025 or 2026 opened.

## My ceiling (points a year, before costs, without the saved trading)

| | 2024 | half of it |
|---|---|---|
| The page's nine settings, second way: money away x rank against x worth of a day, renewed (one day; three days) [C] | 0.73; 1.35 (page 0.75; 1.38) | |
| **Best form to three days** (waits unless the day rank toward the trade is above +0.4) [C] | **1.7** | **0.7** |
| **Best form to a week** (same line) [C] | **2.7** | **1.2** |
| The same two, first four hours 17% instead of 23% [C] | 1.1; 1.8 | 0.4; 0.7 |
| The same two, less what a delay costs on record (finding 2) [C, rough] | 0.7; 1.3 | below 0; below 0 |
| No limit in time, line 0; +0.4; +0.6 [C] | 2.1; 3.5; 4.4 | 1.0; 1.6; 2.1 |

My best single guess for the page's headline is 0.5 to 0.8, not above it.

## Findings, worst first

**1. The kindest setting was not tried; three sentences are wrong.** [C, `skeptic/r07_lax_waits.py`]
`r07_ceiling.py` line 120 tests only lines at or beyond "against". But a wait is an option: a trade the day ranking is neutral about can wait for a better moment, and it saves trading. Longest wait 3 days: 1.38 at line 0, 1.63 at +0.2, **1.72** at +0.4. 7 days: 1.83, 2.31, **2.68**. The saved trading (0.5 to 0.7) is on top; lots save nearly as much.
- "Knowing both ranks perfectly well adds nothing: 1.4" is no upper bound. That rule looks four hours ahead only.
- "The one way above 2 is a wait of a whole week plus the saved trading" and "1.8 at the kindest setting" are false.
- *Settle:* add the rows, change the sentences, give the reason for the stop as in findings 2 and 3.

**2. The arithmetic lets the week book wait for free, which flatters every long wait.** [C from figures R]
For 2024 it gives the week ranking a slope of -0.27 bp once the day ranking is known, so ageing costs nothing: waits by lot come out at -0.3 to +0.2 points. The record says a delay costs: the mix's week spread falls from 93.1 to 80.5 bp when filled a day later (`models.csv`), and the first version kept 81% before costs (`ml_coin_week_rank/RESULT.md`, line 35).
13.5% of a gross 12 to 19 points in 2024 is about 2 points for 0.158 of the money kept away a day. By that measure the headline loses about 0.3, three days at +0.4 about 1.0, a week at +0.4 about 1.4. *Against me:* in 2025 and 2026 a fill a day later cost nothing (23.3 against 21.9%), so the deduction may be anything from zero to this.
Second sign: put through the same arithmetic the untimed week book earns 16, 9 and 11 points before costs in the three years; it made about 28, 27 and 12.

**3. The laxer forms are not easier to see.** [C, `skeptic/r07_lax_checks.py`, 6 lots]
Swing by lot 2.5 at three days and 3.6 at a week (line +0.4). Chance in 23 months: 25 and 27 of 100 at 2024's strength, 10 and 12 at half. No form I tried passes 39. The handbook (section 4, point 5) asks for a reason under 50. **This is the firmest ground for the stop and should stand first.**

**4. The scaling by year is the one choice that could understate much.** [C, `skeptic/r07_swing_seeds.py`]
18.9 bp for 2024 is the spot share put on perpetuals; the perpetual spread by year is not on record. Had perpetuals kept the spot figure of 23.5: headline **1.13** instead of 0.89, line 0 at three days 1.75, +0.4 at three days 2.23, at a week 3.43. The page names the scaling but not this range. *Settle:* one line; the figure itself would need a new count on stored 2024 data.

**5. FIRST4 = 0.231 does not understate.** [C] It gives the day ranking 4.4 bp in the first four hours of 2024. The trees fitted *for* four hours have 2.9 by the same scaling (6.1 bp on perpetuals, 4.3 of 9.0). A day ranking is unlikely to beat them there, so 17% is nearer the truth. Adding the four-hour trees as a third clock brings nothing: 0.76, 1.41, 1.85 at 1, 3, 7 days.

**6. Straight line, small coins, short side: the objection fails.** [C, `skeptic/r07_ceiling_second_way.py`, part C]
The money that waits lies in the third with the widest half-spread to 33 to 35%, all trades to 32%; half of it are buys. (Half-spread stands in for size.) Weighting small coins 1.5 times changes nothing. With the published fifths (+15.1 and -24.2; the three middle ones are my assumption) the gain *falls*: 1.38 to 1.04 at three days, 0.75 to 0.56 at one.

**7. Natural forms left out** [C]

| Form | 2024 | half | Why it does not save the idea |
|---|---|---|---|
| Wait until the day ranking agrees | 1.7 to 2.7 | 0.7 to 1.2 | findings 2 and 3 |
| **Choose the week's fifths by week rank + half the day rank, hold seven days** | 2.9, less 0.4 for more trading | 0.5, less 0.4 | the strongest rival; but it is a third version of the ranking, which the charter bars on 2022 to 2026 |
| Close and reopen held coins when the day ranking pays for it | 6.0, less 9.8 of cost | 0.3, less 9.8 | dead |
| Band of 0.25% of the account round each coin | 7.4, less 4.8 | 3.7, less 4.8 | needs 15% more money, negative at half |
| The page's wider form at 4.5 instead of 6.6 bp | 1.5 | below 0 | the page prices it at 6.6 only |

The second row deserves a sentence on the page: closed by rule, not by arithmetic.

**8. The code: no error that changes a figure.** [R, C] `timed` waits exactly `longest` steps; growth of a waiting change inherits its age (slightly unkind). `difference` pairs price, funding and cost correctly. `early` still subtracts parts already lost by the stop (few). The lots match in number and length: traded 0.155 and 0.155, away 0.026 and 0.025 at one day; at three days lots are away 8 to 15% less, since real disagreement fades more slowly than their one-step memory. Swing with three other seeds: 0.94, 0.89, 1.00 (single lots 0.74 to 1.24), so 1.0 holds. The chances (1.5 and 1.8 points; 44, 33, 13) are right.

**9. Words.**
- *Yesterday's price move, "an eighth of the gain":* the figures 4.7 and 38 are right, but it is the weakest rival in the file. Top traders against all has 19.4 and few accounts long 18.7, half of the trees (`recheck/simple.csv`). And the gain is not in proportion to the spread: half the spread leaves 44%.
- *A17:* that a read would not be blind is right. "Passed could not be given" is too strong: `ml_coin_week_rank_v2` is itself a second version that stands for its line (`config/passed.yaml`, P1). Write "not beside the week book".
- *Section 6:* 0.6 and 1.0 hours are the estimate in `models-r02_quant_build.md`, line 120, not "the times of the first read". Ridge and trees stand there with 2 minutes.
- *"The arithmetic is kind on purpose":* true for four hours and ageing, untrue for the choice of settings.

*Counted:* 25 lax settings, 9 of the page's shapes, 24 bands, 3 overlays, 4 mixed rankings, all arithmetic. None is a proposal. I did not check how the published spreads were made, nor whether the medians and orders in section 2 are right beyond the table.

**Stands with these limits:** stop, no test, years stay unread. The reason is "too small to be seen, and gone at half strength", not "no form reaches 2".
