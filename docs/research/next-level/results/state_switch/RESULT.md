# state_switch: leaders in an uptrend, dip buying below it

**Verdict: Tier C. From 2019 dip buying below the average beat T-bills there, but the book did not beat simply holding the five momentum names.**

**Rule.** While QQQ is above its 200-day average (closes through the day before the trade), hold the five Nasdaq-100 members with the best six-month momentum, 20% each, chosen monthly. Below it, hold SPY and QQQ at 50% each while the fund is weak in its day's range (15:40 bars, market-on-close). Stocks 5 bp a side, funds 2 bp.

**Expected (odds).** 0.7 that it beats the T-bill filter from 2019, 0.75 a smaller largest loss than momentum alone, 0.4 a higher Sharpe, 0.05 Tier B.

## Results (net, lag as registered)

Return a year / excess Sharpe / largest loss.

| Book | Development 2016-2018 | Locked 2019 to 11 Dec 2026 |
|---|---|---|
| Switch | 20.0% / 0.87 / -28% | 32.1% / 0.85 (0.21 to 1.52) / -47% |
| Momentum names always | 24.4% / 0.96 / -27% | 37.7% / 0.90 / -45% |
| Names, T-bills below (filter) | 19.6% / 0.87 / -24% | 23.9% / 0.69 / -44% |
| QQQ | 12.4% / 0.70 / -23% | 20.4% / 0.77 / -35% |

Locked, switch minus filter: +6.8 points a year (1.9 to 11.8), Sharpe +0.16 (0.04 to 0.32). Minus momentum: -6.0 points (-17.5 to 5.6), Sharpe -0.05 (-0.34 to 0.22). Alpha to QQQ 13.3%, t 1.3.

**What the gain rests on.** Without 2020 and 2022 it is +2.3 points (-1.5 to 6.0), and trails momentum by 13. Without its ten best days the gain over the filter is gone. The state was below the average on 19% of sessions; a fund was held on about a quarter of those. The largest loss (June to November 2026) is nearly the same for both books.

**Replication** (next-day form; neither counts for the bar).

| | Switch | Momentum | Filter |
|---|---|---|---|
| 2008-2015, survivors only | 12.2% / 0.58 / -41% | 14.2% / 0.58 / -46% | 9.1% / 0.49 / -46% |
| 1972-2007, published winner decile and S&P index | 16.4% / 0.64 / -34% | 17.2% / 0.60 / -51% | 15.0% / 0.60 / -36% |

Switch minus filter: +3.2 points (t 1.0) and +1.4 points (t 1.6).

**Costs.** 0.9% a year (turnover 26.5 times, momentum 11.6). At double cost 30.9%, momentum 36.9%, filter 23.1%.

## Verdict

Falsifiers, locked period:

1. Compound return at double cost not above the filter's: **did not fire** (30.9% against 23.1%).
2. Largest loss not smaller than momentum's: **fired** (-46.5% against -45.1%).
3. Excess Sharpe not above momentum's: **fired** (0.85 against 0.90).

Bar: passed 1 and 5 (locked Sharpe 0.85 against 0.87). Failed 2 (development interval includes zero), 3 (alpha t 0.97, needed 3.0), 4 (deflated Sharpe 0.80 on the line's 128 trials), 7 (one year 63% of the gain). Not shown: 6, 8, 9. **Tier C.**

## What went wrong in the run, and what the check found

- The one locked run stopped at the first comparison row (a registry entry without a grid cell); the period was not loaded again. The filter was rebuilt from the switch's saved path and momentum from `ndx_leaders`' saved parent book; both equal the registered development paths to 1e-15 (`finish_reader.py`). **Not run on the locked period:** dip rule alone, QQQ with dips below, equal-exposure books, next-day form, 0% for a stopped series.
- The replication sets ran once, with the grid added to those entries at run time; no number depends on it.
- My own recomputation of five development books agrees to 0.01 point a year; no look-ahead or wrong lag.
- The developer's "*" to "stocks" rename only relabels for the tier step: the runs charged the registered 5, 2 and 2 bp.
- The registry holds the 20 development runs twice (identical rerun); nothing deleted.

## What this does not show

Not blind: every part had been read on these years. Only five names. No whole-share run or independent re-implementation.

**Second version:** none named.
