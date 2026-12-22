# Team H annex: the six deliverables in full

Paths are relative to `<repo>` unless they start with `H:` (this team folder).
"Judgement" marks an estimate of Team H; everything else is a record or a computation. Nothing here is pre-registered. No
strategy was run and no return series was read: zero variants tried.

## 1. Effort audit

The repository is ten days old (first commit 13 Dec 2026). 350 non-merge commits on all branches: 36 on 13 Dec, 77 on
21 Dec, 230 on 22 Dec (`git log --all`; H:`effort_audit.py`).

| Area | Commits, all branches | Share | Main only: commits | Main only: hand-written lines |
|---|---|---|---|---|
| (a) Infrastructure, data layer, dashboard | 96 | 27% | 59 (52%) | 32,925 (20%) |
| (b) Research method and corrections | 49 | 14% | 5 (4%) | 53,936 (32%) |
| (c) Testing ideas | 171 | 49% | 24 (21%) | 73,711 (44%) |
| (d) Paper trading | 10 | 3% | 10 (9%) | 5,655 (3%) |
| Generated data commits | 24 | 7% | 15 (13%) | 731,168 (not counted) |

How to read it. Main carries two squash commits (`9d28c01`, `4dd87b9`) that hold most of the research, so commits on
main overstate infrastructure and lines on main overstate research. The all-branch commit count is the fairest single
view. Classification is by file path (rules in the script); a commit goes to the area with the most hand-written lines.
84 of the 171 "testing" commits are process steps by their subject line (freeze, ruling, clarification, review,
re-implementation, probe).

Is the balance right? Three points.

- **Infrastructure at 27% is not the problem it looks like.** Most of it is the first day (market page, globe, world
  board) and the 21 Dec data layer for the market page (`docs/WORKPLAN.md`, task T4). That is a separate product (the
  market overview of `docs/PLAN.md`, section 1) and it works. But it produces no trading evidence, so it should stop
  growing while the research question is open.
- **Method at 14% is cheap for what it caught** (section 2).
- **The real imbalance is inside (c):** 43 strategies and a 44th today, all on the same two decades of US prices, and
  nothing spent on data that would remove the largest known bias. That is an allocation error of ideas, not of hours.

## 2. Process audit

**What it caught.** `docs/research/next-level/corrections.md`, table "Before and after"; differences by H:`analysis.py`.

| # | Record | Before | After | Move | Cause (corrections.md, "What was corrected") |
|---|---|---|---|---|---|
| 1 | `meanrev_etf_fresh` | 0.73 | 0.00 | −0.73 | traded at the close that set off the signal |
| 2 | `pairs_distance` | −0.18 | −0.89 | −0.71 | same-close fill; liquidity filter saw later dividends; cost and cash |
| 3 | `meanrev_etf_book` | 0.59 | −0.02 | −0.61 | same-close fill |
| 4 | `qm_parabolic_short` | 0.44 | −0.06 | −0.50 | same-close fill; filter look-ahead |
| 5 | `meanrev_index_etf` | 0.78 | 0.30 | −0.48 | same-close fill |

Next: `qm_episodic_pivot` −0.37, `meanrev_etf_opt` +0.35 (the yearly re-choice picks other settings: "a sign of noise, not
of an edge"), `pairs_coint` −0.32. 8 of 30 headlines moved by 0.2 or more, 20 fell, 7 rose, median move 0.085. Also
caught: six records labelled out of sample that were not (`mom_rot_ndx100` 0.50 against 0.27 walk-forward, and 0.17 when
the whole design is repeated each year); deflated Sharpes near 1 that tested against zero instead of the market (SPY
itself scores 0.98); a wrong company in the price store (`EP`); a cache keyed on `id()`; a combination bug found only by
the second implementation (`docs/research/next-level/audit/AUDIT.md`, sections 2 and 6). One overlay had come out as
"passed" before the rule was tightened.

**What it costs per idea.** 13 ideas from the frozen protocol (00:18) to the last verdict (about 11:05) on 22 Dec:
10.8 hours wall-clock with parallel agent teams. Per idea on average: 2,586 lines of test code, 577 lines of blind
re-implementation, about 110 register rows (1,464 in all: 784 robustness, 255 locked, 241 replication, 182 development),
12 commits, a share of 11 protocol amendments and 23 clarification rulings, on top of a 14,177-line bench calibrated on
54,072 simulated candidates (H:`analysis.py`; `docs/research/next-level/bench/VALIDATION.md`). In owner hours that is
almost free. In agent compute it is the whole budget, and no record of that cost exists (not checked, cannot be).

**Where it is too heavy.**

- Blind re-implementation and a one-reader locked read for ideas that fall at their own development falsifier
  (`xs_premia` −0.71, `eq_composite` −0.24% a year, `loser_eom` −0.05, `stockbond_flow` 0.15). Gate these steps: no
  re-implementation and no locked read unless development clears the falsifiers.
- Nine conjunctive gates. The project's own table shows the conjunction, not any one gate, kills good strategies: at a
  true Sharpe of 0.5 and 15 years, the interval passes 59%, the deflated Sharpe 40%, the locked period 69%, replication
  69%, and all together 16% (`VALIDATION.md`, 3.2).
- A protocol "frozen" at 00:18 and amended eleven times by 05:59. A4 removed a gate that rejected 85 to 89% of truly
  good strategies. Freezing fast is not the same as freezing well.

**Where it is still too weak.**

- **The holdout is semi-read and nobody stops using it.** 2022+ is read for the S&P 500, Nasdaq-100, sector and
  index-ETF families (`PROTOCOL.md`, section 1). Six of 13 December locked periods were "a check, not a test"
  (`ideas/IDEAS.md`, section 3). The running `tech_momentum` pre-registration locks 2019-2026 on S&P 500 members
  (`.claude/worktrees/tech/docs/research/technical/prereg/tech_momentum.md`), years that `loser_eom`, `eq_composite`
  and `mom_div` have read on the same universe. The protocol counts reads; it has no rule that says a window is spent.
- **Survivorship before 2022.** 25% of index members have no prices in 2005-2021, bias 1 to 4 points a year
  (`docs/research/live-candidates-review.md`, section 1). The delisted set found on 22 Dec was rejected for unclear
  origin (commit "delisted-stock set of unclear origin stays out of all tests", branch `research/next-level`). The
  protocol notes the bias and then lets the next stock idea develop on exactly those years.
- **One sample, many looks.** About 1,450 distinct trials in the old work (`AUDIT.md`, 2.8) plus 1,464 register rows,
  nearly all on US prices 2005-2026. The deflated Sharpe corrects within a candidate; nothing corrects for the desk
  having seen the same crashes (2008, 2020, 2022) forty-four times.
- **Benchmark choice.** Headlines are Sharpe above T-bills, which any holder of shares earns; the audit itself says
  "the alpha columns are the ones that count". For diversifiers the gate is alpha against SPY (amendment A9), which
  any bond, gold or crypto holding passes: that is why 7 of 13 pass Benjamini-Hochberg and none is skill
  (`results/programme_bh.json`; amendment A11 concedes the point). The right benchmark is the cheapest passive book
  with the same exposures, fixed in the pre-registration.
- **Reviewers of one kind.** Lead, worker, re-implementer and red team are agents of the same family. That catches
  arithmetic (it did) and misses shared blind spots: nine same-close records stood for a week until the owner's realism
  rule of 21 Dec. The December red team was "cut short" (commit `5f64540`). The audit's priors were set "by someone who
  had read the project's results" (`AUDIT.md`, section 6).
- **No power gate before a test.** The power table exists and was not used to decide what to run.

## 3. The hard question

**What "zero of 43" tells us.** Less than it seems about the ideas, a great deal about the plan.

- The bar passes a true Sharpe of 0.3 in 2.1% of cases, 0.5 in 16%, 0.8 in 59% (15 years, ideal conditions;
  `VALIDATION.md` 3.2; "real chances are lower"). Null strategies pass in 0 of 9,030.
- The ideas' own priors: probability of a real net effect 0.25 to 0.65, net Sharpe 0.05 to 0.50, mostly premium or
  beta with a stated "gain" of +0.03 to +0.10 over the static alternative (`ideas/IDEAS.md`, section 1).
- Together (H:`analysis.py`): expected Tier A among the 12 ranked ideas 0.51 at most (0.30 with 10 years); chance of
  zero passes 59% (74%). So the December result is the modal outcome under the hypothesis that the ideas were good.
- The older 30 are different: several lose before costs, and the best alpha t (1.96) is what the luckiest of 30
  skill-less strategies shows (`AUDIT.md`, section 1). A prior fitted to their 30 estimates has a mean information
  ratio of −0.21 (same file, section 6; the audit warns against using its spread).

**Base rates from outside** (web search on 22 Dec 2026; abstracts and summaries, not the papers' tables).

- McLean, Pontiff 2016, Journal of Finance: 97 predictors, returns 26% lower out of sample, 58% lower after publication.
- Hou, Xue, Zhang 2020, Review of Financial Studies: 65% of 452 anomalies fail |t| 1.96 with microcaps controlled,
  82% at 2.78; 96% of the trading-friction category fail. Price-only rules live in that category.
- Chen, Velikov 2023, JFQA: after costs, decay and data mining the average anomaly nets about 4 bp a month, the best
  about 10 bp. On 10% volatility that is a Sharpe of 0.05 to 0.12.
- Suhonen, Lennkh, Perez 2017, Journal of Portfolio Management: 215 bank strategies, median Sharpe 1.20 in backtest,
  0.31 live.
- Wiecki et al. 2016 (Quantopian, 888 algorithms): backtest Sharpe explains 1 to 2% of out-of-sample Sharpe
  (secondary summary).
- Chague, De-Losso, Giovannetti 2019: 97% of persistent Brazilian day traders lost money.
- The project's own literature review rejected about 70 of 90 popular ideas on published evidence and found technical
  indicators "untested rather than refuted; the prior is low" (`ideas/IDEAS.md`, sections 4 and 7;
  `.claude/worktrees/tech/docs/research/technical/EVIDENCE.md`).

**Posterior (judgement).**

| Statement about price-only daily rules on liquid US stocks and ETFs, free data, retail costs | Probability |
|---|---|
| The space holds a rule with true net Sharpe (or alpha IR) of 0.8 or more | 4% (2 to 8%) |
| It holds one of 0.5 | 15% (8 to 25%) |
| It holds some real net edge of 0.2 to 0.5 (best candidates: the 15:40 index reversal, diversified trend) | 55% (40 to 70%) |
| The protocol certifies one within 6 months of more of the same | 10% (6 to 20%) |

Reasoning for the last line: 25 more ideas, 15% of them real at 0.3 to 0.5, 3% pass rate for those after decay and a
spent holdout, 0.13% false passes: 13% (H:`analysis.py`, scenarios 6.5% / 13% / 41%), cut to 10% because the best-ranked
ideas are already used.

**Is the space exhausted?** For the stated goal, yes. Not because every rule was tried, but because (i) the families
with any prior were tried and their best members show alpha t of 0.9 to 1.7, (ii) what remains has lower priors by the
project's own ranking, (iii) the sample cannot certify an edge of the size that could exist, and (iv) the unseen data
that would be needed is being used up faster than the calendar supplies it. More tests here convert holdout into
noise. The one honest open item is the 15:40 reversal (alpha 2.0% a year, t 1.7, `AUDIT.md`), and its pre-registered
replication on the DAX came out at −0.27 (`results/index_reversal_live/RESULT.md`).

## 4. The paper book

**Facts.** Six books, equal sleeves, started 22 Dec 2026 (`config/paper.yaml`). They are about two independent bets,
1.6 in stress; about 70% of capital is momentum or trend (`AUDIT.md`, sections 4 and 5). The pre-trade review said: do
not forward-test `dual_momentum_etf`, and run the core book instead of its components, not on top
(`docs/research/live-candidates-review.md`); all six were approved in chat the same day (`docs/WORKPLAN.md`). The books
trade the frozen parameters of the 14 Dec records, which the corrections showed were chosen on the judged years; the
core book's volatility history comes from files in which the reversal trades at its own close and earns no interest
(`corrections.md`, "The paper account"). At 100,000 USD whole-share rounding puts the stock books 3 to 4 points off
target and the core about 10 (`docs/PAPER_WORKFLOW.md`). Paper closing orders may fill at the quote instead of the
auction (`PROTOCOL.md`, A3).

**What it can show.** Things measured as paired differences, which are tight within weeks: slippage of fills against
the official close; whether the IEX snapshot at 15:38 gives the same entry and exit flags as the tape (`ibs_check.csv`);
whether the account tracks the model book; whether the clock, the netting and the ledger survive holidays, partial
fills and missing snapshots. That is real and worth having.

**What it cannot show.** Edge. One year detects a Sharpe of about 2.8 at 80% power ((2.8/SR)² years, the arithmetic of
`ideas/IDEAS.md`, section 2); an information ratio of 0.4 needs about 49 years. The audit says so in one sentence:
"One year of paper trading cannot confirm or reject any of these books."

**The risk.** A momentum-heavy book with market beta of 1.2 in a rising year will show a large positive number on a
dashboard next to the words "live" and "paper". That number will be remembered and the intervals will not. Six
correlated books also give six chances for one to look good. This is the slow way of fooling ourselves: the backtest
was corrected by an audit; the forward test has no auditor except rules written before the data arrive.

**Decide in advance (today).**

1. Purpose: implementation test. The words "validated", "works live" and "outperformed" are not used for any book
   before 31 Dec 2027.
2. On 31 March 2027 (about 65 sessions) decide only: mean slippage per side against the official close (above 10 bp
   on the stock books: cost assumptions are doubled in every record); IBS entry or exit flags disagreeing on more than
   5% of days: the 15:38 book ends; account-minus-model tracking beyond 25 bp a month unexplained by rounding: fix
   before anything else.
3. Performance is read once, on 31 Dec 2027, per book as "inside or outside the 5 to 95% band of its own lag-1
   backtest distribution over 250 days", with the band computed and committed now. Inside the band is "no
   information", not "confirmed".
4. No book is added, removed, resized or re-tuned because of paper P&L. Changes only for the reasons in 2.
5. Ask the owner to cut to three books: the core (alone), the sector rotation as a labelled null reference, the 15:38
   reversal. Two momentum books plus a core that contains both test nothing extra.

## 5. Options

Effort in working days of owner plus lead-agent sessions over three months (judgement). Probabilities are judgements;
the Tier A bar is unchanged in every column.

| | A. Stay the course | B. Same method, new hunting ground | C. Change the game | D. Allocator core, niche-only moonshot |
|---|---|---|---|---|
| What | 25 to 40 more ideas in the same space | Bought data; 4 to 6 structurally different premia; goal redefined against a volatility-matched SPY and cash blend | Pre-registered premia allocator; machinery used for risk and implementation; small time-boxed moonshot | C, with survivorship-free stock data and the moonshot limited to capacity-limited niches |
| Data cost a month | 0 | about 200 USD | 0 | about 55 USD |
| Effort, 3 months | 10 days | 25 days | 10 days | 15 days |
| Produces in 3 months | 25+ further Tier C files; the 2019-2026 window fully spent | Clean stock panel; 4 to 6 verdicts on new data | An allocator running in paper with a measured cost and tracking record | The same, plus 3 niche verdicts |
| P(at least one Tier A in 6 months) | **10%** | **20%** | **5%** | **15%** |
| P(a book worth running, by a bar fixed in advance) | 0% | 30% | 75% | 75% |

**B, the premia to name.** (1) Equity factors in small and mid caps on a survivorship-free panel with point-in-time
fundamentals: the literature's edge sits below the S&P 500 (`ideas/IDEAS.md`, section 4), and `eq_composite` showed it
is gone in large caps. (2) Month-end and flow effects in Treasuries: `tsy_eom` had a development t of 3.1, stayed
positive in the locked period and failed only abroad. (3) Closed-end fund discounts and the muni January effect, with
bought net-asset-value history. (4) Trend plus carry across futures, which needs futures data and a futures broker;
Alpaca has none, so criterion 8 fails as written. (5) Volatility carry with defined risk, which needs option data; the
project's own review puts its alpha near zero for 15 years. B's weakness: a redefined goal ("beats a matched blend with
an interval above zero") hits the same power wall. `multi_premium` against 60/40 is +0.12 with an interval of −0.36
to 0.51. Changing the benchmark does not buy sample length.

**C, the case.** It is the only option whose success does not depend on finding something the literature says is
mostly not there. The evidence is in the house: `rb_core` positive in four samples, `multi_premium` 1.09 / 0.78 / 0.83
with largest losses of −5.5% and −9.6% against −17.6% and −21.2% for 60/40
(`results/multi_premium/RESULT.md`). Its honest label is "not shown to beat 60/40". The research machinery then has a
job it can do: costs, rounding, rebalancing bands, cash yield, tax of turnover, drawdown control. These are measurable
in months. Weakness: it is an index fund with extra steps unless the implementation discipline is real, and the frozen
text of `multi_premium` allows a live book only with sleeves that reached Tier A or B. The owner must change that rule
openly, as a decision about purpose, not as a re-reading.

**D, why better than C.** A small account has exactly one structural advantage: it can trade things too small for
funds. The December programme found its nearest miss there (`muni_cef_january`: development Sharpe 1.10, hedged t 1.948
against a needed 2.0, national funds 2002 to 2007 t 3.3; failed on a weak locked period of seven Januaries). D spends
the moonshot only where there is an answer to "who pays us and why can they not stop".

## 6. Recommendation and kill criteria

**Recommendation: D.** Keep the protocol, the bench and the audit habit. Stop hunting in liquid US price data. Make
the allocator the product, the dashboard its window, and the moonshot a capped side bet.

Kill criteria, to be committed to the repo today (22 Dec 2026):

| Line of work | Ends when |
|---|---|
| Daily price-only rules on US large caps and index ETFs | `tech_momentum`, `risk_layer` and `restart` report by 31 Dec 2026 as frozen. If none is Tier A, no new pre-registration in this family during 2027. No exceptions for "one more variant". |
| 2019-2026 as a locked period for US large-cap stocks | Declared spent today. Any later result on it is labelled development. |
| Stock-level tests of any kind | None until a survivorship-free panel is in the store and has passed the section 7 data checks. If it is not bought by 31 Jan 2027, stock research stops for the year. |
| Paper book, implementation | 31 Mar 2027: the three thresholds of section 4. A book that fails its threshold stops trading the next day. |
| Paper book, performance | Read once on 31 Dec 2027 against the band committed now. Before that date no performance claim. |
| Allocator | Pre-registration frozen by 15 Jan 2027, paper start by 1 Feb. Ends, or returns to design, if over any six months tracking against its own model exceeds 0.5% a month, costs exceed twice the assumption, or realised volatility leaves 0.5 to 1.5 times target. |
| Moonshot | At most 3 pre-registered tests a quarter and 20% of sessions. Not run unless prior Sharpe × √(independent years, replication included) ≥ 2.5. If six tests by 30 Jun 2027 give no Tier A or B, the budget goes to zero and stays there for 2027. |
| Protocol overhead | Re-implementation and locked read only after development clears every development falsifier. If the median cost per idea has not halved by 31 Mar 2027 (register rows and commits per candidate), cut the gates by rule, not case by case. |
| Dashboard and data layer | No new market-page feature before 1 Apr 2027. Bug fixes only. |
| The whole alpha question | If on 30 Jun 2027 there is no Tier A from any source, the desk states in `docs/PLAN.md` that it is an allocator with a research log, and the word "edge" leaves the roadmap. |

Sources for the web figures: CFA Institute digest of McLean and Pontiff
(https://rpc.cfainstitute.org/research/cfa-digest/2016/06/does-academic-research-destroy-stock-return-predictability-digest-summary);
Hou, Xue, Zhang (https://academic.oup.com/rfs/article-abstract/33/5/2019/5236964); Chen, Velikov
(https://www.cambridge.org/core/journals/journal-of-financial-and-quantitative-analysis/article/zeroing-in-on-the-expected-returns-of-anomalies/945133D5A3ECEEAF466AEE91551FD225);
Suhonen et al. via Alpha Architect (https://alphaarchitect.com/2018/08/20/looking-at-alternatives-avoid-complexity-and-magical-backtests/);
Wiecki et al. via CXO Advisory (https://www.cxoadvisory.com/big-ideas/in-sample-vs-out-of-sample-performance-of-888-trading-strategies);
Chague et al. (https://ideas.repec.org/p/spa/wpaper/2019wpecon47.html); Norgate price via
https://www.findmymoat.com/tools/norgate-data (secondary, verify at norgatedata.com).
