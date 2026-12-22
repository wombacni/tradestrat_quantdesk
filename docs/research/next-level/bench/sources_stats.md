# Sources of bench/stats.py: published values checked

Checked 2026-12-22 by worker B of team 2A. "Printed" was read in the opened file (PDF text extracted locally with
macOS PDFKit); "computed" is the output of `scripts/nl/bench/stats.py`. The checks run in
`scripts/nl/bench/tests/test_stats.py`.

## Not opened

- Bailey and Lopez de Prado, journal papers (deflated Sharpe ratio 2014, Sharpe ratio efficient frontier 2012) at
  davidhbailey.com: HTTP 429. The authors' own slide decks below carry the same examples and were used instead.
- From memory, not verified: Politis and Romano (1994), Newey and West (1987), Huberman and Kandel (1987) (the
  latter as restated by Kan and Zhou), Patton's MATLAB code for the block length.

## Deflated Sharpe ratio

Lopez de Prado, slide deck at
<https://www.nomura.com/events/9th-annual-global-quantitative-investment-strategies-conference/resources/upload/10_00_Marcos_Lopez_de_Prado_20150510.pdf>,
"The Deflated Sharpe Ratio" and "Numerical Example", slides 11 to 14. Same formulas and numbers:
<https://pdfs.semanticscholar.org/c215/d0a2064ce1a3565d276475abc84305418f0f.pdf>.
Inputs: annualised SR 2.5, T = 1250 daily, 250 days a year, variance of trial SRs 1/2, skewness -3, kurtosis 10.

| Case | Printed | Computed |
|---|---|---|
| N = 100: SR0 per day | 0.1132 | 0.113172 |
| N = 100: DSR | 0.9004 | 0.900397 |
| N = 46: DSR | 0.9505 | 0.950502 |
| normal returns (0, 3), N = 88: DSR | 0.9505 | 0.950491 |

## Probabilistic Sharpe ratio and minimum track record length

Lopez de Prado, "The Sharp Razor" slides,
<https://newyork.qwafafew.org/wp-content/uploads/sites/4/2017/01/Lopez_de_Prado_Sharpe.pdf>, slides 16 to 25.
Example: monthly SR 0.458, skewness -2.448, kurtosis 10.164.

| Case | Printed | Computed |
|---|---|---|
| PSR(0), 24 months | 0.913 | 0.91336 |
| PSR(0), 24 months, normal | 0.982 | 0.98167 |
| PSR(0), 36 months | 0.953 | 0.95351 |
| standard error of SR, normal / non-normal | 0.22 / 0.34 | 0.219 / 0.336 |
| MinTRL years, SR 2 vs 1, daily / weekly / monthly | 2.73 / 2.83 / 3.24 | 2.7312 / 2.8288 / 3.2398 |
| same, monthly, skewness -0.72, kurtosis 5.78 | 4.99 | 4.9913 |
| 56 entries of the four MinTRL tables | | largest difference 0.005 (printing precision) |

The deck does not say how many days a year its daily table uses; 250 is used (252 gives the same printed values
for SR 2 vs 1).

## Lo (2002), standard errors

Lo, "The Statistics of Sharpe Ratios",
<https://traders.studentorg.berkeley.edu/papers/The-Statistics-of-Sharpe-Ratios.pdf>, eq. 9 and Table 1:
SE = sqrt((1 + SR^2/2)/T). All 88 entries (SR 0.50 to 3.00, T 12 to 500) reproduced; largest difference 0.0005.

## Benjamini and Hochberg (1995)

J. R. Statist. Soc. B 57, <https://www.dcscience.net/Benjamini-Hochberg-1995-FDR.pdf>, page 295. The 15 ordered
p-values 0.0001 ... 1.000 at q = 0.05: printed four rejections (p <= 0.0095), Bonferroni three. Computed: four,
threshold 0.0095; three below 0.05/15.

## Block length

- Politis and White (2004), eq. 6 and 9, flat-top window, rule for m (footnote c: c = 2, K_N = max(5, sqrt(log10 N))),
  M = 2m: <https://bashtage.github.io/kevinsheppard.com/files/teaching/mfe/advanced-econometrics/Politiswhite.pdf>.
- Patton, Politis and White (2009), D_SB = 2 g(0)^2, corrected Tables 1 and 2:
  <https://bashtage.github.io/kevinsheppard.com/files/teaching/mfe/advanced-econometrics/Pattonpolitiswhite.pdf>.

AR(1) closed form (derivation, not printed in either paper): R(k) = R0 phi^|k|, g(0) = R0 (1+phi)/(1-phi),
G = sum |k| R(k) = 2 R0 phi/(1-phi)^2, D_SB = 2 g(0)^2, hence b = (2 G^2/D_SB)^(1/3) n^(1/3)
= |2 phi/(1-phi^2)|^(2/3) n^(1/3).

| phi, N | Table 1 printed | closed form |
|---|---|---|
| 0.7, 200 / 800 | 11.47 / 18.20 | 11.465 / 18.200 |
| 0.1, 200 / 800 | 2.01 / 3.20 | 2.013 / 3.196 |
| -0.4, 200 / 800 | 5.66 / 8.99 | 5.661 / 8.986 |

The imported estimator converges to the closed form (within 5% at n = 100,000).

**Finding on `quantdesk.validation.politis_white_block`.** Table 2 gives the mean of estimate / optimum over 1,000
series. The function takes m = the last lag before the first run of K_N insignificant autocorrelations (the
paper's wording; the R package blocklength does the same, <https://rdrr.io/cran/blocklength/src/R/pwsd.R>). The R
package np takes the first lag of that run, one more
(<https://raw.githubusercontent.com/JeffreyRacine/R-Package-np/master/R/b.star.R>, read through a summarising
fetch tool). The printed table matches the second convention. 8,000 series a cell:

| phi, N | printed mean (sd) | imported function | m + 1 |
|---|---|---|---|
| 0.7, 200 | 0.859 (0.342) | 0.787 (0.319) | 0.826 (0.319) |
| 0.7, 800 | 0.927 (0.244) | 0.889 (0.210) | 0.909 (0.219) |
| 0.1, 200 | 0.959 (0.943) | 0.879 (0.446) | 0.887 (0.478) |
| 0.1, 800 | 0.881 (0.323) | 0.859 (0.223) | 0.891 (0.324) |
| -0.4, 200 | 1.062 (0.644) | **2.271 (1.515)** | 1.073 (0.625) |
| -0.4, 800 | 1.081 (0.368) | 1.098 (0.549) | 1.066 (0.367) |

At the sample sizes of this programme (1,260, 2,520 and 6,000 days; AR(1) with |phi| <= 0.2, GARCH(1,1) with
t(5); 300 series a cell, larger of x and squared x) the **average** block length of the two conventions differs by
at most 1.4 days for AR(1) and by under 5% for GARCH (29 to 124 days). Single series can differ more (mean
absolute difference up to 42% for phi = -0.1). `bench.stats` keeps the imported function, as DESIGN.md says;
changing it is a one-line change (mhat = m + 1) in `quantdesk/validation.py`.

## Probability of backtest overfitting

Bailey, Borwein, Lopez de Prado and Zhu, <https://escholarship.org/content/qt4w1110bb/qt4w1110bb.pdf>,
definition 2.2, algorithm 2.3, sections 3 and 6. Rank ascending, omega = rank/(N+1), logit, PBO = mass of the
logits up to 0. The paper's examples (PBO 55% and 13% in section 6, 74% and 0.04% in section 3) use series that
are not published: **no reproducible numeric example**. Checked instead against a plain-loop implementation of
algorithm 2.3 (equal to 1e-9). The paper says 12,780 combinations for S = 16; C(16,8) = 12,870.

## Spanning

Kan and Zhou, <https://guofuzhou.github.io/Span_KZ.pdf>: eq. 8 (alpha = 0 concerns the tangency portfolio,
delta = 0 the global minimum-variance portfolio), eq. 28 (exact F for one test asset), section 4, eq. 46 and 47
(step-down). No numerical data to reproduce; the F statistics are checked against statsmodels F tests.

## Newey-West

Lag rule floor(4 (T/100)^(2/9)): docstring of `statsmodels.stats.sandwich_covariance.cov_hac_simple`
(installed package, 0.15.0). Small-sample factor T/(T-k) and Student t are used (statsmodels
`use_correction=True, use_t=True`); agreement to 1e-8 in the tests.

## Monte-Carlo checks of the intervals and tests (measured, not published values)

`python scripts/nl/bench/tests/test_stats.py` (2 processes, about 11 minutes). Simulation error at 2,000
replications is about 0.5 points at 95% coverage. Nothing was tuned after seeing these numbers.

95% percentile interval of the Sharpe ratio, T = 2,520, 2,000 draws, automatic block length. "Lower bound above
truth" is the one-sided error that matters for "interval above zero" (nominal 2.5%).

| Returns | true SR | coverage | lower bound above truth | upper bound below truth | mean block |
|---|---|---|---|---|---|
| iid normal | 0 / 0.5 | 94.7% / 94.8% | 3.0% / 2.8% | 2.4% / 2.5% | 1.7 |
| iid t(4) | 0 / 0.5 | 93.8% / 95.1% | 2.9% / 2.4% | 3.4% / 2.6% | 1.8 |
| GARCH(1,1) 0.08/0.90, t(6) | 0 / 0.5 | 93.3% / 92.7% | 2.9% / 4.0% | 3.9% / 3.4% | 68 |
| AR(1) +0.2 | 0 / 0.5 | 93.3% / 94.2% | 3.2% / 2.9% | 3.5% / 3.0% | 6.0 |
| AR(1) -0.1 | 0 / 0.5 | 95.8% / 94.8% | 2.0% / 2.4% | 2.3% / 2.9% | 5.4 |

Paired difference test (equal true Sharpe 0.5, unequal volatility, 2,000 replications, nominal 5%):

| Pair | rejects (two-sided) | difference interval above 0 |
|---|---|---|
| iid normal, correlation 0.3 | 5.7% | 2.9% |
| iid normal, correlation 0.9 | 5.0% | 2.6% |
| common GARCH factor, correlation 0.7 | 6.4% | 3.2% |

Alpha and spanning tests under the null (10,000 replications, nominal 5%; "positive" nominal 2.5%):

| Errors, T | alpha | alpha, positive | HK joint | step-down delta |
|---|---|---|---|---|
| iid, 504 / 2520 | 5.2% / 4.8% | 2.4% / 2.4% | 5.3% / 5.2% | 5.3% / 5.3% |
| GARCH-t, 504 / 2520 | 5.1% / 5.1% | 2.3% / 2.7% | 5.6% / 5.3% | 5.5% / 5.3% |
| residual volatility = factor volatility, 504 / 2520 | 5.5% / 5.0% | 2.8% / 2.5% | 7.0% / 5.8% | 6.6% / 6.1% |
