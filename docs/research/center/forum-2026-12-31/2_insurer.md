# The insurer: three ways to be paid for standing there

No return of a rule was computed here; I counted cases and read the desk's own published figures. My counts are quick and not rebuilt.

## 1. The catastrophe layer: standing offers far below the price

**Idea.** A borrowed coin position that is closed by force is sold at any price, and in those minutes the usual buyers step back. We rest small, fully paid buy orders far below the price on many coins, wait like a reinsurer whose cover starts only above a high deductible, and sell again within hours. The seller pays for being taken at once.

**How the book is run.**
- The deductible is set in each coin's own usual hourly swing, so that each order is hit about equally often. Orders are renewed every hour.
- 25 places of the same size; at most half of the account may be filled in one event.
- After an event the next orders go deeper.

**What is new.** The desk bought *after* falls, at a close, and held for two days: no rebound (`co39`); after deep falls coins tended to go on falling (`cr_fall_goes_on`, short side, low power). `cr_forced_map` tried to say *where* forced sales sit. For shares, `events_flow-r01` guessed -10 to +10 bp for a low bid, and in `ef_close_limit` 99 of 100 fills came from the fall before. `crypto-r01` advised against buying after cascades, on 30-day figures. I found no measurement of an order that already rests 10 to 20% below and is out within hours.

**Count** (Binance perpetuals in USDT, 2021 to 2024, hourly bars, coins with at least 5 million dollars traded in the 24 hours before; 393 coins, 5.9 million coin-hours):

| Low of the hour below its start by | Cases | Separate events (24 hours apart) | Cases in hours with more than 50 coins |
|---|---|---|---|
| 10% | 10,592 | 344 | 68% |
| 15% | 4,197 | 186 | 78% |
| 20% | 1,727 | 94 | 72% |

About 46 events a year at 15%. Most cases come in a few hours in which everything falls, so the true unit is the event.

**25,000 dollars.** 25 orders of 1,000 at 15%: 25 x 8,760 hours x 0.071% = about 156 fills a year, 156,000 dollars turned over. Each 1% kept per fill after cost is 1,560 dollars, 6% a year. With the limit of half the account I count half: 3%. The size per fill is **unknown; I found no source that measures it**. If 2 to 3% stay, 6 to 9% a year, plus whatever the waiting cash earns. Worst: half the account filled and those coins fall another 40%: -5,000 dollars, -20%.

**Experiment tonight.** Five-minute bars, written down first: order at 15% below the start of the hour, filled only if the price trades another 0.5% lower, 0.15% cost, sold four hours after the fill. One figure: the mean **per event**, not per fill. Look at 2021 and 2022, confirm on 2023 and 2024. Dead if
- the mean is under 1% in either half, or
- nothing is left without the five best events, or
- Bitcoin bought in the same minute did as well.

With 186 events and a swing of 8% an event (guess), the error is 0.6 points over all four years, 0.8 in a half: 2% would be seen in each half, 1.5% only over all.

**Strongest argument against.** The fill is the bad news. I am filled in full in LUNA and only touched in the harmless wicks. The desk's record on "buy the fall" is bad nearly everywhere.

## 2. Pricing rules like an actuary: the desk's own claims table

**Idea.** An insurer does not ask whether one new customer is proven safe; he looks at what customers of that kind have cost. Some of the desk's 326 entries have a figure from the years that built the rule and one from locked years. That is a claims table: it gives a fair expectation for each *kind* of rule, a stake that fits it, and a fixed way to change the stake as days come in.

**What the table says already.** 27 pairs of Sharpe ratios found by text search in the result lines, not complete (while building, then locked; grouped by my hand):

| Group | Pairs | Built | Locked | Slope of locked on built |
|---|---|---|---|---|
| All | 27 | 0.69 | 0.39 | 0.36 (error 0.14) |
| Long and short books | 9 | 0.54 | 0.13 | 0.37 (0.22) |
| Holding the market in some form | 18 | 0.76 | 0.52 | 0.18 (0.19) |
| Built above 0.5 only | 17 | 1.00 | 0.58 | **-0.09 (0.18)** |

Once a rule looked good, *how* good it looked said nothing visible about later. The kind of rule seems to say more.

**What is new.** `models-r09` added near misses with their full bill and lost; `ml_signal_crowd` joined published signals; `multi_premium` weighs by past swing. None sets the stake by the desk's own record of broken promises. In research the idea is known (Chen and Dim, arXiv 2311.10685, search summary: as good as published rules, close to nothing after 2004).

**The rule for money.** Only kinds whose class average after cost is above zero are written. Each gets the same small fully paid stake. Every quarter the expectation moves from the class average towards the rule's own live record, by a weight fixed beforehand (years live / (years live + K), K from the table). Stakes follow it.

**25,000 dollars.** Twelve coin rules (the desk has perhaps six), each on a twelfth, swing 30% on its stake, link 0.1: book swing 12.5%. At a true ratio of 0.3 each: 9% or 2,250 dollars a year. At the 0.13 of the table: 3.9% or 975 dollars. Worst: about -25 to -30% (guess, two bad years).

**Experiment tonight.** Collect every pair from the records by a second person, with kind, number of trials, cost share and years. Leave each out in turn and predict its locked figure by its own built figure halved, by the class average, and by the mixture. Dead if the mixture does not beat plain halving, or if every long and short kind has a class average of zero after cost. By-product, and the question of the brief: what did the rules do later that the gate would have thrown out?

**Strongest argument against.** 27 pairs, related to each other, chosen because they were good enough to be read; the locked years were mostly the same years. The ideas stopped at a count have no second figure at all, so the table cannot fully say what the gate loses. And it only shares out what the parts bring.

## 3. The underwriting cycle: write only after the loss

**Idea.** Some papers pay a stated premium for a stated risk: catastrophe bonds, high-yield bonds, loans, preferred shares, emerging-market debt, mortgage trusts. After a loss the usual carriers are short of capital and the same risk pays more, so we write much then and little when it is cheap. A lower price here raises the contractual income by arithmetic; the question is whether the claims eat it.

**How the book is run.** Per class one line: premium quoted **now**, less average yearly claims over the long run, less cost, divided by the worst year. The stake follows this figure. Below a floor the money stays in T-bills, perhaps for years. No class above a fifth.

**Today as an example** (search summaries, not read in full): catastrophe bonds pay about 1.9 times their expected loss, spreads the lowest since 2017. Their index made 19.7% in 2023 and 17.3% in 2024, after Hurricane Ian in 2022, and 11.4% in 2025. The rule would write little now. In reinsurance Froot and O'Connell (NBER) found that a loss of 10 billion dollars raised prices by 19 to 40%.

**What is new.** `multi_premium` sizes by past swing, never by the premium. `EA11`, `EA39`, `EA40` time credit by trend and curve. `idea_x4_17` is one fund, untestable alone. I found nothing that pools the catastrophes of many classes as one sample.

**Count** (20 fund classes, 262 class-years to 2021; a catastrophe is a three-month fall of twice the usual swing and at least 4%): 83 falls, 34 of them while the S&P 500 was down less than 5%. **But the 83 fall into 21 quarters, the 34 into 15.** The independent risks I hoped for are mostly two: falling shares and rising interest rates (2013, late 2016).

**25,000 dollars.** I guess 3 to 4 points above T-bills when half invested on average: with bills at 3% about 6 to 7%, 1,600 dollars. Worst, a year like 2008 or March 2020 entered too early: -20%, 5,000 dollars.

**Experiment tonight.** One look: twelve months after each of the 21 quarters, averaged by quarter, against a mix of SPY and IEF with the same market share. With a swing of 10% the error is 2.2 points, so about 5.5 points are needed to be seen. Dead below that. I expect 2 to 4, so **probably undecidable with funds alone**; it would need yields and default records back to the 1980s.

**Strongest argument against.** It is buying credit after a fall: mostly buying shares after a fall, with less upside. Classes that never came back have no fund in our list.

## Looked at and left out

- **Selling long shots on event contracts:** thousands of independent risks, but Kalshi's terms forbid the data and later studies leave makers little (`masters-r01`, `masters-r06`).

## My ranking

1. **Catastrophe layer:** a payer by name, 46 events a year, an answer tonight. Chance that it lives: one in five (guess).
2. **Claims table:** costs an evening, speaks to whether the gate discards good rules.
3. **Underwriting cycle:** soundest reason, too few separate catastrophes.
