# The skeptic on the screen of `ca_club_coins` (29 December 2026)

**Falls.** The figure is computed correctly and passes its bar as written. It does not show what the card claims, that fans push a coin up before its match: in the same hours the coins of clubs without a match rose just as much. What is left hangs on 2021, on a fee below the list price and on trading that moves no price.

Code: `scripts/research/center/cross_asset/skeptic_club.py`. No price file of 2025 or 2026 was opened. "Error" is one standard error, by calendar weeks, in points. (C) computed by me, (R) read, (S) suspected.

## Findings, worst first

**1. It is not the match (C).** All ten coins at the start of every case, same hours, so market and weekday drop out:

| Before costs, points | About to play minus idle | In or after a match minus idle |
|---|---|---|
| 2021 to 2024 | **-0.01** (error 0.28) | -1.03 (0.36) |
| only the case's own kick-off hour | +0.07 (0.32) | -1.04 (0.38) |
| the same, idle only from clubs with a complete calendar | +0.05 (0.29) | -1.07 (0.34) |
| 2023 and 2024, first form | +0.11 (0.22) | -0.66 (0.26) |

By year, first form: +1.72, -0.89, +0.41, -0.19.

- Tokens with no football match in the same hours: OG (e-sports) +1.62%, ALPINE (racing) +0.79%, CHZ +0.61%, Bitcoin +0.33%. The case minus OG -0.66 (1.11), minus ALPINE -0.15 (0.54), minus CHZ +0.34 (0.39), minus Bitcoin +0.63 (0.37).
- Moving the calendar by whole days shows where the regularity sits: +0.95% ending before kick-off, then -0.68% and -1.15% for windows one and two days later. That is the published fall during and after a match. The rule only stays out of it.
- *Limits of this finding:* its error of 0.3 cannot rule out half a point. An idle club existed for 1,318 of 1,781 cases (match coin +0.63%, idle +0.59%). The other 463 average about +1.9%, 172 of them are from 2021, and for them only OG, ALPINE, CHZ and Bitcoin can be compared.
- *Changes:* the reason to expect the gain again is gone. *Settled by:* nothing in these years; the contrast has too much scatter.

**2. The plan's second condition was nearly empty (R, C).** `rounds/cross_asset-r02.md` asks that the case "beats its comparison", with no p. It does so by +0.60 with p 0.078. The same coin on the same weekday and hour without a match gives +0.63, p 0.077.

**3. A made-up calendar passes too often (C; 2,000 draws each).**

| Calendar | Mean before costs | As high as +0.95% | Passes both conditions |
|---|---|---|---|
| moved by 1 to 8 whole weeks | +0.36% | 0.032 | **8%** |
| moved onto days without a match | +0.38% | 0.010 | **14%** |
| moved by 1 to 60 days | +0.10% | 0.006 | 2% |
| dealt to other clubs' coins | +0.08% | below 0.001 | 0% |

The weeks-moved draws land partly on other matches. The last two rows look strong because such windows often hold the fall after a match (finding 1). Holding a club coin on idle days already earns about 0.4% before costs in this sample, so the bar "above zero" partly tests the coin class.

**4. 2021 and a few weeks (C).**

| Net mean, % (p) | All weeks | Without the best | Without the best three |
|---|---|---|---|
| 2021 | +2.77 (0.05) | +1.78 (0.10) | +0.47 (0.32) |
| 2022 | -0.53 (0.74) | -0.84 (0.86) | -1.38 (0.97) |
| 2023 | +0.80 (0.06) | +0.37 (0.11) | +0.10 (0.35) |
| 2024 | +0.62 (0.04) | +0.53 (0.07) | +0.33 (0.17) |

- 2022 to 2024 together: +0.32%, p 0.17. Removing good weeks is a one-sided cut; it shows dependence, not absence.
- 2023 and 2024 together: +0.71%, p 0.012; without the best three weeks +0.36%, p 0.051. That is more than luck against zero, but the pair was picked after the table was seen, and against idle clubs it is +0.11 (0.22). It may not be quoted as a result.

**5. It cannot bear real trading costs (C, partly a rule of thumb).**

- At Binance's list fee, 10 bp a side, p is 0.056: the bar is missed. With the spread doubled as well: +0.55%, p 0.09.
- The average price of an hour assumes the order moves nothing, yet the stake is up to a tenth of the hour and above a tenth of the selling hour in 33% of cases. The usual root rule (hourly scatter times root of the share traded) gives 0.53% for both sides: net +0.22%, p 0.29. At half of that: +0.49%, p 0.12. Not measured. *Settled by:* order-book or small paper fills.
- Money line: 38,894 of 43,399 dollars come from 2021; the ten best trades bring 32,716. Without them 2022 to 2024 sum to -5,780 dollars. A full stake was possible in 27% of cases in 2023. "43% a year" should not be quoted.

**6. Chance of luck (C, on assumptions).** The lead gave the idea 1 in 25 beforehand. A true 0.75% passes in about 57 of 100, a made-up calendar in 8 to 14. After the pass the chance is therefore about 15 to 23%. The center's trial files hold about 390 looks, so passes at p 0.03 are expected by luck alone.

## Attacks that failed

- **The arithmetic:** my own code gives the same 1,781 returns to nine digits. One case by hand: PSG 10 March 2021, bought at 10.11, sold at 19.85, +96.3%, costs 0.24 points, net +96.0%.
- **Hour of trading:** bought an hour later +0.73%, sold an hour earlier +0.81%.
- **Error:** by months p 0.013, weeks drawn again 0.031, each week the same weight +1.08% with p 0.013. Weeks were not too kind.
- **Without the ten largest** is unfair alone; without the ten largest and ten smallest it is +0.53%, p 0.04.
- **First come, five places:** ties by lot instead of the alphabet give 43,048 to 44,758 dollars.
- **Matches put off:** 32 of 1,487 league matches lie more than four days after the middle day of their round; the twelve I looked at by 11 to 164 days, so known in time. Those put off within the last two days cannot be told apart; ten of them at -10% would cost 0.06 points (S).
- **Ended coins:** the archive keeps ended pairs (593 names); I know of no other football club among them. The ten are complete as far as the names tell.

## Is one read of 2025 and 2026 worth it?

**No.** The calendar holds 847 matches up to November 2026, not 950.

| Chance of p at most 0.05 | True 0.75% | True 0.375% | Lowest mean that passes |
|---|---|---|---|
| scatter of 2023 and 2024 | 70% | 29% | 0.57% |
| scatter of 2024 alone | 86% | 39% | 0.45% |

A pass would again not tell the match from the coin class, and the contrast that could tell has an error of about a quarter of a point. A pass would leave the trading question open.

## Looks

85 descriptions on 2021 to 2024: 9 comparisons, 14 shifts by days (their neighbours are not better rules), 4 kinds of placebo (8,000 draws), 17 cuts by year and week, 4 errors, 9 on trading, 26 on idle clubs, 2 on price push. Yearly splits of the comparisons and of the money line were printed beside them. One count of put-off matches without prices. None is a proposal.

**Verdict: falls.**
