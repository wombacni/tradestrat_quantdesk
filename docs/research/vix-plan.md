Amendment 21 Dec: lag 1 for all inputs, decided before any result. (Weight decided at the close of t uses SPY, VIX and VIX3M through t-1, is entered at the close of t and earns from t+1; lag 0 only as a labelled upper bound; docs/WORKPLAN.md realism rule.)

# VIX research plan (pre-registration)

Status: **plan only, nothing run.** No backtest, return or performance number for any rule below has been
looked at; the rules, grids and acceptance criteria are fixed here before any test. Anything touching an
existing strategy needs the owner's approval after the tests. Protocol: `docs/RESULTS.md`. Written 2026-12-21.

## 0. Data coverage (inspected, no returns examined)

| Series (`data/store/daily`) | From | To | Note |
|---|---|---|---|
| `_iVIX` | 2000-01-03 | 2026-12-11 | index level, OHLC |
| `_iVIX3M` | 2006-07-17 | 2026-12-11 | limits any term-structure rule to 2006-07+ |
| `_iVIX9D` | 2011-01-03 | 2026-12-11 | |
| `_iVVIX` | 2007-01-03 | 2026-12-11 | |
| `VIXY` | 2011-01-04 | 2026-12-11 | `close` is split-adjusted (adjusted/raw ratio takes 7 values: several reverse splits); use adjusted `close` only |
| `VXX` | **2018-01-25** | 2026-12-11 | only the post-2018 series; no 2009-2017 history |
| `SPY`, `SHY` (2002), `BIL` (2007-05), `TLT`, `IEF` | 2000 / 2002 / 2007 | 2026-12-11 | |
| SVXY, UVXY, XIV, SGOV, VIX futures | missing | | no short-vol or futures data at all |

Consequences: standalone rules below use only `_iVIX`, `_iVIX3M`, SPY and cash (BIL; SHY before 2007-05, with a
zero-cash sensitivity). No rule needs VIXY, which avoids roll-decay and split artefacts; VIXY/VXX enter only the
research-only item S4 in section 3. The VIX-futures basis cannot be measured; VIX/VIX3M is the spot-index proxy
for term structure (it is a cash-index ratio, not a tradable basis).

## 1. Literature

Verified = journal, volume and finding confirmed by search this session. "To verify" = finding is consistent with
secondary sources but the exact venue or numbers were not confirmed; check before citing publicly.

| Paper | Finding | Sample | Survives costs / fragile | Check |
|---|---|---|---|---|
| Moreira & Muir 2017, *J. Finance* 72(4):1611-1644 | Scaling factor exposure by inverse of last month's realised variance raises alpha and Sharpe for market, value, momentum, profitability, carry | 1926-2015 | Monthly rebalance, low turnover; the headline uses in-sample regression weights | Verified |
| Cederburg, O'Doherty, Wang & Yan 2020, *JFE* 138(1):95-117 | In 103 equity strategies, real-time (out-of-sample) vol-managed versions do not reliably beat unmanaged ones (outperform in about 53 of 103); helps momentum, profitability, BAB, not most others | to 2015+ | **Fragile**: edge not robust out of sample; the prior for any new overlay is "no gain" | Verified |
| Barroso & Santa-Clara 2015, *JFE* 116(1):111-120 | Momentum volatility is predictable; scaling to constant vol roughly doubles Sharpe and removes crashes | 1927-2011 | Robust for momentum; costs of monthly rescaling are small | Verified (details secondary) |
| Daniel & Moskowitz 2016, *JFE* 122(2) (NBER 20439) | Momentum crashes occur in panic/rebound states (bear market + high vol); dynamic weights beat constant-vol scaling | 1927-2013 | Dynamic weights use in-sample forecasting regressions: fragile as a trading rule | Verified (details secondary) |
| Simon & Campasano 2014 (EFMA 2013 working paper; journal venue to verify) | VIX futures basis does not predict spot VIX changes but predicts futures returns; short in contango, long in backwardation, hedged with E-mini | 2006-2011 | Reported robust to costs; short sample dominated by 2008; **cannot be replicated here (no futures)** | To verify |
| Bollerslev, Tauchen & Zhou 2009, *RFS* 22(11):4463-4492 | VIX^2 minus realised variance (variance risk premium) predicts S&P returns, strongest at quarterly horizon | 1990-2005 | Quarterly horizon, low turnover; weak out of sample in later work, few independent observations | Verified |
| Copeland & Copeland 1999, *FAJ* 55(2):73-81 | VIX changes lead daily returns; after VIX rises large-cap and value outperform, reverse after falls | 1992-1997 | Short sample; a later study finds significance only for holds of 30+ days | Verified |
| Giot (working paper 2002; JPM 2005 to verify) | Rising VIX coincides with negative returns, very high VIX levels followed by positive short-horizon returns, very low levels weakly negative | 1990-2003 | Few independent spike episodes, clustered in crises; low power | To verify |
| Whaley 2013, *JPM* "Trading volatility: at what cost?" (details to verify); Eraker & Wu 2017, *JFE* 125(1):72-98 | Long VIX-futures/ETN products lose heavily (constant-maturity 1-month futures about -30% per year, 2006-2013) via negative roll yield and a negative risk premium | 2006-2013 | Roll decay is large and persistent; the *short* side looks great until a spike | Eraker-Wu verified; Whaley to verify |
| Augustin, Cheng & Van den Bergen 2021, *FAJ* "Volmageddon and the Failure of Short Volatility Products" | 5 Feb 2018: hedging flows of inverse VIX ETPs amplified the spike; XIV lost over 80% in a day and was terminated | 2018 | Short-vol carry **does not survive** tail risk without hard caps; XIV is not in the store (survivorship) | Verified |
| Leverage effect (Black 1976; Whaley, *JPM* 2000 and "Understanding VIX" 2008) | SPX and VIX returns are strongly negatively correlated, asymmetric: VIX rises more on down days than it falls on up days | long | Descriptive, not a trade by itself | Whaley 2000 venue to verify |

Take-aways pre-registered as priors: (a) unconditional vol-timing of the market has a modest, unstable edge out of
sample (Cederburg et al.); (b) the best-supported use is crash protection for momentum (Barroso, Daniel); (c) spike
buying and VRP timing rest on few independent episodes; (d) long-vol ETPs are not a source of return, short-vol is
a tail bet.

## 2. Overlay test plan for existing strategies (test only, nothing implemented)

**Targets (6):** `mom_rot_ndx100`, `mom_rot_sp500`, `mom_rot_sectors`, `dual_momentum_etf`, `meanrev_etf_opt`,
`portfolio_core`. Base = the stored `returns.csv`/weights of run `local-2026-12-14`, rerun unchanged as control.
The overlay multiplies the target weight vector by `m_t` in [0,1] (no leverage); the removed exposure goes to cash
(BIL). Hypothesis direction is fixed in advance: de-risking helps momentum books (Barroso, Daniel) and is expected
to **hurt** `meanrev_etf_opt` (reversal pays after high-VIX days; `ibs_vix` already scales up in stress). For that
strategy the overlay is a falsification control and is only recommended if it improves, against the prior.

**Timing (the 16:15 issue).** The VIX and VIX3M cash indices are calculated until 16:15 ET, 15 minutes after the US
equity close. A signal built on VIX close of day t cannot drive a 16:00 order on day t, and the repo contract is
signal at close t, weights applied to t+1 returns. Primary rule: **use the VIX values of day t-1 for the weight
decided at close t** (one-day lag, fully implementable, costs some reaction speed in fast crashes). The same-day
version (VIX_t) is reported only as an upper bound, labelled "not implementable at the close; would need a next-open
fill, which close-to-close returns cannot model". Intraday VIX is not in the store. No overlay passes on the
same-day version alone.

**Rules and fixed grids (one parameter set per rule shared by all 6 strategies, chosen on pooled development data
of the five momentum/book targets only; `meanrev_etf_opt` is excluded from the pooled choice because its prior runs
the other way, and it is evaluated with the parameter set chosen on the other five, so it cannot pull the choice):**

| ID | Rule | Grid | Trials |
|---|---|---|---|
| O1 term structure | r = VIX/VIX3M (t-1). m = `s` if r > `th`, else 1. Re-entry when r < `th` - 0.03 (fixed hysteresis) | `th` {0.95, 1.00, 1.05} x `s` {0, 0.5} | 6 |
| O2 VIX percentile | p = percentile of VIX(t-1) within the trailing `W` days. m = 0.5 if p >= `q`, else 1 | `W` {252, 756} x `q` {80, 90, 95} | 6 |
| O3 volatility targeting | m = min(1, `target` / sigma_hat), sigma_hat = annualised stdev of the strategy's own net returns over `L` days to t-1; `target` = expanding-window median of that strategy's sigma_hat (not tuned) | `L` {21, 42, 63} | 3 |

15 configurations x 6 strategies = **90 trials** entered into the deflated Sharpe. Walk-forward per
`quantdesk/validation.py` (expanding, 1-year folds, plateau selection, first test year 2010 for O1 because VIX3M
starts 2006-07; O2/O3 also reported from 2005). A rule that is the plateau choice in fewer than 70% of folds is
reported as unstable.

**Acceptance (all must hold before the owner is asked to approve; judged against the unchanged strategy):**
1. Development walk-forward: max drawdown reduced by at least 20% relative (e.g. -30% to -24%) **and** paired
   block-bootstrap (21-day blocks, 5000 draws) 95% CI of the Sharpe difference has lower bound >= -0.15.
2. Improvement (drawdown down, CAGR cost <= 1.5 percentage points) in at least 4 of 6 strategies, and for every
   strategy where it is proposed; meanrev_etf_opt judged on its own.
3. Stress windows 2008, 2018-02, 2020-03, 2022: drawdown inside the window improves in at least 3 of 4, and the
   result survives dropping 2008 and 2020 together (not a two-episode result).
4. Holdout 2022-01-01 onward read once after freezing: same sign for drawdown change, Sharpe difference >= -0.10.
5. Costs: switching turnover of the overlay charged at 5 bp/side; criteria 1-4 hold at 2x cost.
6. Lag check: still passes with a 2-day lag (shows it does not depend on the 16:15 data).
Failing any item means the overlay is reported as "no effect" and not proposed.

## 3. Standalone S&P 500 / VIX strategies

All three trade SPY and cash only (Alpaca-tradable, no shorting, no leverage), signals from VIX values of t-1,
weights at close t applied to t+1 (same timing rule as section 2). Benchmarks: SPY buy-and-hold and a **matched
exposure** SPY/cash blend (same average time in market), so any gain from simply holding less is not mistaken for skill.

**S1 term-structure regime** (family `vix_regime`). Long SPY when VIX/VIX3M(t-1) <= `th`, else BIL. Grid `th` {0.95, 1.00, 1.05}: 3 trials. Data 2006-07+ (VIX3M); ~20 years, includes 2008, 2011, 2018, 2020, 2022. Weakness: it is O1 with s = 0 applied to buy-and-hold; if O1 fails on momentum books S1 is still evaluated on its own.

**S2 spike buyer** (family `vix_spike`; Copeland, Giot). Event rule: when VIX(t-1) percentile within trailing `W` days reaches `q`, hold SPY for `H` trading days from the next day (events restart the clock), else BIL. Grid `W` {504} x `q` {90, 95, 97.5} x `H` {5, 10, 21}: 9 trials. Data 2000+. Honest limit: the independent events cluster in about a dozen episodes (2002, 2008, 2010-11, 2015, 2018, 2020, 2022), so the confidence interval will be wide; a bootstrap by episode is reported next to the daily one. Likely time in market under 15%: judge by Sharpe and by return per unit of exposure against the matched-exposure benchmark.

**S3 variance-risk-premium timing** (family `vix_vrp`; Bollerslev-Tauchen-Zhou). Month-end signal: VRP = VIX^2/252 - realised variance of SPY close-to-close returns over `RW` days (daily-return proxy; the paper used intraday realised variance). Hold SPY for the next month if the expanding-window percentile of VRP(t-1) >= `c`, else BIL (monthly, low turnover). Grid `RW` {21, 63} x `c` {0.33, 0.5}: 4 trials. First signal after 3 years of history (2003). About 280 monthly observations only.

**S4 research-only, not proposed for Alpaca: short VIXY in contango.** Documented return source (Eraker-Wu, Whaley) but: no VIX futures and no SVXY/XIV in the store; VIXY data starts 2011 with several reverse splits; borrow availability and fees on Alpaca are unknown and cannot be backtested; a spike (Feb 2018, Mar 2020) can exceed any stop through gaps. If the owner wants it, it needs a separate pre-registration with a hard weight cap (<= 5% of the book), a borrow-fee assumption of at least 5% per year, and the Feb 2018 gap treated as a mandatory stress case. Long VIXY as a hedge is expected to be a net drag (roll decay) and is not planned.

Not planned: SPX-VIX return correlation as an independent trade (leverage effect is descriptive; use rolling correlation only as a diagnostic on the market page).

Total new trials for the family: 3 + 9 + 4 = 16 (+ 90 for overlays), counted in one pool for the deflated Sharpe.

## 4. Validation protocol (per docs/RESULTS.md)

- Folds: expanding walk-forward, 1-year test folds, plateau selection; development to 2021-12-31, holdout 2022-01-01 to the last date, read once (`read_count: 1`).
- Output files: `summary.json`, `returns.csv` (with `oos`, `holdout`, `exposure`, `ret_2x`, `ret_gross`), `meta.json`, `sensitivity.json`, `folds.json`, `costs.json`. Stage `research`; ids `vix_term_regime`, `vix_spike_spy`, `vix_vrp_spy`. Overlay results go in a separate run folder per strategy (`<id>__ov_o1` style) and never replace the base record.
- Bootstrap 95% CI (stationary block, mean 21 days) of the out-of-sample Sharpe, and for overlays of the paired difference. Verdict `pass` only per protocol item 9 (CI above zero or above benchmark, survives 2x cost, deflated Sharpe >= 0.95).
- Costs: 5 bp/side on SPY, 1x and 2x, break-even level in `costs.json`; BIL at 1 bp.
- Look-ahead test: for every rule, perturb VIX, VIX3M and SPY values at dates >= t and verify the weight at t is unchanged; also verify the lag (changing VIX(t) must not change the weight decided at close t). Percentile and median must use trailing or expanding windows only.
- Stress windows reported separately: 2008-09 to 2009-03, 2018-02, 2020-02 to 2020-04, 2022 full year, with strategy vs benchmark drawdown.
- Survivorship: SPY and indices are unaffected; note that XIV/SVXY-type products are absent.
- Compare to benchmarks: SPY, matched-exposure blend, and for overlays the unchanged strategy.

## 5. Risks

- **Overfitting / low power:** crisis episodes are few; every rule is a bet on 3-6 independent events. Grids are deliberately small and shared across strategies.
- **VIX timing:** 16:15 close and the one-day lag cost reaction speed; same-day results must not be used for the verdict.
- **Cost of insurance:** de-risking in rebounds (2009, 2020, 2022 H2) can cost more than it saves (Daniel-Moskowitz); whipsaw around the threshold raises turnover.
- **Regime dependence:** the VIX/VIX3M signal comes from a period of long calm periods and sharp spikes; 2022 (slow grind, little backwardation) is the likely failure case.
- **Vol-managing is unproven out of sample** (Cederburg et al.): acceptance criteria are strict on purpose.
- **Proxy risk:** VIX3M ratio is not a futures basis; VRP uses daily realised variance.
- **Tradability:** Alpaca borrow/shorting and ETP behaviour (VIXY splits, roll decay, gap risk) cannot be backtested here; no VIX product is in the proposed live sleeve.
- **Existing strategy interaction:** an overlay that fires at once on all six books raises concentration in cash; test portfolio_core with the overlay on the sleeves vs on the book.

## 6. Recommended order and effort

1. **Data and plumbing (0.5 day):** aligned VIX/VIX3M/SPY/BIL panel with the t-1 lag helper and the look-ahead test harness (one module `quantdesk/vix_signals.py`, one config `config/research/vix.yaml`).
2. **S1 + O1 (1 day):** same signal, cheapest, answers both questions; first run S1 on development, freeze, then overlay on the momentum books.
3. **O3 vol targeting (0.5 day):** best literature support for momentum (Barroso); run on mom_rot_* and dual momentum.
4. **O2 (0.5 day).**
5. **S2 spike buyer (1 day)** including episode-level bootstrap.
6. **S3 VRP (1 day).**
7. Holdout read, owner review of results, then (only on approval) implementation in `config/strategies.yaml`; S4 only if the owner asks.

Estimated total about 4-5 working days; recommended top priority is **S1 and O1 (VIX/VIX3M backwardation)**, followed by O3 for the momentum books.
