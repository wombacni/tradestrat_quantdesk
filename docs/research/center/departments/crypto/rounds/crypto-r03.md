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
| Coins on both, end of period (250,000 dollars; 1 million) | 23; 6 | 77; 45 | 89; 49 | 123; 80 |
| Gap in funding, 7 days, middle coin, points a year of one leg | 35 | 27 | 9 | 6 |
| the five widest coins of a day; the ten widest | 94; 77 | 73; 61 | 61; 50 | **36; 30** |
| of the ten widest, Hyperliquid dearer | 1% | 38% | 87% | 81% |
| Beginnings of a gap beyond 20 points | 30 | 190 | 316 | 231 |
| Half-spread, middle, Hyperliquid (6,000 dollars); Binance, bp | 8.5; 0.9 | 2.4; 1.2 | 2.3; 1.2 | 2.6; 1.4 |
| Round trip of a pair with fees, bp of one leg | 38 | 26 | 26 | 26 |
| Drift of the two prices over 14 days, scatter, bp | 12 | 18 | 22 | 56 |
| **Ceiling, ten coins, 14 days, a year on ALL money, before; after costs** | 43; 38 | 27; 23 | 20; 16 | **13; 9** |
| the same, long side may be the coin itself, after costs | 38 | 28 | 25 | 13 |
| Every coin alike, before costs, on all money | 25 | 17 | 10 | 6 |

- **Life:** a gap beyond 20 points lasts 17 days in the middle (quartiles 9 and 37). After 14 days 24 to 40% of the ten widest are still among them. Two weeks later 0.33 to 0.61 of the difference between coins is left.
- **Weeks:** 767 beginnings in 83 weeks, 142 coins.
- **After costs** in the ceiling charges a round trip for every block of 14 days; who stays in a gap that lasts pays less. The figure before costs is the true bound.
- The first six weeks turned the other way: shorts on Hyperliquid paid.

**Mended after the recomputation** ([checker](../notes/crypto-r03_checker.md)): dollars must be known on both exchanges, and an empty last block no longer counts as zero in the ceiling (late 2024: 13 instead of 12). Nothing else moved by more than 1.6 points; the table shows the mended figures.

## First question: the arithmetic

(First version. The kept share was set too high; corrected under "Result of the look".)

A rule that knows the past only keeps about half of the gap it sees (slope 0.4 to 0.7), and each point counts half, because both legs are paid.

| A year on all money, estimate, no result | 2nd half 2023 | 1st half 2024 | 2nd half 2024 | 2025, if the published fall to a third holds |
|---|---|---|---|---|
| Both legs fully paid | about 18% | about 10% | **5 to 8%** | **2 to 3%** |
| Each leg at three times (reserve and closings not taken off) | | 30% | 15 to 24% | 5 to 8% |
| T-bill | 5.3% | 5.3% | 5% | 4% |

**Fully paid it falls at the desk by the head's own bar:** in the last half-year even full knowledge of the future brings 9 to 13% a year, a real rule about the T-bill's rate, and the trend is down by a third to a half every half-year.
Only the form with a loan could still pay, and only if the gap has stopped shrinking. That is no question for a test on 2023 and 2024 (chance to see 10% a year: about 100 in 100, it would "pass"), but for one look at the state of today. Lesson 34 (carry at 3.2, then against) is this very case.

## Second question: what only the pair can show

| Idea | Cases | Verdict |
|---|---|---|
| **Crowd on one exchange:** wide gap, short the coin against the others | 1,026 cases in 77 weeks; 1.6% in 7 days is seen in 80 of 100 | card [`cr_gap_crowd`](../../../ideas/cr_gap_crowd.yaml); size unknown, close to `cr_rise_turns` |
| Open interest moving from Binance to Hyperliquid ranks the coins | daily, 85 coins, deviation 11% a year | **dropped:** open interest has two sides and no direction; I know no reason for a sign. Costs 7% a year; a book with a Sharpe ratio of 1 is seen in 35 of 100 |
| Trading moving there, the same way | deviation 12% | dropped, the same |
| Price gap closes again | beyond 60 bp 8,926 beginnings | **dropped:** nine of ten are gone within the hour, mostly the one minute between the two readings |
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

**Decided by the head:** `cr_gap_crowd` rejected. The look is ordered (journal, 29 December 2026, 07:56 UTC).

## Plan of the look at 2025 and 2026 (written 07:58 UTC, before any file was opened)

| | |
|---|---|
| Read | Hyperliquid: coin, hour, rate, and the dollars traded that day; Binance: payments of the same day and the dollars traded that day. No price, premium or return |
| Days | the number 20261229 draws one day of the week, it fell on **Monday**: 100 Mondays, 6 January 2025 to 30 November 2026. A missing file is replaced by the day after |
| Coins | on both exchanges, 250,000 dollars or more that day on the thinner one; matched by name, since no price may be read |
| **The figure** | the gap of the five widest coins of the drawn day, without sign, points a year, mean of the Mondays of 2026 |
| **For which figure the bar was written** | 28 points stood for the five widest by the mean of **seven days** (36 in late 2024), widest in the same week, not for coins chosen a week before. One day alone is wilder: in 2024 the five widest of a single day stood at 1.51 times the 7-day figure ([same table for 2023 and 2024](../notes/crypto-r03_look_before.txt)). **So on single days the bar is 42 points.** Under 28: closed on either reading. From 28 to 42: closed too, and said so. From 42: what a test needs |
| Beside it, described | the coins that were widest a week before (known in time): their gap now, on the side they had; ten widest; half-years; dollars; how many of the gaps beyond 20 points still stand 1, 2 and 4 weeks later |

**A mistake of mine seen before the look.** I had assumed that half of a gap is kept. Chosen on one Monday, the five widest of late 2024 paid 10 points a year on the next Monday, out of 58 (early 2024: 19 of 95). Against the 7-day figure of 37 that is under a third. My estimate for late 2024, 5 to 8% a year on all money, was too high; before costs about 5% was there, after costs 3 to 4%. The bar of 28 points is therefore too low, not too high; it is left as written.

## Result of the look: above the bar by the letter, and the bar measured the wrong thing

[Output](../notes/crypto-r03_look.txt), [how a gap fades, 2023 and 2024](../notes/crypto-r03_look_fading.txt), code `r03_look.py`. One look. 90 of 100 Mondays: from 22 September 2026 on the files of the source are cut short (4 to 12 hours on the Mondays), so 2026 ends on 21 September.

| Points a year of one leg, the same Mondays throughout | 2nd half 2023 | 1st half 2024 | 2nd half 2024 | 2025 | **2026** |
|---|---|---|---|---|---|
| **Five widest of the day (the figure that decides; bar 42 on single days, 28 as first written)** | 113 | 89 | 58 | 84 | **72** (error 5) |
| **The five widest known in time: their gap seven days later, same side** | 41 | 19 | 10 | 10 (error 2) | **8** (error 4) |
| Gap of the middle coin | 26 | 13 | 8 | 7 | 6 |
| Beyond 20 points, still there a week later | 59% | 35% | 25% | 25% | 20% |
| Dollars a day of the five widest, thinner side, middle | 2.5 million | 6.2 | 7.3 | 12.6 | 1.2 |
| of them Hyperliquid dearer | 40% | 76% | 78% | 72% | 50% |

**By the letter the card is not closed.** The five widest stood above 28 on every one of the 38 Mondays of 2026; without four coins that were about to be taken off the mean is 66.

**But that figure cannot be earned, and I chose it badly.** The largest five of a hundred wild numbers are always large. What can be earned is the gap that is still there after one has seen it, and that fell from 41 to 19 and 10 points by late 2024 and has stood at about 10 and 8 since; whether it still shrinks cannot be told from these days. Today's wide gaps sit in small coins, as often on one side as on the other, and 80 of 100 are gone a week later (41 of 100 in late 2023).
My sum on the page needed a gap of 28 of which half is kept, so **14 points kept**. Seen a week later: 8 in 2026 (error 4), 9 in both years together (error 2). This comparison was not named as the judge before the look; the head decides what it is worth.

**The arithmetic once more, on all money, 28 days held, 26 bp a round trip** (the widest by seven days kept about 15 points over the four weeks in late 2024; for 2025 and 2026 scaled by the week-later figure, once against late 2024 on the same Mondays, 10, once on all days, 14; no result of a rule, price drift left out):

| | 2nd half 2024 | 2025 | 2026 |
|---|---|---|---|
| Both legs fully paid | 6% | 4 to 6% | 3 to 4% |
| Each leg at three times, before reserve, forced closings, a failed exchange | 18% | 12 to 18% | **8 to 12%** |
| T-bill | 5% | 4% | 4% |

Coins as thin as those of 2026 cost more than 26 bp; at 40 bp the 8 to 12% become 5 to 10%. A reserve of a third takes a third of it.

**The recomputation:** the deciding figure agrees, 72.0 with own code from the raw files (mine was 72.9, 72.0 after his correction); three days fetched again are equal to the last digit. He found four faults in my programs (two above; in the look, days with only part of Binance's payments, and ten Mondays without data in the number of days) and one in the data sheet. All are mended; none moved the deciding figure by more than a point.

## What a test would need

1. **Every day, not Mondays:** Hyperliquid's state for all days of 2025 and 2026 (about 8.5 GB through memory). From 22 September 2026 the table is cut short; the raw files of the same bucket would have to fill it. Mondays' funding of 90 days is seen, everything else unread.
2. **The rule fixed on 2023 and 2024:** chosen by the mean of seven days, traded a day later, left when the gap is gone, and a form whose threshold follows the past.
3. **The two price legs:** buying at Hyperliquid's price for 6,000 dollars and at Binance's half-spread in that very hour, 4.5 and 5 bp a side. In a spike the price of the dear side stands above the other, and that premium goes away with the funding: it helps whoever enters, and hurts whoever leaves in the next spike. Only prices can say which wins.
4. **The forced closing of one leg:** hour by hour with the highest and lowest mark price, maintenance rates by coin (5% taken, 10% as the hard case), money moved between the exchanges with an hour's delay, a reserve of a third. Beside it the day of 10 October 2025 as its own line: the winning leg closed by the exchange at that hour's mark, the other left open for an hour.
5. **The failure of one exchange:** half of the money gone, shown as a yearly charge of 1 and 2 in 100 (0.5 and 1 point of all money) and as the single event (a loss of 50%).
6. **What counts:** at three times, after all this, 10 points a year above T-bills with a largest loss under 50%, in 2025 and 2026.

**Chance to pass that, my guess from the look: 5 in 100.** It needs 14 points kept; 8 (error 4) and 9 (error 2) were seen. To beat T-bills by a little: about even at three times, but then a year's gain of a few points stands against the loss of half the money in one bad day.

**My advice: do not test it, close the card.** Not because the bar was missed, it was not, but because the bar was wrong.

**Proposed lesson:** *A bar must stand on what a rule can hold, not on what a day shows.* The five widest gaps stood at 72 points, far above the bar of 28; a week later 8 were left. The extremes of a noisy list are always large: set the bar for what was chosen beforehand and measured afterwards.

## Feedback of the head

29 December 2026. **Outcome: `useful_negative`.** The difference in funding between Hyperliquid and Binance was real money in 2023 and is about a T-bill now.

- **Good.** The round asked the one question that decides, whether the gap is still there, instead of a test on 2023 and 2024 that would have passed. The lead cleared its own bar and said in the same breath that the bar was wrong. The checker found four faults, all mended, none hidden.
- **Weak.** The bar stood on what a day shows and not on what a rule can hold. I read it before the look and let it pass; so this is my fault as much as the team's.
- **How the card closes.** Not by the bar, which was cleared, but by arithmetic afterwards. That is weaker than a decision fixed beforehand, and the card says so.
- **Kept as lesson 55.**
- **Where next.** `cr_hl_state` and the holdings of accounts are ready for a question on Hyperliquid alone. The gap itself is looked at again only if it widens (card).
- **Where not.** Funding between two exchanges in any choice of coins on these years.
