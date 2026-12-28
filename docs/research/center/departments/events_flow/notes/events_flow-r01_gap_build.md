# events_flow-r01: the program of `ef_gap_auction`

**State: run, once, 29 December 2026, 0:21 to 0:23, on the frozen commit ffd6b09d3e (freeze 2026-12-28T23:18:33Z). Figures unchecked; the result page is the lead's.**

- `gap_run.py run`: 147 seconds, no fault, verdict of the program AGAINST, 82 looks in `trials.csv`. Largest memory 4.35 GB, a little over the desk's 4 GB.
- Data: `alpaca_auctions@12e9afe7`, `alpaca_daily@57e2efb8`, `us_panel@0d9b2563`, `databento@21ad374a`, `alpaca_minutes@9d5da84d`. Openings over 40%: all 50 kept by the lead.
- Written by the program: `docs/research/next-level/results/ef_gap_auction/` (`result.json`, `cuts.csv`, `counts.csv`, `account.csv`, `versions.json`). In the store, `nl_results/center/ef_gap_auction/`: `market.parquet`, `daily.csv`.
- `paid_gap.py` (after the run): the account fully paid, `account_fully_paid.csv`; in the store `cases.parquet`, `daily_fully_paid.csv`, `daily_plan.csv` (ret, ret_2x, ret_gross, exposure, net_exposure, n_pos, rf). It rebuilds the cases from the
  run's market table and stops unless net lead and account come out as in `result.json` (they do). Recomputed with the smaller place, not halved: cost falls with the place, more money is lost to whole shares. It does not carry the name `gap_paid.py`,
  because the frozen program refuses to work beside a `gap_*.py` that was not frozen.
- **Fault in a label:** the Sharpe ratio "above T-bills" in `result.json` has no T-bill taken off (-0.98); `account.csv` has the right one (-1.06). No verdict hangs on it; the frozen file was not touched.

28 December 2026, quant. Before the run no return of a real stock after an opening was computed. Code: `scripts/research/center/events_flow/gap_*.py`; settings: the plan's `config/research/ef_gap_auction.yaml` and
`config/research/ef_gap_auction_build.yaml` (readings of section 9, with the number of the point). This part holds for the last text of the plan; the two parts below it are history.

**My own slips.** (1) First pass: volumes of 9:30 to 9:44 counted on order days when only data to 9:27 was allowed; no price. Since allowed for the description.

## The checks on the real auctions (`gap_run.py checks`, 163 seconds)

Order set of the plan, February 2017 to 2021: **55,928 order days** (purchases 5,598 a year, median 9 a day, most 690; short sales 5,879, 14, 598; ten a side: 1,910 and 2,212). Fills were not counted.

- Nasdaq-100 against the cross, days without a gap, eligible stocks: 0 of 75,042 differ by more than half a bp.
- Repairs, each after the one before:

| | Order days | NYSE | Nasdaq | 2017 / 18 / 19 / 20 / 21 |
|---|---|---|---|---|
| no auction data | 0 | | | |
| no opening auction by 15:30 | 10 | | | 1 / 6 / 0 / 3 / 0 |
| (i) print under a quarter of the usual one | 11 | 5 | 6 | 2 / 2 / 1 / 2 / 4 |
| (ii) outside its own minute and the one before | 2 | 2 | 0 | 0 / 0 / 1 / 1 / 0 |
| (iii) raw step and panel step apart | 16 | 14 | 2 | 1 / 1 / 0 / 10 / 4 |
| (iv) closes of the day before apart | 16 | 13 | 1 | 0 / 0 / 0 / 16 / 0 |
| left | 55,873 | 34,988 | 20,838 | 6,536 / 8,650 / 8,476 / 19,803 / 12,408 |

  (iv) for the close of the day itself is not counted: it lies after the entry. (i) could not be applied on 33 order days (fewer than ten earlier prints), (ii) on 2.
- Description, more traded later: NYSE 1.97% of order days (2.6 / 2.5 / 2.2 / 1.3 / 2.2 by year), Nasdaq 3.09%. The 2.6% and 4.3% of the plan are from a wider set (with results of the night and turnover under 5 million).
- **Repair (iii), all 16 looked at (`check_steps.csv`).** Ten: the raw daily close of the evening before is wrong and the panel's price is right; the case is good and lost for nothing, known the evening before.
  HR on 12 and 13 October 2021: the *panel's* price of the evening before is 3 to 4% off (official and raw close agree), so the order is false. MRK 3 June 2021 and IBM 4 November 2021: raw and panel step differ by 4.5 points with no
  event in the lists on that day (a spin-off by its look), so the order is false. GAP 7 April 2020 and OPI 26 October 2018: the same pattern, cause not found. So (iii) is needed. One path to the outcome exists in it: where the sources dispute an event, `us_panel.decide` takes the smaller close-to-close move, which uses the
  close of the day. That can touch at most the last four cases.
- **Openings over 40%:** 50 on all eligible stock-days, four of them order days: OII, OXY, WPX (9 March 2020) and PEB (9 November 2020), `over40.csv` in the store, columns verdict, second_source and reason empty. The raw first trade is far from the auction on
  OII, WPX and PEB (10, 16 and 24 points nearer to the last close), because the NYSE opened them at 9:33, 9:52 and 9:41; their prints are three to ten times the usual size. The second vendor shows the first trade, not the auction. No fault of the data is shown.

## Made-up markets on the last text

Bp a day, both legs, before cost. "False gain" = lead less the lead of the same market with true prices. The program states an error of 3.5; the spread over 200 markets is 3.5.

| Planted | Markets | Lead | Verdicts and remark |
|---|---|---|---|
| nothing | 100 | -0.6 (error 0.4) | worth a read: none (95%: under 3%); account -6.4% a year |
| a gain equal to the cost (net zero) | 200 | 7.1 (0.3) | **worth a read 4.0% (1.4)**, p at most 0.05 in 4.0% (1.4) |
| 13.5 bp | 200 | 13.2 (0.3) | **worth a read 48% (3.5)** |
| small false NYSE prints on 5% of days | 80 | -0.5 (0.4) | all found; false gain 3.9 (0.1) without repairs, **0.1 (0.1) repaired** |
| false NYSE prints of usual size on 1% of days | 40 | 0.2 (0.6) | none found; false gain 0.6 (0.1): the open point of section 4 |
| large later minutes on 30% of the order days that end badly | 40 | -0.3 (0.6) | false gain **0.0**; the old rule would have added **19.6 bp (0.3)** |
| the same, at a gain equal to the cost | 100 | 6.8 (0.4) | worth a read 3.0% (1.7); false gain 0.0, old rule 19.1 (0.2) |

The small prints are small by construction (0.5% to 20% of the usual size): this proves the program, not that real false prints are small.

## Tests

`gap_test.py`: 35 of 35 pass (27 by hand, 3 on the small made-up store, 5 on made-up markets).
- Hand cases for every point of section 9 that touches the code: M, 6 and raw daily close; largest O of any exchange, Q only without an O; 15:30:01; a day without auction data; 1% of range; a stock over 40% away is no like stock; a dividend of 5%;
  the false days with 14 sessions; the usual size with a split; the last 60 sessions of a company; early closes in the account.
- Repairs (i) to (iii) do not move when everything after the print's own minute is replaced by noise.
- **Look-ahead.** Made-up store: everything after 9:27 of a day replaced by noise, five days, orders equal to the last digit, and a changed price before 9:27 does change them. Real store: eight days rebuilt from data cut at 9:27, equal to the full table.
- **Stop.** `gap_run.py run` stops without the head's freeze; one real label among made-up ones stops every join; a freeze record alone is not enough, settings and code must be those of the frozen commit.
- The freeze tool parses the plan. Nothing was frozen.

## How to run

1. `over40.csv` gets `keep` or `out` with a reason in every row, otherwise the run refuses. 2. The head freezes, with the plan, both settings files and `gap_*.py` committed. 3. `gap_run.py run`, once.
Expected 5 to 10 minutes: morning table 70 seconds, checks 163 seconds with it, tables 5 seconds on a made-up market of real size; the later minute prices are not measured.
**Not proved:** the closing prints and the join of the real data (they need the freeze), memory of that join.
On NYSE names a false print of normal size before November 2020 cannot be seen by anything here.

---

# History, first pass (void where the plan was changed)

## To settle before the freeze

**A. The plan cannot be frozen as it stands.** `bench.prereg` refuses the line `unit: day` ("'window', or leave it out"). Without this line the file parses. Not changed by me.

**B. The soundness rule misses the known fault (question 2).** The plan calls a print sound if it holds half of its own minute **or** a quarter of the largest minute, and says a small early trade
fails this. It fails only if its minute is busy. A few hundred shares printed alone in a thin 9:30 minute, with the auction minutes later, hold more than half of their own minute and pass. On the
plan's real NYSE order days the largest minute comes later and is at least five times the first bar on **14%** (Nasdaq 1.5%); the whole first bar then has 3,900 shares in the median.
Made-up markets, false prints on 5% of NYSE days, 80 each: see the table. My advice: `largest` (a quarter of the largest minute alone) or `and`. Coded: `or`, as written.

**C. The auctions are not in `config/datasets.yaml`,** so they have no version code; the program makes one from the files. The meaning of the closing codes (M, else 6) and the letters of the exchanges are
from memory, like the plan's Q and O.

## Questions, with the reading that is coded

One key each in `ef_gap_auction_build.yaml` unless a place is named.

| | Question | Coded |
|---|---|---|
| 1 | Which print is the official close? The plan names only the opening codes | `closing_condition`: M, else 6, of the exchange that sent the opening |
| 2 | Sound: "or"? (B above) | `sound_rule: or` |
| 3 | Do the repairs also clean the like stocks? | `repair_like_stocks: true` |
| 4 | "Official close and raw daily close over 1% apart": the exit, or also the last close? | `close_apart_days`: both days |
| 5 | Median turnover of 20 sessions: all 20 needed? (the counts took 10) | `least_turnover_sessions: 20` |
| 6 | Last close after a pause in trading | `most_days_since_last_close: 5` calendar days, as in the data note |
| 7 | Evening form "steps 1 to 4": stocks with results of the night in? Against which like stocks? | `evening_form_with_results: true`; the like stocks of the main form |
| 8 | A day without a fill in the daily series: left out or zero? | `days_without_fill: out`; both legs = mean of the legs with a fill |
| 9 | FALSE PRICE for the NYSE "stands only outside, i.e. is zero or below inside": also if the NYSE lead is zero or below as a whole? | `nyse_false_price_needs_positive_lead: true`. Otherwise a market without any effect would be called a false price half of the time |
| 10 | Condition 3: drop the orders of the list that gaps in their direction, or the whole day? | `condition3_unit: case` |
| 11 | "A tenth of the account": of the evening before, or always 2,500? | `compounding: true` |
| 12 | Cost of the SPY hedge (shown form) | `spy_hedge_cost_bp: 7`, and the net exposure is known at once |
| 13 | "Open of the second minute bar after it" where minutes are missing | `second_bar_after: 2`: first bar at least two minutes after the auction's minute |
| 14 | Equal distance at the cut to ten | `tie_break`: alphabetical (`gap_orders.orders`) |
| 15 | The feed marks few special dividends as special | `special_dividend_from: 0.05` of the last close: out. Two stock-days more than by the feed and the event list |
| 16 | Listing exchange when no exchange or several sent Q | several: security master; none: security master, then the exchange of the last day with one Q (`gap_prints.official`). O prints of other exchanges never count |
| 17 | Cross control: which like stocks and exit? | the same in both runs (official), only days with both prices; the difference is the price alone (`gap_controls.cross_control`) |
| 18 | "Fewer than 20: all stocks of the list without an order": also those with results? | no (answer 6 of the plan) (`gap_lead.yardstick`) |
| 19 | Whole shares: counted at which price? | at the limit, known before the auction (`gap_account.whole_shares`) |
| 20 | An order whose data are repaired away: does the next stock take its place among the ten? | no, the order was sent; it counts as not filled |
| 21 | "Print is itself the largest of the first 15 minutes" | its minute is the largest one and it holds at least half of it (`gap_prints.firmest`) |
| 22 | "Days on which the list itself moved more than one ATR" | median of the list, last close to official close (`gap_show.section7`) |
| 23 | A print whose minute has no bar | unsound, counted apart |
| 24 | The false days of the data note | its seven days, JWN's bad print, and WYN and GRUB as days of a new share; the 15 sessions after are out |
| 25 | Last close: the closing auction or the panel's price (raw daily close, repaired)? | the panel's price: the orders can then be built and counted before the freeze (`gap_load.evening_of`) |

After the code was finished I read the checker's own reading (`events_flow-r01_gap_readings.md`) and changed nothing. The two codings differ in: last close (25; he takes the auction), listing exchange (16; he takes
the exchange of the evening's closing auction), stocks with results in the fallback of the like stocks (18; he keeps them), the second bar (13; he takes the second bar that exists), and a chance rule for the NYSE (9; he fires
whenever the inner group is zero or below, whatever the rest).

## Made-up markets

1,510 stocks, 1,219 days, about 6,500 orders and 2,200 filled stocks a year and side (plan: 6,007 and 6,332 orders, 2,570 and 2,166 filled). The program states an error of 3.5 bp for both legs; the spread of its results over 600
markets is 3.5 (plan: 3.6). Bp a day, both legs, before cost. "False gain" = lead less the lead of the same market with true prices.

| Planted | Markets | Lead before cost | Verdicts | Remark |
|---|---|---|---|---|
| nothing | 200 | -0.3 (error 0.2) | worth a read: none of 200 (95%: under 1.5%); AGAINST 93.5%, FALSE PRICE 4.5%, STOP 2% | account -6.3% a year |
| a gain equal to the cost (net zero) | 600 | 7.5 (0.1) | **worth a read 4.5% (0.8)**; p at most 0.05 in 6.0% (1.0) | the honest size of the test; aim 5% |
| 10 bp | 300 | 9.8 (0.2) | worth a read 14.7% (2.0) | plan's table: 19 |
| 13.5 bp | 300 | 13.3 (0.2) | worth a read 48.7% (2.9) | plan's table: 56 |
| false NYSE prints on 5% of days, in a busy minute | 80 | -0.5 (0.4) | worth a read: none | all found; false gain 4.0 without repairs, **0.1 (0.1) repaired** |
| the same, alone in a thin minute | 80 | 2.3 (0.4) | worth a read: none | **none found with `or`; false gain 2.9 (0.1) stays.** With `and` or `largest` all found, 0.1 (0.1) |
| the same, with a gain equal to the cost | 80 | 9.7 (0.4) | **worth a read 16.2% (4.1) instead of 4.5%** | what the hole of question 2 would cost |
| false prints on 5% of Nasdaq-100 days | 80 | -0.3 (0.4) | FALSE PRICE by the cross 45% (5.6) | drop 2.9 bp: just under the threshold of 3 |
| false prints on 20% of Nasdaq-100 days | 80 | 0.5 (0.4) | **FALSE PRICE by the cross 95%** (2.4) | drop 10.8 bp; repaired lead of all names moves by 1 bp or less |
| every list that opened lower falls on by 0.8 ATR | 100 | -0.6 (0.4) | worth a read: none | account -10.6% a year: the unhedged book carries it, the lead does not |
| the same, order stocks swing 1.28 times | 100 | -1.0 (0.4) | worth a read: none | |

**The NYSE rule (question 9) also fires by chance** when there is little to find: 4.5% (1.5) of the markets without effect, 2.0% (0.6) at a gain equal to the cost, none of 300 at 13.5 bp.
The made-up markets are mine: orders, fills and errors are fitted to the plan's counts, not the shape of real false prints.

## Tests

`gap_test.py`: 29 of 29 pass (22 by hand, 3 on a small made-up store in the layout of the real one, 4 on made-up markets).
- **Look-ahead.** Made-up store: everything after 9:27 of a day replaced by noise, five days, orders equal to the last digit; a changed price before 9:27 does change them. Real store: eight days between
  2017 and 2021 (692 orders on 9 March 2020) rebuilt from data cut at 9:27, equal to the full table.
- **Stop.** `gap_run.py run` stops today. A single real label among made-up ones stops every join. A freeze record alone is not enough: settings and code must be those of the frozen commit.
- Last close and ATR equal the data engineer's `day.parquet` on every stock-day that both have (1,817,009 and 1,816,609).

## Real orders (known by 9:27, nothing later)

1,585,218 eligible stock-days. Purchases 5,687 a year (median 9 a day, p90 31, most 691), short sales 5,991 (15, 43, 598); the plan's 6,007 and 6,332 had no turnover filter. Ten a side: 1,931 and 2,231.
`$QUANTDESK_STORE/nl_results/center/ef_gap_auction/morning.parquet`, `pre.parquet`; made-up results in `made/`.

## How to run

1. `gap_test.py`; 2. `gap_run.py checks` when the auctions are there (openings, crosses, sizes; no later price): writes `checks.json`, `check_soundness.csv`, `over40.csv`; 3. each opening over 40% gets `keep` or `out` in
`over40.csv` by hand, otherwise the run refuses; 4. the head freezes, with plan, both settings files and `gap_*.py` committed; 5. `gap_run.py run`, once. Morning table 73 seconds (measured), test and tables about 5 (measured on a made-up
market of real size); reading the auctions and the minutes after the opening is not measured, I expect 5 to 10 minutes in all.

**Not proved:** the readers on the real auction files (never opened), memory with all prints loaded, the version code of 43 GB of minute bars.

# Second pass, 28 December, night: the code brought to section 9 of the plan

**Found while testing the reader (counts and sizes only, no price loaded): the codes Q and M exist only from December 2020.** Before that the service sends O (opening print) and 6 (closing print) alone.
In 2021 M comes from more than one exchange on 94% of stock-days (Arca and the second Nasdaq letter send tiny ones). So point 9 as written ("the exchange that sent M on D-1, else the security master") rests on today's
security master for four of five years. Code 6 comes from one exchange on 98% of days in 2018 to 2020. Work in progress; see below.

**Point 9 as written loses the vanished companies.** `gap_reader.py`, order days known by 9:27 (55,928), openings only as "there or not":

| Listing exchange from | Order days with an official opening | Companies that ended later (8,966 order days) | the others |
|---|---|---|---|
| M on D-1, else security master (point 9, coded now) | 76% (2017) to 94% (2021) | **16.5%** | 95.8% |
| M on D-1, else 6 on D-1, else security master | 99.9% every year | **99.9%** | 99.9% |

The security master holds no exchange of these years for most dead companies. One switch, `prints.listing_codes: [M, "6"]`. Frozen as written, the test would be one of survivors.
