# Strategy batch of 23 Dec 2026: what came out

Ten tests. None passed the bar (Tier A was out of reach: none was blind, the cap was B). Full results:
`docs/research/next-level/results/<id>/RESULT.md`.

| Id | Rule | Verdict and tier | The number | Full result |
|---|---|---|---|---|
| `tech_energy_barbell` | Technology and energy 50/50, reset yearly | Tier C, within chance | Sharpe over SPY since 2019: +0.10 (-0.27 to 0.52) | [link](../../next-level/results/tech_energy_barbell/RESULT.md) |
| `turning_point_lev` | 2x index after calm rising months | Tier B, unproven; loss claim falsified | Smaller losses on 5 of 10 series (6 needed) | [link](../../next-level/results/turning_point_lev/RESULT.md) |
| `ndx_gold_mix` | Nasdaq-100 and gold 50/50 | Tier B, unproven | Largest loss since 2019: -24% (index -35%) | [link](../../next-level/results/ndx_gold_mix/RESULT.md) |
| `season_sectors` | Cyclical sectors in winter, defensive in summer | Tier C | Sharpe over SPY since 2019: -0.20 (before: +0.24) | [link](../../next-level/results/season_sectors/RESULT.md) |
| `dip_overlay` | Nasdaq-100, more on reversal-signal days | Tier C | Since 2022: +3.2 points a year over constant leverage (-0.5 to 6.9) | [link](../../next-level/results/dip_overlay/RESULT.md) |
| `ndx_leaders` | Ten Nasdaq-100 leaders with a watch list | Tier C | Turnover 3.9 a year since 2019 (plain momentum 7.3) | [link](../../next-level/results/ndx_leaders/RESULT.md) |
| `learned_weights` | Learned weights on five price metrics | Stopped at first check, no tier | Correlation with equal weights 0.985 | [link](../../next-level/results/learned_weights/RESULT.md) |
| `same_month_stocks` | Best stocks of the coming calendar month in past years | Tier C, falsified in development | Rank correlation 2005-18: -0.003 | [link](../../next-level/results/same_month_stocks/RESULT.md) |
| `earn_reaction` | Buy strong earnings reactions, hold 5-60 sessions | Tier C | Since 2019: -3.5 points a year against the same stocks | [link](../../next-level/results/earn_reaction/RESULT.md) |
| `learned_weights_v2` | The same five metrics, signs learned | Tier C, falsified | Rank correlation since 2019: -0.005 (equal mix -0.003) | [link](../../next-level/results/learned_weights_v2/RESULT.md) |

## What repeats

Leads seen in development often did not last: the season switch beat its mix and SPY to 2018, neither after; the
earnings drift (+0.88% over 60 sessions) was zero from 2019; the leaders board's edge per unit of risk disappeared.
The sector pair went from 26th of 36 to 2nd, so past rank said nothing. Effects had faded or ended: the
announcement-return and same-month premiums, and the winter-summer spread in the paper's own industry lists. Much of
the return was exposure (leverage, the dip overlay) or one sector (technology in the pair). Long histories showed how
much hung on particular eras or markets: gold's lead on the 1970s, leverage timing on the US.

## Most promising

`ndx_gold_mix` and `turning_point_lev` (Tier B), weakly: both rest on the reader's judgement and an easy replication
test; read strictly they are C. The mix had a much smaller worst fall in every period but less return in the fund
years. The leverage rule lost less than constant leverage on long US and Nasdaq series, not on most foreign ones; a
weekly decision addresses one visible cause. Third, `dip_overlay`: ahead of constant leverage in both periods and in
the long next-day histories, but within chance and much of it from 2020.

## Finished ideas

The same-month signal. The price reaction to earnings as an input. Free-sign learning of these five metrics on this
panel (learned models in general are not ruled out). Choosing a sector pair on its record. No named variant of the
season switch repairs the missing effect.

Owed for every test: an independent re-implementation.
