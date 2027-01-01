# masters-r12: recomputation of the first check, part one (independent checker, 1 January 2027)

Program: `scripts/research/center/masters/recheck_r12_first_check.py`, written from the plan (draft 3),
the four config files and `futures_proxies.md`. The quant's program, tables and notes were not opened
before the figures of sections 1 to 3 stood here. Data: prices 2000 to 2014, reports counted from
October 1992 and printed by the end of 2014, both cut while loading. Gains on the seven closed years only.

## 1. Choices where the plan can be read in two ways (made before comparing)

| # | Open point | Chosen |
|---|---|---|
| 1 | "Empty if two or more daily returns in the window are missing": the week of the past move or the 250 days of the scale | The week. On the 250 days, goods with unlinked rolls (cattle, soy) would fall out for long stretches |
| 2 | "Last 250 daily log returns": rows or returns | The last 250 that exist; standard deviation with n-1 |
| 3 | "Report": one count date, or one week with goods counted on different days | One count date. 10 September 2001 has 12 goods; 14 and 18 February 2003 are two reports, the first with no q (3 days apart) and so an empty part |
| 4 | A good without a row on the fill day of the book | Union calendar: weight set that day, earned from the next day |
| 5 | Roll cost: which holding, which price | The share held into the day of the roll, price of the row before |
| 6 | Gain a year, swing, largest loss | Sum of counted days / 7; daily swing times root of counted days a year; loss on the counted days joined |
| 7 | Error of the lead and of what is left over | Calendar weeks (counted days only), Bartlett weights, 4 lags, no small-sample factor |
| 8 | "Past move alone": which goods | The same as the rule (both parts). Trend 250, slope: the same goods that have the number |
| 9 | Trend of 250 days with less than 250 returns (start of 2001) | Those there are, at least 60 |
| 10 | Slope | log(price / carry) over the distance of the contract months in years |
| 11 | All goods held long | Mean of the returns of the goods that have one that day |
| 12 | "b x rank of past + rest" | b fitted within each week |
| 13 | Line 2a: before or after cost | The plan heads the lines "with all costs and rolls"; section 3 sets "left over" before cost; the order to me names the ratio before cost. Both are given |
| 14 | Own seeds of the lot | 20270101 (first), 555, 90210 |

## 2. Figures (first run, unchanged)

```
goods 20; counted days 1788; reports in counted years 366, without a part 2, goods ranked median 20.0, least 9
rule         before cost  gain +4.99% a year, swing 10.21%, ratio +0.489, largest loss 10.26%
    by year 2001 -1.92, 2003 +4.44, 2005 -0.13, 2008 +22.22, 2010 +2.17, 2011 +13.11, 2013 -4.93
rule         after cost   gain +2.53% a year, swing 10.20%, ratio +0.249, largest loss 19.04%
    by year 2001 -5.94, 2003 +1.08, 2005 -2.91, 2008 +20.35, 2010 +0.38, 2011 +11.56, 2013 -6.79
rule         twice cost   gain +0.08% a year, swing 10.19%, ratio +0.007, largest loss 28.89%
    by year 2001 -9.95, 2003 -2.27, 2005 -5.68, 2008 +18.48, 2010 -1.40, 2011 +10.01, 2013 -8.65
price alone  before cost  gain +1.61% a year, swing 11.46%, ratio +0.140, largest loss 20.57%
    by year 2001 +0.68, 2003 -3.45, 2005 +9.89, 2008 +1.99, 2010 +1.55, 2011 +7.42, 2013 -6.83
price alone  after cost   gain -0.94% a year, swing 11.46%, ratio -0.082, largest loss 26.18%
    by year 2001 -3.54, 2003 -6.82, 2005 +7.03, 2008 -0.05, 2010 -0.38, 2011 +5.80, 2013 -8.59
price alone  twice cost   gain -3.48% a year, swing 11.46%, ratio -0.303, largest loss 34.53%
    by year 2001 -7.77, 2003 -10.19, 2005 +4.17, 2008 -2.09, 2010 -2.30, 2011 +4.19, 2013 -10.35
rule: changes of a share 4961, turnover 51.1 units a year, cost 2.459% a year

weeks 368
lead over price alone before cost: +3.39 points a year, error 3.97
lead over price alone after cost: +3.47 points a year, error 3.96

left over beside four books: +2.52% a year, error 3.13, +0.81 errors
    slopes past move +0.373, trend 250 +0.097, slope +0.089, all long +0.005

lot seed 20270101 before cost: rule as good or better than 89.0 of 100; middle of draws +0.148 (mean +0.171, 10th -0.156, 90th +0.496)
lot seed 20270101 after cost: rule as good or better than 91.5 of 100; middle of draws -0.117 (mean -0.097, 10th -0.423, 90th +0.229)
lot seed 555 before cost: rule as good or better than 84.0 of 100; middle of draws +0.233 (mean +0.224, 10th -0.145, 90th +0.548)
lot seed 555 after cost: rule as good or better than 86.0 of 100; middle of draws -0.030 (mean -0.042, 10th -0.399, 90th +0.276)
lot seed 90210 before cost: rule as good or better than 84.0 of 100; middle of draws +0.170 (mean +0.185, 10th -0.160, 90th +0.541)
lot seed 90210 after cost: rule as good or better than 86.5 of 100; middle of draws -0.092 (mean -0.082, 10th -0.435, 90th +0.285)

line 1  ratio after cost 0.249 >= 0.4: MISSED
line 2a (before cost) 89.0 of 100 >= 90: MISSED
line 2a (after cost) 91.5 of 100 >= 90: MET
line 2b left over +0.81 errors > 1: MISSED
line 3  gain at twice the cost +0.08% > 0: MET

```

Points 1 and 2 are on one unit long and one short. The fully paid account of point 11 earns half:
rule after cost 1.27% a year.

The draws are a noisy measure: before cost 89, 84, 84 of 100 over three seeds, after cost 91.5, 86, 86.5
(200 draws, sampling error about 2.5 points near 90, which the seeds bear out).

## 3. One week by hand: the report counted Tuesday 13 May 2008

Returns and scales are log returns; no price is shown. Net = commercial long less short, contracts.

```
ONE WEEK BY HAND: report 2008-05-13 (printed 2008-05-16), 20 goods ranked, part put on 2008-05-19, leaves at the close of 2008-06-09
  CRUDE_W: net -32934 then -43715, open interest before 1422431; change -0.00758; usual size 0.02277; first part -0.333; past move +0.04499; scale 0.01578; second part +2.850
    rank positions -0.1579, rank past +0.3684, score +0.2105, stake +0.200 of a unit (+0.0667 in the book); own filling day of the good 2008-05-19; gain of the weekly part +0.4482% of a unit, its cost 0.001% (rolls while held: 0)
  GASOILINE: net -72360 then -77190, open interest before 262307; change -0.01841; usual size 0.03688; first part -0.499; past move +0.03069; scale 0.01888; second part +1.626
    rank positions -0.6842, rank past +0.2632, score -0.4211, stake -0.200 of a unit (-0.0667 in the book); own filling day of the good 2008-05-19; gain of the weekly part -0.3811% of a unit, its cost 0.002% (rolls while held: 0)
  GOLD: net -182728 then -177597, open interest before 433741; change +0.01183; usual size 0.06062; first part +0.195; past move -0.00927; scale 0.01203; second part -0.770
    rank positions +0.4737, rank past -0.4737, score -0.0000, stake +0.000 of a unit (+0.0000 in the book); own filling day of the good 2008-05-19; gain of the weekly part -0.0000% of a unit, its cost 0.000% (rolls while held: 1)
  all ranked goods, score and stake:
    FEEDCOW    +1.000 +0.579 +1.579 +0.200
    HEATOIL    -0.579 +1.000 +0.421 +0.200
    WHEAT      +0.895 -0.579 +0.316 +0.200
    CRUDE_W    -0.158 +0.368 +0.211 +0.200
    COFFEE     -0.053 +0.158 +0.105 +0.040
    LEANHOG    +0.158 -0.053 +0.105 +0.040
    COTTON2    +0.368 -0.263 +0.105 +0.040
    SOYMEAL    -0.368 +0.474 +0.105 +0.040
    SOYBEAN    -0.789 +0.895 +0.105 +0.040
    GOLD       +0.474 -0.474 -0.000 +0.000
    REDWHEAT   +0.579 -0.684 -0.105 +0.000
    SOYOIL     -1.000 +0.789 -0.211 +0.000
    COCOA      +0.789 -1.000 -0.211 +0.000
    COPPER     +0.684 -0.895 -0.211 +0.000
    LIVECOW    -0.895 +0.684 -0.211 +0.000
    SILVER     +0.053 -0.368 -0.316 -0.200
    CORN       -0.263 -0.158 -0.421 -0.200
    GAS_US     -0.474 +0.053 -0.421 -0.200
    GASOILINE  -0.684 +0.263 -0.421 -0.200
    SUGAR11    +0.263 -0.789 -0.526 -0.200
```

The three goods are the first long, first short and first not-held good in the order of the ground file.
Check of the arithmetic: crude oil change = (-43715 - -32934) / 1422431 = -0.00758; over 0.02277 =
-0.333; past move 0.04499 over 0.01578 = 2.85. The part's cost is stand-alone (entry, exit, rolls, no
netting against other parts).

## 4. Raw values against the source

- All 73,561 daily returns of the 20 goods (2000 to 2014) rebuilt from the raw text files with the
  cleaner's own rule (last sample of a day that has a price): 0 differ.
- All 23,196 reports used against the regulator's raw yearly file (net commercial position and open
  interest): 0 differ, 0 missing.
- Worth knowing: the clean table leaves out days on which no sample has a price, so the "row before"
  bridges them. The plan's words fit the clean table.

---

## 5. Comparison with the quant (written after sections 1 to 4, which are unchanged)

Opened only now: `masters-r12_first_check.txt` (part one) and `r12_rule.py`. Fingerprint of this note before
that: `fe830cb784084142804e86a02162158770fe5a6ba28908f812da38b5e29c60fe`. Since then the program had four
style fixes for ruff; its output is the same line for line.

| Figure (part one; % a year, one unit a side) | Checker | Quant |
|---|---|---|
| Rule gain before cost / after / twice | 4.99 / 2.53 / **+0.08** | 4.8 / 2.3 / **-0.2** (-0.15) |
| Rule swing; ratio before / after | 10.21; 0.489 / 0.249 | 10.2; 0.47 / 0.23 |
| Largest loss after cost | 19.0 | 19.0 |
| Price alone gain before / after; ratio after | 1.61 / -0.94; -0.08 | 1.5 / -1.0; -0.09 |
| Lead over price alone after cost (error) | 3.47 (3.96) | 3.3 (4.4) |
| Left over, four books (error) | 2.52 (3.13) | 2.5 (3.2) |
| Draws: rule as good or better, before cost | 89 (84, 84) of 100 | 83.0 of 100 |
| Middle of the draws | 0.15 (0.23, 0.17) | 0.17 |
| Changes of a share; turnover | 4961; 51.1 | 4963; 51.0 |
| Correlation of the rule's daily / monthly gains | 0.99953 / 0.99966 | |

| Line | Checker | Quant | Agree |
|---|---|---|---|
| 1 ratio after cost at least 0.4 | 0.25, missed | 0.23, missed | yes |
| 2a 90 of 100 draws | before cost 89, missed; after cost 91.5 (seeds 2 and 3: 86, 86.5) | 83, missed (before cost) | yes on the reading before cost |
| 2b left over above one error | +0.81 errors, missed | +0.79, missed | yes |
| 3 above zero at twice the cost | +0.08, met | -0.15, missed | **no** |

### Causes, each shown by putting the quant's reading into the checker's program

1. **Scale (the largest part of every gap in the rule and in price alone).** He takes the last 250 rows and
   drops the empty ones (`rolling(250, min_periods=60)`), I took the last 250 existing returns. With his
   reading: rule 4.81 / 2.35 / -0.11, price alone 1.514, trend 250 4.544 (both exactly his), lead 3.38.
   The plan allows both. Neither is a fault.
2. **Tied past moves (fault in the quant's program).** A good whose price is unchanged over the week has a
   past move of zero; in floating point it comes out as about 1e-16, and `rank` then orders two such goods
   by rounding noise. Plan, point 7 and section 7: ties shared. Two reports of 731 (20 May 2008: soybeans
   and cotton; 6 November 2012: corn and copper). With his stakes for these two reports in my program the
   daily series of the rule equals his to 7e-18: 4.765 / 2.306 / -0.152. Cost of the fault: 0.045 points a
   year. Remedy: round the past move before ranking (as the scores are rounded).
3. **Line 3** is at zero: +0.08 on my scale, -0.11 on his scale with ties shared, -0.15 as he has it. Its
   sign hangs on the reading of the scale, so "above zero at twice the cost" is neither shown nor refuted.
4. **Draws.** He fits one b over all ranked weeks filled 2001 to 2013 and seeds (12, i); I fitted b week by
   week with other seeds. His dealt-out scores in my book give 83.0 exactly. With one b and shared ties, after
   cost: 85. So line 2a is met only in one of my three seeds, after cost, with b by the week.
5. **Error of the lead.** He uses the daily difference as if independent (swing over root 7: 4.40), I used
   weeks with four weeks of memory (3.96). Lead inside one error either way: "cannot be told".
6. **Slope** (beside; gain 15.7 against 14.2, correlation 0.94): I take the last day with a `carry` price,
   he only the day of the count, so gas, red wheat and silver often drop out for him. With his reading
   14.247, exact. Left over hardly moves (2.52 either way).
7. Not causes: his delay of a report printed before an earlier count (`known = available.cummax()`) never
   applies in these years; all fill days of all 731 reports are the same.

### Not checked

Part two; trend of 20 days; hedgers' change alone; all 26 goods; long and short side; without the best goods
or months; left over beside single books; rank tie; the gain by good.

### Unclear in the plan

Line 2a before or after cost (verdict turns with it for one seed of three); b of the lot by week or pooled
(83 to 91.5 of 100 over readings and seeds, so 200 draws are too few to decide at 90); window of the scale and
of "two or more missing"; error of the lead; one report = count date or week (February 2003); `carry` missing
on the day of the count; annualising and largest loss; goods of the books beside.
