# models-r02, the skeptic on the read of `ml_coin_week_rank_v2`

29 December 2026. **Verdict: STANDS WITH THESE LIMITS.** I found no error, no look-ahead and no false price, and it is not a bet on falling coins. The word CONFIRMED is right by the frozen plan.
It is a thin yes: the p stays below 0.05 in most readings but moves up to 0.08, few coins decide, and it does not show that the learning did it.

The head's four further attacks (section near the end) change neither verdict nor word.

*Measured* = `scripts/research/center/models/skeptic/r02_read_*.py`. I rebuilt the stakes form, the rest book and the known part with the frozen functions; all three equal the saved daily series exactly. That proves the rebuild, not the code: the second person does that.
*Read* = plan, code, registers. *Judged* = reasoning. "Points" = percentage points of return a year. Intervals: weeks in blocks of four, 10,000 draws. "2022 to 2024" = the check of version 2, already seen.

## Findings, by weight

| | What is wrong or weak | Evidence | What it changes | What settles it |
|---|---|---|---|---|
| 1 | **The learning is not shown to add anything** | rest book 11.1%, p about 0.11, at or below zero in 13% of draws; main less known part +15.5 points, 95% -3.8 to +35.9 | the page may claim the form, not the learning | days to come |
| 2 | **The first line "the gain is the known signals" was missed by a hair:** rest 11.07, half of the form 10.96 | `v2_verdict.known_signals`; in 50% of draws the rest is below half | its absence says nothing; the page must say so | say it |
| 3 | **p 0.017 is the kindest reading** | mean coin taken out: p 0.030 (days), 0.046 (weeks); Bitcoin taken out too: 0.035, **0.081**; costs twice: 0.039 | four of five still pass, all are weaker | print beside the word |
| 4 | **Deflated Sharpe ratio 0.88, below the bar of 0.95** | 40 rows of the line with a ratio | criterion 4 fails; plan and A13 (2) owe this figure, `result.json` lacks it | page |
| 5 | **It lives on newly listed coins,** and which of them moves about. Coins whose first perpetual came within the span make 17.3 of 21.9 points (110 of 346 names); in 2022 to 2024 it was 14.9 of 18.4. By age: under a year +42.7 in 2025, +0.9 in 2026; older -15.4 and +15.2. Size classes changed sign | `r02_read_age.py`, `r02_read_last.py` | needs a steady flow of new listings; how the gain splits by age or size is no fact to build on | days to come |
| 6 | **Few coins decide.** Without the three best 9.5%, t 0.96; without the ten best below zero | `r02_read_carries.py` | normal for this kind of book (C), but the true error is wider than the p says | broad data |
| 7 | **2026 alone proves nothing:** 16.1%, t 1.13, on 34 to 55 coins, 22 to 32 effective positions | same | the book to come looks like 2026, not like 2025 | days to come |

## A. Is there an error? None found

- **Look-ahead in the inputs: none (measured).** I spoilt every value after 8 October 2025 and after 10 June 2026 and built the inputs again: 25 decisions each, 3,710 rows, 61 inputs. Changed: 0 inputs, 0 in eligibility, volatility, beta, size class, choice of perpetual.
- **Coins in the forecast file.** The list is drawn up with hindsight (`v2_tables.kept`, all of 2025 and 2026). Harmless: without the 40 (6) coins that first traded later nothing changes but rounding of beta (1e-7).
- **Fits.** *Read:* an outcome counts only if known 24 hours before the first decision (`walk.Window.seen`). *Measured:* the ranking in the first 14 days of January 2025 is high, 0.21, but within the usual 14-day range (-0.11 to 0.22); January 2026 0.10. No sign of a leak, no proof either: I made no fit again.
- **The 17 days** before 2025: 1.5 million inputs, 0 differ (read, `forecasts.json`).
- **False prices: none.** Forty largest coin-days: largest distance to spot 0.8 points, one without a spot price in my table (a renamed older series of the same coin). Over all positions perpetual less spot is worth -0.2 points.
- **Dead coins do not flatter.** 121 contracts stop during the read, 35 were ever held. Their last 14 days: -0.47 points, short side +0.04. Five positions (EOS, FTM, MKR, TON, VIDT; up to about 2% of the account each, two long, three short) were ended at a last close; the first four are coins that changed their name (from memory). A short closed there flatters nothing that can be seen. No notice of a delisting is used.
- **New contracts:** under 30 days old -0.5 points. The rule needs 30 days on spot.
- **Fills:** with 100,000 dollars the middle change is 47 dollars, 0.002% of the hour's volume. Half-spread charged 1.7 bp. *Filled a day later:* 23.3%, t 2.20. The result does not hang on the hour of the fill.
- **Funding:** 16 of 334,862 coin-days differ from the sister's panel, all on last days of contracts. Longs +4.6 points, shorts -4.0.
- **Break-off and restart: harmless.** One number, the memory allowed; ridge and trees of the first start were kept, no network had been finished, no outcome was seen. *Read;* the proof of equal results is the lead's.
- *Smallest order sizes are not modelled:* measured below, attack 5.

## B. Is it a bet on falling coins? No

| | 2022 to 2024 | Read |
|---|---|---|
| Mean coin a year | -1.5% | **-83.3%** |
| Net money, mean (lowest, highest) | 0.00 | 0.00 (-0.04, 0.09) |
| Slope on the mean coin, daily | -0.00 | -0.03 (t -2.4) |
| Slope in ups; in downs | 0.02; -0.02 | -0.03; -0.05 |
| Left after the mean coin | 18.4% (t 2.63) | **19.6% (t 1.88)** |
| Left after mean coin and Bitcoin, by weeks | 19.1% (t 2.66) | 15.2% (t 1.41) |
| Weeks by the mean coin, worst to best fifth, % a year | 35, 27, 10, 14, 9 | 67, 18, 20, -17, 17 |

- About 2 of 21.9 points are the falling market. By quarter the net beta stays between -0.00 and 0.02. Seven of eight quarters are above zero, also 2026Q3, when the mean coin rose 41%.
- **"Shorts won, longs lost" is the market, not the selection.** Half the money in the mean coin loses about 40 points. Against that both sides chose well: best fifth +48 bp a week over the mean of the ranked coins (-1 to 99), worst fifth +62 below it (25 to 99).
- *But the typical long is no better than the rest:* the middle coin of the best fifth leads by 10 bp (-20 to 40), that of the worst fifth by 35 (11 to 60). The long side lives on few coins.
- It does best when coins fall hard. A long rise of all coins has not been seen in the read.

## C. What carries it

**Coins.** ENA 6.2, TRUMP 3.7, GIGGLE 2.5 points. ENA was held on 686 of 692 days and earned nearly half of its gain in August 2026. **Three coins with 12.4 points are not unusual:** 98 weeks drawn from 2022 to 2024 give 11.4 in the middle, 12.4 or more in 39% of draws. The figure without the three best takes off one end only; without the three worst as well 14.0%.

| How far from chance | 95% interval of the return | At or below zero |
|---|---|---|
| Weeks in blocks of four | 1.6 to 42.1% | 1.6% |
| Coins drawn (330) | 0.2 to 46.0% | 2.4% |
| Both drawn (counts some chance twice, too wide) | -14 to 62% | 12% |

- **Against 400 random scores** that last as long as ours and are made neutral like ours: ours 113 bp a week, theirs 1 with a spread of 32, the best 91. So the ranking is no luck of the draw of coins. The test flatters, because random scores carry no common bet and ours does.
- **Time:** halves 30.5% and 13.4%. 16 of 23 months above zero; without October 2025 17.5%, without the three best months 11.8%. Ten best days 13.1 points, ten worst -12.2; without both 21.6%.
- **t by lags** 0 to 40: 2.02 to 2.32. The p does not hang on the choice of 10.
- **Age of the contract:** contracts under a year are 24% of the ranked coins, 42% of the worst fifth. They lost 122 bp a week more than older ones. That tilt is a fifth to a third of the spread between the fifths (at most a fifth in 2022 to 2024); the ranking is above zero inside both groups (0.036 and 0.019). The split 42.7 against -15.4 overstates it: young coins are mostly the short leg, old ones the long leg, in a falling market.
- **Stakes lost:** 15, 2.7 points; one coin (TUT, August 2026) -2.8% in a day. Largest net short 9.3% of the account.

## D. How much does it prove?

- **Deflated Sharpe ratio: 0.88** over the 40 rows with a ratio in `registry.csv` (26 of version 1, 14 of version 2, the ten of the read included); 0.91 over the 30 before the read. Counting the 334 rows of `crypto_models` too, 376 trials: 0.78. Harsh in one way: the form was fixed before the read, so nothing was chosen on these years. *`trials.csv` holds 64 rows of the line, with starts, proofs and rechecks.*
- **Other reads of these days** (`locked_reads.csv`): from January 2025 five on coins (`coin_neutral`, `coin_premia`, `coin_options`, this, `cr_new_perp_short`), two more on Bitcoin and Ether from 2023. On the same perpetuals and spot coins that is about 11 books. If none had anything, one of 11 would show p 0.017 or less in 17 of 100 cases, one of five reads in 8. **A p of 0.017 is then worth about 0.1 to 0.2.**
- **Belief before and after** (judged; true ratio 0.1, spread 0.5, as in the plan): after the read **0.56, spread 0.42**; zero or below 9%. At this swing about **7 to 8% a year**, not 22. The 11 in 100 was a fair price: such a belief gives a yes in 10 of 100 cases. One hit neither refutes nor confirms it.

| Criterion of `PROTOCOL.md` | | |
|---|---|---|
| 1 reason and published evidence | weak | the one outside paper named in the plan speaks against |
| 2 interval above zero; positive at double cost | yes | 0.36 to 2.22 (2022 to 2024), 0.33 to 2.94 (read); 14.3% and 18.3% |
| 3 adds something, t 2.0 (3.0 without published evidence) | open | 2.12 against zero, 1.88 after the mean coin; never 3.0 |
| 4 deflated ratio 0.95 | **no** | 0.88 |
| 5 same sign, half of the ratio | yes | 1.29 times |
| 6 other data | **no** | none |
| 7 forms, years, ten best days | yes | every form above zero; largest development year 43%; 7.6% and 9.0% left |
| 8 tradable at Alpaca | no | perpetuals: must be stated |
| 9 second person | open | under way |

Tier A is out. **Tier B hangs on 1 and 3, both doubtful. By the letter I read C; B only if the head accepts the weak evidence and says so.** A tier is no part of the word.

## E. Is it the learning?

| | Return | 2025; 2026 | At or below zero | Rank correlation 2025; 2026 |
|---|---|---|---|---|
| Main form | 21.9% | 27.3; 16.1% | 2% | 0.059; 0.029 |
| Rest book | 11.1% | 14.7; 7.2% | 13% | 0.039; 0.010 |
| Known part | 5.9% | 9.5; 2.0% | 25% | 0.045; 0.013 |

- Main form less known part: at or below zero in 6% of draws; regressed on it 18.0% are left (t 1.96), with the mean coin 16.8% (t 1.74). **Suggestive, not shown.** In 2022 to 2024 it was the same: +10 points, -11 to +30.
- Rest and known part move apart (daily correlation 0.01). **Much of the good ratio is two weak books added up.** The known part made +5.9% here, the same eight signals in `coin_neutral` -3.6%: other coins, weights and trading alone move the result by that much.
- **Did the rest come back?** By 2024 it had 0.008 and lost 17% (twice the size). Now 0.053, 0.005, 0.062, 0.036, 0.003, -0.010, 0.077, -0.062 by quarter. That is noise around a small number, 0.025 over all (0.001 to 0.046), not a return. Neither "faded for good" nor "recovered" is shown.
- The ranking fades here too: 0.107 in the first quarter, -0.033 in the last (two months). 2026 has half of 2025.

## F. Words

**May stand:** "This form made money after costs in the two years it had never been tried on: 21.9% a year, largest loss 11.1%, p 0.017." "The average coin fell hard (minus 83% a year, days added up); the book was neutral and hardly took part." "Both sides chose better than the average coin." "No error found."

**Too much, for it**
- "Learned models work on coins", "the edge is proven", "Sharpe ratio 1.6" as something to expect.
- "A blind test": others had read these coins and days before; only these forecasts were new.
- "The rest book makes half": 50.5%, with chance error far larger than the 0.5.
- "Better in large coins", "better with shared margin (49.7%)", "better at twice the size": none was the claim, none may be chosen now.
- "11% is the most it loses": one path. By chance alone 20% must be expected at some time (judged).

**Too much, against it**
- "Only shorts in a falling market": 2 of 22 points.
- "Three coins, so luck": usual for this kind of book.
- "It is the failed book again": daily correlation with `neutral` 0.30.
- "The p is worthless after so many reads": plan and form were fixed before.

**To the owner about money:** "On paper 25,000 dollars would have made about 5,500 a year. I would reckon with 1,000 to 2,500 and with one chance in ten that nothing is there. A fall of 5,000 on the way would be no surprise. It needs about 275 small orders a day, so only a program can hold it. No money on it now."

**Before anybody relies on it:** the unchanged rule on days to come, first set of forecasts stored before the outcome, new fit in January 2027 as the rule asks. *Chance of p 0.05 on the new days alone:* true ratio 0.5: 13% after one year, 17% after two; ratio 1.0: 26 and 41%; ratio 1.6: 49 and 75%. **So a year of the simulated book decides little;** it mainly tests orders, sizes and funding. December 2026 is unread, but 24 days say nothing.

## G. Against the frozen plan

1. The memory of the chip was set from outside the frozen code. Open, ordered, before any outcome. Belongs on the page.
2. The deflated Sharpe ratio that the plan promises is not in the result files.
3. The reader had written readings for the plan: named in his log, by design.
4. Nothing else found: days, costs, forms, order of the words and the two-day line are as written.

## Four attacks of the head

Added the same day on the head's order. **None changes the word. No fault found.** Scripts: `r02_read_sister.py`, `_names.py`, `_hand.py`, `_hold.py`. The head numbered the open points 1 to 5; so do I.

### 1. Why did the same eight signals lose in `coin_neutral` and gain here?

**Because they were held in another way, not because they are other signals (measured).** Her book by her own functions equals her saved series exactly. Our known score, made again from her panel, agrees with ours 1.0000 (00:00 and 12:00). So the inputs and the signals are the same in two programs.

| Step (points a year, 8 January 2025 to 30 November 2026) | Net | Price | Funding | Cost | Sharpe | 95% of the step |
|---|---|---|---|---|---|---|
| 1 her book (-3.6 and -0.27 over her own span) | -4.5 | 3.0 | 2.4 | 9.9 | -0.33 | |
| 2 one unit of money, not her risk target | -2.2 | 5.0 | 2.3 | 9.5 | -0.17 | -4 to 10 |
| 3 equal fifths, not her weights | -5.5 | -4.7 | 9.5 | 10.3 | -0.17 | -47 to 33 |
| **4 held seven days, not renewed daily** | **13.7** | 9.3 | 8.0 | **3.6** | 0.49 | -3 to 43 |
| 5 our coins, not her 60 | 19.8 | 23.0 | 0.6 | 3.9 | 1.26 | -34 to 56 |
| 6 our score: calm and beta taken out by rank | 8.8 | 8.6 | 4.5 | 4.3 | 0.78 | -29 to 8 |
| 7 six hours, netted, fixed units, stakes: **the known part** | 5.9 | 7.3 | 2.9 | 4.3 | 0.45 | -9 to 3 |

- **Of the 10.4 points between them, 5.6 are costs:** she traded 0.42 a day, ours 0.17. That part is real and lasting. The other 4.8 are price and funding, with an interval of -15.6 to 27.9 before costs: chance.
- The order of the steps changes their sizes; the largest one in this order is the holding time. Single steps swing by 20 points, though the signals are the same. **That is the warning for the main form too:** its 21.9% depends on the way it is held as much.
- *Would a fault sit in the main form?* I found none. Costs, funding and fills of the last step agree with hers when built by her functions (step 6 against 7: weekly correlation 0.93).
- Steps 2 to 6 are no books. Step 5 looks best and may not be chosen.
- *For E:* `coin_neutral` failed mostly through costs and construction, not because the signals were worth less than nothing: before costs both are weakly positive (0.39 and 0.77).

### 2. Did the universe use knowledge from later?

**No held name depended on it.**

| Decision made with later knowledge | Names in the book | Result |
|---|---|---|
| `not_a_coin`: ALL, RWUSD, KGST, U (first listed after 2024) | none | three have no perpetual, ALL has no spot pair: none could be held. The stable ones could at most have stood in the ranking of step 3 |
| Hand-made list of coins without spot | 0 of 346 | without a spot pair nothing is ranked |
| Perpetual kept because a spot pair came later | 70 names, +11.0 points | none was ranked earlier than 29 days after its first spot bar: at the decision the pair was known |
| Trimming by the volume of both years | none | taking later coins off the list changes no input (A) |
| Shares, metals, leveraged tokens, tokens ending in B | none | dropped by rule and list; from the names I see no coin dropped wrongly |

*Return without groups of names (taken out of the sum, nothing in their place):*

| Taken out | Names | Their points | Left | t |
|---|---|---|---|---|
| on the hand-made list of renames (AAVE, S, POL, A ...) | 10 | +2.0 | 19.9% | 1.96 |
| coins in several pieces | 18 | +3.4 | 18.5% | 1.82 |
| contract ended before the end | 34 | -2.2 | 24.1% | 2.34 |
| spot pair later than the perpetual | 70 | +11.0 | 10.9% | 1.09 |
| all four together | 118 | +11.1 | 10.8% | 1.17 |
| perpetual first listed in 2025 or 2026 | 110 | +17.3 | 4.6% | 0.47 |

- **The dead contracts cost the book; they do not flatter it.** The last two rows show no look-ahead but finding 5: the gain sits in new coins. They also take out mostly the short leg and leave a lopsided book, so they are bounds.
- *What cannot be known here:* gold tokens (PAXG, XAUT), USDC and USTC have spot and perpetual and were left out by list, in all years alike. Their files are not on the disk.

### 3. By hand from the raw files: everything agrees

Python's `zipfile` and `csv` alone. Four positions drawn by a seeded number (20261229) from all pieces closed on time:

| | Signal (UTC) | Fill, exit | Half-spread in, out (bp) | Stamps | Price | Funding |
|---|---|---|---|---|---|---|
| FET long | 2025-12-23 04:00, place 9 of 62 | 05:00, seven days later | 2.08, 2.20 | 21 | +2.31 | +0.49 |
| KAITO short | 2025-04-08 12:00, place 96 of 104 | 13:00 | 1.39, 1.32 | 42 | +12.36 | -0.03 |
| ADA long | 2026-07-24 00:00, place 7 of 35 | 01:00 | 3.01, 3.01 | 21 | +3.51 | +0.14 |
| TRUMP short | 2026-03-31 16:00, place 44 of 49 | 17:00 | 1.54, 1.68 | 42 | +11.08 | -0.97 |

Dollars for an account of 100,000 at the start. **By hand and engine: equal to the cent in all four,** opens and half-spreads equal as well (the spread rebuilt from 30 days of 5-minute bars). One forecast row each, stamped at the signal hour; the fill is a full hour later. *Limit:* the size of a part is the engine's own equity; the KAITO part came in with 85% because free money ran short, and that share I took over.
**60 drawn symbol-months** (40 perpetuals, 20 spot): 170,140 prices, 0 different; no hour missing or too many; perpetuals stamped in 13 digits, spot in 16, both read rightly.
*Not covered:* a fault in the exchange's own files.

### 4. Could the shorts and the best coins be held?

| | Net points | Days long, short | Funding | Largest order, share of the hour | Highest price over entry while short |
|---|---|---|---|---|---|
| ENA | +6.2 | 89 (+2.7), 592 (+3.5) | -0.07 | 0.015% | **1.84** |
| TRUMP | +3.7 | 4, 614 (+3.7) | -0.41 | 0.016% | 1.43 |
| GIGGLE | +2.5 | 0, 154 (+2.5) | +0.04 | 0.022% | 1.36 |

- Account of 25,000 dollars. Thinnest hour of a fill: 120,000 dollars traded (GIGGLE). No contract stood still for an hour while it was held short. Funding is small for all three. ENA was near its limit (about 1.90) and lost one small stake in July 2025. **ENA is not a short alone:** 2.7 points came from 89 days long.
- *What our data cannot say:* notices of delisting, spans in which a contract took no new positions, limits on open interest, raised margins. For contracts that ended, the last 14 days bring -0.5 points, so a ban there would not have hurt.

**10 October 2025** (hour ending 22:00: the middle coin fell to 39% of its price at the low). Shorts +8.4, longs -6.2 points in that hour; the day +3.5%.

| Exchange closes the shorts, longs stay | Ten best shorts | All 50 shorts | Over the read, points a year |
|---|---|---|---|
| at the hour's low | +11.4 | +21.1 | +6.0; +11.1 |
| at the hour's close | +1.7 | +3.7 | +0.9; +2.0 |
| **at the price before the fall (worst case)** | **-2.8** | **-4.7** | **-1.5; -2.5** |

(Points of the account, against what the positions really brought to their planned ends.) A closing at the low or the close would have helped; nobody may count on it. **In the worst case the read makes about 19.4% instead of 21.9%.** The word does not hang on that day.

### 5. Can he hold it with 25,000 dollars? By program yes, by hand no

| Account | Orders below the smallest allowed | Their share of the money traded |
|---|---|---|
| 5,000 | 84% | 60% |
| 10,000 | 53% | 21% |
| **25,000** | **31%** | **5%** |
| 50,000 | 23% | 2% |
| 100,000 | 13% | 1% |

- Smallest order: 5 dollars, ETH 20, BTC 100 and 50 from 14 April 2026 (excerpts, `models-r02_margin_rules.md`). Steps of the number of coins are not in it.
- **275 orders a day** (374 in 2025, 169 in 2026), the middle one 12 dollars; a quarter below 3, a twentieth above 34. About 74 positions at once, the middle one 207 dollars. Turnover 1.35 million dollars a year, fees and spread about 900.
- If a small change waits until it reaches the smallest order, positions lie 2.7% of the money away from the plan on average, and a quarter of the orders falls away. **At 25,000 dollars this is no obstacle; below 10,000 the book is another one.**
- *Fewer rounds a day,* from the first version in 2022 to 2024 only: each hour alone 1.28 to 1.41 against 1.38 for all six, cost the same (8.2 to 8.4 against 8.3 points). One round a day would send about a sixth as many rounds with orders about six times as large, at the same cost, but the result would hang on one hour. *That was at twice the size and is no choice for these years.*
- The exchange may restrict accounts that send very many small orders (freqtrade's documentation, same note): not testable here.

## Described checks on the read: 36, none a new version of the book

1 rebuild against the saved series; 2 return by coin; 3 largest coin-days against spot; 4 perpetual less spot over all positions; 5 last days of ended contracts; 6 return by age of the contract, three books, by year; 7 ranking and week inside the age groups; 8 size of fills, spread; 9 slope on mean coin and Bitcoin, days, weeks, ups, downs; 10 quarters with net money and net beta; 11 weeks by the mean coin; 12 each side against the coins' mean, mean and middle; 13 best and worst days; 14 months, halves; 15 t at other lags and by weeks, by year; 16 weeks and coins drawn; 17 without n best coins; 18 three coins against 2022 to 2024; 19 deflated ratio; 20 three books against each other, regressions; 21 ranking of the scores and the three learners by quarter, first weeks after a fit; 22 random scores; 23 a day later, costs twice; 24 size classes. *For the head:* 25 to 29 the five steps between her book and the known part; 30 coins first listed within the span, both spans; 31 return without five groups of names and all together; 32 four positions by hand; 33 drawn months against the tables; 34 the best and worst coins, held how; 35 bounds for 10 October; 36 orders by size of the account.
No figure here is a better variant to be used. The same checks were made on 2022 to 2024 where a comparison stands. No row was written into `trials.csv`: that is the lead's.

**stands with these limits**
