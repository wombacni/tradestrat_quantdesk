# Strategy hunt: event-driven rules (note of 23 Dec 2026)

Six rules for a backtest. No return was computed; counts are mine, from the local store (survivor tickers only,
price at least USD 5). Published figures are gross unless stated. Closest knowledge-base entries:
`qm_episodic_pivot`, `swing_ndx100` / `swing_sp500` (setup S4), `idea_w4_01`, `idea_w4_02`, `idea_w4_06`,
`idea_w4_08`, and candidate E1 of `earnings_events.md`.

## What the event files hold (measured)

| File | Content | Usable as an event? |
|---|---|---|
| Earnings calendar | 262,402 releases, 94% outside the session, `first_tradeable_session` given. Outside-session releases with a store price, by median dollar volume of the 60 sessions before: USD 5M to 100M 3,722 (2019) to 5,136 (2025) a year; 100M and more 1,460 to 2,739; 1M to 5M 1,155 to 1,509 | Yes |
| Same, date forecast | Release of the same fiscal quarter a year earlier plus 364 days (185,787 cases, 2013 on): median error 1 day, 61% within 3 days, 85% within 7, 82% in the same calendar month | Yes, by month; weak by day |
| 8-K items | 3.75M rows with item code and acceptance time. Text is parsed only for 2026 (140,795 rows). Per year: 2.02 about 17,000, 8.01 16,000 to 19,000, 7.01 14,000 to 17,000, 2.01 1,000 to 2,000 | Buybacks, spin-offs, special dividends cannot be told apart before 2026 |
| Splits | 1,720 forward (about 100 a year), 3,933 reverse; dated to a window between two filings, median 358 days wide | No. Needs a dated split list (a retrieval) |
| Dividends | 397,975 per-share statements with the filing's acceptance time, no ex-dates. Quarterly increases of 10% or more: 97 to 260 a year; first quarterly declarations 35 to 150 a year from 2013. Ex-dates can be read from the store instead (step in `close` / `close_raw`) | Yes |
| Index membership | S&P 500 leavers 14 to 29 a year since 2010, 4 to 14 of them with a store price 60 days later; Nasdaq-100 3 to 16, 2 to 12 with a price | Yes, few |

Shared rules below. *Universe*: US common stocks, `close_raw` at least USD 5, median dollar volume of the prior 60
sessions USD 5M to 100M (run also for 100M and more). *Event day 0*: `first_tradeable_session` of a release with
session `after_close` or `pre_market`. *s*: standard deviation of the stock's daily return minus the equal-weight
universe return, sessions -61 to -2. *Cut-offs*: percentiles of the previous calendar quarter's events. *Slots*:
N equal slots of 1/N, no rebalancing while held, no stop, no leverage; when candidates exceed free slots the
highest score goes first; nothing is sold early; idle slots earn the T-bill rate. *Comparison*: equal weight of
all universe stocks with the same kind of event, entered and held the same way, scaled to the book's daily
exposure; and the universe equal weight. Periods: 2013 to 2026 on survivors (labelled), 2019 to 2026 with the
delisted set once it is ruled on.

## E1b. Earnings-reaction book (prices and announcement time only)

Buys the strongest reactions to earnings and holds them a quarter: the price move on heavy volume carries news
(sales, margins, guidance) that slow holders trade on for weeks.

- Sources: Brandt et al. 2008 [6]: sort on the announcement return, 1987-2004, 7.55% a year long-short, 12.5%
  with the earnings surprise; in the 1,000 largest firms the top cell earned 2.97% in 60 days against -0.58% for
  the bottom; positions start on day +2. Garfinkel and Sokobin 2006 [7]: 45,187 announcements 1985-1998, the
  60-day size-adjusted return is 1.39% after high unexpected volume, about 1.5 points above low (t 9.5).
  Chan, Jegadeesh, Lakonishok 1996 via [8]. Against: Martineau [14], no drift outside microcaps since 2006 for
  surprises; Christensen et al. 2026 [13], post-2016 returns consistent with efficient prices; Subrahmanyam [14],
  t 1.43 without microcaps, 2001-2024.
- Rule: z = (close0 / close-1 - 1 minus the universe's) / s; V = volume0 / median volume of sessions -61 to -2.
  Qualify if z is at or above the 90th percentile cut-off and V is at least 2. **Buy at the close of day 1**
  (lag 1: the session return and volume are complete only at the close of day 0; this is also where the papers
  start). Sell at the close of day 61. N = 30. Grid: hold 5, 20, 60. Labelled upper bound: buy at the close of
  day 0. Tradable same-day variant: score on the opening gap alone (open0 / close-1, known at 09:30), no volume
  condition, buy at the close of day 0.
- Events: 370 to 510 a year before the volume condition (top decile of the counts above); 150 to 270 in the
  large band.
- Different from `qm_episodic_pivot`: that rule took any 10% gap (no calendar, so bids, offerings and trial
  results were in it), a fixed threshold, a stop at the gap day's low and a 10-day trail, and was measured
  against T-bills. Here: earnings days only, a score in units of the stock's own move ranked against the quarter,
  no stop, a fixed hold, and the comparison is other announcers. Different from S4: all liquid mid-size stocks
  instead of index leaders with a buy-stop (140 and 466 trades in 12 to 18 years).
- Expect 0 to 4 points a year over the comparison; beta near 1 to mid caps. Fails if the reaction is complete on
  day 0. Version 2: a ranking model trained on 2013-2018 (z, gap share of the move, V, 12-month return, previous
  reaction), tested on 2019-2026.

## E2. Pre-announcement book, volume-concentrated stocks

Holds, each month, the stocks due to report whose trading bunches around their reports: attention buying lifts
them into and through the report; the sellers are holders who do not time the calendar.

- Sources: Frazzini and Lamont 2007 [1]: expected announcers (same month a year ago) minus the rest 61 basis
  points a month, 1973-2004, value-weighted; **153 in the top quintile of volume concentration, 39 in the bottom**;
  25 bp in the 10 sessions before, 21 around, 30 after. Barber et al. [2]: US 1991-2010, 1.648% against 0.889%
  a month. Savor and Wilson [3]: weekly, 0.39% equal-weighted and 0.23% value-weighted, 1974-2009. Against:
  Heitz et al. 2020 [4], the US premium has gone; `idea_w4_02`, 0.11% a week in large firms 2009-2022.
- Rule: at the last close of month m-1, expected announcers are universe stocks whose release for the same fiscal
  quarter a year earlier, plus 364 days, falls in month m. C = share volume in the last 8 release months / share
  volume of the last 24 months, lagged 3 months (source: 16 of 48; grid of one). Hold the top quintile of C,
  equal weight, at most 40 names (highest C first), 1/40 each, rest in T-bills. Sell at the last close of month m.
- Events: 1,200 to 1,720 stocks in the band, so 4,800 to 6,900 expected-announcer months a year; about 1,000 to
  1,400 in the top quintile. Test 2012 to 2026.
- What changes against `idea_w4_02`: that figure is the average large firm. The published premium is four times
  larger in the concentrated quintile and larger equal-weighted than value-weighted, and a monthly hold trades
  once a month instead of weekly.
- Expect 0 to 0.5% a month over the comparison. Fails if the premium moved to other dates [4]. Version 2: the
  12-month winners among expected announcers, bought 5 sessions before the forecast date and sold the session
  before it (Aboody et al. 2010 [5]: +1.58% in the 5 days before, -1.86% after, top percentile, 1971-2005); the
  Nasdaq-100 leaders board is the natural universe.

## E3. Confirmed-surprise book (streak plus revenue)

Buys earnings beats that repeat and are backed by sales: investors treat a repeat as luck, and sales-driven
growth persists longer than cost cuts.

- Sources: Loh and Warachka 2012 via [8]: 0.957% a month, quintile long-short, 1987-2009, price above USD 5.
  Jegadeesh and Livnat [9]: 165,708 firm-quarters 1987-2003, six-month abnormal return 8.41 points higher for
  high revenue and high earnings surprise than low and low; significant in small firms, not in large.
- Rule: knowledge time = the later of the release and `statement_accepted_at` (the figures come from the 10-Q;
  for these events the median wait is 2 days, the 90th percentile 29). This removes E1's missing live source: the
  rule waits for the filing. Qualify if `sue` > 0 now and at the previous release, `sue` at or above the 80th
  percentile and `revenue_sue` at or above the 80th percentile. Buy at the close of the session after the
  knowledge session; hold 60 sessions (grid 20, 60, 120); N = 30.
- Events: 331 to 451 a year, 2019-2025 (244 to 415 with a store ticker; liquidity band not joined).
- First, free: the store's published deciles of `EarningsStreak` and `RevenueSurprise`, top against all, 2013-2025.
- Expect 0 to 3 points a year over the comparison. Version 2: require E1b's z above the median as well.

## E4. Held gap against faded gap

Splits the day-0 reaction into the overnight gap and the session: a gap that the session confirms was bought by
funds; a gap sold during the session was retail buying at the open.

- Sources of the parts: Berkman et al. 2012 [10] (high-attention stocks +13 bp overnight, -13 bp in the session,
  1996-2008); a working paper on overnight returns after earnings [11] (after the largest positive surprises the
  session returns are strongly negative). **My combination; I found no test of this sort.**
- Rule: ON = (open0 / close-1 - 1 minus the universe's) / s; ID = (close0 / open0 - 1 minus the universe's) / s.
  Book A, held gap: ON at or above the 80th percentile and ID > 0. Book B, faded gap: same ON, ID < 0 (the
  control, expected worse). Book C, reclaimed: ON at or below the 20th percentile and ID at least +1. Buy at the
  close of day 1, hold 20 sessions (grid 5, 20), N = 20 each.
- Events: at most 740 to 1,030 a year pass the ON cut-off; the split by ID needs returns and was not counted.
- Expect: unknown. It tells whether the make-up of the reaction should enter E1b's score.

## E5. Index leavers

Buys stocks dropped from the S&P 500 or Nasdaq-100 after the forced selling: index funds sell regardless of price.

- Source: Research Affiliates 2024 [12]: leavers beat the market by more than 5% a year for five years, 1991-2023;
  additions lag by 1 to 2% in the year after; not ahead in the last decade.
- Rule: a ticker leaves the membership file and has a price 20 sessions later (drops takeovers). Buy at that
  close. Hold 1,260 sessions. All names held, equal weight, at most 5% each, reset to equal on the last close of
  January, rest in T-bills. Comparison: equal weight of current members.
- Events: 4 to 14 a year (S&P 500), 2 to 12 (Nasdaq-100). Before 2019 leavers that later died are missing, which
  flatters the result; `idea_w4_06` covers additions only.

## E6. Dividend starters and raisers

- Source: Michaely, Thaler, Womack 1995 via [8]: 0.625% a month after initiations, 1964-1988; nothing later read.
- Rule: (a) first ex-date in the store after 504 sessions without one; (b) a declared quarterly dividend at least
  10% above the previous quarter's, known at the filing's acceptance. Buy at the next session's close, hold 252
  sessions, N = 30. Events: 35 to 150 and 97 to 260 a year.

## Ranking

1. **E1b**: most events, sources from both sides, and it settles the parked E1.
2. **E2**: the only rule that needs no reaction to news; largest published effect in the cell chosen.
3. **E3**: uses the unread figures and has a free first step.
4. **E4**: cheap once E1b is coded; decides its score.
5. **E5**: published 5% a year, but few events and biased data before 2019.
6. **E6**: old evidence, slow.

## Sources

| # | Source | URL | Read |
|---|---|---|---|
| 1 | Frazzini, Lamont 2007, NBER w13090 (draft Dec 2006) | https://pages.stern.nyu.edu/~afrazzin/pdf/The%20earnings%20announcement%20premium%20and%20trading%20volume%20-%20Frazzini%20and%20Lamont.pdf | Text on Tables III, IV, VI, VII and the volume sort; table cells not |
| 2 | Barber, De George, Lehavy, Trueman, draft 2011 (JFE 2013) | https://en-coller.tau.ac.il/sites/nihul_en.tau.ac.il/files/media_server/Recanati/management/seminars/account/barber.pdf | Abstract, Table V |
| 3 | Savor, Wilson, draft Dec 2011 (JF 2016) | https://faculty.wharton.upenn.edu/wp-content/uploads/2012/04/Draft20111215p_edited.pdf | Introduction, text on Table I |
| 4 | Heitz, Narayanamoorthy, Zekhnini 2020, working paper | https://www.iimb.ac.in/ARC2020/Papers/The_Disappearing_Earnings_Announcement_Premium.pdf | Search excerpt of the abstract (page refused) |
| 5 | Aboody, Lehavy, Trueman 2010, RAS 15(2) | https://ideas.repec.org/a/spr/reaccs/v15y2010i2d10.1007_s11142-009-9104-9.html | Search excerpt of the abstract |
| 6 | Brandt, Kishore, Santa-Clara, Venkatachalam 2008 | https://quantpedia.com/strategies/post-earnings-announcement-effect/ | Abstract and Table 7 as quoted there (paper refused) |
| 7 | Garfinkel, Sokobin 2006, JAR 44(1) | https://www.biz.uiowa.edu/faculty/jgarfinkel/pubs/drift_JAR.pdf | Abstract, definitions, text on Table 2 |
| 8 | Chen, Zimmermann, signal documentation | https://raw.githubusercontent.com/OpenSourceAP/CrossSection/master/SignalDoc.csv | Rows of the signals named |
| 9 | Jegadeesh, Livnat, draft 2004 (JAE 2006) | https://pages.stern.nyu.edu/~jlivnat/JAE%20submission.pdf | Data section, text on Table 7 |
| 10 | Berkman, Koch, Tuttle, Zhang 2012, JFQA 47(4) | https://kuscholarworks.ku.edu/bitstream/1808/10965/1/Koch_Paying%20Attention.pdf | Search excerpt |
| 11 | "Overnight Stock Returns Post Earnings", SSRN 3293638 | https://www.scribd.com/document/721180051/SSRN-id3293638 | Search excerpt; authors not confirmed |
| 12 | Arnott, Henslee 2024, "Nixed" (Research Affiliates) | https://fortune.com/2024/08/18/beat-sp500-stocks-indexes-dumped-nasdaq-100-russell-1000-nixt/ | Press summary (the firm's PDF did not load) |
| 13 | Christensen, Timmermann, Veliyev 2026, arXiv 2601.08962 | https://arxiv.org/abs/2601.08962 | Abstract |
| 14 | Martineau 2022; Subrahmanyam 2025 | see `earnings_events.md` | As read there |

**Not verified.** Table cells of [1], [3], [9]; the papers behind [4], [5], [6], [10], [11], [12]; Lerman,
Livnat, Mendenhall 2008 and Lou, Polk, Skouras 2019 (not read, not used for a figure); long-leg returns alone
(most figures are long-short); any figure after costs; the share of top-decile reactions with volume at least 2;
counts with the delisted set; ex-dates read from price steps; calendar times against SEC originals. The expected
ranges are my judgement from the sources, not measurements.
