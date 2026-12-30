"""crypto-r07: sizes of the 2024 files of USDC contracts, from the public listing. Opens no data.

python -I r07_sizes.py <usdc_contracts.json> <out.csv>
"""

import json
import re
import sys
import time
import urllib.request

LIST = "https://s3-ap-northeast-1.amazonaws.com/data.binance.vision?max-keys=1000&prefix="


def listing(kind: str, sym: str) -> list[tuple[str, int]]:
    base, out, after = f"data/futures/um/daily/{kind}/{sym}/", [], ""
    while True:
        url = LIST + base + (f"&marker={after}" if after else "")
        with urllib.request.urlopen(url, timeout=30) as r:  # an error ends the run
            s = r.read().decode()
        time.sleep(0.25)
        rows = re.findall(r"<Key>([^<]+)</Key>.*?<Size>(\d+)", s, re.S)
        out += [(k, int(z)) for k, z in rows]
        if "<IsTruncated>true" not in s or not rows or f"-{'2025'}-" in rows[-1][0]:
            return out
        after = rows[-1][0]


def main() -> None:
    lines = ["symbol,kind,day,mb"]
    for sym, first, _ in json.load(open(sys.argv[1])):
        if first > "2024-12":
            continue
        for kind in ("aggTrades", "bookTicker"):
            for key, z in listing(kind, sym):
                m = re.search(r"-(2024-\d\d-\d\d)\.zip$", key)
                if m:
                    lines.append(f"{sym},{kind},{m.group(1)},{z / 1e6:.3f}")
    open(sys.argv[2], "w").write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
