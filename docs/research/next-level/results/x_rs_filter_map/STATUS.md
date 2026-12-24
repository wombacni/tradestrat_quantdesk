# x_rs_filter_map: status

- Plan frozen: hash 3bce7e7e6c83, code commit ff22867. Each stage ran once on 24 Dec 2026 (CET): confirm 17:45, run 17:46 to 17:53, learn
  17:54 to 18:49. 2,000 placebo runs. Data check, split guard and look-ahead probe ok. 120 registry rows (2, 66, 52).
- **Result: no filter holds in the direction of its reason, no intraday pattern is "to confirm", no model beats momentum only.** All three
  falsifiers met. Block 0: both hints open. No pairs. No rule. No tier (exploratory).
- Used: 96 cells (51 filters, 15 intraday, 10 models, 20 fits without a family), 221 tests, 22 model settings. With the first map the line stands
  at 231 cells and 697 tests.
- Not opened: every price from 3 January 2022, the replication sets.
- Next: the owner decides (`docs/WORKPLAN.md`, point 17). Advice: do not use the locked years on this in large US stocks.

| File | Content |
|---|---|
| `FILTER_MAP.md` | the result in words and tables |
| `block0.json` | the two hints on 2019 to 2021 |
| `result.json` | data check, verdict counts, what holds, execution and data readings |
| `tests.csv` | filters and intraday: every sample, interval, p-value, verdict |
| `winners.csv`, `payoff.csv` | best and worst share, recall; hit rate, skewness, share of the best events, both sides |
| `learn_family_5.csv`, `learn_family_6.csv` | models against the baseline; trees without one feature family |
| `learn_readings.csv`, `learn_shuffled.csv` | each model's own figures; the same fits on shuffled targets |
| `learn_importance.csv`, `learn_feature_importance.csv`, `learn_stability.csv`, `learn_dependence.csv` | what the models use |
| `learn_sequence_beyond.csv`, `learn_sequence_paths.csv` | the sequence net: what it adds, average input paths |
| `learn_settings.csv`, `learn.json` | chosen settings per test year; summary |

Scores, events and minute values by stock are only in `data/store/nl_results/x_rs_filter_map/`.
