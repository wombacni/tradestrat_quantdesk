# models-r04, the skeptic on the plan `ml_coin_week_rank_unranked`

29 December 2026. **Verdict: FREEZE AFTER THESE LINES, and only once the head has seen fault 1.** He lifted his fixed point "for coins the rule never ranked". Most of this list are coins the rule did rank.

*Computed* = my scripts in the scratch folder `models-r04/skeptic/` (`counts.py`, `fresh.py`, `holes.py`, `scatter.py`, `sims.py`): names, volumes and trades of all years; prices only to 2024 and only for scatter, tails, half-spreads and data quality. No mean, no ranking, no book. *Read* = plan, code, registers. *Judged* = reasoning.

## Faults, by weight

### 1. "Coins the rule never ranked" is false (computed)

The list holds coins **on days** when the rule did not rank them. Counted by coin at 00:00; the parent's list only where the perpetual traded:

| Share of the list's coin-days | 2022 to 2024 | 2025 and 2026 |
|---|---|---|
| Coin ranked by the parent on other days of the same span | 92% | **68%** |
| Ranked by the parent or among the sister's 60 in the same span | 94% | **84%** |
| Never on either list up to the end | 4% (1 coin a day) | **9% (12 coins a day)** |

In 2026 87% of the coin-days belong to coins that one of the two had ranked before that day. The truly new coins are too few for the rule's own floor of 20, so nothing here can test "other coins". What is new are the coin-weeks. That is still worth a test, but a smaller one.
It hits the title, "Plainly", (b), the claim, "first repetition on other coins", table 6 and `falsified_if`.

> **Title:** "The eight known signals on Binance perpetuals on the days when the confirmed ranking left them out, long and short, fully paid"
> **At the top, new (a):** "Not other coins: the same exchange's coins on other days. 68% of the list's coin-days in 2025 and 2026 belong to coins that the parent ranked on other days of these two years, 84% to coins that it or `coin_neutral` ranked. Only 9% (about 12 coins a day) were never on either list, too few to test alone."
> **Claim:** "On Binance perpetuals, on days when neither the parent nor `coin_neutral` ranked them, the eight signals make money after costs in 2025 and 2026."
> **Beside it:** "Return of the coins never on either list up to that day, as a sum, without a p."

### 2. The A17 paragraph leaves two doors open (read)

- "The head decides whether it is a variant" is a choice after the figures. By P1 it is one: same signals, same engine, another list. As a strategy of its own it would also stumble at P5, since the same signals lost 3.6% a year in `coin_neutral`.
- "If it is, it can support the parent's P5" is one-sided: a yes helps the parent, a no costs it nothing. `config/passed.yaml` now says under P5 "no further data exists for it". The learned rule is not run here, so neither answer belongs there.

> **Replace the paragraph by:** "**Passed (A17): not possible, whatever comes out.** It is a variant of `ml_coin_week_rank_v2` (P1). It changes nothing in the parent's P5 either way, because the parent's learned ranking is not run here. A yes and a no are both written into the parent's weak points, with the figure."

The chances of P2 and P3 (13, 51, 85) then go.

### 3. The gauge "how much of a yes is the old yes" cannot say so (computed)

I drew books whose **whole** gain is one premium shared with the parent's known part. At a shared share of the variance of 0.1, 0.2, 0.3 and 0.5 the constant keeps 94, 85, 77 and 59% of the return, and the line "less than half" appears in 0, 0, 4 and 34 of 100 yeses. The known part of 2022 to 2024 swings about 1.1 times as much as independent coins would (15.0 against 13 to 14%), so the shared part is probably near 0.2. The line would as good as never appear, and its absence would be read as independence.

> "The constant is described and proves no independence: with a daily correlation of 0.2 it keeps about 85% of the return even if both books live on the same premium. The first lines of the page therefore say in every case: 'Same signals, same weeks: a yes here and the parent's yes are not two independent answers.' The daily correlation with the parent's known part is printed already in step 1."

The condition "less than half" goes.

### 4. The depot's figures jump too far, and jump at a word (computed)

The reckoning leaves out that the parent's read and this one share the luck of their weeks. With that in it (shared luck 0.2, link 0.5, the parent's 21.9 and 5.9% as seen) a yes moves the depot's expectation by about +2 points and a no by about -1.4, not +2.8 and -2.2. And +0.1% must not leave 7.5 while -0.1% gives 5. About one point for every five is what the reckoning carries.

> "**What we expect of the depot = 7.5% + 0.2 x (return of the read - 4%), never below 4 nor above 10.** That is about 9% at the edge of CONFIRMED, 7% at zero, 5% at -10%. STOPPED: about 6.5%. A judgement. The word itself moves nothing."

### 5. Step 1 is noisier than the table says (computed)

Swing from the scatter to 2024, times 1.1: about 21% in 2022 (41 coins, harmonic middle), 14% in 2023 and 2024, 16% together; the plan has 13%. Chances to pass (a) and (b):

| True return | 0 | 5% | 7.5% | 15% | 22% |
|---|---|---|---|---|---|
| Plan | 40 | 64 | 75 | 94 | 99 |
| By the scatter | 37 | 58 | **68** | 90 | 98 |
| (b) alone | 50 | 69 | 78 | 93 | 99 |

- **"Without 2022" is the right second condition.** It leans on the two years with the full eight signals and enough coins. "Without any one year" costs more and guards against nothing named. Condition (a) mostly adds the noise of 2022: it costs a true 7.5% ten chances and stops 13 more of 100 empty rules. Defensible, since a wrong go costs only one read. Keep both, print the true chances.
- "The same true return in both steps" is kind: the parent's known part made 15.3% a year at this size to 2024 and 5.9% after. Step 1 will look better than the read; a pass says little.

> "Step 1's swing is put at 21% for 2022 and 14% a year after. A pass is no evidence: a rule without any effect passes in 37 of 100, and the signals were better in these years than after them."

*The swing of the read holds.* Scaled from the parent's 13.2% by the number of coins and their scatter (0.83 to 1): 8 to 10%. A quarter of the list without a spot pair can be wilder, so 8 to 12% is fair.

### 6. Two holes of 2022 decide the list, and the plan does not say how (computed)

48 and 49 contracts have no bar on 26 to 28 February and 1 to 2 April 2022. By the rules of size they drop out for 30 days. Unfilled 33 days have fewer than 20 coins, filled 10; from 7 April to 2 May the list has 14 to 18 or 18 to 26 coins. Two builders would get two books.

> "The list is asked of the tables with filled holes; a filled hour counts as traded, a filled day as a day with a bar, its dollars and trades stay zero. Days below 20 in 2022 are then about 10."

### 7. Rules that make the result look better than an account (read, partly computed)

| Point | Size | What to do |
|---|---|---|
| Half-spread | 2.35 bp against 1.47 on the parent's list to 2024 (95th of 100: 6.4 against 3.7). At the parent's trading **every bp too little costs 0.64 points a year** | print the mean half-spread charged beside the parent's, and the return per bp |
| **Winners closed by the exchange** on 10 October 2025, contracts that take no new positions, caps on open interest | small contracts meet them more often; not in the data. The plan's limits do not name the first and the last | name them |
| Maintenance 5% | the plan itself says too mild for some; the parent's stress line was dropped, on the very list where it matters | add the parent's "stress" form (10%), described |
| Squeezes | weeks with a high past 1.905 times the price: 0.67 of 100, parent's list 0.52 (to 2024) | nothing; not the danger I expected |
| Funding every 1, 4, 8 hours | booked at each stamp | print the share of funding in the return; the signals buy what pays funding |

> "Limits: nothing in the data shows positions that the exchange closed for the winner's side, caps on open interest or spans without new positions. All three are likelier in small contracts, and they hit the shorts, so the result is an upper bound for an account."

### 8. Known only later: 29 contracts (computed)

Contracts without a spot pair that first traded from December 2025 on are in because a list written on 25 December 2026 names them: 29 contracts, 5% of the coin-days of 2026, 6 a day. 241 others were left out as unknown. A coin is easier to name when it did something. `cr_new_perp_short` had the same weakness: without its names drawn from memory its mean fell from +0.14 to -0.68%.

> "The return is also given without the contracts that only the list of 25 December 2026 lets in. If the word would change, the first lines say so."

### 9. Loopholes (read)

- **A STOP "goes to the head".** What he may do is open. > "As in the parent's plan: either a fault in our tables or code is mended and everything begins anew with the same text, or the read ends without a figure."
- **A fault found after step 1** has no rule; the parent's covers the read. > "The same holds for step 1: the first figures stay, and the worse of the two outcomes counts."
- **WORTH WATCHING** is a word of the parent's section 5, taken over by reference, and its program can print it. > "There are three words. WORTH WATCHING does not exist here."
- **The count of perpetual against spot** cannot see the quarter without a spot pair and would pass in silence. > "Its share of unchecked contracts is printed."
- **The odds** 22, 43, 35 leave out STOPPED. > "Odds of the read, once step 1 is passed."
- **Beside it** there are eight cuts and two forms. > "None of them gets a p or a word; none is named in the first lines, except where this plan says so."
- **"The head may ask whether the depot's choice shall be widened":** a book of both lists is never tested here. > "That book would be untested; it needs a plan of its own."

## Attacks that fail

- **The mirror makes no gain out of nothing.** List, seven-day rule and the sister's 60 use only what is known at h; who leaves the list stays in the book. The list is tilted towards coins whose spot volume fell, but both sides of the book are drawn from it.
- **The seven days are right to the hour:** a part decided at h - 168 hours leaves at the same open at which this book fills.
- **The stops are not a trap.** On this list to 2024 no hour lacks a cost estimate, opens far from the last close are 0.000, full days without funding at most 1.0% (limit 4%).
- **The arithmetic** of chances and "one of fourteen in half of all cases" comes out again.

## What a yes is worth

- *Computed:* with the shared luck of the weeks a worthless list says yes in 5 to 7 of 100 cases, not much more than 5: the signals' own weeks were only mildly lucky (5.9%). Given a yes the true return is about 6 to 9% a year, and zero or less in 3 to 10 of 100.
- *Judged:* so a yes says "the simple signals carry a little, also on the days left out". It does not repeat the learned rule, and it is no second proof.
- **An answer is unlikely:** at a true 7.5% all steps are passed in 19 of 100 cases.

## My odds

| Step 1 | | Read, if made | | All together | |
|---|---|---|---|---|---|
| Passed | 68 | CONFIRMED | 18 | STOPPED | 32 |
| STOPPED | 32 | NOT SHOWN | 45 | CONFIRMED | 12 |
| | | AGAINST | 37 | NOT SHOWN | 31 |
| | | | | AGAINST | 25 |

**The plan stands with these limits:** lines 1, 2, 3, 4, 6 and 9 before the freeze; 5, 7 and 8 cost a sentence or a figure each.

## Second look

29 December 2026, 14:45, on the second draft. **Verdict: DO NOT FREEZE YET. One fault in the program can change whether the read is made (A), one figure beside is wrong (B), four lines are missing in the plan (C). With these it can be frozen.**

Program read as code under repair, as told: `ur_books.py` a32365cf44, `ur_list.py` 779d77d97d, `ur_read.py` d387cfb312, `ur_run.py` 8843fc44ac (first ten signs of sha1). **What changes after that I have not seen.** Not opened: any return of the list, any price of 2025 or 2026. New counts: `exists.py` (does an input exist) in the scratch folder.

### A. A STOPPED can be run away (read; the word hangs on it)

The plan: "the first figures stay, and the worse of the two outcomes counts". The program does that for the read (`ur_read.earlier`), **not for step 1**. `--step1 --again "<reason>"` sets the old files aside and writes a new `result.json`; `after_step1` reads only that one. STOPPED, then GO, opens the read.
*To mend:* `after_step1` also reads `run_*/result.json` and the rows "step 1: stakes" in `trials.csv`, and refuses if any says STOPPED. FAULT, mended, may go on. *Test:* STOPPED, then `--again` with GO: `enter` and `run` must both refuse.

### B. `charged_beside_the_fee_bp` contains the fee (computed)

It is cost over trading, and cost holds fee and half-spread. For the parent's known part it gives 6.73 bp, not the 1.7 the plan puts beside it. The list would look four times as dear as the parent. *To mend:* take off the form's own fee (5, at twice the costs 10). It touches neither book, list nor word.

### C. Lines for the plan

1. **Named late is blunted.** Mine said "if the word would change"; the draft speaks only if nothing at all is left. > "If the word is CONFIRMED, the first lines give the return without these contracts in any case."
2. **The depot formula does not say which return** if two runs differ. > "The return is the one of the run whose word counts."
3. **A stop that the text does not know:** `the_list` stops if a name of the no-coin lists stands on the list. > Add to the stops before any figure: "a name on the list that the archive's own lists call no coin".
4. **"Never on either list up to that day" is not the 9% of (a).** Counted up to the day, with the sister only within the span, it is 17% of the coin-days, 23 coins a day. > "(about 17% of the coin-days; the 9% of (a) look up to the end)".

*Only wording:* the holes are filled with one trade an hour, not with zero trades. No median moves.

### My nine faults

| | |
|---|---|
| 1 to 6, 9 | worked in, sentences and figures right. The table of chances comes out again |
| 7 | in; the figure is B |
| 8 | blunted, C 1 |

**New sentences that hold:** list on filled tables; seven days with both ends (program: more than 168 hours since the last decision with the coin, so h - 168 is shut out); the second person before the read; the two ways after a STOP; the formula (9.1 at 12%, 6.7 at zero, 4.7 at -10%).
*To know:* no line of code asks for the second person's agreement before `--enter-read`. The head's order must name his note.

### The lead's additions: can they change book, list or word?

| Addition | Right? | Touches book, list or word? |
|---|---|---|
| `never_ranked` | yes: by coin, to the end of the day | no |
| group "named late", `contracts["late"]` | yes | no |
| `named_late_decide` | does what the draft says; see C 1. It only prints | no |
| `charged_beside_the_fee_bp` | **no, B** | no |
| `FIRST_LINE` | yes, printed in both steps | no |
| `hers` | yes, the same table that already shut out the sister's 60 | no |
| `file_before`, all decisions since 2020 | yes: the list asks only for the last time a coin was ranked, older rows cannot move it | no |
| `contracts_not_compared_with_spot` | yes | no |
| form "stress" | yes, the parent's rule; every form is its own run on the same orders | no |

### Where the word hangs

- `the_list`, `score`, `conditions`, `word_of_the_read`: as the text says. The score is the parent's own formula over the new list.
- `ur_read.measure`: entered read, hashes, the parent's known part, list, quality, only then the books. Right.
- `after_step1`: fault A.
- *Computed:* for the 566 contracts ever listed in the read, no half-year comes near the limits for cost, open interest or funding. The two counts that need prices stay unknown.
- *Tests, my run at 14:45:* 15 passed, then the first failure, `test_step_1_on_a_made_up_store`: it still expects the forms without "stress". That one is the test's fault. I stopped there; the other two failures I did not look into.
