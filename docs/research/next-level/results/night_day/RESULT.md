# night_day: the winners' gains do fall in the night, but holding only the night is not better (Tier C)

**Momentum winners in the Nasdaq-100 earned their gross gain overnight in all three periods. After two trades a day, holding them only at night earned less than simply holding them all day. Advice: hold them all day.**

Rule: each month the best 5, 10 and 20 members by 12-1 momentum (headline: average of the three). Night form: buy at the closing auction, sell at the next opening auction, every day. Session form: the reverse part of the day. Cost 2 bp a side (an assumption, no quotes), about 10% a year. Development 2018-06 to 2022 chose the night; that choice was committed before the later data were read.

## What was expected

Published work (Lou, Polk, Skouras 2019) finds momentum earned overnight. The pre-registration gave 0.75 that development picks the night, 0.10 that it later beats holding all day.

## Results

Return over T-bills a year, % / Sharpe / largest loss %, after cost.

| Book | Development 2018-22 | Locked 2023 to Dec 2026 | Replication 2008-18 (daily opens, survivors) |
|---|---|---|---|
| **Night only** | 9.9/0.49/-35 | 15.0/0.52/-30 | 9.3/0.68/-36 |
| Session only | -12.2/-0.45/-53 | -8.9/-0.29/-51 | -6.6/-0.31/-66 |
| Same names all day | 17.4/0.50/-42 | 26.1/0.63/-53 | 22.4/0.88/-50 |
| All members, night (gross) | 7.6/0.47/-31 | 5.8/0.52/-14 | 6.8/0.58/-32 |
| QQQ all day | 12.8/0.48/-35 | 20.6/0.97/-23 | not computed |

**Night minus all day, points a year (95% interval).** Development -7.5 (-25.6 to 11.2). Locked -11.2 (-36.5 to 13.8). Replication -13.1 (-21.3 to -4.3): there the night is clearly worse.

**Winners minus all members, night part minus session part, gross.** Development +18.9 (4.4 to 33.0), locked +24.4 (5.2 to 44.7), replication +19.1 (12.2 to 26.2). The mechanism shows up clearly.

**Sort on momentum, five groups.** Top minus bottom group, locked: +25 points a year at night, -18 in the session.

## Costs

| Cost a side | Night, development | Night, locked |
|---|---|---|
| 0.5 bp | 17.4 | 22.5 |
| 2 bp (base) | 9.9 | 15.0 |
| 4 bp | -0.2 | 4.9 |
| 5 bp | -5.2 | -0.2 |

The night form trades about 500 times its capital a year (holding all day: 7). Its excess return is zero at about 4 bp a side (development) and 5 bp (locked). To match holding all day it would need under 0.5 bp in development, and it lagged even at zero cost in the locked and replication periods.

## Verdict

**Falsifiers (locked period), none fired:** night minus all day wholly below zero: no (interval crosses zero). Winners' spread in the night wholly below that in the session: no, it is wholly above. Night mean return wholly below zero: no (-6.3 to 36.6).

The pre-registration counts the claim as supported only if night minus all day lies above zero. It does not. **Not shown.**

**Tier C** (cap was B). Passed 1, 5 (locked Sharpe 0.52 against 0.49) and 8. Failed 2 (Sharpe 0.49, interval -0.50 to 1.68; -0.01 at double cost), 3 (alpha t 0.55 against QQQ, 2.0 needed), 4 (deflated Sharpe 0.24 on 17 trials), 7 (one year is 120% of the total excess growth; negative without the best 10 days). Not shown: 6 (the replication set cannot count, survivors only) and 9. Confirmatory p 0.29.

## What the test does not show

- **Not blind.** The desk had read momentum on these names to 2026; only the split into night and session was new.
- No bid-ask quotes; the effect of our own orders on the auctions is ignored.
- About four locked years: a gap below about 25 points a year against holding all day cannot be seen.
- The 2008-2018 set uses Yahoo's daily open in place of the auction price, and survivors only, which flatters all levels.
- A smaller fall at night does not make it safer: fewer hours at risk, less return.

**One second version, only if asked** (named in the pre-registration): rank on last month's overnight return, the paper's stronger sort. It keeps the cost, and these periods are now seen.

## Checks by the reader

Own loop from the auction prices: night, session and all-day development series reproduce the files to rounding (daily difference below 0.01 basis points). Both reads ran once, without a change to code or parameters. Files: `result.json`, `result_locked.json`, `replication_ndx_daily_opens_2008_2018.json`, `result_tier.json`, `PICK.json`.
