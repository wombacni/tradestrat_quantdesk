# crypto-r02 squeeze: what is known about coins after an extreme rise (scout, 29 December 2026)

Status: finished.

## Bottom line

- **No source measures our event** (rise of 30% beyond the coins in a week, shorts paying, payment over, next 7 to 14 days). Nothing compares a squeeze with a rise bought with borrowed money. Sizes below are from neighbouring events.
- The nearest evidence on negative funding and on the weekly cross-section leans **against** the short. The evidence for a fall is daily reversal in illiquid coins (Zaremba), slow decay after organised pumps (S2) and one hobbyist repository.
- The count's detectable effect is 3.9% a case in 7 days. No after-cost source found here supports a figure that large.

## Table of sizes

| Source | Period, market | Event | Horizon | Mean | Median | Costs | Read |
|---|---|---|---|---|---|---|---|
| S2 pumps, one organiser | to early 2023, spot, small coins | Telegram pump; price vs market, 7 days before = 100 | day 7 / 14 / 30 | 105 / 100 / 84 | 104 / 101 / 94 | before | parts of full text |
| S2 pumps, others | same | same | day 7 / 14 / 30 | 99 / 100 / 66 | 97 / 97 / 87 | before | parts |
| S5 gekonator | 2025, Binance perps, signal from Upbit | short after Korean pump, 13% stop, take-profit | to next day's close | +1.64% a trade (2026 calibration +2.68%) | none | after fee, slippage, funding | README summary |
| S6 AIS0.2 | Sep 2024 to Aug 2026, Binance, 805 symbols | short after a pump of at least 7% fully retraced | about 30 minutes | net -4,921 USD on 15,733 trades | none | fees, funding stated for live part | README summary |
| S7 CoinGlass | Jul 2020 to Dec 2026, 20 large coins | funding in bottom 5% of its 180 days (mostly after falls, median -7.6% in 7 days) | 7 days | +0.73%; gap to comparable days +0.01 points (CI -1.24 to +1.27) | +0.73% as reported | before | page summary |
| S1 FollowSM | Jan 2025 to Nov 2026, BTC and ETH | last funding negative | 24 h | BTC +0.20% vs -0.13%; ETH +0.19% vs -0.19% | none | before | page summary |
| S8 Liu, Tsyvinski, Wu | 2014 to 2018, all coins, weekly quintiles | last week's top fifth minus bottom fifth | 1 week | +2.7% (winners go on); above median size 4.2% for momentum | none | before | parts of full text |
| S9 Ozdamar et al. | period not on the page, weekly deciles | highest minus lowest maximum day of last month | 1 week | +3.03% raw, +1.99% adjusted | none | before | abstract |

## Sources

**S1. FollowSM (vendor), 2026**, "Shorting perps with FollowSM: what 23 months of Binance data say about funding, squeezes and flow signals". https://dev.to/followsm/shorting-perps-with-followsm-what-23-months-of-binance-data-say-about-funding-squeezes-and-flow-284k
Read: page summary from the fetch tool (excerpt). Sells a data feed; says its study script is public (not opened). Majors only, no big rises. Also: crowded top-trader shorts and a rise in open interest after a drop showed no squeeze effect.

**S2. "Pump, Dump, and then What? The long-term impact of cryptocurrency pump-and-dump schemes"**, arXiv 2309.06608, 2023 (authors not captured). https://arxiv.org/pdf/2309.06608
Read: parts of the full text (own text extraction, tables IV and V). Spot, small coins, organised pumps. The base is the price BEFORE the pump, so these are not returns from the top. Median from day 7 to day 14: about -3% (one organiser), 0% (others). After one year about 27% below the market on average.

**S3. Zaremba, Bilgin, Long, Mercik, Szczygielski, 2021**, "Up or down? Short-term reversal, momentum, and liquidity effects in cryptocurrency markets", Int. Rev. Financial Analysis 78. https://ideas.repec.org/a/eee/finana/v78y2021ics1057521921002349.html
Read: abstract. 3,600+ coins, daily: yesterday's winners lag among illiquid coins; among the largest and most tradeable coins the sign is momentum. Perpetuals are the tradeable ones.

**S4. Caporale, Plastun, 2020**, "Momentum effects in the cryptocurrency market after one-day abnormal returns", Fin. Markets and Portfolio Mgmt 34. https://ideas.repec.org/a/kap/fmktpm/v34y2020i3d10.1007_s11408-020-00357-1.html
Read: abstract. BTC, ETH, LTC 2015 to 2019: after an abnormal up day prices go on the next day, except Bitcoin, which turns.

**S5. gekonator (GitHub, no date captured)**, quant_case_study. https://github.com/gekonator/quant_case_study
Read: README summary. Code shown; no live account. 171 holdout trades; pooled with stop and take-profit, so not a plain forward return. The night version failed; the Korea-specific part failed. Holdout year was also used for diagnostics.

**S6. 0104venn-ctrl (GitHub, 2026)**, AIS0.2. https://github.com/0104venn-ctrl/AIS0.2
Read: README summary. Code and trade exports stated. Lost money in the backtest; 500 live trades net +73 USD with drawdown 1,287 USD. Minute scale, so a warning on stops and fills, not on our horizon.

**S7. CoinGlass team, 2026** (sells funding data), "Is a negative funding rate bullish?". https://dev.to/deanding/is-a-negative-funding-rate-bullish-what-6-years-of-data-on-20-coins-shows-1840
Read: page summary. No reliable effect after extreme negative funding; survivors only. High positive funding was followed by higher returns, not lower.

**S8. Liu, Tsyvinski, Wu**, "Common risk factors in cryptocurrency" (working paper, 2019 version; J. Finance 2022, from memory). https://cowles.yale.edu/sites/default/files/2022-10/LiuTsyvinskiWu2019%20COMMON%20RISK%20FACTORS.pdf
Read: parts of the full text. One to four weeks: winners go on, significantly among larger coins (below median size: 0.6% a week, not significant).

**S9. Ozdamar, Akdeniz, Sensoy, 2021**, "Lottery-like preferences and the MAX effect in the cryptocurrency market", Financial Innovation 7. https://repository.bilkent.edu.tr/items/78167f5c-d3e2-4f07-b4bc-5e8a3ed0b2c0
Read: abstract. High maximum goes with HIGHER next-week return.

**S10. Li, Urquhart, Wang, Zhang, 2021**, "MAX momentum in cryptocurrency markets", Int. Rev. Financial Analysis 77. https://ideas.repec.org/a/eee/finana/v77y2021ics1057521921001630.html
Read: abstract. Same sign as S9, no figures.

**S11. Schmeling, Schrimpf, Todorov, 2023 (rev. 2025)**, "Crypto carry", BIS WP 1087. https://bis.org/publ/work1087.htm
Read: summary page. BTC and ETH: high positive carry predicts crashes. Horizon not on the page. No statement on negative carry there.

**S12. FXStreet, 15 August 2023**, LPT and BLZ squeezes. https://www.fxstreet.com/cryptocurrencies/news/short-squeezes-for-lpt-blz-send-the-altcoins-almost-150-north-with-funding-rates-hitting-2000-202308142359
Read: page summary (news). Funding over 2,000% a year negative (LPT), 2,700% (BLZ); LPT +48% within 24 hours as the start of its squeeze.

**S13. CoinDesk, 2 January 2024**, TRB. https://www.coindesk.com/markets/2024/01/02/wild-trading-session-sees-tellors-trb-token-slide-from-720-to-180-in-hours
Read: page summary (news). Futures from about 180 to 737 USD (OKX), spot 550, back under 180 within about six hours; over 250% up in 24 hours; nearly 40 M USD of shorts and 17 M of longs liquidated. No funding figure.

**S14. Binance announcement, 13 August 2023**, LPTUSDT. https://www.binance.com/en/support/announcement/detail/ed3c7b7e35b546aeab635cb4a5b3ee80
Read: page summary. Funding every 4 hours instead of 8, cap +/-2.50%, multiplier 0.75 to 1.
Seen only as a search summary (not opened): CYBERUSDT to 2-hour funding from 2 September 2023, cap +/-2.5%; from 2 May 2025 the interval can drop to 1 hour when the cap is hit; BLZ (14 August 2023) and LOOM (14 October 2023) to 4-hour funding.

**S15. godzilla_dev, 2026**, squeeze screener. https://dev.to/godzilla_dev/that-300-funding-apr-is-not-free-money-screening-for-squeeze-traps-on-binance-perpetuals-a1o
Read: page summary. Opinion with code, no results: warns on open interest against market value, perpetual volume against spot, age, small market value.

**S16. mattleeee, 2026**, "My short leg was -37.9%". https://dev.to/mattleeee/my-short-leg-was-379-so-i-cut-the-strategy-in-half-eh0
Read: page summary. Moving-average shorts on 7 majors, not our event; experience only.

## The four questions

1. **After an extreme rise:** no study found that isolates a weekly rise of 30% in liquid coins or perpetuals. Portfolio studies say winners go on for a week (S8, S9, S10), stronger in larger coins (S3, S8). Reversal sits in small and illiquid coins (S3). Organised pumps decay over months (S2).
2. **State of the shorts:** nothing found on returns after a squeeze ends or after funding normalises. Negative funding alone is followed by flat or higher returns (S1, S7), positive extreme carry by crashes in BTC and ETH (S11) but not in 20 large coins (S7). Nothing says a squeeze is followed by more decline than a leveraged-buyer rise; the sources do not support the idea's direction.
3. **How bad for the short:** single cases only (S12, S13). The exchange shortens the interval and works with caps of 2.5% a settlement (S14), so a short can receive or pay large amounts within a day. No statistics on second legs found. Nothing opened on UNFI, GAS, LOOM. The second leg can be counted from the desk's own data only.
4. **Case against:** S6 lost money; S7 null; S8 to S10 the opposite sign; S16 experience. No account of someone shorting exactly after the end of a squeeze.

Stocks: only search summaries (papers on reversal after squeezes, for example Jiang et al. 2022, "Short squeezes"); none opened, so not used.

## The rule I would test, and the one I would not

**Test (one rule, with its comparison):**
- Event: a perpetual's 7-day return exceeds the mean of the 60 largest by 30 points, and the funding summed over those 7 days is negative.
- Trigger: within the next 14 days, the funding summed over the last 24 hours is no longer negative (sum, because the interval changes) AND the close is below the close of the day the rise peaked.
- Trade: short at the next day's close (lag 1), hedged with the 60-coin basket, held 7 days; stop fixed in the plan; one case a coin in 14 days.
- Claim to be tested: the squeeze cases fall more than the same rise with buyers paying (1,481 cases), with the same trigger. Without that difference the state of the shorts adds nothing and it is plain reversal.
- Data: perpetual prices and funding settlements with their times (known at settlement), interval changes, the 60-coin basket. About 70 cases a year before the trigger thins them.
- Who would pay: late buyers once the forced buying is over. Why he keeps paying: attention buyers and no easy borrow on spot. Neither is shown by any source.
- Size after publication: none published.

**Not test:** shorting at the 30% mark or while the shorts still pay. It pays funding every few hours, faces the TRB kind of second leg, and S6 to S10 give no support.

## Instructions found in pages
None seen.

## Access
- Refused or bot check, site closed at once: centaur.reading.ac.uk (bot check; S10 full text not read), core.ac.uk (403 on a file), digitalcommons.fairfield.edu (403), www.mdpi.com (403), acfr.aut.ac.nz (403). link.springer.com and jyx.jyu.fi gave 503 on robots.txt: not used.
- eprints.gla.ac.uk excludes this kind of client in robots.txt: not used.
- Slips: for dev.to and centaur.reading.ac.uk the first page request ran at the same time as the robots.txt request, and github.com was read without looking at robots.txt first.
