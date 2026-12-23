# Earnings and event-driven stock selection (note of 23 Dec 2026)

Evidence only. No return was computed. Counts are mine, from the local store. Arithmetic on published figures is
marked "my arithmetic". Closest knowledge-base entries: `idea_w4_01` (drift in large caps, rejected), `idea_w4_02`
(announcement premium), `idea_w4_05` (insider purchases), `qm_episodic_pivot` (buy after a 10% gap on volume in small
and mid caps: Sharpe -0.21 net at lag 1, 2004-2023, on survivor data that flatters), `swing_ndx100` and `swing_sp500`
(setup S4), `x_published_single_signals`, `line_smallcap_quality`.

## 1. The evidence

**Drift by size, read in the deciding tables.** Martineau (2022) [1] regresses the 59-day return after the
announcement window (days 2 to 60) on the decile rank of the surprise, with firm and quarter fixed effects. Microcap
means below the 20th percentile of NYSE market value.

| Surprise, group (coefficient per decile rank) | 2006-2010 | 2011-2015 | 2016-2019 |
|---|---|---|---|
| Analyst forecast, all but microcaps (Table 3B) | -0.001 | 0.000 | -0.002 (5% level, wrong sign) |
| Analyst forecast, microcaps (Table 3B) | 0.003 (1%) | 0.003 (1%) | 0.002 (not significant) |
| Random walk, all but microcaps (Table 4B) | -0.003 | -0.000 | -0.003 |
| Random walk, microcaps (Table 4B) | 0.003 (1%) | 0.004 (1%) | 0.003 (1%) |

So drift is gone outside microcaps and survives only for the time-series surprise in microcaps. My arithmetic: top
decile against the middle is 4.5 ranks times 0.3% = **1.35% in 59 sessions, gross**; with four releases a year about
5.4% a year if money is always in fresh events. Martineau adds that in microcaps the drift does not last more than
five days, and that the announcement-day response to a surprise is now three to six times larger than in 1984-1990.

**Long leg alone, recent.** Meursault et al. (2023) [2], 2010-2019, 4,701 firms with earnings calls: the top
quintile of the classic surprise earned **0.16%** abnormal in 63 sessions, the long-short quintile spread 1.54%. A
surprise read from the call text earned 1.31% in the top quintile and 2.87% long-short. The text needs paid
transcripts. Gross.

**Costs.** Novy-Marx and Velikov (2016) [3], value-weighted decile long-short, to 2012, costs of a small trader:
surprise (SUE) 0.72% a month gross, 35% monthly turnover a side, 0.46% cost, **0.26% net**; three-day announcement
return (CAR3) 0.91% gross, 0.57% cost, **0.34% net**. Chordia et al. (2009) [4]: 0.04% a month in the most liquid
stocks, 2.43% in the least liquid, costs eat 70% to 100% (summary page). Fink's survey [5]: studies disagree on net
profit; the drift is largest where trading costs most; analyst-based drift comes mostly from the long side.

**Announcement return as the signal.** Brandt et al. (2008) [6], 1987-2004: long-short on the announcement return
7.55% a year abnormal, 12.5% combined with SUE, gross (abstract, via a secondary page). Subrahmanyam (2025) [7]
rebuilds the return-based earnings factor for Feb 2001 to Dec 2024: t 2.18 with all stocks, 1.43 without microcaps
(research brief, paper not read). Vamossy (2025) [8], 2010 to June 2021: long-short alpha about 0.3% a month, gross,
larger where long-horizon retail investors follow the stock.

**Other events.** Buybacks: abnormal returns after announcements vanish for events of 2003-2012 (Fu and Huang 2016
[9], abstract): dead. Insider purchases: Cohen, Malloy, Pomorski (2012) [10] report 0.82% a month value-weighted
for non-routine trades, 1986-2007 (NBER digest); I found no test after publication. Free Form 4 data without sec.gov
exists: the Layline set on Harvard Dataverse, 4.45 million filings from May 2003, with transaction codes, roles and
acceptance times [11]. Analyst revisions: no free history found. Guidance: the store's 8-K rows carry item codes
(2.02: 428,450 rows from Aug 2004; 7.01 and 8.01 about 16,000 a year each) but no parsed text, so guidance and
buyback announcements cannot be told apart from other press releases.

**The desk's own.** Review team G read 176 published signals, 2005-2021: the median top decile trailed the market.
The store already holds the published decile portfolios of `AnnouncementReturn`, `EarningsSurprise`,
`RevenueSurprise` and `EarningsStreak` (Chen and Zimmermann, built from CRSP, so with dead firms), monthly and daily
to Dec 2025, also with microcaps removed and with price above USD 5. Nobody has read the top deciles of these four
against the average of all deciles.

## 2. Data coverage measured (counts only)

Calendar: 262,402 releases, 8,781 filers, 9 Jan 2009 to 30 Sep 2026. Session, 2019 on: 56.9% after the close,
36.9% before the open, 6.2% in the session.

| | 2011 | 2013 | 2016 | 2019 | 2022 | 2025 |
|---|---|---|---|---|---|---|
| Releases | 12,680 | 16,375 | 16,025 | 16,192 | 17,758 | 16,155 |
| Filers | 4,300 | 4,397 | 4,300 | 4,104 | 4,503 | 4,126 |
| With a surprise value (`sue`) | 12.5% | 58.4% | 59.6% | 53.6% | 41.6% | 54.8% |
| Price row on the first tradable day, store | 38.2% | 39.1% | 46.5% | 56.7% | 66.2% | 84.8% |
| Same, store or delisted set | 50.1% | 53.9% | 67.8% | 95.9% | 96.5% | 96.1% |
| Releases of filers that later stopped: store / with the set | 4% / 18% | 4% / 23% | 4% / 37% | 5% / 94% | 6% / 95% | 15% / 90% |

- The surprise is a time-series one (seasonal random walk), the kind Table 4 covers. It is usable from 2013. It is
  missing for half the releases, more often for filers that later stopped (35.5% have it, against 52.2%).
- 4,617 of 8,781 filers have no release after June 2025. The event side has the dead firms; the price side does not.
- 2019 to Sep 2026 (31 quarters): 129,787 releases; 63,212 with a surprise and a price row; 4,173 firms.
- Releases with a surprise by median dollar volume of the 60 sessions before (store only, adjusted close times
  volume): USD 20M a day or more 25,064 (809 a quarter); 5M to 20M 10,178 (328); 1M to 5M 7,143 (230); below 1M
  7,522. A top decile between 1M and 20M is about 56 events a quarter.
- Series that stop within 90 days of the first tradable day, 2019-2025, delisted set: 1.07% of top-decile events,
  1.3% to 1.5% of the bottom two deciles. Stops include mergers and renames.
- 74% of a quarter's events fall in its three busiest weeks.

## 3. The case against

1. **Size of the prize.** Best published figure in the only group where drift survives: 1.35% per event gross. Four
   round trips a year at an assumed 30 to 60 basis points a side cost 2.4% to 4.8% a year (my arithmetic, my
   assumption; no source for spreads on announcement days was found). Net: 0% to 3% a year.
2. **It is mostly market exposure.** A long-only small-cap book earns the small-cap return. The excess is the small
   part.
3. **The desk has seen the price-only version lose** (`qm_episodic_pivot`), on data that flatters.
4. **Dead firms.** Before 2018 the delisted set holds only firms alive in 2018. Both the book and its baseline are
   then too good. The relative bias has no certain sign: failures are more frequent after bad surprises (47% of
   surprises of stopped filers are negative, against 42%; counted), which flatters the baseline more; missing
   takeovers work the other way. The set has no delisting returns. If every stop were a failure at -55% (Shumway
   and Warther 1999 [12], abstract), the top decile would lose 0.6 points per event (my arithmetic), almost half
   the effect. Beaver et al. (2007) [13]: earnings-based results change when delisted firm-years are included
   (abstract). The set is also on hold ("do not use until the main session rules on it") and a symbol is not a
   company in it.
5. **Power, 2019-2026 only** (my arithmetic; assumptions: one event's 60-session excess return has a standard
   deviation of 25%; clustering halves the effective count; t of 2, 80% power, so 2.84 standard errors).
   Top decile, 1M to 20M: about 1,730 events, smallest detectable mean 2.4% per event; chance of t 2 at a true
   1.35%: about 34%. All bands above 1M pooled: 4,240 events, 1.5% detectable, about 69%. As a 30-name book
   (tracking error about 9% a year, 7.75 years): smallest detectable excess 9.3% a year.
6. **Live signal.** The calendar takes its figures from the 10-Q filed a median 4 days later (5% of rows 90 days or
   more). A live rule needs the number on the day, from the press release. sec.gov refuses the desk's scripts. No
   live source is confirmed.
7. **Taxes and access.** Four turns a year realise all gains yearly. German tax drag and whether a German retail
   broker lists a given US small cap were not checked (an earlier desk note says the same of Alpaca live accounts).

## 4. Candidates

**E1. Earnings-reaction book in small stocks.**
- Engine: investors who cannot or will not trade thin stocks at once leave a few days of drift after good
  earnings news; funds cannot collect it at size, a small account can.
- Rule: releases after the close or before the open. Surprise in the top decile of the previous quarter's cut-offs
  and an opening gap up on the first tradable day (both known before 15:40 New York time). Buy at that day's close.
  Median dollar volume USD 1M to 20M, price above USD 5. Hold 60 sessions (grid: 5, 20, 60; a shorter hold
  multiplies the cost and leaves slots empty, since about 56 events a quarter qualify before the gap filter).
  30 names, equal weight, at most 100% invested, no leverage, no hedge. US common stocks through a broker with
  direct US access.
- Expected: the equal-weight return of the same band plus 0% to 3% a year net (1.35% per event gross [1]; costs
  mine). Volatility about 25% a year, beta to small caps near 1 (judgement). Nearly all of it is market exposure;
  the rest is a known, decayed premium. Worst loss: that of small caps; the Russell 2000 fell about 40% in early
  2020 (from memory, not checked).
- Must beat: equal weight of all stocks in the band with a release that quarter, same days, same costs.
- Data: calendar and store, plus the delisted set once ruled on. Capacity: USD 33,000 a name at USD 1M is 0.7% to
  3.3% of a day's volume.
- Falsifier, in two steps. First, free and with dead firms: the published top decile of `EarningsSurprise` and
  `AnnouncementReturn` against the mean of all deciles, 2013-2025, all stocks and without microcaps. If neither
  beats it gross, stop. Second, the event test on 2019-2026: it can confirm an effect of 2.4% per event or more and
  cannot decide one of 1.35%.

**E2. Earnings gate on the Nasdaq-100 leaders board.**
- Engine: none claimed. Published drift in large stocks is zero or negative since 2006 [1]. It is a filter: a
  leader enters or stays only if its last announcement had a non-negative opening gap.
- Hold: the board's names. Expected excess over the board without the gate: 0% (published). Risk: that of the board
  (current momentum book: beta 1.31, largest loss -45%).
- Must beat: the same board without the gate.
- Data: complete. Members are in the store from 2007; the set covers 100% of member months from 2019. About 400
  member releases a year; about 6,300 from 2011. Detectable: about 1.5% per event (my arithmetic, 13% standard
  deviation assumed). Decidable, and expected to show nothing.

**E3. Insider cluster purchases.**
- Engine: officers buying their own stock in the open market know more than the price shows.
- Rule: three or more insiders buying within 30 days, non-routine by the test of [10], small and mid caps, hold 60
  sessions. Expected: unknown after 2007; published 0.82% a month, long-short, value-weighted, gross [10].
- Must beat: equal weight of the same band. Data: Layline (not in the store; licence and download not verified),
  and the same missing prices as E1.

## 5. Ranking

1. **E1**, but only its first falsifier step now. My chance that it shows a net edge over its baseline: 15% to 20%.
2. **E2**: cheap and decidable; worth it only because the owner keeps the board.
3. **E3**: drop first. No evidence after 2007, a new dataset to vet, the same price gap.

None of the three is a high-return engine. The honest use of this direction is a selection filter inside a
small-cap or leaders book whose return is market exposure.

## Sources

| # | Source | URL | Read |
|---|---|---|---|
| 1 | Martineau 2022, Critical Finance Review 11 | https://cfr.ivo-welch.org/published/papers/martineau2021rest.pdf | Full text; Tables 3 and 4 read |
| 2 | Meursault, Liang, Routledge, Scanlon 2023, JFQA (Philadelphia Fed WP 21-07, rev. 2022) | https://www.philadelphiafed.org/-/media/FRBP/Assets/working-papers/2021/wp21-07.pdf | Parts: abstract, data, sections C to E |
| 3 | Novy-Marx, Velikov 2016, RFS (author copy) | https://mysimon.rochester.edu/novy-marx/research/ToAatTC.pdf | Parts: Tables 2, 3, 6, A2, A3 |
| 4 | Chordia, Goyal, Sadka, Sadka, Shivakumar 2009, FAJ | https://rpc.cfainstitute.org/en/research/financial-analysts-journal/2009/liquidity-and-the-post-earnings-announcement-drift | Summary page |
| 5 | Fink 2021, survey (Graz WP 2020-04) | https://static.uni-graz.at/fileadmin/sowi/Working_Paper/2020-04_Fink.pdf | Parts: observations 4 and 8 |
| 6 | Brandt, Kishore, Santa-Clara, Venkatachalam 2008, WP | https://quantpedia.com/strategies/post-earnings-announcement-effect/ | Abstract quoted on a secondary page |
| 7 | Subrahmanyam 2025, SSRN 5930255 | https://anderson-review.ucla.edu/is-post-earnings-announcement-drift-a-thing-again | Research brief only |
| 8 | Vamossy 2025, arXiv 2512.00280 | https://arxiv.org/html/2512.00280v2 | Parts (first 100,000 characters) |
| 9 | Fu, Huang 2016, Management Science 62(4) | https://pubsonline.informs.org/doi/abs/10.1287/mnsc.2015.2150 | Search excerpt of the abstract |
| 10 | Cohen, Malloy, Pomorski 2012, JF 67(3) | https://www.nber.org/papers/w16454 | Search excerpt of the NBER digest |
| 11 | Balogh 2023, Scientific Data 10:237 (Layline) | https://pmc.ncbi.nlm.nih.gov/articles/PMC10130014/ | Parts; Dataverse page did not load |
| 12 | Shumway, Warther 1999, JF 54(6) | https://ideas.repec.org/a/bla/jfinan/v54y1999i6p2361-2379.html | Search excerpt of the abstract |
| 13 | Beaver, McNichols, Price 2007, JAE 43 | https://ideas.repec.org/a/eee/jaecon/v43y2007i2-3p341-368.html | Search excerpt of the abstract |

Local: `docs/research/lines/smallcap_quality/data/earnings_calendar.md`, `sec_8k_items.md`;
`docs/research/next-level/data/us_stocks_delisted.md`, `osap.md`; `docs/research/knowledge_base.yaml`.

**Not verified.**
- Novy-Marx (2015), Chan, Jegadeesh and Lakonishok (1996), Chordia, Subrahmanyam and Tong (2014), Ikenberry et al.
  (1995), Daniel, Hirshleifer and Sun (2020): not read this session (NBER refused the request); not used for a figure.
- Subrahmanyam's own paper; the published version of [2]; the internet appendix of [1] (drift by day).
- Spreads of small stocks on announcement days; a long-leg figure net of costs by size group (none found).
- The dollar value of the NYSE 20th percentile, and how the 1M to 20M band maps to "microcap" (no market values
  were joined).
- Calendar times and figures against SEC originals; why `sue` is missing for half the rows.
- Store price matches use today's ticker file names, so renamed firms are undercounted. Dollar volume uses the
  adjusted close, which understates old volume by the dividend factor.
- Layline licence, size and login; any free history of analyst revisions; German tax drag; broker listing of US
  small caps; the cost of an index hedge; the Russell 2000 loss figure.
- My assumptions in the power arithmetic (25% and 13% standard deviations, design effect 2, cost per side, share of
  events passing the gap filter) are not measured.
