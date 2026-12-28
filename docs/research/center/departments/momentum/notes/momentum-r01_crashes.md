# momentum-r01: crashes beyond volatility scaling, for a long-only winner book (scout2)

Date: 2026-12-28. No returns computed here. "Read" states how much of each source was actually read.

## S1. Huang, Simon: The momentum gap and return predictability (job market version, 15 Nov 2013; published Review of Financial Studies 2022)
URL: https://wiki.wsb.wisc.edu/download/attachments/40438550/momentum-gap-return-predictability.pdf
Read: the 2013 working version, excerpts (abstract, introduction, data, sections 4.1-4.2, Tables 1-6, 11-13 in part). NOT the published version.

- Rule: MomentumGap(t) = 75th minus 25th percentile of the cross-section of cumulative stock returns, months t-12 to t-2 (all NYSE/AMEX/NASDAQ common stocks, price >= 1 USD). Known at the start of month t.
- Winners = top decile (NYSE breakpoints), value weighted. "Long" leg = winners MINUS MARKET. Returns are logs, FF3-adjusted (alpha plus residual of a full-sample regression, so NOT the raw winners-minus-market and not real-time), before costs.
- US 1926-2012. SD of gap 10.76; mean 34.85 (Table 1).
- Table 2, long leg by gap quintile, %/month (t): small 0.96 (5.62), 0.64 (3.85), 0.71 (3.34), 0.61 (2.83), large -0.02 (-0.05). Small minus large 0.98 (boot p 0.01). Long-short: 2.23 ... -0.13.
- Table 3, long leg: slope -0.04 per gap point (p 0.001), adj R2 1.69%; with market return, volatility, illiquidity -0.03 (p 0.004). About -0.4%/month per SD (my multiplication). Market return and volatility do NOT predict the long leg (p 0.30, 0.58).
- Table 12, long leg: 1927-69 -0.03 (p 0.015); 1970-2012 -0.06 (p 0.020); without 1932 and 2009 -0.03 (p 0.010); decile 9 -0.02; with VIX control (1990-2012) -0.05, p 0.351 (not significant).
- Table 6, long leg with macro controls: -0.02 (p 0.026).
- Out of sample (Table 4): only for long-short, raw: R2 0.58% linear, 5.45% quadratic (30-month burn-in). NO out-of-sample or raw result for the long leg.
- International (Table 5): 21 countries ex US, July 1989-Aug 2013, long-short quintiles only, FF3-adjusted: negative in 20 (I count Germany -0.01, p 0.44; Japan -0.05, p 0.13), significant in 13. NO winner-leg result abroad.
- Not shown: costs, turnover, a comparison with the same book held smaller.

## S2. Daniel, Kent and Moskowitz, Tobias (2014 working version of "Momentum crashes", JFE 2016)
URL: https://business.columbia.edu/sites/default/files-efs/pubfiles/4607/mom11.pdf (NBER copy refused, 403)
Read: working version of 8 Aug 2014, excerpts (introduction, section 3, Tables 1, 2, 4, part of 5). US CRSP 1927:01-2013:03, value-weighted deciles, 12-2 formation, before costs.

- Who crashes: the losers. Jul-Aug 1932: market +82%, winner decile +32%, loser decile +232%. Mar-May 2009: market +26%, losers +163%, winners +8%. So in these two episodes winners still lagged the rebounding market by a wide margin (my subtraction: about 50 and 18 points), but did not lose money.
- Table 1, winner decile: excess return 15.3%/yr against market 7.7; SD 23.7 against 18.8; beta 1.03; CAPM alpha 7.5 (t 5.1); monthly skew -0.82 against market -0.57.
- Table 4, winner decile, market state = sign of past 24-month market return (known ex ante):
  - after a falling market: beta 0.87 when the market falls next month, 0.65 when it rises (1.306 - 0.439 - 0.215); intercept 0.57+0.32 = 0.89%/month.
  - after a rising market: beta 1.42 when the market falls, 1.17 when it rises; intercept about 0.98%/month (sums are mine).
  - So the winners' own exposure to a market fall is largest after a RISING market (1.42), not in the panic state.
- Forecasting with market state and variance is shown for long-short WML only (Table 5); ex-ante beta hedging of WML did not avoid the 2009 crash and did worse overall (section 3.4). Grundy and Martin (2001) hedges use future betas, which DM say biases performance strongly upward.
- International (their Table 8): long-short only.
- Verdict on the lead's test question: the winners are NOT shown to crash on their own in the momentum-crash episodes. But DM do not report winners-minus-market drawdowns, so "winners' losses are just beta" is not proven by this paper either.

## S3. Lou, Dong and Polk, Christopher: Comomentum (2012 conference draft; published RFS 2022, from memory)
URL: https://users.nber.org/~confer/2012/APf12/Lou_Polk.pdf
Read: excerpts only (definition, international section, captions). Table values not read.
- Comomentum = average pairwise FF3-residual correlation (weekly returns) of stocks within the loser decile (also a winner-decile version) over the ranking year. Known at formation; needs stock-level weekly data.
- Predicts the LONG-SHORT strategy, mainly in years 1 and 2 after formation (a slow signal). No winner-minus-market result seen.
- International "out of sample" test: negative in all 19 largest non-US markets (their text); long-short only.
- Winner-only use: none found. Data need (weekly residual correlations of all stocks) is heavy.

## S4. Huang (2022), published abstract
URL: https://econpapers.repec.org/article/ouprfinst/v_3a35_3ay_3a2022_3ai_3a7_3ap_3a3303-3336..htm
Read: abstract only. RFS 35(7), 3303-3336: US and 21 markets; one SD of gap = -1.25 (%/month) after controls; predictability up to 5 years; real-time rule "hold momentum only when the gap is below its 80th percentile" Sharpe 0.78. All long-short. Whether the published version kept the winner-minus-market table: not checked.

## S5. Informed Momentum Co. (Prentice, Wroblewski), "Momentum Crashes: The Long and the Short of It, 2023 update"
URL: https://www.informedmomentum.com/wp-content/uploads/2025/01/IMC-Momentum-Crashes-Update.pdf
Read: in full (5 pages). A firm that sells momentum strategies; not peer reviewed; French library data (top/bottom 30% by prior return, large and small averaged), before costs.
- Worst WML months US since 1927, winners minus market in that month: 1932-07 -11%, 1932-08 -5%, 1938-06 -6%, 2001-01 -4%, 2009-04 -4%, 2009-03 -2%, 2020-11 +2%, 2023-01 -4%. Losers minus market in the same months: +19% to +47%.
- Non-US (developed 75%, emerging 25%, since 1990): 2009-04 -8%, 2000-04 -6%, 2020-11 -4%.
- Weakness: months are picked by the WORST LONG-SHORT months, which selects loser rebounds by construction. The winners' own worst months against the market (for example after a bull market) are not in the table.

## S6. Barroso, Edelen, Karehnke: Crowding and the moments of momentum (2017 working version of "Crowding and tail risk in momentum returns", JFQA 2022)
URL: https://www.runi.ac.il/media/zdel5xt3/moments-momentum.pdf ; published abstract https://ideas.repec.org/a/cup/jfinqa/v57y2022i4p1313-1342_3.html
Read: published abstract; working version excerpts (abstract, introduction, section 4.7 opening).
- Crowding from 13F holdings generally goes with LOWER, not higher, expected crash risk; unanticipated crowding does not explain the fat left tail.
- In their section 4.7 they confirm that a high momentum gap forecasts higher volatility, lower skew and higher kurtosis of long-short momentum (an independent group, same US data). Gap correlates with momentum's own volatility (they control for it: correlation 0.73), so part of the gap is volatility in another form.
- No winner-leg result seen.

## S7. Cederburg, O'Doherty, Wang, Yan (2020), On the performance of volatility-managed portfolios, JFE 138
URL: https://www.lehigh.edu/~xuy219/research/COWY.pdf
Read: excerpts (abstract, introduction, result passages). 103 US strategies.
- Critics of timing: spanning-regression alphas of volatility management mostly cannot be earned in real time (unstable coefficients). Momentum is one of the exceptions in direct comparison (long-short). The lesson for any dial here: compare real-time versions only, not fitted alphas.

## S8. Asness, Chandra, Ilmanen, Israel (2017), Contrarian factor timing is deceptively difficult, JPM
URL: https://www.aqr.com/library/journal-articles/contrarian-factor-timing-is-deceptively-difficult
Read: abstract/summary page only. AQR sells factor funds. Timing styles (momentum included) on their value spread adds little to a book that already holds value. About expected return, not crashes; nothing on winners alone.

## S9. Warnings checked and not useful for a winner book
- Factor return dispersion (Stivers and Sun 2010, JFQA; read: search summary only): predicts lower momentum premium (long-short). In Huang's Table 13 (S1) it does not separate the winner leg: low minus high dispersion 0.16%/month, p 0.67; subsumed by the gap.
- Cooper, Gutierrez, Hameed (2004), JF: momentum 0.93%/month after a rising 3-year market, -0.37% after a falling one, long-short (read: search summary only; the paper refused, 403). In Huang Table 3 the past market return does not predict the winner leg (p 0.30).
- Buesing, Mohrschladt, Siedhoff (2022 working paper, splitting the formation return at the 52-week high; URL https://www.fmaconferences.org/Lyon/Papers/Decomposing_Momentum_Eliminating_its_Crash_Component_FMA_Conference.pdf; read: excerpts): the crash-prone part is the short leg of the "after the high" component. A repair of the short side; not replicated by others as far as seen.
- Taiwan replication of the gap (ScienceDirect S0927538X22000270): page refused; search summary says mixed. A Finnish thesis (aaltodoc) reportedly finds no consistent effect; search summary only, not opened.

## Table

| source | rule | winner side | effect | t / p | period, market | replication | read |
|---|---|---|---|---|---|---|---|
| Huang 2013/2022 | gap = P75-P25 of 12-2 returns | yes: winners minus market, FF3-adjusted | gap quintiles 1-4: 0.61 to 0.96 %/mo; top quintile -0.02 | t 2.8 to 5.6; top -0.05; difference p 0.01 | 1926-2012 US, before costs | long-short: 20 of 21 markets (same author); winner leg: none | excerpts |
| Huang, slope | same | yes | -0.04 per gap point (about -0.4 %/mo per SD), adj R2 1.69% | p 0.001; 0.004 with controls; 0.35 with VIX 1990-2012 | as above | none | excerpts |
| Daniel-Moskowitz | past 24m market sign | yes: decile betas | winner beta in a falling month 1.42 after up-market, 0.87 after down-market | strong | 1927-2013 US | long-short abroad | excerpts |
| IMC 2023 | none (description) | yes: winners minus market in WML crash months | -11% to +2% US; -8% to 0 abroad | none | 1927-2023 US, 1990- abroad | practitioner | full |
| Lou-Polk | comomentum | no | long-short years 1-2 | not read | 1965-2010 US, 19 markets | BEK doubt crowding | excerpts |
| Barroso et al. | 13F crowding | no | does not predict tail | - | US | - | abstract + excerpts |
| Cederburg et al. | volatility management | no | alphas mostly not real-time; momentum an exception | - | US | - | excerpts |

## The one idea worth a plan: wide-gap dial (winners versus market)
- Rule: at month end compute the gap (P75-P25 of 12-2 returns over the universe). If it is above the 80th percentile of its own history up to that date, hold the market instead of the winners; else hold the winners.
- Who pays / why keeps paying: Huang reads a wide gap as momentum being crowded (weak: S6 finds institutional crowding does not predict crashes). No firm story.
- Data: monthly cross-section of 12-2 returns, known at formation. French library: the momentum breakpoint file has NYSE percentiles of prior return every month (from memory, not opened); decile files carry average prior returns (lead's statement, not checked). NYSE breakpoints and Huang's all-stock distribution are not the same series.
- Frequency: monthly check; switches rare and clustered.
- Effect after publication: NOT FOUND. No post-2012 test of the winner leg seen.
- My arithmetic on Table 2 (not a computed return): switching to the market in the top quintile instead of always holding winners adds nothing there beyond removing a zero (-0.02). Against the SAME AVERAGE EXPOSURE (80% winners always) it would be about 0.584 - 0.8 x 0.58 = 0.12 %/month of adjusted winner alpha, IN SAMPLE, full-sample quintile breaks, FF3-adjusted, before costs. Against plain winners held always: about zero. An upper bound, not an estimate.

## Against
1. The winner-leg figures are FF3-adjusted with full-sample loadings: size, value and market exposure are taken out. Raw winners minus market after a wide gap is not reported. An investor bears those loadings.
2. After a wide gap the winners' adjusted alpha is zero, not negative. That is a reason to expect less, not to expect a loss; by itself it is not a drawdown warning. No winner-leg figure on drawdown, skew or worst month by gap.
3. No drawdown or "held smaller" comparison anywhere.
4. Gap correlates 0.56 with 3-year market volatility (Table 1) and 0.73 with momentum volatility (BEK): partly the volatility dial already known here. With a VIX control 1990-2012 the winner slope is not significant (p 0.35).
5. Winner slope is about half the loser slope and smaller for decile 9; international and out-of-sample evidence exists only for long-short.
6. Huang's sample ends 2012/13; nothing read tests it since. Real-time threshold result is long-short only.
7. All before costs.

## Not found or not opened
- Raw winners-minus-market drawdowns by any warning signal; winner-leg international test of the gap; any post-2013 test of the gap.
- Refused (403/404): NBER copy of DM, core.ac.uk copy of BEK, Byun-Jeon "52-week high" crashes, Cooper et al. (typeset.io), Alpha Architect summary, Taiwan study. Hanauer-Windmueller (JBF 2023): abstract page only; strategies are volatility-scaled and residual long-short, nothing on winners alone.
- Not researched: stop-loss (Han, Zhou, Zhu: stops already known here), formation ages, valuation of winners alone (Arnott et al.).
- Grundy and Martin (2001) and Barroso and Santa-Clara (2015) not read directly; used only as described in DM and Huang.
