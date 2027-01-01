# Round `momentum-r12`: currencies, metals, oil and foreign indices by the minute

Opened 1 January 2027. Stage `scouting`. The first round built by "depth before speed" (handbook, section 4, point 8): foundation, ground, workshop on a part drawn by lot, then one rule and one test. **No return has been computed yet.**

## What I change after the last feedback

- Round 11: terms are read before the round is opened. Here the terms were on record (`ef_fx_minutes`), and robots.txt was read again alone before the first request.
- Head, 1 January, with the owner's word: no list of indicators and one look, but four or five mechanisms taken apart link by link.
- Round 10: a near miss on the years that chose a rule is no half success. So the other half is locked by the loader itself, not by good will.

## 1. The halves, drawn before any return

Program `r12_halves.py`, result `config/research/mo_minutes_ground.yaml`. The seed is the hash of the head's commit 3c690d16, so nobody here chose it. It was drawn once.

- **Years in neighbouring pairs, one of each for learning:** 2000, 2002, 2004, 2007, 2009, 2011, 2013, 2014, 2016, 2018, 2021. Closed: 2001, 2003, 2005, 2006, 2008, 2010, 2012, 2015, 2017, 2019, 2020. Both halves hold early and late years.
- **Instruments by what moves them, not by pair** (EURJPY and EURUSD hold the same euro): one of each of eight groups is withheld in all years: the pound, the New Zealand dollar, the Norwegian and the Czech crown, the rand, gold, the French and the Hong Kong index.
- **For learning without a lot and never counted in the test,** because this desk has read them before: the yen, the two US indices, the German index. The euro and oil are for learning without a lot because nothing else can take their place; they count in the test on the closed years.
- **Of no use:** pegged currencies (Danish crown, Hong Kong dollar) and the dollar index, a basket of the others.
- **What the workshop may see:** learning instruments in learning years; a cross only when both its currencies are for learning. Its share of the whole is given in section 3 once the files are in.
- **What stays closed until the test:** everything else. Of it only the times of the bars are read (holes, clock), never a price, not even the size of a move. That a level agrees with the official daily rate there is checked inside the test, as its first step.
- **At the border of a year** no signal may look back into a closed year: a rule warms up inside the learning year, and every position ends with it. The same will hold in the test.
- **Not clean, said openly:** daily closes of most of these markets were read here to 2021 by rules over weeks and months (`x_futures_eight_signals`, the trend records). Papers we read used the same years. Unread is what happens within the day. Euro and pound were looked at once, from 3:00 to 9:55 Tokyo time in 2000 to 2014 (`ef_gotobi_fix`).

## 2. Who must trade here, and what is known about it

Two notes carry this section: [`momentum-r12_sources.md`](../notes/momentum-r12_sources.md) (sources, how much of each was read, 22 rules others have used) and [`momentum-r12_costs.md`](../notes/momentum-r12_costs.md). Seven sources were read in full by the scout, two more by me (Krohn, Mueller and Whelan 2024 on interest and hours; Knuteson 2020 on shares by night), one in its decisive parts (FCA 2018 on the London fix). All figures are before costs unless said; 1 bp is a hundredth of a per cent.

**The ground in one paragraph.** Currencies trade from Sunday 17:00 to Friday 17:00 New York time without a break. There is no closing auction. In its place stand a few minutes a day at which a reference rate is taken (9:55 Tokyo, 14:15 Frankfurt, 16:00 London) and one minute at which interest is booked (17:00 New York). Whoever needs the reference rate must trade near it, whatever the price. Contracts on share indices trade through the night, but the shares behind them only by day, so risk changes hands at the home opening and the home close. The dealers in between take the other side and want to be paid for it. The pay is a few bp a day. **The wall is the cost:** the large markets cost a small account 0.4 to 1.5 bp for a round trip, oil and silver 3 to 4, Scandinavian and East European currencies 5 to 16. So nothing that earns 2 bp once a day can work in a crown or a forint, and nothing that trades ten times a day can work anywhere.

### First: the dollar's day
- **Who must.** Importers, funds and companies that want dollars at the reference rate. They order before it; the dealer buys dollars ahead and sells them at it.
- **What is seen.** The dollar rises towards each reference rate and falls after it, nine currencies, 1999 to 2019: -2.0 bp until Tokyo, +2.1 after it, -1.7 until Frankfurt's, +1.8 after London's (Krohn, Mueller, Whelan; foreign currency against the dollar). On Japanese holidays the Tokyo turn is nearly gone, and before the London rate existed there was no turn there. That is the best evidence of a cause in the whole note.
- **The second cause, interest.** It is booked only at 17:00 New York. High-rate currencies fall from 17:00 to 7:00 by about what they pay (3.45% a year) and rise by the same between 7:00 and 17:00 (t 2.8; 1999 to 2023). Who holds them only by day pays no overnight charge and takes the half that rises. This is no carry trade: no interest is earned.
- **Against.** At the prices a customer gets, the European leg lost money (-1.0 bp a day in the pound, -7.3 in the Australian dollar, 2006 to 2019). All legs halved after 2013 (0.6 to 1.25 bp in 2014 to 2019). The turning back in the 15 minutes after the London rate is gone since the window was widened in 2015 (FCA). Only the euro ever paid after interbank cost.

### Second: shares by night and by day
- **Who must.** Nobody is known for certain. Dealers who took over stock at the close want to be rid of it by the next opening and are paid for the night (New York Fed, for the US). Small investors buy at the opening (Lou, Polk, Skouras; not read).
- **What is seen.** Indices of some twenty countries rose by night and fell by day for decades. In the US this ended about 2008, abroad it went on to 2020 (Knuteson, a chart without errors or costs, by an author who suspects fraud; the picture counts, not his reading). Japanese index contracts tend to give back by day what America did in the night (search summaries only).
- **Against.** In index levels the opening is stale: shares that have not traded yet still carry yesterday's price. In a contract that trades all night this fault falls away, and perhaps the effect with it. Holding by night costs 2.5% a year over the money rate. The one well-measured piece, 2:00 to 3:00 New York time in the US, was zero in 2021 to 2025.

### Third: hedgers before the close
- **Who must.** Sellers of options and leveraged funds have to buy after a rise and sell after a fall before the day ends.
- **What is seen.** In over 60 futures the last half hour goes the way the day went, 1974 to 2020; not limited to shares (Baltussen and others; ratios of 0.87 to 1.73 by kind of market, by a second hand). It is limited to that half hour.
- **Against.** This desk found it in the US before publication and nothing after May 2024 (`ma_band_true_cost`); in the DAX nothing after costs. Options on oil, silver or the Nikkei are smaller than on the S&P. Costs of one trade a day.

### Fourth: month-end
- **Who must.** Funds with foreign shares and a fixed hedge. If their market rose over the month they must sell its currency at the last London rate of the month.
- **What is seen.** 14 bp for each 10% of lead, in the hour before; 72% of the move is back by the next noon (Melvin and Prins, 2004 to 2012). Trading at that minute was still raised to 2021 (LSEG).
- **Against.** Twelve days a year. Nothing measured after 2015.

### Fifth: hurried orders in thin hours
- **Who must.** Holders with a stop order, and holders of borrowed positions. Their orders sit just beyond round numbers and hit when nobody is there.
- **What is seen.** Moves go on for minutes to two hours after such a level breaks, by under 1 bp (Osler 2002, 1996 to 1998). Large weekend gaps in currencies partly turn back in the following week (Dao and others 2016, abstract; after costs, they say). After large moves in currency futures prices turned (Amini and others 2006, abstract).
- **Against.** Mostly smaller than cost; in thin hours the cost is 1.5 to 6 times as high, and our files hold only the bid.

### What we leave out
Trend over weeks and months (about zero since 2009 in the sources, and closed by the owner for futures) serves as a yardstick only. Carry held over night, the same. Round numbers as such: under 1 bp. The roll of oil funds: our files hold one series. The gold auctions: gold is withheld.

### What follows for the workshop
1. The gain of one trade is 1 to 4 bp at best. So the same money must be used several times a day, in different markets at their own hours. The book is a **timetable**, and that is also the reason why a small account might still find something: tedious, small, at hours when nobody is awake.
2. Conditions are worth more than hours: a leg that earns 1.5 bp on average may earn 4 on the days when somebody is known to be forced. That is the thing to look for, and the thing most easily made up.
3. An honest expectation: what the sources show is halved after 2013 and lies near the cost today.

## 3. The ground

The load ended for good at file 333 of 913 (second empty answer, the head's ruling). What came is a fair sample by the lot: 23 instruments and the three from `ef_fx_minutes`. Data sheet: [`mo_minutes_ground`](../../../../next-level/data/mo_minutes_ground.md).

| Unit | For learning | Withheld | Not there |
|---|---|---|---|
| Currencies against the dollar | euro, franc, Australian dollar and Canadian dollar (each from two crosses), lira; the yen as a signal only | pound, New Zealand dollar, Norwegian and Czech crown, rand | Swedish crown, Singapore dollar, forint, zloty, peso |
| Share indices | Nikkei, Australia, Euro Stoxx to January 2019; the Nasdaq, which does not count | none | S&P, DAX, FTSE, CAC, Hang Seng |
| Oil, metals | Brent | gold to December 2018 | WTI, silver |

- **Clock** proved for every file from the times of its bars alone, in both halves: New York, from 2019 on with Europe's dates. In the learning part the level confirms it: 0.4 to 3 bp from the official rate at its own minute, four to ten times as much an hour off.
- **Holes:** of no weight from 2004 on. 2000 to 2003 lack 35 to 75 days a year and a quarter of the minutes; they are shown apart.
- **A day's swing against the cost of a round trip** (middle day, learning part 2011 to 2021): large currencies 50 to 110 bp against 0.8 to 1.3; Nikkei 150 to 210 against 1.3; Australia 100 to 160 against 1.3; Euro Stoxx 115 to 205 against 2.7; Brent 140 to 340 against 3.3; lira 80 to 160 against 2.6 today and a multiple of it then.
- **How many separate things:** eight large currencies (the yen not counted), three small ones, three indices, oil, gold: 16, of which 15 have at least eight years.

### What question this ground can still carry
Not "currencies, metals, oil and indices". With three indices, one oil and one gold nothing can be said about those kinds as a whole. What is complete is **the large currencies against the dollar**: euro, franc, Australian and Canadian dollar for learning; pound, New Zealand dollar and Norwegian crown withheld; only Sweden is missing among the nine on which the best supported mechanism was found. So:

> **Does the dollar's day, its fixed hours of reference rates and interest booking, leave a private account more than its cost in the large currencies, in a timetable learned on one half of the years and tested on the other?**

The three indices and oil may be looked at in the workshop and may join the timetable if their own mechanism holds; they carry no claim of their own.

**What the closed years can show** (11 years, about 2,700 days, of them 1,290 from 2012 on). A leg of some hours in a basket of four to seven currencies swings about 25 to 30 bp a day (my estimate from the day's swing, to be measured in the learning part). Seen in 80 of 100 cases: 1.4 bp a day over all closed years, 1.8 bp from 2012 on. After a cost of about 1 bp that is what 4% a year needs from one leg used every day. So the sample can decide the claim, if only just.

## The head's word on the smaller question (1 January 2027, night, no return read)

1. **The load is over;** the ruling was kept to the letter, and the two empty answers look like the ends of the series. Nothing more is asked there.
2. **The smaller question is accepted:** the dollar's day in the large currencies. It is a true question on a complete field instead of a large one on four markets.
3. **It starts with a handicap I want on the page:** it is published, its hours are known to everybody, no wall is named, and it halved after 2013. The payment days (`ef_gotobi_fix_now2`) had the same look and were gone by 2023. So the **first thing** the workshop looks at is the breaking one: in the learning years after 2013 (2014, 2016, 2018, 2021), does any leg bring more before cost than its round trip costs a small account? If none does, in the basket and with its error, the round goes to the outside reader and ends; the closed half then stays unread.
4. **At most 100 looks,** with a plan of how they are spent, as in `events_flow-r12`.
5. **First odds** of the head for the smaller question: 1 in 4 that something is left before cost after 2013, **1 in 20** that a timetable earns 4% a year above bills after cost on the closed years.
