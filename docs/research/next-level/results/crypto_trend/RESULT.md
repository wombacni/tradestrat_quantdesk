# crypto_trend: Tier C, not falsified

**A trend rule on Bitcoin and Ether, long or cash, with nine channel lengths averaged. It cut the largest loss to about a third in the development and locked
periods, but since 2023 its Sharpe ratio is only a third of the development value, and at double cost it is worse than simply holding a small, volatility-sized
position.** The bar asks for at least half of the development Sharpe in the locked period (0.79). It reached 0.54. That is enough for Tier C under both verdicts of amendment A4.

Excess Sharpe ratios of the sleeve on calendar days, 27.5 bp a side, filled one full day after the signal, 95% intervals. "Holding" is the same coins with the same
volatility sizing and no trend signal.

| Period | crypto_trend | Holding | Difference |
|---|---|---|---|
| Development 2015 to 2022 | 1.57 (0.73 to 2.33) | 1.00 (0.17 to 1.81) | +0.57 (0.12 to 0.98) |
| **Locked 2023 to Dec 2026** | **0.54** (-0.52 to 1.45) | 0.45 (-0.51 to 1.50) | +0.09 (-0.56 to 0.66) |
| Bitcoin Aug 2012 to 2014 | 2.86 (0.85 to 4.87) | 2.49 (0.57 to 4.30) | +0.36 (-0.30 to 1.17) |
| Eight old coins 2014 to 2026 | 0.68 (0.12 to 1.18) | 0.61 (0.05 to 1.17) | +0.07 (-0.24 to 0.38) |

| | At double cost, trend / holding | Return a year | Largest loss |
|---|---|---|---|
| Development | 1.47 / 0.99 | 20.8% / 22.4% | -14% / -40% |
| Locked | **0.36 / 0.44** | 11.2% / 13.5% | -15% / -42% |
| Bitcoin 2012 to 2014 | 2.81 / 2.48 | 47.9% / 50.2% | -11% / -17% |
| Old coins | **0.54 / 0.60** | 7.0% / 12.1% | -10% / -33% |

Much of the smaller loss comes from being invested less: on average 21% of the sleeve against 49% for holding in the locked period.

## The nine criteria (bench)

| | Criterion | Result |
|---|---|---|
| 1 | Reason and older evidence | yes, but the mechanism is the weakest of the three T4 candidates |
| 2 | Net interval above zero, double cost | yes: 0.73 to 2.33; 1.47 at double cost |
| 3 | Adds something | yes: alpha t 3.2 against holding; 5% next to 95% SPY moves the Sharpe by 0.05 (0.02 to 0.10) |
| 4 | Trial count | deflated Sharpe above 0.99 on 20 own trials. PBO 0.46: reported, it would fail the old gate |
| 5 | **Locked period** | **no: 0.54, needed 0.79** |
| 6 | Replication | yes: t 3.6 and 2.3. In both sets holding was positive too |
| 7 | Plateau, concentration | all nine lengths positive; largest year 28% |
| 8 | Tradable | yes: a 5,000 USD sleeve in units of 0.0001 BTC and 0.001 ETH gives the same 1.57. 6.5% of the orders are below Alpaca's 10 USD minimum, with 0.1% of the traded value |
| 9 | Re-implementation | yes: correlation 0.9994, Sharpe 1.598 against 1.573. The gap is one reading (what the untriggered coin does on an order day); with the same reading the paths are identical |

**Falsifiers:** neither is met. (1) Above holding in both replication sets, by point estimate and at base cost only. (2) Positive difference in development.
Confirmatory p-value against SPY (A9): 0.0001.

## How to read it

- **The locked period is not blind.** A public rerun of a similar rule through October 2026 had been read before (Sharpe 0.75 against 1.14 for holding). It is also short: only a true Sharpe
  above about 1.45 would have been detected reliably. 0.54 does not prove that the rule stopped working. It shows no proof that it still works.
- Year by year since 2023, trend / holding: 2023 1.25 / 1.94, 2024 1.12 / 1.30, 2025 -0.42 / -0.20, 2026 -0.75 / -1.21. Its Sharpe was the better one only in 2026, when holding lost 26% and the rule 1%.
- Turnover doubled (8.5 a year against 4.2), because the position is larger when coins are calmer. That is why costs hurt more now.
- Short channels are the costly ones: with n = 5 the locked Sharpe falls from 0.27 to -0.37 at double cost. No cell is dropped for that; the headline stays the average.
- The gain of a 5% sleeve next to SPY in the locked period is 0.015 (-0.03 to 0.06): invisible.
- Daily correlation, locked period: SPY 0.19, IEF 0.00, the six paper books 0.13 to 0.19. Low, and the strongest argument for a sleeve of this kind.

## Limits

- **Development starts near the bottom of a huge rise.** Holding made 22% a year at the same sizing.
- The eight old coins were chosen by the literature because they are known today: a survivor bias in favour of rule and benchmark alike. Several were thin: a 5,000 USD order was above 1% of the day's volume on 20 to 74% of the days
  (XRP 1%). For Bitcoin before 2015 on 29%. Those results are statistics, not tradable history.
- Ether joins in November 2017 (Bitstamp from 16 August 2017, then 90 returns), two years later than the frozen text assumed. EOS starts on 16 February 2018 because of a hole in the data (rulings C4.13, C10.2).
- A live fill at the New York close would come 20 to 21 hours after the signal, not 16 to 17 as the frozen text says. The test waits 24 hours. The version with Bitcoin and Ether ETFs was not tested.
- With all trials of the programme counted, the deflated Sharpe is 0.35.

## Judgement

A sensible way to hold a small crypto position with smaller losses, not a source of return that the data support today. No paper test. It stays in `multi_premium` only
because that roster was frozen before any result.

No bug was found in the rule, the day stamps (0 mismatches against hourly bars) or the bench. Files: `dev.json`, `locked.json`, `result.json`. Code: `scripts/nl/tests_crypto_trend` (with `sleeve.py` for `multi_premium`),
`scripts/nl/reimpl_crypto_trend`, `scripts/nl/finish_t4`. Daily returns and weights: `data/store/nl_results/crypto_trend/` (not in git).
