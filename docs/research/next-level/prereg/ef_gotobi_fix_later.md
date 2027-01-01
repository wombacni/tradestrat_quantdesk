---
id: ef_gotobi_fix_later
title: "Does the dollar still rise against the yen before the Tokyo fixing on the days on which Japanese importers pay? The unchanged rule of events_flow-r11 on 2015 to 2021"
team: "research center, department events_flow, round events_flow-r11"
published_evidence:
  - "Ito, Yamada 2016, Puzzles in the Tokyo fixing (1999 to 2013)"
  - "Bessho, Sugimoto, Suzuki 2023, arXiv 2301.13204 (2018 to 2020)"
role: alpha
universe: "US dollar against Japanese yen"
dataset: "ext/ef_fx_minutes: one-minute bid bars of HistData.com, origin of the quotes unknown"
dev_start: 2000-06-01
dev_end: 2014-12-31
locked_start: 2015-01-01
locked_end: 2021-12-31
replication: []
benchmark: "buying on every Tuesday to Friday at the same hours and cost; the lines themselves compare with the other working days of the same weekday and year"
factors: []
headline: grid_average
grid: {}
costs: {bps: 0.5, borrow_bps: 0, financing_spread: 0.0}
cash: zero
sizing: "one fixed stake, fully paid, no loan, nothing put back"
falsified_if:
  - "GONE OR NOT SHOWN if the extra of payment days is less than 1.65 errors above zero, or not above zero without 2018 to 2020"
  - "TOO SMALL TO EARN FROM if both of these hold, but the payment days themselves bring less than 3.0 hundredths of a per cent a trade before cost"
ppy: 252
lag: 1
max_tier: B
---
# ef_gotobi_fix_later: payment days and the Tokyo fixing, 2015 to 2021

**Status.** Written on 1 January 2027; whether and at which commit it is frozen stands in `frozen.csv`. Nobody at this desk has computed a return of this rule after 2014; the source has, for 2018 to 2020. Of the later years were opened here: clock, gaps, number of readings, one sum over **all** days together (section 5), and the Federal Reserve's daily rates, for the swings of section 4. Sizes are in hundredths of a per cent.

## 1. What is known

[Round page](../../center/departments/events_flow/rounds/events_flow-r11.md), June 2000 to 2014, 849 payment days against 1,950 others: extra 5.50 (error 1.33), payment days 7.05. On a fully paid account 3.6% a year after 1.0 a trade, largest loss 3.3% (4.3% with falls inside the night).
**Not blind.** The sources have read 2010 to 2020; their figures for 2018 to 2020 come to about 2.5 a trade. Only 2021 was read by none. So a good result is a check that held, not a proof.
**The reason is not shown.** The extra arose before 9:00, not in the last hour before the fixing, and was there already from 23:00 to 3:00. That is known and **not used**: no other hour is read here, now or after the result.

## 2. The rule, unchanged

As it ran in `r11_look.py` (commit 3a2fc2ec; the read uses the same functions). Nothing is chosen anew.
- **Payment days:** the 5th, 10th, 15th, 20th, 25th and 30th; if that is a Saturday, a Sunday or a day without banks in Japan, the last Japanese working day before. Two dates on one day count once; no 30th in February. Banks are closed on national holidays, 2 and 3 January and 31 December (`r11_calendar.py`, from the law, equal to the ministry's days on every day to 2021).
- **Trade:** Tuesday to Friday, buy dollars at 3:00 Tokyo time, sell at 9:55. Price = close of the last one-minute bar that ended by then, at most five minutes old; otherwise no trade. The move is 10,000 times the natural logarithm of selling over buying price.
- **Clock of the files:** New York time with daylight saving; from 2019 on changed on Europe's dates, that is London less five hours. Not what the site says.
- **Extra:** in each group of the same year and weekday the mean of payment days less the mean of other days, weighted by the number of payment days. Its error from the variances within the groups, unequal ones allowed. A group needs two days of each kind (the smallest has 8 and 18).
- **Cost:** 1.0 a round trip, and 2.0 beside it. Interest over New York's close is left out.

## 3. Lines and words

Judged on unrounded figures.

| | 2015 to 2021 | |
|---|---|---|
| a | extra at least 1.65 errors above zero | |
| b | payment days at least 3.0 a trade before cost | less is under about 1.2% a year after cost |
| c | extra above zero also without 2018 to 2020, all groups of those years left out | |

- **a, b and c hold: "held on the later years"**, with the addition that the sources had read 2015 to 2020. Not "proven".
- **a and c hold, b is missed: "the pattern lives on, too small to earn from".** Closed as a strategy. If the payment days are not above zero, the sentence is added: "the dollar did not rise on payment days; the other days fell".
- **a or c is missed: "gone or not shown".** Closed.

"Closed" means: no other hour, calendar, pair, weekday or filter on 2000 to 2021.

**24 June 2016, the morning of the British vote, is a payment day** (for Saturday the 25th). It stays in the deciding figures, whatever it did. From memory, not from the files: the dollar fell hard that morning, against the rule. Lines and word without it are shown beside and change nothing; if they differ, the first sentence of the result says so. Has the day no reading, that is said.

## 4. Chances in 100 ([numbers](../../center/departments/events_flow/notes/events_flow-r11_later_chances.txt))

Made-up moves on the real calendar (428 payment days, 964 others), 10,000 draws, fat tails. Swing by year from the Federal Reserve's daily rate times the window's share of it to 2014: 13 to 31.

| True move on payment days / other days | a | b | c | held | too small | gone | held, if 24 June 2016 cost 250 |
|---|---|---|---|---|---|---|---|
| 7.05 / 1.55, the size of 2000 to 2014 | 99 | 100 | 99 | **99** | 0 | 1 | 96 |
| 3.53 / 0.78, half | 65 | 70 | 91 | **56** | 8 | 35 | 32 |
| 2.35 / 0.52, a third | 38 | 26 | 82 | **20** | 19 | 62 | 7 |
| 0.83 / 0.83, no effect | 5 | 1 | 50 | **1** | 4 | 95 | 0 |
| 2.5 / 0, the source's size, other days nothing | 58 | 31 | 89 | **27** | 30 | 42 | 11 |
| 2.5 / -4.4, the source's size on both kinds of days | 100 | 31 | 100 | **31** | 69 | 0 | 13 |

**So b is expected to fail if the sources are right.** That is meant: 2.5 a trade would leave about 1% a year. The 250 is an example, not a figure anybody has looked up; it shows that this one day can take two fifths to two thirds of the chance from a small effect. It stays in all the same, because a holder would have had it. A swing a quarter larger costs up to 12 points.

## 5. The files, checked before the read (`r11_later.py checks`, no split by kind of day)

**What stops the read,** each by itself: in any year and season (summer, winter, the weeks between the two clock changes) the middle gap to the Federal Reserve's noon rate is over 2.0, or another hour fits better; more than 5% of a year's Tuesdays to Fridays without a trade; a jump of over 40 that turns back within a minute and stands at 2:59 or 9:54. Then no return is computed. Since the checks have passed and the files are pinned by their fingerprints, a stop means a fault of the machine; anything more than that needs a new plan.

**Found on 1 January 2027: none of it** ([output](../../center/departments/events_flow/notes/events_flow-r11_later_checks.txt)). Gaps 0.3 to 0.7 in every year and season, an hour beside 3.5 to 18, after the change of 2019 as before. One day a year without a trade. 60 bars of 60 between 9:00 and 10:00. One jump in seven years, at another minute.
**Shown, stops nothing:** five minutes up to 9:55 less five minutes after, all days together: 1.04 (error 0.14), to 2013 1.41; half an hour and an hour beside it between -0.45 and -0.03. The fixing is still there on an average day; that says nothing about payment days.

## 6. Money, shown with any word

- Per cent a year on a fully paid account after 1.0 and after 2.0, and by year.
- **Largest loss with falls inside the night:** running sum of the trades at the lowest bid between 3:00 and 9:55, from its last high; beside it the loss on finished trades.
- **Three-month bills by year.** The money works seven hours on about 61 days a year. At a currency house it usually earns nothing; where bills may lie as security it earns their rate besides. The ratio above bills is printed both ways; **the harder one, idle money earns nothing, counts.** Ratio = mean over swing of all weekdays, a year's bill rate divided by 252, times the root of 252. (2000 to 2014: 0.80 and 1.62, at double cost 0.54 and 1.36.)
- **The yardstick: buying on *every* Tuesday to Friday,** same hours, same cost: its money, loss and ratio, and the gain of the payment days beyond it. (2000 to 2014: 3.5% a year with a largest loss of 16.3% inside the night, against 3.6% and 4.3% for the payment days; ratio 0.41 against 0.80; gain beyond it 1.2% a year.)

**Passed** only by A17 as it stands, never from this page alone; the ratio that counts there is the harder one, the yardstick of P4 the one just named. No depot without the owner's yes. Weak points that stand beside any good word: the reason is not shown; published in January 2023, and the one count after that (a blog, other hours) is negative; bids of unknown origin; the spread at 3:00 was never measured.

## 7. Order of the read

1. The program, `r11_later.py`, settings [`ef_gotobi_fix_later.yaml`](../../../../config/research/ef_gotobi_fix_later.yaml). **Proof, done:** 2000 to 2014 gives the look again in every figure ([output](../../center/departments/events_flow/notes/events_flow-r11_later_proof.txt)).
2. The head commits and freezes, and enters the read in `locked_reads.csv`. The program refuses without both; if page, settings, tests or one of its five programs differ from the frozen commit; if the price files are not the pinned ones; and a second time.
3. An `rc-checker` who had no part in the round writes his own program from sections 2 and 3, tries it on 2000 to 2014 against section 1, and writes down its SHA-256. **Then ours runs, once:** `python scripts/research/center/events_flow/r11_later.py read` (it repeats the checks of section 5 first and leaves a start mark). **Then his, unchanged.**
4. **If his word is another one, the weaker word stands until the difference is explained** (from below: gone, too small, held).
5. A fault that stops the program before any figure of either program was shown may be mended, in `r11_later.py` and its tests alone: the head writes fault, change and commit into `results/ef_gotobi_fix_later/repair.yaml` and commits it; the program takes that and prints it. After a figure nothing is changed; a fault found then is reported with both figures, and the weaker word stands.
6. The daily series for the record lies in the store afterwards, `nl_results/center/events_flow/r11_later/`.

**2022 to 2026 are closed and not loaded.** Only a further written order of the head opens them, whatever the word is; the lead's advice is: only after "held", and only for this rule. Tick files for the spread at 3:00 and 9:55: [request](../../center/data_requests/ef_fx_ticks_spread.yaml), only if all three lines hold.
