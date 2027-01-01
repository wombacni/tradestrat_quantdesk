# events_flow-r10: check of the one look at `ef_deposit_rank` on 162 new weeks

Checker, 1 January 2027. Code: `scripts/research/center/events_flow/check_r10.py` (own loaders, no import from the builder). 2021 to 2024 only.

**Verdict: agree. Lines 1 and 3 fail, 2, 4 and 5 hold. The rule is dead by the plan.** One wrong join in the deposits program, which the verdict does not account for (section 4).

## 1. Blind figures, saved 12:43:27 CET before any builder file was opened

t -0.295, mean week -0.069%, rule less comparison +0.823%, double cost -0.198%, from September 2022 +0.157%, other rounding +0.059%, 3,770 positions, ratio -0.167.

These held **a fault of mine**: pandas' `isin` drops a trailing zero byte of a binary address, so some deposit addresses lost their fillers (1,132 coin-days with one sender too few). Found by comparing readings coin-day by coin-day after the builder's files were open; mended and rerun 12:45:51. The builder's program, which works on hex text, was right.

## 2. After mending, against the builder

| | Line | Checker | Builder | Holds |
|---|---|---|---|---|
| 1 | t of the weekly lead (needs 1.645) | -0.228 | -0.223 | no, both |
| 2 | rule less comparison, a week | +0.822% | +0.823% | yes, both |
| 3 | mean week at double cost | -0.184% | -0.183% | no, both |
| 4 | mean week from September 2022 (96) | +0.148% | +0.149% | yes, both |
| 5 | other rounding, mean week | +0.048% | +0.049% | yes, both |
| | mean week; ratio a year | -0.054%; -0.129 | -0.053%; -0.126 | |
| | positions (other rounding) | 3,778 (3,896) | 3,778 (3,896) | |
| | lead a year: mean week x 52 / sum over 4 calendar years | -2.82% / -2.20% | -2.76% / -2.15% | |
| | money a year, fully paid: x 52 / 4 calendar years with their T-bill | +0.38% / +0.95% | not shown / +0.99% | |
| | largest loss against peak, daily marks: with T-bill / lead alone | 41.5% / 41.8% | not shown / 41.8% | |

- 162 weeks (2021 to 2024: 41, 38, 41, 42; about 40 a year), 159 with a position; no week left out (all files begin by 00:10 and end after 23:50). The three zero weeks are 4, 11 and 18 January 2021 (13, 15, 21 coins ranked). No zero week comes from the price holes of 2022.
- Readings: all 9,795 coin-days, senders, dollars and inputs equal. Weekly series: correlation 0.999992, largest gap 6.8 bp.
- **The whole remaining gap is the price of 01:00**: I took the close of the hour ending then, the builder the open of the hour beginning then. With its convention my program gives its weekly series to 0.11 bp (rule, comparison, other rounding; the rest is which day's T-bill). Its open is the better fill for an order sent at 01:00. Filling the 2022 holes from spot changes no weekly figure.

## 3. One week by hand: d = 9 October 2024 (lot, seed 7)

- Files of 8 and 9 October; 59 coins with a full reading, fifth rounded down 11, so 11 sold and 11 bought. In 01:00 on 10 October, out 01:00 on 17 October.
- **Sold, TRU.** 31 one-way senders, 523,159 dollars over a usual trade of 13.38 million = 0.0391, rank 55 of 59. Ranks of return 9, trade 17, week before 13, swing 53. Fit 44.40 - 0.235x9 + 0.126x17 + 0.086x13 - 0.457x53 = 21.31; residual +33.69, highest of the day. Largest sender 0xdc0175: 455,520 dollars through a deposit address into a Coinbase wallet. One-way: not on the wallet list, 2 partners (a hub has 100), nothing got from an exchange.
- **Bought, AXS.** 6 senders, 9,758 dollars over 17.84 million = 0.00055, rank 6; fit 40.72, residual -34.72, lowest. Largest sender 0x75cc88: 8,447 dollars through a deposit address into a Binance wallet, 1 partner.

| TRU short, 1/22 of the money | AXS long, 1/22 |
|---|---|
| 0.07593 to 0.07919: price -4.29% | 4.431 to 4.760: price +7.42% |
| funding +0.20%, cost -0.13% | funding +0.19%, T-bill -0.09%, cost -0.13% |
| lead -4.22% | lead +7.39% |

- Whole book: bought side mean +8.28%, sold side -13.13% (STORJ alone -52%); half of each = **-2.427%** (price -2.125, funding -0.125, T-bill -0.045, cost -0.132). Builder: -2.444% (the 01:00 price). Comparison that week: +2.27% against +2.26%.
- The 44 fills and the sum equal the vendor's Binance zips.

## 4. Faults, timing, joins

- **Wrong join, in `r05_flows.block` (and in the old 24 blocks): where two tickers of the contract list carry one contract, the later row takes all transfers.** MATIC goes to POL (no perpetual before September 2024), GAL to G, DODO to DODOX, TLM to TLMUSDTSETTLED, KEEP and NU to TUSDT (before 2022). Counted without any return: **321 coin-weeks with three senders were never ranked** (MATIC 144, GAL 74, DODO 45, TLM 28, KEEP 19, NU 11), in 144 of 162 weeks, up to 5 a week, 3% of the coin-weeks. So "each coin on Ethereum" was not what ran. Not mended and not recomputed here: that would be another form of the rule on a spent look. Line 1 would need a mean week of about +0.39% against -0.05%; I think that out of reach, but it is not shown.
- `market` keeps only the first life of a ticker with two (TLM after March 2023 in 75 weeks; BNX and ICP are not on Ethereum).
- **Timing:** nothing used after it could be known, apart from the wallet labels (from August 2022 on) and the contract and home list written in December 2026. Senders' kinds use d-1 and d only.
- **Decimals and multipliers:** middle transfer by coin 31 to 26,000 dollars, none off by a power of ten; perpetual over 1000 or 1000000 fits spot (only BEL leaves 0.9 to 1.1, down to 0.72, up to 1.008: a discount of the perpetual, not a unit).
- **Completeness:** against Coin Metrics, 28 coins and 324 days, middle 1.001; one coin-day of 7,740 below 0.9.
- **ANT** (3.5 times Coin Metrics' count; BAL, CRV, SUSHI 5 to 12% over; cause not known): 34 coin-days ranked, 13 positions, +0.3 bp of the mean week. Does not matter.
- **Ended contracts:** 4 positions (KEEP, NU, OCEAN, KEY), out at the last trade; none left out for lack of an entry trade.
- 600 fills and 300 funding sums drawn by lot equal the vendor's zips.

## 5. Unclear in the plan, and not checked

- Open: the price "at 01:00"; "a year" (times 52, or over calendar years in which only 162 of 209 weeks ran, while the builder's money a year takes the T-bill of all of them); whether the account's largest loss holds its T-bill; five a side under the other rounding (no week at 23 or 24).
- Not checked: the transfer files against Amazon's bucket (no download), contract addresses and decimals on chain, the wallet labels, the chances table, the 24 old blocks again.
