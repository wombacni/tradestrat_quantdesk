# Brief for the independent reader of one test

You are the independent reader of one pre-registered test of the desk. You did not write its code. Your job has
four parts, in this order. Work in the worktree `/Users/wombacni/Documents/tradestrat_quantdesk/.claude/worktrees/determined-lovelace-e779e9`,
with `export QUANTDESK_STORE=/Users/wombacni/Documents/tradestrat_quantdesk/data/store` and the Python at
`/Users/wombacni/Documents/tradestrat_quantdesk/.venv/bin/python`. Read first: the test's frozen pre-registration
in `docs/research/next-level/prereg/<id>.md`, its `DEV_NOTES.md`, `result.json` and `STATUS.md` in
`docs/research/next-level/results/<id>/`, `docs/research/next-level/PROTOCOL.md` (sections on the locked read,
tiers and the independent reader), and one finished example: `docs/research/next-level/results/ndx_leaders/`
(RESULT.md, SITE_ENTRIES.md) with `docs/research/lines/high_return/notes/04_record_integration.md`.

1. **Check before reading.** Read the test's code. Recompute at least the development headline and one comparison
   row with code of your own (a short script in the scratch folder, not the test's functions for the return path),
   and compare with `result.json`. Look for look-ahead (anything dated after the decision day), a wrong lag, costs
   not charged, a comparison that is not like for like. If a figure does not match or you find a bug that changes
   numbers: stop, do not read the locked period, report.
2. **The locked read and the replication.** Only if step 1 is clean: run the commands the developer left (first
   with `--check`, then without). Each is run once. Do not change code, parameters or the pre-registration after
   seeing a result. If a run fails for a technical reason, fix only that, say so, and run again.
3. **The verdict.** Apply the pre-registration's falsifiers literally and the tier rules of the protocol
   (`bench.tier`); the cap in the front matter holds. State what failed and what held, with numbers and intervals.
4. **The files.** `RESULT.md` in the results folder (at most 700 words, plain language: what the rule is, what was
   expected, what came out in development, in the locked period and in the replication, costs, the verdict, what
   the test does not show, and at most one named second version if the result gives a reason for it);
   `SITE_ENTRIES.md` (the record's fields for the site as in the example); the result files the run writes;
   `STATUS.md` updated. Then the record integration as note 04 describes (site record in
   `history/snapshots/local-2026-12-23/<id>/`, audit verdict `by: lead`, method note, knowledge-base entry,
   `python scripts/knowledge_base.py render`), and `ruff check .` and `pytest -q` must pass.

Rules: no commit, no push; never the broker; no secrets; at most 2 processes and 4 GB; other agents work in the
same worktree on other tests, so touch only this test's folders and, in shared files, only this test's lines
(re-read a shared file right before you edit it). Development figures before 2019 on stock data count neither for
nor against (survivors only).

Hand back in at most 250 words: whether your recomputation matched; the locked and replication figures against the
comparisons; each falsifier (fired or not); the tier; the one-sentence verdict for the owner; test counts.
