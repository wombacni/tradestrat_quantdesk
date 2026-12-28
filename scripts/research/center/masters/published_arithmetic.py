"""Arithmetic on PUBLISHED figures only. No price of the store is read and no rule is run.

Sources, read 28 Dec 2026: table 1 of Kakushadze, "101 Formulaic Alphas" (arXiv 1601.00991), and the
calendar-year returns on the pages of two mutual funds (hennessyfunds.com, Investor class, net).
"""

import math
import statistics as st

# 101 formulas: mean pairwise correlation, count, yearly return, daily turnover, daily volatility
RHO, N, RET, TURN, SIGMA = 0.1586, 101, 0.06015, 0.5456, 0.001747

GROWTH = [31.33, 3.67, 37.72, 5.30, 12.14, -4.71, 45.82, 16.65, 11.96, 10.42, -2.18, -43.69, 10.29,
          11.50, -10.78, 30.31, 35.89, 13.82, -1.09, 8.37, 16.60, -21.22, 20.70, 17.73, 28.89,
          -4.93, 19.58, 31.64, 4.78]  # 1997 to 2025
R2000 = [22.36, -2.55, 21.26, -3.02, 2.49, -20.48, 47.25, 18.33, 4.55, 18.37, -1.57, -33.79, 27.17,
         26.85, -4.18, 16.35, 38.82, 4.89, -4.41, 21.31, 14.65, -11.01, 25.52, 19.96, 14.82, -20.44,
         16.93, 11.54, 12.81]
SP500 = [33.36, 28.58, 21.04, -9.10, -11.89, -22.10, 28.68, 10.88, 4.91, 15.79, 5.49, -37.0, 26.46,
         15.06, 2.11, 16.0, 32.39, 13.69, 1.38, 11.96, 21.83, -4.38, 31.49, 18.40, 28.71, -18.11,
         26.29, 25.02, 17.88]
MIDCAP30 = [14.10, 32.74, 11.91, 6.69, -33.10, 24.67, 27.26, 4.05, 14.10, 29.63, 16.44, 0.02, 5.82,
            20.51, -22.78, 15.76, 23.37, 27.22, 2.79, 30.78, 34.29, 2.68]  # 2004 to 2025
RUSSELL_MID = [20.22, 12.65, 15.26, 5.60, -41.46, 40.48, 25.48, -1.55, 17.28, 34.76, 13.22, -2.44,
               13.80, 18.52, -9.06, 30.54, 17.10, 22.58, -17.32, 17.23, 15.34, 10.60]


def growth(years):
    """Compound return a year in percent."""
    return (math.exp(sum(math.log(1 + y / 100) for y in years) / len(years)) - 1) * 100


def compare(name, fund, index, first):
    lead = [a - b for a, b in zip(fund, index, strict=True)]
    mean, sd, k = st.mean(lead), st.stdev(lead), len(lead)
    print(f"{name}: {k} years, lead {mean:.2f}, sd {sd:.1f}, t {mean / sd * k**0.5:.2f}, "
          f"visible {2.8 * sd / k**0.5:.1f}, unread 4.9 years {2.8 * sd / 4.9**0.5:.1f}")
    for i in range(k - 3):
        print(f"  from {first + i}: fund {growth(fund[i:]):.1f}, index {growth(index[i:]):.1f}")


def formulas():
    net = math.sqrt(RHO + (1 - RHO) / N)
    print(f"one formula: {RET / 252 / TURN * 1e4:.1f} bp earned per dollar traded, before costs")
    print(f"netted: factor {net:.2f}, {RET / net * 100:.1f}% a year on one dollar gross")
    for turnover in (0.4, 0.55):
        for keep in (1, 0.5, 0.42, 0.25):
            gross = RET / net * keep
            after = {c: round(100 * (gross - 252 * turnover * c / 1e4), 1) for c in (1, 3, 5, 8)}
            print(f"  turnover {turnover}, kept {keep}: gross {100 * gross:.1f}, "
                  f"after bp a side {after}, break-even {gross / 252 / turnover * 1e4:.1f}")


if __name__ == "__main__":
    formulas()
    compare("Growth against Russell 2000", GROWTH, R2000, 1997)
    compare("Growth against S&P 500", GROWTH, SP500, 1997)
    compare("Mid Cap 30 against Russell Midcap", MIDCAP30, RUSSELL_MID, 2004)
    compare("Mid Cap 30 against S&P 500", MIDCAP30, SP500[7:], 2004)
