# Area `closed_end_funds`: US-listed closed-end funds, price against net asset value

State: 27 Dec 2026, first agent. 12 ideas, 9 screened, 3 need data. **Everything is screened, in-sample, 2003 to
2021-12-31, on funds that are still alive. Nothing here is evidence yet.** Code and 43 looks:
`scripts/research/search/closed_end_funds/` (`lib.py`, `screens.py` with the variants fixed in its docstring,
`checks.py`, `trials.csv`).

## Read this first: what was learned

1. **The data cannot prove anything.** `ext/cef_daily` holds 313 funds alive on 2026-12-22. 542 funds are gone; none
   has both price and NAV. The desk's data sheet (`lines/cef_discounts/data/cef_daily.md`) says "do not use for
   backtests or any cross-sectional result". These screens were run on the search order and do not lift that sentence.
   The line stays parked on its two gates (broker preview, then Bloomberg for dead funds), `lines/cef_discounts/PROPOSAL.md`.
2. **Compare with the equal weight of the same funds, not with index funds.** The equal weight made 9.1% a year at
   14.5% volatility (Sharpe 0.60, largest loss -51%); the index funds of the same classes 6.2% at Sharpe 0.68. The extra
   return against the index is leverage, market exposure and survivorship, not skill.
3. **The discount level is the plainest and steadiest sort** (`cf01 c`). Anything weekly dies on spreads.
4. **Short-term discount reversal is large before costs and unreachable** (turnover 44 a year).
5. **Three things to avoid**, all same-direction across sub-periods: premium above 10%, high premium against own
   history, funds in their first year after listing.
6. Municipal January was tested before (`muni_cef_january`, falsified); it was not screened again.

## The data

| | |
|---|---|
| Set | `ext/cef_daily` (Yahoo, fetched 22 Dec 2026); universe `ext/cef_universe/living.csv`. No loader in `quantdesk/`; `lib.py` cuts every file at 2021-12-31 on reading |
| Funds | 313 living (95 taxable income, 73 municipal, the rest equity, sector, non-US, high yield, preferred, convertible, loans); first dates from before 2000. Eligible here (price 3 USD or more, median 60-day volume 250k USD or more, a year of history): 45 at end 2002, 117 at 2005, 165 at 2007, 252 at 2021 |
| Price | daily close, volume, distributions (no type: income and return of capital not told apart) |
| NAV | daily series under the X...X symbols; older years partly weekly; split restatement partly missing (13 repairs); vendor restatements cannot be seen; no second daily source |
| NAV delay | published the same evening as a rule (from memory, not checked fund by fund). Lag 1 here: price and NAV of day t, traded at the close of t+1; lag 2 beside it |
| Dead funds | **missing** (liquidated, merged, converted). Direction of the bias on a discount sort: unknown. It flatters new and distribution-cutting funds, so those two "avoid" findings are probably understated |
| `ext/muni_cef` | 71 municipal funds and MUB, prices and distributions only, **no NAV**, survivors. Used by `muni_cef_january`; not used here |

Costs: half-spread a side 15 bp from 1m USD median daily volume, 30 bp below (an assumption, not measured on these
funds); double cost beside. "vs EW" = against the equal weight of all eligible funds, monthly, same costs. "vs index" =
against the index funds of the book's own class mix (MUB, AGG, HYG, BKLN, PFF, CWB, EFA, SPY).

## Table (ranked by prior and by how well the data carries them)

| Id | Idea | Status | Headline, 2003-2021, net |
|---|---|---|---|
| cf01 | Widest discount within class | **candidate, cannot be confirmed on this data** | level, monthly: 12.0%, Sharpe 0.77; vs EW +2.7 points (t 4.4), double cost +1.4 |
| cf11 | NAV momentum within class | interesting, faded | 126 days, monthly: 13.0%, 0.86; vs EW +3.5 (t 3.1); 2016-21 +0.0 |
| cf05 | Premium funds as an avoid list | interesting (avoid rule) | premium above 10%: 0.6% a year, vs EW -7.4 (t -3.3) |
| cf12 | New funds as an avoid list | interesting (avoid rule) | first 126 sessions: -2.9% a year, vs EW -11.8 (t -3.7) |
| cf04 | December tax selling, non-municipal | interesting, not proven | all funds, January window +1.7% (t 2.1), vs index +1.45 (t 2.1) |
| cf02 | Short reversal of the discount | dropped | 5 days, weekly: vs EW -7.4 net |
| cf03 | Cheapest among a sponsor's sibling funds | dropped | monthly vs EW +1.9 (t 1.8), weekly negative |
| cf06 | Distribution cuts and raises | dropped | after a raise vs EW +1.2 (t 0.7); after a cut -4.7 (t -3.5) |
| cf10 | Buy the whole group when discounts are wide | dropped | all three lose against holding the group (-2.0 to -3.2) |
| cf07 | Term funds converging to NAV | needs data | - |
| cf08 | Rights offerings | needs data | - |
| cf09 | Activists and tender offers | needs data | - |

## Entries

### cf01: widest discount within class            status: candidate (not confirmable on this data)
- Group:        value / reversal
- Thesis:       a fund far below its net asset value returns more than its class, through the discount closing and a
                higher payout per dollar paid.
- Edge:         private holders sell without regard to NAV; funds too small for large money; shorting and arbitrage
                costly. The seller of the wide discount pays. It stops if activists and funds of funds buy it away.
- Evidence:     Lee, Shleifer, Thaler 1991; Pontiff 1996 (from memory); Thompson 1978 (from memory); Flynn 2005 (read
                by the desk), Patro et al. 1984-2011 (partly confirmed), `lines/cef_discounts/EVIDENCE.md`. All gross,
                mostly hedged or long-short, none with dead funds after 2011.
- Instruments:  about 29 US-listed funds (lowest fifth by discount in each class), equal weight, monthly.
- Data:         `cef_daily` to 2021; dead funds missing.
- Screen:       variants a) z-score 252 d weekly, b) same monthly, c) raw level monthly. Net, lag 1.

| | a weekly z | b monthly z | **c monthly level** |
|---|---|---|---|
| Return a year / Sharpe / largest loss | 12.3% / 0.76 / -46% | 11.5% / 0.72 / -52% | **12.0% / 0.77 / -49%** |
| Turnover (one way, a year) | 17.2 | 6.1 | **3.2** |
| vs EW (t) | +3.0 (4.1) | +2.3 (3.4) | **+2.7 (4.4)** |
| vs EW at double cost | -4.4 | -0.2 | **+1.4** |
| vs EW at lag 2 | +0.4 | +1.5 | **+2.0 (3.3)** |
| Alpha on SPY, IEF, HYG, EW (t) | +3.2 (3.6) | +2.2 (2.9) | **+2.9 (4.1)** |
| vs EW 2003-09 / 2010-15 / 2016-21 | +5.7 / +1.4 / +1.6 | +2.2 / +2.8 / +1.8 | **+2.8 / +2.6 / +2.5** |

  Second look at c: at lag 5 +1.4 (t 2.3), so half is short-lived (possibly stale or bouncing closes); without
  2008-09 +2.4; municipal only +2.3, without municipal +2.7; funds from 1m USD volume +3.5 (15 names); ahead of the
  EW in 16 of 19 years, best year (2010) 15% of the total. b falls to +0.3 at lag 5.
  Against the index funds: +6.2 (t 2.7), but at twice the volatility (14.7% against 7.2%); Sharpe 0.77 against 0.71,
  largest loss -49% against -24%. Beta to SPY 0.61. 2008: -30% (EW -35%, index -12%).
- Reading:      a known closed-end fund premium on top of leveraged asset exposure. It picks among funds; it does not
                protect. The figures are upper-bound-like and of unknown bias.
- Verdict:      keep as the one candidate of this area: steady, cheap to trade, published; no weight until dead funds
                are in.
- Next step:    the two gates of `PROPOSAL.md`. Then pre-register one question: does the monthly lowest fifth by raw
                discount beat the equal weight of all funds, dead ones included, net, 2005-2021?

**The owner's week (only if it is ever run).** Once a month: on the last session, after the close, closes and NAVs are
read and the list is made; the next day before 15:50 New York (about 21:50 in Germany) the orders go in, market-on-close
or a limit (closing auctions in these funds are thin). About 29 positions; a median of 17 names change side a month
(8 to 9 sells and as many buys). Whole shares at mostly 5 to 25 USD work from about 20,000 to 30,000 USD (700 to
1,000 USD a position); with less, rounding grows.

**Can he trade it?** US-listed closed-end funds are NYSE or Nasdaq shares, so a paper account at Alpaca should accept
them: **not verified**, no order or asset list was queried. For real money from Germany they very likely need an EU key
information document that US sponsors do not publish (same rule as for US ETFs, `areas/executable_eu.md`; EIOPA lists
closed-end funds). No broker page names them. He has to check with an order preview at his own broker (PDI, NEA, ADX,
UTF, ETY). A paper account does not show this block.

### cf11: NAV momentum within class            status: interesting, faded
- Group / thesis: momentum. The price follows the NAV trend of a manager or asset too slowly.
- Evidence:     from memory only (persistence of closed-end fund NAV returns). Edge unclear.
- Screen:       a) 126 d monthly: 13.0%, Sharpe 0.86, -43%, vs EW +3.5 (t 3.1), lag 5 +3.4, double cost +2.0; b) 252 less
                21 d: +3.1 (t 2.6); c) 21 d weekly: -1.8. Sub-periods of a: +6.9 / +3.0 / +0.0. Municipal only -0.9.
- Reading:      most likely asset and sector momentum inside broad classes; nothing since 2016.
- Verdict:      not a candidate: no edge in the last third.

### cf05: premium funds as an avoid list            status: interesting (avoid rule)
- Evidence:     Lee, Shleifer, Thaler 1991; premiums decay (from memory). Payer: the buyer of the headline payout.
- Screen:       a) everything but premiums: +1.0 over EW (t 3.8; 125 names, 2x cost +0.7; +0.6 / +1.6 / +0.8);
                b) premium above 10% only: vs EW -7.4 (t -3.3); c) z-score above +1.5: -15.7 (t -7.6), lag 2 -13.6.
                Shorting them was not looked at (borrow).
- Verdict:      any closed-end book leaves them out. No money by itself.

### cf12: new funds            status: interesting (avoid rule)
- Evidence:     Weiss 1989; Peavy 1990 (from memory): funds are sold at a premium and fall to a discount.
- Screen:       sessions 1-126: vs EW -11.8 (t -3.7); 22-252: -6.3 (t -2.2); 253-756: -2.3 (t -1.6). Few names (4 to 14),
                listing date = first price in the data. Survivors only understates the loss.
- Verdict:      do not buy a closed-end fund at or soon after its listing.

### cf04: December tax selling outside municipals            status: interesting, not proven
- Evidence:     Starks, Yong, Zheng 2006 (municipal); the desk's `muni_cef_january` (falsified out of sample: hedged
                3.13% then 0.61%).
- Screen:       new material: non-municipal funds. One window a year, Januaries 2004-2021.
                a) losers' half, bought last session: +2.2% (t 2.2), vs index +1.84 (t 2.2), vs EW -0.2;
                b) all: +1.7%, +1.45 (t 2.1), vs EW -0.7; c) losers' third, fifth-last session: +3.4% (t 2.4),
                +2.64 (t 2.5), vs EW +0.1. Vs index 2013-21 only +0.8 to +1.6. Positive against the index 11 to 12 of 18.
- Reading:      the group as a whole rises in January; choosing losers adds nothing over holding all.
- Verdict:      not proven; the municipal version of the same pattern faded after 2019.

### cf02: short reversal of the discount            status: dropped
5 d weekly -7.4 against EW, 21 d monthly +0.5 (t 0.7), 5 d scaled weekly -8.2. The double-cost runs imply a gross edge
of roughly 12 points a year for the weekly form, 8 with one more day's delay: real or bounce, spreads take all of it.

### cf03: sibling pairs within a sponsor            status: dropped
Weekly z 252 +1.2 (t 0.9), monthly level +1.9 (t 1.8, 13 names), weekly z 63 -1.8. Nothing that cf01 does not do better.

### cf06: distribution cuts and raises            status: dropped
Regular change of 8% to 60%, entry after the ex-date (the announcement is earlier and not in the data), 63 sessions:
after a cut -4.7 (t -3.5), after a raise +1.2 (t 0.7), after a cut with a wide discount -6.5 (t -2.6). The "buy the
overreaction" idea is wrong; a recent cut is at most a reason not to buy.

### cf10: buy the group when discounts are wide            status: dropped
Three timing rules: 6.0% to 7.1% a year against 9.1% for holding the funds (-2.0 to -3.2), largest loss still -44 to
-50%. Against the index funds +0.3 to +1.4 (t 0.2 to 0.8).

### cf07, cf08, cf09: term funds, rights offerings, activists and tender offers            status: needs data
Term dates, offering terms and 13D or tender announcements are not in the store (only 9 living names contain "Term" or
a year, and matured term funds are exactly the missing ones). Source would be the funds' SEC filings; the desk's
`DECISION.md` section 8 limits how those are fetched. Literature (from memory): Bradley et al. 2010 on activism,
Khorana, Wahal, Zenner 2002 on rights offerings.
