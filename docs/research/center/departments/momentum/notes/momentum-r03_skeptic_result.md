# momentum-r03: the skeptic on the result of `best_stock_d1`

29 December 2026. Record form, 5 bp, unless said. "Computed" = my own book arithmetic on the panel; it repeats every daily return of C (5,787 days) and C cut (5,179 days) to 3e-16. The loader and the cut's member mask are the desk's, so they are not checked independently here. "Read" = file named. Statistics only, nothing after 2021. I did not read the checker's note.

## The skeptic: points, worst first

**1. The old source was a list of survivors. This reaches far beyond this rule.** *Computed*, 163 month ends, December 2000 to June 2014, all members with a full half year.

| | Members the old source could rank | Members it could not |
|---|---|---|
| Share of member months | 63% | 37% |
| Still listed at the end of 2021 | **98.5%** | **13%** |
| Next half year, mean, all | 6.3% | 4.8% (gap 1.5 points, t 3.0) |
| the 3% with the best past half year | 8.5% | 2.2% (gap by month 4.6, t 2.7) |
| middle, 20th to 90th place in 100 | | gap 0.6, t 1.5 |
| the fifth with the worst past half year | 9.3% | 2.5% (gap 3.9, t 3.7) |

The bias sits at both ends of the ranking, where rules on winners and on losers buy, and hardly in the middle. Of the 233 picks that C replaced, 232 were lines still listed at the end of 2021.
*What it changes:* the best three of the old names led the average old name by 2.9 points a half year (t 1.1); the best three of all members trail the average member by 0.7 (t -0.3). On full data no gain from the choice is left to 2014.

*Other records on S&P 500 members with years before 2016* (*read:* `knowledge_base.yaml`, front matter of the plans; nothing computed):
- Closest: `mo_narrow_or_wide` (same loader, so also "a lead in nearly every span" for stocks in round r01).
- On winners or highs: `slope_rank` (from 2002), `ath_trend`, `trend_factor`, `mom_div`, `tech_momentum` (from 2005), `learned_weights` and `_v2` (2006), `turnover_continuation`, `short_term_mix` (2011), `path_shape` (2015).
- On losers: `reversal_lowturn` (2011), `loser_eom` (2005, a short book: the bias may have hurt it).
- Others: `same_month_stocks`, `pairs_vecm` (2005).
- First year not looked up: `mom_rot_sp500` and its overlays, `swing_sp500`, `pullback_stocks_st`, `resid_reversal_sp500`, `sector_rel_*`, `pairs_coint`, `pairs_distance`, `x_rs_onset_map`, `x_rs_filter_map`.
- `multi_premium` (**Passed**) holds `mom_div`, at most 20% of the book, from 2009.

Several of these add `us_stocks_delisted` from 2011, so their gap is smaller. How much each one is off is not known.
`reruns_wave1` says "falsified" for four momentum records, but only for windows from 2016 on, where the gap was nearly closed. It may not be quoted for earlier years.
*Settle:* one sentence on each page; which are rerun is the head's choice under the standing rule.

**2. Ten points is the history, not the size of the bias.** *Computed.*
- The plan gave "flattered" 15 chances in 100 at a true -4. A result that clears so high a bar is on average too large.
- An estimate with far more names: gap 4.6 a half year in the top 3%, times the 46% of slots that differ: about 4 points a year. Rough, but at the upper end of the expected 1 to 4. The other 6 or so are these three names in these years.
- All six starting months fall, but by 2.1 (May and November) to 21.7 points (February and August).

*Settle:* write "3.06% is what the rule earned; the 10 points are no measure of what missing companies cost in general".

**3. P4 is missed by the letter; the text may not say "worse than SPY".** *Computed.* Sharpe ratio 0.392 against 0.464: difference -0.07, interval **-0.35 to 0.19** (six-month blocks -0.32 to 0.16); C is level or ahead in 30 of 100 draws. Return +0.13 points a year, interval -7.8 to 8.8. The sign is steady: missed at 5 bp, 10 bp and the cost of the time, in the depot form (0.397), and with any single year left out (-0.03 to -0.11).
- *May say:* "did not beat SPY from June 2001 to 2021: the same money at a larger risk". *May not say:* "is worse", "is refuted".
- **For the rule, and missing on the page:** over all years read (1999 to 2021) C is ahead in both: 11.4 against 8.0% and 0.443 against 0.407 (interval -0.24 to 0.32). The miss hangs on the record's start in June 2001, the lead hangs on 1999. Print both sentences together.

**4. P5 is met through one year and two shares.** *Computed.* 1999: +167%, SPY +21%. January 2000 to May 2001: -16.1% a year against -9.5%, Sharpe ratio -0.17 against -0.52. Qualcomm (49 of 111 points) and the line TWX (28) make 70% of 1999. Whole span 0.747 against -0.036, interval of the difference -0.18 to 1.88. The condition survives: with those two names idle it is still 0.38. Say "met, on 29 months"; it is no support for the rule.

**5. P2 got easier because the result got worse.** *Read* (`rerun_d1.py`, `conditions`). The later 0.84 must reach half the development figure, and that fell from 0.56 to 0.39. Nothing here touches the 0.84 itself: the plan says the old source prices 99% of the members then (not checked, locked). But the setting was picked among 100 cells with the later years in view. With the early lead gone, **2022 to 2026 alone carry the rule, and they are years it was chosen on.**

**6. 2015 to 2021 is a late cut and no comfort.** *Computed.* 20.96 against 14.85% a year, but Sharpe ratio **0.799 against 0.826**; difference -0.03, interval -0.62 to 0.42; lead in return -7.1 to 20.7 points. With NVIDIA idle 12.5% and 0.56. In the printed table the Sharpe ratio trails SPY from **every** first year 2000 to 2017; only 1999 leads. The return leads from 11 of 19. Quoting these years by their return alone would be the late cut the head warned of. That C and B agree there (97% of picks from 2016; in 2015 only 22 of 36) shows that the old prices were good by then, not that the rule is.

**7. What the page still lacks.**
- How long the largest loss lasted: high of July 2007, low of 6 March 2009 (-74.8%), old high regained in **December 2016**. Single starting months lost up to 86%.
- The vanished names have no second price source in this test. C cut against B confirms the vendor on survivors only.

## Questions 1 to 4 in figures (computed)

**Where d comes from.** 12 of 14 years negative; without any one year d stays between -8.7 and -12.2. Largest: 2008 (-22 log points), 2010 (-21), 2001 (-20); against it 2011 (+15).
230 names, 121 cost and 103 help: arithmetic gap -9.5 = -26.9 and +17.3. Five names make more than half (-5.9): ATI, Massey, Conseco, Big Lots, Corning. ATI and Corning are mostly gains of survivors that C bought less often, not losses of C.
With the costliest name idle in both books d is -8.3, two -6.6, five -3.0, seven -1.2, ten +0.7. (Taking out the worst always helps; it shows few names, not an error.)

**Why the missing did badly.** 507 picks, 236 only in C.

| Half year held | Picks | Mean | SPY, same days |
|---|---|---|---|
| in both | 271 | +8.7% | 4.4% |
| only C | 236 (88 names) | **-0.5%** | 2.6% |
| replaced | 233 | +9.0% | 2.7% |
| only C, bankrupt by 2021 | 28 | -25% | |
| only C, taken over while held | 36 | -0.5%, none above +30% | |
| only C, taken over later | 125 | +3.3% | |

Most were bought out in the end, but that did not help this rule: those taken over while held brought nothing on average, probably because the rule buys after the jump (*suspected*), and the others were bought out only after the half year. Bankruptcies are not the whole story: without them the new picks still make only 2.8%.

**Interval of d by unit of drawing:** months -18.1 to -2.4; calendar years -15.7 to -4.0; blocks of 3, 6, 12 and 24 months all end at -2.6 or lower; **names -19.0 to -0.2** (arithmetic gap; the weakest). Zero or above in 0.5 of 100 draws by month, 2.2 by name. It is one history, but not one episode.

**The word "flattered"** is right by section 5 of the plan (d -9.93, interval -18.13 to -2.32). The word judges the figure; the cause is carried by C less C cut and by point 1.

## Attacks that failed

- **The losses are real within the vendor's files.** For every pick of C and C cut to 2021 I rebuilt the holding return from the split-adjusted close and the file's dividends and spin-offs: largest gap 0.3 points. The largest one-day fall is 48% (Jones Apparel, half year from October 2008, -74% in all), so no fall looks like a missed split.
- **Membership.** The desk's own list confirms 205 of the 236 new picks; it does not know the symbol of 29; 2 are Cabot Oil under today's symbol. One pick of 507 was no member at the fill. 22 picks had joined within half a year and lost 19% on average; no sign of a wrong date.
- **Idle money after takeovers:** 3.7% of the book, interest forgone 0.06 points a year. Not the reason for the "no".
- **The price source:** C cut less B mended -0.01 points (-0.4 to 0.4), *read*.
- **Order of steps:** code 55fad10e, then its line in `released.csv`, 102 rows; plan hash as frozen, *read*.
- **P4 by one bad year, by cost, by form:** still missed.

## Looks

Listed in `looks.csv` in the session scratch, one line a look or family of looks. All are checks of the finished rule, none a proposal. One of mine was wrong and is mended: the six starting months of the two books were first paired by number instead of by calendar month, which made November seem to rise. In one table places 4 to 6 did better than 1 to 3; that is noise and must not be followed.

## Verdict

**stands with these limits:** the 3.06% and the miss of P4 hold; the 10 points are not the size of the bias, and "worse than SPY" is not shown.

Three sentences for the owner:
1. With the vanished companies included, 10,000 dollars in the best three stocks became 15,000 from June 2001 to 2014, not 52,000; the S&P 500 fund made 21,000.
2. To the end of 2021 they became 57,000 against 56,000 for the fund, with a fall of 75% on the way (fund 55%) that was made good only in December 2016.
3. So the rule loses the word Passed: it is not shown to be worse than the fund, but the lead that is left rests on the years since 2022, and it was chosen with those years in view.
