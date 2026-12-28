# Trend and turning-point toolkit: results

28 December 2026. **Screened, in-sample.** Plan: [`PROTOCOL.md`](PROTOCOL.md), written before the first market figure. Literature: [`SURVEY.md`](SURVEY.md). Library: `scripts/nl/trend_toolkit/`, settings `config/research/trend_toolkit.yaml`.
53 tools, one setting each, 30 stock markets (US from 1928, 27 countries, Nasdaq-100, US small companies), daily, all to 31 December 2021. No locked day was read.

## Zusammenfassung auf Deutsch

**Die Frage:** Gibt es einen Filter, der nicht bei jedem kleinen Rücksetzer verkauft, uns aber aus den größten Abstürzen heraushält?

1. **Schützen: ja, deutlich besser als unser jetziger Filter.** In Abstürzen von 20% und mehr hat der jetzige Filter nur etwa ein Viertel des Verlusts verhindert, in schnellen wie 1987 oder 2020 fast nichts. Mittelschnelle Trend-Werkzeuge verhinderten 50 bis 65%. Dieser Unterschied ist größer als der Zufall.
2. **Mehr verdienen: nicht belegt.** Bei keinem Werkzeug ist gesichert, dass es mehr bringt als "gleich viel weniger Aktien halten". **Seit 2010 war keines der 48 wählbaren Werkzeuge besser als einfach investiert zu bleiben.**
3. **Der Preis:** Etwa jeder zweite Ausstieg war ein Fehlalarm. Nach einem großen Absturz verpasst man beim Wiedereinstieg rund 60 bis 70% der Erholung des ersten halben Jahres.
4. **Gewählt nach der vorher festgelegten Regel: "Page-Hinkley".** Einfach gesagt: Jeden Tag wird aufaddiert, um wie viel der Markt schlechter läuft als zuletzt üblich. Ab einer Grenze (etwa zwölf normale Tagesschwankungen) wird verkauft, spiegelbildlich wieder gekauft. Nur alle zwei Jahre ein Ausstieg, 64% der großen Verluste verhindert.
5. **Mein Vorbehalt:** Dieses Werkzeug war die Hälfte der Zeit gar nicht investiert, und ein Fehlalarm kostete im Schnitt 14%. Das ist kaum die "gute Balance", die du willst. Meine Auswahlregel hatte eine Schwäche, die ich erst nachher gesehen habe: Sie belohnt auch, wer einfach wenig hält. Ohne Europa oder ohne 2008 wählt dieselbe Regel etwas anderes.
6. **Was ich ausgewogener finde, aber erst nach dem Ergebnis gesehen habe:** `kalman`, ein Trendfilter, der sein Tempo jedes Jahr selbst bestimmt. 59% der großen Verluste verhindert, 69% der Zeit investiert, in 24 von 30 Märkten mindestens der Ertrag des Haltens bei höchstens zwei Dritteln des Verlusts. Aber: knapp zwei Ausstiege im Jahr, und auch er lag seit 2010 zurück. Weil ich ihn nachträglich nenne, ist das ein Vorschlag und kein Beleg.

## The table at a glance

"Exits" in full books. **Right**: sold inside a fall of 20% or more and back in lower; *late*: the same, but back in higher; **false**: any other exit that was bought back higher; the rest were small gains. Points a year, 10 bp a trade. "Its share alone" = what holding the tool's average share would have avoided.

| Tool | Exits a year | Right / late / **false** alarms | Mean cost of a false alarm | False alarms cost a year | Large falls avoided: all, fast, slow (its share alone) | Rebound missed | Gain at the same exposure | Growth against holding | Owner's measure |
|---|---|---|---|---|---|---|---|---|---|
| **present filter** | 1.1 | 28% / 23% / **40%** | 5.0% | 3.4 | 26%, 17%, 35% (15%) | 42% | +0.9 | +0.8 | 14 of 30 |
| 10-month rule | 0.9 | 23% / 23% / **52%** | 6.1% | 3.9 | 43%, 23%, 56% (30%) | 70% | +0.7 | -0.2 | 10 of 30 |
| ema_50_200 | 0.4 | 27% / 36% / **36%** | 9.8% | 3.2 | 36%, 16%, 51% (27%) | 71% | +0.2 | -0.5 | 6 of 30 |
| ema_20_100 | 1.1 | 25% / 21% / **52%** | 5.8% | 4.6 | 49%, 36%, 54% (31%) | 68% | +0.5 | -0.3 | 11 of 30 |
| ema_10_50 | 2.1 | 22% / 13% / **59%** | 4.3% | 6.3 | 61%, 51%, 60% (34%) | 63% | +0.9 | -0.0 | 12 of 30 |
| high52 | 0.9 | 18% / 27% / **54%** | 6.2% | 4.5 | 57%, 46%, 58% (38%) | 83% | +0.3 | -0.9 | 5 of 30 |
| two_key | 1.2 | 30% / 22% / **45%** | 5.5% | 4.3 | 42%, 27%, 41% (22%) | 60% | +0.6 | +0.2 | 11 of 30 |
| vote | 1.1 | 24% / 21% / **52%** | 5.2% | 4.3 | 56%, 39%, 61% (31%) | 66% | +1.2 | +0.3 | 18 of 30 |
| kalman | 1.7 | 21% / 19% / **52%** | 3.8% | 4.6 | 59%, 49%, 61% (29%) | 62% | +1.9 | +1.2 | 24 of 30 |
| **page_hinkley** (the rule's pick) | 0.5 | 30% / 16% / **46%** | 14.2% | 4.8 | 64%, 52%, 72% (49%) | 61% | +1.4 | -0.6 | 9 of 30 |

What it did in ordinary setbacks, and where its costs arose (points a year against holding; minus = it gained):

| Tool | Sold in setbacks of 5 to 10% | of 10 to 15% | Net cost of exits outside falls of 10% (B1) | in falls of 10 to 15% | 15 to 20% | 20% and more |
|---|---|---|---|---|---|---|
| **present filter** | 7% | 23% | 1.7 | 0.2 | 0.1 | -2.6 |
| 10-month rule | 6% | 23% | 1.7 | 0.5 | 0.3 | -2.2 |
| ema_50_200 | 1% | 9% | 1.1 | 0.2 | 0.3 | -1.1 |
| ema_20_100 | 7% | 41% | 1.9 | 0.9 | 0.5 | -2.9 |
| ema_10_50 | 28% | 73% | 3.7 | 1.1 | 0.3 | -5.0 |
| high52 | 1% | 46% | 1.4 | 0.9 | 0.7 | -2.1 |
| two_key | 4% | 34% | 1.9 | 0.6 | 0.4 | -3.1 |
| vote | 10% | 43% | 1.7 | 0.8 | 0.4 | -3.2 |
| kalman | 18% | 54% | 2.0 | 0.7 | 0.2 | -4.1 |
| **page_hinkley** (the rule's pick) | 4% | 22% | 1.5 | 0.6 | 0.5 | -2.0 |

## Against the present filter

Paired, 95% intervals from 24 calendar windows with a large fall (32 windows for the yearly figures). * = outside the band for all 48 tools at once (max-t).

| Less the present filter | Large falls avoided, points | Fast falls | Slow falls | Gain at the same exposure | Growth | Cost of false alarms |
|---|---|---|---|---|---|---|
| 10-month rule | +17 (12 to 22)* | +6 (-0 to 12) | +21 (16 to 27)* | -0.3 (-1.2 to 0.8) | -0.9 (-2.1 to 0.5) | +0.5 (-0.9 to 1.8) |
| ema_50_200 | +9 (3 to 15)* | -1 (-9 to 6) | +16 (12 to 21)* | -0.7 (-1.6 to 0.1) | -1.3 (-2.3 to -0.5) | -0.2 (-1.4 to 0.9) |
| ema_20_100 | +23 (18 to 28)* | +19 (12 to 25)* | +19 (12 to 25)* | -0.4 (-1.6 to 0.9) | -1.1 (-2.5 to 0.5) | +1.2 (-0.4 to 2.7) |
| ema_10_50 | +35 (28 to 42)* | +34 (25 to 42)* | +26 (18 to 32)* | +0.0 (-1.6 to 1.6) | -0.8 (-2.6 to 1.2) | +3.0 (1.5 to 4.3)* |
| high52 | +31 (25 to 37)* | +29 (19 to 38)* | +23 (16 to 30)* | -0.7 (-1.9 to 0.6) | -1.6 (-2.8 to -0.3) | +1.1 (-0.4 to 2.6) |
| two_key | +16 (11 to 21)* | +10 (3 to 17) | +6 (-2 to 12) | -0.3 (-1.4 to 0.9) | -0.6 (-1.8 to 0.8) | +0.9 (-0.1 to 2.0) |
| vote | +30 (25 to 35)* | +22 (16 to 28)* | +27 (19 to 34)* | +0.2 (-1.0 to 1.6) | -0.4 (-1.9 to 1.3) | +0.9 (-0.6 to 2.3) |
| kalman | +33 (27 to 39)* | +32 (26 to 38)* | +27 (18 to 35)* | +1.0 (-0.4 to 2.4) | +0.4 (-1.1 to 2.2) | +1.2 (-0.1 to 2.5) |
| **page_hinkley** (the rule's pick) | +38 (30 to 46)* | +35 (25 to 45)* | +37 (30 to 45)* | +0.4 (-1.3 to 3.0) | -1.3 (-3.5 to 0.9) | +1.4 (-0.8 to 3.7) |

- **Better beyond chance: the share of large falls avoided.** 33 of 47 tools, 26 in fast falls and 31 in slow ones. Part of that is only being out more; what is left beyond the tool's own average share is in the noise table.
- **Not better beyond chance, for any tool: the gain at the same exposure** (best: kalman, +1.0, -0.4 to 2.4; max-t -1.1 to 3.1), and growth. Twelve tools grew less, beyond chance.
- **The price: false alarms.** None that protects better is shown to be cheaper; 20 are dearer beyond chance.
- The present filter in fast falls: 17% avoided, and holding its average share would have avoided 15%. **It does nothing there.** That is the owner's point, and he is right.

## Speed against false alarms: the frontier

Fast falls avoided against the yearly cost of false alarms. All tools: `tables/frontier.csv`.

| Tool | Fast falls avoided | Index's loss by the exit (mean fast fall 24%) | False alarms cost a year | Slow falls avoided |
|---|---|---|---|---|
| ema_50_200 | 16% | 20% | 3.2 | 51% |
| **present filter** | 17% | 19% | 3.4 | 35% |
| 10-month rule | 23% | 18% | 3.9 | 56% |
| vote | 39% | 13% | 4.3 | 61% |
| high52 | 46% | 11% | 4.5 | 58% |
| ema_20_100 | 36% | 14% | 4.6 | 54% |
| kalman | 49% | 11% | 4.6 | 61% |
| **page_hinkley** (the rule's pick) | 52% | 11% | 4.8 | 72% |
| vidya | 46% | 11% | 5.4 | 63% |
| speeds_crash | 46% | 11% | 5.4 | 58% |
| ema_10_50 | 51% | 10% | 6.3 | 60% |
| donchian | 74% | 6% | 9.1 | 83% |
| zlema | 74% | 5% | 10.3 | 62% |
| kama | 65% | 6% | 11.0 | 62% |
| macd | 62% | 3% | 17.5 | 58% |

- From the 10-month rule to about 50% of fast falls the price rises slowly (3.9 to 4.8 points). Beyond that it explodes: 6 points for 10/50, 9 to 11 for channels and quick averages, 17.5 for MACD; the quickest avoid 62% to 74%.
- The owner's EMAs: 10/50 is really quick, and sold in 73% of the setbacks of 10 to 15%; 20/100 is the calmer middle; 50/200 is no quicker than what we have.
- **The crash trigger from volatility was a disappointment.** Added to the present filter it doubled protection in fast falls (37%) and cost 0.6 points of growth. Volatility targeting and the hidden Markov model avoided *less* beyond their share than on random walks.

## The choice by the frozen rule

Inside all three bounds: ema_50_200, slope_t, efficiency, vol_target, semi_vol, page_hinkley, high52, parabolic. Highest score: **page_hinkley** (0.640; next high52 0.606).

| Case | Chosen | |
|---|---|---|
| as fixed | page_hinkley | 8 tools inside |
| bounds halved | page_hinkley | nothing inside, bounds doubled as the rule says; 8 tools inside |
| bounds doubled | page_hinkley | 36 tools inside |
| without 2007-09 | slope_t | 6 tools inside |
| without Europe | high52 | 7 tools inside |
| US market alone | kalman | 14 tools inside |
| from 2010 | divergence | 4 tools inside |
| falls of 30% and more | high52 | 8 tools inside |
| 2,000 draws of the calendar windows | page_hinkley 40%, high52 16%, ema_50_200 9%, semi_vol 8%, slope_t 7% | |

**How to read this.**
1. The pick survives halved and doubled bounds, and **not** other data. The protocol said beforehand what that means: *the evidence picks a family and not a tool.* The family is a trend reading over a few weeks to half a year.
2. It is a **narrow pass**: net cost in small setbacks 1.48 against a bound of 1.5. At 25 bp a trade it is 1.54, outside Europe 1.62: both would fail.
3. **The rule has a fault, seen only after the outcome.** Its score counts "out" as protection even if a tool is simply out all the time. I had expected bounds B1 and B3 to stop that; they did not, because in many countries shares earned little above cash. Page-Hinkley was invested 49% of the time; holding 49% always would have avoided 49% of the falls, against its 64%.
   B1 was also tighter than the present filter's own cost (1.68), so nearly every trend rule was shut out.
4. What a repair would give, *after the outcome and therefore no evidence*: score less that of the same share, bounds as fixed: high52; bounds doubled: **kalman**.

## Large falls, one by one

Rule's loss from the index's high to its low. US market:

| | 1929-32 | 1937-38 | 1973-74 | 1987 | 1998 | 2000-03 | 2007-09 | 2011 | 2015-16 | 2018 | 2020 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| index | -62% | -51% | -48% | -33% | -22% | -49% | -55% | -20% | -16% | -20% | -34% |
| **present filter** | -42% | -32% | -25% | -29% | -22% | -29% | -23% | -20% | -12% | -19% | -31% |
| 10-month rule | -18% | -22% | -8% | -25% | -16% | -17% | -8% | -14% | -12% | -8% | -20% |
| ema_50_200 | -17% | -24% | -11% | -24% | -16% | -7% | -14% | -16% | -14% | -15% | -34% |
| ema_20_100 | -15% | -17% | -10% | -28% | -7% | -26% | -12% | -18% | -20% | -8% | -16% |
| ema_10_50 | -16% | -23% | -7% | -10% | -9% | -23% | -8% | -13% | -11% | -6% | -13% |
| high52 | -5% | -10% | -1% | -14% | -9% | -21% | -9% | -13% | -18% | -14% | -13% |
| two_key | -22% | -31% | -21% | -30% | -8% | -26% | -11% | -13% | -18% | -7% | -21% |
| vote | -13% | -16% | -3% | -29% | -8% | -22% | -10% | -13% | -20% | -8% | -16% |
| kalman | -21% | -14% | +3% | -29% | -20% | -8% | -9% | -15% | -20% | -14% | -16% |
| **page_hinkley** (the rule's pick) | -34% | -31% | -16% | -17% | -23% | -7% | +3% | -15% | -12% | +1% | -13% |

Mean of the other 29 markets:

| | 1973-74 | 1987 | 1998 | 2000-03 | 2007-09 | 2011 | 2015-16 | 2018 | 2020 |
|---|---|---|---|---|---|---|---|---|---|
| index (falls counted) | -35% (1) | -35% (5) | -34% (17) | -37% (59) | -42% (50) | -25% (18) | -24% (22) | -20% (15) | -35% (19) |
| **present filter** | -18% | -35% | -23% | -22% | -20% | -21% | -18% | -15% | -32% |
| 10-month rule | -16% | -31% | -16% | -14% | -11% | -12% | -14% | -10% | -27% |
| ema_50_200 | -23% | -35% | -19% | -13% | -13% | -16% | -17% | -13% | -33% |
| ema_20_100 | -19% | -25% | -13% | -13% | -12% | -11% | -14% | -9% | -17% |
| ema_10_50 | -5% | -18% | -10% | -13% | -11% | -11% | -12% | -9% | -11% |
| high52 | -20% | -22% | -7% | -4% | -9% | -12% | -14% | -11% | -14% |
| two_key | -17% | -28% | -15% | -17% | -15% | -13% | -16% | -11% | -22% |
| vote | -9% | -21% | -12% | -13% | -11% | -12% | -15% | -10% | -16% |
| kalman | -14% | -12% | -11% | -14% | -10% | -12% | -16% | -11% | -16% |
| **page_hinkley** (the rule's pick) | +4% | -7% | -7% | -12% | -7% | -11% | -11% | -5% | -11% |

- **1987 was too fast for almost all**; of the tools above only 10/50, the 52-week high and Page-Hinkley lost clearly less in the US.
- **The price of coming back, per large fall, page_hinkley:** 29 log points saved to the low, then 16 of the 26 points of the next six months missed. Kalman 27 and 16; the present filter 14 and 11.

## By period

| Gain at the same exposure; growth against holding; large falls avoided | to 1969 | 1970-94 | 1995-2009 | 2010-21 |
|---|---|---|---|---|
| **present filter** | +0.8; +0.2; 26% | -0.0; -0.4; 25% | +3.4; +3.8; 32% | -1.4; -2.1; 21% |
| 10-month rule | +0.7; -0.8; 39% | -0.9; -1.8; 43% | +3.9; +3.8; 49% | -2.2; -3.7; 42% |
| ema_50_200 | +0.1; -1.2; 31% | -0.9; -1.7; 36% | +3.5; +3.5; 44% | -2.8; -4.2; 32% |
| ema_20_100 | +1.6; +0.1; 53% | -0.5; -1.3; 45% | +3.5; +3.3; 53% | -2.4; -3.9; 46% |
| ema_10_50 | +1.8; +0.1; 64% | +1.1; +0.3; 60% | +4.6; +4.3; 62% | -3.1; -4.8; 55% |
| high52 | +1.4; -0.1; 53% | +0.5; -0.6; 58% | +2.4; +2.0; 69% | -2.2; -4.2; 51% |
| two_key | +1.3; +0.5; 46% | -1.0; -1.6; 38% | +3.8; +4.0; 45% | -2.3; -3.3; 38% |
| vote | +2.8; +1.3; 60% | +0.9; +0.2; 58% | +4.1; +4.0; 55% | -2.1; -3.6; 45% |
| kalman | +3.0; +1.6; 59% | +1.9; +1.4; 66% | +5.5; +5.4; 60% | -2.0; -3.4; 45% |
| **page_hinkley** (the rule's pick) | +1.4; -1.3; 65% | +1.8; +0.5; 63% | +2.2; +1.1; 64% | +0.4; -2.6; 62% |

**From 2010 on no tool grew faster than holding.** Only two had a positive gain at the same exposure (divergence +1.5, page_hinkley +0.4). The protection was still there (45% to 62% avoided by the medium speeds, in 98 falls but only four calendar windows); what vanished is the payment for it, probably because falls were short and rebounds steep.

## Noise, neighbours, other checks

| Tool | Gain on 60 walks (t) | Gain on shuffled months (lowest to highest of the runs) | on shuffled days | Real gain | Falls avoided beyond its share: walks | shuffled months | real |
|---|---|---|---|---|---|---|---|
| **present filter** | -0.2 (-2.1) | -0.4 (-1.3 to +0.2) | -0.3 | +0.9 | +6 | +1 | +11 |
| 10-month rule | -0.2 (-1.1) | -0.3 (-1.3 to +0.9) | -0.5 | +0.7 | +14 | +3 | +13 |
| ema_50_200 | +0.0 (0.1) | -0.4 (-1.5 to +0.9) | -0.5 | +0.2 | +11 | -1 | +9 |
| ema_20_100 | -0.3 (-1.7) | -0.5 (-1.9 to +0.4) | -0.5 | +0.5 | +17 | +6 | +19 |
| ema_10_50 | -0.5 (-2.5) | -1.0 (-1.9 to -0.2) | -0.6 | +0.9 | +16 | +10 | +27 |
| high52 | -0.4 (-1.7) | -0.8 (-1.5 to +0.0) | -0.6 | +0.3 | +27 | +8 | +19 |
| two_key | -0.4 (-2.5) | -0.5 (-2.0 to +0.4) | -0.5 | +0.6 | +18 | +5 | +20 |
| vote | -0.3 (-1.7) | -0.9 (-1.0 to -0.8) | +0.3 | +1.2 | +18 | +9 | +25 |
| kalman | -0.1 (-0.8) | -0.9 (-1.6 to +0.2) | -0.4 | +1.9 | +13 | +10 | +30 |
| **page_hinkley** (the rule's pick) | +0.1 (0.7) | -0.5 (-1.0 to +0.5) | -0.2 | +1.4 | +6 | +3 | +14 |
| vol_shock | -0.4 (-2.1) | -1.5 (-2.4 to -1.0) | -0.3 | -0.6 | +23 | +13 | +12 |
| vol_target | -0.2 (-1.7) | -0.4 (-0.9 to -0.2) | -0.2 | -0.5 | +26 | +7 | +5 |
| hmm2 | -0.8 (-3.5) | -2.9 (-3.2 to -2.7) | -3.5 | -1.5 | +45 | +26 | +16 |
| macd | -1.8 (-7.4) | -2.9 (-3.6 to -1.9) | -2.4 | -1.7 | -1 | +8 | +9 |

- **Near zero, as it should be.** On random walks no tool gains anything; before trading costs every |t| is under 1.4. On shuffled history the highest is the jump model with +0.4 to +0.5 (two runs). Clearly negative beyond their costs: the hidden Markov model and vol_shock, which sit out the ordinary month after a wild one.
- **"Falls avoided" is never zero on noise**, because falls are picked afterwards. Beyond its share *and* beyond the larger noise figure: kalman 17 points, 10/50 11, page_hinkley 9, vote 7, present filter 5; **below noise**: the 52-week high (-8), volatility tools (-10 to -27), the hidden Markov model (-29).
- **Neighbours** (settings times 0.8 and 1.25): the gain moves by 0.35 points (one deviation). page_hinkley +1.7 and +1.0, kalman +1.9 and +1.7. No tool hangs on its exact setting.
- **Owner's measure in resampled histories** (finished months, mean of the markets): kalman 48%, vote 42%, page_hinkley 38%, 10-month rule 34%, present filter 29%. Stricter, the rule run again on 200 resampled US markets: kalman 32%, 200 days 34%, page_hinkley 10%, present filter 5%. **At best about one in three.**
- **Patience:** the longest stretch without a new high against holding was 13 years in the median market for most tools, 18 for page_hinkley.
- **Bitcoin**, 2013 to 2024 (falls of 50% and more, 10 of them): held 109% a year with a loss of 85%. No tool met the owner's measure. present filter 133%, loss 73%; page_hinkley 79%, 74%; kalman 103%, 80%.
- page_hinkley, kalman and high52 were written a second time in plain loops: same holdings on every day in five markets. Up to three more days of delay changed no gain by more than 0.3 points, so stale prices do not explain them.

## Verdict

1. **Better than the present filter beyond chance?** On one measure, yes: the share of large falls avoided, fast and slow, for most trend tools of medium speed. On return, no tool. Price: 1 to 3 points a year more in false alarms (inside chance for the calmer ones).
2. **The faster form by the rule: `page_hinkley`.** I pass it on because the rule was fixed, and advise against taking it unread: it is half out of the market, and it is not what "a good balance" describes.
3. **The lead has to decide one thing before the freeze:** keep the rule's pick, or replace it by `kalman`, saying in the pre-registration that it was named after the outcome of 48 tools. The European test would then be its first honest look. Both are written out below.
4. **What stays unknowable.** 291 falls of 20% and more are only **24 calendar windows**, or 31 separate events since 1928 (15 since 1987); in the US 23. Which of two similar tools is better cannot be told: their yearly results differ by 10 to 13 points in either direction, so on one market the measured gain of page_hinkley would need about 450 years to show, kalman's 300.
5. **What locked years could settle.** One market has a fall of 20% about every three years. Five years hold one or two. A test can *refute* (the form loses as much as holding in the one large fall), and check costs and the number of exits. It cannot show more return: over five years the noise is about 9 points a year either way.

## The chosen form, for `europe_smallcap_filter`

**By the rule: `page_hinkley`.** Module `scripts/nl/trend_toolkit/changepoint.py`, function `page_hinkley`; held share: `trend_toolkit.exposure("page_hinkley", d)`, with `d = trend_toolkit.common.frame(close, ret, rf)` of the signal index and its cash return.

| | |
|---|---|
| Input | daily total return R and cash return f of the signal index; r = ln(1+R) - ln(1+f) |
| Scaling | v = exponential mean of r squared, span 60 (weights normalised), root taken, at least 0.0001; x(t) = r(t) / v(t-1), cut at -8 and +8 |
| Centre | m = mean of x since the last alarm, today included; while in: max(m, 0), while out: min(m, 0); y = x - centre |
| Two sums | U = max(0, U + y - 0.1), D = max(0, D - y - 0.1); both from 0 |
| Out | D above **11.92**: out, both sums and the mean start again |
| Back in | U above 11.92: in, the same restart |
| Where the numbers come from | 0.1 is half of the drift looked for (0.2 daily deviations); 11.92 gives one false alarm in 504 days on a market without drift (Siegmund's formula, `cusum_limit(0.1, 504)`) |
| Trading | whole book; state of the close of t-1, traded at the close of t; starts in; no refit, no warm-up beyond the first days |

**Named after the outcome: `kalman`.** Module `filters.py`, function `kalman`, same call.

| | |
|---|---|
| Input, scaling | as above |
| Drift | for n = 20, 40, 60, 125, 250: M(t) = M(t-1) + g (x(t) - M(t-1)), g = 2/(n+1), started at the first x |
| Speed | every 252 sessions from the 505th on: the n with the smallest sum of squared errors x(t) - M(t-1) over all days so far; before that 60. In ten markets looked at it was mostly 125 (Indonesia 20) |
| State | p = normal distribution at M / root of g. Out when p falls under 0.30, back when p is 0.50 or more |

Development figures without any European index:

| 19 markets outside Europe | Return, largest loss (held) | Invested | Exits a year | Large falls avoided: all, fast, slow | Saved to the low, missed after it, log points | Net cost in small setbacks (B1) | False alarms cost | Gain at the same exposure: 10 bp, 25 bp | Growth against holding: 10 bp, 25 bp | Owner's measure |
|---|---|---|---|---|---|---|---|---|---|---|
| **page_hinkley** (the rule's pick) | 9.6%, -36% (10.1%, -63%) | 49% | 0.60 | 64%, 51%, 73% | 29, 16 | 1.62 | 5.0 | +1.5, +1.3 | -0.5, -0.7 | 6 |
| kalman | 12.1%, -34% (10.1%, -63%) | 69% | 1.80 | 60%, 49%, 64% | 28, 16 | 2.05 | 4.4 | +2.4, +1.8 | +1.6, +1.1 | 17 |
| high52 | 9.3%, -29% (10.1%, -63%) | 60% | 0.91 | 58%, 46%, 60% | 28, 22 | 1.41 | 4.5 | +0.4, +0.1 | -0.8, -1.0 | 4 |
| **present filter** | 11.2%, -43% (10.1%, -63%) | 84% | 1.02 | 26%, 16%, 35% | 14, 11 | 1.65 | 3.3 | +1.0, +0.7 | +0.8, +0.5 | 8 |

(On these 19 markets alone the frozen rule would pick high52, because page_hinkley misses B1. European indices to 2021 were part of the main choice.)

## Faults, deviations, looks

- The run on all markets was done twice, the second time **before any result of the first was opened**: a warning had pointed to one Bitcoin day with volume zero (cleaned), and costs had to be stored by window. The figures here are from the second run; the protocol was not changed after 00:30, before the first.
- Added after the main table was seen, no part of the choice: "beyond its share", the repaired score, the list of `kalman` as an alternative, the search for reasons in the noise.
- The parallel agent's candidate figures were not opened. Its exponential pairs are in this table too, at 10 bp.
- Country indices carry an assumed 2.5% dividend; index levels before funds existed could not be bought at these costs. Taxes are not in: every exit can bring one forward.
- Looks: 301 rows in `scripts/nl/trend_toolkit/trials.csv`. Tables without prices in `scripts/nl/trend_toolkit/tables/`. Tests: `tests/test_trend_toolkit.py`; the look-ahead tests pass for all 53 tools.

## All tools

| Tool | Exits a year | Right / late / **false** alarms | Mean cost of a false alarm | False alarms cost a year | Large falls avoided: all, fast, slow (its share alone) | Rebound missed | Gain at the same exposure | Growth against holding | Owner's measure |
|---|---|---|---|---|---|---|---|---|---|
| donchian | 2.8 | 16% / 5% / **71%** | 4.3% | 9.1 | 80%, 74%, 83% (57%) | 72% | +0.8 | -1.4 | 8 of 30 |
| bollinger | 2.4 | 19% / 10% / **60%** | 5.1% | 8.7 | 71%, 64%, 66% (48%) | 63% | +0.4 | -1.4 | 7 of 30 |
| zlema | 3.5 | 18% / 10% / **60%** | 4.2% | 10.3 | 71%, 74%, 62% (48%) | 53% | +0.5 | -1.3 | 8 of 30 |
| keltner | 2.0 | 22% / 11% / **59%** | 5.0% | 7.0 | 70%, 56%, 72% (43%) | 61% | +0.9 | -0.4 | 10 of 30 |
| donchian_ens | 5.3 | 12% / 12% / **65%** | 2.3% | 9.3 | 69%, 59%, 75% (49%) | 72% | -0.1 | -1.6 | 6 of 30 |
| supertrend | 4.3 | 18% / 10% / **59%** | 3.5% | 10.4 | 68%, 65%, 63% (42%) | 59% | +0.4 | -0.9 | 6 of 30 |
| kama | 5.2 | 16% / 12% / **58%** | 3.0% | 11.0 | 67%, 65%, 62% (39%) | 62% | +0.6 | -0.8 | 7 of 30 |
| hma | 6.0 | 15% / 11% / **59%** | 2.8% | 12.1 | 64%, 62%, 64% (41%) | 60% | +0.1 | -1.3 | 7 of 30 |
| **page_hinkley** (the rule's pick) | 0.5 | 30% / 16% / **46%** | 14.2% | 4.8 | 64%, 52%, 72% (49%) | 61% | +1.4 | -0.6 | 9 of 30 |
| cusum | 0.4 | 24% / 29% / **40%** | 17.4% | 4.2 | 63%, 50%, 72% (53%) | 76% | +0.3 | -1.8 | 5 of 30 |
| ema_10_50 | 2.1 | 22% / 13% / **59%** | 4.3% | 6.3 | 61%, 51%, 60% (34%) | 63% | +0.9 | -0.0 | 12 of 30 |
| macd | 9.8 | 13% / 12% / **57%** | 2.6% | 17.5 | 60%, 62%, 58% (50%) | 55% | -1.7 | -3.7 | 4 of 30 |
| kalman | 1.7 | 21% / 19% / **52%** | 3.8% | 4.6 | 59%, 49%, 61% (29%) | 62% | +1.9 | +1.2 | 24 of 30 |
| tsmom_multi | 6.3 | 14% / 14% / **54%** | 2.0% | 8.5 | 59%, 50%, 66% (38%) | 66% | +0.4 | -0.6 | 9 of 30 |
| vidya | 2.2 | 18% / 19% / **58%** | 3.2% | 5.4 | 59%, 46%, 63% (31%) | 67% | +0.8 | +0.0 | 17 of 30 |
| high52 | 0.9 | 18% / 27% / **54%** | 6.2% | 4.5 | 57%, 46%, 58% (38%) | 83% | +0.3 | -0.9 | 5 of 30 |
| frama | 7.6 | 17% / 15% / **54%** | 3.0% | 15.6 | 56%, 56%, 58% (41%) | 57% | -1.8 | -3.2 | 3 of 30 |
| speeds_crash | 1.8 | 19% / 17% / **57%** | 4.0% | 5.4 | 56%, 46%, 58% (33%) | 70% | +0.4 | -0.4 | 9 of 30 |
| vote | 1.1 | 24% / 21% / **52%** | 5.2% | 4.3 | 56%, 39%, 61% (31%) | 66% | +1.2 | +0.3 | 18 of 30 |
| sma_200 | 1.6 | 18% / 24% / **55%** | 3.8% | 4.7 | 53%, 34%, 62% (30%) | 72% | +0.7 | -0.1 | 14 of 30 |
| bocpd | 2.0 | 18% / 18% / **56%** | 3.9% | 5.7 | 52%, 44%, 51% (26%) | 57% | +0.2 | -0.4 | 7 of 30 |
| jump_model | 0.6 | 21% / 26% / **49%** | 9.2% | 4.0 | 52%, 38%, 54% (38%) | 68% | -0.1 | -1.2 | 7 of 30 |
| ema_20_100 | 1.1 | 25% / 21% / **52%** | 5.8% | 4.6 | 49%, 36%, 54% (31%) | 68% | +0.5 | -0.3 | 11 of 30 |
| speeds | 1.3 | 21% / 19% / **57%** | 4.5% | 4.5 | 49%, 35%, 56% (30%) | 65% | +0.6 | -0.1 | 11 of 30 |
| tsmom_12 | 2.5 | 14% / 19% / **51%** | 2.6% | 4.5 | 47%, 33%, 62% (34%) | 74% | +0.6 | -0.4 | 8 of 30 |
| l1_filter | 0.9 | 25% / 19% / **53%** | 7.2% | 4.7 | 46%, 24%, 61% (33%) | 69% | +0.2 | -0.9 | 8 of 30 |
| turn_blend | 1.6 | 18% / 16% / **56%** | 4.5% | 5.3 | 45%, 37%, 53% (33%) | 60% | +0.1 | -0.7 | 6 of 30 |
| grossman_zhou | 1.4 | 14% / 27% / **56%** | 3.8% | 4.4 | 43%, 35%, 46% (30%) | 73% | -0.2 | -0.8 | 5 of 30 |
| 10-month rule | 0.9 | 23% / 23% / **52%** | 6.1% | 3.9 | 43%, 23%, 56% (30%) | 70% | +0.7 | -0.2 | 10 of 30 |
| two_key | 1.2 | 30% / 22% / **45%** | 5.5% | 4.3 | 42%, 27%, 41% (22%) | 60% | +0.6 | +0.2 | 11 of 30 |
| filter_rule | 1.4 | 35% / 22% / **41%** | 6.6% | 5.7 | 42%, 36%, 41% (21%) | 53% | +0.6 | +0.0 | 6 of 30 |
| adx | 3.6 | 15% / 17% / **55%** | 2.7% | 6.9 | 41%, 39%, 37% (22%) | 43% | -1.2 | -1.7 | 3 of 30 |
| hmm2 | 4.1 | 19% / 17% / **46%** | 3.3% | 8.5 | 40%, 42%, 30% (24%) | 60% | -1.5 | -1.9 | 3 of 30 |
| present_crash | 2.0 | 23% / 22% / **45%** | 4.0% | 5.3 | 39%, 37%, 38% (20%) | 57% | +0.4 | +0.2 | 13 of 30 |
| climax | 1.1 | 24% / 19% / **54%** | 5.9% | 4.8 | 39%, 26%, 43% (25%) | 53% | -0.0 | -0.9 | 3 of 30 |
| sma_50_200 | 0.6 | 27% / 20% / **50%** | 8.4% | 3.7 | 38%, 16%, 57% (30%) | 71% | +0.4 | -0.6 | 9 of 30 |
| turn_dyn | 1.3 | 20% / 16% / **49%** | 5.8% | 5.0 | 36%, 27%, 42% (25%) | 56% | -0.2 | -0.9 | 9 of 30 |
| ema_50_200 | 0.4 | 27% / 36% / **36%** | 9.8% | 3.2 | 36%, 16%, 51% (27%) | 71% | +0.2 | -0.5 | 6 of 30 |
| vol_inverse | 1.5 | 20% / 15% / **50%** | 5.0% | 4.8 | 33%, 35%, 26% (23%) | 48% | -0.9 | -1.1 | 2 of 30 |
| hp_filter | 0.5 | 32% / 25% / **41%** | 9.2% | 3.3 | 32%, 14%, 43% (23%) | 61% | +0.3 | -0.4 | 8 of 30 |
| slope_t | 0.3 | 30% / 27% / **40%** | 10.9% | 2.4 | 30%, 12%, 47% (28%) | 60% | +0.7 | -0.2 | 9 of 30 |
| turn_126_21 | 1.3 | 28% / 23% / **41%** | 4.7% | 4.0 | 29%, 13%, 41% (18%) | 48% | +0.8 | +0.5 | 14 of 30 |
| **present filter** | 1.1 | 28% / 23% / **40%** | 5.0% | 3.4 | 26%, 17%, 35% (15%) | 42% | +0.9 | +0.8 | 14 of 30 |
| turn_daily | 2.2 | 26% / 22% / **40%** | 3.9% | 5.4 | 25%, 14%, 35% (15%) | 46% | +0.5 | +0.3 | 11 of 30 |
| semi_vol | 0.5 | 22% / 25% / **47%** | 6.3% | 2.3 | 23%, 24%, 17% (15%) | 35% | -0.4 | -0.3 | 3 of 30 |
| vol_shock | 1.8 | 24% / 28% / **38%** | 3.4% | 4.1 | 20%, 23%, 13% (8%) | 34% | -0.6 | -0.4 | 1 of 30 |
| range_vol | 0.7 | 22% / 21% / **45%** | 5.6% | 2.7 | 20%, 21%, 15% (12%) | 29% | -0.5 | -0.4 | 2 of 30 |
| vol_target | 0.3 | 23% / 27% / **43%** | 8.5% | 1.9 | 19%, 21%, 13% (14%) | 33% | -0.5 | -0.4 | 2 of 30 |
| divergence | 1.9 | 3% / 0% / **57%** | 4.8% | 5.3 | 18%, 25%, 9% (24%) | 10% | -0.6 | -1.8 | 0 of 30 |
| parabolic | 0.7 | 6% / 4% / **72%** | 2.0% | 1.1 | 8%, 12%, 1% (4%) | 4% | -0.3 | -0.4 | 0 of 30 |
| efficiency | 0.8 | 31% / 46% / **19%** | 3.3% | 1.7 | 7%, 5%, 4% (1%) | 17% | -0.9 | -0.9 | 0 of 30 |
| range_bands | 3.0 | 13% / 5% / **49%** | 3.1% | 5.0 | 6%, 4%, 10% (13%) | 12% | -1.0 | -1.8 | 0 of 30 |
| logit | 0.9 | 19% / 24% / **43%** | 4.3% | 2.7 | 5%, 8%, 7% (6%) | 19% | -1.1 | -1.2 | 0 of 30 |

Five tools at their own, shorter span (highs, lows or volume needed) beside the present filter on the same days: `tables/all_tools.csv`.

## After the locked read on a European fund

Added 28 December 2026. `europe_smallcap_filter` read the Xtrackers MSCI Europe Small Cap fund once, January 2022 to November 2026, after 25 basis points (`next-level/results/europe_smallcap_filter/RESULT.md`). The fund held made +3.5% a year, largest loss -32.6%.

| Toolkit form | Growth a year, largest loss | Invested | Reading |
|---|---|---|---|
| `page_hinkley` (the frozen rule's pick) | -3.4%, -27.2% | 42% | AGAINST |
| `kalman` (named after the outcome) | -1.2%, -27.8% | 84% | NOT SHOWN |
| `vote` (beside, no verdict) | -0.1%, -19.1% | 80% | none |

**The toolkit's pick failed out of sample.** This is one fund market and one large fall; none of the three was better on both growth and loss than its own average share held all the time.
