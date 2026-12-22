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
