# Strategy hunt: seasonality and calendar rules that select (23 December 2026)

Read depth: **F** = full text extracted and the cited passages read; **S** = search excerpt or summary only.
No backtest, no return of our own, nothing downloaded.

## What the evidence says first

Keloharju, Linnainmaa, Nyberg, "Return seasonalities" (JF 2016; read as the Dec 2014 working paper,
https://www.aqr.com/-/media/AQR/Documents/AQR-Insight-Award/2015/AllSeasons20141219pdf.pdf , **F**), US stocks,
value-weighted portfolios where stated, gross:

- Top minus bottom decile on the 20-year same-month average: 1.19% a month (t 6.3), 1963 to 2011. The same sort on the
  *other* months: -0.96%.
- Large firms (above the NYSE median), quintiles: 0.96% a month (t 5.7); long quintile 1.30% excess, short 0.34%.
- By decade, individual stocks: 1.13, 0.83, 1.89, 1.65, then **0.40 (t 1.35) in 2003 to 2011**.
- 17 industries, top two minus bottom two: 0.70% (t 3.8); by decade 0.68, 0.69, 0.95, 1.57, **-0.49** in 2003 to 2011.
- Monthly turnover near 100%. The authors suggest using the signal to delay sales inside another strategy.

So the effect is large in the long sample, weak after 2003, and the desk's own reading of the published portfolios
(`x_factor_themes_other`: long leg minus market Sharpe 0.45, t 1.9, 2005 to 2021, gross) says something is left.

## S1. Same-month stocks

**What:** each month hold the large stocks that have usually done well in the coming calendar month. Other side:
investors and flows that ignore firm-specific yearly patterns (dividends, reporting season, factor premia that
rotate over the year). The authors read it as risk; Keloharju et al. (JFE 2021, **S**) examine risk against mispricing.

**Sources:** above; Heston and Sadka, "Seasonality in the cross-section of stock returns", JFE 2008 (**S**: 1963 to 2002,
effect at annual lags up to 20 years). OSAP replications (signal list read, returns not): `MomSeasonShort` (last year;
1.15% a month in the original, equal-weighted), `MomSeason` (years 2 to 5; 0.67), `MomSeason06YrPlus` (6 to 10; 0.68).

**Rule:**
- Universe: S&P 500 members as of the decision date.
- Signal for month m of year y: mean total return of the stock in month m of years y-1 to y-10; use all available,
  at least 5.
- Buy the top 50, equal weight, at the close of the last session of month m-1; hold one month; repeat. Fully invested.
  The signal is over 11 months old at the fill, so there is no timing problem.
- Grid: lags {1 to 5, 1 to 10, 2 to 10}; 2 to 10 removes the plain one-year momentum term.

**Data and comparison:** store bars from 2000, so test 2005 to 2026 (full 10 lags from 2010). Compare with the equal
weight of the same members (same survivorship) and with the *other-month* placebo sort. Longer, survivor-free check:
the OSAP decile portfolios to December 2025, long decile minus market.

**Expect:** 1 to 3% a year over equal weight before cost, market-like volatility; about 1.2% a year cost at 5 bp a side.
**Fails if** large-cap seasonality has gone, as 2003 to 2011 hints; delisted names missing before 2011 flatter both
legs. **Second version:** 20-year lags from a longer source; sector-neutral selection; a learned model that takes the
10 annual lags as separate inputs.

## S2. Momentum with a seasonal filter

**What:** the owner's kind of momentum book, but among strong stocks prefer those entering a good month and avoid those
entering a bad one. My combination; sources are S1 and the authors' advice to trade seasonality "on the margin" of
another strategy (their footnote citing Novy-Marx and Velikov's cost method). Costs almost no extra turnover.

**Rule:**
- Universe: S&P 500 members (second run: Nasdaq-100 members from 2007).
- At each month end: momentum = return from 12 months ago to 1 month ago. Shortlist the top 40.
- Among the 40, buy the 20 with the highest S1 signal (lags 1 to 10 years), equal weight, monthly, lag 1.
- One variant only: **sell delay**: plain top 20 momentum, but a holding that drops out is kept one more month if its
  S1 signal for that month is in the top fifth of the universe.

**Data and comparison:** as S1; test 2005 to 2026. Compare with plain top-20 momentum from the same universe and
dates, which is the only honest yardstick; also a random 20 of the 40 (many draws).

**Expect:** momentum's return and risk, plus or minus a small amount; the question is whether the filter beats random
selection from the same shortlist. **Fails if** the seasonal signal is noise among high-volatility names. **Second
version:** score = momentum rank plus seasonal rank; Nasdaq-100 with 10 names.

## S3. Earnings-season stocks

**What:** buy firms about to report the quarter that is *usually* their strongest. Investors anchor on the three weaker
recent quarters and are surprised by something predictable.

**Source:** Chang, Hartzmark, Solomon, Soltes, "Being surprised by the unsurprising: earnings seasonality and stock
returns", RFS 2017; read as the April 2015 draft (**F**, passages):
https://www7.uc.cl/economia/finance_uc/docs/conferences/9th/SOLOMON%20Seasonality%204-6-15_FINAL_PUBLIC.pdf .
September 1972 to October 2013, gross: top quintile four-factor alpha 0.65% a month, bottom 0.31% (equal-weighted);
long-short 0.35 equal-weighted and **0.55 value-weighted (t 3.1)**, so not a small-stock effect; driven by the long side.

**Rule:**
- Universe: S&P 500 members that reported in month m twelve months ago (the predicted reporters of month m).
- Earnings rank: take split-adjusted EPS of quarters t-23 to t-4 (20 quarters, all required), rank them 1 to 20
  (largest = 20), average the ranks of t-4, t-8, t-12, t-16, t-20 (the same fiscal quarter as the coming one).
- Buy the top fifth, at least 20 names, equal weight, at the last close of month m-1; hold the month. At most 5% a name;
  any unused weight goes into SPY (the third month of a quarter has few reporters).
- One variant: 12 quarters instead of 20.

**Data and comparison:** earnings calendar (EPS, 2009 on) and filings fundamentals (2009 on, with prior-year
comparatives); splits. 20 quarters gives a test from about 2014, 12 quarters from about 2012. Compare with the equal
weight of *all* predicted reporters that month (isolates seasonality from the announcement premium) and SPY. Desk
`idea_w4_02` found the plain announcement premium too small (0.11% a week, t 1.4); this is the sorted version.

**Expect:** 2 to 4% a year over all reporters before cost, higher single-name risk around reports. **Fails if** analysts
have learned it; EPS restatements and split handling can spoil the rank (use values as first filed). **Second version:**
rank on revenue or operating income; hold only from 10 sessions before the expected date to 1 after.

## S4. Winter cyclicals, summer defensives

**What:** always invested; production sectors November to April, consumption sectors May to October. Other side: the
investor who holds a fixed mix while risk appetite and production have a yearly cycle.

**Source:** Jacobsen and Visaltanachoti, "The Halloween effect in US sectors", Financial Review 2009 (**F**),
http://www.andre-stagge.de/wp-content/uploads/2016/04/The-Halloween-Effect-in-U.S.-Sectors.pdf . French industries,
gross: 1926 to 2006 the switch earns 1.08% a month, standard deviation 5.71 (market about 0.81 and 5.42), three-factor
alpha 0.26% (t 2.7); 1990 to 2006: 1.63% against 0.86%, deviation 4.29 against 4.16. Later evidence: the market-wide
effect was found robust (Zhang and Jacobsen 2021, **S**) and also weakened in the US (Dichtl and Drobetz 2015, **S**).
I found no sector test after 2015.

**Rule:**
- Close of the last session of October: XLI, XLB, XLY, one third each.
- Close of the last session of April: XLP, XLV, XLU, one third each.
- No other trades, no cash, no leverage.

**Data and comparison:** sector funds 1999 to 2026 (2007 on is after the paper's sample). Exact replication on French
49 industries from 1926: winter = Autos, Coal, Construction, Machinery, Textiles; summer = Beer, Drugs, Food, Smoke,
Utilities. Compare with SPY, with all six funds held all year, and with the two halves swapped.

**Expect:** 1 to 3% a year over SPY if it still works, similar volatility; two trades a year. **Fails through** long
runs where technology (in neither list) leads. **Second version:** add XLK to the winter leg; size winter at 1.3 times.
Near `idea_t17` (equities or bills by half-year), which this is not: it never leaves the market.

## S5. Same-month sector rotation

**What:** each month hold the sectors that have historically been strongest in that month.

**Sources:** Keloharju et al. above (industries, including the negative 2003 to 2011); Heston and Sadka (2010, JFQA,
**S**) for the pattern abroad.

**Rule:**
- Signal from French 12 industries, which gives long history before the funds existed: mean return in month m over
  years y-1 to y-20. All inputs are at least 11 months old, so publication lag does not matter.
- Map: NoDur XLP, Enrgy XLE, Utils XLU, Hlth XLV, BusEq XLK, Money XLF, Shops XLY, Manuf XLI, Chems XLB (approximate).
- Hold the top 3 of these 9 funds, equal weight, from the last close of month m-1 for one month. Grid: 10 or 20 years.

**Data and comparison:** funds 1999 to 2026; French 49 from 1926 for the long version (top 8). Compare with equal
weight of the nine funds and with SPY.

**Expect:** small edge; cheap to trade. **Fails** as it did 2003 to 2011. **Second version:** combine with 12-month
sector momentum (rank sum); the energy-in-spring and staples-in-autumn patterns are what a model would learn.

## S6. Dividend-month large caps

**What:** hold companies in the month they are expected to pay, because dividend buyers push them up before the ex-date.

**Source:** Hartzmark and Solomon, "The dividend month premium", JFE 2013 (**S**). 1927 to 2009. The 2011 draft, as
summarised by https://www.cxoadvisory.com/fundamental-valuation/dividend-month-premium , gives a long-only four-factor
alpha of 0.41% a month equal-weighted and **0.24% value-weighted**, gross. OSAP `DivSeason`: 0.36% a month.

**Rule:**
- S&P 500 members that pay quarterly and went ex 3, 6, 9 or 12 months before month m; semi-annual payers 6 or 12,
  annual payers 12.
- Equal weight all of them for month m, last close to last close; rebalance monthly.

**Data and comparison:** dividend dates. The store's long dividend table is the DoltHub one, which is not yet approved
for use (needs a ruling, or a free re-download of dividend events). Compare with all S&P payers, equal weight.
Desk notes `idea_t21`, `idea_w4_08`: judged eaten by turnover, never run.

**Expect:** 1 to 2% a year after cost at best; German tax on every dividend eats part of it. **Second version:** only
the highest-yield third of predicted payers, or use it as a filter inside S2.

## Looked at, not specified

- January rebound of the year's losers: the evidence is mostly small and illiquid stocks; I found no large-cap test
  worth copying. The desk's January rule in municipal funds (`muni_cef_january`) is the tradable form it has.
- Pre-holiday, payday, month-end flows: index-level day effects, already covered.
- Same-month seasonality across country funds (`idea_t20`): the desk's earlier reading was that it dies at lag 1.

## Ranking

1. **S2** momentum with seasonal filter (nearest to what the owner trades, cheap, clean yardstick).
2. **S1** same-month stocks (the best-documented; also supplies S2's signal; run both together).
3. **S3** earnings-season stocks (largest value-weighted figure, never tried on the desk's earnings data).
4. **S4** winter cyclicals, summer defensives (simple, two trades a year, long replication possible).
5. **S5** same-month sector rotation.
6. **S6** dividend month.
