---
id: coin_america_forward
title: "Does American demand still rank coins? The rule of coin_premia, unchanged, on days that have not happened yet"
team: "research center, department crypto, round crypto-r01, on the head's order of 28 Dec 2026 (parent: coin_premia; amendment A13)"
published_evidence:
  - "Anastasopoulos and others 2024, Order flow and cryptocurrency returns (excerpt, scout): American order flow adds nothing once world order flow is known"
role: alpha
universe: "as coin_premia: the 60 most traded Binance perpetuals of each day with a dollar pair on Coinbase"
dataset: "Coinbase daily candles; Binance USD-margined perpetuals from the public archive"
dev_start: 2021-04-01
dev_end: 2026-12-24
locked_start: 2027-01-01
locked_end: 2030-12-31
replication: []
benchmark: "a rank correlation of zero; no net money, no net beta"
factors: []
headline: grid_average
grid: {}
costs: {bps: 5, borrow_bps: 0, financing_spread: 0.0}
cash: zero
sizing: "as coin_premia: 15% volatility a year by the book's own past, gross at most 3"
lag: 1
ppy: 365
max_tier: B
falsified_if:
  - "closed if the mean daily rank correlation of the unchanged score with the next five days is zero or below on 31 December 2027"
  - "closed if it does not pass one-sided 5% on 31 December 2030"
---
# coin_america_forward: only days to come can judge

**Status.** Written on 28 December 2026; whether and at which commit it is frozen stands in `frozen.csv`. Second version of `coin_premia` under amendment A13. **The one change:** a second form, the volume share alone, stands beside the unchanged rule, and the judge is the ranking of coins, not the money.

**Plainly.** Do coins still do better after Americans begin to pay up for them and to trade more of them? The past cannot say any more, because it has been looked at from every side. The rule is written down now and looked at twice, years apart.

## 1. What is known, with the parts named

Mean daily rank correlation of the score with the next five days, after market and volatility (`why_weaker.py`, printed on 28 December 2026 and on file in the notes of the round):

| | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | 2021-24 (t) | 2025-26 (t) | Book 2025-26: Sharpe, a year, largest loss |
|---|---|---|---|---|---|---|---|---|---|
| Unchanged | 0.070 | 0.024 | 0.050 | 0.022 | 0.021 | 0.003 | 0.039 (4.7) | 0.012 (1.1) | 1.07, 12.9%, -11% |
| Volume share alone | 0.060 | 0.027 | 0.049 | 0.027 | 0.009 | -0.000 | 0.039 (4.2) | 0.005 (0.4) | 0.41, 5.8%, -21% |
| Price gap alone | 0.048 | 0.009 | 0.021 | 0.005 | 0.021 | 0.008 | 0.019 (2.4) | 0.015 (1.4) | not computed |

**The volume share was picked after its years to 2024 had been seen, and it did worse than the unchanged rule on the only later years there are.** That is why only new days count, and why the unchanged rule is the primary form. The first draft of this idea had it the other way round, because the lead had overlooked the figures of 2025 and 2026.

## 2. Two forms, no third

1. **Unchanged:** `America` exactly as frozen in `coin_premia` (scores 3 and 4, `read.py`, function `regions`). 2. **Share alone:** score 4 in the same book. Universe, timing (decided 00:00, filled 01:00 UTC), neutrality, size and slow trading as there.

**Coins of a day:** those of that day's rule, from Binance volumes known then (60 largest by 30-day median, at least 10 million dollars a day, 60 daily bars, a spread estimate) that have a dollar pair on Coinbase, at least 20. Coinbase serves delisted pairs, so the candles are fetched once at each look, for every coin that was ever in that universe.
**Enough data for a verdict:** at least 20 coins with a score of the unchanged form on nine tenths of the days of the period. The program checks this first and prints no figure if it fails. Coins without candles are listed by name; a fifth of the universe never had a pair at Coinbase, so their number alone is no limit.

**Which perpetuals exist:** those that `crypto_archive.py` keeps by the settings file as it stands at the freeze. Its hand-kept list `um_coins_without_spot` is not added to for this plan: a perpetual first listed from December 2025 on without a spot pair on Binance stays out.

**How a look is made**, always from these programs at the frozen commit:
1. The look is entered in `locked_reads.csv`. `scripts/data/crypto_archive.py plan --refresh`, then `pull`, load the missing files; the number of files that could not be loaded is stated.
2. `scripts/research/neutral/crypto_raw.py` builds a new panel from 1 June 2026 to two days after the period (decision hour 0). The first months only warm up.
3. `forward_fetch.py` loads the candles from 1 June 2026 on into a new folder `ext/coinbase_<name>`.
4. **`forward_ic.py` alone** checks the data, then prints the ranking and the money of both books at 5, 10 and 25 bp with the largest loss (sum of daily returns, as in `coin_premia`). It refuses a day that is no look, comes too early, or is not entered. A day counts with at least 20 coins; the difference of the forms uses only coins that have both.

On 2021 to 2024 it gives 0.070, 0.024, 0.050, 0.021 and a Sharpe ratio of 1.69 for the unchanged form, the figures on record. If a program no longer runs because a source changed its form, only the reading of files may be mended, and the change is named.

**When data are missing.**

| Case | What happens |
|---|---|
| Not enough data for a verdict at the first look | no figure is printed, the look is dropped, the plan goes on to the last look |
| The same at the last look | the plan ends as "not decidable" |
| Binance's archive or Coinbase's candles end for good | the last look is taken on the days covered, with the same limit of 1.65, if they are at least 365; else "not decidable". No other exchange is put in their place |

## 3. Period and looks

First day: 1 January 2027, or the first full day after the freeze if that is later. **First look** on days to 31 December 2027, **last look** on days to 31 December 2030. Nothing in between.

**The money of the unchanged form is seen every day**, because the owner lets it run as a separate paper book. So: the rule cannot be changed by what is seen there; a change of that book is a new rule and touches nothing here; **the rank correlations stay unopened until each look**, by anybody; nobody ends, prolongs or replaces this plan because of the book; the paper book's result is quoted beside, never instead.

**Why four years.** One year shows a rank correlation of 0.037 at 80% power (error 0.0149), as in 2021. What is left, 0.012, would need ten years, 0.020 three and a half. **So one year can close the rule and hardly prove it**, four years show 0.019.

| True rank correlation | 0 | 0.005 | 0.012 | 0.020 | 0.039 |
|---|---|---|---|---|---|
| Closed at the first look, in 100 cases | 50 | 37 | 21 | 9 | 0 |
| Shown at the last look or before | 4 | 15 | 44 | 80 | 100 |

## 4. Measures and verdicts

**Primary:** mean daily rank correlation of the unchanged score with the coins' next five days, less beta times the mean coin, over volatility; one-sided, Newey-West, 10 lags. The last five days of a period have no score day.

- **First look** (all days to 31 December 2027). t of 3.29 or more: shown. Zero or below: closed. Else it goes on to 2030.
- **Last look** (all days from the first day on, the first year included). t of 1.65 or more: shown. Else closed.
- **The second form has no life of its own.** If the unchanged form is closed at the first look, the whole plan ends; the share alone is reported with its figures to that day and no verdict. If the unchanged form is shown at the first look, the plan goes on to 2030 for the comparison of section 5 only.
- **"Closed" means: the ranking is not shown,** also when the book has earned money. The page then says both.

**Why the ranking judges and not the money.** At the figures of 2025 and 2026 the money would be the sharper judge (74 against 49 of 100 cases in four years). But the money of those years came from shorts in a falling market while the score no longer ranked (lesson 33), it is watched daily, and it hangs on a few coins. The ranking asks whether the reason for the
book is still there.
- **Recommended to the head** only if shown, the book is above zero after 10 bp a side, and the largest loss at 10 bp is at most 25%. Whether it changes anything for the owner's paper book he decides.

**Beside it, no claim:** the share alone; both books in money and largest loss at 5, 10 and 25 bp; years; larger and smaller half of the coins; the price gap alone.

## 5. When does the second form count as better?

All of these, at a look, on the same days: (1) the difference of the two daily rank correlations, share alone less unchanged, passes one-sided 5% (t 3.29 at the first look, 1.65 at the last); (2) the difference of the two books in money is above zero after 5 and after 10 bp a side; (3) the largest loss of the share alone is at most 1.25 times that
of the unchanged form; (4) the unchanged form is not closed and the share alone passes the same limit as in section 4. A pass is a recommendation to the head, never a switch.

**It will hardly ever be decided, and this is said now.** The two books trade nearly the same coins (correlation 0.76); their difference has a deviation of 9.3% a year.

| Period | 1 year | 2 | 4 |
|---|---|---|---|
| Smallest difference seen in rank correlation (so far, share alone less unchanged: 0.002 to 2024, -0.007 after) | 0.029 | 0.021 | 0.015 |
| Smallest difference seen in money, a year (so far: -7 points in 2025-26) | 21 points | 15 | 11 |

A true lead of 5 points a year in money would need about 18 years. That is why money only has to be above zero in (2) and the ranking decides.

**What the seal is worth:** by quarter the book's money and the rank correlation moved together (0.84 to 2024), so whoever watches the book knows the primary roughly. That bends no fixed limit; it is the reason why nothing here is left to a decision.

Settings: `config/research/coin_america_forward.yaml`; rule: `config/research/coin_premia.yaml`; code: `scripts/research/coin_premia/`, ranking: `scripts/research/center/crypto/forward_ic.py`; power: `america_forward_power.py`. **Not tested:** fills, forced closing, failure of an exchange.
