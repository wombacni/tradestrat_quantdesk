# Points that waited during the crypto programme

**State, 27 Dec 2026, after all three runs: the code fixes are applied** (section "Applied after the runs" at the end). The text before it is
the record of how each point was found; "not applied" there means at that time.

Found on 26 Dec 2026 while the noise checks were running. Nothing here is applied to hashed code.

1. `hs_fix.patch`: `build_fine` called `load(fine=False)` with trimming, so the hourly half-spread table of the
   spot market was written for 463 of 475 coins and `--stage spreads` / `--stage coverage` crashed. The table in the
   store was rebuilt with the patch (one argument, `trim=False`) from a temporary copy; for every shared coin it
   is bitwise equal to the old one; perpetuals were never affected (names and order match). `tables.py` is part of
   all three code hashes, and made-up panels never call `build_fine`. Ruling (lead): the code in the worktree
   stays as it is until the three noise checks and the three real runs are done, so that the hashes of the checks
   hold; the patch is applied afterwards. Until then `--stage tables --step fine` must not be rerun.
2. A coin without a spread is charged zero by the code. No coin-day above the turnover floor lacks a spread
   (checked on the tables to 2024). To be written into the plans at the freeze: "a coin without a spread is
   never eligible"; the count of such coin-days is reported with the run.
3. The table `near` (depth within 0.2% of the mid) is empty: the archive's depth files hold only the 1% to 5%
   bands. The plans' 0.2% depth check cannot be computed. To be ruled at the freeze: the check is dropped and
   named as dropped, or replaced by the 1% band with the wording changed; no result may depend on it silently.
4. Data version after the last pull and the rebuild: `crypto_archive@fe92662f`.
5. Drafts for the freeze: `freeze_plans.patch` (the three plans; places marked TO FILL wait for the checks), `data_version.patch` (`crypto_base.yaml`; changes no code
   hash), `missing_spreads.py` (the count of point 2), `freeze_checklist.md` (order, commands, what must be true). Not applied.

## After the map's first run (27 Dec 2026): token swaps

6. **Fault.** Five spot coins changed the unit of their price after a halt of about four days, below the five days that start a new
   coin: COCOS, BTCST, DREP, SUN (2021), QUICK (2023). The jump (up to x1000) stood in the tables as a return. List with evidence:
   `config/token_swaps.yaml`.
7. **Patch.** `python scripts/data/crypto_swaps.py --apply` splits each coin at the swap, as the builder does at a longer hole. Applied once on
   27 Dec 2026: `crypto_archive@fe92662f` became `crypto_archive@4284c263`. The originals lie in the store, in
   `nl_results/crypto_base/dev_before_swaps_2026-12-27/`; the manifest is `dev/swaps.json`. Tests: `tests/test_crypto_swaps.py`.
8. **`--stage tables` makes the fault again.** Any rebuild of the bars or the 5-minute step must be followed by the patch. The script refuses tables
   other than those its list was drawn from: run `--scan` first, look at what it finds, and write the new version into `before`.
9. **Proper fix, after the three runs** (it changes all code hashes): `tables.py` reads the list in `split_coins` and `_fine`, and the loader
   refuses tables in which `--scan` finds a jump that is not on the list. The noise check gets one more trap: a halt with a change of units.
10. **Before any read of 2025 and 2026** the same scan has to run on the files of those years, as part of the read. Nothing of them was looked at here.
11. `amendment_swaps.patch`: the amendment of the three plans (drafted, not applied).

### Steps for the rerun (nothing of this is done yet)

```sh
cd <worktree>; export QUANTDESK_STORE=<main checkout>/data/store; S=$QUANTDESK_STORE/nl_results; R=docs/research/next-level/results
# 1. run 1 moves aside. The book shelf in run/ is named after the code alone: left there, the old books would be used again
mv $S/crypto_map/run $S/crypto_map/run1_2026-12-27_fe92662f
mkdir $R/crypto_map/run1_2026-12-27 && mv $R/crypto_map/*.csv $R/crypto_map/*.json $R/crypto_map/run1_2026-12-27/
# 2. the stopped engine run: its five fits carry the old data version in their names and would not be used; moved for order
mv $S/crypto_engine/fits $S/crypto_engine/fits_stopped_2026-12-27_fe92662f
# 3. amendment, one commit (with config/research/crypto_base.yaml, config/token_swaps.yaml, scripts/data/crypto_swaps.py, tests/test_crypto_swaps.py)
git apply docs/research/lines/crypto/pending/amendment_swaps.patch
# 4. after the commit: freeze each of the three with amendment="token swaps split in the tables, data version 4284c263", commit frozen.csv
# 5. the map's run, then the engine's, then the models'; the calibration folders stay where they are
```
`crypto_models` holds no run. The three `coverage.json` in the store are counts on the old tables.

## After the models' run (27 Dec 2026): the stop at the end

12. **Fault.** `crypto_models` stopped at its last steps: `pipeline.finds_that_pass` asks for the column `book_holds`, which only the book of a confirmed find
    brings. On real coins nothing of the search was confirmed, so the column was missing (KeyError). The noise check never went that way: it calls
    `discover` and not `everything`, and `--check` runs with `every=True`, which skips the function.
13. **How it was finished.** `scripts/nl/tests_crypto_models_finish/finish.py`, outside every hash: the frozen code runs from the start with the 453 stored
    fits, and without a confirmed find the function answers "none". Hashed files are unchanged (`7eb950ff3371`). Proof: `results/crypto_models/recheck/finish_proof.json`.
14. **Proper fix, after the runs** (it changes the code state of the models):
    - in `finds_that_pass`, first `if "book_holds" not in books: return []`, with a test that runs `everything` on a market without any find and `every=False`;
    - memory: one process holds 15 GB at the search. Build the raw bars for the network only when a fit or the clusters need them;
    - `describe.importance` compares the forecast of five seeds with one of seed 1 that saw dealt inputs. It has to compare seed 1 with seed 1. The table
      `importance.csv` of the run is wrong for M2 and MF because of it; the right one is `recheck/importance_seed1.csv`.

## Applied after the runs (27 Dec 2026)

The results are final. No test was run again and no figure of a result file was touched. The fixes are for future use.

| Point | What was done | Test |
|---|---|---|
| 1 | `hs_fix.patch` applied to `tables.py` | `test_spreads_lie_on_the_hourly_coins_when_one_never_clears_the_floor` |
| 2 | A coin without a spread estimate is never eligible, with or without the volume filters, new listings (K3) included. The floor of 0.5 bp alone no longer counts as an estimate. On the tables of the runs no coin-day was concerned | `test_a_coin_without_a_spread_is_never_eligible`, `test_the_floor_alone_is_no_estimate_of_a_spread` |
| 3 | The table `near` is out of the builder, the loader and the map's coverage. The empty file in the store stays where it is; it is part of the data version | `test_the_depth_is_that_within_one_percent` |
| 8, 9 | The builder reads `config/token_swaps.yaml` and splits the coins itself (bars, 5-minute bars, spreads, trades by size). The loader refuses tables in which a price moves more than threefold between two traded bars, unless the move is listed there as real. `--apply` is no longer needed after a rebuild | `test_the_builder_splits_a_listed_swap_and_the_loader_refuses_an_unlisted_one`, `test_the_builder_cuts_as_the_patch_of_the_first_tables_did` |
| 12, 14 | `finds_that_pass` answers "none" where nothing was confirmed. The finishing script stays as the record of how the run was completed; it refuses the new code | `test_the_run_ends_when_nothing_of_the_search_is_confirmed` |
| 14 | `describe.importance` compares seed 1 with seed 1. The table of the run stays as it was written; the right one for the two networks is `recheck/importance_seed1.csv` | `test_the_importance_of_a_network_compares_seed_one_with_seed_one` |
| found at the gate | The map's short level kept some tables in a cache keyed by `id()`, which `tests/test_cache_identity.py` forbids. The key is now a name. The results are not concerned: every array used as a key lived as long as the cache itself | `tests/test_cache_identity.py` |

**Checked on the real raw files** (development years only): for the five coins the new builder gives the bars, 5-minute bars and trades by size that lie in the store.
The loader's check passes on the store's tables and takes about 10 seconds.

**Code states**

| | Of the runs | Now |
|---|---|---|
| `crypto_map` | `070393d3ac8d` | `41702e74fa4f` |
| `crypto_models` (fits) | `7eb950ff3371` (`a6a8ae4c58`) | `dea37b9cbeab` (`b6fbe5e831`) |
| `crypto_engine` | `584e49afff84` | `8d64b869b7e8` |

The noise checks in the store belong to the old states. `--stage run` was tried for all three and refuses: "the noise check belongs to other code or settings: run it
again". A new version of any of the three needs its own plan, a full noise check (5 to 30 hours) and a freeze.

**Still open**

- **A swap in the made-up markets.** They are made as finished tables and never pass the builder, so a halt with a change of units there would test nothing. A useful trap
  has to write made-up archive files and send them through `tables.py`. The loader's refusal covers the fault meanwhile.
- **Memory of the models' run:** one process holds 15 GB at the search. Not changed.
- **Before any read of 2025 and 2026** the scan has to run on the files of those years (point 10).
