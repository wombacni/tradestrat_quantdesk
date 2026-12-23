---
id: same_month_stocks
title: Stocks that did well in the same calendar month of past years, alone and as a filter on momentum
team: lead (design by a test agent), on the owner's request of 23 Dec 2026
published_evidence:
  - "Keloharju, Linnainmaa, Nyberg 2016, Return seasonalities, Journal of Finance 71(4); read in full as the working paper of December 2014, https://www.aqr.com/-/media/AQR/Documents/AQR-Insight-Award/2015/AllSeasons20141219pdf.pdf"
  - "Heston, Sadka 2008, Seasonality in the cross-section of stock returns, Journal of Financial Economics 87(2) (full text not reached; its sorts read from the two sources beside it)"
  - "Chen, Zimmermann 2022, Open source cross-sectional asset pricing, Critical Finance Review: signal documentation of MomSeasonShort, MomSeason, MomSeason06YrPlus (in ext/osap)"
role: alpha
universe: S&P 500 members as of each date with five years of price history, raw close above 5 USD, 60-session median traded dollar volume above 20M USD
dataset: data/store daily stocks and meta/sp500_membership.csv
dev_start: 2005-01-31
dev_end: 2018-12-31
locked_start: 2019-01-02
locked_end: 2026-12-11
replication:
  - name: osap_before_1963
    dataset: "ext/osap ports_decilesvw, signals MomSeasonShort, MomSeason, MomSeason06YrPlus, monthly"
    start: 1932-01-31
    end: 1962-12-31
    reason: these decades lie before both papers' samples; no test of the desk has read these three signals by name in any period (team G's scan of 176 signals held them unnamed for 2005 to 2021)
    ppy: 12
    grid: {}
    costs: text
    lag: 0
    skips_month: true
  - name: industries_before_1963
    dataset: "ext/french 49_industry_portfolios, value weighted, monthly"
    start: 1931-07-31
    end: 1962-12-31
    reason: no test of the desk has sorted industries on their calendar-month history (ind_trend read the 48-industry file from 1946 for a trend rule); the paper's industry test starts in 1963
    ppy: 12
    costs: text
    lag: 0
    skips_month: true
benchmark: SPY, and the equal weight of all eligible stocks
factors: [mkt_rf, smb, hml, rmw, cma, mom]
headline: grid_average
grid: {years: [5, 10]}
costs: {bps: 5, borrow_bps: 50, financing_spread: 0.025}
cash: tbill
sizing: rule A 50 names at 1/50, rule B 20 names at 1/20; every name reset at each monthly fill; fully invested, no leverage
max_tier: B
conditions: [long_side_positive_from_2012]
side_reads:
  - name: osap_1963_2025
    dataset: "ext/osap ports_decilesvw, the same three signals"
    start: 1963-01-31
    end: 2025-12-31
    ppy: 12
    lag: 0
  - name: industries_1963_2026
    dataset: "ext/french 49_industry_portfolios and 17_industry_portfolios, value weighted, monthly"
    start: 1963-01-31
    end: 2026-10-31
    ppy: 12
    lag: 0
falsified_if:
  - the mean monthly rank correlation between the same-month signal and the next month's return over all eligible stocks (average of the two cells) is not above zero in the development period and in the locked period (it must be positive in both)
  - rule A's net mean monthly return (grid average) is not above that of the off-season book in the development period and in the locked period (above in both is needed); then past returns in general did the work, not the calendar month
  - rule B's net excess Sharpe is not above that of plain 12-1 momentum with 20 names in the development period and in the locked period (above in both is needed)
---
# same_month_stocks: the calendar month as a stock signal

**Why this test.** Strategies S1 and S2 of `docs/research/lines/high_return/notes/hunt_seasonality.md`. Closest
entries: `idea_t20` (never run), `x_factor_themes_other` (JKP's seasonality theme 2005 to 2021, long leg minus
market Sharpe 0.45, t 1.9), `mom_div`, `tech_momentum`. No test of the desk has sorted stocks on calendar-month
history.

**Prior.** Rank correlation positive in both periods 0.55; rule A above the off-season book in both 0.45, above
the equal weight after costs in both 0.30; rule B above plain momentum in both 0.35; alpha t of 2 or more 0.07.
Expected lead over the equal weight +0.5% a year net (-1.5 to +3).

**Mechanism.** Expected returns differ by calendar month in a repeating way (payout and reporting calendars,
yearly flows, factor premia with seasons); the paper reads it as risk from common factors.

**Evidence** (gross). Keloharju et al., US stocks 1963 to 2011, value-weighted deciles on the 20-year same-month
average: top minus bottom 1.19% a month (t 6.27), on the other months -0.96%; 17 industries, top two minus bottom
two, 0.70% (t 3.79) [Table 1]; in 2003 to 2011 only 0.40% (t 1.35) and -0.49% [hunt note, Table 8]; turnover
"almost 100%" a month. Heston and Sadka's decile spreads, 1965 to 2002: 1.15%, 0.67% and 0.68% a month for years
1, 2 to 5 and 6 to 10 back [OSAP documentation].

**Exact rule.**
- *Calendar.* Sessions are the dates of the store's SPY file. D = last session of a calendar month. Everything is
  decided on data through D-1, the session before (weights row dated D-1, lag 1), and filled at the close of D.
  The holding month m of year y is the calendar month after D. First fill 31 January 2005; the locked run is the
  same run continued, counted from 2 January 2019; last fill 30 November 2026 (the days to 11 December count in
  the daily statistics only).
- *Prices* as in `mom_div` (`scripts/nl/tests_mom_div/stockpanel.py`): total-return closes with its verified
  corrections, no price in excluded ranges. r(i, month) = close on the month's last session / close on the last
  session of the month before - 1; missing if either close is missing.
- *Eligible set E.* `loaders_store_audit.clean_members_on(D-1, 'sp500', recover=True)`; a close on D-1; raw close
  above 5 USD; median traded dollar volume of the last 60 sessions above 20M USD (`mom_div`, clarification C11);
  at least 253 closes; r present for month m in each of the years y-1 to y-5. Ties by ticker everywhere.
- x(i, month) = r(i, month) minus the mean of r for that month over the stocks of this decision's E that have it
  (the paper's way of making unequal histories comparable).
- *Same-month signal* S_N(i) = mean of x(i, month m of year y-k) over k = 1 to N, values present only (five for
  `years: 5`, five to ten for `years: 10`).
- *Off-season signal* O_N(i) = mean of x over the months 13 to 12N-1 months before m whose distance is not a
  multiple of 12 (the paper's other-month sort: same window, latest eleven months skipped); under 40 values ranks
  last.
- *Momentum* R(i) = P(21) / P(252) - 1, P(k) = the stock's close k closes before D-1.
- **Rule A**, cell `years: N`: the 50 stocks of E with the highest S_N, 1/50 each. Headline: both cells as equal
  sub-accounts.
- **Rule B** (one rule): the 40 stocks of E with the highest R; of these, the 20 with the highest S_10, 1/20 each.
- Weights drift between fills; a missing price holds the position. Costs 5 basis points a side, also at 10.
- *No holding band.* Each list comes from another calendar month; two lists share about 12% of names by chance
  (E: about 260 stocks in 2005, 430 in 2018, 490 in 2026). Expected turnover 88% a month: 1.05% a year, 2.1% at
  double cost. A band of twice the list would save 0.1 points. Rule B: about half its names change each month,
  0.65% a year against 0.35% for plain momentum (assumed).
- Until 2010 the 10-year cell has five to nine years, so the cells start as nearly one rule; 2011 on is shown
  separately.

**Comparisons, each a registered row, both periods, same fills and same E.** C1 SPY. C2 equal weight of E, reset
at each fill, no cost. C3 plain momentum: the 50 (for rule A) and the 20 (for rule B) highest R. C4 off-season
book: the 50 highest O_N, both cells averaged. C5 the 20 stocks of rule B's shortlist that it leaves out (same
turnover: the cleanest pair), and all 40. C3 to C5 at 5 bp.

**Readings.** Net excess Sharpe and compound return of rule A and of rule B, block-bootstrap intervals, paired
differences to C1 to C5; criterion 3 on the lower alpha t of C1 and C2. Each month the Spearman rank correlation
over E between S_N (also O_N) and the return from the close of D to the close of the next D: mean, t over the
non-overlapping months, Newey-West beside it. Measured turnover and cost. Rule A minus C2 by calendar month. Whole
shares at 100,000 USD (criterion 8).

**Registered robustness runs.** (a) Lag 0, labelled upper bound. (b) *With the delisted set*: rule A, C2, C4 and
the rank correlation, fills from 29 January 2016. A member without a store series takes prices and volume from
`ext/us_stocks_delisted` under the label of its membership interval (`member_identity` verdicts `same`,
`same company, other price basis`, `not testable`), back to the last hole of more than 20 sessions: total return
from raw closes, splits and dividends of the set; a month with a daily move of the raw close below -33% or above
+50% and no split row is missing (no splits in the set before 28 March 2014). A series that ends while held is
sold at its last close (0%; -30% beside it). It adds 43 to 48 eligible names in 2016 to 2020, 11 by 2025. Not the
headline: doubtful origin, 54 of 107 labels without a second source, nothing to add before 2016.

**Long history, exact** (one read each, after the freeze). Both sets count under amendment A5: the newest return
in the signal ended eleven months before the fill.
- *OSAP:* each month the mean over the three signals of (decile `10` minus the mean of deciles `01` to `10`), less
  0.10% for costs; one series; robustness rows: each signal alone, and `ports_decilesew`. Shows whether the long
  side beat the average stock on the complete, survivor-free NYSE and Amex history; cannot show a 50-name book of
  index members or real costs.
- *Industries:* rule A as frozen, both cells: x, S_N and the five-year requirement as above among the industries
  with a return; the six highest S_N at equal weight, minus the equal weight of all available industries, less
  0.10% a month. Robustness rows: the off-season sort; the paper's own sort as the check of a published number (17
  industries, 20 years, top two minus bottom two, 1963 to 2011: 0.70%). Shows the part that comes from common
  factors; cannot show stock-specific seasonality.
- **Criterion 6**, months before 1963: t of at least 1.5 in one set (industries: average of the two cells) and a
  positive mean in the other. Side reads: 1963 to 2011 is the papers' sample (no evidence); the months from 2012
  are after the papers but not unseen (JKP above). Condition `long_side_positive_from_2012`: the OSAP series has a
  positive mean in 2012 to 2025.

**Data granularity.** Decided from month-end total-return closes (signal), daily closes and volume (momentum,
eligibility) and the member list of D-1; no open, high, low, intraday price or announcement time. Filled by one
batch of close orders on the last session of the month, placed by 15:50 New York time; the list is known the
evening before. The store has daily bars for the whole period. The long sets are monthly portfolios formed and
entered at the same month-end close: allowed by A5, no timing bias, but value-weighted and without real costs. The
delisted set ends on a name's last exchange day: a held name's final return is assumed, in the book's favour for
a failed company.

**Data warnings.** Not blind: `mom_div` and `tech_momentum` read these stocks to 2026. Survivors only: 56% of
members have a price in 2005, 69% in 2010, 87% in 2018; every book's level is too high by about 1.7 to 2.4 points
a year before 2016 (audit), which flatters the comparison with SPY. Books of the same members share the bias, and
a calendar signal cannot foresee a take-over (50 of 60 sampled missing names) or a failure, so the differences to
C2, C4 and C5 should be nearly free of it; run (b) checks this. No membership change after 18 August 2026; no
January 2000 return (the store starts on 3 January).

**Power** (assumed: monthly rank correlation with standard deviation 0.10, cross-sectional standard deviation of
monthly returns 8%, tracking error against C2 5% a year). The paper's large-firm quintile spread of 0.96% a month
[hunt note] is a rank correlation near 0.04 and a gross lead of the top 50 near 7% a year: visible in 167 development months
(standard error 0.008). A third of it, as in 2003 to 2011: t near 1.8 in development, 2.3 with the locked months,
and a net lead near 1.2% a year that the book needs over a century to show. The rank correlation decides; the
book's return cannot decide a small effect.

**Trials.** At most 90 registry rows (2 cells, rule B, 7 comparison books, 2 robustness runs and whole shares in
two periods; about 14 long-history rows).

**If the first run disappoints** (amendment A13), one change at a time: the sell-delay form inside plain momentum
(a holding that drops out is kept a month if its same-month signal is in the top fifth); sector-neutral selection;
the ten yearly lags as separate inputs of a learned model; 20-year lags once the store has them.
