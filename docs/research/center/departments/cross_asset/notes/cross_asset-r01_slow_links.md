# cross_asset-r01, scout 4: slow links between markets; country funds with a closed home market

Status: finished 2026-12-29. Read depth: full / excerpt / abstract / search summary. No returns computed here.

## Sources (running)

1. Pu, Roberts, Dong, Zohren 2023, Network momentum across asset classes, https://arxiv.org/pdf/2308.11294. Excerpt (setup,
   results table, turnover section). 64 continuous futures, out of sample 2000-2022, gross Sharpe 1.36 raw (long only of the
   same universe 0.60). Costs: positive only up to 3 bp a side, above 0.5 up to 2 bp; at 5 bp Sharpe -0.67. Long-short,
   daily, futures; no fund or long-only version seen. Verdict: does not survive fund costs.
2. Ma, Zhe (Jacky) 2015, PhD thesis McMaster, essay 1 (Asian country ETFs), https://macsphere.mcmaster.ca/bitstream/11375/18108/2/Ma_Zhe_201509_PhD.pdf.
   Excerpt (strategy, Tables 6, 7). Jan 2005 to about 2013, 7 US-listed Asian funds. Rule: at NYSE close, if the S&P 500
   surprise (GARCH) is in the top fifth and the fund moved the same way, sell half and buy back at next open; bottom fifth,
   borrow and buy half, sell at next open. After 5 bp round trip, monthly excess over holding the fund: China 0.86%, HK 0.60,
   Japan 0.41, Korea 0.42, Malaysia 0.19 (10% level), Singapore 0.33, Taiwan 0.64. US control funds about zero.
   Mostly peaks 2008/09. ALL days, not holidays; no holiday test found in the passages searched. 5 bp is optimistic
   (quoted spreads 3-5 bp; auction fills assumed). In sample, one thesis, not peer reviewed as far as seen.
3. Ou 2023, Price discovery or overreaction?, Investment Analysts Journal 52(4), https://www.tandfonline.com/doi/full/10.1080/10293523.2023.2208904.
   Search summary only. 6 Asia-Pacific funds 2006-2020: against overreaction as the explanation; still a daytime correction.
4. Levy, Lieberman 2013, J. Banking & Finance 37(5), https://ideas.repec.org/a/eee/jbfina/v37y2013i5p1412-1421.html. Abstract:
   when the home market is shut in the US day, the S&P 500 moves the fund more than it moves the foreign index.
5. IvanB211, etf-price-discovery (GitHub README, code files listed), https://github.com/IvanB211/etf-price-discovery.
   Read in full by summary tool; a private project, not evidence. 2015 to Sep 2026: EWJ's New York day predicts Tokyo's gap
   (slope 0.61, t 30) AND continues in Tokyo's day (slope 0.29, t 9.9; 0.63 in 2024-26). No costs, no reversal test.
   Read with care: on normal days the fund's move is mostly right, later data do not show Japan giving it back.
6. Greece 2015 (press figure via search summary, https://www.etftrends.com/2015/07/what-to-expect-from-the-greece-etf-when-athens-reopens/amp/):
   the fund moved too little, not too much, while Athens was shut. One anecdote.
7. Holidays (Q2 proper): four searches (country-fund holiday, Golden Week, exchange closures, reversal decay) found NO
   study of home-holiday days. Absence in searches, not proof. Untested, not refuted.
8. Ho, Lauwers, "Is there smart money?", draft Jan 2019, https://www.aeaweb.org/conference/2019/preliminary/paper/KkfN9BAN
   (published JFQA 2023). Excerpt (text extracted). 127 US producer stocks a week, 10 commodities, Aug 2006-Sep 2018.
   Buy producers where managed money's COT position rose, short where it fell. Long-short 12.8-32% a year, t 1.9-3.7,
   gross, no costs. BASELINE IS NOT TRADABLE: positions of Tuesday are used from Wednesday although published Friday 15:30.
   Release-date version (Monday to Friday): weaker and sensitive to measure, weighting, lag and sample; the best cited
   t 2.5-2.9 is for a 4-week average with 2008/09 removed. Verdict: does not stand.
9. Valcarcel, Vivian, Wohar, commodity returns and US industry returns (search summary only; publisher refused the page, 403,
   site closed to us): 40 of 49 industries predictable by some commodity, lags over weeks, modest out of sample. No costs.
10. Rizova, Predictable trade flows... (SSRN, not opened), as described by
   https://paperswithbacktest.com/strategies/predictable-trade-flows-and-returns-of-trade-linked-countries (excerpt, vendor page).
   Jul 1981-Mar 2009. Monthly, long top 30% / short bottom 30% of countries by partners' last-month stock return.
   1.22% a month equal weight, 0.84% value weight, turnover 65% a month; with country funds after historical spreads not
   different from zero; only at early-2009 spreads 1.06%. No replication or later sample found. Long side not reported there.
11. Zaremba, Umutlu, Maydybura 2020, Where have the profits gone?, JBF 121,
   https://ideas.repec.org/a/eee/jbfina/v121y2020ics0378426620302284.html. Search summary: 53 anomalies, 64 markets,
   1973-2018, country/industry predictability has fallen, most in large developed markets (not lead-lag signals as such).
12. Pitkäjärvi, Suominen, Vaittinen 2020, JFE 136(1), https://research.aalto.fi/en/publications/cross-asset-signals-and-time-series-momentum/.
   Search summary of abstract: 20 developed countries, bond returns predict stocks positively; Sharpe about 45% above plain
   time-series momentum, long-short, gross as far as seen. No replication after 2019 found. Stock leg needs no more than
   index funds; the desk's bond-momentum-as-stock-signal test is the long-only core of it.
13. Stocks to coins: Ebadollahyvahed, Umeorah 2026, https://arxiv.org/abs/2610.35702 (abstract) is the other way round
   (weekend coin volatility to Monday stock variance, not returns). No peer-reviewed rule from US shares to coins with costs
   found. A summary of a Goethe University study (Securities.io, via search, not opened) finds yesterday's Nasdaq adds nothing
   for Bitcoin. Wang, Liu 2026, https://arxiv.org/abs/2611.41257 (abstract): weekend stock perpetuals pass into the Monday
   open and are absorbed in early overnight trade; no evidence of a slow lag.
14. Brooks 2017, A half century of macro momentum, https://www.aqr.com/Insights/Research/White-Papers/A-Half-Century-of-Macro-Momentum.
   Search summary only; long-short futures, house sells the strategy, gross; no record after 2017 seen.
15. Pyun, Sulaeman 2021, Cross-border trade competition and international stock return correlations, NUS RMI WP 2021-07,
    https://rmi.nus.edu.sg/wp-content/uploads/2021/04/RMI-WPS-2021-07.pdf. Excerpt (strategy section). US-listed country
    funds, 2003-2018. Signal: S&P day return to 15:50, traded in country funds grouped by export overlap with the US
    (opposite sign) or export share to the US (same sign), evaluated next day; switch only if |S&P| > 0.5%, funds with
    spread above 30 bp dropped; holding about 4 days. Long-short 4.7 bp a day (direct trade) and 6.1 bp (competition)
    after costs of 2.1 bp a day (about 12% and 15% a year). Long-short; sorts chosen in sample; direct-trade result
    insignificant after controlling for competition; working paper; nothing after 2018. A US-to-country lead of one day,
    close to what the desk already found priced at once.
16. Conover, Jensen, Johnson 1999, J. Banking & Finance, monetary environments and international stock returns (search
    summary only). No later out-of-sample country-rotation test with costs found; the follow-up in the results concerns
    US and international index returns by Fed stance, sample not seen. Nothing on foreign central banks after 2008.

## Verdicts (after publication and costs)

| Claim | Stands? | Why |
|---|---|---|
| Q1a trade-linked countries | No | not different from zero with country funds after old spreads; no later test found |
| Q1b commodity to producers | No | gross only; the strong version trades before the report is public (source 8) |
| Q1c network / cross-asset momentum | No | gone at 5 bp (source 1); cross-asset TSMOM has no later test found |
| Q1d policy-rate cycles | No evidence either way | nothing after publication found |
| Q1e stocks to coins | No | no rule with costs found |
| Q2 closed home market | Untested | no holiday study; all-days overnight reversal in sample to about 2013 only |

No claim in this note has evidence after its publication, after costs, in a private person's instruments.

## The one rule worth a test (idea, not a finding)

- Rule: funds EWJ, FXI/MCHI, EWH, EWY, EWT (EWZ, EWG as a separate check). A case is a US session after which the home
  market next opens having been shut for at least one session since the fund last had a home price. At 15:40 ET take the
  S&P 500 move since that last home close. Move in the top fifth (trailing year) and fund up too: sell short; bottom fifth
  and fund down: buy. Enter in the closing auction before the reopening, leave in the next US opening auction. Long side
  reported alone. Control: the same rule on ordinary days, and SPY.
- Payer: US buyers of the fund who trade it as a copy of the US day while no creation and no home price hold them back.
- Data: daily open and close of the funds, home exchange calendars (known in advance), S&P intraday 15:40 (else lag 1
  loses the signal, say so). Auction prices and spreads for costs; short fee.
- Frequency: from memory 6-15 home-only holidays per market a year, so very roughly 50-70 fund cases and 20-30 trades a
  year after the fifth filter, clustered on the same dates (Lunar New Year, Golden Week): fewer separate bets.
- Size: unknown for holidays. Rough reading of source 2 on all days (China, best case): near 20 bp per dollar traded after
  5 bp. At 25 trades a year that is single-digit percent on one stake, NOT clearly above the index on its own.
- Strongest objection: on ordinary days the fund's US session is mostly right and Tokyo even continues it (source 5);
  Greece 2015 moved too little (source 6); with 20-30 clustered trades a year a result will be hard to trust.

## Objections per candidate, shortest form
- Overnight reversal of Asian funds (all days, source 2): old, one thesis, half-position, optimistic 5 bp; time-zone
  information rather than overreaction (source 3); country-index reversal effects have faded (source 11).
- Trade competition (source 15): long-short, in-sample sorts, spread-only costs, no short fees.
- Producers on COT positions (source 8): look-ahead in the headline.

## Not found / not opened
Home-holiday study; any post-2015 net-of-cost test of the overnight reversal; replication of Rizova or Pitkäjärvi;
post-2008 test of foreign rate cycles; commodity futures curve as a share signal. Refused: sciencedirect.com (403).
SSRN and nber.org not tried. No page carried instructions.
