# Area `breadth_gates` (and `cross_fund`): market breadth and put/call as warning inputs, funds across assets

State: 27 Dec 2026, first agent. **No new candidate.** IN42 should be downgraded. Everything is screened, in-sample,
to 2021-12-31; signals lagged one day; 2022 on not read. Looks: `scripts/research/search/breadth_gates/trials.csv`
(170 rows, 127 distinct; the rest are reruns after two crashed runs, kept). The plan (variants) is in `bg.py`, written
before the first return; the checks on `BG06` (`s2b`, `s2c`) were added after its first figure and only try to break it.

## All ideas

| Id | Idea | Status | Headline figure |
|---|---|---|---|
| `BG01` (N23, N19) | IN42's washout on other data | **replication fails before 2001**; holds 2001-21 on S&P members | 1927-2000, 10 industries: alpha -0.4% a year (t -0.7); 2001-21 members: 3.2% (t 3.9) |
| `BG02` | IN28 on other markets | not run again (`IN37` did it) | Europe -10 to 2 bp: nothing |
| `BG06 v1` | Breadth thrust as an early way back over the 10-month filter | **interesting, not proven** | 2001-21 11.9% a year, loss -20%, against 8.9%, -21% for the filter; nothing 1927-2000 on the industry proxy |
| `BG06 v2` | Washout then recovery of the share above 50 days | dropped | loss -53% |
| `BG03` (N22) | Share of members above the 200- or 50-day mean as exit | dropped | 6.8% against 8.9% (200 days), 4.9% (50 days) |
| `BG04` | New highs less new lows as exit | dropped | 8.0% and 8.3% against 8.9%, loss -34% against -21% |
| `BG05` | Advance-decline line under its mean, divergence | dropped | line: 8.4%, -34%; divergence almost never acts |
| `BG07` (N20) | Put/call extremes as contrarian timing | dropped | alpha -0.5%, -0.1 and 0.1% a year, t under 0.3 |
| `BG08` | Vote of trend, breadth, VIX curve | dropped | 9.9% against 10.3% for the trend alone |
| `CF24` (N24) | Producer shares after their commodity | dropped | alpha -5.2% a year |
| `CF25` (N25) | Morning moves of credit, copper, dollar, rates lead funds | dropped | gross -0.1% a year, net -3.8% |
| `CF26` (N26) | Neighbour momentum across 20 funds | dropped | Sharpe 0.57; each fund's own trend 0.66 |
| `CF27` (N27) | Strong less weak sectors before month end | dropped | -0.6% a year, alpha 0.0 |

## What I learned (read this first)

1. **Buying a washout in an uptrend is a feature of the market since 2001, not a law.** On industry breadth the same rule
   earns nothing 1927-2000 and loses 1950-1975 (alpha -2.0%, t -2.8). The index then tended to go on after a down day.
   Quote `IN42`, and by extension the 15:40 dip rules, with that sentence.
2. **Breadth as an exit adds nothing to the plain trend filter.** Every level, high-low and advance-decline form saved
   less per fall than the 10-month filter or about the same, and returned less on the index.
3. **The one breadth use that looked good is the way back in**, and it rests on 2001-2021 only.
4. **Put/call ratios to 2019 carry nothing for the index**, and the published files are not as-first-printed.
5. **Few falls.** The algorithm counts 10 falls of 14% or more in 2001-2021; they are **six separate episodes**
   (2001-03, 2007-09, 2010, 2011, 2018, 2020; 2015-16 does not reach 14%). Two carry almost all of the loss saved by
   every rule. Member breadth cannot be tested on earlier falls; industries are the only substitute.
6. **The daily store is not survivorship-free before 2016**: it prices 53% of S&P 500 members in 2005, 58% in 2007, 73% in
   2015, 89% in 2021 (Nasdaq-100: 56 of 100 in 2007). For breadth *shares* this mattered little where it can be checked
   (2017-21 against all members: correlation 0.998, same washed days 53 of 54, same six thrust days within a day). It
   cannot be checked in 2007-09, where it matters most.

## Entries

### BG01: IN42's washout rule on other data (N23, N19)          status: screened, replication fails before 2001
- Group:        reversal, conditioned on trend
- Thesis:       broad selling in an uptrend is forced selling; the index recovers over the next days.
- Rule:         frozen. At least 8 of 9 units under their own 10-day mean and the index above its 200-day mean: hold 3 days.
- Data:         S&P 500, Nasdaq-100 members (`daily`, survivors), S&P 600 members (`us_panel`), French 10 and 30 industries;
                SPY, QQQ, IWM; to 2021. 2 bp (IWM 5) a side. The engine gives `IN42` back exactly (3.5%, Sharpe 0.76).
- Screen:       "bp" = a day on the three days after a signal; "other" = index under its 10-day mean but breadth not washed.

| Set, years | Signal days a year | Return, loss | Alpha (t) | bp / other / all days |
|---|---|---|---|---|
| `IN42` itself (9 sector funds), 2001-21 | 24 | 3.5%, -10% | 2.9 (3.4) | 15.7 / 3.4 / 3.4 |
| S&P members, share 8/9 as written, 2001-21 | 4.7 | 0.9%, -4% | 0.8 (2.1) | 21.7 / 7.2 / 3.4 |
| S&P members, share 70% (same frequency as `IN42`) | 24 | 3.9%, -10% | 3.2 (3.9) | 17.3 / 2.3 / 3.4 |
| The same, 2001-09 / 2010-21 | 18 / 29 | 3.1% / 4.4% | 3.2 (3.0) / 2.5 (2.0) | 19.0 / 16.6 |
| All members incl. dead, 8/9, 2017-21 | 6 | 1.4%, -4% | 0.6 (0.5) | 25.9 / 5.7 / 6.9 |
| Nasdaq-100 members to QQQ, 8/9 / same frequency, 2007-21 | 9 / 28 | 1.5%, -9% / 2.8%, -17% | 0.6 (0.6) / 0.2 (0.1) | 19.2, 11.5 / 7.5, 7.3 / 6.9 |
| S&P 600 members to IWM, 8/9 / same frequency, 2017-21 | 3 / 17 | 0.2% / 2.3% | 0.0 (0.0) / 1.5 (0.7) | 12.0, 16.2 / 3.4, -0.1 / 5.2 |
| **10 industries to the US market, 1927-2000** | 30 | 0.5%, -46% | **-0.4 (-0.7)** | **2.7 / 5.3 / 2.9** |
| The same, 1927-49 / 1950-75 / 1976-2000 | | 1.6% / -1.1% / 0.9% | 1.0 (0.8) / -2.0 (-2.8) / -0.4 (-0.4) | |
| 30 industries, 1927-2000 | 20 | 0.1%, -46% | -0.6 (-1.0) | 1.9 / 5.1 / 2.9 |
| 10 / 30 industries, 2001-21 | 25 / 17 | 3.6% / 2.6% | 2.9 (3.4) / 2.1 (2.8) | 15.7, 16.4 / 2.4, 4.5 / 3.6 |

- Against the plain rule (index under its 10-day mean): Sharpe difference never clearly positive (same-frequency members
  -0.08 to 0.49, 95%); 1927-2000 clearly negative (-0.33 to -0.05).
- Reading:      the 2001-21 result does not depend on how breadth is measured. That is not new evidence: same index, same
                years. The new years say no. QQQ and IWM are weak (no alpha against the same exposure).
- Verdict:      **IN42 should lose its "candidate" mark**, or carry "post-2001 only; absent 1927-2000".
- Next step:    none on history. A read of 2022 on would test persistence of the recent regime, nothing more.
- `BG02` (IN28): no new look. `IN37` already ran the fear rule on 15 indices (US 12 to 27 bp, Europe -10 to 2, Japan and
  Korea 13 at t 1.5): a partial failure abroad. It cannot be run on 1928-2000 here (needs opens and the VIX).

### BG06: breadth thrust as the way back in          status: v1 interesting, not proven; v2 dropped
- Thesis:       after a washout, a burst of advancing stocks marks the turn before the 10-month mean does.
- Rule v1:      10-day exponential mean of the members' advancer share goes from under 0.40 to over 0.615 within 10 days:
                in for 126 days, whatever the filter says. (On S&P members this fires far more often than Zweig's NYSE
                original: 22 clusters in 21 years.)
- Screen:       SPY 2001-02 to 2021, 2 bp. v1 11.9% a year, loss -20%, average exposure 0.84; the filter 8.9%, -21%, 0.74;
                held 8.2%, -55%; same constant exposure 7.3%, -48%. Gain against same exposure 3.8 points (95% 0.6 to 7.5);
                over the filter 3.0 (0.8 to 6.2). Loss saved per episode 24.5 log points (-1 to 51), 3 of 6 helped, the filter
                25.3 (2 to 50), 5 of 6. v2: 8.0%, -53%.
- Checks on v1: quarter days moved by 1 to 4: +2.9 to +3.3 over the filter. 63 days: +2.7; 252 days: +4.0 with loss -34%.
                2001-09 +2.8, 2010-21 +3.2; best year 2009, 18 of 63 log points. A control without breadth (a 10-day index
                rally, as many triggers) is as good in 2010-21 (+3.6) and fails 2001-09 (-3.3, loss -44%): **the difference is
                that breadth gave no thrust inside 2008**.
- Against it:   on 49 and 30 industries, thresholds widened to the same frequency (counts only): 2001-21 +2.8 and +3.1
                (same as members), **1927-2000 +0.5 and +0.25** (intervals around zero) with loss -63% and -62% against -49%.
                Without the frequency matching the loss is -80% to -85%. The same pattern as `BG01`.
- How often:    it differs from the filter on 11% of days and halves the number of times out (6 spells in 21 years
                against 12): **it acts rarely**, a few times a decade.
- Reading:      one of about a dozen gates looked at, the best one, on six falls. Not shown to hold on unseen years.
- Verdict:      interesting, not proven; not a candidate.
- Next step:    only if wanted: NYSE advance and decline counts before 2000 (not in the store) to run the rule itself.
- Owner's work: a daily check, a few orders a year. SPY in paper; an S&P 500 UCITS fund with real money.

### BG03, BG04, BG05: breadth as an exit          status: dropped
SPY 2001-02 to 2021, quarters form (sessions 5, 10, 15, last), the same days for all. "Saved" = log points of loss saved
per episode against the constant exposure (95%, bootstrap over six episodes). "Over filter" = points a year (95%).

| Gate | Return, loss | Gain vs same exposure | Saved per episode, helped | Over filter | Spells out in 21 years |
|---|---|---|---|---|---|
| held | 8.2%, -55% | | | | |
| 10-month filter | 8.9%, -21% | 1.6 (-1.8 to 5.8) | 25 (2 to 50), 5/6 | | 12 |
| turning point | 9.7%, -30% | 1.6 (-1.1 to 4.4) | 19 (-2 to 41), 2/6 | 1.1 (-1.9 to 3.8) | 13 |
| share above 200d < 50% | 6.8%, -36% | -0.6 (-3.7 to 2.8) | 21 (3 to 42), 5/6 | -1.9 (-6.4 to 0.7) | 12 |
| share above 50d < 50% | 4.9%, -28% | -1.6 (-2.7 to -0.5) | 15 (3 to 27), 6/6 | -3.7 (-6.8 to -1.2) | 33 |
| filter and 200d share | 7.2%, -36% | -0.3 (-3.6 to 3.4) | 21 (3 to 43), 5/6 | -1.4 (-6.0 to 1.0) | 11 |
| highs less lows | 8.0%, -34% | 0.3 (-1.7 to 2.7) | 18 (1 to 41), 4/6 | -0.7 (-5.0 to 2.2) | 16 |
| highs less lows and filter | 8.3%, -34% | 0.5 (-2.0 to 3.7) | 19 (1 to 43), 4/6 | -0.3 (-4.4 to 2.3) | 11 |
| AD line under 200d mean | 8.4%, -34% | 0.7 (-1.7 to 3.6) | 18 (-4 to 44), 2/6 | -0.1 (-4.3 to 2.7) | 8 |
| AD divergence | 7.8%, -54% | -0.3 (-0.6 to 0.1) | 0 | | 1 |

- On the momentum books (survivor breadth): S&P five names 2005-21, filter 17.7% / -29%, 200d share 16.5% / -30%, filter and
  share 17.9% / -29% (differs from the filter on 0.6% of days), plain 15.8% / -67%. Nasdaq five names 2008-21: the 200d share
  gives 22.3% / -36% against 19.5% / -36% for the QQQ filter (+2.1, 0.4 to 5.4), plain 25.2% / -46%: no gate reaches holding,
  and the gap rests on 2008.
- Breadth on earlier falls: not testable with members. With industries the desk already dropped it (`pf_breadth`).
- Verdict:      dropped. Breadth says what the price filter says, later or more noisily.

### BG07: put/call ratios (N20)          status: dropped
- Data:         `ext/cboe_putcall`: total from 1995-09 (ratio only until 2003-10), equity and index from 2003-10, VIX
                options from 2006; all end 2019-10-04. **Not safely as published on the day**: current and archive files
                disagree on 1,335 days (index), 321 (total), 286 (equity) of 2006-12, cleared OCC volume (known later)
                was used 2006-11 to 2012-05, and there is no live feed. Cboe terms: local research only.
- Screen:       10-day mean against its trailing 252 days, SPY, 2 bp, to 2019-10. v1 total ratio above its 90th percentile,
                hold 10 days: alpha -0.5% a year (t -0.3), 2.5 signals a year. v2 out while under the 10th percentile: 7.5%
                against 8.5% held, gain against same exposure -0.1. v3 equity ratio (2004-11 on): alpha 0.1% (t 0.1), 3.9%
                in 2004-07, -0.8% after. The VIX in the same forms: -0.6%, +0.9 (out when calm), -2.6%.
- Verdict:      dropped.

### BG08: stress vote          status: dropped
Exposure 1 less a third per vote (10-month filter, 200d share under 50%, VIX above VIX3M), SPY, 2006-09 to 2021: 9.9% a
year, loss -22%, saved per fall 13.5; filter alone 10.3%, -21%, 15.0; VIX curve alone 9.4%, -40%. It differs from the
filter on 0.7% of days in a major way. Dropped.

### cross_fund: CF24 to CF27          status: all dropped
One form each, net of 5 bp (CF25 3 bp), to 2021.
- CF24 (N24; GDX/GLD, XLE/USO, COPX/CPER), 2008-21: hold the producer for a week when it lagged its commodity by more
  than one usual week: -4.6% a year, alpha -5.2% (t -2.0) against the producers, invested in 28% of weeks. Dropped.
- CF25 (N25; HYG to XLF, CPER to XLB, UUP to EEM short, TLT to XLU; morning move over one usual, 12:05 to the close),
  2016-21: gross -0.1% a year, net -3.8% (t -2.4); legs 0.7, -7.6, -2.4, 6.9 bp a trade. Dropped.
- CF26 (N26; trend of the 3 most correlated other funds, 20 funds, weekly), 2009-21: 4.8% a year, Sharpe 0.57, alpha -0.3%;
  own trend of each fund 5.0%, 0.66. A simple neighbour form, not the learned network of `LT16`. Dropped.
- CF27 (N27 / LT09 a; top 3 less bottom 3 sectors by 12-1 momentum, sessions 8 to 4 before month end), 2000-21: -0.6% a
  year, alpha 0.0; top three alone -3.2% (alpha t -2.4). Dropped.
