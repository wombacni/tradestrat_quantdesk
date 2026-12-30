# crypto-r06, step 1, version 1: attack on the plan before it runs (skeptic, 30 December 2026)

No quote or single trade was opened, nothing loaded. Marks: **[C]** computed by me from the 5-minute bars in the store, **[R]** read, **[S]** suspected.
Scripts: scratch folder `crypto/skeptic` (`rank.py`, `calib.py`, `worlds.py`, `noise.py`, `more.py`), not in the repository.

**Short:** the sample can decide, better than I expected. But theta does not mean what the page says, the cautious queue is not cautious as written,
and the test of the hour is decided by noise. Verdict: **run after mending** (points 1 to 5).

## What I computed first
| bp a trade, F2, with the head's change | Kind | Strict | Orders that take |
|---|---|---|---|
| Ranking's own orders, 51,827 [C] | **4.30** (large 3.71, middle 4.43, small 4.77; 2024 4.82) | 6.30 (2024 6.72) | 21.4% |
| 126 coin-days, 69,552 orders [C] | 4.04 | 6.13 | 20.3% |

Without the change my code gives 3.32, as step 0. The two samples resemble each other: strict less kind is 2.00 and 2.09. That speaks for the bridge.
**To pass, theta must be 0.03 or less**, that is a queue cost of at most about 4.09 bp on the drawn days. By the page's own words
(0 = as good as a touch) only a queue as good as a touch would pass. That is not so, see 1.

*Made-up best price:* last trade put at the bid or at the offer (once guessed from the next trade, once by coin toss), spread = whole price steps nearest to twice
the half-spread, no order takes. It is a stand-in, not a quote. Two figures below = the two guesses.

| Order at the made-up best price | Theta | Final figure | Computed directly on the ranking's orders |
|---|---|---|---|
| a touch fills | **-0.89; -0.73** | 2.5; 2.8 | 2.6; 3.0 |
| only one price step through fills | **+0.35; +0.38** | 5.0; 5.1 | 4.9; 5.0 |

## Faults, worst first

**1. Theta does not run from 0 to 1. Must be mended (words; no change of gate or headline).**
Kind and strict use a limit half a spread off the last trade, a fifth of which "take". The queue order stands at the true best price and almost never takes. So theta mixes two things:
a better place for the order (about -0.8) and the queue (up to +1.2) [C]. Expected range -0.9 to +0.4. Theta = 0 would mean that only about 3 in 10 of the orders in doubt are filled, not "as good as a touch".
A reader who sees -0.3 will think of a mistake, stop, or cut it at 0. The cut would not turn the main gate (below 0 passes either way), but it would show 4.30 for a true 3.5 and fail 2024 falsely (kind 4.82 against 4.5).
*Words:* "Theta is taken as it comes and never cut; values below 0 are expected, because the bars charge orders that take and the true best price does not. For the same orders two more readings are computed from the trades:
touched at the true best price, and traded one price step beyond it. The place of the queue between THESE two is what is said about the queue. They decide nothing."
Strike "0 = as good as a touch, 1 = as bad as trading through".

**2. The cautious queue counts one trade twice when the quote comes before the trade. Must be mended. THIS CHANGES THE HEADLINE'S RULE: the head decides.**
Rule: those ahead shrink by trades, and are never more than shown. If a trade of 300 first shows up in the quote (800 to 500: ahead cut to 500) and then in the trade file (500 to 200), 600 are gone instead of 300.
The files have no common number, only times; trades are merged over up to 100 ms [S, from memory of the exchange's description]. Trial (b) does not see a lag of that size.
Direction: too kind. Size unknown before loading; at worst the queue is eaten twice as fast.
*Words:* "Those ahead are cut to the shown quantity only by the LARGEST quantity shown at our price within 250 ms before and after. At equal times the trade comes first. The trial prints how many trades fit the quote at shifts of -250, -100, 0, 100, 250 ms;
if another shift than 0 fits best by more than 2 points, stop and report."
Apart from this the attack fails: the cut to the shown quantity is a true upper bound of those ahead, also with cancellations, and the best level alone is enough for it, because
while our level is not shown those ahead are simply held. Hidden orders remain, as the page says.

**3. Three gaps in the rules of the queue; two people will fill them differently. Must be mended.**
- "If the best price has moved away in our favour, so that our level is not shown": for a purchase our level is hidden when the best bid has RISEN, which is against us. If it has fallen we are alone and first.
  *Words:* "If the best bid is above our purchase (best offer below our sale) on arrival, ..., everything shown when our price is the best again is ahead of us. If our level disappears later, those ahead are held; when it is shown again, they are the smaller of the held and the shown."
- Not said: the other side quotes at or through our price without a trade in the file. In truth we are filled. Leaving it out is too dear.
  *Words:* "If the best offer comes to or below our purchase after arrival (mirrored for the sale), we are filled at our price for 2 bp."
- Not said which trades eat the queue. *Words:* "At our price only trades forced by the other side count (sellers for a purchase). Beyond our price any trade fills us whole."

The second item moves the headline a little to the cheap side: **the head should know.**

**4. The hour test is decided by noise. Must be mended. THIS CHANGES WHICH FIGURE IS JUDGED: the head decides.**
In made-up worlds with no difference in how the queue fills, theta of 00:30 to 02:30 moves the final figure with a scatter of 0.3 to 0.5 bp (400 worlds each) [C]. The line of 0.5 is crossed in 6 to 38 of 100 worlds; then the dearest of three counts, so the error goes one way only:
at a true 3.7 the judged figure reaches 4.5 in one of twenty, and 9 of 100 honest passes are lost. The other way round a true difference of 0.5 is not reliably seen.
The window holds only 150 to 190 orders in doubt, in 90 to 100 separate runs. The side test is fine: scatter 0.10 to 0.17, a difference of 0.5 would be seen.
What sees more: the hour's own kind and strict are already in the ranking's orders of all days. Only the SHARE FILLED among the orders in doubt has to carry over. With about 95 runs it is known to about 10 points, and 10 points are worth about 0.24 bp.
*Words:* "Hour and side are tested on the share the queue fills among orders touched and not traded through at the true best price, in the hour (the wanted side) against all others, days drawn again. The difference is turned into bp with the cost of a missed order.
The transfer fails if it makes the figure dearer by more than 0.5 bp AND its range (5 to 95%) leaves out zero; then the dearest is judged. If it is dearer by more than 0.5 and the range holds zero, the headline is judged and 'transfer to 01:00 not shown' stands beside it."

**5. Left open for two people who do not talk. Must be mended (one line each).**
- Theta of a third: its own or the common one? And for 5,000 dollars? *Words:* "Conditions by third use the common theta of that size; thetas by third are shown." (With either reading large and small hold in most worlds; the third condition hardly bites [C].)
- Half-spread in the bars for calibration orders. *Words:* "the hourly table one full hour before the hour of the moment, as at 00:00 for 01:00."
- "Every coin-day with the same weight" and "sums over all orders": *Words:* "all orders of a coin-day count alike; a coin-day that falls out leaves numerator and denominator."
- Remainder of the queue order: *Words:* "best price of the other side shown at the end of the hour, plus 5 bp, nothing else."
- Best price at 00:00:00 lies in the file of the day before: *Words:* "first quote of the day if it comes within 10 seconds, else the moment is left out for both sides."
- Wanted side: *Words:* "coins the ranking does not hold that day are left out of this test only."

**6. The change for orders that open beyond the limit does almost nothing. May stay.**
It raises kind and strict in the drawn days and in the ranking alike and drops out: the final figure moves by 0.05 bp in every world [C]. It is no protection of the headline; it matters only for condition 2, and strict stands at 6.3 against 8.7,
so **condition 2 is met already and decides nothing any more.** Say so on the page.

**7. The year 2024. May stay, with one sentence.**
Orders in doubt are 3.4 to 3.8% where the price step is 1 bp or more and 0.9 to 1.0% where it is finer [C]. Coarse steps: 64% of the drawn orders, 64% of the ranking's own in the months with quotes, **46% in 2024**.
So the mix by step on the page is needed. By half-spread and step alone the cover of 2024 is 82%, turnover will bring it lower: "not shown for 2024" is likely.
Stand-in for 2024: 3.3 to 3.6 (touch) and 5.4 (one step through) against 4.5. The edge used comes from 2024 and the fills from other months; no computing heals that.

**8. Condition 3 is on the edge for reasons that have nothing to do with fills. May stay.**
USD 5,000: 92.7% of the ranking's orders are within 1% of the hour's trading; in 2024 the ninth tenth stands at 1.01% [C]. Orders that turn a position round are about 16% of the trading and twice as large; counted so 91.9%.
*Words:* "judged over all three years; a turned position counts with its true size."

## Does the reference cancel? Yes, attack fails
With a purchase and a sale at every moment the reference drops out of the sum. In the one-sided test it does not drop out exactly, but over 276 moments a day it is small. The ranking's own cost stays on the first trade, as its published edge does.

## Ratio or difference? Hardly matters, attack fails
In the made-up worlds the two differ by at most 0.1 bp, and both hit the directly computed figure within 0.05 to 0.25. Weights and single runs: half filled, the figure moves by at most 0.04 without any one coin-day and 0.07 without any one day.
For small groups (hour, 2024, fine steps) the ratio has a small denominator: show the difference there first.

## Can it decide?
| True share of the orders in doubt that the queue fills | Final figure, 5 to 95% (two guesses of the best price) | Held at 4.3 |
|---|---|---|
| all | 2.2 to 2.8; 2.5 to 3.1 | always |
| half | 3.4 to 4.1; 3.6 to 4.3 | 99 of 100 |
| a quarter | 4.1 to 4.6; 4.2 to 4.8 | 48; 19 |
| none | 4.7 to 5.2; 4.8 to 5.3 | never |

- **The gate turns at about 26 to 32% of the orders in doubt filled.** The error is about 0.3 bp either way; 0.5 if whole coin-days fill or miss together, 0.5 with the ranking's months drawn again. Less than the 2.3 bp between the ends: it decides unless the truth lies near a quarter to a third.
- Cases: 1,720 orders touched and not traded through are 918 runs on 21 days, the ten dearest runs carry 10% of the gap, the three dearest days 27% [C]. The page is right to draw days. The point estimate alone judges: at a true 4.3 it is a coin toss. Write the range in the same line as the figure.
- The lead's 1 in 15 rests on the scale of step 0, which counted the orders that take and the wrong place against the queue. The gate is nearer than that [C, on a stand-in]. What a queue really fills I do not know; orders at the back are filled when the price is about to pass, so a third is no safe guess.

## Holes through which the gate could be met by mistake
Quote before trade (2); reading the kinder bound as the headline. **Missed by mistake:** the hour line (4); the unfilled order that the other side's quote has reached (3); theta below 0 taken for a fault (1).

## My looks
Two on the ranking's orders with the change (F2, F5, kind and strict), eight with made-up best prices, one on volumes, ten made-up worlds. No variant is proposed. The gate of 4.3 is not touched. For `trials.csv`: not entered by me, my order allowed this file only.

**run after mending**: 1, 3 and 5 are words; 2 and 4 change the headline's rule or the figure that is judged, so the head decides them before anything is loaded. Not "do not run": the outcome is open, both answers can occur, and the error is small enough to tell them apart.
