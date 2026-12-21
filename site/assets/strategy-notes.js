// Plain-English notes for the Method tab, one per research record (file name in data/lab/<id>.json).
// Sources: each record's meta and snapshot meta.json, docs/STRATEGIES.md, config/strategies.yaml,
// config/research/*.yaml and the strategy modules. Parameters are quoted as the record uses them.
export const NOTES = {
  dual_momentum_etf: {
    summary: "Holds one of two global equity ETFs, or the bond ETF AGG when no equity ETF is beating T-bills. The choice uses a volatility-adjusted 12-month return.",
    steps: [
      "Universe: SPY and EFA, with AGG as the defensive slot.",
      "Signal: volatility-adjusted 12-month return (252-day lookback, 63-day volatility window).",
      "Absolute momentum: the chosen ETF must beat T-bills over 126 days, otherwise the slot goes to AGG.",
      "Holds the top 1, rebalanced monthly. Weights are set at the close of day t and earn from t+1.",
    ],
    why: "Antonacci's dual momentum argues that trends in broad equity markets persist, and that a switch to bonds cuts exposure after a trend breaks (Antonacci 2014).",
    risks: "One or two ETFs concentrate the risk, and the switch whipsaws near trend changes; in the tests its benefit was lower drawdowns, not higher return.",
  },
  meanrev_etf_book: {
    summary: "Buys 20 liquid equity ETFs after a weak close (internal bar strength below 0.2) and sells at the next close unless the signal fires again, sizing each to equal risk.",
    steps: [
      "Universe: SPY, QQQ, IWM, DIA, nine sector ETFs and seven country ETFs.",
      "Signal: IBS = (close - low) / (high - low) below 0.2 at the close of day t.",
      "Sizing: 0.25% of NAV in daily volatility per signal, using 60-day volatility; at most 0.5 per ETF and gross at most 1.",
      "Exit at the next close unless IBS is again below 0.2. Costs are 2 bp per side, 4 bp for the less liquid ETFs.",
    ],
    why: "Index returns have been negatively autocorrelated since about 2000, which Baltussen, van Bekkum and Da (2019) link to the growth of indexing.",
    risks: "Costs and frequent trading take much of the small edge; buying weakness mostly earns equity beta on volatile days.",
  },
  meanrev_etf_fresh: {
    summary: "The unchanged IBS rule from the index-ETF book, applied to 22 ETFs it was never fitted to: sector, country, bond and commodity ETFs.",
    steps: [
      "Universe: nine SPDR sector ETFs, seven country ETFs, and TLT, IEF, LQD, HYG, GLD and SLV, each with an equal slot.",
      "Signal and exit: IBS below 0.2 at the close of day t, exit at the next close unless it fires again.",
      "Costs are 2 bp per side, and 4 bp for the five least liquid ETFs.",
      "The pass criteria were fixed before the run.",
    ],
    why: "It is the same index-return reversal idea as the original four ETFs (Baltussen, van Bekkum and Da 2019), tested on instruments the rule was not built on.",
    risks: "The effect is absent in bonds and gold and fades in the second half; the years are the same as the development sample.",
  },
  meanrev_etf_opt: {
    summary: "The IBS reversal on SPY, QQQ, IWM and DIA, with the entry threshold, exit rule and market filter chosen each year from 60 variants using earlier years only.",
    steps: [
      "Universe: SPY, QQQ, IWM and DIA, each with an equal 1/4 slot.",
      "Entry: IBS below 0.10, 0.15, 0.20, 0.25 or 0.30.",
      "Exit: next close, close above prior high, IBS above 0.5, or up to 3 days. Filter: none, SPY above 200-day average, or VIX above 1-year median.",
      "Walk-forward with 1-year test folds and plateau choice; a switch between variants costs 4 bp per unit of gross.",
    ],
    why: "The reversal effect is the same as in the fixed rule; the walk-forward step tests whether a rule chosen on past data works on years it has not seen.",
    risks: "The same four ETFs were used throughout, so results are optimistic; the exit rule does most of the work.",
  },
  meanrev_index_etf: {
    summary: "Buys SPY, QQQ, IWM or DIA after a sharp 2-day RSI dip in an uptrend, and sells when the close is back above its 5-day average.",
    steps: [
      "Universe: the four index ETFs, equal 1/4 slots, gross at most 1.",
      "Entry: Wilder RSI(2) below 10, with the close above its 200-day average.",
      "Exit: the close is above its 5-day average.",
      "Decided at the close of day t and held over t+1. This is the variant the daily site runs. Costs are 2 bp per side, 4 bp for IWM.",
    ],
    why: "Short dips in an index that is still in an uptrend tend to revert, a pattern Connors and Alvarez (2009) describe in a practitioner book.",
    risks: "A trend break turns a dip into a longer fall, and much of the return is the equity premium earned on volatile days.",
  },
  mom_rot_ndx100: {
    summary: "Holds the five Nasdaq-100 members with the best 6-month return, skipping the last month, rebalanced monthly. It uses each date's real membership, not today's list.",
    steps: [
      "Universe: members on each date from 1 February 2007, counting only names with a price that day.",
      "Signal: 6-month return skipping the last month (126-day lookback, 21-day skip), ranked among members.",
      "Holds the top 5 with equal weights, no rank buffer and no trend or volatility overlay.",
      "Weights are set at the close of day t and earn from t+1. Costs are 5 bp per unit of turnover.",
    ],
    why: "Past winners tend to keep outperforming for several months (Jegadeesh and Titman 1993), and the 52-week high is a related signal (George and Hwang 2004).",
    risks: "Momentum crashes when past winners reverse sharply (Daniel and Moskowitz 2016), and five names make the book concentrated.",
  },
  mom_rot_sp500: {
    summary: "Holds the five S&P 500 members with the best 6-month return, skipping the last month, weighted by inverse volatility and rebalanced monthly, using each date's real membership.",
    steps: [
      "Universe: S&P 500 members on each date, counting only names with a price in the store.",
      "Signal: 6-month return skipping the last month (126-day lookback, 21-day skip).",
      "Holds the top 5 weighted by inverse volatility (calmer names get more; one name can reach about 40%), with no rank buffer and no trend or volatility overlay.",
      "Weights are set at the close of day t and earn from t+1. Costs are 5 bp per unit of turnover.",
    ],
    why: "It is the same cross-sectional momentum effect as the Nasdaq-100 version (Jegadeesh and Titman 1993), on a broader universe.",
    risks: "Momentum crashes, and delisted stocks are missing: membership coverage was about 47% in 2000 and 62% in 2008, so the early years are flattered.",
  },
  mom_rot_sectors: {
    summary: "Holds the top 3 SPDR sector and industry ETFs by 6-month return, equal weighted, and keeps a holding while it ranks in the top 6. Rebalanced monthly.",
    steps: [
      "Universe: the SPDR sector and industry ETFs listed in config/data.yaml, once they have history.",
      "Signal: 6-month total return with no skipped month (126-day lookback).",
      "Buffer 2N: a holding stays while it ranks within the top 6.",
      "Weights are set at the close of day t and earn from t+1. Costs are 5 bp per unit of turnover.",
    ],
    why: "Industry groups show momentum that persists over several months (Moskowitz and Grinblatt 1999), so the strongest groups may keep leading for a while.",
    risks: "Sector bets can lag the market for years, and a few industry ETFs drive most of the gains.",
  },
  portfolio_core: {
    summary: "Combines the Nasdaq-100 momentum, S&P 500 momentum and index-ETF reversal records, weighted by inverse volatility so the calmer component gets more capital.",
    steps: [
      "Components enter after 126 days of out-of-sample returns.",
      "Weights are the inverse of each component's trailing 252-day volatility, set at each month end.",
      "Unlevered and fully allocated; changes between components cost 5 bp per unit of weight traded.",
      "Weights take effect the next day and drift between month ends.",
    ],
    why: "Momentum rotation and short-term reversal draw on different sources of return, so combining them may lower risk for a similar return.",
    risks: "The components were picked after their results were seen, so the combination is optimistic, and the holdout was already read by each of them.",
  },
  portfolio_multi: {
    summary: "Combines five out-of-sample research records with monthly inverse-volatility weights. The pairs stream has very low volatility, so it takes most of the weight.",
    steps: [
      "Components: Nasdaq-100 and S&P 500 momentum, index-ETF reversal, the DAX opening range and cointegration pairs.",
      "Each enters after 126 out-of-sample days; weights use trailing 252-day volatility at month end.",
      "Weights take effect the next day; changes between components cost 5 bp per unit traded.",
    ],
    why: "Return sources that come from different mechanisms can reduce risk when their results are not closely correlated.",
    risks: "Inverse-volatility weights make the book mainly a pairs book, selection bias and survivorship are inherited, and the DAX leg is a CFD quote.",
  },
  pairs_coint: {
    summary: "Each month, finds stock and ETF pairs whose log prices were cointegrated over the past year, trades the spread when it stretches, and exits at the mean.",
    steps: [
      "Candidates: point-in-time S&P 500 members and curated ETFs, paired within sector or theme.",
      "Selection: Engle-Granger test on 12 months of log prices, 10% Benjamini-Hochberg FDR, half-life 2 to 40 days.",
      "Trading: enter at a z-score of 2.5, exit at the mean, with a time stop as a multiple of the half-life.",
      "Sizing: 40 equal slots, legs sized 1:beta, gross at most 2; each portfolio trades for six months.",
    ],
    why: "Securities with a shared driver can drift apart and converge (Gatev, Goetzmann and Rouwenhorst 2006), and the cointegration test separates a long-run link from correlation (Engle and Granger 1987).",
    risks: "Pairs can break for good after a merger or a business change, and missing delisted stocks likely flatter the results.",
  },
  pairs_distance: {
    summary: "The distance baseline from Gatev, Goetzmann and Rouwenhorst: pairs whose normalised prices moved most closely in the formation year are traded when they diverge.",
    steps: [
      "Candidates: the same universe, paired within sector or theme groups.",
      "Selection: prices normalised to 1 over a 12-month formation window; pairs ranked by the sum of squared deviations.",
      "Trading: enter at 2.5 standard deviations, exit within a band of 0.5.",
      "Sizing: 20 slots, equal dollars per leg, gross at most 2.",
    ],
    why: "Closely matched prices were found to revert (Gatev, Goetzmann and Rouwenhorst 2006), though the profit fell after 2002 (Do and Faff 2010).",
    risks: "Prices can diverge for good, and close pairs are often ETF clones whose small spreads are swamped by costs.",
  },
  pullback_stocks_st: {
    summary: "Buys strong large caps after a short pullback, on a 10-day EMA crossing above the 20-day EMA, and exits fast when a trade does not work.",
    steps: [
      "Universe: S&P 500 members on each date, raw close at least $5, 50-day median dollar volume at least $10M.",
      "Leaders: top 20% by nearness to the 52-week high, and above their 200-day average.",
      "Pullback: a closing high at least 3 days old, a correction of 2 to 8 ATR.",
      "Trigger: 10-day EMA crosses above 20-day EMA; stop below the correction low; a trade not working after 5 days is closed.",
      "Portfolio: 20 slots of 5%, unused slots in SPY, filled at the next close.",
    ],
    why: "Short-term reversal (Jegadeesh 1990; Lehmann 1990) suggests a dip in a leader can be bought before the trend resumes.",
    risks: "A pullback can become a trend break, and the held-out years had a negative active return.",
  },
  qm_breakout: {
    summary: "Buys volatile US stocks that have run up and break above a tight consolidation, with a stop at the low of the entry day.",
    steps: [
      "Universe: US common stocks with price, dollar-volume and daily-range filters.",
      "Leaders: top 2% by 1-, 3- or 6-month return.",
      "Setup: a 30% move above the 63-day low, then a base of 10 or more days near the high.",
      "Entry: buy-stop above the base high; stop at the entry day's low; 0.5% risk, 20% position cap. Exit: a third sold on day 3, stop to break-even, then a close below the 10-day average.",
    ],
    why: "The rule follows Kristjan Kullamägi's practitioner swing setup; Han, Yang and Zhou (2013) suggest moving-average timing pays mainly in volatile, smaller stocks.",
    risks: "No delisted stocks in the data, so the long result is an upper bound; daily bars approximate intraday entries.",
  },
  qm_episodic_pivot: {
    summary: "Buys a US stock at the close of a day it gaps up at least 10% on heavy volume after a quiet prior period, then trails a stop.",
    steps: [
      "Universe: as in the breakout test, with a 50-day dollar volume of at least $20M.",
      "Trigger: a gap of 10% or more on 3 times the average volume, after at most a 30% rise over 126 days.",
      "Entry: the gap day's close; stop at the day's low, at least 0.25 ADR away.",
      "Sizing: 0.5% risk, 20% position cap, at most 10 positions, no partial sale. Exit on a close below the 10-day average, filled at the next open.",
    ],
    why: "The setup is a practitioner rule based on Kullamägi's episodic pivot, and the research cites no paper for it.",
    risks: "Gaps often fade, small caps carry liquidity and borrow limits, and survivorship flatters the long side.",
  },
  qm_parabolic_short: {
    summary: "Shorts volatile US stocks after a parabolic run-up, at the close of the first down day, and covers at the 10-day average.",
    steps: [
      "Universe: US common stocks with the same price and dollar-volume filters.",
      "Setup: a 50% rise (or 300% from the 20-day low for smaller names), with 3 or more up closes in a row.",
      "Entry: short at the close of the first down day; stop at that day's high.",
      "Exit: cover with a limit at the 10-day average; borrow is charged at 30% a year in the base case.",
    ],
    why: "Stocks far above their trend often reverse sharply; the rule follows a practitioner setup and cites no paper.",
    risks: "A squeeze can extend the run, and borrow may be unavailable for the hardest names, which the model does not capture.",
  },
  resid_reversal_sp500: {
    summary: "Each week, buys S&P 500 stocks that fell unusually far after removing market and sector moves, and shorts the unusually high ones.",
    steps: [
      "Universe: point-in-time S&P 500 members, raw close above $5, 60-day median dollar volume above $20M.",
      "Sector: the SPDR sector ETF with the best 252-day fit, re-chosen monthly.",
      "Signal: the sum of the last 5 residuals divided by their 60-day standard deviation.",
      "Portfolio: five overlapping tranches, long the bottom decile and short the top, 0.5 gross per side; gap screen as an earnings proxy.",
    ],
    why: "Moves that the market and sector do not explain are more likely liquidity shocks than news, so they tend to revert (Blitz et al. 2013; Dai et al. 2024).",
    risks: "Real news can drive the residual move, the gap screen is a crude earnings proxy, and delisted losers are missing from the store.",
  },
  swing_ndx100: {
    summary: "Trades breakouts and gap continuations in strong large Nasdaq-100 members, entered with stop orders, and holds mostly cash between setups.",
    steps: [
      "Universe: Nasdaq-100 members on each date, raw close at least $5, 50-day dollar volume at least $20M.",
      "Leaders: top 10% by momentum and 52-week-high rank, above a rising 50-day average.",
      "Setup: S4, a gap of 3% and 1.5 ATR on 3 times average volume; buy-stop above the gap-day high for 3 days.",
      "Stop: the higher of the setup low and 2.5 ATR below the fill; exit on day 8 if not up 0.5R; 120-day backstop.",
    ],
    why: "Momentum in stocks that keep rising after gaps and breakouts (Jegadeesh and Titman 1993 for the ranking). The setups follow trading practice and have no separate paper.",
    risks: "Survivorship flatters results before 2010, daily bars miss the path after a fill, and the book lagged the index.",
  },
  swing_sp500: {
    summary: "The same stop-order swing rules as the Nasdaq-100 version, on S&P 500 leaders, with the S&P 500 as benchmark. The book is mostly in cash.",
    steps: [
      "Universe: S&P 500 members on each date, raw close at least $5, 50-day dollar volume at least $20M.",
      "Leaders: top 10% by momentum and 52-week-high rank, above a rising 50-day average.",
      "Setup: S4, a gap of 3% and 1.5 ATR on 3 times average volume; buy-stop above the gap-day high for 3 days.",
      "Stop: the higher of the setup low and 2.5 ATR below the fill; exit on day 5 if not up 0.5R; trail by chandelier or 20-day EMA.",
    ],
    why: "The reasons match the Nasdaq-100 version: momentum after gaps and breakouts (Jegadeesh and Titman 1993 for the ranking).",
    risks: "Survivorship flatters pre-2010 results, and the mostly-cash book lags the index on return by construction.",
  },
  open_us_orb: {
    summary: "Trades QQQ once a day: after the first 5-minute range, it buys a break above the high or sells a break below the low, and exits by the close.",
    steps: [
      "Instrument: QQQ, one unlevered position, using 1-minute regular-session bars.",
      "Range: the high and low of the first 5 minutes after the 09:30 New York open; the candle sets the bias.",
      "Entry: stop order at the range high (long) or low (short); stop 0.1 times 14-day ATR from fill.",
      "Exit at the end of the day or at the stop. Costs are about $0.03 per share round trip.",
    ],
    why: "The rule replicates Zarattini and Aziz (2023), with the follow-up by Zarattini, Barbon and Aziz (2024).",
    risks: "Costs are a large share of the risk on tight stops, the bars are trade prints rather than quotes, and the closing auction is missing.",
  },
  open_eu_orb: {
    summary: "Trades the DAX once a day: after the first 15-minute range, it buys a break above the high or sells a break below the low, and exits by the close.",
    steps: [
      "Instrument: the DAX CFD quote (^GDAXI), one unlevered position.",
      "Range: the high and low of the first 15 minutes after the 09:00 Berlin open; the candle sets the bias.",
      "Entry: stop order at the range high or low; stop 0.1 times the 14-day ATR from the fill.",
      "Costs: a 1.5-point spread and 0.5 to 1 point of slippage, about 3 points round trip.",
    ],
    why: "It is the same opening range rule as the US record, applied to the DAX, with the same literature basis (Zarattini and Aziz 2023).",
    risks: "It is a CFD quote, not the Xetra index or the future, and the result depends on the cost assumption.",
  },
  orb_dax_futures: {
    summary: "The DAX opening range rule re-costed as a Mini-DAX future instead of the CFD, to test whether the result depends on the higher CFD cost. No new search was run.",
    steps: [
      "Data and rule: the same DAX quote, 15-minute range and break entry as the CFD record.",
      "Headline costs: a 1-point spread and a 0.25-point commission per side, with no market slippage.",
      "A stop slippage variant adds 0.5 points; the CFD costs are shown for comparison.",
      "Sizing and walk-forward are unchanged.",
    ],
    why: "The economic idea is the DAX opening breakout; this record only checks whether a cheaper instrument changes the result.",
    risks: "Futures prices are not in the store, so the basis, the roll and the future's own session are not modelled, and the costs are unverified.",
  },
};

// VIX research of 21 Dec 2026 (docs/research/vix-plan.md, results in docs/research/vix-results.md).
// Standalone S&P 500 / cash rules and overlays on six existing strategies. Lag 1 throughout: the
// weight decided at the close of t uses SPY, VIX and VIX3M through t-1.
Object.assign(NOTES, {
  vix_term_regime: {
    summary: "Holds SPY while the VIX is not above its three-month counterpart (VIX/VIX3M at or below a threshold), otherwise cash (BIL).",
    steps: [
      "Signal: ratio VIX/VIX3M of the previous day; threshold chosen each year from 0.95, 1.00 and 1.05 using earlier years only.",
      "Long SPY when the ratio is at or below the threshold, otherwise BIL; the weight is set at the close of t from data through t-1 and earns from t+1.",
      "Costs: 5 bp per side on SPY and 1 bp on BIL; data from 2006-07 (when VIX3M starts).",
      "Compared with SPY and with a constant SPY/cash blend that has the same average exposure.",
    ],
    why: "A VIX above its three-month level (backwardation) has historically marked stress that tends to persist for days to weeks.",
    risks: "The cash index ratio is not a futures basis, whipsaws around the threshold, and a slow grind lower (2022) gives little warning.",
  },
  vix_spike_spy: {
    summary: "Buys SPY for 5 to 21 days after the VIX reaches an extreme percentile of its last two years, otherwise holds cash.",
    steps: [
      "Event: VIX of the previous day at or above the 90th, 95th or 97.5th percentile of its trailing 504 days.",
      "Hold SPY for 5, 10 or 21 trading days after the event (a new event restarts the clock), otherwise BIL.",
      "Parameters chosen each year by walk-forward from earlier years; weights set at the close of t and earn from t+1.",
      "Judged by Sharpe and by return per unit of exposure against a matched-exposure SPY/cash blend; a bootstrap over episodes is reported next to the daily one.",
    ],
    why: "Very high implied volatility has often been followed by positive short-horizon equity returns (Copeland and Copeland 1999; Giot).",
    risks: "Only about 15 independent episodes, mostly crises; the market is often still falling in the first days after a spike.",
  },
  vix_vrp_spy: {
    summary: "Holds SPY for a month when the variance risk premium (squared VIX minus recent realised variance) is high relative to its own history, otherwise cash.",
    steps: [
      "Month-end signal: VIX squared over 252 minus the mean squared daily SPY return over 21 or 63 days.",
      "Hold SPY next month if the expanding-window percentile of that premium is at or above 0.33 or 0.5, otherwise BIL.",
      "Parameters chosen each year by walk-forward; the signal uses data through t-1 and earns from t+1.",
      "Judged against SPY and a matched-exposure SPY/cash blend.",
    ],
    why: "The variance risk premium predicts equity returns at quarterly horizons (Bollerslev, Tauchen and Zhou 2009).",
    risks: "Daily-return realised variance is a rough proxy, there are about 190 monthly observations, and the effect is weak out of sample.",
  },
});

const SECTOR_COMMON = "Universe: S&P 500 members as of each date, price above $5 and 60-day median dollar volume above $20M; a sector needs at least 15 such names. Sector labels are today's.";
const SECTOR_TIMING = "Signals use data through the close of t-1, orders fill at the close of t, and the position earns from t+1. Costs are 5 bp per side, plus 50 bp a year on shorts. The parameters shown are the frozen choice; the unseen years use the choice made each year from earlier data.";
Object.assign(NOTES, {
  sector_rel_resid_mom: {
    summary: "Holds S&P 500 stocks that have beaten the median stock of their own sector over the past year by a wide margin relative to how much they normally differ from it.",
    steps: [
      SECTOR_COMMON,
      "Signal at month end: return from 12 months to 1 month ago minus the sector median, divided by the stock's tracking difference to its sector over the same days (z).",
      "Enter when z is at or above 0.75 and leave when z falls below 0. Equal weights, at most 5% per name, the rest in cash.",
      SECTOR_TIMING,
    ],
    why: "Blitz, Huij and Martens (2011) find that momentum measured on residual returns has far less factor exposure than plain momentum. Here the sector median replaces their factor model.",
    risks: "It behaves like the S&P 500 with a momentum tilt: Sharpe 0.91 against 1.00 for SPY in 2013-2021, and no reliable gain over plain momentum. It is long only, so it falls with the market.",
  },
  sector_rel_high_leaders: {
    summary: "Holds, in every sector, the stocks closest to their 52-week high compared with their sector peers.",
    steps: [
      SECTOR_COMMON,
      "Signal at month end: price divided by its 52-week high, minus the sector median of the same ratio.",
      "Buy the top 20% of each sector if the price is within 10% of its high; keep a name while it is in the top 40% and within 20% of its high.",
      "Equal capital per sector; a sector without a qualifying name stays in cash. " + SECTOR_TIMING,
    ],
    why: "George and Hwang (2004) find that nearness to the 52-week high predicts returns, which they explain by investors anchoring on the high.",
    risks: "Almost all of the return is market exposure: with a beta hedge the Sharpe drops to about zero. It trailed SPY (0.81 against 1.00) in 2013-2021.",
  },
  sector_rel_reversal_monthly: {
    summary: "Buys the stocks that lagged their sector most over the last month and shorts those that led it most, equal amounts in every sector.",
    steps: [
      SECTOR_COMMON,
      "Signal at month end: 21-day return minus the sector median.",
      "Long the lowest 10% and short the highest 10% in each sector, half of the capital per side; a name is kept while it stays in the extreme 20%.",
      SECTOR_TIMING,
    ],
    why: "Short-term reversal is stronger when returns are measured against industry peers (Hameed and Mian 2015).",
    risks: "The effect has faded: about 0.5% a year before costs in 2013-2021 with 23 times yearly turnover, so it loses after costs. Shorting single stocks also needs borrow that may not be available.",
  },
  sector_rel_reversal_event: {
    summary: "Buys a stock after an unusually sharp 10-day fall against its sector and shorts the sector ETF for the same amount, until the gap closes or 10 days pass.",
    steps: [
      SECTOR_COMMON,
      "Signal: 10-day return minus the sector median, in units of the stock's own volatility. Buy at -2.5 or lower.",
      "No entry when the whole sector has crashed or right after a large overnight gap, which usually means news.",
      "Exit when the deviation is back above -0.25 or after 10 trading days; 1% of capital per position, at most 40 positions, hedged with the sector ETF. " + SECTOR_TIMING,
    ],
    why: "A sharp fall that peers do not share can be selling pressure rather than news, and then tends to reverse.",
    risks: "There was no return before costs in 2013-2021. Only about three positions were open on average, so the result rests on few trades; many sharp falls are news and do not reverse.",
  },
  sector_rel_reversal_conditioned: {
    summary: "The monthly sector-relative reversal, limited to stocks that trade less than their sector peers.",
    steps: [
      SECTOR_COMMON,
      "Only names whose 60-day dollar volume is below their sector median qualify.",
      "Signal at month end: 21-day return minus the sector median. Long the lowest 20%, short the highest 20% of the qualifying names in each sector.",
      SECTOR_TIMING,
    ],
    why: "Published work finds stronger reversal in stocks with lower turnover (Dai et al.; see the research plan).",
    risks: "Break-even costs are 4.9 bp per side, just below the 5 bp assumed, so nothing is left. Less traded names also cost more in reality.",
  },
});

const OVERLAY_NOTES = {
  o1: ["term structure", "Cuts exposure to 0% or 50% while VIX/VIX3M is above a threshold (0.95, 1.00 or 1.05), back to full when it falls 0.03 below it."],
  o2: ["VIX percentile", "Halves exposure while the VIX is at or above the 80th, 90th or 95th percentile of its trailing 252 or 756 days."],
  o3: ["volatility targeting", "Scales exposure by target over recent volatility (21, 42 or 63 days) of the strategy's own returns, never above 1; the target is the expanding median of that volatility."],
};
const BASE_NAME = {
  mom_rot_ndx100: "Nasdaq-100 momentum rotation", mom_rot_sp500: "S&P 500 momentum rotation", mom_rot_sectors: "sector rotation",
  dual_momentum_etf: "dual momentum", meanrev_etf_opt: "the index ETF reversal", portfolio_core: "the core book",
};
for (const base of Object.keys(BASE_NAME)) {
  for (const [k, [label, rule]] of Object.entries(OVERLAY_NOTES)) {
    NOTES[`${base}__ov_${k}`] = {
      summary: `Test of a VIX overlay (${label}) on ${BASE_NAME[base]}: ${rule} The removed exposure sits in T-bills (BIL).`,
      steps: [
        "Overlay return = m x the strategy's stored daily return + (1 - m) x BIL return; m is decided at the close of t from VIX, VIX3M and the strategy's returns through t-1 and applies to the return of t+1.",
        "Cost: 5 bp per side on every change of m (10 bp at double cost).",
        "One parameter set for all six strategies, chosen each year by walk-forward on the five momentum and book strategies (the index ETF reversal was excluded from the choice).",
        "Judged against the unchanged strategy on the same days with a paired bootstrap; acceptance criteria were fixed before the run.",
      ],
      why: "Reducing exposure when volatility is high can limit drawdowns of momentum strategies (Barroso and Santa-Clara 2015; Daniel and Moskowitz 2016).",
      risks: "Out of sample, volatility management often does not pay for itself (Cederburg et al. 2020): de-risked rebounds and the cost of switching can outweigh the saved drawdown. This is a test, not applied to the strategy.",
    };
  }
}
