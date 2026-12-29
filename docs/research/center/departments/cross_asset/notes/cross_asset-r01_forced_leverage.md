# cross_asset-r01: the forced trade of leveraged funds in small markets, and its payback

Scout `cross_asset/scout3`, 29 December 2026. No return computed; arithmetic on published coefficients is marked "my arithmetic".

## 0. What the desk already knows
- `research_center.py search`: `idea_w2_11` (close momentum from leveraged rebalancing: literature only), `idea_a1`, `idea_w2_12` (short both sides of pairs: rejected), IN39/IN09 (dropped). Nothing on the multi-day payback in commodity or volatility markets.

## 1. Brøgger, "The Market Impact of Predictable Flows: Evidence from Leveraged VIX Products" (chapter 1 of CBS PhD thesis, 2021; journal version J. Banking and Finance 2021, not opened)
- https://research-api.cbs.dk/ws/portalfiles/portal/64811551/s_ren_bundgaard_br_gger_03_2021.pdf (read: chapter 1, abstract, introduction, sec. 1.3 tables, 1.4 tables; own text extraction, minus signs are lost in it).
- VIX futures (first two contracts), XIV, TVIX, SVXY, UVXY; 30 Nov 2010 - 31 Dec 2017.
- Forced trade: computed from the return previous close -> 15:30 ET and fund assets, scaled by 20-day average volume. Known at 15:30. Mean 6.7% of daily volume, sometimes over 50%.
- Push, 15:30-16:15: 0.394 volatility points per 100% of daily volume (s.e. 0.045, with controls); about 0.026 points on an average day (author). Quoted bid/offer of the two contracts: about 0.05 points. So the average push is HALF the quoted spread.
- Payback: the 15:30-to-15:30 return next day has no relation left to the flow (coefficient small, not significant with full controls), so the author reads full reversal within 24 hours. The hours of it (overnight or next session) are not separated. No 2-5 day test seen.
- Implicit cost to fund holders 2.4% a year (before any trader's costs).
- Trading AHEAD (15:30 in, 16:15 out, sign of predicted flow), Table 1.8: excess return a year 402% / 205% / 85% / 12% / -32% / -59% at cost 0.00 / 0.01 / 0.02 / 0.03 / 0.04 / 0.05 points; volatility 78%. Profits decline steadily after an early period (text and figure 1.5).
- Larger and more predictable flows have a SMALLER impact per unit (liquidity providers come).
- No rule for taking the other side after the close is tested.
- Sample ends before 5 Feb 2018; XIV then died, SVXY cut to -0.5x.

## 2. Todorov, "Passive Funds Actively Affect Prices: Evidence from the Largest ETF Markets" (job market paper, 2019/20; later BIS WP 952 and Review of Finance 2024, neither read)
- https://ktodorov.com/files/research/Todorov_JMP_Main_text.pdf (read: abstract, introduction, data, sec. 6.5, 7, 8; main text tables and appendix NOT read; own text extraction).
- Markets VIX, natural gas, silver, gold, oil; about 2000-2018. ETF share of futures often above 30% in VIX and gas; S&P 500 under 2%. February 2018: forced trade from leverage could be 60% of the first two VIX contracts.
- Basis: one standard deviation more forced leverage trade goes with +0.41% basis (VIX), and a higher spread in gas (+0.29%), silver, oil. Contemporaneous level effect, NOT a payback after days.
- His trading form: short BOTH the long and the inverse fund in the morning, buy back at the close. Returns a year: VIX 21% (Sharpe 0.89; 51% of it on 5 Feb 2018 alone as a one-day return), natural gas 43% (2.59), silver 18% (1.86). No borrow fees, spreads or commissions stated as deducted in the text read (borrow fees from Interactive Brokers are in his data). This is the desk's already rejected pair short, held intraday; it earns from tracking error, not from a next-day payback.
- Regression (14 markets): the pair-short return rises with the size of the forced trade against the market (+7 bp a day per standard deviation).
- Not found in the part read: any test of the price over the days after the close.

## 3. Barbon, Beckmeyer, Buraschi, Moerke, "The Role of Leveraged ETFs and Option Market Imbalances on End-of-Day Price Dynamics" (Swiss Finance Institute paper 21-, Sep 2021)
- https://www.alexandria.unisg.ch/bitstreams/5a99db31-0d37-4f86-9502-8cb0f3bff4fe/download (read: abstract, introduction excerpt, sec. 5.4 and conclusion; own text extraction).
- US single STOCKS, 2012-2019 (not the small markets asked for). Panel regression of close(t) -> 10:00(t+1) on the leveraged-fund forced quantity: about 32% of the leveraged-fund impact is reversed by 10:00 next day (coefficient -45.96, t = -2.1, the joint specification of the text); option hedging 82%. Present in all three-year subsamples (effect, not reversal). No costs, no trading rule for the overnight leg in the parts read.
- So: partial, weakly significant, overnight only.

## 4. Zhao, "Preying on Leveraged ETFs" (arXiv 2608.03703, preliminary; written with AI assistance, says the author)
- https://arxiv.org/html/2608.03703v1 (read: abstract, appendix D.1, D.5; the later v4 only its abstract).
- Korea, single-stock 2x funds, from 27 May 2026; weeks, not years. News reaction reversed about 75% by the next close and oscillating for days (author).
- Tradability test (D.5): take the side of the forced order at 15:10. Exit at the close: -12 bp gross, -17 net (no same-day push). Hold to next open: +122 bp gross, +118 net of half spread, t = 1.78, 46 trades, placebo +49. That is trading WITH the flow overnight, not against it.
- A newest market with huge funds and no payback AT the close: the opposite of our premise. Very short sample.

## 5. The case against (excerpts only)
- Ivanov and Lenkey 2018, "Do leveraged ETFs really amplify late-day returns and volatility?", J. Financial Markets 41, 36-56, https://ideas.repec.org/a/eee/finmar/v41y2018icp36-56.html (search snippets of the abstract only). US equity funds 2006-2014: investors' flows go against the rebalancing and cut it strongly; after flows and risk factors the late-day effect is economically insignificant. Not tested on VIX or commodities; so measure assets change too, not only A x L(L-1) x r.
- Bessembinder, Carrion, Tuttle, Venkataraman 2016 (predictable oil-fund roll: liquidity comes to meet it; implicit cost 3% a year): seen only as cited by Brøgger.
- Brøgger's own result (bigger, more foreseeable flows move the price LESS per unit) argues against "the bigger the share, the bigger the payback".

## 6. Which funds died or changed (sizes are second hand from search results unless marked)
- XIV ended Feb 2018; SVXY from -1x to -0.5x (Brøgger, note to Table 1.2). UVXY 2x to 1.5x then (from memory). UVIX 2x and SVIX -1x began 2022 (from memory).
- UWTI, DWTI (3x/-3x crude) delisted 2016: about 1.6 bn and 222 mn USD (search summary).
- June 2020, delisted 12 July 2020: TVIX (about 1.5 bn), UGAZ, DGAZ, USLV, DSLV, UGLD, DGLD, ZIV, VIIX, together almost 3 bn (InvestmentNews, https://www.investmentnews.com/etfs/credit-suisse-to-delist-exchange-traded-note-thats-up-200-this-year/194344, read: page summary). Another summary gives UGAZ 506, DGAZ 118, USLV 389 mn (source unclear).
- 31 March 2020: Direxion cut JNUG, JDST, NUGT, DUST, GUSH, DRIP, ERX, ERY, BRZU, RUSL from 3x to 2x and closed eight others (search summaries of etf.com/etfstrategy; direxion.com not opened).
- What follows (my arithmetic): forced trade per dollar is L(L-1): +-3x = 6 or 12, 2x = 2, -2x = 6, -1x = 2, 1.5x and -0.5x = 0.75. So the big gas, silver and miner years are BEFORE mid-2020; VIX per dollar fell sharply in 2018.
- Assets by year: no free page verified. ProShares' historical_nav.csv (scout1, sec. 7a, storing needs the owner) would cover BOIL/KOLD/UVXY/SVXY/AGQ/UCO; dead ETNs not found anywhere free.

## 7. Not found
Any test of a payback over 2-5 days; any study of the push or payback in natural gas, silver, crude, GDX/GDXJ, biotech or single countries (searches for gas and junior miners returned fund pages and commentary only); any after-cost rule that takes the other side at or after the close; anything on VIX after 2017.

## 8. Idea (one, weak): VIX futures, take the other side at settlement, hold one day
- Rule: each day at 15:30 ET, D = sum over VIX products of assets(t-1) x L x (L-1) x index return (previous close to 15:30), in contracts, divided by 20-day mean volume of the first two futures. If |D| is in the top fifth of the past 250 days, trade AGAINST sign(D) at settlement of day t (order as trade-at-settlement, in before 15:50) in the two front contracts in index weights; close at the next day's settlement. About 50 round trips a year.
- Who pays: holders of leveraged and inverse VIX products, whose funds must trade at the close whatever the price.
- Data: daily assets or shares of each product (known next morning), VIX futures settlements and volume (Cboe), intraday mark at 15:30 (or a close proxy, which is an upper bound). Settlement time changed after the sample (16:15 to 16:00 ET, from memory).
- Size, 2010-2017, before costs: push 0.394 points per 100% of daily volume, reversed within 24 hours. My arithmetic: at D = 20% of volume about 0.08 points, against a quoted spread of about 0.05; one day's noise is near 0.8 points (75% a year), so about 0.7 gross and about 0.3 net as an annual ratio. No published after-publication figure.
- Strongest objection: the payback is smaller than one day's noise by a factor of ten and near the cost; after an up move in VIX it is a short-volatility bet (the known premium, already "just market risk" at this desk); the forced trade has shrunk since 2018. A screen must compare with the same trade on days of equal VIX move but small fund assets.
- Also: nobody shows the reversal is not already done overnight; then entry at settlement and exit at next open could be better, untested.
- Verdict: from these sources, no demonstrated multi-day payback; a one-day one only in VIX futures (to 2017) and partly overnight in US stocks (2012-2019).
