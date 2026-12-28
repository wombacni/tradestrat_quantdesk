# Volatility and markets with few large participants: what was looked at

28 December 2026, on the owner's request. A second agent searched for ideas and data, the lead tested the first one. Development years only; the Deribit index from 2025 on is unread.

## Selling volatility on Bitcoin and Ether, at a measured cost

A 30-day straddle at the money, a thirtieth sold each day, hedged once a day with the perpetual (`scripts/research/coin_premia/straddle_screen.py`, settings `straddle` in `config/research/coin_premia.yaml`). March 2021 to 2024, after costs:

| Volatility at the money below the index | Bitcoin | Ether | **Both** (t) | Both before costs |
|---|---|---|---|---|
| **2.7 and 2.6 points** (Deribit trades, three days of December 2024) | 1.13 | 0.43 | **0.83** (1.8) | 1.20 |
| 3.8 and 5.5 points (Binance option files, 19 days of 2023) | 0.88 | -0.13 | 0.38 (0.8) | 0.74 |
| none (sold at the index; cannot be done) | 1.76 | 0.93 | 1.44 (3.1) | 1.81 |

- **The bar set before the run was 0.8 with t above 2. Missed on t, so 2025 and 2026 stay closed.** Bitcoin alone passes (t 2.4), but picking it now would be hindsight.
- By year, both: 2.0, 1.3, 0.3, 0.1. The premium shrank. Selling only when it looked rich did worse (0.68).
- Worst day 12 standard deviations, largest loss 17% at 15% volatility.
- No link with the coin trend or American demand (0.05, -0.05 by day).
- **Everything hangs on the price at which one can sell.** Two to three points decide between 1.4 and 0.4, and they were measured on three days. Total cost was 1.5 points. The agent's "about 1 point to enter" leaves out the daily hedge.
- Simplifications: one volatility for all strikes, a flat curve, no margin calls, funding of the hedge left out.

## The agent's list

| Idea | State |
|---|---|
| Options on smaller coins (SOL, XRP, BNB): fewer professionals, spreads 4 to 8 times those of Bitcoin | No usable history: Deribit's public trades go back to about November 2024, Binance's files cover May to October 2023. Later the same day: plan `coin_options` tests them on Deribit's trades of 2025 and 2026 |
| Prediction markets (Kalshi, Polymarket): longshots too dear; temperature markets against a weather forecast; coin contracts against option prices | The best fit for "calculable, few large players". **Not tested, and not possible with Kalshi's interface:** its developer agreement (v1.1, read on 28 December) allows members' own trading only and forbids collecting or storing data for anything else. The agent and the lead had made a few dozen test calls before it was read; the samples were deleted. The German gambling authority said on 13 August 2026, by a press report, that taking part from Germany is not allowed and may be punishable |
| Weekend and very short options | Needs quotes; the free Tardis files are used up for about 30 days |
| Warrants, turbos, certificates | The margin is the issuer's; a buyer pays it |
| Options against perpetuals, parity, calendars | 1 to 2 points of spread and fast arbitrage |
| Liquidation cascades, weekends, hours, low against high volatility coins, US volatility | Tested before: `crypto_map`, `search_crypto_other`, `coin_neutral`, `VO01` to `VO11` |
| Leveraged against inverse funds, both sold short | No history of borrow fees |

Evidence on longshots: Bürgi, Deng, Whelan (2026), Kalshi 2021 to April 2025, after fees: contracts under 10 cents lose more than 60% of the stake; even patient sellers lost 9.6% on average (read by the agent).
