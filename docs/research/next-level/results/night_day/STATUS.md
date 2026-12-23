# night_day: status

Pre-registration `6b5a0d48c032` (frozen, commit fcd4419), code commit cddc526, pick (night) commit 04edf18.

- Development: 17 registry rows; `result.json`, `PICK.json`, `data_check.json`, `probes.json`.
- Reader (reader night_day, Sonnet), 23 Dec 2026: own recomputation of the development night, session and all-day series
  matched; `--check` of both runners passed (14 and 9 rows).
- Locked period read once, replication `ndx_daily_opens_2008_2018` read once. **Do not read again.** Registry at
  40 of 40 rows: no rerun possible without an amendment.
- `result_tier.json` (Tier C), `RESULT.md`, `SITE_ENTRIES.md`; record in `history/snapshots/local-2026-12-23/night_day/`
  (`scripts/nl/tests_night_day/finish_reader.py --record`, from saved paths), audit advice (retire), method note and
  knowledge-base entry pasted in.
- Open for the lead: `python -m quantdesk.lab record` at the end of the batch.
