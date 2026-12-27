# Checklist: freeze the three crypto plans, then run

Prepared 26 December 2026, 19:30. **All done by 27 December 2026.** Kept as the record; what differed (token swaps, the second freeze, the models' stop) is in [`README.md`](README.md).

## What the gates look at

| | Looks at | Does not look at |
|---|---|---|
| `prereg.freeze(id, commit)` | writes to `prereg/frozen.csv`: SHA-256 of the plan file, of its entry in `terms.yaml` (none here), the commit, the time. The plan must be committed and unchanged; the commit must exist | code, config, data version, noise check |
| every `--stage run` | plan text equals the frozen hash; all rulings filled; `calibration.json` belongs to the code and settings of now, is full and passed; `data_version` in `crypto_base.yaml` equals a fresh hash of the tables; no `result.json` yet | whether the plan names the same data version; whether the frozen commit is the code that runs. Both by eye |
| map, besides | its data check has no problem | |
| models, besides | `crypto_map` has a `result.json`; margins in the config equal those of the check | |
| engine, besides | no planned market is missing | |

**Free to edit:** the plan files are in no code hash. `data_version` is left out of all of them (`crypto_base/settings.py`, `code_hash`); tried: the three code
states and the hash of fits stay the same. The margins are left out of the models' hash. Everything else in the four config files and all code is inside.

So the order is: checks end, texts final, one commit, freeze, commit `frozen.csv`, run. A later change of a plan needs `amendment="reason"` and a new freeze.

## 1. Before the freeze

- [ ] `crypto_map` check ended and passed: `calibration.json` with code state `070393d3ac8d...`. **Until then the file there is the failed one of the morning** (`4b7d72eff440`).
      Started 19:22; the first took 5.7 hours.
- [ ] `crypto_models` check ended and passed. The process of 07:12 does `--only networks` and stops after the tenth market. **The 16 planted markets need a start of
      their own:** `$PY scripts/nl/tests_crypto_models/run_models.py --stage calibrate`, about 9 hours (6 networks of 75 minutes, 10 cheap ones).
- [ ] If a check fails: the plan may change once, from made-up data only, before the freeze. All three wait for it, since the map's result must not be known then.
- [ ] Counts on real coins, no outcomes; not run yet, one after the other, about 10 GB each (the map's took 9.3):
      `run_engine.py --stage coverage` and `run_models.py --stage coverage`. No threshold is changed after them.
- [ ] `$PY docs/research/lines/crypto/pending/missing_spreads.py`: all counts of missing spreads zero (they were on 26 December; 3 seconds).

## 2. Freeze

```sh
cd /Users/wombacni/Documents/tradestrat_quantdesk/.claude/worktrees/determined-lovelace-e779e9
export QUANTDESK_STORE=/Users/wombacni/Documents/tradestrat_quantdesk/data/store
PY=/Users/wombacni/Documents/tradestrat_quantdesk/.venv/bin/python
P=docs/research/lines/crypto/pending; PRE=docs/research/next-level/prereg

git apply $P/freeze_plans.patch $P/data_version.patch
grep -n "TO FILL" $PRE/crypto_*.md        # fill every one; must print nothing before the commit
grep -n "PENDING" $PRE/crypto_{map,models,engine}.md        # nothing

PYTHONPATH=scripts/nl:. $PY - <<'X'       # nothing may have moved
from importlib import import_module as m
from crypto_base import tables
from crypto_base.settings import CONFIG
want = {"map": "070393d3ac8d", "models": "7eb950ff3371", "engine": "584e49afff84"}
for n, h in want.items():
    s = m(f"tests_crypto_{n}.settings")
    print(n, s.code_state()[:12] == h, s.open_points())           # True []
print(tables.version() == CONFIG["data_version"])                 # True, 20 seconds
X

git add $PRE/crypto_{map,models,engine}.md config/research/crypto_base.yaml $P
git commit                                # one commit with the final texts
PYTHONPATH=scripts/nl $PY -c "
from bench import prereg
for i in ('crypto_map', 'crypto_models', 'crypto_engine'): prereg.load(i)
for i in ('crypto_map', 'crypto_models', 'crypto_engine'): print(prereg.freeze(i, 'HEAD'))"
git add $PRE/frozen.csv && git commit     # before the first run
```

Not `python -m bench.prereg freeze-all`: it would freeze every plan of the desk again at the new commit.

## 3. Run

| Order | Command (each with `caffeinate -i`, output to a log) | Must be true | Time | Memory |
|---|---|---|---|---|
| 1 | `$PY scripts/nl/tests_crypto_map/run_map.py --stage run` | section 2 done; no other large job | under an hour by the plan (projected) | 12 GB by the plan |
| 2 | `$PY scripts/nl/tests_crypto_engine/run_engine.py --stage run` | section 2 done. Takes nothing from the map's result. **Nothing else on the graphics chip or above 2 GB** | 7 to 8 hours alone, about twice that shared (arithmetic from measured speeds and counted coins) | plan: 21 GB; 25 GB or more expected, not measured. Watch the first half-hour (`sysctl vm.swapusage`) |
| 3 | `$PY scripts/nl/tests_crypto_models/run_models.py --stage run` | the map's `result.json` exists; engine finished | 5 to 9 hours by the plan | below 8 GB by the plan; its check reached 12.4 |

- Finished fits of engine and models are kept: a stopped run goes on with the same command. The map starts its tests again (minutes) and keeps finished books.
- No code or config of the four folders is touched until the third run has ended.
- `--stage tables --step fine` is not run before that.

## 4. After the runs

- [x] Knowledge-base entry for each result folder (`tests/test_knowledge_base.py` fails without) and a line in `CHANGELOG.md`.
- [x] Engine report: tests of S6 as "no power"; the run's own `found_with_80` beside every "not shown"; geometry without any claim about markets.
- [x] Count of missing spreads in every report (S1).
- [x] Apply `hs_fix.patch`; add "a coin without a spread is not eligible" to `world.py` with a test; take `near` out of `tables.py` and `run_map.py`. This changes all three code hashes.
