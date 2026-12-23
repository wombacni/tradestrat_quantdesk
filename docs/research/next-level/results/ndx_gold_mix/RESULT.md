# ndx_gold_mix: Tier B. Smaller losses than the Nasdaq-100, less money, and no proven lead

**Half Nasdaq-100 and half gold earned slightly more per unit of risk than the Nasdaq-100 in both fund periods, with a much smaller worst fall but a lower return, all within chance; the yearly reset helped before 2019 and not after; the 1.3 times version about matched the Nasdaq-100's return with a smaller loss; from 1971 the lead per unit of risk depends on the 1970s.**

Average of twelve books, one per reset month. Excess Sharpe after costs, orders decided on the previous close, 95% intervals.

| | Development, Nov 2004 to 2018 | Locked, 2019 to 18 Dec 2026 | Nasdaq and gold, Oct 1971 to 2004 | US market and gold, same months |
|---|---|---|---|---|
| **Mix 1.0: Sharpe** | **0.68** (0.22 to 1.18) | **0.93** (0.34 to 1.59) | **0.37** (0.01 to 0.73) | **0.36** (0.00 to 0.69) |
| Mix 1.3 | 0.64 | 0.89 | 0.33 | 0.32 |
| Index (QQQ, Nasdaq series, market) | 0.57 | 0.80 | 0.32 | 0.37 |
| **1.0 minus index** | **+0.12** (-0.27 to 0.43) | **+0.13** (-0.27 to 0.53) | **+0.06** (-0.29 to 0.43) | **-0.01** (-0.43 to 0.39) |
| 1.3 minus index | +0.07 (-0.31 to 0.40) | +0.10 (-0.31 to 0.47) | +0.01 (-0.33 to 0.39) | -0.05 (-0.47 to 0.36) |
| Return a year: 1.0, 1.3, index | 10.1%, 11.7%, 11.3% | 18.0%, 21.3%, 21.2% | 11.4%, 11.4%, 11.3% | 10.6%, 10.6%, 11.2% |
| Largest loss: 1.0, 1.3, index | -34%, -44%, -53% | -24%, -32%, -35% | -48%, -61%, -81% | -32%, -46%, -47% |

The January cell reads 0.68, 0.95, 0.38 and 0.38.

- **Beat the Nasdaq-100 per unit of risk?** In sign yes, beyond chance no. In money no in the fund years.
- **1.3 version.** Volatility 18% against 20%, then 21% against 24%, and a smaller worst fall in both. Against the Nasdaq-100 held at the same volatility (rest in bills) the loss advantage is 4 points until 2018 and none from 2019.
- **From 1971** (Sharpe, mix against Nasdaq): 1971 to 1979 0.88 against -0.02; 1980 to 2001 0.15 against 0.45; 2002 to 2004 0.56 against 0.00. From January 1975, when US residents could hold gold, the mix is behind (-0.13, and 4.6 points a year).

**The yearly reset**, against the same mix never reset, points a year: +0.6 in development, **-0.7** from 2019 (book of 2004; +0.2 against a book bought in 2019), +1.6 and +0.8 in the long sets. Booth and Fama's formula gives 0.9 to 1.3. From 2019 the untouched book let the Nasdaq-100 run to 73%. From 1971 the reset also cut the worst loss from -75% to -48%.

**Comparisons** (Sharpe, development and locked; mix 0.68 and 0.93): 60% SPY with 40% TLT 0.71 and 0.53; XLK, XLE, GLD in thirds 0.49 and 0.98; tech_energy_barbell 0.40 and 0.82; rb_core on its common dates 0.75 and 0.65.

## The nine criteria

| | Criterion | Result |
|---|---|---|
| 1 | Reason, older evidence | yes, the reader's judgement (published figures seen as excerpts, unchecked) |
| 2 | Net interval above zero | yes: 0.23 to 1.16; 0.68 at double cost |
| 3 | Adds something | **no**: alpha 3.8% a year against QQQ, t 1.52 (needed 2.0); locked t 1.43 |
| 4 | Trial count | yes: deflated Sharpe 0.97 on 35 trials (0.00 on all trials of the programme) |
| 5 | Locked period | yes: 0.93 against 0.68 |
| 6 | Replication | yes, weakly: mean excess return t 2.0 in both sets, which most share portfolios pass; return minus index t -0.5 and -0.4 |
| 7 | Plateau, concentration | yes: 12 of 12 positive, largest year 27% |
| 8 | Tradable | yes: January cell in whole shares, 100,000 USD, 0.68 |
| 9 | Re-implementation | not shown: no blind one |

**Tier B** (the cap), unproven. It rests on the reader's judgement of 1 and the easy form of 6; read strictly it is C. Confirmatory p-value (A9): 0.065.

## Falsifiers

1. Sharpe not above QQQ's in development or locked: **not met** (+0.12, +0.13; signs only).
2. Not above the Nasdaq series from 1971: **not met** (+0.06, -0.29 to 0.43).
3. Reset compounds no more than never reset from 1971: **not met** (11.39% against 9.82%).
4. 1.3 version's loss larger than QQQ's: **not met** (-44% against -53%; -32% against -35%).

## Review, limits

- No bug that changes numbers. Development recomputed outside the engine agrees exactly. Gold: monthly means match the World Bank (correlation 0.99 before and after the December 1998 splice), no gap.
- **Not blind**: the fund histories are public and earlier work had read QQQ and GLD.
- Gold's strong years to 2011 lie inside development.
- The long Nasdaq series are price indices without dividends, and no gold holding cost is charged: both favour the mix slightly.
- US funds cannot be bought by EU retail clients; a UCITS Nasdaq-100 fund and Xetra-Gold are the live route, untested. The 1.3 version needs a margin loan.
- **Power**: the smallest Sharpe detectable in development is about 0.7; differences of 0.1 cannot be settled.

## What a second version could change

No specific defect stands out: criterion 3 fails on a lead too small for the sample. The mix buys a smaller fall with return, and the reset depends on the two parts not trending apart. The pre-registration names four single changes (A13): a band reset, long Treasuries as a third leg, inverse-volatility weights, or exposure 1.5. None adds unread evidence, and each is capped at Tier B. More useful is other data (the same rule in euros, or another market) or the forward paper test.

Files: `result.json`, `locked.json`, `replication_*.json`, `result_locked.json`, `result_replication.json`, `result_tier.json`, `whole_shares.json`, `SITE_ENTRIES.md`. Code `scripts/nl/tests_ndx_gold_mix` (`finish_reader.py` added after the reads). Daily paths in `data/store/nl_results/ndx_gold_mix/`, not in git.
