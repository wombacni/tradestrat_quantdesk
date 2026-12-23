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
