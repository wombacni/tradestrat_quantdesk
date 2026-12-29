# QuantDesk

A one-person quant research desk. **Its goal is to find trading strategies that beat the market, and to test them
so thoroughly that a good result can be trusted with money.**

**Where it stands (29 Dec 2026): four strategies are Passed, which means worth a live paper trade, not proven**
([`config/passed.yaml`](config/passed.yaml)). None has reached Tier A, the desk's measure of strong proof. 108 tests (27 Dec) have a finished
record and every one of them is published here with its figures, including the ones that failed. That is the point
of the method: a desk that shows its misses is a desk whose first pass will mean something. The closest candidates
are a Nasdaq-100 momentum book, an index reversal rule and a diversified premia book; the table
[below](#the-strategies-most-promising-first) says what each has shown and what it has not.

The site (market overview, research desk, paper books) is static. Since 24 Dec 2026 it is private: GitHub Actions builds
it and uploads it to Cloudflare Pages behind a login; the public GitHub Pages copy is switched off. What runs where:
[docs/HOSTING.md](docs/HOSTING.md).

| | | As of |
|---|---|---|
| Tests with a finished record | **108**: 31 strategies, 18 overlay tests, 13 pre-registered ideas, 46 follow-up tests and reruns | 27 Dec 2026 |
| Passed: worth a live paper trade, not proven ([rule A17](docs/research/next-level/PROTOCOL.md)) | **4** | 29 Dec 2026 |
| Reached Tier A, strong proof | **0** | 29 Dec 2026 |
| Entries in the knowledge base | **272**, with 61 exploratory ones (eight of them hold about 300 screened ideas) and 92 ideas considered and not tested | 27 Dec 2026 |
| Configurations counted as trials | about 5,000 in the older records; 6,229 rows in the trial register since, and 3,455 logged looks of the strategy search | 27 Dec 2026 |
| Best return-seeking candidate | Nasdaq-100 momentum: Sharpe 0.82, market beta 1.31, largest loss -45%, alpha t 0.86 against QQQ plus the momentum factor (whole record, unlevered) | 11 Dec 2026 |
| Running forward | six frozen books in an Alpaca paper account, to measure execution | since 22 Dec 2026 |

Sources: [`docs/research/knowledge_base.yaml`](docs/research/knowledge_base.yaml),
[`docs/research/department-review-2026-12/DECISION.md`](docs/research/department-review-2026-12/DECISION.md).

## The goal and the current focus

1. **Find strategies that outperform the market.** Otherwise one could hold the market and do nothing.
2. **Now: a momentum strategy with high returns.** Return that comes from high market exposure is accepted, as long
   as it is named as such, with rules that limit the damage in downturns.
3. **Second: a book that pairs it with a more balanced mix,** which could later suit a more cautious investor.
4. **Later, open: faster strategies on 1-minute or 5-minute data.**
5. **Rigour is the means, not the goal:** tradable timing, pre-registration, a trial register, locked periods.

Three facts the records hold that any work towards this goal has to start from:

- **"Beat the index in return" and "alpha" are different things, and both are reported.** A book with a beta of 1.3
  that earns more than its index has taken more risk. Every return-seeking result is shown next to its index (SPY,
  or QQQ for Nasdaq-100 momentum) and next to a blend of that index and T-bills at the same exposure. Only what is
  above the blend is called alpha.
- **The momentum books have drawn down 45% and 65% unlevered,** and their edge over the index plus the momentum
  factor is unproven. Run again with the companies that disappeared, they were not flattered from 2016 to 2018 on;
  earlier years stay untested.
- **Rules that limit drawdowns have been tested five times.** They lowered drawdowns by lowering exposure, and the
  price was return; a filter on the whole market protected, stops on single positions did not
  ([what the records say](docs/research/KNOWLEDGE_BASE.md#drawdown-rules-what-the-records-say)).

The owner's decisions are recorded in
[`DECISION.md`](docs/research/department-review-2026-12/DECISION.md), sections 3, 8 and 9.

## Where every tested idea ended up

```mermaid
pie showData
    title Main reason the 105 finished tests did not pass
    "A simpler rule does as well" : 26
    "No edge before costs" : 17
    "The return is the benchmark's" : 15
    "A measurement, or still open" : 12
    "The sample cannot decide" : 8
    "Faded after the first sample" : 8
    "Needed a price nobody could trade at" : 7
    "Costs take it" : 7
    "Rests on a data or cost assumption" : 3
    "Chosen with hindsight" : 2
```

One main reason per test, a judgement; 18 of the finished tests are the VIX overlay tests. By family:

| Family | Finished tests | Exploratory | Ideas, untested | What the record says |
|---|---|---|---|---|
| Momentum | 16 | 7 | 10 | Earns its index's return and more through exposure; alpha unproven; more names or more rules added nothing |
| Trend, long or cash | 6 | 1 | 2 | Halves large losses; no gain over the always-invested mix that can be told from chance |
| Index reversal | 8 | 7 | 7 | Real after weak days, nearly gone a day later; the 15:40 form is mostly market exposure |
| Pairs | 4 | 0 | 0 | No design works; the line is closed for these data |
| Swing, breakout, pullback, sector-relative, stock reversal | 16 | 0 | 1 | No edge found before or after costs |
| Opening range, sessions | 7 | 4 | 5 | Costs decide: published gross results reproduce and do not survive them |
| Calendar and flows | 5 | 5 | 13 | Effects exist and are small |
| VIX rules, overlays, risk rules | 23 | 1 | 4 | Lower drawdowns by lowering exposure; none beat the unchanged strategy |
| Volatility premium, carry | 0 | 7 | 11 | Explored on real contracts; not continued |
| Diversified premia and strategy books | 6 | 6 | 1 | Steadier than each part; extra return over 60/40 or a market blend not shown |
| Stock selection on fundamentals | 7 | 3 | 21 | No long-only selection beat the market |
| Other (long and short premia, closed-end funds, credit, machine learning, method) | 7 | 11 | 17 | Learned models and chart patterns: nothing about later prices passed |

Every row is searchable: `python scripts/knowledge_base.py find momentum stop`, or read
[`docs/research/KNOWLEDGE_BASE.md`](docs/research/KNOWLEDGE_BASE.md).

## The strategies, most promising first

Sharpe ratios are above T-bills, net of costs, at tradable timing; IR is the information ratio against the
benchmark; square brackets are 95% intervals. Headlines are those of the corrected records of 22 Dec 2026.

| Strategy | Role | Headline | Honest standing |
|---|---|---|---|
| Nasdaq-100 momentum `mom_rot_ndx100` | return-seeking | IR 0.42 [-0.08, 0.93] against QQQ, 2010 to 2021; whole record Sharpe 0.82, beta 1.31, largest loss -45% | Beat its index in return through more exposure. Alpha 4.2% a year with t 0.86: not proven. In the paper account. The current focus |
| S&P 500 momentum `mom_rot_sp500` | return-seeking | IR 0.25 [-0.16, 0.68] against SPY, 2005 to 2021; whole record Sharpe 0.55, largest loss -65% | The same bet, weaker; level with SPY only on its own rebalance day. In the paper account |
| Index reversal at 15:40 `meanrev_etf_opt_1540` | single rule | Sharpe 0.80 [0.25, 1.38], 2016 to 2021; 0.77 since 2022 | Best single rule. Mostly market exposure; 96% of its alpha came in 2020 and 2022; wrong sign on the DAX. In the paper account |
| Diversified premia book `multi_premium` | balanced part | Sharpe 1.09 in development, 0.78 [0.19, 1.42] in the locked years | Closest miss of the pre-registered ideas. Lowers risk; alpha t 1.75 against 60/40 where 2.0 was needed. Not traded |
| Risk-balanced core `rb_core` | balanced part, yardstick | 0.75 in development, 0.65 [0.03, 1.32] locked | Exposure, not skill: does not beat 60/40 per unit of risk |
| Core book `portfolio_core` | mix | Sharpe 0.99 [0.49, 1.53], 2010 to 2021; 0.53 since 2022 | Equity exposure with smaller drawdowns (-22% against -31%); not distinguishable from a SPY and T-bill blend. In the paper account |
| Sector rotation, dual momentum | reference | IR -0.04 and -0.29 | Trail their benchmark. In the paper account as references |
| DAX opening range `orb_dax_futures` | intraday | Sharpe 0.49 [-0.10, 1.09]; 0.23 at double cost | Not tradable on present evidence: tested on CFD quotes, breaks even at 4.3 points a round trip |
| Tests of 23 to 27 Dec | batch, maps, models, coins | none reached a tier | [`docs/WORKPLAN.md`](docs/WORKPLAN.md), "How to resume" |
| Everything else | | | Retired or closed; one entry each in the [knowledge base](docs/research/KNOWLEDGE_BASE.md#8-entries-by-family) |

## How a research idea moves

```mermaid
flowchart LR
    IDEA["Idea"] --> SEARCH["Search the knowledge base"]
    SEARCH --> EVID["Evidence file: literature, data, market access"]
    EVID --> PRE["Pre-registration: rule, benchmark, power line, falsifiers"]
    PRE --> OWNER{"Owner approves?"}
    OWNER -->|yes| DEV["Development period only"]
    DEV --> FREEZE["Freeze rule and code, hash recorded"]
    FREEZE --> LOCKED["One read of the locked period and a replication set"]
    LOCKED --> REIMPL["Independent re-implementation"]
    REIMPL --> VERDICT["Verdict: Tier A, B or C"]
    VERDICT --> KB["Knowledge-base entry"]
    OWNER -->|no| KB
    EVID -->|not decidable| KB
    VERDICT -->|"Passed, and the owner's yes"| PAPER["Paper trade"]
```

The method in short:

- **Tradable timing.** Orders for the close must be in by 15:50 New York time. A rule that needs the day's close
  trades a day later (lag 1); the same-close figure is only ever shown as an upper bound nobody can trade.
- **Pre-registration.** Rule, grid, benchmark, periods and what would falsify the idea are frozen and hashed before
  the first backtest. The owner approves it first.
- **Every look counts.** Each configuration whose performance was seen gets a row in the trial register; the
  deflated Sharpe ratio uses the count.
- **Locked periods are read once,** by someone who did not develop the rule, and a second agent rebuilds the rule
  from the text alone.
- **A stated bar.** Six conditions make a strategy "Passed", worth a live paper trade (written on 29 Dec 2026 with the
  results known; [`PROTOCOL.md`](docs/research/next-level/PROTOCOL.md), amendment A17). Nine criteria, fixed before the tests
  (section 6), measure how strong the proof is; Tier A meets them all. That bar was calibrated on simulated strategies: it
  does not pass noise, and it passes a truly good strategy with a Sharpe of 0.5 about one time in six. So "did not
  pass" often means "not shown", and the knowledge base says which.
- **Nothing is deleted.** A failed idea keeps its record and gets an entry that says what would reopen it.

## Data layer

```mermaid
flowchart TB
    subgraph SRC["Free sources"]
        TD["Twelve Data: 27 US ETFs and FX"]
        YH["Yahoo: indices, futures, VIX, volume, daily history"]
        OFF["Official feeds: US Treasury, Bundesbank, ECB, NY Fed, FRED"]
        ALP["Alpaca: 1-minute bars and the paper account"]
        LIB["Research libraries: French, AQR, OSAP, JKP, Cboe, futures, crypto"]
        ARC["Stock archives: Alpaca daily and minute bars, Databento minute bars"]
    end
    subgraph LIVE["Site path, GitHub Actions, every 30 minutes on trading days"]
        FEEDS["Feeds layer: adapters, credit budget, fetch planner"]
        CHECK["Cross-checks: staleness, outliers, payouts, consensus of sources"]
        CACHE[("Cache on its own branch: market-cache")]
        DEV["Deviation log: history/data_quality"]
        PIPE["Pipeline and sector radar"]
        JSON["Static JSON in site/data, built fresh, never committed"]
        PAGES["Cloudflare Pages, behind a login: Desk, Markets, Research, Paper"]
    end
    subgraph RES["Research path, local only"]
        STORE[("Local store data/store: Parquet, never committed")]
        EXT[("External sets data/store/ext: one data sheet each")]
        RUN["Research scripts and test bench"]
        REC["Results only: history/snapshots and docs/research"]
    end
    subgraph PAP["Paper account"]
        TRADE["Trade job at 15:38 New York: six frozen books, one netted account"]
        LEDGER["Ledger, fills and slippage: history/paper"]
    end
    TD --> FEEDS
    YH --> FEEDS
    OFF --> FEEDS
    FEEDS --> CHECK
    CHECK --> CACHE
    CHECK --> DEV
    CACHE --> PIPE
    PIPE --> JSON
    JSON --> PAGES
    YH --> STORE
    ALP --> STORE
    LIB --> EXT
    ARC --> EXT
    STORE --> RUN
    EXT --> RUN
    RUN --> REC
    REC --> PIPE
    ALP --> TRADE
    TRADE --> LEDGER
    LEDGER --> PIPE
```

- **Two paths, kept apart.** The site runs on live free feeds. Twelve Data is the first source for US ETFs and
  currencies, Yahoo covers indices, futures and volume, official feeds give yields; values are cross-checked and
  disagreements are logged. The browser never calls a data API ([`docs/DATA_LAYER.md`](docs/DATA_LAYER.md)).
- **Research runs on a local store** that is never committed, because the repository is public: about 6,600 US
  tickers from 2000, a checked panel of US stocks from 2016 with the dead companies (`quantdesk/us_panel.py`), minute
  bars of US stocks and funds, and external sets with one data sheet each
  ([`docs/DATA.md`](docs/DATA.md), [data index](docs/research/next-level/data/INDEX.md)). Only results are published.
- **Known gaps:** no delisted US stocks before 2016 (in the daily store a quarter of index members are missing in
  2005 to 2021), no dead closed-end funds, no real futures bars. No paid data apart from one purchase of minute bars;
  Bloomberg later (adapter stub in `quantdesk/providers/bloomberg.py`).
- **What is still unseen** for a new test is listed by dataset in the
  [knowledge base](docs/research/KNOWLEDGE_BASE.md#4-what-data-has-been-read-and-what-is-still-unseen).

## Project status

What was worked on, by area. The whole project is under two weeks old; all dates are from the git history and the
changelog.

```mermaid
timeline
    title December 2026, by day
    13 Dec : Engine, static site and market page : Local research store : First large run with pairs, setups and reversal : Validation toolkit and results contract
    14 Dec : Momentum, swing and strategy books : Paper account generation 1 with two books
    21 Dec : Realism rule for tradable timing : Sector-relative and VIX research : Data layer with cross-checked feeds
    22 Dec : Audit, 49 corrected records and the protocol : Thirteen pre-registered ideas : Four follow-up tests : Department review and direction : Three research lines at the evidence stage : Paper account generation 2 with six books : Sector radar : Knowledge base and documentation audit
    23 Dec : Strategy batch, waves 1 to 3 : Databento minute bars
    24 Dec : Private site on Cloudflare : Checked US stock panel and minute archives : Reruns with dead companies
    25 Dec : Relative strength, pairs, chart patterns and learned models on small and mid caps : Exchange holidays
    26 Dec : Crypto archive complete : Strategy search with about 300 screened ideas : First portfolio draft
    27 Dec : Crypto programme with map, learned models and chart engine : Second chart engine, recognition only
```

What comes next has no dates. Open points are parked: nothing is started until the owner asks for it. Where things
stand and what waits for him is in [`docs/WORKPLAN.md`](docs/WORKPLAN.md), "How to resume".

| Status | Item | Source |
|---|---|---|
| Running | Six paper books since 22 Dec 2026; site refresh | [`docs/PAPER_WORKFLOW.md`](docs/PAPER_WORKFLOW.md), [`docs/HOSTING.md`](docs/HOSTING.md) |
| Waiting for the owner | The [portfolio draft](docs/research/lines/high_return/search/PORTFOLIO_DRAFT.md) of the strategy search; his marks for a stage 2 of the chart engine; a paper account for the coin trend rule; the two-part book; a drawdown rule for the momentum book; number of paper books | [`docs/WORKPLAN.md`](docs/WORKPLAN.md) |
| Finished | The crypto programme: one narrow pass and three relative ones, no strategy to propose | [`PROGRAMME.md`](docs/research/lines/crypto/PROGRAMME.md), section 13 |
| Closed | Pairs, learned models on small and mid caps, relative strength over one to four weeks; the three research lines of 22 Dec | [knowledge base](docs/research/KNOWLEDGE_BASE.md), `DECISION.md` section 8 |

## Run it locally

```bash
uv sync --locked --extra dev && source .venv/bin/activate   # uv: https://docs.astral.sh/uv/

ruff check .                                     # lint
pytest -q -n auto                                # about 1,000 tests or more, a few minutes
python -m quantdesk.pipeline --source synthetic  # offline build with clearly flagged synthetic prices

python scripts/build_changelog.py                # history page data from git
python -m http.server -d site 8000               # open http://localhost:8000

python scripts/knowledge_base.py find reversal   # search what was tested before
python scripts/knowledge_base.py check           # is the knowledge base complete?
```

All but the web server were run in a clean checkout on 22 Dec 2026. With real data:
`python -m quantdesk.pipeline` needs internet access to Yahoo Finance; `--source local` reads the local store, which
is built once with `scripts/fetch_data.py` ([`docs/DATA.md`](docs/DATA.md)). The feeds and the paper job need keys
that live only in the repository's secrets.

**Package versions.** `uv.lock` holds the exact version of every package. The owner's Mac, CI, the site build and
the paper job all install from it, so a new release of a package cannot change a result or an order overnight.
Optional groups: `dev` (tests), `data` (downloads), `research` (scikit-learn and torch, for model tests only; never
in CI or the paper job). To take new versions: `uv lock --upgrade` (or `--upgrade-package yfinance` for one), run the
tests, open a pull request. If the site or the paper job stops getting Yahoo prices, a newer `yfinance` is the first
thing to try.

## Repository map

| Path | What it is |
|---|---|
| `quantdesk/` | The engine: backtest, metrics, validation, evidence convention, market page, sector radar, paper book, local stores (`store.py`, `us_panel.py`, `minute_store.py`) |
| `quantdesk/strategies/` | One module per strategy family |
| `quantdesk/feeds/` | Multi-source data layer of the market page: adapters, budget, planner, validation, consensus |
| `quantdesk/providers/` | Adapters for the local research store (Yahoo, Alpaca, Dukascopy, CSV, Bloomberg stub) |
| `config/` | Parameters: `strategies.yaml`, `paper.yaml`, `market.yaml`, `data_sources.yaml`, `exchange_holidays.yaml` (generated), research grids in `config/research/` |
| `scripts/` | Research runs, the corrections, the December programme (`scripts/nl/`), the knowledge-base tool |
| `site/` | The dashboard: plain HTML, CSS and JavaScript, no build step, hand-written SVG charts |
| `history/snapshots/` | Research records, one folder per run and strategy; never edited afterwards |
| `history/paper/` | The paper account's committed files |
| `docs/` | Plan, method, data, design, and all research documents |
| `tests/` | Unit tests, look-ahead tests, parity tests for the paper books, the knowledge-base check |
| `.github/workflows/` | `pages.yml` (data and site), `paper.yml` (orders), `market-clock.yml` (timing), `ci.yml`, `data-smoke.yml` |

## Documentation

Start here, in this order:

| File | One line |
|---|---|
| [`docs/research/department-review-2026-12/DECISION.md`](docs/research/department-review-2026-12/DECISION.md) | The goal, the verdict on every strategy, the owner's decisions |
| [`docs/WORKPLAN.md`](docs/WORKPLAN.md) | What is being worked on now and what waits for a decision |
| [`docs/research/KNOWLEDGE_BASE.md`](docs/research/KNOWLEDGE_BASE.md) | Every tested or considered idea, the lessons, the unseen data, the method ladder |
| [`docs/research/HISTORY.md`](docs/research/HISTORY.md) | How the direction developed, stage by stage |

Reference:

| File | One line |
|---|---|
| [`docs/PLAN.md`](docs/PLAN.md) | Goal, architecture, data summary, what became of the first roadmap |
| [`docs/STRATEGIES.md`](docs/STRATEGIES.md) | The corrected results table and the rules of every strategy, with the first results as history |
| [`docs/RESULTS.md`](docs/RESULTS.md) | File contract of a research record and the research protocol |
| [`docs/research/next-level/PROTOCOL.md`](docs/research/next-level/PROTOCOL.md) | Rules of pre-registered tests: timing, costs, statistics, the bar, amendments |
| [`docs/research/next-level/`](docs/research/next-level/README.md) | The December programme: audit, corrections, ideas, pre-registrations, results, trial register |
| [`docs/research/lines/`](docs/research/lines/BRIEF.md) | Three research lines: evidence and proposals |
| [`docs/research/department-review-2026-12/`](docs/research/department-review-2026-12/README.md) | The review of 22 Dec: eight team reports and a 13-page PDF |
| [`docs/research/AUDIT-2026-12-22.md`](docs/research/AUDIT-2026-12-22.md) | Documentation audit: what was checked, fixed and left |
| [`docs/DATA.md`](docs/DATA.md) | Data sources, the local store, external research sets, known biases |
| [`docs/DATA_LAYER.md`](docs/DATA_LAYER.md) | Design of the multi-source feeds layer and its cross-checks |
| [`docs/HOSTING.md`](docs/HOSTING.md) | What runs where, the market clock, secrets by name |
| [`docs/MARKET.md`](docs/MARKET.md), [`docs/SECTOR_RADAR.md`](docs/SECTOR_RADAR.md) | Statistics of the market page and the sector radar |
| [`docs/DASHBOARD.md`](docs/DASHBOARD.md) | Design system, boards, views and JSON contracts of the site |
| [`docs/PAPER_WORKFLOW.md`](docs/PAPER_WORKFLOW.md) | How the six paper books share one account and how a change is approved |
| [`CHANGELOG.md`](CHANGELOG.md) | Release notes |
| [`CLAUDE.md`](CLAUDE.md) | Rules for contributors and AI assistants |

## Limits and disclaimer

- A research tool, not investment advice. Nothing here is a recommendation to buy or sell anything.
- Every figure is a backtest on free data unless it says paper account. Backtests overstate what can be achieved;
  the corrected records remove the errors that were found, not the ones that were not.
- Older stock-level records lack delisted companies and can be biased upwards. Where they were run again with them, see
  the reruns.
- The paper account fills at the quote, not in the closing auction, and one year of it can detect only a Sharpe
  ratio of about 2.5. It measures execution.
- Statements about vendor terms, costs and market access from Germany were not all verified at the source; the
  documents say where.
