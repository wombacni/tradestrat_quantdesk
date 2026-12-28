# Department review and direction, 22 December 2026

This file is the record of a review of the whole desk and of the owner's decision on where the research
goes next. **Later sessions: read this before proposing or starting strategy work.** It replaces the
recommendation in `docs/STRATEGIES.md` section 6 and the roadmap in `docs/PLAN.md` section 5 where they differ.

- Report (13 pages): `QuantDesk-Department-Review-2026-12-22.pdf`
- The eight team reports, their figures, chart data and scripts: `teams/` (see `README.md` for what is in them
  and how far each number was checked)
- Follow-up work started the same day: `docs/WORKPLAN.md`

## 1. What was reviewed

Eight teams worked in parallel on 22 Dec 2026, read-only on the project. Everything they computed is
**exploratory, not pre-registered**. New ideas were computed on data to 31 Dec 2021 only, so the years from 2022
stay unseen for them. No trial register row, locked read or paper book was touched.

| Team | Question | Verdict |
|---|---|---|
| A | How strong is the evidence for the best records? | None is proven. Their Sharpe ratios are mostly market exposure. |
| B | What did the 13 December ideas teach? | Risk reduction repeats, extra return does not. The bar rarely passes a modest edge. |
| C | Can the best records be traded as tested? | Reversal with changes, momentum yes, DAX no. |
| D | Is the value in the combination? | The portfolio layer is the most sensible place to work; no edge shown. |
| E | Volatility premium, VIX roll, carry | No better-paid premium found (on substitute data, see section 6). |
| F | Overnight, intraday, calendar | No research line. Costs take the overnight premium. |
| G | Where could a small account be paid? | Capacity-limited niches. Settle market access first. |
| H | Red team: continue or revise? | Keep the method, change the hunting ground. |

## 2. Verdicts on the strategies

Figures are Sharpe ratios above T-bills, net of costs, tradable timing (lag 1 or a price seen before the order
cutoff). "Alpha" is against SPY unless stated. Sources: `teams/A_evidence`, `teams/C_execution`,
`teams/D_portfolio`, `teams/B_programme`.

| Strategy | Verdict | Key figures | What to do |
|---|---|---|---|
| Diversified premia book (`multi_premium`, `rb_core`) | **Most promising.** Closest miss of all 43 tests. Lowers risk; extra return not shown. | 1.09 development, 0.78 locked (not blind), 0.83 in a third sample; alpha t 1.75 against 60/40, bar 2.0 | Candidate for the uncorrelated, modest part of the book (section 4). |
| Index reversal, 15:40 (`meanrev_etf_opt_1540`) | **Best single rule, tradable with changes.** Mostly market exposure, alpha unproven. | 0.78 [0.39, 1.18]; 96% of its alpha came in 2020 and 2022; 0.60 if decided at 15:38 as the live job does | Pre-register one form that enters at the next open (0.79 [0.00, 1.71] in 2016-21) and shadow it. Keep the close exit. |
| Core book (`portfolio_core`) | **Equity exposure with smaller drawdowns.** Not distinguishable from a SPY and T-bill blend. | 0.86 against 0.78 for SPY; beta 0.65; 69% of excess return is SPY; hedged residual 0.41 [-0.02, 0.85]; drawdown -22% against -31% | Rebuild with momentum counted once and a stated market exposure (section 4). |
| Momentum, Nasdaq-100 (`mom_rot_ndx100`) | **Return-seeking, high beta, tradable as tested.** No proven skill beyond QQQ plus the momentum factor. | 0.82; beta 1.31; alpha 4.2% a year, t 0.86 against QQQ plus momentum; drawdown -45% | Stays open (owner, section 3). Rerun on survivorship-free data before any conclusion. |
| Momentum, S&P 500 (`mom_rot_sp500`) | Same as above, weaker. | 0.55; beta 1.27; drawdown -65% | Same. |
| DAX opening range (`orb_dax_futures`) | **Not tradable on present evidence.** | Break-even 4.3 points a round trip; 0.23 at double cost; tested on CFD quotes | Test on real futures bars or stop. Not in the Alpaca account. |
| `vix_term_regime` | Retire (unchanged). | 0.92 before 2022, 0.01 since | Nothing. |
| `portfolio_multi` | Retire (unchanged): parts chosen with hindsight, 1% volatility. | 0.95 | Nothing. |

All other records keep the advice of `docs/research/next-level/audit/AUDIT.md`.

Three facts that apply to every row:

1. **The paper test cannot prove edge.** Twelve months detect a Sharpe of about 2.5. Proving the reversal's alpha
   at its estimated size needs about 27 years, the core book's 36. The paper account is useful for execution
   (slippage, missed orders, feed agreement), and its fills are at the quote, not in the closing auction.
2. **After about 5,000 counted trials** a record needs a Sharpe near 1.3 on 16 years of data to be credible.
   The best reaches 0.95.
3. **Stock records lack delisted names** (25% of index members missing in 2005-2021). Every stock-level result
   is biased upwards until that is repaired.

## 3. The owner's decision (22 Dec 2026, in chat)

The review's red team proposed to stop searching for alpha and run the desk as a premia allocator. **The owner
did not adopt that as the goal.** Decided instead:

1. **The goal stays a strategy the owner is comfortable trading, with a high return.** Return that comes from
   market exposure is acceptable, as long as it is named as such.
2. **Two-part book.** A return-seeking part (momentum, technical rules, market exposure, possibly with
   leverage) combined with a more modest, uncorrelated part that offsets some of its risk.
3. **Technical and momentum work is not closed.** The tests running in the other session
   (`tech_momentum`, `risk_layer`, `restart`) continue. The red team's rule "no new daily price rule on US
   large caps in 2027" is **not** adopted.
4. **The method stays as it is:** pre-registration, tradable timing, trial register, locked reads, independent
   re-implementation, audit. The purpose is unchanged: no result that looks good in a test and fails in practice.
5. **Data.** The project moves to Bloomberg data later (API if available, otherwise a manual export
   workflow; adapter stub: `quantdesk/providers/bloomberg.py`). Live data is not needed: no strategy may rely
   on speed or an information advantage. Until then, free data may be downloaded into the local store
   (`data/store/`, never committed).
6. **Three new research lines are started** (section 5).

Not decided by the owner, still open: section 7.

The owner restated the goal later the same day in his own words: section 9. Read it together with this section.

## 4. What the decision means for how results are judged

This section is the lead's reading of the decision. It changes no rule of `PROTOCOL.md`; a change to the bar
needs a dated amendment there.

- **Say where the return comes from.** A return-seeking strategy is reported with its beta and next to a blend
  of its benchmark (SPY or QQQ) and T-bills at the same exposure. Whatever is above that blend is its own
  contribution; the rest is the market. Both are worth having; only the first is called alpha.
- **Judge the book, not only the parts.** The modest part is judged on what it does to the whole book: its
  correlation with the return-seeking part on bad market days, and the change in the book's drawdown and Sharpe.
  The protocol already has this route (criterion 3, "for a diversifier").
- **Leverage is a risk decision, not an edge.** Team D's simulation for the core book: with the Sharpe halved,
  the chance of a drawdown above 20% within three years is 34% unlevered and 79% at 1.5 times; above 30%: 6%
  and 34%. The momentum books alone have drawn down 45% and 65% unlevered. Financing is cheap by comparison
  (T-bill plus 2.5%, amendment A1). Any levered variant states its drawdown distribution before it is run.
- **Count momentum once.** The three parts of the core book are 1.9 independent bets, the five single paper
  books 2.2. Adding momentum variants does not diversify.
- **Unseen data is the scarce resource.** The years from 2022 are read for the S&P 500, Nasdaq-100, sector and
  index-ETF families. New lines get their own untouched period and replication set, fixed before the first run.

## 5. Research lines started on 22 Dec 2026

| Line | Role in the book | Why this one | Main open question |
|---|---|---|---|
| **Small-cap quality, long-only** | Return-seeking, keeps stock-market exposure | The one fundamental theme that still stood out after publication in published portfolios (quality, 2005-21: long leg minus market 0.65, t 2.7, best of 13 and so not significant once counted; a second source disagrees). Institutions are size-limited there. | Survivorship-free prices and point-in-time fundamentals. Bloomberg would supply both. |
| **Futures trend and carry** | Uncorrelated, modest | Most independent of stocks. The desk's own futures checks gave 0.41 (trend) and 0.38 (value, momentum and yield; 0.15 at double cost). The desk's ETF trend book fell about 0.05 times as much as SPY on the worst 5% of SPY days. | Which instruments a German retail account can hold, and contract-level data after March 2024. |
| **Closed-end fund discounts** | Uncorrelated niche | Capacity-limited, so being small is an advantage. `muni_cef_january` missed its own falsifier narrowly (t 1.95 against 2.0). | A history that includes dead funds, with daily net asset values. Stop if none exists. |

Each line first produces a written evidence file (literature, practitioner experience, data and access), then a
proposal for a pre-registration. **No backtest of a new idea runs before the owner has approved its
pre-registration** (owner's rule of 21 Dec 2026).

Explored on 22 Dec and **not** continued (details in `teams/E_vol_carry`, `teams/F_sessions`, `teams/G_scan`):
option selling and buy-write, the VIX roll, carry through currency funds, holding only overnight, turn of the
month, FOMC and other announcement days, weekday and expiry-week effects, intraday momentum on SPY and QQQ,
index-change and ETF-flow trades, large-cap earnings drift, prediction markets.

## 6. What limits these conclusions

- The lead recomputed Team A's key figures from the records (core book and SPY Sharpe by period, core alpha,
  the reversal's alpha with and without 2020 and 2022); they agree. The other teams' figures were read for
  consistency, not recomputed.
- Probabilities in the report are stated judgements (credibility ranks, the red team's option odds, forward
  Sharpe ratios), not estimates from data.
- Team E computed nothing on the Cboe option-strategy indices or VIX futures, because
  `docs/research/next-level/data/INDEX.md` keeps them on hold until the owner decides. It used buy-write funds
  and VIX products instead. **Resolved the same evening:** after the owner released the data (section 8) the
  work was rerun on the Cboe indices and on VIX futures contracts (`teams/E2_cboe_rerun`). Both verdicts stand;
  the VIX roll looks worse on real contracts (net Sharpe 0.27 against 0.74 on the fund, and the 5% loss cap
  failed on 5 Feb 2018).
- One stress run of Team C printed a 2016-26 Sharpe for a new variant, against the holdout rule. Disclosed in
  its report, not used anywhere.
- Web sources were mostly read as abstracts or search excerpts. Vendor prices and the points on market access
  from Germany (US-listed ETFs, futures, crypto shorting, an Alpaca live account) were **not verified at the
  source**.
- Every 2022-26 figure for an existing record comes from years already read.

## 7. Open decisions for the owner

1. Release the Cboe option indices and VIX futures for one confirming run of Team E's work (about half a day)?
2. Keep six paper books or cut to three (core, sectors as reference, reversal)? Adopt the proposed stop rules
   (`teams/A_evidence/REPORT.md`, "Proposed rules")?
3. Add the eight missing log fields to the paper job (`teams/C_execution/REPORT.md`, finding 8)?
4. Which markets could be traded live from Germany? This decides the instruments of every later test.
5. Survivorship-free stock data before Bloomberg is available: buy an interim source, or wait?

## 8. Later decisions by the owner

**22 Dec 2026, evening (in chat), on data:**

1. **No paid data for now, in any form.** Sharadar, Norgate and similar are not bought. Tests that need
   survivorship-free prices wait for Bloomberg or use what free sources give, with the gap stated.
2. **No contact e-mail is given to the SEC.** sec.gov refuses automated clients without one, so SEC files are
   not fetched from sec.gov. Third-party copies may be used; their provenance is stated in the data sheet.
3. **Free data may be added to the local store without asking, as much as is useful,** because this is a
   private research project. This lifts the holds that existed only because the owner had not decided on
   terms: the Cboe option-strategy indices and VIX futures, the delisted-stock set from DoltHub, and
   `pst-csv-data` (no stated licence). They may be used for local research.

What this does not change (the lead's reading, to be corrected by the owner if wrong):

- The repository and the site are public. Raw data stays in `data/store/` and is never committed; only results
  and descriptions are published.
- "Free" means a source that serves the data openly. A site that refuses automated access (CME returned 403,
  CEFConnect and sec.gov refuse) is not worked around; no accounts, keys or accepted terms without the owner.
- Every dataset still gets a data sheet and the checks of protocol section 7 before a test uses it, and a
  dataset that was already looked at is not unseen data.

**22 Dec 2026, later (in chat), on the three research lines and the momentum work:**

4. **The three group verdicts are accepted.** Small-cap quality: no return test, an allocation choice.
   Futures trend and carry: no futures book and no research line. Closed-end fund discounts: parked behind the
   two gates. **No further research into these three areas for now.** The optional small tests the groups
   drafted (failure prediction from a "junk" flag; a measurement of the trend fund against the momentum book)
   and the two gates of the closed-end fund line are not started. Whether to hold a fund for any of these
   exposures is an allocation question the owner has not decided; it is not research.
5. **The two momentum pre-registrations are not started.** They are recorded as open points that may be picked
   up later, in `docs/WORKPLAN.md`, section "Open points": the rerun of the momentum books with delisted stocks,
   and one test of drawdown rules on the momentum book. Nobody drafts or runs them until the owner asks.
6. `docs/STRATEGIES.md` sections 1 to 5 are annotated, and the `pairs_vecm` files are published.

**23 Dec 2026 (in chat), a fourth research line:**

7. **The owner asked for proposals of strategies with a market beta above 1**: momentum or similar, sophisticated,
   return from extra exposure accepted, plus an altered version of the momentum strategy as a model portfolio of
   Nasdaq-100 leaders with monitoring across the members. A risk framework is to follow later as separate work.
   He asked that the proposals be argued over by a group of agents with different standpoints before he sees them,
   and allowed further free data downloads if needed (none were needed). The line is `high_beta`: evidence and
   proposals in `docs/research/lines/high_beta/`. Nothing runs before he approves a pre-registration.
8. **Later the same day he widened the request.** The first round's proposals were too close to an index fund with
   leverage. He does not want only leveraged ETFs; "beta above 1" was an example of what he means by high-return
   strategies; engines independent of the Nasdaq or of equities are welcome; he liked the leaders board and finds
   learned price and volume models promising. The second round is the line `high_return`
   (`docs/research/lines/high_return/`): eight research directions and a panel of six. Its finding, to be read
   before the next proposal: no engine with evidence of a high return was found other than more market exposure.
9. **After the second round he changed how the work proceeds** (23 Dec 2026, in chat, paraphrased closely). He was
   disappointed that the two rounds ended in holdings and checks and not in "proper trading strategies"; he had
   hoped that more research papers were analysed and that sophisticated or other ways to make money were suggested.
   Decided:
   - **Strategies are not dismissed after their first run** if their underlying thinking still catches something
     good. Many of the desk's rules already make money although they did not beat the market in their first test.
     They may be developed further, also with training (learned models).
   - **Simple strategies are tested as well.** His example: half technology and half energy, reset once a year.
   - **Backtests start now.** He asked for further suggested strategies and for proper backtests of them, with the
     data retrieval they need, and for the first results on the site. This is his approval to pre-register and run
     the batch the lead selects; the pre-registrations are frozen before the first run as the protocol requires,
     and he sees them with the results.
   The lead's reading, to be corrected by him if wrong: the bar of the protocol (section 6) is unchanged, so a
   result is still called by its tier; what changes is what happens after a miss (protocol amendment A13). Files:
   `docs/research/lines/high_return/notes/02_hunt_brief.md` and the pre-registrations from `tech_energy_barbell` on.

**23 Dec 2026, later (the lead's note; no new decision of the owner):**

10. **Wave 3 is finished:** twelve further tests, none passed the bar. What came out:
    `docs/research/lines/high_return/BATCH_RESULT.md`, section "Wave 3 (23 Dec 2026)".

**24 Dec 2026 (the lead's note; no new decision of the owner):**

11. **Wave 4 is finished:** tests on the minute bars of Nasdaq-100 stocks bought with Databento credit, none passed the
    bar, one stopped before a test for too few events. What came out:
    `docs/research/lines/high_return/BATCH_RESULT.md`, section "Wave 4 (23-24 Dec 2026): minute bars of Nasdaq-100 stocks".

**28 Dec 2026 (in chat), the research center:**

12. **The owner ordered a research center:** departments of four to six agents that research and test quantitative strategies in different
    directions, under a head of research who starts them one after the other, prevents repeated work, approves data downloads (room on the disk,
    trust, use), gives feedback that the teams must act on, and sees that everything is documented here and on the site. One command starts it.
    At most 10 Opus or 15 Sonnet agents at the same time. The usage limit does not restrict the research; the head watches it so that
    work is saved in time and taken up again. Handbook: `docs/research/center/README.md`.
    The lead's reading, to be corrected by him if wrong: while the center runs, his approval of each new area and each pre-registration is
    replaced by the gates of the head (handbook, section 10). The bar of the protocol is unchanged. Points 1, 2 and 4 of this section stay in force:
    no paid data, no contact address to the SEC, no research into the three closed lines. The paper books stay his.

## 9. The goal, restated by the owner

**22 Dec 2026, evening (in chat; paraphrased closely).** Recorded because the owner asked that the
documentation state the goal correctly. Where an earlier text in this repository reads as if the desk were an
allocator or an exercise in risk reduction, this section takes precedence.

1. **The goal of the desk is to find strategies that outperform the market.** Otherwise the owner could hold the
   market and do nothing. The project exists to find very profitable trading strategies and to have them
   backtested thoroughly, in a statistically sound and professional way. The method (section 3, point 4) is the
   means to that end, not the end.
2. **For now the focus is a good momentum strategy that promises high returns.** It is fine if the return comes
   through high market exposure. The owner hopes that risk thresholds or similar rules can limit the damage in
   downturns.
3. **A book that combines a momentum strategy with a more balanced strategy mix can be explored.** It could later
   also be offered to more risk-averse clients. This is a possibility, not the current focus.
4. **More frequently trading strategies that need 1-minute or 5-minute data may come later.** Open, not decided.

What the records say that bears on this goal (the lead's summary of existing files; nothing here was newly
computed, and none of it argues against the goal: it is where the next attempt starts):

- **Two different things are both reported, and named.** A return above the index reached through more exposure is
  "beat the index in return". A return above what an index and T-bill blend of the same exposure earns is "alpha".
  Every return-seeking result is shown next to its index (SPY, or QQQ for Nasdaq-100 momentum) and next to that
  blend (section 4). Only the second is outperformance in the risk-adjusted sense.
- **The momentum books so far.** Nasdaq-100: Sharpe 0.82, beta 1.31, drawdown -45%, alpha 4.2% a year with t 0.86
  against QQQ plus the momentum factor. S&P 500: 0.55, beta 1.27, drawdown -65%. Unlevered, whole record
  (section 2; `teams/A_evidence`). Their edge over the index plus the momentum factor is unproven, and the stock
  data lacks delisted companies.
- **Rules that limit drawdowns have been tested five times.** (a) A trend filter on the benchmark and a volatility
  target inside the momentum rotation research cut the 2008 drawdown of the Nasdaq-100 book from -52% to -21% and
  -9%, and lowered the information ratio in every universe, because the filter sits in cash through rebounds
  (`docs/STRATEGIES.md` section 3f, first results of 14 Dec, same-close timing). (b) Three VIX overlays on six
  strategies: lower Sharpe than the unchanged strategy in 16 of 18 cases since 2022 in the corrected records
  (`corrections.md`, overlay table; the audit counted 17 of 18 on the older records). (c) `vix_term_regime`: Sharpe 0.92 before 2022, 0.01 since. (d) `risk_layer`: tight stops cost about four
  points of return a year; holding a smaller share of the same book cut the largest loss about as well; less
  exposure in turbulent markets helped in 2008 (+4.7 points) and hurt in 2020 (-10.2 points)
  (`docs/research/next-level/results/risk_layer/RESULT.md`). (e) `tech_momentum`: trend rules on single stocks did
  not protect in 2008 (-37% against -38% for SPY), while a 10-month filter on the whole index lost 4%
  (`results/tech_momentum/RESULT.md`). The common finding: such rules lower drawdowns by lowering exposure and
  have cost return; the filter on the whole market is the one that protected.
- **Intraday work has its own record and its own data limit.** Opening range on QQQ and the DAX (`open_us_orb`,
  `open_eu_orb`, `orb_dax_futures`), the 15:40 index reversal (`meanrev_etf_opt_1540`, `index_reversal_live`) and
  the exploratory session tests of `teams/F_sessions`. The store holds 1-minute bars for SPY, QQQ and a DAX CFD
  only; a wider intraday universe is a data question first.

All of these have entries in `docs/research/knowledge_base.yaml`.


## 10. Precision notes on sections 2 and 4 (added after the documentation audit, 22 Dec 2026)

The audit (`docs/research/AUDIT-2026-12-22.md`, section 3) found places where this record is less exact than
the team reports it summarises. None changes a verdict or a decision. The earlier text is left as written;
read it with these notes.

1. **Two windows side by side.** Section 2 quotes team A's figures for the whole record to 11 Dec 2026 (index
   reversal 0.78, core book 0.86, `portfolio_multi` 0.95). The corrected table in `docs/STRATEGIES.md` quotes the
   record headlines (0.80 for 2016 to 2021, 0.99 and 1.15 for 2010 to 2021). Both are right for their window.
   "The best reaches 0.95" refers to the whole-record figure.
2. **The 15:38 figure.** "0.60 if decided at 15:38" is team C's figure for 2016 to 2021, where the 15:40 figure
   is 0.80, not 0.78.
3. **Financing in the leverage paragraph.** Team D computed its drawdown table with T-bill plus 1.5%; the
   protocol's rate since amendment A1 is T-bill plus 2.5%. The conclusion (the drawdown, not the financing, is
   what rules leverage out) does not depend on the rate.
4. **"Data to 2021 only".** True for the new ideas of teams E, F and G. Team D chose among 32 books on 2010 to
   2021 and then reported the chosen one on 2022 to 2026 (labelled semi-out-of-sample), and team C printed one
   2016 to 2026 figure for a new variant (section 6).
5. **"Closest miss of all 43 tests"** for `multi_premium` is the lead's reading. Under ruling C23 it is Tier C,
   and the red team's annex names `muni_cef_january` as the nearest miss of its own falsifier.
6. **Drawdown of the S&P 500 momentum book.** -65% is team A's figure for the whole record; team D reports -42%
   for 2010 to 2026.
7. **Quality "stood out"** on the measure long leg minus market. On the alpha of the long leg the same file
   shows low risk (t 3.87) ahead of quality (3.82) and profitability (3.14).
