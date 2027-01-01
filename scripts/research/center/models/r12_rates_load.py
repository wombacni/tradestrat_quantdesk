"""Load the reward rate of a locker by month, 2021 to 2024, as raw answers of public chain nodes.

Request `ml_staking_rates` (approved 1 January 2027). One connection, 2.5 s between requests, a
generic client name, at most 1,500 requests. Every answer is kept under
``data/store/ext/ml_staking_rates/raw/`` and a run that is started again reads it from there. The
first refusal or empty answer ends a source for good (file ``STOPPED`` in its folder). ATOM and NEAR
are not in here: see the data sheet.

Usage: ``python scripts/research/center/models/r12_rates_load.py [koios tzkt kava polkadot kusama]``
"""

from __future__ import annotations

import datetime as dt
import json
import os
import struct
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
STORE = Path(os.environ.get("QUANTDESK_STORE", ROOT / "data" / "store"))
RAW = STORE / "ext" / "ml_staking_rates" / "raw"
UA = "research-client/1.0"
PAUSE = 2.5
CAP = 1500
UTC = dt.UTC
MONTHS = [dt.datetime(y, m, 15, 12, tzinfo=UTC) for y in range(2021, 2025) for m in range(1, 13)]


class Stop(Exception):
    """This source is not asked again."""


def count() -> int:
    path = RAW / "requests.log"
    return len(path.read_text().splitlines()) if path.exists() else 0


def fetch(source: str, name: str, url: str, headers: dict | None = None, body: dict | None = None):
    folder = RAW / source
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{name}.json"
    if path.exists():
        return json.loads(path.read_text())
    if (folder / "STOPPED").exists():
        raise Stop((folder / "STOPPED").read_text())
    done = count()
    if done >= CAP:
        sys.exit("request cap reached")
    if done % 40 == 0:
        beat = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "research_center.py"), "beat", "models/data",
             f"r12 rate load, {done} requests"],
            capture_output=True, text=True, cwd=ROOT, check=False)
        if "SAVE" in beat.stdout:
            sys.exit("SAVE: stopped; files under raw/ are complete, run again to go on")
    data = None if body is None else json.dumps(body).encode()
    head = {"User-Agent": UA, "Content-Type": "application/json", **(headers or {})}
    time.sleep(PAUSE)
    with (RAW / "requests.log").open("a") as log:
        log.write(f"{dt.datetime.now(UTC):%Y-%m-%dT%H:%M:%S}\t{source}\t{name}\n")
    try:
        with urllib.request.urlopen(urllib.request.Request(url, data, head), timeout=120) as resp:
            text = resp.read()
        answer = json.loads(text)
    except urllib.error.HTTPError as err:
        stop(folder, f"HTTP {err.code} at {name}")
    except (ValueError, urllib.error.URLError, TimeoutError) as err:
        stop(folder, f"no usable answer at {name}: {err}")
    if not answer or (body is not None and answer.get("result") in (None, "", [])):
        stop(folder, f"empty answer at {name}: {text[:200]!r}")
    path.write_bytes(text)
    return answer


def stop(folder: Path, why: str):
    (folder / "STOPPED").write_text(why + "\n")
    raise Stop(why)


def koios() -> None:
    base = "https://api.koios.rest/api/v1/"
    span = "epoch_no=gte.239&epoch_no=lte.533"
    fetch("koios", "epoch_info", base + "epoch_info?" + span
          + "&select=epoch_no,start_time,end_time,active_stake,total_rewards&order=epoch_no")
    fetch("koios", "totals",
          base + "totals?" + span + "&select=epoch_no,supply,circulation&order=epoch_no")


def tzkt() -> None:
    fields = ("date,totalSupply,totalCreated,totalBurned,totalFrozen,totalOwnStaked,"
              "totalExternalStaked,totalOwnDelegated,totalExternalDelegated,totalBakingPower")
    fetch("tzkt", "daily", "https://api.tzkt.io/v1/statistics/daily?date.ge=2020-12-01T00:00:00Z"
          f"&date.le=2024-12-31T00:00:00Z&limit=10000&select={fields}")


# --- Polkadot and Kusama: chain storage at one block a month ------------------------------------

_P = (11400714785074694791, 14029467366897019727, 1609587929392839161,
      9650029242287828579, 2870177450012600261)
_M = (1 << 64) - 1


def _rot(x: int, r: int) -> int:
    return ((x << r) | (x >> (64 - r))) & _M


def _xx64(b: bytes, seed: int = 0) -> int:
    """xxHash64 for the short keys of chain storage (under 32 bytes)."""
    n, i = len(b), 0
    assert n < 32
    h = (seed + _P[4] + n) & _M
    while i + 8 <= n:
        k = _rot(int.from_bytes(b[i:i + 8], "little") * _P[1] & _M, 31) * _P[0] & _M
        h = (_rot(h ^ k, 27) * _P[0] + _P[3]) & _M
        i += 8
    if i + 4 <= n:
        h = (_rot(h ^ (int.from_bytes(b[i:i + 4], "little") * _P[0] & _M), 23) * _P[1] + _P[2]) & _M
        i += 4
    while i < n:
        h = _rot(h ^ (b[i] * _P[4] & _M), 11) * _P[0] & _M
        i += 1
    h ^= h >> 33
    h = h * _P[1] & _M
    h ^= h >> 29
    h = h * _P[2] & _M
    return h ^ (h >> 32)


def storage_key(pallet: str, item: str, era: int | None = None) -> str:
    def part(text: str) -> bytes:
        return b"".join(_xx64(text.encode(), s).to_bytes(8, "little") for s in (0, 1))

    key = part(pallet) + part(item)
    if era is not None:
        packed = struct.pack("<I", era)
        key += _xx64(packed).to_bytes(8, "little") + packed
    assert part("Staking").hex() == "5f3e4907f716ac89b6347d15ececedca"
    return "0x" + key.hex()


def le(value: str) -> int:
    return int.from_bytes(bytes.fromhex(value[2:]), "little")


def substrate(source: str, url: str, anchor: tuple[int, dt.datetime]) -> None:
    def rpc(name: str, method: str, params: list):
        body = {"id": 1, "jsonrpc": "2.0", "method": method, "params": params}
        return fetch(source, name, url, body=body)["result"]

    block, when = anchor
    for target in MONTHS:
        month = f"{target:%Y-%m}"
        guess = block + int((target - when).total_seconds() / 6.02)
        for turn in range(3):
            tag = f"{month}_{turn}"
            block_hash = rpc(tag + "_hash", "chain_getBlockHash", [guess])
            keys = [storage_key("Timestamp", "Now"), storage_key("Staking", "ActiveEra"),
                    storage_key("Balances", "TotalIssuance")]
            answer = rpc(tag + "_state", "state_queryStorageAt", [keys, block_hash])
            got = dict(answer[0]["changes"])
            if any(got.get(k) is None for k in keys):
                stop(RAW / source, f"empty storage value at {tag}")
            seen = dt.datetime.fromtimestamp(le(got[keys[0]]) / 1000, UTC)
            block, when = guess, seen
            if abs((seen - target).total_seconds()) < 12 * 3600:
                break
            guess += int((target - seen).total_seconds() / 6.02)
        era = int.from_bytes(bytes.fromhex(got[keys[1]][2:10]), "little")
        keys = [storage_key("Staking", "ErasValidatorReward", era - 1),
                storage_key("Staking", "ErasTotalStake", era - 1)]
        got = dict(rpc(f"{month}_era", "state_queryStorageAt", [keys, block_hash])[0]["changes"])
        if any(got.get(k) is None for k in keys):
            stop(RAW / source, f"empty era value at {month}")


def polkadot() -> None:
    substrate("polkadot", "https://rpc.polkadot.io",
              (6_000_000, dt.datetime(2021, 7, 19, tzinfo=UTC)))


def kusama() -> None:
    substrate("kusama", "https://kusama-rpc.polkadot.io",
              (6_000_000, dt.datetime(2021, 2, 10, tzinfo=UTC)))


# --- Kava: what the largest validator's pot gains over 50 blocks --------------------------------

def kava() -> None:
    base = "https://api.data.kava.io"

    def get(name: str, path: str, height: int):
        return fetch("kava", name, base + path, headers={"x-cosmos-block-height": str(height)})

    def block(name: str, height: int) -> dt.datetime:
        head = get(name, f"/cosmos/base/tendermint/v1beta1/blocks/{height}", height)
        return dt.datetime.fromisoformat(head["block"]["header"]["time"][:19]).replace(tzinfo=UTC)

    height, when = 3_000_000, dt.datetime(2023, 1, 1, 15, tzinfo=UTC)
    # This node's present chain starts in May 2022; earlier chains sit on other hosts, not asked.
    for target in [t for t in MONTHS if t >= dt.datetime(2022, 6, 1, tzinfo=UTC)]:
        month = f"{target:%Y-%m}"
        guess = height + int((target - when).total_seconds() / 6.3)
        for turn in range(3):
            seen = block(f"{month}_{turn}_block", guess)
            height, when = guess, seen
            if abs((seen - target).total_seconds()) < 24 * 3600:
                break
            guess += int((target - seen).total_seconds() / 6.3)
        vals = get(f"{month}_validators", "/cosmos/staking/v1beta1/validators?status="
                   "BOND_STATUS_BONDED&pagination.limit=300", height)["validators"]
        get(f"{month}_supply", "/cosmos/bank/v1beta1/supply/by_denom?denom=ukava", height)
        vals = sorted(vals, key=lambda v: -int(v["tokens"]))
        for rank in range(3):
            path = ("/cosmos/distribution/v1beta1/validators/"
                    f"{vals[rank]['operator_address']}/outstanding_rewards")
            pots = []
            for step, h in enumerate((height, height + 50)):
                rewards = get(f"{month}_pot{rank}_{step}", path, h)["rewards"]["rewards"]
                pots.append(sum(float(c["amount"]) for c in rewards if c["denom"] == "ukava"))
            block(f"{month}_end", height + 50)
            if pots[1] > pots[0]:
                break


SOURCES = {"koios": koios, "tzkt": tzkt, "kava": kava, "polkadot": polkadot, "kusama": kusama}


def main() -> None:
    for name in sys.argv[1:] or list(SOURCES):
        try:
            SOURCES[name]()
            print(name, "complete,", count(), "requests in all", flush=True)
        except Stop as why:
            print(name, "ENDED:", why, flush=True)


if __name__ == "__main__":
    main()
