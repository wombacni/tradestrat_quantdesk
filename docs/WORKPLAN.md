# Work plan: from 22 Dec 2026 (after the department review)

last_update: 2026-12-28
status: six strategies are Passed since 29 Dec 2026, worth a live paper trade, not proven (`config/passed.yaml`); none has reached Tier A. The crypto programme (three tests), the open strategy search and stage 2 of the second chart engine are finished; the engine's model stage is pending; the portfolio proposal waits for the owner. Read "How to resume" and `docs/HANDOVER.md` first

The plan of 21 Dec 2026 (realism rule, sector and VIX research, data layer, paper generation 2) is complete; it is
in the git history of this file. Its realism rule is now in `CLAUDE.md` and `docs/RESULTS.md`.

Direction and reasons: `docs/research/department-review-2026-12/DECISION.md`. Protocol:
`docs/research/next-level/PROTOCOL.md`. Owner preferences: pre-register first and wait for the owner's approval
before any backtest of a new idea; delegate execution to cheaper models, review with the strongest; merges need no
extra approval once the lead has checked them and the checks are green (owner, 23 December 2026); changes to the
paper books and purchases of data stay with the owner.

## How to resume (for a fresh session)

State of 28 Dec 2026, what was done and the open points: **`docs/HANDOVER.md`**.

`git fetch && gh pr list && git worktree list`. Read `DECISION.md` (`docs/research/department-review-2026-12/`),
then this file, then the knowledge base (`docs/research/KNOWLEDGE_BASE.md`, above all the lessons of section 3).
Before proposing a test, search `docs/research/knowledge_base.yaml` for the idea and its family. Do not start a
backtest of a new idea without an approved pre-registration.

**The research center** (owner's order of 28 Dec 2026) is the way new research runs: `/research-center`, handbook
`docs/research/center/README.md`, state in `docs/research/center/state.yaml`. The open points below still need the owner's word.

### Where things stand on 27 Dec 2026

**Finished.** No strategy had passed the bar of that day (Tier A).

- The strategy batch of 23 and 24 Dec (waves 1 to 4): `docs/research/lines/high_return/BATCH_RESULT.md`, `RESUME.md`.
- The data work of 24 Dec: checks before the price store, data versions, the checked US stock panel
  (`quantdesk/us_panel.py`), the Alpaca daily and minute archives, fixed package versions (`uv.lock`).
- Reruns on better data, waves 1 and 2; the check of rule R2.
- Four relative-strength maps, `pairs_range`, `chart_patterns` (stage 1) and `x_rs_short_models`. The pairs line, the
  line of learned models on small and mid caps and, at one to four weeks, the relative-strength line are closed.
- Site and paper job: exchange holidays and early closes, the execution log, the swipe fix.
- The crypto programme: `crypto_map`, `crypto_models`, `crypto_engine`, all run on 27 Dec. Results and what follows:
  `docs/research/lines/crypto/PROGRAMME.md`, section 13.
- The strategy search of 26 to 28 Dec: about 370 ideas computed, about 70 listed only, 9,000 rows in 23 trial logs, in-sample
  only (`docs/research/lines/high_return/search/CATALOGUE.md`), and a portfolio proposal (`PORTFOLIO_PROPOSAL.md` there).
- Two locked reads ordered by the owner: `europe_momentum_oos` (not shown) and `europe_smallcap_filter` (against).
- The second version of the chart engine: stage 1 (`docs/research/lines/crypto/engine2/STAGE1.md`) and stage 2, done 28 Dec
  (recognition holds, no direction, no money: `docs/research/next-level/results/crypto_engine2/CRYPTO_ENGINE2.md`).
  The models stage is pending (`engine2/MODELS_READY.md`).

**Running.** Six paper books and the site (`docs/HOSTING.md`). No test is running and nothing is frozen that has not run.

**Waiting for the owner.**

- **The portfolio draft** (`docs/research/lines/high_return/search/PORTFOLIO_DRAFT.md`, section 6): is a book with somewhat less
  expected return than the S&P 500 and about half its loss what he wants, although 60/40 is expected to do as well? If so, which form,
  and which of the tests in section 5 are written up first.
- **Coins:** whether the 28-day trend rule gets a paper account beside a plain 28-day trend on Bitcoin, and whether 2025 and 2026 are
  ever read. The advice of all three results is: not now.
- **The chart engine:** whether it is also tested on US daily shares (`docs/HANDOVER.md`, "Open points"). Both rounds of marks are in;
  no further round is to be asked for now.
- **Data:** the largest gap is US stocks with dead companies before 2016 (`docs/research/lines/high_return/search/DATA_SCOUT.md`). The free way
  needs an account of his, the other one costs USD 499 a year. Its free sample was loaded and checked on 29 December 2026 and speaks for it
  (`docs/research/next-level/data/sharadar_sample.md`). **Bought and loaded the same day**
  (`docs/research/next-level/data/sharadar.md`). Its check found some 120 days in 83 companies on which `us_panel` is probably wrong by more than 10%: for the next check of the data layer. In the same check: the return of Honeywell on 29 June 2026 differs by three points and has to be looked up.
- Whether to revise the `suspect` flag of the US panel on five days: 12 Aug 2019 and 9, 12, 16 and 18 March 2020.
  The panel marks almost every close of those days as doubtful, and they look like real market moves.
- An account for Nasdaq Data Link (free Quandl WIKI prices, dead names to 2018:
  `docs/research/notes/stock_universe_data.md`).
- The two-part book (open point 3) and a drawdown rule for the momentum book (open point 2).
- The other points marked "open" in the table of "State of the open points" below.

## Research lines

Each line goes through the same stages. A stage is done only when its file exists in the repo.

| Stage | Output | Who decides |
|---|---|---|
| 1. Evidence | `docs/research/lines/<line>/EVIDENCE.md`: literature, practitioner experience, data and market access, with sources and what was only read as an abstract | main session reviews |
| 2. Data | Free data in `data/store/ext/<name>/` with a data sheet and the section 7 checks; row in `docs/research/next-level/data/INDEX.md` | main session reviews |
| 3. Proposal | `docs/research/lines/<line>/PROPOSAL.md`: draft pre-registration with a power line (smallest Sharpe the sample can detect) | **owner approves** |
| 4. Pre-registration, development, locked read, re-implementation | as in the protocol | protocol |

| Line | Role | Stage on 22 Dec 2026 |
|---|---|---|
| `smallcap_quality` | return-seeking, long-only | **Closed as a return test (group verdict, 22 Dec).** An allocation choice a fund already delivers; the edge (0% to 1.9% a year, published) is below what any data within reach can detect. One optional question left for the owner: does a "junk" flag predict failures (no returns). `lines/smallcap_quality/EVIDENCE.md`, `PROPOSAL.md` |
| `futures_trend_carry` | uncorrelated, modest | **Closed as a research line (group verdict, 22 Dec).** Trend is an allocation choice, not a question the desk can decide; benchmark fund named. One optional measurement of the fund against the momentum book. `lines/futures_trend_carry/EVIDENCE.md`, `PROPOSAL.md` |
| `cef_discounts` | uncorrelated niche | **Parked (group verdict, 22 Dec).** No pre-registration now. Reopens only if two gates pass in order: an order preview at the owner's live broker (US closed-end funds are probably blocked for EU retail clients, unproven), then a two-hour Bloomberg check of net asset values for dead funds; if the data gate fails, stop. Unlike the other two lines a sound test could decide it (15 years detect a hedged net Sharpe of 0.72). Free data for living funds is in the store. `lines/cef_discounts/EVIDENCE.md`, `PROPOSAL.md` |

| `high_beta` | return-seeking, market beta above 1 | **Proposals waiting for the owner (23 Dec).** Asked for by the owner on 23 Dec: several strategies with a beta above 1, momentum or similar, and a model portfolio of Nasdaq-100 leaders. Nine candidates, four research notes, a panel of five in two rounds. Three proposals: P0 the Nasdaq-100 at a constant 1.3 times (yardstick and measurement), P1 the two-signal turning-point rule at up to 2x on the index against constant leverage, P2 a ten-name leaders board at a stated exposure (a measurement inside open point 1). Three candidates parked, three rejected. Nothing was run. `lines/high_beta/EVIDENCE.md`, `PROPOSAL.md` |
| `high_return` | return-seeking, any engine | **Strategy batch finished (23 Dec).** Ten tests, none passed the bar; two Tier B, unproven. Owed: an independent re-implementation of each. Queued, not started: three wave-2 rules and wave 3. The proposals of the second research round (`lines/high_return/PROPOSAL.md`, section 9) stay open decisions. `lines/high_return/STRATEGY_QUEUE.md`, `BATCH_RESULT.md`, `RESUME.md` |

**The owner accepted all three verdicts on 22 Dec 2026** and wants no further research into these areas for now
(`DECISION.md` section 8, points 4 to 6). The optional small tests in the two proposals and the two gates of the
closed-end fund line are not started. None of these three lines serves the return-seeking part of the book; the fourth and fifth, `high_beta` and `high_return`, do.

Also done on 22 Dec: the volatility team's work rerun on the released Cboe indices and VIX futures
(`department-review-2026-12/teams/E2_cboe_rerun`): option selling and the VIX roll stay "not worth it".

## The goal and the current focus (owner, 22 Dec, evening)

`DECISION.md` section 9: the desk exists to find strategies that outperform the market, tested so that the result
can be trusted. Current focus: **a momentum strategy with high returns**, market exposure accepted and named,
with rules that limit drawdowns. Second: a book that pairs it with a more balanced mix. Later, open: intraday
strategies on 1-minute or 5-minute data. The work for the momentum line is listed under "Open points" below. **None of it is started.**

## Open points (parked by the owner on 22 Dec 2026; pick up only when the owner asks)

Read this before proposing work. These are the things the review and the audit left to do. The owner has seen
them and decided not to start them now. Do not draft a pre-registration or run anything for them on your own
initiative; when the owner asks for one, start from the sources named here and from the knowledge base.

| # | Open point | What it is | Start from |
|---|---|---|---|
| 1 | **Momentum books rerun with delisted stocks** | The Nasdaq-100 and S&P 500 momentum records leave out companies that later disappeared, which flatters them by an unknown amount. A free delisted set is usable (about 49% of dead small filers, over 90% for 2019 to 2024); full coverage waits for Bloomberg. A rerun of existing records, counted in the trial register. | `teams/A_evidence`, `teams/C_execution`; `DECISION.md` section 8; the result file of `tech_momentum` (72 of 505 index members of January 2019 still without a price file) |
| 2 | **One pre-registered test of drawdown rules on the momentum book** | Rules that cut exposure in downturns. Five earlier attempts lowered drawdowns by lowering exposure and cost return; a filter on the whole market protected, stops on single positions did not. A new test has to start from that and say what it adds. | `DECISION.md` section 9; `docs/research/KNOWLEDGE_BASE.md`, "Drawdown rules"; `results/risk_layer`, `results/tech_momentum` |
| 3 | The two-part book: momentum plus a balanced mix | Stated market exposure, judged against an index and T-bill blend. Candidates on record for the balanced part: `multi_premium`, `rb_core`. | `teams/D_portfolio`; `DECISION.md` sections 4 and 9 |
| 4 | One next-open entry form of the index reversal, as a shadow beside the live book | The gain comes in the next session; this form needs no 15:38 snapshot. | `teams/C_execution` |
| 5 | Rebuild of the core book | Momentum counted once, sleeves sized on hedged residual risk. | `teams/D_portfolio` |
| 6 | Eight missing log fields in the paper job (**done 24 Dec 2026**, owner's yes: `docs/PAPER_WORKFLOW.md`, "Execution log"); **still open:** the IBS check that mixes timing with feed error | Changes the paper job, not a book; needs the owner's yes. | `teams/C_execution`, finding 8 |
| 7 | Six paper books or three; written stop rules | Owner decision. | `teams/A_evidence`; `DECISION.md` section 7 |
| 8 | Which broker and markets for live trading from Germany | Decides the instruments of every later test; first gate of the closed-end fund line. | `teams/G_scan`; `lines/cef_discounts/PROPOSAL.md` |
| 9 | More sophisticated methods for momentum and technical work | The owner's side note; what each step needs to stay honest. | `docs/research/KNOWLEDGE_BASE.md`, "Method ladder" |
| 10 | Intraday strategies on 1-minute or 5-minute data | Open for later; a data question first (bars for SPY, QQQ and a DAX CFD only). | `DECISION.md` section 9 |
| 11 | Reused tickers in the stock series (added 23 Dec 2026) | A delisted ticker later reused by another company is read as a gap, not a delisting: the position stays frozen and books a false jump. Fix the handling and measure the effect on `earn_reaction` and `pre_announce`. | `results/pre_announce/RESULT.md`, "A fault found after the read" |
| 12 | The bench's `--check` should run the engine's real grid and purpose checks (added 23 Dec 2026) | For locked and replication rows. Six tests of wave 3 had a fault there: three runs stopped after the read was recorded (`reversal_open_funds`, `state_switch`, `trend_factor`), three were caught by readers before the read (`slope_rank`, `turnover_continuation`, `reversal_lowturn`). | the `STATUS.md` files of these six under `results/` |
| 13 | `orb_in_play`, second version (added 24 Dec 2026) | Resting stop orders with a stated slippage on every fill, the stop also checked inside the entry minute. All periods are then seen data: needs a forward paper test. Named, not started, owner decides. | `results/orb_in_play/RESULT.md` |
| 14 | `earn_react_intraday` on event-window minute bars (added and done 24 Dec 2026) | Done: bars for the event windows bought for 1.61 USD, test run, Tier C, no second version named. | `results/earn_react_intraday/RESULT.md` |
| 15 | Two faults in the daily store (added 24 Dec 2026) | Found while preparing minute bars: MTCH `close_raw` before 2020-07-01 is 3.502 times the traded price; FOX and FOXA on 12 to 18 March 2019 hold the when-issued new company. | `docs/DATA.md`, "Databento minute bars" |
| 16 | Databento licence and public results (added 24 Dec 2026) | The licence is internal use. If the owner wants certainty, ask Databento before more results built on its data are shown publicly. | `docs/DATA.md`, "Databento minute bars" |
| 17 | `rs_onset`, the strategy after the relative-strength maps (added 24 Dec, updated 25 Dec 2026) | **Not started; the owner decides.** Four maps (two on S&P 500 members, two on the S&P 400 and 600 with their dead names) found no onset edge and nothing at one to four weeks; on smaller companies the onset figure comes from 2020 alone. The fourth map (135 cells, minute bars) passed nothing, so by its plan the line is closed for those horizons. Left standing, not confirmed: strength over 6 months against sector and market beyond plain momentum, about 2 points per half-year before costs. Advice: no strategy, and leave 2022 on unopened. If one more step is wanted: one pre-registered test of exactly that level on the locked years of both universes, read once. | `results/x_rs_onset_map/MAP.md`, `results/x_rs_filter_map/FILTER_MAP.md`, `results/x_rs_smid_map/SMID_MAP.md`, `results/x_rs_short_map/SHORT_MAP.md`; knowledge base `x_rs_smid_map`, `x_rs_short_map` |
| 18 | R2 treated real moves of March 2020 as splits (added 24 Dec 2026) | MRO and WPX on 9 March 2020 and CHK on 13 March 2020 were real moves. Earlier tests that applied R2 to 2020 (those that import it: `learned_weights_v2`, `ath_trend`, `path_shape`, `reversal_lowturn`, `slope_rank`, `trend_factor`; `ndx_leaders` does not use it) are to be checked in the reruns on better data. | `results/x_rs_filter_map/DEV_NOTES.md`; `config/research/rs_filter.yaml` |
| 19 | **Price series in the public repository** (added 29 Dec 2026) | For the next clean-up or check of the data layer. The branch `market-cache` carries daily bars of 43 Yahoo and 27 Twelve Data symbols (SPY from 2020), renewed about every half hour on trading days; `history/intraday/` on `main` carries 5-minute bars of QQQ and the DAX from Yahoo since 18 and 21 September 2026, longer with every close run. The owner decided on 29 December to leave both as they are for now. | `docs/DATA_LAYER.md`, "Price series that are public" |
| 20 | **Two coin records dated a day late** (added 30 Dec 2026, checked by a second person the same day) | True for `coin_premia` (America) in full, for the trend of `coin_neutral` only for the parts decided at 00:00 and 06:00 UTC; dropping the day for the whole trend record would make it worse. No verdict and no condition of Passed moves; ratios change by at most 0.07, the daily link of the trend with SPY from about -0.1 to about -0.2. The repair is written down as text, nothing is changed: it writes two records anew that running depots stand on. | `docs/research/notes/coin_record_dates.md` |
| 21 | **Terms of the source of the DAX minute bars** (added 30 Dec 2026) | The site terms of Dukascopy forbid access by programs and building a database; they do not name the data feed the set came from, and the installed package presents itself as a browser. Nothing more is loaded from there. Whether the set stays in use is the owner's decision. | `docs/research/center/departments/masters/rounds/masters-r05.md` |
| 22 | **Large companies that fall on bad results: a question for the years from 2022 on** (added 31 Dec 2026) | One look on 2017 to 2021 stopped the rule for all shares (`mo_results_auction_short`). Among the S&P 500 and Nasdaq-100 alone the lead was 50 to 62 bp a case after cost, above zero in all five years, but that row is one of 16 seen afterwards and no result. The years from 2022 on (1,625 cases, unread) would show half of it in 62 to 74 of 100 cases. They need the official NYSE auctions from 2022 on: the owner would start the loading program once with his Alpaca key, as on 28 December. Then a new idea with its own plan and one read. | `docs/research/center/departments/momentum/rounds/momentum-r08.md` |
| 23 | **Shares of a foreign market** (added 1 Jan 2027) | Never tested here, and most exchanges bar programs from their files (Brazil and India by their terms). Two ways are the owner's alone: a letter to B3 (Brazil) asking for permission to read the yearly files by program for private research, or bought prices of one foreign market with its vanished companies. Not urgent. | `docs/research/center/departments/momentum/rounds/momentum-r11.md` |
| 24 | **Gains that are handed out per head** (added 1 Jan 2027) | Three small gains which large money cannot take, because a rule counts people: tenders that serve holders of under 100 shares first, reverse splits that round a fraction up to a whole share (by guess one to three thousand dollars a year together), and one lot of new shares per head in Hong Kong (at most about 3,800 dollars in 2025 by one source, two good years). The first two could be counted free of charge, if the owner allows a contact address in requests to sec.gov (its rule for programs); the third needs an account in Hong Kong and a file of listings. The owner decides; nothing is started before. | `docs/research/center/departments/models/rounds/models-r11.md` **Decided by the owner, 2 January 2027: no contact address is given to sec.gov, and no made-up one is entered either (head). So the two US gains rest; only Hong Kong is open.** |

**Housekeeping by the owner, 24 Dec 2026 (evening). The table above is kept as the record; these rulings override it.**

- **Closed:** 10 (intraday strategies: the minute data arrived and five tests ran), 13 (`orb_in_play` second
  version: not wanted, and measured morning spreads are wider than assumed), 14 (done), 16 (the site is private
  since 24 Dec). Of `DECISION.md` section 7: item 1 (Cboe data released and run) and item 5 (interim data source:
  answered by the Databento and Alpaca archives).
- **Closed here because the data-layer optimisation session covers them:** 11 (reused tickers), 12 (the bench's
  `--check`), 15 (faults in the daily store; the Alpaca daily archive showed the old store wrong on about 60,000
  stock-days, see `docs/research/next-level/data/alpaca_daily.md`). If that session drops one, it comes back here.
  **Done the same evening:** 11: `quantdesk/us_panel.py` keeps one company per column and ends a series with its last
  trade, and the store refuses another company's prices under a known symbol. The effect on `earn_reaction` and
  `pre_announce` is not measured; that is part of the reruns. **11 measured, 25 Dec (reruns, wave 2):** 0.02 points a
  year for `earn_reaction`, 0.8 for `pre_announce`'s one-year cell; no verdict changes. 12: `scripts/nl/bench/rehearse.py` runs the real reader code
  under the locked rules on made-up prices, `reader.py` is the shared command line of a read. 15: MTCH and SW are corrected
  in `config/price_corrections.yaml`; FOX and FOXA needed nothing (the returns are right, the vendors only disagree on
  which of two traded shares carried the symbol for five days). 18: the panel keeps the three moves of March 2020 as
  real (MRO -47%, WPX -46%, CHK +96%); the old tests that used R2 are still to be checked in the reruns.
  **18 checked (`docs/research/notes/r2_check.md`):** no verdict changes; SBNY on 29 March 2023 is very likely a fourth
  wrong day, and the delisted set books the DISCA/DISCK split of August 2014 a day early.
- **8 (broker and markets for live trading from Germany): not needed now, and not a condition for any test.** Tests
  may use instruments regardless of whether the owner can trade them from Germany today.
- **Reruns:** once the optimisation session has finished, the strategies that have run and look promising are
  rerun on the new data (the standing rule below; open point 1 is part of it).
- Still open and waiting for the owner: 2, 3, 4, 5, 6, 7, 9, 17.

### State of the open points on 27 Dec 2026

| # | State |
|---|---|
| 1 | Done for the four momentum records (reruns, wave 1). Years before 2016 stay untested |
| 2 to 5 | Open; the owner decides. For 2 and 3 the strategy search made in-sample screens and a draft (`search/PORTFOLIO_DRAFT.md`); no test was started |
| 6 | Log fields done. Open: the IBS check that mixes timing with feed error |
| 7 | Open: owner decision |
| 8 | Not needed now; no condition for a test |
| 9 | Open. Learned weights, the chart engine (stocks, then coins) and learned models (small and mid caps, then coins) have been tried. On coins three models rank one day ahead and still lose money |
| 10 to 16 | Closed or done (rulings above). 11 is measured: 0.02 points a year for `earn_reaction`, 0.8 for `pre_announce` |
| 17 | Not started; four maps are done. The owner decides |
| 18 | Done: checked, no verdict changes (`docs/research/notes/r2_check.md`) |
| 19 | Open, left as it is by the owner's decision of 29 December 2026; to be taken up with the next clean-up or check of the data layer |
| 20 | Open, found on 30 December 2026: for the owner after his return |
| 21 | Open, found on 30 December 2026: for the owner after his return |
| 22 | Put aside by the owner on 31 December 2026 (he expects a smaller effect among large companies). The rule for all shares was then read on 2022 to 2026 on his order and lost 18% a year (`mo_results_auction_short_later`); the head advises to leave this one |
| 23, 24 | Open, found on 1 January 2027: for the owner after his return |

Closed, not open points: small-cap quality, futures trend and carry (accepted verdicts); option selling, the VIX
roll, carry through funds, overnight and calendar effects (explored and not continued). Parked behind its two
gates: closed-end fund discounts.

## Four follow-up tests (finished, on main)

`tech_momentum` (technical momentum on three time frames), `risk_layer` (common risk rules with stop-losses),
`trend_restart` (buying an uptrend again after a correction) and `pairs_vecm` (stock pairs after a published
thesis) were pre-registered and run on 22 Dec in another session. **All four are Tier C.** Register rows, frozen
files and results are on main (pull request 31): `docs/research/next-level/results/`, `docs/research/technical/`,
`docs/research/restart/`. The files of `pairs_vecm` were published on main the same day. These four
results close four rules, not the area: the owner keeps momentum and technical work open. What a more
sophisticated next test has to bring is in `docs/research/KNOWLEDGE_BASE.md`, section "Method ladder".

## Documentation and knowledge base (22 Dec, evening)

Done on the branch `docs/homepage-knowledge-base`: an audit of the documents
(`docs/research/AUDIT-2026-12-22.md`), the history of the research direction (`docs/research/HISTORY.md`), the
knowledge base of every tested or considered hypothesis (`docs/research/knowledge_base.yaml`,
`docs/research/KNOWLEDGE_BASE.md`) and a new README. **Rule from now on: a result is not finished until its
knowledge-base entry exists** (`PROTOCOL.md`, amendment A12).

## Open decisions for the owner

See `DECISION.md` section 7 (item 1 is settled: the Cboe data was released and the rerun is done). Added since:

- The second-round proposals: `docs/research/lines/high_return/PROPOSAL.md`, section 9 (seven decisions). The
  learned-weights test would start open points 1 and 9; the combined book is open point 3.
- The high-beta proposals: `docs/research/lines/high_beta/PROPOSAL.md`, section 9 (seven decisions). P2 would start
  open point 1, P1 needs open point 8 first, and a shadow book for P2 touches open point 7.

- The three group verdicts (`smallcap_quality`, `futures_trend_carry`, `cef_discounts`): accepted on 22 Dec 2026.
- The current list is under "How to resume", "Waiting for the owner".
- The points the documentation audit left open (`docs/research/AUDIT-2026-12-22.md`, "Left for the owner").

## Standing rule: retest on better data (owner, 24 Dec 2026)

When a dataset is found or brought to a higher quality (above all when companies that left an index, were taken
over or failed get prices), the strategies whose records **beat or only narrowly trailed their benchmark** are run
again on the improved data, with the frozen rule and no new tuning. Each rerun is its own registered row and
knowledge-base note ("same rule, data with the dead names"), and says what changed against the first result.
Candidates today: the momentum books (`mom_rot_ndx100`, `mom_rot_sp500`, `mom_div`, `ndx_leaders`), the
sector-relative records (`sector_rel_resid_mom`, `sector_rel_high_leaders`), `earn_reaction`, and the
relative-strength line (`x_rs_onset_map` and what follows it). Rules without a gross edge are not rerun. This
rule needs no further order from the owner; a new strategy idea still does.

### Reruns, wave 1 (24 Dec 2026)

- `mom_rot_ndx100`, `mom_rot_sp500`, `mom_div`: unchanged with the dead names (+0.5, +0.0, -0.4 points a year).
- `ndx_leaders`: open, between better and unchanged (+1.6 points, within chance; depends on the delisting table).
- "Missing dead names flattered the record" is falsified for all four, only for the windows from 2016-2018 on.
- No tier or paper change. Details: `docs/research/next-level/results/reruns_wave1/RESULT.md`.

One trial added by hand to each parent's line count (the register rows carry candidate reruns_wave1, hypothesis
<parent>_d1).

### Reruns, wave 2 (25 Dec 2026)

- `sector_rel_resid_mom`, `sector_rel_high_leaders`: open (-0.6 and -1.0 points a year; flattered under `flat_30`).
- `earn_reaction`: unchanged; the reused-ticker fault is 0.02 points a year.
- `pre_announce`: unchanged in the headline cell; the fault is 0.8 points, above the stated "at most about 0.5".
- Both earnings books still trail equal weight and SPY; both sector rules still trail SPY.
- No tier or paper change. Details: `docs/research/next-level/results/reruns_wave2/RESULT.md`.

### Reruns, wave 3 (31 Dec 2026, research center `momentum-r09`)

- Seven momentum records on the bought prices with every company, S&P 500 from 1999, Nasdaq-100 from 2007, to 2021.
- `mom_rot_sp500` and `mom_rot_ndx100`: weaker by 3 to 4 points a year to the summer of 2016, within chance. The others stand; cut at 2021 `mom_div` and `sector_rel_high_leaders` lose about 1.5 points.
- No form stands out. The five names of the S&P 500 made 19.1% a year on the month's last day and 13.4% over all days (SPY 7.9%).
- On the same old prices and not asked: `tech_momentum`, `ath_trend`, `trend_factor`, `turnover_continuation`, `same_month_stocks`. No tier or paper change. Details: `docs/research/next-level/results/reruns_wave3/RESULT.md`.

### Third relative-strength map on small and mid caps (24 Dec 2026)

- All five written-down tests are open; the onset claim is not shown (+3.4 points in 6 months, all of it from 2020).
- Six-month strength beyond momentum: +2.1 points, not confirmed (p 0.052).
- No re-estimation of settings beats the fixed values; five years cannot say how often to re-estimate.
- No strategy, no locked read. Details: `docs/research/next-level/results/x_rs_smid_map/SMID_MAP.md`.

### Fourth relative-strength map: one to four weeks, minute bars (25 Dec 2026)

- None of 135 cells passes; a stock that leads a leading sector does not go on leading over 5 to 21 sessions.
- How the lead was earned does not matter; minute bars add nothing. No book was run.
- Strong sectors did worse than weak ones over 21 sessions (-0.9 points): seen against the expected sign, not a finding.
- No locked read. Details: `docs/research/next-level/results/x_rs_short_map/SHORT_MAP.md`.

### Pairs in ranges (25 Dec 2026)

- `pairs_range` (tied pairs, parent `pairs_vecm`): none of ten tests passes; industry pairs -1.56 net excess Sharpe, -0.24 before costs.
- The owner's claim (pairs work in ranges) is not established: quiet-market trades lost less (p 0.16), the quiet book still loses.
- Forming pairs monthly is worse than yearly. Both routes to a locked read are closed; 2022 on stays unopened.
- Fifth failure of pairs: the line is closed for these data. Details: `docs/research/next-level/results/pairs_range/RESULT.md`.

### Learned models on small and mid caps, one and two weeks (25 Dec 2026)

- `x_rs_short_models` (trees, a large network, a transformer on half-hour bars; parent `x_rs_short_map`): none of twelve tests passes.
- All four models trail a ridge regression on the same numbers; their top tenths lose 0.24 to 0.41 points a week after costs.
- Half-hour bars and refitting quarterly or monthly add nothing. The line of learned models on this universe is closed.
- No rule proposed, no locked read. Details: `docs/research/next-level/results/x_rs_short_models/RESULT.md`.

### Chart patterns and the chart engine, stage 1 (25 Dec 2026)

- `chart_patterns`: none of the 86 tests about later prices passes (73 hand-written rules, 13 for networks and engine).
- The engine sees forming patterns better than plain numbers do, in all four groups (geometry, not prices); early does not beat waiting.
- Volume, candles, price levels: nothing shown. The direction of a break is forecast well, but not better than from plain numbers, and does not pay.
- No book, no rule, no locked read. Stage 2 only on the owner's word (`docs/research/lines/high_return/notes/11_chart_engine_stage2.md`).
- Found on the way: `ext/us_panel` marks almost every stock as `suspect` on 12 Aug 2019 and 9, 12, 16, 18 March 2020, real market-wide
  moves. It affects every test on that panel; small here. Not changed; the owner decides whether the flag is revised.
- Details and viewer: `docs/research/next-level/results/chart_patterns/CHART_PATTERNS.md`.

### Crypto programme (27 Dec 2026)

- `crypto_map`: one of 154 price tests passes, narrowly (coins held only above their price of 28 days ago: 24% a year, largest loss 35%). No drawdown rule, nothing up to four hours.
- `crypto_models`: trees, network and mix rank coins one day ahead and pass their plan. The books still lost 11% to 14% a year, and double costs take the gain.
- `crypto_engine`: patterns are seen coming, none of 52 price tests passes. The line of chart patterns rests.
- No tier, no proposal, no read of 2025 and 2026. Overview: `docs/research/lines/crypto/PROGRAMME.md`, section 13.
- The code fixes that waited for the runs are applied. A new version of any of the three needs a new noise check: `docs/research/lines/crypto/pending/README.md`.
- Open in the code: made-up markets have no token swap; the models' run needs 15 GB.

### Strategy search (26 and 27 Dec 2026)

- Counted on 28 Dec 2026 (end of the search): about 370 ideas computed and about 70 listed only (the catalogue's own count of
  distinct ideas; its table has 84 rows, many grouping several ideas), 9,000 rows in the 23 files
  `scripts/research/search/*/trials.csv` (summed; not 9,000 independent looks). Development years only. One entry per area in the
  knowledge base (`search_*`). Catalogue: `docs/research/lines/high_return/search/CATALOGUE.md`.
- What is left: filtered momentum, the Treasury calendar, newsy months, the breadth washout, a low-risk book of small companies, January in mid caps, a loss limiter on coins.
- At 27 Dec: portfolio A made 14.5% a year with a loss of 19% in 2008 to 2021. Expected are about 4 points above T-bills, less than the S&P 500 (5.4) and 60/40 (4.8).
- Nothing is pre-registered or live.

### Chart engine, second version, stage 1 (27 Dec 2026)

- 69% of its fresh calls are clean to a strict reader, against 29% of the first version's. Nine of 19 kinds reach the target.
- Random charts show as many patterns as real ones. Nothing is said about later prices.

### Chart engine, second version, stage 2 (28 Dec 2026)

- Recognition holds: 106 of 114 calls right in the owner's second round. None of nine tests on later prices is in the set;
  a reading aid without a direction. No book, no rule, no read of 2025 and 2026.
- The models stage (`crypto_engine2_models`) is pending: noise check running on 28 Dec, nothing to report yet.
- Details: `docs/research/next-level/results/crypto_engine2/CRYPTO_ENGINE2.md`; state and open points: `docs/HANDOVER.md`.
