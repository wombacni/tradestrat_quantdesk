"""Virtual ledger of the shared Alpaca paper account (docs/PAPER_WORKFLOW.md, "Netting").

Six books trade ONE account. Each book has a virtual ledger (shares per symbol and cash); the
core book has one sub-ledger per component. The trade job sends one net order per symbol; this
module, run by the close job, hands the result back to the books:

- shares that one book buys and another sells on the same day CROSS inside the ledger at the
  day's official close (no market order, no slippage);
- the net quantity that went to the market is split over the books on the net side, in
  proportion to what each still needed, at the order's average fill price;
- shares a book wanted and did not get (a partial fill, an expired or rejected order) stay in its
  ledger as ``open``; the next trade job sends exactly them again, unless the book's rule decides
  anew that day, which replaces them;
- whatever the books and the broker do not agree on afterwards (partial fills, rejected orders,
  manual trades) is the explicit residual: ``reconcile`` returns it, nothing absorbs it.

Pure functions on plain dicts, no network.
"""

from __future__ import annotations

import math

SEP = ":"                        # unit id of a sub-ledger: "<book>:<component>"


def unit_book(unit: str) -> str:
    return unit.split(SEP)[0]


def new_ledger(units: list[str], cash: dict[str, float], generation: int, asof: str,
               initial_equity: float) -> dict:
    return {"version": 1, "generation": generation, "asof": asof,
            "initial_equity": float(initial_equity),
            "units": {u: {"cash": float(cash.get(u, 0.0)), "pos": {}, "ever_traded": False,
                          "open": {}} for u in units},
            "px": {}, "unallocated": {}}


def unit_equity(led: dict, unit: str, px: dict) -> float:
    u = led["units"][unit]
    return u["cash"] + sum(q * float(px.get(s, led["px"].get(s, 0.0))) for s, q in u["pos"].items())


def book_equity(led: dict, book: str, px: dict) -> float:
    return sum(unit_equity(led, u, px) for u in led["units"] if unit_book(u) == book)


def book_positions(led: dict, book: str) -> dict:
    out: dict = {}
    for u, st in led["units"].items():
        if unit_book(u) == book:
            for s, q in st["pos"].items():
                out[s] = out.get(s, 0.0) + q
    return {s: q for s, q in out.items() if abs(q) > 1e-9}


def ledger_totals(led: dict) -> dict:
    """Shares per symbol summed over all units."""
    out: dict = {}
    for st in led["units"].values():
        for s, q in st["pos"].items():
            out[s] = out.get(s, 0.0) + q
    return {s: q for s, q in out.items() if abs(q) > 1e-9}


def intended_positions(unit: dict) -> dict:
    """What a unit would hold if its last decision had been filled: shares held plus ``open``. The
    rules decide on this (a missed fill must not look like a different past decision)."""
    out = dict(unit["pos"])
    for s, q in (unit.get("open") or {}).items():
        out[s] = out.get(s, 0.0) + q
    return {s: q for s, q in out.items() if q > 1e-9}


def missing_shares(doc: dict, rows: list[dict]) -> dict:
    """``{unit: {symbol: signed shares}}`` of a day's intents that were not booked, for every unit
    that decided or retried that day (an empty dict: complete, or the new decision needs nothing).
    ``rows``: the allocation rows of that day."""
    out: dict = {u: {} for u in doc.get("decided") or []}
    for u, d in (doc.get("intents") or {}).items():
        out[u] = {s: int(q) for s, q in d.items() if q}
    for r in rows:
        d = out.get(r["unit"], {})
        if r["symbol"] in d:
            d[r["symbol"]] -= int(round(float(r["qty"]))) * (1 if r["side"] == "buy" else -1)
    return {u: {s: q for s, q in d.items() if q} for u, d in out.items()}


def allocate_int(total: int, caps: dict) -> dict:
    """Split ``total`` whole shares over keys in proportion to ``caps`` (largest remainder),
    never more than a key's cap. ``total`` is clamped to the sum of the caps."""
    cap_sum = sum(caps.values())
    total = int(min(total, cap_sum))
    if total <= 0 or cap_sum <= 0:
        return {}
    raw = {k: total * v / cap_sum for k, v in caps.items()}
    out = {k: min(int(math.floor(x)), caps[k]) for k, x in raw.items()}
    left = total - sum(out.values())
    order = sorted(caps, key=lambda k: (-(raw[k] - math.floor(raw[k])), k))
    while left > 0:
        moved = False
        for k in order:
            if left > 0 and out[k] < caps[k]:
                out[k] += 1
                left -= 1
                moved = True
        if not moved:
            break
    return {k: v for k, v in out.items() if v}


def _trade(led: dict, unit: str, sym: str, qty: int, px: float, kind: str, day: str,
           rows: list) -> None:
    st = led["units"][unit]
    st["pos"][sym] = st["pos"].get(sym, 0.0) + qty
    if abs(st["pos"][sym]) < 1e-9:
        del st["pos"][sym]
    st["cash"] -= qty * px
    st["ever_traded"] = True
    rows.append({"date": day, "unit": unit, "book": unit_book(unit), "symbol": sym,
                 "side": "buy" if qty > 0 else "sell", "qty": abs(qty), "price": px,
                 "kind": kind})


def apply_day(led: dict, day: str, intents: dict, fills: dict, close_px: dict
              ) -> tuple[list[dict], list[str]]:
    """Book one day's intents into the ledger.

    ``intents``: ``{"intents": {unit: {symbol: signed shares}}, "cash_transfers": {unit: usd},
    "ref_prices": {symbol: price}, "decided": [units whose rule decided that day]}``; ``fills``:
    ``{symbol: (signed filled shares, average price)}`` of the day's net orders; ``close_px``:
    official closes. Returns the allocation rows
    (``kind`` ``cross`` or ``exec``) and notes; unfilled shares go to each unit's ``open``.
    Changes ``led`` in place."""
    rows: list[dict] = []
    notes: list[str] = []
    for u, delta in (intents.get("cash_transfers") or {}).items():
        led["units"][u]["cash"] += float(delta)
    per: dict = {}
    for u, d in (intents.get("intents") or {}).items():
        for s, q in d.items():
            if q:
                per.setdefault(s, {})[u] = int(q)
    refs = intents.get("ref_prices") or {}
    for s in sorted(per):
        intent = per[s]
        buys = {u: q for u, q in intent.items() if q > 0}
        sells = {u: -q for u, q in intent.items() if q < 0}
        B, S = sum(buys.values()), sum(sells.values())
        crossed = min(B, S)
        cpx = float(close_px.get(s) or refs.get(s) or 0.0)
        if crossed and not close_px.get(s):
            notes.append(f"{s}: no official close, the internal cross is booked at the order's "
                         f"reference price")
        cb = allocate_int(crossed, buys) if crossed else {}
        cs = allocate_int(crossed, sells) if crossed else {}
        for u, q in cb.items():
            _trade(led, u, s, q, cpx, "cross", day, rows)
        for u, q in cs.items():
            _trade(led, u, s, -q, cpx, "cross", day, rows)
        net = B - S
        E, p = fills.get(s, (0, 0.0))
        E = int(round(E))
        if net > 0:
            take = max(0, min(E, net))
            for u, q in allocate_int(take, {u: buys[u] - cb.get(u, 0) for u in buys}).items():
                _trade(led, u, s, q, float(p), "exec", day, rows)
            if take < net:
                notes.append(f"{s}: net buy {net} shares, {take} filled; the books are short "
                             f"{net - take}, sent again by the next trade job")
        elif net < 0:
            take = max(0, min(-E, -net))
            for u, q in allocate_int(take, {u: sells[u] - cs.get(u, 0) for u in sells}).items():
                _trade(led, u, s, -q, float(p), "exec", day, rows)
            if take < -net:
                notes.append(f"{s}: net sell {-net} shares, {take} filled; the books still hold "
                             f"{-net - take} more than planned, sent again by the next trade job")
        if (net == 0 and E) or (net > 0 and E > net) or (net < 0 and -E > -net) \
                or (net > 0 > E) or (net < 0 < E):
            notes.append(f"{s}: filled {E:+d} against a net intent of {net:+d}; the difference "
                         f"is in the residual")
    for s, (E, _p) in fills.items():
        if s not in per and E:
            notes.append(f"{s}: a fill of {int(E):+d} without an intent; it is in the residual")
    decided = set(intents.get("decided") or [])
    for u, m in missing_shares(intents, rows).items():
        st = led["units"][u]
        asked = (intents.get("intents") or {}).get(u, {})
        # a unit that only repeated its open shares keeps those it could not order (no price)
        keep = {} if u in decided else {s: q for s, q in (st.get("open") or {}).items()
                                        if s not in asked}
        st["open"] = {**keep, **m}
    for s, v in close_px.items():
        if v and v > 0:
            led["px"][s] = float(v)
    return rows, notes


def reconcile(led: dict, broker: dict) -> dict:
    """Residual per symbol: broker shares minus the sum over all books (nonzero only). It is the
    ledger's ``unallocated`` line; it is never booked into a book."""
    tot = ledger_totals(led)
    res = {}
    for s in sorted(set(tot) | {k for k, v in broker.items() if abs(v) > 1e-9}):
        d = float(broker.get(s, 0.0)) - tot.get(s, 0.0)
        if abs(d) > 1e-6:
            res[s] = d
    return res
