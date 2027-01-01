---
id: ef_gotobi_fix_now2
title: "Does the dollar still rise against the yen before the Tokyo fixing on the days on which Japanese importers pay? The unchanged rule on 2022 to October 2026, second attempt"
team: "research center, department events_flow, round events_flow-r11"
published_evidence:
  - "Ito, Yamada 2016, Puzzles in the Tokyo fixing (1999 to 2013)"
  - "Bessho, Sugimoto, Suzuki 2023, arXiv 2301.13204 (2018 to 2020)"
role: alpha
universe: "US dollar against Japanese yen"
dataset: "ext/ef_fx_minutes_now: one-minute bid bars of HistData.com, origin of the quotes unknown; minutes missing in February to July 2023 and October 2024 built from the same source's ticks (ext/ef_fx_ticks_2023)"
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
# ef_gotobi_fix_now2: does it still live? 2022 to October 2026, second attempt

**This is the second attempt. The first, [`ef_gotobi_fix_now`](ef_gotobi_fix_now.md), was stopped by its own file check before any return ([output](../results/ef_gotobi_fix_now/read.txt)): 44 of 199 asked days of 2023 had no price, 5 in 100 were allowed. No return of these years has been seen by anybody. There is no third attempt.**

**The branch was ordered by the head after the cause of the holes was known and before any price of these years was seen** (1 January 2027). It leaves out days and eases no line; what that does to the chances stands in section 4.

**Status.** Written on 1 January 2027; whether and at which commit it is frozen stands in `frozen.csv`. Seen of these years: what the first attempt printed (gaps to the noon rate, days without a price, two false jumps elsewhere), and the **times** of the bars ([count](../../center/departments/events_flow/notes/events_flow-r11_cover.txt); a program that loads the time column and no other). No price. Sizes are in hundredths of a per cent.

**The cause: whole hours are missing in the source's file, not in our reading.** From the end of February to the end of July 2023 about every second hour between 18:00 and 9:00 Tokyo time has no bar at all. On 43 of the 44 days the hour up to 3:00 is the missing one, on one day the hour up to 9:55. Nothing is doubled, the clock is right, and the five minutes play no part. 42 of the 44 days lie in March to July 2023. The single days beside them are three more holes of this kind in 2024 and the mornings after Christmas. Of the days without a price in 2023, 9 are payment days (of 60) and 35 others (of 139).

## What changed and why, before any return

| | First attempt | Now | Why |
|---|---|---|---|
| Missing minutes | none filled | In seven months a minute without a bar gets one built from the same source's tick file: last bid and lowest bid of that minute. The months are those, **by the file's clock**, in which the missing hour of more than one asked day lies: February to July 2023 and October 2024 (1 March, 3:00 in Tokyo, is 28 February there). **A bar that exists is never changed;** no other month is touched | the hours are missing in the file |
| Proof of the filling | | twelve open months: every one of 359,180 common minutes equal; with holes like those of 2023 cut in and filled again, the move of every day comes out the same; 192 days, the first of a month needs the file before and is not in the sample ([output](../../center/departments/events_flow/notes/events_flow-r11_now2_trial.txt)) | asked for by the head |
| **The branch** (section 7) | | if the ticks do not fill 2023, 1 March to 31 July 2023 is left out whole, both kinds of day, and all checks run again | an answer on 273 of 298 payment days is worth more than none because of a hole in a file |
| Days that stay without a price | no trade | no trade, unchanged | |
| File check: days without a price | 5% of a year's asked days | **5%, unchanged,** counted after filling | the limit was right |
| File check: both kinds alike | | the share of payment days without a price and that of other days differ by at most 5 points in every year and 2 points in the whole period | holes that hit one kind of day more bend the comparison; in March to July 2023 it was 9 of 25 against 33 of 58. **These two limits were set with the counts known:** unfilled the kinds lie 10.2 points apart in 2023 and 3.0 in all, which would stop; filled, 0.7 and 0.6, or 1.4 in 2024, which would pass. They can only stop a read, never help a word |
| File check: ticks | | in each of the seven months at least 99% of the common minutes agree within 0.1, in close and low | the two files must be the same quotes |
| Files | pinned after the load | the 14 minute files are pinned here by SHA-256, and their list; seven tick files are loaded after the freeze, at most 1 GB. The rules for a 2026 not fully listed fall away | they lie here since the first attempt |
| Stop | "no read"; a new plan was possible | names the check that stopped it, leaves a mark, and the program never opens again, whatever note is written | the reader had to work it out; no third attempt |
| Reader, mending | any without a part in the round; `r11_now.py` | also without a part in the two reads before; `r11_now2.py` | a fresh eye; the first program stays as it was |
| Sentences | open | section 6 and 7 define "a year", "gain beyond", "a jump that turns back", the yardstick's days, the bill rate of a day and the groups of line c | the reader had to guess |

**Nothing else is changed:** rule, period, cost, lines, words, interventions, A17, the count of idle money and the three checks of the clock and false jumps are those of the first page, and the program calls its unchanged file.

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
**Period:** 1 January 2022 to 31 October 2026; the files are complete to its end. 298 payment days and 666 other days are asked for (the calendar equals the ministry's days to 23 December 2026).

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

## 4. Chances in 100 ([numbers](../../center/departments/events_flow/notes/events_flow-r11_now2_chances.txt))

Reckoned anew, 10,000 draws, fat tails; swing by year from the noon rate's daily swing: 31, 25, 26, 24, 19.
**Way 1, whole** (the ticks fill the holes): 298 payment days, 662 of 666 others; four days stay without a price, none of them a payment day (26 December 2023; 6 August and 26 December 2024; 26 December 2025). No figure moves by more than one point against the first page, whose table stands below.
**Way 2, the branch:** 273 payment days, 601 others, 205 payment days since February 2023 instead of 230. In the last column.

| True move on payment days / other days | a | b | c | alive | weaker | gone | alive, swings a quarter larger | alive, two mornings at -250 | branch: alive / weaker / gone |
|---|---|---|---|---|---|---|---|---|---|
| 5.73 / 0.06, the size of 2015 to 2021 | 86 | 97 | 99 | **85** | 14 | 0 | 70 | 47 | **82** / 17 / 1 |
| half | 40 | 46 | 81 | **30** | 52 | 18 | 24 | 4 | **29** / 52 / 19 |
| a third | 23 | 23 | 62 | **13** | 49 | 38 | 13 | 1 | **14** / 48 / 39 |
| nothing | 5 | 2 | 19 | **1** | 16 | 83 | 2 | 0 | **1** / 17 / 82 |
| whole size to January 2023, half since | 53 | 64 | 81 | **44** | 46 | 9 | 34 | 8 | **43** / 47 / 10 |
| whole size to January 2023, nothing since | 15 | 13 | 19 | **6** | 41 | 54 | 6 | 0 | **6** / 43 / 50 |

**What the branch costs, and where it does not.** Figures of the two ways are good to about one point, since the draws are not the same. The skeptic reckoned both on the very same draws, whole against branch: STILL ALIVE 86/83, 31/29, 14/13, 1/1, 45/43 and **5.7/6.3**; STILL ALIVE with P2 to P5 81/79, 19/20, 7/8, 0/0, 32/34 and 3/4. **So the branch costs two to three points where the trade lives, and gives up to two points where it is weak or died with its publication,** because weak months are left out. It eases no line, but it is not wholly free of favour. Line c, on 205 days, still has to hold.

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
- **"A year"** is the sum of the trades divided by the number of Mondays to Fridays from the first to the last Japanese working day of the span, over 261. In the branch the five months count as days on which nothing was held, in this number and in the ratio. That pulls both towards zero: too low for a rule that earns more than its cost and bills (about 2.9 a trade), too kind for one that earns less. **The largest loss is on the kind side in any case:** a fall in these months is not seen.
- **"Gain beyond the yardstick"** is the constant, times 252, of a straight line fitted through the daily returns of the payment days on those of buying every Tuesday to Friday, all weekdays, both above bills by the desk's rule.
- **"Every Tuesday to Friday"** means the Japanese working days among them. **The bill rate of a day** is the year's mean of the three-month rate over 252. **Line c** is reckoned on the days from 1 February 2023 alone, its groups of year and weekday made from them.

## 7. The load and the files

Here already, loaded by the reader of the first attempt: 14 minute files, pinned in the settings. To be loaded by the next reader after the freeze: the tick files of USDJPY for February to July 2023 and October 2024 ([request](../../center/data_requests/ef_fx_ticks_2023.yaml)). The source's list shows all twelve months of 2023; that of 2024 was not looked at. No page of a file was opened. `r11_now2.py load` refuses before the freeze.

**Checks before any return.** The program prints each by name, and a stop names the one that stopped it:
- **Ticks against bars:** at least 99% of the common minutes of each of the seven months within 0.1, close and low.
- **Clock,** as on the first page: for each year the first of three named clocks (London less five hours, New York, UTC less five hours) with the smallest sum of its middle gaps to the noon rate; gap at most 2.0 in every season and every calendar month.
- **Days without a price** after filling: at most 5% of a year's asked days.
- **Both kinds alike:** shares differ by at most 5 points in every year and 2 points in the whole period. Here days are counted by kind; no return is.
- **False jumps:** none at 2:59 or 9:54. A jump that turns back is a move of more than 40 from one bar's close to the next after which the two moves together are less than three tenths of the first.

Before them, and before its start mark, it refuses files that are not the pinned ones, another list of files, tick files other than those loaded, and a load that was not closed. That is no stop: no price has been used, and the right files may be put back.

**The branch, fixed here.**
1. *What opens it:* after filling, nothing but counts is missed: the 5% in 2023, or one of the two limits of "both kinds alike", in 2023 or in all. If another year misses a limit of its own, or any other check is missed (ticks against bars, clock, false jumps), it stays shut and the read stops. What opens it sees counts of days and no price move.
2. *What it does:* the Tokyo dates **1 March to 31 July 2023** are left out whole, payment days and others alike, also those that have a price. These are dates, taken from the holes in the cover note; no rule looks for them again. The last hole lies on 25 July. So 28 July, a payment day with a price, goes too; from memory, the Bank of Japan changed its limit for long yields that day.
3. *Then all checks run once more,* with the same limits: the counts on the days that are left, clock, false jumps and ticks on all bars as before. One missed: a stop for good.
4. *What is said:* the program prints which way was taken, and writes it down, before it computes a figure. The result begins with "Without March to July 2023, for which the source has no complete prices", and the number of payment days missing since February 2023: 25 of 230, if no other is missing.
5. *What is shown beside it, and changes nothing:* payment days, extra, lines and word once more with those days of the span that have a price (by the cover note 16 payment days and 25 others), and 28 July alone. If that word is another one, the first paragraph of the result says so.
Lines, words, cost, A17 and the marked windows (none lies in the span) stay.

By the counts of the cover note the branch would pass: in what is left of 2023 two of 81 other days and none of 35 payment days have no price, in all 7 of 608 and 0 of 273. That was known when this was written.

**A stop is no fault to be mended. It ends this plan, and with it the question: the rule stays unread on these years, and there is no third attempt.** The program writes a mark and refuses from then on.

**A warning of the writer.** In the twelve open months the ticks hold not one minute that the bars lack: the source seems to build its bars from these very ticks. So the missing hours may be missing in the ticks as well, and the branch is the likelier way.

**The load is closed or it does not count.** A refusal, a captcha, a login, or a month that cannot be had ends the load and the read. Only a broken connection may be taken up again, until the read has begun. `read` refuses without the closing note; once the read has begun nothing is loaded any more.

## 8. Order of the read

1. Program `r11_now2.py`, which runs a copy of the unchanged `r11_now.py` with the changes above; settings [`ef_gotobi_fix_now2.yaml`](../../../../config/research/ef_gotobi_fix_now2.yaml). **Proof, done:** 2015 to 2021 gives the read again, figure for figure; on invented files with the holes of 2023 and 2024 it fills, runs to a word, takes the branch when the ticks lack the hours too, and stops with the name of the check when holes lie elsewhere or the ticks are other quotes.
2. The head approves the request, commits, freezes, and enters the read in `locked_reads.csv`. The program refuses without freeze and row, with any changed file, and a second time.
3. The reader, an `rc-checker` without a part in the round or in the two reads before, writes his own program from sections 2, 3 and 7, tries it on 2015 to 2021 and on the invented files of `r11_now2_test.py`, and writes down its SHA-256. Then `load`, after which he writes down the SHA-256 of the seven tick files. Then ours, once: `read`. Then his, unchanged.
4. If his word is another one, the weaker word stands until the difference is explained (from below: GONE, WEAKER, STILL ALIVE).
5. A fault that stops the program before any figure of either program was shown may be mended, in `r11_now2.py` and its tests alone: the head writes fault, change and commit into `results/ef_gotobi_fix_now2/repair.yaml`. After a figure nothing is changed; a fault found then is reported with both figures, and the weaker word stands. If his program breaks on the new files after ours has shown figures, our word is given with "not confirmed", and P6 is not met. The same holds if his program takes the other way or stops where ours goes on; the cause is then looked for in the counts of days.
6. November and December 2026 and later days stay unread for this rule. They are the first days of a forward watch, if there is one.

## 9. Not tested

Other hours, pairs, weekdays, calendars or filters; a stop against interventions; the spread of 2022 and later; another broker; orders larger than a small account's.
