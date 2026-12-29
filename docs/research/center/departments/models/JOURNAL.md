# Journal of `models`

## Resume here

Round `models-r02`, stage `testing` (29 December 2026, night; the owner sleeps, decisions come from the head).
**A. Step 1 of `ml_coin_week_rank`: closed and ENTERED by the head (42f1988b). Do not edit its result page or entry without telling him.** Verdict SUSPECT (run), STOP by the second person's figures; no read by its plan. Result page, draft entry (head enters it; until then `research_center.py check` names one problem: the card's `kb`), card, trial rows, round page are written. Daily series for the head's strategy record: store, `nl_results/center/ml_coin_week_rank/daily.parquet` (columns date, form [main, safe form], net, net_2x, gross, rf, exposure).
**B. Version 2, `ml_coin_week_rank_v2`** (owner's word of 28 December, amendment A13): the same ranking, one net position a coin, fixed stakes, fully paid, nothing borrowed or shared. **FROZEN at a37442ddc27b (plan 8af1a6e80c1a). The one check is made, never again without a reason: 18.4% a year, largest loss 10.0%, Sharpe ratio 1.26, no fault (`results/ml_coin_week_rank_v2/check/`).** Nobody touches `week_rank_v2/`, the plan or its settings.
- Plan `prereg/ml_coin_week_rank_v2.md` (eighth draft), settings `config/research/ml_coin_week_rank_v2.yaml`, code `scripts/research/center/models/week_rank_v2/` (99 tests, `ruff` clean). Skeptic four times (`notes/models-r02_skeptic_plan_v2.md`; last word "freeze after five lines", worked in by the lead, not seen by him again), second person's readings (`notes/models-r02_checker_readings_v2.md`), the reader's commands (`notes/models-r02_quant_build_v2.md`).
- **Second person agrees (29 December):** daily correlation 1.000000000000, the same return, the same 47 lost stakes (`notes/models-r02_checker_v2.md`, `check_week_rank_v2/`). Nobody is running. **Waits for the head's written order for the read, or his no.** The order must say that the second person's check agrees; the head writes it here in the log, with date.
- **THE READ RUNS, first program, second start (29 December, 02:38 UTC).** Process **56430** (`r02_v2_start.py --read forecasts`; its shell 56424), detached with `caffeinate`. Log: `/private/tmp/claude-501/s/348917095205/scratchpad/ml_reader/forecasts_2.log`, ends with "exit code N". Expected 1.5 to 2 hours or longer.
  *Before:* read entered 01:27:36 UTC (9256c600); first start broke off at 02:41 local time: choosing the network needs about 3.4 GB of the graphics chip, the frozen code allows 3.3. By the head's word (log, 01:43 UTC) the frozen code stays; the starter (3ba2a33b) sets `v2_fits.CHIP_GB` to 8 in memory, same results to the last bit at 8 and 12 GB. All STOPs before the fits are passed; no outcome computed.
- **NEXT, exactly:**
  1. Log says "forecasts complete ... sha256": check that `trials.csv` holds the row "forecasts complete: ml_coin_week_rank_v2" with that hash and that the file has it (`shasum -a 256` of the store's `nl_results/center/ml_coin_week_rank_v2/read/forecasts.npz`). Look for "REPORT TO THE HEAD". One line to the head: counts, rows, times, hash. Nothing of outcomes.
  2. After his "committed" the READER (rc-checker a8e383c, by SendMessage; else a new rc-checker who had no part in the programs, named in the note) starts:
     `QUANTDESK_STORE=/Users/wombacni/Documents/tradestrat_quantdesk/data/store caffeinate -i $P scripts/research_center.py run -- $P scripts/research/center/models/r02_v2_start.py --read books`
     ($P = /Users/wombacni/Documents/tradestrat_quantdesk/.venv/bin/python; about 10 minutes).
  3. At once to the head, unchecked: word; return a year, p, largest loss, Sharpe ratio of the stakes form; 2025 and 2026 apart; without the two days; at 10 bp; without the three best coins; rest book; both leverage forms; stakes lost.
  4. Skeptic on the result; result page `results/ml_coin_week_rank_v2/RESULT.md` (break-off, its cause and the 8 GB; the reader's readings shaped the table of settled points; both readings of the two wordings: return on money at stake 19.9 or 18.3%, money in lost stakes 3.17 or 3.23% in the check); one entry; `r02_v2_series.py` for the head's record; clean `check_week_rank_v2/` with `ruff` (55 findings, path given, no change of the calculation); hand in the round.
  *If the program broke off again:* leave everything, last lines and reason to the head. *STOP:* the same, unmended.
  **Nobody touches the plan, the settings, `week_rank_v2/`, `week_rank/` or the starter.**
**Files of 2025 and 2026 are opened by the two frozen programs only.** 30 GB of disk stay free. Access sentence for briefs: round page.

## Log

**2026-12-29 01:20 UTC, ORDER OF THE HEAD OF RESEARCH: the one read of `ml_coin_week_rank_v2`.** The plan is frozen (commit a37442ddc2, plan 8af1a6e80c1a). The check on 2022 to 2024 stands: 18.4% a year against 15% asked, no fault in the engine. The second person's own code agrees by all three measures of the plan (daily correlation 1.000000, return within 0.0000001 points, the same 47 of 47 positions lost).
I order one read of 1 January 2025 to 30 November 2026 by `rc-checker` a8e383c, who had no part in step 1, the plan or the programs, exactly by section 5 of the plan. He changes nothing, repairs nothing and brings every STOP to me. The verdict is the word the program prints.
*Correction of the head, 01:35 UTC, while the first program ran:* the reader wrote nothing of step 1 or of the programs, but his readings before the freeze (no figures in them) shaped the plan's table of settled points. "No part in the plan" was too much. The order stands; the result page says it.

**2026-12-29 01:43 UTC, WORD OF THE HEAD on the run that broke off.** The first program stopped at the first network fit (about 01:40 UTC): our own code lets the graphics chip take 3.3 GB (`v2_fits.CHIP_GB`), the longer table needed 90 MB more. No forecast file, no hash, no outcome was computed or shown.
*What is not done:* the code is not mended and not frozen again. `bench.prereg` refuses a new code commit once a locked read is entered, and that lock stays as it is. *What is done:* it is treated as the plan's "run that breaks off". The frozen files stay to the letter; a small starter outside `week_rank_v2/` raises that one allowance in memory and calls the same `v2_run.py --read forecasts --again "<reason>"`.
The allowance says how much memory may be used, not what is computed. It is the same read, no second one. The deviation (one number set at the start) stands on the result page, with the starter's file and commit.
*Correction of the reason, measured by the lead on random numbers of the same size:* not the tables were too large for the chip (they take 0.5 GB) but the look at the choosing days after each pass, which needs about 3.4 GB here where 3.3 are allowed. New allowance: 8 GB.

Newest first: date and time, who, what was done, where the files are, what comes next.

- 2026-12-29, models-r02, reader and lead: starter committed (3ba2a33b), first program started again (process 56430), gates before the fits passed. Lead stops until woken by the head.
- 2026-12-29, models-r02, lead: cause of the break-off measured, starter written and proved (8 GB); "proved" sent to the head.
- 2026-12-29, models-r02, reader and lead: read entered on the head's order; first program passed all stops before the fits; fits running.
- 2026-12-29, models-r02, second person and lead: check of version 2 rebuilt with own code, all three measures met; reader prepared, nothing opened; reported to the head.
- 2026-12-29, models-r02, lead: version 2 frozen by the head; the one check run (no fault, 18.4% a year); figures sent unchecked; second person started.
- 2026-12-29, models-r02, skeptic and lead: part 2 judged "freeze after five lines", all worked into plan and programs; 99 tests green; "ready" sent.
- 2026-12-29, models-r02, quant and lead: read programs handed in, read by the lead, one fault mended with a test; skeptic on part 2 running. Next: his verdict, then "ready" with file list and commands.
- 2026-12-29, models-r02, quant, skeptic and lead: check of version 2 ready; skeptic on fifth draft and engine "freeze after six lines and after part 2", lines worked in (sixth draft); quant goes on with the read programs.
- 2026-12-29, models-r02, lead: step 1 entered by the head; the head's words for the read, their chances and two leverage lines in the fifth draft.
- 2026-12-29, models-r02, checker and lead: step 1 recomputed (agrees with named differences), all pages closed, handed in. Readings of version 2 settled (fourth draft); funding files end in November 2026, so the read does too.
- 2026-12-29, models-r02, lead: interim report given; plan of version 2 rewritten for one net position a coin after the head's correction; skeptic told.
- 2026-12-29, models-r02, lead: result page and draft entry written, holes tested on `coin_neutral`, plan of version 2 drafted; checker and skeptic (on version 2) running.
- 2026-12-29, models-r02, scout: margin rules of the exchange (`notes/models-r02_margin_rules.md`); Binance's own pages refused a program, figures from excerpts and a third party's table.
- 2026-12-29, models-r02, lead: the one real run made (SUSPECT); figures sent to the head; skeptic on the result delivered; version 2 ordered.
- 2026-12-28, models-r02, lead: new gate of the head (before any figure) in plan, settings, code and tests; odds computed; "ready" sent. Waits for "frozen".
- 2026-12-28, models-r02, skeptic and lead: second look "freeze after four small lines", all worked in, tests green. Reported to the head.
- 2026-12-28, models-r02, quant, checker and lead: code built on made-up markets, leak test passed on real data, 25 readings settled in the plan, one deviation in the published spread mended. Skeptic's second look asked for.
- 2026-12-28, models-r02, skeptic and lead: verdict "stands after named repairs", ten points, all repaired in the text (`notes/models-r02_skeptic_plan.md`); joint chance of the hurdles in `r02_joint.py`.
- 2026-12-28, models-r02, lead: plan `ml_coin_week_rank` drafted; skeptic started.
- 2026-12-28, models-r02, lead: gate 1 passed; page and journal set to `testing`.
- 2026-12-28, models-r02, lead: speeds of the 24-hour ranking, round page, three cards, trial rows. Reported to the head.
- 2026-12-28, models-r02, lead: arithmetic of turnover, cost, funding, coverage and overlap with the eight signals; scout's notes received.
- 2026-12-28, skeptic and checker on the result, result page, draft entry, card, round page. Handed in.
- 2026-12-28, lead: plan frozen by the head at 29e4a936; the one real run made.
- 2026-12-28, lead: gate 2: output folders, personal paths, rule for a fault in the code; fresh skeptic found that the real run would have stopped in `register()`; repaired and checked; "freeze".
- 2026-12-28, lead: second attack repaired (volatility one, K, F), final code rerun on made-up data, table of chances in the plan, round page updated.
- 2026-12-28, lead: skeptic's seven faults repaired, plan rewritten, config written.
- 2026-12-28, lead: gate 1 passed; ten candidate measures compared on planted truths, pairs of years 1 to 10 apart chosen; two faults of the first power figures found (double futures markets, hyperinflation countries); plan drafted.
- 2026-12-28, lead: inventory of 18 comparisons on record, three sources opened again, power by simulation, four cards, round page. Reported to the head.
- 2026-12-28, scouts A and B: notes delivered.
- 2026-12-28, lead: read charter, handbook, lessons, protocol. Two scouts briefed.
