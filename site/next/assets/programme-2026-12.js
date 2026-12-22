// The 13 pre-registered ideas of December 2026. Written from scripts/nl/report/build.py (CANDIDATES);
// sources: docs/research/next-level/results/<id>/RESULT.md. Sharpe ratios are above the T-bill, after costs.
export const REPORT = "../reports/QuantDesk-Strategy-Report-2026-12.pdf";
export const PROGRAMME = [
  {"id": "multi_premium", "name": "Diversified premium portfolio", "idea": "Six different ideas in one book, budgets fixed in advance", "dev": 1.09, "later": 0.78, "check": "Futures 1985-2006: 0.83", "why": "Best result. Steadier than 60/40, but the lead is too small to prove (t 1.75, needed 2.0)"},
  {"id": "crypto_trend", "name": "Crypto trend", "idea": "Hold Bitcoin and Ether only in an uptrend", "dev": 1.57, "later": 0.54, "check": "Old coins: 0.68", "why": "Losses less than half of holding, but the return edge faded after 2022"},
  {"id": "tsy_eom", "name": "Month-end Treasuries", "idea": "Buy long US bonds before index funds must", "dev": 0.71, "later": 0.44, "check": "Four other countries: 0.18", "why": "Works in the US, not confirmed abroad (t 1.15, needed 1.5)"},
  {"id": "rb_core", "name": "Risk-balanced core", "idea": "Stocks, bonds, gold and commodities by risk", "dev": 0.75, "later": 0.65, "check": "US 1979-2004: 0.35", "why": "Calmer than 60/40, but not better per unit of risk"},
  {"id": "xa_trend", "name": "Broad trend", "idea": "31 funds from four asset classes, held in uptrends", "dev": 0.56, "later": 0.46, "check": "19 futures 1984-2006: 0.92", "why": "Smaller losses, but did not improve a stock portfolio after 2008"},
  {"id": "index_reversal_live", "name": "Reversal before the close", "idea": "Buy index funds near the day's low", "dev": 0.75, "later": 0.59, "check": "DAX 2013-2026: -0.27", "why": "Loses on the one market nobody here had tested; ten days carry the profit"},
  {"id": "ind_trend", "name": "Industry trend", "idea": "48 US industries, in or out by trend", "dev": 0.61, "later": 0.55, "check": "24 countries: 0.94", "why": "One trend rule on the whole market does just as well"},
  {"id": "mom_div", "name": "Broad stock momentum", "idea": "30 to 100 winners instead of five", "dev": 0.5, "later": 0.37, "check": "Non-US from 2010: -0.55% a year", "why": "Did not beat the five-stock rule it was meant to replace"},
  {"id": "muni_cef_january", "name": "January rebound of muni funds", "idea": "Buy funds sold for tax reasons in December", "dev": 1.1, "later": 0.48, "check": "State funds: 0.65", "why": "January gain fell from 3.1% to 0.6% after 2019"},
  {"id": "stockbond_flow", "name": "Rebalancing flows", "idea": "Trade ahead of 60/40 funds", "dev": 0.15, "later": -0.05, "check": "UK, Germany, Japan: 0.40", "why": "Too weak after costs"},
  {"id": "loser_eom", "name": "Month-end losers", "idea": "Short weak stocks before month-end", "dev": -0.05, "later": -0.11, "check": "Other markets: pattern visible", "why": "The pattern earns what the trading costs"},
  {"id": "eq_composite", "name": "Ten stock signals", "idea": "Many weak signals, equally weighted", "dev": -0.2, "later": 0.23, "check": "11 countries, before costs: 0.99", "why": "Trails the market in large US stocks"},
  {"id": "xs_premia", "name": "Market-neutral premia", "idea": "Value, momentum and yield on 40 funds", "dev": -0.71, "later": -0.42, "check": "Futures: 0.38", "why": "Loses with exchange-traded funds"},
];

// Four follow-up tests, 22 December 2026. Sources: results/{tech_momentum,risk_layer,trend_restart}/RESULT.md;
// the stock pairs are described here only. later: null = not opened, because the idea had already failed.
export const FOLLOWUPS = [
  {"name": "Technical momentum", "idea": "S&P 500 stocks whose monthly, weekly and daily trends agree", "dev": 0.40, "later": 0.29, "check": "Five countries: 0.62, plain momentum there 0.78", "why": "Did not beat plain momentum or the index with a trend filter. A moving-average crossing alone did no better than owning the shares"},
  {"name": "Restart after a correction", "idea": "Buy an uptrend again when price breaks its last high", "dev": 0.85, "later": null, "check": "Simply holding the uptrends: 1.09", "why": "The money came from the uptrend, not from the pattern. Random price levels worked as well"},
  {"name": "Stock pairs", "idea": "Two shares whose prices move together, bought and sold against each other", "dev": 0.30, "later": -0.66, "check": "60 funds: -0.48", "why": "Most ties are chance and do not last. Unrelated made-up prices pass the same test as often"},
  {"name": "Common risk rules", "idea": "Stop-loss, sizing by volatility and less exposure in turbulent markets, on seven strategies", "dev": 0.02, "later": -0.04, "check": "Abroad: -0.05", "why": "Tight stops cost about 4 points of return a year. Holding a smaller share cut losses about as well", "change": true},
];
