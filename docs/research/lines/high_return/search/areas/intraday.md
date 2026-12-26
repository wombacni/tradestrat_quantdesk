# Area `intraday`: minutes to a few days in US funds and liquid stocks

## Plan written BEFORE any figure was looked at (26 Dec 2026, 13:50)

Variants are fixed here. T = clock time New York. "sd" = the fund's own standard deviation of that quantity over the
20 earlier sessions. Signals use prices known at T; fills are the close of the minute that starts at T.

| prior | id | idea | variants fixed before looking |
|---|---|---|---|
| 1 | IN01 | Weak-day reversal at 15:40 on 18 funds the desk has never tested with a 15:40 price (sectors, IWM, DIA, MDY, countries) | A: IBS at 15:40 < 0.2, buy at the close, sell at the next close; B: hold until IBS > 0.5, at most 5 days; C: A only where the fund also trailed SPY that day |
| 2 | IN02 | Index held, but out for a night and a day after an intraday break (less drawdown at a similar return) | QQQ and SPY, out at 12:00 (A), 14:00 (B), 15:40 (C) if down more than 1 sd since the last close, back at the next day's close |
| 3 | IN03 | A learned model on the state of 22 funds at 15:40, forecasting the next day | yearly walk-forward: ridge (A), boosted trees (B), small network (C) |
| 4 | IN04 | Late selling pressure is paid back overnight | SPY QQQ IWM DIA: move 15:00 to 15:45 below -1 sd: buy the close, sell 09:35 (A), sell the next close (B), A with VIX above its 60-day median (C) |
| 5 | IN05 | Rank stocks on the session part or the night part of the past return, hold all day | S&P 500 members with the dead names, best fifth, weekly: 12-month session return (A), 1-month night return (B), 1-month night minus session (C) |
| 6 | IN06 | End-of-day reversal in large stocks | 50 stocks, ten weakest since the last close at 15:30: sell at the close (A), next 10:00 (B), next close (C) |
| 7 | IN07 | Night losers recover in the session | ten weakest from the last close to 10:00, bought 10:00, sold 15:55: stocks (A), sector funds, three weakest (B), stocks ranked on the night only (C) |
| 8 | IN08 | Trend day: strong by 11:00, held to the close | funds up more than 0.5 sd and above the day's average price at 11:00: three strongest (A), SPY and QQQ only (B), three strongest minus SPY (C) |
| 9 | IN09 | Last half hour after a big day where leveraged funds are large | QQQ IWM SMH XBI: move to 15:30 over 1 sd (A), over 2 sd (B), traded in its direction to the close; the fade over the next day after A (C) |
| 10 | IN10 | Fear out of line with the index: VIX change not explained by the index move | residual above +1 sd: long SPY next open to close (A), next close to close (B), residual below -1 sd: out of SPY (C) |
| 11 | IN11 | Hold the night always, the session only in good conditions | SPY, QQQ: session held if VIX < 20-day mean (A), if the index > 10-day mean (B), if yesterday's session was up (C) |
| 12 | IN12 | Lead and lag at 30 minutes and over the morning | sector fund furthest behind its beta to SPY, next 30 minutes (A); behind at 11:00, held to the close (B); HYG behind SPY at 15:40, out of SPY next day (C) |
| 13 | IN13 | Buyers against sellers: signed minute volume to 15:40 | funds: signed volume high against the day's return: next day relative to SPY (A), low (B), SPY alone, two-day hold (C) |
| 14 | IN14 | The opening gap: fade or follow | gap beyond 1 sd: 09:35 to 12:00 (A), 09:35 to the close (B), gap down and above the open at 10:00, long to the close (C) |
| 15 | IN15 | Quiet range, then a break (chart pattern) | after the narrowest range of 7 days, buy the first 5-minute close above the earlier high, sell at the close (A); same after an inside day (B); A held to the next close (C) |
| 16 | IN16 | Midday distance from the day's average price reverts | at 12:00 beyond 1 sd: fade to 15:00 (A), to 15:55 (B), only after a two-sided morning (C) |
| 17 | IN17 | 08:30 data mornings: does the gap go on | payrolls and CPI days: follow the gap 09:35 to 12:00 (A), to the close (B), 10:00 to the close (C) |
| 18 | IN18 | After the Fed statement | 14:35 to the close in the direction of 14:00 to 14:30 (A), the next day against the move 14:00 to the close (B) |
| 19 | IN19 | Month-end hour | last session: 15:00 to the close against the month's stock minus bond move, SPY (A) and TLT (B) |
| 20 | IN20 | The same half hour repeats (Heston, Korajczyk, Sadka) | funds (A), stocks (B): mean of the same half hour over the 20 earlier days, ranked, gross first |
