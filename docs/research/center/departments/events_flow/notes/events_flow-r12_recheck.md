# events_flow-r12: blind recount of the first check (rc-checker)

Own program [`r12_recheck.py`](../../../../../../scripts/research/center/events_flow/r12_recheck.py), written from the plan, its annex, the data sheets, the window files and the hourly tables. Of the quant's code only `homes` (r05_count.py) and, for the annex's two functions, `chance` and `left` (cross_asset/r10_map.py) were read.

## Readings chosen before the run (2027-01-01T21:26Z)

| # | Open in the plan | Chosen | The other one would change |
|---|---|---|---|
| 1 | "Mean of the other coins' own moves above zero" | a coin that fell enters as zero and keeps its weight | mean over the risen coins only: another score for most coins, a different book |
| 2 | "No past move reaches into a quarter that is not open" | a move must lie inside the ranking's own quarter; first ranking 24 h after the quarter opens | reaching back: four more rankings, and 48 and 72 h from the first day on, in every quarter |
| 3 | "50 people with two or more of the coins" | coins counted over both sides together | per side: fewer people, maybe fewer coins on the map |
| 4 | Log number of people, usual trade, age "from the newest window" | people of rule 3; 30-day middle and age on the window's last day | small changes of the weights |
| 5 | Fewer than three windows (spring 2021) | use what there is | no map, no book until the third window ends |
| 6 | Coins of the own move alone | the coins with a score in the rule | all coins of the ranking: nearly the same set |
| 7 | "Largest loss by the hour" with stakes not raised | fall from the peak in account units over the eight quarters joined (also as share of the peak) | per quarter: smaller |
| 8 | A week cut by two quarters left alone (Q2/Q3 2021, Q4 2023/Q1 2024) | one calendar week | two weeks: line 4 moves little |
| 9 | Cost of booking a contract at its last price, and of the sale at the quarter's end | fee and half-spread charged | no cost: very small |
| 10 | A coin with two rows in the tables under one symbol | the row that stands on the list on the map's day; moves never cross rows | none seen on Ethereum coins of weight |
| 11 | "Better than 95 of 100 twins" | share of twins strictly below, at least 0.95 | at a tie only |

## Checks of the data against the source (before the run)

- 2,460 hourly bars of ten perpetuals (close, dollars traded) against the archive zips: no difference. 3,733 funding stamps: one differs, a stamp before the coin's first traded bar, set to zero by the table builder.
- Person numbers of the window files against the raw transfers of 2 November 2022: a number is the last eight bytes of the address, read little end first; 1,355 of 1,607 receivers of LINK that day are found among the window's LINK receivers (the others are among the addresses the map leaves out).
- Invented prices (random walk, same holes), eight seeds, before cost: rule +0.7% a year on average (spread 5.5), own move -4.5 (spread 7.1); cost 13.7. About minus the cost comes out.

## My figures, saved before any file of the quant was opened (2027-01-01T21:28Z)

Eight quarters left alone, 731 days, per cent of the account (stakes fixed, not raised). Funding counted as a gain or loss (negative = paid).

| Book | Before cost, a year | Cost | Funding | After all cost | At twice the cost | Ratio | Largest loss by the hour (of account / of peak) |
|---|---|---|---|---|---|---|---|
| The rule | 21.77 | 13.45 | -0.80 | 7.53 | -5.92 | 0.46 | -14.0 / -11.4 |
| Own move alone | 8.39 | 13.65 | -0.93 | -6.19 | -19.84 | -0.32 | -26.6 / -23.3 |
| 200 twins, mean | 4.68 | 13.55 | | -9.82 | | -0.57 | |

Twins after all cost, a year: spread 6.51, 5th -19.5, middle -10.2, 95th 1.1, best 7.5; the rule beats 100.0% of them.

| Quarter, per cent of account | 2021Q2 | 2021Q3 | 2022Q2 | 2022Q4 | 2023Q1 | 2023Q4 | 2024Q1 | 2024Q4 |
|---|---|---|---|---|---|---|---|---|
| rule after all cost | 7.87 | 4.80 | 5.30 | -6.22 | 4.38 | 6.49 | -1.89 | -5.65 |
| own move after all cost | 9.26 | -2.52 | 6.16 | -7.09 | -2.00 | 6.18 | -18.69 | -3.69 |
| rule before cost | 11.49 | 8.47 | 8.79 | -4.17 | 8.14 | 11.19 | 1.51 | -1.82 |
| coins ranked (middle) | 41 | 56 | 58 | 47 | 48 | 52 | 87 | 56 |

| Line | My figure | Met |
|---|---|---|
| 1 ratio >= 0.7 | 0.459 | no |
| 2 above zero at twice the cost | -5.920 | no |
| 3 share of twins beaten | 1.000 | yes |
| 4 lead over own move in errors | 1.345 | yes |
| 5 quarters above zero | 5.000 | yes |

Lead of the rule over the own move alone after all cost: 13.72 points a year, 109 weeks. **Word: CIRCLE HINTED, MONEY MISSED.** Worst day of the rule -3.11%.

## One trade by hand (ranking of 15 February 2023, 12:00 UTC)

```
ranking 2023-02-15 12:00:00 | map day 2023-02-05 | windows ['month_2022-09-20_2022-10-26.parquet', 'month_2022-11-02_2022-12-02.parquet', 'month_2022-12-16_2023-01-14.parquet'] | second list day 2023-02-14 | coins on map 48 | ranked 48
coin BANDUSDT | score 2.181 | rank from top: 1 | stake 0.004340 of the account (a full place is 0.004340)
links to coins present above zero: 25 | sum of weights 12.384
  MASKUSDT     weight 1.129 (9.1% of the sum) | shared owners O 23.0, by chance E 3.6 | own moves 24h +2.6%, 48h +0.8%, 72h -1.6%
  BALUSDT      weight 0.982 (7.9% of the sum) | shared owners O 32.7, by chance E 9.4 | own moves 24h +4.1%, 48h +3.7%, 72h +5.3%
  RLCUSDT      weight 0.932 (7.5% of the sum) | shared owners O 14.3, by chance E 2.4 | own moves 24h -0.8%, 48h +5.7%, 72h +0.6%
  TRBUSDT      weight 0.827 (6.7% of the sum) | shared owners O 5.4, by chance E 0.8 | own moves 24h -0.2%, 48h -2.3%, 72h -0.8%
  RSRUSDT      weight 0.761 (6.1% of the sum) | shared owners O 15.1, by chance E 4.4 | own moves 24h -1.3%, 48h -4.7%, 72h -0.5%
  24h: move +3.74%, beta 1.44, own move -5.80%, circle's rises 0.94%, place of circle +0.026, place of own -2.311, score +2.337
  48h: move +6.62%, beta 1.44, own move -5.28%, circle's rises 1.93%, place of circle +0.708, place of own -2.311, score +3.019
  72h: move -1.45%, beta 1.44, own move -4.22%, circle's rises 1.32%, place of circle -0.131, place of own -1.318, score +1.187
fill 2023-02-15 13:00:00 exit 2023-02-18 13:00:00 | half-spread in 0.5 bp, out 0.5 bp, fee 5 bp | price move +9.06% | funding payments 9
in basis points of the account: gain +3.930, cost 0.050 (before netting with other parts), funding -0.041, after all +3.839
side got, BANDUSDT-MASKUSDT: 7 people in window month_2022-12-16_2023-01-14.parquet, together 2.0. person A holds 3 coins, gives the pair 0.500; person B holds 3 coins, gives the pair 0.500; person C holds 4 coins, gives the pair 0.333
side got, BANDUSDT-BALUSDT: 8 people in window month_2022-12-16_2023-01-14.parquet, together 2.5. person D holds 3 coins, gives the pair 0.500; person E holds 3 coins, gives the pair 0.500; person F holds 3 coins, gives the pair 0.500
side got, BANDUSDT-RLCUSDT: 7 people in window month_2022-12-16_2023-01-14.parquet, together 3.5. person G holds 2 coins, gives the pair 1.000; person H holds 2 coins, gives the pair 1.000; person I holds 2 coins, gives the pair 1.000
side sent, BANDUSDT-MASKUSDT: 1 people in window month_2022-12-16_2023-01-14.parquet, together 0.3. person A holds 4 coins, gives the pair 0.333
side sent, BANDUSDT-BALUSDT: 3 people in window month_2022-12-16_2023-01-14.parquet, together 1.6. person D holds 2 coins, gives the pair 1.000; person J holds 3 coins, gives the pair 0.500; person K holds 13 coins, gives the pair 0.083
side sent, BANDUSDT-RLCUSDT: 3 people in window month_2022-12-16_2023-01-14.parquet, together 2.2. person L holds 2 coins, gives the pair 1.000; person I holds 2 coins, gives the pair 1.000; person M holds 7 coins, gives the pair 0.167
```

Read it so: the price of BANDUSDT rose 3.7% in the day, but coins with its beta rose far more, so its own move is -5.8%; the coins its owners also hold show rises of about 1 to 2%; it stands low on the own move and middle on the circle, gets the highest score and is bought with one full place, 1/24 of the account over 9.6 places. Filled at 13:00, out 72 hours later.

The five persons named (five of those above) were looked up in the raw transfers: sides and coins agree for all five when the transfers of each drawn day AND the day before are taken.

## Compared with the first check (opened after the figures above were saved, 2027-01-01T21:39Z)

**The word and every line are the same. The figures are not within the aim as read blind (daily link 0.979, ratio 0.27 apart); the whole gap lies in readings the plan leaves open.**

| Line | Mine, blind | First check | Met |
|---|---|---|---|
| 1 ratio at least 0.7 | 0.46 | 0.19 | both no |
| 2 per cent a year at twice the cost | -5.92 | -10.37 | both no |
| 3 share of twins beaten | 1.00 | 0.97 | both yes |
| 4 lead over own move, in errors | 1.35 | 1.11 | both yes |
| 5 quarters above zero | 5 | 5 | both yes |
| Word | CIRCLE HINTED, MONEY MISSED | CIRCLE HINTED, MONEY MISSED | same |

| Per cent a year unless said | Rule, mine / theirs | Own move, mine / theirs |
|---|---|---|
| Before cost | 21.77 / 17.39 | 8.39 / 6.24 |
| Cost | 13.45 / 13.42 | 13.65 / 13.66 |
| Funding | -0.80 / -0.92 | -0.93 / -0.94 |
| After all cost | 7.53 / 3.05 | -6.19 / -8.36 |
| Ratio | 0.46 / 0.19 | -0.32 / -0.43 |
| Largest loss by the hour, per cent of account | 14.0 / 14.7 | 26.6 / 27.6 |
| Link of the daily gains | 0.979 (largest day 1.1 points) | 0.998 (1.2 points) |

Twins: mean -9.8 / -10.5, width 6.5 / 6.7.

**Proof that nothing else differs.** With the first check's readings switched on in my program (`--theirs`), the daily gains of the rule, the own move and the mean twin agree with `days_left_alone.csv` (link 1.000000, largest difference 0.001, 0.012 and 0.0004 points of the account), all five lines come out to the printed digit, and the 200 twins agree one by one (link 1.000000, largest 0.02 points a year).

**The causes**, each measured as the share of the rule's stakes that moves when it alone is switched (no gain computed; how many points each carries was not computed, that would be further cuts of the rule on these quarters):

| Cause | Stake moved | The plan | Who is right |
|---|---|---|---|
| "Log number of people": theirs all holders of the coin plus one (r12_maps.py:35), mine those with two or more coins | 16.6% (link weights still 0.979 alike) | silent; "people" stands just before as holders of two or more | open. Theirs is the form learned and frozen |
| "Log usual trade": theirs the mean over the window's days (r10_map.py:245), mine the window's last day | 5.5% | silent | open |
| Beta: theirs centred on all 180 days, not on the coin's own days (r12_door.py:156-157) | 1.2% | silent on the estimator | open; mine is the usual least squares |
| Moves across a quarter's start: theirs reaches into a neighbouring quarter of the eight, and starts a day and six hours late elsewhere (r12_rule.py:37) | 1.0% | "a quarter that is not open" | theirs fits annex 1 and rule 10; the words should have said it |
| Second life of a ticker never ranked: TLM after 30 March 2023 (r12_door.py:59 names it TLMUSDT#1, maps say TLMUSDT; r10_map.py:228 keeps the first column only) | 0.23% | a coin on the list is ranked | **a fault of the first check**, small; no line turns on it as far as the sizes show |
| Log age from the end of the first bar of the symbol | 0.22% | silent | open |
| Own move fitted over linked coins only; 99th percentile of the half-spread over open bars only; twins' thirds by rank | none or next to none | | negligible |
| All together | 18.2% | | |

**What this says about the rule.** Two defensible readings of one sentence on size give 7.5% or 3.1% a year after cost. The word holds under both, but the money figure is soft.

Also checked: the map files read carry the hash of the settings; they hold 848 to 1,914 rows a window of addresses that stand on the wallet list, so no list was used, as the plan says. No look-ahead seen in r12_rule.py, r12_second.py or r12_door.py: beta, map and list end before the ranking.

**Unclear in the plan, to be written down before any further run:** which people are counted in the regression; how usual trade and age are taken; whether fallen coins enter the circle as zero (annex is silent, both programs did so); what "open" means at a quarter's start; the estimator of beta; that the days of a window bring the day before each with them (transfers of d and d-1; the key "d" alone names four).

The trade by hand above was made with my blind readings.
