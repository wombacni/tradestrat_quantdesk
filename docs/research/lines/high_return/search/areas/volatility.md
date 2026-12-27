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
| VO03 | SPY 90% plus 10% VIXY while VIX > VIX3M | **interesting, not proven** | 2011-2021 14.0%, DD -21%, SR 1.00 against 12.2%, -28%, 0.88 for less stock at the same volatility (t 1.5) |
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
