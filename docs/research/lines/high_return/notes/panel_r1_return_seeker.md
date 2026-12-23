# Panel round 1: the return-seeking portfolio manager (23 Dec 2026)

No backtest was run. Figures are from the notes; "(mine)" marks my arithmetic.

**Position.** No note found a proven high-return engine. My answer is a combined book: Nasdaq exposure of 1.3,
the leaders board as stock sleeve, two sleeves outside the Nasdaq. On paper now, if the owner agrees, labelled
unproven, while tests run.

## 1. Votes

| Id | Vote | Reason |
|---|---|---|
| A1 leaders board | BOOK | The owner's model portfolio and my stock sleeve. Return undecidable; turnover and beta measurable. |
| A2 learned weights | TEST | The owner's wish, and decidable on rank correlation (t 2 to 3). The tilt enters the board only if L1 beats the composite. |
| A3 earnings book | TEST | The one engine where a small account has an edge over funds. Step one is free and includes dead firms. |
| A4 earnings gate | REJECT | Published gain is 0%. It spends trials for nothing. |
| A5 German momentum | TEST, step one only | The store's series after 2011 answer the premium question in hours. The own book waits for dead names' prices. |
| A6 index momentum rule | PARK | Best live record, but close to `mom_div` (Tier C) and below QQQ. A comparator. |
| B1 constant 1.3x | BOOK | The yardstick, and my book's exposure part. |
| B2 turning-point leverage | TEST | Round one's P1, unchanged: timing gain undecidable, must beat constant leverage. If the loss shape holds, it sets the 2x share. |
| B3 index calls | TEST | A cost measurement with little noise. It could replace the 2x fund and cap the loss. |
| B4 stack on `multi_premium` | PARK | 0.6 to 1.9 points before tax; tax takes most. I keep the container, with more volatile sleeves. |
| C1 crypto trend | BOOK | The only independent sleeve with the desk's own evidence and enough volatility (12%) to matter. |
| C2 catastrophe bonds | PARK | 7.7% a year does not lift this book. Access unverified. |
| D1 combined book | BOOK | Section 3. |

## 2. Candidates I advance

r = T-bills; e = index return above T-bills.

| Id | Expected return (source) | Exposure / known premium / claimed skill | Worst loss | Instrument | Must beat |
|---|---|---|---|---|---|
| A1 | r + 1.31e | All exposure. No net momentum evidence in large stocks after 2010. Recorded alpha 4.2 points (t 0.86), unproven | -45% on record | US stocks, fully paid | QQQ at beta 1.31; plain 12-month momentum |
| A2 | 0 to 1.5 points net over the composite (`learned_models`) | Beta 1.1. The 0 to 1.5 is claimed skill | -55% to -60% | US stocks | Equal-weight composite of the same 15 metrics |
| A3 | Small-cap return plus 0 to 3 points net (`earnings_events`) | Nearly all exposure. Premium 0 to 3. No skill | -40% to -60% | US small caps | Equal weight of the same band |
| A5 | 0 to 3 points net over equal weight (judgement) | Beta 0.9 to 1.0. Premium 0 to 3 | -60% to -65% | German shares, second broker | Equal-weight MDAX plus SDAX |
| B1 | Index + 0.3e less financing; a live 1.5x fund: +1.3 points over SPY since 1999 | All exposure | -90% in a repeat of 2000-2002; live -77% | 70% index fund, 30% 2x UCITS fund | The index |
| B3 | Index at the chosen exposure; 1.1 points cheaper than a loan at 1.5x | All exposure | 46% of capital per option life | 12 to 24 month index calls | The 2x fund after tax |
| C1 | About 10% a year on the sleeve; prior Sharpe 0.50 (0.1 to 0.9) | Mostly the coins' drift. Trend premium, faded. No skill | -15% tested; -50% on a gap | Bitcoin and Ether products on Xetra | Volatility-sized holding |

## 3. My best single book

**Rule.** Two satellites of 15% each: at that size a 60% loss of the sleeve costs the account 9%. The other 70%
is Nasdaq; its 2x share is target exposure minus one, so 30%. Fixed in advance, rebalanced in bands. Round one's
limits hold.

| Part | Weight | Exposure |
|---|---|---|
| Leaders board (A1) | 40% | 0.52 at beta 1.31 |
| Nasdaq-100 2x UCITS fund (calls if B3 passes) | 30% | 0.60 |
| Earnings book (A3); index fund until step one passes | 15% | 0.15 |
| Crypto trend (C1) | 15% | not equity; correlation 0.19 |

Notional exposure 1.30; equity beta 1.27 (mine).

**Expected return (mine).** r + 1.27e. Add 0.9 points for crypto trend (6% above T-bills on 15%), 0 to 0.45 for
earnings drift and 0 to 0.6 for the learned tilt. Subtract 0.33 for fund fee and financing at 0.5%. Result:
**index + 0.27e + 0.6 to 1.6 points**; -0.15 to +2.3 over crypto's full range. Before variance drag and tax; small
caps assumed to earn the index.

Illustrations at r = 4%, midpoint 1.1. QQQ 1999 to 2026 (10.4% a year): book 13.3%, lead 2.8 points, 1.7 of it
exposure. QQQ since 2010 (18.7%): book 23.8%, lead 5.1, 4.0 of it exposure. About 90% of the return above T-bills
is market exposure. The first case is too kind: over 1999 to 2026 the live 2x Nasdaq fund earned 8.55% a year
against QQQ's 10.44%.

**Worst loss (mine, added up).** Recorded losses: board -45%, 2x fund -64%, small caps -40% to -60%, crypto
trend -15%. Together **-45% to -48%**. A repeat of 2000-2002: the Nasdaq parts lose nearly their whole 70%, so
**-80% to -85%**, near the index's -83%; losses stop at the stakes.

**Unproven.** Any edge of the board over QQQ at equal beta. Drift net of costs. Crypto trend after its decay.
Whether the parts fall together. Tax; access.

## 4. Proposals whose engine is not a leveraged ETF

The evidence carries **four, none proven**: the board with the learned tilt (A1, A2), the earnings book (A3),
crypto trend (C1) and index calls (B3). B3 is an instrument, so strictly three engines; A5 becomes the fourth if
its check is positive. None is a high-return engine alone.

## 5. Where I expect to disagree most with the statistician

He will call a book whose return no sample can decide a 1.3x index fund with decoration. I say an undecidable
mean is no reason to withhold it. Put D1 on paper now and judge what is measurable: beta, turnover, cost, joint
drawdown. Forward months are the desk's only unseen data.
