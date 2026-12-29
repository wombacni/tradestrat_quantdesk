# How the research direction developed

A dated account from the first commit (13 Dec 2026) to the evening of 22 Dec 2026. Each stage says what was
believed, what was tested, what was found and what changed, with the files that prove it. Figures marked "first
published" were corrected later; the corrected table at the top of [`../STRATEGIES.md`](../STRATEGIES.md) replaces
them. SR is the Sharpe ratio, IR the information ratio against the benchmark, square brackets a 95% interval.

The goal behind all of it, in the owner's words of 22 Dec 2026: find strategies that outperform the market, and
have them tested thoroughly and soundly, so that a result which looks good in a test does not fail in practice
([`department-review-2026-12/DECISION.md`](department-review-2026-12/DECISION.md), section 9).

Where the record is thin, this file says so (last section).

## The short version

```mermaid
timeline
    title Research direction, December 2026
    13 Dec : First engine and five strategies
           : Momentum and ETF basket replaced by pullback and opening rules
           : Large local data store and first large run, nothing credible
    14 Dec : Momentum rotation, swing, strategy books
           : Results contract and research desk on the site
           : Paper account, two books
    21 Dec : Audit of the live candidates
           : Realism rule, orders by 15.50 so signals lag one day
           : Sector-relative and VIX research, all fail
           : Data layer with cross-checked feeds
           : Six paper books approved
    22 Dec : Audit of 30 strategies and 49 records corrected
           : 13 pre-registered ideas, none passed
           : Department review, owner sets the direction
           : Three research lines, four follow-up tests
           : Goal restated, momentum first
```

## Stage 1. 13 Dec: a dashboard with three strategy families

- **Believed.** A config entry plus a small module per strategy, daily free data and a static site are enough to
  "build, test and track systematic strategies over time". Families: pairs trading, momentum, ETF against its
  constituent basket. Not goals: live trading, intraday data, paid feeds (first `docs/PLAN.md`, commit 52c4ff6).
- **Built.** Backtester with next-day execution and costs, five strategies, static site, CI and a daily build
  (`CHANGELOG.md`, 0.1.0). The market overview became the home page the same afternoon (0.2.0 to 0.6.1).
- **Found.** No result of these five strategies was ever recorded.
- **Changed.** Within hours momentum and the ETF basket were replaced by trend pullback and opening strategies, with
  parameter research and a deflated Sharpe ratio (0.7.0); three of the new strategies were removed about 50 minutes
  later (0.7.1). No reason is recorded for either step. Knowledge-base entries: `first_momentum_books`,
  `etf_basket_arbitrage`, `first_pullback_and_opening_momentum`.

## Stage 2. 13 Dec: the local data store and the first large run

- **Believed.** The pairs strategy was "a design problem, not a data problem" (it made 5 round trips in 20 years),
  and results on a hand-picked list of today's large stocks could not be trusted. The handoff note of that day set
  the standard: "statistically robust, profitable models. Judge every change out of sample, not by the best
  in-sample number" (`docs/HANDOFF.md`, removed on 22 Dec as it asked; it is in the git history).
- **Built.** A Parquet store with about 6,600 US tickers from 2000, 1-minute bars for QQQ, SPY and a DAX CFD,
  point-in-time S&P 500 membership and T-bill rates ([`../DATA.md`](../DATA.md)); a validation toolkit (walk-forward,
  block bootstrap, deflated Sharpe, plateaus); pairs with discovery, a rebuilt pullback, an opening-range simulator
  on 1-minute bars, three swing setups after a practitioner's published rules, two mean-reversion rules.
- **Found** (first published, `history/snapshots/local-2026-12/`, `../STRATEGIES.md` sections 1b to 3d): nothing
  credible. Cointegration pairs SR 0.35 at 2% exposure; pullback IR -0.28; opening range on QQQ SR -0.28 (the
  published gross result reproduced, costs took about two thirds); DAX opening range 0.51, negative at double cost;
  breakout -0.41; parabolic short 0.44 with -1.39 in the latest years; index-ETF reversal 0.78, the best, failing
  only at double cost; stock residual reversal -0.34.
- **Changed.** Classic pairs replaced; the known bias named for the first time: the store has no delisted stocks.

## Stage 3. 14 Dec: momentum, swing, strategy books, and a paper account

- **Believed.** After the setups failed: does simply holding the best-running stocks beat the market, and does a
  book of several rules beat its best part?
- **Tested.** Momentum rotation on Nasdaq-100, S&P 500 and sector funds, dual momentum, swing entries on index
  leaders, the reversal rule on new funds and as one book, two strategy books; criteria and grids written to
  `config/research/` before the runs (`history/snapshots/local-2026-12-14/`, `../STRATEGIES.md` sections 3c to 5).
- **Found** (first published). Momentum: IR +0.27 on the Nasdaq-100, +0.16 on the S&P 500, "no demonstrated edge".
  A trend filter and a volatility target cut drawdowns and lowered the information ratio in every universe. Swing
  timing added nothing over holding the leaders. Books: SR 1.08 and 0.97, "parts chosen after the fact".
- **Changed.** The results file contract ([`../RESULTS.md`](../RESULTS.md)) and the research desk on the site. A
  forward paper test started with the two most promising results, Nasdaq-100 momentum and the index reversal
  ([`../PAPER_WORKFLOW.md`](../PAPER_WORKFLOW.md), generation 1).

15 to 20 Dec: automated data commits only.

## Stage 4. 21 Dec: an audit before the forward test, and the realism rule

- **Believed.** The candidates for a larger paper book should be reviewed first, and a closing order cannot use
  the close it trades at.
- **Tested.** An audit of the live candidates ([`live-candidates-review.md`](live-candidates-review.md)); then the
  six paper books at execution lag 1 ([`realism-lag1.md`](realism-lag1.md),
  `history/snapshots/local-2026-12-21-lag1/`).
- **Found.** The audit: the holdout gains of the momentum books rest on a few names (top five 68% of the
  contribution), about a quarter of index members had no price before 2022, no edge over the benchmarks is proven.
  The lag: the index reversal fell from 0.86 to 0.44 in development; with a price seen at 15:40 it kept 0.82.
- **Changed.** **The realism rule**: orders for the close must be in by 15:50 New York time, so the headline of any
  rule that needs the day's close uses a one-day lag, the same-close figure is only a labelled upper bound, and an
  intraday price seen before 15:40 may replace the close if stated (now in `CLAUDE.md` and `../RESULTS.md`).

## Stage 5. 21 Dec: sector-relative and VIX research, the data layer, six paper books

- **Tested, pre-registered for the first time** (plans committed before results): five sector-relative stock rules
  ([`sector-relative-results.md`](sector-relative-results.md)) and three VIX overlays on six strategies plus three
  stand-alone VIX rules ([`vix-results.md`](vix-results.md)).
- **Found.** "A null result for all five" sector rules. All three overlays failed their acceptance criteria;
  `vix_term_regime` looked best (0.97) and could not be told from a SPY and cash blend.
- **Built.** The market page got a data layer with several sources, cross-checks and a committed cache
  ([`../DATA_LAYER.md`](../DATA_LAYER.md)).
- **Changed.** The paper account grew to six books, one sixth each, approved by the owner in chat and started on
  22 Dec (generation 2). The audit had advised against forward-testing dual momentum and against running the core
  book on top of its parts; generation 2 holds both, and no document says why.

## Stage 6. 22 Dec, night and morning: audit of everything, corrections, thirteen pre-registered ideas

- **Believed.** The owner's rule for the programme: "no test may be bent to look good", and a finding of "nothing
  passes" is a valid result ([`next-level/PROTOCOL.md`](next-level/PROTOCOL.md)).
- **Tested.**
  1. An audit of the 30 existing strategies with independent re-implementations
     ([`next-level/audit/AUDIT.md`](next-level/audit/AUDIT.md)).
  2. Fifteen external datasets assessed and documented ([`next-level/data/INDEX.md`](next-level/data/INDEX.md)).
  3. A literature review of 94 ideas, 12 shortlisted ([`next-level/ideas/IDEAS.md`](next-level/ideas/IDEAS.md)).
  4. A test bench calibrated on simulated strategies before any real run (`next-level/bench/`).
  5. Thirteen ideas, each pre-registered and hashed before its first backtest, developed on one period, read once
     on a locked period and a replication set, and rebuilt independently (`next-level/prereg/`, `next-level/results/`).
- **Found.**
  - The audit: "none of the 30 strategies has a proven edge". Nine headlines and all 18 overlays used a fill that
    cannot be traded; six records marked out of sample were not; several price series belonged to the wrong company.
  - The corrections ([`next-level/corrections.md`](next-level/corrections.md)): all 49 records recomputed with
    unchanged rules. Examples: `meanrev_index_etf` 0.78 became 0.30, `pairs_coint` 0.35 became 0.03,
    `mom_rot_ndx100` IR 0.50 became 0.42. No strategy passes.
  - The programme: none of the 13 reached Tier A. Closest: `multi_premium` (six premium sleeves; 1.09 in
    development, 0.78 [0.19, 1.42] locked, alpha t 1.75 against 60/40 where 2.0 was needed).
- **Changed.** One convention for every record (tradable timing, T-bill on idle cash, Sharpe above the T-bill); the
  protocol with its bar, the trial register and the log of locked reads; the site shows the audit's advice for
  every strategy. The paper account was not changed.

## Stage 7. 22 Dec, day: the department review and the owner's direction

- **Asked.** Are the best strategies as good as they look, should the desk go on as before, and where else could
  it look? Eight teams, read-only, everything exploratory
  ([`department-review-2026-12/`](department-review-2026-12/README.md)).
- **Found.** No record is proven; the Sharpe ratios of the best ones are mostly market exposure. Twelve months of
  paper trading can detect a Sharpe of about 2.5, so the paper account measures execution, not edge. The
  programme's "nothing passes" is mostly "not shown": the bar passes a true Sharpe of 0.5 about one time in six.
  Option selling, the VIX roll, carry through funds, overnight holding and calendar effects were explored and not
  continued.
- **The turn.** The red team proposed to stop searching for alpha and to run the desk as a premia allocator. **The
  owner did not adopt that as the goal** ([`DECISION.md`](department-review-2026-12/DECISION.md), section 3). He
  decided: the goal stays a strategy he is comfortable trading, with a high return, and return from market exposure
  is acceptable if named as such; a two-part book, return-seeking plus a modest uncorrelated part; momentum and
  technical work stays open; the method stays as it is; Bloomberg data later, no live data.
- **Changed.** Results are to say where the return comes from (beside an index and T-bill blend of the same
  exposure); three research lines started; a rule that no backtest of a new idea runs before the owner has approved
  its pre-registration.

## Stage 8. 22 Dec, evening: three lines, four follow-up tests, data decisions

- **Three research lines, evidence first** ([`lines/`](lines/BRIEF.md)): literature, practitioners, a sceptic and
  a data probe for each, no backtest. Group verdicts, which are recommendations the owner has not yet confirmed:
  small-cap quality is an allocation choice a fund already delivers (expected edge 0% to 1% a year, detectable 3%);
  futures trend is an allocation choice with a named benchmark fund, carry gets no sleeve; closed-end fund discounts
  are parked behind two gates, a broker order preview and a Bloomberg data check. None of the three serves the
  return-seeking part.
- **Four follow-up tests the owner had asked for during the day**, pre-registered and run in a second session, all
  Tier C: `tech_momentum` (three time frames add nothing over plain momentum; a moving-average crossing alone is no
  better than owning the shares), `risk_layer` (cutting losses sooner cost money; holding less did as well),
  `trend_restart` (the money came from the trend, not from the pattern), `pairs_vecm` (the pairs do not stay
  together) (`next-level/results/`, [`technical/`](technical/EVIDENCE.md), `restart/`).
- **Data decisions of the owner** (`DECISION.md`, section 8): no paid data for now; no contact address to the SEC;
  free data may be added to the local store without asking, which lifted the holds on the Cboe sets, the
  delisted-stock set and one futures archive. The volatility work was rerun on the released Cboe data: both verdicts
  stand, the VIX roll looks worse on real contracts.
- **The goal, restated by the owner late in the evening** (`DECISION.md`, section 9): find strategies that
  outperform the market; for now a good momentum strategy with high returns, market exposure accepted, with rules
  that limit the damage in downturns; a book that pairs it with a more balanced mix as a possibility; intraday
  strategies as a later option.
- **Documentation.** An audit of the documents ([`AUDIT-2026-12-22.md`](AUDIT-2026-12-22.md)), this history, and the
  knowledge base of every tested or considered hypothesis ([`KNOWLEDGE_BASE.md`](KNOWLEDGE_BASE.md)), with the rule
  that a result is not finished until its entry exists.

## Where things stand (22 Dec 2026, evening)

- **Goal.** Strategies that beat the market, tested so that the result can be trusted. Rigour is the means.
- **Status.** 66 tests have a finished record (31 strategies, 18 overlays, 13 programme ideas, 4 follow-up tests).
  None has passed the desk's bar. 45 further checks are exploratory, 3 lines are at the evidence stage, 83 ideas
  were considered and not tested.
- **Best candidates and why they are not proven.**
  - Nasdaq-100 momentum (`mom_rot_ndx100`): the return-seeking candidate. Whole record: Sharpe 0.82, beta 1.31,
    drawdown -45%; alpha 4.2% a year with t 0.86 against QQQ plus the momentum factor. It has beaten its index in
    return through more exposure; an edge beyond that is not shown, and the data lacks delisted stocks.
  - Index reversal at 15:40 (`meanrev_etf_opt_1540`): the best single rule, 0.80 [0.25, 1.38]; mostly market
    exposure, 96% of its alpha from 2020 and 2022, wrong sign on the DAX.
  - Diversified premia book (`multi_premium`, `rb_core`): the candidate for the balanced part; lowers risk, has not
    shown extra return over 60/40.
  - Core book (`portfolio_core`): equity exposure with smaller drawdowns, not distinguishable from a SPY and T-bill
    blend.
- **What is known about limiting drawdowns.** Five attempts lowered drawdowns by lowering exposure and cost return;
  the filter on the whole market protected, stops on single positions did not
  ([`KNOWLEDGE_BASE.md`](KNOWLEDGE_BASE.md), "Drawdown rules").
- **Running.** Six paper books since 22 Dec, to measure execution. The site, refreshed every half hour on trading
  days.
- **Data.** For US stocks and funds at daily frequency no period is unseen any more. Missing: delisted stocks,
  dead closed-end funds, real futures bars, intraday bars beyond SPY, QQQ and the DAX.
- **Next, proposed and not yet approved** ([`../WORKPLAN.md`](../WORKPLAN.md)): the momentum books rerun with
  delisted stocks; one pre-registered test of drawdown rules on the momentum book; the two-part book with stated
  market exposure.

## 23 to 25 December

- **23 and 24 Dec.** The owner asked for strategies to be tested. A batch of four waves, most on daily data and the
  last on minute bars: none passed the bar ([`lines/high_return/BATCH_RESULT.md`](lines/high_return/BATCH_RESULT.md)).
- **24 Dec.** The site went private on Cloudflare. The data got checks before every write, version codes, a checked US
  stock panel with the dead companies and minute-bar archives ([`../DATA.md`](../DATA.md)). Momentum records were run
  again on it (amendment A16).
- **25 Dec.** Sector rules and earnings books rerun; relative strength, pairs in ranges, chart patterns and learned
  models on small and mid caps tested. None passed. A crypto programme is in preparation.

## 26 and 27 December

- **26 Dec.** The owner asked for a wide search. Agents screened about 300 ideas in nine areas on development years only and proposed
  a portfolio with about half the S&P 500's loss and somewhat less expected return
  ([`lines/high_return/search/`](lines/high_return/search/PORTFOLIO_DRAFT.md)). The Binance archive was completed.
- **27 Dec.** The crypto programme ran, all three plans frozen beforehand. The map ran twice, because five coins had changed the
  unit of their price. One trend rule passes narrowly, three models rank coins one day ahead and lose money, the chart engine finds
  nothing that pays ([`lines/crypto/PROGRAMME.md`](lines/crypto/PROGRAMME.md), section 13). The owner asked for better recognition of
  patterns; a second engine was built and measured on recognition alone.

## 29 December

- The owner changed what "Passed" means: worth a live paper trade, not proven (amendment A17 of the protocol), and the same day that only the market a strategy trades counts for it. Six strategies are Passed (`config/passed.yaml`); Tier A stays as the
  measure of strong proof and nobody has reached it.

## Open decisions

The list as of 22 Dec. The current one is in [`../WORKPLAN.md`](../WORKPLAN.md), "How to resume". Details of the old
points: `DECISION.md` section 7 and `AUDIT-2026-12-22.md` section 4.

1. Approve, change or drop the proposed momentum work (rerun with delisted stocks, drawdown rules, two-part book).
2. Confirm or change the three group verdicts on the research lines; approve or drop their optional measurements
   (a junk flag as a predictor of failures; a trend fund next to the momentum book).
3. Six paper books or three, and written stop rules for them.
4. The eight missing log fields in the paper job; one next-open form of the index reversal as a shadow book.
5. Which markets can be traded live from Germany.
6. Whether old files in the public repository from which single prices could be rebuilt should stay.

## Where the record is thin

- No result exists for the first five strategies, and no reason for their replacement or for the three removals
  of 13 Dec.
- For 13 and 14 Dec, criteria and results arrived in the same commits. The texts say the criteria came first; git
  cannot show it. From 21 Dec plans were committed before results, and from 22 Dec pre-registrations are hashed.
- The first paper generation left model rows for 14 to 17 Dec and no broker file.
- Why generation 2 holds six books against the audit's advice is not written down.
- The owner's decisions of 21 and 22 Dec were given in chat. They are recorded as the lead's close paraphrase
  (`DECISION.md` sections 3, 8 and 9, the old work plan in the git history of `../WORKPLAN.md`), not verbatim.
- The working files of the December programme (team status files, raw literature notes, full statistics) are on a
  local branch only ([`next-level/README.md`](next-level/README.md)).
