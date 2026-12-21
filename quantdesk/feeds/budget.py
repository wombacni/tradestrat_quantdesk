"""Credit budgeting: a rolling per-minute token bucket and a persisted per-day ledger."""

from __future__ import annotations

import json
import time
from collections import deque
from pathlib import Path


class TokenBucket:
    """Never more than ``per_min`` credits in any rolling 60 s window (clock and sleep injectable)."""

    def __init__(self, per_min: int, clock=time.monotonic, sleep=time.sleep):
        self.per_min, self.clock, self.sleep = per_min, clock, sleep
        self.events: deque[tuple[float, int]] = deque()

    def _used(self, now: float) -> int:
        while self.events and now - self.events[0][0] >= 60:
            self.events.popleft()
        return sum(c for _, c in self.events)

    def acquire(self, cost: int = 1) -> float:
        """Block until ``cost`` credits fit in the window; returns seconds waited."""
        if cost > self.per_min:
            raise ValueError(f"request of {cost} credits exceeds the per-minute budget {self.per_min}")
        waited = 0.0
        while True:
            now = self.clock()
            if self._used(now) + cost <= self.per_min:
                self.events.append((now, cost))
                return waited
            wait = 60 - (now - self.events[0][0]) + 0.01
            self.sleep(wait)
            waited += wait


class DailyLedger:
    """Credits used today (UTC date), persisted in ``budget.json`` so runs share one cap."""

    def __init__(self, path: str | Path, per_day: int = 640, reserve: int = 40, today: str = ""):
        self.path, self.per_day, self.reserve = Path(path), per_day, reserve
        self.today = today or time.strftime("%Y-%m-%d", time.gmtime())
        self.data: dict = {}
        if self.path.exists():
            try:
                self.data = json.loads(self.path.read_text())
            except ValueError:
                self.data = {}
        if self.data.get("date") != self.today:        # the day rolls over at 00:00 UTC
            self.data = {"date": self.today}

    def used(self, source: str = "twelvedata") -> int:
        return int(self.data.get(source, {}).get("used", 0))

    def remaining(self, source: str = "twelvedata", priority: bool = True) -> int:
        return max(0, self.per_day - (0 if priority else self.reserve) - self.used(source))

    def can_spend(self, n: int, source: str = "twelvedata", priority: bool = True) -> bool:
        return n <= self.remaining(source, priority)

    def spend(self, n: int, source: str = "twelvedata", note: str = "") -> None:
        d = self.data.setdefault(source, {"used": 0, "runs": []})
        d["used"] += n
        d["runs"].append({"n": n, "note": note})
        d["runs"] = d["runs"][-60:]

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(self.data, indent=1))
