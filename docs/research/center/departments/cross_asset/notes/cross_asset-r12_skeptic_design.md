# cross_asset-r12, skeptic: the design, before any return

2 January 2027. **Verdict: open the workshop after these changes (1 to 7).** No return and no close against another close was computed or read, in neither half. Own counts: `scripts/research/center/cross_asset/skeptic_r12.py` (sections 1 to 14 of its output, named below as "S1" and so on; output in the scratch folder, `skeptic/out.txt`). Marked: **C** computed by me, **R** read, **J** judgement or suspicion.

## The changes, in order of weight

1. **Mend the yardstick of older papers.** 106 of them count as usable and have no payment since 2014; 100 are small bonds.
2. **Draw the lot of the new papers again, by blocks with borders in the middle of a quarter,** and commit it before the door is opened. The present lot parts the best comparison of the round.
3. **Look first at the ICE years alone, with a line written down** (below, point 6).
4. **A give-back after the index day is no proof in the ICE years.** It falls where the bank's support ends.
5. **Tell the papers with what is known before the order,** not with five sessions that hold the index day itself.
6. **Cut the budget to about 30;** C and D cannot decide.
7. Take the 17 papers that are no new issues out at the door, correct the sentences of point 7.

## 1. The yardstick still loses its coupons (worst)

**Wrong.** Section 7c says 94% of the older papers are usable after mending. `r12_repair.py` line 104 counts a paper as usable if it has any payment on file at any time (`set(paid) | rep`, `paid` from line 38), and mends only papers that never had one.
**Evidence (C, S12).** Of 569 older papers 106 have payments only before 2015, the last in the middle on 27 December 2013. 100 of the 106 are small bonds, 99% ended before 2022.

| Older papers alive in mid 2015 | Page | With payments since 2015 |
|---|---|---|
| all | 94% | **76%** |
| small bonds | not shown | **32%** |
| ended before 2022 | 93% | 70% |
| living at the end of 2021 | 99% | 98% |

**What it changes.** The yardstick loses a coupon each quarter, and every new bond looks good: the trap the page itself names. Too low by, at 6% a year (learning half, mean over month ends):

| Yardstick | Papers without a payment in the next 100 days | 10 sessions | 42 | 62 | 250 |
|---|---|---|---|---|---|
| small bonds, S&P years | 57% | 0.14% | **0.57%** | **0.84%** | 3.4% |
| small bonds, ICE years | 13% | 0.03% | 0.13% | 0.19% | 0.7% |
| preferred, S&P years | 6% | 0.01% | 0.06% | 0.09% | 0.4% |
| preferred, ICE years | 14% | 0.03% | 0.14% | 0.20% | 0.8% |

The bond figures of the S&P years are larger than the lead that is looked for. The preferred figures are an upper end: part of these papers truly stopped paying (J).
**Smallest change.** Usable on a day means: a payment on file or mended in the 130 days before. Run the repair from the last payment on file, for papers whose payments stop over 130 days before their end. What stays without leaves the yardstick by that rule. Until then no bond looks in the S&P years.

**What is left of the tilt (74 against 90%): harmless for short windows, attack failed.** The sample holds 24.8% ended papers instead of 28.6%. If these differed by a whole 1% in their first weeks, the mean moves by 0.04%. Over 250 sessions, with 3% difference, 0.1%.
**Errors of size (middle 0.93 to 0.98) and invented payments (4 to 11%): under 0.01% in ten sessions.** Also in vain.
**A cleaner way (C, S7).** In the ICE years only 8% of the new papers with a known first payment have it by the index day, 18% by ten sessions after. Where no payment falls into the window the price alone is the return, so **all new papers can be used, mended or not.** In the S&P years 54 and 61% have one. Use as yardstick for short windows only older papers with filed payments. A small error against the new ones stays: a price falls by about 0.85 of a payment (R, `r04_repair.py` line 25), so papers with a payment gain some 0.2% that day; over ten sessions 0.04%.

## 2. The lot parts buyers and waiters

**Wrong.** The S&P list is fixed about five sessions before a quarter's first Friday, so almost on the border of the lot's quarters. Papers listed just before are bought after three weeks, those listed just after wait a quarter more. They share the month, the coupon, the call and nearly the age. Nothing separates the push of the funds from rates and call as well as this, and the lot puts the two sides into different halves.
**Evidence (C, S4, S5, S13).**

| S&P years | Quarters as drawn | Blocks from 15 February, May, August, November |
|---|---|---|
| index days with both sides in one block | 5 of 16 | **14 of 16** |
| papers in such blocks | 37 of 178 | **170 of 178** |
| papers whose index day lies in another block | **100%** | 47% |

In the learning half 3 index days of 16 have both sides, in the other 5.
**It leaks more than the page says.** "A paper of the last weeks" is held into the next quarter: in truth 55% of the learning papers by the index day, 97% by session 62; in a quarter of the other half end 34%, 50% (ten sessions after) and 71%. Both halves share 3 index days of the S&P years and 4 of the ICE years. No paper leaks, the door is tight; the weeks do.
**The crash is in one half only.** In the form "to the index day", and ten sessions after it, the learning half holds **no** paper between 20 February and 23 March 2020, the other 17. So the learning account cannot say anything on the largest loss, and the check meets it for the first time. The page's "met by papers of both halves" holds only for long holding.
**The seed: attacked in vain.** The commit is older than every file of the round and the head made it. But the way from seed to lot (pairs, text that is hashed, "under 128") was written afterwards, and `r12_halves.py` and its list are not committed yet, so "drawn once" cannot be shown.
**Smallest change.** Blocks from mid-quarter, pairs as before, seed the name of the commit that holds the new program, commit, then draw. Show in the check the cases whose window ends in the other half apart. Older papers by issuer: right, but only 31% of the learning papers then find an older sister behind the door, 53% without the parting. The sisters are a side look.
**What is known of the other half already (R).** Returns: PFF by period (2.2 and 10.2% a year), the fall of a third in March 2020, the sisters of round 4 in 2015 to 2018 (all issuers). No lead of new papers. Not returns, but chosen on both halves: cost, index days, and that trade tells who is taken. Say so.

## 3. Is the buying day real? Attacked in vain, but for four sentences

**It is the funds (C, S1, S2).** Burst at the first month end, middle paper and share above three times:

| Sessions since listing | ICE, month end | The same papers and ages, other days | S&P years, month end |
|---|---|---|---|
| 2 to 3 | 5.5, 64% | 1.1, 10% | 1.6, 11% |
| 4 to 6 | 4.9, 60% | 0.9, 4% | 1.5, 15% |
| 7 to 10 | 7.2, 67% | 0.8, 4% | 1.2, 2% |
| 11 to 15 | 5.2, 61% | 0.9, 6% | 1.3, 18% |
| 16 to 23 | 9.3, 72% | 0.9, 6% | 1.5, 14% |

- Not the decline after a listing, not a habit of month ends, no fault in `burst()`. At ages 0 and 1 there is nothing (1.5 against 1.5).
- **PFF, not PGX:** papers PFF holds at some time and PGX never 8.3 (83% above three, 47 papers); neither fund 1.4 (16%, 79). PFF has 5% of its later papers on the books that very evening, yet they trade 9.6 times the usual that day, and the session after shows 1.2. "Booked a day later" is right. PGX has 93% of its own on the books that evening; whether it bought that day or before cannot be told, only four papers are PGX's alone.
- The S&P pattern shows the rule: listed 5 to 14 sessions before the list 51 to 55% above three times, after it 11%.

**What the page says too much.**
- *"Confirmed to the day, including who has to wait":* not for papers listed in the last five sessions before the list (38%, then 19% on the next date). Leave them out.
- *"Right in 87 of 100 pairs, after five sessions":* **for 30% of these papers the index day lies inside the five sessions,** so the purchase foretells itself. For 38% no order is possible any more. Papers with six sessions or more: 84. Session 0 alone: 81, and that is the one that fits an entry at session 1. The rows "busy" in the sums choose at session 1 by the middle of five sessions: a look ahead.
- *"Mostly on that one day":* not shown. The whole trade of that day is 1.5 times PFF's first seen holding; that allows it and does not prove it.
- *"Known beforehand, the day always":* not in the moving months of 2019 (3.1, 3.1, 2.6 on three month ends).

## 4. What would separate the push from rates and the call

**Older papers in the mean do not.** And on that day they are not at rest: older papers PFF holds trade 2.0 times the usual at the ICE month end, those it does not hold 1.1 (C, S11). If it sells old ones to pay for new ones (J), the lead holds a fall of the yardstick that no account earns. Show the new paper's own return beside the lead, and older papers PFF does not hold as a second yardstick.

Convincing, strongest first:
1. **S&P years, same index day, listed up to 15 sessions before the list against up to 10 after.** All 91 against 65 papers, so about half in learning. Seen with two errors: 0.7% in learning (J, from the page's 1.6%). It can refute a large push, it cannot prove 0.4%.
2. **Same age, month end, ICE taken papers less S&P-years papers** (no fund came then): 107 against 221 in learning, 0.4% at best. Different years, so the lead over the yardstick on both sides.
3. **ICE papers not taken.** They are small and quiet, another kind of paper: a hint only.
4. Near yardstick: papers listed one to four years before. In the ICE years 110 preferred and 34 bonds in learning, enough. In the S&P years only 18 and 7 with a known listing day: **there the data cannot carry it.**

Rates: add the ten-year yield's change over the window as one line of the error, not as a further look.

**Links 3 and 6 cancel or feign each other (C, S6).** In the ICE years "ten sessions after the index day" is age 13 to 31, middle 20: where the bank's bid ends by the cousin's study. A fall there is foretold by link 6 without any fund. Only the S&P years (age 30 to 80) part them. So: give-back counts for link 3 only there, or as taken less not taken. The run-in "ten sessions before" exists for 46% of the learning ICE papers only; the rest had not been listed. Look from the close of session 1 to the index day instead.

## 5. The sums

The arithmetic holds: 0.38% and 0.55% recomputed. Where they flatter:

- **Two regimes in one mean.** The quarterly rule is gone since 2019; only the month-end rule can be traded. ICE years alone (C, S9), 10 places:

| A case must bring before cost | 4 points above T-bills | Level with PFF | The same, hard fill |
|---|---|---|---|
| all new papers, 101 a year, 48% at work | 0.42% | 0.51% | 0.80 and 0.89% |
| only those PFF takes, 76 a year, 32% at work | 0.58% | 0.69% | 0.96 and 1.07% |

- If only taken papers gain (64%), 0.42% a case means 0.66% for each of them.
- Coupon 6%: the ICE papers paid 5.7% in the middle, the S&P ones 6.5%.
- Cost 0.27% rests on a middle. The pooled estimate for sessions 10 to 19 is 1.06% (R). I hold the middle for the better one (J), but the mean account pays the mean.
- **"0.4% seen with two errors" counts papers, not index days.** The learning half has 9 index days in the S&P years and 16 in the ICE years, the other 10 and 12. "160 of the ICE years in each half" is not so: true ICE papers (listed to October 2021, before any loss by payments) 158 and **107**, taken 107 and **62**; the rest are the moving months. All new papers of one date share rates, credit and the mood for new issues. With a shared swing of 0.5% or 1.0% a date (J; not measured, no return may be read):

| Seen with two errors | page | 0.5% | 1.0% |
|---|---|---|---|
| S&P, learning | 0.6% | 0.6% | 0.8% |
| ICE, learning | 0.4% | 0.4% | 0.6% |
| ICE taken, left alone | not shown | 0.5% | 0.7% |

So the check cannot confirm a lead just big enough for the money. Errors by index day, not by calendar month.

- "Largest loss near 20% by itself": in the ICE form with 48% at work nearer 16% (J).

## 6. The budget and the line

**60 is too many, and the first look should be the one that can end it.** 23 looks in A and B give one to two beyond two errors by luck. C compares halves of some 160 papers: seen from 0.5% on without any shared swing, 0.8% with it: it will pick noise. D: 85 learning papers alive at four years, before any split by price, and no call date on file (R, round 4): drop it or call it description.

**Look 1:** ICE years, learning, every new paper, close of session 1 to close of the index day, lead over older preferred shares (bonds over mended bonds), before cost, error by index day. Write down first:
- **under 0.27% (one spread): the round ends as a strategy.** Links 4 and 8 have failed; C and E are not opened. Look 2 may still describe.
- **0.27 to 0.5%: building block at most.** No account forms.
- **0.5% and more, and still above 0.27% without the best index day: go on.**

Can it occur? Yes, both ways. With a shared swing of 0.5% the error is 0.18%: no effect passes 0.5% in under 1 of 100 cases, a true 0.5% falls under 0.27% in about 10.
**Look 2:** the S&P comparison of point 4.1. **Look 3:** ICE taken less not taken, by session 0. Then B (6), C (at most 3, reason first), E (at most 4), 10 kept back: about 30.

## 7. Small things

- The 17 papers "that leave the round" still sit in both halves: 551 + 206 + 38 = 415 + 380 = 795, and the door hands out 11 of them (C).
- "20 to 30 dollars" for the yardstick: fix it at the start of a case. Day by day, a falling old paper leaves and a falling new one stays.
- Preferred shares of closed-end funds have 10 to 14 older papers behind the door: never the 20 the page asks for. Out, or with the preferred shares.
- "The cheapest time of a paper's life to trade" rests on one of three estimators; the second is flat, the pooled one says the opposite for sessions 10 to 19.

## Attacked in vain

The buying day and its volume; PFF as the buyer; the reading of the holdings; the first price as the listing; the door (no paper left alone gets out); the seed's origin; the tilt by ended papers, size errors and invented payments in short windows; the arithmetic of the sums.

**Stands with these limits:** the buying day is real and known; the yardstick and the lot are not ready.
