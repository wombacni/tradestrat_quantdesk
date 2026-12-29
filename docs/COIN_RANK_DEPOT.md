# The depot "Coins ranked a week ahead"

Owner's decisions of 29 December 2026: the confirmed coin ranking ([plan](research/next-level/prereg/ml_coin_week_rank_v2.md), [result](research/next-level/results/ml_coin_week_rank_v2/RESULT.md)), rule unchanged, as a second extra depot beside [Coin demand from America](DESK_ACCOUNT.md).
**10,000 dollars of its own, simulated, in none of the other sums. No broker, no order, no key.** It starts on 29 December 2026, 00:00 UTC, with the positions the rule would hold at that hour. *Set back by a day on the owner's wish, in the evening of 29 December, before any purchase:* the rule, the models and the data to 28 December that choose the coins were fixed, so nothing was picked, but the prices of the first 17 hours were past when the day was set. The frozen plan of the looks still names 30 December as the first purchase; it judges days from 8 January 2027 on and not this depot. New models come every January by themselves. It is a rule to watch, not a proof.

| Part | Where |
|---|---|
| Settings, and the day it begins | `config/coin_rank.yaml`. The numbers of the rule are read from the plan's own settings |
| Code | `quantdesk/coin_rank/`: `pull` (raw files), `day` (tables of a day), `window` (inputs), `decide` (forecasts, fifths), `engine` (money), `book` (what is shown), `run` |
| The rule itself | imported from the frozen research code (`frozen.py`), nothing copied; sums in `config/coin_rank_frozen.json`: the run stops if one letter differs |
| Models | `coin_rank/models/<year>/states.npz` and `sum.txt` in the private repository; form: `scripts/research/center/models/week_rank_states/states.py` |
| Daily run | `deploy/private/coin-rank.yml`, installed in the private repository |
| First tables; proof | `scripts/coin_rank_seed.py`; `scripts/coin_rank_proof.py`; tests `tests/test_coin_rank.py` |

## A day

Binance publishes a day in pieces between about 02:00 and 11:40 UTC of the next. The run at 12:11 UTC (again 14:41 and 19:11 if something was late):

1. takes the raw files of the day: hourly and 5-minute bars of every coin against tether, spot and perpetual, and for perpetuals the positioning and the premium index; writes one day file, once and for good;
2. makes the six decisions the day allows (04:00, 08:00, ... 24:00 UTC): inputs, three forecasts, score, fifths. Each is kept as `decisions/<date>T<hour>.csv` with its forecasts, **before the week it speaks of is over, and is never made again**;
3. keeps the prices of the coins held, works the whole depot out anew from these files and writes `book.json`.

**A day waits until it is whole.** The job starts when Bitcoin's file is there; whether the day is taken is decided on all files: every coin that traded to the end of the day before must have its hourly bars, and every coin with those its other files. If one is missing, nothing of the day is written, and the next start tries again; after 60 hours the day is taken without it. On 29 December Bitcoin's file was there at 08:04 UTC and 45 to 73 other contracts were still missing after 09:00. Such a start costs three or four minutes and changes nothing.

So the book is a day behind, as America's. **A missed day is made up later with the same result.** The run stops and writes nothing if a position of an earlier day comes out differently.

*Measured, 25 to 27 December 2026:* 4,065 files, 22 to 23 MB a day and some 18 MB more since the premium index is taken by the minute; 190 s to fetch them at 25 requests a second at most, 10 s to cut them, 8 s for the six decisions. Day file 0.7 to 0.9 MB. Estimate for GitHub: 7 to 9 minutes for the run that takes the day and one for each other start, about 300 of the 2,000 free minutes a month (America: about 430).

## Which files a decision needs

| Needed | How far back | Where from |
|---|---|---|
| Hourly bars, volumes, half-spreads, positioning, funding of all coins | **165 days**: 90 for the size classes, then 60 for beta or 120 for the network's daily bars with their medians | day files |
| Market columns "in units of their own past year" | 365 days, five numbers every four hours | `market.csv` |
| Half-spread | median of 30 days | day files |
| Age of a coin, number of its piece, last price | from its first trade | carried on in every day file |

With 165 days all 61 inputs are equal to the last bit to those from 22 months (below).

## Where things lie, and what if something is lost

| What | Where | Size |
|---|---|---|
| Day files: prices of all coins | **assets of the releases `coin-rank-<year>` of the private repository.** Not in git, which would grow by 300 MB a year | 0.9 MB a day; a run fetches some 170 |
| `tables.csv`: sum of every day file; `market.csv`, `market_true.csv`; `decisions/`; `prices/` (coins held or ordered); `funding/<month>.npz`; `state.json`; `book.json` | `coin_rank/` in git there | about 0.1 MB a day of text, which git compresses |
| Models | `coin_rank/models/<year>/` in git there | 24 MB a year |

- **The releases hold prices of Binance and are never made public,** nor is that repository. Only `book.json` reaches the site, and only while it is private ([DESK_ACCOUNT.md](DESK_ACCOUNT.md)).
- **A day file is deleted, or only half uploaded:** its sum in `tables.csv` does not fit, and the run stops and names it. A file without a sum was left by a run that broke off before its commit: it is made again. *To make lost files again:* on the laptop `coin_rank_seed.py days` for days whose raw files are in the store, else remove their lines and all later ones from `tables.csv`: the run then takes them from the archive once more. Decisions already made stay as they are.
- **Everything is lost but the decisions:** all of it can be made again from the public archive; the book then comes out the same as far as the archive has not replaced files.
- **The archive replaces old files** now and then: 858 positioning files of four contracts from March to December 2025 were exchanged after the research had loaded them. A day that has its sum here is never loaded again, so a closed day does not change. **A look back at the end of 2027 on files loaded then can therefore differ from the depot;** what counts for the depot are its own day files. For the same reason lost files that are loaded again need not be the same.
- **Old day files:** nobody removes them by itself. After a year or so those older than 200 days may go by hand, never younger ones; a release holds at most 1,000 files.

## Models of a year

The file of January 2026 decides all hours to 31 December 2026, 20:00; the file of January 2027 from 1 January, 00:00. A program on the owner's laptop makes it in the first days of January and puts it into the private repository: `states.npz` first, `sum.txt` (its sha256) last.
**If the file is missing, or its sum, year or list of inputs is wrong, no decision from that hour on is made.** The book closes 31 December, stands there and says so (`awaits_models`; the reason in `state.json`); after 5 January the job turns red and GitHub sends a mail. It never goes on with old models. Once the file is there, everything is made up in order. Open parts are kept to their end; nothing is reset.

Forecasts are made with torch on the processor, in the job alone (`torch==2.16.0`, not among the packages of the site). No copy of the network in other code: with torch the frozen code itself runs.

The models of 2026 are those of the test: fitted again on 29 December 2026 they gave all 95,262 forecasts of that year to the last bit.

## What differs from the test

1. **The first purchase is made in one go.** The rule would have filled up over seven days. Here the 42 decisions from 22 December, 04:00, to 29 December, 00:00, are worked out as if it had run, and at 01:00 UTC on 29 December the net position of all of them is bought. *Units:* each part gets E/84 a side in equal dollars **at the price of that hour**, not the units of its own earlier fill. Each part leaves at its own end, the oldest four hours later. A coin whose stake would have been used up before is not bought; one without a trade in that hour is left out and named in `state.json`. Nothing earned or lost before the start is counted or worked out.
   Rehearsed for 9 November 2026 it cost 6.4 bp of the money.
2. **Funding of the running month** is an estimate until the month's file is out (on the first of the next month, about 08:30 UTC). The exchange's formula is applied to its premium index, minute by minute; on 1,878 payments of November 2026 the mean error was 0.04 bp. What it cannot know is a change of the hours between two payments within the month.
   In the book the estimate is corrected later and the size of the correction shown. In the inputs a decision once made is not made again. **With the models of 2026, on 126 decisions of November, 112 of 1,924 places in the fifths come out differently, one in 17;** the days of a book that starts empty then differ by 2.7 bp on average and 5.4 at most (20 days, same prices). That is a difference from the test, not a fault: the funding of a payment to come was not known there either, but that of past ones was exact.
   *A day that is decided late* sees what it would have seen in time: `funding/from.csv` notes when a month's file came out and from which day on decisions use it.
3. **A coin that stops trading** is closed at its last price once it has been silent for five days, or in the hour in which its symbol goes on as another coin. The test closed it in the first hour, because its tables knew that no trade would follow. Over the 699 days of the read this moves single days by at most 0.005%.
4. **Holes are not filled.** When 20 or more contracts are silent at once, though their coins trade on spot, the test filled the hour from spot if they traded again later. On the day nobody knows that: positions keep their last price, nothing is entered, and `state.json` names the hour (`silent_hours`). There was none in 2025 and 2026.
5. **The list of coins is drawn up day by day.** A perpetual first traded since December 2025 counts from the day its coin has a spot pair, or if `config/crypto_archive.yaml` names it; new spot names ending in B are left out as tokenised shares; copies of ended contracts (`...SETTLED`) are not looked at. Every coin gets its half-spread, not only those that grow large one day. In November 2026 none of this changed a decision.
   Of some 240 perpetuals without a spot pair, most of them shares, the tables begin on 25 December 2026; if one gets a pair, its older history is missing from its first decisions.
6. **Equal scores** go in a random order drawn from the hour of the decision. The read drew one order for all its decisions at once. In November this changed no place.
7. **A standstill of the exchange** that begins in the last five minutes of a day is only seen the next day.
8. **Free money below zero** in more than five cases, or by more than 1% of the money, is noted in `state.json` (`free_money_below_zero`), as step 8 of the plan wants it said.
9. **Orders below the exchange's smallest** (5 dollars, ETH 20, BTC 50; a third party's table) are filled and counted (`below_minimum`), as in the test. In the rehearsal of 9 to 30 November, at 10,000 dollars: 137 orders a day, the middle one 12 dollars, **39% of them below the smallest, 12% of the money**; about 12 a day below one dollar, which the page adds up (`small`). Amounts are kept unrounded; only what is shown is rounded to a cent.

10. **It takes 25 coins, not 20.** The plans say "nothing with fewer than 20 coins"; the frozen function also asks for five in each fifth (`least_group` in `config/research/crypto_base.yaml`), which takes 25. The read ran on the same function, so test and depot agree. In late December 2026 there were 31 to 35 coins; below 25 a part stays empty for its seven days and the depot empties within a week.

*As in the test:* a token swap or a new unit of a price after a pause starts a new coin; without a pause it is a move and is booked.

## The proof (29 December 2026)

Days of November 2026, which the read had opened, cut one by one from the raw files by the depot's own code. Compared is whether two ways agree; nothing here says how the rule did.

| | Result |
|---|---|
| Engine on the picks of the read, 699 days | daily returns within 1.5e-15; the same 15 lost stakes in the same hours |
| 61 inputs, 180 decisions, 7,266 rows | all equal to the last bit; no coin on one side only |
| Fifths, with the stored forecasts of the read | 0 of 2,928 places differ |
| Book of 1 to 30 November from the depot's own prices | daily returns within 1.1e-15; the same 35 positions at the end |
| First purchase on 9 November | 784 parts of positions in both, 44 net positions, within 5e-17 of the money |
| The kept models of 2026 through the inputs and bars of the read and through the depot's, 1,500 rows | equal to the last bit on the processor |
| The depot's forecasts against those stored by the read (made on the graphics chip), 1,675 rows of 23 to 30 November | ridge and trees equal; network within 1.5e-7; 0 of 688 places differ |

**Day by day, as the job runs:** 1 to 30 November 2026 with estimated funding, one run a day, then the month's true funding: no run failed, no closed day changed before the true funding came. The same month made up in one go: 222 decisions, none different, and the same `book.json`. 8 s a day on the laptop.

**A second person** with own code (`scripts/research/center/models/check_depot/`): 7,266 places, none differs; daily returns within 6e-7 of the read; no look ahead, by spoiling values after an hour; first purchase of a coin with 13 parts by hand.

`python scripts/coin_rank_proof.py research|engine|inputs|picks|purchase|forecasts|estimate`.

## Install it

The code runs from `main`. Once, on the laptop; `D` is `data/store/nl_results/center/coin_rank_depot`, `P` the clone of the private repository:

1. `cp -R $D/private/coin_rank/ $P/coin_rank/` (sums of the day files, market columns of the past year, funding of November, the start; `book.json` stays as it is until the first run).
2. The models: `$P/coin_rank/models/2026/states.npz`, then `sum.txt` with its sha256.
3. `cp deploy/private/coin-rank.yml $P/.github/workflows/`; commit and push.
4. The day files (175 files, 6 July to 27 December 2026, 128 MB), from the folder `$D/tables`:
   `gh release create coin-rank-2026 -R wombacni/quantdesk-private --title coin-rank-2026 --notes "Day files of the coin ranking. Prices of Binance: never public." $(tail -n +2 $P/coin_rank/tables.csv | cut -d, -f1 | sed 's/$/.npz/')`
5. Start "Coin ranking" by hand. The first run takes the days that are missing, makes the decisions from 22 December on (some minutes) and ends with `depot: waiting` until the table of 28 December is there; from then on the page shows what is bought.
