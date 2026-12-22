---
id: mom_div
title: Diversified large-cap momentum in place of the five-name book
team: 1C proposal
published_evidence:
  - "Jegadeesh, Titman 1993, JF; Asness, Frazzini, Israel, Moskowitz 2014, Fact, fiction and momentum investing, JPM"
  - "Blitz, Huij, Martens 2011, Residual momentum, J. Empirical Finance, https://repub.eur.nl/pub/22252/ResidualMomentum-2011.pdf"
  - "Novy-Marx, Velikov 2016, A taxonomy of anomalies and their trading costs, RFS"
role: alpha
universe: S&P 500 members as of each date, raw close above 5 USD, 60-day median dollar volume above 20M USD
dataset: data/store daily stocks and meta/sp500_membership.csv
dev_start: 2005-01-03
dev_end: 2021-12-31
locked_start: 2022-01-03
locked_end: 2026-12-11
replication:
  - name: big_winners_outside_us
    dataset: "ext/french 25 portfolios size x momentum: Europe, Japan, Asia Pacific ex Japan; monthly"
    start: 1990-11-30
    end: 2026-10-30
    reason: French international portfolios were never used in this project
  - name: big_winners_us_before_2005
    dataset: "ext/french 25 portfolios size x momentum, US, monthly"
    start: 1927-01-31
    end: 2004-12-31
    reason: decades before the project's stock data
benchmark: equal-weight mean of all eligible stocks, and SPY
factors: [mkt_rf, smb, hml, rmw, cma, mom]
headline: grid_average
grid: {signal: [raw, raw_plus_residual], n: [30, 50, 100]}
costs: {bps: 5, borrow_bps: 50, financing_spread: 0.015}
cash: tbill
sizing: equal weight per name, long only, four staggered tranches
falsified_if:
  - big winners minus the big-stock market, less 1% a year cost, is not positive in the pooled non-US set from 2010 on
  - paired Sharpe difference to the five-name book (config/paper.yaml mom_rot_sp500, lag 1, 5 bp) is not positive in development and locked period
  - the residual cells do not beat the raw cells in both periods (then drop the residual signal, no other change)
---
# mom_div: diversified momentum

**Prior: 0.40 that large-cap long-only momentum beats the market net from now on (alpha about 0, -1.5 to +1.5% a year); 0.75 that this construction has a better Sharpe than five names.**
Net Sharpe about 0.50, nearly all of it market. Rank 8. It is on the list because it replaces something the owner already trades, not because it is new alpha.

**Mechanism.** Slow reaction to firm news, later herding. The construction changes add no premium: they remove risk nobody pays for (single names, one lookback, one rebalance day).

**Evidence.**
- Live products over ten years bracket zero: AQR Large Cap Momentum fund 13.94% against 14.59% for the Russell 1000, to 2025-12 [F, https://funds.aqr.com/-/media/Files/Fund-Documents/Custom-Documents/AQR-Funds_Equity-Reorg_March-2026.pdf];
  MSCI USA Momentum index 13.78% against 14.11% to 2026-11, before fees and costs [F, factsheet https://www.msci.com/documents/10199/255599/msci-usa-momentum-index-usd-net.pdf]; QMOM (50 names) 10.9% against 14.4% [f];
  SPMO ahead, almost all of it in 2024-2025 [S].
- Residual momentum in the largest 10% of stocks, 1930-2009, long-short, gross: Sharpe 0.60 against 0.36 [F, section 5.2, Table 8]. No long-only net test in large caps was found; expected gain here +0.03.
- Buy and hold band: turnover 34.5% to 18.8% a month, net spread 68 to 85 bp in all stocks [f, Novy-Marx, Velikov]; at 5 bp a side it saves little.
- Rebalance-date luck in momentum indices about 1.9% a year between start dates, shrinking with the number of tranches [S].
- Rejected as improvements: 52-week high, sector neutrality, trend filter, frog in the pan (a 2006-2025 S&P 500 test shows the opposite sign [D]), volatility scaling as a source of return (cost evidence [A], our own tests).

**Replication, exact** (one read, after the freeze). Monthly: `BIG HiPRIOR` (big winners) minus the value-weighted mean of the five ME5 cells (weights `avg_firm_size` x `n_firms` of the month before), minus 1%/12 for costs, monthly annualisation (the bench must accept `ppy: 12` per replication set), no T-bill. Non-US set: equal average of the
three regions, evaluated from 2010-01; the years before are shown only. US set 1927-2004. One series each, no grid. If the mean is negative the strategy may go on only as a **replacement for risk reasons** and must be described that way.

**Exact rule.**
- Fill days: sessions 1, 6, 11, 16 of each month from January 2004. On each, one of four name lists is renewed with data through F-1; the target is the sum of the four lists at 1/(4n) a name, all names are reset that day.
- Universe: `loaders_store_audit.clean_members_on(F-1, 'sp500', recover=True)`, bad price ranges excluded, raw close above 5 USD, median of close x volume over 60 sessions above 20M USD, at least 253 closes. Ties by ticker.
- `raw`: score = mean of the percentile ranks, among eligible stocks, of three returns P(F-1-21)/P(F-1-L) - 1 with L = 63, 126, 252.
- `raw_plus_residual`: mean of `raw`'s score (re-ranked to percentiles) and the percentile rank of residual momentum. Residual momentum: 36 blocks of 21 sessions ending at F-1; regress (with intercept) the block returns in excess of bills on SPY minus bills,
  IWM minus SPY and IWD minus IWF; take the residuals of blocks 2 to 12 counted back (skip the latest); score = sum of these 11 residuals / their standard deviation. ETF factors are used because the French factors
  appear about two months late. The paper uses three-factor residuals over 36 months, 12-1, scaled the same way. A stock without 36 blocks gets the median rank.
- Tranche holdings: keep a holding while its rank is within 2n; fill the free places with the best-ranked stocks not held; n names, equal weight at the fill. A stock that leaves the index is sold at the next fill day of its tranche.
- 100 names at 100,000 USD means about 1,000 USD a name, 250 USD a tranche: only possible with fractional day orders. State it; with whole shares n = 30 is the practical cell. The whole-share run is part of criterion 8.

**Data warning.** 25% of members have no price in 2005-2021 (project audit). Report 2010 on and 2019 on separately; the replication sets are free of this bias.
**Correlation prior.** SPY 0.85 to 0.9; five-name book 0.7; index reversal 0.2 to 0.3.
**Power.** An alpha of 1% a year with 7% tracking error needs about 380 years. Only the comparison with the five-name book (idiosyncratic risk) has a chance of being visible.

---

## Rulings of the main session (22 Dec 2026, frozen with this file, before any run)

- Text above taken over from team 1C without changes, unless a ruling here says otherwise.
- Developer, reader of the locked period and re-implementer are three different agents. The developer never sees locked or replication results before the freeze.
- Headline is the average over the grid. No cell is picked, now or later. All cells are shown.
- "Not blind" locked periods are a check, not evidence; then the replication set carries the weight.
- This candidate is one of 13 in the programme's Benjamini-Hochberg correction, whatever happens to it.
- The comparison with the five-name book uses that book's rule at lag 1 with costs, on the same corrected prices and members.
- If it replaces nothing better but lowers risk with a paired interval above zero, it is reported as a risk improvement, Tier B at most.
