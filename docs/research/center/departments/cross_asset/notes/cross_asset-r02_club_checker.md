# cross_asset-r02: check of the screen `ca_club_coins`

Own code: `scripts/research/center/cross_asset/check_club.py`. Written from the plan alone.

## Verdict

**Agrees.** Main figure +0.75% a case (p 0.03) reproduced; the gate is met by the letter (main above zero with p <= 0.05, and the case beats its comparison). The comparison is smaller by the plan's words read my way (+0.54 against +0.60; p 0.099 against 0.078). Prices, buy and sell of the 1780 shared cases are identical (to 1e-9), correlation of net returns 0.9999995.

## Side by side

| | checker | lead |
|---|---|---|
| Cases / left out as young | 1781 / 234 | 1781 / 233 |
| Main: mean net, p | +0.746%, 0.034 | +0.75%, 0.033 |
| Before costs | +0.949% | +0.95% |
| 10 bp a side, p | +0.645%, 0.057 | +0.65%, 0.056 |
| Same coin without a match, before costs | +0.408% | +0.35% |
| Case minus comparison, p | +0.539 (net-net), 0.099 | +0.60 (gross-gross), 0.078 |
| 2021 / 2022 / 2023 / 2024 | +2.75 / -0.53 / +0.80 / +0.62 | +2.77 / -0.53 / +0.80 / +0.62 |
| Without the ten largest | +0.32% | +0.33% |
| Mean weighed by stake | +0.89% | +0.89% |
| Places taken; median stake | 1363; 4,414 | 1362; 4,422 |
| Stake above a tenth of the selling hour | 449 (33%) | 33% |
| Dollars by year | 38,485 / -4,947 / 15 / 9,435 | 38,894 / -4,972 / 24 / 9,453 |
| Dollars a year on 25,000 | 10,747 | 10,850 (43.4%) |
| Largest loss | 11,407 $ = 45.6% of 25,000 | 16.3% of the high then reached |

The ten largest and ten smallest cases are the same names, values equal within rounding.

## Each gap and its cause

1. **Age rule (lead departs from the plan).** The plan says nine days old at entry. `club_screen.py` asks `entry >= first bar + 7 days`, that is nine days at kick-off. One case more: LAZIO 30 October 2021 (7.0 days at entry, +0.8%).
2. **Match list (lead departs from the plan).** AS Roma v Spezia, 19 January 2021, is marked `[awarded]`; the lead treats it as off. The plan drops cancelled matches only; this one was on the fixture list (the file shows 0-3 awarded). Net -5.8%, stake 3,530. It is the only difference between the two lists (2015 against 2014 club-matches in 2021-24, every coin and year otherwise equal).
   Gaps 1 and 2 together explain main +0.005, 2021 +0.02, AS Roma +0.03 (0.72 against 0.75) and most of the 410 dollars in 2021.
3. **Comparison, +0.54 to +0.60 (mostly the plan is silent).** Own cases, gross-gross: nine-day rule also on windows (mine) +0.540; seven days +0.566; no age rule on windows (lead) +0.577. Then the two cases of gaps 1 and 2: +0.598. Net-net against gross-gross -0.001; next hour against dropping an empty selling hour 0.000. The windows that decide are those in a coin's first days after listing.
4. **Costs.** Lead subtracts costs from the gross return, I apply them to the prices: +0.002 on the mean, up to 0.34 points on one large case. Half-spread formulas differ by under 1 bp.
5. **Largest loss: same fall, other base.** Both are 11,407 dollars (high 69,484, low on 4 January 2024). The lead divides by the grown account. With fixed stakes of 5,000 the loss does not shrink as the account grows: against the 25,000 named in the plan it is 46%. Report the dollars.

## Three cases by hand (raw zips, not through my loader)

| | buy hour: dollars / coins = price | sell hour | half-spreads bp | gross | net |
|---|---|---|---|---|---|
| Large gain: PSG v Barcelona, KO 10 Mar 2021 20:00 UTC | 23,183 / 2,292.9 = 10.1111 | 8,840,401 / 445,456.6 = 19.8457 | 0.00 / 13.80 | +96.28% | +95.81% |
| Large loss: City v Wolves, KO 11 May 2022 19:15 | 219,525 / 30,711.9 = 7.1479 | 122,124 / 26,232.7 = 4.6554 | 8.48 / 12.19 | -34.87% | -35.07% |
| Middle: Barcelona v Celta, KO 9 Oct 2022 19:00 | 6,349 / 1,126.8 = 5.6344 | 4,332 / 765.8 = 5.6570 | 8.61 / 8.11 | +0.40% | +0.13% |

Each with 12 bars in both hours; the bars were printed and each result equals the code's.

## Prices

- **Fault in the source:** `JUVUSDT-5m-2022-03.zip` holds every bar four times (35,712 rows, 8,928 times). Its hash equals the one in the download ledger, so it is as fetched from Binance. Both codes drop the copies. Any other reader of this archive that sums volume without dropping them counts that month four times.
- No bar of a case's buy or sell hour (41,620 bars) has an average price outside its low and high.
- Twenty extremes: all 576 bars present over the 48 hours, no single wrong trade, no change of unit. The moves are spread over many trades (SANTOS 28 October 2024: from 3.29 to above 5 within 15 minutes, over 100,000 trades).
- Thin buying hours carry large returns: JUV 8 April 2023 (+78%) bought in an hour of 18 trades and 2,173 dollars; ACM 15 September 2021 (+82%), 45 trades and 5,989 dollars.

## Other readings, what they give

| Reading | Result |
|---|---|
| Libertadores and Sudamericana counted | 1795 cases, main +0.81 (p 0.028), comparison +0.56 |
| Kick-off year local, not UTC | no change |
| Half-spread floored bar by bar | main +0.730 |
| Costs additive | main +0.747 |
| Main over the 1363 placed cases only | +0.78 (p 0.048) |
| Week of buying, not of kick-off | p 0.027 |
| Weekly means, t-test | +1.07, t 2.2 |
| Net case minus gross windows | +0.34 (p 0.21) |
| Ten largest by size either sign | the same ten |

None of the readings of the main figure at 5 bp turns the gate; at 10 bp a side (the list price) p is 0.056-0.057.

## Unclear in the plan

The age rule for comparison windows; net or gross in the comparison (and no test for it: "beats" is only the sign); "largest loss" (dollars, or a share of what); whether five-at-a-time binds the main figure; Libertadores for Santos; awarded matches; how costs enter. The lead's line "Europe's cups" (327 cases, +0.66%, reproduced) is a cut the plan does not name.

## Readings taken before any figure was computed (each with the other reading)

| # | Open point in the plan | Taken | Other reading (computed beside, where cheap) |
|---|---|---|---|
| R1 | Libertadores, Sudamericana (Santos) | not in: not a first division, national cup or European cup | in |
| R2 | A first date line of a date with no time anywhere above it | match dropped, counted | - |
| R3 | 1 Jan 2021 to 31 Dec 2024 | kick-off in UTC | local |
| R4 | Coin nine days old | buy hour begins at least 9 days after the coin's first bar | - |
| R5 | Nothing trades in the buying hour | no case | - |
| R6 | "next hour with a trade" for selling | hours counted from kick-off: [K,K+1h), [K+1h,K+2h), ... | - |
| R7 | Half-spread of a 5-minute bar | (buy price - sell price)/(buy + sell), bars with both sides; hour = mean of bars, then floor at 0 | floor each bar, then mean |
| R8 | "coin's mean of the year" | mean of all bars of that coin and calendar year, floor at 0 | - |
| R9 | How costs enter | sell*(1-c)/(buy*(1+c)) - 1 | gross - both costs |
| R10 | Five at a time | binds the stake-weighted mean and the money line; main figure is every case. Ties at the same buy hour by coin name. Stake 0 takes no place | main figure over placed cases only |
| R11 | Dollars a year | sum of pnl / 4 years | - |
| R12 | "largest loss" | largest fall of the running sum of booked pnl (in order of selling) | largest single-case loss |
| R13 | Comparison window | starts d days (1..60, both sides) from the buy hour; sells in its 48th hour; no kick-off from start-24h to start+72h; nine-day rule too; ends by 31 Dec 2024 | - |
| R14 | Net or gross in the comparison | net case minus net windows | gross-gross; net case minus gross windows |
| R15 | Calendar week | ISO week of kick-off (UTC); cluster error of the case mean, normal p | week of buying; t-test on weekly means |
| R16 | Ten largest | ten largest net gains | ten largest by size either sign |
