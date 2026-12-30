# The skeptic: masters-r05, cost rule version 1 and fade of `intraday_band`

30 December 2026. [C] computed by me, [R] read, [S] suspected. Scripts in `/private/tmp/claude-501/s/873273256953/scratchpad/masters5/skeptic`: `fade.py`, `forms.py`, `cost.py`, `oneday.py` (one session of minute bars, to follow one trade; the rule was not run). "Before", "after": the cut of 1 May 2024. SR: ratio over T-bills. All forms and charges below are saved rows or arithmetic on them, made as checks. None is a proposal.

## Words

- **Cost rule: stands with repairs** (1 to 5 below). It is a new estimate made after the result was seen, not the repair of a mistake.
- **Fade, figures: stand.** Every figure I recomputed agrees.
- **Fade, reading: "gone since publication" is refuted as worded; it stands with the wording under "Repairs".** What holds: for the long-or-flat form no gain is visible after the cut. A break is not shown, nor that publication caused it.

## Cost rule, worst first

1. **M decides the band's word, and nothing supports M.** [C] `cost.py`, `forms.py`
   With the table on the band's own fills, bp a side (weighted by traded value):

   | | H | M = H | F | sum | commission 0.35 cents a share, extra |
   |---|---|---|---|---|---|
   | 2016-21 | 0.28 | 0.28 | 0.10 | 0.65 | 0.16 |
   | 2022-Apr 24 | 0.22 | 0.22 | 0.06 | 0.50 | 0.09 |
   | from May 24 | 0.17 | 0.17 | 0.08 | 0.41 | 0.06 |

   SPY's own SR for 2016-21 is 1.00, and A17 (P4) asks the rule not to fall below it. With M = H the band has 0.83 there (fails), with M = 0 it has 1.02 (passes; against SPY and QQQ half each, 1.11, it fails at both). In 2022-26 it has 1.12, and 0.88 at double: P3 would pass. So a guess of 0.28 bp decides P4, while SR after the cut is 0.11 to 0.20.
   M = 0.5 bp moves the sum by +0.22 (2016-21) to +0.33 (after); M = 1 bp by +0.72 to +0.83. Nothing else moves it as much.
   M also mixes two things: size (near zero for a small account [S]) and delay, which follows the speed of the market, not the spread. On 9 April 2025 SPY's 13:30 bar went from 524.02 to 525.51, 28 bp in the minute of the fill; the rule charges about 0.15 [C, `oneday.py`].
   *Settle:* measure saved fill against that minute's average price and close, at the saved fill times. Fix the statistic first; it needs the head's word, as it touches minute bars.
2. **The desk had this measurement and decided to keep 1 bp.** [R] `cost_check.md:161` ("big index funds, intraday: keep 1") and `:176` ("lower figures would not by themselves reopen a past result"). The page does not say so. The registration already had cheaper rows (0.5 bp; a per-share model, which comes to 0.55 before and 0.22 after [C]). The new sum lies between known rows, so it tells little new. At 1 bp none of the three locked falsifiers fired: Tier C came from other criteria, among them the German index. "Our cost killed a good rule" is not what the record says.
3. **Too kind for old years.** [R] line 23 gives "all years before" the cents of 2018-20. Before April 2001 US prices moved in sixteenths, so half a spread was at least about 3 cents, not 0.6 [S, from memory]. The SEC fee is open-ended before 2016 as well. Harmless for the band (2016 and 2017 cannot lie below half a cent), not for closing rules that start around 2000.
4. **The morning cell mixes 9:35 with 10:00.** [C] Mean cents 2024-26 at 10:00: SPY 1.56 (error 0.39), QQQ 2.42 (0.57); the table says 1.10 and 1.76. The band never trades at 9:35 and does 15% of its trading at 10:00. The six widest of the 540 SPY and QQQ quotes are all at 10:00. Effect on the band's sum only about 0.02 bp; on a rule that trades only at 10:00 about 0.1 a side before M doubles it.
   Quotes stand 0.02 seconds (median) before the clock. The widening before news is therefore partly in; the seconds after it are not measured.
5. **Small accounts.** [C] With the 35-cent minimum the commission is 0.49 bp a side at 10,000 dollars, 0.21 at 25,000, 0.12 from 100,000. "None in the base" is right only for a broker that charges none; the account size must stand beside it.

**Attacks that failed.** Few wild days: H rises with volatility (0.08 bp a point of daily volatility), but the band sizes down then; at its own mix H is 0.18 (SPY) and 0.24 (QQQ), as on the quote days (0.19, 0.25). Fees: up to 0.12 bp a side, dates plausible, not checked at the source.
**Too harsh:** full H although a buyer after a rise often fills on the ask already (at most H, 0.17 to 0.28), and H + M at the close, 18% of the band's trading, where an auction pays no spread. Both unmeasured.

## Fade, worst first

1. **No break is shown.** [C] `fade.py`. SR 1.62 before, 0.35 after: difference 1.27, error 0.71, z 1.78 (two-sided chance 0.08). If the cut is left free, the largest drop is z 2.06, at September 2025; shuffled days give as much in 41 of 100 cases.
2. **The high ratio before the cut is 2021 to April 2024.** [C] SR 0.98 in 2016-20, 2.43 from 2021 to April 2024. Against the funds at equal exposure: +0.7% a year (t 0.29) in 2016-20, +12.3% (t 3.67) in 2021-23. Against 2016-20 the drop is 0.63 with an error of 0.77: noise. The other reading fits as well: a modest rule with three great years.
3. **The published form trades both sides, and it has not lost its gain before costs.** [C] `forms.py`, saved row `long_short`: 14.8% a year (SR 1.71) before, **9.1% (1.01, t 1.62) after**. The short leg alone earned 6.1% before and 7.3% after. The fade table prints 1.01, the reading leaves it out. It is no way out: t is below 2, without the best five days SR is 0.26, at 1 bp it is 0.32, and choosing it now is a choice after the fact. But "the gain is gone since publication" is wrong for the paper's rule.
4. **"Gone" is too strong for 0.35 with an error of 0.62.** [C] 95% interval -0.92 to 1.35; gain 1.9% a year (-4.1 to 8.4). Chance of 0.35 or less if the truth were 1.0: 0.10 (normal 0.15); 0.75: 0.22; 1.2: 0.05. Less than the held funds: -0.7% a year, interval -6.6 to +5.7, so it says nothing either way.
5. **"One day is more than the whole sum" adds no evidence.** [C] True (5.43% against 4.92%), but it follows from a low ratio: at a true 0.35 it happens in 41 of 100 such stretches, at 1.0 in 9. Without best and worst day SR is 0.11. Before the cut, without its best and worst day, it is 1.66.
6. **The held row is not like for like.** [R, C] It holds close to close, nights included, at official closes; the band is out at night and sells at the last minute bar. On 9 April 2025 that bar was 543.37, the official close 548.62 (from memory; it fits the saved 10.5% of that day), 97 bp more. Say so beside the row; I made no figure with nights.

**Attacks that failed.** Cut date: it was registered as a side read on 23 December and is the end of the paper's sample. Every cut from July 2023 to January 2025 gives 0.33 to 0.68; 13 May instead of 1 May gives 0.47 (2.6% a year). Not chosen freely, though the lowest but one of the ten I tried up to January 2025.
One trade by hand: 9 April 2025, SPY bought 499.86, sold 499.07, bought 524.02, out 543.37, size 0.935: 3.478% after 1 bp, saved 3.478%. QQQ 7.285%, saved 7.285%. Nothing seen after the decision was used.
**QQQ alone, 0.71 after (t 1.15):** a choice after the fact. SPY has -0.22, the difference is within noise, and the headline is the average of the two. Not a way out.

## Figures side by side (gain % a year before cost, SR)

| | lead | mine |
|---|---|---|
| before | 8.74, 1.62 | 8.74, 1.62 |
| after | 1.89, 0.35 | 1.89, 0.35 |
| less held, before / after | 5.5 (t 2.85) / -0.7 (t -0.21) | 5.50 (2.85) / -0.70 (-0.21) |
| SR without the best day, after | -0.05 | -0.05 |
| chance at 1.2 / 1.0 | 0.049 / 0.104 | 0.048 / 0.100 (normal 0.085 / 0.147) |

## Does it matter for the round?

For the band, little: a break and a modest true ratio both leave no visible gain after the cut to pay costs from (0.6% a year, SR 0.11, at the new sum). But "no cost rule revives it" is wrong under the desk's own bar: P3 reads 2022-26 whole and would pass, and P4 hangs on M. The round must say this itself. The head's condition, "gain gone", is **not visible**, not **shown**; whether that stops the round is his call. The fade says nothing about the other index-fund rules.

## Repairs

1. Page: state `cost_check.md:161` and `:176`, the registered cheaper rows, and that the cost rule cannot raise a tier or give "Passed" on years already read.
2. M: split into size and delay; show M = 0, H, 0.5 and 1 bp in every table; no word may rest on M until delay is measured.
3. H: a cell of its own for 10:00; "not measured" before 2016, with no net figure there until spreads and fees of those years are sourced. Commission row with the account size.
4. Reading, to replace yours: "Before costs the long-or-flat band earned 8.7% a year (1.62) to April 2024, most of it from 2021 on, and 1.9% (0.35, interval -0.9 to 1.4) since. No gain is visible since publication; 2.6 years cannot tell a fade from a true ratio of about 0.75. The form with shorts, as published, had 1.01 since, also not proven. We do not go on because nothing visible is left to pay for, not because a break was shown."
5. Trial log: add this look (five saved forms, twelve cuts, nine charges), purpose "check".
