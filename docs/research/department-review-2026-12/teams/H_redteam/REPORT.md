# Team H: red team and research strategy

Detailed argument, all six deliverables and every source path: `ANNEX.md` (same folder).

## Question

Continue to build the desk the way we did, or change the research focus?

## What we did

Read the plan, protocol, audit, corrections, ideas, 13 result files, paper rulebook and the parallel session's
worktrees (read only). Classified all 350 non-merge commits since 13 Dec by area (`effort_audit.py`). Parsed the
corrections table and combined the ideas' own priors with the project's own power table (`analysis.py`). Five web
searches for base rates. No strategy was run, no price data read, zero variants tried.

## Findings

1. **The method is good and has done its job. The target is wrong.** The corrections moved 8 of 30 headlines by 0.2
   Sharpe or more; the five largest (−0.73, −0.71, −0.61, −0.50, −0.48) share one cause: trading at the close that
   gave the signal (record: `docs/research/next-level/corrections.md`). Without the audit the desk would be
   paper-trading phantoms. That alone paid for the machinery.
2. **"Zero of 43" is what the protocol was built to produce.** The project's own calibration: a strategy with a
   true Sharpe of 0.3 reaches Tier A in 2.1% of cases with 15 years of data, 0.5 in 16%, 0.8 in 59%
   (record: `bench/VALIDATION.md`). The ideas file says no shortlisted idea has a prior above 0.5. Combining the two:
   expected Tier A count for the 12 ranked ideas, if every prior were true, is 0.5 at most; the chance of zero
   passes was 59 to 74% (computed: `analysis.py`). The programme could not have told a good research direction from
   a bad one. Running it again in the same space will say the same thing.
3. **The scarce resource is unseen data, not labour.** Thirteen ideas went from frozen protocol to verdict in
   10.8 hours (git dates). Meanwhile 2022+ is read for the four main families, 6 of 13 new locked periods were not
   blind, 25% of index members have no prices in 2005-2021, and the session now running develops `tech_momentum` on
   S&P 500 members 2005-2018, the most biased window in the store, with 2019-2026 as a "locked" period that
   `loser_eom`, `eq_composite` and `mom_div` already read. Its own evidence file rates the idea "0 to +2% a year". `pairs_vecm`,
   finished today, is Tier C on all three falsifiers.
4. **Where the statistics do say something, it is premia, not timing.** 7 of 13 candidates pass
   Benjamini-Hochberg on the development p-value; all seven hold bonds, gold, crypto, muni funds or trend.
   `multi_premium` has an excess Sharpe of 1.09 / 0.78 / 0.83 in three samples against 0.98 / 0.64 / 0.64 for
   60/40. Not proven better, but positive everywhere with half the drawdown. No timing rule has anything like it.
5. **Posterior (judgement).** That this space (price-only daily rules, liquid US stocks and ETFs, free data,
   retail costs, 15:50 cutoff) holds a rule with a true net Sharpe of 0.8, the level the bar needs: about 4%
   (2 to 8%). That it holds some real edge of 0.2 to 0.5: about 55%. Literature: published predictors lose 58%
   after publication (McLean, Pontiff 2016); the average anomaly nets 4 bp a month after costs (Chen, Velikov
   2023); 65% of 452 anomalies fail t 1.96 once microcaps are controlled, 96% of trading-friction signals
   (Hou, Xue, Zhang 2020); bank strategies fall from Sharpe 1.20 to 0.31 live (Suhonen et al. 2017). In large
   liquid names a 100,000 USD account has worse costs, worse data and a worse clock than everyone it trades against.
6. **The paper book cannot test what it appears to test.** Six books are about two bets (audit, section 4); the
   audit says one year cannot confirm or reject any of them; the pre-trade review advised against
   `dual_momentum_etf` and against running the core on top of its parts, and all six were approved the same day;
   `index_reversal_live` "does not earn a slot". What it can measure in 60 days: slippage against the official
   close, IEX-versus-tape signal agreement, model-versus-account tracking. If 2027 is a good year for momentum,
   the P&L will be read as validation unless that reading is forbidden now.
7. **Effort.** By commits on all branches: testing ideas 49%, infrastructure, data and dashboard 27%, method and
   corrections 14%, paper 3%, generated 7% (main only, by hand-written lines: 44 / 20 / 32 / 3). Half of the
   "testing" commits are process steps. The balance is defensible; no money went into the one thing that limits
   every stock result, survivorship-free data. `chart_effort.csv`.

## Verdict

**Keep the method, stop the hunt, change the product.** Do not continue as before (option A: about 10% chance of a
Tier A within six months, and one in five such passes would be luck). Run the desk as a pre-registered, cheap
premia allocator (the frozen `multi_premium` / `rb_core` design) judged on implementation quality, and keep a
small, capped moonshot budget aimed only at niches where a small account has a reason to be paid (option D:
about 15% for a Tier A, about 75% for a book that runs within its stated bar). `chart_options.csv`.

## Recommended next steps (ranked)

1. **Write the kill criteria into the repo today** (ANNEX section 6). Zero cost.
2. **Let the three frozen technical pre-registrations finish, then close the family**: no new daily price rule on
   US large caps or index ETFs in 2027. Declare 2019-2026 spent for US large-cap stocks. Zero cost.
3. **Paper book: fix its purpose in writing before the first month-end.** Implementation test only, decision date
   31 March 2027, performance never cited as evidence of edge before 31 December 2027 and only against the
   pre-stated band. Ask the owner to cut to three books (core, sectors as null reference, 15:38 reversal). 1 day.
4. **Pre-register the allocator bar and start it in the paper account by 1 February 2027.** Bar: tracks its own
   model, costs within twice the assumption, volatility within half to one-and-a-half times target, drawdown
   below 60/40's. 4 to 5 days, no data cost.
5. **Buy survivorship-free US stock data before any further stock test** (about 630 USD a year by a secondary
   source; verify). 2 days to load and check.
6. **Moonshot: at most three pre-registered tests a quarter, each with an ex-ante power line** (prior Sharpe times
   the square root of independent years at least 2.5, or it is not run). Capacity-limited niches first: muni
   closed-end funds in January missed its own falsifier by t 1.95 against 2.0. 6 to 8 days a quarter.
7. **Freeze new dashboard features for the first quarter.** Zero cost.

Not verified: agent compute cost per idea (no record exists); Norgate price (secondary source); the web figures
come from abstracts and summaries, not from the papers' tables.
