# ma_gmx_follow: the program

Plan: `docs/research/next-level/prereg/ma_gmx_follow.md`. Settings: `config/research/ma_gmx_follow.yaml`. Every step runs once
and refuses out of turn. Set `QUANTDESK_STORE` to the store of the main checkout; start through `python scripts/research_center.py run -- ...`.

| Order | Command | Needs | Leaves |
|---|---|---|---|
| 1 | `pytest -q test_follow.py`, `run.py dress FOLDER [pass, fail_a, fail_b] [small, read]`, `words.py` | nothing, made-up rows only | nothing in repository or store |
| 2 | `run.py loads` | the files to 2024 | counts on the screen |
| 3 | head: commit, then `bench.prereg.freeze("ma_gmx_follow", <commit>)`, push | | row in `frozen.csv` |
| 4 | `run.py step a` | plan, settings and program as frozen | `step_a.json`, `step_a.md`, 3 rows in `registry.csv` |
| 5 | `run.py step b` | step a passed under the same freeze | `step_b.*`, daily series, 14 rows |
| 6 | `run.py order "rc-checker <who>; order: <file and line>"` | step b passed; the head's written order | row in `locked_reads.csv`; loads nothing |
| 7 | rows of 2025 and 2026 into the store (below) | 6 | `changes_2025-01` to `changes_2026-11` |
| 8 | `run.py read` | 6 and 7 | `read.*`, daily series, 14 rows |

Results: `docs/research/next-level/results/ma_gmx_follow/`. Daily series of the book: `<store>/nl_results/ma_gmx_follow/`.

## Open work

- **Before step 8: `../gmx_load.py` stops at December 2024** (`LAST = "2024-12"`). After the head's written order, and not before, it
  must go to `2026-11`; same key file, same accounts left out (0x30 to 0x37). Then extend the data sheet and its checks. The file is not
  among those watched by the freeze.
- **`markets.csv` stays as frozen.** Markets that came later stay cash; their share of the size is printed in the json.
- **Registry:** the steps write their rows to `docs/research/next-level/registry.csv` by themselves, none to a `trials.csv`. Commit
  `registry.csv` and `locked_reads.csv` right after each step: git is their only backup.
- **No version code of the data:** neither `ma_gmx_accounts` nor `crypto_archive` stands in `config/datasets.yaml`. The json of each step
  holds a sum over the content of the changes and one over names and sizes of the price files.
- **Knowledge base:** as soon as the result folder exists, `tests/test_knowledge_base.py` asks for an entry. If step b ran, also a strategy
  record from the daily series; else `no_record` with the reason.
- **After a crash of the read before a figure is out:** only `load.py` and `pages.py` may be mended, never a rule. Commit the file and
  `docs/research/center/departments/masters/notes/masters-r02_follow_repair.md` with its SHA-256 and what was wrong; then run again.
- This file lies in the watched folder: after the freeze it stays as it is, news go into the journal of the department.
- No row, table or chart by account leaves the store.
