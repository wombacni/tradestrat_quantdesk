# Panel round 1: the desk steward (23 Dec 2026)

Nothing was run. Figures are quoted from the records.

**Starting fact.** `mom_rot_ndx100` already has a beta of 1.31. Each candidate must say what it adds to that
book, or to QQQ levered to the same beta. No US stock or ETF year is unseen.

## Votes

| | Closest entries | New | Vote | Reason | Required change |
|---|---|---|---|---|---|
| C1 | `mom_rot_ndx100`, `tech_momentum`, `mom_div`, `sector_rel_resid_mom`, `idea_b10` | Volatility-scaled score; watch list | ADVANCE-IF | Residual (+0.13 against +0.46 for 6-1), composite (+0.23), buffer (+0.73 against +0.68), inverse-volatility weights and volume confirmation (X9) are tested: all inside noise. Classes `benchmark_beta` and `no_better_than_simpler`, over three times; no reason why not again. Rungs 2 and 3 "wait for a panel that includes dead companies". | Board as a dashboard display, no trial. One frozen arm (long horizons only) inside open point 1. |
| C2 | `mom_rot_ndx100__ov_o3`, `risk_layer` (R1, R10), `x_momentum_vs_qqq_factor`, `x_core_leverage_drawdown` | Sizing on beta; exposure above 1x | ADVANCE-IF | Rung 1. Both arms hold the same stocks, so missing delisted names bias both alike. Daily data can decide realised against target beta; it cannot decide the return difference. | Frozen 6-1 top-5 book, no new selection. Headline: beta error. |
| C3 | `idea_w2_05` (reject), `ind_trend`, the filtered index in `tech_momentum`, `x_core_leverage_drawdown` | Exposure above 1x; comparator at equal average exposure; indices before 1995 | ADVANCE-IF | The only candidate with unread data and no survivorship problem. It continues the one drawdown finding that held: the whole-market filter. The volatility part repeats a rejected idea. | Drop the volatility state. Constant leverage at a stated beta is the yardstick; the trend rule is the one test. |
| C4 | `idea_w2_10` (reject), `vix_term_regime`, `risk_layer` R3 | Nothing | REJECT | Timing between two strategies. Rung 4, about five episodes; the effect sits in the loser leg. R3: +4.7 points in 2008, -10.2 in 2020. | None. |
| C5 | `mom_rot_ndx100` (eight signals), `x_overnight_only`, `idea_a2` | Open prices as ranking input | ADVANCE-IF | One new element; held monthly, so `x_overnight_only`'s cost objection does not apply. But a ninth signal where eight were "within sampling noise", and no large-cap effect size was read. | Read the large-cap figure, write the power line. Then one fixed arm beside C1's. Otherwise PARK. |
| C6 | `idea_w2_14` (reject), `mom_div` | Leverage on calm names | PARK | `mom_div` points the other way: five names held at 71% and 48% earned more than the calm book at equal risk. | Reopen with survivor-free prices. |
| C7 | `ind_trend`, the 18 overlays, `vix_term_regime` | Nothing with evidence | REJECT | Lesson 5: 48 industries did not beat one whole-market signal. Breadth from survivors (58 of 98 members priced in 2007) is biased. | Dashboard display only. |
| C8 | `idea_w4_01` (reject), `idea_w4_02` | Earnings dates (unread set) | PARK | "Drift after earnings is gone in large caps since 2006". DECISION section 5 lists large-cap earnings drift as not continued. | Wait for Bloomberg dates. |
| C9 | `idea_b17` (reserve), `tech_momentum` X9 | Nothing | PARK | Two readings with opposite signs; the classic study excluded Nasdaq. Choosing the sign afterwards is `selection`. | None now. |

## Ranking and what each proposal needs

**P1. The levered index at a stated beta (C3, reduced).** QQQ at constant beta 1.3, financed at T-bill plus
2.5% (A1), drawdown distribution written first. Then one test: the index trend filter against constant leverage
of the same average exposure.
- Reuses: `ext/index_daily`, `meta/rates.csv`, QLD and SSO from 2006 to check a synthetic daily-reset series, the
  filtered-index baseline of `tech_momentum`.
- Open points 2 and 8. Criterion 8 depends on point 8: US leveraged funds are closed to EU retail clients.
- Tier B at most: criterion 6 can be met on non-US indices before 1995, which no test has read; US years are not
  blind. Expect a description of losses, not alpha.
- Order: first. No stock data. Cap: 12 trials.

**P2. The momentum book at a stated beta (C2).**
- Reuses: the frozen `mom_rot_ndx100` settings, the bare lag-1 paths in `nl_results/risk_layer`,
  `quantdesk/risk_metrics.py`, P1's yardstick.
- Open point 3.
- Tier C expected. Tier B would need alpha t 2.0 against the same book at constant leverage.
- Order: after P1. It need not wait for open point 1; levels stay biased. Cap: 6 trials.

**P3. Leaders board as a display, and open point 1 with added arms (C1, perhaps C5).**
- Reuses: `quantdesk/radar.py`, `signals.residual_momentum`, the buffer in `momentum_rotation.py`, the delisted set.
- It is open point 1 plus one arm (two with C5), each paired against plain 12-month and 6-1 momentum.
- Tier C at most: not blind, rung 2, no unused replication set.
- Order: inside the pre-registration of open point 1, never before it. Cap: 4 added trials.

Open point 9: all three stay on rungs 1 and 2.

## Contradictions with the records

- Financing "T-bill plus 1.5 to 2.5%" (conditional note). Protocol A1: "the T-bill rate plus **2.5%**, not 1.5%".
- C1 "must beat plain 6-1". Knowledge base: "For a momentum variant: plain 12-month momentum with the
  same number of names". 6-1 was chosen in sample.
- C1 calls the radar measure index-relative. `docs/SECTOR_RADAR.md`: "beta-adjusted excess return against the
  sector", on S&P 500 members. Its tested cousin `sector_rel_resid_mom` is retired (alpha -1.8% a year).
- C3's volatility state against `idea_w2_05`: "Real-time Sharpe 0.42 against 0.46 unmanaged", reject.
- `ext/intl_stocks` is no replication set for a momentum variant: `tech_momentum` ran plain momentum on it.
- DECISION section 4: "Any levered variant states its drawdown distribution before it is run." None does.
- `knowledge_base.py` reports "no entry for docs/research/lines/high_beta"; its test fails until one exists.

## Where I expect to disagree most with the portfolio manager

He will want C1 run in full: all horizons, all radar metrics, leverage, the best version as headline.
`mom_rot_ndx100` scored 0.50 with frozen settings, 0.42 with settings re-chosen each year,
0.17 with the design redone each year. After about 5,000 counted trials a record needs a Sharpe near 1.3; the
best reaches 0.95. One more composite on years read three times adds trials, not evidence. More return is
available by holding more of the frozen book. That is a risk decision (P1, P2) and costs no selection trial.
