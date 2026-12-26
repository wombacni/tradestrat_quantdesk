# Area `portfolio`: from records to a book

State: 26 Dec 2026, second agent. Everything here is **screened, in-sample**: development periods only, no locked period
opened, 425 looks in `scripts/research/search/portfolio/trials.csv`. Later figures of old records are quoted from their
published result files and were not used to choose anything.

## All ideas

"Loss" is the largest fall from a high. "Same exposure" compares with the plain book held at the form's average share.

| Id | Idea | Status | Headline figure (development) |
|---|---|---|---|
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
