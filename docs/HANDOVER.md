# Handover: the state of the desk on 28 December 2026

For a new session without memory of the last three days. Read `CLAUDE.md` first, then this page, then what it points to.

## Two sessions at once (from 28 December, about 11:00): read this before you touch anything

The owner works with a **second session on a new strategy** while the session that wrote this page (below: *the engine session*) finishes the chart engine's model stage. Both may work at the same time under these rules. This section is removed by the engine session when it has merged its last piece; while it stands, it holds.

**What the engine session still does (expected until the evening of 28 December)**

1. Noise check of the model stage (running, 8 processes, started 09:28, about 3 hours), then the freeze of `crypto_engine2_models`, its recognition stage, its run (30 to 45 minutes), an independent recomputation and the result page.
2. A last pull request from `research/chart-engine2` into `main` with that result. Everything else of 26 to 28 December is merged to `main` before (first pull request of 28 December).

**The engine session's ground: do not edit, move or delete**

| | |
|---|---|
| Worktree | `.claude/worktrees/determined-lovelace-e779e9`, branch `research/chart-engine2`. Do not check that branch out anywhere else, do not push to it |
| Code and settings that a running check hashes (an edit voids hours of work) | `scripts/nl/tests_crypto_engine2/`, `scripts/nl/tests_crypto_engine2_models/`, `scripts/nl/crypto_base/`, `scripts/nl/tests_crypto_map/`, `config/research/crypto_engine2*.yaml`, `config/research/crypto_base.yaml`, `config/research/crypto_map.yaml` |
| Plans and pages | `docs/research/next-level/prereg/crypto_engine2*.md`, `docs/research/lines/crypto/engine2/`, `docs/research/next-level/results/crypto_engine2*/`, `tests/test_crypto_engine2*.py` |
| Store | `nl_results/crypto_engine2/` (the owner's marks, weights, noise checks). Read nothing there: the marks are behind a gate |
| This page | the engine session updates it at its last merge; add to "Open points" if you must, change nothing else |

If a shared module really has to change (for example `scripts/nl/bench/`), wait until this section is gone, or tell the owner.

**The second session's ground**

- An **own worktree and branch cut from `main`** after the first pull request of 28 December is merged (`git fetch && git log origin/main` must show the handover page). New code in an own folder (`scripts/nl/tests_<id>/` or `scripts/research/<area>/`), own settings file `config/research/<family>.yaml`, own plan `prereg/<id>.md`.
- **Files both sessions append to** (`docs/research/next-level/prereg/frozen.csv`, `registry.csv`, `locked_reads.csv`, `docs/research/knowledge_base.yaml`, `CHANGELOG.md`, `docs/WORKPLAN.md`): add your lines only at the end or in your own section, never reorder or reformat. Whoever merges second takes `main` in first, keeps both sides' lines, and runs `python scripts/knowledge_base.py render` again (`docs/research/KNOWLEDGE_BASE.md` is generated: on a conflict, render anew instead of merging by hand).
- Freeze **your plan only** (`prereg.freeze('<id>', 'HEAD')`), never `freeze-all`: it would freeze the model stage's plan before its noise check is in.
- **The laptop is shared** (M1 Max, 32 GB). Until the engine session is done: at most 4 processes and 10 GB for your runs, no training on the graphics chip, nothing that fills the disk (about 119 GB free). Stop only processes you started; `run_models.py` and `run_engine2.py` processes belong to the engine session.
- Crypto 2025 and 2026 and stocks and funds from 2022-01-03 are locked as for everyone (rules below). The chart engine, its networks and anything using the owner's marks are not your topic.
- Before you propose a test, search the knowledge base and the catalogue of the search (below): about 370 ideas were tried in three days, most of them without success.

## The answer

- **No strategy has passed the desk's bar, and none is proposed as a source of extra return.** The one thing that held in many
  markets is a market trend filter as *loss reduction*; on a European small-company fund it did not hold in the locked years.
- **Six paper books and the site run without anyone** ([`HOSTING.md`](HOSTING.md)). No paper book changes without the owner's explicit yes.
- **One run was still open on 28 December:** the noise check of the chart engine's model stage (below).
- **The owner was asked what he still needs before plans for the surviving search candidates are written.** No answer is on record. Ask him.

## Where things are

| What | Where |
|---|---|
| Work of 26 to 28 December | branch `research/chart-engine2`, to be merged into `main` by the lead on 28 December; check `git log main` |
| Price store | `data/store/` of the **main checkout** (never committed). A worktree does not have it: set `QUANTDESK_STORE` ([`DATA.md`](DATA.md), "The local data store") |
| Licensed series for the site | private repository `quantdesk-private`, local clone `data/store/private_site`; set `QUANTDESK_PRIVATE_REPO` |
| Plans, frozen before a run | [`research/next-level/prereg/`](research/next-level/prereg/), list `frozen.csv` |
| Results | [`research/next-level/results/`](research/next-level/results/) |
| Trial register, locked reads | `research/next-level/registry.csv`, [`locked_reads.csv`](research/next-level/locked_reads.csv) |
| Run files of the chart engine (marks, weights, charts) | store, `nl_results/crypto_engine2/`, never in git |

| If you want | Read |
|---|---|
| The direction of the research and verdicts to 22 December | [`research/department-review-2026-12/DECISION.md`](research/department-review-2026-12/DECISION.md) |
| Status, parked points, the retest rule | [`WORKPLAN.md`](WORKPLAN.md) |
| Whether an idea was tried before | [`research/KNOWLEDGE_BASE.md`](research/KNOWLEDGE_BASE.md), `python scripts/knowledge_base.py find <words>` |
| Every idea of the strategy search with its latest status | [`search/CATALOGUE.md`](research/lines/high_return/search/CATALOGUE.md) |
| What the owner was offered at the end of the search | [`search/PORTFOLIO_PROPOSAL.md`](research/lines/high_return/search/PORTFOLIO_PROPOSAL.md) |
| The rules of a test | [`research/next-level/PROTOCOL.md`](research/next-level/PROTOCOL.md), [`RESULTS.md`](RESULTS.md) |
| The crypto work | [`research/lines/crypto/PROGRAMME.md`](research/lines/crypto/PROGRAMME.md), section 13 |

Where the catalogue and an area file disagree, the catalogue's row is the latest word (its section "For the next reader").

## What was done, 26 to 28 December

### Strategy search (in-sample screening, development years only)

| Page | Outcome |
|---|---|
| [`CATALOGUE.md`](research/lines/high_return/search/CATALOGUE.md) | about 370 ideas computed and about 70 listed only; 9,000 rows in 23 trial logs. No strategy proven. The trend filter holds as loss reduction |
| [`PORTFOLIO_PROPOSAL.md`](research/lines/high_return/search/PORTFOLIO_PROPOSAL.md) | three portfolios, nothing live or pre-registered; each expected to earn somewhat less than the index with much smaller losses. Addendum of 28 December: the filter is not supported for the European half of portfolio 3 |
| [`areas/`](research/lines/high_return/search/areas/) | 23 area files; code and trial logs in `scripts/research/search/` |
| [`UNTESTED.md`](research/lines/high_return/search/UNTESTED.md) | map of data and families not covered, as of 27 December |
| [`SECOND_LOOKS.md`](research/lines/high_return/search/SECOND_LOOKS.md) | eight finds checked again: three held in smaller or less certain form, four weakened. One of the three (VIX cover) was later dropped on real futures (catalogue) |
| [`DATA_SCOUT.md`](research/lines/high_return/search/DATA_SCOUT.md), [`DATA_US_HISTORY.md`](research/lines/high_return/search/DATA_US_HISTORY.md) | largest gap: US stocks with dead companies before 2016. Sharadar (USD 499 a year) or QuantConnect's cloud (free, needs an account of the owner) |
| [`PORTFOLIO_DRAFT.md`](research/lines/high_return/search/PORTFOLIO_DRAFT.md) | the earlier draft, superseded |

### Trend toolkit

[`trend_toolkit/RESULTS.md`](research/lines/high_return/trend_toolkit/RESULTS.md) (in-sample to 2021, 53 tools, 30 markets): faster trend
tools avoid clearly more of large falls than the present filter; more return is not shown for any tool, and since 2010 none of the 48
selectable tools beat staying invested. The rule's pick was Page-Hinkley.

### Locked reads ordered by the owner

| Read | Outcome |
|---|---|
| [`europe_momentum_oos`](research/next-level/results/europe_momentum_oos/RESULT.md), Europe's smaller-company winners, January 2022 to October 2026 | **not shown**: +2.0 points a year before costs (-4.4 to +8.4), p 0.27; below that after costs |
| [`europe_smallcap_filter`](research/next-level/results/europe_smallcap_filter/RESULT.md), trend filter on a European small-company fund, January 2022 to November 2026 | **against**: +2.2% a year, largest loss -31.3%, held +3.5% and -32.6%. Page-Hinkley against, Kalman not shown |

### Crypto programme (Binance coins to 2024)

| Result | Outcome |
|---|---|
| [`crypto_map`](research/next-level/results/crypto_map/CRYPTO_MAP.md) | 1 of 154 price tests passes, narrowly: coins held only above their price of 28 days ago, 24% a year with a largest loss of 35% (Bitcoin 30%, 81%), 2018 to 2024 |
| [`crypto_models`](research/next-level/results/crypto_models/CRYPTO_MODELS.md) | three models rank coins one day ahead; their long-only books lost 11% to 14% a year |
| [`crypto_engine`](research/next-level/results/crypto_engine/CRYPTO_ENGINE.md) | patterns are seen coming; 0 of 52 price tests pass |

### Chart engine, second version

| Page in [`research/lines/crypto/engine2/`](research/lines/crypto/engine2/) | Outcome |
|---|---|
| [`AUDIT.md`](research/lines/crypto/engine2/AUDIT.md) | 28% of the first engine's patterns are accepted by a strict reader |
| [`DESIGN.md`](research/lines/crypto/engine2/DESIGN.md) | design: rules propose, a checklist judges, a small model ranks |
| [`STAGE1.md`](research/lines/crypto/engine2/STAGE1.md) | 69% of fresh calls clean, against 29% for the first version; random charts show as many patterns |
| [`MARKS1.md`](research/lines/crypto/engine2/MARKS1.md) | owner's first 240 marks: a real pattern in 86% of calls, right name in 79%; rules changed after |
| [`CONTEXT.md`](research/lines/crypto/engine2/CONTEXT.md) | his belief that the impulse before a pattern decides the side: not shown in general; descriptive only |
| [`STAGE2_READY.md`](research/lines/crypto/engine2/STAGE2_READY.md) | the state before the run (noise check passed after M3 was dropped) |
| Result [`CRYPTO_ENGINE2.md`](research/next-level/results/crypto_engine2/CRYPTO_ENGINE2.md) | recognition passed (106 of 114); none of nine tests on later prices is in the set; no trade pays. A reading aid without a direction |

**Model stage** ([`MODELS_READY.md`](research/lines/crypto/engine2/MODELS_READY.md), plan
[`crypto_engine2_models.md`](research/next-level/prereg/crypto_engine2_models.md)): noise check running on 28 December; result page to
follow: see `research/next-level/results/crypto_engine2_models/` if it exists. Stage 2 was run before this plan was frozen, against the
planned order (MODELS_READY.md). An edit of a code module named in the plan voids its noise check.

## Rules a new session must respect

| Rule | Source |
|---|---|
| Locked periods: US and EU stocks and funds from 3 January 2022, coins from 1 January 2025. Spent reads are listed in `locked_reads.csv` | owner |
| Many earlier tests have read 2022 on for their own rules (`locked_reads.csv`; PROTOCOL section 1 calls it semi-out-of-sample for several families). Never call it untouched without checking there and in the knowledge base, section 4 | PROTOCOL.md |
| The lead may decide when a candidate deserves a locked read: frozen plan pushed first, one read, report to the owner after | owner |
| Lag 1 is the headline (signal to t-1, fill at the close of t); lag 0 is a labelled upper bound | CLAUDE.md, RESULTS.md |
| Search the knowledge base before proposing a test; a result is not finished without its entry | CLAUDE.md, PROTOCOL A12 |
| Do not start an open point, a pre-registration or a new research area unasked | CLAUDE.md, WORKPLAN.md |
| Every looked-at configuration gets a row in the trial register; the bar (sections 3 to 6 of the protocol) changes only by dated amendment | PROTOCOL.md |
| When data gains quality, rerun the frozen rules that beat or narrowly trailed their benchmark | WORKPLAN.md, "Standing rule" |
| Never `freeze-all` | lead |
| Paper-book changes need the owner's explicit yes | owner |
| The repository is public: no licensed or purchased prices, no keys, no private values in workflow logs | CLAUDE.md |
| Existing data sets are never deleted | owner |
| The owner buys no data for now | owner |
| Tradability from Germany is not a condition of any test | owner, WORKPLAN.md |
| Do not ask the owner for another chart-marking round for now. His marks serve recognition only, never a claim about forecasts or money | owner |
| Parameters in `config/`, not in code. Before pushing: `ruff check . && pytest -q && python -m quantdesk.pipeline --source synthetic`; a line in `CHANGELOG.md` for user-visible changes | CLAUDE.md |

Some pages predate the last events and say otherwise: the proposal still ranks a second marking round and speaks of one read used; the
catalogue lists the stage 2 plan as "drafted, not frozen". The round has been marked, two reads of the search are used, and stage 2 has run.

## Open points

| What | Where | Who decides or acts |
|---|---|---|
| Guard for the minute-archive loader: stock bars only for index members of the day (proposed text, not entered) | [`notes/minute_archive_hindsight.md`](research/notes/minute_archive_hindsight.md), section 5 | owner |
| Re-pull minute bars for former members. The note names seven without bars (CHK, DO, ESV, FTR, LM, MNK, WCG) and its repair list adds DLPH, so eight names | same note, sections 2 and 5 | lead; needs network and keys |
| Two false falls in `us_panel`: TEGNA 1 June 2017 (not marked), WestRock 16 May 2016 (marked) | catalogue, "Data faults"; `search/areas/exits.md` | lead |
| Closing volume in `us_panel` may be counted twice (inferred, not verified) | catalogue, "Data faults"; `search/areas/pressure.md` | lead: verify first |
| The owner "still needs something" before plans for the surviving search candidates; what is not known | proposal, "Eine Frage an dich" | **ask the owner** |
| Should the chart engine also be tested on US daily shares? His model case (symmetrical triangle after a fall, D4) had 95 cases on coins, the floor is 100. Unanswered | [`CRYPTO_ENGINE2.md`](research/next-level/results/crypto_engine2/CRYPTO_ENGINE2.md) | owner |
| Data terms: DefiLlama allows personal, non-commercial use through its API only; the OECD terms page refused automated reading (403) | `search/DATA_SCOUT.md`; `search/areas/portfolio.md` | owner or lead, before use |
| Check the paper `trade_log` and `exec_log` after the rebalance of 31 December 2026 | [`PAPER_WORKFLOW.md`](PAPER_WORKFLOW.md), "Execution log" | lead |
| The nightly check task is paused; proposals wait in `.claude/nightly/INBOX.md` of the main checkout until the owner says ship | owner's setting | owner |
| Flaws of stage 2: D3 could not have passed (too few shuffled cases); the frozen plan's status line still says "Not frozen" | `CRYPTO_ENGINE2.md`, note on D3 and remark 1 | lead |
| Model stage: finish the noise check, freeze, run, write the result and the knowledge-base entry | `MODELS_READY.md` | lead |
| Second session, 28 December: `coin_neutral` read once, coins of 2025 and 2026 are spent. **The owner calls the coin trend long and short his "first success, kept under observation"** (0.81 in the read, not proven, Tier C). He can trade perpetuals. Open: at which fee, and whether it shall run as a paper book (needs his explicit yes). Rule unchanged from 22 December 2026 on | [`coin_neutral/RESULT.md`](research/next-level/results/coin_neutral/RESULT.md) | owner |
| Second session, 28 December: `coin_premia` read once, Coinbase, Upbit and Binance spot of 2025 and 2026 are spent. American demand between coins made 1.07 (p 0.055, not shown), but its score hardly ranks the coins any more (0.070 in 2021, 0.003 in 2026): a weak candidate. Spot against perpetual failed. Fees looked up: 4.5 to 6 bp a side at the common exchanges, 20 to 25 at two simple products (table in the result). Open: which exchange the owner uses, and whether either shall run as a paper book | [`coin_premia/RESULT.md`](research/next-level/results/coin_premia/RESULT.md) | owner |
| **Second paper platform, waiting for the owner:** he looks into accounts of his own. Findings of 28 December: Binance and Bybit have the best demo for perpetuals (570 and 950 contracts, prices close to the live market); eToro is out (the owner tried its Agent Portfolio on 28 December and could not tell or set that it uses demo money only); Trading 212 has a demo for stocks with a fixed key, not tried; Interactive Brokers needs a running gateway, Saxo's simulation has no prices. Whether GitHub's servers may call the coin exchanges is not tested. **To be run on paper then, after his explicit yes:** (1) coin trend, rule of `coin_neutral` `trend` unchanged, four decisions a day; (2) best three S&P 500 stocks of the past half year held half a year (`best_stock`), which could also run at Alpaca. American demand between coins: only if he asks, its signal faded | [`coin_neutral/RESULT.md`](research/next-level/results/coin_neutral/RESULT.md), [`best_stock/RESULT.md`](research/next-level/results/best_stock/RESULT.md) | owner |
| `best_stock`: best three S&P 500 stocks of the past half year held for half a year led in every starting month since 2015 (t 1.84 over 2001 to 2026, largest loss 71%, picked among 100 cells): worth watching, not proven | [`best_stock/RESULT.md`](research/next-level/results/best_stock/RESULT.md) | owner |
| Selling volatility on coins is closed: nothing left in 2025 and 2026 on real trades (`coin_options`). Prediction markets: Kalshi's agreement forbids collecting data; other sources not looked at | [`coin_options/RESULT.md`](research/next-level/results/coin_options/RESULT.md), [`notes/volatility_scout.md`](research/notes/volatility_scout.md) | none |
| Older parked points (drawdown rules, two-part book, stop rules of paper books and others) | `WORKPLAN.md`, "Open points" | owner |

## Lessons that matter next

From [`KNOWLEDGE_BASE.md`](research/KNOWLEDGE_BASE.md), section 3.

| No. | Lesson |
|---|---|
| 21 | A price jump after a short halt may be a change of the unit (token swaps): scan first |
| 22 | A noise check cannot see a fault in the data: also have someone recompute with own code |
| 23 | Run the whole path once with no find at all |
| 24 | "Better than X" can mean "trades less than X": ask for a lead before costs too |
| 25 | Better than its group is not making money: state return, largest loss and double costs |
| 26 | Recognising a pattern and earning on it are two claims |
| 27 | A narrow pass can hang on one month |
| 28 | A wide search finds the best of many settings: quote the middle one |
| 29 | In a diagnosis compare like with like |
| 30 | A filter that looked like cheap insurance 2000 to 2021 saved nothing in 2022 |
