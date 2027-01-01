---
id: mo_day_timetable
title: "A timetable of fixed hours: share indices abroad sold by day, euro and franc sold before the 14:15 reference rate, Brent with the day before its settlement, on years closed by lot"
team: "research center, department momentum, round momentum-r12"
published_evidence:
  - "Krohn, Mueller, Whelan 2022/2024, Foreign exchange fixings and returns around the clock (1999 to 2019)"
  - "Knuteson 2020, arXiv 2010.01727 (share indices by night and day, to 2020)"
  - "Baltussen, Da, Lammers, Martens 2021, Hedging demand and market intraday momentum (1974 to 2020)"
role: alpha
universe: "Contracts on Nikkei 225, S&P/ASX 200, Euro Stoxx 50; EURUSD, USDCHF; Brent"
dataset: "ext/mo_minutes_ground and ext/ef_fx_minutes: one-minute bid bars of HistData.com, origin of the quotes unknown"
dev_start: 2011-01-01
dev_end: 2011-12-31
locked_start: 2012-01-01
locked_end: 2020-12-31
replication: []
benchmark: "three-month bills; beside it made-up timetables with the same markets, lengths and costs"
factors: []
headline: grid_average
grid: {}
costs: {bps: 1.8, borrow_bps: 0, financing_spread: 0.0}
cash: zero
sizing: "fixed stakes, parts of one account that never add up to more than one, fully paid, no loan, nothing put back"
falsified_if:
  - "AGAINST if the timetable makes nothing or less a year after the middle cost on 2012, 2015, 2017, 2019, 2020"
  - "NOT SHOWN if it makes more than nothing, but misses one of the four lines of section 3"
ppy: 252
lag: 1
max_tier: B
---
# mo_day_timetable: three fixed hours of the day, tested on years closed by lot

**Status.** Written on 1 January 2027; whether and at which commit it is frozen stands in `frozen.csv`. Sizes are in hundredths of a per cent (bp).
**The front matter cannot say it:** the years were divided by lot in neighbouring pairs, not by date. Learned on: 2011, 2013, 2014, 2016, 2018, 2021 (and, for the two currencies, 2000, 2002, 2004, 2007, 2009). **Tested on: 2012, 2015, 2017, 2019, 2020.** The lot was drawn and committed before the first return ([halves](../../../../config/research/mo_minutes_ground.yaml), commit acb0dfeb), and the loader refused the closed years all the time. Of them only the times of the bars were read.

## 1. What is known
[Round page](../../center/departments/momentum/rounds/momentum-r12.md): foundation (section 2), ground (3), workshop (4) with 96 looks in six steps, each planned before its figures, all in `trials.csv` (one row there holds two and is counted as one); the skeptic took 26 more on the same learning years. Learning years from 2011 on:

| Leg | bp a day before cost (t) | Cost | Who might have to trade |
|---|---|---|---|
| Nikkei sold 9:05 to 15:00 Tokyo | 3.6 (1.5) | 1.3 | **nobody known**; the pattern is published, its cause is not |
| Australia sold 10:05 to 16:00 Sydney | 3.6 (2.3) | 1.3 | the same |
| Euro Stoxx sold 9:05 to 17:30 Frankfurt | 3.3 (1.1) | 2.7 | the same |
| euro sold 11:00 to 14:15 Frankfurt | 2.5 (4.9) | 0.8 | orders for dollars at the reference rate of 14:15; but month ends and holidays showed nobody |
| franc sold, the same hours | 1.3 (2.4) | 1.0 | the same |
| Brent 14:00 to 14:30 New York with the day, after large moves only | 6.6 (3.8) | 3.2 | hedgers who must be done by the settlement; it turns back afterwards, so here the chain closes |

Together after cost 9.6% a year, swing 12.9%, ratio above bills 0.71, largest loss 13.3%; at the dearer cost 8.4%; **at double cost 0.4%, because the timetable costs 9% a year.**
**How thin that is:** the t of the whole after cost is 1.8. About 1,340 trades a year: each further bp for a round trip takes 5.4% a year. 0.95 bp more and line a is missed, 1.8 bp more and nothing is left. Two thirds of the gain come from the indices, for which no forced trader is known. Without the ten best of 1,566 days 3.1% a year are left (the best day is 24 June 2016). Brent by year before cost: 11.2, 4.4, 7.5, 14.6, 0.8 (2018), -1.4 (2021); more than half of its gain comes in the last five minutes before the settlement.

**Not blind:** papers and everybody else know these years; daily closes of these markets were read here by slower rules (`x_futures_eight_signals`, trend records). Nobody here has seen a return within the day of the closed years.
**A fault of the bid?** Looked for and not found: the cash indices fall from opening to close by nearly the same (2.9 and 2.0 against 3.6 and 2.7), and the bid does not spring back after the home close.
**Chosen in the workshop:** the hours 11:00 to 14:15 (the source's window was 8:00 to 14:15), the larger half of days for Brent, the judging of the three indices together, and which legs stay. So the figures above flatter; half of them would be usual.

## 2. The rule
- **Hours and parts:** [`mo_day_timetable.yaml`](../../../../config/research/mo_day_timetable.yaml). Each index a half of the account, euro and franc a quarter each, Brent a half. At no minute more than the whole account is in use. Fixed stakes of a fixed account, nothing put back.
- **Price:** last close of a one-minute bar at the mark, at most ten minutes old; if it is missing at entry or exit, no trade and no cost that day. Move = 10,000 times the difference of the logarithms. Monday to Friday.
- **Brent:** direction = sign of the move from 14:30 of the working day before (Friday for Monday) to 13:55; entry 14:00, exit 14:30. Only if that move is larger than the middle size of all earlier days of the closed years, from the 41st day on.
- **Clock of the files:** New York with daylight saving; from 2019 on London less five hours.
- **Euro Stoxx** has usable closed files of 2012, 2015 and 2017 only (the file of January 2019 holds Spain's index and is cut, 2020 was never there). In 2019 and 2020 its half stays empty.
- **Cost:** a round trip at today's middle cost; beside it the dearer house and twice the middle. **These are average spreads of main hours without slippage.** The entries lie five minutes after an opening and the last exit on the settlement minute of oil, where a real order may pay more. They are also costs of today: the test says what today's cost would leave of those years' moves, not what could have been earned then. No charge for the night, because nothing is held at 17:00 New York time. Idle money earns nothing.

## 3. Lines and words (2012, 2015, 2017, 2019, 2020 together)
a. after the middle cost at least **4.0% a year above three-month bills**;
b. **ratio above bills at least 0.7;**
c. above zero after the dearer cost;
d. better than 95 of 100 made-up timetables: same markets, sides, lengths, parts and costs, only the hours by lot, 20,000 draws. It asks whether the hours matter or any hour of a falling market would have done.

**Which line decides:** b. With a swing of about 13% a ratio of 0.7 needs some 9% a year above bills, as much as the learning years made with everything chosen on them. a and d are easier.

**CONFIRMED** if all four hold. **AGAINST** if it makes nothing or less after the middle cost. **NOT SHOWN** otherwise.
**What a CONFIRMED would say:** this bundle of hours earned on years nobody had looked at, for fills at today's average spread. It would not say that somebody is forced, nor which leg carries it; legs are shown, not judged. One claim, one test: the 96 looks were spent on other years.

## 4. Chances in 100 ([numbers](../../center/departments/momentum/notes/momentum-r12_chances.txt))
Days of the learning years drawn in blocks of ten, mean before cost set to a share of what the workshop saw.

| True size | After cost a year | confirmed | not shown | against |
|---|---|---|---|---|
| as in the workshop | 9.5% | 53 | 44 | 3 |
| three quarters | 5.1% | 20 | 64 | 16 |
| half | 0.7% | 4 | 51 | 44 |
| a quarter | -3.5% | 0 | 24 | 75 |
| nothing | -7.8% | 0 | 6 | 94 |

So an effect of half the size, which is the usual fate, earns nothing for a private account, and the test will say so more often than not.
Made-up prices: [output](../../center/departments/momentum/notes/momentum-r12_invented.txt).

## 5. Checked before any return; one miss stops the read
Euro and franc in each year within 3 bp of the Federal Reserve's noon rate and nearer than an hour off; each index in each year at least 0.85 correlated with its cash index by day and never more than 8% apart on a day (the Euro Stoxx file turned into Spain's index in December 2018); no more than a tenth of a year's working days without a price at entry or exit (by the times of the bars at most 5.7%; the learning year 2011 would have failed it in Australia with 19.6%).
**If one is missed,** the program writes which, computes no return, and the round ends without a word on the rule. Limits are not changed afterwards; only a fault of the program may be mended, by the head's written order.

## 6. Shown with any word, without weight
Each leg with trades, size, error and cost; each year; largest loss; double cost; without the ten best days; what one bp more takes. The currency leg in 2001, 2003, 2005, 2006, 2008, 2010. **The withheld currencies** in all closed years: pound, Norwegian and Czech crown should fall before 14:15 if Europe's orders are the cause, the New Zealand dollar should not. No withheld index, oil or metal is in the files.

**Passed (A17):** P3 asks for a ratio of 0.5 at twice the cost. The learning years give 0.0 there. So this timetable cannot be Passed at the costs measured, whatever the word is; that would need cheaper contracts (the German index costs a fifth of the Euro Stoxx) and a new test.

## 7. Order of the test
1. Program `scripts/research/center/momentum/r12_test.py`. Proof: the same path, from the files over the checks to the word, on the learning years and through the locked door, gives the workshop's figures again ([output](../../center/departments/momentum/notes/momentum-r12_proof.txt)).
2. The head freezes and enters the read in `locked_reads.csv`. The program refuses without both, if the plan is not the frozen one, if programs, settings or halves differ from the frozen commit, and a second time. Checks, word and what stands beside it are written to disk one after the other, so that a fault in the last cannot lose the first.
3. An `rc-checker` without part in the round writes his own program from sections 2, 3 and 5, tries it on the learning years, then ours runs once, then his. If the words differ, the weaker one stands until the difference is explained.
4. Nothing is changed after a figure was seen. 2022 and later are not loaded.
