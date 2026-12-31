# momentum-r08: the look, recomputed by the checker (31 December 2026)

**Verdict: agrees.** Same three bars (1 missed, 2 met, 3 missed) and the same words. My figures were saved before theirs were opened.
Code: `scripts/research/center/momentum/recheck_momentum_r08.py` (own bar reading, own results match, own statistics; actions from
`gap_load.actions`, members from `lib.members`). Nothing after 2021 read. 34 cases re-read from the raw files: prints, price at 9:27,
both dollar sums and last close, 0 mismatches. 2017 to 2021, bp, short side positive; **cases equal (error) / days equal (error)**.

| Figure | Mine, first run | Theirs |
|---|---|---|
| Cases, days | 1,702 on 737 | 1,701 on 737 |
| Lead before cost | 39.3 (13.5) / 33.5 (14.8) | 39.6 / 33.7 |
| **Bar 1: lead after cost, at least 29** | **32.1 (13.5) / 26.2 (14.8), MISSED** | **32.4 / 26.5, MISSED** |
| Plain gain after cost | 34.0 (14.3) / 27.5 (15.4) | 34.3 / 27.4 |
| Twice the cost: lead; plain | 24.8 / 19.0; 26.8 / 20.2 | 25.1 / 19.2; not printed |
| **Bar 2: cases less control** | **34.0 (26.3) / 28.7 (30.8), MET** | **33.5 / 28.2, MET** |
| Control alone, weighted; its size | 5.3 / 4.8; 2,778 on 671 | 6.1 / 5.5; 2,784 on 672 |
| **Bar 3: lean on NYSE; plus 1.645 errors** | **6.6 (2.8) / 6.0 (3.2); 11.2 / 11.3, MISSED** | **7.2 / 6.5; 12.0 / 11.9, MISSED** |
| Without the ten best days | 21.4 (13.1) / 9.3 (13.9) | 21.6 / 9.4 |
| 2017; 2018 | 66 / 49; 12 / -7 | 66 / 49; 12 / -8 |
| 2019; 2020; 2021 | -46 / -78; 125 / 146; 44 / 55 | -46 / -79; 125 / 146; 46 / 57 |
| S&P 500 and Nasdaq-100; 400; 600 | 50 / 61; 23 / -4; -7 / -28 | 50 / 62; 23 / -3; -7 / -27 |
| NYSE; Nasdaq | 39 / 30; 22 / 23 | 40 / 31; 22 / 22 |
| Sold at 9:31, before cost (like shares at 9:31) | 62.5 / 59.5; auction less it -23.2 / -26.0 | 62.8; -23.2 / -26.1 |
| Account a year; largest loss; worst day | 11.8%; -28.6%; -3.5% | 11.9%; -28.6%; -3.5% |
| Years 2017 to 2021, % | 24.0, 8.0, -19.9, 42.9, 12.6 | 24.0, 8.1, -19.8, 42.9, 13.2 |
| Twice the cost: a year; loss; worst day | 9.0%; -31.0%; -3.6% | 9.1%; -30.9%; -3.6% |
| Sharpe ratio of the account; trades | 1.06; 1,702 | 1.08 (from their cases); 1,701 |

Correlation with theirs: lead by case 0.999, by day 0.999, by month 0.999; daily account 0.9999.

## Every gap over 1 bp, named
With four changes to my reading (thirds inside the list, their results flags, their drop of like shares without a closing print,
their lean formula) every case's lead is theirs to the last digit, and bars 1 to 3 and the control come out as printed.
- **2021 (44/55 against 46/57), NYSE by days (30 against 31):** the thirds and one case of 2021 that only I have (below).
- **S&P 600 by days (-28 against -27):** the thirds. The plan does not say whether swing is ranked inside the list; theirs is the
  likelier reading (smallest pool 94, as the skeptic counted; mine 41).
- Control 0.8 and lean 0.6 (under 1 bp): the results flags; the formula (mine: gain by stand-in less official gain; theirs: opening
  error less closing error). Account: the extra case, and their cost place stays 25,000/n while the account grows.

## Faults in their programs
1. **Results matched by today's ticker** (`r08_frame.py`, calendar rows joined on the label). Renamed companies lose them (DINO, DOC:
   29 eligible share-days; one case and one control lost), and a reused ticker gets another company's (WTW, GEN: 4 share-days).
   Worth about 0.3 bp here. Mine is right. The count to 2026 and my predecessor's recount share it: mend before any judge.
2. **Amended filings count as results** through the calendar (8-K/A): 99 eligible share-days, 7 controls, no case. The plan excludes
   amendments only for the 8-K table; say it for both. Worth under 1 bp.
3. **The closed years are loaded:** `r08_frame.py` calls `r08_prices.sharadar()`, which reads bought openings up to 2026 and filters
   afterwards. No figure uses them; nothing is printed or saved. Cut at the reader before a later run.
4. Nothing found that moves a bar: selection uses nothing after 9:27, weights of bar 2 are as the skeptic set them, errors are right.
   Mine had one slip: like shares without a closing print took the next one (plan: drop); under 0.02 bp.

## Unclear in the plan
Thirds inside the list or over all; calendar amendments; how a label finds its ticker on the day; the lean as formula; whether 9:31
moves the like shares too; whether the cost's place grows with the account. None changes a bar or a sentence.

Not recomputed: steps 0 to 2, late openings, stand-in for easy borrowing, mirror, all shares with results.
