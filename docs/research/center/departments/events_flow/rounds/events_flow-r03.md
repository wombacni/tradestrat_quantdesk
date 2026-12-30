# Round events_flow-r03

30 December 2026. Stage: `scouting` finished, handed in for `ideas_review`. Two scouts (deals; spin-offs and the chain behind takeovers). **No return after a signal was computed.**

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

**Searched:** merger arbitrage; takeover; deal spread; spin-off; pinned; cash tender; slow-moving capital; fire sale; forced selling funds; deal break; low volatility; calm stocks; volatility collapse; merger; acquisition; rivals; SPAC; liquidity provision.

## Plan of the screen, draft (nothing runs before the head's word)

1. **Years:** 1999 to 2009. One confirming run on 2010 to 2021 only if the screen holds; 2010 to 2015 shown apart, because `ev01` read 2016 to 2021. 2022 on closed.
2. **Form A, pins:** the rule above; seen at the close of day t, bought at the close of t+1; a stake of a twentieth of the account, at most 20 positions, first come first served, the rest in T-bills; held to the last price, then the ending as booked by its reason on the panel's cautious table, or 250 sessions. No exit on a fall (two reasons known beforehand: `ev01`, and no drift after breaks).
3. **Form B, pairs:** link 0.95, new, calm; target long, partner short in the ratio measured at the signal and never changed; same stake, short leg at most as large; loan 0.5% a year, no interest on the proceeds.
4. **Form C, one book:** A and B in the same 20 places, and a second stake for a pin that has fallen 2% or more on a day on which a quarter of the pins stand 1% lower; a pin that falls alone gets nothing.
5. **Costs:** a side 16 bp to 2002, 11 bp after, twice that as the second line; no sale is charged where the holder is paid.
6. **Yardsticks:** T-bills; the market in rising and falling months apart; `ev01`'s looser rule; and calm shares without a jump, matched by swing and dollars traded, so that "calm" is not mistaken for "deal".
7. **Dropped if** form A or C, after costs, earns under 0.10% a month over T-bills, or its part beyond the market is not above zero, or the gain rests on 1999 to 2001 alone. **Worth a frozen plan if** the Sharpe ratio is 0.75 or more, because the later years must reach that for Passed (P3).
8. **Beside it,** without choosing: the average of the neighbouring settings (10, 15, 20 sessions; a quarter, a third; 2, 3, 5%). Shown with it: 2000 to 2002, 2008, the ten worst cases, the result without the ten best.
9. **Open, for the skeptic:** endings with unknown terms booked at zero; ending days a day late; the rule's look at the share taken over; twenty places when 37 pins are open.

## Results

None yet.

## Feedback of the head
