# Area etf_allocation: ideas, screens, verdicts

## Ideas and variants, written down on 26 Dec 2026 before any screen was run

Development cut: all data end 2021-12-31. Lag 1 (decided at the close of t, filled at the close of t+1), 5 bp a side,
10 bp beside it. V1 to V3 are the only variants allowed for an idea. Ranked by prior.

| Id | Idea | Fixed variants |
|---|---|---|
| EA01 | Balanced book of stocks, long Treasuries and gold, lifted to stock-like risk with 2x funds | V1 inverse 63-day volatility, scaled to 15% volatility, weekly, gross up to 2; V2 the same at fixed weights 45% SSO, 35% TLT, 20% GLD monthly; V3 V1 with each sleeve cut to zero below its 200-day average |
| EA02 | Volatility-managed index with room above 100% | V1 SPY, V2 QQQ: weight = 16% (QQQ 20%) over 21-day volatility, cap 1.5, weekly; V3 V1 rule on the French market 1926 to 2021 |
| EA03 | Leverage only in an uptrend (daily check, 200-day average) | V1 SSO or bills; V2 QLD or bills; V3 V1 on the French market 1926 to 2021 |
| EA04 | Defensive rotation with canary funds (DAA, VAA) | V1 DAA G12 as published, monthly; V2 the same checked weekly; V3 VAA G4 |
| EA05 | Utilities against the market as a warning light (4 weeks, weekly) | V1 XLU or SPY; V2 SPY or TLT; V3 French utilities 1926 to 2021, V1 form |
| EA06 | Bond momentum as a stock signal, stock momentum as a bond signal | V1 stocks when both 12-month excess returns are above zero, bonds when bonds up and stocks down, else bills; V2 weekly; V3 V1 1962 to 2021 |
| EA07 | Weekly relative strength across asset classes | V1 14 funds, best 4 on the mean of 1, 3, 6, 12-month return, own trend positive, weekly; V2 monthly; V3 V1 with inverse-volatility weights |
| EA08 | Night and session returns outside stock indices (gold, miners, silver, Treasuries, emerging markets) | V1 night only GLD; V2 night only an equal mix of GLD, SLV, GDX, EEM, TLT; V3 minute-bar check at 09:31 if V1 or V2 is positive |
| EA09 | Country funds that copy the US session, faded at 15:40 with minute bars | V1 long the 2 of 10 country funds that ran least against their beta to SPY from the open, hold one session; V2 five sessions |
| EA10 | Inverse short-term VIX fund with a mid-term VIX fund as the hedge, both long | V1 always on, VIX-beta neutral; V2 only while VIX is below VIX3M |
| EA11 | Short trend in credit and income funds | V1 HYG, JNK, EMB, PFF, CWB, BKLN each held above its 20-day average, else IEF, daily; V2 50-day; V3 SPY's 20-day as the signal |
| EA12 | A hedge sleeve that rotates (Treasuries, gold, commodities, dollar, bills) beside a fixed stock share | V1 60% SPY, 40% in the best 2 of 5 by 3-month return, weekly; V2 by 12-month return, monthly |
| EA13 | Nasdaq in an uptrend, a productive shelter otherwise | V1 QQQ above its 200-day average, else half IEF, half GLD, daily check; V2 SPY |
| EA14 | One-month industry momentum through funds | V1 best 5 of the industry funds by 21-day return, weekly; V2 French 49 industries value weighted, long history |
| EA15 | Oil held only when the curve pays | V1 USO only when contract 1 is above contract 2; V2 USL |
| EA16 | Treasury duration by slope and trend | V1 10-year bond when slope and 12-month trend agree, 5-year when split, bills when both are against, 1962 to 2021; V2 funds TLT, IEF, SHY |
| EA17 | Late-summer strength of Treasuries (August to November) | V1 TLT; V2 10-year 1962 to 2021 |
| EA18 | Trend by many speeds on stocks, bonds, gold with 2x funds, cadence daily, sized by forecast | only if EA01 V3 or EA03 is positive |

Added the same day after the first screens, again fixed before looking (EA18 is replaced by EA19):

| Id | Idea | Fixed variants |
|---|---|---|
| EA19 | Index exposure from 0 to 2, trend share times volatility scaling | weight = share of the 50, 100, 150, 200-day averages below the price, times 20% over 63-day volatility (cap 2), weekly, borrowed part at bills + 1.4%. V1 French market 1926 to 2021; V2 SPY and SSO 2006 to 2021; V3 twelve foreign price indices to 2021, not tuned |
| EA20 | Commodity funds held only when the curve pays | futures of goods that have a fund, inverse-volatility weights, weekly. V1 held when the 63-day mean carry is positive; V2 also 12-month trend positive; plain: always held, trend only |
| EA21 | EA12 hedge sleeve plus a stock sleeve with the trend share of EA19 | V1 60/40 unlevered; V2 everything at 1.5 times; funds 2008 to 2021 and the long proxies 1978 to 2021 |

Third round, fixed before looking:

| Id | Idea | Fixed variants |
|---|---|---|
| EA22 | Two keys to leave: below the 200-day average AND volatility above its own yearly median | exposure 2 when neither key is turned, 1 when one is, 0 when both are; weekly. V1 French market 1926 to 2021; V2 SPY and SSO; V3 the twelve foreign indices |
| EA23 | Dips inside an uptrend across asset classes | 14 funds of EA07; hold a fund while it is above its 200-day average and its 5-day return is negative, equal slots, daily. V1 as said; V2 enter on the dip, leave after 10 sessions; plain: trend only |
| EA24 | Credit as the signal for stocks | V1 SPY while HYG over IEF is above its 50-day average, else bills; V2 the same with IEF as the shelter |
| EA25 | Country momentum with a trend filter | 18 country funds from 1996, best 4 by 6-month return with a positive own trend; V1 monthly, V2 weekly |
| EA21 checks | simple books the candidate must beat | the same 60/40 without timing at 1.5; stocks and Treasuries 60/40 at 1.5; four assets by inverse volatility at the same volatility; each half of EA21 alone |

Fourth round, fixed before looking:

| Id | Idea | Fixed variants |
|---|---|---|
| EA24 V3 | the credit signal on older data | Moody's Baa yield minus the 10-year Treasury, daily from 1986, below its 50-day average: stocks, else the computed 10-year bond |
| EA26 | Small long-volatility position while the VIX curve is inverted | V1 SPY plus 10% VIXY while VIX is above VIX3M; V2 5% |
| EA27 | Bonds as the hedge only while they hedge | V1 60% stocks, 40% Treasuries while the 126-day correlation of the two is below zero, else gold; V2 else bills; weekly, 1975 to 2021 |
| EA28 | More exposure after falls | V1 1 times always, 1.5 times once the index is 20% below its high until a new high; 1926 to 2021 |
| EA29 | Best 2 of 6 macro assets by 3-month return, weekly | stocks, long Treasuries, gold, commodities, dollar, bills. V1 1979 to 2021; V2 funds 2008 to 2021; V3 V1 at 1.5 times |

Fifth round, fixed before looking:

| Id | Idea | Fixed variants |
|---|---|---|
| EA30 | The popular 3x pair (55% UPRO, 45% TMF, quarterly) | V1 real funds 2009 to 2021; V2 simulated 1962 to 2021 with bills + 1.4% on the borrowed part |
| EA33 | Never leave stocks: defensive industries in a downtrend | V1 market while the trend share of EA19 is at least 0.5, else food, drugs and utilities in equal parts, weekly, 1927 to 2021; V2 funds SPY or XLP, XLV, XLU 1999 to 2021 |
| EA34 | Growth or the broad market by the trend of their ratio | V1 QQQ while QQQ over SPY is above its 100-day average, else SPY, weekly; V2 large growth or large value (French, 1926 to 2021), same rule |
| EA35 | Foreign stocks only while the dollar falls | V1 developed ex US (French, 1990 to 2021) while the trade-weighted dollar is below its 200-day average, else US market, weekly; V2 funds EFA and SPY |
| EA21 replication | the same rule for a British, a Japanese and a German investor | local index, local 10-year bond (computed), gold, commodities and dollar cash in local money, local cash; unlevered and 1.5 times; nothing tuned |
| EA21 look-back mix | mean of the 1, 3, 6 and 12-month hedge rankings in place of 3 months | one version, long and funds |
