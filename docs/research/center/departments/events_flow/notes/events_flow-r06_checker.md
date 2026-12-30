# events_flow-r06 checker: looks C and D from the page alone
## Readings, written before any figure (30 December 2026); no quant file opened
- Price at time t = open of the 5-minute bar starting at t (UTC); "no trade" = volume (column 5) zero; then the next bar with a trade, up to and including t+30 min; else the day is out. Duplicate stamp: first counts.
- C needs 08:05 and 09:30 only; D needs 07:00 and 08:00 too. (Open: "the day is left out" could mean out of both looks.)
- C = P0930/P0805-1. D = -sign(P0800/P0700-1) x that; P0800 = P0700 exactly: no trade, day out of D's both sides. Plain mean, bp, years 2021-2023.
- Others = all Monday-Thursday together. Error = root(var_F/n_F + var_O/n_O), n-1. Pass: mean >= 22.00 and (mean_F - mean_O)/error >= 1.96, unrounded.
- Shown: last Friday = last of the calendar month; best three = three highest returns of the rule on Fridays, the rest averaged; money = sum over Fridays of (return - cost), total of three years, % of stake; largest loss = deepest fall of the running sum from its height, height starting at 0.
- Open: "move 07:00 to 08:00" signed or absolute (I take signed mean); Ether and weekend shown with the same definitions; 08:00-08:05 (head's first answer) is not in the second answer's list, so not computed.
## Figures, 2021-2023, bp (code: scripts/research/center/events_flow/r06_check_friday.py)
157 Fridays, 624 Monday-Thursdays; days dropped 0, prices moved to a later bar 0, double stamps 0, BTC days without a move 0.

| Look | Friday mean / swing (n) | Mon-Thu mean / swing (n) | Difference | Error | Ratio | >=22 | >=1.96 | Verdict |
|---|---|---|---|---|---|---|---|---|
| C | 12.61 / 157.56 (157) | -2.27 / 81.65 (624) | 14.88 | 12.99 | 1.15 | no | no | fails |
| D | 27.31 / 155.67 (157) | -0.56 / 81.68 (624) | 27.87 | 12.85 | 2.17 | yes | yes | passes |

| Shown only | C | D |
|---|---|---|
| Fridays 2021; 2022; 2023 | 32.61; -2.04; 6.87 | 60.60; 4.26; 16.44 |
| Mon-Thu 2021; 2022; 2023 | -8.11; 2.00; -0.72 | -10.60; 4.44; 4.49 |
| Last Friday of month (36); other Fridays (121) | 11.60; 12.91 | 82.74; 10.82 |
| Fridays without the best three (154) | -0.82 | 11.32 |
| Saturday; Sunday (157 each) | -2.06; -4.00 | -4.11; 1.87 |
| Ether: Friday; Mon-Thu; difference; error; ratio | 1.66; -5.69; 7.35; 11.46; 0.64 | 7.70 (156); -0.19; 7.89; 11.51; 0.69 |
| Money at 11 bp, % of stake, 3 years (a year); largest loss % | 2.52 (0.84); 22.73 | 25.61 (8.54); 8.68 |
| Money at 22 bp; largest loss | -14.75 (-4.92); 36.48 | 8.34 (2.78); 15.85 |

Move 07:00-08:00, signed mean: Friday -2.59 (157), Mon-Thu 4.57 (624).

## Hand traces, raw rows (opens at 07:00, 08:00, 08:05, 09:30), BTC; equal to the program
- 2021-01-29: 32545.13, 32307.25, 32474.08, 37656.74: move -73.09, C +1595.94, D +1595.94
- 2022-06-24: 20834.40, 20903.80, 20923.50, 20920.40: move +33.31, C -1.48, D +1.48
- 2023-12-01: 38198.10, 38234.90, 38285.70, 38586.10: move +9.63, C +78.46, D -78.46

## Findings
- Best three of D: 2021-01-29 (1595.94), 2021-09-24 (475.65), 2021-05-28 (472.98). The first alone is 10.2 of D's 27.31 bp.
- The page's chance arithmetic takes a swing of 67 bp (error 5.4); the Fridays swing 156 bp (error 12.9, against Mon-Thu).
- No open reading changes a verdict figure (none of the cases it turns on occurred). 2024 not opened.
## Look D on 2024 (read once, after line 159 of the page; `--d-2024`, BTC 2024-01 to 2024-12 only)
- 52 Fridays, days dropped 0, moved prices 0, no move 0. Mean **9.66**, swing 64.41: above zero yes, at least 11 bp **no**: **fails**.
- Shown: Mon-Thu -7.37 (swing 62.76, n=210); difference 17.03, error 9.93, ratio 1.72.
- Shown: without the best three Fridays (2024-12-20 242.73, 11-15 169.16, 12-27 143.15) -1.07 (n=49).
- Shown: money at 11 bp -0.69% of stake, largest loss 7.02%; at 22 bp -6.41%, largest loss 11.86%.
- Hand trace 2024-01-05 (first Friday): 43847.80, 43769.60, 43820.80, 43977.70: move -17.83, D +35.80, as the program.
