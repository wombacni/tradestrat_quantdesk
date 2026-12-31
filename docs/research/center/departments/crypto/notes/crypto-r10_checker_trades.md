# crypto-r10, single trades: independent check

Code: `scripts/research/center/crypto/r10_check_trades.py`. Part A was written before the program's output was opened.

## A. My own figures

Choices where the plan is open: tick = greatest common divisor of the day's trade prices; our price = bid rounded DOWN
to the tick; "below" is strictly below it; order stands H+5s to H+1h; sale and purchase take exactly 10,000 dollars
(last trade in part), 60 s; 5-95% from 2,000 draws of the 20 crowd hours, seed 20261231.
Inputs agree with the five-minute table: reference, bid = 0.85 x reference, fill bar and sale bar in all 256 fills.

1. Bars (12 of the hour, low and dollars within 0.1%), crowd: **195 of 200 agree**; no holes in `id`. Not agreeing:
   - BATUSDT 2021-09-07 15h, bars 5/6 and 8/9: dollars +0.30/-0.51 and +0.24/-0.15%, each pair cancels exactly.
   - XTZUSDT same hour, bar 0: -0.21%, cancels with the bar before and after.
   - CHRUSDT 2023-06-10 04h, bar 6: -0.11%, cancels with bar 5. STRAXUSDT 2023-11-09 16h, bars 3/4: cancel.
   - These four: trades counted in the neighbouring bar (time stamp at the edge); nothing is missing.
   - BIGTIMEUSDT 2024-02-28 17h, bar 6: table 16,763 dollars (0.15%) above the trades, no neighbour takes it up.
     Trades left out of the trade file, or the bar is odd; which one cannot be told from here.
   - All lows agree. Lone 21/22 (ANC, edge), February 9/10 (EOS, edge), May 13 of 24.
   - **2021-05-19 13h: 0 of 10 agree. Trades are missing** from 13:15:33 to 13:40:10 in all ten (id holes of 2,173 to
     17,234). Bars 3-8 off: dollars up to -100%, the hour -4 to -38%; bar lows up to 11.6% under any trade in the file.
     The bars are not the odd side. 12h: 10 of 10 agree; 14h: 3 of 4 (CRV, edge).
2. Crowd, served (all 200 fills, 0 left out; without the 5 odd ones the 10,000 share is still 160/160 and 35/35):

| dollars below | winners (164) | losers (36) | all (200) |
|---|---|---|---|
| 1,000 | 100% | 100% | 100% |
| 10,000 | 100% (100 to 100) | 100% (100 to 100) | **100%** (100 to 100) |
| 100,000 | 82.9% = 136 (77.5 to 88.7) | 91.7% = 33 (84.6 to 97.8) | 84.5% = 169 (80.0 to 89.5) |

   By hour at 10,000: every one of the 20 hours 10 of 10, both halves (W 65/65 and 99/99, L 25/25 and 11/11).
   At 100,000 by hour 6 to 10 of 10; 12 more are served only after the fill bar. Price already below ours when the
   order arrives: 3 crowd fills (and 1 lone, 1 May), counted by the same rule. Seconds after the hour to 10,000:
   median 1,354 (quarters 581 and 2,036).
   Other groups at 10,000: lone 22/22, February 10/10, May 21/24 (12h 10/10, 13h 9/10, 14h 2/4). Not served: BAND 13h
   (726 dollars below in its complete bars), 1000SHIB and CRV 14h (6,870 and 2,366 dollars); all three winners.
3. `buyer_is_maker` true = a seller was in a hurry: **yes**. In the seconds with a fall of 1% and more (7,863) it holds
   73% of the dollars; in seconds with a rise of 1% and more (6,744) 31%; all seconds 53%.
4. Against the opening price, crowd, per cent (sale: minus is worse; purchase: plus is worse):

| | mean | middle | worst |
|---|---|---|---|
| sale, winners / losers / all | -0.016 / +0.118 / **+0.008** | -0.032 / +0.105 / -0.015 | -0.442 / -0.427 / -0.442 |
| purchase, winners / losers / all | +0.130 / +0.075 / **+0.120** | +0.163 / +0.103 / +0.161 | +2.575 / +2.151 / +2.575 |

   In 62 of 200 sales fewer than 10,000 dollars were sold within 60 s (middle 5,448): the mean is of what there was.
5. By hand:
   - UNFI 2021-05-21 14h (fewest dollars below, winner +0.3%): first trade below after 2,322 s, back above 100 s later,
     44 hurried sales with 13,365 dollars, deepest 0.64% under us. 10,000 reached 83 s after the first; never 100,000.
   - FTM 2021-09-07 14h (loser -1.5%): under us from 2,848 s to the end of the hour, 52 million dollars, 16% deeper.
   - BAT same day 15h (winner +12.1%): below from 456 to 831 s, 1.1 million dollars, 7.8% deeper; served at once.
   - LDO 2024-04-13 19h (winner +10.3%): below for only 8 s at the end of the hour, 404,000 dollars, 3.4% deeper.
   - BAND 2021-05-19 13h (winner +72%, not served): 4 sales, 726 dollars, 1.1% under us, all in one second.
## B. Beside `crypto-r10_trades.txt`: AGREES (mine / theirs; on their set of 195: 100% / 100%, 100,000: 84.6% / 85%)
Same 18 of 256 left out; fault_may 12/13 = 92%; arrival below 3 / 3; dollars below 812,495 / 812,496; sale +0.008 / +0.01.
Gaps: purchase worst 2.575 / 2.56 (theirs is dollars/coins, mine dollar-weighted prices: theirs way gives 2.556). HIFI sale
left out by them: its sale bars are off +0.34/-0.95% (I kept it; nothing moves). Line (c) not recomputed (not asked).
Fault: "standstill hours: 0" under fault_may is wrong to read: all of 13h (1,477 s pause) was dropped before counting.
Unclear: rounding to the grid; "price stayed below" (theirs: first dip only, middle 0 s); is a last trade taken in part.
Limit: bars and trades are both Binance's; raw zips are deleted, so the cut files were not checked against the archive.
