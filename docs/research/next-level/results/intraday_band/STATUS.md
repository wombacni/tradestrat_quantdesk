# intraday_band: status of Phase B (development)

Pre-registration frozen: hash 0af7c6b2a234, commit dea5d3d. Folder `scripts/nl/tests_intraday_band/`, constants
`config/research/intraday_band.yaml`. Every command from the worktree root with
`export QUANTDESK_STORE=/Users/wombacni/Documents/tradestrat_quantdesk/data/store` and
`PY=/Users/wombacni/Documents/tradestrat_quantdesk/.venv/bin/python`.

## Done (23 Dec)

- Fill simulator, probe, data, report, three runners; 12 tests on made-up bars pass, ruff clean.
- Data check ok; look-ahead probes ok (4 books).
- Development run done: 14 registry rows, `result.json`. At 1 bp: excess 2.9% a year, at 2 bp -0.5%.
- `--check` of the locked and DAX runners passes (nothing read); it notes the code is uncommitted.

## Open

Lead: review and commit; then one reader runs the commands in `DEV_NOTES.md`.

## Reader (23 Dec)

- reader-sonnet-intraday_band: own simulator matched every decision and fill in development; then the locked read and the DAX replication, once each.
- Verdict Tier C; no locked falsifier fired. RESULT.md, SITE_ENTRIES.md, result_tier.json, site record, audit verdict, method note, knowledge-base entry done. Not committed.
