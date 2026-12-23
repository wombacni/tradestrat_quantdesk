# Panel round 1: the desk steward (23 Dec 2026)

Nothing was run. Figures are quoted from records and notes.

## 1. Votes

| Id | Closest entries | New | Vote | Reason |
|---|---|---|---|---|
| A1 | `mom_rot_ndx100`, `tech_momentum`, `mom_div` | Hysteresis, stated beta | **TEST** (measurement) | Round one's P2, unchanged. No return claim, no tier. |
| A2 | `idea_w4_13`, `eq_composite`, `tech_momentum`; ladder rung 3: "None tested" | Learned weights against the equal-weight composite | **TEST** L1; L2 waits | The one rung-3 question; the owner asked for it. Class `no_better_than_simpler` (21 of 66 tests) and the note expects a tie: only the rank correlation is claimed. |
| A3 | `idea_w4_01`, `qm_episodic_pivot`, `line_smallcap_quality`, `x_published_single_signals` | First use of the earnings calendar; small stocks | **TEST** step 1; step 2 **PARK** | Step 1 reads published portfolios with dead firms. Step 2: 34% power, no delisting returns, no live source of the figure. |
| A4 | Round one's C8 (parked 5 of 5), `idea_w4_01` | Nothing | **REJECT** | Published effect zero. Trials would confirm a zero. |
| A5 | `mom_div` (falsifier 1: -0.55% a year), `tech_momentum` | Europe alone, mid sizes | **PARK** | No prices of dead names, no paper route (criterion 8). A second momentum bet. |
| A6 | `mom_div`, `mom_rot_sp500`, `sector_rel_resid_mom` | Score and calendar only | **REJECT** | Same data, same class (`benchmark_beta`), one surviving fund. At most a comparator row. |
| B1 | `line_high_beta` (P0), `x_core_leverage_drawdown` | Choice of instrument | **BOOK** (measurement) | Unchanged yardstick. |
| B2 | `ind_trend`, `line_high_beta` (P1) | Nothing | **TEST** | It owns the only unread index data (before 1995). |
| B3 | `x_protective_put_index` (same payoff by parity) | Bought options as financing | **PARK** | No option data; access, spreads and tax unverified. Open point 8. |
| B4 | `multi_premium`, `rb_core`, `x_rebuilt_books` | Joint drawdown of index and book | **PARK** as a stack | Class `tail_risk`; `x_rebuilt_books` reopens only with "no leverage". Its readings move into D1. |
| C1 | `crypto_trend`, `x_core_plus_one_stream` | Weekday fills, Xetra products | **BOOK**, 5% inside D1 | Smaller losses in all four samples; the edge faded (`decay`). Twice the exposure changes a frozen rule: no. |
| C2 | `idea_x4_17` (reserve) | A UCITS fund | **PARK** | An allocation. Access unverified. Nothing to test. |
| D1 | `x_independent_bets`, `x_core_plus_one_stream`, `x_rebuilt_books` | Two-part book at a stated exposure | **BOOK** (measurement) | Section 3. |

**Owner decisions touched.** A3 sits beside the small-cap line closed on 22 Dec: it needs his explicit yes. B4
through futures uses the closed futures line's instrument. A1, A2, D1 start open points 1, 9, 3.

## 2. What I advance, in order

0. **Housekeeping.** `knowledge_base.py check` reports `line_high_return` missing. The earnings calendar sheet
   says "No second source. Times not spot-checked": data checks first.
1. **B1.** Index files. No tier. 4 rows.
2. **A3 step 1.** Reuses `load_osap_ports` and the `eq_composite` code. New, no open point. No tier (published
   portfolios, lag 0). Cap 8 rows. It uses up OSAP 2022 to 2025 for four signals.
3. **A1 inside open point 1.** Reuses `signals.residual_momentum` and the delisted set. No tier. 4 rows.
4. **A2 L1, after open point 1** (same delisted set). Open point 9. Tier B at most: no unused replication set
   is left. The nearest record of its baseline trails the market: five price groups -0.7% and -1.7% a year in
   development (`eq_composite`). Cap 12 rows, penalty grid included. L2 only if L1 beats the composite.
5. **B2.** After open point 8. Tier B at most. 12 rows.
6. **D1 with C1.** Open point 3. Reuses the saved daily paths. No tier. Cap 6 rows.

## 3. Best single book

**Parts.** (a) Return part: Nasdaq-100 exposure, the leaders board as its stock sleeve, P0's fund mix up to the
stated exposure. The exposure is the owner's risk decision (limit 1.5), not a weight. (b) Calm part: `rb_core`
through UCITS funds, plus `crypto_trend` at 5%, the size its record tested.

**Weights.** Inverse volatility inside each part. Between the parts two rows fixed in advance: equal risk and
equal capital. The calm part has 7.5% volatility against 19.3% for SPY, so equal risk puts most capital in it.
That book is calm, not high-return.

**Bad days, from the records.**
- `x_independent_bets`: on the worst 5% of SPY days momentum books fall 1.2 to 1.3 times as much as SPY, the
  core 0.65, trend 0.05. Five paper books are 2.2 bets.
- `multi_premium` against the six paper books: correlation 0.71 after 2019. Half and half, 2019 to 2026: 13.9% a
  year, largest loss -20.4%; the books alone 20.1% and -31.2%. "Roughly as holding more cash would."
- `rb_core`: -37% in the US set of 1979 to 2004, worse than 60/40.
- `x_core_plus_one_stream`: crypto, muni funds, Treasury month-end and trend each added between -0.06 and +0.05
  of Sharpe in 2022 to 2026.

**Unproven.** Any return above an index and T-bill blend at the same exposure. The calm part's fall on the
worst SPY days (not on record). A 2008 path. UCITS substitutes.

## 4. How many

Four: A1, A2 L1, A3 step 1, D1 with C1. The evidence carries them as work worth doing, none as a shown source
of extra return: two are measurements, one is a test its own note expects to tie, one is a read with a stated
15% to 20% chance.

## Contradictions with the records

1. **D1 and B4 use `multi_premium`.** Record: "unproven, not for trading"; "its live version is T-bills alone".
   It already holds `mom_div` (22% of its risk) and `crypto_trend`: D1 as written counts both twice.
2. **A1, "-45% on record".** That record starts in 2010. `STRATEGIES.md` 3f: "Nasdaq-100 book -52% / -39%
   unprotected" in 2008 and March 2020.
3. **`earnings_events.md`: the delisted set is "on hold".** `INDEX.md`: "The holds are lifted for local
   research." The sheet names a fault no note states: "Later splits are missing too."
4. **`momentum_beyond_megacaps.md`** cites `idea_a5`: that is "Replication on international index ETFs and
   foreign indexes". Its free check is not unread: `mom_div` read "25 size x momentum portfolios (US, Europe,
   Japan, Asia Pacific ex Japan)".
5. **`learned_models.md`** says lag 1 took the edge of `resid_reversal_sp500`. Record: "Same-close fill ...
   -0.53"; class `costs`. "Complete from 2018": the sheet gives 97.7%, and 100% from 2019.
6. **A3.** Team G's scan: drift "gone in large caps since 2006, in microcaps since about 2016; disputed".

## Where I expect to disagree most

The portfolio manager will want unproven sleeves on paper now: A3's event book, crypto at twice the exposure,
the stack. Twelve paper months detect a Sharpe of about 2.5: a paper book checks execution, not edge.
