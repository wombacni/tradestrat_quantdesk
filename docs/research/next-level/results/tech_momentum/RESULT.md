# tech_momentum: Tier C, falsified. More rules, no more return

**A momentum rule on large US stocks that buys only when three time frames agree. It earned money, but less than simply owning the S&P 500, and from 2019 on clearly less than plain momentum.**
Two of its own falsifiers are met: it was not better than the index with a 10-month filter (development), and not better than plain momentum abroad. By ruling C16 that is Tier C.

## The owner's questions

1. **Do three time frames add anything over one slow trend? No.** 2005 to 2018 they looked slightly better (Sharpe +0.10, -0.03 to 0.22). From 2019 they were worse (-0.19, -0.42 to 0.04), abroad too (-0.11, -0.27 to 0.05). The claim needed both sets. In every sample the difference may be chance; the sign is not even stable.
2. **Does a moving-average crossing alone work (EMA 20 over EMA 50)? Not better than owning the shares.** Without any further rule (X7b): Sharpe 0.52 in development, about level with the equal weight of the same stocks (0.48) and the filtered index (0.53). From 2019 0.30 against 0.61 and 0.41. Abroad 0.74 against 0.70 and 0.58. It did as well as the full rule or better in all three samples: **the simpler rule was enough.** Combined with the momentum ranking (X7): 0.47, 0.30, 0.69.
3. **Does cutting losses sooner pay?** Answered in `../risk_layer/RESULT.md`: no, it cost money here.

## Numbers

Excess Sharpe ratios after costs, decided on yesterday's close, average of all eight cells, 95% intervals.

| | Development 2005 to 2018 | Locked 2019 to 11 Dec 2026 | Five countries 2009 to 2026 |
|---|---|---|---|
| **tech_momentum** | **0.40** (-0.05 to 0.88) | **0.29** (-0.32 to 0.88) | **0.62** (0.14 to 1.09) |
| S&P 500 (SPY) | 0.41 | 0.70 | |
| Same stocks, equal weight, no cost | 0.48 | 0.61 | 0.70 |
| Plain 12-month momentum, same number of names | 0.34 | 0.54 | 0.78 |
| Index with a 10-month filter | 0.53 | 0.41 | 0.58 |
| Same stocks at the same exposure | 0.50 | 0.54 | 0.65 |

| tech_momentum minus | Development | Locked | Five countries |
|---|---|---|---|
| plain momentum | +0.06 (-0.11 to 0.21) | **-0.25** (-0.50 to -0.03) | **-0.16** (-0.34 to 0.01), falsifier |
| filtered index | **-0.13** (-0.54 to 0.25), falsifier | -0.13 (-0.78 to 0.54) | +0.04 (-0.29 to 0.38) |

| Return a year, largest loss | Development | Locked | Five countries |
|---|---|---|---|
| tech_momentum | 7.1%, -46% | 6.9%, -33% | 8.4%, -25% |
| SPY (abroad: equal weight) | 7.5%, -55% | 15.6%, -34% | 10.5%, -36% |
| Filtered index | 7.4%, -21% | 7.8%, -27% | 6.0%, -24% |

- **No protection when it mattered.** In 2008 the rule lost 37%, SPY 38%, the filtered index 4%. Trend rules on single stocks did not protect; the trend of the whole market did. In 2020 it lost 7% while SPY gained 18%: it sold in the fall and came back late.
- **Choosing stocks added nothing visible.** Against the same stocks at the same exposure: -1.2% a year in development (t -0.5), +0.4% abroad (t 0.2).
- From 2019: 2024 supplies 69% of the gain, and without the ten best days nothing is left. Alpha against SPY -4.6% a year (t -0.9).

## What each part added (difference in Sharpe; the version without the part, or with the change, minus the same four cells)

| | Development | Locked | Reading |
|---|---|---|---|
| X1 only the slow trend | -0.08 | +0.19 | see question 1 |
| X2 no day trigger | +0.06 (0.01 to 0.11) | -0.03 | the trigger does not help |
| X3 no trend rule, only ranking | -0.06 | +0.25 | trend rules did not help momentum |
| X4 no limit on stretched purchases | -0.01 | +0.04 | waiting does nothing |
| X5 path quality minus plain ranking | -0.01 | -0.10 | no help |
| X6 textbook averages | -0.01 | +0.10 | separating the time frames did not matter |
| X8 sell when stretched | -0.01 | -0.01 | exhaustion exit does nothing |
| X9 volume must confirm | +0.01 | -0.02 | nothing |
| X11 other weekdays | +0.04 to +0.09 | -0.03 to +0.06 | luck of the weekday, as large as most effects above |

**ETF version (X12):** 0.16 in development, 0.28 from 2019. Smaller losses (-15% from 2019), but far less return than SPY. 8% of its purchases in development were in thinly traded funds.
With about 90 trials some intervals exclude zero by chance. None of these versions is promoted.

## The nine criteria

| | Criterion | Result |
|---|---|---|
| 1 | Reason and older evidence | momentum yes; for lined-up time frames no published test exists |
| 2 | Net interval above zero | **no**: -0.05 to 0.88 |
| 3 | Adds something | **no**: lower alpha t 0.26 (needed 2.0) |
| 4 | Trial count | **no**: deflated Sharpe 0.71 on 86 own trials; 0.00 on all trials of the programme |
| 5 | Locked period | yes: 0.29 is more than half of 0.40 |
| 6 | Replication | **no**: t 2.5 on the return, but 0.2 against the same stocks at the same exposure; both had to reach 1.5. The bench shows "passed" because it sees only the first |
| 7 | Plateau, concentration | yes in development (all eight cells positive, 0.32 to 0.47); not from 2019 |
| 8 | Tradable | yes: whole shares on 100,000 USD give the same Sharpe; about 13 orders a week |
| 9 | Re-implementation | yes: correlation 0.999999, Sharpe gap 0.0003 (`REIMPLEMENTATION.md`) |

Confirmatory p-value (A9): 0.40. In the second table (`tech_momentum`, `risk_layer`, `pairs_vecm`: 0.40, 0.42, 0.23) nothing passes Benjamini-Hochberg at 10%. Among all 16 candidates six pass, none of these three (`xa_trend`, just inside among 13, falls out).

## Five countries

| Sharpe | UK | Germany | France | Japan | Canada |
|---|---|---|---|---|---|
| tech_momentum | 0.40 | 0.46 | 0.33 | 0.54 | 0.47 |
| plain momentum | 0.54 | 0.67 | 0.51 | 0.59 | 0.61 |
| filtered basket | 0.13 | 0.34 | 0.37 | 0.55 | 0.79 |

Below plain momentum in every country. With British and French purchase taxes 0.59 instead of 0.62. No position was closed by a hole in a series. 52 member-days were lost for missing volume, all British, 2009.

## Prior against outcome

Expected: Sharpe 0.45, largest loss about -30%, no falsifier met with probability 0.20. Found: 0.40, -46%. The hope for smaller losses was too kind.

## Limits

- **Survivors.** 72 of the 505 index members of January 2019 have no price file under their name (some are renamed, others like SVB or First Republic failed). The pre-registration spoke of missing failures "before 2019"; that was too kind, they are missing later as well. No held stock ever stopped trading, so the -30% rule never acted. Levels are too high, abroad too (79% to 98% of members priced).
  Comparisons with SPY and the filtered index are therefore flattered, those with plain momentum and equal weight much less.
- **Not blind.** Earlier studies had read these US stocks up to 2026.
- **Bug, found by the re-implementation, fixed before any read:** rounding noise counted as an order in fully invested books. Effect 0.001; the 86 rows of the first run are marked invalid.
- **Prologis:** an excluded price range from 2003 to 2011 lies inside its series, so its indicators look across it in 2011 and 2012. Same in both implementations, not changed.
- Britain, France, Japan and Canada have no second price source.
- "Not better" is not "proven worse": most intervals include zero. Against plain momentum from 2019 on it does not.

Files: `result.json` (development and verdict), `result_locked.json` (its field `falsifiers_development` holds locked figures), `result_foreign.json`, `result_tier.json`. Code `scripts/tech/tests_tech_momentum` (frozen at 5b84409). Daily paths in `data/store/nl_results/tech_momentum/`, not in git.

---
Published: this summary and small result files. The full figures (over 100 KB each), the code and all daily series stay in the local research store.
