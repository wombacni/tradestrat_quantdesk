# ndx_gold_mix: status (for whoever picks this up)

Last update: 23 Dec 2026, 15:05 CET, by the developer.

## Done

1. Pre-registration frozen (hash `b71f36ef1c7b...`, row in `prereg/frozen.csv`).
2. Test code written and committed with commit `519933f`: `scripts/nl/tests_ndx_gold_mix/`,
   `config/research/ndx_gold_mix.yaml`. `ruff check` and 53 tests pass.
3. Development run done once (2004-11-18 to 2018-12-31): `result.json`, `probes.json`, `DEV_NOTES.md` in this
   folder; daily paths in `data/store/nl_results/ndx_gold_mix/`; 34 rows in `registry.csv` (not yet committed).
4. Readers' preflights (`--check`) pass for the locked period and both long sets. They read no locked or
   replication price; `locked_reads.csv` has no row for this test.

Do not rerun `run_dev.py`: it refuses while `result.json` exists, and a rerun would add registry rows.

## Open, not the developer's

- Commit `registry.csv` and this results folder (lead).
- Knowledge base entry: `tests/test_knowledge_base.py` fails until `ndx_gold_mix` has one (lead, with the result).
- The one read of the locked period and of the two long sets, by someone who did not develop the rule.

## Next step and its command (reader)

```bash
export QUANTDESK_STORE=/Users/wombacni/Documents/tradestrat_quantdesk/data/store
PY=/Users/wombacni/Documents/tradestrat_quantdesk/.venv/bin/python
H=b71f36ef1c7b177d6fd728f1194dea3f0631b23a5795598fc55311f4a135e48c
$PY scripts/nl/tests_ndx_gold_mix/run_locked.py --reader "<name>" --hash $H --check
```

Then the same without `--check`, then `run_replication.py --set nasdaq_gold_1971_2004` and
`--set market_gold_1971_2004`, each first with `--check` (full commands in `DEV_NOTES.md`).

## Reader (reader-ndx-gold)

1. Review done, no bug that changes numbers: frozen hash matches, code committed, 53 tests and three `--check` runs
   pass; development recomputed with plain numpy (cells, 1.3, QQQ, never reset) to 0 difference; gold series checked
   (month means against the World Bank: correlation 0.99 before and after the December 1998 splice, no gap).
   Next: the three reads, once each. `H=b71f36ef1c7b177d6fd728f1194dea3f0631b23a5795598fc55311f4a135e48c;`
   `$PY scripts/nl/tests_ndx_gold_mix/run_locked.py --reader reader-ndx-gold --hash $H`
2. Locked read and both replication reads: DONE, 23 Dec 14:24 UTC, logged in locked_reads.csv. DO NOT READ AGAIN.
   Outputs `locked.json`, `replication_nasdaq_gold_1971_2004.json`, `replication_market_gold_1971_2004.json`; daily
   paths in the store folder. Next: verdict from saved paths,
   `$PY scripts/nl/tests_ndx_gold_mix/finish_reader.py` (to be written; follow the sister's).
3. Verdict DONE: `finish_reader.py` (reads nothing of locked or long data; can be rerun). Tier B (criterion 3 failed,
   9 not shown), no falsifier met, p 0.065. Whole-share run on development: one new registry row (C8_whole_shares).
4. `RESULT.md` DONE. 5. Site record DONE (`history/snapshots/local-2026-12-23/ndx_gold_mix/`).
6. `SITE_ENTRIES.md` DONE (knowledge base, audit advice, Method note) for the lead. 7. `ruff check` clean.
The reader's work is finished. Nothing is committed; the lead commits `registry.csv` and `locked_reads.csv`.
