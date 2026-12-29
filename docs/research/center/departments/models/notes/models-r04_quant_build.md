# models-r04, quant: the program of `ml_coin_week_rank_unranked`

29 December 2026. **Built and proved on made-up markets. No return of the new list exists, in any year.** Real data opened: the tables of 2022 to 2024 for the proof (a published figure). Of the read's tables only bytes were hashed. Built on the plan with sha256 `084751efda`; if its text changes, points 1, 2, 4 and 13 may touch the code.

## Open points: the plan leaves them open; what the program does

| # | Point | Built as | Effect |
|---|---|---|---|
| 1 | List on filled or unfilled tables (two holes of 2022)? | **Filled**, step 0 of the parent comes first. The skeptic proposes the same, the checker the opposite | 2022 only: about 10 instead of 33 days under 20 coins (skeptic's count); not chosen after figures |
| 2 | "Seven days before h" | Both ends count: h - 168 hours to h, 43 decisions. The table in the plan was counted with seven daily rows | about 1% of coin-days |
| 3 | Size classes inside the flag against made volume | The parent's own answer for the market `um`, classes by spot plus perpetual | nearly none |
| 4 | Six quality counts "for the listed perpetuals" | All hours in the read of every contract that is ever listed; bars and far opens on perpetuals alone; the comparison with spot over pairs that exist. The checker prefers listed coin-days only | could decide a STOP |
| 5 | "60 days with a trade" | Spans of 24 hours that end at h, as in `coin_neutral` | none at 00:00 |
| 6 | Overlap | A coin-day with a part held here while the coin stood in the parent's step 1 on that day or one of the six before; net gain of that day | description |
| 7 | New, older, spot pair | By contract; a contract that comes back after a hole of five days counts as new; a spot pair at any time | description |
| 8 | Equal scores | One table: all decisions of the step, all perpetuals of the parent's world. A second program needs the same table | small |
| 9 | Further word | Step 1 says FAULT instead of GO if the ledger breaks; the read needs a GO | |
| 10 | Twice the costs | also doubles the 20 bp for a missing half-spread and the charge for ended contracts | small |
| 11 | What the proof covers | Step 1: the first version's engine at twice the size, as the plan says. **It does not cover the list, nor volatility and beta from perpetuals.** Those rest on the made-up markets and on the second person | |
| 12 | January 2022 | The forecast file has rows for all of December 2021, so the seven days are known. For January 2025 the same file gives December 2024 | none |
| 13 | **Not built, because not in the plan:** what the skeptic asks for beside it (stress at 10%, mean half-spread, return without the 29 late-named contracts, coins never on either list, other first lines) | Must be ordered before the freeze | |

## Files, in `scripts/research/center/models/week_rank_unranked/`

`ur_settings.py` (settings, doors, hashes), `ur_list.py` (list, signals, score), `ur_books.py` (forms, words, what stands beside), `ur_run.py` (commands, step 1), `ur_read.py` (the read), `ur_madeup.py` (made-up markets), `test_ur_list.py`, `test_ur_run.py`. Hashes: `scripts/research/center/models/week_rank_unranked/tables_sha256.json` (30 files); it belongs into the frozen commit. Nothing of the parents was edited. A Steps-like object is needed only for `wr_sister.eight` (`times`, `pick`); everything else is the parent's `Steps`.

## Commands

    export QUANTDESK_STORE=<main checkout>/data/store
    P="python scripts/research_center.py run -- python"
    R=scripts/research/center/models/week_rank_unranked/ur_run.py
    $P $R --prove                                                 # done
    $P $R --step1                                                 # after the freeze
    $P $R --enter-read "<reader>" --order "<where the order stands>"   # after GO; then commit
    $P $R --read
    $P -m pytest -q scripts/research/center/models/week_rank_unranked

A repeat needs `--again "<reason>"`. Results: `results/ml_coin_week_rank_unranked/step1` and `/read`; daily series, lists with scores and lost stakes: the same two folders under `nl_results/center/ml_coin_week_rank_unranked/` in the store.

## Proof

**Known part of the parent, 2022 to 2024: 0.306258 a year, published 0.306258.** The rows of the forecast file are exactly the parent's step 1. One row in `trials.csv`. The proof of the read (0.059038) runs inside the read.

## Made-up markets

- **Nothing there, 200 seeds** of the path without files (692 days, 60 coins on the list): without costs a p of 0.05 or less in **6 of 200** (10 expected, within chance), mean return -0.3% a year (error 0.5). With costs 1 of 200, mean -5.2%.
- **An edge there, 60 seeds** (a hidden score behind the accounts' ratio): planted 15.5% a year before costs, found 15.5% (error 0.9). After costs 10.7%, above zero in 58 of 60, p of 0.05 or less in 25 of 60. Planted the wrong way round, the book loses.
- **Whole path with files,** one market with a strong edge: step 1 GO, read CONFIRMED. The case AGAINST came out on the large market without an edge. This path ran on a few markets only, not on many seeds.
- 48 tests, green: a coin that rises 2.2 times within an hour while short (its stake, no more); a contract that ends while held; to and from the parent's list; share and metal; second contract; age, cost, size; fewer than 20 coins; noise after a cut changes no list, signal or score before it (cut at midnight and at noon); jump after a pause with the second run; every STOP before a figure; both doors; one run only; an earlier worse word stays.

## Time and memory, made-up numbers at real size

Step 1 (395 contracts): 65 seconds, 2.5 GB. Read (692 contracts, 692 days, 640 on the list, all forms twice): **80 seconds, 3.3 GB**. Its spot side was smaller than the real one, its list about four times as long.

## Mishap

A trial script of mine lay in the shared scratch folder, so Python loaded a foreign `bench.py` there. It only printed summaries of the site's runs; it wrote nothing and has nothing to do with this test. The script was moved. No figure above comes from that run: the proof ran from the worktree's own folder, the rest came later.

## Added by the lead after the build (29 December, before the freeze)

The plan's second draft answers the open points: list on filled tables (1), both ends of the seven days (2), the six counts as built (4). Added, none of it can change list, book or word: form "stress"; `never_ranked`; the contracts named late; the charge beside the fee; the first line on dependence. **Changed at a door:** the read is refused if any run of step 1 ended with STOPPED, also after a later GO (the skeptic's find). 49 tests green, `ruff` clean.
