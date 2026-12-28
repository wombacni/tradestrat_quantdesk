"""Take an own trade from a GitHub issue: ``python -m quantdesk.desk_account.order``.

Called by .github/workflows/desk-trade.yml for issues the owner opened. The text comes in through
the environment (BODY, NUMBER, CREATED) and is read strictly (run.parse_order); the checked trade is
added to ``history/desk/own_orders.csv`` and booked by the next run at the price of that moment.
"""

from __future__ import annotations

import os
import sys

from .run import add_order, parse_order


def main() -> int:
    try:
        o = parse_order(os.environ.get("BODY", ""), os.environ.get("NUMBER", ""),
                        os.environ.get("CREATED", ""))
    except ValueError as exc:
        text, code = f"Not taken: {exc}.", 1
    else:
        new = add_order(o)
        what = o["side"] if o["side"] == "close" else f"{o['side']} for {o['usd']} dollars"
        text = (f"Taken: {o['symbol']}, {what}. Paper money. It is booked at the next price; "
                "stocks wait for the market to open.") if new else "This trade was taken before."
        code = 0
    print(text)
    if out := os.environ.get("GITHUB_OUTPUT"):
        with open(out, "a") as fh:
            fh.write(f"text={text}\ntaken={'true' if code == 0 else 'false'}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
