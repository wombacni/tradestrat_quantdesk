# tech_momentum: points the frozen text leaves open

Written by the developer in stage 1, 22 December 2026, before any performance number of this
candidate existed (only counts without returns were seen). Nothing here changes a rule. In each
case the code does what the proposal says; the lead or the main session decides before stage 2.
If a ruling differs, the code changes and the probe and counts are run again.

## Rule and extras

1. **X7, what stays besides the crossover.** The text says "buy when day EMA 20 is above EMA 50,
   sell when below; ranks by R; no M, W, E". *Proposal:* by the general sentence "everything else
   stays": a purchase still needs the top third, and a holding is still sold below the median of R.
   With the rank fixed to R there are two cells (n = 20 and 40), not four. *Other reading:* the
   crossover alone, without the two momentum filters (one switch in the yaml,
   `x7_keeps_momentum_filters: false`).
2. **The row adds up to more than 1 and the purchases cannot take all of it.** The text only says
   that purchases are scaled down. Upward band resets can push the sum above 1 as well ("no
   leverage"). *Proposal:* purchases first, then the upward resets are cut in proportion. In the
   development counts this happens in 15 to 37 of 731 weeks per cell (2 to 5%).
   *Note of 22 December 2026, after the first development run:* that run had rows written for
   rounding noise when such a reset was cut to nothing (fixed: a change of at most 1e-9 of NAV is
   no order). Counted again with the fix, the case happens in 12 to 36 of 731 weeks per cell
   (2 to 5%), and a purchase is scaled down in 30 to 43% of weeks (31 to 44% before).
3. **Untouched positions in a row.** The bench needs the whole book in a row. *Proposal:* as C4.3,
   a name without an order is written at its drifted weight at F-1; the bench trades and charges
   the one day of difference. The average book of several cells is built as in C17.3.
4. **Delisting and holes in the signal's own drift.** *Proposal:* the signal uses prices only. A
   name without a close at F-1 is sold and counted as cash at its last price; the -30% (abroad 0%
   or -100%) is applied by the bench. *Other reading:* apply it in the band's drift too (it only
   changes the weights seen on one fill day).
5. **X11, fill on a later weekday.** *Proposal:* signals through the planned session before the
   fill day; weeks and months stay Monday to Friday and calendar months, so the running week never
   counts. A week with fewer sessions uses its last one.
6. **X13, lag 0.** *Proposal:* the same rows dated F-1, filled at the close of F-1 (engine lag 0),
   the signal's drift following that. *Other reading:* data through F, filled at F.
7. **X12, which stock rules apply to funds.** *Proposal:* 273 closes and a close at F-1; no 5 USD
   and no 20M USD filter (the list is the universe, and several funds traded less than that in
   2007). The 252-session volatility runs through F-1 (README, `sd_n`). Results count from the
   first fill day of 2007.
8. **Delisting return 0% "beside it".** *Proposal:* shown for the grid, B2 and B3, not for the
   extras.

## Data

9. **"Bad price ranges out."** *Proposal:* the sessions of an "exclude" range of the store audit
   that no single-day correction repairs are removed from the stock's own rows (as `pairs_vecm`
   did). `mom_div` relied on membership alone. A removed range in the middle of a series looks
   like a gap to the bench; in the development period no held name meets one (checked, weights
   only).
10. **C11 needs split entries that came after 2018.** `stockpanel.later_split_product` reads close
    and close_raw of the whole store file and returns only the split product. The developer brief
    says no price after 2018 is loaded. *Proposal:* accept, it is the ruled method and the same
    function `mom_div` used; nothing but the product leaves it.
11. **60-session median of dollar volume.** *Proposal:* the stock's own last 60 rows, all with a
    value. (On the development panel no row with a close lacks high, low or volume.)

## Foreign set (for the reader; tested on made-up data only)

12. **Which day the fifths are reset.** Each country has its own first fill day of a quarter.
    *Proposal:* the earliest of the five; the reset costs nothing (as C17.4).
13. **Which holes are failures (M1).** A hole cannot be judged from the file without looking.
    *Proposal:* fix the list now: Japan Airlines (`9201.T`, hole beginning 2010) only; every other
    hole returns 0. All holes are listed in the result.
14. **A series that stops for good** more than 20 sessions before the end of the data. *Proposal:*
    treated as a hole (return 0).
15. **"Zero volume".** *Proposal:* a missing volume counts as zero (the loader stores zero as
    missing). A year whose volume is excluded therefore makes the name ineligible.
16. **Cost of B4 abroad.** B4 is 2 bp on SPY; the text gives no figure for the country basket.
    *Proposal:* 10 bp a side, the cost of the set. The basket is B2's own path, started in 2008 so
    that ten monthly closes exist in January 2009.
17. **Taxes (side figure).** *Proposal:* charged on every increase of a weight on a fill day; UK
    on all London names; France on CAC names except those seated elsewhere (list in the yaml, a
    judgement, as the data sheet says).

## Reading of the data (mechanics)

18. **One locked read.** The guard allows one read per dataset, so the fund tables of X12 come in
    the same fetch as the stocks. X12's registry rows name the stock dataset; their note says ETF
    version. *Proposal:* accept.
