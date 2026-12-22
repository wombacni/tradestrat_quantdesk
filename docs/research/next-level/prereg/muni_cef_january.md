---
id: muni_cef_january
title: January rebound of municipal closed-end funds, hedged with MUB
team: 1C proposal
published_evidence:
  - "Starks, Yong, Zheng 2006, Tax-Loss Selling and the January Effect: Evidence from Municipal Bond Closed-End Funds, Journal of Finance 61(6)"
  - "Carrion, Zhang 2024, Tax-loss selling and the January effect revisited, Journal of Financial Research 47(4); working paper 2021 https://bondcasebriefs.com/wp-content/uploads/2021/08/SSRN-id3907044.pdf"
role: diversifier
universe: [AFB, BMN, BTT, DMB, DSM, DTF, EIM, EOT, ETX, EVN, FMN, IIM, IQI, LEO, MFM, MHD, MHF, MMD, MMU, MQY, MUA, MYI, NAD, NBH, NDMO, NEA, NIM, NMCO, NMI, NMZ, NUV, NUW, NVG, NXP, NZF, OIA, PML, PMM, PMO, RFM, RFMZ, RMI, RMM, RMMZ, SBI, VGM, VKI, VKQ, VMO]
dataset: data/store/daily
dev_start: 2007-12-03
dev_end: 2019-06-28
locked_start: 2019-07-01
locked_end: 2026-12-11
replication:
  - name: single_state_funds
    dataset: "data/store/daily: BHV, CEV, MIY, MPA, MUC, MUJ, MYN, NAC, NAN, NAZ, NCA, NKX, NMS, NMT, NNY, NPV, NRK, PCQ, PNI, VCV, VPV, VTN"
    start: 2007-12-03
    end: 2026-12-11
    reason: no closed-end fund was ever used in a rule of this project; other funds than the primary set, but the same Januaries
  - name: national_funds_before_mub
    dataset: "data/store/daily, primary list, unhedged against the T-bill"
    start: 2000-12-01
    end: 2007-06-29
    reason: never used in this project; before the hedge fund MUB existed
benchmark: MUB
factors: []
headline: grid_average
grid: {selection: [all, ytd_losers], entry: [last_session, fifth_last], hedge: [0.0, 1.0]}
costs: {bps: 15, borrow_bps: 50, financing_spread: 0.015}
cash: tbill
sizing: 1.0 of the sleeve long, equal weight at entry; short MUB at the hedge ratio; the sleeve is at most 30% of the account
falsified_if:
  - mean January return of the hedged cells, net, not above zero with t of 2 over the development Januaries
  - locked Januaries (2020 to 2026) with a mean at or below zero or below half the development mean
  - state funds with t below 1.5
mix: {rule: fixed, weight: 0.3}
---
# muni_cef_january

**Prior: 0.65 that the effect is real and still there, hedged and net; Sharpe of the year-round sleeve 0.40 (0.1 to 0.7). Worth only about 0.3% of the account a year.** Rank 5. **Time-critical: `fifth_last` enters at the close of 24 December 2026 (early close, 13:00 ET), `last_session` at the close of 31 December.
What is not tested by then waits a year.** If only 31 December can be met, trade the `last_session` cells alone; decide that now, for the reason of time, not after seeing the cells. The prices are already in the store.

**Mechanism.** These funds are held mostly by taxable private investors. They sell losers before the year ends, the funds trade too low, and the pressure goes away in January. The seller has a tax reason. The market is too small for large money, which is why it can persist.

**Evidence.**
- Average return of all funds, extra return in January: 2.36% (1990-2000), 3.05% (2001-2019), 3.40% (2007-2019). After controlling for the municipal bond index 2.07%, 2.04%, 2.12%, all with p below 0.01. Municipal ETFs, controlled: 0.10%, not significant
  [F, Table 2 of the 2021 version]. 2001-2019 is out of sample for the 2006 paper.
- Against: December returns are not low (coefficients near zero, not significant), and the link from year-end turnover to the January return is no longer significant in 2007-2019 [F, Tables 2 and 3]. So the tax story is weaker than the number. No trading costs in either
  paper; the final 2024 version was not read; whether dead funds are in their sample is not clear. No published figure after January 2019 was found.
- One bet a year: 12 development and 7 locked Januaries. The funds are leveraged bond funds, so without the hedge a rate shock decides.

**Exact rule.** For each year Y: S = `tau(December Y-1)` (`last_session`) or `tau-4` of that month (`fifth_last`). F_in = S, F_out = `tau(January Y)`. Eligible at F_in - 1: listed fund of the list with at least 250 returns, raw close of at least 5 USD, median of `close_raw` x `volume` over the 60 sessions through F_in - 1 of at least
500,000 USD. `ytd_losers`: the floor(n/2) eligible funds with the lowest `close_raw`(F_in - 1) / `close_raw`(last session of Y-2) - 1 (these files have no splits), funds without that base price left out, ties by ticker; `all`: every eligible fund. Equal weights 1/n, no rebalancing. Short MUB = hedge x 1.0. Outside the window: T-bills.
List rule, applied before any return was seen: names in `meta/universe.csv` with a word that begins with "muni", or with tax-free or tax-exempt, without the taxable funds (BBN, GBAB, NBB) and without funds of a single state (they are the replication set).

**Statistic.** The unit is the January. The t of 2 refers to the mean January return of the four hedged cells. MUB from `data/store/daily`. Report the 12 and 7 window returns, their mean and t, next to the daily Sharpe of the protocol. MUB costs 5 bp a side; the front matter charges 15 on everything, which is stricter.
**Power.** With 12 Januaries and a true yearly Sharpe of 0.4 a t of 2 is reached about 3 times in 10; at the published size (2.0% hedged) the spread across years must be below about 2.5% for 80% power.
**Bias.** The list holds funds alive in 2026. Many funds were merged into others at net asset value, which would have helped a holder, so the direction is unclear; say so.
**Correlation prior.** SPY 0.1, all current books 0.
**Implementation.** About 40 positions of 700 USD at a 30% sleeve, whole shares at 5 to 15 USD a share are fine. Not verified: MUB shortable at Alpaca, market-on-close fills in these funds (closing auctions are thin; a limit near 15:50 may be better).

---

## Rulings of the main session (22 Dec 2026, frozen with this file, before any run)

- Text above taken over from team 1C without changes, unless a ruling here says otherwise.
- Developer, reader of the locked period and re-implementer are three different agents. The developer never sees locked or replication results before the freeze.
- Headline is the average over the grid. No cell is picked, now or later. All cells are shown.
- "Not blind" locked periods are a check, not evidence; then the replication set carries the weight.
- This candidate is one of 13 in the programme's Benjamini-Hochberg correction, whatever happens to it.
- Live trading, if it passes, uses the `last_session` cells only (entry at the close of 31 December 2026). An entry on 24 December
  cannot be prepared responsibly. Decided before any cell was seen. The headline and the tier use the full grid; in addition the
  `last_session` half must have a positive net mean in development and in the locked Januaries.
- The next entry date changes nothing in the bar. If the tests are not finished and reviewed in time, the trade waits a year.
- The tier uses the January windows as the unit where a daily statistic would be misleading (criterion 7: no single January supplies more
  than half of the total). Both are reported.
