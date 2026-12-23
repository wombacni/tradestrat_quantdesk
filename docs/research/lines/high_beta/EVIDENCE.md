# High-beta line: evidence (23 Dec 2026)

**Stage 1 of the research line the owner asked for on 23 Dec 2026: strategies with a market beta above 1,
momentum or similar, and a model portfolio of Nasdaq-100 leaders. Nothing was backtested.** Every figure below is
quoted from a published source or from the desk's own records. Sources, URLs and how much of each was read are in
the notes: `notes/literature_leverage.md`, `notes/literature_signals.md`, `notes/literature_conditional.md`,
`notes/data_access.md`. The candidates and the panel's discussion are in `notes/00_candidates.md` and
`notes/panel_*.md`; the proposals are in `PROPOSAL.md`.

## 1. The starting point in the desk's own records

- The current Nasdaq-100 momentum book (`mom_rot_ndx100`) already has a beta of 1.31. Its Sharpe ratio is 0.82,
  its largest loss -45%, and its alpha against QQQ plus the momentum factor is 4.2% a year with t 0.86: no proven
  edge over QQQ held at the same beta.
- Eight momentum signals were compared on the Nasdaq-100 and were statistically indistinguishable. A rule with
  three time frames (`tech_momentum`) was worse than plain momentum. A broad 30 to 100 name book (`mom_div`) was
  calmer than five names and no better at equal risk.
- For US stocks and funds at daily frequency no year is unseen. Stock data lacks failed companies.
- So the question this line can answer is not "which stock rule beats the market" but "what is the best way to
  hold more than 1 times the market, and what does it risk".

## 2. Leverage on the index

- **Constant leverage raises return and risk, and lowers the Sharpe ratio.** S&P 500, October 1928 to October
  2015 (Gayed and Bilello 2016): 1x 9.1% a year, largest loss -86%; constant 2x 13.7%, -98.8%; constant 3x 15.3%,
  -99.9%. Sharpe 0.30, 0.27, 0.21. One estimate puts the growth-optimal leverage of the S&P 500 near 1 (Peters).
- **Leverage only above the 200-day average** (same paper): 2x gives 19.1% a year with a largest loss of -78.7%
  and a beta of 0.87; 3x gives 26.8%, -92.2%, beta 1.30. These figures include no borrowing interest, no switching
  cost, no tax and no execution lag. No peer-reviewed test after 2016 or on the Nasdaq-100 was found.
- **Momentum turning points** (Goulding, Harvey and Mazzoleni, JFE 2023; read in part by the panel's academic).
  Months are sorted by the signs of the market's 12-month and 1-month return. US market, 1969 to 2018, next-month
  return a year and volatility: both positive 9.5% and 11.3% (48% of months); long positive, short negative 6.5%
  and 17.8%; both negative -7.7% and 20.8%; long negative, short positive 9.6% and 17.3%. The calm state is well
  estimated; the negative mean of the both-negative state rests on about 100 months (t about -1.1, the academic's
  arithmetic).
- **Volatility-managed exposure** thins the tails. A higher Sharpe ratio in real time is not established for the
  market: 0.51 against 0.42 with p 0.30 in the direct comparison (Cederburg et al. 2020, as checked by the
  academic), 0.48 to 0.51 against 0.46, not significant (Wang and Yan 2021). The desk's entry `idea_w2_05` had
  rejected it on the same grounds.
- **Breadth, dispersion, average correlation** as a dial for exposure: mostly practitioner anecdote; two
  neighbouring measures failed published retests (Goyal, Welch and Zafirov 2024).

## 3. Momentum signals in large stocks

- **Long side, large stocks.** Momentum alpha of the winners is 3.9% a year (t 3.8) in the largest size quintile
  against 9.3% in the smallest, gross, 1927 to 2011 (Israel and Moskowitz 2013). In above-median stocks the price
  momentum slope fell from 0.83 (t 3.0) in 1975 to 1993 to 0.20 (t 0.5) in 1994 to 2012 (Novy-Marx 2015).
- **Residual momentum** (the family of the radar's "own move in units of residual volatility"). Long-short it has
  about twice the Sharpe ratio of plain momentum. On the winners alone it ties: Sharpe 0.79 for both, with a lower
  beta (1.05 against 1.12) and a lower return (19.9% against 23.3%), equal weights, 1930 to 2007, gross (Blitz
  thesis, Table 2.4, read by the academic). Moves over 5 and 21 sessions tend to reverse.
- **Day and night.** Ranking on the past intraday return gives momentum; ranking on the past overnight return
  does not (Barardehi, Bogousslavsky and Muravyev). No figure for large stocks on the long side could be read.
- **Earnings.** Announcement-return signals were significant in the largest stocks to 2012, but drift after
  earnings is reported gone in large stocks since 2006 (Martineau 2022, abstract only).
- **Volume.** The classic study excluded Nasdaq stocks, and the two published readings point in opposite
  directions.
- No refinement was found with evidence that is at once in large stocks, after 2010 and net of costs.

## 4. Conditional momentum and beta

- **The beta of the winners moves with the market's past**: about 0.9 after falling markets and 1.4 after rising
  ones (Daniel and Moskowitz 2016, sums of their coefficients). No published test shows that holding a long-only
  winners book at a constant beta helps; real-time beta hedging did not help the long-short book.
- **State effects sit in the losers.** Between rising and falling market states the winners' return differs by
  -10.9 points, not significant; between calm and volatile states by 2.0 points (Goyal, Jegadeesh and
  Subrahmanyam, non-US markets). High dispersion predicts a lower momentum premium, not a higher one.
- **Low-risk stocks with leverage.** The low-beta premium is modest in the largest stocks (Sharpe 0.25) and was
  measured with financing near the T-bill rate; no test compares levered calm winners with high-beta winners at
  the same beta after retail financing.

## 5. Instruments from Germany

- US leveraged funds (QLD, TQQQ, SSO, UPRO) cannot be bought by EU retail clients. UCITS funds with twice the
  daily index move exist (Amundi Nasdaq-100 Daily 2x, FR0010342592; Xtrackers S&P 500 2x Daily Swap,
  LU0411078552), fee 0.60% plus the financing inside the index. Loss is limited to the stake.
- Margin loans: 6.75% at Alpaca (US documentation); interest is not deductible for a German private investor.
  A 52% fall of a stock book held at 1.5 times with a fixed loan is a 78% loss of equity and reaches Alpaca's
  maintenance line (the risk practitioner's arithmetic).
- Futures: the financing implied in the S&P 500 roll was 0.81% over the overnight rate in June 2026; retail
  futures are restricted in Germany since 2023.
- US trading stops for the day after a 20% fall of the S&P 500: a 2x daily fund would have lost 40% by then.

## 6. Data

- Index histories: S&P 500 from 1928, Nasdaq Composite from 1971, Nasdaq-100 from October 1985, 46 non-US
  indices; mostly price indices without dividends. No test has read indices before 1995; `ind_trend` read 24
  country indices from 1995 with return-sign rules.
- Nasdaq-100 members with a price file at year end: 58 of 98 (2007), 64 of 99 (2010), 79 of 100 (2011, with the
  free delisted set), 92 of 105 (2015), all from 2018. No membership before February 2007. No point-in-time market
  value, so "the largest 100 or 200" can only be approximated by dollar volume.
- Opening prices are usable from about 2008. Earnings dates: filings from August 2004, a calendar from 2009.
- T-bill rates from 1954. QLD and SSO from June 2006 can check a computed daily-reset series. No UCITS leveraged
  fund is in the store.

## 7. What limits this evidence

- Much of the literature was read as abstracts or search excerpts; the notes mark each source. The academic
  re-read the passages that decided votes (Blitz, Cederburg et al., Goyal et al., Goulding et al.).
- Not verified: the full text of the day-and-night paper and of Huang's momentum-gap paper; current margin rates
  at Interactive Brokers; whether a leveraged swap fund gets the German partial tax exemption; Alpaca's terms for a
  German live account; which brokers still offer futures to German retail clients.
- Figures marked as a panelist's arithmetic are sums and products of published numbers, not results.
