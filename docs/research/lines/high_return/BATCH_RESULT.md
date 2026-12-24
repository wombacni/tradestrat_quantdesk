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

## Wave 3 (23 Dec 2026)

Twelve tests, all Tier C (`slope_rank` would be B by the nine criteria alone). Figures are net, over the later years
the rule was frozen for: return a year and excess Sharpe, book against its comparison.

| Id | Rule | Test years | Book / comparison | Verdict |
|---|---|---|---|---|
| [`state_switch`](../../next-level/results/state_switch/RESULT.md) | Momentum names; dips below the average | 2019-26 | 32.1%, 0.85 / momentum held 37.7%, 0.90 | Simpler book better |
| [`reversal_open_funds`](../../next-level/results/reversal_open_funds/RESULT.md) | Weak-close funds, next open | 2022-26 | Sharpe -0.39 / funds held 0.34 | Falsified |
| [`crypto_trend_slow`](../../next-level/results/crypto_trend_slow/RESULT.md) | Crypto trend, slower | 2023-26 | Sharpe 0.57 / parent 0.54 | Cheaper, not better |
| [`trend_factor`](../../next-level/results/trend_factor/RESULT.md) | Eleven price averages | 2019-26 | 10.6%, 0.42 / momentum 13.9%, 0.53 | Falsified |
| [`slope_rank`](../../next-level/results/slope_rank/RESULT.md) | Steadiest risers, weekly | 2019-26 | 11.1%, 0.53 / SPY and T-bills 12.9%, 0.70 | Falsified |
| [`short_term_mix`](../../next-level/results/short_term_mix/RESULT.md) | Four short-term signals | 2019-26 | 10.7%, 0.49 / equal weight 13.2%, 0.58 | Falsified |
| [`turnover_continuation`](../../next-level/results/turnover_continuation/RESULT.md) | Heavily traded winners | 2019-26 | 14.1%, 0.54 / heavily traded 14.5%, 0.55 | Falsified |
| [`path_shape`](../../next-level/results/path_shape/RESULT.md) | Path of the past year | 2019-26 | 11.3%, 0.49 / momentum 14.3%, 0.54 | Falsified abroad |
| [`intraday_band`](../../next-level/results/intraday_band/RESULT.md) | Intraday breakout, flat by close | 2022-26 | 9.3%, 0.83 / funds held 5.7%, 0.39 | Within chance |
| [`ath_trend`](../../next-level/results/ath_trend/RESULT.md) | New all-time high, wide stop | 2019-26 | 7.6% / SPY at same exposure 15.2% | Falsified |
| [`pre_announce`](../../next-level/results/pre_announce/RESULT.md) | Stocks expected to report | 2019-26 | 6.1% / equal weight 10.5% | Behind |
| [`reversal_lowturn`](../../next-level/results/reversal_lowturn/RESULT.md) | Quiet stocks that fell | 2019-26 | 12.7%, 0.57 / quiet stocks 12.2%, 0.58 | Falsified, by a hair |

**Ranking large stocks from past price moves did not work from 2019.** Mean monthly rank correlation with the next
month's return among S&P 500 members: `path_shape` +0.004 (t 0.3), `trend_factor` -0.011 (t -1.2), `short_term_mix`
+0.001 (t 0.1; it also uses filing dates and industry codes), and `learned_weights_v2` of the earlier batch -0.005
(t -0.3).

**A lead in development did not carry over.** `ath_trend` beat all 30 random-entry draws in development (before 2016
on surviving companies only) and none of the 30 from 2019. Its RESULT file does not say how much of this is
survivorship.

**What did hold, each with its limit.**
- `crypto_trend_slow`: cost 0.97% a year against 2.39% for its parent, at an equal result.
- `short_term_mix`: the holding band about halved turnover (11 against 21 times a year), with no edge to protect.
- `slope_rank`: the index filter cut the largest loss from 32% to 20%, within chance.
- `intraday_band`: passed its three checks at 1 bp a side; after the paper's sample ends (from May 2024) its Sharpe
  was -0.24.

Some comparison rows of `reversal_open_funds` and `state_switch` are missing because the locked run crashed;
`trend_factor` (locked) and `short_term_mix` (US replication) were read a second time after a technical crash.

## Wave 4 (23-24 Dec 2026): minute bars of Nasdaq-100 stocks

Bought with Databento credit (98.07 USD; what is in it: `docs/DATA.md`, section "Databento minute bars"): one-minute
bars with volume and the opening and closing auction prices of the Nasdaq-100 stocks since May 2018, and of four index
funds. Five tests finished, none passed the bar. Returns are net; "over T-bills" where the rule has a level of its own.

| Id | Development 2018-22 | Locked 2023-26 | Replication | Comparison (development / locked) | Falsifiers | Tier |
|---|---|---|---|---|---|---|
| [`mom_fill`](../../next-level/results/mom_fill/RESULT.md): fill time of the five-name momentum book | b - a +8.6, c - a +7.8 points a year | b - a +0.6 (-10.9 to +10.3), c - a -0.6 (-11.6 to +10.0) | none possible | the book filled a day after its ranking (a) | not fired | none (measurement), cap B |
| [`orb_in_play`](../../next-level/results/orb_in_play/RESULT.md): opening-range breakout on busy stocks | -2.5% over T-bills, Sharpe -1.02 | +2.3%, Sharpe 0.79 | IWM and DIA 2018-26: -0.6% | SPY +10.3% / +14.2% | none of three fired | C |
| [`night_day`](../../next-level/results/night_day/RESULT.md): momentum winners held only overnight | 9.9% over T-bills, Sharpe 0.49 | 15.0%, Sharpe 0.52 | 2008-18, survivors: 9.3%, Sharpe 0.68 | same names all day 17.4% / 26.1% (replication 22.4%) | none of three fired; the claim is not shown | C |
| [`band_stocks`](../../next-level/results/band_stocks/RESULT.md): intraday noise band on single stocks | -18.1% over T-bills, Sharpe -1.59 | -17.3%, Sharpe -1.61 | IWM and DIA 2018-26, 1 bp: -3.4% | members at the same exposure 7.3% / 8.3% | two of three fired | C |

`mom_fill`: a is filled at the closing auction with the ranking of the day before, b at the same auction with the
ranking of the day itself, c at the next opening auction; a to c are compound net returns a year.

- **Cost and trade frequency decide intraday rules on single stocks.** `band_stocks` trades about 975 times the account
  a year; its break-even from 2023 is 0.24 bp a side against 2 bp assumed. `orb_in_play` breaks even at 3.9 bp from
  2023 and at zero in development. No quotes exist, so the true cost is not measured.
- **In `orb_in_play` the fill assumption decides, and busy openings beat quiet ones.** Per trade before cost from 2023:
  +0.13 initial risks with a next-minute fill, +0.33 with resting stop orders (an upper bound). The least busy names
  made +0.01; the difference is within chance.
- **Momentum winners earn overnight, but trading twice a day costs more than it saves.** Holding the same names all day
  earned more in all three periods.
- **The fill time of the monthly momentum book does not matter beyond chance.** No difference is large enough to see,
  or small enough to rule out; no change to the paper account.

`earn_react_intraday` (the earnings reaction book bought during the day after the reaction instead of at its close) was
first [stopped on Nasdaq-100 names](../../next-level/results/earn_react_intraday/STATUS.md) (11 bought events), then run
on minute bars of the parent's own event windows (1.61 USD, 24 Dec). Difference per event after cost against the
closing fill, average of four times: -4.5 bp (-15.5 to +6.3) in development, +6.2 bp (-3.4 to +15.6) from 2023. No
falsifier fired; Tier C ([result](../../next-level/results/earn_react_intraday/RESULT.md)).
