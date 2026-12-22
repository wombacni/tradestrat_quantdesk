---
id: eq_composite
title: Broad equity composite of ten signal families, 100 to 200 names, long only
team: 1C proposal
published_evidence:
  - "Ball, Gerakos, Linnainmaa, Nikolaev 2016, JFE 121; Pontiff, Woodgate 2008, JF 63; Jegadeesh, Titman 1993, JF 48"
  - "Jensen, Kelly, Pedersen 2023, Is there a replication crisis in finance?, JF 78"
  - "Novy-Marx, Velikov 2016, A taxonomy of anomalies and their trading costs, RFS 29"
role: alpha
universe: US stocks, tercile or decile portfolios of published signals (stage 1); 500 to 1,000 largest US stocks (stage 2)
dataset: "ext/jkp portfolios__usa_all_factors_monthly_vw_cap and ext/osap ports_decilesvw"
dev_start: 2006-01-31
dev_end: 2018-12-31
locked_start: 2019-01-31
locked_end: 2025-12-31
replication:
  - name: developed_outside_us
    dataset: "ext/jkp all_countries_all_factors_monthly_vw_cap: gbr, jpn, deu, fra, can, aus, che, ita, swe, nld, hkg"
    start: 2006-01-31
    end: 2025-12-31
    reason: country factor files were never used in a rule of this project
benchmark: value-weighted US market of the same source
factors: [mkt_rf, smb, hml, rmw, cma, mom]
headline: grid_average
grid: {groups: [all_ten, fundamental_five, price_five], source: [jkp, osap], reset: [monthly, quarterly]}
costs: {bps: 0, borrow_bps: 0, financing_spread: 0.015}  # costs are subtracted monthly, see text
cash: zero
sizing: equal weight over signal groups, long legs only; the evaluated series is composite minus market
falsified_if:
  - grid average net active return below 1% a year, or alpha t against the market of the same source below 2, in 2006-2018
  - locked period below half of that
  - pooled long-short composite outside the US with t below 1.5
---
# eq_composite: many weak signals, equal weights

**Prior: 0.30 that a net active return exists in large and mid caps; active Sharpe 0.05 (-0.3 to 0.4), active return +0.2% a year (-1.5 to +1.5). Expect it to fail.** Rank 11. It is here because it is the broadest equity idea, and because stage 1 costs an hour on portfolios that are already on disk.
**The expensive part (point-in-time SEC data, weeks) is allowed only after a pass.**

**Mechanism.** Slow reaction, neglect of profitable boring firms, managers issuing shares when they are dear, demand for lottery stocks. Averaging lowers noise and trading; it creates no premium.

**Evidence, mostly against.**
- 51 signals, optimised, net of costs, 1988-2014: Sharpe 1.36 against 0.57 for the market in all but the smallest stocks [f], but **in the largest size quintile 0.50 against 0.57** [F, DeMiguel et al. 2020, Table IA.30, https://eprints.lancs.ac.uk/id/eprint/133724/1/DMNU_Manuscript_InternetAppendix_2019_01_08.pdf].
- From 2006, largest 90% of value, gross, a month: mean of 170 signals 0.08% long-short, -0.04% long side minus market. Cash-based profitability 0.66 and 0.40, net external financing 0.48 and 0.15. After a correction for luck every long side is zero [F, Table 2, https://arxiv.org/pdf/2607.06502].
- Live: MSCI USA Diversified Multiple-Factor index 12.8% against 14.7% over ten years to 2026-11, before fees [f]; AQR Large Cap Multi-Style about level [f]; Conservative Formula 2003-2022 10.5% against 10.0% a year [F, compounded by the lead from Table 4 of
  https://www.theglobeandmail.com/files/editorial/Investing/Formula-investing-paper.pdf].
- For: profitability and issuance are the two families that kept a positive large-cap sign after 2005; value came back in 2021-2026.

**Exact rule, stage 1.** Group = equal mean of its signals; composite = equal mean of the groups; `quarterly` resets the group weights at the end of March, June, September and December, `monthly` every month. JKP long leg = tercile 3 for (+), 1 for (-); OSAP long leg = mean of deciles 8, 9, 10
(portfolios are ordered so that 10 is the paper's long side: verify in the sheet first).

| Group | JKP | OSAP | one-way turnover a year assumed |
|---|---|---|---|
| momentum (price) | ret_12_1 + | Mom12m | 300% |
| residual momentum (price) | resff3_12_1 + | ResidualMomentum | 300% |
| low risk (price) | ivol_capm_252d -, beta_60m - | IdioVol3F, RealizedVol | 100% |
| long-term reversal (price) | ret_60_12 - | LRreversal | 100% |
| seasonality (price) | seas_1_1an +, seas_2_5an + | MomSeasonShort, MomSeason | 1000% |
| value (fundamental) | be_me +, ni_me +, ocf_me +, ebitda_mev + | BM, EP, cfp, EntMult | 50% |
| profitability (fundamental) | cop_at +, gp_at +, ope_be + | CBOperProf, GP, OperProfRD | 50% |
| issuance and payout (fundamental) | chcsho_12m -, eqnpo_12m +, netis_at - | ShareIss1Y, NetPayoutYield, XFIN | 50% |
| investment (fundamental) | at_gr1 -, noa_at - | AssetGrowth, NOA | 50% |
| accruals (fundamental) | oaccruals_at -, taccruals_at - | Accruals, TotalAccruals | 50% |

The list was fixed from the literature families without looking at returns. Do not use OSAP `Beta` or `BetaFP` (signed long **high** beta). Costs: subtract each month (mean turnover of the groups in the set) x 2 x 5 bp / 12. Series evaluated = composite minus market of the same source
(JKP excess against `usa_mkt_monthly_vw_cap`, capped like the portfolios; OSAP total return against French `mkt_rf + rf`; verify both before the run). The market is subtracted outside the engine, no short and no borrow; double cost doubles the monthly subtraction.
The six-factor alpha is reported only: it would remove the premia the composite is made of. **Monthly data: `ppy: 12` is needed and the bench's parser refuses it today.** Weights rows dated the month-end before use, run at `lag=0`, labelled upper bound. Published sorts are lag 0 and include small stocks: **an upper bound** for our account.
**Replication.** JKP country factors with the same names (long-short, signed), same group means, gross, `source` dropped (6 cells), equal average over the eleven countries, Newey-West t.

**Stage 2** (own pre-registration): 1,000 largest stocks; each signal a percentile rank; group score = mean rank; composite = mean of groups, at least 70% of the groups present; buy in the top 20%, sell below the top 40%; at most 200 names, equal weight; three monthly tranches, each reset every quarter;
filing values only after their acceptance time; delisted stocks missing before 2026, so history is an upper bound. 200 names at 100,000 USD are 500 USD each: fractional **day** orders before the close; Alpaca does not take fractional market-on-close orders [f, https://docs.alpaca.markets/docs/fractional-trading].
With whole shares about 100 names.
**Rejected variants.** Hedging with short SPY: without interest on the short proceeds the book must earn the T-bill rate twice over; a mix of factor ETFs: no alpha after listing [f]; machine learning.
**Correlation prior.** SPY 0.9 to 0.95; active part: stock momentum 0.3, reversal 0.
**Power.** At 4% tracking error 20 years give t = 2 for 1.8% a year; 80% power needs 2.5%. The likely answer is "no".

---

## Rulings of the main session (22 Dec 2026, frozen with this file, before any run)

- Text above taken over from team 1C without changes, unless a ruling here says otherwise.
- Developer, reader of the locked period and re-implementer are three different agents. The developer never sees locked or replication results before the freeze.
- Headline is the average over the grid. No cell is picked, now or later. All cells are shown.
- "Not blind" locked periods are a check, not evidence; then the replication set carries the weight.
- This candidate is one of 13 in the programme's Benjamini-Hochberg correction, whatever happens to it.
- Stage 1 only. Monthly data, `ppy: 12`. Labelled an upper bound. Stage 2 needs its own pre-registration after a pass.
