"""models-r12: 10,000 dollars of a staked token as margin for a coin-settled short of its coin.

Arithmetic of the contract only, no market data. ``share`` = part of the token's value the exchange
counts. Gains and losses of the short are booked in the coin; a loss is a debt in the coin, since
the account holds the token. Keeping margin: 1% of the position (assumption).
"""

from __future__ import annotations

KEEP, MONEY, COIN = 0.01, 10_000.0, 2_000.0
TOKENS = MONEY / COIN


def state(rise: float, token: float = 1.0, share: float = 0.85) -> tuple[float, float, float]:
    """(what is left in dollars, debt in dollars, spare margin in dollars) at coin price x rise."""
    price = COIN * rise
    booked = MONEY * (1 / price - 1 / COIN)  # in coins
    left = TOKENS * token * price + booked * price
    spare = TOKENS * token * share * price + booked * price - KEEP * MONEY
    return left, max(-booked, 0) * price, spare


def closed_at(share: float, token: float = 1.0) -> float:
    """Rise of the coin at which the short is closed by force."""
    counted = share * token
    return (1 - KEEP) / (1 - counted) if counted < 1 else float("inf")


if __name__ == "__main__":
    print(
        "share counted | closed at the coin's price x | the same with the token 7% below its coin"
    )
    for s in (0.50, 0.80, 0.85, 0.90, 0.95):
        print(f"  {s:.2f} | {closed_at(s):.2f} | {closed_at(s, 0.93):.2f}")
    print("case (share 0.85) | left | debt | spare margin")
    for name, rise, token in (
        ("nothing moves", 1, 1),
        ("coin doubles", 2, 1),
        ("coin halves", 0.5, 1),
        ("token 7% below", 1, 0.93),
        ("coin down 30%, token 7% below", 0.7, 0.93),
        ("coin doubled, then token 7% below", 2, 0.93),
        ("token printed 88% below", 1, 0.12),
    ):
        a, b, c = state(rise, token)
        print(f"  {name} | {a:,.0f} | {b:,.0f} | {c:,.0f}")
    print("interest on the debt after a doubling at 0.05% a day:", MONEY * 0.0005 * 30, "a month")
    for rate in (11, -11, -50):
        print(f"funding at {rate}% a year, one month: {MONEY * rate / 1200:+.0f} dollars")
    print("bill on one dollar: year, T-bills, needed for 4 above, reward of ether after 10%, rest")
    for y, bills, reward in ((2022, 2.02, 4.6), (2023, 5.07, 3.8), (2024, 4.97, 3.0)):
        need = bills + 4 + 0.38
        print(f"  {y} | {bills:.1f} | {need:.1f} | {reward * 0.9:.1f} | {need - reward * 0.9:.1f}")
