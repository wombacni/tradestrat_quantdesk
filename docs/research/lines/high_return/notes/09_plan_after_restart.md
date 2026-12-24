# Plan of 24 Dec 2026, held until the owner's go after the laptop restart

The owner asked on 24 Dec (afternoon) that the orders below be planned and written down, and started only when he
says so after restarting the laptop. Nothing in sections 2 to 5 is to be run before that go. A fresh session
reads this note, `08_rs_onset_brief.md` and `docs/WORKPLAN.md` and can continue from them.

Setup for every command: worktree `/Users/wombacni/Documents/tradestrat_quantdesk/.claude/worktrees/determined-lovelace-e779e9`,
`export QUANTDESK_STORE=/Users/wombacni/Documents/tradestrat_quantdesk/data/store`, Python
`/Users/wombacni/Documents/tradestrat_quantdesk/.venv/bin/python`. Keys are loaded only inside the command that
needs them (`set -a; . /Users/wombacni/Documents/tradestrat_quantdesk/.env; set +a`), never printed; Alpaca's
market-data host only, never the trading API. The laptop must stay awake for long runs (`caffeinate -i`).

## 1. State at the restart

| Item | State | To resume |
|---|---|---|
| `x_rs_onset_map` (first map) | finished, merged (PR 60) | nothing |
| Alpaca minute archive | finished and prepared, 1,062 of 1,063 symbols, 23 GB; 8 symbol-years failed, FBHS not served | optional: `scripts/data/alpaca_minutes.py pull --group stock` again picks up the 8 failed years, then `prepare` |
| Cost check (branch `research/cost-check` in worktree `../cost-check`, commit be5fabf, not pushed) | was running, about 12,500 of 28,680 readings at 15:02 UTC, resumable | section 2 |
| `x_rs_filter_map` (second map, with the learned-model block) | plan being written (Phase A), nothing computed | section 3 |
| German mid caps (`ext/de_midcaps`) | search for dead-name sources and download begun, stopped for the restart; state in `ext/de_midcaps/STATE.md` and `docs/research/notes/de_midcap_data.md` | section 4 |
| Wider stock universes | plan only: `docs/research/notes/stock_universe_data.md` | section 5 |
| Branch `research/rs-filter` | holds this note, the standing rule in `docs/WORKPLAN.md` and `CLAUDE.md`, and the agents' plan files | commit what is uncommitted, push |

## 2. Cost check (the owner's order: are the desk's cost assumptions too high or too low)

1. Resume: in `../cost-check`, with the keys loaded as above:
   `caffeinate -i $PY scripts/research/cost_check.py` (it continues from `nl_results/cost_check/full.jsonl`; about
   170 readings a minute, so roughly 1.5 to 2 hours for the rest).
2. Read the summary; fill `docs/research/notes/cost_check.md` (template with the pilot numbers is there); verdict
   per assumption: too high, about right, too low (pilot: SPY and IWM median 0.23 bp, large stocks 0.60, smallest
   index fifth 6.20, small stocks 4.55).
3. Knowledge-base entry `x_cost_check` (exploratory), `scripts/knowledge_base.py render`, ruff, pytest, synthetic
   pipeline, merge main, PR, merge after green checks.

## 3. Relative-strength line: second map `x_rs_filter_map`

Why: the first map found that the owner's pattern is necessary but not sufficient (74% of the yearly winners show
the 3-month onset before half their run; 5.0% of the stocks that show it become winners, against 5.1% of all).
The second map asks which information known on the signal day separates later winners from the rest, checks the
two hints of the first map on 2019 to 2021, tests intraday information, and lets learned models (linear, trees,
a small neural net, a sequence net on the last 252 days) say which patterns matter. Development to 31 Dec 2021,
locked 3 Jan 2022 to 11 Dec 2026, unopened.

Designer's hand-back of 24 Dec (plan hash 552c547387ac, not yet frozen): 17 filters on 3 base events (5,478,
3,250 and 7,120 events), 5 intraday filters, learned block with 51 features, 5 models and 2 targets on test years
2011 to 2021; at most 106 cells and 251 tests (the line: 241 and 727). Run time, calculated: block 0 five
minutes, filters 1 to 2 hours, intraday 1 hour, models 4 to 11 hours. Lead's rulings, to be applied at step 1:
(a) the held-back block of three years 2019 to 2021: yes; (b) the intraday verdict is at most "to confirm": yes;
(c) intraday from July 2016: yes, if the archive's quality record shows no weaker coverage in 2016; (d) the
packages `scikit-learn` and `torch` are missing in the venv: installed by the lead from PyPI only after the
owner's yes (asked on 24 Dec); without them only the linear models run.

Steps after the go:
1. Lead checks the plan `docs/research/next-level/prereg/x_rs_filter_map.md` (filters each with a reason and
   coverage; bounded cell count; placebo p-values; two-year search and held-back blocks; block 0 run first and
   stored; learned block with walk-forward, embargo, momentum-only baseline, shuffled-label floor; explanation by
   feature family). Rule on the designer's open questions. Decide on packages to install (the designer names what
   is missing: installation is the lead's step, from PyPI into the project venv, after telling the owner which).
2. Designer (Opus; continue the same agent if it can be resumed, otherwise a fresh one with brief 08, the first
   map's files and the plan) builds `scripts/nl/tests_x_rs_filter_map/` with tests on made-up data (planted filter
   found, noise passes at the stated rate, no look-ahead, cut-off tests), ruff clean, run-time estimate.
3. Lead commits, freezes (`bench.prereg.freeze(id, commit)` from `scripts/nl`), commits `frozen.csv`.
4. Run: block 0 first; then the filter blocks; the intraday block; the learned block (long runs in the
   background, at most 2 processes unless nothing else runs).
5. Designer writes `FILTER_MAP.md`; lead recomputes at least one headline number with own code.
6. Knowledge-base entry, CHANGELOG, WORKPLAN, checks, PR, merge.
7. Report to the owner; only then, and only on his word, the pre-registered strategy `rs_onset` (adaptive form
   with yearly, quarterly and monthly updating against the fixed form; one locked read by an independent reader;
   the winners of the locked years as the reading `locked_winners_held`). If the larger universes of section 5
   have arrived by then, the maps are rerun on them first (standing rule on better data).

## 4. German mid and small caps (`ext/de_midcaps`)

Known: membership from the free STOXX composition file is good (MDAX from April 1994, SDAX from June 1999);
free prices exist almost only for companies still listed (sample: 16 of 17 listed, 0 of 19 taken over, 1 of 18
insolvent). After the go: (1) finish the search for dead-name price sources and ISINs; (2) build the exits table
(date, reason, offer price) from public facts; (3) download prices for all resolvable members into the archive
with QUALITY.md and the data sheet `docs/research/next-level/data/de_midcaps.md`, marked survivors-only until the
dead names have prices; (4) knowledge-base data note, PR. Resume from `ext/de_midcaps/STATE.md`.

## 5. Wider stock universes (the owner's order: more names, more depth, other regions)

Plan in `docs/research/notes/stock_universe_data.md`. In short:
- A. US small and mid caps with the dead names from 2016: point-in-time membership and dated sector labels from
  index-fund holdings histories (Russell 2000/3000, S&P 400, S&P 600) into `ext/us_smid_universe`; daily bars
  and corporate actions for those symbols from Alpaca into `ext/alpaca_daily` by a script the lead checks and
  runs with the keys; free sets with dead names for the years before 2016 only if licence and spot check are clear.
- B. Other regions: official exchange archives with delisted securities; download the best one or two if the
  terms allow, with data sheets; say where a German retail investor cannot trade.
- C. Depth for existing names: market value by date, short interest, dated sector labels.
Limit 40 GB in total. Every new set gets a data sheet and passes the checks of protocol section 7 before use.

## 6. Standing rules that apply to all of the above

- Retest on better data (`docs/WORKPLAN.md`): when A or the German dead names arrive, the momentum books, the
  sector-relative records, `earn_reaction` and the relative-strength maps are rerun with frozen rules.
- Every strategy test examines whether and how often its parameters need updating (yearly, quarterly, monthly
  against fixed), with data known at the update date only.
- Lag 1, costs, pre-registration before the first run, one locked read, knowledge-base entry with every result.
- Agents: Sonnet for searches, downloads and integration, Opus for design of complex tests; checks and final
  approval by the lead; merge after own check and green CI.

## 7. Order after the go, and rough durations

1. Cost check resume (about 2 hours, background).
2. Stock universe Part A membership and the Alpaca daily script (about 1 to 2 hours of agent work), then the pull
   (duration from the script's estimate).
3. Second map: check and freeze the plan (about 30 minutes), build (about 1 to 2 hours), run (to be estimated by
   the designer; the learned block is the long part).
4. German mid caps (about 1 to 2 hours).
5. Reruns on the larger universe once Part A is in (first map and second map, then the candidates of the
   standing rule), each as its own registered rerun.
