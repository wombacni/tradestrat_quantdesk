# path_shape: status of Phase B (development)

Frozen hash 3c601a3f04b2. Test folder `scripts/nl/tests_path_shape/`, constants
`config/research/path_shape.yaml`. Environment:
`export QUANTDESK_STORE=/Users/wombacni/Documents/tradestrat_quantdesk/data/store`,
`PY=/Users/wombacni/Documents/tradestrat_quantdesk/.venv/bin/python`, from the worktree root.

- Done: code and 10 tests on made-up data (ruff clean). Next: `run_dev.py --check`.
- 2: data check ok (eligible 380-485 from 2012), look-ahead probe ok at 9 dates. Next: development run.
- 3: development run done (result.json). 4: locked and replication runners written, preflight
  `--check` ok for locked and industries (foreign needs locked.json first). DEV_NOTES.md written.
  Phase B complete; nothing locked or replication has been read. Open: commit, knowledge-base entry.
