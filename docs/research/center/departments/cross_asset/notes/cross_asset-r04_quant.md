# cross_asset-r04: the quant's notes on the screen

30 December 2026. Code `scripts/research/center/cross_asset/pref_sisters.py`, trials `pref_sisters_trials.py`, settings `config/research/ca_pref_sisters.yaml`, output [`screen`](cross_asset-r04_screen.txt). Every input is cut at 31 Dec 2018 in the filter of the read; a later end stops the program. Recomputed since, see `cross_asset-r04_checker_result.md`.

## Trials on made-up lines, before real prices

| Trial | Shown |
|---|---|
| Gap of 4% that returns after ten sessions | one change, on the third session of the gap; lead 4.1667% before costs, by hand 25/24 - 1; cost 0.3394%, by hand the same. (b): one case, gain before and after costs as by hand |
| Gaps that wander, 36 markets of 60 issuers | lead before costs +0.03 points a year, error 0.05; after costs -0.98, which is the costs of the book over the yardstick's (1.00) |
| Prices and volumes changed from session t on, six dates | all trades filled up to the close of t unchanged, in (a) and (b) |
| Line ends at 24, 20, 14, 26.5 dollars | paid at the last price, 14 with 30% off; money waits to the next list |
| Missed dividend; changed dividend | out at the next close after it is seen; the yardstick sells its part and pays |
| Issuer left with one line | keeps it, moves like the yardstick, goes at the next list |
| Dividend on the fill day; the day after, hard fill | goes to the old holder once; put back on both sides, 1.1499% as by hand |
| Stakes inside a month | left alone: 20% and then 10% make 16.0% for two issuers, not 15.5% |

**A fault in my made-up market, not in the engine:** the first form of the wandering trial gave +0.23 and +0.31 (error 0.11, 0.06). There the price did not fall on the dividend, so the cheaper line had the higher yield for nothing. With the fall it is zero.
A fault in the engine found by the trials (money before the first list was lost) was mended before real data.

## Readings where the plan leaves two

1. *First list.* Drawn 30 Dec 2014, filled 31 Dec; buying-in counts to January 2015. No line "stays" on it, all need 100,000 dollars.
2. *Set at the month's first session:* filled at the last close of the month before, so in force from the first session.
3. *Largest gap, two sessions:* the line with the largest gap at t-1 must itself be over 2% on both sessions. In 10 sessions another line would have qualified and this one not.
4. *Lead:* mean of the 48 monthly differences times 12. As difference of the two yearly returns it is 1.54 instead of 1.50.
5. *Costs:* on every dollar moved, also the small orders that set stakes equal. No fills on 31 Dec 2018 (the hard fill would need 2019).
6. *Yardstick when a line leaves inside the month:* sold at the next close, into the sisters left in equal parts.
7. *No gap measurable for any line of an issuer* (35 of 3,076 issuer-months): the issuer is left out of both.
8. *63 days of prices:* counted in the cut file.
9. *All dividends on file:* no found or filled one up to 2018.
10. *(b) out at a third:* a third of the line's own gap at entry is left; one session is enough. Bought again at once if stretched on two sessions (not on the day of the sale): 211 of 722 came within five sessions, in the same issuer.
11. *(b) stake:* a twentieth of the book of the day before.
12. *(c) under that in the sisters:* every sister under 1.5 (the lead's sketch took their middle). No close above 25 plus the last dividend.
13. *PFF pays 0.17% a side* like a line over 300,000 dollars, the worse reading; its true spread is much smaller. By arithmetic (722 cases, two sides, a twentieth each) this is about 3.1 points a year in (b), 0.7 in (c). No other rate was run.
14. *Hard fill for PFF:* sold short at the lower, bought back at the higher of the close and the middle of the next day's range (dividend put back), plus 0.17%.
15. *T-bills:* DTB3 as known the day before, by calendar days.

## What looks odd, and what I checked

- **A change costs 1.10% at the hard fill, not 0.75.** The middle change costs 0.76, so the plan's figure holds for the middle and not for the mean: a quarter costs over 0.82 beyond the spread, one in twenty over 2.58. The 25 largest of 509 make 30% of it. *Corrected by the lead after the skeptic:* 0.37 (buying) and 0.33 (selling) are means of the moves against the trader only, those in his favour counted as zero; both together the next day moves against him by 0.1% a change (error 0.04). So drop line 1 passes its second half by 0.15 with an error of 0.56.
- (b) is much busier than the card's 7 to 8 open cases: about 14.5, all 20 places at times, 709 candidate-days without a place.
- Lines at or under 25 dollars, 35% of the time, made 1.81 of the 2.28 points before costs.
- Not one name or day: 72 of 106 issuers above zero; the 20 best issuer-days gave +0.36, the 20 worst -0.34.
- No split in the file (closeunadj over close never changes), no missing session in a listed line.
- List: 59, 63, 66, 70 issuers by year, as in `r04_monthly`; 41 free changes in November 2016, as the skeptic counted.
- The program ran twice in full on real data: the second time for the format of the year line and two more print lines (cost of a change, best days). A start between them broke off at a print fault. All other figures were identical. One look at the spread of the hard fill's cost, in the scratch folder.
