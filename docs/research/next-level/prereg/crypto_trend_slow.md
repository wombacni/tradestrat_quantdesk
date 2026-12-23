---
id: crypto_trend_slow
title: Bitcoin and Ether trend without the fastest channels
team: "lead (design by a test agent), wave 3 of 23 Dec 2026; second version under amendment A13, parent: crypto_trend"
published_evidence:
  - "Zarattini, Pagani, Barbon 2025, Catching Crypto Trends, SFI Research Paper 25-80"
  - "Liu, Tsyvinski 2021, Risks and returns of cryptocurrency, RFS 34"
role: diversifier
universe: [BTC, ETH]
dataset: "ext/crypto, Bitstamp daily BTC-USD and ETH-USD"
dev_start: 2015-01-01
dev_end: 2022-12-31
locked_start: 2023-01-01
locked_end: 2026-12-18
replication:
  - name: other_kraken_coins
    dataset: "ext/crypto, Kraken daily: USD coins outside the ten of crypto_trend, listed by 2020-12-31, median daily dollar volume in 2021 of 500,000 USD or more"
    start: 2022-01-01
    end: 2026-12-18
    reason: no test of the desk has computed anything on these coins (crypto_trend loaded its ten only); the file was built and its volumes and dates looked at, not its returns
side_reads:
  - name: btc_before_the_paper_again
    dataset: "ext/crypto, Bitstamp BTC-USD daily, read once by the parent"
    start: 2012-08-15
    end: 2014-12-31
    ppy: 365
    lag: 1
  - name: old_coins_again
    dataset: "ext/crypto, Kraken LTC, XRP, XMR, BCH, ETC, DASH, ZEC, EOS, read once by the parent"
    start: 2014-01-01
    end: 2026-12-18
    ppy: 365
    lag: 1
benchmark: the same coins with the same volatility sizing and no trend signal
factors: []
headline: grid_average
grid: {n: [20, 30, 60, 90, 150, 250, 360]}
costs: {bps: 27.5, borrow_bps: 0, financing_spread: 0.015}
cash: tbill
ppy: 365
sizing: "as the parent: weight min(25% / volatility, 1) per coin and cell, half of the sleeve each; the 5% of the account enters only through mix"
max_tier: B
mix: {rule: fixed, weight: 0.05}
falsified_if:
  - "cost: the yearly cost at 27.5 bp a side is not below that of the parent held at the same average exposure, in development and in the locked period"
  - "loss: the largest loss is more than 3 points deeper than that of the parent at the same average exposure, in development or in the locked period"
  - "replication: the excess Sharpe in other_kraken_coins is not above that of volatility-sized holding of the same coins"
  - "exchange-traded form only: weekday fills lower the excess Sharpe by more than 0.10 in both development and locked period"
---
# crypto_trend_slow: the trend rule without its 5 and 10 day channels

**Why.** The parent (`crypto_trend`, Tier C) traded 8.5 times a year in its locked period and its shortest channel
went from 0.27 to -0.37 at double cost.

**Not blind.** Both periods are spent: the parent read them, and the two channels are dropped *because of* that
read. The history cannot show that the new rule earns more: return is shown, not judged; tier capped at B. Readable are
turnover, cost, losses and weekend closure.

**The one change.** Channels n = 20, 30, 60, 90, 150, 250, 360 in place of the parent's nine (5 and 10 dropped).
The hunt note's 50% volatility target and other order rule are further changes (A13), so not adopted. The 50%
target is a labelled row, not a grid cell: averaging two sizes would mix two changes, and it mainly changes exposure.

**Prior.** 0.9 that cost falls; 0.5 that the largest loss stays within 3 points of the parent's at equal exposure;
0.45 that net Sharpe at double cost beats the parent's in a future year. Expected net Sharpe 0.5 (0.0 to 0.9).

**Mechanism.** As the parent (attention-driven buying, forced sales); short channels pay fees on noise.

**Exact rule** (everything else as in `crypto_trend.md` and rulings C4, C10).
- Daily bars closing at 00:00 UTC, every calendar day. Per coin and n: Up and Down are the highest and lowest of
  the last n closes including today, Mid their mean. Enter when close = Up, stop = Mid of that day; while in,
  stop(t+1) = max(stop(t), Mid(t)); leave when close(t) <= stop(t).
- v = standard deviation of the last 90 daily returns times sqrt(365). Target = 0.5 x state x min(0.25 / v, 1).
  A cell needs n closes and 90 returns.
- Per cell and coin, order when the state changes or |target - drifted weight| > 0.2 x target. Lag 1: decided on
  the close of UTC day d, filled at the close of d+1. No order for a coin without a trade that day.
- Equal average of the seven cells. Cost 27.5 bp a side (Alpaca tier 1 taker 25 bp, half spread 2.5 bp), also at
  double cost. Idle money earns the T-bill rate.

**Comparisons**, registered rows, development and locked period.
1. The parent (nine channels), its saved path reproduced first.
2. The parent at the same average exposure: every coin share times k = mean held exposure of this rule over that
   of the parent, in the same period (a comparator, not a rule).
3. Volatility-sized holding (state always 1), as it is and at the same average exposure.
4. SPY, on NYSE sessions: correlation, alpha, and the gain of 5% of the sleeve beside it.

**Labelled rows.** (a) Volatility target 50%, against this rule and the parent scaled to its exposure; largest
loss and financing days shown. (b) Weekday fills, for this rule and the parent: the owner would hold Xetra
exchange-traded products. A decision is taken only when day d+1 is a Xetra session (`store.xetra_holidays`), and
fills at that day's close; channel states keep running daily; a cell orders if its state differs from the one at
its last decision day, or by the band. Friday and Saturday closes so lead to no order.

**Readings.** Turnover, yearly cost and break-even cost per side; largest loss, worst 30 days, time under water;
weekday minus seven-day differences. Excess Sharpe at single and double cost with paired block-bootstrap intervals,
year table and each cell: shown, not judged.

**Replication set** (one read). The Kraken coins defined above (29 by coverage), equal share 1/N each, fixed; same
rule, costs and lag; history from listing is warm-up; a pair that ends books 0% and stays in cash. Holding of the
same coins beside it. The choice uses 2021 volume only and evaluation starts in 2022; dead pairs stay in. The parent's
two sets are repeated as side reads, description only.

## Data granularity

- **Decided on** daily closes (00:00 UTC). **Filled at** a daily close.
- **In the store:** daily and hourly bars, Bitstamp BTC from 2011 and ETH from August 2017 (ETH joins only then),
  Kraken for the other coins. Day stamps are checked against hourly bars as in the parent.
- **Coarser than a person's trading:** a live Alpaca fill at the New York close comes 20 to 21 hours after the
  signal; the test waits 24. An exchange-traded product fills in the Xetra closing auction (17:30 Frankfurt), 6.5
  to 8.5 hours before the modelled price; it is assumed to trade at the coin's 00:00 UTC price, with no product fee,
  premium or Xetra spread. Omitting fee and spread flatters the product; the timing bias has unknown direction.
- Kraken daily closes on thin coins are trades, not quotes: 27.5 bp understates their cost, for rule and holding
  alike.

**Warnings.** Missing final quarters of delisted Kraken pairs would flatter both books; development starts near a
huge rise.

**Power.** Because the channels were chosen after the locked read, no Sharpe difference here is evidence. Turnover
and cost are decidable; the largest loss rests on few episodes.

**Trials.** At most 140 registry rows over all reads; the deflated Sharpe counts the parent's rows too (A13).

**If it disappoints.** One change, own file, this one as parent: orders only on state changes and on the first day
of a month.
