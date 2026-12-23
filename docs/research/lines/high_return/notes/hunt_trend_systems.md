# Hunt: published trend, momentum and relative-strength systems for single stocks (23 Dec 2026)

Nothing here was backtested or downloaded. Figures are the sources' own. Alpha Architect pages refused automated reading (403), so Gray and Vogel rest on third-party summaries.

## How these differ from what the desk ran

The desk's failed versions (3b, 3e) used stop-order entries, tight stops and high turnover; `tech_momentum` used stock-level trend filters and a day trigger; `risk_layer` added stops to momentum books (its "wide" stop, 10 daily standard deviations, about 15%, still cost 1.8 points a year); 3f ranked on returns and picked 5 names. What worked: plain monthly holding of the strongest names, and the trend filter on the whole index.

**Common to all tests below.** Signal on data through t-1, fill at the close of t (lag 1). 5 bp a side and double. Idle cash earns the T-bill rate. Universes: **U1** S&P 500 members as of date (2000-), **U2** Nasdaq-100 members (2007-), **U3** all common stocks with raw close above $10 and average daily dollar volume above $5m, delisted included (2011-, complete 2019-; before 2011 survivors only). Comparisons for each: plain 12-1 momentum with the same number of names, the index, the index with a 10-month filter, equal weight of the universe.

## S1. All-time-high trend following with a very wide trailing stop

Buy what makes a new high, keep it until it falls about ten daily ranges. The other side: holders who sell at the old high; the profit sits in a few very large winners.

**Sources.** Wilcox and Crittenden, "Does trend following work on stocks?", 2005 (not read directly). Zarattini, Pagani and Wilcox, "Does trend following still work on stocks?", 6 Jan 2025 version of part 1, read in full from text: [PDF](https://cdn.prod.website-files.com/6666e810f1ece690fd70bf82/688d233e0fe06c2b1af5e460_Does%20Trend%20Following%20Still%20Work%20on%20Stocks_ssrn-5084316_%20(2).pdf). All liquid US stocks 1950-2024 with delisted, over 66,000 trades, 0.50% round trip: win rate 44%, average trade 0.50R, under 7% of trades make all the profit; average trade 0.39R before 2005 and 0.31R after. Portfolio part, from summaries only ([Concretum](https://concretumgroup.com/does-trend-following-still-work-on-stocks/), [CXO](https://cxoadvisory.com/momentum-investing/all-time-high-trend-following)): Russell 3000, 1991-2024, CAGR 15.2% gross against 11.2% for the market, alpha 6.2%; not viable below $1m without a turnover control whose rule I did not see.

**Rule.** U3 with 42-day dollar volume. Entry: adjusted close at or above the highest adjusted close in the store (at least 2 years of history). Exit: close below the trailing stop, stop = ATH x (1 - ATR42/ATH)^10, ratcheting up only (formula recovered from PDF text; check the exponent when coding). Size at entry: 30% / (stock's 42-day annualised volatility x number of positions), gross cap 1.5 (paper: 2.0). Turnover control, **mine**: at most 40 positions, no resizing after entry; when more names signal than slots are free, take the highest 12-1 return. Grid: stop multiple 7, 10, 14.

**Data and period.** Daily OHLC. 2005-2026; 2019-2026 is the clean part. "All-time" means since 2000. Run also on U1 and U2.

**Expect.** Large caps will likely show much less than the paper; alpha in the paper's universe leans on small names. Fails through costs, cash after crashes, survivorship before 2019. Second version: high of the last 3 years; no new entries when the index is below its 200-day average.

**Desk record.** `idea_x3c`, never tested ("about 650 holdings, undisclosed turnover fix"). The 40-slot cap answers that.

## S2. Trend factor: learned combination of moving averages

Let a regression decide each month which horizons trend and which reverse, and buy the stocks with the best forecast. The other side: traders anchored on one horizon.

**Sources.** Han, Zhou and Zhu, "A trend factor", JFE 122(2), 2016 ([record](https://ideas.repec.org/a/eee/jfinec/v122y2016i2p352-375.html), abstract only): long-short quintiles, 1.63% a month 1930-2014, gross, Sharpe more than twice momentum's. Later check, one blog ([The Replication](https://thereplication.substack.com/p/i-replicated-a-famous-factor-paper)): 2015 to mid-2026, 0.17% a month, long leg about 9.4% a year against 6.1% for the short leg, no size floor. So most of the published edge is gone in that replication.

**Rule.** At each month end, per stock, eleven signals: mean price over 3, 5, 10, 20, 50, 100, 200, 400, 600, 800 and 1000 days divided by the current price. Cross-sectional regression of each month's return on the previous month-end signals; average the coefficients over the last 12 months; forecast = signals times averaged coefficients. Hold the top 50 of U3, equal weight, monthly. Run also top 50 of U1, top 10 of U2.

**Training version (one, pre-fixed).** Ridge regression on the same signals plus 1, 6 and 12-1 month return, 52-week-high distance and volume trend, expanding window, retrained yearly, target = cross-sectional return rank.

**Data and period.** Daily closes; signals need 4 years, so 2005-2026 (U1), 2015-2026 clean enough for U3.

**Expect.** Little over the index in large caps; possible gain in U3 before costs. Fails through turnover (mostly the short-horizon terms). Second version: drop the lags under 20 days, hold a name while it stays in the top 30%.

**Desk record.** Nothing learned on price signals has been tested.

## S3. CAN SLIM screen rebuilt on filings

Strong reported earnings and sales growth plus price strength near the high; the other side underreacts to accelerating fundamentals.

**Sources.** AAII live screens since 1998 ([AAII, 2023](https://www.aaii.com/journal/article/68036-a-tribute-to-william-o-neil-revisiting-the-can-slim-strategy), criteria and figures read): price return to May 2023, original 19.2% a year, 3rd Edition 15.4%, No Float 12.2%, S&P 500 5.7%. Monthly equal weight, gross. Holdings are few (June 2023: 0, 6 and 1 names). CXO's review of all AAII screens: 12.1% gross falls to 9.4% with 0.5% frictions, 1998-2018. Novy-Marx, "Fundamentally, momentum is fundamental momentum", NBER w20984, 2015 ([paper](https://www.nber.org/papers/w20984.ack), summary only): earnings surprises subsume price momentum, also in large caps.

**Rule.** U3, using only filings dated on or before t-1. All of: latest quarterly EPS at least 20% above the same quarter a year earlier; that growth higher than the previous quarter's; last two quarterly EPS positive; annual EPS up in each of the last 3 years and 3-year annual growth at least 25%; quarterly sales up at least 25% year on year; price at least 90% of the 52-week high; 52-week return in the top 20%. The estimate and institutional-ownership criteria are dropped (no data). Monthly, equal weight, at most 20 names by 52-week return, at most 10% each, rest in T-bills. Grid: growth threshold 20% or 25%.

**Variant B (fewer filters).** Top 30% by 12-1 momentum, then the 30 highest by the three-day market-adjusted return around the last results announcement (Novy-Marx's CAR3).

**Data and period.** Fundamentals from 2009, so about 2012-2026; CAR3 variant from 2005 (announcements since August 2004). Delisted prices partial before 2019.

**Expect.** 3 to 5 points over the index at best, high volatility. Fails through too few names passing and XBRL gaps. Second version: score and rank instead of pass/fail.

**Desk record.** No test has used the earnings data. `eq_composite` and `idea_quality_payout_mom` are value-quality composites, a different thing.

## S4. Absolute strength momentum

Buy only stocks whose 11-month return is high against history, not merely against today's other stocks; exposure falls by itself when nothing is strong.

**Sources.** Gulen and Petkova, "Absolute strength", working paper ([record](https://www.econbiz.de/Record/absolute-strength-exploring-momentum-in-stock-returns/10012937096), summaries only): 11-1-1 long-short, risk-adjusted 2.42% a month 1965-2014 and 1.55% 2000-2014, without momentum crashes. Cut-offs are percentiles of all past 11-month stock returns (one summary: 90th, about +60%). One third-party reading says the edge in mid and large caps comes mostly from the short leg.

**Rule.** Signal: return from t-252 to t-21. Cut-off: 90th percentile of all month-end observations of that return for eligible stocks from 2000 up to last month (first use 2003). Monthly: hold all U1 stocks above it, at most 50 (highest first), weight min(1/n, 1/30), rest T-bills. Grid: 80th or 90th percentile.

**Data and period.** 2003-2026 on U1; U2 and U3 too.

**Expect.** Near-momentum returns with a smaller 2009-type loss. Fails by sitting in cash through rebounds. Second version: idle cash into the index while it is above its 10-month average.

**Desk record.** Dual momentum applies absolute momentum to ETFs against T-bills; this is a stock-level historical hurdle, not tested.

## S5. Clenow, "Stocks on the Move", as written

Smooth, steep trends, sized by daily range, new buys only in a healthy market.

**Sources.** Clenow 2015, rules via [Koker](https://teddykoker.com/2019/05/momentum-strategy-from-stocks-on-the-move-in-python/) (book not read). [Quanterlab retest](https://quanterlab.com/research/clenow-s-stocks-on-the-move-tested-apart-ten-years-after-the-book) (first 100,000 characters read), S&P 500, 0.1% cost, a monthly inverse-volatility variant: 12.0% a year 2006-14 against SPY 7.7%; 7.5% 2015-25 against 13.4%; whole period 9.5% against 10.8%, Sharpe 0.57 against 0.61, worst fall -30% against -56%.

**Rule.** U1. Score: annualised slope of a regression of log price on time over 90 days, times R-squared. Excluded: below the 100-day average, or a one-day gap over 15% in 90 days. Weekly: sell names outside the top 20% or failing a filter; buy from the top down while cash lasts, only if the index is above its 200-day average. Shares = 0.001 x equity / ATR20. Resize fortnightly. No forced sale on the index filter. Grid: window 90 or 125 days. U2 as a second run.

**Data and period.** 2001-2026, daily OHLC.

**Expect.** About index return with smaller falls; the retest says stock picking added -0.3 points a year and the index rule helped mainly in 2008. Second version: monthly, top 20, 1.3 times exposure when the index is above its average.

**Desk record.** 3f ranked on returns, 5 to 20 names; `tech_momentum` needed three time frames. Regression-times-fit ranking with range sizing is not in the knowledge base.

## S6. Quantitative Momentum (frog in the pan), two-stage and quarterly

Among the strongest names keep those that rose in many small steps; investors notice slow information late.

**Sources.** Gray and Vogel, 2016, summaries ([Novel Investor](https://novelinvestor.com/notes/quantitative-momentum-by-wesley-gray-jack-vogel/)): about 15.8% a year against 13.5% generic momentum and 9.9% S&P 500, gross; period not confirmed. Da, Gurun and Warachka, RFS 2014. Live fund QMOM since 2015 trails MTUM (one aggregator: 11.4% a year, worst fall -39%).

**Rule.** U3 limited to the 1,500 most traded. Top decile of 12-2 return; of those the 50 with the lowest ID = sign(12-2 return) x (share of down days - share of up days). Equal weight; rebalance at the end of February, May, August, November. Grid: 30 or 50 names. U1 run: 25 names.

**Data and period.** 2001-2026 (U1), 2012-2026 (U3).

**Expect.** Momentum-like, about 1-2 points over plain momentum if the source holds. Fails as QMOM did. Second version: add the S1 market rule.

**Desk record.** 3f ranked on continuity alone, monthly (Nasdaq-100 information ratio +0.29 against +0.22 for 12-1); `idea_b15` notes a 2006-2025 test with the opposite sign. The two-stage, quarterly, 50-name form is untested.

## Optional dial for any of the above (mine, not a system)

Exposure = share of U1 members above their own 200-day average, floored at 0 below 30% and full above 60%. Compare with the index 10-month filter. `idea_hb_breadth_dial` is untested; the evidence is mostly anecdote.

## Ranking

1. S1 all-time-high trend (different mechanism, long data with delisted, never tested).
2. S2 trend factor with the ridge version (the owner's training idea; decay reported).
3. S3 earnings-confirmed (first use of the earnings data; short sample).
4. S4 absolute strength (cheap to code).
5. S5 Clenow (well specified; independent retest is lukewarm).
6. S6 frog in the pan (closest to what was run).
