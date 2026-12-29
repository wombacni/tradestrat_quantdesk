# crypto-r03

Started 29 December 2026. Lead: `rc-lead`. Stage: scouting.

## What I change after the last feedback

- **New data, not another rule on Binance alone.** The round stands on Hyperliquid's market state by minute since May 2023, which no test of the desk has read. 2025 and 2026 stay closed.
- **The arithmetic comes before the scouts.** `crypto-r02` lost a card to a wrong weighing (lesson 45) and overrated another (lesson 46). Here the return is stated on **all** money, both legs paid, before a paper is opened; if less than 10% a year is left at best, the card is dropped at the desk.
- **Same kind of case in the years that judge** (lesson 47): the count looks at each half-year, because coins on both exchanges went from 20 to over 100 in the period.
- **Money beside the T-bill first.** A trade without market risk competes with money lying idle.
- **State and result are kept apart** (how: see "The count").
- Access: only the open bucket and the desk's store. The closed sites of all departments stay closed; every member gets the list.

## What the memory says

| Entry | What it says for this round |
|---|---|
| `x_coin_venues` | Binance against Bybit: entry at a difference of 30% a year gave 4.0% a year **on one dollar for a pair of two**, so 2% on all money if both legs are paid; 10.8% in 2021, 0.7, 0.5 and 4.1% after. Lower entry thresholds lose. Reopen if "a third exchange with other customers is added (Hyperliquid)" |
| `coin_premia`, book `carry` | Coin against its perpetual: 3.2 in development, nearly all in 2021, then -1.8% a year against T-bills |
| `search_crypto_other`, `co01` | the always-on form, screened earlier |
| Lead of one exchange over another | nothing on record (search words: leads, lead lag, price discovery, premium index, follows exchange, private traders crowd, open interest); funding and open interest of Binance alone are in `crypto_map` B1, B3 and `coin_neutral` |

## Data request

[`cr_hl_state`](../../../data_requests/cr_hl_state.yaml): 592 daily files, 4.54 GB through memory, about 0.3 GB kept; four drawn hours of the order book as a check.

Approved and loaded ([data sheet](../../../../next-level/data/cr_hl_state.md)). The head's three points: the last minute before the hour is kept, not a mean; it **is** the rate paid (correlation 0.9998 in five coins, the rate at the beginning of the hour only 0.61 to 0.88); the "price a real order would get" stands for 20,000 dollars in Bitcoin and Ether and 6,000 in the others, so for 2,500 dollars it is careful.
Trap found: before 8 June 2023 the table shows an hourly rate but it was paid every eight hours. From 11 August to 15 December 2024 many files end in the evening (301 hours).

## The count

Code `scripts/research/center/crypto/r03_count.py`, `r03_count2.py`; output [first](../notes/crypto-r03_count.txt), [second](../notes/crypto-r03_count2.txt). Coins with 250,000 dollars a day or more on the thinner exchange (a stake of 2,500 is at most 1%).

**How state and result were kept apart.** The size, life and spread of the gap are what both exchanges display; no choice made from it was held and added up. Price drift appears only as a scatter, centred within coin and half-year. "How it lasts" is a slope without a mean. The ceiling is chosen with full knowledge of the future: no rule, only an upper bound.

| | mid 2023 (6 weeks) | 2nd half 2023 | 1st half 2024 | 2nd half 2024 |
|---|---|---|---|---|
| Coins on both, end of period (250,000 dollars; 1 million) | 23; 6 | 77; 45 | 90; 49 | 123; 80 |
| Gap in funding, 7 days, middle coin, points a year of one leg | 35 | 27 | 9 | 6 |
| the five widest coins of a day; the ten widest | 95; 77 | 75; 62 | 61; 51 | **36; 30** |
| of the ten widest, Hyperliquid dearer | 1% | 38% | 87% | 81% |
| Beginnings of a gap beyond 20 points | 30 | 197 | 318 | 233 |
| Half-spread, middle, Hyperliquid (6,000 dollars); Binance, bp | 8.5; 0.9 | 2.4; 1.2 | 2.3; 1.2 | 2.6; 1.4 |
| Round trip of a pair with fees, bp of one leg | 38 | 26 | 26 | 26 |
| Drift of the two prices over 14 days, scatter, bp | 12 | 18 | 22 | 56 |
| **Ceiling, ten coins, 14 days, a year on ALL money, before; after costs** | 43; 38 | 27; 24 | 20; 16 | **12; 8** |
| the same, long side may be the coin itself, after costs | 38 | 28 | 25 | 12 |
| Every coin alike, before costs, on all money | 25 | 17 | 10 | 6 |

- **Life:** a gap beyond 20 points lasts 17 days in the middle (quartiles 9 and 37). After 14 days 24 to 40% of the ten widest are still among them. Two weeks later 0.33 to 0.61 of the difference between coins is left.
- **Weeks:** 778 beginnings in 82 weeks, 142 coins.
- **After costs** in the ceiling charges a round trip for every block of 14 days; who stays in a gap that lasts pays less. The figure before costs is the true bound.
- The first six weeks turned the other way: shorts on Hyperliquid paid.

## First question: the arithmetic

A rule that knows the past only keeps about half of the gap it sees (slope 0.4 to 0.7), and each point counts half, because both legs are paid.

| A year on all money, estimate, no result | 2nd half 2023 | 1st half 2024 | 2nd half 2024 | 2025, if the published fall to a third holds |
|---|---|---|---|---|
| Both legs fully paid | about 18% | about 10% | **5 to 8%** | **2 to 3%** |
| Each leg at three times (reserve and closings not taken off) | | 30% | 15 to 24% | 5 to 8% |
| T-bill | 5.3% | 5.3% | 5% | 4% |

**Fully paid it falls at the desk by the head's own bar:** in the last half-year even full knowledge of the future brings 8 to 12% a year, a real rule about the T-bill's rate, and the trend is down by a third to a half every half-year.
Only the form with a loan could still pay, and only if the gap has stopped shrinking. That is no question for a test on 2023 and 2024 (chance to see 10% a year: about 100 in 100, it would "pass"), but for one look at the state of today. Lesson 34 (carry at 3.2, then against) is this very case.

## Second question: what only the pair can show

| Idea | Cases | Verdict |
|---|---|---|
| **Crowd on one exchange:** wide gap, short the coin against the others | 1,041 cases in 79 weeks; 1.6% in 7 days is seen in 80 of 100 | card [`cr_gap_crowd`](../../../ideas/cr_gap_crowd.yaml); size unknown, close to `cr_rise_turns` |
| Open interest moving from Binance to Hyperliquid ranks the coins | daily, 85 coins, deviation 11% a year | **dropped:** open interest has two sides and no direction; I know no reason for a sign. Costs 7% a year; a book with a Sharpe ratio of 1 is seen in 35 of 100 |
| Trading moving there, the same way | deviation 12% | dropped, the same |
| Price gap closes again | beyond 60 bp 9,107 beginnings | **dropped:** nine of ten are gone within the hour, mostly the one minute between the two readings |
| Hold the receiving side at Binance only over a payment above 0.5% | 231 payments, 99 days, 31 coins, two thirds in the second half of 2023 | dropped: minutes, not days; the price moves by the payment |
| Coin listed on Hyperliquid first | 24 | dropped: too few |
| One exchange leads the other's price over half a day or longer | no source; Binance leads by about a second | dropped |

## Sources read

One scout, [note](../notes/crypto-r03_two_venues.md), 12 sources, the rules of Hyperliquid in full, the evidence mostly excerpts. Closed or left alone from now on: substack.com (terms bar scraping), bitmex.com and archive.org (terms not readable).
**Seen of 2025 from outside:** two published averages (gap 4.6% a year instead of 14.7; 10 October 2025). No own look.
The rules of the exchange in 2023 and 2024 (fees, cap) are not proven; today's higher fee is charged throughout.

## Ideas and decisions

| Order | Card | Who pays | Chance at 20%; 10% a year | A year; largest loss | My odds that it earns money from here on |
|---|---|---|---|---|---|
| 1 | [`cr_two_venues`](../../../ideas/cr_two_venues.yaml) | buyers on credit on Hyperliquid | 100; 100, but see above | fully paid 5 to 8% in late 2024, falling; loss small, except half of the money if an exchange fails | fully paid better than T-bills: 1 in 20. With a loan: 1 in 8 |
| 2 | [`cr_gap_crowd`](../../../ideas/cr_gap_crowd.yaml) | the same, if late | size unknown; 1.6% a case seen in 80, 0.5% in 19 | unknown; as every short of small coins 40 to 60% | 1 in 25 |

**My advice:** no test. `cr_two_venues` closed as a fully paid trade; its door stays open on one condition that can be looked up without a price, below. `cr_gap_crowd` rejected.

**The one cheap look that would settle it (needs the head's written order, it opens 2025 and 2026 for funding only):** the state of the five widest gaps, one drawn day a week from January 2025 to December 2026, about 100 files, 1.4 GB through memory, no price of a coin, nothing added up by a rule.
Bar fixed now: with each leg at three times, half the gap kept, 15 round trips a year and 10 points a year wanted over T-bills, the five widest must stand at **28 points or more** in 2026 (36 in late 2024). Below that: closed for good. Fully paid the same demand asks for 68 points.
