"""Download and maintain the local market data store (thin wrapper around quantdesk.fetch).

Examples (see docs/DATA.md):
    python scripts/fetch_data.py all --limit 5        # smoke test with a few tickers
    python scripts/fetch_data.py all                  # everything (hours; safe to re-run)
    python scripts/fetch_data.py status
    python scripts/fetch_data.py pack                 # bundle for a GitHub release
    python scripts/fetch_data.py unpack               # rebuild a store from data/bundle/
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from quantdesk.fetch import main  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(main())
