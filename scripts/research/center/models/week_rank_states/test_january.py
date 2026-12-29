"""The January program the whole way on a made-up exchange: files appear one after the other, the
fit breaks off, a STOP is noted and lifted, the push fails once. The date is pretended (January
2026), every market is random. Nothing real is opened, nothing is sent. About three minutes."""

from __future__ import annotations

import contextlib
import copy
import hashlib
import json
import subprocess
import sys
import urllib.error
import urllib.parse
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "week_rank_v2"), str(HERE.parent / "week_rank")]
import new_year as ny  # noqa: E402, I001
import january as jan  # noqa: E402
import states as sm  # noqa: E402
import v2_madeup as made  # noqa: E402
import wr_madeup as mu  # noqa: E402
from tests_crypto_models.settings import CONFIG as MODELS  # noqa: E402

raw, vt, v2, ca = ny.raw, ny.vt, ny.v2, ny.ca
LIMIT, TREE = pd.Timestamp("2026-01-01"), {"spot": "data/spot", "um": "data/futures/um"}
CFG, SAME_CODE = v2.config(), jan.same_code
CFG["read"]["quality"] = CFG["read"]["quality"] | {"perpetual_hours_without_open_interest": 0.95}


@contextlib.contextmanager
def tiny_models():
    keep, m = copy.deepcopy(MODELS["models"]), MODELS["models"]
    m["M1"].update(leaves=[8], rows_a_leaf=[500], rounds=15, patience=5)
    m["M2"].update(width=8, blocks=2, embedding=16, hours=48, days=20, rates=[0.003], passes=1,
                   patience=1, batch=512)
    try:
        yield
    finally:
        for k, v in keep.items():
            m[k].clear()
            m[k].update(v)


class Exchange(made.Archive):
    """The made-up files under the real names of the archive: on the server to the end of December,
    in the store to the end of November."""

    server: dict = {}

    def bars(self, market, symbol, minutes, f):
        when = f["start"].dt.strftime("%Y-%m")
        for date, g in f.groupby(when.where(when < "2025-12", f["start"].dt.strftime("%Y-%m-%d"))):
            body = made.text(g, market, market == "spot" and date >= "2025")
            self.add("A" if minutes == 60 else "B", market, "klines", "1h" if minutes == 60 else
                     "5m", symbol, date, body)
            if minutes == 60:                                 # days are never read: any bytes do
                self.add("A", market, "klines", "1d", symbol, date, body)

    def add(self, tier, market, kind, interval, symbol, date, body):
        span = "monthly" if len(date) == 7 else "daily"
        inner = f"{interval}/" if interval else ""
        key = (f"{TREE[market]}/{span}/{kind}/{symbol}/{inner}{symbol}-{interval or kind}-{date}"
               ".zip")
        made.put(self.folder, key, body)
        path = self.folder / "raw" / key
        data = path.read_bytes()
        self.server[key] = data
        if date >= "2025-12":
            path.unlink()
            return
        self.plan[tier].append({"tier": tier, "market": market, "kind": kind, "interval": interval,
                                "symbol": symbol, "date": date, "key": key, "size": len(data)})
        with (self.folder / "ledger.jsonl").open("a") as f:
            f.write(json.dumps({"key": key, "bytes": len(data)}) + "\n")


class Server:
    """Answers what ``crypto_archive.Http`` asks. ``away``: files that are not published yet."""

    def __init__(self, files):
        self.files, self.away, self.loaded = files, set(), []

    def there(self):
        return {k: v for k, v in self.files.items() if k not in self.away}

    def get(self, url: str) -> bytes:
        u = urllib.parse.urlsplit(url)
        if u.query:
            q = {k: v[0] for k, v in urllib.parse.parse_qs(u.query).items()}
            front, folders, keys = q["prefix"], set(), []
            for k in sorted(self.there()):
                if k.startswith(front) and k > q.get("marker", ""):
                    rest = k[len(front):]
                    if "/" in rest:
                        folders.add(front + rest.split("/")[0] + "/")
                    else:
                        keys.append(k)
            return ("<L>" + "".join(f"<CommonPrefixes><Prefix>{f}</Prefix></CommonPrefixes>"
                                    for f in sorted(folders)) + "".join(
                f"<Contents><Key>{k}</Key><Size>{len(self.files[k])}</Size></Contents>"
                for k in keys) + "</L>").encode()
        key = urllib.parse.unquote(u.path).lstrip("/")
        name = key.removesuffix(".CHECKSUM")
        if name not in self.there():
            raise urllib.error.HTTPError(url, 404, "not found", {}, None)
        if key != name:
            return hashlib.sha256(self.files[name]).hexdigest().encode() + b"  x"
        self.loaded.append(name)
        return self.files[name]


def sh(folder, *args) -> str:
    return subprocess.run(["git", "-C", str(folder), "-c", "user.name=t", "-c", "user.email=t@t",
                           *args], check=True, capture_output=True, text=True).stdout.strip()


def repositories(root: Path) -> Path:
    """A bare repository, a clone that lies behind it and holds unsaved work."""
    far, clone, other = root / "far.git", root / "clone", root / "other"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(far)], check=True)
    for x in (clone, other):
        subprocess.run(["git", "clone", "-q", str(far), str(x)], check=True, capture_output=True)
        sh(x, "config", "user.name", "t")
        sh(x, "config", "user.email", "t@t")
    (other / "a.txt").write_text("one")
    sh(other, "checkout", "-q", "-b", "main")
    sh(other, "add", ".")
    sh(other, "commit", "-qm", "one")
    sh(other, "push", "-q", "origin", "main")
    sh(clone, "fetch", "-q")
    sh(clone, "checkout", "-q", "main")
    (other / "b.txt").write_text("two")
    sh(other, "add", ".")
    sh(other, "commit", "-qm", "two")
    sh(other, "push", "-q", "origin", "main")
    (clone / "unsaved.txt").write_text("mine")
    return clone


@pytest.fixture(scope="module")
def wakes(tmp_path_factory):
    """Every wake one after the other; what each said and left."""
    root = tmp_path_factory.mktemp("january")
    patch, out = pytest.MonkeyPatch(), {}
    patch.setenv("QUANTDESK_STORE", str(root / "store"))
    patch.setenv("GIT_AUTHOR_NAME", "t")
    mu.write(root / "store", seed=4)
    patch.setattr(made, "Archive", Exchange)
    Exchange.server = {}
    made.write_read(LIMIT, 0.003)
    server, clone = Server(Exchange.server), repositories(root)
    patch.setattr(v2, "config", lambda: copy.deepcopy(CFG))
    patch.setattr(v2, "require_read", lambda: {"commit": "c" * 40, "sha256": "s"})
    patch.setattr(raw, "prove", lambda *_: pd.DataFrame({"different": [0], "coins_not_stored": 0}))
    patch.setattr(jan, "same_code", lambda _: None)
    patch.setattr(ny, "FREE_GB", 1)
    patch.setattr(ny, "PROCESSES", 1)
    ref, told, said, mains = root / "reference", [], [], [True]
    vt.cut_new(CFG, "2025-01-01", pd.Timestamp("2025-12-01"), ref, 1, pd.Timestamp("2023-06-01"),
               said.append)

    def work(step):
        more = {"http": server} if step == "load" else {"reference": ref, "device": ny.fs.md.
                                                         pick_device("cpu"), "made_up": True}
        log = ny.folder_of(2026) / "log.txt"
        log.parent.mkdir(parents=True, exist_ok=True)
        with log.open("a") as f, contextlib.redirect_stdout(f):    # as the real step's output
            try:
                return ny.main([f"--{step}", "2026", "--code", "c" * 40], **more)
            except KeyboardInterrupt:
                return 137                                    # killed

    def wake(name, again=None):
        w = jan.Wake("c" * 40, root / "store", datetime(2026, 1, 1, 9, tzinfo=UTC), work,
                     lambda *x: told.append(x), clone, lambda: mains[-1])
        got = w.run(again)
        out[name] = {"word": got, "files": sorted(x.name for x in w.own.iterdir()), "told": len(
            told), "log": (w.own / "log.txt").read_text()}
        return w
    old = next(k for k in server.files if "metrics" in k and "2025-06-10" in k)
    server.files[old] += b"mended"                            # the exchange replaces an old file
    fit_net, gap = ny.fs.md.fit_net, ny.against_the_read
    last = [k for k in server.files if k.endswith("2025-12-31.zip")]
    try:
        with np.errstate(all="ignore"), tiny_models():
            server.away = {k for k in server.files if "fundingRate-2025-12" in k}
            wake("no funding yet")
            server.away = set([k for k in last if "-1h-" in k and "BTC" not in k][:9])
            wake("a part of the last day")
            server.away = set()
            mains.append(False)
            wake("on battery")
            wake("still on battery")
            mains.append(True)
            patch.setattr(ny, "against_the_read", lambda *_: {"um close": 0.5})
            wake("other prices than in the read")
            wake("after the stop")
            patch.setattr(ny, "against_the_read", gap)

            def killed(kind, tape, moment, rows, known, setting, seed):
                if seed == 3:
                    raise KeyboardInterrupt
                return fit_net(kind, tape, moment, rows, known, setting, seed)
            patch.setattr(ny.fs.md, "fit_net", killed)
            out["loaded"] = len(server.loaded)
            wake("killed in the third network", "a test")
            fitted = []

            def counted(*a):
                fitted.append(a[-1])
                return fit_net(*a)
            patch.setattr(ny.fs.md, "fit_net", counted)
            sh(clone, "remote", "set-url", "origin", str(root / "nowhere"))
            w = wake("no way to the repository")
            sh(clone, "remote", "set-url", "origin", str(root / "far.git"))
            out["fitted"] = list(fitted)
            wake("handed over")
            wake("once more")
        out |= {"told_what": told, "wake": w, "server": server, "clone": clone, "root": root,
                "fitted_after": list(fitted), "keys": last}
        yield out
    finally:
        patch.undo()


def test_it_waits_until_every_file_is_there(wakes):
    a, b = wakes["no funding yet"], wakes["a part of the last day"]
    assert a["word"] == b["word"] == "later" and not b["told"]
    assert "not published yet: BTCUSDT-fundingRate-2025-12.zip" in a["log"]
    assert "still being published" in b["log"] and "starts.txt" not in b["files"]
    assert "stop.json" not in b["files"]


def test_it_loads_only_what_is_missing_and_only_december(wakes):
    got = wakes["server"].loaded
    assert len(got) == len(set(got)) == wakes["loaded"] > 100
    assert all("-2025-12" in k for k in got)
    assert any("metrics" in k for k in got) and any("fundingRate" in k for k in got)
    kept = json.loads((wakes["wake"].own / "loaded.json").read_text())
    assert kept["replaced_by_the_exchange_and_not_loaded_again"] == 1
    plan = wakes["root"] / "store" / "ext" / "crypto_archive" / "plan"
    assert (plan / "files_A_before_2026.csv.gz").exists() and not (plan / "january").exists()


def test_a_stop_is_said_once_and_nothing_goes_on_without_a_person(wakes):
    a, b = wakes["other prices than in the read"], wakes["after the stop"]
    assert a["word"] == "stopped" and b["word"] == "stopped before"
    assert a["told"] == b["told"] == 3 and "um close" in wakes["told_what"][2][1]
    assert "states.npz" not in b["files"] and "fits" not in b["files"]


def test_it_waits_for_mains_power_and_says_each_thing_once(wakes):
    a, b = wakes["on battery"], wakes["still on battery"]
    assert a["word"] == b["word"] == "later" and a["told"] == b["told"] == 1
    assert "loaded.json" in a["files"] and "starts.txt" not in b["files"]
    said = [x for _, x in wakes["told_what"]]
    assert [x.split(",")[0] for x in said] == [
        "Training für 2026 wartet auf Netzstrom", "Training für 2026 hat begonnen",
        "Training für 2026 angehalten", "Training für 2026 hat begonnen",
        "Training für 2026 ist fertig"]


def test_a_broken_run_goes_on_where_it_was(wakes):
    a = wakes["killed in the third network"]
    assert a["word"] == "later" and "broke off" in a["log"] and "made.json" not in a["files"]
    assert "bars.npy" not in a["files"]
    assert wakes["fitted"] == [3, 4, 5]                       # the first two were found


def test_nothing_is_fitted_a_second_time(wakes):
    a, b = wakes["no way to the repository"], wakes["handed over"]
    assert a["word"] == "later" and "git fetch" in a["log"] and "made.json" in a["files"]
    assert b["word"] == "handed over" and wakes["fitted_after"] == [3, 4, 5]
    assert wakes["once more"]["word"] == "done before"
    assert wakes["once more"]["log"] == b["log"] and "tables" not in b["files"]


def test_the_repository_holds_the_models_and_nothing_else_moved(wakes):
    clone, own = wakes["clone"], wakes["wake"].own
    where = clone / "coin_rank" / "models" / "2026"
    assert sorted(x.name for x in where.iterdir()) == ["made.json", "row_for_trials.csv",
                                                       "states.npz", "sum.txt"]
    total = json.loads((where / "made.json").read_text())["sha256"]
    s = sm.load(where / "states.npz", 2026, total, made_up=True)
    assert s.header["code"] == "c" * 40 and s.header["first_decision"] == "2026-01-01 00:00"
    assert (own / "states.npz").read_bytes() == (where / "states.npz").read_bytes()
    assert (where / "sum.txt").read_text().split()[0] == total == sm.file_sum(where / "states.npz")
    assert (own / "sum.txt").read_text() == (where / "sum.txt").read_text()
    assert total in (where / "row_for_trials.csv").read_text()
    assert (clone / "unsaved.txt").read_text() == "mine" and (clone / "b.txt").exists()
    assert sh(clone, "show", "--name-only", "--format=", "origin/main").splitlines() == [
        f"coin_rank/models/2026/{n}" for n in ("made.json", "row_for_trials.csv", "states.npz",
                                               "sum.txt")]
    assert sh(clone, "worktree", "list").count("\n") == 0


def test_nothing_that_speaks_of_outcomes_is_said_or_stored(wakes):
    own = wakes["wake"].own
    text = "\n".join(x.read_text() for x in own.glob("*") if x.suffix in (".txt", ".json"))
    for word in ("loss", "return", "sharpe", "spread"):
        assert word not in text.lower(), word


def test_no_outcome_of_the_year_can_reach_a_fit(wakes, tmp_path):
    """The file for a year is made from tables that end where the year begins."""
    with pytest.raises(raw.LockedDates):
        raw.Span(pd.Timestamp("2024-06-01"), pd.Timestamp("2024-07-01")).bytes(
            "x/BTCUSDT-1h-2024-07-01.zip")
    assert not any("2026" in k for k in wakes["server"].loaded)


# ------------------------------------------------------------------ the outer program by itself
def outer(tmp_path, monkeypatch, work):
    monkeypatch.setattr(jan, "same_code", lambda _: None)
    told = []
    return jan.Wake("c", tmp_path, datetime(2031, 1, 1, tzinfo=UTC), work, lambda *x: told.append(
        x), tmp_path, lambda: True), told


def test_the_year_is_that_of_the_calendar(tmp_path, monkeypatch):
    w, _ = outer(tmp_path, monkeypatch, lambda _: 10)
    assert w.year == 2031 and w.own.name == "2031" and w.run() == "later"


def test_a_fit_that_never_ends_becomes_a_stop(tmp_path, monkeypatch):
    w, told = outer(tmp_path, monkeypatch, lambda step: 0 if step == "load" else 137)
    assert [w.run() for _ in range(jan.MOST + 2)] == ["later"] * jan.MOST + [
        "stopped", "stopped before"]
    assert len(told) == 2                                     # begun, stopped


def test_a_second_program_ends_at_once(tmp_path, monkeypatch):
    import fcntl

    w, _ = outer(tmp_path, monkeypatch, lambda _: 1 / 0)
    w.own.mkdir(parents=True)
    with (w.own / "wake.lock").open("w") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        assert w.run() == "another run is at work"


@pytest.mark.parametrize("ends, code", [("sys.exit(0)", 0), ("sys.exit(10)", 10), (
    "sys.exit(3)", 3), ("os.kill(os.getpid(), 9)", None)])
def test_the_heavy_step_runs_in_its_own_process(tmp_path, monkeypatch, ends, code):
    (tmp_path / "new_year.py").write_text(
        f"import os, sys\nprint(sys.argv[1:], os.environ['QUANTDESK_STORE'])\n"
        f"sys.stdout.flush()\n{ends}\n")
    monkeypatch.setattr(jan, "HERE", tmp_path)
    w, _ = outer(tmp_path, monkeypatch, None)
    w.own.mkdir(parents=True)
    got = w._work("fit")
    assert got == code if code is not None else got not in (0, 3, 10)
    assert "['--fit', '2031', '--code', 'c']" in (w.own / "log.txt").read_text()


def test_other_programs_in_the_checkout_are_a_stop(tmp_path, monkeypatch):
    sh(tmp_path, "init", "-q")
    (tmp_path / "config").mkdir()
    file = tmp_path / "config" / "crypto_archive.yaml"
    file.write_text("a")
    sh(tmp_path, "add", ".")
    sh(tmp_path, "commit", "-qm", "x")
    commit = sh(tmp_path, "rev-parse", "HEAD")
    monkeypatch.setattr(jan, "ROOT", tmp_path)
    monkeypatch.setattr(jan, "PATHS", ("config",))
    SAME_CODE(commit)
    file.write_text("b")
    with pytest.raises(jan.Stop, match="not those of commit"):
        SAME_CODE(commit)


def test_the_agent_is_a_valid_plist(tmp_path):
    import plistlib

    p = plistlib.loads(jan.plist("abc", tmp_path))
    assert p["RunAtLoad"] and p["ProgramArguments"][-1] == "abc"
    assert len(p["StartCalendarInterval"]) == 8 and "Documents" not in p["StandardOutPath"]
