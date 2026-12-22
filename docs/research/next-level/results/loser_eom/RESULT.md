# loser_eom: Tier C, falsified. The pattern looks real, the trade does not pay

**Past losers do fall behind the market in the six sessions before month-end selling stops, also in 15 other countries and in the US before 1980. In S&P 500 stocks the gap is too small to pay for the trading: the
strategy earned less than T-bills in 2005 to 2018 and again in 2019 to 2026.** The pre-registration required a positive development result at double cost (falsifier 2). It is negative.

Short past losers, long SPY, only in the window. Average of all eight cells, net, decided on the close before the order, 95% intervals.

| | Development 2005 to 2018 | Locked 2019 to 11 Dec 2026 |
|---|---|---|
| Excess Sharpe | **-0.05** (-0.52 to 0.49) | **-0.11** (-0.82 to 0.65) |
| At double cost | -0.22 | -0.28 |
| Excess return a year | -0.5% | -1.1% |
| Volatility | 9.6% | 9.9% |
| Alpha against SPY a year (t, needed 3.0) | +0.4% (0.2) | -0.3% (-0.1) |

## What decided it

| Falsifier | Found | Met |
|---|---|---|
| 1. JKP winners minus losers higher in the window, t of 1.5 | t 2.72, 2000 to 2025, 15 countries | no |
| 2. Development positive at double cost | -2.1% a year | **yes** |
| 3. Losers minus SPY lower in the window than on other days | -6.0 bp a day (t -1.4) and, one session later, -2.0 bp (t -0.6) | no, but not significant either |

## Why a real pattern earns nothing here

| % a year | Development | Locked |
|---|---|---|
| Prices: SPY up, losers down | +1.7 | +1.6 |
| Trading, 48 times the account a year | -1.7 | -1.7 |
| Borrowing the shorts | -0.1 | -0.1 |
| T-bill interest given up while invested | -0.4 | -0.8 |
| **Excess return** | **-0.5** | **-1.1** |

- One round trip a month costs 14 bp. The window brought about as much, before anything else is paid.
- The price result is almost the same in both periods. It did not disappear, it was never large enough.
- After the change to T+1 settlement in May 2024 (31 windows) it looks like before: 13 bp a window before costs. Too few to say more.
- The countries test uses published factors without costs: 3.3 bp per window day, about 20 bp a month for a book with two stock legs. A trader there would face the same arithmetic.

## Replication (published portfolios, gross; positive supports the idea)

| Set | Daily Newey-West t | Monthly check, t |
|---|---|---|
| Canada and 14 emerging markets, 2000 to 2025 | **2.72** | 2.14 |
| US, July 1963 to 1979 | **2.47** | 2.49 |
| The same countries with the wider stock count, information only (C13) | 2.44 | 2.05 |

This is the interesting part: two sets that nobody in this project had used support the timing. The first lies largely outside the paper, which covers developed markets; the authors had looked at the US years before 1980. It is evidence for the pattern, not for a way to earn it.

## The nine criteria (bench)

Tier C under both verdicts of amendment A4 and in both volume versions.

| | Criterion | Result |
|---|---|---|
| 1 | Reason and older evidence | yes, one draft paper and one on month-end cash |
| 2 | Net interval above zero | no |
| 3 | Adds something | no: alpha t 0.2 (needed 3.0) |
| 4 | Trial count | no: deflated Sharpe 0.16 on 34 own trials; PBO 0.42 (reported only) |
| 5 | Locked period | no |
| 6 | Replication | formally no: the bench asks for the sign of the development result, which is negative. On their own both sets pass |
| 7 | Plateau, concentration | no: 3 of 8 cells positive |
| 8 | Tradable | no: possible with whole shares, but the result is negative (-0.08 against -0.05) |
| 9 | Re-implementation | yes: correlation 0.9997, Sharpe gap 0.009. The adjusted-volume version is identical |

- **By window:** in development all four cells of the first window have a positive alpha and all four of the later window a negative one. In the locked period the first window is ahead again, with alpha t between 0.1 and 0.4. That is no
  edge, and the window may not be picked now.
- **Confirmatory p-value (A9):** 0.45.
- **Smallest detectable Sharpe:** about 0.75 in development and 1.1 in the locked period.
- **Daily correlation, development and locked:** SPY -0.22 and -0.11, paper books between -0.14 and 0.08.

## Limits and data

- The volume filter had the same look-ahead as in `mom_div` and uses the same correction (C11). The first frozen version gives -0.05 and -0.11 too. Without the corrections of broken spin-off days nothing changes.
- **Borrowing is too cheap in the test.** 50 bp a year is assumed for every stock. In the crisis the book was short names such as FNMA at 0.48 USD, AIG and Citigroup, which were expensive or impossible to borrow.
- **Concentration.** The dollar-volume weights stand in for market values. In March 2013 Apple was 55% of one short book.
- **Failed companies are missing** from the prices, which makes a short look worse than it was. No short was ever delisted in the data, so the delisting assumption (0% or -30%) had no effect.
- The rule moves the window only for the 2024 settlement change. The change of September 2017 would, by the same reasoning, have moved it as well. The text is silent on it and nothing was tried.
- The development years lie inside the paper's own sample (1980 to 2025) and are no independent evidence.
- In the re-implementation, falsifier 3 is sensitive to how the basket is held before the entry; the ruled definition (C5.11) was used in the verdict.
- The read log names the commit of the pre-registration (`67f45ec`). The code that ran is `624fb9f`. The commit that saved the read log mentions only `mom_div`, but holds both reads.

No bug was found in the rule itself.

## Judgement

Not a trade for this account. The only use left would be free of extra trading: whoever sells weak stocks anyway could do it before the window and not in it. That was not tested here and would need its own pre-registration.

Files: `result.json`; daily paths and weights in `data/store/nl_results/loser_eom/` (not in git). Code: `scripts/nl/tests_loser_eom`, `scripts/nl/reimpl_loser_eom`, `scripts/nl/finish_t3`.
