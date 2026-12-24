// Plain-English notes for the Method tab, one per research record (file name in data/lab/<id>.json).
// Sources: each record's summary and meta.json, scripts/corrections/*.py, docs/STRATEGIES.md,
// config/strategies.yaml, config/research/*.yaml and the strategy modules. Settings are quoted as
// the record uses them; result figures are not repeated here.

const ROT_TIMING = "Decides on prices up to the previous day's close and trades at the close on the last trading day of the month. Costs are 5 bp on each trade.";
const ROT_YEARS = "The settings named here are those used since 2022. Each earlier test year used settings chosen from earlier data, so some years differ.";

export const NOTES = {
  dual_momentum_etf: {
    summary: "Holds one of two global equity ETFs, or the bond ETF AGG when the chosen equity ETF is not beating T-bills. The choice uses a volatility-adjusted 12-month return.",
    steps: [
      "Universe: SPY and EFA, with AGG as the safe asset.",
      "Signal: the 12-month return (252 days) adjusted for volatility over the last 63 days. Holds the top one.",
      "Safety test: the chosen ETF must have beaten T-bills over 126 days, otherwise the money goes to AGG.",
      ROT_TIMING,
      ROT_YEARS,
    ],
    why: "Antonacci's dual momentum argues that trends in broad equity markets persist, and that a switch to bonds cuts exposure after a trend breaks (Antonacci 2014).",
    risks: "One ETF at a time concentrates the risk, and the switch whipsaws near turning points. In the tests it had smaller falls than SPY but also a lower return.",
  },
  intraday_band: {
    summary: "Holds SPY or QQQ only while the day's move is unusually large and rising, and sells by the close. A published rule, tested on the owner's choice.",
    steps: [
      "Every 30 minutes each fund's price is compared with its usual move by that time over the 14 earlier days and with the day's average traded price.",
      "Above both, it is bought at the next minute's open, otherwise it is not held. Everything is sold at the close. The size follows the fund's recent volatility, at most 1.5 times the account.",
      "Trading costs of 1 bp a side, and double cost beside them.",
      "Compared with the funds held all the time at the same average amount, buy and hold, and the version that also sells short.",
      "Periods: development 2016 to 2021, then 2022 to 2026, and the same rule on a German index CFD from 2013.",
      "Full result: docs/research/next-level/results/intraday_band/RESULT.md.",
    ],
    why: "An unusually large move shows an imbalance of orders that may continue (Zarattini, Aziz, Barbon 2024).",
    risks: "Trades very often, so cost decides. Fills are assumed without quoted spreads. Not a blind test.",
  },
  reversal_open_funds: {
    summary: "Buys equity funds that close near the low of their day, at the next open. A second version of the closing-price reversal rules, tested on the owner's choice.",
    steps: [
      "24 US-listed index, sector and country funds. A fund closing in the lowest fifth of its day's range is bought at the next open.",
      "One eighth of the account a fund, at most 12 funds and gross 1.5. It is sold at the open after it closes above the exit level; two exit levels are averaged.",
      "Trading costs of 2 or 5 bp a side, financing above the account, and double cost beside them.",
      "Compared with the same rule filled at the next close, the funds simply held at the same exposure, and SPY.",
      "Periods: development 2008 to 2021, then 2022 to 2026, and the sector and country funds in 1999 to 2007.",
      "Full result: docs/research/next-level/results/reversal_open_funds/RESULT.md.",
    ],
    why: "Whoever must sell into a weak close pays for liquidity (Nagel 2012; Baltussen, van Bekkum, Da 2019).",
    risks: "Very high trading, so cost decides. The later years and the earlier years both failed. The stored open may differ from the auction price. The single run on the later years stopped on a software fault, so several comparison rows, SPY among them, are missing there. Not a blind test.",
  },
  tech_energy_barbell: {
    summary: "Holds half technology (XLK) and half energy (XLE) and resets to 50/50 once a year. Tested on the owner's request, after a claim that this pair beat the S&P 500.",
    steps: [
      "Target: 50% in each fund. It is set on the last trading day before the reset month and filled at the next close. Between resets the weights drift; dividends are reinvested.",
      "The result shown is the average of twelve books, one for each reset month. The reset at the turn of the year is one of them.",
      "Costs are 5 bp a side on the amount traded. No borrowing.",
      "Compared with SPY, all 36 pairs of the nine sector funds, their equal weight, the pair never reset and a pair chosen from past correlations.",
      "Periods: development December 1998 to 2018, locked 2019 to 18 December 2026, and the Technology-like and Energy industries of French's data, July 1926 to November 1998.",
      "Full result: docs/research/next-level/results/tech_energy_barbell/RESULT.md.",
    ],
    why: "The two sectors react in opposite ways to inflation and rates, and a yearly reset sells the winner and buys the loser. That gives a gain over holding the two parts unreset (Booth and Fama 1992), not a lead over the market.",
    risks: "Not blind: the claim was made after the pair's good years, and a pair's past rank did not carry over. Deeper falls than the S&P 500. EU retail clients cannot buy the US sector funds.",
  },
  ndx_gold_mix: {
    summary: "Holds half Nasdaq-100 (QQQ) and half gold (GLD) and resets to 50/50 once a year. A simple mix tested on the owner's request.",
    steps: [
      "Target: 50% in each fund. It is set on the last trading day before the reset month and filled at the next close. Between resets the weights drift; dividends are reinvested.",
      "The result shown is the average of twelve books, one for each reset month. The reset at the turn of the year is one of them.",
      "Costs are 2 bp a side on the amount traded. No borrowing. A second version with 65% in each fund and a loan at the T-bill rate plus 2.5% was tested beside it.",
      "The same rule was run monthly from 1971 on the Nasdaq indices (without dividends) and on the whole US market, each with gold.",
      "Periods: development November 2004 to 2018, locked 2019 to 18 December 2026, and the long series August 1971 to October 2004.",
      "Full result: docs/research/next-level/results/ndx_gold_mix/RESULT.md.",
    ],
    why: "Gold moves almost independently of growth stocks, so a mix falls less than either part, and selling the winner once a year can add a little return (Booth and Fama 1992).",
    risks: "In the fund years the mix earned less than the Nasdaq-100. Its lead per unit of risk is within chance and, before 2004, comes from the 1970s; from 1980 to 2001 it was behind. US-listed funds cannot be bought by EU retail clients.",
  },
  season_sectors: {
    summary: "Holds industrials, materials and consumer discretionary from November to April, and staples, health care and utilities from May to October. Two switches a year, always invested.",
    steps: [
      "Winter list (XLI, XLB, XLY) filled at the close of the last trading day of October, summer list (XLP, XLV, XLU) at the close of the last trading day of April, in equal weights.",
      "The result shown is the average of four books: switching at those dates or one month earlier, with or without XLY.",
      "The order rests on the calendar only. Costs are 5 bp a side. No borrowing.",
      "Compared with SPY, with half in each list all year, with the lists swapped, and with the ten other start months.",
      "Periods: development December 1998 to 2018, locked 2019 to 18 December 2026, French's industries from July 1926, and global sector funds from October 2006.",
      "Full result: docs/research/next-level/results/season_sectors/RESULT.md.",
    ],
    why: "From 1926 to 2006 the better winter half of the year showed in production sectors and hardly in consumer sectors (Jacobsen and Visaltanachoti). No cause is established.",
    risks: "Not blind. It trailed its own funds held all year and SPY from 2019, and the effect has not shown beyond chance since 2006. Two taxable switches a year. EU retail clients cannot buy the US sector funds.",
  },
  turning_point_lev: {
    summary: "Holds more of the S&P 500 after calm rising months and less after falling ones, using a loan above 1 times. A published idea tested on the owner's request.",
    steps: [
      "At each month end, look at the index's return above T-bills over the last 12 months and over the last month. Both zero or better: hold 2 times. Only one: hold 1 time. Neither: hold nothing, or 1 time in the second form.",
      "Each form is also run at half strength: 1.5 times when both are positive, 1 time when one is, and 0.5 or 1 time when neither is. The result shown is the average of these four versions.",
      "The new exposure is filled at the close of the next session and drifts until the next month end.",
      "Costs are 2 bp a side. Borrowed money pays the T-bill rate plus 2.5% a year; money not invested earns the T-bill rate.",
      "Periods: development February 1994 to 2018, locked 2019 to 18 December 2026, and older US and foreign index histories before those.",
      "Full result: docs/research/next-level/results/turning_point_lev/RESULT.md.",
    ],
    why: "Months after two positive signals have been calmer than others, and borrowing in calm months loses less to volatility than borrowing all the time (Goulding, Harvey and Mazzoleni 2023).",
    risks: "It is leverage: bad months are usually worse than holding the index. A monthly decision cannot react to a sudden fall. The advantage over constant leverage did not hold on most foreign indices, and whether it earns more is not known. The full 2 times exceeds the account limit of 1.5.",
  },
  dip_overlay: {
    summary: "Holds the Nasdaq-100 fund (QQQ) at all times and adds more SPY and QQQ while the desk's reversal signal is on. A second version of the 15:40 reversal rule.",
    steps: [
      "At 15:40 New York time (12:40 on short days) each fund's price is placed between the day's low and high so far. The signal turns on below 0.15 and off above 0.5.",
      "QQQ is always 100%. On top comes 25% or 50% of the account in each fund whose signal is on, at most 50% in total. Orders are market-on-close, only on days on which a signal changes.",
      "Costs are 2 bp a side. Exposure above 100% pays the T-bill rate plus 2.5% a year. The result shown is the average of the two sizes.",
      "Compared with QQQ and with QQQ held at a constant leverage of the same average size. Older years were tested with the signal from the official daily bar, filled a day later.",
      "Full result: docs/research/next-level/results/dip_overlay/RESULT.md.",
    ],
    why: "Forced selling into a weak close, by option hedgers, leveraged funds and index products, tends to reverse (Baltussen and co-authors; Nagel 2012).",
    risks: "Exposure is highest just after falls, so a second bad day hurts more. The gain over constant leverage is within chance and rests on a few days. The 15:40 form can be tested only from 2016. US-listed funds cannot be bought by EU retail clients.",
  },
  crypto_trend_slow: {
    summary: "Bitcoin and Ether, long or cash, by the parent trend rule without its two fastest channels. Tested to see whether that cuts trading cost.",
    steps: [
      "Seven channel lengths from 20 to 360 days, averaged; sized by volatility. Decided on the daily close, filled one day later.",
      "Costs 27.5 bp a side, also at double cost.",
      "Compared with the parent rule at the same average exposure, with holding the coins at the same sizing, and with weekday-only fills.",
      "Periods: development, a later period, and 29 smaller Kraken coins the parent had not used.",
      "Full result: docs/research/next-level/results/crypto_trend_slow/RESULT.md.",
    ],
    why: "Short channels mostly pay fees on noise; attention-driven buying and forced sales make trends in crypto.",
    risks: "Not a blind test: the channels were dropped after the parent's read. Bitcoin and Ether were picked knowing they grew, and many smaller coins are too thin to trade.",
  },
  band_stocks: {
    summary: "Nasdaq-100 stocks that leave their usual range for the time of day, bought and sold again by the close. Tested on the owner's order.",
    steps: [
      "Every half hour a member is bought if its price is above its usual move by that time (14 earlier days) and above the day's average traded price.",
      "Only 5, 10, 20 or 40 places; the largest moves get the free ones, and a name is sold when the signal ends. The result is the average of the four.",
      "Filled on the next minute's close, everything sold in the closing auction, size by the stock's volatility, 2 bp a side.",
      "Compared with QQQ, the two-fund parent rule, all members held at the same stock share, and the rule taking every signal.",
      "Periods: development 2018 to 2022, then 2023 to 2026, and the per-name rule on two other US index funds.",
      "Full result: docs/research/next-level/results/band_stocks/RESULT.md.",
    ],
    why: "An unusual intraday move shows one-sided orders that may continue (Zarattini, Aziz and Barbon 2024, on the S&P 500 fund, not on single stocks).",
    risks: "Trades very often, so cost decides, and no quotes exist. Not a blind test. Delayed fills let exposure pass the stated limit for short moments.",
  },
  night_day: {
    summary: "Nasdaq-100 momentum winners held only overnight, bought at each closing auction and sold at the next opening auction. Tested on the owner's order.",
    steps: [
      "Each month the best 5, 10 and 20 members by 12-month momentum without the latest month; the result is their average.",
      "Night or trading session: the development years chose the night, and that choice was fixed before the later years were read.",
      "Two trades a day at 2 bp a side, orders sized on the 15:48 price.",
      "Compared with the same names held all day, the other part of the day, all members, QQQ and whole shares.",
      "Periods: development 2018 to 2022, then 2023 to 2026, and the same rule on daily opening prices from 2008 to 2018.",
      "Full result: docs/research/next-level/results/night_day/RESULT.md.",
    ],
    why: "Published work finds that momentum is earned overnight (Lou, Polk and Skouras 2019).",
    risks: "Trades twice a day, so the result rests on an assumed cost with no quotes. Earned less than holding the same stocks all day. The early check covers surviving companies only. Not a blind test.",
  },
  orb_in_play: {
    summary: "Buys Nasdaq-100 members with unusually busy openings when they first break above the range of the first five minutes, and sells by the close. A published rule, tested on the owner's order.",
    steps: [
      "At 9:35 each member's opening volume is compared with its usual opening volume; the busiest 10 or 20 get a slot.",
      "Longs only: bought after the first break of the opening range, filled a minute later; stop 0.10 average true ranges below; sold at the closing cross at the latest.",
      "Costs 2 bp a side. Compared with SPY, the members, a book with the same exposure, the least busy names, and resting stop orders.",
      "Periods: development 2018 to 2022, then 2023 to 2026, and the same rule on the funds IWM and DIA.",
      "Full result: docs/research/next-level/results/orb_in_play/RESULT.md.",
    ],
    why: "News brings more orders than can be filled within minutes; opening volume marks it (Zarattini, Barbon, Aziz 2024, on a far wider stock list).",
    risks: "Small gains per trade against cost. The result depends on how orders are filled; there are no quotes. Few stocks compared with the published study. Not a blind test.",
  },
  mom_fill: {
    summary: "The five-name Nasdaq-100 momentum book, filled at different times. A measurement of the fill, not a new strategy.",
    steps: [
      "Ranking on the return from six months to one month before, five names at 20%, changed at month end.",
      "Shown here: the ranking of the day before, filled at the closing auction, 5 bp a side.",
      "Compared with the same day's ranking at that auction, with the next opening auction and with a price at 15:41, on the same rebalance dates.",
      "Full result: docs/research/next-level/results/mom_fill/RESULT.md.",
    ],
    why: "The score leaves out the latest month, so the choice is known before the close; the question is whether the time of the fill changes the result.",
    risks: "A measurement without a claim of an edge. History already read by the desk, almost no delisted stocks, one year drives most of the differences. Not a blind test.",
  },
  ndx_leaders: {
    summary: "Ten Nasdaq-100 members whose own price move, after taking out the index, has been strongest. A leaders board with a watch list, tested on the owner's idea.",
    steps: [
      "Each member is scored on its move against QQQ over about six and twelve months, divided by the stock's own noise.",
      "Ten names at 10% each. A held name stays while it ranks in the best 25; free places go to the best-ranked names not held.",
      "Decided on the close before the fill day, filled at the next close; 5 bp a side. The result is the mean of a monthly book and a book split over four fill days.",
      "Compared with QQQ, QQQ at the book's beta, plain 12-month momentum with ten names, the five-name momentum book and the equal weight of all members.",
      "Also run on S&P 500 members, on five non-US indices and beside a published residual-momentum portfolio.",
      "Full result: docs/research/next-level/results/ndx_leaders/RESULT.md.",
    ],
    why: "Prices react slowly to company news (Jegadeesh and Titman 1993; residual momentum, Blitz, Huij and Martens 2011). This score is a variation and has no published test of its own.",
    risks: "No proven edge over the index. Only ten names, so the result depends on the day of the month it trades; the real beta ran above the forecast; falls were deeper than the Nasdaq-100's. Not a blind test.",
  },
  same_month_stocks: {
    summary: "Each month, the S&P 500 members that did best in the coming calendar month in past years. Tested on the owner's request.",
    steps: [
      "Each member is scored on its average return, against the other members, in the coming calendar month over the past five or ten years.",
      "The 50 best-scored names at equal weight, renewed every month; both look-back lengths are averaged. A second form buys the 20 best-scored of the 40 strongest momentum names.",
      "Decided on the day before the month ends, filled at the month-end close; 5 bp a side.",
      "Compared with SPY, all eligible stocks at equal weight, a book scored on the other months and plain momentum.",
      "Also run on published seasonality portfolios and industries back to the 1930s.",
      "Periods: development 2005 to 2018, long histories 1931 to 1962, and side reads from 1963. The years from 2019 were not looked at.",
      "Full result: docs/research/next-level/results/same_month_stocks/RESULT.md.",
    ],
    why: "Published work found that a stock's good calendar months tend to repeat (Heston and Sadka 2008; Keloharju, Linnainmaa and Nyberg 2016).",
    risks: "Falsified: no signal from 2005 to 2018. Most of the book is traded every month. The years from 2019 were not looked at. The published effect has not been there since 2012.",
  },
  earn_react_intraday: {
    summary: "The stocks of the earnings reaction book, bought during the day after the reaction instead of at that day's close, to see whether the earlier price is better.",
    steps: [
      "Events, signal and exit are those of the earnings reaction book; only the time of the purchase changes: 9:35, 10:00, 12:00 or 15:40 New York time.",
      "Entry cost assumed at 30, 20, 15 and 15 bp a side (no quotes), the closing fill at 15 bp; also at double cost.",
      "Decided on the difference per trade against the closing fill, after taking out SPY over the same minutes, averaged over the four times. The page's book figures are only shown.",
      "Development on May 2018 to 2022, then the years from 2023 with the rule frozen. No second data set: minute bars cover only these events.",
      "Full result: docs/research/next-level/results/earn_react_intraday/RESULT.md.",
    ],
    why: "If prices keep rising during the session after a strong earnings reaction, an earlier purchase is cheaper (Brandt and others 2008; Garfinkel and Sokobin 2006; against: Martineau 2022).",
    risks: "Spreads are assumed, not measured; Nasdaq prints only. Not blind: the parent had read these years. A drift of a few basis points cannot be told from zero.",
  },
  earn_reaction: {
    summary: "Mid-sized US stocks bought a day after an unusually strong price reaction to their earnings release on heavy volume, to see whether the move goes on.",
    steps: [
      "The reaction day's move, after the market's share is taken out, is measured against the stock's own noise; it must be in the top tenth of the past year's releases, on above-median volume.",
      "Bought at the close of the following day, held for a fixed 5, 20 or 60 sessions; 30 slots, no stop, no leverage. The headline is the mean of the three holding periods.",
      "15 bp a side, also at double cost. Compared with the equal weight of the same stocks at the same exposure, SPY and IWM.",
      "Development on 2012 to 2018, then the years from 2019 with the rule frozen; published announcement-return portfolios from 1971 beside it.",
      "Full result: docs/research/next-level/results/earn_reaction/RESULT.md.",
    ],
    why: "Holders who react slowly to news could leave a drift (Brandt and others 2008; Garfinkel and Sokobin 2006). Martineau 2022 finds it gone outside the smallest stocks.",
    risks: "No drift found in the later years and the book lagged simply holding the stocks. Early years hold surviving companies only; the delisted-stock data are of doubtful origin; daily prices only. A later-found fault in the shared price-series code, with tickers reused by another company, has not been measured here.",
  },
  trend_factor: {
    summary: "S&P 500 members ranked by one score built from moving averages of their price over 3 to 1,000 days.",
    steps: [
      "Each month, on the second-to-last session: eleven price averages, each divided by the latest price.",
      "Two estimators, fitted only on earlier months, set how much each average counts: a monthly regression averaged over a year, and a ridge regression on all months.",
      "The best 50 by forecast are held at equal weight and renewed each month.",
      "Filled at the next close, the last session of the month; 5 bp a side.",
      "Compared with plain momentum, the equal weight of all members and SPY; the US coefficients are also applied to five foreign indices.",
      "Full result: docs/research/next-level/results/trend_factor/RESULT.md.",
    ],
    why: "Investors who anchor on different horizons may react slowly; the published trend factor combines short reversal, momentum and long reversal.",
    risks: "Much trading. The published effect is mostly in small stocks. The fitted coefficients are unstable, and the training years miss failed companies.",
  },
  turnover_continuation: {
    summary: "S&P 500 stocks that traded heavily last month and rose the most: a test of whether their move continues.",
    steps: [
      "Each month end: take the stocks with the highest share turnover over one month, one fifth and two fifths of them.",
      "Buy the fifth of each group with the highest return over the last month.",
      "Equal weights, filled at the next close and renewed each month; 5 bp a side.",
      "Compared with the equal weight of the same heavily traded stocks, the same sort without the turnover cut, momentum and SPY.",
      "French's portfolio of large past winners is read beside it (no turnover cut).",
      "Full result: docs/research/next-level/results/turnover_continuation/RESULT.md.",
    ],
    why: "Heavy trading marks disagreement about real information, so prices underreact and the move goes on (Medhat, Schmeling).",
    risks: "The whole book is replaced about monthly, in volatile names, with no shown edge over holding them all. Only the paper's abstract was read. Not a blind test.",
  },
  reversal_lowturn: {
    summary: "S&P 500 stocks that traded little and fell most against their industry last month, with the days around results filings left out.",
    steps: [
      "Each month end: take the stocks with the lowest share turnover over three months, one fifth and two fifths of them.",
      "Score each on its last month's return against its industry, minus its move around a results filing; buy the weakest fifth.",
      "Equal weights, filled at the next close and renewed each month; 5 bp a side.",
      "Compared with the equal weight of the same quiet stocks, all eligible stocks, a plain reversal book and SPY.",
      "Large-loser portfolios of French and of Open Source Asset Pricing are read beside it.",
      "Full result: docs/research/next-level/results/reversal_lowturn/RESULT.md.",
    ],
    why: "Forced sellers push a quiet stock below its value and the price comes back slowly (Dai, Medhat, Novy-Marx, Rizova).",
    risks: "Much trading for no shown edge over the quiet stocks themselves. The published effect for quiet stocks is mostly long and short together, on all listed stocks. Not a blind test.",
  },
  slope_rank: {
    summary: "Clenow's published Stocks on the Move rule: S&P 500 stocks with the steadiest rise, more money in calm names, new buys only in a rising market.",
    steps: [
      "Each week members are ranked by the slope of their price over about four months, weighted by how steady the rise was.",
      "Buys come from the best fifth while the S&P 500 is above its long average; each position is sized by the stock's daily range.",
      "Sold when it leaves the best fifth, falls below its own average or leaves the index; sizes are reset every second week.",
      "Decided on the day before, filled at the next close; 5 bp a side. The result is the mean of two resize weeks.",
      "Compared with SPY, SPY with T-bills at the same stock share, equal weights, no index filter and plain 12-month momentum.",
      "Also run on five foreign indices and on US industry portfolios since the 1920s.",
      "Full result: docs/research/next-level/results/slope_rank/RESULT.md.",
    ],
    why: "A steady rise is noticed more slowly than a jumpy one (Clenow, Stocks on the Move; the book itself was not read, the rules come from two web pages).",
    risks: "No shown edge over the index. A stock pinned by a takeover offer can get a very large weight. Much trading. Not a blind test.",
  },
  path_shape: {
    summary: "S&P 500 members ranked by a small model that reads the path of each stock's price over the past year, not only its start and end.",
    steps: [
      "At each month end, the return from the start of the past year to the end of each of its twelve months, ranked across stocks, and the squares of those ranks.",
      "Each year a ridge regression on all earlier months learns how these forecast the next month's ranking.",
      "The best 50 by forecast are held at equal weight; a name is sold when it drops out of the best 150.",
      "Decided on the month-end close, filled at the next close; 5 bp a side.",
      "Compared with plain momentum, the equal weight of all members, SPY, the same model without squares and the same model trained on a longer history; the US weights are also applied to five foreign indices.",
      "Full result: docs/research/next-level/results/path_shape/RESULT.md.",
    ],
    why: "Investors may react differently to a gain earned steadily, early or late. A published study forecasts stock returns from this path with a neural network; this is a much simpler model of our own.",
    risks: "Not a replication of the study. Training years miss failed companies. The book trades much and has had deep falls, with no edge over simpler books shown.",
  },
  state_switch: {
    summary: "Five Nasdaq-100 momentum names while QQQ is above its 200-day average; below it, the desk's 15:40 dip-buying rule on SPY and QQQ instead of cash.",
    steps: [
      "State: QQQ above or below the mean of its last 200 closes, traded at the next close (one or two closes to confirm; the result is the mean of the two).",
      "Above: the five strongest members over about six months, 20% each, chosen at each month end.",
      "Below: SPY and QQQ, 50% each, only while the fund has closed weak in its day's range; signal at 15:40, market-on-close.",
      "Costs: 5 bp a side on stocks, 2 bp on the funds, also doubled.",
      "Compared with QQQ, the momentum names always held, the same names with T-bills below the average, and the dip rule alone.",
      "Periods: development 2016 to 2018, locked period from 2019; older survivor and published-portfolio sets beside it.",
      "Full result: docs/research/next-level/results/state_switch/RESULT.md.",
    ],
    why: "Momentum can crash in rebounds (Daniel and Moskowitz 2016); buying from forced sellers has paid most when volatility is high (Nagel 2012). The combination is the desk's own.",
    risks: "Five names and a loss of nearly half. The falls came mostly while QQQ was above its average, where the switch does nothing. The gain over T-bills rests largely on two years. The single run on the later years stopped on a software fault: the deciding books were rebuilt from saved results, and other comparison rows, the dip rule alone among them, are missing. Not a blind test.",
  },
  ath_trend: {
    summary: "Buys S&P 500 members at a new all-time high and holds them until they fall far from it. A published trend rule, tested on the owner's choice.",
    steps: [
      "A member that closes at the highest price in the data is bought at the next close, at one fortieth of the account.",
      "It is sold at the next close after it falls below a trailing stop measured in average daily ranges; three widths are averaged. No leverage; idle cash earns the T-bill rate.",
      "Trading costs of 5 bp a side, also at double cost.",
      "Compared with SPY, the same book with random entries and a tight stop, the equal weight of members and plain momentum.",
      "Periods: development 2005 to 2018, then 2019 to 2026, and five foreign indices.",
      "Full result: docs/research/next-level/results/ath_trend/RESULT.md.",
    ],
    why: "Holders sell at the old high, and a few stocks become very large winners (Wilcox and Crittenden 2005; Zarattini, Pagani and Wilcox 2025).",
    risks: "No benefit of the new-high entry over random entry shown. Early years hold surviving companies only. The high is only the high since 2000. Not a blind test.",
  },
  pre_announce: {
    summary: "Mid-sized US stocks that are due to report earnings in the coming month, where trading has bunched around their reports, held for that month.",
    steps: [
      "A company with four releases in the past year is expected in the month that lies 364 days after one of them, unless it has just reported.",
      "At each month end the expected companies in the top fifth by share of volume in reporting months are bought, at most 40 of 1/40 each, and sold a month later. Two window lengths are averaged.",
      "15 bp a side, also at double cost. Compared with the equal weight of the same stocks at the same exposure, SPY, all expected reporters and non-reporters.",
      "Development on 2012 to 2018, then the years from 2019 with the rule frozen; large companies in the same years beside it.",
      "Full result: docs/research/next-level/results/pre_announce/RESULT.md.",
    ],
    why: "Investors may buy what will be in the news and seldom sell short, so a scheduled report can lift the price (Frazzini and Lamont 2007).",
    risks: "The book lagged simply holding the stocks and the volume condition added nothing. Early years hold surviving companies only; the delisted-stock data are of doubtful origin and a reused ticker left a few positions frozen.",
  },
  learned_weights_v2: {
    summary: "S&P 500 members ranked by a model that learns each year how much each of five price measures should count, and in which direction.",
    steps: [
      "Five measures at each month end: 12-month return without the last month, distance below the 52-week high, distance to the 200-day average, six-month move not explained by the index, and volatility.",
      "Each year a ridge regression on all earlier months learns the weight and sign of each; no sign is fixed in advance.",
      "The best 30 by forecast are held at equal weight; a name is sold when it drops out of the best 90.",
      "Decided on the month-end close, filled at the next close; 5 bp a side.",
      "Compared with the fixed-sign equal-weight mix of the same measures, plain momentum, the equal weight of all members and SPY; the US weights are also applied to five foreign indices.",
      "Full result: docs/research/next-level/results/learned_weights_v2/RESULT.md.",
    ],
    why: "The five measures have published reasons to predict returns; a learner could weigh them better than equal weights if those relations were stable.",
    risks: "The model learns mostly from years in which failed companies are missing, which teaches it to buy stocks that have fallen. The book is volatile, has had deep falls, and no edge over the simple mix is shown.",
  },
  meanrev_etf_book: {
    summary: "Buys 20 equity ETFs after a weak close (internal bar strength below 0.2) and sells a day later unless the signal fires again, sizing each to equal risk.",
    steps: [
      "Universe: SPY, QQQ, IWM, DIA, nine US sector ETFs and seven country ETFs.",
      "Signal: IBS = (close - low) / (high - low) below 0.2. The trade is made at the next day's close.",
      "Sizing: 0.25% of the account in daily volatility per signal (60-day volatility), at most half the account in one fund, at most fully invested. Unused money earns T-bills.",
      "Costs are 2 bp a side, and 4 bp for IWM, EWU, EWG and EWJ.",
    ],
    why: "Index returns have tended to reverse over one day since about 2000, which Baltussen, van Bekkum and Da (2019) link to the growth of indexing.",
    risks: "In sample: the fund groups were picked from their results over the same years. Frequent trading costs take much of a small edge.",
  },
  meanrev_etf_fresh: {
    summary: "The unchanged IBS rule applied to 22 ETFs it was not built on: sectors, countries, bonds and commodities.",
    steps: [
      "Universe: nine US sector ETFs, seven country or region ETFs, and TLT, IEF, LQD, HYG, GLD and SLV, each with an equal share.",
      "Signal: IBS below 0.2. Buys at the next day's close and sells a day later unless the signal fires again.",
      "Costs are 2 bp a side, and 4 bp for EWU, EWG, EWJ, IEF and HYG. Unused money earns T-bills.",
      "The pass criteria were fixed before the run.",
    ],
    why: "The same short reversal idea as on the four index funds (Baltussen, van Bekkum and Da 2019), tested on other instruments.",
    risks: "Only the sector funds earned anything above T-bills; the country, bond and commodity funds did not. The funds are new but the years are not.",
  },
  meanrev_etf_opt: {
    summary: "The IBS reversal on SPY, QQQ, IWM and DIA, with the entry level, exit rule and market filter chosen each year from 60 settings using earlier years only.",
    steps: [
      "Universe: SPY, QQQ, IWM and DIA, a quarter of the money each.",
      "Entry: IBS below 0.10, 0.15, 0.20, 0.25 or 0.30.",
      "Exit: after one day, on a close above the previous day's high, on IBS above 0.5, or after at most 3 days. Filter: none, SPY above its 200-day average, or VIX above its one-year median.",
      "Each test year uses the setting that held up best, with its neighbours, on earlier years. Changing it costs 4 bp.",
      "It reads a day's high, low and close and trades at the next day's close. Costs are 2 bp a side (4 bp for IWM).",
    ],
    why: "The same reversal effect as the fixed rule. Choosing the setting year by year asks whether a choice made on the past works later.",
    risks: "The 60 settings were listed after a first test on the same years, and the result depends a lot on the setting. The paper account does not trade this version.",
  },
  meanrev_etf_opt_1540: {
    summary: "The index ETF reversal in the form that can be traded on the day of the signal: it decides at 15:40 New York time and trades at that day's close. Tested on SPY and QQQ.",
    steps: [
      "Universe: SPY and QQQ, a quarter of the money each, otherwise cash earning T-bills.",
      "At 15:40: IBS = (price - low so far) / (high so far - low so far). Buys when it is below 0.15.",
      "Sells on a later day when the 15:40 reading is above 0.5. No market filter. Costs are 2 bp a side.",
      "The paper account trades this form on SPY, QQQ, IWM and DIA, reads the IEX exchange feed and decides at 15:38. IWM, DIA and that feed could not be tested.",
    ],
    why: "Index returns have tended to reverse over one day since about 2000 (Baltussen, van Bekkum and Da 2019). Deciding at 15:40 keeps the trade on the day of the signal and can be done in practice.",
    risks: "A small number of days supply most of the return beyond the market. The test uses trade prices, not quotes, and the IEX feed can differ from the whole market.",
  },
  meanrev_index_etf: {
    summary: "Buys SPY, QQQ, IWM or DIA after a close near the day's low (internal bar strength below 0.2) and sells a day later, unless the signal fires again.",
    steps: [
      "Universe: the four index ETFs, a quarter of the money each, at most fully invested.",
      "Signal: IBS = (close - low) / (high - low) below 0.2.",
      "It reads a day's high, low and close and trades at the next day's close. Costs are 2 bp a side (4 bp for IWM). Unused money earns T-bills.",
      "It was the best of four rules tried on these years (the others: a 2-day RSI dip, a 5-day long-short rule and IBS scaled by VIX). The daily website build runs the RSI version instead, because it has closing prices only.",
    ],
    why: "Index returns have tended to reverse over one day since about 2000 (Baltussen, van Bekkum and Da 2019).",
    risks: "In sample: the rule was chosen on the years shown, so the figures are likely too good. It trades often, so costs matter.",
  },
  mom_rot_ndx100: {
    summary: "Holds the five Nasdaq-100 members with the best 6-month return, skipping the last month, changed monthly. It uses each date's real membership, not today's list.",
    steps: [
      "Universe: members at each date (the membership list starts in February 2007) with a price that day.",
      "Signal: 6-month return skipping the last month (126 days, 21-day skip).",
      "Holds the top 5 in equal parts, with no rank buffer and no trend or volatility overlay.",
      ROT_TIMING,
      ROT_YEARS,
    ],
    why: "Past winners tend to keep outperforming for several months (Jegadeesh and Titman 1993), and nearness to the 52-week high is a related signal (George and Hwang 2004).",
    risks: "Momentum crashes when past winners reverse sharply (Daniel and Moskowitz 2016), and five names make the book concentrated.",
  },
  mom_rot_sp500: {
    summary: "Holds the five S&P 500 members with the best 6-month return, skipping the last month, with more money in the calmer names, changed monthly.",
    steps: [
      "Universe: S&P 500 members at each date with a price in the data.",
      "Signal: 6-month return skipping the last month (126 days, 21-day skip).",
      "Holds the top 5 weighted by inverse volatility, with no rank buffer and no trend or volatility overlay.",
      ROT_TIMING,
      ROT_YEARS,
    ],
    why: "The same momentum effect as the Nasdaq-100 version (Jegadeesh and Titman 1993), on a broader universe.",
    risks: "Momentum crashes, and delisted stocks are missing from the data, above all in the early years, which flatters them.",
  },
  mom_rot_sectors: {
    summary: "Holds the three US sector and industry ETFs with the best 6-month return, in equal parts, and keeps a holding while it ranks in the top six.",
    steps: [
      "Universe: the sector and industry ETFs listed in config/data.yaml, once they have history.",
      "Signal: 6-month total return (126 days), no skipped month.",
      "Buffer: a holding stays while it ranks within the top 6.",
      ROT_TIMING,
      ROT_YEARS,
    ],
    why: "Industry groups show momentum over several months (Moskowitz and Grinblatt 1999), so the strongest groups may keep leading for a while.",
    risks: "Sector bets can trail the market for years, and three funds make the book concentrated.",
  },
  portfolio_core: {
    summary: "Combines the records of Nasdaq-100 momentum, S&P 500 momentum and the yearly index ETF reversal, giving calmer parts more money.",
    steps: [
      "A part enters after 126 days of test returns.",
      "Weights are the inverse of each part's volatility over up to 252 days, set on the last trading day of each month from returns up to the day before and traded at that close.",
      "Fully invested, no borrowing. Moving money between parts costs 5 bp, and weights drift within the month.",
      "Each part trades as in its own record.",
    ],
    why: "Momentum and short-term reversal draw on different sources of return, so combining them may lower risk.",
    risks: "The parts and the weighting were chosen after their results were seen, so the combination is too optimistic. The two momentum parts move together.",
  },
  portfolio_multi: {
    summary: "Combines five records with monthly inverse-volatility weights. The pairs record barely moves, so it takes most of the money.",
    steps: [
      "Parts: Nasdaq-100 and S&P 500 momentum, the yearly index ETF reversal, the DAX opening range at futures costs and the cointegration pairs.",
      "Each enters after 126 days of test returns. Weights use up to 252 days of volatility, known the day before the month-end trade.",
      "Moving money between parts costs 5 bp.",
    ],
    why: "Return sources with different mechanisms can reduce risk when they do not move together.",
    risks: "The weighting makes this mainly a pairs book, the parts were picked after their results were seen, and the DAX part uses a broker quote.",
  },
  pairs_coint: {
    summary: "Each month, finds pairs of stocks or ETFs whose prices stayed tied together over the past year (cointegration), trades the gap when it stretches and exits when it closes.",
    steps: [
      "Candidates: S&P 500 members at each date plus theme ETFs, paired within sector or theme.",
      "Selection: Engle-Granger test on 12 months of log prices with a false-discovery filter; the gap must have a half-life of 2 to 40 days.",
      "Trading: enter at a z-score of 1.5 to 2.5, exit at or near the mean, or after twice the half-life. 10 to 40 slots. These are re-chosen every year from earlier years (recently: 2.5, 20 slots, exit at the mean).",
      "A new set starts each month and trades for six months; legs are sized by the hedge ratio. It decides on closing prices and trades at the next day's close.",
    ],
    why: "Securities with a shared driver can drift apart and converge (Gatev, Goetzmann and Rouwenhorst 2006), and cointegration separates a lasting link from mere correlation (Engle and Granger 1987).",
    risks: "Pairs can break for good. Delisted stocks are largely missing and borrowing shares is assumed to be free, both of which flatter the result.",
  },
  pairs_distance: {
    summary: "The distance rule of Gatev, Goetzmann and Rouwenhorst: pairs whose prices moved most closely over a year are traded when they drift apart.",
    steps: [
      "Candidates: the same stocks and ETFs, paired within sector or theme.",
      "Selection: prices set to 1 at the start of a 12-month window and ranked by the sum of squared differences; gaps too small to cover costs are dropped.",
      "Trading: enter at 2.5 standard deviations, exit within 0.5, 40 slots, equal dollars per leg, no time stop.",
      "A new set starts each month and trades for six months. It decides on closing prices and trades at the next day's close.",
    ],
    why: "Closely matched prices were found to revert (Gatev, Goetzmann and Rouwenhorst 2006), though the profit fell after 2002 (Do and Faff 2010).",
    risks: "Prices can drift apart for good, and borrowing shares is assumed to be free.",
  },
  pullback_stocks_st: {
    summary: "Buys strong large US stocks after a short pullback, once the 10-day EMA crosses back above the 20-day EMA, and exits fast when a trade does not work.",
    steps: [
      "Universe: S&P 500 members at each date, price at least $5, median daily dollar volume at least $10M.",
      "Leaders: the top 10% to 30% by nearness to the 52-week high, above their 200-day average.",
      "Pullback: a closing high at least 3 days old and a fall from it of at least 1.5 to 3 ATR, at most 8.",
      "Entry after the EMA cross, stop below the low of the pullback, out after 3 to 8 days if the trade is not working. The ranges above are re-chosen every year from earlier years.",
      "20 positions of 5%; unused money sits in SPY. Orders fill at the close of the next trading day.",
    ],
    why: "Short-term reversal (Jegadeesh 1990; Lehmann 1990) suggests a dip in a leader can be bought before the trend resumes.",
    risks: "A pullback can turn into a trend break, and most of the money sits in SPY, so the record mainly tests a small add-on to the index.",
  },
  qm_breakout: {
    summary: "Buys volatile US stocks that have run up and then break out above a tight pause.",
    steps: [
      "Universe: US common stocks with a price of at least $5, at least $5M traded a day and a wide daily range.",
      "Leaders: the top 2% by 1-, 3- or 6-month return. Setup: a 30% rise, then a pause near the high.",
      "Entry: a buy order above the pause's high, placed after the close; it can fill the next day. Stop at the previous day's low on the entry day, then at the entry day's low.",
      "0.5% of the account at risk per trade, at most 20% in one stock and 10 stocks. A third is sold on day 3; the rest on a close below a moving average.",
      "Some details (length and depth of the pause, the moving average) are re-chosen every year from earlier years.",
    ],
    why: "The rule follows Kristjan Kullamägi's swing setup; Han, Yang and Zhou (2013) suggest that moving-average timing pays mainly in volatile, smaller stocks.",
    risks: "The data holds almost no delisted stocks, so results are too good, and daily bars only approximate the entry during the day.",
  },
  qm_episodic_pivot: {
    summary: "Buys a US stock the day after it jumped at least 10% at the open on heavy volume, then trails a stop.",
    steps: [
      "Universe: US common stocks with a price of at least $5 and at least $20M traded a day.",
      "Signal: a jump of 10% or more on several times the average volume, without a large rise before it.",
      "Entry: at the close of the next trading day, with the stop at the jump day's low.",
      "0.5% at risk per trade, at most 20% in one stock and 10 stocks. Exit on a close below a moving average, filled at the next open.",
      "The volume level, the earlier rise allowed and the moving average are re-chosen every year from earlier years.",
    ],
    why: "A practitioner rule after Kullamägi's episodic pivot; the research cites no paper for it.",
    risks: "Jumps often fade, small stocks are costly to trade, and missing delisted stocks flatter the buying side.",
  },
  qm_parabolic_short: {
    summary: "Sells short a US stock after a very steep rise, once it has its first down day.",
    steps: [
      "Universe: US common stocks with the same price and volume filters.",
      "Setup: a steep rise within 20 days (about 50% for large names, about 300% for small ones) with several up days in a row. The exact levels are re-chosen every year.",
      "Entry: sold short at the close of the trading day after the first down day, stop at the signal day's high.",
      "Covers at the 10-day average. Borrowing the shares is charged at 30% a year.",
    ],
    why: "Stocks far above their trend often reverse sharply; the rule follows a practitioner setup and cites no paper.",
    risks: "A squeeze can extend the run, and whether shares can be borrowed, and at what fee, is unknown.",
  },
  resid_reversal_sp500: {
    summary: "Buys S&P 500 stocks that fell unusually far after removing market and sector moves, and sells short those that rose unusually far.",
    steps: [
      "Universe: S&P 500 members at each date, price above $5, median daily dollar volume above $20M.",
      "Signal: the part of the last 5 days' return that the market and the sector ETF do not explain, relative to its usual size.",
      "Five overlapping groups, long the lowest tenth and short the highest, half the capital per side. A large overnight gap blocks a new entry, standing in for an earnings calendar.",
      "It reads prices up to a day's close and trades at the next day's close.",
    ],
    why: "Moves that the market and sector do not explain are more likely forced trading than news, so they tend to revert (Blitz et al. 2013; Dai et al. 2024).",
    risks: "Trading is frequent, real news can drive the move, and delisted losers are missing from the data.",
  },
  swing_ndx100: {
    summary: "Buys strong Nasdaq-100 members after an unusual one-day jump, with a buy order above the jump day's high, and holds mostly cash between setups.",
    steps: [
      "Universe: Nasdaq-100 members at each date, price at least $5, at least $20M traded a day.",
      "Leaders: the top 10% by momentum, in a rising trend and ahead of the index.",
      "Setup: a gap up of at least 3% on three times the usual volume; a buy order above that day's high stays for 3 days.",
      "Stop: at most 2.5 ATR below the fill; out on day 8 if the trade is not working; then a trailing stop 3 ATR under the highest close. At most 120 days.",
      "These are the settings used since 2022; earlier test years used settings chosen from earlier data.",
    ],
    why: "Momentum in stocks that keep rising after a jump (Jegadeesh and Titman 1993 for the ranking). The setup follows trading practice and has no paper of its own.",
    risks: "Stocks that left the market are largely missing, daily bars miss the path after a fill, and the book is far behind the index because it is mostly in cash.",
  },
  swing_sp500: {
    summary: "The same buy-stop rules as the Nasdaq-100 version, on S&P 500 leaders. The book is mostly in cash.",
    steps: [
      "Universe: S&P 500 members at each date, price at least $5, at least $20M traded a day.",
      "Leaders: the top 10% by momentum, in a rising trend and ahead of the index.",
      "Setup: a gap up of at least 3% on three times the usual volume; a buy order above that day's high stays for 3 days.",
      "Stop: at most 2.5 ATR below the fill; out on day 5 if the trade is not working; then a trailing stop 3 ATR under the highest close. At most 120 days.",
      "These are the settings used since 2022; earlier test years used settings chosen from earlier data.",
    ],
    why: "The same reasons as the Nasdaq-100 version: momentum after jumps (Jegadeesh and Titman 1993 for the ranking).",
    risks: "Stocks that left the market are largely missing, and the mostly-cash book trails the index by construction.",
  },
  open_us_orb: {
    summary: "Trades QQQ at most once a day, after watching the first minutes: it follows the opening move or a break out of its range, and is out by the close.",
    steps: [
      "Instrument: QQQ, one position without leverage, 1-minute bars of the regular session.",
      "Range: the high and low of the first 5, 15, 30 or 60 minutes after the 09:30 New York open.",
      "Entry, stop and exit (at a target, a trailing stop or the close) are re-chosen every year from earlier years.",
      "Costs are about 3 cents a share for the round trip.",
    ],
    why: "The rule starts from the opening range studies of Zarattini and Aziz (2023) and Zarattini, Barbon and Aziz (2024).",
    risks: "Costs are a large share of the risk on tight stops, the bars are trade prices rather than quotes, and two settings were added after a first look.",
  },
  open_eu_orb: {
    summary: "Trades the DAX at most once a day, after watching the first minutes: it follows the opening move or a break out of its range, and is out by the close.",
    steps: [
      "Instrument: a broker's DAX quote (^GDAXI), one position without leverage.",
      "Range: the first 5, 15, 30 or 60 minutes after the 09:00 Berlin open.",
      "Entry, stop and exit are re-chosen every year from earlier years.",
      "Costs: a 1.5-point spread and 0.5 to 1 point of slippage each way, about 3 points for the round trip.",
    ],
    why: "The same opening range rule as the US record, applied to the DAX (Zarattini and Aziz 2023).",
    risks: "It is a broker quote, not the exchange index or the future, and the result depends on the cost assumption.",
  },
  orb_dax_futures: {
    summary: "The DAX opening range rule with the lower costs of a small DAX future instead of the broker quote.",
    steps: [
      "Data and rule: the same DAX quote and the same choices as the DAX record, re-chosen every year from earlier years.",
      "Costs: a 1-point spread and 0.25 points of commission each way, no other slippage.",
    ],
    why: "It checks whether a cheaper instrument changes the result.",
    risks: "Futures prices are not in the data, the lower cost level was tried after the higher-cost result was known, and the costs are unverified.",
  },
};

// VIX research (docs/research/vix-plan.md, docs/research/vix-results.md). Standalone S&P 500 / cash
// rules and overlays on six existing strategies, traded one day after the signal.
Object.assign(NOTES, {
  vix_term_regime: {
    summary: "Holds SPY while the one-month VIX is low enough against the three-month VIX, otherwise cash.",
    steps: [
      "Signal: the ratio VIX / VIX3M of the previous day. The limit (0.95, 1.00 or 1.05) is re-chosen every year from earlier years.",
      "In SPY when the ratio is at or below the limit, otherwise cash earning T-bills. Traded at the close, one day after the signal.",
      "Costs: 5 bp on SPY and 1 bp on the cash leg each way. Data from mid-2006, when VIX3M starts.",
    ],
    why: "A VIX above its three-month level has marked stress that tends to last for days to weeks.",
    risks: "It flips often around the limit, and a slow decline such as 2022 gives little warning.",
  },
  vix_spike_spy: {
    summary: "Buys SPY for a few days after the VIX reaches an extreme level for the last two years, otherwise holds cash.",
    steps: [
      "Event: the VIX of the previous day is at or above the 90th, 95th or 97.5th percentile of the last 504 days.",
      "Holds SPY for 5, 10 or 21 trading days (a new event restarts the count), otherwise cash earning T-bills.",
      "Level and holding time are re-chosen every year from earlier years. Traded at the close, one day after the signal.",
    ],
    why: "Very high implied volatility has often been followed by positive short-term equity returns (Copeland and Copeland 1999; Giot).",
    risks: "Only a handful of separate episodes, mostly crises, and the market is often still falling in the first days.",
  },
  vix_vrp_spy: {
    summary: "Holds SPY for a month when option prices (VIX) stand well above recent market swings, otherwise cash.",
    steps: [
      "Month-end signal: VIX squared, per day, minus the average squared daily SPY return over 21 or 63 days.",
      "In SPY next month if that gap is high against its own history, otherwise cash earning T-bills.",
      "The window and the level are re-chosen every year from earlier years. The signal uses data up to the previous day.",
    ],
    why: "The variance risk premium predicts equity returns over quarters (Bollerslev, Tauchen and Zhou 2009).",
    risks: "Daily returns are a rough measure of swings, there are few monthly observations, and the effect is weak.",
  },
});

const SECTOR_COMMON = "Universe: S&P 500 members at each date, price above $5 and median daily dollar volume above $20M; a sector needs at least 15 such names. Sector labels are today's.";
const SECTOR_TIMING = "Signals use prices up to one day's close; orders fill at the next day's close. Costs are 5 bp each way, plus 0.5% a year on short positions. Settings shown are those used since 2022; each earlier test year used settings chosen from earlier years.";
Object.assign(NOTES, {
  sector_rel_resid_mom: {
    summary: "Holds S&P 500 stocks that beat the typical stock of their own sector over the past year by a wide margin.",
    steps: [
      SECTOR_COMMON,
      "Signal at month end: the return from 12 months to 1 month ago minus the sector median, divided by how much the stock usually differs from its sector (z).",
      "Enter when z is at or above 0.75 and leave when it falls below 0. Equal weights, at most 5% per name, the rest in cash.",
      SECTOR_TIMING,
    ],
    why: "Blitz, Huij and Martens (2011) find that momentum measured on residual returns has far less factor exposure than plain momentum. Here the sector median replaces their factor model.",
    risks: "It behaves like the S&P 500 with a momentum tilt: it trailed SPY before 2022 and did not reliably beat plain momentum. It only buys, so it falls with the market.",
  },
  sector_rel_high_leaders: {
    summary: "Holds, in every sector, the stocks closest to their 52-week high compared with their sector peers.",
    steps: [
      SECTOR_COMMON,
      "Signal at month end: price divided by its 52-week high, minus the sector median of the same ratio.",
      "Buys the top 20% of each sector if the price is within 10% of its high; keeps a name while it is in the top 40% and within 20% of its high.",
      "Equal capital per sector; a sector without a qualifying name stays in cash. " + SECTOR_TIMING,
    ],
    why: "George and Hwang (2004) find that nearness to the 52-week high predicts returns, which they explain by investors anchoring on the high.",
    risks: "Almost all of the return is market exposure: with a hedge against the market next to nothing is left. It trailed SPY.",
  },
  sector_rel_reversal_monthly: {
    summary: "Buys the stocks that lagged their sector most over the last month and sells short those that led it most.",
    steps: [
      SECTOR_COMMON,
      "Signal at month end: 21-day return minus the sector median.",
      "Long the lowest 10% and short the highest 10% in each sector, half of the capital per side; a name is kept while it stays in the extreme 20%.",
      SECTOR_TIMING,
    ],
    why: "Short-term reversal is stronger when returns are measured against industry peers (Hameed and Mian 2015).",
    risks: "It lost even before trading costs, and it trades a lot. Shorting single stocks needs borrowed shares that may not be available.",
  },
  sector_rel_reversal_event: {
    summary: "Buys a stock after an unusually sharp 10-day fall against its sector and sells the sector ETF short for the same amount, until the gap closes or 10 days pass.",
    steps: [
      SECTOR_COMMON,
      "Signal: 10-day return minus the sector median, in units of the stock's own volatility. Buys at -2.5 or lower.",
      "No entry when the whole sector has crashed or right after a large overnight gap, which usually means news.",
      "Exit when the gap is back above -0.25 or after 10 trading days; 1% of capital per position, at most 40 positions. " + SECTOR_TIMING,
    ],
    why: "A sharp fall that peers do not share can be selling pressure rather than news, and then tends to reverse.",
    risks: "Before costs there was next to nothing above T-bills. Most of the money sits in cash, and many sharp falls are news that does not reverse.",
  },
  sector_rel_reversal_conditioned: {
    summary: "The monthly reversal against the sector, limited to a subset of stocks chosen by a second condition.",
    steps: [
      SECTOR_COMMON,
      "Only some names qualify: in the test years up to 2021 those swinging more than their sector peers, with the settings used since 2022 those trading less than their peers.",
      "Signal at month end: 21-day return minus the sector median. Long the lowest 20%, short the highest 20% of the qualifying names in each sector.",
      SECTOR_TIMING,
    ],
    why: "Published work finds stronger reversal in stocks that swing more or trade less (Dai et al. 2024).",
    risks: "Costs eat the little there is before costs, and less traded names cost more in reality.",
  },
  short_term_mix: {
    summary: "S&P 500 stocks ranked on one score of four short-term signals, bought in the top tenth and held until they leave the top half.",
    steps: [
      "Each month end: rank on one-month reversal against the industry (results days taken out), the industry's last month, the same calendar month of past years, and low own risk.",
      "Buy the top tenth of the average rank; keep a stock while it stays in the top half.",
      "Equal weights, filled at the next close and reset each month; 5 bp a side.",
      "Compared with the equal weight of all eligible stocks, SPY, each signal alone and a book replaced in full each month.",
      "The parts are also read on published portfolios, US and other developed markets.",
      "Full result: docs/research/next-level/results/short_term_mix/RESULT.md.",
    ],
    why: "Small, nearly unrelated short-term signals can add up, and a holding band saves trading (Blitz, Hanauer and others).",
    risks: "Much trading around calm stocks without a shown ranking among large US stocks. The published result is long and short together, on a wider world universe. Not a blind test.",
  },
});

const OVERLAY_NOTES = {
  o1: ["term structure", "Cuts the share held to 0% or 50% while VIX / VIX3M is above a limit (0.95, 1.00 or 1.05), back to full once it is 0.03 below it."],
  o2: ["VIX percentile", "Halves the share held while the VIX is at or above the 80th, 90th or 95th percentile of its last 252 or 756 days."],
  o3: ["volatility targeting", "Scales the share held by a target divided by the strategy's recent volatility (21, 42 or 63 days), never above 1; the target is the middle value of that volatility so far."],
};
const BASE_NAME = {
  mom_rot_ndx100: "Nasdaq-100 momentum rotation", mom_rot_sp500: "S&P 500 momentum rotation", mom_rot_sectors: "sector rotation",
  dual_momentum_etf: "dual momentum", meanrev_etf_opt: "the yearly index ETF reversal", portfolio_core: "the core book",
};
for (const base of Object.keys(BASE_NAME)) {
  for (const [k, [label, rule]] of Object.entries(OVERLAY_NOTES)) {
    NOTES[`${base}__ov_${k}`] = {
      summary: `Test of a VIX or volatility overlay (${label}) on ${BASE_NAME[base]}. ${rule} Money not used earns T-bills.`,
      steps: [
        "The share is decided from data up to the previous day, traded at the close, and applied to the strategy's daily return.",
        "Costs: the strategy's own costs in proportion, plus 5 bp on every change of the share.",
        "One setting for all six strategies, chosen each year from earlier years on five of them (the index ETF reversal was left out of the choice).",
        "Judged against the unchanged strategy on the same days.",
      ],
      why: "Holding less when volatility is high can limit the falls of momentum strategies (Barroso and Santa-Clara 2015; Daniel and Moskowitz 2016).",
      risks: "Volatility management often does not pay for itself on new data (Cederburg et al. 2020): missed rebounds and switching costs can outweigh the smaller falls. This is a test and is not applied to the strategy.",
    };
  }
}
