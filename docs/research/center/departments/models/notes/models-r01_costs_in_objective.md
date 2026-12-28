# models-r01, scout B: costs inside the objective (2026-12-28)

Question: learn the decision (holdings, trading speed, band) with costs inside the objective, against the same signals with a fixed rule. No returns computed here.
Desk already knows: untested N17 (cost-aware learner), LT15, N29 (bands on coin rankers).

## S1. Jensen, Kelly, Malamud, Pedersen, "Machine Learning and the Implementable Efficient Frontier"
- 2022 working paper (version 12 Aug 2022); published RFS 2026 (seen in search listing, published version NOT read; CBS repository refused it, HTTP 403).
- URL read: http://www.aeaweb.org/conference/2024/program/paper/SYTF3aaz . Read in parts (intro, hyper-parameters, cost model, results pp. 27-38 of the paper's numbering).
- Sample: US large caps (above NYSE median cap, about 1,200 stocks), 115 characteristics, monthly, out of sample 1981-2020, investor wealth 10bn USD by 2020.
- Costs: ONLY price impact (0.1% when trading 1% of daily volume, after Frazzini et al. 2018), so cost is quadratic in trade size. No spread or commission term: for a tiny investor cost goes to zero.
- Table 2 (paper p. 30), net Sharpe / gross Sharpe / monthly turnover: Portfolio-ML 1.38/1.43/0.32; Multiperiod-ML* 1.16/1.33/0.40; Static-ML* (forecast, then cost-aware optimiser, extra tuning) 1.11/1.36/0.61; single-tuning Static-ML 0.94/1.06/0.76; portfolio sort -11.87/1.10/2.60.
- What it does NOT show: no comparison with a plain fixed band or a plain constant trading speed on the same forecasts. The weak benchmarks (sort, Markowitz) trade with no cost control at all. The fair rival is Static-ML*: gap 0.27 in net Sharpe (about 20%, authors' words), which mixes learning across horizons with trading less (turnover halves).
- Authors' own warning (p. 6 footnote): too demanding for small investors (real-time data on many characteristics, >1,000 stocks). Lower wealth helps every method: at same 14% vol, net excess return 22% at 1bn vs 19% at 10bn (p. 37).

## S2. Lim, Zohren, Roberts 2019, "Enhancing Time Series Momentum Strategies Using Deep Neural Networks"
- https://arxiv.org/pdf/1904.04912 . Read in parts (cost section VI, Exhibit 8, conclusion).
- 88 continuous futures, out of sample 1995-2015. Cost = c bp x daily turnover of vol-scaled positions. No band or slowing applied to the benchmarks.
- Authors: Sharpe-loss LSTM stays ahead only up to 2-3 bp cost (p. 12); ML trades about 10x long-only.
- Exhibit 8, c = 10 bp (p. 13), Sharpe: LSTM -5.31; LSTM trained with cost term 0.91; sign of past returns 0.86; MACD 0.72; long only 0.63. So learning with cost in the loss beats the simplest rule by 0.05, unbanded.
- Later: only follow-ups by the same group or unreviewed extensions found (search, not opened); no independent replication found.

## S3. Novy-Marx, Velikov, "A Taxonomy of Anomalies and their Trading Costs" (working paper, Aug 2015; RFS 2016)
- https://mysimon.rochester.edu/novy-marx/research/ToAatTC.pdf . Read in parts (section 5, Table 5). NBER copy w20721 refused (403).
- US stocks; effective-spread costs (no price impact) from daily data, so closest to a small investor's cost.
- Buy/hold spread = buy on entering top 10%, sell only on leaving e.g. top 20%/30%. A fixed rule, nothing learned.
- Table 5, momentum factor July 1973-Dec 2012, % a month gross / cost / net: buy/hold spread 0.77/0.26/0.51; staggered quarterly 0.62/0.26/0.37; cheap-stock universe 0.66/0.35/0.31. Authors: banding is the most effective simple mitigation.
- 2019 follow-up (FAJ 75(1), "Comparing cost-mitigation techniques"): NOT read, search summary only says same ranking.

## S4. Brandt, Santa-Clara, Valkanov, "Parametric Portfolio Policies" (author copy, 2007; RFS 2009)
- https://rady.ucsd.edu/_files/faculty-research/valkanov/parametric-portfolio.pdf . Read in parts (policy definition p. 16-17, costs p. 28-30, Tables 6 and 7 on PDF pages 43-44).
- THREE signals (size, book-to-market, 12-month momentum) tilting the market portfolio; all US stocks 1964-2002, out of sample 1974-2002, yearly re-estimation on an expanding window.
- Costs: proportional one way 0.5% flat, or size-dependent 0.35-0.6% at sample end and four times that in 1974. No price impact. Figures are after costs.
- Band: no trade while the distance to target is below a radius k (estimated); outside, trade to the edge.
- Out-of-sample certainty equivalent (annual, gamma 5), size-dependent costs:
  no band, costs ignored in fitting 0.119 | no band, costs in fitting 0.125 | band, costs ignored in coefficient fit 0.160 | band, costs in fitting 0.167.
  So band +4.1 points, putting cost into the learned coefficients +0.6 to +0.7. The band also raises the GROSS figure (0.118 to 0.169 at zero cost): the gain is mostly smoothing of weights, not saved fees. Turnover -30% (p. 28).
- Sharpe out of sample: no band 0.88 (cost-aware) / band 1.03.
- Caveat: long-short, leveraged (short about 130-160% of wealth), small-stock tilts; 1974-2002 is before publication and before size/value/momentum weakened (from memory).

## S5. van Os, Lonn, van Dijk 2026, "Dynamic Regularized Parametric Portfolio Policies" (Tinbergen DP 26-004)
- https://papers.tinbergen.nl/26004.pdf . Read in parts (data, costs, evaluation, Table 2, p. 14-18 of the paper). Working paper, not refereed.
- All NYSE/Amex/Nasdaq stocks, 2 to 6 characteristics (bm, size, momentum, reversal, profitability, investment), monthly, out of sample Jan 1985 - Dec 2024, long-short on the market.
- Costs: BSCV rule, one way (0.6% - 0.25% x size rank), 4x higher in 1974 falling to 1x in 2002. No 5 bp case seen in the parts read.
- Table 2, net Sharpe (DRP = time-varying coefficients + cost penalty / StaticReg = cost penalty, 10y rolling / Static = no costs, 10y rolling / value-weighted market):
  bm,size 0.72/0.66/0.59/0.59 | +mom 0.82/0.78/0.75/0.59 | +mom,rev 0.77/0.76/0.07/0.59 | bm,size,op,inv 0.95/0.85/0.86/0.59 | all six 0.91/0.89/0.26/0.59.
  Monthly cost, six signals: 0.76% (DRP) vs 4.04% (Static). Gross Sharpe of cost-blind policies is as high or higher.
- Reading: cost-in-objective matters only where a fast signal (reversal) is in the set; with slow signals Static (no costs) is close to StaticReg (0.59/0.75/0.86 vs 0.66/0.78/0.85). No band or partial-adjustment benchmark. Leverage: volatility of policies 17-42% a year.

## S6. Pollok, Robik 2026, "End-to-End Parametric Portfolio Policies for Cross-Asset Futures Timing" (arXiv 2607.00475)
- https://arxiv.org/pdf/2607.00475 . Read in parts (setup, Tables II-III, cost section). Unreviewed preprint.
- Futures 2000-2024, walk-forward, daily. Networks trained on a Sharpe loss; headline nets charge cost on policies trained gross.
- Cross-asset net Sharpe at 2 bp: transformer 0.54, 1/N 0.52, TSMOM 0.35, LSTM 0.33, risk parity 0.14; at 10 bp LSTM -0.38. Turnover cost in the loss: LSTM traded less but ranking unchanged; for the transformer too restrictive (authors). Only equity alphas differ from zero.
- Reading: no evidence that a learned decision beats 1/N by a measurable margin here.

## S7. Chen, Velikov, "Zeroing In on the Expected Returns of Anomalies" (FEDS 2020-039; JFQA 2023 not read)
- https://www.federalreserve.gov/econres/feds/files/2020039pap.pdf . Read in parts (abstract, introduction).
- 120 predictors, US stocks, effective half-spreads, WITH state-of-the-art cost mitigation (bands). Average long-short, bp a month: 66 gross in sample; 38 net in sample; 13 post-publication; 8 post-publication and post-2005. Best quartile on in-sample net Sharpe: 21 (equal weight), about 11 value weighted. No price impact, no short fees.
- This is the strongest objection to every net figure from long samples: mitigation does not rescue decayed signals.

## S8. Garleanu, Pedersen, "Dynamic Trading with Predictable Returns and Transaction Costs" (early working version; JF 2013 not read)
- https://web-docs.stern.nyu.edu/volatility/docs/Lasse.pdf . Read in parts (intro, section 5.3, Table 1 p. 38). NBER copy refused (403), NYU copy 503.
- Commodity futures, three price signals (5-day, 1-year, 5-year), QUADRATIC costs (price impact), signal coefficients estimated IN SAMPLE on the full sample (authors say so, p. 23).
- Table 1, gross / net Sharpe. Low cost: cost-blind 0.79/negative; optimal (aim + partial speed) 0.63/0.54; static one-period with its trading speed tuned 0.64/0.44. High cost: optimal 0.57/0.45; static 0.58/0.33.
- This is the cleanest decomposition in the classical theory: same signals, a rival that already trades less. Extra gain from weighting signals by persistence: +0.10 to +0.12 net Sharpe. It is a formula, not learning. With one signal or signals of equal decay, the aim equals the static target up to scale (theory, from memory).
- With proportional costs (small investor) the theory gives a no-trade band instead (Mei, DeMiguel, Nogales 2016; only skimmed: in-sample utility losses on 15 futures).

## S9. DeMiguel, Martin-Utrera, Nogales, Uppal 2020, "A Transaction-Cost Perspective on the Multitude of Firm Characteristics" (RFS 33(5))
- https://lbsresearch.london.edu/id/eprint/1124/1/DeMiguel_TransactionCostPerspective.pdf (accepted version). Read in parts (section 7, Table 5, IA.32, IA.33).
- US stocks, parametric tilt on the value-weighted market, rolling 100-month window; costs the BSCV size rule (35-60 bp after 2002, 100-180 bp in the 1980s).
- Table 5, out of sample net Sharpe / monthly turnover: market 0.57/0.05; size, value, momentum 0.68/0.75; size, value, investment, profitability 1.07/0.96; 51 characteristics with lasso 1.36/0.98 (turnover capped near 100% by scaling).
- Without the cap (Table IA.32): 3 signals 0.54, 4 signals 0.94, 51 signals 1.21 at turnover 3.86: cutting trading helps every variant.
- No band or partial-adjustment rival. Gains rest on many characteristics netting each other's trades, not on three.

## Objections, and what could not be opened
- Decay: S7. Mitigated long-short anomalies are near zero after publication.
- Small caps and leverage carry much of the academic gain. Avramov, Cheng, Metzker 2023 (Management Science 69(5)): NOT read (CUHK archive showed a bot check, not passed). Search summary only: value weighting and dropping microcaps cuts ML profits strongly; long legs stay profitable in recent years.
- Refused or unreachable, not read: published JKMP (research.cbs.dk, 403); NBER w20721, w10996 (403); NYU copy of Garleanu-Pedersen (503); core.ac.uk Olivares-Nadal and DeMiguel (403); Lancaster copy of DeMiguel et al. trading-rate shrinkage (timeout); Novy-Marx and Velikov FAJ 2019; Chen-Velikov JFQA version.
- No page seen contained instructions to the reader.
- Practitioner experience: nothing usable found (one search); no forum claims in this note.
- Not found: any study that puts a learned cost-aware policy against a TUNED fixed band on the same signals with proportional costs of about 5 bp; any independent replication of JKMP or Lim et al.

## Table
| Source | Compared | Market, years | Net of costs | Read | Figure at |
|---|---|---|---|---|---|
| JKMP 2022 | learned weights vs forecast + cost-aware optimiser | US large, 1981-2020 OOS | yes, price impact only | parts | Table 2, p.30: SR 1.38 vs 1.11 |
| Lim et al. 2019 | Sharpe-loss LSTM vs sign rule | 88 futures, 1995-2015 | yes, 10 bp | parts | Exhibit 8, p.13: 0.91 vs 0.86 |
| Novy-Marx, Velikov 2015 | banding vs slower rebalancing | US momentum 1973-2012 | yes, spreads | parts | Table 5: 0.51 vs 0.37 %/month |
| Brandt et al. 2007 | band vs cost in coefficients | US stocks 1974-2002 OOS | yes, 35-60 bp+ | parts | Tables 6-7 (PDF p.43-44): CE .119/.125/.160/.167 |
| van Os et al. 2026 | cost penalty, dynamic coefficients vs none | US stocks 1985-2024 OOS | yes, 35-60 bp+ | parts | Table 2, p.18 |
| Pollok, Robik 2026 | networks vs 1/N, trend | futures 2000-2024 | yes, 2-10 bp | parts | Tables II-III |
| Chen, Velikov 2020 | mitigated anomalies after publication | US stocks | yes, spreads | parts | intro p.2 |
| Garleanu, Pedersen (WP) | aim portfolio vs speed-tuned static | 15 commodity futures 1996-2009, IN SAMPLE | yes, quadratic | parts | Table 1, p.38: .54 vs .44 |
| DeMiguel et al. 2020 | 3, 4, 51 characteristics | US stocks, rolling OOS | yes, 35-60 bp+ | parts | Table 5: .68/1.07/1.36 vs .57 |

## Answer to question 2 (how much is just trading less)
- Most of it, where the two are separated. BSCV: band +4.1 points of certainty equivalent out of sample, costs inside the fitting +0.6 to +0.7 (S4). Lim: +0.05 Sharpe over an unbanded sign rule (S2). van Os: cost penalty adds little for slow signals (net SR 0.59/0.75/0.86 without it, 0.66/0.78/0.85 with it); it rescues the set with reversal (0.07 to 0.76), which still ends below the same set without reversal (0.77 vs 0.82): leaving the fast signal out did as well.
- Where something beyond trading less remains: weighting signals by how long they last (GP: +0.10 over a speed-tuned rival, in sample, formula) and JKMP (+0.27 over the tuned two-step rival, bundled with slower trading, at 10bn of price impact).
- Small investor, 5 bp a side: none of the sources tests it. Arithmetic: trading 100% of the book (buys plus sells) a month at 5 bp costs 0.6% a year, so with monthly slow signals any cost method can save less than that; it matters only for daily or coin signals.

## Testable ideas
A. Band against learning, three signals (BSCV layout). Rule: w = market weight + (theta'x)/N, x = standardised size, value, 12-1 momentum known at t-1; theta re-estimated each January on an expanding window. Arms: {theta fitted without costs, with costs} x {no band, fixed band, band width chosen on past data}; band: hold if mean squared distance to target <= k^2, else trade to the edge. Long-only and large-cap variant beside the original. Data: desk US panel or published portfolios as assets (industries, countries, futures); each characteristic by its release date. Monthly. Effect in source: CE +4 points (1974-2002, 35-60 bp); expect under 1% a year from cost saving at 5 bp. Who pays: the signal premia themselves (size, value, momentum); the band adds none. Objection: pre-publication sample, small-stock and leveraged; long-only large caps may leave nothing.
B. Persistence-weighted aim on several speeds (GP). Rule: x_t = x_{t-1} + s (aim - x_{t-1}), aim_k = b_k f_k / (1 + c phi_k), phi_k = measured decay of signal k; s and c chosen on past data; rival: same signals, equal horizon weights, speed or band tuned the same way. Data: futures set of x_futures_eight_signals or fund prices. Daily. Effect in source: net SR +0.10 to +0.12, in sample, quadratic cost. Who pays: as for the underlying trend and value signals. Objection: desk found these futures premia faded; at 5 bp the gain from slowing is small; a Sharpe gap of 0.1 is below what the sample can show (from memory, check with the desk's power calculation).
