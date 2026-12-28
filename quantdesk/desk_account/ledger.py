"""Books of the desk account: money, parts, positions and trades. Pure arithmetic, no network.

A book holds signed quantities by part (`2026-06`, `h06`, `own`). A trade nets the parts of one
symbol, pays its cost on the net amount and is logged once. Value = cash + quantity x price, also
for shorts: a short sale adds its proceeds to the cash.
"""

from __future__ import annotations

from dataclasses import dataclass, field

TRADE_FIELDS = ("time", "book", "symbol", "side", "qty", "price", "value", "cost", "why")


@dataclass
class Book:
    id: str
    cash: float
    parts: dict[str, dict[str, float]] = field(default_factory=dict)
    entry: dict[str, dict] = field(default_factory=dict)       # symbol -> price, date of the net
    costs: float = 0.0
    funding: float = 0.0
    n_trades: int = 0

    def net(self) -> dict[str, float]:
        out: dict[str, float] = {}
        for part in self.parts.values():
            for s, q in part.items():
                out[s] = out.get(s, 0.0) + q
        return {s: q for s, q in out.items() if abs(q) > 1e-12}

    def value(self, prices: dict[str, float]) -> float:
        return self.cash + sum(q * prices[s] for s, q in self.net().items())

    def rebalance(self, targets: dict[str, dict[str, float]], prices: dict[str, float], time: str,
                  rate, why: str, least_usd: float = 0.0) -> list[dict]:
        """Bring the named parts to ``targets`` ({part: {symbol: quantity}}); a symbol a part no
        longer names is closed. ``rate``: cost as a share, a number or a function of the symbol."""
        before = self.net()
        old = {p: dict(self.parts.get(p, {})) for p in targets}
        for p, new in targets.items():
            self.parts[p] = {s: q for s, q in new.items() if q}
        rows = []
        for s in sorted({s for p in targets for s in (*old[p], *targets[p])}):
            have, want = before.get(s, 0.0), self.net().get(s, 0.0)
            dq = want - have
            usd = abs(dq) * prices[s]
            if usd < least_usd and want:            # too small: the parts keep what they had
                for p in targets:
                    if s in old[p]:
                        self.parts[p][s] = old[p][s]
                    else:
                        self.parts[p].pop(s, None)
                continue
            if usd < 1e-9:
                continue
            cost = usd * (rate(s) if callable(rate) else rate)
            self.cash -= dq * prices[s] + cost
            self.costs += cost
            self.n_trades += 1
            self._enter(s, have, want, prices[s], time)
            rows.append({"time": time, "book": self.id, "symbol": s,
                         "side": "buy" if dq > 0 else "sell", "qty": abs(dq), "price": prices[s],
                         "value": usd, "cost": cost, "why": why})
        return rows

    def _enter(self, s: str, have: float, want: float, price: float, time: str) -> None:
        if abs(want) < 1e-12:
            self.entry.pop(s, None)
        elif have * want <= 0:                                  # opened or turned
            self.entry[s] = {"price": price, "date": time[:10], "time": time}
        elif abs(want) > abs(have):                             # added to: the average price
            e = self.entry[s]
            e["price"] = (e["price"] * abs(have) + price * (abs(want) - abs(have))) / abs(want)

    def pay_funding(self, symbol: str, rate: float, price: float) -> None:
        """A long position pays a positive rate, a short one receives it."""
        paid = self.net().get(symbol, 0.0) * price * rate
        self.cash -= paid
        self.funding -= paid

    def rescale(self, symbol: str, factor: float) -> None:
        """A dividend or split: old prices were restated by ``factor``, so the same money is
        ``1 / factor`` as many shares (a dividend counts as put back into the share)."""
        for part in self.parts.values():
            if symbol in part:
                part[symbol] /= factor
        if symbol in self.entry:
            self.entry[symbol]["price"] *= factor

    def dump(self) -> dict:
        return {"cash": self.cash, "parts": self.parts, "entry": self.entry, "costs": self.costs,
                "funding": self.funding, "n_trades": self.n_trades}

    @classmethod
    def load(cls, id: str, d: dict) -> Book:
        return cls(id, d["cash"], d["parts"], d["entry"], d["costs"], d["funding"], d["n_trades"])
