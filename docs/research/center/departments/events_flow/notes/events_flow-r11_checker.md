# events_flow-r11: second computation (checker)

Program: `scripts/research/center/events_flow/check_r11.py`. Raw zips and MoF dates only, 2000-2014.
Figures below were written before the first program or its output was opened.

**Clock found: New York local time WITH US daylight saving, all years 2000-2014** (not fixed EST).
- Fed noon rates (3 pairs): best shift 0 h from New York time in every year, winter, summer and the weeks
  when only the US is on summer time; median gap 0.4-3.5 bp, next best hour 2.4-12.6 bp.
- US figures on first Fridays peak at 8:30 file time in both seasons 2003-2014 (single-day cells aside);
  the week closes in the 16:00 hour on Friday in both seasons.

**Days** (1 June 2000 to 31 December 2014; with / without a reading)
A: payment 849 / 49, other 1,950 / 76. B: 954 / 78, 2,380 / 171. C: 988 / 44, 2,472 / 79.

| window | extra (bp) | error | extra/error | payment mean | other mean |
|---|---|---|---|---|---|
| A 3:00-9:55 | 5.496 | 1.327 | 4.14 | 7.049 | 0.830 |
| A without 18 March 2011 | 5.173 | 1.287 | 4.02 | 6.718 | 0.830 |
| B 7:30-9:55 | 2.070 | 0.841 | 2.46 | 3.802 | 1.128 |
| C 9:55-12:00 | -1.872 | 0.785 | -2.39 | -3.576 | -1.542 |

**Lines** (A): 60 year-weekday groups.
1 yes (4.14 >= 2). 2 yes (4.14 >= 3). 3 yes (7.05 > 2.0).
4 yes (extra 2000-07 3.242, 2008-14 7.703; without 18 March: 3.242 and 7.068). 5 yes.
6 yes: 2,743 common days, USDJPY 5.498 against 1.474 (EURUSD turned 1.391, GBPUSD turned 1.557).

**Money** (payment days, move less 1.0 bp, per cent by year)
2000 +1.51, 2001 +0.65, 2002 +0.39, 2003 +3.23, 2004 +4.22, 2005 +4.80, 2006 +3.55, 2007 -0.88,
2008 +3.98, 2009 -0.75, 2010 +5.50, 2011 +8.92, 2012 +3.80, 2013 +9.26, 2014 +3.18.
Mean 2001-2014: **3.560 % a year. Largest loss 3.29 %** (running sum from June 2000; same from 2001).

**One day by hand**: payment day 2 May 2012 (5 May is a Saturday, 3-4 May holidays), US summer time.
3:00 Tokyo = 1 May 18:00 UTC = file 14:00; 9:55 Tokyo = 00:55 UTC = file 20:55.
Bar 13:59 closes 80.246, bar 20:54 closes 80.229: 10,000 x ln(80.229/80.246) = -2.12 bp; program -2.1187.

**Open in the plan, chosen here**: largest loss starts June 2000 (the mean starts 2001); 18 March is taken
out for lines 1-4 only; a payment day moved back may fall in the month before.
## Against the first program (added after the figures above were saved)
**Agrees** to its two decimals: counts, extra, error, extra/error, payment mean (A, A without 18 March, B, C),
line 6's three extras, money in all 15 years, mean, largest loss, payment-mean errors (0.95, 0.89, 0.63,
0.59, computed here afterwards). All six lines yes in both.
- **One difference, my fault:** line 2 is "extra at least 3.0" hundredths of a per cent (three round trips),
  not 3.0 errors as taken above. `r11_look.py` is right. Yes either way (5.50; 4.14); program mended, output
  unchanged. The short table of final lines does not state the unit.
- Calendar: theirs from the law, mine the MoF dates: 0 of 3,583 working days, 0 of 1,032 payment days differ.
  Clock: both New York time with daylight saving up to 2014, found separately.
- Shared: same files, same half/double filter, so a fault of the source would show in neither. The raw csv
  lines at both moments of 2 May 2012 (read with `unzip`) carry the prices used.
- Not recomputed (not asked): the further parts in the look. Payment dates on Japanese holidays, which the
  plan shows beside, are not in the look file.
