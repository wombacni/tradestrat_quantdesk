# cross_asset-r11: second reading by the checker

1 January 2027. Step A written blind: `cross_asset-r11_traits.csv`, `cross_asset-r11_table.csv`, `r11_readings.csv` and `r11_later.csv` were not opened. Only printed figures; no price file, no return computed.

Short names: P = `docs/research/next-level/prereg/<id>.md`, R = `docs/research/next-level/results/<id>/RESULT.md`, S = newest `history/snapshots/*/<id>/summary.json` (top block = first years, `holdout` = later), KB = `docs/research/knowledge_base.yaml`.

## Step A, ten rows

| Row | t_first | t_later | Years first / later | Bets a year | Cost share | years_published | first_odds |
|---|---|---|---|---|---|---|---|
| ind_trend | 1.86 | -0.55 | 19.0 / 7.8 | about 180 (estimate) | 0.06 | 20 (1999) | 0.45 |
| orb_in_play | -2.64 | 1.22 | 4.6 / 4.0 | 924 | 2 | 0 (2024) | empty (0.25 possible) |
| season_sectors | 1.89 | -0.56 | 20.0 / 8.0 | 6 | 0.02 | 17 (2002) | 0.35 |
| loser_eom | -0.18 | -0.31 | 14.0 / 7.9 | about 850 | about 1.1 | 0 (2020) | 0.25 |
| results_short | 2.08 | -2.70 | 4.9 / 4.9 | 347 | 0.18 | 0 | empty |
| stockbond_flow | 0.80 | -0.09 | 20.6 / 3.75 | about 80 (estimate) | 0.66 | 0 (2025) | 0.35 |
| vix_term | 1.49 | -1.01 | 12.0 / 4.9 | about 11 | 0.12 | 8 (2014) | empty |
| coin_week_rank | 2.70 | 2.12 | 3.0 / 1.9 | about 2,050 | 0.18 | 0 (2026) | 0.53 (1 less AGAINST 0.47) |
| intraday_band | 0.96 | 1.85 | 5.9 / 4.9 | 231 | 0.52 | 0 (2024) | 0.15 (beats the held funds) |
| muni_january | 2.56 | 0.89 | 11.6 / 7.5 | about 36 | about 0.1 | 13 (2006) | 0.65 |

| Row | forced_payer | wall | foundation | links | long_search |
|---|---|---|---|---|---|
| ind_trend | 0 | 0 | 1 | 0 | 0 |
| orb_in_play | 0 | 0 | 0 | 1 | 0 |
| season_sectors | 0 | 0 | 1 | 0 | 0 |
| loser_eom | 2 | 1 | 1 | 1 | 0 |
| results_short | 1 | 1 | 0 | 1 | 2 |
| stockbond_flow | 2 | 0 | 2 | 0 | 0 |
| vix_term | 0 | 0 | 0 | 0 | 1 |
| coin_week_rank | 0 (1 possible) | 1 | 1 (2 possible) | 1 | 1 |
| intraday_band | 1 (0 possible) | 0 | 2 | 0 | 0 |
| muni_january | 1 (2 possible) | 1 | 1 (2 possible) | 0 (1 possible) | 0 |

### Where each figure stands, and the choices made

- **ind_trend** (yardstick: always invested, P front matter). t_first: R "Alpha t against B1 is 1.86". t_later: R table, Sharpe minus B1 -0.10 (-0.50 to 0.23), quarter of the width. S `alpha_t` 2.82 / 0.12 is against SPY, not the plan's yardstick. Cost share: `data/store/nl_results/ind_trend/dev_*/dev.json` `cost_break_even` 0.0037 / 0.0619. Odds: P "Prior: 0.45". Payer: P "News and flows reach industries slowly". Sources: one read in tables.
- **orb_in_play** (SPY, P). t: S `alpha_t` and `holdout.alpha_t` (R: t 1.2). Cost share: `result.json`, before cost +0.01% a year, cost 2.55%; above 2, set to 2. Bets: `result.json` 3.67 trades a day. Sources: abstract and summaries only (P). links: least-in-play twin in development.
- **season_sectors** (all-year mix, "the weaker alpha counts", P). t_first: `result.json` `average_against_mix.t_alpha` 1.89. t_later: no regression on the mix is printed; R Sharpe minus mix -0.06 (-0.27 to 0.16). Also printed: SPY alpha t -0.44 (S), SPY difference -0.20 (-0.57 to 0.18), t -1.07. Cost share: `result.json` 0.20% / (9.43% + 0.20%). Years published: Bouman, Jacobsen 2002.
- **loser_eom** (as much long as short: T-bills). t: R Sharpe -0.05 and -0.11 times root of years. The plan's "alpha against SPY" gives 0.16 / -0.07. Cost share: R table, trading 1.7 and borrow 0.1 over price gain 1.7. Payer: funds that must raise cash by the settlement date (P). links: falsifier 3 in development.
- **results_short** (like shares, P). t: later plan section 1 and R: 32.1 (13.5), 26.5 (14.8); -30.3 (11.9), -41.7 (14.6); mean of the two countings. S `alpha_t` 2.25 / -2.89 is against SPY. Bets: 1,702 cases / 4.9. Cost share: 39 bp before cost, 32.1 after. Payer: card `who_pays` (sell by habit). long_search: "best of about 55 looks" (P section 7). Sources: desk look and one abstract.
- **stockbond_flow** (long-short: T-bills). t: R "t of the mean" 0.80 / -0.09. Regression on SPY: 0.14 / -0.06 (S). Cost share: R (2.3 + 0.1 + 0.3) / 4.1. Payer: mandate (P). Sources: paper read in tables, a repository against.
- **vix_term** (SPY first; held-less blend also named, `docs/research/vix-plan.md` section 3). t: S `alpha_t`, `holdout.alpha_t`. Cost share: record `costs.json`, CAGR 12.07% without cost, 10.65% with. Years published: Simon, Campasano 2014. long_search: grid of 3 thresholds, walk forward.
- **coin_week_rank** (zero: T-bills). t_first: mean of the two versions' Newey-West t, `ml_coin_week_rank/forms.csv` main 2.78 and `_v2/check/forms.csv` stakes 2.63. t_later: `_v2/read/forms.csv` 2.12. Ratio times root of years would give 2.30 and 2.2. Cost share: 0.083/0.485 and 0.041/0.225. Bets: `check/result.json` 6,115 positions begun in 3 years. Payer: v2 plan none; card "holders of the worst fifth", "no forced trader can be named".
- **intraday_band** (SPY, P). t: S `alpha_t`, `holdout.alpha_t`. Against the held funds (the falsifier) later t would be 1.39. Cost share: R 6.2% before, 2.9% after. Bets: `result.json` 115 a year a fund. Sources: paper sections 2 to 4.6, replications, decay reported.
- **muni_january** (MUB, P). t: S `alpha_t` 2.56 / 0.89 (the record names SPY; R gives 2.6 for MUB and for SPY). By the January: 1.95 / 0.6 hedged, 2.3 / 0.8 all cells. Payer: tax-loss sellers, a date but by choice (P). Wall: "too small for large money". Cost share: 30 bp round trip on about 3.8% a January, plus hedge.

## Step A, coins: forced_payer and wall, plan or card only

| Row | forced_payer | wall | Words |
|---|---|---|---|
| coin_trend_long (crypto_trend) | 1 | 0 | "The payer is the late buyer" (also "forced sales of levered holders") |
| coin_trend_both (coin_neutral trend) | 0 | 1 | plan names nobody; has a short leg |
| coin_eight_signals (coin_neutral) | 0 | 1 | plan names nobody; short leg |
| coin_america | 0 | 1 | plan names nobody who pays; short leg |
| coin_korea | 0 | 1 | same; capital controls are not in the plan |
| coin_carry | 0 (1: longs pay funding) | 1 | "enters only when he is paid well"; short leg, two accounts |
| coin_deposits | 1 | 1 | "those who buy from the holder without looking at the chain" (card ef_deposit_event) |
| coin_new_perp | 1 | 1 | "those who buy in the excitement"; "a short can treble ... keeps the money away" |
| coin_low_bid | 2 | 1 | "closed by force and must sell at any price"; small orders |
| coin_follow | 1 | 0 | "paid by whoever trades late there" |

`wall` is taken by the letter (a short leg is 1), although a perpetual is sold short as easily as it is bought: the plan's scale does not fit coins.

## Step B, against `cross_asset-r11_table.csv` (step A above is unchanged; its sha256 before this part: 51b9e382d14b...)

| Row | Table | Checker | Who is right |
|---|---|---|---|
| ind_trend | t_first 1.23 (range of the difference) | 1.86 (R: "Alpha t against B1 is 1.86") | table wrong |
| orb_in_play | links 0 | 1: least-in-play twin run in development (`DEV_NOTES.md`) | table wrong |
| season_sectors | t 2.66 / -0.44 against SPY; odds 0.25 | 1.89 / -0.56 against the mix; 0.35 ("the weaker alpha counts") | table wrong |
| loser_eom | bets 624 | my 850 was a bad estimate; the weights give about 620 | table right. Beside: best_year 1.48 although the gain above T-bills is below zero (the plan: empty) |
| results_short | t 1.79 / -2.85 (days); links 0; long_search 1 | 2.08 / -2.70 (mean of both countings); 1 (control with light trading, r08 line 238); 2 | t and long_search: plan allows both; links: table wrong; foundation 1: table right |
| stockbond_flow, vix_term, intraday_band | | agree | |
| coin_week_rank | t 2.32 / 2.21 (ratio x root years); bets 1,695 (formula) | 2.70 / 2.12 (printed t in `forms.csv`); 6,115 positions in 3 years = 2,040 | table wrong, small |
| muni_january | t 1.95 / 0.6 (hedged January) | 2.56 / 0.89 (regression, which section 2 puts first) | plan allows an argument; by its order the regression |

No correction moves a later t across 1. Class readings on the ten rows: forced_payer 10/10, wall 10/10, foundation 9/10, links 8/10, long_search 9/10.

**Coins.** forced_payer agrees in 4 of 10, wall in 9 of 10 (coin_follow: either). The table has 1 for coin_trend_both, coin_eight_signals, coin_america, coin_korea and coin_carry. Their plans name no payer. The words come from the knowledge base's `reason`, first committed together with the result of the locked read (9230dbba, 7c1e2336), and `r11_hide.py` passes it on as a safe field. coin_follow: table 0, checker 1, both allowed.

**Errors of a kind, looked up in further rows.**
- A. A printed regression against the plan's yardstick not used: also xa_trend (0.51, printed 1.26), risk_mix (0.61, printed 1.83), premia_mix (0.55, printed 1.75).
- B. The record's alpha against SPY although the plan names another yardstick: also tsy_eom (t_first 3.41; plan: IEF at the same exposure, printed 2.3; no later figure against it found, so its 1.35 is against SPY).
- D. links 0 although a step was measured before the later years: also coin_low_bid (single trades of the crowd hours; the coins not filled) and coin_new_perp (same coins four weeks later, old coins on a like day, step 1).
