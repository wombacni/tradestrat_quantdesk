---
id: crypto_trend
title: Bitcoin and Ether trend ensemble, long or cash, small sleeve
team: 1C proposal
published_evidence:
  - "Zarattini, Pagani, Barbon 2025, Catching Crypto Trends, SFI Research Paper 25-80, https://concretumgroup.com/wp-content/uploads/2026/02/Catching-Crypto-Trends.pdf"
  - "Liu, Tsyvinski 2021, Risks and returns of cryptocurrency, RFS 34"
role: diversifier
universe: [BTC, ETH]
dataset: ext/crypto (not on disk yet), Bitstamp daily BTC-USD and ETH-USD
dev_start: 2015-01-01
dev_end: 2022-12-31
locked_start: 2023-01-01
locked_end: 2026-12-18
replication:
  - name: btc_before_the_paper
    dataset: ext/crypto, Bitstamp BTC-USD daily
    start: 2012-08-15
    end: 2014-12-31
    reason: before the paper's sample; no crypto data were ever used in this project
  - name: old_coins
    dataset: "ext/crypto, Kraken archive: LTC, XRP, XMR, BCH, ETC, DASH, ZEC, EOS in USD, from listing"
    start: 2014-01-01
    end: 2026-12-18
    reason: never used in this project; the paper reports most of them from 2015 to March 2025, so only the earlier and later months are new to the literature
benchmark: the same coins with the same volatility sizing and no trend signal
factors: []
headline: grid_average
grid: {n: [5, 10, 20, 30, 60, 90, 150, 250, 360]}
costs: {bps: 27.5, borrow_bps: 0, financing_spread: 0.015}
cash: tbill
ppy: 365
sizing: weight min(25% / volatility, 1) per coin, half of the sleeve each; the 5% of the account enter only through mix
falsified_if:
  - Sharpe not above the volatility-sized holding in both replication sets
  - no positive paired difference in development at lag 1 and 27.5 bp a side
mix: {rule: fixed, weight: 0.05}
---
# crypto_trend: Donchian ensemble on Bitcoin and Ether

**Prior: 0.45 that the trend signal beats volatility-sized holding from now on (gain +0.10 Sharpe, -0.2 to +0.35); 0.8 that it cuts the drawdown. Net Sharpe 0.50 (0.1 to 0.9), mostly the coin's own drift.** Rank 10.

**Mechanism.** No cash flows to anchor the price, attention-driven buying, forced sales of levered holders. The payer is the late buyer. Weak argument for persistence now that ETFs and institutions trade it.

**Evidence.**
- BTC 2015-01 to 2025-03, ensemble, 10 bp a trade: Sharpe 1.56, drawdown 19%; ETH 1.51, LTC 0.72, XRP 1.00, BCH 0.48, EOS 0.53, ZEC 0.57 [F, Table 3]; the authors admit selection of coins. Signal and fill at the same close, sample starts at the bottom of a huge rise, no yearly table.
- Rerun 2023-01 to 2026-10 with fees: Sharpe 0.75 (standard error 0.51) against 1.14 for holding; drawdown -17% against -53%, on perpetual futures including funding; the same page gives 2022 as -10% against -64% [D, page read by the lead,
  https://dev.to/oluomotoso/we-re-ran-21-published-crypto-trading-results-slow-trend-cut-drawdown-not-return-3h69].

**Not blind.** That public rerun covers our locked period.

**Exact rule** (daily bars that close at 00:00 UTC, calendar days, `ppy` 365).
- For each n: Up = max of the last n closes including today, Down = min, Mid = (Up + Down)/2. State 1 when close = Up. On entry the stop is Mid of that day. While in: stop(t+1) = max(stop(t), Mid(t)). State 0 when close(t) <= stop(t).
- v = standard deviation of the last 90 daily returns times sqrt(365). w_n = state x min(0.25 / v, 1). (The paper allows 2; Alpaca crypto has no leverage.)
- Nine cells, equal average; coin weight = 0.5 x w_n. Per cell and coin: order when the state changes or |target - drifted weight| > 0.2 x target. A cell needs n closes and 90 returns, until then the coin is 0; ETH starts in 2015-08.
- **Lag 1**: rows are dated by the UTC day that has **ended**: row d uses the close at 24:00 of day d and is filled at the close of day d+1. Many files stamp a bar with its opening time: shift it, or there is one day of look-ahead. In live trading the fill is the New York close of the same day, 16 to 17 hours later than the signal. State it; it is
  a shorter delay than the test.
- Costs per side: 25 bp taker fee (Alpaca tier 1, https://docs.alpaca.markets/docs/crypto-fees [f]) plus 2.5 bp half of an assumed 5 bp spread. ETF version (IBIT, ETHA: 5 bp a side, 0.25% a year [f]) is reported as an implementation variant from their launch, without weekend trading.
- Benchmark: state always 1.

**Rejected.** Cross-section of coins, altcoin rotation (costs, survivorship), leverage.
**Mixing.** T-bill = DTB3/360 per calendar day; compound the sleeve onto NYSE sessions before mixing with SPY.
**Data gap.** No crypto file is on disk. One source per coin and period, written into a data sheet first.
**Implementation.** IBIT and ETHA in the stock account are cheaper at the expected 9 turns a year (worker's arithmetic: about 0.7% against 2.4% a year). Whole shares are fine at 5,000 USD.
**Correlation prior.** SPY 0.2 to 0.4, momentum 0.2 to 0.3, reversal 0.
**Power.** Four years of locked data cannot separate a Sharpe of 0 from one of 1. Decision rests on the old data and on risk, so the 5% cap is part of the rule.

---

## Rulings of the main session (22 Dec 2026, frozen with this file, before any run)

- Text above taken over from team 1C without changes, unless a ruling here says otherwise.
- Developer, reader of the locked period and re-implementer are three different agents. The developer never sees locked or replication results before the freeze.
- Headline is the average over the grid. No cell is picked, now or later. All cells are shown.
- "Not blind" locked periods are a check, not evidence; then the replication set carries the weight.
- This candidate is one of 13 in the programme's Benjamini-Hochberg correction, whatever happens to it.
- Not started before the data sheet for the crypto files is accepted. The lag-1 dating of UTC bars gets its own look-ahead test.
