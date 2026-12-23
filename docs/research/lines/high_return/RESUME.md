# How to resume the strategy tests (written 23 Dec 2026, about 11:15 CET)

The owner's usage limit may interrupt this session. Everything needed to continue is in the repository and in the
worktree; nothing lives only in the conversation. **A fresh session reads this file, then continues every test from
the state its files show.** Owner's standing instructions for this batch: `docs/research/department-review-2026-12/DECISION.md`,
section 8, point 9 (run the batch, results on the site, no idea closed after one run), and the queue
`STRATEGY_QUEUE.md` in this folder.

- Worktree: `/Users/wombacni/Documents/tradestrat_quantdesk/.claude/worktrees/determined-lovelace-e779e9`, branch
  `claude/determined-lovelace-e779e9` (pushed to origin). Uncommitted work of interrupted agents is still on disk
  there: run `git status` first and commit what is complete.
- Python: `/Users/wombacni/Documents/tradestrat_quantdesk/.venv/bin/python`; data:
  `export QUANTDESK_STORE=/Users/wombacni/Documents/tradestrat_quantdesk/data/store`.
- How a test is designed and developed: `notes/03_test_brief.md`. How a pre-registration is frozen: commit the
  file, then `prereg.freeze("<id>", "<commit>")` (`scripts/nl/bench/prereg.py`); the helper used on 23 Dec did
  exactly that. Delegation: Sonnet for mechanical work, the strongest model for design, review and readers.

## State of each test on 23 Dec 2026, 11:15 CET

All nine pre-registrations are committed and frozen (`docs/research/next-level/prereg/frozen.csv`).

| Id | Stage reached | Next step |
|---|---|---|
| `tech_energy_barbell` | Development done and committed (2f9e6e0); a reader agent was running the locked read, the replication, the verdict, `RESULT.md`, the site record and the knowledge-base entry | See "Finish a test" |
| `dip_overlay`, `ndx_gold_mix`, `turning_point_lev`, `season_sectors`, `same_month_stocks`, `ndx_leaders`, `earn_reaction`, `learned_weights` | Development (Phase B of the brief) was running in `scripts/nl/tests_<id>/` | See "Continue a development" |

Development figures known so far: `tech_energy_barbell`, 1998 to 2018, grid average excess Sharpe 0.306
(-0.067 to 0.737) against 0.289 for SPY, paired difference +0.017 (-0.159 to 0.187), rank 26 of 36 pairs by Sharpe,
rebalancing gain 0.94 points a year (`docs/research/next-level/results/tech_energy_barbell/result.json`).

## Continue a development

For each test id:

1. If `docs/research/next-level/results/<id>/DEV_NOTES.md` and `result.json` exist, development is finished:
   review it, commit the test folder, the result folder and `registry.csv`, and go to "Finish a test".
2. Otherwise start one developer agent with: "Read `docs/research/lines/high_return/notes/03_test_brief.md` and
   the frozen `docs/research/next-level/prereg/<id>.md`. Phase A is done and frozen. Continue Phase B in
   `scripts/nl/tests_<id>/`: read what is already there, keep what is sound, finish the rest." Registry rows of an
   interrupted run stay; a rerun adds rows (rows are never edited; a row from a buggy run is marked invalid with
   `registry.mark_invalid`).
3. Never let a developer read the locked period, the replication sets or side reads in the locked period.

Rulings given to the developers on 23 Dec, beyond the frozen texts: `season_sectors`: the monthly 49-industry set
counts at lag 0 (calendar signal, amendment A5 reasoning). `earn_reaction`: the delisted price set is in the
headline (hold lifted 22 Dec; loader with `acknowledge_unapproved=True`); the published set counts as registered
(daily deciles, first three sessions of each month set to zero). `ndx_leaders`: the non-US loader may be copied
from the local branch `research/technical`. `learned_weights`: reuse the delisted-set join of `ndx_leaders` if it
is ready.

## Finish a test (reader, then publication)

One reader agent per test, a different agent from the developer, with the brief used for `tech_energy_barbell`:
review the code against the pre-registration; run `run_locked.py` and `run_replication.py` once with the frozen
hash and a reader name that differs from the team text (`--check` first); nine criteria, tier, falsifiers,
confirmatory p-value; `RESULT.md` in plain words with a paragraph "What a second version could change" (amendment
A13); small result files; the site record with the bench's record writer into
`history/snapshots/local-2026-12-23/<id>/` (disclosure rule of `docs/RESULTS.md`); one knowledge-base entry, then
`python scripts/knowledge_base.py render` and `check`. Readers must not edit the knowledge base at the same time:
run them one after another for that step, or have them hand the entry back to the lead.

Then the lead: `ruff check . && pytest -q && python -m quantdesk.pipeline --source synthetic`; a line in
`CHANGELOG.md`; update `STRATEGY_QUEUE.md` and `docs/WORKPLAN.md`; commit; push; open a pull request. The owner
asked for the first results on the site; he approved merging the site fix (pull request 45) when its checks passed
and has not yet said the same for the research results: ask before merging.

Protocol step 5 (independent re-implementation from the pre-registration text alone, by another agent) is still
owed for every test; do it after the locked read and write `REIMPLEMENTATION.md` as the earlier tests did.

## Also open

- **Paper trading shows nothing on the site:** an agent was diagnosing it in its own worktree (branch
  `fix/paper-display` if it found a display or build bug). If no report exists, start the diagnosis again: live
  `data/paper.json`, `history/paper/` on main, the runs of `paper.yml` and `pages.yml`, the Paper board code. No
  broker calls, no change to `config/paper.yaml` without the owner's yes.
- **Site fixes** (swipe between boards, crosshair): merged as pull request 45; the owner will check on his phone.
- **Wave 2 still to design:** `reversal_lowturn`, `ath_trend`, `pre_announce`; wave 3: see the queue.
- **Decisions waiting for the owner:** `PROPOSAL.md` section 9 here and in `../high_beta/`.
