# 5. The engineer: what construction alone can earn

31 December 2026. No return of a rule was computed. *Records* = saved figures. *Toy* = made-up numbers. *Guess* = mine.

**Short answer.** Construction creates no high return; it decides how much of one reaches the account. Fully paid, it earns the **average** of what its dollars earn: mixing calms, it does not lift. What is left: let no dollar idle, pay less tax, and choose rules by gain per paid dollar instead of by Sharpe ratio. Together 1.5 to 3 points a year.

## First, what I refuted

| Claim | Test | Result |
|---|---|---|
| Resetting wild things creates money | *Toy:* half in a thing swinging 65% a year, half in a calm one, ten years, both with the same average return | Average wealth 2.50 with the yearly reset, 2.52 without; middle result 1.37 against 1.47, the calm one alone 2.22. A gain needs the wild thing to *grow* as fast too: a forecast. Chambers 2014 and Hayley 2015 agree (search summaries) |
| Stops and payoff shapes earn | *Toy:* a fair walk of 60 days, stop at 3% | Wins fall from 50% to 21% of cases, the average stays zero. Our books lost 3.9 and 4.6 points a year by tight stops (`risk_layer`) |

## Method 1: the dollar works in shifts

**1. Idea.** Many rules need their money only part of the time; their stake sleeps for the rest. Let every dollar live in a base (half Nasdaq-100, half gold) and be called out only while a rule needs it, fully paid, then sent back. Without a loan this is the only way in which returns of rules *add* instead of averaging. So choose rules by **gain per bound dollar and year**, against what the base earns meanwhile.

*Records,* gain above bills:

| Rule | Money bound | Per bound dollar, building / later years | Reckoned with |
|---|---|---|---|
| Coin trend | 26% | 53% / 43% | 24% (the skeptic's 6.2% on a stake, `cross_asset-r05`) |
| Index after a weak day (`index_reversal_live`) | 9 to 14% | 50% / 41% | 20% |
| Coin ranking | 91% | 20% / 24% | 5.5% |
| Six premia | 83% | 6% / 5% | 3% |
| American demand | 92 to 100% | 18% / 14% | 1.3% |

So the coin ranking earns about what I expect of a share fund (5% above bills, *guess*). It deserves a stake for its independence, not its height, and only if its margin earns interest: our coin tests let idle money earn nothing, bills pay 4.3%.

**2. New?** Nearest: `dip_overlay` and `cross_asset-r05` (both by loan), `multi_premium`, `audit_combinations` (stakes side by side). I found no entry that ranks rules by gain per bound dollar or lets them take turns.

**3. Money, on 25,000 dollars.** Base: 8% a year (*guess:* bills 4.3, premium 3, reset 0.7) = 2,000.
- Trend on a stake of 10,000: 2,600 bound on average, earning 24% in all instead of 8%: **+416**.
- Weak-day rule paid from the gold half: 12,500 x 14% of the time x 19 points: **+333**.
- Extra switching (*guess*): -100.
- Sum: **+650, or 2.6 points**; if both rules are worth half, 0.6.

The trend's 10,000 alone: 620 a year with sleeping money, 938 with interest, 1,212 in shifts. **The idle money is worth as much as the signal.**

Worst: the base lost 34% since 2004, 48% in the years before; the trend stake 17% (7% of the account). Reckon with 40 to 50%. If the exchange fails, up to 6,800 dollars are gone.

Left out at this size: the ranking (needs a stake of about 25,000 by itself), American demand (fading), both momentum books (the index's money, no addition). Treasury tokens as margin seem open to large clients only.

**4. Killer tonight.** Counting only, from saved positions, 2021 to 2024: for each hour, how much money the two rules ask for, how often both ask at once, how many moves, how many calls come while New York is closed. Then the bill.
**Dead if** the lead after moves is under 1.5 points, or more than a quarter of the trend's calls find no free dollar.

**5. Against it.** The weak-day rule is thin: alpha t 0.7 and 1.3, wrong sign on the DAX, and without its ten best days it lost. It may be nothing but more shares; the fair comparison is a base with 7 points more index. Then only the trend remains: about 1.5 points, on two later years. Gain per bound dollar also flatters rare rules: few days, much luck. And the owner wants stakes that share nothing; here they share the *waiting time*, never a position. He must say whether that is allowed.

## Method 2: twelve yearly tranches, set by the tax clock

**1. Idea.** A private person in Germany pays 26.4% on trading gains each year, about 18.5% on a share fund and only when it is sold, and nothing on gold held for more than a year. Cut the base into twelve parts, one per month, and reset each only after 366 days: no single day decides, gold gains stay untaxed, and fund sales use the free 1,000 euros a year. It earns without a forecast because the state treats equal gains differently.

**2. New?** `ndx_gold_mix` *averaged* twelve reset months to measure; nobody holds them as twelve parts. `audit_rebalance_day_luck`: one day decides 0.2 to 0.6 of Sharpe ratio. I found no record that computes a private person's tax.

**3. Money.** *Toy,* 25,000 euros, 20 years, fund 9% and gold 6% a year with real swings, same gains before tax:

| | Middle result | A year |
|---|---|---|
| No tax | 90,700 | 6.7% |
| Everything taxed each year (active trading) | 69,700 | 5.3% |
| Yearly tranches | 85,100 | 6.3% |

**About 1 point a year, 15,000 euros in the end**; honest half: 0.5 points. Advance tax on funds, church tax and spreads are left out.

For the desk it is a **hurdle**: at steady gains, a rule that trades weekly must make 9.5% before tax to equal 8% in tranches, 12.3% to equal 10%. Worst loss: that of the base.

**4. Killer tonight.** Take the saved yearly trades of the twelve cells of `ndx_gold_mix`, keep a ledger of lots (first in, first out), and compute *tax only*. **Dead if** the saving against yearly taxation is under 0.5 points, or if first-in-first-out forces gold younger than a year to be sold in more than one reset of ten.

**5. Against it.** It is thrift, no strategy, and it bites method 1: gold called to work loses its year. Hence a separate purse.
Laws change: a draft of 30 September 2026 ends the tax-free year for coins bought after 31 December 2026; it is not passed, and gold is not in it (CMS law firm). So I build on gold, not coins. Arithmetic, not tax advice.

## Method 3: judge the lot, not the rule, and stake equally

**1. Idea.** Two later years cannot prove a rule worth 0.5: our gate in its strictest form lets such a rule through in 16 of 100 cases (`bench_calibration`). So keep an estimate for every rule, pulled strongly towards zero and revised monthly by a fixed formula, hold the best five at **equal** stakes, and judge only the lot. It adapts itself.

**2. New?** `audit_combinations` mixed what existed. Here the *admission* is replaced.

**3. Money.** *Toy,* 30 rules, true worth spread like ours: the gate holds about 3 rules, the best five by estimate earn **the same per paid dollar** (6.3% against 6.3%) with a quarter less swing (6.5 against 8.5). So calm, not height. On 25,000 dollars half of that: 3% above the yardstick, about 750 dollars; worst loss 15 to 20% (*guess*).

**4. Killer: half done already, and it hurts.** *Records,* 65 rules:

| Rules | Later edge over the yardstick per unit of swing (90% range) | Above zero |
|---|---|---|
| 35 that looked good when built (above 0.2) | 0.24 (0.06 to 0.40) | 80% |
| 30 of these that are not Passed | 0.13 (-0.05 to 0.29) | 77% |
| 23 of these, without near copies and star-stock books | **0.04 (-0.19 to 0.23)** | 70% |

**On average the rejected rules are worth nothing we can show.** The last row leaves out seven records I picked by hand, with their results in view. Two collapses (`ma_gmx_follow`, the auction short) eat many small gains. Among the 23, how good a rule looked when built says nothing about later (correlation -0.10): **never size by past result.**
Left to test: does the estimate, made from what was known then, pick later winners among the 35 better than a coin toss? **Dead if not.**

**5. Against it.** The table above. Many later years were partly known, the records are a selected set, and a lot worth 0.5 needs some 25 years of proof too.

## Which mixture, then

- **25,000:** two thirds in twelve yearly tranches of Nasdaq and gold, one third as the purse of the shifts (trend first, weak-day rule on trial). At that size the lead of method 1 shrinks to about 1 to 1.5 points, plus 0.5 to 1 from tax.
- **100,000:** the same, with a quarter for the coin ranking, if its margin earns interest.

**My order: 1, 2, 3.** Method 2 is the surest, method 1 the only one that can grow: each further rule that is rarely active but strong per bound dollar *adds*. **Tonight: the count of method 1.**

Sources: [CMS on the coin draft](https://cms.law/de/deu/publication/2027-themen-die-sie-bewegen-werden/haltefrist-fuer-kryptowerte-vor-dem-aus) (read); search summaries only: tax on funds and gold, tokens, [Chambers 2014](https://www.hec.ca/finance/Fichier/Chambers2014.pdf), Hayley 2015. Our figures: `quantdesk.passed.records()`, `tearsheet.json` of the records.
