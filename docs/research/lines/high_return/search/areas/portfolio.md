# Area `portfolio`: from records to a book

State: 26 Dec 2026, third agent (five ideas from the literature, `lit.py`). Everything here is **screened, in-sample**: development periods only, no locked period
opened, about 650 looks in `scripts/research/search/portfolio/trials.csv`. Later figures of old records are quoted from their
published result files and were not used to choose anything.

## All ideas

"Loss" is the largest fall from a high. "Same exposure" compares with the plain book held at the form's average share.

| Id | Idea | Status | Headline figure (development) |
|---|---|---|---|
| `pf_lt05` | Out only if the index is under its 10-month mean **and** unemployment is above its 12-month mean | **candidate, downgraded by the sceptic** (gate for a book; not shown to beat `pf_turn_filter`) | Quarters form, 1961-2021 US market 11.7% a year, loss -34% (held 10.6%, -55%); +1.5 points against the same exposure (t 1.6); 11 separate falls, four carry it |
| `pf_lt05_own` | The same gate with each country's own first-printed unemployment | **screened: no support outside the US** (fifth pass) | 12 countries to March 1999: loses 12 log points more per fall than the plain trend (9 to 17); largest loss smaller in 1 of 12 |
| `pf_lt03` | Volatility sizing only in the top and bottom fifth of volatility | dropped | published form (up to 2 times) -0.6 to -3.0 points on 4 of 5 books; cash-account form 0 |
| `pf_lt06` | Sleeve weights that fall with market volatility | dropped | long proxy 1973-2021 10.4%, -22% against 11.4%, -29% for half and half; no gain at the same exposure |
| `pf_lt08` | Momentum trades 10 or 3 sessions before the month end | dropped | -4.4 to +1.1 points against month end, no t above 1.3; loss deeper |
| `pf_lt04` | A managed-futures fund (WTMF, FMF) as the calm half | dropped / too short to judge | 2011-2018 book 6.3% with WTMF, 7.9% with T-bills, 9.0% existing |
| `pf_stagger` | The market filter decided on four weekly dates, a quarter of the book each | **screened: use it as the form of the candidate** | 1928-2021: 14.5% a year, loss -62% (monthly 14.6%, -68%); the spread from the choice of date nearly disappears |
| `pf_calm` | A calm half that is not bonds: gold, gold trend, a trend rule on 5 funds, against T-bills | screened; no sleeve beats the existing calm half on loss | 2008-18: existing 10.5%, loss -17%; T-bills 9.2%, -18%; gold 10.6%, -25% |
| `pf_turn_filter` | Momentum book goes to T-bills only when the index lost over 12 months **and** over the last month | **candidate** (risk reduction) | 1928-2021: 14.6% a year against 14.0% plain, loss -68% against -84%; +1.8 points against the same exposure (t 2.0). Nasdaq book: no gain |
| `pf_two_part_filter` | Half momentum (with that filter), half calm sleeves | **candidate** (the book to propose) | 2008-2018: 10.5% a year, loss -17%; SPY 8.2%, -52%; QQQ 13.6%, -49% |
| `pf_long_two_part` | The same shape on published data: half winners, half Treasuries | screened, supports the line above | 1963-2021: 11.5% a year, loss -22%; market 10.9%, -55% |
| `pf_core_rebuilt` | Core book rebuilt: momentum once, 15:40 reversal, half each | screened | 2017-2021: 18.0% a year, loss -18%; SPY 18.3%, -34% |
| `pf_five_families` | Five families, equal money or equal risk | screened, interesting | Sharpe 0.70 equal money, 0.53 to 0.57 risk-weighted (2008-2018); the coins carry the gain |
| `pf_add_tsy_eom` | Treasuries at month end as an extra sleeve | screened, interesting | adds 0.10 to 0.47 Sharpe to five of seven books |
| `pf_trend_out` | Plain filter: out below the 200-day average | screened, second choice | smaller loss than `pf_turn_filter`, costs 1.7 points of return a year on 1928-2021 |
| `pf_vol_size` | Volatility sizing of the whole book | dropped | no gain at the same exposure, 3 of 3 books |
| `pf_crash_state` | Crash-state scaling, or the index instead of winners | dropped | rare; the index swap does not cut losses |
| `pf_dd_rule` | Half size after a 20% fall, three ways back | dropped | about as good as holding less |
| `pf_breadth` | Out when most industries are weak | dropped | the market average does it better |
| `pf_hide` | Treasuries or trend sleeve instead of T-bills while out | dropped as a separate rule | sign differs by book; Treasuries lived in a bull market |

## What I learned (read this first)

1. **One form of drawdown control has support, and it is a filter on the whole market.** On published winners it had a
   positive timing gain on all 20 possible decision days, and in Europe, Japan and Asia-Pacific too. The gain is small
   (about 1 to 4 points a year against the same exposure), mostly inside chance, and **absent on the desk's Nasdaq book**
   (4 of 20 decision days). It is a trend premium on the market, not a skill in momentum.
2. **The month-end session matters.** On the Nasdaq book the same rule gave between -3.2 and +2.5 points depending on the
   day. Any proper test should split the decision over four weeks.
3. **No form met the owner's measure everywhere** (return at least the plain book's, loss at most two thirds). On the
   S&P 500 book five did; on the Nasdaq book and the 93-year sample none did. The turning-point form comes closest:
   about the plain return with 62% to 80% of the loss.
4. **Mixing does more than timing.** Half momentum and half calm sleeves beats SPY's return with a much smaller loss.
   It does not reach QQQ's return without borrowing.
5. **Date luck is large.** The monthly filter's two-part book ranges from 8.1% to 12.7% a year by decision day; quote the
   four-week form (`pf_stagger`). No non-bond sleeve lowers the loss against plain T-bills (`pf_calm`).
6. **Risk weights bury momentum.** Inverse volatility and equal risk give momentum 3% to 6% and turn the book into a
   bond-like 3% a year. For a return goal, weight by family and money.
7. **Start dates flatter.** The five-family book has a Sharpe of 1.22 from February 2009 and 0.70 from March 2008.
8. **A second key from the economy helps the market filter.** The unemployment gate (`pf_lt05`) keeps the small loss of
   the price filter and removes most of its false alarms. It is the strongest form of drawdown control seen in this
   area, and it rests on few episodes (the best of 11 falls is more than a third of the gain). See "Sceptic's reading".
9. **Published volatility-timing results are long-short results.** On long-only books with a cash account, both
   conditional targeting and volatility-dependent sleeve weights add nothing at the same exposure.

## Job 1: inventory of the records that are not refuted

Own calculation over each record's development period (`inventory.py`, `inventory_dev.csv`). Alpha and beta against SPY.
"Later" is quoted from the record's result file (Sharpe unless marked).

| Record | Development | Return, loss | Beta, alpha (t) | Later | Trades | Honest label |
|---|---|---|---|---|---|---|
| Nasdaq momentum, 5 names (`mom_rot_ndx100`) | 2007-21, 0.90 (settings chosen on these years) | 27%, -52% | 1.10, 15.6% (2.8); against QQQ plus the momentum factor 4.2% (0.9) | IR 0.56 against QQQ | about 7 orders, once a month | market exposure plus momentum premium |
| S&P 500 momentum, 5 names (`mom_rot_sp500`) | 2005-21, 0.60 | 16%, -67% | 1.08, 6.4% (1.4) | IR 0.53 against SPY | about 8 orders, once a month | same |
| Leaders board, 10 names (`ndx_leaders`) | 2013-18, 1.07 | 21%, -27% | 1.21, 7.3% (1.5) | 0.75 (QQQ 0.77) | half the turnover of plain momentum | market exposure |
| Broad momentum, 30-100 names (`mom_div`) | 2005-18, 0.44 | 8%, -54% | 1.01, 1.0% (0.6) | 0.37 (SPY 0.39) | monthly, many small orders | market exposure |
| Index reversal at 15:40 (`meanrev_etf_opt_1540`, `index_reversal_live`) | 2016-21, 0.75 | 6%, -8% | 0.18, 1.6% (0.7) | 0.59 | orders on about 89 sessions a year; invested 9% on average | mostly market exposure, alpha unproven |
| Dip overlay on QQQ (`dip_overlay`) | 2016-21, 1.13 | 29%, -29% | +2.0 points against constant leverage (1.3) | +3.2 points (1.7) | as above, needs margin | leverage, timing unproven |
| Core book (`portfolio_core`) | 2010-21, 0.99 | -20% to -22% loss | 0.71, 3.6% (1.3) | 0.53 | monthly plus reversal days | market exposure with less risk |
| Premia core (`rb_core`) | 2005-18, 0.75 | 6%, -15% | 0.15, 3.5% (2.3) | 0.65 (60/40: 0.65) | 3 to 4 funds, monthly | known premia, risk reduction |
| ETF trend (`xa_trend`) | 2008-18, 0.58 | 2%, -4% | 0.02, 1.5% (1.8) | 0.46 | about 28 funds, up to 31 orders a month | known premium, risk reduction |
| Six-sleeve book (`multi_premium`) | 2009-18, 1.12 | 5%, -5% | 0.16, 2.8% (2.5) | 0.78 (60/40: 0.64) | 238 orders a month, shorts, margin | known premia, risk reduction |
| Coin trend (`crypto_trend`, `_slow`) | 2015-18 here, 1.82; its own to 2022, 1.57 | 21%, -9% | 0.00 | 0.54 and 0.57 | daily check, few orders | coin exposure with a loss brake; faded |
| Nasdaq and gold (`ndx_gold_mix`) | 2004-18, 0.69 | 10%, -34% | 0.48, 5.6% (2.1) | 0.93 (QQQ 0.80) | once a year | market exposure plus gold, gold is hindsight |
| Turning-point leverage (`turning_point_lev`) | 1994-2018, 0.48 | 11%, -50% | leverage 1.2 to 1.5 | 0.68 (SPY 0.72) | monthly | leverage with a brake |
| Treasuries at month end (`tsy_eom`) | 2002-18, 0.76 | 3%, -7% | -0.02, 1.9% (3.6) | 0.44, at double cost 0.13 | one round trip a month | small calendar premium; failed abroad |
| Municipal funds in January (`muni_cef_january`) | 2007-19, 1.10 | | | 0.48 | once a year, needs a short | small premium, faded |
| Industry trend (`ind_trend`) | 2000-18, 0.61 | | | 0.55 | not buyable as tested | trend premium of the market |
| Intraday band (`intraday_band`) | 2016-21, 0.59 | 4%, -7% | 0.07, 1.6% (1.0) | 0.83; negative since May 2024 | intraday, daily | unproven; nothing left at double cost |
| Tech and energy (`tech_energy_barbell`) | 1998-2018, 0.31 | 6%, -60% | | 0.82 | once a year | market exposure, chosen with hindsight |
| Stocks on the move (`slope_rank`) | 2002-18, 0.56 | 9%, -21% | | 0.53 (SPY 0.70) | weekly, about 23 names | its use is the index filter |
| Leaders or dip buying (`state_switch`) | 2016-18, 0.87 | 20%, -28% | | 0.85 (always held: 0.90) | monthly plus reversal days | no better than momentum alone |
| Sector-relative rules (`sector_rel_resid_mom`, `_high_leaders`) | 2013-21, 0.82 and 0.75 | | alpha -1.8% each | trail SPY | monthly | market exposure |
| DAX opening range (`orb_dax_futures`) | 2016-23, 0.49 | | 5.5% (1.4) | 0.81 | not at Alpaca | rests on a cost assumption |

Held but behind their benchmark: `dual_momentum_etf`, `mom_rot_sectors`. Everything else in the knowledge base is refuted
or advised to retire. **No record is labelled skill.**

### Correlations (`combo_corr_*.csv`)

"Stress" means days on which SPY was under its 200-day average the evening before.

| Pair | Monthly | Calm days | Stress days |
|---|---|---|---|
| Nasdaq and S&P 500 momentum | 0.64 | 0.68 | 0.78 |
| Nasdaq momentum and leaders board | 0.81 | 0.84 | 0.84 |
| Nasdaq momentum and reversal | 0.06 | 0.31 | 0.49 |
| Nasdaq momentum and premia core | 0.30 | 0.29 | 0.36 |
| Nasdaq momentum and ETF trend | 0.19 | 0.39 | -0.11 |
| Nasdaq momentum and coin trend | 0.03 | 0.00 | 0.00 |
| Premia core and ETF trend | 0.70 | 0.74 | 0.39 |

On SPY's worst 5% of days the momentum books fell 1.0 to 1.2 times as much as SPY, the reversal 0.14, the premia core
0.13, trend and Treasuries about 0. The momentum records are one bet; the premia core and trend are close to one.

## Job 2: drawdown control, details

Three books: **W**, the published top tenth of US stocks by 12-2 month return (Nov 1928 to 2021, gross, 10 bp per unit
moved); **N5** and **S5**, the desk's five-name Nasdaq-100 (2007-2021) and S&P 500 (2005-2021) books, 5 bp. Fifteen
variants were fixed before the first look (`screen_risk.py forms`). Signal through t-1, traded at the close of t.
All figures: `risk_forms.csv`.

| Form | W: return, loss (plain 14.0%, -84%) | N5 (plain 27.1%, -52%) | S5 (plain 15.8%, -67%) | Gain against the same exposure, points a year (t): W / N5 / S5 |
|---|---|---|---|---|
| Out below 200-day average | 12.3%, -64% | 20.8%, -44% | 17.1%, -34% | +1.4 (1.2) / -1.3 (-0.4) / +3.0 (1.0) |
| The same, half stays | 13.4%, -75% | 24.2%, -46% | 16.9%, -45% | +0.7 / -0.7 / +1.5 |
| **Turning point** | **14.6%, -68%** | **26.4%, -41%** | **16.4%, -42%** | **+1.8 (2.0) / +0.1 (0.1) / +1.0 (0.4)** |
| Breadth of 48 industries | 11.1%, -58% | 20.9%, -38% | 15.7%, -33% | +0.2 / -0.4 / +2.1 (0.7) |
| Volatility sizing, never above 1 | 13.4%, -80% | 22.8%, -51% | 15.7%, -50% | -0.0 / -2.4 (-1.7) / +0.5 |
| Volatility sizing, up to 1.5 | 15.4%, -83% | 25.2%, -52% | 16.4%, -50% | +0.3 / -3.0 (-1.4) / -0.2 |
| Inverse variance, up to 1.5 | 13.3%, -88% | 28.2%, -45% | 15.8%, -42% | -1.4 (-1.1) / -0.7 / -0.5 |
| Panic state: half | 14.2%, -68% | 26.4%, -42% | 15.6%, -55% | +0.6 (1.2) / -0.0 / -0.2 |
| Panic state: index instead | 14.2%, -86% | 26.1%, -55% | 15.3%, -65% | +0.8 (1.4) / -0.1 / -0.2 |
| Market down 24 months: index | 14.1%, -86% | 25.3%, -55% | 14.0%, -65% | +0.9 (1.7) / -0.4 / -1.3 |
| Own fall of 20%: half | 13.2%, -69% | 22.9%, -40% | 14.0%, -50% | +0.1 / -1.0 / -0.3 |
| Own fall, back after a gain | 13.4%, -66% | 24.1%, -41% | 13.3%, -52% | +0.1 / -0.1 / -1.2 |
| Share falls with the drawdown | 12.5%, -64% | 21.0%, -29% | 14.0%, -32% | +0.6 (0.9) / -0.4 / +0.8 |
| 200-day, Treasuries when out | W from 1962: 15.4%, -41% (plain 15.5%, -60%) | 21.7%, -44% | 18.9%, -33% | +1.9 (1.4) / -1.1 / +3.9 (1.2) |
| 200-day, trend sleeve when out (2008-18) | | 12.9%, -38% (plain 16.7%, -46%) | 17.0%, -34% (plain 10.5%, -65%) | / -0.9 / +6.8 (1.7) |

### pf_lt05: price filter gated by unemployment            status: candidate (risk control)
- Group:        market timing, risk control
- Thesis:       A fall under the 10-month average is usually a false alarm unless the labour market is turning too.
- Edge:         Trend premium of the market, taken only in likely recessions; the other side is whoever holds through them.
                Fails on fast falls without recession (1987, 2022-type) and on recoveries that come before unemployment turns.
- Evidence:     CXO Advisory "market trend and economic trend" (page read by fetch: hold if either trend is positive,
                uses revised unemployment, "mixed"). Philosophical Economics "growth-trend timing" (read: its growth
                signal is retail sales, production or employment growth, **not** the unemployment rate). Practitioner
                work. Desk: `idea_w2_08` listed it, never tested (noted "revised data").
- Instruments:  an index fund or the momentum book, sold into T-bills and bought back; 0.6 switches a year.
- Data:         **point in time**: first-printed unemployment from 1960 (`ext/calendars/clean/first_releases.parquet`),
                only releases out by the signal day. Books: US market and published winners 1961-2021, SPY 2000-2021,
                desk books 2005/07-2021. 10 bp on W, 5 bp else.
- Screen:       `lit.py lt05`, `lt05.csv`. Two variants fixed before looking: the gate and the price rule alone.

| Book | Plain: return, loss | Gate | Price alone | Gate, gain against same exposure (t) |
|---|---|---|---|---|
| US market 1961-2021 | 10.6%, -55% | 12.2%, -34% | 9.9%, -32% | +1.9 (2.0) |
| Published winners 1961-2021 | 16.3%, -56% | 18.0%, -44% | 14.4%, -42% | +2.7 (2.8) |
| SPY 2000-2021 | 7.5%, -55% | 11.2%, -34% | 9.0%, -21% | +3.8 (2.0) |
| Nasdaq momentum 2007-2021 | 27.1%, -52% | 27.5%, -44% | 20.7%, -44% | +1.9 (0.9) |
| S&P 500 momentum 2005-2021 | 15.8%, -67% | 21.1%, -32% | 16.4%, -34% | +5.2 (2.0) |
| Momentum half 2008-2021 | 22.3%, -53% | 25.8%, -34% | 20.5%, -31% | +4.4 (1.7) |

- Second look:  (`check_gate.py`, `lt05_check.csv`, checks fixed first) Gain positive on all 21 decision days in all five
                books (market +0.9 to +2.1, W +1.6 to +2.9, N5 +1.0 to +3.5, S5 +3.8 to +5.9). Quarters and one more
                day of delay: about the same. Without 2008: market +1.4, W +2.1. Sub-periods on the market: +1.6
                (1961-85), +1.5 (1986-2006), +3.1 (2007-21). Against the turning-point filter on the same days: market
                12.2% against 11.1% (loss equal), W 18.0% against 16.3% (-44% against -48%). Two-part book 2008-2018:
                12.3% a year, loss -16% (turning point 10.5%, -17%).
- Owner's measure: met on the market, SPY, S&P 500 momentum and the momentum half; not on W or the Nasdaq book (loss
                falls by less than a third).
- Reading:      risk reduction through a known premium, with a macro key. 18 spells out in 60 years; about half the sum
                of the net gain is 2007-09, the 1974, 2002 and 1969-70 falls most of the rest. Since the practitioner publications
                (about 2016) there was one spell, May 2020, and it cost 6%. US only: no first-printed unemployment for
                other countries in the store. It was chosen from the literature, not from a search over averages.
- Verdict:      (first screener; see the sceptic below) keep as candidate, beside or instead of `pf_turn_filter`. Alone it trades too rarely for the owner; use
                it as the gate of a book. Choosing it over the turning-point form after this comparison is selection.
- Next step:    pre-register one question with the quarters form: does the gate cut the largest loss of the momentum
                book by more than the same average share held? Unread data: the published winners and SPY from 2022 are
                the least read; expect one or no spell there, so it can fail but hardly prove.

#### Sceptic's reading of pf_lt05 (26 Dec 2026, `lt05_sceptic.py`, 50 rows in `trials.csv`)

**Verdict: keep as a candidate gate, downgraded.** The data are clean and the effect is real in the sample. It is not significant once
falls are counted instead of days, it is not independent of its source, and it is not shown to beat `pf_turn_filter`.

**1. Data: clean.** Rebuilt from the raw ALFRED vintage files with own code: 741 first prints, no month missing, identical to the table
used, and the same holdings on every day. Releases came 5 days after the month end (median, at most 22). A print counts from the close
of its release day and is traded at the next session's close at the earliest. The mean uses the last twelve **first prints**; with the whole vintage known that day
the signal differs on 150 of 15,283 days. About half of all prints were revised within the vintages on file, by at most 0.4 points.

| Same-exposure gain, points a year (t) | US market | Published winners |
|---|---|---|
| First prints | +1.9 (2.0) | +2.7 (2.8) |
| Vintage of the day | +1.9 (2.0) | +2.6 (2.7) |
| **One extra month of lag** | **+1.7 (1.8)**; 11.9% a year, -34% | **+2.5 (2.5)**; 17.9%, -42% |
| Two extra months | +1.4 (1.5) | +1.8 (1.9) |

**2. The count.** 18 spells, US market. "Net gain" is against holding (log points, after 5 bp a trade).

| Out from | Back after | Market | T-bills | Net gain |
|---|---|---|---|---|
| Nov 1962 | Nov 1962 | +11.1% | 0.2% | -10.4 |
| Jul 1969 | Jul 1969 | -6.4% | 0.6% | +7.1 |
| Sep 1969 | Dec 1969 | -2.0% | 2.6% | +4.5 |
| Mar 1970 | Sep 1970 | -6.3% | 4.1% | +10.5 |
| Nov 1971 | Nov 1971 | 0.0% | 0.4% | +0.4 |
| Feb 1974 | Jan 1975 | -17.9% | 8.1% | +27.3 |
| Apr 1980 | May 1980 | +11.7% | 2.1% | -9.1 |
| Nov 1981 | Nov 1981 | +4.4% | 1.0% | -3.4 |
| Jan 1982 | Aug 1982 | -0.2% | 7.6% | +7.4 |
| Feb 1990 | Mar 1990 | +4.2% | 1.2% | -3.0 |
| Sep 1990 | Jan 1991 | +8.1% | 3.0% | -5.0 |
| Nov 1998 | Nov 1998 | +6.5% | 0.4% | -6.0 |
| Mar 2001 | Dec 2001 | -5.5% | 2.7% | +8.2 |
| Feb 2002 | Mar 2002 | +2.3% | 0.4% | -1.9 |
| May 2002 | Oct 2002 | -17.3% | 1.3% | +20.1 |
| Jan 2003 | Feb 2003 | -4.4% | 0.0% | +4.4 |
| Dec 2007 | Jun 2009 | -33.9% | 2.1% | +43.4 |
| May 2020 | May 2020 | +5.6% | 0.0% | -5.5 |

Spells less than a year apart belong to one fall: **11 falls, 6 with a gain, and four (1969-70, 1974, 2001-03, 2007-09) carry it.**

| Points a year | All | Without the best fall | Without the best two | Bootstrap over falls, 95% | t over falls |
|---|---|---|---|---|---|
| Market, same exposure | +1.9 | +1.2 | +0.6 | -0.1 to +4.1 | 1.7 |
| Market, against holding | +1.5 | +0.75 | +0.2 | -0.4 to +3.5 | 1.4 |
| Winners, same exposure | +2.7 | +1.5 | +0.8 | +0.1 to +5.5 | 1.8 |
| Winners, against holding | +1.5 | +0.4 | -0.1 | -0.6 to +4.0 | 1.2 |

The daily t of 2.0 treats 15,000 days as the evidence. With 11 falls a t must pass about 2.2, and it is 1.7. The same path of exits put on
other dates does as well in 1.6% (market) and 1.1% (winners) of all shifts, before any allowance for selection. The source picked
unemployment as the best of seven growth series; times seven, that is about 0.1.
The smaller loss is better spread: 1968-70 -37% to -12%, 1973-74 -48% to -25%, 2000-02 -49% to -28%, 2007-09 -55% to -20%. It did nothing in
1962, 1966, 1987, 1998 and 2020 (the -34% is March 2020). On the winners 2000-02 fell -44% against -49%.

**3. Against the right comparisons**, same days, 1961-2021. Paired differences "gate minus the other", bootstrap in two-year blocks.

| US market | Return, loss | Exits | Growth, month end | Growth, quarters | Sharpe, month end |
|---|---|---|---|---|---|
| Gate | 12.2%, -34% (quarters 11.7%, -34%) | 18 | | | |
| Price alone | 9.9%, -32% | 42 | +2.2 (0.7 to 3.7) | +1.8 (0.6 to 3.1) | +0.09 (-0.05 to 0.21) |
| Unemployment alone | 9.7%, -34% | 40 | +2.5 (0.9 to 4.3) | +2.1 (0.6 to 3.8) | +0.13 (0.02 to 0.25) |
| Turning point | 11.1%, -34% | 43 | +1.1 (-0.3 to 2.5) | +1.1 (0.0 to 2.2) | +0.08 (-0.02 to 0.19) |
| Same average share | 10.0%, -50% | 0 | +2.2 (0.4 to 4.2) | +1.8 (0.0 to 3.6) | +0.16 (0.00 to 0.32) |
| Held | 10.6%, -55% | 0 | +1.6 (-0.5 to 4.0) | +1.1 (-1.0 to 3.4) | +0.16 (0.00 to 0.32) |

- Against the turning point on the other books, growth, month end / quarters: winners +1.7 (0.0 to 3.5) / +1.6 (0.3 to 2.9); Nasdaq book +1.2
  (-2.0 to 4.7) / +2.9 (0.7 to 5.6); S&P 500 book +4.7 (1.7 to 8.4) / +4.2 (1.1 to 8.3). The two desk books hold one long fall, 2008.
- **Mostly the same idea with fewer exits.** Both are out 11% to 12% of the time; 56% of the gate's days out are also the turning point's;
  correlation 0.52. Without 2008 and 1969 the gate's lead is +0.3 points on the market (t 0.4) and +0.75 on the winners (t 1.0). The sign favours the
  gate on all four books; the proof is missing, and preferring it now is selection.
- **It acts once in 3.4 years** (18 exits in 61 years, none from 2010 to 2019). In quarters it gives about 2.5 order sessions a year on
  average, bunched in recessions. It is a gate on other books and **not a strategy**: the owner would see nothing happen for years.

**4. Luck.** Price 9 to 11 and unemployment 11 to 13 months, nine settings: market +1.9 to +2.05, winners +2.55 to +2.8, same loss. That is
no extra evidence: a neighbour changes at most 9 of 729 months. **The decision day matters more:** +0.9 to +2.1 on the
market, and the reported month end is the 2nd best of 21 days there and the 3rd best on the winners. Quote the quarters: **+1.5 (t 1.6)** and +2.35 (t 2.5).
Looks before this check: 12 plus 117, after about 460 in this area.

**The source.** Pages read by web fetch, through its summary; tables and charts there are images and were not readable.
- The evidence line above is incomplete. Philosophical Economics has a second post,
  [In Search of the Perfect Recession Indicator](https://www.philosophicaleconomics.com/?p=7644) (21 Feb 2016), with **exactly this rule**: unemployment against
  its 12-month mean, price against its 10-month mean. It reports over 1.5 points a year above holding, 1930 to January 2016, revised data;
  unemployment was the best of seven growth series. It repeats the test on **first prints from March 1961** and calls the better result
  there probably luck. Ours against holding: +1.6 (month end), +1.1 (quarters).
- [CXO Advisory](https://www.cxoadvisory.com/economic-indicators/combine-market-trend-and-economic-trend-signals/): 10.7% against 10.0%, 1948 to 2019, gross, mostly from the 2000s, other decades mixed, and it assumes the
  figure is known at the month's own close.
- **So 1961 to January 2016 is the source's own sample, down to the first prints: a replication, not a test.** After it, March 2016 to 2021, the gate made 18.3% a year
  against 19.4% held (winners 16.1% against 17.2%), same loss, one spell.

**5. Outside the US: needs data.** The store has no point-in-time labour series for another country. `jst_annual` has yearly unemployment, revised;
not used. Candidates, from memory: the OECD's archive of original releases, the Bundesbank's real-time database. Daily market returns for
Europe, Japan and Asia-Pacific are in the store (`ext/french`). A warning:
[Newfound 2019](https://blog.thinknewfound.com/2019/11/global-growth-trend-timing/) (read) tested growth in **employment**, not unemployment, and found it late and unhelpful in Australia, Italy, Singapore and the UK, useful in Germany and Japan.

**6. Frozen form, if the owner asks for a pre-registration**

| | |
|---|---|
| Rule | At the close of day t-1: the index (total return) is under the mean of its level that day and the nine month ends before, **and** the newest first-printed unemployment rate released by then is above the mean of the last twelve first prints. Both true: out. Otherwise: in |
| Timing | Four quarters of the book, decided for the closes of sessions 5, 10, 15 and the last of each month. Lag 1 |
| Instruments | The two momentum books (N5 and S5, half each), sold into T-bills and bought back. Signal index SPY for both. 5 bp per unit moved, 10 bp beside |
| Comparison | The same book held constantly at the gate's average share, same days. Beside it, no claim: `pf_turn_filter` in quarters |
| Single claim | The gate's largest loss is smaller than that of the constant share |
| Refutation | The largest loss is equal or larger. **Fewer than two separate falls with an exit in the test period: undecided**, never a pass |
| Not blind | All US data to 2021 (source and desk). 2022 on is locked but its course is public: from general knowledge, stocks fell in 2022 while unemployment was low and falling, so the gate probably stayed in. A read there would mostly confirm what is known |
| Where it could be tested | Other countries with original releases, one market index each, same settings, no refit. That needs the data of point 5 |

At one separate fall in about 5.5 years, US data alone cannot settle this for decades. Recommendation: register the book with
`pf_turn_filter` as planned, report the gate beside it without a claim, and open the gate's own test only if foreign first prints are bought or found.

### pf_lt03: conditional volatility targeting            status: dropped
- Evidence:     Bongaerts, Kang, van Dijk, FAJ 2020 (journal PDF at repub.eur.nl, method section read as extracted
                text): previous month's volatility against the quintiles of all earlier months; in the top and bottom
                fifth scale to long-run volatility, at most 2 times; else 1.
- Screen:       `lit.py lt03`, `lt03.csv`. V1 as published, V2 never above 1, V3 plain targeting (cap 2). Financing
                T-bill + 2.5%, 5 bp (W 10). Gain against the same exposure, points a year, W 1938-2021 / market
                1936-2021 / SPY 2010-21 / N5 2009-21 / S5 2007-21: V1 -0.6 / -0.7 / -3.0 / -1.8 / +2.4; V2 +0.1 / +0.0 /
                -0.4 / +0.1 / +1.8 (no t above 1.3); V3 -0.4 / -1.1 / -3.6 / -2.0 / +1.1. N5 and S5 use 2 years of
                history, not the paper's 10.
- Reading:      V2 does cut the largest loss at the same exposure on all five (W -44% against -55%), with no extra
                return; it does not meet the owner's measure on W or the market. The paper's momentum result is for the
                long-short factor.
- Verdict:      dropped: the market filters do more.

### pf_lt06: sleeve weights that depend on market volatility            status: dropped
- Evidence:     DeMiguel, Martin-Utrera, Uppal, Journal of Finance 2024 (journal PDF, method section read as extracted
                text): weight of factor k = a_k + b_k / market volatility of the month, a and b not negative, mean-variance
                (risk aversion 5) net of trading costs, expanding window from 120 months. Theirs: nine long-short factors.
- Screen:       `lit.py lt06`, `lt06.csv`. Sleeves: published winners less 1% a year and 10-year Treasuries 1963-2021
                (out of sample from 1973); the walk-forward weights then applied to the desk halves 2008-2018. D1 as
                published with total at most 2 (a deviation), D2 constant weights (b = 0), D3 total at most 1.

| Variant | Long proxy 1973-2021 | Same average weights | Desk two-part 2008-18 |
|---|---|---|---|
| D1 by volatility, up to 2 | 10.5%, -25% | 11.0%, -33% | 11.6%, -26% |
| D2 constant | 10.5%, -32% | 11.2%, -35% | 9.6%, -34% |
| D3 by volatility, up to 1 | 10.4%, -22% | 10.6%, -31% | 10.4%, -17% |
| fixed half and half | 11.4%, -29% | | 10.0%, -33% |

- Reading:      the estimate gives momentum a pure volatility scaling and Treasuries a constant weight, so this is
                `pf_vol_size` on one half. Loss smaller, return not higher at the same exposure (long proxy -0.3 to -0.7
                points; desk +0.7 to +1.1, t below 1).
- Verdict:      dropped. D3 meets the owner's measure on the desk halves only, one episode (2008).

### pf_lt08: momentum trades before the month end            status: dropped
- Evidence:     Nathan, Suominen, Tasa 2026, internet appendix (PDF read; main paper not): losers are sold on sessions
                T-9 to T-4. **The winners leg shows no window effect** (+4 bp a month, t 0.39), so a long-only winners
                book has nothing to gain by the mechanism. Desk: `audit_rebalance_day_luck` already ran all 21 days and
                `x_momentum_rebalance_timing` days -3 to +3; new here is only that the days were named by a paper.
- Screen:       `lit.py lt08`, `lt08.csv`; the desk's books rebuilt with `scripts/nl/audit/rederive_momentum.py`, cut at
                2021 (dead companies missing before 2016). Signal the day before the trade, 5 bp.

| Trade at the close of | N5 2007-21 | S5 2005-21 | Half 2008-21 |
|---|---|---|---|
| month end | 27.2%, -52% | 16.1%, -67% | 22.5%, -53% |
| T-10 | 26.7%, -62% | 10.9%, -79% | 20.5%, -60% |
| T-3 | 28.1%, -59% | 17.5%, -73% | 23.8%, -60% |

- Verdict:      dropped: differences inside date luck.

### pf_lt04: a managed-futures fund as the calm half            status: dropped / too short to judge
- Data:         `ext/etf_daily`: WTMF from January 2011, FMF from August 2013, DBMF from May 2019 (KMLM and CTA later:
                too short). 2011-2021 holds no long fall of stocks, so the thesis (earning in long falls) **cannot be judged**.
- Screen:       `lit.py lt04`, `lt04.csv`; momentum half with the turning-point filter; M1 WTMF, M2 FMF (from September
                2013), M3 existing calm half three quarters and the two funds one quarter.

| Span | With the fund | T-bills instead | Existing half instead |
|---|---|---|---|
| M1 2011-2018 | 6.3%, -21% | 7.9%, -18% | 9.0%, -16% |
| M1 2011-2021 | 9.4%, -21% | 10.4%, -18% | not read |
| M2 2013-2018 | 8.2%, -18% | 8.7%, -14% | 9.5%, -16% |
| M3 2013-2018 | 9.2%, -16% | 8.7%, -14% | 9.5%, -16% |

- Reading:      the funds themselves returned -2.7% (WTMF) and -0.4% (FMF) a year to 2018, with falls of 27% and 18%.
- Verdict:      dropped: no help in the years that can be seen. A long proxy (`ext/aqr`, gross of fees) would test the
                factor, not these funds.

### pf_calm: a calm half that is not bonds            status: screened (nothing replaces the existing half)
- Group:        allocation
- Thesis:       The half that is not momentum should hold up when momentum falls, without resting on the bond market.
- Edge:         Gold and trend premia; T-bills have no edge and are the yardstick.
- Evidence:     desk: `ndx_gold_mix` (gold is hindsight), `xa_trend`, `dual_momentum_etf`.
- Instruments:  `gold`: GLD, one order a month to reset the halves. `trend5`: SPY, EFA, VNQ, GLD, DBC, a fifth each, held while
                its 12-month return beats the T-bill; at most about 6 orders a month. `goldtrend`: GLD with the same rule.
- Data:         daily store (funds, total return), 2008-03 to 2021; the existing half to 2018. Low-volatility equity funds
                (SPLV 2011, USMV 2011) and managed-futures funds (WTMF 2011, DBMF 2019) did not exist in 2008: dropped at
                idea stage, not looked at. Trial rows: `pf_calm`.
- Screen:       `calm.py`, `calm_sleeves.csv`. Momentum half with the monthly filter, the sleeve as the whole other half.
                Book return and largest loss inside each stretch; correlation = daily, sleeve with the momentum half.

| Calm half | 2008 (Mar on) | 2011 | 2015-16 | 2018 | 2020 | 2008-18 a year, loss, Sharpe | 2008-21 a year, loss, Sharpe |
|---|---|---|---|---|---|---|---|
| existing (rb_core, xa_trend) | -11%, -17%, corr 0.06 | -3%, -16%, 0.35 | +14%, -16%, 0.33 | -7%, -16%, 0.57 | not read | 10.5%, -17%, 0.81 | not read |
| T-bills | -10%, -15% | -6%, -18% | +13%, -14% | -6%, -14% | +21%, -17% | 9.2%, -18%, 0.76 | 10.8%, -18%, 0.83 |
| gold | -14%, -25%, -0.15 | -2%, -13%, -0.01 | +13%, -17%, -0.12 | -7%, -16%, 0.02 | +35%, -21%, 0.22 | 10.6%, -25%, 0.71 | 13.3%, -25%, 0.83 |
| gold trend | -22%, -24%, -0.18 | -2%, -13%, -0.01 | +9%, -14%, -0.08 | -8%, -16%, 0.06 | +35%, -21%, 0.22 | 10.2%, -27%, 0.73 | 12.5%, -27%, 0.83 |
| trend on 5 funds | -15%, -19%, 0.02 | -6%, -22%, 0.74 | +13%, -16%, 0.57 | -10%, -18%, 0.67 | +19%, -25%, 0.71 | 10.7%, -22%, 0.71 | 13.0%, -25%, 0.80 |
| momentum half alone | -20% | -13% | +26% | -14% | +43% | loss -34% | loss -34% |

- Reading:      none of the three lowers the book's loss against plain T-bills. Gold adds about 2 points a year over T-bills
                (2008-21) for 7 points more loss: it was a volatile asset (-46% of its own) that rose, and uncorrelated is not
                calm. The fund trend rule moves with momentum (0.6 to 0.7) once bonds are taken out.
- Verdict:      dropped as replacements. Worth telling the owner: **T-bills as the calm half give most of the result** (9.2%
                against 10.5% a year to 2018, loss -18% against -17%) with about 16 orders a month instead of about 50.
- Next step:    none. A pre-registered read of the two-part book could carry the T-bill half as its simple yardstick.

### pf_stagger: the filter on four weekly dates            status: screened (form of `pf_turn_filter`)
- Group:        momentum, risk control
- Thesis:       Four small decisions a month instead of one: less depends on the day, and the owner gets several chances.
- Edge:         None of its own; it averages over the decision date.
- Evidence:     `pf_turn_filter` second look (the sign on the Nasdaq book depended on the day).
- Instruments:  the momentum book's 10 stocks; at each of sessions 5, 10, 15 and the last, a quarter is sold or bought back
                if that tranche's signal changed. About 5 to 7 sessions with such orders a year (monthly form: 1 to 2), the
                same money moved.
- Data:         as `pf_turn_filter`: W 1928-2021, N5 2007-21, S5 2005-21, momentum half 2008-18. Trial rows: `pf_stagger`,
                `pf_stagger_two`.
- Screen:       `stagger.py`, `stagger.csv`. Three variants: S1 quarters (turning point), S2 whole book every 5th session,
                S3 quarters of the 200-day rule. S1 as fixed: W 14.5%, -62% (plain 14.0%, -84%; same average exposure -79%),
                +1.5 points a year against it (t 2.0); N5 24.3%, -42%, -1.3 points; S5 16.8%, -39%, +1.2; 5 bp (W 10 bp).

Spread from the choice of date (monthly form on 20 sessions and the last one; quarters on five anchors), turning point:

| Book | Plain | Monthly: return, loss | Quarters: return, loss | Gain against same exposure, monthly / quarters |
|---|---|---|---|---|
| W | 14.0%, -84% | 13.0 to 15.7%, -50 to -83% | 14.1 to 14.6%, -62 to -68% | +0.2 to +2.6 / +1.2 to +1.6 |
| N5 | 27.1%, -52% | 21.6 to 29.3%, -39 to -50% | 24.1 to 26.3%, -39 to -44% | -3.2 to +2.5 / -1.4 to +0.3 |
| S5 | 15.8%, -67% | 12.4 to 19.2%, -32 to -52% | 15.9 to 17.1%, -38 to -40% | -2.2 to +3.5 / +0.6 to +1.6 |
| momentum half 2008-18 | 16.3%, -53% | 12.6 to 22.2%, -34 to -39% | 16.6 to 18.4%, -34% | -2.1 to +5.9 / +1.1 to +2.5 |

- Two-part book (existing calm half): month end 10.5%, -17%; over the 21 possible days **8.1 to 12.7% a year**, loss -16 to
  -20%, Sharpe 0.65 to 0.97; quarters 10.6%, -16%.
- S2 (whole book weekly): twice the money moved; the spread from the date is narrower than monthly and wider than the
  quarters (W loss -54 to -66%), and on the Nasdaq book it is worse than the quarters; not preferred. S3: the same narrowing
  for the 200-day rule, at lower return on W and N5.
- Reading:      no new return. The quarters give about the middle of the monthly figures with little of the date luck. It
                does not change the verdict on the Nasdaq book (no gain at the same exposure).
- Verdict:      use the quarters as the form to pre-register; quote no single-day figure as the filter's result.
- Next step:    in the pre-registration of `pf_turn_filter` and `pf_two_part_filter`, fix S1 (sessions 5, 10, 15, last).

### pf_turn_filter: momentum with a turning-point filter            status: candidate
- Group:        momentum, risk control
- Thesis:       Momentum loses most in long market falls. Leaving only when both the slow (12 months) and the fast
                (1 month) trend of the index are down avoids most of a long fall and returns after one good month.
- Edge:         The known trend premium of the market. It fails in fast crashes and in sideways markets.
- Evidence:     Goulding, Harvey, Mazzoleni on momentum turning points (from memory). Desk: `turning_point_lev` tested the
                same signal on the index with leverage (loss claim falsified, 5 of 10 series). Five earlier drawdown
                attempts: only a market filter protected. New here: applied to winners, 93 years, against the same exposure.
- Instruments:  the momentum book's stocks, sold and bought back whole; about one switch a year (0.7 to 1.6).
- Data:         French daily portfolios and factors; desk records, frozen settings, with the dead names from Aug 2016.
- Screen:       table above. Sharpe against the same exposure: W +0.07 (-0.03 to 0.18), N5 +0.01 (-0.11 to 0.15), S5 +0.05
                (-0.14 to 0.26). Sub-periods on W: +0.12, +0.07, -0.03, +0.03 (1928, 1950, 1975, 2000 on); 2013-21 is
                negative on both desk books. Costs hardly matter.
                Same weight path put on random other dates: 0.8% of 1,000 did as well on W. With 15 variants tried, that
                is about 12%, not significant.
- Second look:  (`check_turn.py`, `turn_check.csv`) Regions 1992-2021, turning point / 200-day, gain in points: Europe
                +1.0 / +3.8, Japan +2.7 / +2.6, Asia-Pacific +2.2 / +0.9; loss smaller in all six. Decision day: W positive
                on 20 of 20 days for both rules, S5 17 and 19, **N5 4 and 8**. One more day of delay changes little.
- Reading:      risk reduction through a known premium. The W sample overlaps with the index history already read by
                `turning_point_lev`, so it is not independent evidence.
- Verdict:      keep as candidate: the only form with broad support. Not a source of more return.
- Next step:    pre-register one question: does the filter, split over four weekly decision days, cut the largest loss of
                the momentum book by more than holding the same average share does? Nothing is unseen for US large caps;
                the regional winners from 2022 are the least-read data.

### Dropped forms of job 2, one line each
- `pf_vol_size`: no gain at the same exposure on any book, negative on N5; agrees with `risk_layer`.
- `pf_crash_state`: the state is on so rarely (0.1 to 0.5 changes a year) that nothing can be decided. Holding the index
  instead keeps the market loss, as the knowledge base warned (`idea_hb_state_momentum`).
- `pf_dd_rule`: gain between -1.2 and +0.9 points, no t above 1: holding less does the same without rules.
- `pf_breadth`: +0.2 on W, below the market average rule it was meant to improve.
- `pf_hide`: helps S5, hurts N5. From 1962 on W it gained in 1962-74 and from 2000, lost in 1975-99.

## Job 3: books with weights fixed in advance

`books.yaml`, `combine.py`, `combo_books.csv`. Monthly weights from data through the day before, traded at the close,
drifting in between, 5 bp per unit moved. Momentum counts once (N5 and S5 half each). `rb_core` and `xa_trend` end in
2018 because their own locked periods start in 2019.

| Book, March 2008 to 2018 | Return | Volatility | Sharpe | Loss | Beta | Sharpe minus SPY's (95%) | Minus the best single record's |
|---|---|---|---|---|---|---|---|
| **Two parts, momentum filtered** | **10.5%** | 13% | **0.81** | **-17%** | 0.40 | +0.33 (-0.11 to 0.70) | +0.06 (-0.25 to 0.35) |
| Two parts, no filter | 10.0% | 14% | 0.71 | -33% | 0.57 | +0.23 (-0.06 to 0.46) | -0.04 (-0.29 to 0.22) |
| Five families, equal money | 7.9% | 11% | 0.70 | -32% | 0.46 | +0.22 (-0.05 to 0.51) | -0.05 (-0.36 to 0.39) |
| The same without coins | 6.9% | 11% | 0.61 | -32% | 0.47 | +0.14 (-0.12 to 0.37) | -0.14 (-0.44 to 0.27) |
| Five, inverse volatility | 3.1% | 5% | 0.53 | -20% | 0.19 | +0.06 (-0.33 to 0.50) | -0.22 (-0.67 to 0.42) |
| Five, equal risk | 3.4% | 5% | 0.57 | -20% | 0.19 | +0.09 (-0.31 to 0.52) | -0.18 (-0.66 to 0.41) |
| SPY / QQQ / 60/40 | 8.2% / 13.6% / 7% | 20 / 21 / 11% | 0.47 / 0.69 / 0.63 | -52% / -49% / -32% | | | |
| Best single: Nasdaq momentum | 19% | 28% | 0.75 | -46% | | | |

**No combination is shown to be better than its best part: every interval includes zero.** The best part was picked with
hindsight, which makes that comparison strict.

### pf_two_part_filter: half momentum with the filter, half calm sleeves     status: candidate
- Group:        allocation, momentum
- Thesis:       A return part and a part that hardly falls with stocks, reset monthly to half each.
- Edge:         Market and momentum premium on one side, bond, gold and trend premia on the other, plus a market filter. All
                known premia. It stops working when stocks and bonds fall together.
- Evidence:     desk: team D, `multi_premium`, open point 3. The long version below.
- Instruments:  5 Nasdaq-100 and 5 S&P 500 stocks, 3 to 4 funds, about 28 trend funds. One session a month.
- Data:         2008-03 to 2018; weights 50/50 fixed before any figure.
- Screen:       table above. From February 2009, after the crash, it is **no better** than the unfiltered book (0.99
                against 1.03) and below 60/40 (1.10): the filter's gain is one episode, 2008.
- Owner's measure (`practice_owner.csv`; share of 2,000 paired resamples with return at least holding and loss at most two
                thirds): against SPY **59%**, against QQQ 21%. At 1.5 times (T-bill plus 2.5%) 13.8% a year, loss -26%, against
                QQQ 13.6%, -49%; share 21% against QQQ. The book without the filter: 38% against SPY.
- Reading:      premia and risk reduction, no skill.
- Verdict:      keep as candidate and as the skeleton of the proposed portfolio.
- Next step:    lead's decision on 2019-2021 (below), then a pre-registered read with the frozen 50/50 weights.

### pf_long_two_part: the same shape since 1963     status: screened
- Data:         published winners less 1% a year, 10-year Treasury return from yields, 1963-2021 (`long_two_part.py`).

| | Return | Sharpe | Loss | 1963-81 | 1982-99 | 2000-21 |
|---|---|---|---|---|---|---|
| US market | 10.9% | 0.46 | -55% | 8.2%, -48% | 17.7%, -33% | 7.9%, -55% |
| Half winners, half Treasuries | 11.6% | 0.66 | -29% | 11.1%, -25% | 17.4%, -20% | 7.3%, -29% |
| The same with the filter | 11.5% | 0.69 | -22% | 10.9%, -20% | 17.4%, -20% | 7.5%, -22% |

- Owner's measure against the market: 58% of resamples; loss part alone 85%, return part alone 65%.
- Reading:      about the market's return with less than half its loss. Treasuries rose for most of 1982-2020, and 2022 (known
                from the desk's records: stocks and bonds fell together) is outside this sample. Since 2000 the winners
                earned about the market's return, so the extra return is old.

### pf_core_rebuilt: momentum once, 15:40 reversal, half each (open point 5)     status: screened
- 2017-02 to 2021: 18.0% a year, Sharpe 1.05, loss -18%; SPY 18.3%, 0.92, -34%; QQQ 27.6%, 1.14, -29%. Minus SPY +0.14 (-0.72 to
  0.71). Owner's measure: 41% against SPY, 2% against QQQ.
- Five years, and the reversal's alpha is known to come mostly from 2020 and 2022. Interesting, not proven.

### pf_five_families, pf_add_tsy_eom     status: screened
- Coins add about 0.1 Sharpe, from the rise of 2016-17; since 2023 the coin rule has faded.
- Treasuries at month end: added to the books with the premia core +0.10 to +0.47 Sharpe, interval above zero, loss down (five
  families: -33% to -24%); nothing for the rebuilt core book. Later it was 0.13 at double cost and it failed abroad: watch
  it, do not build on it.
- Intraday band: +0.05 to +0.24, every interval includes zero.

## What running the two-part book means

| Sleeve | Names | Orders a month, at most | Cash left over by whole shares at 5k / 10k / 25k / 50k USD in the sleeve |
|---|---|---|---|
| Nasdaq momentum | 5 | 7 | 14% / 7% / 3% / 1% |
| S&P 500 momentum | 5 | 8 | 10% / 5% / 2% / 1% |
| Premia core | 3 to 4 | 4 | 4% / 2% / 1% / 0% |
| ETF trend | 28 | 31 | 33% / 18% / 8% / 4% |

- **Capital:** each sleeve is a quarter, so about 40,000 USD keeps the stock sleeves under 7% idle; the trend sleeve wants
  100,000 USD. Fractional shares (from 1 USD, day orders, no shorts, not every stock; read at docs.alpaca.markets, 26 Dec 2026)
  remove the limit, but the desk's paper job uses whole shares.
- **Work:** one session a month, about 50 orders, most of them small trend funds. Without the trend sleeve about 19. The
  reversal adds orders on about 89 sessions a year, which gives the "several chances" the owner wants.
- **Costs:** 0.3 times a year moved between the parts; double cost there changes nothing visible. The sleeves' own costs
  are already in their series.
- **Not modelled:** taxes, netting between sleeves, days when a filter switch and a month end need two sets of orders.

## For the next agent

- Done since: the four-week split (`pf_stagger`) and the non-bond sleeves (`pf_calm`). `calm.py`, `stagger.py`,
  `owner_table.py` are the code; `check_lookahead.py` covers the new signals.

- **Add a candidate with one line** in `scripts/research/search/portfolio/records.yaml` (file, column, end of development), then
  `python combine.py add <id>` prints its correlations and what it adds to every rule-weighted book; put its id in
  `books.yaml` to build a new book. `lib.load` cuts at the end of development and refuses later rows.
- Run `python check_lookahead.py` after any change. `QUANTDESK_STORE` may stay unset: the store is found from the worktree.
- A series must be daily, net, **total** return; if it is above T-bills, set `rf_add: true`.
- Do not search over weights: 50/50 and equal money by family are the frozen choices.
- Worth trying: candidates of the other areas as sleeves (`python combine.py add <id>`).
- Corrected on the way: a first run dated the fixed-weight books from a wrong start. Its rows were replaced in
  `trials.csv` before any reading was written down.

## For the lead to decide

1. **2019 to 2021 for `rb_core` and `xa_trend`.** The search brief ends development in 2021, these records end it in 2018. I kept
   2018. Extending to 2021 would add the 2020 crash to the two-part book, on years the desk has already read.
2. Whether `pf_turn_filter` (open point 2) and `pf_two_part_filter` (open point 3) go to pre-registration together. I would
   register the book and make the filter its one falsifiable part.

## For the owner: what each surviving book asks of you

Development periods only, screened, in-sample; dollars, no taxes. "Under water" = longest time from a high to regaining it
(`owner_table.csv`). Order counts are upper figures from the records' holdings; the capital figure keeps the money idle
through whole-share rounding under about 7% (with fractional shares from 1 USD it falls away).

| Book | Period | Return a year, largest loss | Worst month | Longest under water | Decisions a month | Orders a month | Capital, whole shares (USD) |
|---|---|---|---|---|---|---|---|
| Momentum 10 stocks, no filter (the plain book) | 2008-21 | 22%, -53% | -17% (Oct 2018) | 23 months | 1 | about 15 | 20,000 |
| `pf_turn_filter`, monthly | 2008-21 | 21%, -34% | -17% (Oct 2018) | 24 months | 1 | about 15, plus 10 on a switch | 20,000 |
| `pf_turn_filter` in quarters (`pf_stagger`) | 2008-21 | 21%, -34% | -17% (Oct 2018) | 23 months | 4 (one a week) | about 19 | 20,000; selling exact quarters needs fractional shares |
| `pf_two_part_filter` (rb_core and trend funds) | 2008-18 | 10.5%, -17% | -9% (Oct 2018) | 19 months | 1 | about 50 | 40,000 for the stocks; 100,000 for the 28 trend funds |
| The same, T-bills as calm half | 2008-21 | 10.8%, -18% | -9% (Oct 2018) | 24 months | 1 | about 16 | 40,000 |
| The same, gold as calm half | 2008-21 | 13.3%, -25% | -12% (Sep 2011) | 17 months | 1 | about 16 | 40,000 |
| `pf_core_rebuilt` | 2017-21 | 18%, -18% | -8% (Oct 2018) | 6 months | 1, plus a 15:40 check every day | about 22 | 40,000 |
| Five families, equal money | 2008-18 | 8%, -32% | -13% (Oct 2008) | 28 months | 1, plus daily reversal and coin checks | about 60 | 100,000 or more |
| `pf_long_two_part` (published portfolios: a yardstick, not buyable as it stands) | 1963-2021 | 11.5%, -22% | -13% (Oct 1978) | 38 months | 1 | few | not applicable |
| SPY, for comparison | 2008-21 | 12%, -52% | -17% (Oct 2008) | 35 months | 0 | 0 | one share |
| QQQ, for comparison | 2008-21 | 19%, -49% | -16% (Sep 2008) | 22 months | 0 | 0 | one share |

Read with it: every book here was looked at after the fact, on years in which US large stocks and, until 2021, bonds did well.

## Fourth pass: gates across countries

26 Dec 2026, after the second literature scout (LT28 to LT45). Development only, every series cut at 2021-12-31 on reading. Code: `gates_abroad.py`
(rules, data sets and readings written in its docstring before the first figure), `gates_null.py` (checks added after it), `gates_mix.py`,
`gates_auction.py`. Tables: `gates_abroad.csv`, `gates_mix_abroad.csv`, `gates_mix.csv`. 654 rows in `trials.csv`.

**What a careful reader should now believe about the gate family**

1. **The loss reduction is real outside the US.** In both data sets the gates lost less in falls than the same money held at a constant average
   share, also without 2007-09, and far more clearly than on shuffled history without trends.
2. **More return is not shown.** Expect about the return of holding. The extra over the same average share is 1 point a year (interval includes
   zero) on national indices; it came from 1995 to 2012, and from June 2013 to 2021 it was **negative** in both sets (-0.6 to -2.4 points).
3. **`pf_turn_filter` does not beat the plain 10-month trend abroad.** Per unit of exposure they are level. The turning point stays invested more
   (83% against 68% of the time), so it keeps slightly more return and protects less. That is a choice of dose, not a better signal.
4. **The unemployment key stays a US result nobody has confirmed.** No foreign first prints are in the store.

### Inventory (counts only)

| Set | Countries | From | Return | Cash |
|---|---|---|---|---|
| `ext/index_daily`, one index per country, 10 years or more | 27 | Japan 1965, Canada 1979, Britain and Australia 1984, Hong Kong, Singapore and Germany about 1987, 17 more by 1997, three from 2003 to 2008 | price only, except Germany, Norway, New Zealand, Brazil | central bank rate (`bis_policy_rates`), before it call money (FRED); **none** for Taiwan, Singapore, Hong Kong before 1998: US T-bill |
| `ext/jkp` country markets, daily, 50 stocks or more | 39 without the US | 1984 to 2001 | total, dead companies included, in dollars | US T-bill |
| `ext/french` regions | 4 | 1990 | total, in dollars | US T-bill; already read with both rules (`check_turn.py`) |
| `ext/long_history` | 18 (JST, yearly); Germany monthly from 1960 | | yearly points and monthly averages: unfit for a monthly rule, not used | |

- Denmark, Finland and South Africa have under 10 years of index data (they are in the JKP set). The "twelve foreign indices" of the ETF agents are a subset of the first line.
- **Labour series with first prints for other countries: none.** `first_releases` and the raw ALFRED folder hold US series only; the one foreign
  unemployment column (`jst_annual`) is yearly and revised, and was not used. **LT28 (own keys) and LT31 (vacancies): needs data.**
  LT28 with the *US* key on foreign indices would be possible with the store; it was not run (not in this order).

### pf_gates_abroad (LT29): one trend rule and the turning point, country by country            status: screened (loss reduction supported, extra return not)
- Group:        market timing, risk control
- Thesis:       if the gates are more than a reading of 11 US falls, unchanged rules must also cut losses in other countries.
- Edge:         trend premium of stock markets; paid by holders who sell at the bottom. It costs in sideways years and quick recoveries.
- Instruments:  country or region funds against T-bills; about 1.7 (trend) to 2.4 (turning point) units moved a year per country.
- Data:         **L** (headline): 27 national indices, local currency, 2.5% a year added to price indices for dividends (as `ind_trend`), local cash.
                **J**: 39 JKP markets. 10 bp per unit moved. Unfiltered index levels cannot be bought at these closes.
- Rules:        one form each, frozen from the US work: *trend* = out under the mean of today's level and the nine month ends before; *turning point* = out
                when down over 252 and over 21 sessions. Quarters on sessions 5, 10, 15 and the last; lag 1. No refit.
- Independence: out of sample for the **settings**, not unseen data. Earlier reads: `ind_trend` (24 of these indices from 1995, other trend rules), `turning_point_lev`
                (7 indices to 1994, same signal with leverage; its loss claim **failed** on most of them), EA03, EA19 and EA22 (12 indices), `check_turn.py` (3 regions), and Clare
                and others (1995 to May 2013). The two sets overlap in countries and years: they are one test seen twice.
- Looks:        4 pooled (2 rules, 2 sets), 132 by country, then the cuts and checks below.

Mean over countries:

| Set, rule | Held | Rule | Same average share held | Invested | Smaller loss than the share | Gain positive |
|---|---|---|---|---|---|---|
| L, trend | 9.3%, -61% | 9.3%, -35% | 8.4%, -44% | 68% | 21 of 27 | 20 of 27 |
| L, turning point | 9.3%, -61% | 10.1%, -40% | 8.9%, -53% | 83% | 25 of 27 | 21 of 27 |
| J, trend | 8.7%, -73% | 10.2%, -43% | 7.3%, -55% | 64% | 31 of 39 | 36 of 39 |
| J, turning point | 8.7%, -73% | 10.8%, -52% | 8.1%, -65% | 80% | 34 of 39 | 32 of 39 |

**The count.** 256 falls of 20% or more in L (541 in J), but countries fall together. An equal mix of the L countries had **14 separate falls** since 1966.
The unit of evidence is therefore a calendar window of three years, all countries together: 19 windows in L (16 with a fall), 13 in J (12). Intervals: bootstrap over windows.

| | L: trend | L: turning point | J: trend | J: turning point |
|---|---|---|---|---|
| Loss saved per fall against the same share, log points | **+10.6 (2.5 to 18.3)** | **+9.5 (1.9 to 16.9)** | **+10.8 (3.8 to 17.3)** | **+9.7 (2.8 to 16.6)** |
| The same without 2007-09 | +6.8 (0.9 to 11.6) | +5.9 (0.8 to 10.6) | +7.6 (2.4 to 11.4) | +6.2 (1.6 to 10.0) |
| Windows won | 11 of 16 | 11 of 16 | 11 of 12 | 10 of 12 |
| Gain against the same share, points a year | +0.9 (-1.5 to 3.5) | +1.0 (-0.8 to 2.8) | +2.6 (-0.1 to 5.4) | +2.2 (0.0 to 4.7) |
| without 2007-09 | -0.2 (-2.0 to 1.7) | +0.4 (-1.1 to 1.9) | +1.5 (-0.8 to 3.5) | +1.2 (-0.4 to 2.9) |
| to 1994 / 1995 to May 2013 / June 2013 to 2021 | -0.3 / +2.8 / **-2.4** | +0.4 / +2.6 / **-1.8** | 0.0 / +5.1 / **-1.4** | -0.9 / +4.2 / **-0.6** |
| developed countries only (cut made after the first look) | +0.6 (-1.9 to 3.3) | +0.7 (-1.2 to 2.6) | +1.2 (-1.8 to 4.0) | +0.8 (-1.7 to 3.5) |
| emerging countries only | +1.4 (-1.2 to 4.6) | +1.6 (0.0 to 3.5) | +4.2 (1.4 to 7.5) | +3.8 (1.6 to 6.4) |

**Turning point against trend**, paired: gain per exposure +0.1 (-1.0 to 1.1) in L and -0.4 (-1.3 to 0.5) in J; growth +0.7 (-0.7 to 2.0) and +0.6 (-0.9 to 2.0).
In a fall the turning point loses 9 to 11 log points **more** (interval well clear of zero); its largest loss is the smaller one in only 5 of 27 and 6 of 39 countries.
The US market says the same in this form (1961-2021, gain +0.4 against +0.5). So its lead was never a better signal, in the US or abroad: it is out of the market less often.

**Is saving loss in falls automatic?** Partly it could be, because falls are picked afterwards. With the calendar cut into blocks of 21 sessions and shuffled (same order in
all countries, 60 times, set L), the trend rule saves +1.4 log points per fall (5% to 95%: -0.7 to 3.6) and the turning point +0.8 (-0.7 to 2.4), against 10.6 and 9.5 in the real order.
No shuffle came near. The gain is -0.5 on shuffled data; 3 of 60 (trend) and 0 of 60 (turning point) shuffles reached the real one. So there is
trend in the sample as a whole; its size in return is what stays open.

- Reading:      insurance that worked, at about no cost over the whole sample and at a clear cost since 2013. The larger gain in J sits in emerging markets, whose
                indices include small, thinly traded shares: stale prices make trends look better than anyone could trade. Do not quote it as a return.
- Weak points:  L before 1984 is Japan and Canada alone; US bills stand in for cash in three places; the windows are few (13 to 19), so the intervals are if anything too narrow;
                the choice of 2007 as a window start was made knowing history (starts moved by one or two years: L gains still include zero, J turning point too).
- Checks:       look-ahead test (later returns replaced, exposures unchanged) passed; Germany and Japan rebuilt with separate code, identical.
- Verdict:      loss reduction supported abroad for the family; no claim of extra return; no preference between the two rules on evidence.
- Next step:    in the pre-registration of the book, claim only the smaller loss against the same average share. Choose the rule by the exposure the owner wants
                and say so. LT29's other question (one world signal for all countries) was not looked at.

### pf_gates_mix (LT30): equal parts of the gates            status: screened, useful as a form, no new return
- Form:         one, fixed before looking: a third each of trend, turning point and unemployment gate in the US, half each of the first two abroad; quarters as above; no reweighting.

| Quarters | Trend | Turning point | Unemployment gate | **Mix** | Held |
|---|---|---|---|---|---|
| US market 1961-2021 | 9.8%, -30% | 10.6%, -32% | 11.7%, -34% | **10.8%, -31%** | 10.6%, -55% |
| Published winners 1961-2021 | 15.0%, -39% | 16.0%, -41% | 17.6%, -43% | **16.3%, -40%** | 16.3%, -56% |
| Nasdaq momentum 2007-2021 | 21.7%, -41% | 24.3%, -42% | 27.2%, -41% | **24.5%, -40%** | 27.1%, -52% |
| S&P 500 momentum 2005-2021 | 17.7%, -29% | 16.8%, -39% | 20.9%, -32% | **18.6%, -31%** | 15.8%, -67% |
| L, mean of 27 countries | 9.3%, -35% | 10.1%, -40% | needs data | **9.8%, -35%** | 9.3%, -61% |
| J, mean of 39 countries | 10.2%, -43% | 10.8%, -52% | needs data | **10.6%, -45%** | 8.7%, -73% |

- Same exposure: US market +0.8 points (t 0.9), winners +1.5 (1.8), Nasdaq book -0.1 (-0.1), S&P 500 book +3.2 (1.4); L +0.9 (-1.1 to 3.1), J +2.4 (0.0 to 5.1). Loss saved per fall
                abroad +10.2 (2.4 to 17.7) and +10.4 (3.5 to 17.1), as good as the trend rule alone.
- Decision day: with the whole decision on one of 21 days the market gain ranges from +0.1 to +1.2 (trend -0.1 to +1.1, turning point -1.0 to +1.3, gate +0.9 to +2.1);
                with quarters from +0.7 to +0.8. **The quarters do most of that work; the mix adds a little.** On the Nasdaq book the sign still depends on the day (-0.4 to +0.9 in quarters).
- Cost to the owner: about 8 to 11 order sessions a year instead of 1 to 7, each for a twelfth of the book.
- Reading:      the mix keeps the loss reduction (within 3 points of the best gate everywhere) and gives the middle return. It removes the bet on one gate; it finds nothing.
                The unemployment gate looks best alone in every US row, but it was chosen on these falls.
- Verdict:      the honest default if the owner wants a gate and no choice between rules. Not a find, and not to be sold as one.
- Next step:    if used, register it in this form, with the same single claim as above.

### pf_lt34 (LT34): has the Treasury auction effect weakened?            status: checked, consistent with weakening, not proven
- What:         only the auction part of `ev20` in its frozen form (TLT from the close of the 30-year auction day to the sixth-last close, else T-bills, 5 bp a side), events area's code, split fixed by the
                order. No variants. The point figures of this split were already in `events.md`; new are the intervals (months drawn with replacement).

| | Excess return a year | Sharpe | Alpha to TLT | Per auction, gross |
|---|---|---|---|---|
| 2009-2014 (70 auctions) | 6.5% (0.5 to 12.6) | 0.72 (0.05 to 1.39) | 4.8% (-0.2 to 9.7) | 66 bp (standard error 27) |
| 2015-2021 (84) | 3.8% (-0.8 to 8.2) | 0.42 (-0.09 to 0.95), double cost 0.28 | 1.8% (-2.3 to 5.8) | 41 bp (19) |
| later minus earlier | -2.8 (-10.5 to 4.7) | -0.29 (-1.15 to 0.54) | -2.9 (-9.3 to 3.5) | -25 bp (33) |

- Reading:      the direction agrees with the New York Fed (weaker since 2015): about 40% less per auction. Our data cannot confirm it: the difference is well inside chance. "Ended after 2010"
                is not what this window shows, but the 2010-2014 figure alone was not looked at. Since 2015 the auction part is not distinguishable from zero.
- Verdict:      do not carry the auction part as an edge of its own. What supports `ev20` is the month-end part, which had its own fading (`tsy_eom`).

### pf_lt39 (LT39): Europe's winners behind the filter            status: needs data
- `ext/intl_stocks` (FTSE 100, DAX, CAC 40) holds **survivors only** (99 members of the three have no prices), and the note of `ext/de_midcaps` forbids counting any result on it.
  Needed: European large and mid caps with delisted names, about 1995 on. Nothing was run.
- The published regional portfolios include dead companies, but they are not a stock universe, and `check_turn.py` already read Europe's winners with both filters (+1.0 and +3.8 points). No second read.

## Fifth pass: the unemployment key with own-country first prints

26 Dec 2026. Development only; this data ends in March 1999. Code: `vint_xls.py`, `vint_data.py`, `vint_gate.py` (rule, cut, control and reading in its docstring, written
before any return was computed). Table: `vint_gate.csv`. 88 rows in `trials.csv`. Data sheet: `docs/research/next-level/data/macro_vintages.md`.

**Verdict: no. In this data the unemployment key is worth nothing outside the US that the plain 10-month trend does not do better.** It gives up most of the protection in falls, and more
return is not shown. The limit: the sample misses 2001-03 and 2007-09, so this is "no support", not a proof that the key cannot work.
**For `pf_lt05`: keep it only as a comparison line beside the filter, without a claim. Do not pre-register it and do not choose it as the gate.**

**Sources.** Dallas Fed used (its terms: "Reproduction of the Bank's information, data, or materials contained herein may be made without limitation as to quantity, provided it is
not distributed for the purpose of private gain and is appropriately credited to the Bank"; automated access not mentioned, `robots.txt` leaves the files open).
**OECD: blocked: its terms page refused automated reading (403), so the terms could not be checked.** Nothing was fetched there. That is the source with 1999 to 2021.

### pf_lt05_own: price filter gated by the country's own unemployment            status: screened, no support
- Form:         the sceptic's frozen form, one, no refit. Quarters of the book, lag 1, 10 bp. The source is quarterly, so "last twelve first prints" are the last four quarters.
                Only the issue's month is known: a value counts from the end of the following month, about three months after the quarter's end.
- Coverage:     18 of the 27 countries have a file; **12 can be judged** (1,000 sessions or more): Japan from 1974, Canada 1980, Britain and Australia 1985, Germany 1989, France, Switzerland and
                Belgium 1991-92, Netherlands, Austria, Spain and Mexico 1993-95. Italy and South Korea are too short; Norway, Sweden, New Zealand and Turkey have no index history before 1999.
- The count:    32 falls of 20% or more, in only **7 calendar windows** of three years (9 windows in all).

| Mean of 12 countries | Return, loss | Same average share | Invested | Smaller loss than the share | Gain against the share, points a year | Loss saved per fall against the share, log points |
|---|---|---|---|---|---|---|
| Held | 16.3%, -40% | | 100% | | | |
| Trend | 15.0%, -27% | 15.2%, -30% | 74% | 7 of 12 | -0.3 (-2.7 to 1.7) | **+9.3 (4.3 to 15.6)** |
| Turning point | 16.3%, -35% | 16.1%, -35% | 88% | 3 of 12 | -0.1 (-0.9 to 1.1) | +5.8 (2.1 to 11.8) |
| **Own key** | 16.6%, -37% | 15.7%, -36% | 88% | 3 of 12 | +0.4 (-1.2 to 1.5) | +4.1 (1.2 to 8.7) |

| Own key minus | Gain per exposure | Growth | Loss saved per fall, own share | Raw result in a fall | Countries with the smaller loss |
|---|---|---|---|---|---|
| Trend | +0.6 (-1.0 to 2.9) | +1.0 (-1.0 to 2.9) | **-5.2 (-8.3 to -2.1)** | **-12.3 (-17.0 to -9.2)**, worse in 7 of 7 windows | 1 of 12 |
| Turning point | +0.4 (-1.3 to 1.3) | +0.1 (-1.5 to 0.9) | -1.6 (-4.7 to 0.0) | -2.6 (-5.9 to -1.2) | 1 of 12 |

Intervals: bootstrap over the calendar windows, as in the fourth pass. Double costs take 0.1 points from the own key and 0.2 from the other two.

| By country: return, largest loss | Held | Trend | Turning point | Own key | Own key: gain against its share (t) |
|---|---|---|---|---|---|
| Japan 1974-99 | 7.9%, -61% | 8.5%, -26% | 8.4%, -55% | 6.6%, **-59%** | -1.0 (-0.6) |
| Britain 1985-99 | 14.7%, -35% | 10.7%, -29% | 12.8%, -35% | 12.9%, -35% | -1.5 (-1.5) |
| France 1991-99 | 13.8%, -32% | 9.2%, -22% | 12.3%, -32% | 12.3%, -32% | +0.3 (0.1) |
| Belgium 1992-99 | 18.4%, -25% | 17.3%, -25% | 18.0%, -25% | 18.7%, -25% | +1.4 (1.0) |
| Netherlands 1993-99 | 26.4%, -37% | 19.4%, -26% | 24.6%, -37% | 23.4%, -37% | -1.3 (-1.1) |
| Spain 1994-99 | 28.7%, -34% | 23.8%, -29% | 28.3%, -34% | 32.6%, -34% | +5.8 (2.2): one spell, already out at the start |
| Mexico 1995-99 | 22.0%, -46% | 34.2%, -21% | 27.7%, -26% | 24.9%, -46% | +0.9 (0.1) |
| *Seasonal key:* Canada 1980-99 | 8.8%, -42% | 9.4%, -29% | 9.3%, -31% | 9.4%, -31% | +0.4 (0.3) |
| Australia 1985-99 | 11.4%, -50% | 10.0%, -43% | 10.2%, -47% | 11.5%, -50% | +0.2 (0.2) |
| Germany 1989-99 | 13.8%, -38% | 12.4%, -24% | 12.4%, -37% | 16.2%, -24% | +2.8 (1.2) |
| Switzerland 1991-99 | 25.8%, -39% | 21.4%, -25% | 24.0%, -39% | 24.6%, -39% | +0.6 (0.4) |
| Austria 1993-99 | 4.5%, -39% | 3.4%, -19% | 7.1%, -21% | 6.5%, -28% | +1.8 (0.6) |

**A flaw found before any return was seen: in five countries the key is mostly the season.** The OECD printed their rates without seasonal adjustment, so the newest value is above the year's mean in
winter. In Austria the key is on after every first-quarter print and never after the second or third; in Canada after every first-quarter print and after 8% of the third.
Their better figures are therefore no evidence for a labour signal. The cut was fixed beforehand:

| Cut | Loss saved per fall against the share | Gain against the share | Minus trend, loss saved | Smaller loss than the share |
|---|---|---|---|---|
| Usable key (7 countries, 18 falls) | +1.6 (-3.5 to 11.2) | -0.1 (-2.7 to 1.7) | **-9.2 (-16.6 to -3.1)** | **0 of 7** |
| Seasonal key (5 countries, 14 falls) | +7.4 (-0.8 to 14.1) | +1.0 (-0.3 to 2.6) | -0.1 (-3.4 to 2.1) | 3 of 5 |

**The published claim** (largest losses with own data stay high: Germany -53%, Canada -47%, Japan -65%, to 2019).
- **Japan: yes.** -59% with the key, -61% held, -26% with the plain trend. Unemployment was still falling while shares fell from the end of 1989, so the key kept the money in for the whole first fall (-64 log points).
- **Germany and Canada: cannot be said.** -24% (held -38%) and -31% (held -42%) here, but the spans hold neither 2000-03 nor 2007-09, and both keys are seasonal.

**Can this data show anything? The US control** (fixed beforehand; US market, July 1974 to March 1999, 5 falls, 5 bp). Held 15.7%, -33%.

| | Return, loss | Gain against the share | Saved per fall |
|---|---|---|---|
| Trend | 12.5%, -30% | -1.2 | +9.1 |
| Turning point | 14.4%, -30% | -0.5 | +7.3 |
| Monthly key, true release days | 14.6%, -33% | **-0.3** | +9.0 |
| The key slowed like the foreign data | 13.7%, -33% | **-1.2** | +5.5 |

- In these years **the key earned nothing extra in the US either**: its US gain comes mostly from 1969-74 and 2001-09 (sceptic's table). So the missing extra return abroad says little.
- The slow data cost the US key about 3.5 log points per fall. The foreign shortfall against the trend is larger with a usable key (9.2), but part of it is the data and not the idea.

- Reading:      a second key that keeps money in longer: more exposure, less protection, no better per unit of exposure. The same as LT28 (US key abroad) and LT32 (credit, curve).
- Weak points:  one long series (Japan); the fall of 1998 is in 11 of 12 countries and was a fast fall no labour key can catch; quarterly rates; Japan's rate is marked unadjusted from 1991; breaks in definition (Netherlands 1989, Belgium 1991, before or at the start of their spans);
                2.5% a year stands in for dividends; seven windows make the intervals too narrow if anything.
- Checks:       look-ahead test (later returns and later issues replaced, exposures unchanged) passed in every country; Japan rebuilt with separate code, identical on every day.
- Verdict:      no support outside the US. `pf_lt05` stays as a comparison line only. The gate, if there is one, is the trend, the turning point or their mix (fourth pass).
- Next step:    none by default. Only the OECD's monthly issues from 1999 would add 2001-03 and 2007-09; someone would have to read its terms by hand first. A new test needs seasonally adjusted rates.
