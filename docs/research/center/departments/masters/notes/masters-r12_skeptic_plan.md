# masters-r12: the skeptic on the workshop and the plan (1 January 2027)

Attacked: draft 1 of [`masters-r12_plan.md`](masters-r12_plan.md), the bench (`r12_lab.py`, `r12_w1.py` to `r12_w9.py`) and, read only, the new `r12_rule.py` (it appeared while I worked). Everything I computed uses the output of `r12_door.py` and nothing else. No price of a withheld good, a closed year or 2015 on was read. Marks: **[C]** computed, **[R]** read, **[S]** suspected or from memory.

**Verdict: stands with these limits. The first check may be opened after repairs 1 to 3.** I could not destroy the workshop figure. What must be repaired is the calendar of the reports before 2000, the costs of the early years, and wording.

## Faults, worst first

**1. Before 2000 the report was probably not weekly [S], and the store takes it as weekly [R].**
From memory, the regulator's page "About the COT Reports" says: every two weeks from 1992, weekly only from 2000. The network was closed to me, so this is not checked. `cot_available` in `scripts/nl/data/build_xasset.py` cites that page for its frequencies, but gives every weekly count of 1992 to 1999 a print after three business days. `docs/research/next-level/data/futures_proxies.md` says the rule dates "were not verified one by one". If I am right, about half of the reports in 4 of 11 learning years (1993, 1996, 1998, 1999) and 3 of 11 closed years (1994, 1995, 1997, perhaps part of 2000) were used at least a week before anybody had them.

| Workshop, with rolls [C] | All years: gross ratio | net ratio | 1993-1999 only: net ratio |
|---|---|---|---|
| As in the plan | 1.31 | 1.18 | 1.57 |
| Every second report a week late (two ways to pair) | 1.20 / 1.26 | 1.08 / 1.15 | 1.28 / 1.48 |
| Every report before 2000 a week late | 1.16 | 1.04 | 1.16 |
| Every second report never printed | 1.02 / 0.96 | 0.92 / 0.86 | 0.82 / 0.64 |
| Years from 2002 on alone | 1.09 | 0.97 | - |

It does not kill the figure, but it flatters the best years. *To settle:* read that page (day weekly printing began; whether the week between was printed at all), then set `available` before the closed part is opened.

**2. Costs of the early years are charged at today's prices [C].**
`round_trip_bp` is ticks over today's contract value. The same ticks in 1998-99 were 3.9 times as many basis points in crude, 5.2 in heating oil, 6.2 in copper, 1.8 in corn. At the price of the day the workshop's cost is 3.6% a year, not 1.6% (4.9% before 2000), and the net ratio 1.03, not 1.18. With the factors 3 and 2 on top: cost 10.0%, net ratio 0.53. So for oils and copper in the late nineties the plan's "upper end" (3 times) is less than the same ticks cost at the price of the day: no upper end. Line 3 as written tests little.

**3. Lines 2a and 3 of the first check hardly test anything; the draws by lot carry it [C].** See the table below. Line 3 is met whenever line 1 is, as long as the swing is above about 6.5% (arithmetic: net 0.4 plus cost of 1.6% less upper cost of 4.2%). "Ahead of the past move alone" is met by 53 to 64 in 100 rules whose positions are worthless.

**4. Things that can be read in two ways [R].**
- *Late prints.* Two counts share a day of print in October and November 2013, a closed year. `book` in `r12_w4.py` overwrites one of them; `r12_rule.py` puts on both and drops two older parts. The plan is silent.
- *A week without a part:* on which day does its empty place push out an older part? `r12_rule.py` chose "the first day anything trades". The plan does not say.
- *"The shares stay as they are"*: fixed weights or fixed contracts. No matter for the result: 1.31 or 1.30 [C].
- *"Ahead by more than its error"* in the one test: gain or ratio, before or after cost, one error or two? `r12_rule.py` reads gain after cost, one error.
- *Usual size:* the plan uses all reports since October 1992, the bench only learning years. The plan's reading gives slightly more (1.31 against 1.21, scale known at the time in both mine and the plan).

**5. Part two cannot say no, and starts late.** A rule with a true ratio of 0 passes "not more than one error below zero" in about 84 of 100 cases (arithmetic). "Else the head decides" is no line. Before September 1995 it has exactly 8 goods (Kansas wheat starts then, `masters-r12_ground.txt`), the least allowed: one good missing empties the week.

**6. Few goods carry it [C].** In 358 of 539 weeks a side holds two goods. Without the three oils the gross ratio is 0.69 and the net 0.59; the oils bring 8.0 of 16.8 points. Without corn 0.73 net. In the book of 20 goods the oils weigh less, so expect less.

**7. Small faults without weight.**
- In `rows` of `r12_lab.py` a late December report is filled in the next *learning* year, up to two years later (124 rows, for example 28 December 1993 on 2 January 1996). Without them 1.22 instead of 1.21 [C].
- `trials.csv`: all eight rows carry 16:52 to 16:53, so they were written in one go. Order of looks cannot be checked. That the mark `thin` was set before any book cannot be checked either: the cost file is not committed and has the same minute (17:50:05) as `r12_w1.py` and `r12_w3.py` [R].
- `net` in the round's text leaves rolls out; they cost 0.4 points a year [C].

## 1. Can the workshop figure be destroyed?

Rebuilt in my own lines from the plan's words (scale known at the time, usual size from all reports): **16.8% gross, ratio 1.31; 15.2% and 1.18 after cost and rolls.** The lead's 1.12 and 1.02 are confirmed and a little low. All [C]:

| Attack | Gross | Net with rolls |
|---|---|---|
| Filled 1, 2, 3, 5 trading days later | 1.16, 1.13, 1.24, 0.83 | 1.04, 1.01, 1.12, 0.70 |
| Upper cost of the plan, with rolls | 1.31 | 0.98 |
| Raw change, not over its usual size | 1.15 | 1.05 (rolls out) |
| Funds' change in place of hedgers' | 0.99 | 0.89 (rolls out) |
| 1993-1999 / 2002-2014 | 1.69 / 1.09 | 1.59 / 1.00 (rolls out) |

- Without the 5 best weeks 13.0% a year is left of 15.6, without the 20 best 6.3% (rolls out). The best weeks are spread over 1993, 1999, 2006, 2012 and 2014.
- One year of eleven is below zero (2002, -5.2%).
- By side: long +17.8%, short -1.0%; the mean of all goods made 7.5%. So both sides beat the mean (about 10 and 6.5 points), but the shorts earned no money.
- No look into the future in `rows`, `book`, the joins or the fill. Prices are last samples, not settlements, but filling one to three days later keeps the gain, so it is not made of stale closes. The gain of a new part on the first day after the fill is 8.8 bp (t 1.3).

## 2. Is the positions part real?

In the workshop, yes [C].
- The lead's draws are fair: middle 0.51, 95 in 100 at 0.88, none of 200 as good.
- **A harder one** keeps each good's own rest, its memory and its ties to its neighbours, and moves whole weeks in time. Middle 0.43, 90 in 100 at 0.82, best of 200 1.05, none as good as 1.31. Same answer, so either may be used.
- "Sum" does profit from arithmetic: the book on hedgers' change alone earns nothing (-0.02) but runs against the book on past price, and half of each already gives 0.84 against 0.82. The step from 0.84 to 1.31 is not arithmetic.
- After the past-price book 12.1 points a year are left (t 3.4). The lead in gain over past price alone is only 5.0 points with an error of 4.6.
- **Chosen after the fact:** the sum was formed after the table of thirds had been seen in the same rows, among some 230 forms. The t values above are therefore too high. Only the closed part can say how much.

## 3. Trend or carry in another coat?

Not carry: weight 0.11, 15.9 points left (t 4.2). Trend of 60 days: weight 0.22, 14.0 left (t 3.8). With trend, curve and all goods together 13.2 left (t 3.6); with past price as well 10.8 (t 3.1) [C]. But one of the two parts **is** a trend of one week, and it alone makes 0.82 of the 1.31. The owner closed trend. The honest name is "one-week trend, cleaned by positions".
What would show it in the first check: the weekly gain of the book set against the books of past move, 250-day trend, curve and the mean of all goods. If what is left over is not above zero by one error, it is trend. `r12_rule.py` prints these books side by side but not what is left over.

## 4. The lines, counted

My weekly gains, blocks of 8 weeks, 4,000 draws, 11 and 7 years, upper cost 4.2% a year [C]. "Positions" = half of the gain is owed to them, as in the workshop; "none" = a draw by lot does as well.

| True net ratio | First check, positions none | First check, positions half | The one test (swing 13.7%) | The one test (swing 10%) |
|---|---|---|---|---|
| 0 | 3% | 4% | 1% | 1% |
| 0.3 | 8% | 20% | 5% | 3% |
| 0.5 | 10% | **40%** | 13% | 10% |
| 0.8 | 10% | **67%** | **36%** | 31% |
| 1.1 | 11% | 85% | 63% | 59% |

- **First check: sensible.** It lets a worthless rule through in 3 to 4 of 100. At a true 0.5 line 1 alone passes 58, the draws by lot 47.
- **The one test is close to a coin with a bad side.** At the lead's own expectation (half of 0.8, about 0.4) it passes in roughly one of ten. Hardest lines at a true 0.8: 4% a year (69), 0.7 (56), ahead of past price (54).
- **The 4% line depends on the swing.** 8% on one unit a side is a ratio of 0.58 at a swing of 13.7% and 0.8 at 10%. Twenty goods with five a side will swing less than the workshop's two or three (my guess 9 to 11% [S]). Then it, and not 0.7, is the line that binds.
- These lines are the head's. My remark is on the words: a miss at the one test must be called "not shown", not "against", and that should be written before.

## 5. What I would change before the closed part is opened

1. **Settle the calendar before 2000** on the regulator's page and use the later date. If the page cannot be read, take every report before 2000 a week later. Reason: fault 1, a possible look ahead in 3 to 4 of the 11 years that decide.
2. **Charge ticks and fee over the contract's price of that day,** rolls included, as the main cost. Reason: fault 2. Keep factors 3 and 2 for the upper end, so that line 3 becomes a real line.
3. **Close the wording** of fault 4, print what is left over after past move, trend and curve, and say of part two that it decides nothing. Reason: no reading may be picked after the figure is seen.

None of the three was chosen because it gives a better figure; 1 and 2 make it worse.

## Count

About 55 forms computed here, all attacks on the finished rule or its comparisons, none handed on as a better variant. Programs: `own.py`, `a1.py` to `a5.py` in the session's scratch folder `ma12/skeptic`.

**stands with these limits**
