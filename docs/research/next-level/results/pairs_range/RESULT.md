# pairs_range: tied pairs, in ranges and outside them. No test passes, the line is closed

25 December 2026. Plan: `docs/research/next-level/prereg/pairs_range.md`, frozen before the run. Numbers: `result.json`
in this folder. Development years 2017 to 2021 only. Nothing after 31 December 2021 was read.

## Answer

**Pairs of companies with an economic tie lose money. No one of the ten tests passes, both routes to a read of the
locked years are closed, and the line of pairs is closed for these data.** (A pair is two stocks: one is bought, the
other is sold short, in the hope that the gap between them closes. The locked years, 2022 to 2026, are kept unread for
one final check.)

The headline book, pairs from the same narrow industry, has an excess Sharpe ratio of **-1.56** (95% interval -2.45 to
-0.64). The excess Sharpe ratio is the return above T-bills (short US government paper) per unit of swing. Before
trading costs it is -0.24 (-1.10 to 0.61). So there is nothing to harvest even before costs. Costs of 4.1% a year and
borrow (the fee for selling short) of 0.4% a year, on a book that swings about 3% a year, do the rest.

**The owner's claim, that pairs work in ranges, is not established.** (A range is a phase in which the market does not
move far.) Trades opened in a quiet market lost less than the others, which is the direction he expected. It is within
chance, the quiet book still loses, and it does not hold under every definition.

This is the fifth failure of pairs on this desk.

## Terms

- **Net** is after trading costs and borrow. **Before costs** is before trading costs, with borrow still paid.
  **Double costs** takes twice the trading cost.
- **95% interval:** the range that would hold the true value in most repetitions. If it includes zero, the sign is not
  settled.
- **p:** one-sided; how often chance alone would give a result at least this much in favour of the claim. The pass mark
  allows for ten tests at once (Benjamini-Hochberg at 10%, a rule that limits false finds).
- **t:** an estimate divided by its own uncertainty; about 2 or more counts as clear.
- **Alpha:** the part of the return that simple other books (here: reversal and the market) do not explain.
- **Reversal:** buying recent losers and selling recent winners.

## The ten tests

| Test | What it asks | Estimate | 95% interval or t | p | Passes |
|---|---|---|---|---|---|
| T1 | Do industry pairs earn more than T-bills after costs? | Sharpe -1.56 | -2.45 to -0.64 (alpha t -3.9) | 1.00 | no |
| T2 | Do trades opened in a quiet market earn more than all trades? | +0.12 points a trade | -0.16 to +0.39 | 0.16 | no |
| T3 | The same for a trendless market | -0.11 points a trade | -0.41 to +0.12 | 0.83 | no |
| T4 | The same when the pair's industry is in a range | -0.06 points a trade | -0.29 to +0.15 | 0.69 | no |
| T5 | Do industry pairs beat pairs without a tie? | Sharpe +0.27 | -0.71 to +1.27 | 0.30 | no |
| T6 | Is anything left beside plain reversal and the market? | alpha -4.3% a year | t -3.3 | 1.00 | no |
| T7 | Is deciding at 15:30 better than at the close before? | +0.63 points of return a year | -0.26 to +1.59 | 0.10 | no |
| T8 | Do share classes of one company earn more than T-bills? | Sharpe 0.04 | -0.72 to 0.75 | 0.43 | no |
| T9 | Does a cheap stock against its peers earn more than T-bills? | Sharpe -0.62 | -1.29 to 0.08 | 0.96 | no |
| T10 | Is forming pairs monthly better than yearly? | Sharpe -1.19 | -2.13 to -0.12 | 0.98 | no |

"Points" are percentage points. A trade's result is measured per dollar in the trade.

## The books

A book is the whole account run under one version of the rule. All are averages of six settings (window of 126 or 252
sessions, entry at 1.5, 2.0 or 2.5 deviations). Excess Sharpe ratios.

| Book | Net [95% interval] | Before costs | Double costs | Trades |
|---|---|---|---|---|
| **Industry pairs (headline)** | **-1.56** [-2.45, -0.64] | -0.24 | -2.88 | 12,988 |
| Pairs without a tie (control) | -1.83 [-2.85, -0.64] | -0.44 | -3.21 | 15,024 |
| Share classes | 0.04 [-0.72, 0.75] | 0.74 | -0.64 | 373 |
| Stock against its peers | -0.62 [-1.29, 0.08] | 0.08 | -1.31 | 8,051 |
| Formed quarterly | -1.23 [-2.15, -0.27] | -0.03 | -2.44 | 10,575 |
| Formed yearly | -0.37 [-1.27, 0.38] | 0.78 | -1.53 | 7,315 |
| Only in quiet markets | -0.89 [-1.69, -0.06] | -0.25 | -1.51 | 3,130 |
| Only outside quiet markets | -1.72 [-2.82, -0.66] | -0.48 | -2.95 | 11,357 |
| Quiet market and quiet industry | -0.57 [-1.43, 0.30] | -0.08 | -1.06 | 1,409 |
| Quiet, raw definition | -1.44 [-2.32, -0.62] | -0.48 | -2.37 | 5,774 |
| Measured spreads as costs | -0.93 [-1.78, -0.02] | -0.24 | -1.61 | 12,988 |
| No stop on divergence | -0.64 [-1.73, 0.32] | -0.01 | -1.27 | 8,742 |
| Delisting table `flat_30` | -1.42 [-2.35, -0.50] | -0.13 | -2.70 | 12,988 |
| Delisting table `strict_v1` | -1.55 [-2.44, -0.66] | -0.23 | -2.85 | 12,988 |

The headline book returned 4.9% a year less than T-bills. None of its six settings was positive. Its link to the market
is near zero (beta 0.03). By year, the daily returns above T-bills add up to -8.2% (2017), -8.1% (2018), -7.0% (2019),
-0.6% (2020) and -0.4% (2021).

## The owner's claim: ranges

- **Per trade (T2).** Trades opened in a quiet market lost 0.07% on average, the others 0.22%. The difference to the
  others is 0.15 points. The test compares with all trades, and that difference is 0.12 points (p 0.16).
- **As books.** Only in quiet markets -0.89, only outside them -1.72. The difference of the two Sharpe ratios is +0.83
  (-0.29 to 1.91, p 0.067). The quiet book still loses, before costs too (-0.25).
- **Read the book comparison with care.** The quiet book is in the market much less (0.36 times the account against
  1.31). The plan notes that this alone moves a Sharpe ratio. The quiet book's own trades lost 0.31% each, more than
  those of the headline book (0.21%). Its list of open pairs differs: with fewer trades, other pairs get the places.
- **Definition.** A range counts when the raw condition held on 15 of the last 21 sessions. Read on the single day
  (the raw definition), the sign turns: quiet trades were 0.09 points worse than all trades.
- **Few cases.** There are only ten quiet phases in the five years, and none in 2020.
- **Trendless markets (T3) and industry ranges (T4):** nothing; both point the wrong way.

## Beside reversal and the market (T6)

Before costs the alpha is -1.0% a year (t -0.8), after costs -4.3% (t -3.3). The book moves with the reversal over 21
sessions (beta 0.11). Nothing of its own is left.

## The other questions

**Share classes (T8).** Two classes of one company, with 3 to 4 pairs watched at a time. Before costs and borrow the
Sharpe ratio is 0.81 (0.04 to 1.56); after costs it is 0.04. The gap closes as expected, but what it pays is about what
it costs to trade it. At double costs it is -0.64.

**One cheap stock against its peers (T9).** -0.62 net, 0.08 before costs.

**Deciding at 15:30 (T7).** The same rule on stocks with minute data earns 0.63 points a year more when it decides at
15:30 on the fill day. This is not established (p 0.10). Cut apart, the gross result of a trade is positive in the
sessions (+0.10%) and negative over the nights (-0.04%). The difference is not established either (-0.14 points, -0.31
to 0.01).

**How often to form pairs (T10).** This answers the owner's question on re-estimation, for this rule. Forming monthly
is **worse** than yearly: the difference is -1.19, and its whole interval is below zero. Yearly formation gives -0.37
net and +0.78 before costs (p 0.04). That figure is one of several described versions, not a test, and it still loses
after costs. Frequent re-estimation costs more turnover (12,988 trades against 7,315), but that is not all: monthly is
also worse before costs (-0.24 against +0.78).

**The stop.** The rule closes a trade when the gap widens two deviations past the entry. It hurts, as in the parent
test `pairs_vecm`: without it -0.64 net against -1.56. The stop is part of the rule; the version without it gives no
verdict.

**How trades ended (headline).** 33% went back to the mean and earned 4.0% each. 49% hit the stop and lost 3.3% each.
17% ran out of time (+0.3%). Under 1% ended because a stock stopped trading.

**Companies that disappeared.** 365 of the 2,205 stocks ended. Of 100 watched industry pairs, 2.0 to 2.7 lose a leg
within 126 sessions. The table of delisting payments (what a holder gets when a stock stops trading) hardly moves the
result: `flat_30` -1.42, `strict_v1` -1.55, against -1.56.

**Costs.** With the measured bid-ask spreads (the gap between buying and selling price) instead of the protocol's
costs, the headline is -0.93 net. It still loses.

## What happened before the run

The first `--stage run` stopped in the bench guard while loading: company number 200406 (JNJ) was taken for a date. No
outcome had been read and nothing was registered. Code and company tables are now passed as floats and converted back
to the same integers. Rule, parameters, tests and plan are unchanged; the noise check was repeated with identical
results.

## Limits

- **Power.** Five years detect a true Sharpe ratio of about 1.25. A small edge would be missed. The headline is not
  "no edge shown" but a clear loss after costs.
- **Noise check.** On made-up prices with no edge, 15.0% of the panels had a passing test, exactly on the limit. This
  matters little, since nothing passed.
- **T9 and T10** passed in none of the planted made-up panels, because those could not show them. A failure to pass says
  little. It does not speak for monthly formation: T10's interval lies below zero.
- **One period.** Five years with one crisis and ten quiet phases.
- **Not blind.** About a third of the stocks are S&P 500 members, whose years earlier pairs tests had read.
- **Assumptions.** Trading costs and borrow are assumed, not recorded. Whether a share could be borrowed on the day is
  not known. Whole shares were not simulated.
- **Deflated Sharpe ratio** (a Sharpe ratio corrected for the number of tries) on 22 trials: 0.00.

## What follows

By the plan: **the line of pairs is closed for these data, and the locked years stay unopened.** Route A (the headline
book positive, with something beside reversal) and route B (the quiet book positive, with T2 passed) are both closed.

What this adds to the four earlier failures: ties from the companies' business rather than from prices, range states,
the companies that disappeared and a decision on minute prices were all tried. None changed the answer. The headline's
result before costs is about zero or below, so no cost saving rescues it. The better figure for yearly formation was
seen after the run among described versions and may not be built on; a new test would need the owner's order, its own
plan and data not read here.

96 register rows (6 development, 90 robustness and test rows). Code: `scripts/nl/tests_pairs_range/`,
`config/research/pairs_range.yaml`.
