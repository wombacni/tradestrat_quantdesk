# Round events_flow-r03

30 December 2026. Stage: `testing`, plan written, no return computed yet. Two scouts (deals; spin-offs and the chain behind takeovers). **No return after a signal was computed.**

## What I change after the last feedback

- **Count, cost and error first.** Four counts and an estimate of the spread stand before any plan; no idea lives in the first minute of a day.
- **"Size unknown" is said where no source has one** (falls of pinned shares), with the smallest effect that could be seen.
- **New ground:** the text that was missing is replaced by what the price itself shows. Sources that refused once were left.

## Correction to the direction

**A form of this was run before.** `ev01` (26 December 2026, area `events` of the strategy search): a jump of 10%, four quiet closes, a filing of the day; 2016 to 2021, 257 cases, 77% ended within a year, 11.8% a year, beta 0.56, alpha 1.1% (t 0.3). A quarter were no deals and gave the book its market swing; an exit on a break made it worse (alpha -3.2%). So 2016 to 2021 are not unread for this kind of rule, 1999 to 2015 are.

## Sources read

Notes: [`scout_deals`](../notes/events_flow-r03_scout_deals.md), [`scout_spin`](../notes/events_flow-r03_scout_spin.md). Checked by the lead in the text: Van Tassel 2016 (strategy, Table 3), Mitchell and Pulvino 2001 (Table VI, down-market beta), Cremers, Nair, John 2009 (Tables 2 and 3).

- **For:** cash deals likely to close, bought two days after the news: 0.49% a month over T-bills, swing 1.13%, largest loss 5% (1996 to 2012, no costs). Stock deals 1975 to 1998: 0.51% a month beyond risk, after costs, almost no market.
- **Against:** the first spread fell from 5.9% (1999) to about 1.9% (2002 to 2007), mostly for good; merger funds and indices made 1.0 to 2.6% a year from 2009 to 2020 (excerpt, secondary). Cash deals carry the market in falling months (beta 0.77).
- **In the bad years:** 2000 to 2002: 93 to 95 of 100 deals closed, no monthly figures found. 2008: 72 of 100 closed, spread of stock deals from 2.1 to 14.2% a year in October; largest loss of all cash deals 1996 to 2012 24%, of those likely to close 5%. March 2020: under 3 to over 20% (excerpt); one fund lost 13% in three days (search summary only).
- **Broken deals:** no drift afterwards in either direction (Malmendier, Opp, Saidi 2016); so no card "buy after the break", and no reason to sell late.
- **Closed from now on:** core.ac.uk, repository.upenn.edu, spglobal.com, nber.org, cambridge.org, alphaarchitect.com (each refused once); businessperspectives.org (faulty certificate).

## The rule that sees a deal

| Setting | Value | Why |
|---|---|---|
| Jump against the market's middle share | 10% | the usual premium is 36 to 45%; smaller jumps are mostly results |
| Volume of that day | 3 times the middle of 60 sessions | sources: 3 to 15 times on the first day |
| Calm sessions | 15 | each more week removes false pins and costs a week of the spread |
| Daily swing | at most a quarter of the 60 sessions before the jump | the share against its own past, so ordinary calm shares drop out |
| Closes within | 3% | the anchor of the offer |
| Size | 1 million dollars a day in the calm window, 3 dollars, on an exchange, traded every day | no dead trading |

**What came out (1999 to 2009):** 91 of 100 pins are taken over within 250 sessions, in no year fewer than 85. With 10 calm sessions 69, with 10 and a jump of 15% 80. Where the share swings less than half as much as the market's middle share: 96 (10 sessions).

**False pins and what keeps them out.** Blank-cheque companies: 1 in 1,591 (they do not jump). Units and lines like preferred shares: only the common line of a company counts. Dead trading: volume on all days. Calm shares: they are calm before as well. What is left: deals that break, deals that last longer than a year, buyers' own long waits, and jumps that happen to be followed by calm; without a text these cannot be told apart.
*Hindsight in small:* the kind of company and the industry code are those of the file today. The 15 sessions were chosen after seeing the share taken over under ten settings in 1999 to 2009; no return was seen.

**Targets paid in shares** move with their buyer and are no pins. They show by a link that begins with the jump: 0.95 or more with one liquid share. The partner found was the true buyer in 62 of 100 cases, among thousands of possible ones, and 74 of 100 were taken over. Taking the market out first makes it worse: two pinned shares then look alike.

## The count

Scripts `r03_count.py` to `r03_count4.py`, `r03_power.py` in `scripts/research/center/events_flow/`, outputs [`count`](../notes/events_flow-r03_count.txt), [`count2`](../notes/events_flow-r03_count2.txt), [`count3`](../notes/events_flow-r03_count3.txt), [`count4`](../notes/events_flow-r03_count4.txt), [`power`](../notes/events_flow-r03_power.txt). Yearly counts stand on the cards.

| Idea | Cases 1999 to 2009; 2010 to 2021 | Source's size | Chance in 100, full; half (first span) | Second span | Round trip |
|---|---|---|---|---|---|
| Pins, held | 997; 1,091 | 0.55% a month | 98; 58 (89; 41 at the wildest swing) | 99; 62 | 11 to 16 bp, a payment is no sale |
| Target against buyer | 326; 222 | 1.2% a case | 75; 31 | 60; 24 | 30 to 60 bp |
| Pins falling together | 108 in 42 weeks; not counted | unknown | 1.5%: 73; 0.75%: 30 | - | 20 to 30 bp |
| Spin-offs, 22 months | 132; 225 | 17.1% | 65; 26 | 84; 37 | about 50 bp (assumed) |
| Industries with deals | 158; 172 industry-years | 2.9% a year | 30; 14 | 31; 14 | - |

**Seen beyond the signal, and only this:** the share taken over and the sessions until then (allowed), and as signals of the third idea how many pins fell by how much in 1999 to 2009. 46 of 997 pins stood a tenth lower at some time. If those are sold, the book is empty at one point of 2008: selling on a fall of a tenth throws everything out in a panic. No mean, no return.

**Costs.** Spread inside the calm window by two estimators (Abdi and Ranaldo, Corwin and Schultz): middle 32 and 24 bp in 1999 and 2000, 19 and 18 in 2001 and 2002, 22 and 20 after. One cent is 4 to 6 bp of such a share. The estimates hardly fall after 2002, so they are likely too high: in calm shares they count swing as spread. No source with the spread of targets was found.

## Ideas and decisions

| Order | Card | Expected a year over T-bills, fully paid | Largest loss | My odds that it earns money after costs in both spans |
|---|---|---|---|---|
| 1 | [`ef_deal_pins`](../../../ideas/ef_deal_pins.yaml) | 1 to 3% to 2009, 0 to 2% after | 5 to 15% | 2 in 5 (Passed: 1 in 6) |
| 2 | [`ef_deal_pairs`](../../../ideas/ef_deal_pairs.yaml) | 1 to 4% to 2001, 0 to 2% after | 10 to 20% | 1 in 4 |
| 3 | [`ef_pins_fall_together`](../../../ideas/ef_pins_fall_together.yaml) | at most 1% | part of 1 | 1 in 3, too few cases to show it |
| 4 | [`ef_spinoff_hold`](../../../ideas/ef_spinoff_hold.yaml) | small companies plus 0 to 5 points | over 50% | 1 in 5 |
| 5 | [`ef_deal_wave`](../../../ideas/ef_deal_wave.yaml) | 0 to 2 points | as the market | 1 in 12 |

Expectations, losses and odds are arithmetic and judgement. **Said plainly: none of the first three is a high return.** Pins are a calm, nearly neutral book; what speaks for them is that the sample can decide, the cost is small and the recognition works.

**My advice: screen 1 to 3 together as one question, leave 4 and 5.** Three forms are allowed; they are the three first cards.

**Decision of the head, 30 December 2026:** cards 1 to 3 approved as one screen with three forms, 1999 to 2009; 4 and 5 rejected.

**Searched:** merger arbitrage; takeover; deal spread; spin-off; pinned; cash tender; slow-moving capital; fire sale; forced selling funds; deal break; low volatility; calm stocks; volatility collapse; merger; acquisition; rivals; SPAC; liquidity provision.

## Plan of the screen

One screen, three forms, 1999 to 2009 (head, 30 December 2026). Written before any return was computed. The program reads no day after 31 December 2009; days of 1998 serve only as the past of a signal.

**0. What is claimed.** Takeover targets recognised from price and volume alone earn more than T-bills after costs, because holders pay to be rid of the wait and of the risk of a break.

**The headline is one figure:** form A, mean gain a month over T-bills, after costs, on the money of the whole account with idle cash in bills, 132 months. Beside it the same on invested money only (days with at least one position, weighted by value). Forms B and C are second lines. Three looks, counted as three.

**Before any return is read** the program must find the counts again: 997 pins and 326 pairs, 1999 to 2009.

**1. Form A, pins.** Signal at the close of day t. The code is `signals(d, BASE | {"days": 15})` of `r03_count.py`; in words:
- Day j: return at least 10 points above the market's middle share; dollars traded at least 3 times their median of the 60 sessions before; common share, the company's main line, on an exchange; 60 returns before j on file.
- First t from j+16 to j+60 at which the last 15 daily returns, all after j, have a standard deviation of at most a quarter of that of the 60 sessions before j, closes within 3% of each other, trading on each of the 15 days, a median of at least 1 million dollars a day and a price of at least 3 dollars. A new jump of 10% ends the wait and starts its own. A company signals again only 250 sessions after its last signal. Signals from the first session of 1999; those of 1998 only block repeats; the book starts empty, in cash.
- **Bought at the close of t+1.** No trading that day or gone: the next session with trading, at most five sessions, then dropped.
- **Stake:** the smaller of a twentieth of the account's value at the close before and the free cash after cost; never topped up or trimmed; cash is never below zero. At most 20 positions; first come first served, on one day the larger median of dollars in the 15 sessions first. Idle cash earns the bill rate of the day.
- **Held** to the last price and its booked ending, or sold at the close of the 250th session after the purchase. No exit on a fall. Money of an ending is free from the session after the last price. What is open on 31 December 2009 stands at its last close, without a sale's cost; its number is given.

**2. Form B, pairs.** The code is `candidates(d, 0.10)` and `first_only()` of `r03_count3.py` with link 0.95, link before of 0.6 at most or not on file, rest at most a quarter of the old swing. It differs from form A on purpose, as counted: looks at j+21, 26, ... 56; a second jump does not end the wait; the market's middle share is that of shares from 3 dollars. The partner trades at least 5 million dollars a day, the target 1 million.
- Target bought at the close of t+1, partner sold short at the same close for slope times the stake (slope of the 20 sessions, at most 1.0); numbers of shares never change. One place of the twenty. Gains and losses of the open short are kept apart from the free cash.
- Loan 0.5% a year; no interest on the proceeds; the short pays the partner's dividends (total returns). Second line: bills less 0.5% on the proceeds, as a fund gets them.
- When the target ends, the partner is bought back at the target's last close, at cost. When the partner ends first, both legs are closed at its last close; the short pays the partner's payment if it lies above that close, everything else counts as zero: **never a gain from the partner's ending.**
- B decides nothing. Long and short together are up to twice the stake, so it is no fully paid form in the owner's sense.

**3. Form C, one book.** A and B in the same twenty places, a company once (the first signal counts). **Second stake:** a pin of form A held in the book closes 2 to 10% below its median close of the ten sessions before, while at least 10 pins are alive and at least a quarter of them stand 1% or more below theirs. Bought at the next close, held 20 sessions or to the end, once in 20 sessions a share, only if one of the twenty places is free. A pin that falls alone gets nothing. *Alive:* every signalled pin of form A, placed or not, not ended, at most 250 sessions old, not a tenth below its best close since the signal.
- **C less A shows the mix of pins and pairs, not the rule for falls:** joint falls come when the places are full (31 of 90 in 2007). So the second stakes are reported by themselves (wanted, placed, mean gain a case after costs, error by week), and C once without them.

**4. Costs.** A side 16 bp to the end of 2002, 11 bp after (half the measured spread of the calm window); second line: twice that. Every purchase, sale, short and purchase back pays; brokerage is meant to be inside. No sale is charged for the endings `paid`, `deal_terms_unknown` and `deal_pattern`; one for every other ending and for the 250th session.

**5. Endings.** Headline on the cautious table `sharadar_strict_v1`: payment where known **and within 5% of the last close**; a payment further away, up or down, counts as the last close, because a share calm within 3% does not jump by that much at the end and the entry is more likely wrong; zero where the terms are missing or not believed, -30% for a disappearance in good standing, -100% for bankruptcy, removal and the unknown. Beside it: the payments as the panel believes them (to 30%), `sharadar_reason_v1`, and "last price paid". Counts by reason, and the sum of the few endings that are no takeover (two placed cases weigh about 0.05% a month).
- **Shown apart:** the sum over all cases of what the booked payment adds to the last price, gains and losses, as a share of the whole gain. The payment day may be a day late in the file and holds a price nobody could sell at.
- If the headline with every takeover at its last price is under 0.10% a month, the result reads "hangs on the endings" and is not worth a frozen plan.

**6. The setting is not innocent.** The 15 sessions were chosen by the share taken over in these same years. So the mean of the 17 neighbours (10, 15, 20 sessions; a quarter, a third; 2, 3, 5%; without the headline's own) stands directly beside the headline. **The headline counts only if that mean has its sign and at least two thirds of its size** (head's word). The means of the 10, 15 and 20 session groups are shown apart.
- **Change asked of the head, before the run:** "that mean is at least 0.067% a month (two thirds of the first bar)"; the ratio is printed and decides nothing. Reason: six of the 17 use 10 sessions, where 69 instead of 91 of 100 are deals, so a true rule must look worse there. If the neighbours earn 60% of the headline (assumed), a true 0.30% passes in 35 to 38 of 100 cases as it stands and in 84 as proposed; a worthless rule in 9 to 14 and 12 to 15. **Word of the head, 30 December 2026, before any return was computed: taken as proposed.** The bar of two thirds of the headline is replaced by "at least 0.067% a month"; the ratio is printed and decides nothing.

**7. Checks, no further forms.**
- **All pins at equal stakes,** whatever their number, brought back each day to the same share of the account, before the cost of that renewal, purchases and sales charged: what "first come first served" does. Signals without a place, by year.
- **Rule of `ev01` without its filing:** jump of 10% against the market's middle share on day d, closes of d to d+3 within 2.5%, seen at d+3, bought at d+4; no condition on volume or on the past swing; 1 million dollars a day (median of d to d+3), 3 dollars, main line, on an exchange; all else as form A.
- **Calm shares without a deal:** at each signal the five nearest in the sum of two ranks (swing of 15 sessions; median dollars of 15 sessions) among common main lines on an exchange, 3 dollars, 1 million dollars, traded on all 15 days, no jump of 10% in the 75 sessions before; a share may serve several pins. Held over the pin's own days, own endings, same costs. Those days are known only afterwards: a comparison on equal days, no book anyone could hold. Small jumps hide deals among them too.
- By year; 2000 to 2002, 2003 to 2006, 2007 to 2009, 2008 alone; ten best and ten worst cases as figures without names; the headline without the ten best.

**8. Beyond the market.** Market, bills, size and value from French's daily table, all over bills. **The line that decides:** monthly gain over bills on the market's of the same and the month before; the intercept is "the part beyond the market" (error by Newey and West, three lags). Beside it, deciding nothing: with size and value, same lags; with the market multiplied by the invested share of the evening before; falling and rising months apart, each with its lag; daily with five lags, because thin shares answer late. If the sign changes between the lines the text says so: a third of the money is not in deals, and small cheap shares did well from 2000 to 2006. The three worst months are named, with the market's.

**9. What is reported.** Money: what 100,000 dollars became beside bills and the market, return a year, largest loss on daily closes, share of the account invested, cases, turnover; then Sharpe ratio, error, t. One-sided 5%.

**10. What drops it.** Any of these for form A:
1. under 0.10% a month over bills after costs;
2. zero or less at double cost;
3. the part beyond the market zero or less;
4. 2002 to 2009 alone zero or less (it rests on 1999 to 2001);
5. point 6 not met.

Condition 2 will hardly ever act: double cost takes only about 0.035% a month. Condition 4 is the one that catches a gain of the first years.

Form C is judged by the same five (its neighbours: A's 17 with B unchanged) and never replaces the headline.
**Worth a frozen plan** from a Sharpe ratio of 0.75 on the account's money; all five met without it reads "not dropped, not shown". A gain of less than 2% a year over bills is reported as true but too small for the owner, unless form C shows clearly more: at least 1 point a year above A and a Sharpe ratio not below A's.

**11. What can be seen.** 679 of the 997 pins find a place, 62 a year, 16 places used on average. Pins that are not taken over are 10 of 100 cases but hold 30 of 100 days, as ordinary shares. So 0.2 to 0.3% a month can be hoped for on the account's money, about 1.2% a case at the upper end; swing 1.1 to 1.4%.
- True 0.30%: all five met in 87 to 94 of 100 cases if the neighbours earn as much, in 35 to 38 if they earn 60%; a Sharpe ratio of 0.75 is reached in 56 to 60. True 0.13%: 0.75 in 8 to 10. Worthless: 9 to 14 pass the five, at most 1 reaches 0.75.
- A pass without 0.75 therefore says little, and a "no" is weak evidence against a small gain.

**12. What the rule cannot tell.** A target above its offer because a higher bid is awaited, and one hardly below it, look like any other pin; neither can be filtered, both are held. The rule cannot tell a deal that will break, nor the size of the gap that is left; it cannot see before a year has passed that a pin is no deal. The kind of share and the industry are today's labels.

**13. The program.** `scripts/research/center/events_flow/deal_pins.py`, settings in `config/research/ef_deal_pins.yaml`. It writes statistics only: no prices, no names, no history of a share. Before the real run, `deal_pins_test.py` on made-up shares: a pin that is paid; one that breaks; one that moves to another market; a pair; a signal at t unchanged when everything after t is altered, and a purchase that earns nothing of t+1; a made-up market without any gain, which must give minus the costs, and one with a planted gain, which must come out.
Also: a payment 25% off, an election; an ending on t+1; no trade from t+1 to t+5; two signals on one day with one place left; twenty grown places and a new signal (cash never below zero); a partner that vanishes at -100% (no gain), its dividends; a pin open on the last day; the sale at exactly 250 sessions; later endings and later `primary` altered as well as later prices; a book that is 0.3 of the market a day late, whose intercept must be zero.
Rows in `trials.csv`: A, B, C, one for the 17 neighbours, one for each check.
**After the run:** `rc-skeptic` on the result; `rc-checker` with own code if it is not dropped.

### What the skeptic said about the plan, and what was changed

[`skeptic_plan`](../notes/events_flow-r03_skeptic_plan.md), 30 December 2026: "stands with these limits". No return was computed. All six musts are in the text above, except that point 6 waits for the head.

| Objection | Answer |
|---|---|
| Payments up to 30% off the last close are believed; the mean distance is as large as the hoped gain a case | limit of 5%, up and down; "hangs on the endings" now acts at 0.10% |
| The neighbour condition stops a true rule | change asked of the head, point 6 |
| Form B's signal differs from A's in the code; the ending of the partner can be read two ways | functions named, counts to be found again; never a gain |
| Form C cannot show the rule for falls | second stakes reported by themselves |
| Cash could fall below zero | smaller of stake and free cash |
| Double cost never acts; 0.75 is reached in 6 of 10 true cases | said in 10 and 11 |
| Market alone is too kind a judge | four more lines beside it, the first decides |

Not taken: half a sixteenth as the cost until April 2001 (under 0.01% a month, the second cost line covers it).

## Results

None yet.

## Feedback of the head
