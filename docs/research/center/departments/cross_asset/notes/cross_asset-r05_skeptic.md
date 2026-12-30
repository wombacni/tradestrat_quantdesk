# cross_asset-r05, the skeptic on the rule for weights and the arithmetic

30 December 2026. **Verdict: STANDS WITH THESE LIMITS.** The code computes what it says and the days are aligned rightly, but the lead over the index to reckon with is about **1.7% a year, not 3.1%**, too little for any sample we will have to prove.
All of it comes from a loan and a shared margin, a form the owner has set aside as main form, and the brake cannot act on the one kind of day that ends the account.

*Computed* = own figures: `scripts/research/center/cross_asset/skeptic_r05.py` (the three books' positions rebuilt by the hour, 2022 to November 2026, netted in one account, each book's mean taken out) and small scripts in the scratch folder. *Read* = pages, code. *Judged* = reasoning. NW = net worth.
Rebuild against the saved daily series: ranking 0.99, America 0.998, trend 0.90 (its four parts run over different 24 hours; my trend is therefore the least exact).

**A slip of mine against the limit of this round.** For the 5-minute look at 10 October 2025 and the night of 7 June 2022 a scratch script (`e_five.py`) printed the coin account's running money *with* its means: 13 and 7 hours, the three books together. That is a realised joint figure. I do not quote it, used it for nothing but "was the netted account under water", and left the script in scratch, out of the repository. No other joint return, ratio or curve was computed.

## A. Must be changed before the head sees it

**1. The form is not the owner's main form, and the page does not say so.** *Read:* handbook `docs/research/center/README.md:114`, his word of 29 December 2026: a fixed stake, fully paid, **not shared with other positions, no leverage**; a loan is "arithmetic beside it". The rule holds 42% of NW in positions (up to 72% within a day) on 10% borrowed money in one shared account.
- *Size, computed:* fully paid, 60% of NW would have to go into the coins. Out of the fund that costs 6.7 points a year (premium 6.95 and bills 4.25, times 0.6): lead **-2.8%** at the lead's fair gains, **-4.2%** at mine. All by loan: -0.1% and -1.6%. (Exchange failure not yet charged.) **Without leverage in the coin account there is no lead.**
- *Mend:* first line of the page: fully paid the stack loses to the index; the 10% form needs his explicit word. Print both. Also name `idea_hr_stacked_book` (parked by all six panel members; no live stacked fund beat its index), which the page only lists as read.

**2. "Fair" is still flattered: 3.1% should read about 1.7%.** Own gains on a stake: **ranking 5%, trend 6.2% (ratio 0.45), America 1.2% (ratio 0.1)**; sum 12.4 instead of 19.7.

| | Lead's | Mine | Why |
|---|---|---|---|
| Ranking | 6.5% | **5%** | The desk's 6 to 7 already counts the thin p. Not counted: the ranking's link with the next week was -0.03 in the last two months read, 31 to 35 coins are left against a stop at 25 (then the stake is idle, the loan is not), and it was taken here because it was the best of about eleven |
| Trend | 0.7 | **0.45** | 0.81 in the read (p 0.14), 1.27 on all years not used to build it. Against it: 0.11 after costs on 57 futures, t 1.65 beyond Bitcoin's own trend, 2025 lost |
| America | 0.3 | **0.1** | `config/passed.yaml:65`: "little or no gain". Rank link 0.003 in 2026, gain gone without ten days |

- *Check by chance, computed:* eleven books with true ratios around 0.1 (spread 0.4), read on the same two years: the best three show 1.41, 0.97, 0.70 and are worth 0.41, 0.31, 0.24. What was seen (1.63, 1.07, 0.81) is hardly more. The prior is a judgement: with 0.0 and 0.3 the three are worth 0.18, 0.12, 0.08, with 0.2 and 0.5 0.65, 0.50, 0.41.
- *What follows:* lead **1.7%** a year, range **0.5% to 3.0%** (low: 3, 3.4, 0; high: 6.5, 8.9, 3.6). Years to t 1.65: 25, not 7.
- *Mend:* use these, or keep the lead's figures as the **high** case. The page's own mix of fair, half and zero (1.2%) is nearer to my figure than its headline.

**3. The account is all but gone if the exchange closes the winning shorts, and the page's "worst day -1.27%" hides it.** *Computed, 10 October 2025, 5-minute bars, positions netted:* the account held longs of 17.5% and shorts of 18.4% of NW. Between 21:10 and 21:20 UTC the longs alone lost **8.3% of NW at 5-minute closes, 9.6% at the lows**. With the shorts alive the netted account was never in danger.
Had the exchange closed them before the fall (that day saw the largest such episode, `models-r02_margin_rules.md`, S1), an account of 10% would have kept 1.7% at the closes (0.9% needed at a margin of 10%) and 0.4% at the lows (0.8% needed: **ended**). The real chance of a *full* closing is unknown; half of it costs about 4%.
- *Mend:* say that the whole account, 10% of NW, is the loss to reckon with on such a day, and that point 7 of the rule leaves out exactly this. Charge it: one full loss in 20 years is 0.5% of NW a year, a third of my lead. (The lead's 1% for a failing exchange is 0.1% of NW; at 3% the lead falls by a further 0.2.)

**4. The brake cannot do its work.** *Computed:* five years never touch it (lowest hourly close 7.1% of NW, most positions 5.7 times the account), so nothing about it is tested. A month's swing is 1.4% of NW; losing 5 points takes 3.5 of them, so only a jump triggers it.
- The jump of 10 October took ten minutes; the brake looks once a day and acts an hour later. It closes *after* the loss and then keeps the parts at half or zero until the reset: it locks the loss in and gives up the gain assumed. For a book without a known link from past to next loss that is a cost, not a protection (*judged*).
- Line (c) is too lax by the page's own margin of 10%: at eight times the account 80% of it is bound, and a move of **2.5% against all positions** ends it.
- *Mend:* call it a stop for errors, not a protection; set (c) by the margin that is really bound, looked at by the hour; or drop (a) and (b) and state 10% of NW a month as the loss accepted.

**5. The rule refills a dead account by itself.** Point 4 puts the account back to 10% every month, by selling fund, also after a wipe-out or a failed exchange. So 10% is the most lost **per month**, not in all. In a fall of the index it sells fund at the low to do it. *Mend:* one sentence: after (b), or after a failure, no refill without the owner.

**6. Decisions nobody has written down.** Two people would code different books:
- *What is "half"?* Of the positions at that moment, or of every target until the reset? The ranking has 42 living parts of seven days; are they cut or only the new ones halved?
- *(c) "all cut alike":* for one day or until the reset? With full targets the next day the parts are bought back at once.
- *Who counts the stake inside the month?* The ranking sizes a part as its own equity / 84 and refuses parts when its own free money is used up (`v2_engine.py:144`). It needs a ledger of its own beside the shared account. Does the 20% stay fixed or grow with the part's gains?
- *Reset:* the hour; are living positions of the ranking rescaled (orders, costs) or only new ones?
- *Lost stakes:* the series closes a short when it has about doubled (62 cases since 2022). In a shared account the exchange does nothing: **the program needs a stop order for every position.** The page does not mention it.
- *One account, one net position a coin:* do the books trade netted, and who gets the saved cost?

**7. Smallest size of the fortune.** *Read:* the ranking needs a stake of about 25,000 dollars; at 10,000 21% of its money lies below the smallest order. A stake of 20% makes that **125,000 dollars of NW** (half the size: 250,000). Below it, the book tested is not the book held. *Mend:* state it in the rule.

## B. Must be said

**8. Ten per cent more index with the same loan.** *Computed:* lead +0.44% a year on average, **+0.12% in growth**, swing of the lead 1.8%. The stack beats it as long as the three stakes together earn more than about 5 to 6 points in sum (mine 12.4, lead's 19.7); the ranking alone at 6.5 is a draw.
So **the stack is the better use of the loan if my gains hold, by about 1.2 points a year on average and 1.5 in growth**, but the premium of stocks rests on a century and the coins' gains on two read years each. No sample at hand can tell the two apart.

**9. The links are right by the day and too kind by the quarter.** *Computed:* rank-trend, rank-America, trend-America

| Days added up | 1 | 7 | 30 | 60 | 91 |
|---|---|---|---|---|---|
| links | 0.10, 0.10, 0.05 | 0.09, 0.09, 0.07 | 0.17, 0.18, 0.13 | 0.32, 0.32, 0.16 | **0.45, 0.45, 0.30** |

With daily links alone a mean of 0.39 comes up in 5 of 100 draws; the mean here is 0.40 (0.51 by calendar quarters), so it is at the edge of chance, on about 20 quarters. The swing of the three hardly moves (5.0% by day, 5.3% by quarter). But good and bad quarters come together: three parts are not three independent chances that something is there.
- Common ground, *read:* ranking and America earned with shorts while the mean coin fell (it lost 85 and 42 points in 2025 and 2026). No long rise of all coins with all three read for the first time exists.
- Link of the three together with SPY by year: -0.18, 0.05, -0.07, -0.22, -0.15; over 63 sessions between -0.53 and +0.30. No 2008, no March 2020 in it. **The smaller largest loss of the stack (21 against 23%) hangs on this link and on the gain put in;** at zero gain it is a draw in the lead's own table.
- `r05_links.py` prints it, the page should: all three fell by more than a daily swing on 9 days, 2.1 expected; two or more by over two swings on 10, 2.3 expected.

**10. Margin inside the day: enough in every hour seen, if both sides stay.** *Computed, closes of the hour:*

| | |
|---|---|
| positions of NW, netted: mean, most | 33%, 60% (not netted 42%, 72%; the page says 67%, daily means) |
| worst day at its close, worst 24 hours | -1.4%, -3.2% of NW (night to 8 June 2022: one coin had more than doubled within hours to 21% of the ranking's stake, then fell 43% in one hour) |
| room left over a maintenance margin of 5, 10, 15% | at least 5.4, 3.5, 1.5% of NW |
| the same at **20%** | **under water in 304 hours, in 6 of 59 months** |
| move against *all* positions that ends the account, at 10% | middle 21%, in the worst twentieth of hours 13% |
| longs gone, shorts rise; shorts gone, longs fall: ends it at | 44% and 60% (worst twentieth 31 and 38%) |

*One short that triples:* the largest short is 1.6% of NW on average, 3.7% at most. Tripling costs 3.2% and 7.4%. The account survives the usual one and not the largest one at a margin of 10%. Rates above 15% are known for single contracts only (16.7%), not for a whole book.
**The bound with each coin at its own worst minute (-9.4% on 10 October) is not real:** at 5-minute closes the netted account was not under water.

**11. Chance of being ahead** is given as if the gain were known. With its error put in, at my gains: 62, 69, 73 of 100 after 1, 3, 5 years (lead's fair: 73, 86, 92). *Mend:* print those.

**12. Smaller things.**
- Tax: the coins' gains are taxed each year, the interest is probably no deduction, the fund's gain is deferred. At a quarter off the gains 0.6 of my 1.7 points go. "Left out" is too short for that.
- Dollars against tether: the account lies in tether. A slip of 1% costs 0.1% of NW; the resets' 0.03% is about right (*judged*).
- "No past swing has to be estimated": the equal stakes were justified by the past swings, and two of the parts size themselves by their own.
- The largest losses are drawn from SPY of 2022 to 2026, whose own worst was about a quarter. Add by hand: March 2020 (-34%) with a dead account is about -44%.

## C. Attacks that failed

- **Alignment of the days: right.** *Read:* rows are decisions at 00, 06, 12, 18 UTC of day d, filled an hour later, held 24 hours (`crypto_raw.py:159-170`, `crypto_signals.py:20-24`); `research_record.py:85` adds a day. *Computed:* the ranking (midnight to midnight, `v2_engine.py:165`) links with both other books at 0.10 on the same row and at 0.00 to -0.02 a row earlier or later. For SPY it matters little: trend -0.17 instead of -0.11, America -0.05 instead of -0.02, ranking -0.01 instead of -0.02. The part of 18:00 belongs mostly to the next session; no figure turns on it.
- **"The fully paid series flatters a shared account": no, on average.** *Computed:* never closing the 62 lost shorts would have *added* 1.1 (2022 to 2024) and 2.7 points (2025 and 2026) a year to a stake. Closing at the hour's end instead of at the bankruptcy price adds 1.2. The tail is worse: one coin up to 4.2% of a stake beyond the cap, 0.8% of NW. With stop orders in place the series describes the book.
- **Missing funding of December 2026:** does not enter; the common days end on 30 November (`r05_arithmetic.py:14`).
- **The arithmetic:** loan 6.75% on 10%, growth less half the variance, both forms, break-even: recomputed, the same (3.13%).

## D. Faults in the code (none moves the headline)

- `r05_links.py:23`: `.iloc[:-1]` drops November 2026, a complete month, and keeps January 2022, which starts on the 10th. 58 months instead of 59; the monthly links move by hundredths.
- `r05_arithmetic.py:76-82`: the account is looked at once a day and by calendar month, not from the first session; the brake's "0 of 59" is right for daily closes and by my hours too.
- `r05_arithmetic.py:42,47`: the chances leave out the error of the gain (point 11). `:12` gives QQQ the premium of SPY.
