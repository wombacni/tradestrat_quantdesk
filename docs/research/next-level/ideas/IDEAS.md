# Ideas: ranking, shortlist, rejections (team 1C, 22 December 2026)

Literature only. The lead checked the key sources of every shortlisted idea; what was read how is in `sources.md`. All priors are **judgements after a red-team round**, not measurements.
Raw notes with every field (mechanism, rule, results, decay, capacity, data, replication, falsifier) are in `notes/` and, machine-readable, in `ideas.json`. Rules ready to code are in `shortlist/`.

## 1. Ranking

Score = prior probability of a real, net, tradable effect x benefit to a portfolio that already holds equity momentum and index reversal x testability with free data.

| # | Idea | Prior real, net | Prior net Sharpe | Benefit | Testable | Score | Family | In one line |
|---|---|---|---|---|---|---|---|---|
| 1 | [`tsy_eom`](shortlist/tsy_eom.md): Treasuries over the last sessions of the month | 0.65 | 0.40 | 0.90 | 0.80 | **0.47** | new | clear payer, uncorrelated, one opened paper plus an unread 2026 one; small |
| 2 | [`xa_trend`](shortlist/xa_trend.md): Trend ensemble, 31 ETFs, long or cash | 0.55 | 0.40 (gain over static +0.05) | 0.90 | 0.85 | **0.42** | new | longest evidence (1880 on); a diversifier, not alpha |
| 3 | [`multi_premium`](shortlist/multi_premium.md): Portfolio of premia, budgets fixed in advance | 0.55 | 0.50 | 1.00 | 0.70 | **0.39** | new | the broad base the owner asks for; needs no forecast |
| 4 | [`rb_core`](shortlist/rb_core.md): Stocks, Treasuries, gold (commodities), risk-balanced, no leverage | 0.50 | 0.45 (gain over 60/40 +0.03) | 0.80 | 0.85 | **0.34** | new | core and yardstick |
| 5 | [`muni_cef_january`](shortlist/muni_cef_january.md): January rebound of municipal closed-end funds | 0.65 | 0.40 | 0.50 | 0.70 | **0.23** | new | two papers, second one out of sample; very small in money; time-critical |
| 6 | [`ind_trend`](shortlist/ind_trend.md): Trend on 48 industries, long or cash | 0.45 | 0.40 (gain +0.05) | 0.55 | 0.90 | **0.22** | new | broad and free of survivorship; may be only lower beta |
| 7 | [`stockbond_flow`](shortlist/stockbond_flow.md): Ahead of 60/40 rebalancing, stocks against Treasuries | 0.35 | 0.15 | 0.70 | 0.80 | **0.20** | new | clear payer; the only post-sample test nets about zero |
| 8 | [`mom_div`](shortlist/mom_div.md): Diversified large-cap momentum, 30 to 100 names | 0.40 | 0.50, mostly market; alpha about 0 | 0.50 | 0.90 | **0.18** | repair | replaces the five-name book; lowers risk, adds no premium |
| 9 | [`xs_premia`](shortlist/xs_premia.md): Value, momentum, yield on 40 ETFs, market neutral | 0.35 | 0.15 | 0.70 | 0.70 | **0.17** | new | strongest academic case, weakest instruments |
| 10 | [`crypto_trend`](shortlist/crypto_trend.md): Bitcoin and Ether trend, 5% sleeve | 0.45 | 0.50, mostly drift (gain +0.10) | 0.50 | 0.60 | **0.14** | new | cuts drawdowns; edge over holding unproven |
| 11 | [`eq_composite`](shortlist/eq_composite.md): Ten signal families, 100 to 200 stocks, long only | 0.30 | active 0.05 | 0.50 | 0.90 | **0.14** | new | broadest equity idea; live funds are flat to negative |
| 12 | [`loser_eom`](shortlist/loser_eom.md): Short momentum losers before month-end | 0.25 | 0.15 | 0.70 | 0.70 | **0.12** | new | one draft paper; short side; timing shifted in 2024 |

Eleven of twelve are new to the project; one (`mom_div`) repairs an existing book. `rb_core`, `xa_trend` and `tsy_eom` were not chosen for high expected returns but because their evidence is the oldest or their payer the clearest.

## 2. What to expect

**No idea here has a prior Sharpe above 0.5 net.** The best-documented effects lose half to three quarters between paper and account: bank strategies had a median Sharpe of 1.20 in the backtest and 0.31 live [f, Suhonen, Lennkh, Perez 2017];
value plus momentum across all assets fell from 1.10 (1983-2023) to 0.21 (2011-2023) [F, McBride et al. 2026].

Years of data needed to see a true Sharpe with 80% power at the 5% level (arithmetic, (2.8 / Sharpe)^2):

| True Sharpe | 0.2 | 0.3 | 0.4 | 0.5 | 0.6 | 0.8 | 1.0 |
|---|---|---|---|---|---|---|---|
| Years | 196 | 87 | 49 | 31 | 22 | 12 | 8 |

- With 18 to 24 years of ETF data the bar of the protocol will reject most true effects of this size. A miss is weak evidence against, a pass alone is weak evidence for. This is why every proposal leans on a replication set from other decades or markets.
- Breadth helps only through independent bets. Five sleeves with a true Sharpe of 0.35 and correlations of 0.15 give 0.62; with two dead sleeves 0.37. That is the case for `multi_premium`, whose roster and budgets are fixed before any sleeve is tested.
- Many names are not many bets: the 48 industries are worth about three, the 40 ETFs of `xs_premia` about ten (workers' estimates).
- `tsy_eom`, the calendar leg of `stockbond_flow` and `loser_eom` all live from month-end flows. `xa_trend` and `ind_trend` are both trend. Count each group as related trials.

## 3. Not blind, and one breach of the rules

- Public results that reach into our locked periods were read for `tsy_eom` (2019-2026), `stockbond_flow` (2023-2026), `xa_trend` (to October 2026), `crypto_trend` (2023-2026) and, through fund records, `mom_div` and `eq_composite`. For these the locked period is a check, not a test.
- The lead read audit B on index reversal before writing that proposal. It now sits in `reserve/`.
- **Breach:** worker X2 averaged published yearly returns of an equal mix of MTUM, QUAL, USMV and VLUE (2014-2025: about 1.4 points a year behind SPY). That is the record of a rule, which the brief forbade. No project data were used. The window counts as seen for factor-ETF mixes,
  the idea is rejected on other grounds, and the main session should add a row to `registry.csv` (purpose `robustness`). The lead also compounded one published yearly table (Conservative Formula, 2000-2022), a check of a quoted record.

## 4. The strongest rejected ideas and why

| Popular idea | Why not |
|---|---|
| Drift after earnings, earnings-announcement premium | Drift in large caps reported gone since 2006 [f, Martineau 2022]. The premium for large early reporters is 0.11% a week, t 1.39, 2009-2022 [F, Gutierrez, Pfiffer 2024, Table 1]: below its trading cost |
| Short volatility with a term-structure filter | Alpha of option selling indistinguishable from zero for about 15 years [A, Dew-Becker, Giglio 2025]; the filtered rule was written after 2018 and 2020; a one-day loss that no daily filter avoids. In `reserve/` |
| Volatility targeting as a source of return | Real-time Sharpe of the market 0.42 managed, 0.46 unmanaged [F, Cederburg et al. 2020]; three overlays failed here |
| Turn of the month, pre-FOMC drift, overnight premium, option-expiry week | Reported gone after 2001 [A], after 2015 [A], after 2020 [f]; no confirmation for the last. Overnight also costs about 10% a year |
| Trading the last half hour | 6.9% a year gross in futures against about 10% a year of cost for us |
| Factor ETFs, multi-factor funds | MSCI multi-factor index 12.8% against 14.7% over ten years [f]; fall after listing [A] |
| Hedging a stock basket with short SPY | No interest on short proceeds was found at Alpaca: the basket must first earn back the T-bill rate |
| Insider purchases, index deletions, spin-offs, short interest | Edge in small or dying stocks, which free price data do not contain |
| Machine learning on stock signals | Gains come from small, costly stocks; no survivorship-free panel is free |
| Country value (CAPE) | Sharpe 0.56 in the original sample, 0.07 after [F, Ilmanen et al. 2021, Table 2] |
| Trend filter, 52-week high, frog in the pan, sector neutrality for our two old books | No outside support, or the opposite sign |

## 5. Facts about the setup found on the way

- Alpaca margin costs 6.75% (page read) with T-bills near 4.3%: about **2.4 points over bills, not the 1.5 of the protocol**. Permanent leverage is not worth it; `multi_premium` uses 2.5.
- Fractional orders are day orders only; market-on-close needs whole shares [f, https://docs.alpaca.markets/docs/fractional-trading]. A forum post by staff says **paper** closing orders fill at the current quote, not in the auction, and sometimes only in part
  [f, https://forum.alpaca.markets/t/paper-moc-orders-partially-fill-remainder-expires-same-setup-on-live-works/19155]. That matters for reading any paper test.
- Not verified, because it needs the owner's keys: whether MUB can be shorted and whether SVXY, IBIT and ETHA are tradable in this account.

## 6. Data

On disk and enough: `etf_daily`, `futures_proxies`, `french`, `jkp`, `osap`, `aqr`, `index_daily`, `fx_rates`, `data/store/daily` (including 71 municipal closed-end funds).

| Missing | For | Source |
|---|---|---|
| Daily Bitcoin (from 2011), Ether, old coins, with a data sheet | `crypto_trend`, `multi_premium` | Bitstamp history, https://www.cryptodatadownload.com/data/bitstamp/ ; Kraken archive, https://support.kraken.com/articles/360047124832 |
| Data sheet for `etf_daily`; index sheet still has placeholders | six proposals | team 1B |
| Optional: Fed zero-coupon curve 1961 on | `tsy_eom`, second replication | https://www.federalreserve.gov/data/nominal-yield-curve.htm |
| Optional: Japanese and British government yield curves | `tsy_eom` | https://www.mof.go.jp/english/policy/jgbs/reference/interest_rate/index.htm , https://www.bankofengland.co.uk/statistics/yield-curves |

Bench: `prereg.py` accepts `ppy` 252 and 365 only; `eq_composite` and the replication of `mom_div` are monthly.

## 7. All other ideas

| Idea (note) | Verdict | Prior | Net Sharpe | Score | Why |
|---|---|---|---|---|---|
| carry (slope) plus trend on Treasury duration (IEF/TLT versus bills) (`T04`) | reserve | 0.35 | 0.15 | 0.09 | covered as IEF and TLT inside xa_trend |
| Country value or long-term reversal alone (CAPE, 5-year losers) (`X4-03`) | reject | 0.30 | 0.10 | 0.07 | country value 0.07 after publication [F] |
| Negative index serial dependence (indexing, derivative and leveraged-ETF hedging) (`A1`) | reject | 0.30 | 0.10 | 0.07 | negative index autocorrelation is real since about 2000 but too weak one day later |
| IBS thresholds, RSI(2), trend filter and exit rules (`A4`) | reserve | 0.45 | 0.35 at 15:40, 0.15 at lag 1 | 0.07 | index reversal: see reserve/index_reversal_live.md; daily-bar version is dead at lag 1 |
| Short-volatility carry with VIX ETPs, filtered by term structure (and VRP) (`W2-01`) | reserve | 0.30 | 0.35, alpha about 0 | 0.07 | see reserve/vol_carry.md: same crash tail as equities |
| Term-structure spread: short front-month vs long mid-term VIX exposure (`W2-03`) | reserve | 0.40 | 0.25 | 0.07 | variant of the short-volatility family |
| Country-only composite (value + momentum + yield, 19 country ETFs) (`X1-04`) | reject | 0.25 | 0.05 | 0.07 | most contested bucket |
| long equity index ETF around month-end (and the settlement-clock variant) (`T07`) | reject | 0.25 | 0.15 | 0.07 | turn of the month: reported gone after 2001 |
| Volatility-managed / volatility-targeted equity exposure (market only) (`W2-05`) | reject | 0.25 | +0.02 | 0.07 | real-time Sharpe 0.42 against 0.46 unmanaged [F] |
| hold managed-futures ETFs (DBMF, KMLM, CTA) as a sleeve (`T02`) | reserve | 0.55 | 0.25 | 0.07 | managed-futures ETFs: sensible holding, seven years of history cannot test it |
| cross-sectional same-calendar-month seasonality across asset classes and country ETFs (`T20`) | reserve | 0.30 | 0.10 | 0.06 | same-month seasonality across assets: weak since 1981, dies with a one-month lag |
| short duration before note/bond auctions, long after (`T10`) | reject | 0.20 | 0.00 | 0.06 | faded after 2010 |
| Long-term reversal across industries (`X4-04`) | reject | 0.25 | 0.05 | 0.06 | no recent evidence |
| Global small value and profitability through ETFs (`X4-09`) | reserve | 0.60 | 0.40, active 0.15 | 0.06 | global small value: tilt for the stock share only |
| Quality-screened small caps (S&P 600 against Russell 2000) (`X4-10`) | reserve | 0.55 | 0.20 | 0.06 | use IJR instead of IWM if small caps are held |
| Commodity producer shares against the commodity (GDX/GLD, XLE/oil) (`X4-19`) | reject | 0.25 | 0.10 | 0.05 | no reason to be paid |
| Low risk within countries or sectors through minimum-volatility ETFs (`X4-11`) | reject | 0.50 | +0.05 | 0.05 | lower risk, no extra return |
| rank S&P 500 stocks by their return in the same calendar month in past years (`T19`) | reject | 0.30 | 0.10 | 0.05 | 100% turnover a month, survivor bias; kept as a group in eq_composite |
| fade country ETF moves that only copy the US day (`T24`) | reserve | 0.20 | 0.10 | 0.05 | country-ETF overreaction: only gross evidence, old |
| Timed long volatility as a hedge or diversifier (`W2-02`) | reject | 0.10 | -0.25 | 0.05 | long volatility costs 3 to 4% a month |
| Equal weight against cap weight (`X4-12`) | reject | 0.30 | 0.05 | 0.05 | level with SPY since 2003 |
| Condition the reversal on volatility or liquidity (VIX) (`A3`) | reject | 0.30 | +0.00 | 0.04 | higher mean and higher risk; no better net Sharpe shown |
| ETF form (equal mix of factor ETFs, optionally hedged) (`X2-03`) | reject | 0.25 | active 0.00 | 0.04 | factor ETFs: no alpha after listing; window already seen |
| Betting against beta / defensive equity in ETF form (`W2-14`) | reject | 0.15 | 0.05 | 0.04 | rests on tiny stocks; no ETF alpha |
| Emerging-market sovereign bonds in US dollars (EMB, PCY) (`X4-07`) | reserve | 0.70 | 0.30 | 0.04 | paid risk, but equity-like |
| currency carry and dollar carry through ETFs (`T05`) | reject | 0.25 | 0.10 | 0.04 | too few currency ETFs; the G10 carry fund closed in 2023 |
| Short-duration and low-risk credit, including AAA CLOs (`X4-06`) | reject | 0.50 | 0.35 | 0.04 | needs leverage that costs more than the premium |
| (extra) End-of-month return predicts next month's S&P 500 (flow reversal) (`A18`) | reserve | 0.25 | 0.35, mostly beta | 0.04 | one unpublished paper, one market |
| Replication on international index ETFs and foreign indexes (`A5`) | reject | 0.20 | 0.10 | 0.04 | the effect is mainly American; local foreign ETFs show nothing or the opposite |
| equities November-April, bills May-October (`T17`) | reject | 0.35 | +0.05 | 0.04 | one observation a year, no mechanism |
| Option-writing ETFs as a way to get the variance premium (`X4-16`) | reject | 0.25 | 0.35, mostly beta | 0.04 | drawdown of stocks without their return |
| Credit and macro regime filters for equity exposure (EBP, HYG trend, yield curve, NFCI, unemployment trend, 10-month average) (`W2-08`) | reject | 0.20 | +0.00 | 0.03 | eight recessions, revised data |
| Short-term momentum (high-turnover winners) and reversal-timed entry (`B17`) | reserve | 0.25 | 0.10 | 0.03 | short-term momentum in high-turnover stocks: main paper could not be opened, crude large-cap rebuild flat since 2018 |
| Currency and commodity value through ETFs (`X4-22`) | reject | 0.30 | 0.10 | 0.03 | too few funds |
| Earnings-announcement premium (`W4-02`) | reject | 0.12 | 0.00 | 0.03 | 0.11% a week, t 1.4, large firms 2009-2022 [F], below cost |
| Merger arbitrage, closed-end fund discounts, SPACs (`W4-07`) | reserve | 0.35 | 0.20 (fund discounts) | 0.03 | closed-end fund discounts: no free history of net asset values confirmed; mergers and SPACs rejected |
| ETF cross-section reversal and multi-day drawdown dip buying (`A7`) | reject | 0.15 | 0.05 | 0.03 | no transparent out-of-sample evidence |
| 52-week high (`B10`) | reject | 0.15 | -0.03 | 0.03 | weak original, bad here before |
| Sector-neutral vs industry momentum; factor momentum (`B13`) | reject | 0.15 | -0.03 | 0.03 | long-only investors lose by hedging the sector part |
| long SPY from the close before a scheduled FOMC day to the announcement (`T11`) | reject | 0.15 | 0.05 | 0.03 | pre-FOMC drift gone after 2015 |
| hold equity (and/or duration) on scheduled macro news days (`T12`) | reject | 0.15 | 0.10 | 0.03 | about 8 bp on 20 days, half of it cost |
| Cross-market lead-lag (US leads other countries) (`X4-21`) | reject | 0.15 | +0.05 | 0.03 | US-listed funds already price it |
| Catastrophe bond ETF (ticker ILS) (`X4-17`) | reserve | 0.75 | 0.50 | 0.03 | catastrophe bonds: real premium, ETF under two years old, cannot be tested |
| Short-term composite, factor momentum, industry-relative reversal (`W4-10`) | reject | 0.15 | 0.00 | 0.02 | 18 turns a year; the reversal part already failed here |
| Fallen angels (ANGL, FALN) (`X4-05`) | reserve | 0.60 | 0.40, active 0.15 | 0.02 | fallen angels: a way to hold credit, not an edge |
| January, day-of-week, dividend month (`T21`) | reject | 0.15 | 0.10 | 0.02 | January and weekday gone; dividend month eaten by turnover |
| time gold (GLD) with real yields or the dollar (`T25`) | reject | 0.15 | +0.10 | 0.02 | relation broke in 2022 |
| Preferred stock (PFF, PFXF) (`X4-14`) | reject | 0.20 | 0.20 | 0.02 | no premium beyond credit and rates |
| Post-earnings-announcement drift in large caps (`W4-01`) | reject | 0.12 | 0.05 | 0.02 | drift after earnings is gone in large caps since 2006 |
| Overnight versus intraday part of the reversal (overnight drift) (`A2`) | reject | 0.15 | 0.00 | 0.02 | the overnight drift has been flat since 2021 [f, NY Fed 2026]; costs |
| composite long, market hedged (`X2-02`) | reject | 0.05 | -0.8 | 0.02 | short SPY without interest on proceeds costs the T-bill rate |
| Timing credit spreads or credit factors (`X4-08`) | reject | 0.15 | +0.10 | 0.02 | most rules lag holding |
| Reversion of ETF premiums and discounts (`X4-20`) | reject | 0.15 | 0.00 | 0.02 | before costs only |
| Frog in the pan / trend clarity (`B15`) | reject | 0.20 | +0.00 | 0.02 | a 2006-2025 test shows the opposite sign; the fund that uses it lags by 3.6 points a year |
| commodity term-structure carry, and roll-optimised ETFs (`T06`) | reject | 0.20 | 0.05 | 0.02 | no tradable expression with ETFs |
| long large caps in the week of the monthly option expiry (incl. triple witching, VIX expiry) (`T14`) | reject | 0.10 | 0.05 | 0.02 | the single monthly expiry no longer exists as such |
| hold the market on the day before exchange holidays (`T18`) | reject | 0.10 | 0.05 | 0.02 | gone in large caps since the 1980s |
| Convertibles and convertible arbitrage by ETF (`X4-15`) | reject | 0.20 | active 0.00 | 0.02 | ETFs hold only the long side |
| hold equities in even weeks of the FOMC cycle (`T13`) | reject | 0.15 | beta | 0.01 | calendar pattern found after the fact |
| Free options-implied timing signals (SKEW, put-call, VIX9D/VIX, VVIX) (`W2-15`) | reject | 0.07 | -0.1 | 0.01 | the strong results used private data |
| Buy the premia in a wrapper (funds or ETFs) (`X1-03`) | reject | 0.30 | 0.15 | 0.01 | good funds cannot be bought at Alpaca, ETFs too young |
| Tax-exempt municipal spread (`X4-18`) | reject | 0.10 | 0.00 | 0.01 | mostly the price of a tax benefit |
| Variance risk premium as a predictor of equity returns (SPY in/out) (`W2-04`) | reject | 0.08 | +0.00 | 0.01 | dismissed by Goyal, Welch, Zafirov 2024 and lagged here |
| Spin-offs, splits, special dividends, dividend month, ex-dividend (`W4-08`) | reject | 0.15 | 0.10 | 0.01 | refined tests find nothing |
| Market-wide dividend-payment price pressure (something extra) (`W4-14`) | reject | 0.20 | +0.03 | 0.01 | dividend days: no available sample can decide it |
| Dividend and dividend-growth strategies (`X4-13`) | reject | 0.15 | active 0.00 | 0.01 | other factors under a new name |
| Filing-text change ("Lazy prices") and 13F copying (`W4-11`) | reject | 0.12 | 0.00 | 0.01 | faded after 2015 |
| all-time-high entry, wide trailing stop, single stocks (`X3c`) | reject | 0.35 | 0.40, mostly beta | 0.01 | about 650 holdings, undisclosed turnover fix, no clean data |
| Shorting both sides of leveraged/inverse ETF pairs (decay harvest) (`W2-12`) | reject | 0.15 | 0.00 | 0.01 | sign flips with ten minutes of delay; borrow unknown |
| ETF flow pressure and reversal (`W2-13`) | reject | 0.20 | 0.10 | 0.01 | no free flow data, no replication |
| long winners among coins (`T23`) | reject | 0.15 | 0.00 | 0.01 | costs, survivorship, no shorting |
| Insider purchases (Form 4) (`W4-05`) | reject | 0.10 | 0.05 | 0.01 | lives in small stocks; dead firms missing from free prices |
| Index additions, deletions, reconstitution flows (`W4-06`) | reject | 0.08 | 0.00 | 0.01 | index effect under 1% in the last decade |
| Timing between strategies; meta-portfolio drawdown stops (`W2-10`) | reject | 0.10 | -0.05 | 0.00 | strategy timing and drawdown stops have no support |
| Machine-learning composites of published signals (`W4-13`) | reject | 0.10 | 0.00 | 0.00 | needs a stock panel without survivor bias; costs |
| trade the last 30 minutes in the direction of the day (`T15`) | reject | 0.05 | -0.5 | 0.00 | 10% a year of cost against 6.9% gross |
| End-of-day momentum from hedging and leveraged-ETF rebalancing flows (`W2-11`) | reject | 0.05 | -0.6 | 0.00 | gross effect smaller than cost |
| Short interest (`W4-09`) | reject | 0.10 | 0.00 | 0.00 | five years of free data, no borrow |
| Customer-supplier and cross-stock lead-lag (`W4-12`) | reject | 0.05 | -0.05 | 0.00 | failed out of sample: 0.09% a month, t 0.3 |
| buy at the close, sell at the open (index ETFs, or a stock long-short) (`T16`) | reject | 0.02 | -0.4 | 0.00 | 500 trades a year; funds built on it closed |
| Dealer gamma and dark-pool indices (SqueezeMetrics GEX, DIX) (`W2-16`) | reject | 0.05 | 0.00 | 0.00 | volatility, not direction; vendor data |
| Day-end reversal, closing-order imbalance, last half hour (`A6`) | reject | 0.05 | below 0 | 0.00 | 3.6 bp a day gross against 20 bp cost |
