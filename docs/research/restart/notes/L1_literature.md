# L1: what the literature says about "breakout after a pullback"

22 December 2026. No backtest and no market data were used. Only literature.

Read levels: [F] full text opened, relevant sections and tables read (not always cover to cover). [A] abstract only. [S] secondary summary. [D] blog.
Grades: A = replicated or corrected for multiple testing. B = one good study. C = weak design or interested author. D = books, blogs.
"Ours" marks our own judgement or arithmetic. Page numbers are those printed in the copy, or the PDF page where marked "PDF".

Checked by the lead in the text of the source: Park and Irwin (4.13, -5.82, the three channel systems, Table 6); Sullivan et al. (p 0.04 and 0.90); Goulding et al. working paper (6.5 and 9.5%, 17.8 and 11.3%, 61.2 and 8.8%) and Breaking Bad Trends, Table E.1 (0.36, 0.64, 0.01); Moskowitz et al. Table 2; the pooled comparison of 2026 (differences mostly not significant). Everything else as the worker read it.

## Answer first

1. No study found tests the whole pattern (long rise, correction, trigger, break of the swing high). It is untested. It is not proven and not refuted. Prior: low (ours).
2. Plain breakout rules stopped working out of sample after the mid 1980s on the Dow, S&P futures and US futures. Exceptions: slow monthly channels in commodity futures, and rules in currencies.
3. After a "Correction" month inside a 12-month rise, US stocks still had a positive mean, but lower than after a "Bull" month, with much more risk. The rise usually resumed. So "stay long through the correction" is the rival to beat (ours).
4. Trigger: a short average crossing up has better support than one strong day. Both are weak. No study shows that a day of 1.4 to 2 standard deviations says anything about the next weeks.
5. Use one parameter set for all markets. Per-market tuning failed out of sample or added almost nothing.
6. Exits: no evidence for a stop at the correction low or for a time stop. Momentum lasts about 12 months, then partly reverses.

## 1. Breakouts in futures, currencies, indices

| Source | Data and period | Result, costs | Out of sample, snooping | Read | Grade | For the idea |
|---|---|---|---|---|---|---|
| [Brock, Lakonishok, LeBaron 1992](https://econpapers.repec.org/RePEc:bla:jfinan:v:47:y:1992:i:5:p:1731-64); [Sullivan, Timmermann, White 1999, FMG DP303](https://www.fmg.ac.uk/sites/default/files/2020-11/dp303.pdf); [Fang, Jacobsen, Qin 2014](https://econpapers.repec.org/RePEc:eee:revfin:v:23:y:2014:i:1:p:30-45) | Dow 1897 to 1986; then 1987 to 1996; S&P 500 futures 1984 to 1996; fresh data 1987 to 2011 | BLL: moving average and range break rules strongly predictive in sample. STW: Dow 1987 to 1996 adjusted p about 0.12 (PDF p.7). S&P futures: best rule p 0.04 alone, 0.90 after snooping correction (PDF p.29). Fang: no predictability 1987 to 2011 | Yes, both | BLL [A], STW [F], Fang [A] | A | The classic "for" result did not survive. Range breaks are part of the failed set |
| [Park, Irwin, AgMAS 2005-04](https://farmdoc.illinois.edu/assets/marketing/agmas/AgMAS05_04.pdf); [journal version 2010](https://econpapers.repec.org/RePEc:wly:jfutmk:v:30:y:2010:i:7:p:633-659) | 12 US futures, 12 systems incl. 3 price channels, parameters re-chosen yearly per market from 3 past years. 2010: 17 futures, 1985 to 2004 | 12-system portfolio +4.13% a year 1978 to 1984 (p.28), -5.82% 1985 to 2003 (p.30), net of $100 to $50 per round turn. The 3 channel systems 1985 to 2003: -8.1, -6.2, -6.6% a year (Table 6, p.43). 2010: best rules significant in 2 of 17 markets | Walk-forward replication on new data; 2010 uses Reality Check and SPA | 2005 [F], 2010 [A] | A | Strongest "against" for futures. Long and short, daily data |
| [Marshall, Cahan, Cahan 2008](https://www.cxoadvisory.com/technical-trading/does-technical-trading-work-with-commodity-futures/) | 15 commodity futures incl. crude, 1984 to 2005; 7,846 rules incl. support/resistance and channel breakouts | No reliable profit after snooping correction in 14 of 15. Oats only, and not in 1995 to 2005 | Bootstrap snooping correction | [S] (results from a search summary) | A | Against, for the very assets of interest |
| For: [Szakmary, Shen, Sharma 2010](https://econpapers.repec.org/RePEc:eee:jbfina:v:34:y:2010:i:2:p:409-426); [Hsu, Taylor, Wang 2016](https://econpapers.repec.org/RePEc:eee:inecon:v:102:y:2016:i:c:p:188-208) | 28 commodity futures, 48 years, monthly. 30 currencies, 45 years, daily, 21,000+ rules | Channel and dual average rules: positive mean net of costs in at least 22 of 28 markets for every parameter set. FX: excess profit survives | Szakmary: data-mining adjustments. Hsu: stepwise snooping test and out of sample | [A] both | B; A | Slow, fixed rules look better than fast re-tuned ones (ours). Not a test of our entry |
| Levels: [Osler 2000](https://resources.newyorkfed.org/medialibrary/media/research/epr/00v06n2/0007osle.pdf); [Osler 2001, SR125 (J. Finance 2003)](https://www.newyorkfed.org/medialibrary/media/research/staff_reports/sr125.pdf) | 3 currencies, minute quotes, 1996 to 1998; one bank's stop orders 1999 to 2000 | Price turned back at published levels 60.8% of hits against 56.2% at random levels (2000, p.61). After a level is crossed the trend speeds up, by about 0.0014 percentage points over 30 minutes (SR125, PDF p.30). Not a trading profit | Random-level placebo | [F] both | B | A first touch favours a turn back. The push after a break is intraday and tiny. Random-level placebo is a good design |

After a pullback: searched, found no serious test in futures, currencies or indices. Flag and pullback studies found were intraday or unreviewed, and were not used.

## 2. Slow and fast signals that disagree

Definitions (Goulding, Harvey, Mazzoleni). SLOW = sign of the mean of the last 12 monthly returns. FAST = sign of the last month (equity paper) or of the last 2 months (futures paper; 1 month in its appendix). Zero counts as up. Bull: both up. **Correction: slow up, fast down.** Bear: both down. Rebound: slow down, fast up. The state is fixed at month start and the next month's return is measured.

| Source | Data and period | Result, costs | Out of sample, snooping | Read | Grade | For the idea |
|---|---|---|---|---|---|---|
| [Momentum Turning Points, working paper Dec 2020](https://benny.aeaweb.org/conference/2021/preliminary/paper/492Ds6fk) (JFE 2023). Conflict: authors then at Research Affiliates, a product firm | US stock market 1969 to 2018 (from 1926 in tests); 10 more country markets 2004 to 2018 | See list below. Gross of costs | Speed weights estimated on earlier data; no multiple-testing correction | [F] | B | A correction is weaker, not bearish. Going short on the fast signal was the wrong bet |
| [Breaking Bad Trends, FAJ 2023](https://people.duke.edu/~charvey/Research/Published_Papers/P167_Breaking_bad_trends.pdf). Conflict: Harvey funded by Research Affiliates | 43 futures (11 equity, 8 bond, 24 commodity), 1990 to 2022 | 12-month trend at 10% volatility: 6.4% a year = 5.8 after Bull or Bear months + 0.6 after turning points. 2009 to 2019: 0.3 = 1.4 - 1.1 (Figure 4, p.7). Long and short, gross | Weights from past data only | [F] | B | Turning-point months are where trend rules earn little or lose |
| [AQR, Hold the Dip, 2025](https://www.aqr.com/-/media/AQR/Documents/Alternative-Thinking/AQR-Alternative-Thinking---Hold-the-Dip.pdf?sc_lang=en). Conflict: AQR sells trend funds | S&P 500, 1965 to 2025; 196 buy-the-dip versions (falls of 5 to 20%, holds 1 month to 5 years) | Average Sharpe 0.04 below buy and hold, over 60% worse (p.5). Average alpha 0.5% a year, 16 of 196 significant (p.6). Gross | All versions shown; no formal correction | [F] | C | Buying a fall alone has no edge. No uptrend filter, so not our pattern |

US stocks, month after each state, annualised (working paper, Figure 1, p.4):

- Bull: mean 9.5%, volatility 11.3%, skew -0.30, 48.3% of months.
- Correction: mean 6.5%, volatility 17.8%, skew -0.95, 24.5%.
- Bear: mean -7.7%, volatility 20.8%, skew 0.05, 16.7%.
- Rebound: mean 9.6%, volatility 17.3%, skew -0.25, 10.5%.
- Mean over volatility (ours): Bull 0.84, Correction 0.37.

What follows a Correction (Table 8, p.34): Bull 61.2%, Correction again 29.9%, Bear 8.8%. The next month is up 61.2% of the time (63.3% after Bull).

The best weight on the fast signal after a Correction was about zero in the median country (p.36): keep the slow long position.

"Fast turns up again" is simply the Bull state. The paper does not split Bull months by what came before. So there is **no number for the first up month after a Correction**. Averages by asset class are not printed either.

Note: their Correction is one bad month. Ours lasts weeks and is measured in sigmas from a high.

## 3. One strong day, or a short average crossing up?

| Source | Data and period | Result, costs | Out of sample, snooping | Read | Grade | For the idea |
|---|---|---|---|---|---|---|
| [Janardanan, Qiao, Rouwenhorst 2017, working paper](https://ou.edu/content/dam/price/Finance/energyfinanceconference/papers/Janardanan-et-al-Limits%20Paper.pdf). Conflict: SummerHaven, commodity manager | 9 farm and livestock futures, 1991 to 2016; days of 90 to 100% of the price limit (very large) | Next day about zero (p.1). Over the next week returns are small, with slight reversal (p.23). No costs | None | [F] | B | Very large ordinary days did not continue. No oil, no 1.4 sigma days |
| [Lasfer, Melnik, Thomas 2003](https://econpapers.repec.org/RePEc:eee:jbfina:v:27:y:2003:i:10:p:1959-1977) | About 39 stock indices, 1989 to 1998, shock days | Moves continue in the same direction for up to 10 days, after up and down shocks. Stronger in emerging markets per later citing work | None | [S] | B | "For", but short, old and on large shocks |
| [Caporale, Plastun 2020, CESifo 8445](https://econpapers.repec.org/RePEc:ces:ceswps:_8445) | Oil and gold, 2009 to 2020, abnormal days | Next day: oil continues, gold reverses | None; small sample | [A] | C | Sign differs by asset. We buy one day later, so a next-day effect is lost |
| [Moskowitz, Ooi, Pedersen 2012](https://w4.stern.nyu.edu/facdir/lpederse/papers/TimeSeriesMomentum.pdf). Two authors at AQR | 58 futures and forwards, 1985 to 2009 | 1-month look-back, 1-month hold, t of alpha: all 4.34, commodities 2.44, bonds 3.31, currencies 3.16, **equity indices 1.05** (Table 2, p.235). Gross | In sample | [F] | B | Short trend is real in most classes in this sample, weak in indices |
| Later data: Breaking Bad Trends (above); [Butler, Zawadzki, Butler 2026](https://arxiv.org/pdf/2611.15646v1), ReSolve, asset manager | 43 futures 1990 to 2022; 50 futures 1995 to 2026 | 1-month trend Sharpe 0.36 against 0.64 for 12-month; 0.01 in 2009 to 2022 (Table E.1, p.14, gross). Butler: 1-month linear rule near zero 1995 to 2026, net (PDF p.10) | Butler walk-forward | [F] | B; C | The short horizon has decayed |

Also: trends over a few days have decayed since 1990 ([Lempérière et al. 2014](https://arxiv.org/pdf/1404.3274), PDF p.12, [F]). In 12 futures 1999 to 2009, momentum was fairly strong weekly, weak daily, with very short-term reversal ([Baltas, Kosowski](https://efmaefm.org/0EFMAMEETINGS/EFMA%20ANNUAL%20MEETINGS/2012-Barcelona/papers/EFMA2012_0485_fullpaper.pdf), abstract and introduction, [A]).
Moving-average rules often signal earlier than the sign of past return ([Marshall, Nguyen, Visaltanachoti 2017](https://econpapers.repec.org/RePEc:taf:quantf:v:17:y:2017:i:3:p:405-421), [A]). Crossovers are close to blends of momentum horizons (Levine and Pedersen 2016, as reported in Breaking Bad Trends note 8, [S]).

**Conclusion (ours):** make the short average crossing up the headline trigger. It belongs to the short-trend family, which has multi-market evidence, although weak and fading. The single strong day has no evidence at our size and horizon. Keep it as an extra, because it is the owner's idea. None of this tests either trigger as an event inside a correction.

## 4. One parameter set or per asset?

| Source | Data and period | Result, costs | Out of sample, snooping | Read | Grade | For the idea |
|---|---|---|---|---|---|---|
| Park, Irwin replication of Lukac, Brorsen, Irwin 1988 (section 1) | 12 futures, per-market per-system parameters, re-chosen yearly | Worked 1978 to 1984, lost 1985 to 2003 (-5.82% a year, net) | Strict walk-forward | [F] | A | Per-market tuning, honestly done, did not save the rules. It had no pooled rival, so it does not rank the two |
| [Butler et al. 2026](https://arxiv.org/pdf/2611.15646v1). Conflict: asset manager | 50 futures, 1995 to 2026, fit per market, per sector, or pooled; next-day-close fills | Per market: a little higher Sharpe at 1 and 12 months, lowest at 6 months (0.47 against 0.48 to 0.52). Portfolio mean returns not statistically different. Net of costs (PDF p.10 to 15) | Yearly walk-forward, preprint | [F] parts | C | Closest direct comparison. Gain about nil. It fits response curves, not breakout parameters |
| [Huang, Li, Wang, Zhou 2020](https://econpapers.repec.org/RePEc:eee:jfinec:v:135:y:2020:i:3:p:774-794) | Large cross-section of assets | Asset by asset, little evidence of time-series momentum in or out of sample. Pooled t fails bootstrap critical values. The strategy earns, but no more than one based on the historical mean | Bootstrap, out of sample | [A] | B | One market is too little data to tune on. Also: trend "profit" may be drift. Compare with the same uptrend days |
| Moskowitz et al. 2012 (above) | 58 futures, 1985 to 2009 | 12-month rule positive in all 58, significant in 52 (p.236). Gross, volatility scaled | In sample | [F] | B | One rule works across markets |
| [Lempérière et al. 2014](https://arxiv.org/pdf/1404.3274). Conflict: CFM, trend manager | 4 classes, futures from 1960, spot from 1800, monthly | One 5-month rule: t about 5 since 1960, about 10 since 1800 (abstract). No costs | Very long history, one rule | [F] | B | Same |

Supporting: Lukac and Brorsen found that different ways of optimising gave similar portfolio returns (as quoted in [Park, Irwin 2004](https://farmdoc.illinois.edu/assets/meetings/nccc134/conf_2004/pdf/confp23-04.pdf), PDF p.10, [S]).
No study found that compares one rule, per class and per asset for **breakout** rules net of costs. **For the pre-registration (ours):** expect one rule for all to win, as the brief does.

## 5. Exits, holding time, size

| Source | Data and period | Result, costs | Out of sample, snooping | Read | Grade | For the idea |
|---|---|---|---|---|---|---|
| Moskowitz et al. 2012 (above) | 58 futures, 1985 to 2009 | Returns persist 1 to 12 months, then partly reverse over years 2 to 5 (p.228, p.233). 12-month signal, t of alpha by holding months 1, 3, 6, 12, 24, 48: 6.61, 5.60, 4.44, 2.85, 1.68, 0.46; commodities 4.66, 4.08, 2.64, 1.46, 0.58, 0.57 (p.235) | In sample | [F] | B | Weeks to months is in range. No support beyond about a year. A cap near 12 months is defensible, not proven |
| [Sepp, Lucic 2026, preprint](https://arxiv.org/pdf/2607.19497v1). Authors at LGT Bank and Marex | Liquid futures, 2000 to 2026 | Breakout with trailing ATR stop, continuous signal, and momentum: net Sharpe 0.50, 0.47, 0.55; differences not significant (PDF p.26) | Parameters fixed after looking at in-sample grids | [F] parts | C | The exit style matters little for trend rules. Nothing on a stop at the correction low |
| Lempérière et al. 2014 (above) | As above | The effect flattens for strong signals (PDF p.11) | In sample | [F] | C | No case for a bigger position on a stronger break |

Stops in general are covered in `docs/research/technical/EVIDENCE.md` (tight stops cost return; wide stops mainly cut risk). Those are mostly stock studies. Not reopened here.

**For the pre-registration (ours):** fix the exit in advance and call the stop at the correction low a risk rule, not a source of return. Size by volatility as planned.

## What I could not verify

- No test of the whole pattern found. A search cannot prove there is none.
- Only abstract or secondary: Brock et al., Fang et al., Marshall et al. (results from a search summary), Szakmary et al., Hsu et al., Park and Irwin 2010, Lasfer et al. (search summary), Huang et al., Caporale and Plastun.
- Momentum Turning Points: the December 2020 working paper was read, not the JFE 2023 version. Numbers may differ.
- Not opened: Lo, Mamaysky, Wang 2000 (site refused; it is on stock chart patterns, not futures breakouts). Lukac et al. 1988 and Lukac and Brorsen 1989 (only as quoted by Park and Irwin). Levine and Pedersen 2016. Hurst, Ooi, Pedersen (the publisher copy opened held only a teaser). Baltas and Kosowski 2013 (only the older conference draft, in part). Bajgrowicz and Scaillet (see EVIDENCE.md).
- No return given for the first up month after a correction, and no state averages by asset class.
- No study of a 1.4 to 2 sigma day with a horizon of weeks in futures, currencies or commodities.
- No study of a swing-high confirmation lag, a stop at the correction low, or a time stop.
