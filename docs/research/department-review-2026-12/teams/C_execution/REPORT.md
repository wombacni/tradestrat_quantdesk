# Team C: market microstructure and execution

## Question
Are the best records implementable as tested, and is the index-ETF reversal real and tradable?

## What we did
Re-ran the frozen reversal rule (our 15:40 path matches the record's daily returns exactly), split it by decision time, year, VIX and time of day, moved the momentum rebalance day, and re-costed the DAX rule. All own numbers are exploratory, net of cost, in excess of T-bills. New variants use data to 2021 only; 50 were tried. One exception: the high/low stress run below also printed a 2016-2026 Sharpe; it is not used here. Sources per number: `figures.json`.

## Findings

**1. The 15:40 decision keeps about four fifths of the same-close result.** SPY and QQQ, 2016-2026:

| Form | Sharpe [95%] | Net per trade |
|---|---|---|
| Same close (impossible) | 1.01 [0.52, 1.52] | 38 bp |
| 15:40 decision, fill at close | 0.78 [0.36, 1.22] | 32 bp |
| Lag 1 | 0.54 [0.02, 1.15] | 21 bp |

The lead of 15:40 over lag 1 is not proven: 0.24 [-0.44, 0.86]. IBS moves by 0.12 on average in the last 20 minutes, and the entry signal differs from the official bar on 11% of symbol-days. On official-bar signal days the price falls 25 bp from 15:40 to the close, so the same-close test partly selects on that fall. On 15:40 signal days it falls 3 bp, which the close fill captures as a slightly cheaper entry.

**2. The live job is not quite the tested rule.** It decides at 15:38. In 2016-2021 the Sharpe is 0.60 at 22 minutes before the close, 0.80 at 20 and 1.41 at 12. A gap of 0.2 for two minutes shows how noisy the 0.80 record is. Decisions in the last 14 minutes all score above 1.0, but this was seen after trying 30 times.

**3. No visible decay, but weak evidence of alpha.** Four ETFs at lag 1: Sharpe 0.65 (2000-07), 0.25 (2008-21), 0.64 (2022-26). The trend per trade is flat (t 0.55). Gains cluster: 36 of 569 trades, with VIX above 30, average 288 bp; without the ten best days the 15:40 total falls from 44% to 13%. The project's own DAX replication was negative (-0.27), and the record's alpha is 1.4% a year (t 0.9).

**4. The gain does not come overnight.** On held days in 2016-2021 the 15:40 rule earned 6.6 bp overnight (all days: 5.4) and 15.8 bp in the session (all days: 2.9; standard error 5.3). Buying the close and selling the next open gives a Sharpe of 0.08. The reverse is more useful: **read the official bar after the close and trade at the next open.** That needs neither a 15:40 snapshot nor the IEX feed. Its Sharpe is 0.79 [0.00, 1.71] in 2016-2021, against 0.38 for lag 1 at the close, and 0.67 on four ETFs from 2000. Filling at 09:35 instead gives 0.83. Its alpha is not significant in 2016-2021 (t 0.4 to 0.7). The project tested next-open fills on an older version of the rule, including later years, so the holdout is not fully clean.

**5. Costs are not the problem.** Break-even is 17.5 bp a side against 2 bp charged. The official close differs from the last one-minute bar by 1.2 bp (SPY) and 1.7 bp (QQQ), with no bias on entry days. The SEC sale fee is about 0.2 bp. IWM and DIA auctions could not be measured.
- *Feed:* using only minute closes for the high and low changes 1.4% of entry flags. This is a stress test, not a test of IEX.
- *Half days and cutoff:* the clock starts the job 22 minutes before the actual close, early closes included. Alpaca rejects closing orders after 15:50; a missed window means no trade that day.
- *Size:* if closing auctions are 1% of daily volume (our assumption) and we stay below 1% of the auction, DIA binds first, at roughly USD 4 million of account equity.

**6. Momentum rotations are executable.** Turnover is 11 to 14 times a year and costs 0.6 to 0.7% a year. Rebalancing at month end -3, -1, 0, +1, +3 gives IRs of 0.61, 0.69, 0.48, 0.56, 0.64 (Nasdaq-100) and 0.44, 0.45, 0.36, 0.18, 0.17 (S&P 500), in sample. No return difference is significant after eight comparisons. This is timing luck of about ±0.1 to 0.15 IR, not proof of crowding.

**7. DAX opening range: the edge is thin and the micro future does not help.** The gross gain is 4.0 bp a trade (about 5.5 points), cost takes 29% of it, and break-even is 4.3 points a round trip. With a one-point spread and IBKR and Eurex fees, the round trip costs about 1.2 points (FDAX), 1.3 (FDXM) and 1.8 (FDXS). FDXS only solves position size. The prices tested are CFD quotes, not the future.

**8. The paper account cannot measure closing-auction shortfall.** Alpaca documents that paper orders match the current NBBO, that about 10% are partially filled at random, and that fees and dividends are not simulated. A forum reply says the unfilled part of a closing order can expire. Also, `ibs_check.csv` compares the 15:38 IEX value with the *official closing* bar. Timing alone makes entry or exit flags differ on 23% of symbol-days, so the "few percent" rule would wrongly condemn the feed.

*Already logged:* 15:38 price, high, low and IBS for the ETFs; intents; fills with time, price and slippage to the close; crossings; reconciliation.
*To add from day one:*
1. Consolidated-tape high, low and last price at the same timestamp (fetched later).
2. Bid, ask and quote time at the decision, for every symbol traded.
3. Order submit, accept and final-status times; ordered, filled and expired quantity; reject reason.
4. Official auction price and size, and the next open.
5. Target against whole-share weight.
6. Dividends and modelled fees.
7. Missed-window flag with reason.
8. The return of the same trade in the backtest.

## Verdict

| Family | Verdict | Expected net figure (our judgement) |
|---|---|---|
| Index-ETF reversal | Tradable with changes; mostly market exposure, alpha unproven | Sharpe 0.4 to 0.6 |
| Momentum rotations | Tradable as tested; edge over the index unproven | IR 0.2 to 0.3; Sharpe about 0.7 (Nasdaq-100), 0.5 (S&P 500) |
| DAX opening range | Not tradable on present evidence | Sharpe 0.3 to 0.5 on CFD prices; unknown on the future |

## Recommended next steps
1. **Reversal:** pre-register one next-open form and run it beside the 15:38 book as a shadow (1-2 days, existing data). This is the most valuable experiment.
2. **Logging:** add the fields above and fix the IBS check (1-2 days, free data).
3. **Momentum:** split the rebalance over several days to reduce timing luck. Most valuable experiment: rerun with delisted stocks included (paid data).
4. **DAX:** test the unchanged rule on FDXM one-minute bars (paid data, 2-3 days), or stop.

## Chart data
- `chart_ibs_by_year.csv`: yearly trades, net bp and Sharpe for three series; 2026 ends 11 December.
- `chart_ibs_decomp.csv`: the three forms by window.
- `chart_ibs_decision_minute.csv`: Sharpe by decision time, 2016-2021.
- `chart_mom_offset.csv`: rebalance-day offsets, to 2021.

## Sources
[Alpaca paper trading](https://docs.alpaca.markets/docs/paper-trading), [Alpaca orders](https://docs.alpaca.markets/us/docs/orders-at-alpaca), [Alpaca forum](https://forum.alpaca.markets/t/paper-moc-orders-partially-fill-remainder-expires-same-setup-on-live-works/19155), [Eurex FDXS](https://www.eurex.com/ex-en/markets/idx/dax/Micro-DAX-Futures-2615490), [IBKR futures fees](https://www.interactivebrokers.co.uk/en/pricing/commissions-futures-europe.php), [SEC fee advisory](https://www.sec.gov/rules-regulations/fee-rate-advisories/2026-2).
