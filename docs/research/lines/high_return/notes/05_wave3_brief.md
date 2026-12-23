# Wave 3: nine tests the owner chose on 23 Dec 2026 (afternoon)

Read `03_test_brief.md` (how a test is designed and developed, two phases) and `../BATCH_RESULT.md` (what the
first ten tests showed) before your own section. Rules that apply to all nine:

- **Survivor data is not a judge.** For any rule on single stocks the years before 2019 are development: shown,
  counted neither for nor against. The judge is the locked period from 2 Jan 2019, where membership and prices are
  near complete. Two tests of the first batch changed sign between the two.
- **Reuse, do not rebuild.** Joined stock panel: `scripts/nl/tests_ndx_leaders/stock_join.py`
  (`joined_panel("sp500" | "ndx100", end)`); data rules R1 (short holes) and R2 (unrecorded splits):
  `scripts/nl/tests_learned_weights_v2/`; event books with slots: `scripts/nl/tests_earn_reaction/`; minute bars and
  the 15:40 signal: `scripts/nl/tests_dip_overlay/`; a finished example of every file a test leaves behind:
  `scripts/nl/tests_ndx_leaders/` with `docs/research/next-level/results/ndx_leaders/`. Import; write only what
  differs.
- **Granularity section** in every pre-registration (what the rule needs to be decided and filled, what the store
  has, the assumption where it is coarser).
- **Second versions** (protocol amendment A13) name their parent, state the one change, and are capped at Tier B.
- **Keep it small.** A pre-registration of at most 900 words; a grid of at most four cells with the average as
  headline; comparisons always include the index and the plain form of the same rule at the same exposure.
- **Hand-back of Phase A, at most 200 words:** the id and hash from `bench.prereg check`, the rule in three
  sentences, the periods and the replication set, and a numbered list of only those decisions that need the lead's
  ruling. The lead reads the file itself. Then stop and wait for the go.
- **Hand-back of Phase B, at most 300 words:** development headline with interval, the comparisons, the
  falsifiers' state in development, ambiguities, registry rows, exact commands for the reader.

## The nine

| Id | Rule | Source (read the whole note) | Parent or closest record |
|---|---|---|---|
| `state_switch` | The five-name Nasdaq-100 momentum book while QQQ is above its 200-day average, the 15:40 reversal rule at full size below it | `hunt_second_versions.md`, strategy 2 | `mom_rot_ndx100` (trend filter), `risk_layer`, `meanrev_etf_opt_1540`, `dip_overlay` |
| `reversal_open_funds` | The reversal signal on 24 equity funds, bought at the next open instead of the next close, slots of one eighth, gross at most 1.5 | `hunt_second_versions.md`, strategy 3 | `meanrev_etf_fresh`, `meanrev_etf_book`; review team C on the next-open entry |
| `crypto_trend_slow` | The Bitcoin and Ether trend rule without its fastest channels, at a 50% volatility target | `hunt_second_versions.md`, strategy 5 | `crypto_trend` |
| `trend_factor` | Monthly ranking of S&P 500 members by a regression on moving averages of 3 to 1,000 days, top 50; a ridge form beside it | `hunt_trend_systems.md`, system 2 (Han, Zhou, Zhu 2016) | `tech_momentum`, `learned_weights_v2` |
| `slope_rank` | Ranking by the annualised slope of a 90-day exponential regression times its R-squared, position sizes by average true range, an index filter on new buys | `hunt_trend_systems.md`, system 5 (Clenow 2015) | `mom_rot_sp500`, `risk_layer`, `ndx_leaders` |
| `short_term_mix` | A composite of four short-term signals, bought in the top tenth and held until it leaves the top half | `hunt_recent_papers.md`, rule 2 (Blitz et al. 2023) | `resid_reversal_sp500`, `reversal_lowturn` (in design) |
| `turnover_continuation` | Last month's winners among heavily traded stocks, held one month | `hunt_recent_papers.md`, rule 3 (Medhat, Schmeling 2022); knowledge base `idea_b17` | `mom_rot_sp500`, `reversal_lowturn` |
| `path_shape` | A learned model on twelve cumulative monthly returns (the shape of the past year's path) | `hunt_recent_papers.md`, rule 5 (Murray, Xia, Xiao 2024; check the public replication package) | `learned_weights`, `learned_weights_v2` |
| `intraday_band` | Intraday trend on SPY and QQQ: enter when the price leaves a band of its usual move for that time of day, flat by the close; 1-minute bars | `hunt_recent_papers.md`, rule 6 (Zarattini et al. 2024) | `open_us_orb`, `x_intraday_momentum_us` |

Notes per test:

- `state_switch`: the 15:40 form needs minute bars (2016 on); follow `dip_overlay` in keeping the executable form
  and the next-day form apart. The momentum book's members are complete only from 2019. Comparator: each part
  alone, and the plain trend filter that goes to T-bills.
- `reversal_open_funds`: an open fill needs reliable opens of the 24 funds; check them (coverage only). The parent
  records lost their edge with a next-close fill; say what an order at the open means for a person (an order
  placed before the open). Judge on the years the parents' holdout covered and after; not blind.
- `crypto_trend_slow`: the history is spent (`notes/crypto.md`); say so, cap at B, and make the decidable
  readings turnover, cost and the loss figures against the parent. Weekday fills against seven-day fills as a row.
- `trend_factor` and `path_shape`: learned models. `learned_weights_v2` showed that price metrics carried no
  ranking information among S&P 500 members from 2011 and that yearly refits chase sign flips. State what is
  different here and why it could do better; first reading before any return: the rank correlation of the
  forecast with realised returns in development, with the locked period as the judge. For `path_shape`, find out
  whether the replication package holds trained weights; a frozen published model costs one trial.
- `slope_rank`: the published system resizes positions and filters new buys by the index trend; daily data can do
  both. Comparator: plain 12-month momentum with the same number of names, and the leaders board.
- `short_term_mix` and `turnover_continuation`: both turn the book over fast; net of 5 bp and double is the
  headline. `turnover_continuation` needs a turnover measure: use what `reversal_lowturn` decides (see its
  pre-registration when it exists), else dollar volume against the stock's own one-year median.
- `intraday_band`: minute bars exist for SPY and QQQ from 2016 only. Costs decide intraday rules (lesson 12 of the
  knowledge base: the opening-range rule lost two thirds of its gross result): spread and slippage per trade are
  stated first, with the break-even cost as a reading. A 2026 replication reports decay: find it.
