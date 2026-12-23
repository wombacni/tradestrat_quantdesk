---
id: reversal_lowturn
title: Industry-relative one-month reversal in quietly traded large stocks, earnings days taken out
team: "lead (design by a test agent), on the owner's instruction of 23 Dec 2026 to continue with the stock rules of the literature hunt"
published_evidence:
  - "Dai, Medhat, Novy-Marx, Rizova, Reversals and the returns to liquidity provision, working paper of 26 January 2023, https://mysimon.rochester.edu/novy-marx/research/RRLP.pdf (published in the Financial Analysts Journal in 2024; that version was not opened). Read: sections 1 to 3, 5, 6, appendices A and E.2 to E.4, Tables 1, 2, A1, A2, E1, Figures 1, 2, 5, A2 (figures by eye). All US common stocks, value weighted, NYSE quintiles, losers minus winners, January 1973 to December 2021: one-month reversal 0.31% a month (t 1.68), industry-relative 0.74% (t 5.40), also announcement-adjusted 1.08% (t 9.35). May 2001 to December 2021 (Table A2): 0.18% (t 0.62), 0.20% (t 0.94), 0.58% (t 3.29). These are all-stock long-short figures: the paper has no table by turnover and no figure for the long side"
  - "Same paper, Figure 2 panel C (1973 to 2021, 21-day adjusted signal, by NYSE turnover quintile): the winner-minus-loser spread about 21 sessions after formation is near -1.45% in the lowest turnover quintile, -1.2% in the next, -0.2% in the highest, and in quiet stocks it widens for almost three months. Figure A2: after April 2001 the same order for the five-day signal only (about -0.8% against -0.55% at 21 sessions, confidence bands overlapping). Text: almost no difference across the four largest size quintiles"
  - "Against, same paper: footnote 10 and Figures 2 and A2: a large part of the effect in the least traded stocks falls on the first day after formation, which an order placed a day later cannot earn (about 0.3 of the 0.8 points in Figure A2)"
  - "Against, the desk's own records: sector_rel_reversal_monthly and sector_rel_reversal_conditioned (2013 to 2021: no edge before costs), resid_reversal_sp500 (weekly, lost to costs)"
role: alpha
universe: S&P 500 members as of each date with a raw close above 5 USD, a 60-session median traded dollar volume above 20M USD, a dated industry, a share count filed in the last 400 days, a results filing in the last 400 days and a daily share turnover between 0.02% and 10% (453 names at the median from 2019, 368 before)
dataset: "data/store daily stocks and meta/sp500_membership.csv; ext/us_stocks_delisted for members without a store series; ext/sec_fundamentals: DenyTranDFW share counts, ZipLime sec-8k-events, industry-classification and security-master"
dev_start: 2011-01-03
dev_end: 2018-12-31
locked_start: 2019-01-02
locked_end: 2026-12-11
replication:
  - name: french_big_losers
    dataset: "ext/french 25_portfolios_me_prior_1_0, value weighted, monthly: BIG LoPRIOR against the mean of the five BIG portfolios"
    start: 1926-02-28
    end: 2026-10-31
    reason: no test of the desk has read a table sorted on last month's return; built on the complete US stock history with the companies that failed, which the desk's own prices lack before 2019
    ppy: 12
    grid: {}
    costs: text
    cash: text
    lag: 0
  - name: osap_streversal_losers
    dataset: "ext/osap daily_ctspredictordecilevw, signal STreversal: the losers' decile against the mean of the ten deciles, the first session after each monthly sort left out (daily_ctspredictordecile and ports_liqscreen_me_gt_nyse20pct beside it)"
    start: 1926-02-01
    end: 2025-12-31
    reason: no test has read this signal by name (team G's scan of 176 signals held its long-short series unnamed for 2005 to 2021); daily returns of monthly sorts allow the one-day wait of a close order, which the monthly tables do not
    ppy: 252
    grid: {}
    costs: text
    cash: text
    lag: 1
benchmark: the equal weight of the same low-turnover stocks (each cell's own group), reset monthly; SPY beside it
factors: [mkt_rf, smb, hml, rmw, cma, mom, st_rev]
headline: grid_average
grid: {turnover_cut: [0.2, 0.4]}
costs: {bps: {SPY: 2, "*": 5}, borrow_bps: 50, financing_spread: 0.025}
cash: tbill
sizing: equal weights over the worst fifth of the low-turnover group (19 names at cut 0.2, 37 at cut 0.4 at the median from 2019), reset at every monthly fill, long only, fully invested, no leverage
max_tier: B
falsified_if:
  - "locked period: the mean monthly rank correlation between the signal (sign turned, so that last month's losers rank high) and the return from one fill to the next, among the low-turnover two fifths, is not positive. The development period does not count, for or against"
  - "locked period: the book's mean monthly net return at double cost (10 bp a side), grid average, is not above that of the equal weight of the same low-turnover stocks"
---
# reversal_lowturn: buy last month's losers against their industry, only among quiet stocks

**Why this test.** Rule 1 of `docs/research/lines/high_return/notes/hunt_recent_papers.md`, which the owner asked to
continue. The desk's four reversal records are the closest entries. `sector_rel_reversal_monthly` (A1) is the
paper's middle column: sector-relative, no adjustment. `sector_rel_reversal_conditioned` (A3) called "low turnover"
a dollar volume below the sector median, which is size, not trading against shares outstanding. Both were
long-short, on today's 11 sector labels (15% of members unlabelled), with an overnight-gap screen standing in for
earnings dates, on survivors, read to 2026. `resid_reversal_sp500` was weekly and lost to costs. New here: share
turnover from filed share counts, results filings with their time, industries dated by filing, long only, judged
against the same quiet stocks, on years with complete membership. Their note said the family stays closed "unless
a data source with earnings dates and point-in-time sectors changes the picture"; the desk now has both.

**What the paper does** (read as listed above). Signal: last month's return minus the value-weighted return of the
stock's Fama-French 49 industry, minus the three-day return in excess of the market around an earnings
announcement. Turnover: mean daily share of shares outstanding traded over 63 days (at least 42). NYSE quintiles,
independent sorts (sequential ones "almost indistinguishable"), value weights, monthly, all listed stocks. The
0.58% a month is the all-stock figure, not a quiet-stock one: for quiet stocks there are charts only, and from
2001 only for a five-day signal. My arithmetic from those charts: about 0.5% a month long-short after the one-day
wait, half of it on the long side, 3% a year before costs of 1.1%.

**Prior.** 0.60 that the locked rank correlation is positive; 0.35 that the book beats its baseline at double
cost; 0.05 that its alpha has t of 2. Expected lead over the baseline: 0 to 2 points a year net.

**Mechanism.** Investors who must sell at once push a price below its value; whoever takes the shares is paid by
the price coming back. In stocks that trade little the buyer needs weeks to pass the shares on, so the price
returns slowly enough for a monthly order. Falls on earnings days or with the whole industry are news, which tends
to continue, so they are taken out. Against: large stocks are liquid, the one-day wait gives up the first bounce,
and a long-only book of quiet large stocks earns mostly what quiet large stocks earn.

**Exact rule.** Decision day t: the last NYSE session of each month, first 31 December 2010. Panel:
`joined_panel("sp500", end)` of `tests_ndx_leaders/stock_join.py` with the hole rule R1 and the split rule R2 as
`learned_weights_v2` registered them (imported). P = total-return close, r = daily return.
- *Company.* A column's CIK on t: the security-master ticker span (widened by 400 days at each end) that covers t
  for one of the column's membership labels or its file name; with several, the span with the most observations.
- *Peer set P(t):* members on t with a raw close above USD 5, a median traded dollar volume of the 60 sessions to t
  above USD 20M, a close on each session t-21..t, a CIK, and an industry: the latest classification span of the
  CIK that starts on or before t.
- *Share count N:* the `EntityCommonStockSharesOutstanding` row of the CIK with the latest `filed` on or before t
  and at most 400 days before it (ties: latest `end`), value above zero.
- *Turnover* TO = mean over the sessions t-62..t with volume (at least 42) of shares traded over N, both on the
  share basis of the filing day: as-traded volume (`learned_weights` computes it for the dollar volume), N times
  the split ratios between `filed` and the session (store: `stockpanel.later_split_product`; delisted set: its
  split rows and R2).
- *Events:* rows of the 8-K file with item 2.02 that are not amendments, one per CIK and New York day of
  acceptance. Reaction day d0: that day if it is a session and the time is before 16:00, otherwise the next
  session. An event is known from d0; only events with d0 on or before t are used.
- *Universe U(t):* the members of P with N, at least one event in the 400 days to t, and TO between 0.02% and 10%
  a day (a screen for share counts on a wrong scale; 0 to 7 names a month).
- *Signal.* R = P(t)/P(t-21) - 1. Group of i: the members of P with its industry code if P holds at least 5 of
  them, else with its sector code, else all of P. IRR = R minus the mean R of the others in the group. A = the
  sessions in t-20..t that are d0-1, d0 or d0+1 of one of i's events. X = product over A of (1 + r of the stock)
  minus product over A of (1 + r of SPY); 0 if A is empty. **S = IRR - X.**
- *Book,* cell c = 0.2 or 0.4: L = the ceil(c x |U|) stocks of U with the lowest TO; hold the ceil(0.2 x |L|) stocks
  of L with the lowest S (ties by column name), equal weights, bought at the close of the first session after t
  (lag 1) and reset at every such fill. Headline: the average of the two cells.
- *Costs and endings.* 5 bp a side, 10 bp beside. Expected turnover about 0.9 of the book each month, 11 times a
  year: 1.1% a year at 5 bp, 2.2% at 10 bp. Missing price `hold`. A series that ends while held: the bench's
  `delisting` at -30%; 0% and -100% beside it.

**Where the values come from.** 21 and 63 sessions, 42 observations, the three-day window, the excess over the
market, quintiles: the paper. Cut 0.2 is its quintile; 0.4 adds its second quintile, where the chart shows nearly
the same spread, and doubles the names. Floors, lag, costs, -30%: the desk's.

**Comparisons, each a registered row, both periods, 5 and 10 bp.** (1) SPY. (2) Equal weight of U. (3) Equal weight
of L, per cell: the baseline, so that "quiet stocks" is not mistaken for "reversal". (4) The plain version: the
same number of names with the lowest IRR in all of U, no turnover cut, no adjustment (closest to A1). (5) Control:
the stocks of L with the highest S.

**Readings, in this order.**
1. Data check; look-ahead probe.
2. Rank correlation (Spearman, monthly, of -S at t with the return from the fill after t to the next fill; a month
   belongs to the period in which that return ends: 95 and 96 months): among the low-turnover two fifths (the
   falsifier), the lowest fifth, all of U, the highest-turnover fifth; mean, Newey-West t, bootstrap interval.
   Paired: low against high turnover; S against IRR and against R (what each step adds); the same for the returns
   of the second and third month (how long it lasts).
3. Monthly turnover and cost of each book.
4. Books against the five comparisons: net return, excess Sharpe, paired block-bootstrap differences; alpha
   against the baseline, SPY and the seven factors; largest loss; the two other delisting returns; whole shares at
   USD 100,000.
5. Stress: months with a VIX close of 25 or more on t (6 of 95 and 20 of 96): readings 2 and 4 inside and outside
   them, and their share of the book's lead. The paper's reason predicts more there.

**Outcomes.** *Falsified:* any falsifier. *Pass:* none, the locked rank correlation has t of 2 or more, and the
bar's criteria hold. *Unproven:* the rest. No outcome changes a paper book.

**Development cannot judge.** A reversal rule buys stocks that have just fallen. Of those, a panel without the
companies that later failed holds only the ones that came back. Members with a price: 79% in 2011, 94% in 2017
with the delisted set (survivors to 2018 only), all from the end of 2018. So 2011 to 2018 tests the code and
gives a flattered, labelled figure; the judge is 2019 to 2026. Not blind: every stock record read these years,
and A1 and A3 read reversal rules on them.

**The three data decisions.**
- *Turnover* is volume over filed shares outstanding, the paper's measure. A substitute without share counts
  (dollar volume against peers, as A3; or against the stock's own past) measures size or a change in attention,
  not how long a buyer needs to pass shares on. Cost: 30 to 52 eligible members a month from 2019 have no count
  (companies with several share classes: Alphabet, Meta, Berkshire); they stay in P and are never bought. A count
  is used from its filing day. The file ends in September 2026, so the last months use counts up to two months
  older than usual.
- *Industries* are the ZipLime classification: the SIC code stated in each filing, dated from 2009, rolled up to
  about 90 industries and 15 sectors. Dated, not GICS, not the paper's 49 industries, and the industry return is the
  equal-weight mean of index peers, not a value-weighted return of all listed stocks. From 2019, 36 industries
  hold 5 or more peers; 82 of 453 names fall back to their sector. Alphabet and Meta sit with IT services.
- *Earnings dates* are the 8-K item 2.02 filings (August 2004 to 21 December 2026), not the calendar: every
  calendar row is one of these filings, and the calendar thins out from August 2026 and ends in September, which
  would leave the last season unadjusted. Members average 4.1 to 4.3 such filings a year against 4.1 to 4.2 in
  the calendar; the rest are other results news, also taken out.

**Replication** (one read each, by another agent; periods: to December 1972, January 1973 to April 2001, May 2001
to December 2021, from January 2022).
- *French:* BIG LoPRIOR minus the mean of the five BIG portfolios, monthly. The sort uses the close at which the
  return starts (lag 0), so it includes the first bounce: flattering.
- *OSAP:* the decile of last month's losers (the long leg under the documented sign; the reader confirms the label
  against French's lowest decile on 1934 to 1987 first) minus the mean of the ten, with each month's first session
  set to zero, so every position is a session old. Beside it the same with that session, equal weights, and the
  monthly table without the smallest fifth of stocks.
- Both hold only the plain reversal. No published portfolio has the industry, announcement or turnover step, and
  the frozen rule runs on no other set the desk holds (the foreign panel has no share counts, earnings dates or
  industries; nothing from `ext/long_history` applies). So criterion 6 cannot be met. They show whether large
  losers beat large stocks on complete data, by era, and how much the one-day wait costs.

**What the data cannot decide.** The book's lead: tracking error about 4% a year over 8 years detects 4 points a
year, twice the expectation. The third falsifier fires in about four cases of ten even if the paper is right (my
arithmetic), because the paper itself puts the plain version at 0.18% a month from 2001; it is registered as the
brief asked and its outcome is named "published history". Rank correlation: spread assumed 0.12 a month, so 96
months detect 0.034 and fix the sign of 0.025; the paper's size is about 0.03 to 0.04.

**Data granularity.**
- *Decided on:* daily closes and volumes of t, share counts and industries by filing date, the acceptance time of
  a results filing to the second. No open, high, low or intraday price.
- *Filled as:* closing-auction orders placed by 15:50 New York time on the session after t. The store holds
  these closes for the whole period.
- *Coarser than the rule needs:* 3% to 6% of members' acceptance times are the publisher's estimates (20% in
  2026); a reaction day one session off still lies inside the three-session window. A release filed late is
  taken out late or not at all, which leaves news in S and biases towards zero. French is monthly at lag 0
  (flattering).

**Data warnings.** The delisted set: origin doubtful, a symbol is not a company, no delisting returns, split rows
missing before 28 March 2014; -30% is an assumption. Share counts, filings and industries are third-party builds
of SEC data, not checked against originals. The record is statistics only.

**Trials.** 2 cells; at most 60 registry rows. Deflated Sharpe on the 2 own trials and, beside it, with the 40 of
the four earlier reversal records (10 and a shared 30).

**If this version disappoints** (A13, own id, one change): hold three months in overlapping thirds, if reading 2
shows the rank correlation lasting into the second and third month; turnover and cost fall to a third.

**Lead's ruling before the freeze (23 Dec 2026).** The comparison of the French big losers with the mean of the big portfolios from January 2022 to October 2026 is a reported reading named "published history", not a falsifier: no published portfolio carries the industry, announcement or turnover step, and by the designer's arithmetic the plain version would fail that comparison in about four cases of ten even if the paper is right. Where the text above calls it the third falsifier, read "reported reading". Two falsifiers remain, both on the locked period.
