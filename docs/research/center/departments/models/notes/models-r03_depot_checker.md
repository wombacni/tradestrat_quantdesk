# models-r03: second person on the depot "Coins ranked a week ahead" (commit 3f9fc35f, 29 Dec 2026)

**Verdict: go after the repair of finding 1.** The rule and the money agree with the read and with my own code. One fault would make the daily job fail on some days.

## Findings, by weight

1. **The job crashes when a coin is newly picked** (`quantdesk/coin_rank/book.py:263`, `"before": _r(old[j] / size, 12)`). `prices/` holds a coin only from the days on which a decision wants it, so a position opened on the last day in a coin not wanted in the 14 days before has no price at the start of that day.
   `before` is then NaN and `jdump` (`allow_nan=False`) raises. Nothing is committed, the job is red. Run day by day from a start of 9 November with the depot's own code: **3 of 21 running days** (10, 15, 25 November). A single run over the whole month, as in the builder's proof, does not show it.
   The next day usually mends it, unless another coin is new then. For a coin that comes back after more than 14 days, `before` is also a price weeks old.
   Repair: `_r(base / size, 12)` (`base` is the entry price for a new position). Tried in a copy: 0 failures in the same rehearsal. Add a test in which a coin is first picked on the second day.
2. **"A missed day is made up later with the same result" is not true once the month's funding file is out** (`run.py:247` before `:251`; `window.py:80`). November days, estimate against true funding: every row of every decision differs in inputs 37, 38 and 55.
   This is no look into the future of prices, but a day decided late can get other picks than a day decided on time (how many: not measured, no kept models yet). Repair: call `true_funding` after `make_decisions`, and say in the document that a gap across the publication still differs.
3. **Tests miss two grave faults.** In a copy, `tests/test_coin_rank.py` stays green (23 of 23) with (a) long the worst fifth and short the best (`book.py:135`) and (b) the whole day's half-spread charged from its first hour, a look ahead (`day.py:98`: the look-ahead test spoils the window, never the cutting of a day).
   Caught: neutralising left out (only by the tie test) and funding one hour late. The NaN of finding 1 is not caught either.
4. Small: a model file made for other inputs crashes the run (`run.py:106`, outside the `try`) instead of standing with `awaits_models` as the document says. "Free money below zero" is kept in `state.json` only, while step 8 of the plan wants the page to say it beyond five cases or 1%. The document says "some 100 perpetuals" without a spot pair; the tables of 25 December have 240 more than those of the 24th.

**Not ready at the time of the check** (the builder is at work): no kept model file of 2026 anywhere (only the made-up one), the private `coin_rank/` holds `book.json` alone, the workflow is not installed, the code is not on `main`, no program for the January fit is in this commit, three gaps in the document.

## What I repeated, and how closely

Own code (`scripts/research/center/models/check_depot/my_proof.py`), written and run before I opened the builder's proof files; I had read his summary table in the draft document. Day files, the read's stored forecasts, raw monthly funding.

| November 2026 | Mine | Other | Agreement |
|---|---|---|---|
| Sides, 180 decisions, 7,266 places | own steps 1 to 5 | depot's decision files, both sets | 0 differ, same perpetual, no coin on one side only |
| Daily returns, 30 days, book warmed up from 1 August | own steps 6 to 12 | the read, form `stakes` | largest gap 6e-7, correlation 1.0000000; sum of days 3.206% both |
| Same, warmed up from 1 October | | | gap 5e-5, correlation 0.9999987: age of the book (entry prices, free money), not an error |
| The depot's engine on my prices and picks | | own ledger | 5e-12 |
| Positions at the end (from 1 October) | 35 (13 long, 22 short) | document: 35 | same number |

Month from the read's daily file, which mine equals: Sharpe 3.0, largest loss 2.6% (a month says nothing about the rule).

Choices where the plan is silent: log returns for volatility; beta of the last ended day, at least 120 returns, cut then shrunk; market of the beta = coins with a forecast that day; of two live perpetuals of a coin the first by name. None moved a place.
Raw values: hourly prices, volume and trades of 60 coins a market on four days equal the archive's zips (perpetuals quoted per 1,000 keep the quoted price; `book.coin_of` turns it for display).

**Looking ahead: none found.**
- Window: everything after 08:00, 12:00 and 04:00 of three stored days spoiled (prices, volumes, half-spreads, funding, positioning, standstills): inputs, eligibility, volatility, beta, perpetual, half-spread and market columns of all decisions up to that hour unchanged, later ones changed.
- Cutting of a day (`day.one`): raw bars, metrics and premium spoiled after hours 1, 4, 8, 13, 23: 610 cases, no earlier row changed.

**First purchase** (rehearsal 9 November): 42 decisions; 1000PEPE, 9 long and 4 short parts, added by hand with the raw 01:00 open: ratio to the depot 0.99999996. All other coins equal the plain sum of their parts over the start price; 784 places, none left out; stakes 0.984 of the money, free 0.015.

**Money:** 10,000 dollars; the ledger identity holds (`view` checks it each run; my ledger agrees to 5e-12); a lost stake is zeroed once and taken from waiting parts (test against the read's engine). No free money below zero in the rehearsal.

**Day by day:** 21 days, no closed day changed, no false stop by `same_past`. The first day's purchase at the 00:00 price is named as provisional on the page. A missing, unsigned or wrongly signed model file stops the decisions (code and tests).

**Job path:** `quantdesk`, `config`, `scripts`, `pyproject` alone, no data store, no scikit-learn, December day files, random models: five days run, door passes, 1.8 GB, under a minute for the first run.

**Privacy:** the private repository is private (`gh repo view`); `book.json` passes `publish.problem`; no price or table in the commit; logs give counts and dates.

## Not checked

Forecasts through kept 2026 models (none yet; they are fitted anew and will not equal the read's). A run on GitHub. Whether `gh release view --json assets` lists more than 100 files (check once after the upload: the job fetches some 170). `coin_rank_seed.py days` and `lay` run by me, and seeded day files against live-pulled ones. The page in a browser. The eligibility of December against the research tables. No return after 30 November was looked at.

## Second round, commit d6b28860

**Go, after one line in the job.**

1. **Day by day** (`check_depot/rehearse_second.py`: the job's `run.main`, kept models of 2026, estimated funding in November, the true file on 1 December, only the fetch replaced): 31 runs, none failed, no decision or price file rewritten, no closed day changed before the true funding (27 then, as meant).
   The month in one run: 222 decisions, rows and notes equal; prices, funding, market columns, `tables.csv`, `book.json` equal; `state.json` equal in value (keys in another order).
2. **Late decisions:** repaired. In the one-go run days 1 to 29 were decided with the November file already there and are equal to those made in time; 216 used October, 6 November. Control with the old behaviour: 288 of 9,419 places differ.
3. **Tests:** 30 pass; fifths swapped (in the orders, or where chosen), half-spread of the whole day, no neutralising: each turns a test red.
4. **Funding estimate:** no later knowledge. Minutes after a payment spoiled 1,158 times: no earlier payment changed. Interest and hours come from month files published before (`from.csv`; files laid in by the seed count for every day, all before the first decision). The day files of seven days tried hold exactly `pull.estimated`; all 175 files fit their sums.
   The midnight price is looked up by the full name `symbol/coin/piece` in the day before, so a renamed or new piece finds none (read in the code).
5. **The job** (`deploy/private/coin-rank.yml`, read):
   - **To repair:** the first `actions/checkout` has no `ref`, so it takes the commit of the moment the run was *started*. A run that waits behind another (a start by hand beside a timed one) or a "re-run" of an old one works on an old `tables.csv`: it takes days again and uploads them with `--clobber`, then cannot push.
     A day file taken again is byte for byte the same only if nothing changed; one symbol more on the list gives other bytes (tried), and then every later run stops at "not the one whose sum stands in tables.csv" until mended by hand. Add `ref: main` to that step. By the documented behaviour of the action; not tried on GitHub.
   - Fine: a half upload or a failed run commits nothing and the next one takes the days again; a refused push ends red; a download that fails is caught by `trusted`.
   - Hardening, not needed now: `GH_TOKEN` with `contents: write` is in the environment of every step, also the one that runs code from the public `main`.

**Left:** that line; merge and installation; `ESTIMATE_EFFECT` and `MODEL_PROOF` still stand in the document. Not checked: the live fetch with minute premium, anything on GitHub.
