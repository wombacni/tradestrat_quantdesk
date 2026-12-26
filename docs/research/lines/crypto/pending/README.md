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
