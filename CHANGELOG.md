# Changelog

Human-written release notes. Every individual commit is also listed on the dashboard's
Changelog page, and `history/metrics.csv` records how results change run by run.

## Unreleased

- **Research tooling (24 Dec 2026):** a one-time read of locked data can now be rehearsed in full on made-up prices under the real rules, so a fault no longer costs the read; the command line of such a read is shared instead of copied into every test. The desk keeps its two backtest engines; a test proves that they give the same daily returns where their models are the same, and that costs, weight drift, borrow fees and cash interest explain every difference. CI now also runs the 596 tests of the research bench.
- **Checked daily panel of about 5,600 US stocks (24 Dec 2026):** one way to read the new daily archive, the companies that disappeared included, with quarterly index lists as they were known at the time. It repairs what the raw files get wrong (dead stocks carried on for years, splits counted twice, ignored spin-offs, new shares after a bankruptcy) and gives delisting returns by reason: a takeover pays what it paid, instead of a flat loss of 30%. The equal weight of its members follows the S&P 400 and 600 index funds year by year. Local research only; no strategy was tested and no record changed. `docs/research/next-level/data/us_panel.md`.
- **Checks before anything enters the price store (24 Dec 2026):** impossible prices are set aside instead of stored, another company's prices under a known symbol are refused, and a trading day that is still running is no longer saved as a daily close. Every dataset now has a version code, so a result can say on which data it was computed. Two corrections: Smurfit Westrock (SW) starts on 8 July 2024, the earlier rows were another share line, and Match Group's traded price before July 2020 was 3.5 times too high (returns were right). Local research only; the site and the paper book do not read this store. `docs/DATA.md`.
- **Sortino ratio on the live strategy pages (24 Dec 2026):** it now uses the standard formula, as the research records already did; the value shown before was somewhat too low. No other figure changed.
- **Fixed package versions (24 Dec 2026):** the site build, the paper job, the tests and the owner's Mac now install exactly the versions listed in `uv.lock`; before, every run took whatever was newest that day. The test run in CI uses several processors.
- **Paper book: execution log (24 Dec 2026):** the paper jobs now also record the eight things needed to compare execution with the model (quotes, consolidated tape, order times, closing auction, whole-share weights, dividends and costs, missed windows, the model's return of the same trade). Orders are unchanged.
- **What separates later winners (24 Dec 2026):** a second exploratory study on S&P 500 members to 2021 tried 17 daily and 5 intraday filters, decision trees and two neural networks. Nothing found the later winners in a way that pays: the models mostly pick volatile stocks, which become big winners and big losers about equally often. No strategy was built. `docs/research/next-level/results/x_rs_filter_map/FILTER_MAP.md`.
- **Cost assumptions checked against quotes (24 Dec 2026):** measured bid-ask spreads say most assumed trading costs are cautious or about right; 2 bp for intraday trading in single index stocks is too low. No assumption, record or result was changed. `docs/research/notes/cost_check.md`.
- **Map of relative-strength onsets (24 Dec 2026):** an exploratory study of S&P 500 members to 2018 asked what happens after a stock starts to beat its sector and the market. It found no advantage over a random member or over plain momentum; most big winners showed the pattern early in their run, but stocks that show it become big winners no more often than any other member. No strategy was built. `docs/research/next-level/results/x_rs_onset_map/MAP.md`.
- **Tickers explain themselves (24 Dec 2026):** tap or click any ticker for its full name, kind, for a fund what it tracks, and a link to its page. "In the account", the paper tables and the trade tables write the names out beside the tickers. Delisted stocks in old trade logs have none. On a phone the paper tables show ticker, name and the main figures; other columns appear on wider screens.
- Data archive: added yield curves of four countries with computed bond returns, central bank policy rates, monthly commodity prices, put/call ratios and SEC insider and holdings data (local, not published; `docs/DATA.md`).
- **Data: free minute bars of funds and stocks (24 Dec 2026):** a resumable pull of raw one-minute bars of the whole US tape since 2016 from the free Alpaca account, for 300 funds and all S&P 500 and Nasdaq-100 members since then (delisted ones included), read through the same loader as the Databento bars. Tested on 20 names; for local research only, the bars never enter git (`docs/DATA.md`).
- **Private site shows everything that was left out for publication (24 Dec 2026):** every record has its curves before costs, after costs and at double cost, every trade of its log (with entry and exit prices, weight and cost where known) and daily instead of weekly points. Live strategies have a "Full history" (all trades, holdings, orders, prices of what they held), stock and sector pages show daily prices with volume, and the Paper board lists the broker's fills with time and reference price, every order and the model books' costs. A public build is unchanged. What is shown where: `docs/HOSTING.md`, "Private data".
- **Private site shows every record in full (24 Dec 2026):** the 28 research records whose daily returns cannot be public (they would give away prices) now have their curves, monthly table, stress windows, correlation row and Compare line on the private site. The daily files come from a second, private repository that the site build reads; the public repository and a build without that data are unchanged, and the data is refused unless the public site is switched off. `docs/HOSTING.md` now describes what runs where, every secret by name, and when the laptop is needed.
- **Earnings reactions, earlier entry (24 Dec 2026):** buying the parent book's stocks during the day after the reaction instead of at its close could not be told apart from waiting (-4.5 bp a trade to 2022, +6.2 bp from 2023, both within chance). Tier C, record marked retired; this replaces the earlier note that the test was stopped. `docs/research/next-level/results/earn_react_intraday/RESULT.md`.
- Hosting: the site workflow can upload a private copy to Cloudflare Pages (behind Cloudflare Access) when the two Cloudflare secrets exist; the public GitHub Pages copy is switched off with the repository variable `PUBLIC_SITE=off` (`docs/HOSTING.md`).
- **Strategy batch, wave 4 (23-24 Dec 2026):** tests on the new minute bars of Nasdaq-100 stocks, none passed the bar: an opening-range breakout on busy stocks, momentum winners held only overnight and the intraday noise-band rule on single stocks (all Tier C), and a measurement showing no difference beyond chance in when the momentum book is filled. An intraday entry for the earnings reaction book was stopped before any test (too few events). The execution-lag text in `docs/RESULTS.md` is corrected for scores that skip the last 21 sessions. Where to read: `docs/research/lines/high_return/BATCH_RESULT.md`, section "Wave 4".
- **Data: minute bars of Nasdaq-100 stocks (23 Dec 2026):** one-minute bars with volume and the opening and closing auction prices of the stocks that were in the Nasdaq-100 since May 2018 (delisted ones included) and of SPY, QQQ, IWM and DIA, bought with Databento credit. For research only: the bars stay outside git, nothing on the site or in the paper account reads them. Loader `quantdesk/minute_store.py`; what is in it and what is missing: `docs/DATA.md`, section "Databento minute bars".
- **Strategy batch, wave 3 (23 Dec 2026):** twelve more tests, none passed the bar (all Tier C; the intraday noise-band rule passed its three falsifiers, but its lead is within chance). Where to read: `docs/research/lines/high_return/BATCH_RESULT.md`, section "Wave 3", and each `docs/research/next-level/results/<id>/RESULT.md`.
- **Site: swiping between boards and "Compare strategies" (23 Dec 2026):** on a phone the board now follows the finger with its neighbour coming in, also when the swipe starts on a tile or a tile's chart; a tap on the navigation slides the same way. New on the Paper board: a tile with the three best and worst tested strategies of the last 12 months and a view to compare up to six with SPY and QQQ over 12 months or the year to date. These are backtest records, not the paper account.
- **Paper book, buy missing shares at once (23 Dec 2026):** the paper workflow has a `now` switch that, while the US market is open, sends only the shares ordered and not filled, without waiting for 15:38 New York time; no rule or signal is affected. The check that orders go to Alpaca's paper address now compares the whole address.
- **Paper board tells what is held (23 Dec 2026):** the board showed the books' targets as if they were positions (13 names, although the account held 5 shares of one stock), "0% at work" for the books that do hold something, and model returns without saying so. It now shows the account from the broker record (stocks, cash, date of the close), lists ordered and unfilled shares, keeps the targets apart and marked as model, and the Desk's paper tile tries again after a failed load instead of keeping "Not in this build". No book, order or recorded value changed.
- **Strategy batch, last two results (23 Dec 2026):** earnings reactions on heavy volume (Tier C: no further drift from 2019, and the book earned less than the same stocks at equal weight) and learned weights with signs learned from the data (Tier C, falsified: it ranked stocks no better than the equal-weight mix, and worse than it abroad). Both records are marked retired. The batch is finished: ten tests, none passed the bar, two are interesting and unproven.
- **Strategy batch, first results (23 Dec 2026):** the owner asked for trading strategies to be tested. On the site: technology and energy 50/50 (Tier C: more return than the S&P 500, within chance); Nasdaq-100 and gold 50/50 (Tier B, unproven: smaller falls, less money); winter and summer sectors (Tier C: ahead up to 2018, not from 2019); leverage after calm rising months (Tier B, unproven: the loss claim fixed in advance is falsified); extra exposure on reversal-signal days (Tier C: ahead of constant leverage, within chance). Nasdaq-100 leaders board (Tier C: half the trading of plain momentum, no edge over the index shown). Learned weights on dashboard metrics stopped at its first check, before any return was read. Stocks by their record in the same calendar month (Tier C, falsified on 2005 to 2018; later years left unread). Under way: earnings reactions, learned weights second version. The advice tag on each record now says whether the audit or the lead gave it.
- **High-return research line, second round (23 Dec 2026):** the owner asked for return engines beyond a leveraged index fund. Eight directions were researched (stacked book, options, learned price and volume models, crypto, earnings and events, momentum beyond US mega caps, instruments from Germany, live records) and thirteen candidates argued over by a panel of six agents in two rounds. Finding: no engine with evidence of a high return other than more market exposure. Waiting for the owner: one combined book around the Nasdaq-100 leaders board at about 1.25 times exposure, one test of learned weights on the dashboard's metrics, and a few cheap checks. No backtest was run. Files: `docs/research/lines/high_return/`; six new knowledge-base entries.
- **High-beta research line, evidence and proposals (23 Dec 2026):** the owner asked for strategies with a market beta above 1 and a model portfolio of Nasdaq-100 leaders. Nine candidates were researched (literature on index leverage, momentum signals in large stocks, conditional momentum; a data check of the local store) and argued over by a panel of five agents in two rounds. Three proposals wait for the owner: the Nasdaq-100 at a constant 1.3 times as yardstick, a published two-signal rule for leverage on the index, and a ten-name leaders board at a stated exposure. Three candidates are parked and three rejected. No backtest was run. Files: `docs/research/lines/high_beta/`; five new knowledge-base entries.
- **Site: touch gestures (23 Dec 2026):** on a phone a sideways swipe on a board page goes to the neighbouring board (Desk, Markets, Research, Paper), and a chart's crosshair and values disappear as soon as the finger is lifted.
- **Paper board empty (23 Dec 2026):** the board said "No paper book in this build" because one missing Yahoo price made the second close run write `NaN` into the paper data, which a browser cannot read. A missing price now falls back to the ledger's close of that day, and the paper files never contain `NaN`. No book, order or recorded value changed.
- **Site: one coloured tile per board (23 Dec 2026):** every board has exactly one tile filled with the accent colour. It is the board's criterion tile when its criterion fires (Desk: the biggest move at 2× a normal day or more; Markets: Signals when a signal fired; Research: Test results once a strategy has passed), otherwise the board's most important tile (Desk: Nasdaq 100; Markets: Against a normal day; Research: Closest to passing; Paper: Account).
- **New site live (22 Dec 2026):** the Bento design with its four boards (Desk, Markets, Research, Paper) is now the site at the root; the previous design is kept in git only (tag `site-design-2026-12-22`). Old addresses and `/next/` still work: they lead to the matching board or view. After its first close the paper book shows a ranked list of the books instead of a chart with a single point; the lines start with the second close.
- **New site, stage 4 (22 Dec 2026):** the Paper board under `/next/` is built: the six rule sets in one chart, one tile per book against its benchmark, model against account, money at work, positions, account and fills; before the first close it shows the books without figures. Each book has its full view with everything of the former book page, and performance, shortfall, positions and fills have theirs. Nothing in the new site leads to the current site any more. Paper money only; no figure, rule or caveat changed.
- **New site, stage 3 (22 Dec 2026):** the Research board under `/next/` is built: test results, pipeline, strategies with their ranges, the record closest to passing and the checks it misses, return and risk, audit, log, new ideas and correlation. Each opens its full view: the leaderboard with every column and filter, every strategy with all its tabs, the log with results, live builds and site changes. Old addresses, the search and the Desk lead there. Verdicts, figures and caveats are unchanged; the current site is unchanged.
- **New site, stage 2 (22 Dec 2026):** the Markets board under `/next/` is built: every market against its normal day, sectors, rotation, unusual stocks, volatility, trading hours, and the market signals and backdrop readings that had left the overview. Each tile opens its full view: market list, all assets, sectors with every sector and stock, and rotation; old addresses and the search lead there. The current site is unchanged.
- **New site, stage 1 (22 Dec 2026):** the Bento design can be tried under `/next/`: the Desk board and a full view for every market and yield (expected ranges, each day against a normal day, normal daily move, all figures) with live data, plus trading hours and search. Markets, Research and Paper still open the current pages, and the current site is unchanged. What goes where: `docs/redesign/inventory-desk-market.md`.
- **Redesign planned (22 Dec 2026):** the owner chose the Bento mock-up (`design/alt-3-bento.html`) out of four. The plan is in `docs/REDESIGN.md`: four boards (Desk, Markets, Research, Paper) of tiles that open into full views, built beside the current site in `site/next/`; no metric is dropped, and the current design stays available (tag `site-design-2026-12-22`, later `site/classic/`).
- **Site: second text pass (22 Dec 2026):** less open text everywhere, above all on the Strategies tab on a phone. The paper book is a short list with one status instead of repeated sentences; filters, log notes, captions, intros and method texts open on a tap. No figure, verdict or caveat removed; all are one tap away.
- **Site redesign, phone first (22 Dec 2026):** every (i), audit chip and former hover text now opens an explanation on a phone (bottom sheet) and on a laptop (popover). Far less text by default, with "More" and "Show all"; the Market overview shows the Nasdaq 100 with its expected ranges instead of "What stands out" and "Backdrop"; the rotation map fills its card; the three volatility charts share one crosshair; new dock, icons and a neutral, more readable dark palette. No figures, verdicts or caveats changed.
- **Owner's decisions on the research lines (22 Dec 2026):** the three group verdicts are accepted (small-cap quality and futures trend closed, closed-end funds parked) and no further research goes into these areas for now. The two momentum pre-registrations are not started; they and the other things left to do are listed as open points in `docs/WORKPLAN.md`.
- **Strategy document annotated, pairs test published (22 Dec 2026):** every older section of `docs/STRATEGIES.md` opens with a note giving its corrected result, the audit's advice and what in the old text no longer holds. The files of the fourth pairs test (`pairs_vecm`: pre-registration, result, checks, code) are now public; result unchanged, it failed all three of its own falsifiers.
- **Home page, knowledge base and documentation audit (22 Dec 2026):** the README is now the project's front page, with the goal, the honest status and diagrams of the data layer, the research process, the work plan and where every tested idea ended up. New: one searchable record of every hypothesis the desk has tested or considered, 201 entries (`docs/research/knowledge_base.yaml`, guide and lessons in `docs/research/KNOWLEDGE_BASE.md`, `python scripts/knowledge_base.py find <words>`), the history of the research direction (`docs/research/HISTORY.md`), a method ladder for more sophisticated approaches, and the audit of the documents (`docs/research/AUDIT-2026-12-22.md`). The owner's restated goal is recorded in `DECISION.md` section 9. No strategy, record or paper book changed.
- **Market page, one top move:** the headline, the first row of the table "Top moves" (before: "Unusual") and the chart beside it now always show the same market. The headline is chosen like an editor would: real outliers first, otherwise the stock market with its leading sector, and a calm day is called calm. The panel shows the high and low of the day with their time.
- **Oil, gold and silver on days when the delivery month changes:** the move is now measured within one contract. On 22 Dec Yahoo's own figures would have shown Brent at +0.4% instead of about +2.6%.
- **Paper book, unfilled orders (23 Dec 2026):** on the first trading day Alpaca's paper account filled 5 of 449 ordered shares. Missing shares are now kept per book and ordered again in the next session until the book is complete (before, the Nasdaq-100 and S&P 500 books would have waited for the month end). Orders are now normal market orders at about 15:38 New York time instead of market-on-close orders, so fills are about 20 minutes before the close; the difference is measured. The site says how many shares are missing, and the final status of every order is recorded. The rules of the six books are unchanged.
- **S&P 500 member list (23 Dec 2026):** the source renamed its file, so the list was missing whenever GitHub's file listing was not available, and with it that day's model result of the S&P 500 book and the core book. The new name is known now; the missing day is filled in by the next close run.
- **Closed-end fund line parked (22 Dec 2026):** the data probe found no free history of dead funds with net asset values (coverage of funds alive in 2005 to 2020: 38% to 57%), and access from Germany is probably blocked. The group recommends parking the line behind two checks (broker order preview, then a Bloomberg data check). Files: `docs/research/lines/cef_discounts/`.
- **Four follow-up tests, 22 Dec 2026, none passed:** technical momentum on several time frames, buying after a correction, stock pairs, and common risk rules with stop-losses. The Strategies page lists them; rules, rulings and results are in `docs/research/next-level/` (`tech_momentum`, `trend_restart`, `risk_layer`). No live book changes.
- **New research lines, evidence stage (22 Dec 2026):** three groups of five agents read the literature, practitioner experience, data and market access for small-cap quality, futures trend and carry, and closed-end fund discounts, each with a sceptic and a lead. Verdicts so far: small-cap quality and futures trend are allocation choices a fund already delivers, not tests the desk can decide; closed-end funds still open. No backtest was run. Option selling and the VIX roll were rerun on the Cboe data the owner released: still not worth a test. Owner's data decisions (no paid data, no contact address to the SEC, free data allowed locally) are in `DECISION.md` section 8. Files: `docs/research/lines/`.
- **Review and direction, 22 Dec 2026:** eight teams reviewed the best strategies, the December programme and five new directions. No strategy is proven; the best records are mostly market exposure. The owner set the direction: a two-part book (return-seeking plus uncorrelated), momentum and technical work stays open, three new research lines (small-cap quality, futures trend and carry, closed-end fund discounts). Record, 13-page report and all team files: `docs/research/department-review-2026-12/`. No strategy, paper book or test result changed.
- **Market page, clearer prices:** sectors and outliers have their own tab "Sectors & stocks", marked as closing prices of the last session. On the Overview every price says when it is from: a clock time while its market trades, otherwise the day of the close. The headline is one short sentence on the most relevant move.
- **Fund payouts no longer look like losses:** when only Yahoo has recorded a payout, it is applied to the Twelve Data prices too. On 21 Dec the page had shown consumer staples at -2.1% (really -1.1%), and utilities and real estate as down although they rose.
- **Sector radar on the Market page:** the eleven S&P 500 sectors by strength and the large stocks that behave unusually, with the reason in one sentence, for 1 day to 1 year; per stock the relative line, how unusual each move is, risk and volume. End of day, one build a day from Yahoo and the iShares holdings file (no Twelve Data credits), monitoring only. The date line at the top of the page now shows the moment of the newest value. New shared risk measures (`quantdesk/risk_metrics.py`). Method in docs/MARKET.md section 5.
- **New ideas, December 2026:** 13 strategies tested under rules fixed in advance; none passed, so none is traded. The Strategies page lists them with their figures and links a seven-page PDF report. Protocol, pre-registrations, results, trial register and code are in `docs/research/next-level/` and `scripts/nl/`.
- **Research records corrected (22 Dec 2026):** all 49 records recomputed with unchanged rules after an audit. Every strategy now trades at a price it could have had, settings are re-chosen from earlier years only, idle cash earns T-bills and the Sharpe ratio is measured above them; wrong-company price series, broken spin-off days and a liquidity filter that saw later dividends are fixed. No strategy passes. The strategies page shows the audit's advice (improve, hold, retire) with a reason and says what was unseen, when each rule trades and how many settings were tried; the paper account is unchanged. Before and after: docs/research/next-level/corrections.md.
- **Paper trading, fixes from the first dry run on the real account:** share classes such as BF-B are sent the way Alpaca writes them, one unknown symbol no longer stops the job, price history respects the free plan's 15-minute limit, and dual momentum is no longer skipped for having only three ETFs.
- **Paper book starts on 22 Dec 2026** instead of 4 Jan 2027, at the owner's request. The market clock now also runs through the night, so a trading day does not depend on when GitHub starts it in the morning.
- **Paper book, approval:** the owner's explicit yes in chat is enough to take a change into the forward test; the GitHub approval workflow is gone. Version, research record, tests and the log of versions stay. All six books are approved.
- **Market clock:** GitHub started scheduled runs hours late, too late for the 15:50 ET order cutoff and the half-hourly refresh. A small job now stays up during the day and starts the refresh, the 15:38 ET paper job and the close run at the right minute. The close run now comes 45 minutes after the New York close (22:45 in Frankfurt) instead of 22:30 UTC. Early closes are respected; the approval gate is unchanged.
- **Market data:** dates that Twelve Data delivers twice no longer make the build fall back to Yahoo alone.
- **Market data, fixes from the first live run:** evening FX quotes keep today's date, so the day change is measured against yesterday and is checked against Yahoo; a fund's payout is marked as such after the close too (UUP on 21 Dec) instead of showing as a 6-sigma fall; the data line no longer says a key is missing when it was used.
- **Paper book, reversal signal timing:** the model book of the ETF reversal (and the core book's reversal leg) now decides on the 15:38 ET snapshot the trade job records, not on the official daily bar, which cannot be traded; a day without a snapshot is not decided. IEX and official-bar IBS are logged side by side, the detail pages say where signals come from, and a future start date reads "Starts" and triggers no downloads
- **Strategies page:** the 18 VIX overlay tests are listed apart from the strategies (one tap shows them) and have readable names; the five sector strategies have a full Method explanation.
- **Data layer for the market overview (T4b):** the Overview now reads a multi-source layer (`quantdesk/feeds/`, design in docs/DATA_LAYER.md): Twelve Data first for the 27 US ETFs and FX (new FX tab: EUR/USD, USD/JPY, GBP/USD, dollar index), Yahoo for indices, futures, VIX and volume, official Treasury/Bundesbank/ECB/NY Fed feeds for yields, optional Finnhub and FRED. Sources are compared on every run (deviations logged, one value chosen by fixed rules, ex-distribution days such as UUP flagged), each row's tooltip shows source, time and deviation, and a quiet footer line says what is live. Refresh every 30 minutes on weekdays from a committed cache (orphan branch `market-cache`) within the Twelve Data free-plan budget; weekends and holidays fetch nothing; opening the page costs no credits. Keys only from GitHub secrets, in headers, redacted everywhere. A manual `data-smoke` workflow records what the plan serves. Without keys the build degrades to Yahoo
- **Realism: execution lag 1 (T1):** orders for the close must be in by 15:50 ET, so a rule that needs the day-t close was never tradable at that close. `run_backtest(..., lag=)`, `params["lag"]` in `momentum_rotation`, `--lag` in the momentum and mean-reversion research scripts; protocol in docs/RESULTS.md and CLAUDE.md (lag 1 = headline, lag 0 = labelled upper bound, an intraday price before 15:40 ET allowed if stated). The six paper-book records were rerun with their frozen parameters at lag 1 (`history/snapshots/local-2026-12-21-lag1/`, `scripts/realism_lag1.py`) plus the 15:40 ET intraday variant of the ETF reversal on SPY/QQQ; report in docs/research/realism-lag1.md
- **Sector-relative research (21 Dec):** five pre-registered candidates (sector-relative momentum, 52-week-high leaders, monthly and event-driven reversal, conditioned reversal) run at lag 1 (signal to the close of t-1, filled at the close of t) with the 2022+ holdout read once. All five fail the pass criteria; the momentum books trail SPY, the reversal books have no gross edge. Records in the research desk, write-up in `docs/research/sector-relative-results.md`.
- **VIX research (21 Dec, lag 1):** the pre-registered plan `docs/research/vix-plan.md` was run exactly as written with the realism rule (weight at the close of t uses SPY, VIX and VIX3M through t-1; same-close results only as a labelled upper bound). Three VIX overlays (term structure, VIX percentile, volatility targeting) on the six strategies and three standalone S&P 500/cash rules (`vix_term_regime`, `vix_spike_spy`, `vix_vrp_spy`): no overlay passes the acceptance criteria and no standalone rule beats a matched-exposure SPY/cash blend with confidence, so nothing is applied or proposed for Alpaca. Records in `history/snapshots/local-2026-12-21/` (21 research records, overlays as `<id>__ov_o1..o3`), report `docs/research/vix-results.md`, code `quantdesk/vix_signals.py` (look-ahead harness included), `scripts/research_vix.py`, `config/research/vix.yaml`
- **Paper book, generation 2 (six books, one account):** from 2026-12-22 the forward paper book runs six frozen research results with equal 1/6 sleeves in one Alpaca paper account: the two existing books plus `mom_rot_sp500`, `mom_rot_sectors`, `dual_momentum_etf` and `portfolio_core` (inverse-volatility mix of the Nasdaq-100 and S&P 500 momentum books and the ETF reversal, run as sub-sleeves). Orders are netted per symbol, a virtual ledger gives each book its shares and cash, shares that two books swap cross at the official close, and the difference between broker and books is an explicit unallocated line (`quantdesk/paper_books.py`, `paper_ledger.py`, `paper.py`; rules reuse the research functions, `decision_weights` was factored out of `rotation_weights` with unchanged results). Change gate: every book has a `version` and a config hash; a book whose version and hash are not in `history/paper/approved.json` is recorded as a shadow but sends no orders; only the new `paper-approve` workflow (environment `paper-approval`, owner approval) writes it; CI runs `scripts/check_paper_change.py` on pull requests (version bump, record, composed research parameters, CHANGELOG line). The 14 Dec generation stays untouched in `history/paper/` and is shown as an archive. Dashboard: version and approval status per book, net account view with overlap, crossings and unallocated shares. See docs/PAPER_WORKFLOW.md and docs/DASHBOARD.md
- **Method tab explanations:** every strategy's Method tab opens with a "How it works" card (summary, steps, why it may work, main risk) from the new `site/assets/strategy-notes.js`, one note per research record (22 notes); `tearsheet.js` only passes the record id through and renders the card
- **Market page: Today strip and ticker:** a row of figure tiles above the market table (S&P 500, Nasdaq-100, Dow, Russell 2000, VIX, US 10-year yield, sectors up) and a thin news-style ticker fixed to the bottom of the Market pages (indices, ETFs, VIX, sectors, yields, dollar, commodities; pauses on hover, static strip with reduced motion) (`site/assets/ticker.js`)
- **Paper book:** forward paper trading of the two most promising research results from 14 Dec 2026, so their development is measured on data no backtest has seen: Nasdaq-100 momentum rotation (`mom_rot_ndx100`, benchmark QQQ) and the index-ETF reversal with its walk-forward choice (`meanrev_etf_opt`, benchmark SPY). A model book applies the rules at daily closes (Pages close run, no keys) and an Alpaca paper book sends the same signals as market-on-close orders (`.github/workflows/paper.yml`, 15:38 ET); the difference is the implementation shortfall. `python -m quantdesk.paper signals | trade | record | build`, parameters in `config/paper.yaml`, records in `history/paper/`, data in `site/data/paper.json`. See docs/DASHBOARD.md
- **Paper book on the desk:** a compact card per paper-trading book (model, Alpaca paper account, benchmark, holdings, signals, implementation shortfall) above the leaderboard and a detail page `#/paper/<book>` with the NAV chart, fills with slippage and the momentum leaders (`site/assets/paper.js`)
- **Research desk and tearsheets on the site:** the Strategies page is now a desk (headline sentence, sortable and filterable leaderboard with out-of-sample dot-and-range, excess return, drawdown, double-cost figure, deflated Sharpe and sparkline, risk/return map with SPY and QQQ, correlation matrix, pipeline and verdict counts, research log) and every strategy with a research record has a full tearsheet at `#/s/<id>` (Overview, Returns, Risk, Robustness, Trades, History, Method, and a Live build tab for strategies in the live config), with log-scale growth chart, underwater drawdown, calendar-year bars, monthly heat map, regimes, walk-forward folds, parameter heat map, in-sample vs out-of-sample scatter and cost curve. New modules `site/assets/lab.js`, `tearsheet.js`, `lab-kit.js`; new chart types in `charts.js`. See docs/DASHBOARD.md
- **Strategy book research:** five out-of-sample records (Nasdaq-100 and S&P 500 momentum, index-ETF reversal, DAX opening range, cointegration pairs) combined with equal-weight and monthly inverse-volatility weights, 5 bp rebalancing cost, and a volatility-matched levered view (`quantdesk/portfolio.py`, `scripts/research_portfolio.py`, `config/research/portfolio.yaml`, record `portfolio_multi`): Sharpe level with SPY in 2010-2021 and no better than the best component, inverse volatility puts 95% of the weight on pairs (return 0.7% a year, verdict `lags_benchmark`; the momentum and reversal part is its own record `portfolio_core`); at SPY's risk the momentum and reversal book matches SPY before 2022 and leads in 2022-26, with intervals including zero. The components were chosen after the fact, so the result is optimistic. See docs/STRATEGIES.md 5. The former section 5 is now 6
- **Momentum rotation research:** cross-sectional momentum in point-in-time Nasdaq-100, S&P 500, sector ETF and global ETF (dual momentum) universes with trend, volatility-target and buffer rules, judged against QQQ, SPY and the equal-weight universe (`quantdesk/universes.py`, `quantdesk/signals.py`, `quantdesk/strategies/momentum_rotation.py`, `scripts/research_momentum_rotation.py`; records `mom_rot_ndx100`, `mom_rot_sp500`, `mom_rot_sectors`, `dual_momentum_etf`): positive but not significant against QQQ and SPY out of sample and in the 2022-26 holdout, no pass. New `scripts/fetch_data.py ndx` builds point-in-time Nasdaq-100 membership from 2007. See docs/STRATEGIES.md 3f
- **Momentum swing research:** stop-order swing trades on point-in-time Nasdaq-100 and S&P 500 leaders (`quantdesk/swing.py`, `scripts/research_momentum_swing.py`, records `swing_ndx100` and `swing_sp500`): no edge against QQQ or SPY out of sample or in the 2022-26 holdout, and no gain over plain momentum holding. See docs/STRATEGIES.md 3e
- **Research follow-up 14 Dec:** the index-ETF reversal rule run unchanged on 22 ETFs it was never fitted to (4 of 8 pre-registered criteria met: equity ETFs show it, bonds and gold do not), a walk-forward optimisation of threshold, exit and regime filter (suggestive, not significant), and a risk-sized 20-ETF book (no edge against SPY); the DAX opening range re-run at futures costs (fixed set 0.60, walk-forward still 0.49 with a range across zero). New records `meanrev_etf_fresh`, `meanrev_etf_opt`, `meanrev_etf_book`, `orb_dax_futures`; `scripts/orb_research.py` has a `--cost-scenario` option. See docs/STRATEGIES.md 3 and 3c

## 0.8.0 · 2026-12-13

- **Research data layer for tearsheets:** `quantdesk/report.py` writes and reads the results file contract (docs/RESULTS.md); `quantdesk/tearsheet.py` turns a strategy's `returns.csv` into a full tearsheet (statistics with bootstrap intervals, benchmark-relative statistics, curves, calendar tables, drawdowns, regimes, trades, sensitivity, folds, break-even costs) and compares strategies (correlation, risk/return). The pipeline now writes `site/data/lab.json` (index) and `site/data/lab/<id>.json` for every build source, with SPY and QQQ loaded from 1999 on (fetched, never committed); the dashboard shows the record with the newest `run_date` per strategy and lists older runs. The ten existing results are converted by `scripts/normalize_snapshots.py` (originals kept). Schema in docs/DASHBOARD.md
- Deployment versions every CSS and JavaScript reference with the commit id, so a browser never mixes old and new files after a release.
- **Dashboard re-skin** to the approved "calm terminal" design: headline sentence generated from the data, one market table at a time (Unusual, Equities, Commodities, Rates, Sectors) with a Selected panel and Backdrop gauges, plain text tabs, Geist and Geist Mono, graphite palette with one blue note colour (no orange), light and dark. The background globe is back and shows the ten exchanges (green while open); the Trading hours card is replaced by a status button ("5 open") with a list in Berlin time (popover on a laptop, bottom sheet on a phone). Strategies page is evidence first (result dot on its 95% range) and every strategy page opens with an Evidence block. See docs/DASHBOARD.md
- **Research results on the site:** `summary.json` per snapshot folder, an append-only `history/lab_log.csv` (`python -m quantdesk.lab record`) and `site/data/lab.json` written by the pipeline; the five finished runs (pairs, pullback, US and DAX opening range) are the first entries, weak ones included
- **Local data store** for research (`data/store/`, Parquet): daily OHLCV with split- and
  dividend-adjusted prices plus the raw close, 1-minute intraday bars in exchange time, universe,
  point-in-time S&P 500 membership and T-bill rates. Built once with `scripts/fetch_data.py`
  (Yahoo, Alpaca, Dukascopy; CSV and Bloomberg adapters), packed into GitHub release assets and
  used with `python -m quantdesk.pipeline --source local`. See docs/DATA.md
- Local data download checked against the live services: new iShares holdings URL, FRED
  reachable again (no custom User-Agent), intraday bars drop US half-day after-hours trades and
  DAX CFD quotes on Xetra holidays, the Alpaca step is skipped cleanly without keys, and the
  market page's futures and world indices are part of the download universe
- Research "trades" now counts round trips (position openings) instead of days on which a weight
  changed: strategies report `extras["n_trades"]` (a pairs spread entry is one trade), daily
  strategies without it fall back to counting openings from the weights. The Parameter sets
  column is labelled "Trades" for every strategy (was "Moves" for daily ones)
- Validation toolkit `quantdesk/validation.py`, one yardstick for all strategy work: walk-forward
  out-of-sample folds with embargo and plateau (grid-neighbourhood) selection, stationary block
  bootstrap CI for Sharpe, probabilistic and deflated Sharpe (moved from research.py, checked
  against the paper's example), parameter-plateau report and a JSON-safe `validate()` summary.
  Defaults in the new `validation:` section of config/strategies.yaml. Not yet on the dashboard
- New strategies **Pairs · Cointegration discovery** and **Pairs · Distance baseline (Gatev)**
  (family `pairs_auto`): pairs found automatically every month among same-sector S&P 500
  members, ETF themes and share-class twins; 12-month formation, 6-month trading, hedge ratio,
  mean and sigma fixed at formation, Benjamini-Hochberg FDR across all tests of a date, time
  stop at 2x half-life. Judged out of sample on the local store (2001-2026, results in
  `history/snapshots/local-2026-12/`): cointegration Sharpe 0.35 at 5 bp (CI 0.02-0.71) but
  0.11 at 10 bp and 2% average exposure; distance negative. Not a credible edge after costs,
  status research. New `scripts/run_validation.py` writes such snapshots for any strategy;
  the walk-forward switch cost now scales with gross exposure when given
- **Momentum pullback · Stocks** rebuilt as a short-term swing strategy: daily leaders by
  52-week-high nearness among point-in-time S&P 500 members (local store), a 2-8 ATR pullback
  from a recent high, 10/20 EMA cross up, next-day fill, failure exit after 5 days, 10-day EMA
  trailing exit for working trades, 20 slots with idle capital in SPY. The old version never
  sold (median holding 5 years) and its profit came from today's winners list. Researched on
  2001-2021 in five design questions, 2022-2026 held out (85 trials, results in
  `history/snapshots/local-2026-12/pullback_stocks_st/`): out-of-sample active return vs SPY
  negative (IR -0.38, CI -0.76 to 0.02), held-out years -3.5% a year vs SPY. No credible edge,
  status research. New `scripts/research_pullback.py`; Signals tab shows the new stages
- **Opening range breakout** (QQQ, DAX) rebuilt and re-tested on 1-minute bars (QQQ/SPY
  2016-2026, DAX CFD 2013-2026): new fill simulator (fills on 1-minute bars, stop and entry
  gap-through fills, worse outcome on same-bar ambiguity, no target fill in the entry bar; the
  old code filled gapped stops at the stop price), explicit costs in cents / index points per
  order type, unlevered and 1%-risk / 4x sizing, the Zarattini & Aziz (2023) open entry, ATR or
  range stops, close / target / trailing exits, gap, relative-volume and ATR-regime switches,
  data-hole days skipped and counted. The 2023 paper replicates gross on QQQ (+603% vs +676%,
  24% hit rate) but costs take about two thirds of it and after publication its Sharpe is
  0.3-0.5 (CI across zero). Walk-forward over 180 sets, 2024-2026 held out and read once
  (`history/snapshots/local-2026-12/open_*`): no credible edge after costs on QQQ, SPY or the
  DAX; status research. New `scripts/orb_research.py`; the dashboard shows the strategy's own
  cost per side
- **Qullamaggie swing setups** (family `qullamaggie`: `qm_breakout`, `qm_episodic_pivot`,
  `qm_parabolic_short`, status research): daily-bar version of Kullamägi's breakout, episodic
  pivot and parabolic short with its own event-driven fill simulator (buy-stops, entry-day stop
  stand-in, partial sale, break-even, 10-day trail, spread/slippage/commission model, borrow
  cost), judged on all 5,886 stocks in the local store with a 2024-2026 holdout
  (`scripts/research_qullamaggie.py`, snapshots `qm_*`). Verdict: no credible edge over SPY
  after costs for any setup; all three lose in the held-out years, and the store's
  survivorship bias favours the long setups. Dashboard panel with the trade profile in R; the
  pipeline passes daily OHLCV to families that need it (`PANEL = True`) and runs their own
  returns. See docs/STRATEGIES.md 3b
- **Mean reversion**, two new research families, each with rules and pass/fail criteria fixed
  before any result (`scripts/research_meanrev.py index | stocks`, snapshots
  `meanrev_index_etf/`, `resid_reversal_sp500/`):
  - **Next-day reversal in SPY/QQQ/IWM/DIA** (IBS < 0.2, RSI(2), 5-day long-short, IBS × VIX):
    FAIL. Best is IBS, with 2008-2026 alpha 4.3% a year (t 2.2). It beats exposure-matched
    buy-and-hold and random entries and survives a 15:50 signal (84% of its Sharpe). Its
    alpha t falls to 1.3 at double cost, and its 2017-2026 alpha is t 0.7.
  - **Weekly residual reversal in S&P 500 stocks**: FAIL on every criterion (2012-2026 net
    Sharpe −0.34 at 5 bp, break-even 2.8 bp per side, worse than raw reversal).
  - Generic "Reversal" signal panel on the dashboard. The daily build runs the close-only
    RSI(2) rule; IBS needs OHLC.
- S&P 500 point-in-time membership now resolves renamed tickers: `config/ticker_changes.yaml` maps 31 old symbols (ANTM, BLL, FB, BK, MMC, ...) to the ticker the store holds, with dates and sources; `members_on()` returns store tickers (`original=True` keeps the file's label). Coverage of members with prices rose by 1.6-4.0 points per era; pairs and pullback snapshots re-run on it

## 0.7.1 · 2026-12-13

- Removed the strategies **Trend pullback · Indices (long-term)**, **Opening · US intraday momentum**
  and **Opening · DAX intraday momentum**; the opening family now only has the range breakout
- Strategies overview: the one-sentence description under each name is gone (still on the strategy
  page under "How it works")

## 0.7.0 · 2026-12-13

- New strategies: **trend pullback** on index ETFs (long-term, 50/200 MA) and on US large caps
  (short-term, 20/50 MA): strong run, correction of at least a third, MA cross back up, exit below
  the correction low
- New **opening strategies** for the US and European open: intraday momentum (first 30 minutes →
  last 30 minutes) and opening range breakout, on 5-minute bars stored day by day
- Removed: sector-rotation momentum, multi-asset trend and both ETF-vs-basket strategies
- Pairs: mean-reversion half-life filter on top of the cointegration gate
- **Parameter research** after every close: grid search, out-of-sample check, deflated Sharpe ratio,
  saved to `history/research/`; new Research tab
- Strategy pages: "How it works", visual rule stepper on Setup with the papers behind each strategy
- All times in Berlin time; new **Trading hours** card on the Overview

## 0.6.1 · 2026-12-13

- Globe: continents at 1° resolution (~7,000 dots sized to read as solid shapes), smooth 60 fps animation,
  dots batched per depth band; card backdrop blur removed so the page stays fluid over the animation

## 0.6.0 · 2026-12-13

- Background: a slowly turning globe made of data points, with arcs and pulses between financial centres
  (Natural Earth land mask, canvas, ~30 fps, paused in background tabs, still frame for reduced motion)
- Rotation map: tap a sector to keep it selected (trail highlighted, others dimmed); tap elsewhere to clear
- Tech accents: dot-matrix backdrop, glowing active controls, translucent cards

## 0.5.0 · 2026-12-13

World markets board on the Overview.

- Markets card by category: Equities (S&P 500, Nasdaq 100, Euro Stoxx 50, DAX, FTSE 100, Nikkei 225,
  Emerging markets), Commodities (gold, silver, Brent, WTI), Bonds (US 2Y/10Y/30Y, Bund 2Y/10Y)
- 1D / 1W / 1M / YTD switch; yields in % with changes in basis points; 2× normal-day badge
- Indices and commodities get full volatility pages; new yield sources: US Treasury CSV, Bundesbank

## 0.4.0 · 2026-12-13

Polish: usable statistics, written-out names, haptic design.

- Volatility shown as a normal daily / weekly / monthly move, today's move as a multiple of a normal day,
  next-month 68% / 95% price ranges, Low–Extreme levels, big days vs expected, VIX implied daily move
- Sector and ticker names written out everywhere (market and strategy pages)
- Rotation map without overlapping labels; volatility list as two-line rows with wrapping filter chips
- No pinch zoom, no horizontal overflow, no layout jump when switching tabs
- Animated background, card depth, press feedback and view transitions

## 0.3.0 · 2026-12-13

Redesign: mobile-first, minimal and technical.

- Bottom tab bar on iPhone (Market · Strategies · History), sticky sub-tabs, home-screen install
- Market split into Overview (pulse strip, regime tiles, signals, sector heatmap, biggest σ moves),
  Rotation and Volatility tabs; explanations moved behind (i) buttons
- Strategies as cards with sparklines; strategy pages split into Performance / Signals / Returns / Setup
- Geist and Geist Mono (self-hosted), new colour tokens, touch-enabled chart crosshair
- Shorter rule-based signals (title + one data line)

## 0.2.0 · 2026-12-13

Market overview becomes the home page; strategies move to their own tab.

- Market page: adaptive volatility ranges (EWMA σ moves with 2σ flags, realized vol vs its
  1-year normal range, percentiles, Bollinger bands, forward expected-move cone, volatility cone),
  sector rotation (RRG-style map, dollar-volume share shift, time-of-day adjusted RVOL,
  intraday leaders/laggards), risk-appetite spreads with z-scores, regime tiles (VIX, VIX term
  structure, correlation, breadth), and a rule-based "What stands out" summary
- Strategies tab: lifecycle status per strategy and an Evolution card with config versions
- Hourly refresh during US market hours; metric history is still recorded once a day
- Config hash now changes only when a strategy's family or parameters change
- Docs: `docs/MARKET.md`

## 0.1.0 · 2026-12-13

Initial foundation.

- Python engine: data loader (Yahoo Finance with Stooq fallback, cache, synthetic mode),
  next-day-execution backtester with turnover costs, performance metrics
- Strategies: pairs trading with cointegration gate (5 pairs), sector-rotation momentum,
  multi-asset time-series trend, ETF-vs-basket tracking-error stat-arb on XLK and XLE
- Static dashboard: overview, per-strategy pages, changelog; dark and light themes
- GitHub Actions: CI (lint, tests, smoke run) and a weekday data build that deploys to Pages
- Docs: plan, data, strategies (with assessment of arbitrage and market making), dashboard design
