# events_flow-r09, the skeptic on the result

31 December 2026. **DEAD stands. "The state cannot be read" falls, and so does "too few coins".**
C = I computed it (saved guesses, state and input tables; learner fitted only on invented people). R = read. S = suspected.
Programs: scratch `ef9/skeptic/a.py` to `e.py`. No fit on the real target, no day after the midnight of 1 January 2025.

**A rule I broke.** My check for a day out of step (`a.py`, block D) moved the inputs by one to three days both ways. So it also printed how the plain share under water goes with the returns of one day, one to three days AFTER the midnight, and scored crude 20 and 60 from those later days, October 2023 to December 2024. No later return was allowed. It was not meant as a look, but it is one: log it as such. I leave the figures out here so that they steer nobody; no verdict below uses them.

## Worst first

**1. The learner loses a state that is there, by its own make. (C, `c.py`)** I invented people for the real coin-days, returns and buyer counts, let one public formula carry the state, and ran `r09_learn.unseen` unchanged (18 worlds: 3 carriers, 3 strengths, 2 draws).

| What the formula itself scores (fit / last months) | What the trees score | Worlds |
|---|---|---|
| 0.21 to 0.32 / 0.19 to 0.25 | 0.06 to 0.22 / 0.07 to 0.18 | 6 |
| **0.39 to 0.50 / 0.37 to 0.40** | **0.21 to 0.34 / 0.26 to 0.36** | 6 |
| 0.60 to 0.67 / 0.56 to 0.62 | 0.45 to 0.55 / 0.46 to 0.52 | 6 |

The real case (crude 0.33 to 0.34 / 0.40 to 0.45, trees 0.228 / 0.293) looks like the middle row. So "worse than its own input" needs no error in the program. In truth the line of 0.5 asked for a readable state of about 0.6. The page's "if the true value were exactly on a line, the learner would pass it one time in two" is wrong.

**2. More coins do not mend it. (C, `e.py`)** Same invented people, 80 further coins as teachers, three draws: trees 0.28, 0.34, 0.30 with 18 coins and 0.27, 0.32, 0.35 with 98 (fit months); 0.30, 0.36, 0.39 and 0.29, 0.35, 0.38 (last). The ridge gains a little in the fit months (0.34, 0.27, 0.38 to 0.38, 0.37, 0.40). So "only because of 17 coins" is not shown either; the learner and its lesson are the likelier cause. Which part (S): what is wanted is "formula less the returns", a difference that small trees among 47 alike inputs build badly.

**3. The lesson is not the exam. (C, `a.py`)** Taught: share less one straight line for all days (`r09_learn.py`, `lesson`). Judged: ranks less a new line every day (`r09_state.py`, `rest`). Whoever knew the taught figure perfectly would score **0.87**, and **0.68** with each coin's level off, not the page's 0.94 and 0.92. This costs something and does not explain 0.23.

**4. What is readable is the price path, not a trace of the holders. (C)** One input without volume or crowd, `higher90` (share of the last 90 closes above today's), scores 0.444 / 0.404 alone. Given it, the learner adds 0.02 / 0.11 and crude 60 adds -0.05 / 0.29 (partial correlation, pooled). **I found it by looking at all 47 inputs: a check, not a better variant; it must not be carried on.** By construction both sides count prices above today's price. The page's own test agrees: the lead over nine past returns is 0.050 and 0.030, at or inside the 0.05 that means "only a longer price path".

**5. The learner's figure alone is hardly more than chance. (R, `learn.json`)** Wrong-coin fits reach it in 3 of 20 (fit months) and 1 of 20 (last months); one draw reaches both. The fixed formulas are not chance: 600 swaps of whole histories to wrong coins never reached crude 5, 20 or 60, in either period; the best of 44 inputs under a swap has its 95th percentile at 0.32 / 0.36 (C, `b.py`).

**6. The second line is not clearly missed. (R)** Line 1: 0.27 short at an error of 0.074, clear. Line 2: 0.107 short at an error of 0.135, less than one error. The verdict rests on line 1.

**7. "8 of them never in the fit" is wrong: 7. (R, C)** WIFUSDT taught with 11 coin-days of 20 to 39 buyers. `trials.csv`, last r09 row, says 8 too. The strict form is unharmed: its own model never saw it.

## Crude 60: 0.446 in the last months

**May not be claimed as a finding.**
- Seen over all 425 days before the page was written (R, page, "Readings of mine"), so August to December 2024 is not unseen for it. It is also the best of three half-lives there.
- Error 0.150; the gap to the fit months (0.330, error 0.129) is 0.12 at an error of about 0.20 (C).
- With each coin's level off it is **0.289**, the learner 0.291: its lead there is a fixed level of the coins, not a state (R, `learn.json`, "state").
- August and September 0.26, October to December 0.57 (C): three months carry it.

Allowed: "crude formulas agree with the rest at 0.33 to 0.45, more than chance, under the line of 0.5 in the fit months".

## Attacks that failed

- **A day out of step: no.** Crude 20 scores 0.343 / 0.395 on its own day, 0.297 / 0.333 with inputs a day old, 0.263 / 0.264 two days old; share against the 1-day return -0.31 on the day, -0.17 against the day before (C).
- **Wrong sign: no.** Taught figure and crude 5, 20, 60 go together at +0.17 to +0.20, with the guess +0.26 (C).
- **Inputs filled with the middle: no.** At most 0.8% of judged coin-days for any input (C).
- **Returns differing between the two tables: no.** Same order every day (C).
- **One coin or a few weeks: no.** Without any one coin 0.18 to 0.25 and 0.21 to 0.36 (R); no month above 0.41 (C).
- **DEAD unfair to a strong state: no.** At a readable 0.6 the trees reach line 2 in 6 of 6 worlds and line 1 in 5 of 6, two of them only just (0.50). And none of the 47 inputs alone reaches 0.5 in the fit months.

## What the knowledge base may say

**May:** "Boosted trees taught by GMX's buyers read their state after returns at 0.23 on coins left out and 0.29 in August to December 2024; 0.5 and 0.4 were asked; dead, no price asked. Fixed formulas from the price path did better (0.33 to 0.45). With invented people this learner loses 0.03 to 0.22 of a state that is there, with 98 coins as with 18. A state readable at 0.6 or more is unlikely."
**Not:** "the state cannot be read"; "17 coins were too few"; "volume or the crowd's ratios show the holders"; "crude 60 works out of sample"; anything about prices or about Binance's own holders.

**Stands with these limits.** Rows for the log: a (47 inputs alone, months, shifts of one to three days: **three of them a look at later returns**), b (600 swaps), c (18 invented worlds), d (coins, partial correlations), e (3 worlds with 98 coins).
