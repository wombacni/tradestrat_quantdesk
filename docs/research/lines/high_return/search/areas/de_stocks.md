# Area de_stocks: German shares (DAX, MDAX, SDAX)

**Data verdict: the store cannot carry an honest test that selects German shares. Its price sets hold survivors only, so no return of any
single German share was computed here.** Screened instead: German indices and index funds, and published portfolios that include dead companies.

State: 26 Dec 2026, first agent. Everything is **screened, in-sample at most**. 12 ideas, 69 looks in `scripts/research/search/de_stocks/trials.csv`.
Code: `screen.py` (ideas and variants in its docstring, written before the first figure), `checks.py` (written after it).

## Step 1: what the store holds (counts and dates only)

| Set | Content | Companies that left | Use |
|---|---|---|---|
| `ext/de_midcaps` membership | STOXX lists with announcement and effective dates: MDAX from April 1994, SDAX June 1999, TecDAX 2003, DAX 1987 | **included** | good: names, dates, event counts |
| `ext/de_midcaps` prices | daily bars from Yahoo, volume, dividends, splits; `adj_close` adjusted for both | **mostly missing**: 249 of 526 companies have a series | its sheet: "No test may count a result on this set" |
| `ext/intl_stocks` | DAX members from 2008 with bars from 2006 | missing (8 names); 90% to 98% of members priced | survivors only |
| `ext/index_daily` | DAX (1987), MDAX (1996), SDAX (2013), TecDAX (1998), all with dividends; the iShares funds on them from 2009 with volume | inside the index | **good; used here** |
| `ext/jkp` Germany | published sorts, top less bottom third, gross, dollars, from 1986 | included | **the premium, not a book; used here** |
| `ext/french` Europe | published portfolios by size and momentum, long side visible, from 1990 | included | **used here; Europe, not Germany** |

Share of member-months with a price:

| | 2000-2021 | 2005-2015 | 2016-2021 |
|---|---|---|---|
| MDAX | 66% | 67% | 85% |
| SDAX | 55% | 56% | 80% |

- 228 members left by the end of 2021 and have no series: 60 takeovers, 27 insolvencies, 9 delistings, 8 mergers, **124 without a known reason**.
- **Direction of the error.** Levels are too high. For a winners book *against* the equal weight of the same shares the sign is unknown: missing are both
  collapses and takeover premiums. An unknown sign cannot be repaired by a footnote, so I did not use the set even "with a warning".
- Terms: Yahoo prices are for personal research, not to be passed on. STOXX states no licence in the file.
- **Not in the store:** company accounts, reporting dates, directors' dealings, shares outstanding, free float, spreads.
- **Locked period:** none is written for German shares. **My assumption: everything from 2022-01-03 is locked**, as for US stocks; every series is cut on
  reading. It is not untouched: earlier tests read the DAX minute bars and the DAX members to December 2026 (`locked_reads.csv`).

### Data that would fix it

1. **Daily prices with dividends for the members that left**, to their last trading day, with the final payment (offer or zero): the 532 spells in
   `clean/paid_pull_list.csv`. Needed for DE01, DE02, DE04, DE05 and DE06. Without it nothing in this area moves.
2. The reason and end value for the 124 exits without one, and ISINs for 183 companies.
3. Reporting dates and quarterly earnings as first published (DE03); accounts as first published (DE04, second half).
4. Shares outstanding and free float as of each date, or the monthly index ranking lists (DE06, prediction).
5. BaFin or company notices of directors' dealings with the time of publication (DE07).
6. Quoted spreads for MDAX and SDAX shares after 2006.

## What I learned (the next agent reads this first)

1. **Momentum looks better in Europe's mid caps than in anything the desk found on US shares, on published data with dead companies.** Winners among
   small to mid companies beat their size group by 5.2 points a year gross in 2005-2021 (t 3.2) and 4.8 from 2013 (t 2.7). Among the largest: 1.1 (t 0.5).
   In Germany winners less losers earned 8.2% a year (t 2.2). That is the reason to buy the missing prices.
2. **It is not a result for the owner's book.** The European figure is mostly not German, gross, several hundred names, and the German one needs short
   sales. Costs decide it: at SDAX spreads more than half of it goes.
3. **January favours smaller companies in Europe**, in every set looked at. It is worth about one point a year and holding mid caps all year did better.
4. **Gates work as elsewhere:** half the loss, no more return since 2009.

## Table, ranked by prior and by how little missing companies touch the idea

| Id | Idea | Status | Headline figure |
|---|---|---|---|
| **DE08** | January: hold the MDAX fund instead of the DAX fund | **candidate, small** | MDAX less DAX in January 1997-2021 +159 bp, extra over its average +142 (t 2.5), +99 net at double cost; same sign in funds, published Germany, Europe, Britain |
| DE11 | MDAX fund behind the two market gates | interesting: insurance, not return | 1997-2021: 9.5% a year, loss -31%; held 9.1%, -64%; since August 2009 4.7 points a year **behind** holding |
| DE10 | DAX or MDAX, whichever was stronger over 12 months | interesting, not proven | +2.1 points a year over half and half at double cost (t 2.1), but +0.4 in the second half; 6 and 3 months fail |
| DE01 | Momentum in MDAX and SDAX, plain or behind a gate | **needs data, first in line** | published: Europe mid-size winners +5.2 points gross (t 3.2) 2005-2021; Germany long less short +8.2% (t 2.2) |
| DE05 | Run-up before the yearly dividend | needs data | paper: +1.8% in the 45 days before the ex-date |
| DE04 | Low volatility, with cash profit | needs data | published Germany 2005-2021: cash profit +5.5% (t 3.0), low volatility +0.6% (t 0.2), both long less short |
| DE06 | Index changes of MDAX and SDAX | needs data | 186 additions 2016-2021, 151 priced; nothing run |
| DE03 | Drift after results | needs data | published Germany 2005-2021 +3.0% (t 1.8), long less short |
| DE02 | 52-week high | needs data, low prior | published Germany 2005-2021 +3.5% (t 0.8), alpha +8.0% (t 2.8): mostly low market risk |
| DE07 | Directors' dealings | needs data, low prior | paper read by the scout: 1.2% in 20 days since 2014, counted from the trade |
| DE09 | Dividend season in the DAX | dropped | March and April +167 bp extra (t 1.5), up in 53%; May and June -69 (t -0.6) |
| DE12 | Mid caps follow large caps a day later | dropped by reasoning | a one-day delay is over when a lag-1 order fills |

Not repeated: the DAX behind the gates (`pf_gates_abroad`: 8.1%, loss -32%), the winter half-year (`ev49`), turn of the month (tested before), DAX minute rules.

**Costs a side:** DAX fund 5 bp, MDAX fund 10, SDAX fund 20 (my assumption, conservative; double beside). Shares: quoted half-spread MDAX 19 bp, SDAX 60 bp
([Klar, van den Bongard 2008](https://www.efmaefm.org/0EFMAMEETINGS/EFMA%20ANNUAL%20MEETINGS/2008-Athens/papers/Klar.pdf), Xetra 2003-2006, from the desk's note; old and probably high). Fund fees 0.16%, 0.51% and 0.70% a year (from memory).

## Entries

### DE08: January in mid caps            status: candidate (small)
- Group:        seasonality, size
- Thesis:       smaller companies beat large ones in January, after selling and window dressing at the year end.
- Edge:         sellers who close positions in December and buy back in January. Stops when it is anticipated; the US version has faded.
- Evidence:     January effect abroad, Gultekin and Gultekin 1983 (from memory). No study of MDAX or SDAX found (one search). Knowledge base `idea_t21` calls January "gone",
                on US evidence; new here: German and European data.
- Instruments:  DAX fund (EXS1) sold and MDAX fund (EXS3) bought at the last close of December, back at the last close of January.
- Data:         index levels 1996-2021, funds 2009-2021. No signal, so no lag question.
- Screen:       three variants fixed before looking:

| Variant | Windows | Mean | Extra over the average gap (t) | Halves | Net, double cost |
|---|---|---|---|---|---|
| A: from 20 December | 25 | +133 bp | +113 (1.5) | -1 / +219 | +73 |
| **B: end of December to end of January** | 25 | +159 bp | **+142 (2.5)** | +129 / +154 | **+99** |
| C: as A, SDAX fund less DAX fund, 2010-2021 | 12 | +182 bp | +149 (2.1) | +132 / +166 | +82 |

- Checks:       B in the two funds, 2010-2021: +172 bp (t 2.7). Window ends moved by up to 3 sessions, 21 forms: +112 to +217 bp. Net of the DAX's own move: +159 (t 2.7). Without the best two
                years +109 extra. Worst year 1999, -744 bp. Other data, January only:

| Set | Earlier | 2005-2021 | halves of 2005-2021 |
|---|---|---|---|
| Germany, small less large third, dead companies included | +244 bp (t 2.2), 1987-2004 | +157 (t 2.5) | +147 / +166 |
| Europe, size fifths 2 to 4 less the largest, dead included | +139 (t 2.2), 1991-2004 | +140 (t 3.2) | +244 / +48 |
| Britain, FTSE 250 less FTSE 100 | +131 (t 2.0), 1986-2004 | +107 (t 2.0) | +227 / +1 |
| US, S&P 400 less S&P 500 | -58 (t -1.1), 1982-2004 | +76 (t 1.8) | +108 / +47 |

- Against it:   **MDAX less DAX was larger in August (+191 bp, t 3.1) and as clear in May (+127, t 2.8).** On that series alone January is not special; it was named by the literature, and the sets
                with dead companies support it. The sets overlap in time and are not independent proofs. Europe and Britain weakened after about 2013.
- For a holder: DAX all year with January in the MDAX 8.2% a year (7.9% at double cost), loss -72%; DAX 6.9%, -73%; **MDAX all year 9.8%, -64%**. In the funds from 2010: 9.1%, 7.6%, 12.9%.
- Reading:      a known seasonal tilt worth about 1 point a year to somebody who holds the DAX, and nothing to somebody who holds mid caps already. No protection in falls.
- Owner's week: nothing for 11 months. Two dates a year, two orders each; two names; whole shares of one fund, any account from a few thousand euros. A sale can trigger tax; that is his matter.
- Next step:    five Januaries from 2022 cannot decide it (one year swings by about 280 bp). Pre-register on small less large in the other European countries of `ext/jkp` (I did not open that series for them).

### DE11: the MDAX fund behind the market gates            status: screened, interesting (insurance)
- Rules:        unchanged from `portfolio`: trend and turning point, decided in quarters on sessions 5, 10, 15 and the last; lag 1; cash at German short rates; fund fee deducted. April 1997 to 2021.

| 10 bp (20 bp) a side | Return | Loss | Invested | Gain on the same share held (t) | to July 2009 / after |
|---|---|---|---|---|---|
| Trend | 9.4% (9.3%) | -26% | 72% | +1.8 (0.9) | +5.0 / -2.5 |
| Turning point | 9.5% (9.2%) | -37% | 86% | +0.9 (0.5) | +4.1 / -2.8 |
| Half of each | 9.5% (9.3%) | -31% | 79% | +1.3 (0.7) | +4.6 / -2.6 |
| Held | 9.1% | -64% | 100% | | |

- Reading:      the area `portfolio` said it for 27 countries: loss reduction yes, extra return no. Two falls (2000-03, 2008) carry it; in 2020 the gate made -6.5% against +8.2%.
- Verdict:      not a candidate (second half negative, by the rule fixed before). A form for an owner who wants the smaller loss and accepts to trail in good years.
- Owner's week: one fund; about 13 order days a year, each for up to a quarter of the money.

### DE10: DAX or MDAX, whichever was stronger            status: screened, not proven
- Monthly, signal to t-1, filled at the month's last close, fees deducted, against half and half. A (12 months without the last) 10.4% a year, loss -59%, against 7.9%, -60%: +2.3 (t 2.3), halves
  +4.0 / +0.6; double cost +2.1, second half +0.4. B (6 months) +0.7 (t 0.7). C (3 months) -1.7 (t -1.6). MDAX held 9.1%, -64%.
- Checks: above zero on 21 of 21 decision days and for 14 of 14 look-backs of 9 to 15 months (median +1.2); 4% of random time shifts do as well. From August 2009 the median is +0.4. Britain +0.5 (t 0.6), US +0.1 (t 0.2).
- Reading: relative momentum of two funds, mostly the technology bubble and its end; best of three variants and hardly seen elsewhere. No step now.

### DE01: momentum in MDAX and SDAX            status: needs data
- Thesis and edge: news travels slowly where few institutions trade; those who sell winners early pay. It ends in sharp rebounds.
- Evidence:     [winners only, Germany 1965-2014](https://ideas.repec.org/a/kap/fmktpm/v31y2017i2d10.1007_s11408-017-0288-x.html) (abstract read): "strong and persistently abnormal profits, even after transaction costs". Against it
                [DAX, MDAX, SDAX 1988-2015](https://link.springer.com/doi/10.1007/s11408-016-0268-6) (search summary): a premium only in the SDAX. Knowledge base: `idea_hr_europe_momentum`, never tested.
- Published portfolios (dead companies included, gross, own calculation, by the companies' month-end sorts that skip a month):

| | 1990-2004 | 2005-2021 | 2013-2021 |
|---|---|---|---|
| Europe, winners less size group, fifths 2 to 4 | +7.5 (t 2.7) | **+5.2 (t 3.2)** | +4.8 (t 2.7) |
| Europe, the same, largest fifth | +3.3 (t 1.0) | +1.1 (t 0.5) | +1.5 (t 0.8) |
| Germany, top less bottom third | +10.3 (t 2.3) | +8.2 (t 2.2) | not looked at |

  Fifths 2 to 4 hold companies of about 0.8 to 4.9 billion dollars, roughly SDAX to MDAX. Above the group in 14 of 17 years, worst year -15.9 points; alpha +6.0 (t 3.8). Loss of the winners -54% (month ends).
- Costs:        with 5 units bought and sold a year (assumed; turnover is not published) 20 bp a side takes 1.0 point and SDAX's 60 bp takes 3.0. At double turnover and SDAX costs nothing is left.
- With a gate:  half trend, half turning point on the Europe market, 20 bp for the gate only, 1991-2021: 15.1% a year, loss -36%; winners held 16.4%, -57%; size group 9.7%, -66%. **From 2013: 12.0% against 16.7% held.**
- Owner's week: 20 to 25 names, monthly, perhaps 4 to 8 orders; whole shares and minimum fees suggest 50,000 euros or more. Not at Alpaca: a second broker, no paper account at the desk.
- Next step:    data item 1, then one pre-registered question: do the winners of MDAX and SDAX beat the equal weight of the same members, net at 20 and 60 bp? At 10% tracking error 17 years show a gap of about 5 points at t 2, so 2 points cannot be proven.

### The other stock ideas            status: needs data
- **DE05, run-up before the dividend.** Buyers want the yearly payment; the calendar is known. [Kreidl and Scholz 2021](https://cris.fau.de/publications/258180960?lang=en_GB) (abstract read; the 1.79% over 45 days from a search summary):
  Germany, profitable after costs by their account. New against `idea_t21` and `idea_w4_14` (US, quarterly): one payment a year, 1,155 of 2,622 recorded payments in May. A short window suffers least from
  missing companies, but the data note has no exception for it. Owner: 10 to 20 names, March to May.
- **DE06, index changes.** `LT43` covers the prediction. [Study of 2010-2019](https://publikationen.ub.uni-frankfurt.de/files/62830/s41260-020-00153-6.pdf) (search summary): the effect has moved to the announcement day. Additions 2016-2021: MDAX 59 (49 priced), SDAX 127 (102). Deletions: 59 (46) and 107 (81).
- **DE04, low volatility and cash profit.** Germany 1991-2004 and 2005-2021: cash profit +10.8% (t 2.8) and +5.5% (t 3.0); low volatility +10.5% (t 1.5) and +0.6% (t 0.2). Cash profit is the steadier one and needs accounts.
- **DE03, drift after results.** [Germany 1990-2003](https://elibrary.duncker-humblot.com/article/5046/risk-effect-versus-delayed-price-response-the-case-of-the-post-earnings-announcement-drift-in-germany) (search summary): 3% to 6% in 59 to 109 days, gone in one of two models after size and value.
- **DE02, 52-week high.** 1990-2004 +11.1% (t 1.9), 2005-2021 +3.5% (t 0.8); its alpha comes from a beta of -0.5 on the short side. DE01 covers it.
- **DE07, directors' dealings.** No data; the scout's reading (`literature.md`) says little is left after publication.

### Dropped
- DE09: March and April are +167 bp above average, but 53% of years and t 1.5; the reinvestment window in May and June is negative.
- DE12: not run; see the table.

## For the lead

1. Decide whether to buy the prices of dead German members. DE01 is the best reason; my expectation for the owner's book is 0 to 3 points a year over the equal weight, after costs.
2. Decide whether short event windows (DE05, DE06) on priced members may be *described* on `ext/de_midcaps`. Its note forbids it today and I kept to that.
3. Confirm 2022-01-03 as the start of the locked period for German shares.

## Checks of the work

Look-ahead test passed (later prices replaced, earlier weights unchanged) for DE10 and DE11. Index against fund, 20-session moves: correlation 0.9995 (DAX, MDAX) and 0.92 (SDAX, thin fund); the funds trailed their
index by about 0.9 points a year from 2009, **more than the fees I deduct**, so index-based levels are up to half a point a year too high. Both sides of each comparison are affected. The figures were not rebuilt by a second agent.
