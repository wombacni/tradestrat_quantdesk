# x_rs_onset_map: status

- Plan frozen: hash d0b9313c39cf, code commit 2e60518. One run on 24 Dec 2026, 14:58 to 15:32 CET, 2,000 placebo runs.
- Data check and look-ahead probe ok; 135 registry rows (one per cell).
- **Result: noise.** 1 of 476 tests "holds", with a negative sign. Both falsifiers met. No tier (exploratory).
- Not opened: every price after 31 Dec 2018, the winners of the last 12 months, the three replication sets.
- Written: `MAP.md`, `DEV_NOTES.md`, tables below. Knowledge-base entry `x_rs_onset_map` exists. `rs_onset` is not started: the owner decides.

- After the run: column `passes_search` of `tests.csv` corrected from the stored p-values (`DEV_NOTES.md`).
- Open for the lead: the sign used for a "hint" (`DEV_NOTES.md`); no "holds" and no falsifier depends on it.

| File | Content |
|---|---|
| `result.json`, `supplement.json` | counts, sector, drift and carry-over tests, both lines against one, placebo distribution |
| `tests.csv` | families 1 to 4, all samples, p-values, verdicts |
| `curves.csv` | every cell at six horizons |
| `exits.csv`, `payoff.csv` | exits; hit rate, skewness, share of the best events |
| `durations.csv`, `sector_lines.csv` | Kaplan-Meier figures |
| `winners.csv`, `winner_firsts.csv`, `winner_paths.csv` | precision and recall; first firings; quartile paths of all winners together |
| `frequency.csv`, `frequency_paths.csv` | update-frequency reading |

Sector numbers in the tables: 0 consumer cyclical, 1 consumer defensive, 2 energy, 3 financials, 6 health care, 7 industrials,
8 materials, 9 real estate, 11 technology, 12 telecom and media, 14 utilities.
