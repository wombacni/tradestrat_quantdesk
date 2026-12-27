---
id: crypto_map
title: "Crypto, part one: a wide map of momentum, drawdown control, the balance of buyers and sellers, small-coin effects and pairs, from 15 minutes to four weeks"
team: "lead (rulings by the lead, design by a design agent), on the owner's orders of 25 Dec 2026; line: crypto"
published_evidence:
  - "No paper was opened for this plan. Entries come from notes of the desk, which say how each source was read, or from memory, and are marked so"
  - "Han, Kang, Ryu (abstract, desk note crypto.md): FOR T1, AGAINST T2. Time-series momentum in coins holds up; cross-sectional momentum is almost absent once portfolios are marked to market daily"
  - "Borri, Liu, Tsyvinski, Wu 2026 (desk note crypto.md): FOR T2 at two weeks, AGAINST longer look-backs. Their own factors still explain returns to Sep 2025; 12- and 24-week spreads are not significant after 2020"
  - "Wang, Pang 2026 on CTREND (abstract, note 12): AGAINST. A published coin trend factor fell from a Sharpe ratio of 2.08 to 0.01 once its errors were fixed"
  - "Anastasopoulos and others 2025 (text, note 12): FOR family B. Daily signed order flow predicted coin returns in 2020 to 2022"
  - "Kim, Hansen 2026 (text, note 12): FOR and AGAINST family B. Imbalance at quarter-hour openings predicts 4 to 12 hours; no result after costs"
  - "Barardehi and others 2022; Llorente and others 2002; Osler 2002 (note 12; stocks and currencies): imbalances are partly undone over a week; moves from risk-sharing trades reverse, from informed trades go on; stop-loss clusters speed trends up for hours, not days"
  - "Schmeling, Schrimpf, Todorov 2023, BIS WP 1087 (desk note crypto.md): FOR the crowding warnings. High carry predicts crashes and forced closing"
  - "Cakici and others 2024 (abstract, note 12): gains of learned coin models sit in small coins, and complexity adds little"
  - "Own results: crypto_trend and crypto_trend_slow (trend cuts the drawdown, not shown to raise the return); pairs_range (stock pairs lost before costs, no range test passed), pairs_vecm (unrelated made-up prices pass a statistical pair test as often as real ones)"
role: alpha
universe: "USDT-quoted spot pairs and USD-margined perpetuals of the Binance public archive, dead ones included, without stablecoins, wrapped coins, leveraged tokens, metals and shares; median daily dollar volume of 30 ended days at least 5 million USD, applied point in time"
dataset: "ext/crypto_archive [crypto_archive@4284c263]; USDT in USD from ext/crypto (Kraken daily)"
dev_start: 2018-01-01
dev_end: 2024-12-31
locked_start: 2025-01-01
locked_end: 2026-12-24
replication: []
benchmark: "the other coins of the same size class at the same moment (e1); the same net of the coin's beta to the equal-weight market (eb); the same fifth of own past return (e2); for trend and drawdown rules the same coins with the same sizing held without the rule, at the same average exposure"
factors: []
headline: grid_average
grid: {}
costs: {bps: 10, borrow_bps: 0, financing_spread: 0.025}
cash: zero
sizing: "none in the tests of single cells; books of what passes hold the picks at equal weight in overlapping slices, long only, no leverage"
ppy: 365
max_tier: C
falsified_if:
  - "momentum in coins: not shown if no cell of families T1 to T4 passes"
  - "a rule makes about as much as holding with clearly less loss: not shown if no overlay of family R passes and none reaches the owner's measure in 80% of the bootstrap draws"
  - "crowding warns of falls: not shown if none of the three tests of family D passes"
  - "the balance of buyers and sellers says something about later prices: not shown if no cell of family B passes. If cells pass, the owner's reading (more buying is followed by gains) stands or falls with the sign, cell by cell"
  - "prices run on, or turn, after breaking a level: not shown if no cell of B5 passes. The five geometry cells are described only and decide nothing"
  - "small coins behave in a way of their own: not shown if no cell of family K passes"
  - "coins that belong together come back together, above all in quiet markets: not shown if no cell of family P passes; the quiet-market claim stands or falls with P3"
  - "short holding times pay: not shown if no cell of the short level passes, since these are tested after costs"
  - "re-choosing the settings every month helps: not shown if re-chosen minus fixed, for the long cells of T2, has no interval above zero"
---
# crypto_map: what goes with later returns in coins, from minutes to weeks

**Status.** Written on 25 December 2026, with the lead's rulings up to the freeze (last section); hash and time of the freeze stand in `frozen.csv`. No outcome was computed for it. Counts
come from the archive's file list. Exploratory line, no tier.
Overview for the owner: `docs/research/lines/crypto/PROGRAMME.md`. Sister plans: `crypto_models`, `crypto_engine`. **Sections 1 to 4 are the shared
base of all three plans.**

**Question.** Which simple, exactly written signals go with later returns of coins, at which holding time, in which size of coin, and is anything left
after costs? Every signal of the owner's list has a cell here. All cells are fixed before the run.

**Closest entries.** `crypto_trend` (Bitcoin and Ether, 1.57 in development, 0.54 in 2023 to 2026), `crypto_trend_slow`, `idea_t23` (long winners
among coins: set aside for costs and missing dead coins; the second reason is gone), `x_rs_short_map` (US small caps: none of 135 cells),
`chart_patterns`, `short_term_mix`, `pairs_range` and `pairs_vecm` (family P). **New:** dead coins, true signed volume, open interest and funding,
holding times from 15 minutes.

**Prior.** At least one price cell passes: 0.50. One passes, survives 10 bp a side and adds something beyond holding, trend and reversal: 0.10. It is
a cell of family T: 0.04, B: 0.04, K: 0.05, P: 0.02. A drawdown overlay passes in family R: 0.40; it also reaches the owner's measure: 0.20. A short
cell passes after costs: 0.10. Crowding warnings: 0.10. Owner's reading of the balance right where a cell passes: 0.35.

**What is not blind.** `crypto_trend` and `crypto_trend_slow` read daily prices of Bitcoin and Ether to 18 December 2026, of eight old coins (LTC,
XRP, XMR, BCH, ETC, DASH, ZEC, EOS) to the same day, and of 29 smaller coins from 2022. Trend on Bitcoin and Ether lost against T-bills in 2025 and
2026, and holding lost 26% in 2026. Studies the desk read cover coins to 2025 or 2026. So:
- every reading of a trend rule is given for all coins, without Bitcoin and Ether, and without all 39 coins already read. **The verdict uses "without
  Bitcoin and Ether".**
- For a trend or drawdown rule, 2025 and 2026 are a check and not proof. Only readings *between* coins, and signed volume, are unseen there. The
  forced selling of 10 October 2025 is known too.

## 1. Data, universe, size classes

*Development:* to 31 December 2024, every outcome window ends by then. *Locked and unopened:* 1 January 2025 to 24 December 2026. The archive comes in
files named by month or day. **The loader refuses any file dated 2025 or later before it opens it,** and the development tables are cut from the raw
files dated 2024 or earlier alone. The downloader's `prepare` step is skipped: it writes the whole life of a coin into one file, locked years
included. The version code of the plan is a hash over the development tables, the list of coins and the list of drawn coins they were cut with.

*Identity.* A coin is a symbol with its `asset` and `segment`, worked out from the raw files up to 2024: a hole above five days, or a reused ticker such as LUNA after May 2022, starts a
new coin. No return is computed across a rename the config marks as unverified: the old coin ends, the new one begins.

*Not a coin.* Left out of the universe, the market series and every test: perpetuals on an index or a basket (BTCDOM, DEFI, FOOTBALL, BLUEBIRD,
DOTECO), stable coins and state money, and wrapped or staked forms of a coin that trades here itself (BETH). The list stands in
`crypto_base.yaml` with its rule; it was drawn once from all 1,768 series of the archive's listing, and what each product is comes from memory.
Leveraged tokens (50, UP, DOWN, BULL, BEAR), stable coins and shares were already dropped by the downloader's config.

*Eligible.* Decided once a day at 00:00 UTC from bars that have ended, for spot and perpetuals separately, in force until the next 00:00:
1. a daily bar on each of the last 30 days, and a trade in the last hour;
2. median daily dollar volume of these 30 days at least **USD 5 million**;
3. at most 2% of the 720 hours without a trade, and a median of at least 5,000 trades a day;
4. not flagged for suspicious volume (below).

A coin that later falls below the floor, or dies, stays in every trade that began while it was eligible, to the end. Being dead today never removes a
coin.

*Suspicious volume.* Flagged and left out, with the results including them shown beside:
- *volume without movement:* rank correlation of hourly dollar volume with the size of the hourly return over the 720 hours below 0.10;
- *odd trade size,* in the small class alone, where made volume is the worry: median daily dollars per trade more than 5 times, or less than a fifth
  of, the median of the class. Large and middle coins are never removed by it.

The thresholds are judgement. Before the freeze only the *number* of flagged coins is looked at; a filter that flags more than a tenth of the
coin-days is reported to the lead, not adjusted. Bitcoin's volume from 8 July 2022 to 22 March 2023 is inflated by a zero-fee offer (from memory, to
be checked): Bitcoin is left out of volume and signed-volume cells in those months.

*Size class.* Coins ranked every day by the median daily dollar volume, spot plus perpetual, of up to 90 days (at least 30): **large** 1 to 20,
**middle** 21 to 60, **small** 61 and beyond, all above the floor. This is trading, not market value: no free, complete history of market values
exists. A small coin in a frenzy can rank high; the long window dampens that.

*Listed, from the file list* (USDT pairs trading at mid-year, before the floor):

| | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 |
|---|---|---|---|---|---|---|---|
| spot | 17 | 43 | 111 | 228 | 320 | 339 | 378 |
| perpetuals | 0 | 0 | 30 | 117 | 146 | 197 | 283 |

94 spot and 27 perpetual series ended before 2025. **How many clear the floor is not known yet.** The plan assumes about 100 a day from 2021 (a
guess). `--stage coverage` counts them by class, year and market before the freeze, without any return. Fewer than 10 small coins on average in a
year: that year is "not measurable" for the small class.

*Tables beyond bars.* Funding: perpetuals from 2020. Open interest and long/short ratios, 5 minutes: from September 2020. Signed trades by size: spot,
up to 100 coins a year from 2021, **drawn only among coins that clear the USD 5 million floor at some time** (large: the 30 most traded in dollars,
above the floor by then; small: a seeded random 70 of the others above the floor on some day of the year), **for 2021 to 2024 only:** drawing 2025 and 2026
would read volumes of the locked years. Depth within 1% of the price: perpetuals of the same coins from 2023. A value is used 5 minutes after
its own stamp at the earliest. Funding enters a signal only after it was paid.

*No look-ahead through that draw.* The 30 are ranked on October to December of the year before, never on the year itself, or the sample would lean
towards coins whose trading was about to grow. The 70 use the year itself for one thing only, that the coin was above the floor in it. A drawn coin is read only on days on which it is eligible, and the cells on these tables (B6, B7)
compare drawn coins with drawn coins only.

*Ends.* When a series ends, the holder gets the last traded close, less three times the usual cost (`last_close`, headline). Harsh variant beside, for
every passing cell: half of that (`half_lost`). A crash before the end, such as LUNA in May 2022, is in the prices. A swap named in the config pays
the last close.

*USDT is not the dollar.* Comparisons between coins are not touched. Returns of whole books are converted at Kraken's daily USDT close. Days on which
it was more than 1% off par are listed, and the books are shown without them.

*Outages.* Two or more 5-minute bars in a row missing for Bitcoin on a market is an outage. No signal is taken from a window whose last hour touches
one. An order that finds no trade waits for the next bar with one, at most one hour (short level) or one day (others), else it is void. An exit waits
as long as it must. Results without the two hours after an outage stand beside.

## 2. Time

The archive stamps a bar with its opening time. The tables carry `bar_end`, the time it **ended**; a signal at t uses only bars with `bar_end` at or
before t. A test shifts the stamps by one bar and must find the look-ahead; another changes every value after t (bars, funding, open interest,
eligibility, classes) and no signal up to t may move.

*Fill, one rule for all levels:* **one full bar of the level's own grid passes between signal and fill.** A price in the bar straight after the signal
is shown as an upper bound, labelled, and decides nothing.

| Level | Bars | Decisions | Headline fill | Holding times H | Unit of independence, blocks |
|---|---|---|---|---|---|
| **short** | 5 minutes | every 15 minutes; events on every bar | open of the bar that starts 5 minutes after the signal bar ended | 15 minutes, 1 hour, 4 hours | day, blocks of 7 |
| **middle** | 1 hour | every 4 hours from 00:00 UTC; events every hour | open of the bar that starts 1 hour after | 12 hours, 24 hours, 3 days | week, blocks of 4 |
| **long** | 1 day | every day at 00:00 UTC | close of the next daily bar, a day later | 7, 14, 28 days | month, blocks of 3 |

*Sample and power.* The main figure is the smallest gain of the best fifth of the coins over its class, before costs, that is found with 80%
probability.

| Level | Development sample | Roughly independent periods | Seen by one test alone | Needed inside the family of 154 |
|---|---|---|---|---|
| short | perpetuals 2021 to 2024, 1,461 days | 1,461 days, 209 weeks | 0.7 bp in 1 hour, 3 bp in 4 hours | 1.2 and 5 bp. **Costs of 14 bp and more decide here, not the sample** |
| middle | spot from the first month with 20 eligible coins (about 2020), perpetuals from 2021 | 1,827 days: 609 windows of 3 days, 261 weeks | 0.10 points in 24 hours, 0.3 in 3 days | 0.17 and 0.5 points |
| long | as middle; trend books from 2018 | 65 windows of 4 weeks, 84 months for trend, **about two full cycles** | 0.7 points in a week, 2.9 in four weeks | 1.2 and 4.8 points: only very large effects |

*Assumptions (arithmetic, not measured):* the best fifth varies by 1.8% a day against its class (own volatility 5% a day, 22 coins, correlation 0.08
left between them); short figures widened by half for clustering. For the trend and drawdown books seven years detect a Sharpe difference of about
0.85, alone. The desk's own trend rule showed 0.57 in development. **So the return half of "as much as holding" cannot be settled by these data; the
loss half can.** Depth has two years, signed trades by size four. The noise check measures power on made-up panels and writes it into the result
before the run.

## 3. Costs, spreads, orders, funding

*Fees a side:* **5 bp** (perpetual, large venue, immediate order), **10 bp** (spot, large venue), **25 bp** (retail spot). Scenarios, not offers. 10
bp is the headline and the condition of every pass; 5 bp is what the short level is tested at.

*Half-spread, from the bars.* The archive holds no best bid and ask, and its depth bands begin at 1% from the price, far too wide for a spread. But each
bar says what buyers and sellers who crossed the spread paid on average: buyers taker_buy_quote / taker_buy_base; sellers (quote_volume -
taker_buy_quote) / (volume - taker_buy_base). Half the gap over the close, median over the day's 5-minute bars, is the half-spread. Floor: half of the
smallest price step of the day, and 0.5 bp. The charge at a fill is the larger of the median of the last 30 days and the value of the last 12 ended
bars, so stress is priced as stress. New listings that clear the floor in their first week only (K3) get 5-minute bars and a
half-spread as well.
- *Weakness:* inside a bar buyers cluster while the price rises, which bends the gap. On made-up bars with known spreads of 2 to 50 bp the estimate
  must lie within a factor of 1.5; if not, the larger of it and the high-low estimate of Abdi and Ranaldo (from memory) is used for all coins.
- *Checks beside:* the high-low estimates of Corwin and Schultz and of Abdi and Ranaldo, which take volatility for spread. The check of the order size
  against the depth within 0.2% is dropped: the archive has no such band (last section, S2).

*Order size.* Market impact is ignored only for orders up to **0.01% of the coin's median daily volume, at most USD 10,000**: USD 500 at the floor.
Beside: every passing book with orders of USD 5,000 and the square-root rule (daily volatility times the root of the order's share of the daily
volume, factor 1, from memory). At the floor that adds about 20 bp a side.

*Two order forms, both computed for every passing cell:*
1. **Immediate (headline):** open of the fill bar, plus fee and half-spread, on entry and exit.
2. **Waiting (limit):** a buy order at the close of the bar before the fill bar, valid for 3 bars (short), 4 hours (middle) or 1 day (long). Filled
   only by trading *below* the limit, by the larger of one price step and 1 bp, and not in the first 5-minute bar. In each such bar at most 10% of
   what sellers sold in it, until the order is full. The rest expires and earns zero; the average is over all orders *placed*, so missed winners
   count. Fees: 2, 10, 15 bp instead of 5, 10, 25. No spread on entry; exits are always immediate. A new listing without 30 days of volume
   gets the order of a coin at the floor, USD 500.

*Funding* is charged at every funding time inside the holding period, at the archive's rate, on both sides of every comparison. *Shorts* exist on
perpetuals only, are shown beside, and **never count for a pass**. *Idle cash* earns nothing (USDT); T-bills are deducted in Sharpe ratios.

## 4. Readings and statistics

With f the return from fill to fill + H:
- **e1** = f minus the mean f of the other eligible coins of the same size class at the same moment;
- **eb** = f minus beta times the equal-weight return of all eligible coins. Beta: slope of 4-hour returns on that market over 60 days (at least 120
  values), cut to 0 to 3, then a quarter of the way to 1;
- **e2** = eb minus the mean eb of the same fifth of own past return over the signal's own window: what is left beyond plain momentum or reversal. The
  window is n where a cell has one; 24 hours for the positioning of B4 (72 for its funding) and for B5; one bar for the depth picture of B6; the
  three days stated there for P;
- **e_vol** = f minus the mean f of the other eligible coins of the same volatility class (fifths of the standard deviation of 30 daily returns). It
  decides one thing: a passing cell keeps its sign in it (section 6).

*One instrument.* The market of the traded return defines a cell, and a coin's signal is read there: no cell reads the trades of the spot pair and holds
the perpetual. **The exception is a state,** which may come from the other market if it is known at the time. These cells trade spot and take a state
or a date from perpetuals: the three of D (funding, open interest), the overlays O4, O5 and with them O6 on both bases (6 risk tests), and the two of
K3 on the first perpetual of a coin (its date). The size class counts the volume of both markets for every cell.

Beside, for every price cell and without a verdict: the same contrast in f as it is and in f net of beta times Bitcoin (events: the events alone,
without matched moves; T1: the rule's own daily return; short level: before costs). *Groups* are fifths of the eligible coins of the moment (at least 20 eligible, 5 a
group; inside the small class alone 15 and 3); "top minus bottom" is the test, and the group expected to do better is the long-only form.

*Estimate.* Readings are averaged within a unit (day, week, month). A unit counts with its number of events, at most ten, so that neither one crash
with a hundred events nor one lonely event decides (the second happened this week). The plain mean over units stands beside.

*p-value:* the larger of (a) a placebo: every signal keeps its moment and is dealt to a random eligible coin of the same class (on the short level a
whole coin-day changes hands), and (b) a bootstrap over blocks of units, 10,000 draws. The larger over the two readings named for the family counts,
and both must point the same way. Two-sided unless said: twice the smaller side. Fewer than 100 events, or 60 days, 30 weeks or 24 months with events
(in each arm of a difference): p = 1, still counted.

*The placebo is computed, then drawn.* The mean and the variance over **all** deals have a closed form; with a normal tail they give the working
p-value. That tail errs both ways: where returns are skewed it is up to twelve times too small for gains after events and far too large for falls. So
**before the set is formed** every cell whose computed p lies below 0.2 in a direction is run again with **20,000 deals really drawn**, and the drawn
p stands in place of the computed one, in both directions. The set is then formed once. Left out are directions whose bootstrap alone, doubled,
exceeds 0.10: whatever the deals say, they cannot enter the set nor change it. The smallest two-sided p is 0.0001; a lone cell needs 0.00065.

| Families | What the placebo does |
|---|---|
| T2, T3, T4, B1 to B7, K1b, K2, K5, illiquid and lottery coins of K6, P1, P3 | the picks are dealt again among the coins of the class at the same moment |
| K3 | a random eligible middle or small coin at the same moment |
| P2 | every coin gets a random partner of its size class each month |
| K6, small minus large | small and large coins are dealt again among both |
| D, K1 | these choose moments: the states are moved in time against the returns. D by whole hours: about 60,000 places from 2018 to 2024, of which 20,000 are drawn (by days there were 2,500, too few for a lone cell to pass) |
| K4 | the clock labels are dealt again inside the day (inside the week for the weekend) |
| T1, R | none: the block bootstrap stands alone |

*Short level: tested after costs.* With so many bars nearly every trace of trading mechanics is significant, earns nothing, and would loosen the
control for all other cells. So its p-value is that of the held group's reading **after a round trip at 5 bp and the half-spread**. The figure before
costs is shown.

*Family control.* Benjamini-Hochberg at 10%, separately over two families: the **154 price tests** and the **12 risk tests**. The second can be true for
mechanical reasons and must not loosen the first. The five geometry cells have no verdict.

*Heavy tails.* Beside every mean: median, mean without the best and worst 1% of events (picks and comparison coins alike), share of the gain from the
best 1%. Above one half the result is labelled "rests on few events". The share of the best month stands beside.

## 5. The cells

Notation: S, M, L are the levels. sigma: standard deviation of 30 daily returns, a year. *Usual hour:* 1.4826 times the median absolute hourly return
of 30 days. *Imbalance* I(n): (bought minus sold by takers) over all dollar volume in the last n. Market: perpetuals on S and wherever positioning is
used, spot on M and L (P too); the other market beside, without being called a confirmation, since it is the same coin.

### T, momentum and trend (40)

| Cells | Definition | Readings | Count |
|---|---|---|---|
| **T1** each coin's own trend | long while the close is above the close n days ago, n = 7, 14, 28, 56, 112; weight 1/N times min(1, 60%/sigma); all eligible coins with n days of history on the day, without Bitcoin and Ether. Return minus that of holding the same coins at the same average exposure; one-sided | book difference | L 5 |
| **T2** strength between coins | top minus bottom fifth by past return. M: n = 24 h, 72 h with H = 12 h, 24 h, 3 d. L: n = 7, 14, 28, 56 days with H = 7, 14, 28 | e1, eb | M 6, L 12 |
| **T3** strength against Bitcoin | the same by return minus beta times Bitcoin's, n = 7, 28 days, H = 7, 14, 28; and the filter: the same spread (H = 7) while Bitcoin is above its 50-day mean minus while below, n = 7, 28 | e1, eb | L 6 + 2 |
| **T4** short momentum | n = 15 min, 1 h, 4 h with H = 15 min, 1 h, 4 h | e1, eb | S 9 |

### D, crowding as a warning (3), and R, drawdown control (12, own family)

*Bases:* P1 the 20 large coins, P2 all eligible coins, each 1/N, reset on Mondays. An overlay sets the exposure daily between 0 and 1.

| Overlay | Exposure |
|---|---|
| O1 volatility sizing | min(1, 60% / volatility of the base over 30 days) |
| O2 trend | mean of "Bitcoin above its 50-day mean" and "above its 200-day mean" |
| O3 breadth | 1 if at least half of the eligible coins are above their own 50-day mean, else 0 |
| O4 funding | one half while the 3-day funding (volume-weighted over perpetuals) is above the 80th percentile of its last 365 days (at least 180), else 1 |
| O5 open interest | one half while the 7-day growth of open interest, in coins, is above that percentile and the market rose, else 1 |
| O6 together | mean of the five |

- **D (price family, L 3):** the 7-day return of P1 after crowded days minus other days, where crowded means the state of O4, of O5, or both at once.
  Two-sided.
- **R (12 = 6 overlays x 2 bases, weekly returns, blocks of 3 months, one-sided):** the mean of the worst 5% of weekly returns is less bad than that
  of *the same base held at the same average exposure*. O1 is the yardstick and stands at p = 1 (section 6). For O2 to O6 the p-value is the larger of this and the same comparison with O1 at equal
  exposure: calm periods follow calm periods, so any rule that leaves in wild times looks good against plain holding.
- **The owner's measure,** for T1, every overlay and every passing book: the share of bootstrap draws in which the return after costs is at least that
  of full holding **and** the largest loss at most two thirds of it. Shown always, tested never.

### B, the balance of buyers and sellers (65)

Two readings are open in every cell. *Follow* (the owner's): buying pressure is followed by gains. *Pressure* (this week's literature): forced trading
is followed by the way back.

| Cells | Definition | Readings | Count |
|---|---|---|---|
| **B1** imbalance | top minus bottom fifth by I(n). S: n = 1 h, 4 h with H = 15 min, 1 h, 4 h. M: n = 4 h, 24 h with H = 12 h, 24 h, 3 d. L: n = 7, 28 days with H = 7, 14, 28 | eb, e2 | S 6, M 6, L 6 |
| **B2** divergence | past return in the bottom third: I(n) in the top third minus I(n) in the bottom third; and the same for past return in the top third. M: n = 24 h with H = 24 h, 3 d. L: n = 7 days with H = 7, 14 | eb, e2 | M 4, L 4 |
| **B3** climax | *selling:* in 60 minutes a return of at most minus 4 usual hours, dollar volume of at least 5 times the median hour of 30 days, at least 55% sold by takers; *buying:* the mirror. Once per coin in 24 h. H = 1 h, 4 h (S), 24 h, 3 d (M) | eb; against moves of the same size (within half a usual hour) in the same month and class with neither the volume nor the one-sided trades | S 4, M 4 |
| **B3L** forced closing | selling climax with open interest down by at least 5% in the hour minus one with less than 1%; H = 4 h, 24 h | eb | S 1, M 1 |
| **B4** positioning | over 24 h, return and change of open interest each in the outer thirds: up and up (new longs), up and down (shorts closing), down and up (new shorts), down and down (longs closing), each minus the other coins; H = 24 h, 3 d | eb, e2 | M 8 |
| | top minus bottom fifth of: all-account long/short ratio; top traders' ratio over all accounts'; funding of 3 days; H = 24 h, 3 d, 7 d | eb, e2 | M 6, L 3 |
| **B5** broken levels | first hourly close beyond a volume node, by one bucket, after at least 12 of 24 hours on the other side: upward and downward; H = 4 h (S), 24 h, 3 d (M) | eb, e2 | S 2, M 4 |
| **B6** resting orders | top minus bottom fifth of (bids minus asks) over both, within 1% of the price; H = 1 h, 4 h, 24 h; 2023 and 2024 only | eb, e2 | S 2, M 1 |
| **B7** large against small orders | imbalance of orders from 100,000 USDT (large class) or 10,000 (others) minus that of the rest, top minus bottom fifth; n = 24 h with H = 24 h, 3 d on spot, the 100 coins of each year. The short form (n = 4 h, H = 4 h) reads and holds the perpetual: counted at p = 1, shown beside, never a pass | eb, e2 | S 1, M 2 |

*Volume node.* Hourly dollar volume of the last 20 days, spread evenly between each bar's low and high, in buckets of a quarter of the median daily
range (log), smoothed over three buckets. A node is a local peak of at least 1.5 times the median bucket. For the short cells: 48 hours of 5-minute
bars, buckets of a quarter of the median 4-hour range.

*G, geometry (5 cells, described only).* **Attract:** a node lies on one side only, 0.5 to 2 median ranges away. Is it touched within 4 h, 24 h, 3 d
more often than the empty mirror point? Nodes above and below count in equal parts; pooling them does not make drift cancel, because nodes lie where
the price came from. **Hold:** at the first touch after 12 hours away, does the price close half a range back before it closes half a range through,
more often than at the mirror point, as far away on the other side of the price? Decided within 4 hours (short form) or 3 days (middle form), else
the case is dropped. Every case counts once: averages by unit are bent when the number of cases depends on what the price does. These speak about
paths, not about profit: they have their own table, and no pass, route or falsifier depends on them.

### K, small coins (38), read on the small class only

| Cells | Definition | Readings | Count |
|---|---|---|---|
| **K1** the large lead | equal weight of the small class over the *next* n, minus its beta times the large class over the same time: after a large-class return in the top fifth of its last 30 days (180 for n of a day or more) minus after the bottom fifth. n = H = 15 min, 1 h, 4 h, 24 h, 3 d | the basket itself | S 3, M 2 |
| **K1b** late followers | while the large class is in that top fifth: the fifth of small coins that lag their beta most minus the rest; n = H = 1 h, 4 h, 24 h | e1, eb | S 2, M 1 |
| **K2** the day's extremes | the three best and the three worst small coins of the last 24 h; H = 24 h, 3 d, 7 d | e1, eb | M 4, L 2 |
| **K3** new listings | first bar of a spot pair, median volume since then above the floor: bought after day 1 and after day 7, held 7 and 28 days, against middle and small coins (the 30 days of history are waived here); first perpetual on a coin with 30 days of spot: held 7 and 28 days | e1, eb | L 6 |
| **K4** time | the small basket's return in each of the six 4-hour blocks of the UTC day minus the mean of the other five; weekend days minus weekdays | the basket itself | S 6, M 1 |
| **K5** volume without a move | dollar volume of 24 h at least 3 times its 30-day median, return within one usual day: H = 24 h, 3 d, 7 d; the same in one hour (5 times, one usual hour): H = 4 h; the 24-hour event with imbalance above minus below its median: H = 24 h, 3 d | e1, eb | S 1, M 4, L 1 |
| **K6** premium | small minus large class, 28 days; inside the small class top minus bottom fifth of illiquidity (size of the daily return over dollar volume, 30 days) and of the highest daily return of 28 days (lottery), H = 7, 28 days | the difference; e1, eb | L 5 |

### P, pairs and relative value (8), middle level

This week's question about stock pairs, asked again on coins. A tie comes from something known at the time, not from a price test: every coin against
Bitcoin and Ether, or two coins of the same narrow group.

*Residual:* the coin's 4-hour return minus its trailing betas to Bitcoin and Ether (both slopes together, last 60 days to t). *Spread, form 1:* the
running sum of the residual over 20 days. *Form 2, twins:* the log ratio of two coins of one group: same size class and first spot bar in the same
calendar half-year. The twin is the group member whose residuals went most closely with the coin's over 60 days (correlation of at least 0.3, else no
twin); chosen on the first of each month. *z:* the last value of the spread minus its mean over the 20 days, over its standard deviation there. An
event is the first 4-hour close with z beyond 2, then silence for 3 days.

*Quiet market* (as `pairs_range`, for a market without weekends): Bitcoin's move over 63 days, up or down, below its median of the last 365 days, and
its 21-day volatility not in the top fifth of those days; on at least 15 of the last 21 days. `--stage coverage` counts the quiet phases before the
freeze.

| Cells | Definition | Readings | Count |
|---|---|---|---|
| **P1** against Bitcoin and Ether | the coin has fallen behind (z below -2) and has run ahead (z above 2); H = 24 h, 3 d | eb, e2 | M 4 |
| **P2** twins | the twin that fell behind, bought against cash; H = 24 h, 3 d | eb, e2 | M 2 |
| **P3** quiet markets | the coins fallen behind of P1, and those of P2, at H = 3 d: events in quiet markets minus all other events | eb | M 2 |

All two-sided: the gap closes ("reverts") or goes on ("trends"). e2 uses the past return of 3 days here, so that plain short reversal is taken out.
The placebo of P2 gives each coin a random partner of its size class instead of its twin. **Long-only headline:** the coin bought against cash.
*Beside, never counted for a pass:* the two-legged form on perpetuals (long the laggard, short the twin, or short Bitcoin and Ether by their betas),
both legs with fees, spread and funding; and pairs without the group condition.

*Count of price tests.*

| | T | D | B | K | P | All |
|---|---|---|---|---|---|---|
| short | 9 | | 16 | 12 | | 37 |
| middle | 6 | | 36 | 12 | 8 | 62 |
| long | 25 | 3 | 13 | 14 | | 55 |
| **all** | **40** | **3** | **65** | **38** | **8** | **154** |

With risk (12): **166 tests with a verdict**. The 5 geometry cells and everything else are description.

## 6. Verdicts

A price cell **passes** if all of this holds:
1. inside the false-discovery set of the 154;
2. same sign without its best calendar year, and by the plain mean over units;
3. same sign in at least two of the three size classes. For families K and D instead: same sign in both halves of its sample, split at the middle
   unit. And **same sign against coins of the same volatility class** (e_vol), so that a taste for calm or wild coins does not pass for a signal; not
   asked of cells that time a basket (T1, D, K1, K4) nor of new listings, which have no volatility yet;
4. **after 10 bp a side and the half-spread, long only,** the book of the group held has a daily difference to the equal weight of its coins' own
   classes with a 95% interval above zero;
5. **it adds something:** alpha of that book with t of at least 2 (Newey-West, 7 lags; 28 on L) on four books together: all eligible coins at equal
   weight, the 28-day trend book of T1, last week's worst fifth held a week (24 hours each on S and M), the best fifth of 28 days held a week. All
   before costs, and again all after costs. A cell that *is* one of the four is not regressed on itself.

*Books.* Slices of H over the decision step share the account. Books of events hold the live events equally: one position a coin (an event of a coin
still held is skipped), at most a twentieth of the book in one coin. The comparison pays no costs. The bench's weights engine takes daily prices and
one fixed cost a coin, so the paths are computed here on the level's own grid, with intraday fills, the half-spread of each fill and funding, and enter
the bench as finished daily series (`bench.series`), which deducts the T-bill and writes the register row. A test compares such a path with the
engine on a daily example with a fixed cost: same daily returns, same costs.

T1, K1 and K4 time a basket instead of choosing coins: in points 3 and 4 they are compared with the same basket at the same average exposure (K1 and
K4: small class only); the first K6 cell with all coins at the same average exposure. The three tests of family D cannot pass as a book; they can be a warning.

Words: **passes**; **pattern without a tradable gain** (1 to 3 only); **warning** (1 to 3, but the finding is what to avoid or to sell short);
**too few** (fewer events or months than section 4 asks for: counted at p = 1, the limit is not relaxed); **open** (the rest). "Open" is reported as "not shown with these data and tools", with the smallest effect that could have been seen. An effect found
only in the small class outside family K is described and may become a new plan; it does not pass here.

**O1 is the yardstick of family R and no test:** it stands at p = 1, is counted among the 12 and cannot pass. Its own p, its return and largest loss
against holding and against holding at the same exposure, and whether it reaches the owner's measure are reported; that last fact counts for the
falsifier. An overlay of family R passes if it is in its set of 12 on both bases, its return after 10 bp is at least that of its base at equal average exposure
in both halves, and it does not rest on one calendar year.

## 7. Noise check, before the run

Made-up panels at real size, with nothing linked to later returns: **60 panels** for M and L (150 coins, hourly, six years), **20** for S (150 coins,
5 minutes, four years). They hold every trap this week taught, plus those of coins:

| Trap | How it fakes a result | Guard |
|---|---|---|
| last trades jump between bid and ask | false reversal at 15 minutes | one full bar of delay; spread charged |
| thin coins with stale prices | large "leads" small | delay; thin hours filter; prices only from bars with trades |
| volatile coins have lower medians | calm coins look good on ranks | means are tested, not ranks; sign against equally volatile coins |
| betas differ in a rising market | volatile coins look strong | eb in every p-value |
| a rising coin trades more and changes class | winners compared with the wrong class | class from 90 days, fixed at the signal |
| volatility comes in clusters | risk overlays look skilful | equal exposure, comparison with O1, own family |
| volume and volatility follow the hour | time cells and surges | surges against the coin's own 30 days |
| buying and price rise together in the same bar | flow looks predictive | nothing of the fill bar enters a signal |
| made volume | false surges | the filters of section 1 |
| any wandering spread looks stretched and then tame | pairs seem to come back | z from data to t only; random partners as placebo; panels with twins that move closely together and whose spread is a random walk |

*Limits.* (1) At most 8% of all p-values below 0.05; for the short level the same before costs, since a cost hides a bias. (2) At most 15% of panels
with a cell inside the price family's set, after the drawn deals. Made-up panels for S and for M and L are different ones: cells that a panel has no
tables for stand at p = 1, and the k-th panels of both kinds are also read together. The 12 risk tests have the same limit. (3) *Traps:* 10 panels for
each trap alone (5 on S). One limit for all looks together, a look being one cell family under one trap: the largest |t| of its mean estimate must stay
under what a clean set exceeds in 5% of cases. With 390 looks that is |t| = 6.4 on 10 panels and 14.5 on 5. (4) *Beta:* calm minus volatile coins (fifths by
30-day deviation), net of the market, 24 hours, on the noise panels, whose market rises about 80% a year: the mean over all of them, at least 24,
lies within 2 basis points a day. A limit in size and not in t, because a small known bias is accepted: -1.3 bp on 24 panels in the first check. **So
a bias of that size stays in the net-of-market reading.** It is about a tenth of what the middle level can detect in 24 hours (10 bp for one test alone,
17 inside the family), and the check against coins of the same volatility class (section 6, point 3) is the protection against it.
If a limit is missed, the run does not start; the lead changes the plan by amendment, from made-up data only. The geometry cells have no limit.
*Power,* read before the confirmation by drawn deals: 10 panels for each planted effect: the best fifth by 28-day strength gains 0.1, 0.2, 0.4% a
day; imbalance of 24 h the same; a rebound of 1, 2, 4% after a selling climax; a delay of one hour in small coins of a tenth, a fifth, two fifths of
the large move; a pull that closes half of a twin spread in one or in three days.

## 8. Description, no verdicts

- For every cell: by size class, calendar year, market state (Bitcoin's 90-day return above +20%, below -20%, between), spot and perpetual, 5, 10 and
  25 bp, waiting orders, shorts, `half_lost`.
- **How many chances:** trades a year, share of days with a position, longest flat spell, hit rate, average gain and loss.
- *After X, on average Y:* mean and quartiles of the path from 1 hour to 28 days after every event of B3, B5, K2, K3, K5, P1, P2.
- *Settings chosen again:* n and H of T2 (long) chosen each month on all earlier months, against n = 28, H = 7 fixed, from January 2021; one interval,
  for the falsifier.
- The 5-minute holding time: gross only.

## 9. What follows, fixed now

- **One cell or overlay passes:** it waits until `crypto_models` and `crypto_engine` have run, both frozen before this map's first run. Then the lead
  proposes to the owner **one** rule, long only, with one read of 2025 and 2026. Order if several pass: a cell of this map before a model, a model
  before the engine; among cells the one with the smallest p-value of point 4 of section 6.
- **A trend rule or a drawdown overlay** (T1, family R, or a book that mostly times the market) needs more than the locked read, because 2025 and 2026
  are known for it: a period on a paper account, with its length and what would end it fixed before it starts.
- *Condition of a proposal, by the owner's wish:* at least 24 round trips a year and no flat spell above 60 days. A round trip is one
  position in one coin, from its entry to its exit; adding to it or cutting it is none. Overlays are exempt: they hold coins
  most of the time.
- **Nothing passes:** "not shown with these data and tools". The locked years stay closed. No threshold is tuned on the result; a changed definition
  is a new version (A13).

## 10. Limits

- One exchange. Coins that never traded there are missing, and a listing is a selection.
- Seven years, two cycles, one common factor. Long-level results will stay weak whatever they show.
- Size is trading volume. The spread is an estimate. Order sizes are small by assumption.
- Six short cells are clock times that others have looked at; they are in the family, not exempt.
- B6 and B7 rest on up to 100 drawn coins a year, not on all; the count per day goes into the result. Trades by size of the perpetuals are not
  downloaded (390 GB), so the short form of B7 may stay empty.
- Twins are a rough tie: size and listing date say little about what a coin does. No history of sectors exists for the dead ones.
- The locked read, if it comes, has 723 days: it can show that a rule broke, hardly that it works.

**Size and time** (measured on made-up markets, one laptop). A panel of 150 coins takes about 1.6 minutes for M and L, drawn deals
included, and 2.3 for S; the full noise check has 370 panels: about 5 hours with two processes. A market with 220 to 270 eligible coins a day took 4.5 minutes and 12 GB for M and L (accepted), 5.5
minutes and 6 GB for S; the whole run, with books and variants, should stay under one hour. Drawing 20,000 deals takes 24 to 80
seconds for the 7 to 25 cells of a panel that need it. Cutting the tables: about an hour (not measured; the hourly part took 36 seconds), about 31 GB for the 5-minute part. **Every test uses 5-minute bars or longer.** One-minute resolution enters in
two places only, because the drawn tables are stored that way: **B6** (last depth picture of each minute) and **B7** (trades by size); both are
summed or read at 5-minute marks. The waiting order is checked on 5-minute bars.

**Trials.** One map of the line `crypto`; 166 tests named and 5 cells described. Register: one row per test and book, purpose `dev`.

**Code.** Shared base `scripts/nl/crypto_base/`, `config/research/crypto_base.yaml`; this map `scripts/nl/tests_crypto_map/`,
`config/research/crypto_map.yaml`. The run refuses without the version code, a frozen plan, a ruling on every open point and a passed noise check of the
same code and settings at full size.

## Rulings before the freeze

25 and 26 December 2026, by the lead, after the code was built and tried on made-up markets only. No real return had been computed.

| | First draft | Now | Why |
|---|---|---|---|
| 1 | 2,000 deals counted | closed form over all deals, normal tail; cells inside the set confirmed by 20,000 drawn deals, the larger p counts | twice the smallest counted p was 0.0010, above the 0.00065 a lone cell needs; counting for every cell would take days |
| 2 | one placebo for all | a placebo for each family (section 4) | dealing coins means nothing for cells that choose moments |
| 3 | no t above 2.5 in any look | one limit for all looks together | about 17 clean looks in 390 would have failed by chance alone |
| 4 | one set of 154 on every panel | missing cells at p = 1; paired panels as well | no made-up panel carries both levels |
| 5 | nodes pooled; "so drift cancels"; comparison with a randomly shifted node | equal parts above and below, every case once, comparison with the mirror point | the sentence was wrong; on noise the short hold had p below 0.05 in 6 of 12 panels |
| 6 | windows of e2, longest hold, weights of event books, market of B7 short left open | fixed in sections 4, 5 and 6 | one meaning each |
| 7 | books through the bench engine | paths computed here, entered through `bench.series`, checked against the engine on a daily example | the engine takes daily dates and one fixed cost a coin |
| 8 | geometry as a third family of 5 tests | described only | it speaks about paths, and missed its noise limit |
| 9 | beta halfway to 1 | a quarter of the way; sign against equally volatile coins; a gate on calm coins: within 2 bp a day | half of the beta stayed in the net-of-market reading; a gate in t would fail with more panels, not with more bias |
| 10 | tables of the `prepare` step | raw files dated by name | the prepared files mix the locked years in |
| 11 | tier C drawn from all listed coins | drawn above the floor, ranked on the year before | as section 1 always said; the downloader did not do it |
| 12 | 8 GB | 12 GB for the largest step | measured |
| 13 | odd trade size against every class | small class alone | it removed the Bitcoin perpetual on 1,753 of 1,798 days, whose trades are large for honest reasons |
| 14 | signal and return from one market | the same, except for states and dates (list in section 4) | funding and open interest exist for perpetuals only |
| 15 | trades and depth drawn to 2026 | 2021 to 2024 | the draw reads the volumes of its year; the locked years stay closed until the owner opens them |
| 16 | tier C pulled in one go | in batches of at most 40 GB, every table checked against the rows of its zip, the zip then deleted | disk space |
| 17 | states of D moved by days | moved by hours | 2,500 places gave a smallest p of 0.0008; a lone cell needs 0.00065 |
| 18 | index perpetuals in the universe | left out, with BKRW and BETH, by a list | an index is no coin; three of them were above the floor for 330 to 747 days |
| 19 | T1 against all eligible coins | against those with n days of history | a coin the rule could never hold was in the comparison |
| 20 | drawn deals for cells inside the set, the larger p counts (row 1) | for every cell with a computed p below 0.2 in a direction, before the set is formed; the drawn p counts | the normal tail hid falls after events |
| 21 | trades counted as entries | as round trips of a position | one meaning |
| 22 | the trap "wandering spread" was a switch without effect | twins move closely together, their spread is a random walk | the trap was named and not built |
| 23 | a perpetual the archive holds twice counted twice (BNX, TLM in 2022) | once | the copy carries the ending SETTLED |
| 24 | O1 (volatility sizing) tested like the other overlays | the yardstick: p = 1, still among the 12, reported beside | its effect is known and mechanical wherever volatility clusters (below) |

**Row 24, 26 December 2026.** The first full noise check (370 panels) passed every gate but one: 10 of 60 panels had a find in the risk family,
16.7% against the limit of 15%. All of them were O1, on P1 in 7 panels and on P2 in 9; O2 to O6 had none. Holding less was not the reason, since the
test compares at the same average exposure. The made-up markets hold clusters of volatility, one of the traps, and there sizing by volatility does
soften the worst weeks. The same 60 markets without clusters gave 0 finds. For O1 these panels are therefore not without effect. O2 to O6 have to beat
O1 and were guarded all along; O1 had no such guard. Means over the 60 panels and both bases, after costs:

| | Mean exposure | Return a year | Largest loss |
|---|---|---|---|
| O1 | 0.94 | 49.6% | 59.6% |
| held at the same exposure | 0.94 | 48.4% | 63.1% |
| holding | 1 | 50.9% | 65.8% |

No limit was changed, and a pass has become harder, not easier. The chance of 0.40 for family R near the top was written while O1 was still a test. The
change voids the first check; the whole check is run again.

### Last rulings before the freeze

26 December 2026, by the lead. They hold for all three plans, which import sections 1 to 4. None changes code, a threshold or a test.

| | Point | Ruling |
|---|---|---|
| S1 | a coin without a half-spread | **is never eligible.** The code does not check it: it would charge such a coin the fee alone. The tables of this version hold no such case, and the run refuses any other tables; so the rule holds by count (below). The check enters the code after the three runs |
| S2 | depth within 0.2% of the price | **dropped, and named as dropped.** The archive holds the bands from 1% to 5% only; the table `near` is empty. It was a comparison beside the spreads, printed by `--stage spreads`, and is read by no cell, cost, eligibility rule, book or verdict of any of the three plans. The 1% band cannot take its place: the tables keep its imbalance (B6), not its size. **That orders of the assumed size have no impact therefore rests on section 3 alone and is not checked against a book** |
| S3 | the table of hourly half-spreads | `build_fine` left out spot coins that never clear the floor, so the table had 463 rows for 475 coins and could not be read. It was rebuilt with a one-word correction (`trim=False`) from a copy; for every shared coin it equals the old one bit by bit; perpetuals were not affected. The correction (`pending/hs_fix.patch`) enters the code after the three runs, so that the hashes of the noise checks hold. Until then `--stage tables --step fine` is not run. The tables are those of version `crypto_archive@fe92662f` |

*Count for S1* (`docs/research/lines/crypto/pending/missing_spreads.py`, reported again with the result):

| | Spot | Perpetuals |
|---|---|---|
| coin-days above the floor, to 31 December 2024 | 192,239 | 246,670 |
| without a spread at the signal | 0 | 0 |
| without one in some traded hour of the 29 days after | 0 | 0 |
| no daily estimate in the last 30 days, so that only the floor of 0.5 bp would be charged | 0 | 0 |
| new listings of K3 above the floor, after day 1 or day 7: cases, without a spread | 636, 0 | |

*Eligible coins a day* (section 1 assumed about 100 from 2021): spot 26, 150, 105, 79, 145 and perpetuals 28, 107, 128, 171, 241 in 2020 to 2024. Small spot coins:
0.2 a day in 2020, so that year is not measurable for the small class; 28 to 91 after it. The volume filters flag 0.1% of spot and 0.03% of perpetual coin-days.

*Real data opened before the freeze:* the tables were cut, coins and signals counted, the half-spread compared with two other estimates on 400 coin-days a
market, missing spreads counted. The count of quiet phases uses Bitcoin's past moves. No outcome of a signal or a rule was computed by this programme.

**S4, not blind.** On 26 December, before the freeze, an agent of the strategy search screened other coin ideas on the development years
(`docs/research/lines/high_return/search/areas/crypto_other.md`, 108 looks; coins to 31 December 2024, nothing later opened). It saw Bitcoin and Ether by hour of
the day and over weekends (near K4), the ten most traded other coins against Bitcoin (near T3 and K6), 28-day trend in US and other hours (near T1), volatility
states (near O1), a loss limiter, trend and volatility sizing on Bitcoin and Ether (near family R), coins new at Kraken (near K3), and carry with
funding as income (funding is a warning in D and O4). It left breadth, funding as a warning, open interest, new Binance listings and signed volume alone.
**No cell, threshold, order or prior of the three plans was changed because of it.** What it touched is not blind here: a pass in K3, K4, K6, T1, T3 or family R names this
note in the same sentence.

**S5, noise checks.** Made-up markets only.

| Check | Code and settings | Ended | Panels | Result |
|---|---|---|---|---|
| `crypto_map`, first | `4b7d72eff440` | 26 Dec, 09:24 | 370 | **failed one limit:** finds in the risk family in 10 of 60 panels (16.7%, limit 15%), all of them O1. Row 24 above: O1 became the yardstick, no limit was moved |
| `crypto_map`, second | `070393d3ac8d` | 27 Dec, 00:48 | 370 of 370 | **passed.** 4.0% of 8,460 p-values below 0.05, 3.3% on the short level before costs (limit 8%). Panels with a find: M and L 2 of 60, S 0 of 20, paired 1 of 20, risk 0 of 60 (limit 15%). Calm coins -0.2 bp a day (limit 2). Largest t of a trap 5.2 on 10 panels (limit 6.4) and 6.9 on 5 (limit 14.5) |
| `crypto_models` | `7eb950ff3371` | 27 Dec, 02:14 | 66 | passed, see that plan |
| `crypto_engine` | `584e49afff84` | 26 Dec, 19:20 | 185 | passed, see that plan |

*Why O1 and not a wider limit.* On these markets volatility comes in clusters, and sizing by volatility then does soften the worst weeks: the test found something
true and mechanical, not an error. An overlay has to beat that, so O1 is what the others are measured by.

*How to read the second check* (27 December). It uses the seeds of the first. Of 13,560 p-values only the 120 of O1 differ, which now stand at 1; "risk 0 of 60" follows from that ruling and
is no new evidence. The share of 4.0% is pulled down by cells that cannot give a small p (short cells after costs, too few events): among the middle and long
cells with enough events it is 5.1%, on the long level alone 7.0%. Highest by family: T3 9.2%, B2 8.1%; the limit holds for all families together. Two cells
stand out on noise and carry this note if they pass: the Bitcoin filter of T3 at 28 days (p below 0.05 in 10 of 60 panels, in both directions) and D after high open interest
(-46 bp in 7 days, t -3.6, against 426 bp that it could detect). On five panels a trap must reach t = 14.5 to fail: for the short level that gate is weak.

*Planted effects of the second check,* share of 10 panels in which the cell was in the set (before the drawn deals):

| Planted | Cell | Smallest size | Middle | Largest |
|---|---|---|---|---|
| strength, 0.1, 0.2, 0.4% a day | T2 and T3, 28 days, held 7 | 0% | 80% | 100% |
| imbalance, the same sizes | B1, 24 h, held 24 h | 20% | 100% | 100% |
| rebound after a selling climax, 1, 2, 4% | B3, 24 h | 70% | 100% | 100% |
| twin spread, half closed in 3 days, in 1 day | P2, 24 h and 3 d | 100% | | 100% |
| one hour's delay of small coins, 0.1, 0.2, 0.4 of the move | K1, 1 h, after costs | 0% | 0% | 0% |
| the same | K1b, 1 h, after costs | 0% | 0% | 0% |

- **The short level sees what pays, not what is there.** The delay was plain before costs in K1 (14, 28, 54 bp in an hour, p below 0.05 in every panel), but a round trip cost 30 bp in small coins there.
  K1b did not see it before costs either (at most 0.4 bp): when all small coins are late together, none lags the others.
  The real half-spreads are smaller than the made-up ones: medians of 0.8 to 1.3 bp on perpetuals (400 random coin-days), so about 12 to 13 bp a round trip at 5 bp a side against 23 to 30.
- **Finds spill over.** A planted twin pull also puts T2 on the middle level, K2 and P1 in the set; a planted imbalance also B2 and the two ratios of B4. Neighbouring cells that pass
  together are one finding until e2 or the book tells them apart.

*Smallest effect found with 80% probability,* in basis points over the holding time, from the spread of the made-up markets (normal approximation; inside the family: as the first of 154). The run prints
the first figure for every cell from its own data (`found_with_80`); that one counts.

| Cells | 24 h: alone; in the family | 3 days | 7 days | 14 days | 28 days |
|---|---|---|---|---|---|
| T2 | 8 to 9; 12 to 14 | 15 to 24; 22 to 37 | 69 to 80; 105 to 122 | 115 to 147; 175 to 224 | 178 to 274; 270 to 417 |
| T3 (filter) | | | 66 to 77; 101 to 117 (127 to 148; **192 to 224**) | 111 to 144; 169 to 218 | 171 to 256; 259 to 389 |
| B1, B2, B4, B6, B7 | 5 to 10; 7 to 16 | 12 to 29; 18 to 44 | 41 to 62; 63 to 94 | 77 to 109; 117 to 166 | 133 to 198; 203 to 300 |
| B3, B3L, B5 | 8 to 52; 12 to 79 | 14 to 51; 22 to 78 | | | |
| K1, K1b | 15 to 20; **22 to 30** | 62; **94** | | | |
| K2 | 18; 27 to 28 | 36 to 39; 55 to 59 | 82 to 87; 125 to 132 | | |
| K3 | | | 597 to 647; **906 to 982** | | 1,121 to 1,341; **1,701 to 2,035** |
| K4, weekend | 51; **78** | | | | |
| K5 (split by imbalance) | 44; 67 (84; **127**) | 74; **113** (154; **234**) | 144; **218** | | |
| K6 size | | | | | 238; 361 |
| K6 illiquid, lottery | | | 140 to 145; **213 to 220** | | 496 to 534; **752 to 810** |
| P1, P2, P3 | 13 to 16; 20 to 24 | 21 to 58; 31 to 88 | | | |
| D | | | 281 to 512; **426 to 777** | | |

T1: 3 to 4 bp a day alone, 5 to 6 in the family, that is **17 to 21 points a year** over holding at the same exposure. Short level, on top of the costs, in the family: at most 9 bp for T4, B1, B5, B6, K1
and K1b; 39 to 73 for B3, 29 for K5, 16 to 25 for K4.

*Cells without power.* A line for the wording of the report only (judgement, fixed before the run); no verdict hangs on it. A sort or a basket counts as without power if it needs more than 0.2% a day
inside the family, an event more than 1% (up to 3 days) or 2% (7 days and longer), sizes planted here. These **37 of 154** are reported as **"no power"**, never as "nothing there", unless they pass or
the run's own figure is below the line:
- **T, 7 of 40:** all five of T1, by section 2 and the 17 to 21 points above, not by the line, which is made for sorts; the two with the Bitcoin filter.
- **D, 3 of 3.** Both states at once had too few months in every panel.
- **B, 1 of 65:** forced closing on the short level (B3L; too few events in 19 of 20 panels). The short form of B7 stands at p = 1 by rule.
- **K, 26 of 38:** K1 on the middle level (2); K1b (3; the two short ones because they missed every planted delay); all of K3 (6); all of K4 (7); K5 except 24 hours on the middle level and the short form (4); illiquid and lottery coins of K6 (4).
- **P, none.** P3 rests on the number of quiet markets.

**So a "not shown" for the falsifiers on crowding and on small coins (12 of 38 cells have power) means "hardly asked".** For drawdown control see the next paragraph.

*Risk family.* No effect was planted, so its power is not measured. On noise O2 to O5 lie 1.6 to 3.5 points behind O1 in the mean of the worst 5% of weeks: leaving at random moments
softens them less than always holding less. From the spread between panels they would have to beat chance by 5 to 8 points to be found inside the 12, O6 by about 3; sizing by volatility itself gains 1.1. The eight tests
of O2 to O5 are therefore reported as "no power" too. The owner's measure is shown for all of them and is what is left to read.

*Counts on real coins that bear on this* (`--stage coverage`, no outcome): new listings above the floor 336 after day 1 and 276 after day 7, against 48 on the made-up markets, which by the square root of the number of events brings K3 to roughly 340 to
720 bp inside the family, still above the line. **First perpetuals on a coin with 30 days of spot: 78, below the minimum of 100, so these two cells of K3 stand at p = 1.** Quiet markets: 20 phases, 1,052 days from 2018 to 2024. Hours of outage: 339 on
spot, 10 on perpetuals. USDT was more than 1% off par on 125 days, one of them after 2019. No event of B3, B3L, B5, K2, K5 or P was counted beforehand; the run applies the minimum of section 4 to them.

## Amendment 1, 27 December 2026: token swaps in the tables

**What was found.** A check of the first run of `crypto_map` found five coins whose price changed its unit under an unchanged symbol. The exchange stopped them for about four
days, and trading came back in new tokens. Section 1 of `crypto_map` starts a new coin after a hole above **five** days, so the change of units stood in the tables as a price move:

| Coin (spot) | Last trade, first trade after (UTC, end of the hour) | Price after over before | Eligible on the last day before |
|---|---|---|---|
| COCOS | 19 Jan 2021 02:00, 23 Jan 03:00 | 1,000 | no |
| BTCST | 15 Mar 2021 07:00, 19 Mar 08:00 | 0.1 | yes, small |
| DREP | 29 Mar 2021 04:00, 2 Apr 05:00 | 100 | yes, small |
| SUN | 14 Jun 2021 04:00, 18 Jun 05:00 | 0.001 | yes, small |
| QUICK | 17 Jul 2023 03:00, 21 Jul 09:00 | 0.001 | no |

The list comes from a scan of all 870 series for a first price more than three times away from the last one before it, on hourly and 5-minute bars to 31 December 2024. It found
these five and no perpetual. The ratios are round to within 0.01%. Public pages state the ratio for BTCST, DREP, SUN and QUICK; for COCOS the evidence is the ratio alone. In 346 pairs of a spot
series with its perpetual no further change of units shows. A change smaller than threefold after a halt would not be listed; the halts of twelve hours or more were read by eye and show none.

**What changes.** The tables alone. `scripts/data/crypto_swaps.py` (list: `config/token_swaps.yaml`) treats each swap as section 1 treats a longer hole: the coin ends at its last trade before the
halt, a new coin starts at the first trade after it, and its 30 days of history start again. No return, signal or outcome spans the swap. The holder gets the last traded
close less three times the cost, as at every end. For all five coins the rows equal, bit for bit, what the builder itself cuts from the raw files with a limit of 3.5 days. All other rows are
unchanged. Spot series: 475 before, 480 after. Eligible coins a day by year, size classes, listings and quiet markets are the same; no coin above the floor lacks a spread.

**Data version.** `crypto_archive@fe92662f` before, **`crypto_archive@4284c263`** now. The old tables are kept.

**What does not change.** No rule, test, threshold, cost, order or prior; no code of the three tests and no setting but the data version. The code states of the noise checks hold
(`070393d3ac8d`, `7eb950ff3371`, `584e49afff84`). *The checks could not have shown this fault:* the made-up markets have no halt with a change of units.

**What was known when this was written.** The result of the first run (27 December, 02:23 to 03:04, on the old tables): 19 of 154 price tests in the set, one pass (T1, 28 days), no overlay. So the
second run is **not blind**. The fault was found by its size, not by its direction: DREP stands in 18 four-hour decisions of 26 to 29 March 2021 with a gain of up to 11,976% over three days, which
lifts the mean of all eligible coins there from 12% to 84%, and the comparison book of all coins gained 71% on 30 March 2021 and base P2 66% on 2 April. Every spot cell that compares coins is touched as well.

**Reading.** The second run, on the new tables, is the result. The first stays on record as "run 1, on tables with unadjusted token swaps" and is shown beside it, cell by cell where a verdict
differs. The tests are the same 166, counted once; the register keeps the rows of both runs.
