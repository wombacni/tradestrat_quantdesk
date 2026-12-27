# Pending before the freeze of the crypto plans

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
