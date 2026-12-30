# The skeptic on the plan of events_flow-r03

30 December 2026. [C] computed by me, [R] read, [S] suspected. **No return of a share after a signal was computed**; prices of the panel only to 31 December 2009, plus the day and reason of endings. Own scripts, not in git: `/private/tmp/claude-501/s/873273256953/scratchpad/events_flow/skeptic/`. The count is reproduced: 997 pins, 326 pairs.

**Scale for everything below.** Of 997 pins 679 find one of twenty places, 62 purchases a year, 16.1 places used on average [C]. The hoped 0.30% a month is therefore about 1.2% a case. The bar of 0.10% a month is 13% of the account over eleven years.

## Must

**1. The booked payment can be as large as the whole gain, in both directions.** `payment()` (`panel.py`) believes anything up to 30% off the last close. Over all 3,465 known payments of takeovers 1999 to 2009 the distance from the last close is: middle 0.45%, mean 1.49% (cash 1.18%), over 5% in 7.8 of 100, over 10% in 3.1 [C]. Those 7.8 make half of the mean. For a share calm within 3% that close to the end, 5% and more is a wrong or incomplete entry or a right to later money, not a gain of the rule [S].
*Weight:* if the errors lean one way, up to about 0.25% a month either way; if not, noise. "Above zero only because of this day" does not catch a headline of 0.12% that is 0.03% without it.
*Repair:* a payment more than 5% from the last close is booked at the last close (zero), up and down alike; the count of such cases is reported, the 30% version stands beside it. The sentence in point 5 becomes: "If the headline with every takeover at its last price is under 0.10% a month (bar 1), the result reads 'hangs on the endings'."

**2. Condition 5 stops a true rule more often than not.** Six of the 17 neighbours use 10 sessions; there 69 instead of 91 of 100 are deals, so they must earn less if the thesis is right. On made-up numbers (swing 1.25% a month, 132 months, link 0.7 to 0.9) with neighbours earning 60% of the headline (my assumption) [C]:

| True gain a month | All conditions as planned | Neighbours' mean at least 0.067% instead |
|---|---|---|
| 0 | 9 to 14 of 100 pass | 12 to 15 |
| 0.13%, neighbours 60% | 28 to 34 | 44 to 49 |
| 0.30%, neighbours 60% | 35 to 38 | 84 |
| 0.30%, neighbours the same | 87 to 94 | 96 |

*Repair:* "The mean of the 17 neighbours must be at least 0.067% a month (two thirds of bar 1)"; the ratio to the headline is printed, it decides nothing. The means of the 10, 15 and 20 session groups are shown apart.

**3. "Same jump" of form B is not the jump of form A.** `r03_count3.py` differs in three ways: (a) no "a new jump ends the wait": 145 of the 326 pairs have another jump of 10% between j and the signal [C]; whoever applies A's rule loses 44 of 100 cases; (b) the market's middle share is taken from shares of 3 dollars, not 1 (mean gap 4 bp a day, largest 87) [C]; (c) a day without trade is not checked (0 cases, harmless).
*Repair:* "Form B is `candidates(d, 0.10)` and `first_only()` of `r03_count3.py` with link 0.95, before 0.6 or not on file, calm 0.25: a second jump does not end the wait, the market's middle share is that of shares from 3 dollars, looks at j+21, 26, ... 56." The program must reproduce 997 and 326 before it reads a return.

**4. The end of the partner is open to two readings.** The partner ends first within the holding in 60 of 326 pairs (59 paid, 1 in good standing) [C]. "Booked against us" can mean the short's sign (a partner that vanishes at -30% or -100% on the cautious table then *earns* us that) or losses only.
*Repair:* "The short pays the partner's payment if above its last close; a payment below it and every ending of the tables count as zero. Never a gain from the partner's ending." Point 1's 5% applies too.

**5. Form C cannot show what it is for.** (a) The second stake needs a free place, and the joint falls come when there is none: 31 of 90 fall in 2007; with A and B together the places are full on 64 to 66 of 100 days of July to September 2007 and October 2007 to January 2008 [C]. (b) Even if all 90 were bought and earned 1.5% each, that is 0.6% of the account a year; the plan asks for 1 point above A. (c) B pushes pins out: A 679 to 518 placed, B 175 of 326 [C]. So C minus A measures the mix of pins and pairs, not the second stake. (d) Condition 5 is undefined for C.
*Repair:* report the second stakes by themselves (number wanted, number placed, mean gain a case after costs, by week, error by week) and C once without them; the sentence "at least 1 point a year above A" may be said of the mixed book only, never of the rule for falls. Say whether "alive" and "held" mean pins of A only (I suggest: yes, all signalled pins of A, placed or not). For C, condition 5 uses B unchanged with A's neighbours, or is dropped.

**6. Cash.** "A twentieth of the account" with nineteen places already filled and grown, a second stake or a loss on a short can need more cash than there is: a hidden loan.
*Repair:* "Stake = the smaller of a twentieth of yesterday's account value and the free cash after cost; cash of a pair's place and gains or losses of open shorts are kept apart; cash is never below zero (test)." State: money of an ending is free from the session after the last price (`book`), so not for a purchase at the last close.

## Should

**7. A third of the money is not in deals.** 10 of 100 pins are not taken over within 250 sessions, but they hold their place for the full year: 32 of 100 holding days, 30 among the placed [C]. "Nine in ten" is true by case, two in three by money. The expected 0.30% uses the source's gain on all invested money; with a third of it in ordinary shares nearer 0.2% [S]. *Repair:* put this share into sections 11 and 12, and report places by "taken over" and "not" as counts and share of days.

**8. Condition 2 can never act.** Double cost takes about 0.035% a month (62 purchases a year at a twentieth, few sales) [C]; whoever clears 0.10% clears it. *Repair:* "at double cost at least 0.07%", or strike it and count four conditions.

**9. The pass line and the "worth a plan" line are different tests.** Worthless rule: 9 to 14 of 100 clear the five conditions, 0 to 1 also reach a Sharpe ratio of 0.75. True 0.30%: 87 to 94 pass, but only 56 to 60 reach 0.75; true 0.13%: 8 to 10 [C]. *Repair:* state these figures in section 11, and that five conditions met without 0.75 reads "not dropped, not shown". The three forms need no further correction as long as only A decides.

**10. The intercept is too kind a judge.** (a) A third of the money sits in small ordinary shares; 2000 to 2006 were good years for small and cheap companies, and a regression on the market alone calls that "beyond the market". (b) Deals lose in crashes and earn little otherwise, like a sold insurance; a straight line books the premium as skill. (c) Invested money moves between 9 and 19 places by year, so one beta is an average. *Repair:* second line with French's size and value factors, same lags (if on file; if not, say so); third line with the market multiplied by the invested share of the evening before. Both returns of the market over bills. If the sign changes between the lines, the text says so.

**11. Four endings weigh half the bar.** Of pins that end while held: 893 paid (890 known), 4 calm without an entry, 1 unknown terms, 2 in good standing, 1 regulatory, 1 bankruptcy [C]. Of the last four, two are placed: -100% and -30% on the cautious table, 6.5% of the account or 0.05% a month; 0.02% on `sharadar_reason_v1`. No takeover entry hides behind them (checked). Keep the cautious table, but print the sum of these few cases beside the headline.

**12. Which endings pay a sale.** "Paid out or taken over" is not a list. *Repair:* no sale cost for `paid`, `deal_terms_unknown`, `deal_pattern`; one for all others and for the sale at 250 sessions; none for what is still open on 31 December 2009 (say how many).

**13. Start and repeat.** 35 pins were signalled in 1998 [C]. *Repair:* "signals from the first session of 1999, the book starts empty in cash; signals of 1998 only block repeats." `again` compares with the previous row, dropped ones included; it makes no difference here (0 cases) [C]. "The more traded" = median dollars of the 15 sessions. A share that signals again on the day its place ends: allowed.

**14. Three checks are not written out.** (a) `ev01`'s rule: first possible day, volume, floor of price and dollars, waiting time, no calm against the past: name them, all else as form A. (b) "Equal stakes, renewed each day": state that renewal is charged, or say "before the cost of renewal". (c) Calm shares: rank inside which group (common, main line, on an exchange, 1 million dollars, 3 dollars, traded all 15 days), with replacement or not, their own endings booked, same costs. The pin's own days are known only afterwards: fair as a comparison on equal days, not a book anyone could hold; say so.

**15. Form B earns no interest on the short's proceeds** while bills paid 5 to 6% in 1999 and 2000 and the source counts the usual refund. B is judged against bills with one hand tied; fair for the owner's account, not for the claim. *Repair:* a second line with bills less 0.5% on the proceeds. Say too that B decides nothing, and that it is no fully paid form in the owner's sense (long and short together are twice the stake).

**16. Tests that are missing:** a payment 25% off; an election; an ending on t+1; no trade on t+1 to t+5; two signals on one day with one place left; twenty grown places and a new signal (cash); a partner that vanishes at -100%; dividends of the partner; a pin open on the last day; sale at exactly 250 sessions; the ends table and `primary` of later months altered as well as prices after t; a book that is 0.3 of the market a day late and must give intercept zero; the counts 997 and 326.

## Notes

- **Ticks:** until April 2001 half a sixteenth was 15 bp of a pin's price on average, over 16 bp for a third. "The larger of 16 bp and half a sixteenth" gives 19.5 instead of 16 [C]: under 0.01% a month. Double cost covers it. Brokerage is not named; say it is inside.
- **A third of the pairs has a slope above 1** [C]: cut at 1.0 they keep a little market. Loan of a buyer's shares in a contested deal can cost far more than 0.5% [S].
- **A panic makes false pairs** (21 of 100 true in 2008): B's 2008 and 2009 say little about deals.
- Slips in the text: "about 70% invested" is 81 of 100 by places; "nearly neutral" on the card is a hope, `ev01` had 0.56.

## Attacks that failed

- **Hindsight in the exchange label:** letting shares off the exchange in adds 9 pins, none labelled off for life; of 6,633 liquid lines 3 are [C].
- **`primary`** is decided at month ends with data to that close [R]. **Blank cheques** are only counted, never used as a filter [R]. **`common`** is today's label; the panel holds nothing else, so it stays a stated limit.
- **Bad prints:** no jump day carries the mark of a price that came back [C]. **A takeover booked as a delisting:** none among the pins [C].
- **Window and offsets of form A:** text and code agree (t from j+16, window j+2 at the earliest, raw total returns) [R]. 17 neighbours is right.
- **A gain only in 1999 to 2001** passes in 11 of 100 cases, no more than a worthless rule: condition 4 works [C].

**Stands with these limits:** points 1 to 6 go into the plan before the program reads a return. The question is worth asking, the signal is clean, and a "yes" on form A at a Sharpe ratio of 0.75 would be hard to get by luck.
