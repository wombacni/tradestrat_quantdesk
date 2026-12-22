# tsy_eom: Tier C, falsified

**Holding US Treasuries for the last 2 to 5 sessions of each month earned money after costs in both US periods, but the frozen rule did not pass abroad, and it shows nothing in the US before 1990.**
The pre-registration said that a pooled t below 1.5 on four non-US bond futures ends the candidate. It is 1.15 (falsifier 1). No paper test.

Excess over T-bills, net of costs, average over all 8 cells (k = 2, 3, 4, 5; IEF at 100%, TLT at 50% of the account), 95% intervals:

| Period or set | Sharpe | At double cost | Return | t |
|---|---|---|---|---|
| Development, Aug 2002 to 2018 | 0.71 (0.26 to 1.16) | 0.41 | 1.65% a year | 3.1 |
| Locked, 2019 to 18 Dec 2026 (public result for IEF was known before) | 0.44 (-0.15 to 1.04) | 0.13 | 1.03% a year | 1.4 |
| **Gilt, Canada, Japan, Switzerland futures, 1984 to Mar 2024** | **0.18 (-0.14 to 0.48)** | -0.29 | 0.047% a month | **1.15** |
| US 10- and 20-year futures, Jul 1979 to 1989 | 0.08 (-0.60 to 0.78) | -0.02 | 0.026% a month | 0.23 |

The futures rows are scaled to 10% volatility while invested, so their returns do not compare with the ETF rows; the Sharpe ratios and t values do.

## What decided it

- **Falsifier 1, met.** Net mean 0.047% a month over 480 months, t 1.15; needed 1.5.
- **Falsifier 2, not met.** Mean window in the locked period +0.086% above T-bills (t 1.42, 56% of 95 windows positive).
- **Falsifier 3, not met.** Mean day inside the window against all other days: IEF 7.0 against 1.0 bp, TLT 12.4 against 1.1 bp in development; IEF 6.5 against -0.8 bp, TLT 7.6 against -2.0 bp in the locked period.
- The tier program alone, which does not know the falsifiers, gives **B** (with and without the overfitting gate; only criterion 6 fails). The body of the frozen text says "If only the US shows it, the claim falls back
  to Tier B at most". Ruling C14, made after the read and therefore strict: the falsifier counts, Tier C.

## The Swiss contract, for information only

These figures were fixed as information before the read (C1) and change nothing.

| Futures market | Months | Net: % a month, t | Before costs: % a month, t | Cost, % a month |
|---|---|---|---|---|
| UK gilt | 479 | 0.18, 3.8 | 0.20, 4.1 | 0.01 |
| Canada 10 years | 357 | 0.25, 4.9 | 0.27, 5.4 | 0.02 |
| Japan 10 years | 253 | 0.05, 0.8 | 0.09, 1.4 | 0.03 |
| Switzerland (CH10) | 249 | -0.66, -9.8 | 0.17, 2.9 | **0.83** |
| All four | 480 | 0.05, 1.15 | 0.17, 4.2 | 0.12 |
| Without Switzerland | 480 | 0.15, 3.6 | | |

Is a cost of 0.25 points a side plausible for the Swiss contract? **Probably too high, but not shown.**
- Eurex: smallest price step 0.01 points, 10 CHF a contract of 100,000 CHF ([contract page](https://www.eurex.com/ex-en/markets/int/long-term-interest-rates/fix/government-bonds/CONF-Futures-137442)). So 0.25 is 25 steps a side, 250 CHF.
- The source defines slippage as half the bid-ask spread in price points ([pysystemtrade documentation](https://github.com/pst-group/pysystemtrade/blob/master/docs/backtesting.md), section Costs). 0.25 would therefore mean a quoted spread of 0.50 points, about 0.3% of the price.
  Its values for the other 10-year contracts here are 0.005 to 0.006, that is one step between bid and ask; for the thin Spanish contract 0.047.
- We found no published figure for the spread of this contract: the Eurex page names a maximum market-maker spread but shows no value. A thin order book at the sampling time could explain a wide quote. The number stays unverified, and no other cost was tried.

## The nine criteria (tier program)

| | Criterion | Result |
|---|---|---|
| 1 | Reason and older evidence | yes |
| 2 | Net interval above zero, double cost | yes: 0.26 to 1.16; 0.41 at double cost |
| 3 | Adds something | yes: alpha 1.1% a year against IEF at the same average exposure (t 2.3). With SPY and T-bills: Sharpe +0.44 (0.12 to 0.73), but that mix is 87% this strategy |
| 4 | Trial count | deflated Sharpe 0.96 on 11 own trials (needed 0.95); overfitting probability 0.15, reported only |
| 5 | Locked period | yes: 0.44 against 0.71 |
| 6 | Replication | **no**: t 1.15 and 0.23, needed 1.5 |
| 7 | Plateau, concentration | all 8 cells positive; largest year 19%; without the best 10 days 16% instead of 31% in total |
| 8 | Tradable | yes: whole shares at 100,000 USD give the same Sharpe (0.72), no order rounds to zero |
| 9 | Blind re-implementation | identical: correlation 1.0000, Sharpe gap 0.000 |

## All cells

| | IEF k=2 | k=3 | k=4 | k=5 | TLT k=2 | k=3 | k=4 | k=5 |
|---|---|---|---|---|---|---|---|---|
| Development | 0.53 | 0.54 | 0.46 | 0.51 | 0.92 | 0.85 | 0.69 | 0.71 |
| Development, double cost | -0.10 | 0.04 | 0.03 | 0.11 | 0.81 | 0.76 | 0.60 | 0.64 |
| Locked | 0.16 | 0.44 | 0.37 | 0.49 | 0.31 | 0.41 | 0.34 | 0.50 |

- Development years: 14 of 17 above T-bills. Locked years: 7 of 8; 2026 is -1.75%.
- Largest loss: -6.6% in development, -3.4% in the locked period. Money is invested on 24% of the days, 12.5% on average.
- Break-even cost: 3.3 times the assumed one. IEF at 2 bp instead of 5 bp (labelled sensitivity): Sharpe 0.87 in development.
- Smallest Sharpe the development sample could detect: 0.65. A9 p-value: 0.0003 (alpha 1.8% a year against SPY, t 3.4). Against SPY and IEF together: 1.1% a year, t 2.3.
- With all 991 trials of the programme counted, the deflated Sharpe is 0.00.
- Daily correlation, development and locked: SPY -0.17 and 0.00, IEF 0.42 and 0.39, the six paper books -0.13 to -0.08 and 0.00 to 0.03.
- With `stockbond_flow` (test 5, development): correlation -0.04, and -0.07 with its calendar leg. Half and half gives a Sharpe of 0.43, less than this rule alone.

## Judgement

The US effect after 2002 looks real: every cell is positive in both periods, days inside the window beat the other days, and the size agrees with the paper. Two things speak against trading it on this evidence. The gain is small, about 1% a year on the full account in
recent years, and at double cost almost gone. And the test that was new to us failed. Gilts and Canada passed clearly on their own, so a cost assumption for one thin contract had a large part in the verdict; that can be said, but not used, because the rule for costs was fixed
before and the same data cannot test it twice. An honest second chance needs new data: live months from 2027 on, or other bond markets nobody here has loaded.

## Limits and bugs

- Futures prices are the last intraday sample of the day, not the settlement. 12 of 1,350 market-months were skipped under the data rules (holiday gaps, holes, one after the end of the set).
- The locked period was not blind: a public IEF result for 2019 to 2026 had been read before.
- October 2012 (storm closure) uses the planned calendar, ruling C8. The first version would have used the closure before it was known; found before any run.
- Two of our own tests failed after that change and were repaired before the run. No bug was found after a result was seen. `quantdesk/feeds/calendar.py` treats 19 June as a holiday before 2022 too; it moves no order here.
- IEF has a few distributions in 2003 and 2007 that look slightly off, all outside the windows. They touch only the comparison with other days.

Files: `dev.json`, `locked.json`, `replication_*.json`, `result.json`. Code: `scripts/nl/tests_tsy_eom`, `scripts/nl/reimpl_tsy_eom`, `scripts/nl/finish_t1`. Daily paths stay outside git (amendment A10).
