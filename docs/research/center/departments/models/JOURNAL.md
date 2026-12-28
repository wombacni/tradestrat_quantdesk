# Journal of `models`

## Resume here

Round `models-r01`, stage `testing`: **the plan is ready for the head to read, commit, push and freeze. Nobody is running. No real mean, Sharpe ratio, D, F or K has been computed.**

- Plan `docs/research/next-level/prereg/ml_setting_persistence.md`, config `config/research/ml_setting_persistence.yaml`, code `scripts/research/center/models/persistence/` (17 tests pass; `chances.csv`, `prices.csv` = made-up worlds). Notes: skeptic (two attacks), quant. Planning scripts `scripts/research/center/models/r01_plan_*.py`.
- The real run refuses unless the plan is frozen and config, `persistence/` and `loaders_xasset.py` equal the frozen commit. So: commit everything first, freeze with that commit, change nothing after.
- After the freeze: `export QUANTDESK_STORE=...; $PY scripts/research_center.py run -- $PY scripts/research/center/models/persistence/run.py --real --series <new folder of the store, named by the head>` (once; writes 33 register rows). Then `rc-skeptic` on the result, `rc-checker` from plan and config alone, result page (its top carries the sentences (a) to (c) of the plan), entry, round page.

## Log

Newest first: date and time, who, what was done, where the files are, what comes next.

- 2026-12-28, lead: second attack repaired (volatility one, K, F), final code rerun on made-up data, table of chances in the plan, round page updated.
- 2026-12-28, lead: skeptic's seven faults repaired, plan rewritten, config written.
- 2026-12-28, lead: gate 1 passed; ten candidate measures compared on planted truths, pairs of years 1 to 10 apart chosen; two faults of the first power figures found (double futures markets, hyperinflation countries); plan drafted.
- 2026-12-28, lead: inventory of 18 comparisons on record, three sources opened again, power by simulation, four cards, round page. Reported to the head.
- 2026-12-28, scouts A and B: notes delivered.
- 2026-12-28, lead: read charter, handbook, lessons, protocol. Two scouts briefed.
