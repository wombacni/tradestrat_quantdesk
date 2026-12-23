---
id: path_shape
title: A small learned model on the shape of the past year's price path
team: "lead (design by a test agent), wave 3 of 23 Dec 2026; related: learned_weights_v2"
published_evidence:
  - "Murray, Xia, Xiao 2024, Charting by machines, JFE 153, 103791. Text NOT read (SSRN, ScienceDirect and the package's files refused the fetch). Abstract via search pages: a machine-learned function of the past 12 months' cumulative returns forecasts the cross-section; strong among the largest 500 stocks; distinct from momentum and reversal. Search summaries and a secondary page (fintechai.org.uk/infographics/infographic_1739657574.php), unverified: convolutional network with LSTM, squared-error loss, normalised return target; model chosen on 1927-01 to 1963-06, tested 1963-07 to 2022; monthly excess return of deciles -0.14% to 0.93%, long-short 1.08%, largest 500 long-short 0.72% (t 4.37). Long side among the 500, turnover and costs: not found"
  - "Third-party rebuild, https://pypi.org/project/charting-by-machines/ (placeholder author): 12 cumulative monthly returns, months weighted equally, 30 fits averaged"
  - "Sumani, Jain, Agrawal, Ramtani, arXiv 2612.31420 (unrefereed), 501 large US stocks 2017 to June 2026: rank correlation 0.032 for a network with daily inputs, 0.014 for its best linear model on monthly path features"
role: alpha
universe: S&P 500 members as of each date, raw close above 5 USD, 60-session median traded dollar volume above 20M USD, 253 closes (rule R1)
dataset: "data/store daily stocks and meta/sp500_membership.csv; ext/us_stocks_delisted for members without a store series"
dev_start: 2015-01-02
dev_end: 2018-12-31
locked_start: 2019-01-02
locked_end: 2026-12-11
replication:
  - name: five_foreign_indices_us_weights
    dataset: "ext/intl_stocks, members as of each date of FTSE 100, DAX, CAC 40, Nikkei 225, S&P/TSX 60"
    start: 2015-01-05
    end: 2026-12-18
    reason: this model has never been run there; learned_weights_v2 and momentum tests read the set for other inputs, so it is not untouched. Survivors only, it can falsify and not confirm
    costs: text
    cash: text
  - name: french_49_industries_first_weights
    dataset: "ext/french 49_industry_portfolios, value weighted, monthly"
    start: 1927-07-31
    end: 2010-12-31
    reason: no model or ranking on the 12-month path has been run on it. Complete history with failed firms, but industries, not stocks, so context only
    ppy: 12
    grid: {}
    costs: text
    cash: text
    lag: 0
benchmark: the equal weight of all eligible stocks, reset monthly; SPY beside it
factors: [mkt_rf, smb, hml, rmw, cma, mom, st_rev]
headline: grid_average
grid: {prior_months: [60, 240, 960]}
costs: {bps: {SPY: 2, "*": 5}, borrow_bps: 50, financing_spread: 0.025}
cash: tbill
sizing: 50 names at 1/50 each, reset at every monthly fill, bought from the top 50 and kept while in the top 150, long only, no leverage
max_tier: B
falsified_if:
  - "read first: the mean over development months of the cross-sectional rank correlation between the 60-month cell's forecast and 12-1 momentum is above +0.9. The test then stops as 'momentum again'"
  - "locked period: the learned forecast's mean monthly rank correlation with realised returns is not positive, or not above that of 12-1 momentum. Development counts neither for nor against"
  - "locked period: after each month's regression of the forecast on 12-1 momentum, the residual's mean rank correlation with realised returns is not positive"
  - "five foreign indices with US weights: the learned forecast's mean rank correlation is not positive, or not above momentum's, over the whole period or from 2019"
---
# path_shape: does the shape of the past year say more than its end points?

**Why this test, and the route.** Rule 5 of `hunt_recent_papers.md`. The package (Mendeley x63r376783, version 2, CC BY 4.0) lists code, a training notebook, portfolio-level CSVs and a 2.6 GB randomised sample; **no weight file and no stock-level forecast file** by name. Its files could not be opened. So route (b): **the desk's own small model, not a replication.** One trial with frozen weights is not possible.

**Against `learned_weights_v2`** (same panel, nothing ranked from 2011). Different: the inputs are the whole path at monthly steps, including the latest month (short-term reversal, which v2 left out); squared terms allow curvature; the target is one month, not 63 sessions; no published signs; training starts in 2012, not 2001. Not different: large members, survivors before 2018, a linear learner, yearly refits that can chase flips, and a bias that teaches buying weakness.

**Prior.** 0.05 stop; 0.75 falsified in the locked period; 0.10 falsified only abroad; 0.07 a tie; 0.03 a pass. Expected locked gain over the equal weight: zero.

**Mechanism.** Investors may react differently to a gain earned steadily, early or late. The paper's effect may rest on small interactions a ridge cannot form, or on small stocks and early decades.

**Exact rule.**
- *Days:* t = last NYSE session of each month; P = total-return close. Panel, members, eligibility, R1 and R2 by import from `tests_learned_weights_v2`, except that 253 closes are needed, not 380.
- *Inputs:* with M0 the month end 12 months before t and Mk the k-th after it, CRk = P(Mk)/P(M0) - 1, k = 1..12 (CR12 ends at t). Each CRk becomes x = sqrt(12) x ((rank - 0.5)/N - 0.5) across the N eligible stocks. Features: the 12 x, and the 12 q = (x^2 - 1) x sqrt(5)/2.
- *Target:* the same rank transform of the return from the first close after t to the first close after the next month end (series ended: last close; no close at entry: left out).
- *Fit*, at the last session F of each year, first 31 December 2014. Training months: month ends from 31 January 2012 (delisted-set closes start in 2011) whose target has ended by F, the purge. S = mean over months of (1/N) sum z z', g = the same of z y; **w(m) = (S + (m/M) I)^-1 g**, M = training months (34 at the first fit).
- *Penalty* m = 60, 240, 960 (v2's); the headline averages the three books' returns, and the three monthly correlations.
- *Book:* rank by z'w with the latest fit, ties by ticker. Keep holdings ranked in the top 150; fill to 50 from the best not held; 1/50 each. Orders at the first close after t (lag 1). 5 bp a side, 10 beside. Ended series -30% (0% and -100% beside).

**Comparisons, each a registered row, same book rule:** 12-1 momentum, P(t-21)/P(t-252) - 1; equal weight of eligible stocks; SPY; the same ridge on the 12 x alone (is curvature worth anything?); the same ridge trained from July 2001 on the store, as in v2 (what does the more biased history teach?).

**Order of readings (fixed).** Rank correlation = Spearman, monthly, of the forecast at t with the return from one fill to the next. (1) Correlation with 12-1 momentum, the stop. On a stop, locked and replication data stay unread. (2) Against realised returns: learned, momentum, linear-only; paired differences with Newey-West t. (3) The same after momentum is taken out. (4) Weights of every fit, their sign changes, and the mean CR1..CR12 rank of the holdings. (5) Turnover. (6) Last: books, paired differences, alpha, largest loss; labelled not decidable by this sample.

**Outcomes.** Stop. *Falsified:* any of falsifiers 2 to 4. *Pass:* none, and learned minus momentum in (2) has t of 2 or more in the locked period. *Tie:* the rest. No paper book changes.

**Replication** (one read each). Foreign: the latest US fit dated on or before t, fill and readings as v2 did abroad. Industries: the first fit's three weight sets, inputs compounded from monthly returns, month-end fill; rank correlation of learned and momentum only. It is a transfer to other objects with weights from later years; industries tend to continue where stocks reverse, so it cannot falsify.

**Data granularity.** Decided on daily closes (month ends) through t; filled by a close order placed by 15:50 New York time on the next session. The store has both; no open or intraday price is needed. Industry data are monthly at lag 0, which flatters.

**Data warnings.** Not blind. The delisted set has doubtful origin, no delisting returns and only survivors before 2018, so training months 2012 to 2017 miss the firms that failed. The foreign set holds survivors.

**Power.** At an assumed monthly spread of 0.10 and correlation 0.5 between the two series, 95 locked months detect a difference of about 0.02: the size a working forecast would have.

**Trials.** About 8 rows per read, at most 24.

**If it disappoints.** One change, own pre-registration: the small network (32, 16; ten seeds) on the same inputs, only if Documentation.pdf or the notebook, obtained by the owner, shows the paper's gain to rest on non-linearity.
