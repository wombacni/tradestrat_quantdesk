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
