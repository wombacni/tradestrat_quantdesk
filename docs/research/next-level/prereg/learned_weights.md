---
id: learned_weights
title: Learned weights on the dashboard's price and volume metrics
team: lead (design by a test agent after the panel of 23 Dec 2026), on the owner's request of 23 Dec 2026
published_evidence:
  - "Jegadeesh, Titman 1993, JF 48(1). Read: method and Table I. Ranking on the past 12 months, held 3 months: 1.31% a month (t 3.74), NYSE and AMEX, 1965 to 1989. The paper skips a week or nothing; skipping a month is the later convention"
  - "George, Hwang 2004, JF 59(5). Read: method, Table I, note 3. Current price over the highest price of the past 12 months, best against worst 30%: 0.45% a month (t 2.00), all CRSP stocks, July 1963 to December 2001"
  - "Avramov, Kaplanski, Subrahmanyam, working paper of October 2018; published 2021, Review of Financial Economics 39(2) (abstract only). Read: introduction, data section, appendix A. Their variable is the 21-day average over the 200-day average, sign positive, June 1977 to October 2015, price above 5 dollars; the price against its 200-day average is only a control there"
  - "Blitz, Huij, Martens 2011, Journal of Empirical Finance (accepted manuscript). Read: sections 3 and 5.2. Residual of a 36-month three-factor regression, months 12 to 2 back, over its standard deviation, sign positive, 1930 to 2009; largest tenth of stocks: Sharpe 0.60 against 0.36"
  - "Ang, Hodrick, Xing, Zhang 2006, JF 61(1). Read: section II, Tables VI and X, section C. Volatility of daily returns over one month, total or against three factors, sign negative, value weighted, July 1963 to December 2000; holds with 12 months of daily data; not significant in the largest size fifth"
  - "Gu, Kelly, Xiu 2020, RFS 33(5), as read for notes/learned_models.md: top decile Sharpe 0.81 with a network, 0.79 with a three-signal linear model"
role: alpha
universe: S&P 500 members as of each date, raw close above 5 USD, 60-session median traded dollar volume above 20M USD, all five features present (380 closes)
dataset: "data/store daily stocks and meta/sp500_membership.csv; from 2011 also ext/us_stocks_delisted for members without a store series"
dev_start: 2006-01-03
dev_end: 2018-12-31
locked_start: 2019-01-02
locked_end: 2026-12-11
replication:
  - name: five_foreign_indices_us_weights
    dataset: "ext/intl_stocks, members as of each date of FTSE 100, DAX, CAC 40, Nikkei 225, S&P/TSX 60, daily bars"
    start: 2009-01-05
    end: 2026-12-18
    reason: read once by tech_momentum and risk_layer for trend rules, and registered on 23 Dec by ndx_leaders for another rule; no ranking on these five metrics and no learned weighting was run on it; plain 12-1 momentum was read there as a baseline, so it is not untouched
    costs: text
    cash: text
  - name: osap_single_features_long_side
    dataset: "ext/osap value-weighted decile portfolios of Mom12m, High52, ResidualMomentum and RealizedVol, monthly"
    start: 1930-06-30
    end: 2025-12-31
    reason: the decile legs of these four signals were read by no finished test (ndx_leaders registers portfolio 10 of two of them on the same day); team G read the long-short series of 176 signals for 2005 to 2021. Context for the single features only, it reaches no criterion
    ppy: 12
    grid: {}
    costs: text
    cash: text
    lag: 0
benchmark: the equal-weight composite of the same five ranks under the same book rule; SPY beside it
factors: [mkt_rf, smb, hml, rmw, cma, mom]
headline: grid_average
grid: {prior_months: [60, 240, 960]}
costs: {bps: 5, borrow_bps: 50, financing_spread: 0.025}
cash: tbill
sizing: 30 names at 1/30 each, reset at every monthly fill, long only, no leverage
max_tier: B
falsified_if:
  - "read first, before any return of a forecast or book: the mean over the development months of the cross-sectional rank correlation between the least-shrunk learned forecast (the 60-month cell) and the equal-weight composite is above 0.9. Then the test stops with the outcome 'learning changes nothing'"
  - the paired monthly difference of rank correlations with realised returns, learned minus composite, is not positive in the development period or in the locked period
  - in the locked period the learned forecast, after 12-1 momentum is taken out of it, has no positive mean rank correlation with realised returns
  - in the five foreign indices the learned forecast's mean rank correlation with realised returns is not positive
---
# learned_weights: does learning beat the equal-weight mix of the dashboard's metrics?

**Why this test.** The owner finds learned price and volume models the most promising direction; the panel of 23
Dec designed one test (`docs/research/lines/high_return/PROPOSAL.md`, section 4). Closest entries:
`idea_hr_learned_weights` (this idea), `idea_w4_13`, `eq_composite`, `tech_momentum`, `mom_div`. New: the desk's
first learned model (method ladder, rung 3), with its simple baseline inside the model. No volume metric is among
the five: volume has two published signs.

**Prior.** 0.45 the stop; 0.40 a tie; 0.10 learning hurts; 0.05 a pass. Expected gain in rank correlation 0.000;
composite level 0.02 to 0.03 (assumed).

**Mechanism.** Slow reaction to news, anchoring on a past high or average, overpaying for volatile stocks. Learning
adds only if the five carry different information in stable proportions.

**Features** at each month end t (last NYSE session), from total-return closes P through t, with
`quantdesk/risk_metrics.py` on the session calendar and full windows; r = daily log return.

| | Formula | Sign | Differs from the source |
|---|---|---|---|
| MOM | P(t-21)/P(t-252) - 1 | + | the source skips a week or nothing, not a month |
| HIGH | `drawdown_now(P, 252)` | + | closes, 252 sessions |
| MA200 | `distance_to_ma(P, 200)` | + | the source has the 21-day average in place of the day's price: sign by analogy |
| RES | `excess_z(r, r_SPY, h=126, window=252)` | + | one factor, 126 sessions, latest month not skipped |
| VOL | `realised_vol(r, 252)` | - | total volatility, 12 months |

**Exact rule.**
- *Eligible at t:* the universe above; members and corrected prices as in `mom_div`
  (`scripts/nl/tests_mom_div/stockpanel.py`); a missing close inside a window makes the stock ineligible.
- *Ranks.* z(i,t,k) = sqrt(12) x ((rank - 0.5)/N(t) - 0.5) of sign x feature among the N(t) eligible stocks, average
  ranks for ties. y(i,t) = the same transform of P(t+64)/P(t+1) - 1 (a series that ends earlier: its last close).
- *Fit*, dated F = last session of each year, first 30 Dec 2005. Training months: the M month ends from 31 July
  2001 whose session t+64 is on or before F (the 63-session purge). S = mean over months of (1/N) sum z z',
  g = mean over months of (1/N) sum z y, b0 = (1'g)/(1'S1), w0 = b0 x 1:
  **w(m) = argmin over w >= 0 of w'Sw - 2 g'w + (m/M) |w - w0|^2**, the lowest feasible solution among the 32 sets
  of zero weights. If b0 <= 0, w = 1. As m grows, w tends to w0: the composite.
- *Penalty* m = 60, 240, 960: the equal-weight prior counts like m months of data. 240 from assumed spreads (monthly
  rank correlation 0.10, weights 0.01, threefold overlap of targets); a factor four each side. Nothing is tuned, so
  there is no inner cross-validation.
- *Forecast* f(m) = z'w(m) with the latest fit dated on or before t; composite c = z'1.
- *Book.* Rank by forecast, ties by ticker. Keep a holding while it is eligible and inside the best 90; fill up to
  30 with the best not held; all at 1/30. Orders at the close of the first session after t (lag 1). 5 bp a side,
  double beside. Missing price `hold`; a series that ends while held: -30%, 0% beside.

**Comparisons, each a registered row, same book rule:** the composite c (nested baseline); MOM alone; equal weight
of all eligible stocks, reset monthly; SPY.

**Order of readings (fixed).** Rank correlation = Spearman across eligible stocks, monthly, of a forecast at t with
the return from one fill close to the next; a month belongs to the period in which that return ends (155 and 96
months).
1. The stop (first falsifier), on the 60-month cell only: the 960-month cell is the composite by construction, so
   a mean over the three would judge the shrinkage, not the data. The correlation is reported for all three cells.
   If the 60-month cell is at or below 0.9, the test goes on with all three cells and the headline stays their
   average, whatever the other two show. On a stop the record shows the correlations and the fitted weights; the
   locked, foreign and OSAP data stay unread.
2. Rank correlation of f (mean of the three) and of c; paired difference with Newey-West t and bootstrap interval.
3. Weights of every refit (21; 14 computable in development), scaled to sum 1: range, yearly change, zeros.
4. Reading 2 after the month's regression of each forecast on z(MOM) is taken out.
5. Monthly turnover of each book.
6. Last: net excess Sharpe and paired differences to the four baselines, alpha against SPY and six factors, largest
   loss. Labelled "not decidable by this sample" (87 to 350 years).

**Outcomes.** Stop. *Pass:* the difference in 2 has t of 2 or more in the locked period and is positive in
development and abroad. *Hurts:* t of -2 or less. *Tie:* the rest. Only a pass leads to a separate pre-registration
that tilts the leaders board's weights; every other outcome settles that board at equal weights.

**Replication, exact** (one read each, by another agent). The stock store starts in 2000, so the learned mix has no
long history; no series of `ext/long_history` is needed.
- *Foreign:* per country, members with a price and five features, at most 10% of the last 60 sessions without
  volume, holes as in `tech_momentum`; market for RES = equal-weight daily return of the day's members; ranks inside
  each country; the US weights of the latest fit dated on or before t, nothing fitted abroad. Readings 2 and 4 per
  country, the month's value = mean of five; each feature's own sign. Book: a tenth of the eligible names (rounded
  up), kept inside the best three tenths, countries one fifth each; 10 bp; local call money.
- *OSAP* (complete US history, gross, formed at the close they are bought at): table `decilesvw`, port 10
  (RealizedVol: port 01) minus the mean of the ten, per signal, whole series and after the paper's sample (1989,
  2001, 2009, 2000); the registered series is their mean. Its volatility uses one month. No portfolio exists for
  MA200.

**Data granularity.** Decided on daily closes of t; filled by a close order placed by 15:50 New York time on the
next session (abroad: the next local close). The store has these closes for the whole period; no open, high, low
or intraday price is needed (HIGH uses closes, as the dashboard does, for every forecast alike). OSAP is monthly at
lag 0: flattering, context only.

**Data warnings.** Not blind. Priced members: 52% in 2001, 71% in 2010, 79% in 2011 and 94% in 2017 with the
delisted set, practically all from 2019. Before 2011 the panel holds survivors only: a learner sees that fallen and
volatile stocks recovered, and learns to buy them. Weights cannot go below zero, so it can only drop a feature, and
the prior holds it near equal weights. Development readings share the bias; the locked period decides. The
delisted set (origin doubtful, a symbol is not a company, no delisting returns) is joined exactly as in
`ndx_leaders`: member intervals without a usable store file take the symbol of `member_identity` (verdicts same,
other price basis, not testable), total return from raw closes, splits and dividends, earlier history only without
a hole above 20 sessions; a day move beyond 40% without a split row is listed before any return is computed and,
within 1% of a whole-number split ratio, set to zero. It starts 3 Jan 2011: its names have features from July 2012.

**Power.** Assumed monthly spread of a rank correlation 0.10. If the headline forecast (mean of the three cells)
correlates 0.95 with the composite, the monthly difference spreads by about 0.032, and 96 months detect a gain of
0.009, 155 months 0.007; at 0.90, 0.045, 0.013 and 0.010. That is a quarter to two thirds of the assumed level of
0.02 to 0.03. The published gain is nil.

**Trials.** 7, 7 and 6 rows in the three reads, 5 for OSAP: at most 30.

**If the first run disappoints** (owner's rule of 23 Dec): one change, own pre-registration, this one as parent:
shrinkage towards zero; or the dashboard's volume and short-horizon metrics with free signs; or a tilt inside the
leaders board.
