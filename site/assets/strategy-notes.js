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
