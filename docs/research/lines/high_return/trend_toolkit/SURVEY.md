# Recognising trends and turning points: what the literature and practice offer

28 December 2026, for the owner's question: which technical tools recognise short and medium trends, and which recognise a reversal early? Library: `scripts/nl/trend_toolkit/`. Test: [`PROTOCOL.md`](PROTOCOL.md), [`RESULTS.md`](RESULTS.md).
A one-page summary in German stands at the end.

**How sources were read.** [P] page opened by fetch, answers through its extract. [A] only the abstract or listing, through a search summary. [M] from memory, not opened: check before quoting. No full journal article was read line by line. Figures in *italics* are the desk's own, from `RESULTS.md`, in-sample.
"Speed" = how much the index had lost by the exit in a fast fall (mean fall 24%); measured on 30 markets, not claimed by anybody.

## The table

| Family | Measures | *Speed* | Known failure | Best evidence for | Best evidence against | In the library |
|---|---|---|---|---|---|---|
| 1 Moving averages | price or short mean against a longer mean | *10/50 10%, 20/100 14%, 200 days 14%, 10 months 18%, 50/200 20%* | false alarms sideways | Brock, Lakonishok, LeBaron 1992 [M]; Faber 2007 [M] | Bajgrowicz, Scaillet 2012 [A]; Zakamulin [A] | 12 tools |
| 2 Return over several horizons | sign of the last 1, 3, 6, 12 months | *12 months 16%, three horizons 10%* | turning points | Moskowitz, Ooi, Pedersen 2012 [M]; Hurst, Ooi, Pedersen 2017 [A] | Huang and others 2020 [A]; Kim, Tse, Wald 2016 [A] | 5 |
| 3 Breakouts, bands, strength | new high or low, distance in volatility | *6 to 8%; ADX 9%* | out too long, many alarms | practice; Baltas, Kosowski [A] | ADX: [A], no value as a filter | 8 |
| 4 Volatility | how wild, not where to | *vol shock 15%, targeting 18%* | sells into the low, slow falls | Moreira, Muir 2017 [A]; Harvey and others 2018 [A] | Cederburg and others 2020 [A] | 5 |
| 5 Regime models | probability of a bad state | *8% (HMM), 13% (jump model)* | flicker; look-ahead in careless studies | Bulla and others 2011 [A]; Shu, Yu, Mulvey 2024 [P] | instability of the states [M] | 2 |
| 6 Change points | has the mean changed | *11 to 12%* | slow to come back | Page 1954 [M]; Adams, MacKay 2007 [A] | hardly any trading evidence | 3 |
| 7 Trend extraction | slope of a smoothed line | *Kalman 11%, L1 17%, HP 20%* | end of the sample | Dao 2014 [P] | Hamilton 2018 [A] | 3 |
| 8 Distance from the high | loss since the high | *11 to 14%* | sells after the loss | George, Hwang 2004 [M] | Kaminski, Lo 2014 [A] | 3 |
| 9 Reversal warnings | exhaustion, divergence | *divergence 6%, but few falls caught* | most warnings are wrong | Greenwood and others 2019 [A], on industries | no careful study of divergence found | 4 |
| 10 Breadth, credit, VIX curve | other markets' view | not measured | few falls | | the desk's own tests: no | pointers |
| 11 Learned classifiers | anything | *21%* | leakage | Wood and others 2022 [A] | leakage, few falls | 1 |

## 1. Moving averages and their relatives

- **What it is.** Every crossing, MACD included, is a weighted sum of past price changes; the rules differ only in the weights. Zakamulin, "Anatomy and performance" [A], shows it for all common rules; Levine and Pedersen 2016 [A] show the same for return signs, and that Hodrick-Prescott, Kalman and regression trends belong to the same family.
- **Does a clever weighting win?** Zakamulin's two papers do not quite agree: in one the plain sum of price changes did best out of sample among 300 shapes; in the longer comparison neither the shape nor the way it is chosen improved anything, and the second half of the sample showed no significant gain over holding. Both say: do not search for the right average.
- **For.** Brock, Lakonishok, LeBaron 1992 [M]: 26 simple rules on the Dow, 1897 to 1986, all with buy days better than sell days. Faber 2007 [M]: the 10-month rule, about the return of holding with a smaller loss.
- **Against.** Bajgrowicz and Scaillet 2012 [A]: 7,846 rules on the Dow to 2011; nobody could have picked the later winners beforehand, and low trading costs use up the gains even in-sample. Man Group 2025 [P]: crossings with a weight of about two days have lost their returns in some 100 markets.
- **Adaptive averages** (Kaufman; Chande's VIDYA; Ehlers' FRAMA) quicken in clean moves and stand still in noise. I know of no careful study that shows an advantage [M].
- **Lag-free averages** (Hull, zero-lag). The arithmetic is honest, the promise is not: taking out the lag turns a measure of direction into one of acceleration. On a made-up steady fall a zero-lag 20/100 crossing and MACD against its signal line are *in the market about half of the time* (`test_lag_free_crossings_measure_speed_and_not_direction`).

## 2. Momentum over several horizons, and disagreement between fast and slow

- **For.** Moskowitz, Ooi, Pedersen 2012 [M]: the last 12 months predict the next in 58 futures markets. Hurst, Ooi, Pedersen 2017 [A]: from 1880 on, 67 markets, good in 8 of the 10 largest crises of a stock and bond portfolio, because most bear markets take months. "Trends everywhere" [A]: 82 more securities.
- **Against.** Huang, Li, Wang, Zhou 2020 [A]: market by market there is little evidence of predictability; the strategy earns about what the historical mean would. Kim, Tse, Wald 2016 [A]: most of the gain is volatility scaling. Babu and others 2020 [A]: weak 2010 to 2018, because there were few large moves, not because the rules broke.
- **Fast against slow: the academic form of the owner's thought.** Goulding, Harvey, Mazzoleni 2023 [P, abstract]: slow and fast momentum give four states: Bull, Correction (slow up, fast down), Rebound (slow down, fast up), Bear. Bear months had *negative* expected returns; a blend of both speeds had a better Sharpe ratio than either.
  In Correction and Rebound a smaller position worked better than a full one either way [A]. **The desk's present filter is the Bear state of this paper.**
- "Breaking bad trends" 2024 [A]: the more turning points a market has in a year, the worse the 12-month rule does there.

## 3. Breakouts, bands, and how strong a trend is

- **Channels** (Donchian, the Turtles' 55 and 20 days) and bands scaled by volatility (Keltner, Bollinger, Supertrend) sell at a new low instead of a crossing. That is fast. They also stay out until a new high: *out of the market 41% to 57% of the time*. Nine channel speeds together are the published form for coins (Zarattini and others 2025, `crypto_other.md`).
- **Strength.** The t-statistic of the 12-month slope (Baltas and Kosowski [A], details [M]) cuts trading. A warning: on a random walk such t-values are huge by construction, so a limit of 2 is hardly a limit. Kaufman's efficiency ratio is net move over distance walked. **ADX** measures the smoothed imbalance of up and down ranges; it says how one-sided
  the last weeks were, *not* which way. Lam and Chong 2006 [A]: directional rules did well in four Asian indices and poorly in the US and Britain; a practitioner's grid found no value as a filter [A].

## 4. Volatility as the early sign

- **For.** Volatility is far easier to forecast than return. Moreira and Muir 2017 [A]: take less after wild months, and returns fall less than risk. Harvey and others 2018 [A]: across 60 assets, volatility targeting improves the Sharpe ratio of shares and credit only, because there falling prices and rising volatility come together: it is momentum by another road. It cuts the left tail everywhere.
- **Against.** Cederburg and others 2020 [A]: of 103 share portfolios the managed form won 53 times; what could be done in real time was usually worse than the original. Desk: `pf_vol_size`, `pf_lt03`, `VO07`: no gain at the same exposure.
- **Better measurement.** Downside deviation asks only about falling days. Ranges within the day (Parkinson, Garman-Klass, Yang-Zhang 2000 [M]) measure a month's volatility about as well as several months of closes. On published indices the open is often the old close, which spoils the overnight part.
- **As an exit** it is quick in crashes and blind in slow falls: 1973-74 and 2000-02 were not wild for long.

## 5. Regime models

- Hamilton 1989 [M]: the market switches between hidden states; the data give each day's probability. For shares two states come out almost always: calm and rising, wild and falling.
- **For.** Bulla and others 2011 [A]: US, Japan, Germany, 40 years, daily, out of sample: 41% less volatility, 0.2 to 2.0 points more a year after costs. Ang and Bekaert 2002, 2004 [M]: regimes matter for cash against shares, little for shares against shares. Nystrup and others 2018 [A]: a penalty on trading makes such models usable.
  **Shu, Yu, Mulvey 2024** [P]: the statistical jump model, which puts a price on each switch of state. 1990 to 2023, one day of delay, 10 bp: S&P 500 11.2% a year with a loss of 27% (held 10.2%, 55%; hidden Markov model 8.5%, 29%), in DAX and Nikkei the same order. Its penalty was re-chosen monthly by the best Sharpe ratio of the last eight years; the library uses the fixed 50 of its figures.
- **The classic error:** fitting once on all years, or drawing *smoothed* probabilities, which use the days after. Such charts look like magic. Here every fit uses earlier days only and the state of a day uses days up to it; a test plants a smoothed state and catches it.

## 6. Change points

- **CUSUM** (Page 1954 [M]) adds up what each day falls short of the usual and rings at a limit; **Page-Hinkley** measures from the mean since the last alarm. The limit sets the rate of false alarms on a market without drift: here one in two years, by formula and not by trial.
- **Bayesian online detection** (Adams, MacKay 2007 [A]) keeps a probability for every possible age of the present stretch. Uses in finance are about order flow [A]. In trading: Wood, Roberts, Zohren 2022 [A] report a third more Sharpe ratio when a change-point module is added to a learned trend book of 50 futures; one team, costs matter.
- **What it adds to a plain volatility trigger:** it asks about the mean, not the size of moves. With daily data the mean is hard to see: a drift must be large to show within weeks.

## 7. Trend extraction

- Hodrick-Prescott, Kalman and L1 filters draw a line through the prices. **Two-sided lines see the future**; only the last point of a line drawn on past days is honest. Hamilton 2018 [A]: at the end of the sample Hodrick-Prescott values differ from those in the middle and invent dynamics.
- **For.** Dao 2014 [P], S&P 500, 1998 to 2010, long and short: held 2.0% a year with a loss of 57%; moving average 3.1%, 34%; Hodrick-Prescott 6.4%, 40%; L1 global trend 7.0%, 31%; L1 local trend 3.2%, 25%. One market, 13 years, Sharpe ratios below 0.2. Bruder and others 2011 [A, listing] is the survey behind it.
- L1 (Kim, Koh, Boyd, Gorinevsky 2009 [M]) gives straight pieces with kinks, so it stays with a direction until the kink. The Kalman filter with a wandering drift is, once settled, an exponential mean of returns; what it adds is that likelihood picks the speed.

## 8. Distance from the high

- George and Hwang 2004 [M]: nearness to the 52-week high explains much of stock momentum. Alexander's filter rule of 1961 (out 10% under the high, back 10% above the low) was the first trend rule tested; Fama and Blume 1966 found nothing left after costs [M].
- Grossman and Zhou 1993 [A, listing; content M]: whoever must never lose more than a fixed share holds in proportion to the room left. That is a rule for a preference, not a forecast.
- Kaminski and Lo 2014 [A]: on a random walk a stop can only cost; it helps when returns continue or regimes switch. Desk: `exits.md`, `pf_dd_rule`: no measurable gain.

## 9. Reversal warnings proper

- **Divergence** (new high in price, not in RSI or MACD). Two searches found no careful test of divergence. What exists tests crossings and levels of RSI and MACD, with mixed results: gains in London and Milan (Chong and Ng 2008 and a follow-up [A]), nothing in the Dow or intraday [A]. A master's thesis on MACD divergence in currencies could not be opened. *Here: it saved no more in fast falls (25%) than holding its average share would have (24%), and cost 0.6 points a year.*
- **Steep rises.** Greenwood, Shleifer, You 2019 [A]: after a US industry has beaten the market by 100% in two years, the chance of a 40% crash within two years is about one half, against one fifth after 50%. **But the average return afterwards was not low**, because some go on rising. A steep rise says "risk", not "now". Broad indices rarely rise like that. Log-periodic bubble models (Sornette) [M]: not included; many settings, few independent checks.
- **Exhaustion by volume.** High volume days in single stocks are followed by *higher* returns (Gervais, Kaniel, Mingelgrin 2001 [A]). Campbell, Grossman, Wang 1993 [M]: falls on heavy volume tend to reverse a little the next day. No study of a "selling climax" as a re-entry signal for an index was found.
- **Bands in a sideways market.** Selling at the upper and buying at the lower band needs the forecast that the range will hold; that forecast is the hard part.
- **State of the evidence: thin.** Lo, Mamaysky, Wang 2000 [A] found that some chart patterns carry information; the desk's own tests found patterns recognisable and not profitable (`chart_patterns`, `crypto_engine2`).

## 10. Breadth, credit, term structure, sentiment: the desk's own answers

No repeat here. Breadth as an exit was worse than the plain trend, as an early way back interesting and unproven (`breadth_gates.md`). The VIX curve: worked to 2021, nothing after (`vix_term_regime`); as cover, insurance at its fair price (`volatility.md`). SKEW, VVIX, put/call, implied correlation: nothing. Unemployment as a second key: no support outside the US (`portfolio.md`). Credit: not better than the trend (`search_literature`).

## 11. Learned classifiers

- **What careful work finds:** small gains, mostly from relations that are known already (trend, volatility). Neely, Rapach, Tu, Zhou 2014 [M]: technical readings forecast the equity premium a little, best near turning points of the cycle.
- **The usual leaks:** states labelled with hindsight as the target; scaling or feature choice on all years; overlapping targets without a gap between training and test; random instead of time-ordered splits; tuning on the test years; the crash of 2008 in training and "test" by way of neighbouring days.
- **The deeper problem:** a market has a large fall every few years. A model with dozens of settings that learns from ten falls learns those ten. The library has one modest example, built without these leaks: *it learned nothing useful.*

## What follows for the design

1. No single indicator wins in careful work, and the search for the best one is where the errors come from.
2. **Speed is bought with false alarms.** Newfound 2019 [P]: quick crossings help in falls of weeks to months, slow ones in deep falls of half a year and more, very slow ones hardly at all; nobody escapes a one-day crash. AQR [P]: long falls hurt an investor more than sharp ones.
3. Hence: several speeds together, a separate reading for crashes, and decisions spread over days. Hoffstein, Sibears, Faber 2019 [A]: splitting the decision over N dates cuts the luck of the date by 1/N.
4. Judge every tool against holding the same average share. Whoever holds less loses less; that is no skill.

## Zusammenfassung auf Deutsch

**Welche Werkzeuge gibt es, und was ist belegt?**

| Familie | In einem Satz |
|---|---|
| Gleitende Durchschnitte (EMA, MACD und Verwandte) | Funktionieren alle nach demselben Prinzip; keine Rechenart ist nachweislich besser. |
| Rendite über mehrere Zeiträume | Am besten belegt, vor allem in langen Bärenmärkten; seit 2010 schwach. |
| Schnell gegen langsam | Wenn beide fallen, waren die nächsten Monate im Schnitt schlecht. Das ist unser jetziger Filter. |
| Ausbrüche und Bänder | Sehr schnell draußen, aber oft umsonst und lange nicht investiert. |
| Schwankungsbreite | Gut messbar, hilft bei Crashs, blind bei langsamen Abstürzen. |
| Marktphasen-Modelle | Ernsthafte Studien zeigen kleinere Verluste; viele andere schauen unbemerkt in die Zukunft. |
| Bruchpunkt-Erkennung | Saubere Statistik, aber kaum Belege im Handel. |
| Trendlinien-Filter (Kalman und andere) | Im Kern wieder gleitende Durchschnitte; nur ohne Blick in die Zukunft erlaubt. |
| Abstand vom Hoch | Einfach und verständlich; verkauft erst, wenn der Verlust da ist. |
| Umkehrsignale (Divergenzen, Klimax) | Beliebt, aber ich habe keine sorgfältige Studie gefunden, die sie stützt. |
| Marktbreite, Kredit, VIX | Von uns getestet: als Ausstieg kein Vorteil. |
| Maschinelles Lernen | Zu wenige Abstürze zum Lernen; häufige Fehler durch Blick in die Zukunft. |

**Der zentrale Zielkonflikt.** Wer früh aussteigen will, steigt oft umsonst aus. Kurze EMAs waren in schnellen Abstürzen nach etwa 10% Verlust draußen, unser jetziger Filter erst nach 19%. Dafür kosteten Fehlalarme mit den kurzen EMAs ungefähr doppelt so viel im Jahr. Es gibt kein Werkzeug, das beides löst.

**Was "auf höchstem Standard" hier heißt.** Es heißt nicht, den einen perfekten Indikator zu haben. In der sorgfältigen Forschung gewinnt keiner. Am besten begründet ist eine Mischung: mehrere Geschwindigkeiten zusammen, ein eigenes Warnsignal für schnelle Crashs aus der Schwankungsbreite, und Entscheidungen, die auf mehrere Tage verteilt sind.
Höchster Standard heißt vor allem: ehrlich getestet, ohne Blick in die Zukunft, mit Kosten, und verglichen mit "einfach weniger Aktien halten". Eine Umkehr wirklich *vorhersagen* kann nach heutigem Stand niemand zuverlässig. Man kann nur schneller oder langsamer darauf reagieren.
