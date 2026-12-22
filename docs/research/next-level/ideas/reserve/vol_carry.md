---
id: vol_carry
title: Capped short-volatility carry through SVXY with a term-structure filter
team: 1C proposal
published_evidence:
  - "Simon, Campasano 2014, The VIX futures basis, Journal of Derivatives 21(3)"
  - "Cheng 2019, The VIX premium, RFS 32(1), https://academic.oup.com/rfs/article/32/1/180/5017289"
  - "Zarattini, Mele, Aziz 2025, The Volatility Edge, https://concretumgroup.com/wp-content/uploads/2026/02/The-Volatility-Edge.pdf"
role: alpha
universe: [SVXY]
dataset: "ext/cboe_vix_futures constant-maturity returns (simulated fund to 2018-02-27), ext/vol_etps SVXY from 2018-02-28, ext/cboe_indices VIX and VIX3M"
dev_start: 2007-07-02
dev_end: 2018-12-31
locked_start: 2019-01-02
locked_end: 2026-12-18
replication:
  - name: vstoxx
    dataset: "ext/futures_proxies carver_multiple V2X, price and carry contract"
    start: 2013-01-02
    end: 2024-03-28
    reason: VSTOXX futures were never loaded in this project
benchmark: SPY at the trailing beta of the strategy
factors: [SPY]
headline: grid_average
grid: {ratio: [0.95, 1.00], rv_window: [10, 21], vrp_filter: [on, off]}
costs: {bps: 5, borrow_bps: 50, financing_spread: 0.015}
cash: tbill
sizing: 20% of NAV in SVXY when on, zero when off, never more
falsified_if:
  - alpha against SPY with t below 2 over development, or below zero from 2013 on
  - the loss of 5 and 6 February 2018 exceeds 12% of NAV in the simulation
  - VSTOXX version has a negative mean
---
> Reserve since 22 Dec: one product, the same crash tail as the equity books, no alpha beyond equity beta shown after 2012.
> Corrections from the fact check: the Sharpe of 0.87 belongs to a rule that also shorts half size when the premium is negative and goes **long** volatility in backwardation; its short product is a -1x index, not SVXY; the -0.11 holdout uses another filter.
> Codability gaps: VIX3M before 2009-09-18 must come from the store file `^VIX3M`; the V2X file has no expiry dates, so only the held contract can be used; quote "on" and "off" in the grid.

# vol_carry: short-volatility carry with a hard cap

**Prior: 0.65 that the excess return stays positive, 0.30 that there is alpha beyond SPY beta; net Sharpe 0.35 (-0.1 to 0.65).** Rank 9: adds the same tail as our equity books. Test it because the data are ready and the owner will ask; do not
expect it to be used.

**Mechanism.** Hedgers pay for crash insurance, so VIX futures sit above the later VIX. The seller carries a rare jump.

**Evidence.**
- Filtered rule (premium above zero and VIX below VIX3M), 2008-01 to 2025-05, net 5 bp: Sharpe 0.87, drawdown -15%, against 0.48 and -32% unfiltered [F, Table 3]. Rules written in 2025 with 2008, 2018 and 2020 known, signal at 15:44 (too late for us), simulated products.
  Calendar years of the filtered rule: 2018 -8.1%, 2022 -1.5%, 2024 -1.5%, 2025 to May -1.9% [f, Table 4].
- Timed short VIX futures 2004-2015: 0.87 against 0.57 always short, alpha 11.6% (4.5) when timed [f, Cheng].
- Against: option-selling alpha is indistinguishable from zero for about 15 years [A read by the lead, https://www.chicagofed.org/publications/working-papers/2025/2025-17]; a personal holdout 2022-2026 has the filter at -0.11 against 0.31 unfiltered [D].
  Our own VIX/VIX3M rule on SPY failed its holdout in 2022.
- Tail: XIV lost 84% on 5 February 2018 and was closed [f, https://www.bis.org/publ/qtrpdf/r_qt1803t.htm]. With data through 1 February the curve was in contango: a lag-1 rule was **in** the position.

**Exact rule.**
- r_idx = daily return of the 30-day constant-maturity VIX future (`vx_constant_maturity_returns(1, 2)`). Fund return to 2018-02-27: -0.5 x r_idx + T-bill - 0.0095/252. The real SVXY had -1 then: never use it before 2018-02-28. From then on real SVXY.
- On at fill day F if VIX(F-1)/VIX3M(F-1) < ratio, and, when `vrp_filter` is on, VIX(F-1) > RV(F-1), RV = 100 x sqrt(252) x standard deviation of the last rv_window daily SPY returns. With the filter off rv_window has no effect: the two cells are
  identical; they are kept so that the average weighs filter on and off equally, and count as one trial.
- Weight 20% of NAV at the fill (10% of NAV short in the index). No long-volatility leg. Resize when the weight leaves 15% to 25%.
- Arithmetic of the cap: index +96% in one day costs about 0.5 x 96% x 20% = 9.6% of NAV.

**Tests.** Newey-West alpha against SPY, separately 2008-12, 2013-18, 2019-26; loss table for 2018-02-05/06, 2020-02/03, 2024-08-05, 2025-04; result with the settle-time mismatch before 2020-10-26 (futures 16:15, fund 16:00) noted.
**Replication, exact.** V2X front and next contract, same constant-maturity roll; filter: front price below next price (no VSTOXX term-structure index is on file); -0.5 exposure, 20% weight, 1 tick a side.
**Correlation prior.** SPY 0.35 to 0.7, momentum 0.3 to 0.5, index reversal 0.3 in crashes.
**Not verified.** Whether Alpaca lets this account trade SVXY and with what margin.
