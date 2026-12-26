# Screens of the second scout's remaining ideas (26 Dec 2026)

All **screened, in-sample** at most. Development only (cut at 2021-12-31 on reading). Code: `scripts/research/search/literature/`
(rules written in the docstrings before the first figure), looks in its `trials.csv`, tables `lt28.csv`, `lt32.csv`, `lt35.csv`, `lt42.csv`, `lt45.csv`.
**No candidate.**

| Id | Idea | Status | Headline figure |
|---|---|---|---|
| LT32 | Credit level or yield curve as second key | dropped | against the plain trend +0.1 / +0.5 / -1.1 points a year (none beyond chance), 4 to 10 log points less loss saved per fall |
| LT28 | US unemployment key on 27 foreign indices | dropped | return 11.0% against 9.3% (trend), largest loss -46% against -35% |
| LT33 | Insiders in aggregate as the way back in | dropped (too few falls to judge) | at most 1 to 3 falls in the usable span |
| LT35 | Afternoon after a Treasury auction | dropped | TLT 8.6 bp gross (se 4.5), 492 of 798 bp in 2021; IEF 0.6 bp |
| LT42 | Index deletions held for years | dropped | -3.8 points a year against small value, loss -69% against -46% |
| LT43 | German index changes predicted | needs data | free-float market value is not in the store |
| LT45 | Desk's filter against live trend funds | measured | simulation minus fund +0.5, +0.9, -1.1 points a year |

**What I learned (read first).** No second key tried so far beats the plain trend filter at equal footing: each one only keeps the money
invested longer, so it earns a little more and loses more in falls. A simulated trend rule comes within about 1 point a year of the live
fund that runs it, but single years differ by -7 to +10 points from timing alone.

## Entries

### LT45: the desk's filter against live trend funds            status: measured (not a strategy)
- Group:        method
- Evidence:     Pacer's tracker sheet read as the PDF (full rule, 23 Dec 2026 edition; only the rule was used); the upper trigger of October 2020 from a search summary of Pacer's announcement.
- Data:         `ext/etf_daily` PTLC (clean), PTMC and PTNQ (raw, cut on reading), SPY, IJH, QQQ; 22 June 2015 to 2021.
- Screen:       A) published rule on the index fund, less 0.60% fee, against the trend fund:

| Fund | Simulated | Fund | Gap a year | Largest loss sim / fund | Tracking volatility | Correlation |
|---|---|---|---|---|---|---|
| PTLC (S&P 500) | 9.6% | 9.1% | +0.5 | -28% / -27% | 4.7% | 0.95 |
| PTMC (S&P 400) | 7.5% | 6.6% | +0.9 | -24% / -21% | 6.8% | 0.86 |
| PTNQ (Nasdaq-100) | 13.1% | 14.2% | -1.1 | -29% / -28% | 4.1% | 0.97 |

  B) the desk's rules on SPY beside PTLC with its fee added back (fund 9.7%, loss -27%): trend 11.0% (-21%), turning point 11.1% (-30%), unemployment gate 13.5% (-34%).
  These gaps are differences of **rule**, not of practice.
- Reading:      the mean gap over three funds is 0.1 point a year: no sign that a daily-close simulation with lag 1 is flattering. The yearly gaps are large (PTLC -5.9 in 2019, +10.4 in 2020),
                so one year of live trading says nothing about a filter. The first run missed the upper trigger and was 8 to 12 points off in 2021 (both runs are in `trials.csv`).
- Weak points:  6.5 years, one short fall and one slower one; the collision of the price and slope rules is my reading; index changes of 2017 not modelled.
- Verdict:      deduct fee and costs from filter results, nothing more on this evidence.

### LT43: German index changes predicted before the announcement            status: needs data
- Data:         `ext/de_midcaps` has membership with announcement dates, prices and volume (so turnover), but **no shares outstanding and no free float**, on the day or at all. The ranking cannot be rebuilt.
                Its data note also forbids counting any result. Needed: Deutsche Boerse's monthly index ranking lists (as published then), and prices of dead names.
- Screen:       none run. Source not read beyond the scout's digest.

### LT42: index deletions held for years            status: dropped
- Group:        reversal, forced flow
- Evidence:     scout's summary only (not re-read; the form is "buy deletions, hold up to five years").
- Data:         events area's panel with dead names, 2016-2021. Events counted first: 369 removals (221 S&P 400, 148 S&P 500), **167 usable** (101 and 66), 18 to 35 a year, 67 names held on average.
- Screen:       buy the session after the effective day, hold to end 2021, equal weight, 5 or 15 bp a side.

| Against | Return a year | Benchmark | Largest loss | Difference a year (t) | Alpha, beta | 2016-18 / 2019-21 |
|---|---|---|---|---|---|---|
| A: small value fund IWN | 7.9% | 14.6% | -69% / -46% | -3.8 (-0.55) | -6.4, 1.16 | -17.0 / +8.7 |
| B: equal weight, same size | 7.9% | 14.6% | -69% / -43% | -3.2 (-0.43) | -7.9, 1.31 | -11.1 / +4.3 |

- Reading:      a high-beta basket of broken companies; its good half is the 2020-21 rebound.
- Verdict:      dropped: behind both comparisons with a much larger loss. Five years at most cannot answer the published five-year claim.

### LT35: the afternoon after a Treasury auction            status: dropped
- Group:        flow, intraday
- Evidence:     New York Fed staff report 1188 as read by the scout (not re-read).
- Data:         Alpaca minute bars of TLT and IEF, 2016-2021; `ext/calendars` auctions. Buy 13:05 New York, sell at the last bar; 1 bp a side.

| Variant | Auctions | Gross bp (se) | Net bp | 2016-18 / 2019-21 gross |
|---|---|---|---|---|
| A: TLT after 30y and 20y | 93 | 8.6 (4.5), median 13 | 6.6 (about 1% a year) | 3.8 / 11.6 |
| B: IEF after 7y and 10y | 153 | 0.6 (1.0) | -1.4 | 1.3 / -0.1 |
| C: other days, TLT / IEF | 1254 | -0.4 (1.0) / -0.4 (0.4) | | |

- Reading:      a dip and recovery may exist in the 30-year sector, as the published work says. 62% of the sum is 2021; without it the mean is about 4 bp, under the bar of 6 fixed beforehand.
- Verdict:      dropped: one year carries it, about 1% a year at best, and it needs an automated order at 13:05.

### LT33: insiders in aggregate as the signal to come back            status: dropped (too few falls to judge)
- Data:         `ext/sec_insider_trading` from January 2006 by filing day. "Opportunistic" purchases need three years of an insider's history (2009 on), and a top-tenth-of-the-past threshold more.
                Falls of 20% from 2009 to 2021: one on SPY (2020); three on the total market (2011 at -20.3%, 2018 at -20.4%, 2020), two of them only just. 2007-09 lies before the signal can be formed.
- Screen:       not run, as ordered. It would rest on the 2020 rebound.

### LT28: the unemployment gate abroad, with the US key            status: dropped (as a gate abroad)
- Group:        market timing
- Evidence:     scout's pages (not re-read; Philosophical Economics said the US key did well abroad).
- Data:         set L of `pf_gates_abroad` (27 indices to 2021), US first prints of unemployment. One form: out = index under its 10-month mean AND US unemployment above its 12-month mean; quarters, lag 1, 10 bp.
- Screen:       mean over countries, with the two rules already there on the same days:

| Rule | Return | Largest loss | Invested | Gain against own share, points (95%) | Loss saved per fall against own share, log points (95%) |
|---|---|---|---|---|---|
| Held | 9.3% | -61% | 100% | | |
| Plain trend | 9.3% | -35% | 68% | +0.9 (-1.5 to 3.5) | +10.6 (2.5 to 18.4) |
| Turning point | 10.1% | -40% | 83% | +1.0 (-0.7 to 2.8) | +9.5 (2.0 to 17.0) |
| US key | 11.0% (2x cost 10.9%) | -46% | 88% | +1.8 (-0.4 to 4.2) | +8.9 (-3.7 to 23.3) |

  256 falls, 16 three-year windows. US key: windows won 6 of 16; loss saved without 2007-09 +2.2 (-4.2 to 11.6); gain to 1994 +0.9, 1995 to May 2013 +3.3, June 2013 to 2021 **-0.8**.
  Against the trend rule: growth +1.5 a year (0.1 to 2.7), gain at own exposure +0.9 (-0.3 to 2.1), 12 log points **more** lost per fall; smaller largest loss in 2 of 27 countries (more growth in 24, more gain in 23).
- Reading:      abroad the key mostly keeps the money in. The extra growth is real against the trend rule but is the extra exposure; the protection is no longer shown.
- Verdict:      dropped as a foreign gate; `pf_lt05` stays a US result. Own-country keys still need data.

### LT32: credit level or yield curve as the second key            status: dropped
- Group:        market timing, macro
- Evidence:     Quantpedia part 3 (page digest): it uses 10-year above 3-month only **together with** trend and three growth series, assembled step by step. Harris (SSRN 7567001): search summary of the abstract only; out when the
                high-yield spread is at least 6.5 points and not 2 below its six-month high; he reports that it misses falls without credit stress.
- Data:         what the store holds, known on the day: Baa and Aaa monthly from 1919 and daily from 1986, Treasury yields from 1953/1962 (market rates, not revised). High-yield spread only from December 2023 (locked), so Harris is carried to Baa less 10-year as ratios.
- Screen:       A) price under its 10-month mean AND spread in the top fifth of its past; B) price under AND curve inverted in the last 12 months; C) the spread rule alone. Quarters, lag 1. 13 falls of 20% on the US market 1961-2021.

| US market | Return | Largest loss | Invested | Gain against own share | Loss saved per fall (95%) | Falls won | Minus trend: gain / raw loss per fall |
|---|---|---|---|---|---|---|---|
| Held | 10.6% | -55% | 100% | | | | |
| Trend | 9.8% | -30% | 75% | +0.5 | +14.8 (7.7 to 23.2) | 13 of 13 | |
| Turning point | 10.6% | -32% | 88% | +0.4 | +10.2 (3.4 to 17.9) | 10 | -0.1 / -10.9 |
| Unemployment gate | 11.7% | -34% | 88% | +1.5 | +11.6 (1.6 to 23.6) | 6 | +1.0 / -9.3 |
| A: credit | 10.5% | -34% | 85% | +0.5 | +10.6 (0.2 to 22.3) | 6 | +0.1 / -9.2 |
| B: curve | 11.1% | -54% | 90% | +1.0 | +6.5 (-0.7 to 14.9) | 5 | +0.5 / -15.4 |
| C: spread alone | 7.6% | -34% | 60% | -0.6 | +5.2 (-5.3 to 16.0) | 6 | -1.1 / -3.4 |

  Double costs change returns by 0.1 point at most. Published winners: the same order (A +0.1, B -0.3, C -2.3 points against trend). N5 and S5 have 4 falls only: nothing can be read.
  Gain by period, market: A 0.7 / 0.6 / 0.1, B 0.9 / 1.5 / -0.2, C -0.7 / -0.1 / -2.0 (1961-86, 1987-2012, 2013-21).
- Reading:      no second key here adds to the filter. The curve key loses the protection altogether; the spread alone sells late and buys late.
- Verdict:      dropped, all three.
