# High-return line: candidate dossier for the panel (lead, 23 Dec 2026)

Built from the eight research notes in this folder. Nothing has been run. Figures are quoted from the notes;
"arithmetic" marks a researcher's sums on published or recorded figures. Read the note behind a candidate before
you vote on it.

## What the eight notes found, in one paragraph

No direction produced an engine with published evidence of a high return that is recent, net of costs and
tradable by a retail account in Germany. What exists: market exposure (the equity premium, more of it through
leverage), a few known premia with small expected excess (momentum outside US mega caps, earnings drift in small
stocks, trend), cheaper and safer instruments for exposure (index futures, long-dated index calls), and
independent sleeves with modest returns (crypto trend, catastrophe bonds, the desk's premia book). Live records
agree: the best is a rules-based large-cap momentum fund at 3.1 points a year over the S&P 500 since 2015, and
funds picked by learned models, thematic funds and buffer funds have poor records. The owner has read the first
round and wants more than a leveraged index fund. The panel's job is to find the best-founded high-return
construction that this evidence supports, and to say plainly what it is made of.

## Candidates

| Id | Candidate | Engine | Expected return (source) | Worst loss | What a test could decide | Note |
|---|---|---|---|---|---|---|
| A1 | Nasdaq-100 leaders board (round one, P2; the owner liked it) | Momentum tilt inside the index, hysteresis, stated exposure | No return claim over plain momentum; the current book: Sharpe 0.82, beta 1.31 | -45% on record | Turnover, beta stability, concentration | `../../high_beta/PROPOSAL.md` |
| A2 | Learned weights on the radar's metrics: sign-constrained ridge on 15 price and volume metrics, 30 S&P 500 names (L1), and its forecast as a tilt of the board's weights (L2) | Slow reaction to price trend, low-volatility effect; weak in large stocks | 0% to 1.5% a year net over the equal-weight composite of the same metrics (arithmetic) | The market's, about -55% to -60% | Monthly rank correlation of forecast and outcome (t 2 to 3 on 108 months); not the book's return (87 to 350 years) | `learned_models.md` |
| A3 | Earnings-reaction book in small US stocks: top-decile surprise and a gap up, daily volume USD 1M to 20M, hold 60 sessions, 30 names | Drift after earnings where funds cannot trade at size | Small-cap return plus 0% to 3% a year net; published 1.35% per event gross in the smallest stocks | Small caps' own, about -40% to -60% | First a free check on published surprise deciles (2013 to 2025); then an event test with 34% power for the published effect | `earnings_events.md` |
| A4 | Earnings gate on the leaders board | None claimed; a filter | 0% expected | The board's | Decidable, expected to show nothing | `earnings_events.md` |
| A5 | German mid and small cap momentum, 20 to 25 names from MDAX and SDAX (home market) | Momentum where fewer institutions trade; Europe's winner alpha 6.0% a year gross to 2011 | 0 to 3 points net over equal weight (judgement) | -60% to -65% (judgement) | First a free check on published European portfolios after 2011; own-book test needs prices of dead names | `momentum_beyond_megacaps.md` |
| A6 | Published-index momentum rule on S&P 500 members (risk-adjusted 12-month momentum, about 100 names, half-yearly) | Momentum premium plus some beta; the best live record found | +3.1 points a year over SPY live since 2015 (one fund, no 2008); the desk's own `mom_div` (30 to 100 names) was Tier C | About the index's | Little new: close to `mom_div` | `outside_view.md` |
| B1 | Constant 1.3 times index (round one, P0), now with a choice of instrument | Equity premium on more exposure | Index plus about 0.3 times its excess return, less financing | About -90% in a repeat of 2000 to 2002 on the Nasdaq-100 (arithmetic) | A measurement | `../../high_beta/PROPOSAL.md`, `instruments_germany.md` |
| B2 | Turning-point leverage on the index (round one, P1) | Leverage placed in calm uptrend months | Timing gain undecidable; loss shape decidable | See round one | Loss shape against constant leverage | `../../high_beta/PROPOSAL.md` |
| B3 | Index call replacement: 12 to 24 month deep in-the-money index calls, rest in a money-market fund | Exposure financed at Treasury plus about 0.35% with the loss capped at the premium | The index at the chosen exposure; about 1.1 points a year cheaper than a margin loan at 1.5 times (arithmetic) | The premium: 46% of capital per option life at 1.5 times; no bound over several rolls | The cost gap between three instruments for the same exposure; German tax on yearly rolls may cancel it | `options_engine.md` |
| B4 | Stacked book: index through futures or a 2x fund, the freed capital in the desk's premia book (`multi_premium`) | Equity premium plus bond, gold, trend and momentum premia | Index plus 0.6 to 1.9 points a year before tax (arithmetic); no live stack beat its index | -40%, up to -64% in a 2008-type fall | Joint drawdown, whether a 40% cash buffer survived 2020 and 2022; not a higher Sharpe | `stacked_book.md` |
| C1 | Crypto trend sleeve: the frozen `crypto_trend` rule through Xetra products | Trend in Bitcoin and Ether; faded from 1.57 to 0.54 | About 10% a year on the sleeve, about 16% at twice the exposure (arithmetic) | -15% tested, far more on a gap | Only execution (weekday fills); the history is spent | `crypto.md` |
| C2 | Catastrophe-bond UCITS fund as a sleeve | Insurers pay for disaster cover; independent of equities | About 7.7% a year since 2002 (index) | About -10% in one week (Hurricane Ian) | Nothing: an allocation; retail access unverified | `outside_view.md` |
| D1 | The combined book: a rule-built mix of the above, for example index exposure by the cheapest safe instrument, the leaders board as the stock sleeve, and two or three small sleeves that do not depend on the Nasdaq (small-stock earnings book, crypto trend, premia book) | Several small sources on one account; momentum counted once | To be stated by the panel from the parts | To be stated by the panel | Whether the parts are independent on bad days; the mix by a rule fixed in advance | this file |

Dropped by the researchers themselves: bought calls on momentum stocks, short-dated or out-of-the-money calls,
capped double-upside structures, crypto carry (basis below the T-bill rate today), a small fixed Bitcoin holding,
insider purchases, US mid-cap momentum (no data), boosted trees on 1,000 stocks (no data), the premia book levered
3.5 times, an index and trend-fund stack (trend research is closed), knock-out certificates and CFDs (74.2% of
German retail clients lost money in turbos, 2019 to 2023).

## Instruments (from `instruments_germany.md` and `stacked_book.md`)

- Futures are the cheapest index exposure (roll about 0.4 to 0.8 points over the overnight rate for the S&P 500)
  but coarse: one micro Nasdaq-100 contract is about USD 55,800 of exposure, one Micro-DAX about EUR 25,500.
  Margin needs free cash. German retail access exists only where the broker excludes additional payments.
- UCITS 2x daily funds: no margin call, loss limited to the holding, 0.60% fee plus embedded financing.
- Long-dated deep in-the-money index calls: financing near Treasury plus 0.35% at mid quotes, loss limited to the
  premium, tax on every roll.
- A securities loan is the cheapest for a stock book and was ruled out in round one; loan interest is not
  deductible in Germany.

## What the panel is asked to deliver

1. A vote on each candidate: **TEST** (a pre-registered test whose data can decide something), **BOOK** (cannot be
   decided by a backtest, but well enough founded to run on paper or as a measurement, labelled unproven), **PARK**
   or **REJECT**.
2. For each candidate you advance: expected return as a range with its source, split into market exposure, known
   premium and claimed skill; the worst loss; the instrument from Germany; the simple thing it must beat.
3. **The best single book** the owner could run from these parts (D1 or your own): the parts, their weights by a
   rule, its expected return and worst loss by arithmetic on the notes' figures, and what remains unproven.
4. At least four proposals whose engine is not a leveraged ETF, if the evidence carries four. If it does not, say
   how many it carries and why. Do not fill the list with candidates you do not believe in.
