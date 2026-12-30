# Area `literature`: ideas from the published work (26 Dec 2026)

Status of every entry: **idea**. Nothing was screened or computed here. Sources are public pages only.

## How to read the sources

No source was read cover to cover. The marks say how far the reading went:

- **[text]**: PDF text extracted, abstract and the passages on size, costs and sample read.
- **[abs]**: abstract or publisher page only.
- **[sum]**: search-result summary only. Figures with this mark are **unverified**.
- **[mem]**: from memory, not checked.

Sizes are the authors' figures, mostly long and short, often gross. They are not forecasts for the owner.

## What I learned (read first)

1. **The two reference points are harsh.** Chen and Velikov [text] (FEDS 2020-039): net of effective spreads and publication decay the
   average stock anomaly earns about 8 bp a month, the strongest 10 to 20 bp after data-mining adjustment
   ([paper](https://www.federalreserve.gov/econres/feds/files/2020039pap.pdf)). Azevedo, Hoegner, Velikov [text]: machine-learning
   books lose about 57% of their return to costs, decay and the modern era; the best (LSTM) keeps a net Sharpe near 0.84
   ([summary](https://quantpedia.com/the-expected-returns-of-machine-learning-strategies/)).
2. **What still looks reachable is flows and calendars on liquid funds, and risk control.** Stock news drift is gone in large names
   (Martineau [text]: no post-earnings drift in large stocks since 2006; Greenwood and Sammon [sum]: index-addition jump near 1%).
3. **Several attractive papers were already tested by the desk. Do not re-screen them:** 60/40 rebalancing front-run
   (Harvey, Mazzoleni, Melone [text], Sharpe above 1 published; `stockbond_flow` -0.05 in the locked years); intramonth momentum
   (Nathan, Suominen, Tasa; `loser_eom` net negative); four short-term signals with a holding band (Blitz and others,
   [sum](https://rpc.cfainstitute.org/research/financial-analysts-journal/2023/beyond-fama-french-factors-alpha-from-short-term-signals);
   `short_term_mix`); all-time-high trend (Zarattini, Pagani, Wilcox [text]; `ath_trend`); trend factor (`trend_factor`);
   low-turnover reversal (`reversal_lowturn`); chart and price-path networks (`chart_patterns`, `path_shape`); industry trend
   (`ind_trend`); newsy months (events `ev25`).

## Ranked table (prior that the effect is real AND capturable by this owner)

| # | Id | Idea | Prior | Screen in | Data in store? |
|---|---|---|---|---|---|
| 1 | LT01 | Announcement premium only early in the earnings season | medium-high | events | yes (survivor and date limits) |
| 2 | LT02 | Market days with large dividend payments | medium | events | partly: check payment dates |
| 3 | LT03 | Volatility targeting only in extreme volatility states | medium (risk) | etf_allocation / portfolio | yes |
| 4 | LT04 | Managed-futures funds as a ready-made crisis sleeve | medium (risk) | etf_allocation | check which funds |
| 5 | LT05 | Trend filter that acts only when unemployment also turns | medium (risk) | etf_allocation / portfolio | yes |
| 6 | LT06 | Factor weights that fall with market volatility | medium | portfolio | yes |
| 7 | LT07 | Coin trend as an ensemble of breakouts over the 20 largest coins | medium | crypto (programme first) | yes |
| 8 | LT08 | Momentum turnover placed around the month-end selling window | medium-low | portfolio / us_stocks | yes |
| 9 | LT09 | Sector-fund version of the intramonth momentum cycle | medium-low | etf_allocation | yes |
| 10 | LT10 | S&P 500 additions split: direct against migration from the S&P 400 | medium-low | events | yes |
| 11 | LT11 | "Best ideas" from 13F | medium-low | us_stocks | yes (third-party build) |
| 12 | LT12 | Opportunistic insiders, routine ones removed | medium-low | us_stocks / events | yes |
| 13 | LT13 | Smooth winners against jumpy winners (frog in the pan) | medium-low | us_stocks | yes |
| 14 | LT14 | Same-weekday momentum | medium-low | us_stocks | yes |
| 15 | LT15 | Cost-aware learner that outputs holdings directly | medium-low | us_stocks | yes |
| 16 | LT16 | Network momentum across funds (graph learning) | medium-low | etf_allocation | yes |
| 17 | LT17 | Crypto trend factor learned from many indicators (CTREND) | medium-low | crypto (programme) | partly |
| 18 | LT18 | Peer momentum from text-based industries | medium-low | us_stocks | **no** |
| 19 | LT19 | Changes in 10-K wording ("lazy prices") | medium-low | us_stocks | **no** |
| 20 | LT20 | Macro momentum across asset funds | medium-low | etf_allocation | mostly |
| 21 | LT21 | Daily-input network on the last 60 days, large stocks | low | us_stocks | yes |
| 22 | LT22 | Language-model news score as an avoid list | low for returns | events | **no** |
| 23 | LT23 | FOMC cycle: hold in even weeks | low | events | yes |
| 24 | LT24 | High beta on announcement days | low | events | yes |
| 25 | LT25 | Preferred shares on the ex-dividend day | low | events | **no** (check) |
| 26 | LT26 | Coins: price against new addresses | low | crypto | **no** |
| 27 | LT27 | Buying month-end forced-sale losers back | low | events | yes |

## Entries (in rank order)

### LT01: announcement premium only in the early weeks of a season            status: idea
- Group:        event, risk premium
- Thesis:       Only roughly the first half of firms to report each quarter earns the announcement premium; early reports teach the market about the common earnings factor.
- Edge:         Pay for carrying news risk when uncertainty is being resolved; the other side sells before the report. Stops if early reporters are crowded.
- Evidence:     Gutierrez and Pfiffer, "The Earnings Announcement Premium across an Earnings Season", working paper, 31 Aug 2024 [text; URL not recorded]: 0.42% a week for early reporters, 1995 to 2022, both halves, also for on-time announcers; nothing for late ones. Not peer reviewed as far as seen; no cost figure read.
- Instruments:  10 to 30 stocks expected to report in weeks 1 to 3 of a season, held the report week, long only; four busy spells a year, many orders in each.
- Data:         `ext/sec_fundamentals` earnings calendar and 8-K 2.02, `us_panel` 2016 to 2021.
- Screen (fix first): a) expected reporters in weeks 1 to 3; b) the same, S&P 500 only; c) late reporters as the control. Against the size group and the same beta.
- Versus dropped: `ev07` (all announcers, around the day: nothing) and `pre_announce` (volume bunching, held a month) did not split by place in the season. The paper is also cited against `pre_announce`.
- Next step:    events area.

### LT02: market days with large dividend payments            status: idea
- Group:        flow, calendar
- Thesis:       Dividend cash is reinvested on the payment day and lifts the whole market.
- Edge:         Uninformed buying known weeks ahead; others do not supply enough shares. Stops if pre-positioned away.
- Evidence:     Hartzmark and Solomon, "Market-Wide Predictable Price Pressure", AER 2025 ([page](https://www.aeaweb.org/doi/10.1257/aer.20231725), [NBER 30688](https://nber.org/papers/w30688), refused automated reading) [sum]: about 13 bp on the 5 largest payment days of a year, 5 bp on the top 50, strongest in the first quarter. After publication: not seen.
- Instruments:  SPY (or a leveraged fund) bought at the close before, sold at the close; up to 50 days a year. Small per trade: cost about 2 to 4 bp a round trip.
- Data:         Needs aggregate dividends by **payment** date. Check the action feed; if only ex-dates, dates are not enough.
- Screen:       a) top 50 days of the year ranked with announced dividends; b) top 20; c) first quarter only.
- Versus dropped: `idea_w4_14` was rejected from a reading of the literature, never tested; the journal version is new. `ev11` was single-stock dividend months.
- Next step:    events area; best as a layer on a held index.

### LT03: volatility targeting only in extreme states            status: idea
- Group:        volatility, drawdown control
- Thesis:       Cut exposure only when volatility is in its top state and add only in its bottom state; leave it alone otherwise.
- Edge:         Volatility clusters, and high-volatility states go with poor returns; the middle states carry no information and only cost turnover.
- Evidence:     Bongaerts, Kang, van Dijk, "Conditional Volatility Targeting", Financial Analysts Journal 2020 ([page](https://rpc.cfainstitute.org/research/financial-analysts-journal/2020/conditional-volatility-targeting)) [sum]: largest loss smaller by 6.6% on average across equity markets; plain targeting made it deeper in four of them.
- Instruments:  SPY or QQQ against T-bills, checked daily, a few changes a year; the upper leg needs a leveraged fund.
- Data:         daily fund and index data; 54 indices for replication.
- Screen:       a) top fifth of trailing volatility: half exposure; b) plus bottom fifth: 1.5 times; c) a) on foreign indices.
- Versus dropped: `EA02`, `EA19`, `pf_vol_size` scaled continuously. This changes exposure only in the tails. Same family: expect a small gain.
- Next step:    etf_allocation or portfolio; the yardstick is the same average exposure.

### LT04: managed-futures funds as a ready-made crisis sleeve            status: idea
- Group:        allocation, trend across assets
- Thesis:       A long-and-short futures trend fund earns in long falls, which a long-only rotation cannot.
- Edge:         Trend premium including shorts, which the owner cannot build himself. Stops in choppy years (the 2010s were weak).
- Evidence:     Time-series momentum, Moskowitz, Ooi, Pedersen 2012 [mem]; `aqr_tsmom` in the store. Fund-market facts [sum] ([Morningstar](https://www.morningstar.com/funds/managed-futures-open-new-frontier-etfs)). No study of the funds after costs read.
- Instruments:  one or two listed managed-futures funds (DBMF, KMLM, CTA; [mem]) at 10 to 20% of the book, rebalanced monthly. PRIIPs may block US funds for a German retail account: same caveat as for all US funds.
- Data:         funds are young (from about 2019), so development to 2021 is too short; use `aqr_tsmom` gross less fees as the long proxy.
- Screen:       a) 60/40 against 50/30/20 with the factor proxy; b) the EA36 book with 15% of it; c) none.
- Versus dropped: the etf_allocation agent listed "managed-futures funds as a sixth hedge" as untried (too young).
- Next step:    etf_allocation; an allocation question, not a search for alpha.

### LT05: trend filter gated by unemployment            status: idea
- Group:        market timing, drawdown control
- Thesis:       Leave the market below its 10-month average only if unemployment is also above its 12-month average.
- Edge:         Removes most whipsaws of the price filter outside recessions. Stops on fast crashes without recession.
- Evidence:     "Growth-trend timing"; CXO Advisory test [sum] ([page](https://www.cxoadvisory.com/economic-indicators/combine-market-trend-and-economic-trend-signals/)): 10.7% against 10.0% a year, 1948 to 2019; Newfound [sum] ([note](https://blog.thinknewfound.com/2019/11/global-growth-trend-timing/)): mixed across countries, lags between recessions, data react slowly. Practitioner work, not peer reviewed.
- Instruments:  SPY or bills, decided monthly; trades rarely (the owner dislikes that), so use as the gate of another book.
- Data:         first-release unemployment (`load_first_release`, calendars sheet), index from 1928 or 1955.
- Screen:       a) price and unemployment both; b) plain 10-month filter as control; c) as the gate of the momentum book.
- Versus dropped: `EA06`, `EA24`, `EA27` used market signals; none used the labour market. `pf_trend_out` cost 1.7 points a year; the gate is meant to remove that cost.
- Next step:    etf_allocation or portfolio. Few independent episodes: low power.

### LT06: factor weights that fall with market volatility            status: idea
- Group:        allocation, volatility
- Thesis:       In a mix of factors, lower each weight as market volatility rises, more for the factors whose payoff suffers in turmoil.
- Edge:         Risk and reward of factors do not move together.
- Evidence:     DeMiguel, Martin-Utrera, Uppal, "A Multifactor Perspective on Volatility-Managed Portfolios", Journal of Finance 79(6), 2024 ([open copy](https://lbsresearch.london.edu/id/eprint/3716)) [sum]: net-of-cost, out-of-sample Sharpe about 13% above the unconditional multifactor book. Long and short factors.
- Instruments:  the sleeves the owner would hold (momentum book, calm half, reversal, coins), monthly.
- Data:         desk records and published factors.
- Screen:       a) one coefficient per sleeve, estimated walk-forward (the owner likes adaptive parameters); b) one common coefficient; c) fixed weights.
- Versus dropped: `pf_vol_size` sized the **whole** book and found nothing at equal exposure. Sleeve-specific response is what the paper says matters. Cederburg and others and Barroso and Detzel [sum] speak against single-factor versions.
- Next step:    portfolio area. Expect little with only three or four sleeves.

### LT07: coin trend, ensemble of breakouts on the largest coins            status: idea
- Group:        trend, volatility sizing
- Thesis:       Average many Donchian breakout speeds (5 to 360 days), size by volatility, rotate among the 20 most liquid coins.
- Edge:         Slow capital and attention in coins. Stops if coins mature into equity-like behaviour.
- Evidence:     Zarattini, Pagani, Barbon, "Catching Crypto Trends", SFI Research Paper 25-80, 2025 ([page](https://abarbon.com/papers/catching-crypto-trends)) [sum]: net Sharpe above 1.5, about 11% alpha over Bitcoin, 2015 to early 2025; costs 10 to 50 bp. Survivorship treatment not verified.
- Instruments:  spot, daily check; Alpaca's coin list is much narrower than 20 liquid names and fees are higher than assumed.
- Data:         Binance daily with delisted pairs; development to 2024 only.
- Screen:       a) BTC and ETH only; b) the Alpaca-tradable list; c) top 20 with dead coins.
- Versus dropped: `co06`, `co07`, `co09` did not use a speed ensemble; the running programme has a trend family. **Check against that freeze before anything.**
- Next step:    the lead decides; crypto_other may not touch the programme.

### LT08: placing momentum trades around the month-end selling window            status: idea
- Group:        execution timing, calendar
- Thesis:       Past losers are sold in the days before month-end (six sessions from T-9; the end near T-4 is from a summary), when winners beat losers most.
- Edge:         Funds raise cash for month-end payments and sell losers first. The window moves with settlement (T+1 since May 2024).
- Evidence:     Nathan, Suominen, Tasa, "The Intramonth Momentum Cycle", 2026, internet appendix [text] ([PDF](https://danielrnathan.com/assets/pdf/The_Intramonth_Momentum_Cycle_Appendix.pdf)); also in S&P 500 stocks, 19 markets. Etula, Rinne, Suominen, Vaittinen, "Dash for Cash", RFS 2020 [text] ([draft](https://www.aalto.fi/sites/g/files/flghsv161/files/2021-03/dashforcashpaper_final_complete.pdf)).
- Instruments:  no new trades: only choose the day on which the owner's momentum book sells and buys.
- Data:         `us_panel`, desk momentum books.
- Screen:       a) rebalance at T-10 (drop losers before the window); b) at T-3 (buy after it); c) month end as now.
- Versus dropped: `loser_eom` shorted the losers and costs took it; `x_momentum_rebalance_timing` should be read first (it may already answer this: not opened).
- Next step:    portfolio or us_stocks, only after reading that record.

### LT09: sector funds in the intramonth momentum cycle            status: idea
- Group:        momentum, calendar, funds
- Thesis:       The same month-end selling hits weak sectors; hold strong against weak sector funds only in that window.
- Edge:         As LT08, in liquid funds with low cost.
- Evidence:     Quantpedia, "Sectoral Intramonth Momentum Cycle", 2026 [sum] ([page](https://quantpedia.com/sectoral-intramonth-momentum-cycle/)); no figures read. Practitioner backtest: weak.
- Instruments:  2 to 4 sector funds, about 12 short holds a year.
- Data:         `ext/etf_daily`, sectors from 1999.
- Screen:       a) top 3 sectors T-9 to T-4 against SPY; b) without the bottom 3 (long only); c) French industries from 1926.
- Versus dropped: `EA14`, `EA25` were plain weekly or monthly rotation without the window.
- Next step:    etf_allocation. Cheap to check.

### LT10: index additions, direct against migration            status: idea
- Group:        event, forced flow
- Thesis:       A stock moving from the S&P 400 to the 500 is sold by one set of funds as another buys; a direct addition is only bought.
- Edge:         Index funds must trade on the effective day.
- Evidence:     Greenwood and Sammon, "The Disappearing Index Effect", Journal of Finance 2025 ([NBER 30748](https://www.nber.org/system/files/working_papers/w30748/w30748.pdf)) [sum]: the average addition jump fell to about 0.8%; in the 2010s direct additions about +2 to +5%, migrations about -2% (versions differ).
- Instruments:  direct additions only, announcement close plus one day to effective day; few a year.
- Data:         S&P 400, 500, 600 membership, announcement dates (rule-based for many: check).
- Screen:       a) direct additions, lag 1; b) migrations as control; c) S&P 600 and 400 direct additions.
- Versus dropped: `ev24` pooled all S&P 500 additions (+90 bp, t 0.9). The split is new. Much of the move happens overnight after the announcement.
- Next step:    events area.

### LT11: "best ideas" of fund managers from 13F            status: idea
- Group:        holdings-based selection
- Thesis:       A manager's largest conviction position beats the market and his other holdings.
- Edge:         Skill diluted by diversification needs; the copier takes only the concentrated part.
- Evidence:     Anton, Cohen, Polk, "Best Ideas", draft of April 2021 [text] ([PDF](https://personal.lse.ac.uk/polk/research/BestIdeas.pdf)): 2.8 to 4.5% a year, 6-factor alpha 0.37% a month from 1983; stronger in illiquid names; no costs; 45-day filing delay is a further loss.
- Instruments:  20 to 40 names, quarterly (rare), long only.
- Data:         `ext/sec_13f` 2013 on (third-party, stale).
- Screen:       a) largest overweight against market weight per manager, concentrated managers only; b) names that are the best idea of several; c) all holdings as control.
- Versus dropped: `US09` counted managers (breadth); `idea_w4_11` rejected copying from a reading. Neither weighted conviction.
- Next step:    us_stocks.

### LT12: opportunistic insiders only            status: idea
- Group:        information, insiders
- Thesis:       Insiders who trade in the same month every year say nothing; the others predict returns.
- Edge:         Private information; the market does not separate the two.
- Evidence:     Cohen, Malloy, Pomorski, "Decoding Inside Information" ([NBER 16454](https://www.nber.org/papers/w16454.pdf)) [sum]: about 0.82% a month value weighted for opportunistic trades, nothing for routine. No replication after 2015 found. A warning: Zhao 2026 ([arXiv 2602.06198](https://arxiv.org/abs/2602.06198)) [text]: in microcaps the reaction is in the first 2 to 3 days, no alpha from day 2.
- Instruments:  monthly book of opportunistic buys, liquid names.
- Data:         `ext/sec_insider_trading` 2006 on (needs three years of history per insider).
- Screen:       a) opportunistic purchases held 1 month; b) 6 months; c) routine purchases as control.
- Versus dropped: `ev02`, `US08` counted clusters and dollars; neither removed routine traders. Prior stays low because `ev02` found nothing.
- Next step:    us_stocks or events.

### LT13: smooth against jumpy winners (information discreteness)            status: idea
- Group:        momentum refinement
- Thesis:       Winners that rose in many small steps keep winning; winners made by a few jumps do not.
- Edge:         Limited attention to gradual news.
- Evidence:     Da, Gurun, Warachka, "Frog in the Pan", RFS 2014 [sum] ([summary](https://alphaarchitect.com/2015/11/23/frog-in-the-pan-identifying-the-highest-quality-momentum-stocks/)): 6-month momentum 5.9% for continuous, -2.1% for discrete paths (long and short, gross). A recent international test is reported as supporting it [sum, not identified].
- Instruments:  the existing momentum book with one extra filter, monthly.
- Data:         daily panel.
- Screen:       a) top momentum fifth, smoother half; b) jumpier half as control; c) on the Nasdaq-100 book.
- Versus dropped: `US06` (residual momentum) and `US14` changed the risk measure, not the path shape.
- Next step:    us_stocks. Check it is not only a low-volatility sort (trap list).

### LT14: same-weekday momentum            status: idea
- Group:        momentum, seasonality with a stated cause
- Thesis:       Much of momentum is returns repeating on the same weekday, because institutions trade on weekly routines.
- Edge:         Persistent fund-flow timing.
- Evidence:     Da and Zhang, "Same-Weekday Momentum", draft Nov 2026 [text] ([PDF](https://academicweb.nd.edu/~zda/Same_Weekday_Momentum.pdf)): 72% of momentum is same-weekday; decile spreads 1.1 to 1.9% a month (2000 to 2011 comparison). Net of costs not read; recent years not separated by me.
- Instruments:  trading it directly turns over daily (too dear); use as a weekday-weighted momentum score, monthly, or as a timing hint.
- Data:         daily panel.
- Screen:       a) rank on same-weekday component, monthly; b) the other-weekday component; c) plain 12-1.
- Versus dropped: `same_month_stocks` is calendar month; IN05 split night against session. Neither is weekday.
- Next step:    us_stocks.

### LT15: cost-aware learner that outputs holdings            status: idea
- Group:        machine learning
- Thesis:       Train on the net-of-cost portfolio return itself (with trading in the objective), not on next-month returns.
- Edge:         Ordinary networks chase fast signals in small stocks that costs destroy; learning the trade avoids that.
- Evidence:     Jensen, Kelly, Malamud, Pedersen, "Machine Learning and the Implementable Efficient Frontier", 2022 draft [text] (SSRN 4187217); Azevedo, Hoegner, Velikov [text] (above): holding-period and turnover rules cut costs 46 to 77%. Sizes are for institutions.
- Instruments:  30 to 50 large stocks, monthly, partial trading towards the target.
- Data:         `us_panel`, `sec_fundamentals`; short since 2016 for a learner, S&P 500 from 2005 survivors.
- Screen:       a) linear weights on 10 characteristics with a turnover penalty, walk-forward; b) small network, same inputs; c) equal-weight momentum plus quality as the plain version.
- Versus dropped: `path_shape`, `learned_weights`, IN03 predicted returns; none put costs into the objective. Desk lesson 5: complexity has not paid.
- Next step:    us_stocks, only if the owner asks for a network; the linear version first.

### LT16: network momentum across funds            status: idea
- Group:        momentum spillover, machine learning
- Thesis:       Assets lead each other; a learned graph over assets passes a neighbour's trend to an asset.
- Edge:         Slow diffusion between markets.
- Evidence:     Pu, Roberts, Dong, Zohren, "Network Momentum across Asset Classes", [arXiv 2308.11294](https://arxiv.org/abs/2308.11294) [sum]: Sharpe 1.5, 2000 to 2022, 64 futures, long and short, volatility scaled; costs not verified. Follow-up [arXiv 2501.07135](https://arxiv.org/html/2501.07135v1) [sum].
- Instruments:  long-only tilt over 20 to 40 liquid funds, weekly.
- Data:         `etf_daily`, `futures_proxies` for the long check.
- Screen:       a) correlation-lag graph, linear; b) learned graph as published; c) own trend only.
- Versus dropped: `EA38` showed one rule does not carry to other pairs; this learns who leads whom. Beware: long-only takes away much of the published figure.
- Next step:    etf_allocation.

### LT17: CTREND, a learned trend factor for coins            status: idea
- Group:        trend, machine learning, cross-section
- Thesis:       Many price and volume indicators combined forecast coins better than past return.
- Edge:         As LT07, across coins.
- Evidence:     Fieberg and others, "A Trend Factor for the Cross Section of Cryptocurrency Returns", JFQA (online 2025) ([page](https://www.cambridge.org/core/product/4C1509ACBA33D5DCAF0AC24379148178)) [sum]: survives costs, holds in big liquid coins, over 3,000 coins, long and short. A re-examination exists ([arXiv 2611.01951](https://arxiv.org/abs/2611.01951)), content **not read**: read it first.
- Instruments:  weekly, long top fifth of liquid coins only; Alpaca list is small.
- Data:         Binance daily; market caps partly missing.
- Screen:       a) linear combination, liquid coins; b) Alpaca list; c) plain 2-week momentum (Borri and others [text] find it significant).
- Versus dropped: `co07` compared BTC with ten others; no cross-section of this kind. Programme overlap: lead decides.
- Next step:    crypto, after the programme's results.

### LT18: momentum of text-based peers            status: idea (needs data)
- Group:        lead-lag, economic links
- Thesis:       News at little-watched peers (found from 10-K product text) reaches a firm's price late.
- Edge:         Attention limits.
- Evidence:     Hoberg and Phillips, "Text-Based Industry Momentum", JFQA 2018 ([page](https://www.cambridge.org/core/journals/journal-of-financial-and-quantitative-analysis/article/textbased-industry-momentum/6E04891A7AD30C24C21CBDE37EC06BF4)) [sum]: stronger than own momentum. A 2024 variant reports Sharpe 0.85 against 0.55 for industry momentum, 2013 to 2022 ([Springer](https://link.springer.com/article/10.1007/s11408-024-00455-4)) [sum].
- Instruments:  monthly, long side.
- Data:         **not in store**: the authors publish peer files (free download, not fetched; terms unchecked).
- Screen:       a) peers' last-month return; b) 12-month; c) SIC industry as control.
- Versus dropped: `ev13` and sector-relative rules used industry codes; the paper says those carry little.
- Next step:    us_stocks once the file is approved.

### LT19: changes in filing wording            status: idea (needs data)
- Group:        text, avoid list
- Thesis:       Firms that change their 10-K or 10-Q wording do badly later.
- Edge:         Few readers compare filings.
- Evidence:     Cohen, Malloy, Nguyen, "Lazy Prices", Journal of Finance 2020 ([NBER 25084](https://www.nber.org/papers/w25084)) [sum]: up to 188 bp a month alpha long and short, 1995 to 2014. **No post-publication check found.**
- Instruments:  "do not hold changers" in any stock book; quarterly.
- Data:         **filing text not in store** (free at the SEC; a sizeable download).
- Screen:       a) similarity bottom fifth as avoid list; b) risk-factor section only; c) none.
- Versus dropped: `idea_w4_11` rejected from a reading, never tested.
- Next step:    needs the lead's decision on the download.

### LT20: macro momentum across asset funds            status: idea
- Group:        macro, allocation
- Thesis:       Improving or worsening growth, inflation, policy and risk appetite keep their direction; hold assets that gain from it.
- Edge:         Slow reaction to macro trends.
- Evidence:     AQR, "A Half Century of Macro Momentum" [mem, not opened]. A cross-country macro-momentum paper reports Sharpe 0.87 [sum] ([PDF](https://pure-oai.bham.ac.uk/ws/files/235170529/1-s2.0-S1042443124000404-main.pdf)).
- Instruments:  5 to 7 funds, monthly.
- Data:         FRED, first-release values, policy rates.
- Screen:       a) four macro signals, sign only; b) combined with price trend; c) price trend only.
- Versus dropped: `EA16`, `EA24` used one series each.
- Next step:    etf_allocation. Revisions are the trap.

### LT21: network on daily history for large stocks            status: idea
- Group:        machine learning
- Thesis:       The last 60 days at daily resolution carry information a monthly price path misses.
- Edge:         Unclear; predictive only, as the authors say.
- Evidence:     Sumani and others, "APS", [arXiv 2612.31420](https://arxiv.org/abs/2612.31420), Dec 2026 [text]: convolutional-recurrent net, large US stocks, 1.4 to 2.9% a month long and short, significant in the largest third, net of 10 bp; turnover 285% a month. Preprint, one three-seed ensemble. Liu and Zheng ("Do candlestick charts suffice?", China A shares [text]) point the same way.
- Instruments:  monthly long-only book.
- Data:         daily panel 2016 on; too short to train on much.
- Screen:       a) published inputs, small net; b) ridge on 69 path features; c) 12-1 momentum.
- Versus dropped: `path_shape` (monthly shape) and `chart_patterns` failed; the daily input is the only new part. Low prior.
- Next step:    us_stocks, last of the learners.

### LT22: news score from a language model as an avoid list            status: idea (needs data)
- Group:        news, machine learning
- Thesis:       A model's reading of headlines predicts the drift over one to two days, most after bad news in small stocks.
- Edge:         Costly information processing. Fading as such models spread.
- Evidence:     Lopez-Lira and Tang, [arXiv 2304.07619v6](https://arxiv.org/abs/2304.07619) (Oct 2025) [text]: 34 bp a day long and short before costs, feasible only at very low cost; no drift in large stocks after bad news; Sharpe 6.5 (late 2021), 3.7 (2022), 2.3 (2023), 1.2 (early 2024).
- Instruments:  only "do not buy today" in a small-stock book.
- Data:         **headlines not in store** (the broker has a news feed [mem]: needs key and the owner's yes).
- Screen:       needs dated headlines after the model's training cut; development must end 2021 here, which conflicts with the cut: **the desk's lock rules make this hard to test**.
- Versus dropped: nothing like it screened.
- Next step:    owner question, not a screen.

### LT23: FOMC cycle, even weeks            status: idea
- Group:        calendar with a stated cause
- Thesis:       The equity premium is earned in weeks 0, 2, 4, 6 after a Fed meeting.
- Edge:         Fed news and leaks in a two-week rhythm.
- Evidence:     Cieslak, Morse, Vissing-Jorgensen, "Stock Returns over the FOMC Cycle", Journal of Finance 2019 ([draft](https://stern.nyu.edu/sites/default/files/assets/documents/cycle_paper_cieslak_morse_vissingjorgensen.pdf)) [sum]: about 12 bp a day more in even weeks since 1994; held in 2014 to 2016. Nothing later found.
- Instruments:  SPY or bills, about 16 round trips a year.
- Data:         `load_events` FOMC dates, SPY.
- Screen:       a) even weeks only, 2017 to 2021 (after publication); b) week 0 only; c) 1994 to 2016 to reproduce.
- Versus dropped: `x_fomc_days`, IN18 and `co16` looked at the day, not the cycle.
- Next step:    events. One-hour check.

### LT24: high beta on announcement days            status: idea
- Group:        risk premium, calendar
- Thesis:       The market premium, and pay for beta, arrive on CPI, jobs and FOMC days.
- Edge:         Pay for bearing macro news risk.
- Evidence:     Savor and Wilson, "Asset Pricing: A Tale of Two Days", JFE 2014 ([draft](https://faculty.wharton.upenn.edu/wp-content/uploads/2013/06/draft20130612pp-full.pdf)) [sum]: 11.4 bp on announcement days against 1.1, 1958 to 2009. A later critique says the fit comes from high realised returns [sum].
- Instruments:  QQQ, a high-beta fund or 2x fund on those days.
- Data:         calendars, funds.
- Screen:       a) high-beta minus low-beta fund on the days; b) 2x SPY on the days; c) other days.
- Versus dropped: `x_macro_release_days` (SPY 2010-21: jobs 12 bp t 0.7, CPI -2 bp) and `idea_t12` speak against. Only the beta spread is new.
- Next step:    events, low priority.

### LT25: preferred shares on the ex-dividend day            status: idea (needs data)
- Group:        dividend, niche
- Thesis:       Preferred shares fall by less than the dividend on the ex-day.
- Edge:         Tax clienteles and thin trading; capacity too small for funds.
- Evidence:     Stickel 1991, JFQA ([page](https://econpapers.repec.org/RePEc:cup:jfinqa:v:26:y:1991:i:01:p:45-61_00)) [sum]: positive abnormal ex-day returns. Old; a 2020 student thesis finds change after the 2017 tax law [sum]. German withholding tax on the dividend would likely eat it.
- Instruments:  single preferreds, buy the day before, sell on the day.
- Data:         **single preferred shares probably not in the store** (check the panel).
- Screen:       a) liquid preferreds; b) baby bonds; c) PFF as control.
- Versus dropped: `idea_x4_14` was preferred funds held.
- Next step:    none without data.

### LT26: coins, price against new addresses            status: idea (needs data)
- Group:        value
- Thesis:       Coins cheap against network growth do better.
- Edge:         Slow pricing of adoption.
- Evidence:     Borri, Liu, Tsyvinski, Wu, "Cryptocurrency as an Investable Asset Class", Feb 2026 [text] ([arXiv 2510.14435](https://arxiv.org/html/2510.14435v4)): size, 2-week momentum and price-to-new-address sorts significant, long and short.
- Instruments:  weekly, long side.
- Data:         **chain data not in store** (as `co35`).
- Screen:       as `co35`, cross-section form.
- Versus dropped: `co35` is the same idea for BTC and ETH over time.
- Next step:    crypto, only with data.

### LT27: buying back month-end forced-sale losers            status: idea
- Group:        reversal, calendar
- Thesis:       Losers pushed down before month-end recover in the turn of the month.
- Edge:         Price pressure from cash raising.
- Evidence:     the appendix in LT08, Table IA.5 [text]: the recovery is partial and in the cap-weighted turn-of-month window +9 bp, not significant (+23 bp unweighted). **The paper itself points to little.**
- Instruments:  10 losers, held T-3 to T+3, 12 times a year.
- Data:         daily panel.
- Screen:       a) heaviest-sold losers; b) all losers; c) index.
- Versus dropped: the long-side mirror of `loser_eom`.
- Next step:    only if LT08 shows the window in our data.

## Looked up and not passed on

- Post-earnings drift: Martineau, "Rest in Peace Post-Earnings Announcement Drift" [text]; agrees with `ev05`.
- "Virtue of complexity" market timing (Kelly, Malamud, Zhou): Nagel 2025 [sum] shows it is volatility-scaled momentum by construction.
- Canary and hybrid allocation (Keller): no independent out-of-sample record found [sum]; `EA04` family.
- Closed-end fund discounts: published and plausible, but parked by the owner's ruling (`line_cef_discounts`, needs dead funds).
- Odd-lot tenders, spin-offs, cash mergers: already in events (`ev26` to `ev28`); nothing new after 2015 worth adding.
- Night against day in gold and coins: `IN08`, `ev22`, `co02`; costs. The New York Fed overnight drift is in futures hours and has faded (intraday area).

# Second scout (26 Dec 2026)

Eighteen further ideas, LT28 to LT45, all status **idea**. Nothing was screened or computed. The entries above are the first
scout's and were not changed; where reading a source changes one of them, it says so under "What reading changed".

## How far each source was read

- **[full]**: the whole text of the paper read (figures cannot be seen in extracted text).
- **[part: ...]**: the named sections read in the paper's own text.
- **[page]**: a web page read through the fetch tool, which returns a digest and not the wording. Tables and figures shown as images are missing.
- **[abs]**, **[sum]**, **[mem]**: abstract only; search summary only (**unverified**); from memory.
- **(L)**: the published figure includes 2022 or later (coins: 2025), years that are locked for the desk's own data. It is public
  knowledge, but do not use it to choose a variant.

Refused automated reading or gave no answer: SSRN, Springer, Morningstar, Alpha Architect, City University, Frankfurt and
Darmstadt repositories, Portfolioslab, Research Affiliates, Saarland and Liverpool repositories.

| Source | Read |
|---|---|
| Clare, Seaton, Smith, Thomas, "Size Matters", York 15/06 ([pdf](https://www.york.ac.uk/media/economics/documents/discussionpapers/2015/1506.pdf)) | [full], tables included |
| Zarattini, Pagani, Barbon, "Catching Crypto Trends" ([pdf](https://concretumgroup.com/wp-content/uploads/2026/02/Catching-Crypto-Trends.pdf)) | [full] except the appendix |
| Goyal, Welch, Zafirov, RFS 2024 (open access, doi 10.1093/rfs/hhae044) | [part: introduction, technical indicators, credit standards, summary, conclusion] |
| Garg, Goulding, Harvey, Mazzoleni, "Momentum Turning Points" ([draft](https://benny.aeaweb.org/conference/2021/preliminary/paper/492Ds6fk)) | [part: sections 4.2 to 6, appendix H] |
| Fleming, Liu, Nguyen, New York Fed Staff Report 1188, Mar 2026, revised Oct 2026 ([pdf](https://www.newyorkfed.org/medialibrary/media/research/staff_reports/sr1188.pdf)) | [part: sections 1, 2, 4.1 to 4.3, 6] |
| Somogyi, Wallen, Xu, "Treasury Auctions and Long-Term Bond Yields", May 2025 ([pdf](https://www.frbsf.org/wp-content/uploads/Somogyi-paper.pdf)) | [part: introduction, event study, 6.1 to 6.3] |
| The same authors, 2026 version | not opened (404); its second fact read in Cavaleri's [discussion slides](https://filippocavaleri.github.io/files/discussions/2026TMC.pdf) |
| Croci, Ehrhardt, Nowak, German squeeze-outs, 2012 version ([pdf](https://www.efmaefm.org/0EFMAMEETINGS/EFMA%20ANNUAL%20MEETINGS/2012-Barcelona/papers/EFMA2012_0207_fullpaper.pdf)) | [part: introduction, event study, compensation and return sections] |
| Jank, Roling, Smajlbegovic, "Flying Under the Radar" ([pdf](https://conference.nber.org/conf_papers/f89902.pdf)) | [part: introduction, data, section 6] |
| Pang, Wang, "The Cryptocurrency Trend Factor Revisited", Nov 2026 ([arXiv](https://arxiv.org/abs/2611.01951)) | [part: abstract, introduction, cost tables] |
| Borri, Liu, Tsyvinski, Wu, review of coins, 2026 ([arXiv](https://arxiv.org/abs/2510.14435)) | [part: stylised facts 1 and 2, arbitrage] |
| Michaillat, recession detection, Oct 2026 ([arXiv](https://arxiv.org/abs/2506.09664)) | [part: abstract, introduction] |
| Ehsani, Linnainmaa, residual momentum, 2022; Goyal, Jegadeesh, Subrahmanyam, "What Explains Momentum?", 2022 | [part: abstract, introduction, state results of the second] |
| Kitron, Wengrowicz, 15-minute reversal in coins, Aug 2026 ([arXiv](https://arxiv.org/abs/2608.21888)) | [part: abstract, introduction] |
| Dissertation on German insiders, TU Dortmund, trades 2005 to 2019 | [part: introduction, purchase results, conclusions] |
| de Groot, Huij, Zhou, trading costs and reversal, conference version | [part: abstract, European results] |
| Newfound, SentimenTrader, Philosophical Economics, Quantpedia parts 2 and 3, Man, Duke, Oxford, CFA digest, evidenceinvestor | [page] |

## Theme 1: is the gate family real? (read this first)

The family has two parts, and the literature treats them very differently.

**1. The price trend is real across countries, as loss reduction and not as return.**
- Clare and others [full]: the 10-month rule on 20 developed markets, each timed by itself, equal weights, June 1995 to May 2013: Sharpe 0.73
  against 0.31, largest loss 19% against 58% (large companies); 12 emerging markets 0.61 against 0.28, 21% against 63%. Trading costs are argued to be
  small, not deducted. The sample holds two long bear markets and stops in 2013. Ranking the markets by past return added little.
- Turning points [part]: out only when 12-month and 1-month trends are both down is the long-only corner of this paper (slow after a
  correction, fast after a rebound). With speeds estimated on data to 2003 and judged 2004 to 2018, 9 of 11 countries beat their best
  fixed speed; Italy and Japan do not. Long and short, gross. **This is the best outside support for `pf_turn_filter`.**
- Against: Goyal, Welch, Zafirov [part]: the technical composite has lagged as a predictor ever since February 2009; of 46 variables with
  184 timing strategies only three beat always holding with significance, each in one of four forms. Huang, Li, Wang, Zhou, JFE 2020 [sum]: little evidence of time-series
  momentum asset by asset.
- Live funds: a listed 200-day fund on the S&P 500 (PTLC) made about 11.5% a year in ten years against 15.7% for SPY (L) [sum; a second source says 10.2% against 12.2%]. 34 tactical
  funds of funds 2013 to 2023 (L) [page]: 2.3% a year with the dead ones included, a 60/40 fund about three times that; 22 of 34 closed, no survivor beat 60/40.

**2. The labour-market key is a US finding. Outside the US the evidence is mixed to negative.**
- SentimenTrader [page] tested this very rule (out only if the index is under its 12-month mean **and** unemployment above its 12-month
  mean) with each country's own unemployment. Largest monthly loss, price only, cash when out: Germany **-53%** (1970 to 2019), Canada **-47%**
  (1961 to 2019), Japan **-65%** (1971 to 2019), Australia -29% (1993 to 2019). The page gives no figure for holding. It says the rule sells too
  late when shares peak long before unemployment turns.
- The rule's own author (Philosophical Economics [page]): with each country's own data it **underperforms the plain trend rule**; with *US* data as the key it did well abroad.
- Newfound [page], seven countries, 65 settings each, three months of data lag: fairly good in the US, Germany and Japan, mixed elsewhere;
  Italy lost money with a larger loss than holding; employment a poor key in Australia, Italy, Singapore and Britain.
- Quantpedia [page], US 1927 to 2022 (L), gross: plain 200-day rule Sharpe 0.52, loss -55%; with a (one-month) unemployment key 0.54, -55%. A mix of trend, yield curve and
  three growth series reaches 0.60 and -25%, but it was assembled step by step on the same history, and unemployment was thrown out for false signals.
- For the labour data themselves: Michaillat [part] detects US recessions in real time from unemployment **and vacancies**, with one false alarm since 1978 (2023 to 2024, L).

**Reading.** Trust the price filter to cut losses, expect no extra return, and expect it to look bad in a decade without a long fall.
Treat the extra 2 points a year of `pf_lt05` over the plain filter as unproven: the rule was found on the same US recessions the desk
screened it on, so the good result is a reproduction and not a confirmation. Between the two candidates, `pf_turn_filter` has the better
outside evidence. The cheap test that can hurt `pf_lt05` is LT28.

**A second warning, for `ev20` (bond calendar).** The auction half has new evidence against it. The New York Fed [part]: price pressure around auctions
is still there but clearly weaker in 2015 to 2024, within the day and over the 10-day window, because investment funds now buy at the auctions. The 2026 version of
Somogyi and others (slides): after 2010 long yields **no longer fall** around auctions. The desk found alpha t 1.8 for this half (t 0.8 since 2015).
The two agree. The month-end half is not touched by this. See LT34.

## What reading changed in the first list

- **LT17 (CTREND): drop.** After correcting timing and bookkeeping errors in the original code the weekly gross return falls from 4.07% to 0.05% and the Sharpe ratio
  from 2.08 to 0.01; on the 100 largest coins 0.10% a week net (t 0.1). Without one broken coin 1.6% (t 2.1), still long and short.
- **LT13 (smooth winners): raise.** In non-US data the smoothness measure wins the comparison of explanations for momentum [part].
- **LT07 (coin breakouts): read, see LT36.** It is after costs of 10 bp only, and the published 18% a year comes with a volatility of 9%.
- **LT26 (price against new addresses):** still significant from 2020 to September 2025 (L), -2.3% a week long and short (t -2.3). Needs data as before.

## Ranked table

Ranked by the prior that the effect is real **and** that this owner can capture it.

| # | Id | Idea | Prior | Screen in | Data in store? |
|---|---|---|---|---|---|
| 1 | LT28 | The unemployment gate on foreign markets, with US and with own data | medium for the trend part, low-medium for the key | portfolio | US key yes, own keys no |
| 2 | LT29 | One trend rule per country, twenty small decisions | medium (risk) | etf_allocation | yes |
| 3 | LT30 | Average the surviving gates instead of choosing one | medium (risk) | portfolio | yes |
| 4 | LT36 | Coin breakouts with a trailing exit against the programme's sign rule | medium (risk) | crypto, after the programme | yes |
| 5 | LT37 | Two-week coin momentum: leave out the losers | medium-low | crypto (programme T2) | yes |
| 6 | LT31 | Labour key from unemployment and vacancies | medium-low | portfolio | vacancies no |
| 7 | LT41 | German squeeze-outs: cash offer plus the claim to a later top-up | effect medium-high, capture low-medium | none (forward log) | **no** |
| 8 | LT39 | Europe's winners as the momentum half, behind the filter | medium-low | portfolio | yes (published portfolios) |
| 9 | LT32 | Credit level or yield curve as the second key | medium-low | portfolio | mostly |
| 10 | LT33 | Insiders in aggregate as the signal to come back | medium-low | portfolio / events | yes |
| 11 | LT40 | Smooth winners outside the US | medium-low | us_stocks | check |
| 12 | LT34 | Three days from every long Treasury auction | low-medium, decides `ev20` | events | yes |
| 13 | LT35 | The afternoon after a Treasury auction | low-medium | intraday | check TLT and IEF minutes |
| 14 | LT43 | German index changes, predicted before the announcement | low-medium | events | partly |
| 15 | LT42 | Index deletions held for years, against small value | low-medium | us_stocks | partly |
| 16 | LT38 | Coins before large token unlocks: do not hold | low-medium | crypto | **no** |
| 17 | LT44 | Aggregate short interest as a warning | low-medium | portfolio | **no** |
| 18 | LT45 | Check the desk's filter against live trend funds | measurement | portfolio | check |

## Entries (in rank order)

### LT28: the unemployment gate on foreign markets            status: idea
- Group:        market timing, drawdown control; a test that can refute a candidate
- Thesis:       if the labour key marks real recessions and not US luck, the frozen rule of `pf_lt05` must beat the plain price filter abroad.
- Edge:         trend premium with fewer false alarms; paid by holders who sell at the bottom. It stops where shares peak long before unemployment turns.
- Evidence:     SentimenTrader [page] ([test](https://sentimentrader.com/blog/testing-unemployment-models-for-other-countries-besides-the-us)), Philosophical Economics [page]
                ([post](https://www.philosophicaleconomics.com/2016/02/uetrend/)), Newfound [page] ([test](https://blog.thinknewfound.com/2019/11/global-growth-trend-timing/)): figures above. Costs in none of them.
- Instruments:  country or region funds against T-bills, 0.5 to 1 switch a year each; as the gate of a book.
- Data:         `ext/index_daily` (54 indices, no dividends), French regions; US first-release unemployment. **Own-country unemployment is not in the store**
                (OECD series, revised; first releases hard to get).
- Screen:       a) US key, 10 to 20 foreign indices, frozen rule of `pf_lt05`; b) the plain 10-month rule on the same indices; c) own keys, once the data are there.
                Judge the pooled difference a minus b at the same exposure, by country and with 2008 left out.
- Versus dropped: `pf_lt05` states "US only"; nobody has run it abroad here. EA19 and EA22 took other rules abroad.
- Next step:    portfolio, before any pre-registration of `pf_lt05`. If a is not above b, propose `pf_turn_filter` alone.

### LT29: one trend rule per country            status: idea
- Group:        trend, allocation
- Thesis:       time each market by its own 10-month mean and hold them in equal parts: many small decisions instead of one large one.
- Edge:         trend premium in country indices; diversification of the *timing* errors. It fails when all markets fall within weeks (1987, 2020).
- Evidence:     Clare and others [full]: figures above; with all sizes and 32 markets from 2002: 14.7% a year, Sharpe 1.12, loss 18% against 13.9%, 0.56, 61%. Gross of costs; one trade per market
                about every seven months. After 2013: **no published update found**. Anomalies between country indices mostly die of fund costs (Zaremba, Andreu 2018 [abs]),
                but this rule trades little.
- Instruments:  15 to 20 country funds or 5 to 8 region funds, monthly or split over four weeks; about 3 orders a month over 20 markets, which suits the owner's wish for regular trades.
- Data:         17 country funds from 1996, French country and region data, `index_daily`. Development to 2021, so **2013-06 to 2021 is out of sample for the paper.**
- Screen:       a) 10-month rule per country, equal weights; b) the same markets, one common signal from the world index; c) the turning-point rule per country. Against holding the average share.
- Versus dropped: EA25 *ranked* countries; EA03 and EA22 timed one index; `xa_trend` mixes 31 asset classes; `ind_trend` read 24 country indices as a replication, so this is not unseen data.
- Next step:    etf_allocation. The question is whether b is as good as a. If so the single filter is enough.

### LT30: average the surviving gates instead of choosing one            status: idea
- Group:        drawdown control, method
- Thesis:       price filter, turning point, unemployment gate and newsy-month rule each rest on a few episodes. A quarter of the exposure on each avoids betting on the one that looked best.
- Edge:         none of its own: less selection luck, smaller single decisions, more trading days.
- Evidence:     Newfound [page] sets exposure by the share of 65 settings that vote "in"; intermediate mixes of slow and fast trend have smaller largest losses and mostly higher Sharpe ratios than either end in the US and
                most of 11 countries (turning-point paper [part]). The desk: `pf_stagger` found the same for decision dates.
- Instruments:  index fund or momentum book against T-bills, quarters bought and sold on the four weekly dates of `pf_stagger`.
- Data:         all signals exist from 1961 (unemployment) in the store.
- Screen:       a) four gates, a quarter each; b) turning point and price filter only, half each; c) no third. Against each gate alone, the middle one of the four, and the same average exposure.
- Versus dropped: `pf_vol_size` and `pf_breadth` sized by *other* signals; no mix of the surviving gates was looked at. EA21 averaged four lengths of one filter.
- Next step:    portfolio. Fix the four parts from the present list and do not reweight them. Do not sell it as a new find.

### LT36: coin breakouts with a trailing exit            status: idea
- Group:        trend, coins
- Thesis:       buy a coin at a new high of 5 to 360 days and leave at a rising stop (the middle of the channel); average nine speeds; size by volatility.
- Edge:         slow capital and attention; it fades as coins behave more like shares (their correlation with shares rose from 0.01 before 2020 to 0.39 after [part]).
- Evidence:     Zarattini and others [full], January 2015 to 19 March 2025 (L for the last months), dead coins included, 365 days of listing, median volume above USD 2 million: 20 coins, 10 bp: 18% a year, volatility 9%, Sharpe
                1.57, loss 11%, alpha on Bitcoin 10.8%, beta 0.08. Bitcoin alone 30%, loss 19% (gross). At 50 bp the 5-day speed falls from about 34 to 18%. At a volatility of 9% the portfolio must be largely in cash (my inference).
                No split by period; they say most gains fell in 2017, 2020-21 and late 2023. Man [page]: best with 10 to 15 coins, breakouts with about 10. The desk: `crypto_trend` 1.57, then 0.54 locked.
- Instruments:  spot, one check a day, orders only on an entry, an exit or a size change above 20%. Alpaca's list and fees are the bottleneck; the paper's cost tests stop at 50 bp.
- Data:         Binance daily with dead pairs, to 2024.
- Screen:       a) nine speeds with the trailing exit, eligible coins without Bitcoin and Ether; b) the programme's T1 rule, same coins and sizes; c) a on Alpaca's list at 26 bp. **Show 2022 to 2024 apart.**
- Versus dropped: same paper as LT07, now read. Programme T1 covers trend by sign (close against n days ago, 7 to 112 days); **the breakout entry, the trailing exit and the 150 to 360 day speeds are missing there.**
- Next step:    after the programme has run; its plans must not be changed because of this entry.

### LT37: two-week coin momentum, leave out the losers            status: idea
- Group:        momentum, coins
- Thesis:       coins that rose most over two weeks go on for a week; the weaker half earns nothing.
- Edge:         slow spread of attention among private holders.
- Evidence:     Borri and others [part], value weighted, weekly, gross. From January 2020 to September 2025 (L) by fifths of the past two weeks: 0.1, 0.1, 0.9, 1.6, 2.1% a week; difference 2.1% (t 3.7); the coin market made 1.26%. Momentum over
                12 and 24 months: nothing. Against: an unreviewed 2025-26 test finds a loss (L) [sum]. Costs of a weekly turnover are not deducted.
- Instruments:  spot, weekly. Long only the part above the market counts: about 0.8% a week gross for the top fifth, with a high turnover against 0.5% a round trip at a retail venue.
- Data:         Binance daily with dead pairs.
- Screen:       a) equal weight of liquid coins without the weakest two fifths; b) top fifth; c) all coins. Net at 10 and 26 bp a side.
- Versus dropped: `co07` compared Bitcoin with ten others. **Programme T2 covers the signal (14 days, 7 days held) as top minus bottom;** the exclusion form with its lower turnover is not named there.
- Next step:    read T2 first. If T2 shows nothing at 14 and 7 days, drop this unseen.

### LT31: labour key from unemployment and vacancies            status: idea (needs data)
- Group:        market timing, macro
- Thesis:       fewer vacancies *and* more unemployed mark a recession earlier and with fewer false alarms than unemployment alone.
- Edge:         as `pf_lt05`; a cleaner clock for the same premium.
- Evidence:     Michaillat [part]: both series are hardly revised; chosen by tests on past recessions, the method warned 5.2 months before the official announcement on average in the six recessions since 1978, with one false alarm, 2023 to 2024 (L).
                It detects recessions; **no return test**.
- Instruments:  as `pf_lt05`: 0.5 switches a year, so only as the gate of a book.
- Data:         monthly vacancy rate (JOLTS from 2000, older series spliced by the literature) **not found in the store's data notes**; released a month late.
- Screen:       a) price filter gated by "unemployment above and vacancies below their 12-month means"; b) `pf_lt05`; c) the plain filter.
- Versus dropped: no labour series but unemployment was used.
- Next step:    only if LT28 leaves the labour key alive. Few recessions: it can show a difference of dates, hardly of returns.

### LT41: German squeeze-outs, cash plus the later top-up            status: idea (needs data)
- Group:        event, legal claim; market-neutral
- Thesis:       when an owner of 95% forces out the rest, the cash offer is often set low and courts raise it years later, **for every former holder**, also those who did not sue.
- Edge:         holders sell because the case takes years and is a nuisance; the majority owner pays. It stops if offers become fair or the price after the news already contains the claim.
- Evidence:     Croci, Ehrhardt, Nowak [part], 323 cases 2002 to 2011: price +9.5% in the five days around the news (no run-up before); 251 cases went to court; in finished cases the cash rose by 35% on average (appraisal 47.5%, average 43 months; actions
                to void 13.5%, 9 months); after the cost of waiting 15.6% a year in the introduction, 21.6% on average in the results section (**the paper contradicts itself**; an early version). Law allows only increases. Lawyers' costs left out, finished cases only. Awards
                bind for all holders, over 80% of 161 cases in 2005 to 2015 went to court (Oxford [page]). **The return of a buyer *after* the announcement is not reported.**
- Instruments:  shares of the target at a German exchange, bought near the offer; cash comes back within months, the claim stays in the account. Few cases a year, thin trading, not at Alpaca.
- Data:         none in the store: list of cases, offers, prices after the news, court results.
- Screen:       not possible. Forward log on paper: for each new case the price against the offer on the day after the news. If it trades above the offer by more than a few percent, the claim is paid for.
- Versus dropped: LT10, `ev01` and `ev27` are US deals; nothing German was listed.
- Next step:    owner's decision whether such a slow side pocket interests him. Tax and the bank's handling of claims are open.
- Added:        30 Dec 2026, head of the research center. [German Takeover Report, vol. 11](https://www.finexpert.info/fileadmin/user_upload/capital_market_data/Report/2019_Report/Takeover_Report_2025_V11.pdf) [part: endgame pages 32 to 36], bids of 2005 to 2024: finished cases raised the cash by **8.4% on average**, not 35%;
                raised were 37 of 74 finished cases under company law, 12 of 24 under merger law, 10 of about 40 after domination agreements; 4.4 to 6.3 years. About 156 squeeze-outs after a bid in twenty years, eight a year. The Federal Court has since 2023 allowed the share price alone as the measure (search summaries).
                *Arithmetic:* eight cases a year with 12% of the money each, bought exactly at the offer, would add some 8% of the account a year, paid five years later; every per cent paid above the offer takes about 1 point off. That premium after the news is given by no source found, and prices of vanished German companies are not in the store. **Dropped; nothing here can decide it.**

### LT39: Europe's winners as the momentum half            status: idea
- Group:        momentum, allocation
- Thesis:       the momentum premium held up better in Europe than in the US; one fund replaces ten single stocks.
- Edge:         slow reaction to news; paid by holders of losers.
- Evidence:     MSCI Europe Momentum factsheet of 30 Nov 2026 (L) [part: returns and risk tables], gross: since June 1994 11.1% a year against 8.0% for the parent; ten years 11.9% against 10.2%; last twelve months 2.6% against 8.2%; largest loss -60% against -63%; turnover 105% a
                year. The early years are probably back-calculated [mem]. Hühn and Scholz 2019 [sum]: medium-term momentum in weekly European data survives costs, short-term reversal does not. Residual
                momentum: see the closed list.
- Instruments:  a European fund on that index (IE00BQN1K786, from the desk's notes), sold into T-bills by the filter. Not at Alpaca; no obstacle in Germany.
- Data:         French Europe size and momentum portfolios from 1990, gross, not tradable. The fund itself is young.
- Screen:       a) Europe winners (big half), turning-point filter in quarters, half T-bills; b) the Europe market in the same frame; c) half US, half Europe winners.
- Versus dropped: `idea_hr_europe_momentum` was parked for lack of dead names in stock data; published portfolios have them. `pf_turn_filter` saw Europe's winners with the filter (+1.0 points), not as a two-part book. `mom_div` read the same tables.
- Next step:    portfolio. Report the gain over b, not over T-bills.

### LT32: credit level or yield curve as the second key            status: idea
- Group:        market timing, macro
- Thesis:       leave only when credit is truly broken, or when the curve was inverted and the trend turns.
- Edge:         recession risk shows in credit and in the curve before it shows in jobs. Blind to a fall without credit stress.
- Evidence:     Harris, SSRN 7567001, 2026 [sum]: out of large US shares into Treasuries when the high-yield spread is at least 6.5 points and has not yet fallen 2 points from its six-month high; January 1997 to September 2026 (L): 13.0% against 10.2% a year, 0.8 changes a
                year. One author, about three episodes. Quantpedia [page] ([part 3](https://quantpedia.com/avoid-equity-bear-markets-with-a-market-timing-strategy-part-3/)): curve above. Goyal and others [part]: the default yield shows no predictive power in or out of sample, the term spread is
                weak, bank credit standards do well out of sample, though not in recent years.
- Instruments:  index fund or Treasuries, under one switch a year; as a gate.
- Data:         Baa and Aaa spreads and Treasury yields long; the high-yield spread only from about 1997 and its terms must be checked.
- Screen:       a) price filter gated by the Baa spread in its top fifth of its own past; b) gated by an inverted curve in the last 12 months; c) a spread rule with its own exit (Harris) on Baa. Yardsticks: plain filter and `pf_lt05`.
- Versus dropped: EA24 used credit *trend* as the signal, alone; EA66 for small against large. Neither gated a price filter by the *level*.
- Next step:    portfolio, one run together with LT28, so that all second keys are judged by the same table. Expect most to equal the plain filter.

### LT33: insiders in aggregate as the signal to come back            status: idea
- Group:        market timing, information
- Thesis:       managers of many companies buy together after falls that go too far. That is of little use for picking stocks, but may tell when a filter should return.
- Edge:         insiders know their cash flows; the seller is whoever must cut risk. Stops when purchases are dominated by routine plans.
- Evidence:     Huang, Lin 2019 [sum]: an index of non-routine insider trades predicts the US market in and out of sample; 3.3% a year of utility for a mean-variance investor. Against: a British study finds nothing [sum]; the German dissertation
                [part] claims prediction, but in its size table only one-quarter lags are weakly significant (59 quarters).
- Instruments:  brings forward the return of the index fund or the momentum book; about one event every few years.
- Data:         `ext/sec_insider_trading` from 2006, filing dates.
- Screen:       a) return early when the share of companies with opportunistic purchases over 30 days is in its top tenth of the past; b) the same with all purchases; c) return only by price (as now).
- Versus dropped: `ev02`, `ev56`, US08 bought single stocks. `ev02` noted that good events bunch in March 2020, which is this effect.
- Next step:    portfolio, with the case list printed. At most four or five cases to 2021: a helper, not a strategy.

### LT40: smooth winners outside the US            status: idea
- Group:        momentum refinement
- Thesis:       as LT13, but tested where the US sample cannot have shaped it.
- Edge:         holders underreact to news that comes in small steps.
- Evidence:     Goyal, Jegadeesh, Subrahmanyam [part]: in developed and emerging non-US markets the discreteness measure wins the comparison between explanations; smooth winners less losers earn about 6% a year more than jumpy ones in developed markets. Momentum paid in rising and calm markets: about 16 to 18% a year long and short in calm states, -0.5 to 3% in volatile ones,
                gross; most of the difference comes from the losers, which a long-only book does not hold.
- Instruments:  extra filter in a European momentum book, monthly.
- Data:         `ext/intl_stocks` has survivors only; look for the discreteness signal in `ext/jkp` or `ext/osap` first.
- Screen:       a) published discreteness portfolios within winners, if present; b) the US form of LT13; c) none.
- Versus dropped: US06, US14, US24 and US32 (long-only momentum in the US, nothing). A refinement cannot rescue a book without a base effect, so only the winners' half matters.
- Next step:    us_stocks, together with LT13.

### LT34: three days from every long Treasury auction            status: idea
- Group:        flow, calendar; roughly weekly
- Thesis:       yields fall on the day of an auction of more than 5 years and on the two days after; hold long Treasuries only then.
- Edge:         the Treasury pays dealers and real buyers for taking supply. It ends when funds buy at the auction directly, which is what the New York Fed reports.
- Evidence:     Somogyi and others, 2025 [part]: 517 windows 1994 to 2021, 22% of days, -1.04 bp each, 5.4 points in all, more than the whole fall in yields; Sharpe 1.02 gross; stronger without the 10-year auctions; much of it on the **second** day after, so lag 1 would not kill it. Against: their 2026
                version and the New York Fed (see theme 1). The authors' own sample split has made the first claim doubtful.
- Instruments:  TLT or IEF, bought at the close of the auction day, sold two closes later; up to about 40 windows a year now.
- Data:         auction calendar, TLT and IEF from 2002, computed long bond before.
- Screen:       a) all auctions of 7, 10, 20 and 30 years, from the close of the auction day, two sessions; b) without windows in the last five sessions of a month (the 7-year sale falls there); c) the 30-year alone. **1994-2009 and 2010-2021 apart.**
- Versus dropped: `ev20` holds one auction to month end; `ev43` saw "other auctions +51 bp after (t 1.4)" over ten sessions. The pooled short window was not run.
- Next step:    events. Read it as a check on `ev20`: nothing in 2010-2021 would mean the auction leg has no support and only the month-end part is left.

### LT35: the afternoon after a Treasury auction            status: idea
- Group:        flow, intraday
- Thesis:       dealers sell before the 13:00 auction and buy back in the three hours after the result.
- Edge:         limited dealer balance sheets; order flow explains most of it.
- Evidence:     New York Fed [part]: 1,684 auctions, 1991 to 2024 (L): in a six-hour window the price dips by 1.3 bp (2 years) to over 17 bp (30 years), before and after added together, so very roughly 8 bp for the afternoon alone (my split). Weaker since 2015. The 30-year auction
                moves only the 30-year bond; 5- to 10-year auctions move the whole curve. No such shape on Fed or jobs days.
- Instruments:  TLT, IEF; buy about 13:05 New York, sell at the close; 24 to 36 days a year; must be automated. Cost 2 to 4 bp a round trip.
- Data:         minute bars of TLT and IEF (check), 2016 on, so only the weak years.
- Screen:       a) TLT after 30- and 20-year auctions; b) IEF or TLT after 7- and 10-year auctions; c) the same clock on other days.
- Versus dropped: IN17 and IN18 looked at data mornings and the Fed; no auction was looked at within the day.
- Next step:    intraday, one run. A gross figure under 6 bp ends it.

### LT43: German index changes, predicted before the announcement            status: idea
- Group:        event, forced flow
- Thesis:       MDAX and SDAX follow published size rules, so changes can be computed in advance; index funds buy at one close.
- Edge:         index funds may not trade early. Smaller stocks and fewer arbitrageurs than in the US.
- Evidence:     A 2020 paper in the Journal of Asset Management (Franz, title from memory: "Forecasting index changes in the German DAX family") [sum]: 2010 to 2019, changes are predictable and still earn sizeable returns after the announcement. CFA digest [page] of
                a study of 194 additions and 313 deletions to 2013: additions run up until two months after the change and give it all back five months later. In 2018 and 2021 the rules were changed [mem].
- Instruments:  5 to 15 German shares a quarter at Xetra, held days to weeks. Not at Alpaca.
- Data:         `ext/de_midcaps`: membership with announcement dates, prices for 87% of member-months since 2016. **Its data note forbids counting any result.** Short event windows around additions suffer less from missing dead names than deletions do [judgement].
- Screen:       a) additions from the announcement plus one day to the effective close, against the index; b) the same from the effective close for 60 sessions (expected negative); c) none.
- Versus dropped: `ev24` and `ev54` (US: gone before one can buy).
- Next step:    the lead decides whether a description on that set is allowed. Without prediction of the changes, expect the US result.

### LT42: index deletions held for years, against small value            status: idea
- Group:        reversal, forced flow
- Thesis:       companies thrown out after a long fall are sold by index funds without regard to price and recover over years.
- Edge:         index funds and embarrassed holders sell. The rest may be plain small value.
- Evidence:     Research Affiliates 2024 [sum]: over 5% a year for five years after deletion from the S&P 500, Russell 1000 or Nasdaq-100; **no lead over the large indices in the last ten years**, best and worst tenths +150% and -80%. Germany [page]: deletions beat *additions* by 77 points over
                five years, data to 2013, mostly tiny groups. A fund on the idea exists since September 2024.
- Instruments:  a slowly growing book of 30 to 80 names, reset once a year; few trades.
- Data:         dead names only from 2016, so at most five years of forward returns in development.
- Screen:       a) S&P 500 and 400 deletions 2016 on, held to 2021, against small value; b) the same against the equal weight of similar size; c) none.
- Versus dropped: `ev04` held one year against the market (+1.6 points, t 0.3). New: horizon and benchmark. Low power is certain.
- Next step:    us_stocks, last. A result needs the older data the store lacks.

### LT38: coins before large token unlocks            status: idea (needs data)
- Group:        event, supply; avoid list
- Thesis:       large blocks of tokens become free on published dates; holders sell and hedge weeks before.
- Edge:         insiders and early investors must diversify. The date is public, yet private buyers ignore it.
- Evidence:     only vendor studies [sum]: Keyrock, 16,000 unlocks: 90% with price pressure, starting about 30 days before; Tokenomist: median -14.7% in the month before 164 large ones, raw and not against the market. No refereed study found.
- Instruments:  spot: do not hold a coin in the 30 days before a release above about 1% of the free supply.
- Data:         **unlock schedules are not in the store**; past schedules without later edits are hard to get.
- Screen:       a) held coins less those with an unlock ahead; b) all; c) placebo dates.
- Versus dropped: programme K3 tests new listings ("early holders sell for weeks"), the same cause without the dates. The unlock calendar is missing there.
- Next step:    data scout: is there a dated, unedited schedule with terms that allow use?

### LT44: aggregate short interest as a warning            status: idea (needs data)
- Group:        market timing, information
- Thesis:       when all stocks together are shorted more than their trend, the market does worse in the next months.
- Edge:         short sellers are informed and pay to be early.
- Evidence:     Rapach, Ringgenberg, Zhou 2016 as re-tested by Goyal, Welch, Zafirov [part] to 2021: one of four newer predictors with good results out of sample; the coefficient itself is no longer significant (t -1.8), and it does not beat holding with significance.
- Instruments:  index fund against T-bills, monthly; or as a further key in LT32.
- Data:         FINRA short interest, twice a month, not in the store; the paper's series starts in 1973.
- Screen:       a) gate the price filter by it; b) sign rule alone; c) none.
- Versus dropped: US20 and `idea_w4_09` meant single stocks.
- Next step:    only if the FINRA files are fetched for US20 anyway.

### LT45: check the desk's filter against live trend funds            status: idea (measurement)
- Group:        method
- Thesis:       a filter that works on paper should come close to funds that have run the same rule with real money.
- Edge:         none. It measures the gap between simulation and practice.
- Evidence:     PTLC follows the 200-day mean of the S&P 500 with a confirmation period; figures in theme 1 [sum]. Fee 0.60%.
- Instruments:  none.
- Data:         daily prices of PTLC and its sister funds from 2015, if among the 300 funds.
- Screen:       a) the published rule simulated against the fund 2015 to 2021: tracking gap a year; b) the desk's turning-point and unemployment gates on the same days; c) none.
- Versus dropped: not a strategy. No live yardstick has been used so far.
- Next step:    portfolio, an hour's work. It tells how much to deduct from every filter result.

## Coins: published effects against the desk's programme

| Effect | Evidence after 2021 and after costs | In the programme? |
|---|---|---|
| Trend, several speeds, large coins | positive to March 2025 with 10 bp [full]; no split by year | T1, O2; breakout entry, trailing exit and speeds above 112 days **missing** (LT36) |
| Momentum over 1 to 4 weeks between coins | gross significant to September 2025 [part]; net unproven | T2 |
| Momentum over 12 and 24 months | none [part] | not covered, rightly |
| Learned trend factor (CTREND) | does not survive a clean rebuild [part] | nearest: crypto_models; use the paper's error list as a checklist |
| Size | halved since 2020 (t -1.7) [part] | K6 |
| Price against new addresses | significant since 2020, gross [part] | **missing** (needs chain data, LT26) |
| 15-minute reversal | in 90% of 183 pairs, every year from 2021; 1.3 bp gross against 5 bp cost [part] | T4, B; expect significance without profit |
| Day against night, Bitcoin and Ether | rule chosen on 2016-20 lost 29% on Bitcoin in 2021-25; break-even 2 bp [page] | K4 (small coins only), `co02` |
| Futures basis and funding | basis about 5% a year early 2026, near T-bills [sum] | O4 as a warning; not as income, `co01` |
| Flows of the Bitcoin funds | follow the price; correlation with the next five days 0.03 [sum] | not covered, rightly |
| New listings | nothing better than `co14` found | K3 |
| Token unlocks | vendor studies only [sum] | **missing** (LT38) |

## Closed by reading: do not bring these again

- **Residual or idiosyncratic momentum.** Ehsani and Linnainmaa [part]: true firm-specific momentum was strong until 2002 and has nearly vanished since; much of the published alpha is a bet on low beta. It explains US06.
- **Post-bankruptcy shares.** Duke [page]: +40 to 50% in 200 days on average, median zero, only in OTC stocks, and **gone in 2010 to 2019**.
- **Spin-offs.** 140 US cases 2010 to 2022: no abnormal return over 36 months [sum]; positive results come from student theses.
- **Public short positions in Germany as an avoid list.** Jank and others [part]: the loss of about 1% a month follows *secret* positions just below 0.5%. Positions that end at 0.5% or 0.6%, which are public, predict nothing significant.
- **German insider purchases.** 20-day abnormal return 1.2% after the 2014 law against 2.4 to 4.7% before, counted from the trade and not from the report [part].
- **German mid caps, momentum.** DAX, MDAX, SDAX 1988 to 2015: a premium only in the SDAX [sum]; no study found that is long only, net and after 2015.
- **Bund auctions.** Little or no price dip for German debt, a clear one for Italian [sum].
- **Weekly reversal in Europe.** Net positive only among the 100 largest stocks with a special trading rule, up to 20 bp a week long and short, data to about 2009 [part]; the desk's versions in the US failed.
- **Closed-end funds and odd-lot tenders.** No study after 2010 with costs and dead funds, and none at all of odd-lot profits, was found. Both stay where they are (parked; `ev27`).
- **Growth against defensive funds by rates, VIX and credit** (arXiv 2605.20636 [abs]): 2017 to 2026 (L), does not beat holding the growth funds.
- **Weekly trading in general.** Apart from trend rules checked weekly (LT29, LT30) and coins (LT36, LT37) no weekly strategy in funds or large stocks with net evidence after 2010 was found.

## For the next scout

1. Read when a library is at hand: Goulding and others, JFE 2023 (final version); Hollstein and others 2025 on 81 countries (their summary says technical indicators are the exception that predicts out of sample; conflicts in detail
   with Goyal and others); Somogyi and others 2026; Franz 2020; Blitz, Hanauer, Vidojevic 2020.
2. More lists will not help much. The open question worth money is whether the filter family holds outside the US and after 2013, and the desk can answer most of it with data it has (LT28, LT29).
