# Strategy hunt: rules from the 2018 to 2026 literature (23 Dec 2026)

Nothing was run or downloaded. Every figure is quoted from a source; "my arithmetic" and "my choice" mark what is
mine. Read depth is in the last section. All rules: S&P 500 members as of each date, long-only, no loan, monthly,
signal on data through the session before the trade, fill at the close (lag 1), 5 basis points a side and double.
"Industry" means the GICS industry group of the member list (sector when a group has fewer than five members).

## 1. Announcement-adjusted reversal in quiet stocks (IRRX)

**What and why.** Buy last month's losers against their industry, after removing the earnings-day move, among
stocks that trade little. The buyer is paid by investors who sold in a hurry; in thinly traded names the price
takes up to three months to come back.

**Source.** Dai, Medhat, Novy-Marx, Rizova (2023 working paper; FAJ 2024). Value-weighted, NYSE quintiles, gross,
long losers and short winners, 1973 to 2021 (Table 2): plain one-month reversal 0.31% a month (t 1.68);
industry-relative 0.74% (t 5.40); industry-relative and announcement-adjusted **1.08% (t 9.35)**. May 2001 to 2021
(Table A2): plain 0.18% (t 0.62), industry-relative 0.20% (t 0.94), adjusted **0.58% (t 3.29)**. The middle figure
is the desk's own failed test (`sector_rel_reversal_monthly`); the adjustment is what differs. The paper reports
"almost no differences" across the top four size quintiles, and that with a 21-day signal the reversal is absent
in high-turnover stocks and largest in low-turnover stocks.

**Rule.** At each month end, for every member: R = 21-session total return, minus the equal-weight 21-session
return of its industry, minus (if an earnings release fell in the window) the stock's three-session return around
the reaction day in excess of SPY. Reaction day: the release day, or the next session for releases after the
close. Turnover = mean daily volume over 63 sessions (at least 42) divided by shares outstanding from the latest
filing. Among the 40% of members with the lowest turnover, buy the 30 with the lowest R, equal weight, hold one
month. Grid: turnover cut 20%, 40%, none.

**Data and comparison.** Bars, member lists, earnings calendar, shares from filings: 2010 to 2026. Compare with
equal-weight members, equal-weight low-turnover members, and the same rule without the adjustment.

**Expectation.** Half of 0.58% a month for the long leg is about 3.5% a year gross (my arithmetic); full monthly
turnover costs about 1.2%. Fails if large-stock spreads after 2010 are thinner still, or in crashes (losers keep
falling). Second version: 5-day signal in high-volatility names traded weekly, where the paper finds the faster
effect; or use R only to time entries of other books, the authors' own suggestion.

## 2. Slow-traded short-term composite

**What and why.** Four fast signals averaged, traded with a wide hold band so costs do not eat them. Payers:
liquidity demanders and lottery buyers.

**Source.** Blitz, Hanauer, Honarvar, Huisman, van Vliet (FAJ 2023), MSCI World members, 1986 to 2021,
equal-weight quintiles. The firm's own summary: single signals 6% to 8% a year six-factor alpha gross, turnover
1,300% to 2,000% a year, net negative at 25 basis points; composite above 12% gross; **with "buy the top 10%, hold
until out of the top 50%", above 6% a year net**. The abstract states it holds long-only, after publication,
across regions and with lags of several days. Closest entry: `idea_w4_10` (never tested).

**Rule.** Rank members on (a) R of rule 1, low is good; (b) the industry's 21-session return; (c) the stock's
mean return in the coming calendar month over the past 5 to 20 years; (d) 21-session residual volatility against
SPY, low is good. Score = mean of the four percentile ranks. Buy a stock when it enters the top 10%; sell when it
leaves the top 50%; equal weight. The paper's fifth signal, analyst revisions, is not available.

**Data and comparison.** 2010 to 2026. Against equal-weight members and the same score with full monthly
replacement of the top 20%.

**Expectation.** Long side 2% to 3% a year net at best (my guess from the paper's long-short figure). Signal (b)
is weak in US data after 2001 (0.09% a month, t 0.34, in Dai et al.). Second version: drop (b); check weekly.

## 3. One-month continuation in heavily traded stocks

**What and why.** In the most traded stocks last month's winners keep winning; the reversal there is over in a
week. Payers: investors who underreact to what heavy trading reveals.

**Source.** Medhat and Schmeling (RFS 2022), not opened. Abstract: 16.4% a year for winners minus losers in the
top turnover decile, survives costs, "strongest among the largest, most liquid" stocks; a secondary summary gives
1.37% a month (t 4.74). Read instead: Dai et al., Figure 5: in the top turnover quintile, value-weighted, the
reversal ends after about one week and turns into continuation. `idea_b17` records a crude rebuild as flat since
2018; the wait and the like-for-like comparison below are new.

**Rule.** Top 20% of members by last month's turnover (rule 1's definition over 21 sessions). Buy the 20 with the
highest 21-session return, equal weight, one month. Grid of two: enter at the month end, or five sessions later.

**Data and comparison.** 2010 to 2026 (shares from filings). Against equal-weight high-turnover members (these are high-beta names) and
equal-weight members.

**Expectation.** A few points a year gross with high volatility. Fails if it is beta. Second version: one book
with rule 1 (losers where turnover is low, winners where it is high).

## 4. Factor-momentum tilt

**What and why.** Characteristics that paid last month tend to pay next month; tilt the book toward them.

**Source.** Arnott, Clements, Kalesnik, Linnainmaa (2018 draft; RFS 2023), 51 factors, 1963 to 2016, gross,
one-month formation: 10.5% a year (t 5.01); rotating the five Fama-French factors 8.0% (t 3.30); factors built
from **big stocks only 0.33% a month (t 4.08)**; after skipping one day 0.49% against 0.53% (Table 6). Industry
momentum "stops working" around 2000; factor momentum does not. All long-short of long-short portfolios.

**Rule.** Ten characteristics, each ranked with its published sign: 12-1 return; R of rule 1; 63-session
volatility (low); beta (low); gross profit over assets; book less goodwill plus capitalised SG&A over market value,
ranked within industry (Eisfeldt, Kim, Papanikolaou: stock = 0.8 × last stock + SG&A, start SG&A / 0.3); asset growth
(low); accruals (low); net share issuance (low); market value (low). Fundamentals from the latest filing dated
before the signal day. Factor return = top third minus bottom third of members, equal weight, over the last 21
sessions ending one day before. Score = sum of ranks on the five best factors minus sum on the five worst. Hold
the top 50, equal weight.

**Data and comparison.** Fundamentals from 2009: 2011 to 2026. Must beat the static score (all ten at their
published sign, same 50 names rule) and equal-weight members.

**Expectation.** Small after costs: signs flip often. Second version: 12-month formation (Ehsani and Linnainmaa
2022, abstract only), a hold band, or rotating long-only factor funds (from 2013).

## 5. Path-shape learner

**What and why.** A small network reads the shape of the 12-month price path, not only its end points.

**Source.** Murray, Xia, Xiao (JFE 2024): abstract only ("strong among the largest 500 stocks", holds in most
subperiods); every route to the text refused. Replication package with code and documentation: Mendeley Data,
CC BY 4.0 (files not opened). A third-party rebuild on PyPI (placeholder author; review before any use)
describes the inputs as 12 cumulative monthly returns, a normalised return target, CNN-LSTM, 30 fits averaged.
An unrefereed follow-up (arXiv 2612.31420) on today's S&P 500 members, 2017 to June 2026, 10 basis points a side:
network rank correlation 0.032 (t 2.79), long-short Sharpe 0.86 against 0.39 to 0.54 for momentum, turnover 285%
a month; its ridge on path features scores 0.014, the same as 12-month momentum. Survivor-biased by its own
account.

**Rule.** Inputs: CR1 to CR12, the return over the first k months of the trailing twelve, standardised across
members each month. Target: next month's standardised return. Models: ridge, and a network with two hidden layers
(32, 16), ten seeds averaged. Train 2000 to 2012, stop on 2013 to 2016, refit each January. Buy the top 50, sell
when out of the top 150. Judge on 2017 to 2026.

**Comparison.** 12-1 momentum and the ridge with the same band; equal-weight members.

**Expectation.** `learned_models.md` puts the long-side gain of learning near zero. Fails by learning to buy deep
falls from a survivor panel. Second version: the authors' own code once the package can be opened.

## 6. Noise-band intraday trend on SPY and QQQ

**Source.** Zarattini, Aziz, Barbon (2024 working paper): abstract (2007 to early 2024, 19.6% a year net, Sharpe
1.33) and the authors' slide deck: band from the average move since the open at each time of day over 14 days,
checks every 30 minutes, stops on band and VWAP, volatility sizing; by year 2016 -12.8%, 2017 -6.9%, 2018 +61.1%,
2023 +37.2%. A replication (Paz Serpa 2026, via a summary) matches in sample and reports a significant fall from
May 2024 to March 2026. Different from `x_intraday_momentum_us` and the opening range tests: the band scales with
the time of day and entries come all day.

**Rule.** s(m) = mean over 14 sessions of |price at minute m / open - 1|. Upper band = max(open, prior close) ×
(1 + s(m)) (the max term is from memory; check the authors' public code). At each half hour from 10:00 to 15:30:
long if the price is above the upper band; exit at a check when below max(upper band, VWAP); flat by 15:45.
Long or cash, no leverage. 1-minute bars 2016 to 2026; against buy and hold.

**Expectation.** Pays in volatile years, loses in calm ones. Second version: trade only when VIX is above its
one-year median.

## Ranking

1 (decisive table, repairs a failed desk test with unused earnings data), 2, 3, 4, 5, 6.

## Read and not proposed

- **Day and night momentum** (Barardehi, Bogousslavsky, Muravyev; slide table now read). Value-weighted deciles,
  months -12 to -2, three-factor alpha a month: winners on the usual signal 0.50% (t 4.34), on the intraday signal
  **0.26% (t 3.03)**, on the overnight signal 0.09% (t 0.76); long-short 1.52%, 1.06%, 0.27%. The intraday signal
  does not beat plain momentum on the long side.
- **Intangible value** (Eisfeldt, Kim, Papanikolaou 2022, Table 10): 5.60% a year (t 5.70) in 1975 to 2018, but
  0.76% (t 0.40) in 2007 to 2018. Used as one characteristic in rule 4.
- **One-month industry momentum**: 0.09% a month (t 0.34) from May 2001 (Dai et al.).
- Maximum daily return, 52-week-high combinations, VIX-family conditions for stock selection: no large-stock figure
  found; VIX overlays are already on record as no better.

## Sources and read depth

| Source | Read |
|---|---|
| Dai et al. https://mysimon.rochester.edu/novy-marx/research/RRLP.pdf | Tables 1, 2, 4, A2; sections 2, 3, 5.1 |
| Blitz et al. https://robeco.com/en-uk/insights/2022/05/beyond-fama-french-alpha-from-short-term-signals ; https://rpc.cfainstitute.org/research/financial-analysts-journal/2023/beyond-fama-french-factors-alpha-from-short-term-signals | firm summary and abstract; article refused |
| Arnott et al. https://rodneywhitecenter.wharton.upenn.edu/wp-content/uploads/2018/03/Juhani.pdf | introduction, sections 3 to 5, Table 6 |
| Eisfeldt et al. https://cfr.ivo-welch.org/published/papers/eisfeldt2021intangible.pdf | sections 2, 4; Table 10 |
| Murray et al. https://ideas.repec.org/a/eee/jfinec/v153y2024ics0304405x2400014x.html ; https://data.mendeley.com/datasets/x63r376783/2 ; https://pypi.org/project/charting-by-machines/ | abstract; package page; README |
| Follow-up https://arxiv.org/html/2612.31420 | machine summary of the page |
| Barardehi et al. https://jacobslevycenter.wharton.upenn.edu/wp-content/uploads/2022/09/Bogousslavsky.pdf | slides 6 and 7 as images |
| Zarattini et al. https://bearbulltraders.com/wp-content/uploads/2024/08/Money_Show_Final.pdf ; https://www.sfi.ch/de/publications/n-24-97-beat-the-market-an-effective-intraday-momentum-strategy-for-s-p500-etf-spy | deck; abstract |
| Paz Serpa https://larryswedroe.substack.com/p/when-beat-the-market-meets-the-real | open part of a summary |

**Could not read:** Murray, Xia, Xiao (text and package files); Medhat and Schmeling; Blitz et al. (article);
Barardehi et al. (article; only slides); Zarattini et al. (paper) and Paz Serpa; Ehsani and Linnainmaa; Da, Liu,
Schaumburg; Byun, Goh, Kim.
