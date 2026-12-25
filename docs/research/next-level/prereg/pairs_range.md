---
id: pairs_range
title: "Pairs trading, second version: only pairs with an economic tie, in ranges and outside them, on large, mid and small US stocks with the companies that disappeared"
team: "lead (rulings by the lead, design and code by a test agent), on the owner's order of 25 Dec 2026; parent pairs_vecm (amendment A13)"
published_evidence:
  - "No paper was opened for this plan. All entries are from memory and were not verified here, except where the parent read them"
  - "Gatev, Goetzmann, Rouwenhorst 2006, Pairs trading, RFS 19 (source of the parent; from memory): FOR. Pairs of close price paths earned before 2003, with a decline at the end of the sample"
  - "Do, Faff 2010 and 2012 (from memory): AGAINST. Profits fell from the 1990s on, more pairs fail to converge, and costs take most of what is left; pairs inside narrow industries do better than others"
  - "Engelberg, Gao, Jagannathan 2009, An anatomy of pairs trading (from memory): FOR a short horizon. Profits come in the first days after a divergence and are smaller after news about one of the two companies"
  - "Chen, Chen, Chen, Li 2019, Empirical investigation of an equity pairs trading strategy, Management Science (from memory): AGAINST something of its own. A large part of the profit is short-term reversal within pairs"
  - "Nagel 2012, Evaporating liquidity, RFS (from memory): AGAINST the owner's claim. Short-term reversal earns most when volatility is high, not in quiet markets"
role: alpha
universe: "members of the Russell 1000, S&P MidCap 400 and SmallCap 600 lists public on the day (holdings of IWB, IJH, IJR), last price at least 5 USD and median dollar volume of 63 sessions at least 5 million USD on data to the day before; the leg sold short: 10 USD and 20 million USD; pairs only by an economic tie fixed in advance"
dataset: "ext/us_panel [us_panel@0d9b2563, built from alpaca_daily@57e2efb8 and daily@705ab3f5]; hedge funds and the long market series ext/etf_daily [etf_daily@64f37c8a]; industry codes and company numbers from ext/us_smid_universe; 1-minute bars ext/alpaca_minutes for test T7 only [alpaca_minutes@9d5da84d]"
dev_start: 2017-01-03
dev_end: 2021-12-31
locked_start: 2022-01-03
locked_end: 2026-12-11
replication: []
benchmark: SPY
factors: []
headline: grid_average
grid: {window: [126, 252], entry: [1.5, 2.0, 2.5]}
costs: {bps: 15, borrow_bps: 50, financing_spread: 0.025}
cash: tbill
sizing: "legs equal in dollars; every pair the same expected risk (0.8% of the account a year on its formation window), at most 5% of the account gross; at most 40 open pairs, 2 per stock, 6 per narrow industry"
max_tier: B
conditions: [beats_plain_reversal]
falsified_if:
  - "there is a return: falsified if the grid average of the industry pairs has no 95% interval of its net excess Sharpe ratio above zero in development"
  - "the range filter adds nothing (the owner's claim): his claim is falsified if none of T2, T3, T4 passes"
  - "pairs with an economic tie do no better than the parent's statistical pairs: the tie is falsified if T5 does not pass"
  - "what is left is plain reversal: falsified as something of its own if T6 does not pass or its t is below 2"
  - "costs and borrow take all of it: so read if the interval lies above zero before costs and borrow but not after them"
  - "the new timing helps: falsified if T7 does not pass"
  - "forming the pairs more often helps: falsified if T10 does not pass"
  - "share classes, or one stock against its peers, earn something: falsified for each if T8, T9 does not pass"
---
# pairs_range: tied pairs, in ranges and outside them

**Status.** Second version of a failed line, tier B at most (A13). Written before any result of these pairs was computed.

**Plainly.** The desk has failed with pairs four times. The parent's own verdict was "do not trade it and do not refine it", with one
exception: the tie must come from outside the price history. This plan uses that exception, tests the owner's claim that pairs work above all in
ranges, and closes the line for these data if it fails again.

**Prior.** T1 passes: 0.05. At least one range test passes: 0.10. The tie beats statistical pairs: 0.15. Something is left beside reversal: 0.10. 15:30
beats the day before: 0.20. All that a locked read needs: 0.03. Reasons: four failures; the published decline of pairs profits since the 2000s
(from memory); reversal is said to pay in turmoil, which is the opposite of the owner's claim (from memory).

## 1. The four failures and the answer to each

| Attempt | What it found | What it teaches | Answer here |
|---|---|---|---|
| `pairs_classic`, hand-picked pairs | Sharpe -0.04, 5 round trips in 20 years | a gate made of several statistical conditions almost never opens | one entry condition on the spread; 100 pairs watched, up to 40 open; the number of trades is shown |
| `pairs_distance`, closest price paths | -0.89 net; lost before costs too | the closest paths have the smallest gaps: nothing to earn, costs to pay | ranking by the pull back to the mean, not by closeness; a pair is watched only if half its smallest entry gap is worth three round trips |
| `pairs_coint`, a statistics test | 0.03 at lag 1, 0.08 with a fill that cannot be traded (0.35 as first published) | the published figure did not survive a fill that can be traded; 94% of exits were time stops: most spreads did not come back in time | lag 1 is the headline; a decision on the 15:30 price is tested as the only faster form (T7); share and time of convergence are read |
| `pairs_vecm`, cointegration with error correction | 0.30, then -0.66 in 2017 to 2026 and -0.48 on funds | unrelated made-up prices pass the test as often as real ones; ties do not last | the tie is economic and fixed in advance, the statistic only ranks inside it; the parent's kind of pair runs beside as control (T5) |

Two more lessons of the parent: failed companies were missing (here they are in the data, section 5), and one crisis year made the result (year
table and the ten best days are read).

*What is new, and only this:* who may be a pair, when it may be opened, the data, and the fill time. The rule stays close to the parent's: log
spread, hedge ratio from a past window, entry at k deviations, exit at the mean.

**Not blind.** The three earlier stock tests read S&P 500 members up to 2026, the parent as its locked read of 2017 to 2026. Of the stocks usable
here about 32% are S&P 500 members (sampled at ten month ends); both legs are in 15 to 20% of the industry candidates and in 21 to 33%
of the watched pairs. For those neither development nor the locked years are blind. Pairs with a mid or small cap, the dead names, the range
states and the 15:30 fill were never read. So the locked read would be a check, not proof, and would be shown with and without the pairs of
two S&P 500 members.

## 2. Who may be a pair

At the close of the last session of a month f, among stocks that are listed, above the floors, with a close in every session of the window, and
not pinned (ten closes within 1% mean a pending deal).

| Family | Tie | Candidates a month, mean (window 252; 126) | Watched |
|---|---|---|---|
| **industry** (headline) | same four-digit SIC code from a filing dated before the day; larger dollar volume at most 3 times the smaller; two companies | 3,404; 3,477 (least 2,966) | 100 |
| **classes** | two share classes of one company, 17 pairs listed by name in the config | 9.9; 10.3 | 3.9; 3.2 |
| **peers** | a stock against the equal weight of at least 5 others of its industry | 669; 677 | 100 |
| **statistical** (control) | same sector, SIC codes that differ in the first three digits, similar size: no tie but the statistic | 31,190; 31,727 | 100 |

These are counts from `--stage coverage`; no result was computed.

- *Narrow industry.* Codes that hold no industry are left out: 6798 (all property trusts, malls next to data centres), 6770, 6799, 7389, 3990,
  9995, and codes ending in 00, which name a whole major group.
- *Similar size* is measured by median dollar volume of 63 sessions. The panel holds no share counts.
- *Classes.* The company number cannot be used: it also joins Arconic with Alcoa, TEGNA with Gannett, and two tracking stocks of Liberty Media, and
  it splits Alphabet. In all other families only the more traded class counts.
- *Peers.* Only the cheap side is traded: buy the stock, sell a fund. No single thin stock is ever sold short. The hedge is the fund of the
  industry where a liquid one exists (KRE, XOP, OIH, SMH, XBI, IGV, ITB, XRT, IYT, XME), else the sector fund; table in the config. The signal is
  measured against the peers, the hedge is the fund: that gap is a cost of this family.

*Statistic, the same in all families.* Spread s = log A - beta log B on total-return closes of the window (126 or 252 sessions). Beta by
orthogonal regression, so that the order of the names does not matter. Kept if beta lies between 0.667 and 1.5 (the legs are equal in dollars, so
the ratio must be near one), the half-life of the spread between 2 and 21 sessions, and 0.75 deviations are worth at least three round trips.
Ranked by the Dickey-Fuller t of the spread with one lag; from the top, each stock at most twice, at most 100 pairs. No significance is claimed.

*How often.* Beta, mean, deviation and the list are estimated again every month (headline), every quarter and every year (beside; T10).

## 3. The rule

- *Signal* on the close of t-1, *fill* at the close of t. z = (s - mean) / deviation, both from the formation.
- *Entry:* k <= |z| < k + 2 with k = 1.5, 2.0 or 2.5. Sell the dear leg, buy the cheap one, equal dollars. Both legs above the floors, the leg sold
  above 10 USD and 20 million USD, neither pinned or marked doubtful. Better rank first when places are short.
- *Exit:* z back at the mean; |z| above k + 2 (divergence); 42 sessions; or a leg's series has ended. An open trade keeps the beta, mean and
  deviation it was opened with. After either stop the pair waits until |z| has been below k.
- *Size:* 0.8% of the account a year over the pair's volatility in the window, at most 5% gross; never resized.
- *Grid:* window x k, six cells; the headline is their average.

The parent's stop made every variant worse, but its data lacked the companies that failed. The stop is part of the rule by the lead's order; the
rule without it stands beside and is no verdict.

## 4. What a range is

A range is a phase, not a day. Each definition has a raw condition, read on closes to the day of the signal, and the **state is on at t when the
raw condition held on at least 15 of the last 21 sessions to t** (lead's ruling of 25 Dec 2026, before any result). Decided at entry; an open
trade is not closed when the range ends. Thresholds are not chosen on results: they are medians, a top fifth, and a property of a random walk.

| Level | Raw condition | Share of the 1,259 development days | Phases, median length in sessions | Raw: share, spells, length |
|---|---|---|---|---|
| Market, **quiet** (T2; the one headline definition) | SPY's move over 63 sessions, up or down, below its median of the last 1,260 sessions, and its 21-session volatility not in the top fifth of those sessions | 18.2% (2017: 28, 2018: 11, 2019: 28, 2020: 0, 2021: 23) | 10, 23.5 | 28.2%, 50, 3 |
| Market, **trendless** (T3) | that move smaller than 0.6745 x daily volatility x root of 63: the smaller half of what a random walk would do | 22.7% (1, 41, 47, 23, 2) | 12, 15.5 | 33.0%, 45, 2 |
| Both | | 7.5% | 8, 9.5 | 16.6%, 34, 2 |
| **Industry** (T4) | equal weight of the narrow industry (at least 5 names): trendless as above, and its 21-session volatility not in the top fifth of its last 252 sessions | 22.3% on average over 88 industries | 23 (median industry) | 30.9%, 4 |

Dates and index levels only. The raw version is described beside and gives no verdict. The two market definitions share less than half of their
days and are tested apart. **Development holds only ten quiet phases and none in 2020,** so T2 rests on about ten separate cases, however many
trades fall into them.

*How the claim is tested.* A book that trades on 18% of the days has a lower Sharpe ratio for that reason alone. The test therefore compares
trades: mean net result per dollar of trades opened in a range, minus the mean of all trades of the headline book. The books "only in quiet
markets", "only outside them" and "quiet market and industry" are shown with their Sharpe ratios, and the paired difference of the first two.

## 5. Costs, shorts, ending legs

- *Costs a side,* by median dollar volume: 5 bp from 100 million USD, 15 bp from 15 million, 20 bp below (the protocol's figures and the proposal
  of the cost check); funds 5 bp. Beside: the measured 75th percentiles at the close, 4, 6, 7 and 11 bp; double costs; no costs.
- *Borrow* 50 bp a year, beside it 300 bp. Whether a share could be borrowed on the day is not known; the short floor stands in for it.
- *Dividends* of the leg sold short are paid, because all returns are total returns.
- *A leg that ends* pays the panel's table `by_reason_v1` on the day after its last close, in both directions: a short leg that is bought out
  pays the premium, a long leg of a failure takes the loss. Most of a premium comes earlier, on the day of the offer; it is in the prices and
  usually ends in the divergence stop. The other leg is closed at the close after the day without a price. `flat_30` and `strict_v1` stand beside.
  Of the 2,205 stocks listed in development 365 ended; of 100 watched pairs, 2 to 3 lose a leg within 126 sessions. Counted and shown: trades whose
  leg ended while held, and trades whose leg ended within 126 sessions of the entry.
- *Engine:* `bench.events`, one order per leg, no leg refused alone; idle cash at the T-bill, no interest on short proceeds.

## 6. Confirmatory tests

Benjamini-Hochberg at 10% over ten p-values, all one-sided. Not measurable counts as p = 1.

| | Claim | Measure and p |
|---|---|---|
| T1 | industry pairs earn more than T-bills after costs | grid average, net excess return: larger of the bootstrap p of the Sharpe ratio and the Newey-West p of the alpha against SPY |
| T2 | trades opened while the market is quiet earn more than all trades | difference of mean net results per trade; bootstrap over entry months in blocks of three |
| T3 | trades opened while the market is trendless earn more than all trades | same |
| T4 | trades opened while the pair's industry is in a range earn more than all trades | same |
| T5 | industry pairs beat pairs without a tie | paired bootstrap of the difference of net excess Sharpe ratios, against `statistical` |
| T6 | something is left beside plain reversal and the market | alpha of the grid average on two reversal books and SPY; the larger p of two versions, all series before costs and all after costs |
| T7 | deciding at 15:30 beats deciding at the close before | yearly difference of the net results of the same rule, month blocks |
| T8 | share classes earn more than T-bills after costs | as T1 |
| T9 | a cheap stock against its peers earns more than T-bills after costs | as T1 |
| T10 | forming pairs monthly beats forming them yearly | as T5 |

*Reversal books (T6).* Every fifth session, all usable stocks with a narrow industry of at least five names, ranked by their return over 5 (21) sessions
minus that of their industry; buy the lowest fifth, sell the highest fifth above the short floor, one dollar a side, held 5 (21) sessions, lag 1,
same costs.

*T7, minute bars.* Both forms on the same stocks: 15:30 prices on at least 80% of the last 63 sessions. The level at 15:30 is the total-return
close times the traded 15:30 price over the traded close, so no later move is in the signal; on an early close 30 minutes before it. On 25 December
1,191 of the 2,205 stocks had minute bars; both legs of 1,302 of the 3,404 candidates and 44 of 100 watched pairs. (The pull for the S&P 400 and 600 members finished later that day; the run counts the covered pairs again.)
Its version code is written into the config and this file by amendment before the run; nothing else may change with it. The bench's event book refuses
an order decided on its fill day, so both forms use one own account, which a test ties to the engine.

## 7. Further readings, no verdict

For every family and every book beside: net excess Sharpe with interval, before costs, before costs and borrow, double costs, borrow at 300 bp; beta
to SPY; cells with a positive result; result by year, ten best days, five best names; exposure. Share of trades that converge, sessions to
convergence, result by exit reason, loss from ending legs. Deflated Sharpe on 22 trials (the parent's 16 and these six cells).

*Session or night:* the gross result of the minute-covered trades, cut into first to last price of the sessions and across the nights, with the
interval of the difference.

## 8. Noise check and power

Made-up panels of 400 stocks, six years, with a market, sector, industry and own part, unequal volatility, a crisis and series that end. Written by
`--stage calibrate`; the run stops if the check failed.

- *Noise:* 60 panels whose spreads are random walks, run **without costs** and with a T-bill of zero, because a cost, or the
  interest the long side gives up, would hide a positive bias. Limits: share of p below 0.05 at most
  8%, panels with any passing test at most 15%.
- *Planted:* twins in half of the industries, whose gap opens and closes with a half-life of ten sessions and a deviation of 1, 2 or 3%, at the
  plan's costs, ten panels each; and a gap of 1% that is three times as wide in quiet markets.

*Result, 25 December 2026, third run, with the final code* (hash 1e4cef25, written into the file). Share of p below 0.05: **6.3%** (single tests 5.0 to
10.0%). Panels with a passing test: **15.0%, 9 of 60, exactly on the limit**. Passed, without room to spare: one more panel would have stopped the
test. Mean Sharpe ratio of the headline on noise -0.01, its interval above zero in 2 of 60. On noise route A of section 9 opened in 2 of 60 panels, route B
in none.

*Earlier runs.* The first failed (7.4%, and 20% of panels with a pass), because of T9 alone: 32% of its p-values were below 0.05. The fault lay in the
made-up data: volatile stocks were drawn with a higher mean simple return than their calm fund, 4.1% a year, so buying a stock against its fund
earned without any tie. After the correction the gap is -0.3% (standard error 0.2); a T-bill of zero was introduced at the same time. Rule, tests and limits
were not changed. The second run passed (4.8%, 11.7%). The third was needed because the lead then gave the states of section 4 their persistence; same
seeds, same limits. T8 is left out of the noise rate: a made-up panel has one pair of share classes.

| Planted (10 panels each) | Sharpe before / after costs | T1 | T2 | T3 | T4 | T5 | T6 | T7 | Route A | Route B |
|---|---|---|---|---|---|---|---|---|---|---|
| Gap of 1% | -0.2 / -1.4 | 0% | 10% | 10% | 10% | 0% | 0% | 0% | 0% | 0% |
| Gap of 2% | 2.3 / 0.6 | 40% | 20% | 30% | 10% | 90% | 60% | 80% | 20% | 20% |
| Gap of 3% | 3.8 / 2.2 | 100% | 30% | 50% | 30% | 100% | 100% | 100% | 100% | 30% |
| Gap of 1%, 3% in quiet markets | 1.4 / -0.1 | 0% | 100% | 70% | 10% | 60% | 0% | 20% | 0% | 80% |

The cells give the share of panels in which the test passes. The structure is found when the gap is wide enough to pay for its costs. If pairs work only in
quiet phases, route A misses it and route B finds it. A gap of 1% is not found and would not pay. T4 has little power throughout. With ten panels each
figure is rough (50% means 24 to 76%). **No power is shown for T9 and T10:** they passed in none of the 40 planted panels, because the planted ties are
between twins, not against the peers, and last for the whole sample, so that forming pairs more often cannot help. A failure of these two says little.

*Power.* Five years detect a true Sharpe ratio of about 1.25 with 80% probability. A true 0.5 would be missed most of the time, so a failure of T1
means "not shown", not "proved absent". An interval above zero needs an observed ratio of roughly 0.9.

## 9. What follows, fixed now

Two routes lead to a locked read. Both are read in development and need every condition named.

- **Route A, all states.** The grid average of the headline book is positive after costs with an interval above zero, and something is left beside plain
  reversal: T6 passes with t of at least 2, before costs and after.
- **Route B, the owner's claim.** T2 passes; the book of trades opened in *quiet* states is positive after costs with an interval above zero (grid average);
  and that book leaves something beside plain reversal: the regression of T6 on the days on which it holds a position, t of at least 2, before costs and
  after. Only the quiet state opens this route. Trendless markets and industry ranges are tests and open none.

Whichever route opens, the lead proposes to the owner **one** rule and **one** read of the locked years 2022 to 2026, by someone else, with frozen code. If
both open, the rule is route A's, and the quiet book is only described. If none opens, the line of pairs is closed for these data, whatever the
other tests say; those are written down as findings.

## 10. Limits

- The development years hold one crisis and few separate ranges: ten quiet phases.
- SIC codes are the companies' own and sometimes old; banks are split by charter (6021, 6022) and supply about 30% of the watched pairs. The cap
  of six per industry holds them to twelve of forty places.
- The lists before September 2019 are reconstructed. Reasons of ends before July 2020 are inferred from the last prices.
- Equal dollars with a hedge ratio away from one leave a small rest of common movement; the beta to SPY shows it.
- Borrow is an assumption, not a record. For a retail account the true figure on single days can be "not available".
- The engine takes one cost per stock: a stock that changes its class pays the average over its entries.
- XLC began in June 2018: before, a cheap media or telecom stock has no hedge and is not traded.
- Whole shares are not simulated. At 100,000 USD a leg is at most 2,500 USD; criterion 8 is checked only if a read is proposed.

**Trials.** Counted in the parent's line. Register rows: one per engine run, purpose `dev` for the six headline cells and `robustness` for the rest, and
one per test.

**Code.** `scripts/nl/tests_pairs_range/`, `config/research/pairs_range.yaml`.
