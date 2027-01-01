# crypto-r12

Started 1 January 2027. Lead: `rc-lead`. Stage: scouting. Question of the head: of two coins with the same gain last week, does the one whose gain was made in one group's hours do better in the week after than the one whose gain was made in the others'?

## What I change after the last feedback

- **The cheapest question that can break the chain comes first,** and its lines are written before its figures: are there groups at all, and is the split an old signal in another coat? Only then a plan.
- **The units without a reading are listed before a run** (coins, by reason), and known figures on the same data stand in this first part, not in a later one.
- **First odds stand beside every good figure.** Two rounds ended with a rule that looked good on known years and failed after them.

## Sources read

Searched here (1 January 2027): `overnight`, `intraday`, `hour`, `asia`, `session`, `night`, `clientele`, `clock`, `coinbase`, `upbit korea`. Nearest: `co12` (Bitcoin alone: 28-day sum of American hours or of the others, dropped, "the better half is plain trend"), `co02` (buying at fixed hours, dropped by cost), `night_day` and `x_overnight_only` (shares, held only at night), `idea_hb_day_night` (ranking shares on the day part of past gains, never tested), `coin_premia` with `coin_america_fade`, `crypto_map` K4 (hours of the day in small coins, nothing).

| Source | How much read | What it says |
|---|---|---|
| Lou, Polk, Skouras, "A tug of war", Journal of Financial Economics 2019, on an author's own page at personal.lse.ac.uk (no robots.txt there) | introduction, section 4.1, Table 1, conclusion | US shares 1993 to 2013, best less worst tenth by last month's night gain: next month **+3.47% at night and -3.24% by day**. By last month's day gain: -1.81% at night, +2.19% by day. Nine other countries alike, traces up to five years later. "Transaction costs will make the actual profitability ... much less attractive" |
| the same table, added up by me | sum of two printed figures | **Held round the clock almost nothing is left: +0.23% a month by the night sort, +0.38% by the day sort.** The split tells WHEN a share earns, hardly WHETHER |
| Barardehi, Bogousslavsky, Muravyev, "What drives momentum and reversal?" | search excerpts of the abstract and of a summary | US shares: last month's **day** gain turns round in the next month (-1.41% a month), over a year it goes on (+1.17%); the night gain does neither. Night = news, day = trades of people. Held round the clock |
| A paper of Tianjin University on Chinese shares | search excerpt | the same tug of war; it eats most of the gain of momentum |
| Hansen, Kim, Kimbrough, arXiv 2109.12142 | abstract page | Bitcoin and Ether: dollars and swings follow the hour and the day of the week, more so with time |
| A journal paper of 2026 on Bitcoin and Ether by pairs of sessions (its site is closed to us) | search excerpt | a session that earned in the past, one that ranks best in the sample and one that pays later are three different things |
| Arcane, Coinbase, AMBCrypto (trade press) | search excerpts | Bitcoin's gain by hours turns from year to year: Asia's hours -42% in 2022, +16% in the winter after |

**No source splits coins against coins by the hour.** New is the question, not the data.

**Correction to the chain in the charter.** It says that in US shares the split tells more about the following weeks than the whole gain. That is true of the following nights and the following days taken apart. For somebody who holds round the clock, as we would, the two parts cancel.

**Bill by the sources' size.** Shares: 0.2 to 0.4% a month between the outer tenths; the sort on day gains 1.4% a month, but that is plain reversal of the last month, which the order takes out. Coins swing about four times as much: 1 to 1.5% a month between the sides, so 6 to 9% a year with half the money on each side. Cost: 15 bp in and out, 52 times a year, on all the money: **7.8% a year.** By the sources nothing is left over.

## The hours, the signal and the one sign (written before anything was computed)

- **America:** the eight hours from 9:00 to 17:00 in New York, by New York's clock with daylight saving time, all seven days. It holds the whole session of the exchange (9:30 to 16:00); hourly bars allow no half hours.
- **The others:** the sixteen hours left: Asia's day (Tokyo, Seoul, Hong Kong, Shanghai trade between 00:00 and 08:00 UTC), Europe's morning, America's evening. The clock cannot tell America's evening from Asia's morning; that is a weakness of the chain.
- **Coins:** perpetuals of the desk's tables to 31 December 2024, ended contracts in; at least 60 days old, middle day of the last 30 with at least 5 million dollars, at least 160 of the week's 168 hours with a trade.
- **Signal at 00:00 UTC of each day,** from the 168 hours before: A = sum of log gains in America's hours, W = of all hours. Both divided by the coin's own daily swing (30 days). One regression across the day's coins: A on one, beta and W, each coin weighted by one over its swing squared (so the regression runs in units of swing), values beyond five weekly swings cut. **The signal is what is left of A.** Beta has to be in it: when the market rises in America's hours and falls in Asia's, every lively coin would otherwise get a signal that is only its liveliness.
- **The sign: plus.** What was bought in America's hours goes on, what was bought in the others' comes back. Reason from the chain: the large buyer spreads his order over days; the crowd that hurries after a rise trades in Korean and Chinese hours. **This sign is not blind:** `coin_premia` found on the same years (2021 to 2024) that American demand goes on and Korean demand turns, and the American half has since faded. The only paper that holds shares round the clock (Barardehi and others) speaks rather against it: gains made by people's trades in the day turn round within a month.
- **First odds: the head 1 in 12, I say 1 in 25**, because of the sum in the table above and the bill.

**The wall: it counts money.** Coins that trade 5 to 50 million dollars a day cannot take a large fund; for an account of 25,000 dollars with some 50 positions of 500 they can. It does not count heads: any program can read the hour of a trade for nothing. Whether the wall still stands in 2025 and 2026 is open; the confirmed week ranking earned there, the book on American demand hardly ranks any more.

## The breaking question and its lines (written before the figures)

Program `r12_split.py`. It cannot print a link between the signal and the whole gain of a later week; the later week enters only by its own split, freed of its own whole gain. Years that decide: 2021 and 2022; 2023 and 2024 stand beside.

1. **Does the split last?** Rank link between the signal of a week and the signal of the week after, mean over all days, error for overlapping weeks. In US shares the month-to-month split is worth about 0.16 (3.47% between the outer tenths against a swing of some 6% a month); for a lasting trait that makes 0.04 from week to week. With about 120 coins and 104 weeks the error is near 0.01. **Lives if the mean is at least 0.02 (half the size in shares) with t of at least 2.**
2. **Is it America, or any eight hours?** The same for the eight-hour window begun at every other hour of New York's clock (24 in all). **Lives if America's link is among the best six of 24.** If all windows last alike there is a habit of the hour, and no groups.
3. **Does it go with who trades?** (a) same week: signal against the share of the coin's dollars that was traded in America's hours, less its own mean of the eight weeks before; (b) same week, and the only reading that knows the buyer: signal against Coinbase's price gap and its share of dollars (the two halves of the book on American demand). **Lives if (a) or one half of (b) is above zero with t of at least 2.**
4. **An old signal in another coat?** All days, regression of the signal's rank on the ranks of the eight signals of the confirmed ranking and the two of the American book: **dead if the adjusted share explained is above one half, or a single link is above 0.5.**

All four must hold. If 1 or 2 fails there are no groups and the round ends. Shown besides, deciding nothing: the link over four weeks' distance and between halves of a year, by year; the same for larger and smaller coins; the share of dollars by hour.

## Result of the breaking question (1 January 2027; no return of a rule was computed)

**Dead by line 2. No plan, no look, no skeptic.** Notes [`split`](../notes/crypto-r12_split.txt), [`after`](../notes/crypto-r12_after.txt).

| Line | 2021 and 2022 (decides) | Needed | Word | 2023 and 2024 (beside) |
|---|---|---|---|---|
| 1 the split lasts to the next week | link +0.058, t 8.0 | 0.02, t 2 | holds | **0.000, t 0.1** |
| 2 America among 24 windows | place **15** | 6 or better | **fails** | not placed |
| 3 goes with who trades | more dollars than usual in America's hours +0.267 (t 17.6); Coinbase's price gap +0.008 (t 0.9); Coinbase's share of dollars +0.060 (t 4.6) | one with t 2 | holds | +0.207; +0.007; +0.013 (t 1.4) |
| 4 an old signal in another coat | the ten explain 1%; largest single link 0.06 | at most one half | holds: it is new | 3% |

**What it says in words.**

1. **In 2021 and 2022 every eight-hour stretch of the day lasted,** from +0.032 (from 5:00 in New York) to +0.088 (from 20:00, which is Asia's day). America's hours are in the lower half. There is nothing special about American buyers in the clock.
2. **In 2023 and 2024 it is gone.** America's split says nothing about the next week (by year +0.052, +0.064, +0.020, -0.019), and no window of the 24 is above +0.021. Two to four weeks apart a remnant of +0.02 is left.
3. **Line 3 holds by the letter and proves little.** A coin that rises in an hour draws dollars in that hour; this would be so without any groups. The reading that knows the buyer, Coinbase, shows nothing in the price and a small link in the share of dollars that is not there any more in 2023 and 2024.
4. **It is not an old signal.** Were it alive it would have been something of its own.

**Seen after the figures, changes nothing.** Is the verdict of line 2 fair, when all windows last? I drew 100 sets of eight scattered hours by lot. In 2021 and 2022 they last less (middle +0.022, highest twentieth +0.036) than America's connected hours (+0.058, above all 100). So connected parts of the day did mean something then: **"there were never groups" would be too much; "no sign that America is one, and by 2023 nothing left" is what the figures carry.** In 2023 and 2024 America lies below 88 of the 100 sets.

**Weak points of this answer.** The windows overlap and mirror each other (what is not made in one is made in the rest), so 24 places are far fewer independent ones. Line 2 is mine, and place 15 was not close. Had I asked only line 1 on 2021 and 2022, the round would have gone on to a look, and the second half would have rested on nothing.

**Checks.** Eight tests: hours follow New York's daylight saving, nothing later is known, the signal is free of whole gain and beta, a made-up walk gives no link and a group put in by hand is found. The signal of five days by a second way from the raw table: equal to 14 digits on all coins. No second agent.

**Coins with a reading a day** (least, middle, most): 2021 61, 109, 129; 2022 85, 135, 141; 2023 130, 166, 210; 2024 196, 225, 289. Without one, middle of the days: under 60 days old 8, 5, 12, 17; under 5 million dollars 0, 0, 4, 11. Hours without trade cost no coin in the middle of the days. Stable coins, baskets and share contracts are not in the tables.

**Closed years, a slip of mine.** To count coins I opened the daily panel of `coin_neutral` without a date filter; it runs to 24 December 2026. Printed were the numbers of coins above 5 and 10 million dollars a day in 2025 and 2026 (middle 272 and 171; 181 and 108). No price and no return of these years was printed or used. Everything after it runs on a panel cut from the tables that end with 2024. It stands in `trials.csv`.

**Not done, because the question broke:** plan, program of the look, chance to see half of the size, money a year and largest loss, skeptic. The week after is unread for this signal in all years.

## Ideas and decisions

One card, `cr_whose_hours`. **My odds after the count: 1 in 50** that it pays after cost (1 in 25 before, the head 1 in 12). Advice: reject the card, close the round.

## What the next round should do

Not the same with Asia's hours because their link was the highest (+0.088): that is chosen after the figure, it is +0.007 (t 0.7) in 2023 and 2024, and the bill of 7.8% a year stays. Nor four weeks instead of one. Reopen if a source shows that the split ranks coins or shares for somebody who holds round the clock, or with data that know the buyer's country.

## Feedback of the head

**Closed on 1 January 2027, forty minutes after it was opened: no groups, no look.**

- **Good:** the cheapest question first, as asked, and it broke the chain. The lead read the main paper where I had only its title in mind, and it says that the split tells when a share earns, hardly whether: my charter was wrong there. Lower odds than mine, with a reason.
- **The slip** (numbers of coins of 2025 and 2026 printed from a panel opened without a date filter) was named at once and harms nothing: no price, no return. From now on a panel that reaches beyond the open years is cut in the line that opens it.
- **Weak:** nothing that matters. The places among 24 overlapping windows are fewer than 24, and the page says so.
- **Where next:** not here, and not with Asia's hours.

