---
id: ef_gotobi_fix_now
title: "Does the dollar still rise against the yen before the Tokyo fixing on the days on which Japanese importers pay? The unchanged rule on 2022 to October 2026"
team: "research center, department events_flow, round events_flow-r11"
published_evidence:
  - "Ito, Yamada 2016, Puzzles in the Tokyo fixing (1999 to 2013)"
  - "Bessho, Sugimoto, Suzuki 2023, arXiv 2301.13204 (2018 to 2020)"
role: alpha
universe: "US dollar against Japanese yen"
dataset: "ext/ef_fx_minutes_now: one-minute bid bars of HistData.com, origin of the quotes unknown"
dev_start: 2000-06-01
dev_end: 2021-12-31
locked_start: 2022-01-01
locked_end: 2026-10-31
replication: []
benchmark: "buying on every Tuesday to Friday at the same hours and cost; the lines themselves compare with the other working days of the same weekday and year"
factors: []
headline: grid_average
grid: {}
costs: {bps: 0.65, borrow_bps: 0, financing_spread: 0.0}
cash: tbill
sizing: "one fixed stake, fully paid, no loan, nothing put back"
falsified_if:
  - "GONE if the extra of payment days over other days is zero or below, or the payment days themselves bring 1.3 hundredths of a per cent a trade or less"
  - "not STILL ALIVE unless lines a, b and c hold"
ppy: 252
lag: 1
max_tier: B
---
# ef_gotobi_fix_now: does it still live? 2022 to October 2026

**Status.** Written on 1 January 2027; whether and at which commit it is frozen stands in `frozen.csv`. Nobody at this desk has opened a minute price, a file size or a page of the source for 2022 or later. Of these years were used: the calendar, the ministry's list of interventions, and the Federal Reserve's daily noon rate for the size of a day's swing (section 4). Sizes are in hundredths of a per cent.

## 1. What is known, and why closed years are spent

| | Payment days | Extra over other days | Payment days themselves |
|---|---|---|---|
| June 2000 to 2014, [one look](../../center/departments/events_flow/rounds/events_flow-r11.md) | 849 | 5.50 (error 1.33) | 7.05 |
| 2015 to 2021, [one frozen read](../results/ef_gotobi_fix_later/read.txt) | 427 | 5.67 (error 1.45) | 5.73 |

It held twice. But the pattern was published in January 2023, and the only count after that, [a blog](https://www.pondaichi-act2.tech/gotobi-anomaly-usdjpy-verified/) on 8:00 to 10:00 from November 2023 to September 2026, has the opposite sign (-1.9 against +1.1 hundredths of a yen). In those hours our own years show little as well, so it is a warning and no answer. Only these years can tell whether the trade still lives.
**The reason is not shown:** the extra arises before 9:00 and was there from 23:00 to 3:00 already. Known and not used.
**What the writer knows of these years:** the dollar rose a great deal in 2022 and 2024, and the state sold dollars on the days of section 3. From public memory, not from a file: early on 2 May 2024, a payment day, inside our hours, the dollar fell by several yen.

## 2. The rule, unchanged

Word for word section 2 of [`ef_gotobi_fix_later`](ef_gotobi_fix_later.md): payment days 5, 10, 15, 20, 25, 30, moved to the Japanese working day before; Tuesday to Friday; buy dollars at 3:00 Tokyo time, sell at 9:55; last close at most five minutes old; 10,000 times the logarithm; extra and error within groups of year and weekday. The program calls the same functions.
**Period:** 1 January 2022 to 31 October 2026. If the source's list page does not show a month of 2026, it ends with the month before; if it shows 2026 only as a whole year, that file is taken and cut after 31 October before any check. Nothing else ends it earlier. 298 payment days and 666 other days are asked for (the calendar equals the ministry's days to 23 December 2026).

**Cost: 1.3 a round trip, 2.6 beside it.** Measured on bid and ask, twelve months by lot, 2010 to 2021 ([output](../../center/departments/events_flow/notes/events_flow-r11_ticks.txt)): on payment days of 2014 to 2021 the spread at 3:00 was 0.28 in the middle and 0.58 on 90 of 100 days; plus 0.70 commission. The measured move is bid to bid, so the whole spread at 3:00 comes off and nothing at 9:55. Measured is the spread only, on 39 payment days; the 0.70 is a broker's fee from a search summary. *Not covered:* spreads of 2022 and later, another house, the minute of an intervention, slip. Interest over New York's close is left out as before; in these years it should have helped the holder of dollars. It enters no line.

## 3. Lines and words

Judged on unrounded figures.

| | Line |
|---|---|
| a | extra at least 1.65 errors above zero, whole period |
| b | payment days at least 3.0 a trade before cost, whole period |
| c | **from 1 February 2023 on, the first month after the publication:** extra above zero and payment days above 1.3 |

| Word | In numbers | What follows |
|---|---|---|
| **GONE** | extra zero or below, **or** payment days at 1.3 or less, whole period; first match counts | closed for good |
| **STILL ALIVE** | a, b and c hold | section 5 is read; a depot is proposed to the owner if A17 is met |
| **WEAKER** | everything else | no depot, no other form; the rule may only be watched on days to come |

**The years since publication can take STILL ALIVE away** (line c), but they cannot give GONE by themselves: 230 payment days see too little for that. Their figures stand in the first paragraph of the result with any word.

**Interventions.** The ministry names 13 days on which it sold dollars ([list](https://www.mof.go.jp/english/policy/international_policy/reference/feio/index.html), read 1 January 2027): 22 September, 21 and 24 October 2022; 29 April, 1 May, 11 and 12 July 2024; 30 April, 4 and 6 May, 30 and 31 July, 3 August 2026. An official day can reach into the next Tokyo morning, so the windows of the day itself and of the calendar day after it are marked: 14 windows, 8 of them payment days (22 September and 25 October 2022; 30 April, 2 May and 12 July 2024; 30 April, 1 May and 30 July 2026).
**They stay in the deciding figures.** All three lines and the word without these 14 windows are shown beside and change nothing; if the word differs, the first sentence says so. Leaving them out most likely flatters a buyer of dollars; that is said beside the figure. (The list by day ends on 30 September 2026; the monthly releases give zero for 29 September to 28 December.)

## 4. Chances in 100 ([numbers](../../center/departments/events_flow/notes/events_flow-r11_now_chances.txt))

10,000 draws on the real calendar, fat tails; swing by year from the noon rate's daily swing: 31, 25, 26, 24, 19 (2015 to 2021: 13 to 31).

| True move on payment days / other days | a | b | c | alive | weaker | gone | alive, swings a quarter larger | alive, two mornings at -250 |
|---|---|---|---|---|---|---|---|---|
| 5.73 / 0.06, the size of 2015 to 2021 | 86 | 97 | 99 | **85** | 14 | 0 | 70 | 47 |
| half | 40 | 46 | 81 | **30** | 52 | 18 | 24 | 4 |
| a third | 23 | 23 | 62 | **13** | 49 | 38 | 13 | 1 |
| nothing | 5 | 2 | 19 | **1** | 16 | 83 | 2 | 0 |
| whole size to January 2023, half since | 53 | 64 | 81 | **44** | 46 | 9 | 34 | 8 |
| whole size to January 2023, nothing since | 15 | 13 | 19 | **6** | 41 | 54 | 6 | 0 |

At half the size the likeliest word is WEAKER: the sample is too short for more, and that is accepted. A trade that died with its publication is called GONE in only 54 of 100 and WEAKER in 41; STILL ALIVE in 6. STILL ALIVE together with P3 of section 5: 81, 19, 6, 0, 32 and 3. The two mornings (2 May 2024 and 1 May 2026 at -250 each) are an example, not figures anybody looked up. **Such mornings can turn a living rule into WEAKER or GONE.** They stay in, because a holder would have had them, and because a rule that buys dollars while the state sells them carries exactly this risk.

## 5. Passed, by A17 as it stands

Only with the word STILL ALIVE, and only if all of this comes out; the program prints yes or no for the word and P2 to P5. Ratio = Sharpe ratio above three-month bills, all weekdays, cost 1.3.
- **P1** a written rule: yes. A reason: a payer is named, the mechanism is not shown; that stands beside the word.
- **P2** ratio above zero in 2000 to 2014 (1.36) and in 2015 to October 2026 taken together, the later at least half of the earlier: 0.68.
- **P3** 2015 to October 2026 together: at least 0.75, and at least 0.5 at 2.6. (2015 to 2021 alone: 1.38 and 0.95.)
- **P4** in both spans a gain beyond buying every Tuesday to Friday, and a ratio not below it.
- **P5** 2022 to October 2026 alone, as further years of the same market: ratio above zero, gain beyond the yardstick above zero, ratio not below it.
- **P6** the reader's own program agrees, and somebody who would trade it finds the spread at 3:00 in his own account.

**How idle money is counted.** The page before this one let the harder count decide: idle money earns nothing all year. Bills paid about 2 to 5% in these years. By that count the payment days would have to bring about 8 a trade for P5 and 10.7 for P3 at 2.6, more than in any span ever seen (7.05); the answer would come from the level of interest and not from the rule. Here the desk's rule for every record counts ([`RESULTS.md`](../../../RESULTS.md), "One convention for all records"): idle money earns the bill rate, and on payment days it earns nothing. It asks for about 2.9 and 4.0. **This is softer than in the page before; whoever freezes this page decides it so, before any return of these years is known.** The harder figure is printed beside it, with the sentence that an account whose idle money earns nothing would have done better in bills, if that is so.
No depot without the owner's yes.

## 6. Money, shown with any word

Per cent a year on a fully paid account after 1.3 and 2.6, by year; largest loss on finished trades and with falls inside the night; bills by year; buying every Tuesday to Friday beside it; the payment days among the marked windows one by one.

## 7. The load and the files

[Request](../../center/data_requests/ef_fx_minutes_now.yaml): one-minute USDJPY, 2022 to 2025 by year, January to October 2026 by month, by the reader only and after the freeze. `r11_now.py load` refuses before.

**Checks before any return,** no split by kind of day:
- **Clock.** The site's word is wrong (see the data sheet); to 2018 the files kept New York's clock, from 2019 on London's less five hours. For each calendar year the program tries three named clocks, London less five hours, New York, and UTC less five hours all year, and takes the one whose middle gaps to the Federal Reserve's noon rate (summer, winter, weeks between the changes) have the smallest sum; on a tie the first named. No return enters the choice.
- **What stops the read:** a gap over 2.0 in any season **or any calendar month** of the chosen clock (largest month of 2015 to 2021: 0.81); more than 5% of a year's asked days without a reading; a jump of over 40 that turns back within a minute at 2:59 or 9:54; a load that was not closed; a file that is not the one loaded; files of 2015 to 2021 or official rates other than those pinned in the plan before.
- **A stop by a check is no fault to be mended: it ends this plan,** and anything further needs a new one. That one false jump may stop a good read is accepted.

**The load is closed or it does not count.** The program first reads the source's list page for USDJPY and fetches what is on it, by the rule of section 2. Whatever is on the list and cannot be had, a refusal, a captcha, a login or a page it does not understand ends the load, and with it the read, until the head decides. At the end it writes what it holds and how the list ended; `read` refuses without that note. Once the read has begun nothing is loaded any more. The form of the list page is not known to the writer, who has not opened it.

## 8. Order of the read

1. Program `r11_now.py`, settings [`ef_gotobi_fix_now.yaml`](../../../../config/research/ef_gotobi_fix_now.yaml). **Proof, done:** 2015 to 2021 gives the read again ([output](../../center/departments/events_flow/notes/events_flow-r11_now_proof.txt)); on invented files in the site's form, under each of the three clocks, it runs from file to word, and a single month an hour off stops it.
2. The head approves the request, commits, freezes, and enters the read in `locked_reads.csv`. The program refuses without freeze and row, with any changed file, and a second time.
3. The reader, an `rc-checker` without a part in the round, writes his own program from sections 2, 3 and 7, tries it on 2015 to 2021 and on the invented files of `r11_now_test.py`, and writes down its SHA-256. Then `load`. Then ours, once: `read`. Then his, unchanged.
4. If his word is another one, the weaker word stands until the difference is explained (from below: GONE, WEAKER, STILL ALIVE).
5. A fault that stops the program before any figure of either program was shown may be mended, in `r11_now.py` and its tests alone: the head writes fault, change and commit into `results/ef_gotobi_fix_now/repair.yaml`. After a figure nothing is changed; a fault found then is reported with both figures, and the weaker word stands. If his program breaks on the new files after ours has shown figures, our word is given with "not confirmed", and P6 is not met.
6. November and December 2026 and later days stay unread for this rule. They are the first days of a forward watch, if there is one.

## 9. Not tested

Other hours, pairs, weekdays, calendars or filters; a stop against interventions; the spread of 2022 and later; another broker; orders larger than a small account's.
