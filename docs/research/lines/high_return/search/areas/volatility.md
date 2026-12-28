# Area volatility: ideas, screens, verdicts

State: 27 Dec 2026, first agent. 11 ideas screened. **No candidate.** Two are interesting and not proven (VO03 cover
while the VIX curve is inverted, VO08 v3 the five sessions before the VIX settlement). Everything is in-sample screening
on data to 2021-12-31. Looks: `scripts/research/search/volatility/trials.csv` (76 rows, 16 of them checks of
neighbouring settings). A first run of s01 had a sign error in the constant-leverage SVXY series; its rows were wrong
and were deleted, not counted.

## What I learned about this area (read first)

1. **The store lacks the dead products.** XIV, ZIV, TVIX, VIIX and the first VXX are missing. SVXY is the survivor of
   the short side: it lost 83% on 6 Feb 2018 and changed from -1x to -0.5x at the close of 27 Feb 2018. Every
   short-volatility figure here is biased upward by the choice of the product that lived.
2. **The term-structure gate does not protect by design.** In Feb 2018 it escaped or not by a hair: at 1.0 or 0.92 the
   month cost 41% to 46%, at 0.90 nothing; with the 1.0 gate one day later, 91%.
3. **Compare with less stock, not with full stock.** Most warnings only hold less stock on average.
4. **Minute bars do not improve volatility sizing** over daily closes (5 years, one book and QQQ).
5. Signals from Cboe indices are known only at 16:15 New York; all rules here fill at the next close. The store has no
   intraday VIX, so no 15:40 form was possible.

## Data (counts and dates to 2021-12-31)

| Series | From | Note |
|---|---|---|
| VIX; SKEW | 1990-01 | `ext/cboe_indices`; SKEW differs from Yahoo on 323 days, percentiles only |
| VIX9D; VIX3M; VIX6M; VIX1Y | 2011-01; 2009-09; 2008-01; 2007-01 | VIX3M from 2006-07 in `daily/_iVIX3M` (Yahoo) |
| VVIX; VXTLT (bond); COR3M | 2006-08; 2004-01; 2006-01 | parts before launch are back-calculated by Cboe; MOVE is not in the store |
| VXN, RVX | 2009-09 | not used |
| VIXY, VIXM | 2011-01 | long 1x short-term and mid-term |
| SVXY, UVXY | 2011-10 | -1x then -0.5x; 2x then 1.5x (from 28 Feb 2018) |
| VXX, VXZ (series B) | 2018-01 | the series A notes are gone |
| Minute bars VIXY, SVXY, UVXY, VXX, SPY, QQQ | 2016-01 (VXX 2018-01) | used for QQQ only |

Not used: the VIX futures set (on hold for its terms, lead's ruling). Note for the lead: `data/INDEX.md` says further
down that the holds were lifted for local research; this area did not rely on that for the futures.

## Table

SR = Sharpe ratio above T-bills. DD = largest loss. Lag 1 (signal at close t, fill at close t+1), 5 bp a side for
stock and bond funds, 10 bp for volatility products (assumed; no quote measurement for them), bills = French RF.

| Id | Idea | Status | Headline figure |
|---|---|---|---|
| VO03 | SPY 90% plus 10% VIXY while VIX > VIX3M | **not a candidate** (second pass, end of file) | 2011-2021 14.0%, DD -21%, SR 1.00 against 12.2%, -28%, 0.88 for less stock at the same volatility (t 1.5) |
| VO08 | SVXY in the five sessions before the VIX settlement | **interesting, not proven** | 2011-2021 23.1%, DD -37%, SR 0.84 against 0.56 for SVXY at the same average share; below SPY (1.00) |
| VO01 | Short volatility (SVXY) while VIX/VIX3M is low | dropped | SR 0.58 to 0.90 against SPY 1.00; rests on where the line lies in Feb 2018 |
| VO02 | Small sized SVXY sleeve beside SPY | dropped | 90% SPY + 10% SVXY: SR 1.02 against 1.01 for SPY at the same volatility |
| VO04 | VVIX as a warning | dropped | SR 0.65 to 0.67 against 0.56, but no added return without the best year |
| VO07 | Volatility sizing of momentum with 5-minute variance | dropped | SR 1.10 to 1.20 against 1.09 to 1.22 from daily closes |
| VO09 | Short volatility after a VIX jump | dropped | -24% a year, DD -97% |
| VO06 | Variance risk premium as a size | dropped | SR 0.39 to 0.42 against 0.48 at constant exposure |
| VO10 | Bond volatility (VXTLT) as a warning | dropped | SPY/TLT half each: 0.81 against 0.90 held |
| VO11 | Implied correlation as a warning | dropped | SR 0.54 to 0.58 against 0.56 |
| VO05 | SKEW as a warning | dropped | SR 0.48 against 0.51 |

## Entries (newest first)

### VO11: Implied correlation (COR3M) as a warning            status: dropped
- Group:        volatility. Thesis: high implied correlation marks stress; halve SPY. No study relied on.
- Screen:       2007-02 to 2021, above 80th / 90th / below 20th percentile of 252 days: 8.6%, 9.4%, 10.0% a year, SR 0.56,
                0.58, 0.54; constant exposure 0.56; DD -47% to -53% (2009-03-09).
- Verdict:      dropped: nothing over holding less.

### VO10: Bond volatility index (VXTLT) as a warning            status: dropped
- Group:        volatility. Thesis: Treasury option volatility warns for bonds and stocks (MOVE is used this way; memory).
- Screen:       2005-03 to 2021, out above the 80th percentile of 252 days. SPY: 8.7% against 8.8% constant, SR 0.63 against
                0.56, DD -39% (2009-03-09). TLT: SR 0.26 against 0.42. Half each: SR 0.81 against 0.90 for the same held.
- Verdict:      dropped: no return, and worse for the thing the index measures.

### VO09: Short volatility after a very large VIX jump            status: dropped
- Group:        volatility, reversal. Thesis: fear overshoots. The desk's `vix_spike_spy` (buying SPY) failed; new: the product.
- Screen:       2011-10 to 2021, SVXY as traded: after +20% in a day, 5 days: -23.7% a year, SR -0.37, DD -97% (2020-03-18);
                after +30%: -5.8%, -0.23, -58%; after +20% once VIX < VIX3M, 10 days: 2.0%, 0.20, -60% (2020-01-31).
                Feb 2018 alone: -89%, -8%, -42%. At -0.5x throughout all three stay below SVXY held at the same share.
- Verdict:      dropped: the first jump is often not the last.

### VO08: Calendar patterns in the short volatility fund            status: interesting, not proven
- Group:        seasonality, volatility.
- Thesis:       (1) weekends, (2) the option expiry week, (3) the five sessions ending on the VIX settlement Wednesday.
- Edge:         (3) hedgers roll into the next contract before settlement (my reading, weak). No named payer for (1), (2).
- Evidence:     settlement and expiry effects are discussed in the VIX literature (memory, not checked). Desk: nothing.
- Instruments:  SVXY, one round trip a month, orders at the close on known dates. EU retail: paper account only.
- Screen (2011-10 to 2021; "same share" = SVXY held all the time at the rule's average weight):
                | variant | as traded: return, SR, DD | -0.5x throughout | same share SR | turnover |
                |---|---|---|---|---|
                | weekend | -1.8%, 0.07, -77% | -7.2%, -0.35, -70% | 0.56 | 101 |
                | expiry week | 12.6%, 0.55, -33% | 5.3%, 0.36, -29% | 0.56 | 24 |
                | to settlement | 23.1%, 0.84, -37% (2016-06-13) | 13.7%, 0.76, -37% (2020-06-11) | 0.56 / 0.52 | 24 |
                Settlement rule: SVXY earns 45 bp a day inside the window against 4 outside (-0.5x: 28 against 2);
                over the same share +16 points a year (t 2.0; -0.5x +9, t 1.9), halves +22 and +11, ahead in 8 of 11
                years, without the best year +11. Without Feb 2018: SR 0.86; without Mar 2020: 0.99; double cost 0.76.
                Against SPY: alpha t 1.6 (-0.5x 1.0); second half SR 0.50 against SPY 0.94.
- Reading:      a timing pattern inside a risky product, one of three calendar variants in an area of 40 and more looks.
- Verdict:      interesting, not proven: biased product, short sample, cause weak.
- Next step:    only on VIX futures from 2004 (seven unseen years), if the owner lifts the hold.

### VO07: Volatility sizing with realised variance from minute bars            status: dropped
- Group:        volatility, momentum. Thesis: better variance measurement makes sizing work where the daily version did not.
- Evidence:     Moreira and Muir 2017 (volatility-managed portfolios); realised variance forecasts better from intraday
                data (Andersen, Bollerslev; memory). Desk: overlay o3 adds nothing to any book (2010-2021).
- Screen:       2017-01 to 2021, weight = min(1, expanding median volatility / current), QQQ 5-minute plus night,
                against constant exposure of the same average (77%).
                | variance from | momentum book: SR, DD | QQQ: SR, DD |
                |---|---|---|
                | 5-minute 21d / 5d / 1-5-21 | 1.10, 1.19, 1.20; -23%, -21%, -21% | 1.32, 1.44, 1.49; -14% to -15% |
                | daily 21d / 5d / 1-5-21 | 1.09, 1.22, 1.20; -23%, -22%, -23% | 1.28, 1.43, 1.36; -13% to -14% |
                | constant | 1.11; -31% | 1.15; -22% |
                Momentum untouched: 40.5% a year, SR 1.11, DD -39% (2020-03-18); sized 28% to 30%.
- Reading:      smaller loss in one crash-rich sample; the measurement makes no difference for the book.
- Verdict:      dropped.

### VO06: Variance risk premium as a size for stocks            status: dropped
- Group:        volatility, value. Thesis: expected returns are high when implied is far above realised variance.
- Evidence:     Bollerslev, Tauchen, Zhou 2009, RFS (memory). Desk: `vix_vrp_spy` (in or out, monthly) alpha -1.4%;
                `x_variance_risk_premium`: the premium vanished 2018-2021. New here: size instead of in/out, from 1996.
- Screen:       1996-04 to 2021: 1.5 or 0.5 by expanding median; 2 x expanding percentile; quarterly. 9.2%, 9.3%, 9.2% a year
                against 10.2%, 10.2%, 10.0% at constant exposure; SR 0.41, 0.39, 0.42 against 0.48; DD -66%, -68% (2009-03-09),
                -51% (2002-07-23); borrowing at bills + 1.5%.
- Verdict:      dropped. High-frequency realised variance (the paper's) starts 2016 here: too short to matter.

### VO05: SKEW index as a warning            status: dropped
- Group:        volatility. Thesis: expensive far puts warn of crashes. Evidence: little published support (memory).
- Screen:       1995-06 to 2021, half SPY while the 21-day mean is above the 80th / 90th / below the 20th percentile of
                5 years: 9.6%, 9.7%, 10.9%; SR 0.48, 0.48, 0.55 against 0.51; DD -55%, -55% (2009-03-09), -47% (2002).
- Verdict:      dropped: high skew says nothing; the low-skew form is 0.04 ahead, t 1.3, third look.

### VO04: VVIX (volatility of the VIX) as a warning            status: dropped
- Group:        volatility. Thesis: uncertainty about volatility rises before trouble.
- Evidence:     Huang, Schlag, Shaliastovich, Thimme 2019, JFQA, on volatility-of-volatility risk (memory; it is about option
                returns, not stock timing).
- Screen:       2007-10 to 2021, out of SPY above the 80th / 90th percentile of 252 days, or after a 5-day rise above 2 sd:
                8.9%, 10.4%, 12.0% a year against 8.6%, 9.6%, 10.2% constant; SR 0.65, 0.67, 0.67 against 0.56; DD -39%,
                -40%, -54% against -45%, -50%, -54% (all 2009-03-09). Mean return over constant -0.1, +0.3, +1.4 points
                (t below 0.7), negative in all three without the best year (2009, 2008, 2020).
- Verdict:      dropped: lower volatility, no dependable return; the edge lives in one year.

### VO03: Long volatility as crash cover, against holding less stock            status: interesting, not proven
- Group:        volatility, allocation. Continues EA26, which compared with SPY only.
- Thesis:       VIXY costs its roll while the curve rises; hold it only while the curve is inverted.
- Edge:         no premium is earned; it rests on falls continuing after the curve inverts. Sellers of cover collect most
                of the time.
- Evidence:     long VIX funds lose heavily when held (Whaley 2013; memory). Desk: EA26; `vix_term_regime` (same signal,
                worked to 2021, nothing after).
- Instruments:  SPY and VIXY, about six switches a year, orders at the close. EU retail: paper account only.
- Screen (2011-01 to 2021; rules are funded, weights sum to one):
                | rule | return | SR | DD (2020-03-23) | less stock, same volatility | SPY halved on the same signal |
                |---|---|---|---|---|---|
                | 90 + 10 VIXY while inverted | 14.0% | 1.00 | -21% | 12.2%, 0.88, -28% | 13.0%, 0.92, -21% |
                | 95 + 5 VIXY always | 12.1% | 0.88 | -26% | 12.1%, 0.88, -27% | |
                | 90 + 10 VIXM always | 12.1% | 0.92 | -25% | 11.6%, 0.88, -26% | |
                First rule: cover on 8.5% of days; mean over less stock +1.6 points a year (t 1.7), +0.8 without Feb and
                Mar 2020; ahead in 9 of 11 years (2018: -2.7); SR by half 0.85 and 1.13 against 0.80 and 0.95; without
                Feb 2018 1.03, without Mar 2020 1.10; lines 0.95 and 1.05: 13.3% and 14.9%; one day later or earlier
                14.2%, 14.3%; double cost 13.8%. Alpha t 1.5.
- Reading:      **permanent** cover is no cover: it does what holding less stock does. Conditional cover did better in
                this window, mostly in 2020.
- Verdict:      interesting, not proven: t below 2, one decade, and EA26 had already seen the signal.
- Next step:    the same rule on VIX futures 2004-2010 (2008 unseen), if the hold is lifted.

### VO02: A short-volatility sleeve sized for total loss            status: dropped
- Group:        volatility, carry. A sleeve of w can lose at most w: 5% or 10% of the account.
- Screen:       2011-10 to 2021, gate VIX < VIX3M, SVXY as traded.
                | book | return, SR, DD | SPY at the same volatility | Feb 2018 |
                |---|---|---|---|
                | 95 SPY + 5 SVXY | 18.0%, 1.02, -33% (2020-03-23) | 17.8%, 1.01, -35% | -5.6% |
                | 90 SPY + 10 SVXY | 19.0%, 1.02, -32% | 18.7%, 1.01, -37% | -7.6% |
                | bills + 10 SVXY | 4.2%, 0.73, -9% (2016-02-11) | 5.6%, 1.01, -11% | -4.1% |
                At -0.5x throughout: 1.01, 1.01, 0.69.
- Verdict:      dropped: it is more stock exposure under another name.

### VO01: Volatility risk premium through SVXY, gated by the term structure            status: dropped
- Group:        carry, volatility.
- Thesis:       hedgers pay for VIX futures above the later VIX; sell only while the curve rises.
- Edge:         insurance premium; the seller carries the jump. Crowding in the products makes the jump worse (BIS 2018).
- Evidence:     Simon and Campasano 2014; Cheng 2019, RFS (as checked in the desk's `reserve/vol_carry.md`); BIS Quarterly
                Review, March 2018. Desk: `x_vix_roll_futures` (equity beta, alpha t 0.4), `idea_w2_01`.
- Screen (2011-10 to 2021; SPY SR 1.00; **SVXY is the survivor: XIV is missing**):
                | gate | as traded (-1x, then -0.5x): return, SR, DD | -0.5x throughout | Feb 2018, as traded |
                |---|---|---|---|
                | VIX/VIX3M < 1.0 | 27.3%, 0.73, -67% (2016-02-11) | 18.5%, 0.69, -45% | -40% |
                | < 0.9 | 29.5%, 0.90, -36% (2016-03-08) | 13.7%, 0.68, -32% | 0% |
                | < 1.0 and VIX9D < VIX | 16.7%, 0.58, -51% (2016-02-10) | 8.2%, 0.42, -49% | -2% |
                | always held | 10.0%, 0.56, -95% (2020-03-18) | 13.5%, 0.52, -77% | |
                Turnover 13 to 37. Without Feb 2018 / Mar 2020, first gate SR 0.84 / 0.73. Halves of the 0.9 gate: 1.20
                and 0.49 (SPY 1.11, 0.94). Lines 0.85, 0.88, 0.92, 0.95: SR 0.24, 0.56, 0.80, 0.74. One day later:
                the 1.0 gate SR 0.55, DD -93%, Feb 2018 -91%; the 0.9 gate 0.66, -55%.
- Reading:      the gate beats holding the product always; it does not beat holding SPY.
- Verdict:      dropped.

## For the owner (execution)

`areas/executable_eu.md`: VIXY and SVXY are US funds that EU retail clients often cannot buy (no key information
document). It found only 2.25x long VIX products in Europe, no 1x long and no short one (search snippets, not proof).
A paper account does not show this block. Whether Alpaca's paper account trades SVXY and VIXY, and what a broker would
let him buy, he has to check; neither was verified here.

## Second pass: cover in stress on real futures

27 Dec 2026, second agent. Idea `VO03`. In-sample, to 2021-12-31; no locked row was read. Written form: `p2_plan.yaml`, fixed before any return was
computed. Code `p2_*.py`; 67 rows marked `p2` in `trials.csv`.

**In short.** On real contracts the cover does not hold what the first looks showed. From August 2006 to 2021 it added **0.4 points a year** to a book with
the same stock share (interval -1.7 to +2.8, t 0.35). Two crises, 2008 and 2020, carry more than all of it: without them it cost 1.1 points a year. It
came on early enough in most fast falls, so it is a real cover, and buyers paid for it about what it gave back. It misses the owner's measure, alone and
with the trend gate. **Not a candidate for a pre-registration.**

### What was known before, and what is not blind

- `vix_term_regime` (retired): all in SPY while VIX/VIX3M of the day before is at or under a line picked from 0.95, 1.00 and 1.05, else T-bills. It **sells the stocks**. The
  cover keeps 90% in stocks and buys volatility on the same days: same signal, other position.
- Its retirement note quotes a Sharpe ratio of 0.01 for the years after 2021. I knew that figure and did not use it. **A later read of this lead would not be
  fully blind**: the signal is known to have been poor there as an exit. The 2011 to 2021 funds had been seen twice, a modelled 2006 to 2010 once.
- Team E2 used the same contracts for the opposite trade (short, -5%): net Sharpe 0.27 to 0.39.
- The lead allowed the two Cboe sets for this pass (`DECISION.md`, section 8). Only statistics are kept here.

### 1. The cover, built from contracts

- Long the first and second monthly VX contract; every trading day an equal fraction of the contracts moves from the first to the second (the roll of the
  short-term VIX futures index, as the ProShares prospectus describes it). Settlement prices, collateral in T-bills.
- Cost: one tick (0.05) plus 0.0025 points a side on every contract traded, daily roll and daily reset to 10% included; stocks 5 bp. This took 0.4 points a year; doubled,
  the gain over less stock is zero.
- Both contracts settle every day from 22 August 2006. Before that 236 of 587 days lack one, and often fewer than 150 contracts traded a day.
- **It tracks the real fund.** Against VIXY, 2011 to 2021: yearly growth differs by 0.2 points after the fund's fee (0.85%, from memory), no year by more than 2.8; daily
  correlation 0.945, over five days 0.988. From 26 October 2020, when settlement moved from 16:15 to 16:00, the daily figure is 0.996. The gap before is the 15 minutes.
- **The modelled 2008 was too large**, as suspected: +446% in the model, **+123%** on contracts.

### 2. The rule against four comparisons

Signal from the close of t-1 (index values of 16:15), traded at the close of t, earning from t+1. August 2006 to 2021.

| Book | Growth | Sharpe | Largest loss | Worst month | 2006-10 | 2011-16 | 2017-21 |
|---|---|---|---|---|---|---|---|
| **90% SPY, 10% cover in stress** | **10.7%** | **0.65** | **-44%** (Oct 2007 to 9 Mar 2009) | -10.3% (Feb 2009) | 4.8%, -44% | 10.1%, -13% | 16.9%, -22% |
| SPY held | 11.1% | 0.58 | -55% (same dates) | -16.5% (Oct 2008) | 1.8%, -55% | 12.4%, -19% | 18.4%, -34% |
| Less stock: 90% SPY, 10% T-bills | 10.2% | 0.58 | -51% (same) | -14.7% (Oct 2008) | 2.1%, -51% | 11.2%, -17% | 16.7%, -31% |
| Less stock at the rule's volatility (82% SPY) | 9.5% | 0.58 | -47% (same) | -13.2% (Oct 2008) | 2.3%, -47% | 10.2%, -15% | 15.3%, -28% |
| 90% SPY, 10% cover always | 6.3% | 0.44 | -42% (Oct 2007 to 9 Mar 2009) | -9.0% (Feb 2009) | 0.1%, -42% | 5.5%, -11% | 13.1%, -19% |
| Trend gate at the same 90% average | 11.4% | 0.73 | -30% (19 Feb to 23 Mar 2020) | -13.7% (Mar 2020) | 9.3%, -22% | 10.8%, -18% | 13.9%, -30% |

The gate is `pf_turn_filter` on SPY in quarters (`pf_stagger` S1; identical to its code on all 3,883 days). It held 91.5% on average, scaled by 0.98.

| The rule less | Points a year (95%, whole months resampled) | t |
|---|---|---|
| **less stock, 90/10 (headline)** | **+0.4 (-1.7 to +2.8)**; by period +2.6, -1.0, +0.2 | 0.35 |
| less stock at the same volatility | +1.1 (-0.9 to +3.2) | 1.05 |
| permanent cover | +4.0 (+0.8 to +7.1) | 2.55 |
| trend gate | -0.6 (-4.1 to +2.9) | -0.36 |

- The timing is real in one sense: it beats permanent cover, and only 3% of 1,000 shifts of the signal in time grew as much. It is not enough to pay for the cover.
- Alpha to SPY +1.3% a year (t 1.3); 2006-10 +2.4% (t 1.4, the model had said +4.7%, t 2.6), 2011-21 +0.9% (t 0.8).
- **A second day of lag** does no harm: +0.7 (t 0.6), loss -45%.
- Neighbours, as a measure of luck: line at 0.95 -0.1, at 1.05 +0.9; cover of 5% +0.2, 15% +0.5; bought once a spell without a reset +1.3 (t 0.8, loss -37%); stocks halved instead of a
  cover -0.8. All inside chance.
- 2004-04 to 2006-07, first settle above second instead of the indices, apart from the rest: -0.5 (t -1.4), 7 short spells, no crisis; two of 23 held days have no price. It decides nothing.

**Why the fund screen looked better.** It comes out again in this code (14.0%, -21%, 2011 to 2021). But (a) at the same 90% of stocks the fund added only +0.4 (t 0.3); the 1.6 points quoted
were against a book with 80% stocks; (b) on contracts the same years give -0.5. Two fifths of the gap between fund and contracts are **one spell**: bought on 5 February 2018, the settle of 16:15 was far
above the fund's price at 16:00. Another quarter is the higher cost assumed for contracts; the rest is the noise of the 15 minutes.
*After the look*, contracts to 2010 and the fund from 2011, the kindest honest line: 11.3%, loss -44%, +1.0 over 90/10 (-1.1 to +3.3, t 0.9), without the two best episodes -0.6. The verdict is the same.

### 3. The spells that carry it

The cover was held on 485 days (12.5%), in 121 spells; 103 of them lasted five days or less and lost 26% of the book together. Spells less than a month apart make **39 episodes**: 15 gained, 24 lost.

| | Log points of the book |
|---|---|
| Sep 2008 to Apr 2009 | +14.1 |
| Jan to Apr 2020 | +9.4 |
| Jul to Nov 2011 | +4.0 |
| Aug to Oct 2015 | +2.4 |
| the other 11 that gained | +7.0 |
| the 24 that lost (Feb to Apr 2018 -5.2, Jul 2015 -2.8, Oct 2013 -2.3, May 2010 -2.1, Oct 2018 to Jan 2019 -1.9) | -30.7 |
| **Sum in 15 years** | **+6.3** |

| Against 90/10 | Points a year | Rule: growth, loss |
|---|---|---|
| all | +0.4 (t 0.35) | 10.7%, -44% |
| without the best episode (2008) | -0.5 (t -0.5) | 9.7%, -52% |
| without the best two (2008, 2020) | **-1.1** (t -1.5) | 9.0%, -52% |
| without the best three | -1.4 (t -2.4) | 8.7%, -52% |

In effect about four independent events. In the seven calm years (2012-14, 2016, 2017, 2019, 2021) the whipsaw cost 1.2 points a year.
From October 2011 to February 2020 the cover lost **19%** against the same stocks with T-bills (12% with the fund's prices): eight years of paying.

### 4. How fast it is

| Fall | SPY, high to low | Index had lost when the cover was bought | Bought on | Cover added to the low | Book / 90/10 |
|---|---|---|---|---|---|
| **Autumn 2008** | -42% (11 Aug to 20 Nov) | 5% | 10 Sep, steadily from 12 Sep | +14.6 points | -28% / -38% |
| **August 2015** | -12% (20 Jul to 25 Aug) | 7% | Fri 21 Aug | +2.6, nearly all on Mon 24 Aug | -8% / -11% |
| **February 2018** | -10% (26 Jan to 8 Feb) | 8% | Mon 5 Feb, after the jump | **-1.9**, by April -5.3 | -11% / -9% |
| **March 2020** | -34% (19 Feb to 23 Mar) | 8% | Tue 25 Feb | +11.0 | -22% / -31% |
| Aug 2007 | -9% | 2% | 25 Jul | +4.0 | -4% / -8% |
| Aug 2011 | -18% | 4% | 28 Jul | +7.2 | -10% / -17% |
| Jan to Mar 2008 | -15% | 7% | 7 Jan | -1.1 | -15% / -14% |
| May to Jul 2010 | -16% | 2% | 28 Apr | -2.2 | -16% / -14% |
| Sep to Dec 2018 | -19% | 7% | 11 Oct | -0.2 | -18% / -18% |

- It arrives after the first 2% to 8%. That is early in a crash that goes on (2008, 2011, 2020) and useless in a one-day shock (2018).
- **It fails in slow falls**: the curve flips back and forth, and the volatility bought is already dear. From 7 January to 9 March 2009 SPY fell 27% and the cover, held on half the days, lost 0.4 points.
- The cover's worst day for the book was -2.6% (6 February 2018): the unwinding of a spike it had bought at the top.

### 5. The owner's measure (growth at least SPY's, largest loss at most two thirds of it)

| Book | Growth less SPY's | Loss as a share of SPY's | Full period | Share of 2,000 resampled histories: both (growth, loss) |
|---|---|---|---|---|
| Rule | -0.4 | 0.80 | **no**, both halves missed | 8% (37%, 18%) |
| 90% x gate, no cover | -0.5 | 0.49 | no (growth) | 35% (40%, 55%) |
| Gate at the 90% average | +0.3 | 0.54 | yes | 36% (50%, 46%) |
| Gate in full (91.5% on average) | +0.5 | 0.54 | **yes** | 37% (53%, 45%) |
| **Pair: 90% x gate plus the 10% cover** | -0.2 | **0.34** | **no**, growth missed narrowly | **42%** (43%, 81%) |

- **The pair**: 10.8% a year, Sharpe 0.80, loss **-19%** (Oct 2007 to 17 Sep 2008), worst month -8.3%. The two do cover each other's failures: the gate left March 2020 with -27% (at 90%), the pair with -18%; the gate handled 2008.
- What the cover adds to the gated book in growth is +0.3 points (-1.8 to +2.6, t 0.2), without the best two episodes the pair makes 9.3% with a loss of -27%: **the smaller loss rests on 2020 alone**.
- Since 2011 the pair trailed SPY by 3.6 points a year (2011-16) and 5.4 (2017-21); its even growth comes from 2008.
- 184 of the 485 cover days fell while the gate held half its stocks or less: there the cover is a bet on volatility and not a cover. Scaled with the gate it adds -0.1 instead of +0.3; loss -19% as well.
- My answer to the brief's question: the pair does **not** meet the measure where neither does alone. The gate alone meets it on this one history, the pair misses by 0.2 points; both are coin tosses in the resamples.

### 6. Could the owner hold it?

- **Instrument, to be checked by him; nothing here is verified.** US funds such as VIXY are often closed to EU retail clients. `executable_eu.md` found in Europe only notes with daily 2.25 times leverage on short-term VIX futures. From
  memory these are debt of the issuer and are reset daily; 10% of cover would be about 4.4% of the book in them. No 2.25x note was tested here. Futures: one VX contract is 1,000 dollars times the VIX, so 10% fits a book of about 200,000 dollars at a VIX of 20; the Mini
  contract (a tenth, since August 2020) one of about 20,000. Alpaca was not checked for either.
- **Decay.** Held always, the cover costs 3.6 points of the book's return a year. In 11 of 15 full years the futures position lost, by 26% to 78% in ten of them. Forgetting to sell is the main danger; the rule needs a look every day.
- **Size of the damage it did itself:** worst episode -5.2% of the book (February to April 2018; with the fund's prices the worst is -2.4%, July 2015), longest bleed -19%.
- Work: about 8 spells a year, half of them of one or two days.

### 7. Verdict: not a candidate

It is insurance at about its fair price: a visible, fast cut in the largest crashes, paid for by eight lean years. The return claim fails on the first honest price series, the loss claim rests on two crises.

- **The locked years could not settle it.** Reasoned from the years before 2022 only: 2.5 episodes a year, so about a dozen in five years; but episodes worth more than two points came four times in 15 years, so **one is to be
  expected, and none at all in about one case of four**. At the measured strength five years give an expected t of 0.2; only an effect of 4 points a year would show. The result would say whether a crash happened, not whether the rule works.
- So no frozen form is written, and the locked years should not be spent on it. This also holds for the pair: its one new claim (a smaller loss in fast crashes than the gate alone) needs a fast crash that the gate misses, and in 15 years only 2020 was a large one.
- **What stays useful:** (a) if the owner wants a brake for fast crashes beside the trend gate, this one works at a cost of about 1 point in calm years, and he should judge it as an insurance premium; (b) the modelled fund of `SECOND_LOOKS.md` should not be used
  again; (c) prices of 16:15 and 16:00 differ most on exactly the days that matter.
- **Limits:** fills at the settlement price need a special order; the bootstrap keeps months but not crises whole; two earlier passes, nine neighbours and three books stand behind this idea; not rebuilt by a second person.
