---
id: learned_weights_v2
title: Learned weights on the dashboard's metrics, signs learned from the data
team: "lead (design by a test agent), on the owner's ruling of 23 Dec 2026 that an idea is not closed after one run; second version under amendment A13, parent: learned_weights"
published_evidence:
  - "Jegadeesh, Titman 1993, JF 48(1). Read: method and Table I. Ranking on the past 12 months, held 3 months: 1.31% a month (t 3.74), NYSE and AMEX, 1965 to 1989. The paper skips a week or nothing; skipping a month is the later convention"
  - "George, Hwang 2004, JF 59(5). Read: method, Table I, note 3. Current price over the highest price of the past 12 months, best against worst 30%: 0.45% a month (t 2.00), all CRSP stocks, July 1963 to December 2001"
  - "Avramov, Kaplanski, Subrahmanyam, working paper of October 2018; published 2021, Review of Financial Economics 39(2) (abstract only). Read: introduction, data section, appendix A. Their variable is the 21-day average over the 200-day average, sign positive, June 1977 to October 2015, price above 5 dollars; the price against its 200-day average is only a control there"
  - "Blitz, Huij, Martens 2011, Journal of Empirical Finance (accepted manuscript). Read: sections 3 and 5.2. Residual of a 36-month three-factor regression, months 12 to 2 back, over its standard deviation, sign positive, 1930 to 2009; largest tenth of stocks: Sharpe 0.60 against 0.36"
  - "Ang, Hodrick, Xing, Zhang 2006, JF 61(1). Read: section II, Tables VI and X, section C. Volatility of daily returns over one month, total or against three factors, sign negative, value weighted, July 1963 to December 2000; holds with 12 months of daily data; not significant in the largest size fifth"
  - "Gu, Kelly, Xiu 2020, RFS 33(5), as read for notes/learned_models.md: top decile Sharpe 0.81 with a network, 0.79 with a three-signal linear model"
role: alpha
universe: S&P 500 members as of each date, raw close above 5 USD, 60-session median traded dollar volume above 20M USD, all five features present (380 closes; in a delisted-set series a hole of at most two sessions is carried, rule R1)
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
    reason: unread by this line (the parent stopped before it). Read once by tech_momentum and risk_layer for trend rules and registered on 23 Dec by ndx_leaders for another rule; no ranking on these five metrics and no learned weighting was run on it; plain 12-1 momentum was read there as a baseline, so it is not untouched. A panel of survivors
    costs: text
    cash: text
  - name: osap_single_features_long_side
    dataset: "ext/osap value-weighted decile portfolios of Mom12m, High52, ResidualMomentum and RealizedVol, monthly"
    start: 1930-06-30
    end: 2025-12-31
    reason: unread by this line; the decile legs of these four signals were read by no finished test (ndx_leaders registers portfolio 10 of two of them); team G read the long-short series of 176 signals for 2005 to 2021. Context for the published signs on the complete US stock history, it reaches no criterion
    ppy: 12
    grid: {}
    costs: text
    cash: text
    lag: 0
benchmark: the fixed-sign equal-weight composite of the same five ranks under the same book rule; SPY beside it
factors: [mkt_rf, smb, hml, rmw, cma, mom]
headline: grid_average
grid: {prior_months: [60, 240, 960]}
costs: {bps: 5, borrow_bps: 50, financing_spread: 0.025}
cash: tbill
sizing: 30 names at 1/30 each, reset at every monthly fill, long only, no leverage
max_tier: B
falsified_if:
  - "read first, before any return of a forecast or book: the mean over the development months of the cross-sectional rank correlation between the least-shrunk learned forecast (the 60-month cell) and the fixed-sign composite is above +0.9. Then the test stops with the outcome 'learning changes nothing'. A negative value is no stop"
  - in the locked period the paired monthly difference of rank correlations with realised returns, learned minus composite, is not positive, or the learned forecast's own mean rank correlation is not positive. The development period does not count, for or against
  - in the locked period the learned forecast, after 12-1 momentum is taken out of it, has no positive mean rank correlation with realised returns
  - in the five foreign indices, with the US weights, the difference learned minus composite or the learned forecast's own mean rank correlation is not positive, over the whole period or over the months from 2019 (then the learned signs do not carry abroad)
---
# learned_weights_v2: the same five metrics, but the data choose the signs

**Why this test.** The owner finds learned price and volume models the most promising direction and has ruled that
an idea is not closed after one run. The parent `learned_weights` stopped at its first check: its estimator fixed
the five signs from the literature and fell back to equal weights in 13 of 14 yearly fits, so the learner hardly
ever chose. No return was read. **The one change (A13): the estimator.** Metrics, target, purge, refits, penalties,
book, periods and sets are the parent's. Closest entries: `learned_weights`, `idea_hr_learned_weights`,
`idea_w4_13`, `eq_composite`, `tech_momentum`, `mom_div`. Sources as read for the parent, not reopened.

**The survivorship warning, the heart of this version.** The parent's fits recorded each signed metric's mean rank
correlation with the target, and they were looked at: distance to the 200-day average pointed against its published
sign in all 14 fits, the 52-week high and low volatility in 13, the own move in 11, the 12-1 return in 10. A learner
with free signs will therefore learn, in the development years, to buy stocks that are far below their high and
their average and that are volatile. A panel without the companies that failed produces that pattern by itself: of
the stocks that fell, only those that came back are in it. Priced members: 52% in 2001, 71% in 2010 (survivors
only), 79% in 2011 and 94% in 2017 with the delisted set, practically all from 2019. So **the development period
cannot judge**: a better rank correlation than the composite's there is what the bias predicts, and it counts
neither for nor against. The judge is the locked period, where membership is complete and the weights in force
were still learned mostly on the biased years (all training months of the 2018 fit, seven in ten of the 2025 fit):
what is only the bias fails there. The foreign set is itself a panel of survivors (members with a price: 79% at the
end of 2008, 92% at the end of 2019; London 62% and 80%), so it favours the same pattern: **it can falsify, it
cannot confirm.** The judge of anything that passes is the forward paper test (A13).

**Prior.** 0.05 the stop; 0.50 falsified in the locked period; 0.10 falsified only abroad; 0.30 a tie; 0.05 a pass.
0.8 that learned beats the composite in development, which is no evidence. Expected locked gain 0.000.

**Mechanism.** None of its own. The published signs come from all-stock samples that end between 1989 and 2015;
among large index members after 2000 they may be weaker or reversed. Learning adds only if the relations are stable
in sign and size. The competing explanation of any reversed sign is the missing companies.

**Features** at each month end t (last NYSE session), from total-return closes P through t, with
`quantdesk/risk_metrics.py` on the session calendar and full windows; r = daily log return. The published sign stays
in the rank, so a negative weight means the data reverse it.

| | Formula | Published sign |
|---|---|---|
| MOM | P(t-21)/P(t-252) - 1 | + |
| HIGH | `drawdown_now(P, 252)` | + |
| MA200 | `distance_to_ma(P, 200)` | + |
| RES | `excess_z(r, r_SPY, h=126, window=252)` | + |
| VOL | `realised_vol(r, 252)` | - |

**Exact rule.**
- *Eligible at t:* the universe above; members and corrected prices as in `mom_div`, the delisted set joined as in
  `ndx_leaders` (`tests_ndx_leaders/stock_join.py`), then rules R1 and R2. A missing close inside a window that R1
  does not carry makes the stock ineligible.
- *Ranks.* z(i,t,k) = sqrt(12) x ((rank - 0.5)/N(t) - 0.5) of sign x feature among the N(t) eligible stocks, average
  ranks for ties. y(i,t) = the same transform of P(t+64)/P(t+1) - 1 (a series that ends earlier: its last close; no
  close on t+1: the stock leaves that month's target).
- *Fit*, dated F = last session of each year, first 30 Dec 2005 (21 fits, 14 in development). Training months: the M
  month ends from 31 July 2001 whose session t+64 is on or before F (the 63-session purge; M = 50 to 206 in
  development). S = mean over months of (1/N) sum z z', g = mean over months of (1/N) sum z y:
  **w(m) = (S + (m/M) I)^-1 g**, the minimum over all w of w'Sw - 2 g'w + (m/M) |w|^2. No sign constraint, no prior
  scale, no fallback: every month from December 2005 has fitted weights.
- *Penalty* m = 60, 240, 960 (the parent's): a prior of zero weights that counts like m months of data. As m grows
  the direction of w tends to g, each metric weighted by its own past rank correlation with the target; no cell is
  the composite by construction. Nothing is tuned.
- *Forecast* f(m) = z'w(m) with the latest fit dated on or before t; only its order is used. Composite c = z'1.
- *Book.* Rank by forecast, ties by ticker. Keep a holding while it is eligible and inside the best 90; fill up to
  30 with the best not held; all at 1/30. Orders at the close of the first session after t (lag 1). 5 bp a side,
  double beside. Missing price `hold` (an order without a price is skipped). A series that ends while held: -30%;
  0% and -100% beside, the last because a learner that buys weakness holds more failures.

**Comparisons, each a registered row, same book rule:** the fixed-sign composite c; MOM alone; equal weight of all
eligible stocks, reset monthly; SPY (2 bp).

**Order of readings (fixed).** Rank correlation = Spearman across eligible stocks, monthly, of a forecast at t with
the return from one fill close to the next (non-overlapping); a month belongs to the period in which that return
ends (155 and 96 months). "Learned" = the mean of the three cells' monthly correlations; the book headline is the
average of the three books.
1. The stop, on the 60-month cell (decisions of 30 Dec 2005 to 31 Oct 2018); reported for all three cells with the
   number of fits in which each weight is negative. On a stop the locked, foreign and OSAP data stay unread.
2. Rank correlation of learned, c and MOM; paired difference learned minus c with Newey-West t and bootstrap
   interval. Development whole and split at 2011, labelled biased.
3. Weights of every refit, scaled to a sum of absolute values of 1: range, yearly change, negative weights and sign
   changes per metric; the mean rank of each book's holdings on the five metrics (what it buys).
4. Reading 2 after the month's regression of each forecast on z(MOM) is taken out.
5. Monthly turnover of each book.
6. Last: net excess Sharpe and paired differences to the four baselines, alpha against SPY and six factors, largest
   loss. Labelled "not decidable by this sample" (87 to 350 years, the parent's arithmetic).

**Outcomes.** Stop. *Falsified:* any of falsifiers 2 to 4. *Pass:* none, and the locked difference in 2 has t of 2
or more. *Tie:* the rest. No outcome changes a paper book; a pass leads to a separate pre-registration.

**Data rules** (delisted-set series only, looking backwards only, part of the frozen rule).
- *R1, short holes: the ruling the parent asked for.* The set has no close for many series on the 11 dates on which
  its data sheet nulled copied closes (5 May 2011; 29 Nov 2013; 19 and 21 Aug, 18 Sept, 24 and 29 Oct 2014; 1 and
  6 Nov and 27 Dec 2018; 14 Feb 2019) and, by the coverage count for this file, on 23 Aug and 17 Sept 2019 (64 and
  63 of 90 series); a list of the 11 would leave about 45 members out until March 2021. So the rule is general: for
  features and eligibility, a session without a close takes the values of the series' last close (level, as-traded
  close, dollar volume) if that lies at most two sessions back. That carries 677 of the 689 holes inside these
  series; the 12 longer ones (4 to 11 sessions) exclude the name as before. Returns are untouched (the level is
  chained across the hole). Fills, targets and realised returns keep the parent's rule: without a close on the fill
  day the order is skipped and the name leaves that month's target and reading (1 Nov 2018: 25 members). No bias in
  direction; on 29 Nov 2013, a month end, 32 members are ranked on the close of 27 Nov.
- *R2, unrecorded splits* (the false moves of about -50% in CERN, COG, DISCA, DISCK). The joined panel lists every
  raw day move beyond 40% without a split row and sets it to zero only within 1% of a whole split ratio. Rule, from
  reasoning and not from the list: a listed move is a split if (a) the price ratio, multiplied or divided by the
  nearest whole n from 2 to 50, lies within 10% of 1, and (b) the day's traded dollar volume is below 3 times the
  median of the 60 sessions before (at least 20 present). Its return becomes n x ratio - 1 (ratio / n - 1 for a
  reverse split) in the level used everywhere. Reason: a day on which an index member really moves 40% trades many
  times its usual value, a split day does not, and a split day's own move is rarely beyond 10%. Every listed move
  and its class is printed before any return is computed; what the rule leaves stays a real move, also in those
  four names. Not covered: splits below the 40% threshold (3:2, 5:4), which stay as false losses.

**Replication** (one read each, by another agent): both sets exactly as the parent's text defines them, with the
US weights of the latest fit; the stock store starts in 2000, so there is no long history of the learned mix and no
series of `ext/long_history` is needed. Added:
- *Foreign.* As the parent's code has it, all five countries are filled at the close of the first day after the
  month ends on which every exchange is open. Readings 2 and 4 for the whole period and for the months from 2019;
  beside them, per metric, the sign of the US weight in force and of the metric's own rank correlation abroad.
- *OSAP* (complete US history with the companies that failed): each signal's long decile minus the mean of the
  ten also for 2006 to 2018 and 2019 to 2025. A published sign that holds there in 2006 to 2018 while the member
  panel reverses it points to the missing companies or to large stocks; it cannot tell these apart.

**Data granularity.** Decided on daily closes of t; filled by a close order placed by 15:50 New York time on the
next session (abroad: a later local close, see above). The store has these closes for the whole period; no open,
high, low or intraday price is needed (HIGH uses closes, as the dashboard does). R2 needs the day's volume, which
the delisted set has. OSAP is monthly at lag 0: flattering, context only.

**Data warnings.** Not blind: the parent's fit inputs were seen, and nothing in the US data is unseen by the desk.
The delisted set: origin doubtful, a symbol is not a company, no delisting returns, split rows missing before 28
March 2014, survivors only before 2018. The -30% for a series that ends is an assumption.

**Power.** Assumed monthly spread of a rank correlation 0.10. The paired difference then spreads by 0.10 x
sqrt(2 (1 - rho)), rho = correlation of the two monthly series: at rho 0.9, 96 months detect a gain of 0.013; at 0,
0.040; at -0.9, 0.056, against an assumed level of 0.02 to 0.03 for a forecast that works. If the learner runs
against the composite, a tie is the likely reading even if learning helps; the falsifiers' signs are what the
sample decides.

**Trials.** 9, 9 and 6 rows in the three reads, 5 for OSAP: at most 32. The line counts together (A13): the parent's
3 rows plus these, at most 35, and the deflated Sharpe is computed on that count.

**If this version disappoints.** One change, own pre-registration, this line as parent. Named now: a
`learned_weights_v3` that adds the dashboard's 5- and 21-session own moves, relative volume and volatility ratio
with free signs, only if this version does not stop. They are not in this version because each added metric with a
free sign adds noise that 50 to 200 training months cannot average out.
