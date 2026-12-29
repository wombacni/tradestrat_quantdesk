# The skeptic on the plan `ma_gmx_follow`, before the freeze (29 December 2026)

**Verdict: freeze after repairs 1 to 5.** The benchmark and the arithmetic of the gate hold. Step A as written does not measure what was counted beforehand.

Computed with `scripts/research/center/masters/r02_skeptic_plan.py`: 440 made-up accounts that know nothing of later prices (random, always long, trend followers, buyers of dips, a mix, fixed side), hourly prices of eight coins 2021 to 2024, as they were and with blocks of 7 or 60 days dealt anew; real files only for counts, traits and scatter centred within months. "Error" is over the made-up accounts; prices as they were are **one** history. No gain of a real account was looked at, no row after 2024.

## Faults, worst first

**1. Step A uses a y that the count never measured, and it is a worse one.** *Computed.* Plan section 4: positions opened in the month, to their end, less the usual weights of all its days. `r02_follow_count.py`, `main`, takes `lead[a][0][d].sum()`: the daily lead of everything held.
- 48% of eligible accounts hold a position over the turn of the month, 7% hold one and open nothing new. The plan's y subtracts their usual weights and ignores the position they still hold.
- The two y agree only at a rank correlation of 0.76 (least month 0.63).
- With the share of longs the plan's y has a monthly rank correlation that scatters by **0.240**, the count's by 0.126. It partly ranks accounts by long or short.
- Section 8 rests on 0.09. At 0.24 a true 20% is stopped at A in 23 of 100 instead of 3, and no skill passes A in 31 of 100 instead of 10.
- **Repair:** y = sum of the daily leads of section 3, point 3, over the days of the month, old positions included. One definition for score and y.

**2. Without any skill step A does not centre on zero.** *Computed.* Same months as the plan (18 September 2023 to 11 December 2024), prices as they were, mean rank correlation, error 0.002 to 0.003:

| Made-up accounts | y of the plan | daily y (repair 1) | daily y, usual weights of 180 days |
|---|---|---|---|
| random | -0.012 | -0.003 | +0.016 |
| always long | -0.023 | -0.011 | +0.013 |
| mix | -0.024 | -0.017 | 0.000 |
| fixed side, trend, dip | -0.015 to -0.022 | -0.008 to -0.014 | +0.005 to +0.009 |

- With prices dealt anew it is -0.004 to -0.001 (blocks of 7 days) and -0.009 to -0.005 (60 days). *Suspected cause:* score and y share the usual weights of 28 days, and coins went on in one direction from month to month.
- So a gate of 0.03 asks for about 0.04, with the plan's y for about 0.05. The bias is against the idea; it makes no false masters.
- **Repair:** repair 1 halves it. Keep 0.03 and say that it is strict by about 0.01. Do not take 180 days: that leans towards passing.

**3. The chances are a little too good.** *Computed.* `centred()` takes the monthly mean out, then `error()` and `r02_follow_words.py` add up weeks. That removes about 7/30 of a week's variance: the lead of the 12 random books swings 11.9% by days but 10.0% by weeks. On made-up books weeks not centred swing 1.12 to 1.14 times as much. Section 8 therefore understates the scatter by about 14%. The mean normal score of the 50 best is 1.65 over the months (1.18 to 1.95), not 1.70.

| True net lead | plan: stopped at A / SHOWN | weeks repaired, monthly scatter 0.09 | 0.13 | 0.24 (y as written) |
|---|---|---|---|---|
| 20% | 3 / 79 | 3 / 70 | 9 / 65 | 23 / 55 |
| 10% | 16 / 25 | 15 / 21 | 23 / 19 | 34 / 16 |
| 5% | 29 / 7 | 27 / 6 | 34 / 6 | 41 / 5 |
| 0 | 46 / 1 | 45 / 1 | 46 / 1 | 48 / 1 |

- The gate "best fifth above the middle" and fault 2 are in none of these columns. Both stop more.
- **Repair:** divide the weeks by sqrt(1 - 7/30), use 1.65 and 0.13, replace the table. Say that SHOWN needs a measured net lead of about 14% a year (1.66 x 11.9% / sqrt(1.9)).

**4. January 2025 does not add up.** *Read.* Section 6: the book "runs on without a break", December positions "are not counted", but the usual weights look back into December. The first weeks subtract a full book from an empty one. At a net weight of 0.30 each 10% the coins move in that time shifts the lead by up to 3 points, 1.6 a year. **Repair:** count the whole running book from 1 January 00:00, old positions at that price. The other way round in October 2023: book and usual weights start empty, the usual weights fill later, so a rising market gives gate B a gift. For always-long books, dealt or chosen, the lead was 1 to 2 points a year higher with an empty start than with a running book (errors 1.4 to 1.7, so *suspected*). Repair: gate B counts from 29 October 2023.

**5. Rules that two programmers would read differently** (lesson 40). *Read; shares computed.*
- **Places at the turn of the month.** The plan says a position needs a free place; `seated()` starts every month with all places free. In 32% of account-months old positions plus one new one exceed 1,250 dollars, so money at work and cost of section 1 belong to another rule. Repair: positions still open keep their place; count again.
- **Funding of the usual weights** is in the read (section 6) but not in the score and step A ("the day's change of the coins"). Funding was 12% to 13% a year. In made-up accounts of fixed side the effect on A was small (0.003 against 0.000, error 0.002). Repair: "change and funding" in all three places.
- **Opened inside the month:** by the time of the account's block, or by the bar of the fill? A position of 23:57 fills at 00:00. Repair: by the block.
- **Position by running sum,** while the data sheet demands the stated size. Harmless: 347 of 152,464 openings differ. Repair: one sentence in the plan why the sum is used.

**6. SHOWN can be a known trend rule in disguise.** *Computed.* Made-up trend followers, dealt and not chosen, led their own usual weights before costs by 20% a year over 15 months from July 2021 (error 2), by 3% over the 23 months after, by 7% in the months of step A; buyers of dips trailed by 20% and 3%. So a plain trend habit can carry gate B in the right 15 months. The read alone gave it SHOWN in at most 4 of 100, but the desk already has `coin_trend`. **Repair:** print beside the word the lead over a book that holds each coin by the sign of its past 28 days at the same money at work. No gate.

**7. "The book made money" is mostly the coin market.** *Computed.* Random books swing 21% a year, the 50 accounts most long or most short 44%, their lead only 11 to 14%. Over 1.9 years the money has an error of 15% to 32% a year, so "at least 10% a year" can come from the market. SHOWN already demands a lead of about 14%, so nothing false passes on money alone. **Repair:** tell the owner money and lead side by side, and write down before the read that a largest loss near 50% is possible.

**8. Cost depends on who is chosen.** *Computed.* 15% a year for random books, 10% for the most short, 23% for the most active. The shrinking favours accounts with many days. At 23% the needed rank correlation is 0.048, not 0.033. **Repair:** one sentence.

## Can it end SHOWN although nobody could have earned the money?
Hardly. Places: the middle account has 1, only 0.3% of positions get a stake below 100 dollars. The middle opening is 5,000 dollars, 95 of 100 are below 160,000, and GMX fills at an outside price: these accounts do not move Binance (*suspected*, not measured). Costs are taker fee plus half-spread, funding is charged. Weak point: "one second behind" rests on five readings of one night. The hour beside it is the answer; if the lead is gone after an hour, the page must say so in its first sentence.

## What can go
- **One person, many accounts:** 7 accounts in 15 months would be skipped, 0 in 12 of them. Drop the rule, print the count.
- **Short that doubles:** 44 of 48,505 shorts. Keep only because a fully paid short must not lose more than its stake.
- **Second condition of gate A** (best fifth above the middle): nearly the same as the first and not in the chances. Print it, do not gate.

## Attacks that failed
- **Benchmark:** over the 23 months of the read the lead before costs of random and always-long books, dealt or chosen, lies between -0.3% and +2.9% a year (errors 0.9 to 1.6), so a rising market makes no masters. One figure stands out, +5.4% (error 1.6) for always-long books in the first 15 months, which begin with an empty book: fault 4.
- **Skill is seen:** planted skill gives a rank correlation of 0.074 and a book lead of 43% to 45% before costs, the plan's arithmetic says 46%; on the prices as they were 0.063, 37% to 44% and 33%.
- **Gate A at 0.03:** with the real scatter and its fat tails the 50 best gain 14.8% a year at a rank correlation of 0.03, the formula says 14.7%.
- **No skill but market luck:** SHOWN the whole way 0 in every set of 40 to 80 made-up histories; the read alone 0 to 4 of 100.
- **Look-ahead:** none found in entry, half-size exit, places, 183 days, eligibility. 0 of 152,132 positions entered before they existed.

**Stands with these limits:** repairs 1 to 5 before the freeze, 6 to 8 as sentences or printed lines.

# Second look (29 December 2026, 06:50): new gate A, and the program

**Freeze, after four sentences in the plan and one printed line.** No fault found in the program that changes a figure. Read as it stood at 06:21: `follow.py`, `study.py`, `book.py`, `load.py`, `lock.py`, `report.py`, `pages.py`, `run.py`. His 29 tests pass. *Not done:* the dress rehearsal and the size of the read (4 GB).
Computed with `r02_skeptic_plan.py gates` and `extremes`: his made-up accounts without skill on **real** prices of 91 contracts to 2024 (his own worlds have prices without trends), through his program; real accounts only centred within the month, without a score.

**1. Without skill the read is spent more often than the plan says.** *Computed*, 50 to 60 worlds a row, one price history:

| Made-up accounts | mean gap (error), points a month | pass A | pass B | A and B |
|---|---|---|---|---|
| mixed sides | 0.04 (0.07) | 17 of 100 | 17 | 7 (30 worlds) |
| always long | 0.14 (0.07) | 23 | 12 | not counted |
| one side for good, two in three long | 0.24 (0.08) | 28 | 20 | 14 |
| short lives, always long / mixed | 0.04 / -0.01 (0.07) | 20 / 16 | 16 / 8 | 6 / 4 |

The plan has 19 for A and about 1 for both. A and B go together (correlation 0.5 to 0.6), so their failures do too. His worlds swing somewhat more than the real random books, which flatters B. *Repair:* say "A up to about 25, both 4 to 14 of 100". SHOWN without skill stays near 0, because the read alone does not give it.
**2. The threshold is right:** 0.157 / (12 x 50 x 5%) = 0.52 points a month. It is break-even only if the rest loses just its costs; if the rest is bad, the gap passes and the 50 still lose. Gate B catches that. *Repair:* one sentence, and read "lead of the best" beside the gap (already printed).
**3. Not gate B twice:** A sees each account against itself with old positions, B the book after netting and room. They share about a third of their scatter.
**4. One account cannot carry it.** Largest centred lead of one account in a month: 1.06 of its stake, that is 0.14 points of the mean gap. For fifty drawn at random the best account adds 0.08, at most 0.19, of the 0.50 asked. But a third of the chance passes hang on it. *Repair:* print the gap without its best account, no gate.
**5. Table of section 1:** the count takes changes of size zero as decreases, the program rightly does not. Eligible are 169 to 746, middle 422, not 172 to 777, middle 424. *Repair:* the numbers.
**6. Contracts whose name was used twice:** ANT and LIT in `markets.csv` had an older coin of that name at Binance. Harmless to 2024. *Repair:* after loading 2025 and 2026 and before the read, compare GMX's price with the contract's by market (no gain needed); say now that a market more than 5% off in the middle is named on the page and stays in, because the list is frozen.

**Attacks that failed**
- **Young accounts:** usual weights are always divided by 28, so an account's first weeks carry the raw market. 7% to 25% of the real eligible accounts are younger than 28 days. Yet leaving those days out does not lower the passes clearly (long 20 to 22, mixed 16 to 18, one side 28 to 22).
- **Turn of the month:** scores use days that end at 00:00, places only entries up to then, months go by the account's block, a fill at 00:00 belongs to the day before. His test with later rows and prices exchanged covers scores, choice, places and book.
- **Funding:** a long pays, a short receives, the stamp of the entry bar is not charged, that of the exit bar is. The usual weights bear it too.
- **Usual weights:** 28 whole days before the day, marked value, for account and book alike.
- **Gates and words:** as written. 99 weeks from 6 January 2025, Newey-West with 4 lags, gate B from 29 October 2023, an hour's delay in the first sentence.
- **Store:** json, pages and register hold means over groups (the smallest: a fifth of a month, 33 accounts, and the book of 25), forms and coins. The best account is used, never named.
- **Locks:** files by the month in their name and rows by their time; without freeze, passed steps and entered order nothing of 2025 opens. Deleting files and register rows would allow a second run; only git guards against that.

**Stands with these limits.**
