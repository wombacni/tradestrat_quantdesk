# short_term_mix: development notes (2011-01-03 to 2018-12-31; counts neither for nor against)

**Built.** `scripts/nl/tests_short_term_mix/` (rule, data, report, run_dev, run_locked, run_replication, 8 tests), `config/research/short_term_mix.yaml`. Universe, groups and announcement adjustment imported from `tests_reversal_lowturn`; monthly returns from `tests_same_month_stocks`. Numbers: `result.json`, `rank_correlations.json` (written before any book return), `data_check.json`, `probes.json`; daily paths in the store's `nl_results/short_term_mix/`. 14 registry rows.

**Data check.** Universe 324 / 402 / 497 a month (min/median/max). Median 358 with a seasonality value; 2011 has 82% of member days priced, 2018 99%. Probe ok, 9 books.

**Headline.** Composite rank correlation -0.005 (t -0.5); reversal 0.014 (t 2.1), industry momentum -0.027 (t -1.7), seasonality -0.011 (t -0.9), own risk 0.012 (t 0.9). Book excess Sharpe 0.72, 10.0% a year (9.3% at 10 bp); equal weight 0.71, 10.8%. Both falsifiers would be met if development counted.

**Readings of ambiguities.**
1. Seasonality ranks only stocks with a value (n = their count); the others get 0.5. Its rank correlation and its own book use those stocks only.
2. Monthly returns for seasonality use the R1-carried closes, as the other signals.
3. Residual standard deviation with ddof 2; ranks do not depend on it.
4. Comparison 8 replaces A by -IRR, ranked again.
5. Books carry their holdings from 31 December 2010, also into the locked period.
6. Delisting 0% and -100% for the composite and the equal weight; no held series of the composite ended.
7. Correlations between parts: Spearman of the scores at t, mean over months.
8. Turnover counts purchases and sales.
9. The CIK mapping is that of reversal_lowturn (its note 5: mild identity look-ahead).
10. Replication rows: one per part and composite (5 US, 4 developed).

**For the reader** (commit folder and yaml first; the read refuses otherwise). From the worktree root:

```bash
export QUANTDESK_STORE=/Users/wombacni/Documents/tradestrat_quantdesk/data/store
PY=/Users/wombacni/Documents/tradestrat_quantdesk/.venv/bin/python
H=7a09d26640aaddb54518a5af9327a70c3bde9bcc94fa5ea638b36d899df5a283
D=scripts/nl/tests_short_term_mix
$PY $D/run_locked.py --reader "<name>" --hash $H --check   # then without --check
$PY $D/run_replication.py --reader "<name>" --hash $H --set us_published_parts --check
$PY $D/run_replication.py --reader "<name>" --hash $H --set us_published_parts
$PY $D/run_replication.py --reader "<name>" --hash $H --set developed_ex_us_parts
```
`run_locked --check` takes several minutes.
