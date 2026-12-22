# tech_momentum: development run against the blind re-implementation

Development, 3 January 2005 to 31 December 2018. Numbers: `reimplementation.json` (repeated run), `reimplementation_dev_run1.json` (first run). Compared by the lead, `scripts/tech/finish/compare_reimpl.py`.

- **Criterion 9 is met:** daily correlation of the grid average 0.999999, Sharpe 0.4034 against 0.4030. Benchmarks B1 to B4, X7, X7b and six of the eight cells agree to rounding error, rows and weights included.
- **Bug found this way, fixed before any locked read.** In a fully invested book a held stock below the 25% band asks for a reset, but there is no cash. The developer's code cut the reset to nothing, and rounding noise (1e-16) still counted as an order. That wrote 4 to 16 rows per cell without a trade, against the text ("no row on a fill day without an order").
  Effect on the Sharpe ratio 0.001 on the average and at most 0.005 in a cell. The 86 rows of the first run are marked invalid; the run was repeated once with nothing else changed.
- **Remaining difference: ties.** Two quality cells and one cell of X1 differ from the first exact tie on (HPQ and WY on 8 June 2007: rank sum 95 each; JNJ and WM on 12 August 2016: 225; AZO and DTE on 3 September 2010: 159). The text says ties by ticker, which the developer's code does. The re-implementation compared unrounded means and picked the other name.
  Effect on a cell at most 0.002. The developer's version stands.
- **Known oddity, same in both:** the excluded price range of Prologis (2003 to 2011) lies inside its series, so in late 2011 and 2012 its indicators look across eight years. The US text has no rule for holes, only the foreign text has. Six cells held the stock from November 2011 to May 2012. Not changed after the fact.
