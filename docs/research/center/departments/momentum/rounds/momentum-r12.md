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
