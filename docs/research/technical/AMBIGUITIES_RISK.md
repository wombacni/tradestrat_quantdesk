# risk_layer: points the frozen text leaves open

Written by the developer on 22 Dec 2026 before any figure of a layered book existed (stage 1
computes none). Each point has a proposal; the code does what the proposal says until the main
session rules otherwise. No rule is changed.

## Stop and block (step 2)

1. **"Blocked for 21 sessions after the sale."** The sale fills at the close of session f. Proposal:
   orders that would fill on sessions f+1 to f+21 get weight 0 for the name; the first fill it can
   be bought again is f+22.
2. **"Only if the strategy has an order row that wants it."** Proposal: any row after the block with
   a positive weight for the name, also a row written because of another name (reversal book,
   tech_momentum).
3. **A stop on a name the strategy's row of the same day sells anyway.** Proposal: it counts as a
   stop and blocks (the close is below the level while the name is held).
4. **A stop order that cannot fill (no price).** Proposal: written again at every later close with a
   price until it fills; the 21 sessions count from the real fill.
5. **Time of the check.** Proposal: at every close, on the holdings after that day's fill. The entry
   close is the first high, so the entry day itself cannot trigger.
6. **A resize is no new entry.** H and s are frozen only when the weight goes from zero to positive.
7. **s_i missing** at a row date (gap: the last value up to that date is taken; fewer than 61
   returns: none). Proposal: such a name keeps b_i, is not sized (G is the sum of the others) and
   has no stop while this entry lasts. All cases are logged.
8. **A held name whose prices end.** The layer may not know that it is delisted. Proposal: carried
   at the last price (the engine books the delisting return); written off the layer's own book only
   when the strategy wants it out and there has been no price for more than 5 sessions.
9. **R7 "a fixed 15%".** Proposal: level = H x 0.85.
10. **R8.** Proposal: level = H x (1 - 3 x atr_pct(22) at e-1), frozen at entry as s is (only the
    distance differs from R2). The alternative updates the range every day.
11. **R9 "after 63 sessions".** Proposal: one check, at the close of the 63rd session after the
    entry fill: sold if close <= entry close. The alternative checks every session from then on.

## Sizing (step 1) and rows

12. **Every order row is sized again** from the whole row, so on a row written for one name the
    other names are traded to their new weights as well (reversal book, tech_momentum, whose rows
    carry held names at drifted weights). Proposal: as the text says, on the order rows.
13. **Stopped or blocked names stay in the normalisation** of step 1 (the others are not raised).
14. **Several cells** (tech_momentum 8, xa_trend 12, B3 2). Proposal: the layer acts on each cell
    and the book is the average of the sub-accounts, bare and layered alike.

## Exposure (step 3, R10, R11)

15. **Which "drifted weights" a change of m scales.** Proposal: the layer also keeps its book at
    full exposure (same stops, m = 1), drifted as in C4.2; on a change the row is m_new times that
    book. This keeps the proportions and cannot lever. Scaling the actual weights by m_new/m_old
    would lever after a rise in a half-invested book.
16. **"Gross never above the strategy's".** Proposal: a row written for a change of m is scaled down
    to the drifted gross of the bare book if it is above it (logged; can only happen where the
    bare book holds T-bills). Stop days only repeat what is held.
17. **Month end.** A session is the last of its month if the next session lies in another month
    (after the last row: the planned NYSE calendar). The row is dated there and fills at the next
    month's first session.
18. **R10.** Long-run = standard deviation of all daily returns of the bare book since it first
    held something (at least 252), short = the last 126; checked at month ends; bare returns without costs
    and T-bill interest (as C4.2). Before 252 returns m = 1.
19. **R11.** Sigma = standard deviation of all bare returns to date x sqrt(252), at least 252;
    checked at month ends. Half exposure when the fall from the peak is at least sigma. "Half of the
    loss": full again when the value is back at low + 0.5 x (peak - low), low = lowest since the
    peak. Armed again only by a new low of this fall or after a new peak.

## Books and data

20. **Version (ii) for ETF books:** prices from ext/etf_daily (adjusted), the programme's
    convention; stocks from data/store with clean members and the C5.1 corrections. Market for step
    3: SPY total return of ext/etf_daily (from 1993). xa_trend: (i) and (ii) are the same data.
21. **Reversal book rows:** only on days on which the target book changes, full book, filled next
    close, T-bill on idle cash. The record reset to the slot weights every day for free and earned
    no interest.
22. **Start.** The rows run from the record's first decision (before the table's start where the
    record starts earlier); both arms are counted from the table's start.

## Measures (stage 2)

23. **Excess returns everywhere:** return = compound annual excess return, largest loss = largest
    fall of the compounded excess path.
24. **Twins.** Twin excess = k x bare excess; k = volatility ratio (c) or exposure ratio (second
    twin), taken over the period measured and recomputed in every bootstrap draw. k > 1 pays the
    financing spread on (k - 1).
25. **"Largest loss at equal volatility"** for R5 against R2 and R4: each variant is scaled to the
    volatility of the bare book by a constant share.
26. **Share of stops that recovered:** close 21 sessions after the sale above the sale's fill close;
    stops with fewer than 21 sessions left in the period are not counted.
27. **Interval of the shortfall gain "over both periods together":** one bootstrap on the whole run
    (development and locked days joined).
28. **Abroad:** step 1 on for both books; each country's book is layered by itself, then the five
    fifths are pooled with a free reset at the first session of each quarter; R extras are not run.
29. **Heat** (reported): sum over positions of weight x (1 - stop level / last close), mean over the
    cells of a book.
30. **Whole shares (criterion 4):** the average book of all cells (a cell without an order on a day
    enters with its held weights, C17.3), one account of 100,000 / 6 USD; the change must stay
    below 0.05 in development and in the locked period.

## Readings of ruling M3 (written before any figure of a layered book existed)

Points 10 (R8) and 26 are as M3 changed them.

31. **"Names that had no order of their own"** (point 12). Counted on a strategy row: a name the
    layered book holds before and after it, whose row weight equals the bare book's drifted weight
    (within 1e-9). Amount: |target - held x m_new / m_old| at the row, so the step-3 change of the
    day is left out. The reversal book writes slot weights, not drifted ones, so for it a second
    figure is shown beside: the same weight as in its row before.
32. **The tech_momentum match** compares net return and turnover of each of the eight cells and of
    the grid average with `nl_results/tech_momentum/dev/daily/`, to 1e-9, days included.

