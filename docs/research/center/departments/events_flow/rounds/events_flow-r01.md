# Round events_flow-r01

28 December 2026. Stage: `testing` finished, handed in for `result_review`.

## What I change after the last feedback

First round, so there is no feedback. How I read the charter and the head's order:

- The order is a new rule that makes money after costs, built from many short, independent bets in mid-sized and small US stocks. Not a measurement, not a second look.
- **The starting points named by the head have all been run.** `UNTESTED.md` is a map of the morning of 27 December; the areas written later the same day answered it. In-sample 2017 to 2021, same stocks, dead names in:

  | Starting point | Where it was run | What came out, before cost, less like stocks |
  |---|---|---|
  | N01 filing in the session, reaction goes on | `news_clock` NC02 | -42 bp in three sessions (32 cases a year). The time of an 8-K is a legal deadline, 3.4% of 9,022 filings show any reaction |
  | N02 gaps with and without a filing | `news_clock` NC01 | with: -5; without: -48 (rise), -2 (fall, own gap) from 10:01 |
  | N05 second day after a strong close on news | `news_clock` NC03, NC04, NC05 | -17, -68, -19 |
  | N06 filing at an odd hour, N04 peers | `news_clock` NC07, NC08 | +22 (t 1.2); +13 against 23 of cost |
  | N13 unusual volume | `smid_weekly` SW13, `pressure` P04 | wrong sign, -14 bp in 20 days |
  | N14 large firms lead small ones | `smid_weekly` SW06, `pressure` P09 | 1 to 7 bp a week against 27 of cost |
  | N03, N07 to N12 | `news_clock` NC09, `pressure` P01 to P11 | nothing after cost |

- So I look for what these failures have in common instead of a further event. About 130 rules on these stocks **sent a market order into a spread** (6 to 30 bp a round trip), often at 9:31 or 10:01, and several notes say
  where the gross effect was: "the published effect sits in the opening price itself" (IN07), "the bounce is over within the first minute" (IS12). No rule of the desk ever used an order that **earns or avoids the spread**:
  a limit order at the open, a bid resting under the market, auction in and auction out. That is a different mechanism with a payer of its own (the one in a hurry), not another setting.

## Sources read

Notes: [`evidence`](../notes/events_flow-r01_evidence.md), [`fills`](../notes/events_flow-r01_fills.md), [`data`](../notes/events_flow-r01_data.md), [`power`](../notes/events_flow-r01_power.txt), [`counts`](../notes/events_flow-r01_counts.txt).
Checked by me in the source: tables 4, 5 and 7 of Della Corte, Kosowski and Wang (draft of November 2015, marked incomplete).

1. **The reversal of the night's move sits in the opening price.** S&P 500, 2011 to 2014, long and short, before costs: signal at 9:25, filled at 9:30: 0.31% a day; seen at 9:30, filled at 9:31: 0.11%; at 9:45: 0.04%. All stocks: 2.03% a day to 2006,
   1.05% from 2007 to 2014. Never shown there: the long leg alone, anything after 2014, and whether the 9:30 trade is the auction.
2. **Against it:** the one practitioner who published such a rule calls it dead after 2008 (Chan, blog, signal and fill at the open); buying gaps a minute late lost (QuantRocket, blog); false opening prints of small stocks look like reversal (Bogousslavsky).
3. **Bids resting under the market** are filled when it is bad to be filled (Linnainmaa, abstract). No source gives a figure a fill after 2010.
4. **Night winners** still move at night, but by 2 to 4 bp (judgement); two funds built on the night closed in 2023.
5. **Orders.** Alpaca takes limit-on-open until 9:28 and market-on-close until 15:50, whole shares only; open buy orders tie up buying power, so not every stock can have an order: rank the evening before.

**Fault in our conduct:** scout 1 went on asking two sites after they had refused (www.nber.org two more requests, www.utupub.fi three more, the latter a bot check), and used a browser-like client name. Nothing came of it and nothing in the notes rests on it.
The next brief says: one refusal ends it, for the whole site.

## What the data can carry

- Closing price in the store = auction, everywhere. Opening price = auction for Nasdaq stocks (checked on the Nasdaq-100: 3 to 5 bp too cheap on gap days). **For the NYSE it often is not:** on 27% (S&P 500) and 20% (400, 600) of days with a gap of one range
  the large print follows minutes after an early small one, and the store holds the small one. An edge measured on those prices would be worthless. The official prices are in a service the desk uses daily (request `ef_open_auctions`).
- Beside WRK and TGNA five more false days in the panel: EBIX, RRD, SRC, ARNC, AAN; JWN has a bad print. Exclusion in ordered steps: note `data`, section 5.
- Coverage 97% to 100%; vanished companies are in (18% of the cases).
- 8-K count as ordered: 9,538 filings without results within the session, 2017 to 2021. `news_clock` had 9,022 on its own set.

## Ideas and decisions

Bp a case, before costs unless stated. "Expected" is my judgement from the sources. "Visible" = 2.8 standard errors of the mean of the days, February 2017 to 2021 (errors from stand-in stocks and unsigned ranges, `power_r01.py`; no return of an event stock was read with its sign).

| | Card | Expected | Cost | Visible | Cases, days a year | My advice |
|---|---|---|---|---|---|---|
| 1 | [`ef_gap_auction`](../../../ideas/ef_gap_auction.yaml) | 15 long, 12 short (0 to 30) | 7 | 14.5 a leg, about 10 both | 2,724 + 1,897; 233 | load the auction prices, then screen |
| 2 | [`ef_results_fall_short`](../../../ideas/ef_results_fall_short.yaml) | 30 to 40 (72 seen in-sample) | 7 | 50 to 40 on 2022 to 2026 (2.5 errors) | 107 to 161; about 90 | screen of the fill only, then the head decides on one read |
| 3 | [`ef_resting_bid`](../../../ideas/ef_resting_bid.yaml) | 0 (-10 to 10) | 2 to 5 | 5 to 10 (estimate) | 4,751; 239 | no |
| 4 | [`ef_night_winners`](../../../ideas/ef_night_winners.yaml) | 2 to 4 | 4 or more | 1 to 2 (estimate) | 5,000; 250 | no |

**Money, if the expectation is right.** Card 1, ten places of a tenth on each side: 44% and 46% filled on average, so the account is turned about 111 and 116 times a year; net 8 and 5 bp give **about 15% a year**, volatility about 13%, largest loss to expect 12% to 20%.
If the edge is nil, the costs alone lose 16% a year. Card 2, five places of a fifth: 21 turns at 29 bp net, **about 6% a year**, 14% if the seen size were true; largest loss 10% to 15%, and a single jump of 30% against one position costs 6%.
The two hold different stocks (no results against results) and could share an account.

**Looked at and dropped without a card:** N01, N02, N04 to N06, N13, N14 (run, table above); funds priced away from their peers and country funds that copy the US day (evidence before costs and before 2015); falls bought at the close and sold
at the next open (IS04, IS06, IN04: less than other stocks earn that night; the one new source covers companies smaller than ours and needs the closing price it buys at).

**Decision of the head, gate 1.** Cards 3 and 4 rejected as advised. Card 1 approved in substance, waits for the official opening prices (owner's yes needed); plan and code are made meanwhile, no return of an event. Card 2 approved as a screen of the fill on 2017 to 2021;
it can stop the idea, not confirm it.

**An argument that does not hold.** The head read NC01 (rises without a filing, bought at 10:01, lost 48 bp in three sessions) as support for the short leg of card 1. The path says otherwise: to the close of the first day these stocks gained **+8 bp** over their list (own gap: +6), after one session +6 (-7), after two -26 (-24),
after three -48 (-48). All of the loss comes after the first day; the short leg is closed on the first day and would have paid it. Rises that had turned by 10:00: -2 on the day. So these looks say nothing for a short sale held to the close; what lies between the auction and 10:01 they did not see.

## Plan of the screen `ef_results_fall_short`

Written 28 December 2026 before any new figure; second form, after the skeptic's attack ([note](../notes/events_flow-r01_skeptic_fall_plan.md); what I changed stands under the plan). One form. It asks one thing: what is left of the 72 bp when the order has to wait.
**Known beforehand:** 525 cases, 72.4 bp to the last bar (t 3.6), chosen as one of twelve cuts in about 90 looks; all five years above zero.

**Step 0, the seen form.** From the old reduced table (`search/intraday_stocks/parts`, `key.parquet`) rebuild exactly 525 cases and 72.4 bp. If not, stop. Its definitions are the plan's for steps 1 and 2: opening = open of the first minute bar; last close = close of the last minute bar of the day before; volume and turnover from minute bars.

1. **Stocks:** member of the S&P 500, Nasdaq-100, 400 or 600 on the day, 1 February 2017 to 31 December 2021, last close from 5 dollars, median turnover of the 20 days before from 20 million dollars, no split, spin-off or early-close day, at most five calendar days since the last bar.
2. **Signal, on bars that ended by 10:00:** results since the last close (calendar's first tradeable session, before the open or after the close); opening at least one ATR under the last close; volume at least three times its 14-day mean for that time; last price under the opening; **lowest price at least 10% under the last close.** Rule 201 is taken to be in force for every case.
3. **Order.** At 10:01:00 the bar of 10:00 is complete. Limit = its close plus one cent; if that minute has no trade, the last close of the bars 9:56 to 9:59; if none, no order (counts as not filled). **Live in the bars 10:02 to 10:11**, then cancelled. All prices of limit, fill and exit as traded, not adjusted for splits.
4. **Fill:** in the first of these bars whose high is above the limit by at least one cent and at least 2 bp; price = the limit, also if the bar opened above it. A touch is no fill.
5. **Exit:** closing auction, price = the day's official raw close. If the stock has no bar from 15:50 to 16:09: the next traded price, also on a later day; counted. Every case in which official close and last regular bar differ by more than 1% is listed and looked at (names in the store, not here).
6. **Cost:** 7 bp a round trip for a filled case, 14 beside it. No borrow fee.
7. **Ladder, same 525 cases, one change at a time:** (a) seen form; (b) exit in the closing auction; (c) sold at the open of the bar 10:02 without the rule; (d) the plan. The gap between (c) and (d) is the price of waiting.
8. **Yardsticks over the same minutes:** all other stocks of the same list and day; SPY.
9. **Account:** five places of a fifth; more than five signals: the lowest last price at 10:00 against the last close first; a signal not filled leaves its place empty. Return a year on the whole account, largest loss, worst day, worst case, share of days without a position.

**Shown always, chosen from never:** filled and unfilled side by side (number, return from the limit to the close); time to fill; highest price between fill and close (share that went 10, 20, 30% against us); years; without 2020; without the ten best days; lists; cases whose bar 10:02 opens above the limit, and the result without them
(the broker may refuse or reprice such an order; minute bars cannot tell); the part "(S&P 500, Nasdaq-100 or 400, or 50 million dollars a day) and price from 10 dollars", as a stand-in for easy borrowing, which stays **unproven**: no history of borrowable stocks exists here; fill only 10 bp above the limit.

**What must be left for me to recommend a read of 2022 to 2026.** All of it, counted per **signal**, a signal not filled = 0; else the idea is dropped:

- at least **50 bp a signal after 7 bp of cost** (the seen form had 65 on this scale, so waiting may cost at most 15);
- at least 35 when each day counts once;
- above zero without the ten best days;
- at least 25 in the part that stands in for easy borrowing;
- the account: at least 5% a year, largest loss at most 20%.

**What such a read could decide.** Error of the mean in 2022 to 2026 about 20 bp a signal. A true 50 is seen in about 80 of 100 cases; a true 25, the usual half for a signal chosen after a look, in about 35. So the read would tell "as large as seen" from "nothing", and could not find the half. The hurdle does not make the effect more certain, it only says whether the order destroys it.

**Changed after the skeptic:** hurdle per signal instead of per filled case (faults 1 and 2); order live from 10:02 (3); traded prices (4); step 0 and the ladder (5); two conditions that could hardly fail were taken out, two on the account put in (6); cases above the limit shown apart (7); borrowing called unproven (8); list of differing exits (9); the open definitions fixed (10).

## Results

### `ef_results_fall_short`: dropped

28 December 2026. Figures: [note](../notes/events_flow-r01_fall_result.md). Bp a signal, a signal not filled = 0, 525 signals on 330 days, errors by day.

| | before cost | after 7 bp | after 14 bp |
|---|---|---|---|
| seen form, sale at 10:01 (rebuilt exactly) | 72 (t 3.6) | 65 | 58 |
| sold at 10:02 without the rule, closing auction | 66 (t 3.3) | 59 | 52 |
| **the plan: order waits over the last price** | **37 (t 2.1)** | **31 (t 1.8)** | 26 |

- **Waiting costs 29 of 66 bp before cost** (t 3.3), because the unfilled fifth fell while the order waited: 423 filled cases made 46 bp from the limit to the close, the 102 that got away 197.
- **Hurdle: three of six conditions missed.** A signal after cost 31 (asked 50); each day once 21 (35); without the ten best days -5 (above 0). Met: stand-in for easy borrowing 30 (25), account 6.0% a year (5%), largest loss 8.8% (20%).
- **In money:** 6.0% a year with 77% of days empty, worst day -3.7%, worst case -16% of a position, no case more than 20% against us within the day. **62% of the profit is 2017:** 2018 to 2021 gives 15 bp a signal (error 19) and 2.4% a year; 2020 lost.
- In 199 of the 423 fills the price already stood above the limit when the order went live. The rule may refuse such an order; counted as not filled the figure is 27.

**The hurdle was mine and was fixed before the run; I drop the idea and do not ask for a read of 2022 on.** The drop does not show that the effect is absent. It shows that who may only wait gets half of it, and that the rest rests on one year and ten days.

### `ef_gap_auction`: against

29 December 2026. [Result page](../../../../next-level/results/ef_gap_auction/RESULT.md). Frozen, run once on 2017 to 2021.

- **Net lead of both legs -13.4 bp a day** (-24.7 to -2.2), before cost -6.1 (-17.4 to +5.2). Purchases -36, short sales +3 (not shown). No year above zero. All five conditions missed.
- **In money:** plan's form -12.2% a year with a largest loss of 50%; fully paid half of it, -6.1% and 29%. SPY +18.2%.
- **What it means:** the stocks a program can recognise at 9:27 do not come back from the auction. Before cost it is zero, not a loss: a few large moves that went on make the minus. No read of 2022 on is asked for.

## The skeptic

- **Plan of card 2** ([note](../notes/events_flow-r01_skeptic_fall_plan.md)): ten points, all taken over before the run; the most important: the first hurdle counted filled cases only and could hardly fail.
- **Result of card 2** ([note](../notes/events_flow-r01_skeptic_fall_result.md)): "dropped" is the right word. No fault of the code found. Booking the 199 fills at the price of the moment instead of the limit (generous) gives 43 a signal, 33 by day and +6 without the ten best days: two misses are firm, the third is not. My first sentence on the cause was too strong and is changed above: 98 of the
  149 bp of the unfilled fall in the ten minutes themselves; afterwards filled and unfilled fall alike.
- **Plan of card 1** ([note](../notes/events_flow-r01_skeptic_gap_plan.md)): four faults that had to be mended before a freeze. (1) My conditions together would have passed a true edge of the expected size 11 times in 100; I had stated the 56 of the first condition alone. Now 56 for all. (2) The control with the independent price ran after a repair that had already removed what it should
  find, and the code of the official print was to be picked with the same source. (3) On the NYSE a few percent of false prints make a gain out of nothing, and nothing would have shown it: now a check of soundness before the freeze and a verdict FALSE PRICE. (4) "No return of an event was computed" was not true: the data check stored a signed first-minute move of gap stocks of the Nasdaq-100. It stands at the top of the plan now.

- **Result of card 1** ([note](../notes/events_flow-r01_skeptic_gap_result.md)): stands. No fault made the loss. My error of the mean was too small (3.6 planned, 5.8 in truth), so the test was weaker than stated. None of the tempting cuts deserves unread years.

## The recomputation

**Card 1** ([note](../notes/events_flow-r01_gap_checker.md)): own code from the plan alone gives -13.1 against -13.4 bp, the same account (-12.2% a year), the same verdict on all five conditions, daily correlation 0.992. Differences come from matching results to companies; faults in the program are listed there, none is worth 1 bp.

Card 2 was not recomputed by a checker: it neither looked good nor is it a test. The quant compared ten random cases with their raw bars; the skeptic reproduced the four figures a signal from the table of cases.

## Plan of the test `ef_gap_auction`

[Pre-registration, second form](../../../../next-level/prereg/ef_gap_auction.md), settings `config/research/ef_gap_auction.yaml`. What changed since the card:

- **The money was too high.** 15% a year counted every gap. A program at 9:27 sees about half of them (S&P 500 71%, S&P 400 39%, S&P 600 31%), and the buying power allows about ten orders a side. That leaves about 7% a year at my expectation, about 5% at 100,000 dollars, where the order itself moves the thin openings.
- **Orders are chosen at 9:27, not the evening before:** a limit one range away fills on 0.7% of stock-days, so forty orders sent blind the evening before would fill once in four days. The evening form is computed beside it as the lag-1 form.
- The 48 bp of `NC01` do not support the short leg (see "Ideas and decisions").

**A fault of ours.** The data check of the scouting stage stored one signed figure it was told not to compute (fault 4 above). I had not noticed it when I reported "no return of an event" at gate 1.

**The real auctions, before any return** (28 December 2026, 5.47 million prints, 1,903 names, 2017 to 2021). Three of my rules did not survive the data, all found by the team before a return existed:

1. *"Sound" = half of its own minute's volume.* The minute bars count a Nasdaq auction twice, so the rule would have thrown out 91% of the true Nasdaq auctions (data engineer). With "or" it would have let the feared NYSE fault through (quant, on made-up markets).
2. *Listing exchange = sender of the official close of the evening before.* Wrong on 17% of order days (data engineer). Now simply: the largest opening print of the day of any exchange. On Nasdaq-100 names it equals the independent cross on 91,894 of 91,894 days without a gap.
3. *Dropping days on which a later minute trades far more than the auction.* That looks past our entry and could choose the outcome: 3 bp for every 100 bp these cases are worse (skeptic, second look). They stay in the verdict.

The bar "at most 2% unsound NYSE prints" was missed (2.6%). It measured later trading, not false prints: on Nasdaq names, where the print is proven true, it is 4.3%. Two other tests stand in its place, chosen after the miss: the exchange's own label equals the print on 6,336 of 6,336 order days from November 2020, and a print far under the stock's usual size occurs on 0.03%. **The head decides whether that is enough.**

**Loader for the auctions:** `scripts/research/center/events_flow/auctions_pull.py`, tested on made-up answers; the head had it run outside the laptop. Data sheet: [`alpaca_auctions.md`](../../../../next-level/data/alpaca_auctions.md).

## What the next round should do

1. **Leave the opening of large and mid-sized US stocks alone.** With the 130 rules of 27 December and this one it is covered from the evening order to the close: nothing before cost at 9:27, 9:31 or 10:01. A further form needs information nobody here has (order imbalance before 9:28, quotes, the text of the news).
2. **Look where few others can stand:** forced sellers over weeks (charter, point 2) with the power line first, or events with a text (point 1) if a free source with a time stamp exists.
3. **Errors of the mean from the cases' own kind.** Stand-ins scaled by the median range hid the tails: 1% of the days made a quarter of the variance. Take the scatter from older or other data of the same event, or multiply by 1.5 to 2 and say so.
4. **Rules that throw out cases may not look past the entry.** Three rules of mine looked reasonable and were wrong; one would have flattered the result by 5 bp. The skeptic should see every exclusion with the question "when is this known?".
5. The reduced auction set is new and good for closes and openings (`ext/alpaca_auctions`): fills of other strategies can now be booked at official auction prices.

## Feedback of the head

29 December 2026. **Outcome: `useful_negative`.** Checked by me on the stored daily series: -12.2% a year and -50% in the plan's form, -6.1% and -29% fully paid. Two ideas tested, both without a gain before costs.

- **Good.** The plan was attacked until it could no longer flatter itself. Three rules that looked past the entry were found before any return, one of them worth 5 bp in our favour. A bar that was missed was named as missed, not bent. The wrong figure for the fully paid account and the wrong odds were both corrected by the team unasked. The "no" says how far it reaches.
- **Weak.** The error of the mean was 5.8 bp instead of 3.6, so the odds I froze the plan on (48 in 100) were in truth about 29. With 29 I would have asked whether the test is worth a whole evening. The account in small places was computed in a way the plan did not say, and I passed the figure to the owner before it was checked.
- **Kept as lessons 43 and 44.** Scatter from the event's own kind of cases; every exclusion asked when it is known.
- **Where next.** Forced sellers over weeks (index deletions, spin-offs, dividend cuts, tax selling), power line first. Events with a text only if a free source with a time stamp exists.
- **Where not.** The opening of large and mid-sized US stocks in any form, the opposite trade in small companies, the short leg alone. 2022 on stays closed for all of them.
