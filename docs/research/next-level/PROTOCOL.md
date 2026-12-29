# Next-level research programme: protocol (frozen 2026-12-22, before any new test)

Owner's goal: strategies good enough to be worth a live paper test. Owner's first rule: **no test may
be bent to look good.** A finding of "nothing passes" is a valid result. Nobody (worker,
orchestrator, main session) may change sections 3 to 6 after the first new backtest has run; a
mistake in them is fixed by a dated amendment at the end of this file, with the reason.

This file adds to `docs/RESULTS.md` (file contract, lag 1, costs) and `CLAUDE.md`.

## 1. Starting point

- 30 strategies, 18 overlays, about 5,000 counted trials on US equities and ETFs. None passed.
- The 2022+ holdout has been read for the S&P 500, Nasdaq-100, sector and index-ETF families. For
  them it is **semi-out-of-sample**: report it, never call it untouched.
- No delisted stocks before 2026 in the store (25% of index members missing in 2005-2021): stock-level
  results before about 2019 are biased upwards.

## 2. Order of work

1. Audit of what exists, data assessment, literature (parallel).
2. The main session picks candidates from written proposals and freezes one pre-registration per
   candidate in `docs/research/next-level/prereg/<id>.md` **before** its first backtest: economic
   reason, sources, universe, exact signal, timing, sizing, costs, parameter grid (small), benchmark,
   development period, locked period, replication set, what would falsify it.
3. Development on the development period only.
4. Freeze (parameters, code commit), then **one** read of the locked period and the replication set, done
   by someone who did not develop the strategy.
5. Independent re-implementation from the pre-registration text alone, by another agent.
6. Combination and red-team review.

## 3. Timing, costs, data

- Lag 1 or a price really seen before 15:40 ET. No value may be used before it was published (filing
  acceptance time, release calendars, index membership as of the date). First-release data for macro series
  or a stated publication lag.
- Costs per side, base case: liquid US ETFs (SPY, QQQ, IWM, TLT, GLD ...) 2 bp, other ETFs 5 bp, S&P 500 stocks
  5 bp, smaller stocks 15 bp or half the measured spread if larger, futures 1 tick plus fee, crypto on Alpaca the
  real taker fee (look it up, about 25 bp) plus spread. Shorts pay borrow (50 bp a year general collateral, more where hard
  to borrow). Leverage above 1 pays the T-bill rate plus 1.5%. Every headline also at double cost.
- Idle cash earns the T-bill rate only if stated, and then the benchmark comparison uses excess returns.
- Futures data: returns from the same contract, rolls explicit; a back-adjusted level is never used for a
  percentage return. Index levels that cannot be bought are replaced by the ETF or future.
- Every dataset gets a data sheet (source, licence, survivorship, adjustments, known errors) and passes the
  checks of section 7 before it is used.

## 4. Statistics (all required for every candidate)

- Sharpe ratios on excess returns, with a 95% stationary block bootstrap interval (at least 2,000 draws).
- Walk-forward with a plateau choice or, preferably, an **average over the whole pre-registered grid**
  instead of a single best cell. Show the full grid.
- Newey-West alpha and t-statistic against the right benchmarks: SPY (or QQQ) and, for equity strategies,
  market, size, value, momentum, quality factors.
- Deflated Sharpe with (a) the candidate's own trials and (b) all trials of this programme; probability of
  backtest overfitting (CSCV) where the grid has 8 cells or more.
- Year table, sub-periods, contribution of the best 10 days and the top 5 names, maximum drawdown, time under water.
- Power: the smallest Sharpe the sample could detect at 80% power, so that "not significant" can be read properly.
- Programme-wide: Benjamini-Hochberg at 10% over all candidates' confirmatory p-values.

## 5. Trial register

`docs/research/next-level/registry.csv`, append-only: `timestamp, team, candidate, hypothesis_id, params,
dataset, period, purpose (dev|locked|replication|robustness), result_sharpe, note`. Every configuration whose
performance was looked at gets a row, failures and bugs included. No register row, no result.

## 6. The bar (fixed now)

> Since 29 December 2026 amendment A17 says when a strategy is worth a live paper trade ("Passed"). The criteria and tiers below stay as the measure of how strong the proof is.

**Tier A, "promising, worth a live paper test"**, needs all of:

1. An economic reason and published evidence that is older than our test, or an equally strong prior.
2. Net, lag 1: the 95% interval of the walk-forward or grid-average Sharpe lies above zero, and the Sharpe stays
   positive at double cost.
3. It adds something: Newey-West alpha t of at least 2.0 against its benchmark (3.0 if there is no published
   evidence), **or**, for a diversifier, a paired-bootstrap improvement of the Sharpe of the SPY/T-bill or core
   portfolio with an interval above zero.
4. Deflated Sharpe at least 0.95 on its own trials; overfitting probability at most 0.20.
5. The locked period has the same sign and at least half the development Sharpe.
6. It replicates with the frozen rule on at least one dataset that nobody in this project had used (earlier
   decades, other markets, other instruments), same sign, t of at least 1.5.
7. Plateau: at least 70% of the grid has a positive net Sharpe. No single year supplies more than half of the total
   return and removing the best 10 days leaves it positive.
8. Tradable on Alpaca with 100,000 USD and whole shares (or stated otherwise).
9. The independent re-implementation agrees: daily correlation at least 0.99, Sharpe within 0.05.

**Tier B, "interesting, watch"**: 1, 2, 5, 7 and 8 hold, and either 3 or 6. Named as unproven.
**Tier C**: everything else. Written down with the reason, not tuned further.

Portfolios of strategies follow the same bar; weights come from a rule fixed in advance (equal risk or inverse
volatility), never from a search over in-sample weights.

## 7. Data checks before use

Duplicates, gaps against the exchange calendar, zero or negative prices, unexplained jumps (checked against
splits and dividends), stale runs, time zone, agreement with a second source on a sample of at least 50
instrument-days, delisting coverage, and a reproduction of one published number from the data.

## 8. Rules for everyone

- Download only from public sources that allow it, without logging in, creating accounts or getting around
  a paywall, captcha or bot check. Polite rates. Do not use the owner's API keys (Alpaca, Twelve Data). Never run
  downloaded code. Raw data goes to `data/store/ext/<dataset>/` in the main checkout and is never
  committed (the repo is public).
- Do not touch: `config/paper.yaml`, `history/paper/`, `.github/`, the live site data, existing records.
  No orders, no pushes, no merges.
- The machine has 10 cores and 32 GB: one worker uses at most 2 processes and 4 GB.
- Cite only sources you opened. Mark what is measured, what is quoted and what is a judgement.
- Report failures as they are. A bug found late invalidates the affected rows: mark them, rerun, say so.

## Amendments

**A1, 22 Dec 2026, 02:13, before any new strategy was run.** Financing above 1x costs the T-bill rate plus **2.5%**, not 1.5% (section 3). Reason: team 1C read
Alpaca's page: 6.75% on margin with bills near 4.3%. Stricter, applies to all candidates; where a pre-registration says 0.015, 0.025 is used.

**A2, same time.** The MTUM/QUAL/USMV/VLUE mix for 2014-2025 counts as seen: a worker of team 1C averaged published yearly returns although no performance was to be
computed (about 1.4 points a year behind SPY). Registered.

**A3, same time, reading of paper results.** Paper-account closing orders may fill at the current quote, sometimes partly, instead of at the auction price (a forum
post by Alpaca staff, not confirmed by us). Every paper test therefore compares its fills with the official close before its returns are interpreted.

**A4, 22 Dec 2026, 02:26, before any new strategy was run; decided on simulated data only.** Criterion 4, overfitting probability (PBO). PBO measures the harm of picking
the best cell in sample. All 13 candidates report the average over the whole grid; nothing is picked. The calibration on simulated strategies shows the gate
rejects 85 to 89% of *truly good* strategies whose cells are equally good, because the in-sample winner of equals is random. That is a mistake in the bar, not strictness.
For candidates whose headline is the grid average PBO is therefore **reported, not a gate**. It stays a gate wherever a cell or a fold choice is the headline.
*Condition, fixed now:* the change holds only if the final calibration shows, without the gate, a complete Tier A rate of at most **1.0%** for strategies with no edge and at most
**2.5%** for market exposure without alpha (each with at least 2,000 simulated candidates). If either is missed, the gate stays. The deflated Sharpe half of criterion 4, the plateau rule of
criterion 7 and everything else are unchanged. Both verdicts, with and without the gate, are shown for every candidate.

**A5, same time.** Criterion 6, published portfolios: sets of portfolios sorted on returns that skip the most recent month (French prior 2-12, JKP `ret_12_1`) use no price of the
fill day in the signal, so the same-close objection does not apply. They count for `mom_div` and `loser_eom`. Sorts that use the formation day itself (`eq_composite`) do not count.

**A6, same time.** Criterion 3: the gate is the alpha against what the pre-registration names as benchmark (SPY where it says "none"). Regressions on further factors are reported
next to it and enter only where the file's falsification rules name them (`stockbond_flow`: SPY, IEF and rev5).

**A7, same time.** Criterion 7 with monthly data: "best 10 days" becomes the best 3 months (stricter in proportion).

**A8, same time.** `stockbond_flow`: the locked period is computed normally, but because its public result was known the candidate can reach Tier B at most.

**Condition of A4 checked, 22 Dec 2026 (reported by team 2A).** Complete Tier A without the PBO gate: no edge 0 of 3,000 (95% interval 0.00 to 0.13%, limit 1.0%), market
exposure without alpha 4 of 3,000 = 0.13% (0.05 to 0.34%, limit 2.5%). Harsher readings (diversifier route; criterion 6 dropped altogether): at most 0.47%. A4 is in force. Criteria 1, 8 and 9
are assumed satisfied in the simulation, so these are upper bounds in that respect. The no-edge run continues to 9,030; a figure that moves above the limit revokes A4.

**A9, 22 Dec 2026, 05:59. Confirmatory p-value for Benjamini-Hochberg (section 4), which the protocol had left open.** One p-value per candidate, 13 in all, on the development headline (grid average, net):
`alpha` candidates: one-sided Newey-West p of the alpha against the benchmark of criterion 3 (the largest p where several are named); `diversifier` candidates: one-sided Newey-West p of the alpha against SPY
(the spanning test, the regression form of "improves the SPY and T-bill portfolio"). Team 2A had suggested the p of the mean excess return; that is too easy, because any strategy that holds shares or bonds passes it. A candidate that is stopped early counts with p = 1. The result is
shown for every candidate next to its tier; as in section 6 it is not a tenth criterion. Seen when this was written: the results of `ind_trend`, the gate of `xs_premia`, the re-implementer's development figures of the first `mom_div` version.

**A10, same time. Site records.** `ret` is the net TOTAL return (idle cash at the T-bill where the candidate earns it), with the T-bill in the column `rf`; the Sharpe ratio is on the excess return and labelled so. That is the convention of `quantdesk/evidence.py`
(team 2B), so new and old records are comparable. Records must pass the same disclosure check: no file from which prices of one instrument or a licensed series could be rebuilt (relevant for `tsy_eom`, and for candidates on French, JKP, OSAP or futures data:
statistics and coarse aggregates only).

**A11, same time. Reading of a pass.** Before any Tier A result is called skill, its alpha against the reported factors (market, size, value, momentum, and quality or credit where relevant) stands in the same sentence. The calibration does not cover strategies that merely hold another known premium.
`multi_premium`: a cap surplus without `rb_core` history stays in cash.

**A12, 22 Dec 2026, evening, after all tests of the programme and the four follow-up tests were finished. Rule for everyone (section 8): the knowledge base.** A result is not finished until its entry exists in
`docs/research/knowledge_base.yaml`: idea, economic reason, source, data and period, every dataset and period read (also replication sets, and what was deliberately left unread), headline with interval, benchmark, verdict,
failure class, trials, and what would have to be different for a retest. This holds for every outcome, for tests that are stopped early, and for exploratory work, which is marked as such. Before a pre-registration is proposed,
its author searches the knowledge base and names the closest earlier entries and what is different. Reason: by 22 Dec 2026 the desk had about 110 tested or explored hypotheses spread over five snapshot folders, sixteen result folders, eight
team reports and several branches, and no index. The rule changes no criterion of sections 3 to 6 and no result. Guide: `docs/research/KNOWLEDGE_BASE.md`. Checked by `tests/test_knowledge_base.py`.

**A13, 23 Dec 2026, on the owner's decision of that day (`docs/research/department-review-2026-12/DECISION.md`, section 8, point 9), before any test of the new batch was run. Second versions.** Section 6 said of Tier C: "Written down with the reason, not tuned further." That sentence is replaced by: a strategy that misses the bar is written down with the reason and may be developed further when the owner asks for it or when its result names a specific, repairable cause. Conditions, so that development does not become a search for a lucky version:
(1) every further version gets its own id and its own pre-registration, frozen before its first run, with the first version named as `parent` and the one change stated, one change at a time;
(2) every version's rows count in the register, and a version's deflated Sharpe is computed on the trials of its whole line (parent and all versions);
(3) a period that an earlier version of the line has read is not unseen for the later one: the record says "not blind", the tier is capped at B, and the judge of a developed strategy is data no version has read (a later period, another market) or the forward paper test;
(4) the result of every version stays on the site and in the knowledge base, the unsuccessful ones included.
The bar itself (criteria 1 to 9 and the tiers) is unchanged. Also by the owner's instruction of 23 Dec: for the batch of that day the lead writes and freezes the pre-registrations and runs them without a separate approval of each file; the owner receives them with the results.

**A14, 23 Dec 2026: one technical re-read of the locked period of `trend_factor` (lead, 23 Dec 2026, technical re-read, rule unchanged).** Fault: the first read (17:00:56 UTC, `reader-sonnet-trend_factor`) stopped at the momentum comparison book, because the runner gave the comparison rows registry params without a grid cell and the engine refuses that on a locked panel; `locked.json` was not written. Fix: in `tests_trend_factor/report.py`, `run_books`, the comparison rows' params also carry `grid`. The rule, the grid, the costs and the pre-registration are unchanged. No falsifier figure had been seen; the reader had seen the excess Sharpe of the two cells. In `locked_reads.csv` both reads stay: the first row's `kind` is changed from `locked` to `locked_failed_technical` (nothing else, no row deleted). This allows one re-read and no further one.

**A15, 23 Dec 2026: one technical re-read of the replication set `us_published_parts` of `short_term_mix` (lead, 23 Dec 2026, technical re-read, rule unchanged).** Fault: the first read (18:17:15 UTC, `reader-sonnet-short_term_mix`) stopped while loading the data, because one French industry series has a hole from July 1943 to June 1944 and the series loader refuses holes; the set is evaluated from July 1951. No panel was built and no figure was computed or seen. Fix: in `tests_short_term_mix/data.py` the French table is read from January 1945. No rule, parameter or evaluated month changes. In `locked_reads.csv` both reads stay: the first row's `kind` is changed from `replication` to `replication_failed_technical`. This allows one re-read and no further one.


**A16, 24 Dec 2026, on the owner's standing rule of that day (`docs/WORKPLAN.md`, "Standing rule: retest on better data"), before the first rerun. Reruns on better data.** When a dataset gains companies that disappeared, or is brought to a higher quality, the
frozen rules whose records beat or narrowly trailed their benchmark are run again. A rerun is no new version of a strategy (A13) and no test of one: it asks what the old record was worth.
(1) *Identity.* It has its own id, `<parent>_d1` (`_d2` for the next data state), and names the parent. Rule, parameters, grid and costs are taken unchanged from the parent's frozen file or record; nothing is tuned.
(2) *Order.* A pre-registration is frozen before the first run on the new data. One file may cover several reruns. It fixes the window, which source goes first, how a company is identified, what a delisting pays and how the result is read.
(3) *Not blind.* Every period was seen. A rerun can never raise a tier, pass a criterion or open a paper book by itself. It can lower the trust in a record, and the record then says so.
(4) *Register.* All rows have the purpose `robustness`. A rerun counts as one trial in the count of its parent's line, however many rows (cells, forms, delisting tables) it writes.
(5) *Result.* It states the old figure, the old path executed again today on the old data (which separates changes of code and corrections from the effect of the data), the figure on the new data, and the difference between the last two with a 95% interval from a paired bootstrap that draws whole months. All on the same days.
(6) *Data.* The dataset text of every row holds the version codes of the data read; the run stops if the store no longer holds them.
(7) *Knowledge base.* Each rerun gets its own note in the parent's line, whatever it finds (A12).
The bar (criteria 1 to 9 and the tiers) is unchanged.

**A17, 29 Dec 2026, on the owner's decision of that day. "Passed" means worth a live paper trade.** His words: "ich würde gerne die Hürden etwas umbauen bzw. umschreiben, denn für mich gilt eine Strategie als passed wenn die Testergebnisse so gut waren, dass es sich lohnt diese als Live Paper trade aufzunehmen. Klar sind dann langzeit live Ergebnisse nicht vorhanden, aber die werden dann ja aufgesetzt. [...] Du kannst auch irgendwo klein notieren dass Passed nicht heißt, dass sie bewiesen profitabel ist aber dass auf allen getesteten Daten ein Edge gefunden wurde und dies jetzt an live Daten bestätigt werden muss."
A strategy is **Passed** when all six hold, the same for every strategy:
(P1) it is a strategy with a written rule and a reason, not a measurement and not a variant of a record that is listed beside it (the `__ov_` overlays are none);
(P2) it earned after costs in the years it was built on and in the later years kept apart: Sharpe ratio above T-bills over zero in both, the later one at least half of the earlier;
(P3) it was strong enough in the later years to be worth the effort: Sharpe ratio at least 0.75, and at least 0.5 at double costs;
(P4) it beat its yardstick in both: return beyond the benchmark (alpha) above zero and a Sharpe ratio not below the benchmark's; a book with as much long as short has T-bills as its yardstick;
(P5) on every further set of data from the market it trades (other years, another exchange or source for the same kind of asset) it earned after costs and did not fall behind the yardstick. Results of the rule in other markets decide nothing; where they were worse, that is a weak point and stands beside the word;
(P6) it can be traded as tested, was recomputed or repeated without an open error, and no condition written beforehand that refutes it has been met.
*Weak points* do not undo the word and always stand beside it: later years known when the rule was chosen, a fading signal, few names or days that carry it, the largest loss.
*What it replaces:* Tier A as the meaning of "worth a live paper test", nothing else. *What stays:* criteria 1 to 9 and the tiers, as a measure of how strong the proof is; the words of frozen plans (CONFIRMED, NOT SHOWN, AGAINST) and every verdict already printed. No strategy has reached Tier A. Passed is no order to start a depot: that needs the owner's yes each time. "Proven" is used for nothing before live results.
*Said openly:* this rule was written after the results were known. The 0.75 in P3 was chosen with the table of all records in view (of 81 strategy records without the overlays 39 meet P2, and 13 of these reach 0.75), so the rule sorts what is there and is no test of it. From now on it stands before the results.
*P5 was changed on the same day, after its result had been seen.* The first wording was: "on every further set of data on which the rule, or the same rule in another form, was tested, it earned after costs and did not fall behind the yardstick". It asked for every market and had kept `best_stock` out, because its twelve-month form trailed in Toronto. The owner objected: "die besten drei Aktien kaufen wir ja auch garnicht in Kanada oder? Wieso ist das dann ein Kriterium wenn dieser Markt garnicht gehandelt wird". The new wording holds for every strategy alike. All records were gone through again; the change let in two: `best_stock` (its half-year form with three names) and `ndx_gold_mix` (out before for the broad US market and gold, 0.01 below the index, which it does not trade). It put none out, and no other record had hung on P5 alone.
*Where:* `config/passed.yaml` is the only place that gives the word, with the source of every answer to P1, P5 and P6 and the reason for each candidate that did not pass; P2 to P4 are read from the records and checked by `tests/test_passed.py`. All records at a glance: `python -m quantdesk.passed`.
