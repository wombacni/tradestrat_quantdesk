# Handover: the state of the desk on 28 December 2026

For a new session without memory of the last three days. Read `CLAUDE.md` first, then this page, then what it points to.

**A new research center session begins with [`HANDOVER_RESEARCH_CENTER.md`](HANDOVER_RESEARCH_CENTER.md)** (30 December 2026): the owner's order for the week to 6 January, what the head decides alone, data, limits, the coin depot.

## Two sessions at once: the engine session finished on 28 December (evening)

Until the evening of 28 December a section stood here that kept a second session off the chart engine's code while its checks ran. **Both stages have run and are merged; the ground is free.** What stays from it:

- Files several sessions append to (`prereg/frozen.csv`, `registry.csv`, `locked_reads.csv`, `knowledge_base.yaml`, `CHANGELOG.md`, `WORKPLAN.md`): add at the end or in your own section; whoever merges second takes `main` in first, keeps both sides' lines and runs `python scripts/knowledge_base.py render` (the tables in `KNOWLEDGE_BASE.md` are generated; lessons are numbered by hand, so check for a number used twice).
- Freeze your plan only, never `freeze-all`.
- Stop only processes you started; the laptop (M1 Max, 32 GB) may be shared.
- The owner's marks in the store (`nl_results/crypto_engine2/mark*/`) are for recognition only and are opened only through the stage's own gated functions.

## The research center, night of 28 to 29 December 2026

The owner sleeps and has asked the head to go on alone; no question to him before the morning. Two departments at a time from now on (his word). State of the rounds: `research/center/state.yaml`; every round page ends with the head's feedback.

| Round | State |
|---|---|
| `momentum-r01` | closed, not decidable: the best three S&P 500 stocks led over nearly every span to 2021 (15.1% against 8.7% a year, largest loss 71%), luck not excluded; **the lead is gone on full data, see `momentum-r03`** |
| `models-r01` | closed: hold all look-backs instead of picking last decade's best (`ml_setting_persistence`) |
| `masters-r01` | closed without a test: no published rule of a known investor still promises a high return |
| `crypto-r01` | `America` cannot be refined on the past, a market filter on it is no use, its forward plan is frozen (looks after 2027 and 2030); `cr_fall_goes_on` stopped in development (2024 lost money, three collapses made the gain); **closed 29 December** |
| `models-r02` | **The first `promising`.** `ml_coin_week_rank`, a learned week-ahead ranking of coins, missed its gate in the first form; the owner wanted it studied further. Version 2, fully paid and without a loan, was read once on 2025 and 2026: **CONFIRMED, 21.9% a year after costs, largest loss 11.1%, p 0.017**; recomputed by a second person, attacked by a fresh skeptic, no error. A thin yes, Tier C: three coins bring more than half, the learning is not shown, to reckon with 7 to 8% a year. **closed 29 December** |
| `events_flow-r01` | short after bad results dropped; `ef_gap_auction` (opening auction against overnight gaps) frozen at `ffd6b09d`, run once on 2017 to 2021: loses before and after costs (net -13.4 bp a day, all five conditions missed; -12% a year in the plan's form, -6.1% fully paid). Attacked and recomputed; 2022 on stays closed; **closed 29 December** |
| `cross_asset-r01` | seven ideas for a rule across markets that earns, none decidable; best was shorting coins newly listed in Korea (99 separate cases, a coin toss); **closed 29 December**. Review of the first cycle: `research/center/CYCLES.md` |
| `crypto-r02` | five cards; one goes to a pre-registered test: shorting a new Binance perpetual from day 2 to 9 against the ten most traded (`cr_new_perp_short`). Read once: +0.14% a case after costs, largest loss 59%, NOT SHOWN; **closed 29 December**. `cr_climax_short` withdrawn before any figure: costs take four fifths |
| `momentum-r02` | strength one can buy, above all industries: five cards, none decidable, no test; **closed 29 December**, the department rests |
| `events_flow-r02` | forced sellers over weeks: five cards, none leaves enough after costs or can be decided, no test; **closed 29 December**, the department rests |
| `masters-r02` | following the traders with the best public record on GMX (`ma_gmx_follow`): read once, **AGAINST**, -33% a year in 2025 and 2026, largest loss 75%; two ideas on Hyperliquid closed with it; **closed 29 December**, the department rests. Review of the second cycle: `research/center/CYCLES.md` |
| `cross_asset-r02` | new kinds of data: **daily holdings of all accounts on Hyperliquid** found, proved and loaded (`ext/ca_hl_accounts`, locked, unread); football club coins before a match fell in the attack (`ca_club_coins`); **closed 29 December** |
| `crypto-r03` | funding between Hyperliquid and Binance: 18% a year in late 2023, 3 to 4% now, about a T-bill; closed without a test although its bar was cleared, because the bar was wrong; **closed 29 December** |
| `models-r03` | the confirmed coin ranking on days to come: simulated depot "Coins ranked a week ahead" (10,000 dollars, decisions from 30 December 2026, daily job in the private repository, `docs/COIN_RANK_DEPOT.md`); plan of the looks after 2027 and 2028 frozen (`ml_coin_week_rank_forward`); **yearly fit starts by itself on the owner's laptop from 1 January** (LaunchAgent `quantdesk.coin-rank-january`, see `docs/HOSTING.md`); **closed 29 December** |
| `masters-r03` | on the owner's order: the 92 literature ideas never tested. 61 are answered by later tests or screens (now written into the entries), 27 stand, four need data; insider purchases in small companies stopped at the cost of trading (0.80% a round trip, bar 0.6%), no return looked at; **closed 29 December**, the department rests |
| `crypto-r04` | coins whose supply grows fast (`cr_dilution`), with Coin Metrics' data: the figure's large steps are mostly no releases, plain dilution (about 6% a year) would show in 20 of 100 cases; no test, no return looked at; **closed 29 December**, the department rests |
| `cross_asset-r03` | perpetuals on shares, gold and currencies, open at weekends: new ground, two-hour bars loaded and unread (`ext/ca_nonstock_perps`); betting against weekend moves (`ca_weekend_giveback`) stopped at the cost (0.47 or 0.51% a round trip, line 0.5%), no gain looked at; **closed 29 December**, look again from July 2027 |
| `crypto-r05` | against the crowd of small accounts on Hyperliquid, every account counted (`cr_crowd_heads`): measurable and new, but the days there are show even 22% a year in only 32 of 100 cases; unread; **closed 29 December**. Review of the third cycle: `research/center/CYCLES.md` |
| `models-r04` | can the confirmed coin ranking be widened? Not with other exchanges (too few coins), and not with the days it leaves a coin out: `ml_coin_week_rank_unranked` **stopped** in 2022 to 2024 (-9.0% a year, largest loss 42%), later years unread. The depot's fair expectation goes to about 6.5% a year; **the rule needs 25 coins, not 20** (31 to 35 in late December), plan of the looks amended; **closed 29 December** |
| `momentum-r03` | the bought US prices from 1998: panel built and recounted; **the best three of the past half year were flattered by missing companies** (`best_stock_d1`): 3.1 instead of 13.0% a year from June 2001 to 2014, 8.8 against 8.7% for SPY to 2021, largest loss 75%; **no longer Passed**; smaller companies rejected at the count; **closed 29 December** |

**The owner's words of that day that bind the center** (handbook, sections 4 to 8): new, profitable strategies first, high return, swing accepted, a largest loss up to 50% stops nothing (the number is the head's); fixed stakes, no leverage, no shared margin as the main form; his paper books are no subject unless he asks; Binance first for coins; sites that count use as consent may be read; at least 30 GB free on the laptop; usage limit read once an hour;
work on without questions unless it is grave: paid data, accounts, accepted terms, paper books, real money. He decided against rewriting the test plan (cross-validation in blocks, spread holdout years): only a small table by market phase for candidates that reach the last test.

**Answered by the owner on 29 December 2026:** free data offered for non-commercial use may be used for this private research (Coin Metrics, `cr_dilution`); Yahoo, Bitget and Kraken stay in use as they are, and so does Deribit (added the same day, after he was told that its terms allow personal use only and bar "systematic or automated data collection"). His reason: a private project, and prices are not uploaded or published as time series. The scout's findings on their terms stand as written (`cross_asset-r02_coins_other.md`). The simulated depot of the coin ranking: yes (29 December).

**Known and left as it is (owner, 29 December 2026):** the public repository does carry price series, the branch `market-cache` and `history/intraday/`. He was told and decided to change nothing now; it is open point 19 in [`WORKPLAN.md`](WORKPLAN.md) for the next clean-up or check of the data layer, details in [`DATA_LAYER.md`](DATA_LAYER.md), "Price series that are public".

**Good to know:** `~/.config/quantdesk/ca_hl_accounts.key` on the owner's laptop turns Hyperliquid addresses into private numbers. If it alone is lost, later days cannot be joined to the stored ones; then all days are loaded again from Amazon's open bucket with a new key (about 5 GB read), as long as the bucket keeps them. The laptop has no backup (Time Machine is not set up, 29 December 2026); the store (192 GB) lies only there.

**Outside the repository:** `quantdesk-private` holds a one-off job "Alpaca auctions" (28 December, done; it can load 2022 on if a read is ordered: the dates are fixed in `auctions_pull.py`). The fourth simulated book "Coin demand from America" runs since 28 December (built by the other session, `docs/DESK_ACCOUNT.md`).

## The answer

- **Five strategies are Passed, worth a live paper trade; none is proven** (29 December, the owner's new meaning of the word: [`PROTOCOL.md`](research/next-level/PROTOCOL.md), amendment A17; list, weak points and sources: `config/passed.yaml`): `ml_coin_week_rank_v2`, the trend book of `coin_neutral`,
  the America book of `coin_premia`, `multi_premium`, `ndx_gold_mix` (`best_stock` lost the word on 29 December: `best_stock_d1`). All but `multi_premium` and `ndx_gold_mix` run or start as simulated depots. The owner decided against a depot for `multi_premium` (29 December); one for `ndx_gold_mix` needs his yes.
  Only the market a strategy trades counts for the word; the last two came in when the owner corrected condition P5 that way.
- **No strategy has reached Tier A**, the measure of strong proof. The one thing that held in many
  markets is a market trend filter as *loss reduction*; on a European small-company fund it did not hold in the locked years.
- **Six paper books and the site run without anyone** ([`HOSTING.md`](HOSTING.md)). No paper book changes without the owner's explicit yes.
- **The chart engine's model stage has run (28 December):** none of its 15 forecast and money tests is shown, and the checklist stays the recogniser ([result](research/next-level/results/crypto_engine2_models/CRYPTO_ENGINE2_MODELS.md)).
- **The owner was asked what he still needs before plans for the surviving search candidates are written.** No answer is on record. Ask him.

## Where things are

| What | Where |
|---|---|
| **Research center**: departments of agents under a head of research, started with `/research-center` (set up 28 December; first rounds the same day) | handbook [`research/center/README.md`](research/center/README.md), state `research/center/state.yaml` |
| Work of 26 to 28 December | branch `research/chart-engine2`, to be merged into `main` by the lead on 28 December; check `git log main` |
| Price store | `data/store/` of the **main checkout** (never committed). A worktree does not have it: set `QUANTDESK_STORE` ([`DATA.md`](DATA.md), "The local data store") |
| Licensed series for the site | private repository `quantdesk-private`, local clone `data/store/private_site`; set `QUANTDESK_PRIVATE_REPO` |
| Plans, frozen before a run | [`research/next-level/prereg/`](research/next-level/prereg/), list `frozen.csv` |
| Results | [`research/next-level/results/`](research/next-level/results/) |
| Trial register, locked reads | `research/next-level/registry.csv`, [`locked_reads.csv`](research/next-level/locked_reads.csv) |
| Run files of the chart engine (marks, weights, charts) | store, `nl_results/crypto_engine2/`, never in git |

**How a result gets onto the site.** Everything in the knowledge base is on the site: Research, "Latest results" and "All
tests", with a page per test, the strategy search and all documents. It is built from `knowledge_base.yaml`, the catalogue and
`docs/` with every push to `main`, so a new result needs only its result page and its entry with a `plain` sentence
([`RESULTS.md`](RESULTS.md), "How a result gets onto the site"). Work on a branch is not on the site before it is merged.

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
[`crypto_engine2_models.md`](research/next-level/prereg/crypto_engine2_models.md)): frozen and run on 28 December after its second noise check passed. Result: [`CRYPTO_ENGINE2_MODELS.md`](research/next-level/results/crypto_engine2_models/CRYPTO_ENGINE2_MODELS.md): no model foretells more than the shape gives; the network agrees with the owner on 45% of 220 charts, the checklist on 83% (half of those charts were the checklist's own calls); R5 and R6 ("names breaks earlier") are won by the letter and do not hold at an equal chance level (lesson 36). Stage 2 was run before this plan was frozen, against the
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
| Viewer line "may become" (plan of the model stage): **ruled by the lead, 28 December: not built for now, and no percentage is shown.** The owner may ask for it | `CRYPTO_ENGINE2_MODELS.md`, last section | owner |
| Second session, 28 December: `coin_neutral` read once, coins of 2025 and 2026 are spent. **The owner calls the coin trend long and short his "first success, kept under observation"** (0.81 in the read, not proven, Tier C). He can trade perpetuals. Open: at which fee, and whether it shall run as a paper book (needs his explicit yes). Rule unchanged from 22 December 2026 on | [`coin_neutral/RESULT.md`](research/next-level/results/coin_neutral/RESULT.md) | owner |
| Second session, 28 December: `coin_premia` read once, Coinbase, Upbit and Binance spot of 2025 and 2026 are spent. American demand between coins made 1.07 (p 0.055, not shown), but its score hardly ranks the coins any more (0.070 in 2021, 0.003 in 2026): a weak candidate. Spot against perpetual failed. Fees looked up: 4.5 to 6 bp a side at the common exchanges, 20 to 25 at two simple products (table in the result). Open: which exchange the owner uses, and whether either shall run as a paper book | [`coin_premia/RESULT.md`](research/next-level/results/coin_premia/RESULT.md) | owner |
| **Our own paper account** runs since 28 December 2026 beside Alpaca, books from 22 December: best three stocks of the past half year, coin trend, the owner's own trades (his yes of 28 December). Both rules are unproven (Tier C); only the months to come count. Outside platforms are not needed: Binance and Bybit refuse GitHub's servers, eToro could not be confirmed as demo money, Interactive Brokers needs a running gateway | [`DESK_ACCOUNT.md`](DESK_ACCOUNT.md) | none |
| `best_stock`: best three S&P 500 stocks of the past half year: on full data only the index's money from June 2001 to 2021, largest loss 75%; its depot runs on (owner's word, 30 December 2026) | [`best_stock_d1/RESULT.md`](research/next-level/results/best_stock_d1/RESULT.md) | owner |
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
