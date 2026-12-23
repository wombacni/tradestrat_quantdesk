# tech_energy_barbell: Tier C. More than the market, within chance, and the pair was not special

**Half technology and half energy, reset once a year, earned more than the S&P 500 in all three periods tested (0.7, 5.7 and 1.1 points a year), but nowhere beyond chance, and the pair was not special: among the 36 pairs of sector funds it ranked 26th until 2018 and 2nd from 2019, and a pair's past rank said nothing about its later one.**
The owner's version is the January cell. The headline is the average of twelve books, one per reset month.

## Numbers

Excess Sharpe ratios after costs, orders decided on the previous close, 95% intervals.

| | Development, Dec 1998 to 2018 | Locked, 2019 to 18 Dec 2026 | Jul 1926 to Nov 1998, French industries, monthly |
|---|---|---|---|
| **Pair, average of 12 reset months** | **0.31** (-0.07 to 0.74) | **0.82** (0.28 to 1.47) | **0.45** (0.23 to 0.76), one book |
| Pair, reset in January | 0.31 | 0.83 | the same book |
| SPY (1926: the market) | 0.29 | 0.72 | 0.44 |
| **Pair minus benchmark** | **+0.02** (-0.16 to 0.19) | **+0.10** (-0.27 to 0.52) | **+0.02** (-0.07 to 0.09) |
| Return a year: average, January, benchmark | 6.3%, 6.5%, 5.7% | 21.8%, 22.3%, 16.1% | 11.8%, 11.8%, 10.8% |
| Largest loss: average, January, benchmark | -60%, -59%, -55% | -42%, -43%, -34% | -86%, -86%, -84% |

Both fund periods joined: 10.5% a year against 8.5%, Sharpe difference +0.05 (-0.13 to 0.22). The published claim (11.25% against 8.86% from 2003) is of that size. Volatility was 22% to 24% against 19%.

- **Was the pair special? No.** Rank among the 36 fund pairs, by Sharpe ratio and by return: 26th and 22nd until 2018, 2nd and 1st from 2019. Among the 66 industry pairs from 1926: 31st and 17th. Rank correlation of all pairs between the two fund periods: **-0.23** by Sharpe, -0.20 by return.
- **The yearly reset** against the same pair never reset: +0.9 points a year in development, +2.9 from 2019 (+1.8 against a pair bought new in 2019), +0.5 from 1926. Booth and Fama's formula gives 1.0, 1.5 and 0.5. The gain is real, but any two volatile, weakly related holdings give it. From 2019 most of the lead came from technology itself (24.8% a year).
- **A pair chosen from past data** (lowest correlation over five years): Sharpe 0.45 against 0.43 for SPY from 2004 to 2018, 0.73 against 0.72 from 2019. Level with the market.
- **After the claim** (30 March to 18 December 2026, not judged): pair +11.0%, January cell +10.1%, SPY +15.7%.

## The nine criteria

| | Criterion | Result |
|---|---|---|
| 1 | Reason, older evidence | open: theory covers the reset gain, not a lead over the market |
| 2 | Net interval above zero | **no**: 0.31 (-0.08 to 0.72 in the bench); 0.31 at double cost |
| 3 | Adds something | **no**: alpha +1.1% a year, t 0.54 against SPY (needed 2.0); locked t 1.05 |
| 4 | Trial count | **no**: deflated Sharpe 0.80 on 55 trials (needed 0.95) |
| 5 | Locked period | yes: 0.82 against 0.31 |
| 6 | Replication | not counted by the bench (lag 0, as pre-registered). Against the market +1.4 points a year, t 1.65 |
| 7 | Plateau, concentration | yes: twelve cells 0.29 to 0.31; largest year 36%; without the ten best days +7% of +138% |
| 8 | Tradable | not shown: no whole-share run; two liquid funds, 15% turnover a year |
| 9 | Re-implementation | no blind one; the reader's recomputation of development agrees to rounding |

Tier C (cap B). Confirmatory p-value (A9): 0.29.

## Falsifiers

1. Sharpe not above SPY's in both fund periods: **not met** (+0.02, +0.10; signs only, both intervals include zero).
2. Return minus the market's not positive, 1926 to 1998: **not met** (+1.4 points a year, t 1.65).
3. Pair ranks do not carry: **met** (-0.23). The test is "falsified as a selection": picking this pair on its record was hindsight.

## Review, limits

- No bug that changes numbers. After the side read the bench prints a deflated Sharpe of 0.42: that read's nine-month figures replaced 13 development figures in the spread. Both values fail.
- **Not blind:** the claim was made after the pair's good years.
- XLK changed in September 2018 (Alphabet and Meta left). BusEq is not the fund's technology sector.
- US sector funds cannot be bought by EU retail clients; UCITS sector funds are the live route, untested.
- **Power:** with 10% to 12% tracking error, a lead of two points a year needs about a century to show.

## What a second version could change

The reset gain matches theory in all three samples; the choice of pair has no support. A second version keeps the mechanism and drops the claim about this pair, one change at a time (A13): a third, weakly related leg such as gold, aimed at the 60% loss; bands instead of dates; or the same rule on the two sectors in other markets, the only change that adds evidence. These periods are read: every version is capped at Tier B and judged on other data or on the forward paper test.

Files: `result.json`, `locked.json`, `side_after_the_claim.json`, `replication.json`, `result_locked.json`, `result_replication.json`, `result_tier.json`. Code `scripts/nl/tests_tech_energy_barbell` (frozen at 2f9e6e0; `finish_reader.py` added after the reads). Daily paths in `data/store/nl_results/tech_energy_barbell/`, not in git.
