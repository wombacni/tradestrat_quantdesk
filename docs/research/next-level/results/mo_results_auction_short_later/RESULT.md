# Bad results sold short at the opening: it lost 18% a year in the years nobody had read

**From 2022 to 2026 the rule lost 18.1% a year, with a largest loss of 64%. SPY, the fund on the S&P 500, gained 9.8% a year.** The word fixed beforehand is **AGAINST: the rule does not carry over to 2022 to 2026, and the account lost money.** The question is closed.

**In plain words.** Shares that fell before the bell on bad results, with heavy trading, were sold short at the opening and bought back at the close. In 2017 to 2021 they went on falling and that paid. In the five years after they did not: from the opening to the close they did slightly better than shares like them, and costs came on top.

## Money, both spans side by side

| Account of 25,000 dollars, fully paid, after costs | 2017 to 2021 (chose the rule) | **2022 to 2026 (the judge)** |
|---|---|---|
| **A year** | +11.8% | **-18.1%** |
| **Largest loss** | -29% | **-64%** |
| Worst day | -3.5% | -8.0% |
| At twice the cost, a year | +9.0% | -21.4% |
| SPY, held: a year; largest loss | +18.3%; -34% | +9.8%; -25% |
| 25,000 dollars became | 43,300 | **9,300** |
| Money at work, average day | 14% | 23% |

| Year | 2017 | 2018 | 2019 | 2020 | 2021 | **2022** | **2023** | **2024** | **2025** | **2026** |
|---|---|---|---|---|---|---|---|---|---|---|
| Account, % | 24 | 8 | -20 | 43 | 13 | **-15** | **-24** | **-10** | **2** | **-37** |
| SPY, % | 20 | -5 | 31 | 18 | 29 | -18 | 26 | 25 | 18 | 4 |

2026 to 11 December. No fee for borrowing the shares is in it; with one the loss would be larger.

## The rule

A share of the S&P 500, 400, 600 or the Nasdaq-100 has results out since the last close, stands at 9:27 at least 0.75 of its usual daily move lower, and more than 2% of a usual day's trading has been done before the bell. It is sold short in the opening auction and bought back in the closing auction of the same day. A place is a tenth of the account, less on days with more than ten cases.
Plan [`mo_results_auction_short_later`](../../prereg/mo_results_auction_short_later.md), frozen and released before the read (`04025c74`). Read once, on 31 December 2026, on the owner's order; the years 2017 to 2021 had stopped the rule by a narrow miss (`mo_results_auction_short`).

## The claim

Lead of the short sale over like shares, hundredths of a per cent (bp) a case:

| | 2017 to 2021 | **2022 to 2026** |
|---|---|---|
| Cases; days | 1,702; 737 | 2,981; 859 |
| **After cost, every case the same weight** (error) | 32.1 (13.5) | **-30.3** (11.9) |
| **After cost, every day the same weight** (error) | 26.5 (14.8) | **-41.7** (14.6) |
| Before cost and before the deduction below | 39 and 34 | -9.5 and -20.8 |

**It does not hang on a choice of ours.** From 2022 on the official opening price is stored only for the Nasdaq-100; for the other shares a stand-in was used and 20 bp (New York) or 11 bp (Nasdaq) taken off, because it had flattered the rule by 13.6 and 6.7 bp in the years before. Without that deduction the lead is still -16.7 and -28.1, without any cost at all below zero as well. The account lost in four of five years.

None of the conditions for a paper depot that a figure can answer is met.

## What must not be read into it

- **"Then buy such shares at the opening."** 9 to 21 bp before cost, seen on the very years that judged the rule. That is no find and may not be taken from here.
- **"It worked and has faded."** Or it was luck from the start: the rule was the best of about 55 looks, and 2020 alone made most of its gain. Which of the two cannot be told.
- **"2025 was positive again."** One year of five, +2%.
- *Large companies alone* were not looked at and are not printed.

## How far to trust it

- **Recomputed** by a second person with own code: -30.3 and -41.7, -18.1% a year, largest loss 64.1%, the same to the last digit; the direction was checked by hand on 20 cases. He was not fully blind: he had seen the word, but no figure, in a commit's title.
- **Limits.** The opening price is a stand-in for four cases in five. Whether the shares could be borrowed is not known. The lists of the S&P 400 and 600 end in June 2026 and were carried on. About 7% of results are in no source in time.

Figures: [`result.json`](result.json). [Output of the read](../../../center/departments/momentum/notes/momentum-r10_read.txt), [recomputation](../../../center/departments/momentum/notes/momentum-r10_recheck.md), [round page](../../../center/departments/momentum/rounds/momentum-r10.md), [the skeptic before the read](../../../center/departments/momentum/notes/momentum-r10_skeptic.md).
