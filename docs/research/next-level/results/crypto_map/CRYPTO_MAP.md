# The crypto map: which simple signals go with later returns of coins, from 15 minutes to four weeks

Exploratory, no tier. 166 tests fixed before the run, coins of the Binance archive with the dead ones, 2018 to 2024. Nothing dated 2025 or later was read.
Plan with every definition: `../../prereg/crypto_map.md`. This page reports **run 2**, on corrected tables (`crypto_archive@4284c263`). Run 1 stood on tables with
an error in five coins and is shown beside it; its result was known when the plan was amended, so run 2 is not blind. 1 bp (basis point) = 0.01%.

## The answer

**1. Hold coins, earn about as much as holding, lose clearly less? In 2018 to 2024: partly, with a trend rule. Not shown as an advantage that lasts.**
The rule holds each coin (without Bitcoin and Ether) only while it is above its price of 28 days ago, in small, volatility-sized parts. Largest fall 35%, against 81% for Bitcoin.
But it earned 6 points a year less than Bitcoin (24% against 30%). It beat the average coin, which lost money, by far. The six rules made for cutting losses (family R) all failed.

**2. A signal that trades often and pays after costs? No.** None of the 37 tests with holding times up to four hours pays. Several signals for one to three days exist before costs. The
coins you would hold gain 2 to 14 bp a trade on comparable coins (31 bp for low funding), and a round trip costs 24 to 28 bp. No long-only book of theirs passes.

**3. One of 154 price tests passes: the 28-day trend rule, narrowly.** It is not blind: an agent had screened 28-day trend on these years before the freeze (note S4 of the plan). Its last
condition, "adds something beyond simpler books", is met with t 2.17 where 2 is asked. Without March 2020 it is 1.28.

**4. The locked years 2025 and 2026 should stay closed for now.** The plan says to wait for `crypto_models` and `crypto_engine` anyway. For a trend rule those years are partly known, and too short to settle it.

## Holding against the rules

After 10 bp a side and the measured half-spread, 3 January 2018 to 31 December 2024, own recomputation (the run's figures agree within 1 point). In USDT; idle cash earns nothing.

| | Return a year | Largest loss | Average money invested | Round trips a year | Longest time without a position | Longest time below an old high |
|---|---|---|---|---|---|---|
| Bitcoin held | 30% | 81% | 100% | 0 | 0 | 1,045 days |
| Ether held | 22% | 94% | 100% | 0 | 0 | 1,149 |
| all eligible coins, equal parts | -6% | 92% | 98% | 248 | 32 days | 1,333 |
| **trend 28 days (T1, passes)** | **24%** | **35%** | 26% | 1,140 | 35 days | 895 |
| trend 14 days (T1, does not pass) | 30% | 42% | 27% | 1,679 | 48 days | 894 |
| Bitcoin held with 26% of the money | 12% | 31% | 26% | | 0 | 833 |
| breadth (O3) on the 20 large coins | 42% | 70% | 43% | 195 | 116 days | 1,212 |
| breadth (O3) on all coins | 55% | 65% | 43% | 937 | 116 days | 917 |
| Bitcoin's two averages (O2) on the 20 large coins | 22% | 73% | 52% | 142 | 99 days | 1,090 |
| Bitcoin's two averages (O2) on all coins | 29% | 76% | 52% | 635 | 99 days | 1,090 |

**Your measure** (return at least that of holding *and* largest loss at most two thirds of it), as the share of resampled histories in which both held:

| | against Bitcoin | against Ether | against all coins, equal parts | against the same coins, same sizing, no rule |
|---|---|---|---|---|
| trend 28 days | 36% | 50% | 81% | 85% (run: 87%) |
| trend 14 days | 42% | 56% | 84% | 85% (run: 84%) |
| breadth (O3) on all coins | 14% | 28% | 42% | 11% |

- **The loss half is well supported, the return half is not.** The loss was at most two thirds of Bitcoin's in 85% of the histories, the return at least Bitcoin's in 40%.
- **The run's 87% uses a weak yardstick:** the same coins sized by volatility, which earned 4% a year. Read it with the first column.
- **Year by year,** trend 28 days against Bitcoin: 2018 -19% (-75%), 2019 11% (94%), 2020 87% (302%), 2021 133% (60%), 2022 -29% (-64%), 2023 46% (156%), 2024 13% (121%). The rule
  wins in falls and trails badly in Bitcoin's good years.
- **What it asks of you:** about 100 coins, three round trips a day, positions of a few tenths of a percent, and up to two and a half years below an old high.

## Verdicts of the 166 tests

*Set* = left after the control for false finds (10% rate). *Pattern* = real by the statistics, but the long-only book does not pay after costs or adds nothing.

| Family | Tests | In the set | Verdict |
|---|---|---|---|
| T1 each coin's own trend | 5 | 7, 14, 28, 56 days | **28 days passes;** the other three "pattern"; 112 days open |
| T2 strength between coins | 18 | none | open |
| T3 strength against Bitcoin | 8 | 1: 28 days, better while Bitcoin is above its 50-day mean | pattern. On made-up markets this cell found "something" in 10 of 60 panels, and trend was screened before (S4) |
| T4 short momentum | 9 | none | open; after costs -14 to -15 bp |
| B1 balance of buyers and sellers | 18 | 1: 7 days, held 28 | pattern |
| B2 balance among coins that fell or rose | 8 | 2: fallen coins, held 24 h and 3 days | pattern |
| B3, B3L climax, forced closing | 10 | 1: buying climax, 3 days, negative | **warning** |
| B4 positioning | 17 | 7: share of accounts that are long (3), top traders against all (1), funding (3) | pattern |
| B5, B6, B7 levels, resting orders, large orders | 12 | none | open; the short B7 is empty by rule |
| D crowding as a warning | 3 | none | no power; one had too few months |
| K1b late followers | 3 | 1: 24 h, negative | pattern |
| K2 the day's extremes | 6 | 2: best and worst three, 24 h, both negative | worst: pattern; best: open (nothing in the second half) |
| K6 lottery coins | 5 | 1: 28 days, negative | open: the sign turns against equally volatile coins |
| K1, K3, K4, K5 | 24 | none | open; mostly no power; the two on first perpetuals had too few cases |
| P pairs, quiet markets | 8 | none | open |
| R drawdown rules | 12 | none | none passes |

**The falsifiers of the plan.** "Momentum in coins" is not met, thanks to the one pass. The others are met: no drawdown rule, no warning, no tradable balance, level, small-coin, pair, quiet-market
or short-term signal. "Re-choosing the settings helps" could not be tested: the choice was the fixed setting in all 47 months.

**The balance of buyers and sellers: your reading has the better sign.** All three finds of B1 and B2 say that more buying is followed by gains, most clearly among coins that had just fallen: +12 bp in
24 hours, +31 bp in three days, with the same sign in every year and size class. It does not pay: the coins you would hold gain 2 and 7 bp on their class. The number of *accounts* that are long says the opposite: the more, the worse.

## Recomputed with own code

Own eligibility, classes, betas, fills, funding, costs and chance figures from the hourly tables; no function of the test was used. Estimates in bp over the holding time (T1: a day).

| Test | Run 2 | p | Own figure | Own p, blocks of time | Own p, coins dealt again |
|---|---|---|---|---|---|
| T1 7 days | 4.3 | 0.0018 | 4.3 | 0.0013 | none by plan |
| T1 14 days | 7.2 | 0.0001 | 7.2 | 0.0001 | |
| **T1 28 days** | **5.6** | **0.0002** | **5.6** | **0.0002** | |
| T1 56 days | 4.2 | 0.0115 | 4.2 | 0.0120 | |
| T3 filter 28 days, held 7 | 203.5 | 0.0004 | 203.6 | 0.0008 | not done |
| B1 7 days, held 28 | 288.6 | 0.0072 | 288.6 | 0.0074 | <0.001 |
| B2 fallen, 24 h | 12.5 | 0.0002 | 12.4 | 0.0004 | <0.001 |
| B2 fallen, 3 days | 31.5 | 0.0006 | 31.3 | 0.0004 | <0.001 |
| B3 buying climax, 3 days | -60.2 | 0.0112 | -60.3 | 0.011 | 0.001 |
| B4 accounts long, 24 h | -13.0 | 0.0012 | -13.0 | 0.0010 | <0.001 |
| B4 accounts long, 3 days | -35.6 | 0.0016 | -35.6 | 0.0014 | <0.001 |
| B4 accounts long, 7 days | -62.6 | 0.0002 | -62.6 | 0.0004 | <0.001 |
| B4 top traders over all, 24 h | 14.5 | 0.0098 | 14.5 | 0.0058 | <0.001 |
| B4 funding, 24 h | -23.3 | 0.0006 | -23.3 | 0.0006 | <0.001 |
| B4 funding, 3 days | -68.2 | 0.0004 | -68.2 | 0.0004 | <0.001 |
| B4 funding, 7 days | -122.1 | 0.0010 | -122.1 | 0.0014 | <0.001 |
| K1b late followers, 24 h | -39.4 | 0.0004 | -39.3 | 0.0008 | <0.001 |
| K2 best three, 24 h | -50.8 | 0.0114 | -50.8 | 0.010 | <0.001 |
| K2 worst three, 24 h | -45.0 | 0.0008 | -45.0 | 0.0006 | <0.001 |
| K6 lottery, 28 days | -454.7 | 0.0020 | -455.3 | 0.0014 | <0.001 |
| *control:* T2 24 h, held 24 h | 4.2 | 0.42 | 4.1 | 0.43 | 0.034 |
| *control:* B1 24 h, held 24 h | 7.7 | 0.026 | 7.6 | 0.028 | 0.001 |

The code did what the plan says. The open question is what the finds are worth, not whether they were computed correctly.

## What fell in the probes

**T1, 28 days.** The gain over holding the same coins at the same average exposure survives nearly everything:

| | Gain a day | p |
|---|---|---|
| as tested, before costs | 5.6 bp | 0.0002 |
| after costs; after double costs | 4.8; 4.0 bp | 0.0006; 0.003 |
| filled one day later | 5.8 bp | 0.0001 |
| without the best month; without the best 1% of days | 5.3; 2.1 bp | |
| large, middle, small coins alone | 5.3; 3.9; 2.8 bp | 0.0004; 0.0008; 0.008 |
| on perpetuals 2021 to 2024, funding charged | 4.2 bp | 0.028 |
| signal moved by a random number of days (300 times) | 0.0 bp on average | real figure beyond all 300 |

- It is positive in all seven years, smaller lately: 2.2, 5.6 and 1.4 bp in 2022, 2023 and 2024, against 3.4 to 11.8 before. A third of the gain comes from five coins.
- **What does not hold up is "adds something".** The plan asks for an alpha with t of at least 2 on the other simple books, after costs. The run gives 2.17, the recomputation 2.16.
  From April 2020 on it is 1.28, from 2021 on 1.27. All of the margin comes from March 2020. In that crash fewer than 25 coins were eligible, so two of the three comparison books were empty by the plan's rule on group
  size. Had they held coins from 20 on, t would be 1.64. (In run 1: 2.08.)
- The 28-day trend book is itself one of the four comparison books, so this cell faces three, as the plan allows. The 14-day rule earned more and fails because it faces the 28-day book.
- Against Bitcoin held and a plain 28-day trend on Bitcoin together, its alpha is 9 points a year with t 1.0: not shown to be more than Bitcoin's own trend, spread over coins.

**Funding (B4)** is the strongest find between coins, and mostly not a forecast. Coins with low funding did better by 68 bp in three days, of which 25 bp are the funding payments themselves. A long-only book of the cheapest fifth
gains 5.6 bp a day on its class at 10 bp a side (interval -0.6 to 12.8). Before costs it gains 9.4 bp, 60% of that from funding received. Without 2021 it is 2.0 (-3.3 at the low end). At a perpetual's own fee of 5 bp the interval
lies just above zero (0.9 to 14.4), but the plan asks for 10 bp, and without 2021 it does not hold there either. Its largest loss is 85%, no less than holding.

**Accounts that are long (B4).** Without the most extreme 1% of coin moves the sign turns (24 hours and 3 days) or the effect shrinks from -63 to -7 bp (7 days). The signal moved in time does as well in 7% to 38% of the trials. Treat it as
not shown.

**Balance over 7 days, held 28 (B1).** 576 and 671 bp in 2020 and 2021, 79 to 136 since. Nothing in small coins (-42). Handing whole signal histories to other coins does as well in 8% of trials. The book misses its interval by
a hair (own figure 3.2 bp a day, -0.5 to 7.6). *Fallen coins (B2)* are steadier, but over 24 hours other coins' histories do as well in 11%.

**Strength while Bitcoin is above its mean (T3).** Without the extreme 1% of coin moves 88 of 204 bp are left; the run's own trimmed mean is 12.

**Lottery coins (K6).** A taste for volatility: against equally volatile coins the sign turns (+77 bp). Signals moved in time do as well in 23% of trials.

## The negative finds: coins to avoid, not coins to sell

- **Small coins after an extreme day (K2), late followers (K1b), and any coin after a buying climax (B3)** do 39 to 60 bp worse than comparable coins over one to three days. The best and the worst three of the
  day both fall behind.
- **They are reasons not to buy.** Holding the other coins instead earns 1.5 to 8 bp a day before costs, below the cost of a trade.
- **Selling them short was not a planned test,** and the plan never counts shorts. On spot it cannot be done here, since nobody lends these coins in the data. On perpetuals the effect mostly disappears: -12 and -17 bp instead of
  -51 and -45 (K2), -12 instead of -39 (K1b). A short of the day's best three, held three days, comes to 0.5 bp a day at 5 bp a side (-17 to 18) after funding and costs. Heavy volume without a move, a find in run 1 only: -91 bp on
  spot, -20 on perpetuals. The buying climax holds on perpetuals too (-54 bp in the run); its short was not computed.
- A reversed trade would be a new hypothesis with its own plan. On these figures none is worth one.

## Run 1 against run 2

Five spot coins changed the unit of their price after a halt of about four days (DREP, BTCST, SUN, COCOS, QUICK). The tables read it as a price move, up to a thousandfold. The correction ends the old coin at the swap and starts a new one.

| Test | Run 1: bp, p | Run 2: bp, p | |
|---|---|---|---|
| T1 7, 14, 28, 56 days | 4.3, 7.2, 5.6, 4.2; p 0.0018, 0.0001, 0.0002, 0.0116 | the same; p of 56 days 0.0115 | unchanged, 28 days passes in both |
| B4, all seven | see the table above | identical | perpetuals had no such case |
| K1b 24 h | -39.7, 0.0004 | -39.4, 0.0004 | unchanged |
| K2 best three, 24 h | -60.2, 0.0048 | -50.8, 0.0114 | weaker |
| K2 worst three, 24 h | -53.9, 0.0004 | -45.0, 0.0008 | weaker |
| B3 buying climax, 3 days | -70.3, 0.0076 | -60.2, 0.0112 | weaker |
| T3 filter 28 days | 380.7, 0.0004 | 203.5, 0.0004 | half as large |
| K2 best three, 3 days | -111.8, 0.0010 | -82.2, 0.0296 | **left the set** |
| K2 worst three, 3 days | -91.2, 0.0062 | -62.1, 0.0172 | **left the set** |
| K5 heavy volume, 3 days | -118.4, 0.0034 | -91.2, 0.0166 | **left the set** |
| B2 fallen, 24 h | 12.5, 0.1752 | 12.5, 0.0002 | **entered the set** |
| B2 fallen, 3 days | 16.7, 0.4614 | 31.5, 0.0006 | **entered the set** |
| B1 7 days, held 28 | 213.2, 0.1306 | 288.6, 0.0072 | **entered the set** |
| K6 lottery, 28 days | -276.0, 0.2708 | -454.7, 0.0020 | **entered the set** |

**What the fault had done.** One coin, DREP, stood in 18 decisions of late March 2021 with a "gain" of up to 11,976% over three days. Whatever was compared with it looked bad, so extreme and heavily traded small coins got a false extra loss of
10 to 30 bp. In sorts of all coins it added noise and hid effects: the smallest gain that a sort by 28-day strength could detect over a week fell from 415 to 100 bp. The return of holding all coins with weekly resets fell from +1% to -4% a year. The one pass does not depend on it, but its
comparison books did. All tests stand in `recheck/run1_against_run2.csv`.

## Tests without power

"Open" means "not shown with these data and tools", not "nothing there".

- **37 tests were named before the run:** all of T1, the two Bitcoin filters, all of D, the short forced closing, and 26 of the 38 small-coin tests. T1 passed in spite of it; the rest are "hardly asked".
- **Real coins are noisier than the made-up ones.** By the run's own error figures 37 further tests miss the plan's line for power, 60 of the 117 middle and long tests in all: 13 of T2, 3 of T3, 4 of B1, 2 of B2, 2 of B3, 4 of B4, all of K2, the size premium and P3.
  So the "open" for strength between coins (T2) is weak evidence too. List: `recheck/power.csv`.
- **The short level had power for its sorts.** The largest effect of a sort before costs is 2.8 bp over 4 hours (balance of 4 hours); a round trip costs 14 to 15 bp. The best figure of all after costs is one block of the day (04:00 to 08:00 UTC):
  +19 bp before, +4 bp after, p 0.44.
- **Drawdown rules O2 to O5 have no power** by the plan. Three of these four did worse than plain volatility sizing in the worst weeks on the large coins: leaving at set moments softened the bad weeks less than always holding less. O6, the mean of all, came closest (p 0.17 and 0.23).

## Deviations and choices the plan does not state

1. **The run was done twice;** the amendment of 27 December explains it. The register holds the rows of both: 166 tests twice, and 33 books. The tests count once.
2. The alpha of point 5 for T1 rests on March 2020 to 2024, not on 2018 on: the comparison books begin with the first month of 20 eligible coins.
3. "Full holding" in the owner's measure for T1 is the same coins *with* volatility sizing. The table above adds Bitcoin, Ether and the plain basket.
4. In B1, B2, B4 and K6 the comparison coins are those with a value of the signal; in K6 the market is the small coins alone, not all eligible coins. Recomputed as written: -447 instead of -439 bp for the lottery cell.
5. K1b measures the lag with the beta to all coins, not to the large ones.
6. The run warns of 0 divided by 0 in the ratio of top traders to all accounts. Such values are left out; no effect.
7. The log's "rests on few events" is set for every find between coins. The figure divides by a mean near zero, so it says that tails are large. The probes above are the better guide.

*Described only:* a price is touched less often at a volume node than at the empty mirror point (-1.8 to -2.3 points), and holds slightly more often there (+2.0 and +1.1 points).

## Does anything deserve the one read of 2025 and 2026?

**Not now, by the plan and by the figures.** Only the owner can order it.

- The plan lets the map's pass wait until the two sister tests have run, and asks for a paper-account period on top, because trend on Bitcoin and Ether in 2025 and 2026 is known to have lost against T-bills.
- **What the read could show:** whether the rule broke, and whether its largest loss stayed small. 723 days detect a gain over equal exposure of about 8 bp a day (29 points a year) with 80% probability. The rule showed 5.6 in the
  tested years and about 3.0 since 2022. If 5.6 is true, a one-sided test at 5% would confirm it with a chance of about 64%; if 3.0 is true, about 28%.
- **What it could not show:** that the rule earns as much as Bitcoin, or that it adds something to a simple trend on Bitcoin.
- If it is ever ordered, the scan for token swaps (`scripts/data/crypto_swaps.py --scan`) has to run on the files of those years as part of the read.

## What follows

- **T1, 28 days** goes on the list and waits for `crypto_models` and `crypto_engine`. It meets the owner's conditions for a proposal (at least 24 round trips a year, never flat for more than 60 days). My advice to the lead: treat it as a loss-cutting way
  to hold coins, not as a source of extra return, and compare it on paper with a plain 28-day trend on Bitcoin.
- **Nothing else goes further.** No threshold is tuned on this result. A changed definition is a new version with its own plan.
- Low funding is the one near miss with a reason behind it. It is carry with the risk of holding coins, and the owner has not asked for it.

## Limits

- One exchange, two market cycles, one factor behind nearly all coins. Trend had been screened on these years, and run 1 was known before run 2.
- Orders are assumed small (USD 500 at the volume floor). Spreads are estimated from trades.
- **Recomputed on their own:** the 20 finds, the three that left the set, two controls, holding, T1, O2 and O3. **Not recomputed:** the short level, D, K1, K3, K4, B5 to B7, pairs, O1 and O4 to O6, the waiting orders, the geometry.
- Figures of the recomputation: `recheck/`; code: `scripts/nl/tests_crypto_map_recheck/`. The placebos by moved and handed-over signals use one decision a day and 100 draws (T1: 300).
