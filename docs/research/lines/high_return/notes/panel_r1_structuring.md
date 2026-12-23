# Panel round 1: derivatives and structuring specialist (23 Dec 2026)

No backtest. "(mine)" marks my sums on the notes' figures and on contract specifications. Checked on the web
(search excerpts only): XSP and XND are European, cash-settled, USD 100 a point on a tenth of the S&P 500 and a
hundredth of the Nasdaq-100 (Cboe, Nasdaq). At the notes' index levels one contract is about EUR 68,600 (XSP) and
26,100 (XND) (mine).

**Standpoint.** Structure changes the shape and cost of exposure. It adds no return. For an overlay of 0.3 to 0.45
times, the instruments differ by under one point of the account a year, and the call is the dearest. Choose on
shape: floor, reset, margin, fit.

## 1. Votes

| Id | Vote | Reason |
|---|---|---|
| A1 | BOOK | The stock book the owner asked for; no return claim. |
| A2 | TEST | Only the rank correlation is decidable; expect 0% to 1.5%. |
| A3 | TEST | Step one only: the published deciles, free, with dead firms. |
| A4 | REJECT | 0% expected; it spends trials. |
| A5 | PARK | No prices of dead names. Reopen with Bloomberg. |
| A6 | PARK | Close to `mom_div`; use it as the board's comparator. |
| B1 | BOOK | The yardstick, now measured per instrument. |
| B2 | TEST | Loss shape is decidable. Never through options: each switch pays the spread. |
| B3 | TEST | As an overlay of at most 0.45 times, not 1.5 times with 46% premium. First read live spreads. |
| B4 | PARK | Futures margin needs free cash, so the book is no collateral; tax takes the 0.6 to 1.9 points. |
| C1 | BOOK | 5% of the account, unlevered. Loss stops at the sleeve. |
| C2 | PARK | Best risk-adjusted figure in the dossier; retail access unverified. |
| D1 | BOOK | Section 3. |

## 2. Structures and limits

Job: about 0.35 times index exposure over a fully paid stock book (A1, B1, D1).

| Account | Structure | Cost above risk-free, % of account a year (mine) | At risk | Loss stops |
|---|---|---|---|---|
| EUR 50,000 | 1 XND call, 12 to 18 months, strike near 75% of the index: premium about EUR 6,900, exposure about EUR 22,700 (0.45x). Fallback: 2x UCITS fund | call 0.3 to 0.75; fund 0.2 to 0.35 | 14% premium | At the premium; fund: at the holding |
| EUR 150,000 | 2 XND calls (EUR 13,800; 0.30x) or 1 XSP call (EUR 18,100; 0.40x) | 0.3 to 0.75 | 9% to 12% | At the premium |
| EUR 500,000 | 7 XND calls (EUR 48,200; 0.32x). Cheaper: 3 MNQ futures (EUR 156,000; 0.31x) with EUR 62,000 free cash | calls 0.3 to 0.75; futures 0.2 to 0.3 | 10% premium, or the cash | Futures: closed out after a fall of about 32% |

Sums. Premium = exposure / 3.3 (embedded leverage, options note). Call: 0.3% to 0.7% on the strike (0.30 of the
account) is 0.09 to 0.21; a spread I assume at 2% to 5% of an 11% premium, once a year, is 0.22 to 0.55. Fund: 0.6%
fee plus an assumed swap spread of 0.3% to 0.8%, on a 24% holding. Futures: roll 0.4% to 0.8% times 0.31, plus 0.06
cash drag. Tax adds about 0.2 points to calls and futures against a fund with partial exemption
(0.35 x 8% x 26.4% x 30%), plus lost deferral.

What each gives. The call: a loss known at purchase, no daily reset, no margin. For the same total exposure the
fund needs 24% of the account and cuts the board from 80% to 67%. The fund: no expiry, no access question.
Futures: cheapest before tax, but a shortfall cannot be met from the stocks, and one MNQ is 1.04 times a
EUR 50,000 account. Box loan or synthetic long: no. A short leg removes the floor and brings margin.

Limits I would adopt:
- Equity exposure at most 1.5 times, options counted at notional. Gross at most 1.6 times with non-equity sleeves
  (the stacking note's second cap).
- Premium at risk at most 15% of the account per option life and 25% in any 24 months. Not 45%: that is half the
  account gone on a 30% fall, and again the next year.
- Only bought, listed, European index calls: 12 months or more, delta 0.8 or more, rolled with 6 months left.
  No short option, no single-stock option, no issuer paper.
- A lost premium is replaced only at a scheduled roll date, and only if the index's 12-month return is positive.
- Futures only from EUR 150,000, with free cash of 40% of notional.

## 3. Best single book

Weights fixed in advance: leaders board 80% (ten names, fully paid); index calls 11% (0.40 notional, 0.35 delta);
crypto trend 5%; money-market fund 4%. Notional equity 1.20, gross 1.25, beta about 1.39 (0.80 x 1.31 + 0.35).

Expected return (mine; T-bills 4%, index excess 5% to 7%, my haircut of the 7.6% in the options note):
1.39 x 6 = 8.3, less overlay cost 0.5, plus crypto 0.3 (5% x 6 points) = 8.1 over T-bills. About 12% a year before
tax, range 10.3% to 14.0%, against 10% for the index. The two extra points are exposure. No skill is assumed.

Worst loss (mine):
- One bear market inside one option life: board -45% on record (-36.0), premium (-11.0), crypto -15% (-0.8):
  about **-48%**.
- One day, index -20%: stocks -21, call about -7, crypto gap -2.5: about -30%.
- A repeat of 2000 to 2002: stocks 80 to 14, one premium lost and not replaced, cash 4, crypto 4: about **-78%**,
  against about -90% for constant 1.3 times. Without the replacement rule: three premiums, about -88%.

The floor is under the overlay only. Most of the loss sits in the ten stocks. A floor there belongs to the risk
framework.

Unproven: spreads on these calls; access to XND or XSP for a German retail client; the longest listed expiry; the
replacement rule (a timing rule, untested); every tax line; any edge of the board.

## 4. How many proposals

Proven high-return engines: none. Proposals whose engine is not a leveraged fund, and that I believe in: four. A1
with the call overlay (market exposure plus a momentum tilt), A2 (test of a small effect), A3 step one, C1. Each
adds 0 to 3 points at most. B3 is a tool, not a fifth engine.

## 5. Where I expect to disagree most

With the return-seeking portfolio manager. He will read the floor as room for more: 1.5 to 2 times through calls,
or calls on the leaders. I say the floor holds per option life, the premium cap binds before the exposure cap, and
calls on momentum stocks are the dearest leverage in the notes. The practitioner will prefer the 2x fund; at
EUR 50,000 I can live with that.
