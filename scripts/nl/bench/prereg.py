"""Pre-registrations: ``docs/research/next-level/prereg/<id>.md`` with YAML front matter.

The front matter (between two ``---`` lines at the top) has exactly these keys::

    id, title, team          id = file name, lower-case snake_case; team = who develops it
    published_evidence       list of sources, [] if none (alpha t hurdle 3.0 instead of 2.0)
    role                     alpha | diversifier
    universe                 text or list
    dataset                  name of the data of the development and locked periods
    dev_start, dev_end       YYYY-MM-DD
    locked_start, locked_end YYYY-MM-DD, after dev_end
    replication              list of {name, dataset, start, end, reason}; reason = why nobody
                             in the project has used it
    benchmark                e.g. SPY
    factors                  list, [] where no factor regression applies
    headline                 grid_average | walk_forward
    grid                     {parameter: [values]}, {} for a single rule
    costs                    {bps: number or {instrument: number}, borrow_bps, financing_spread}
                             or {ticks_per_side, fee_per_contract} for futures
    cash                     tbill | zero
    sizing                   text or mapping
    falsified_if             text or list

and, where they apply::

    ppy                      periods a year: 252 (default), 365 (crypto), 12 (monthly)
    lag                      1 (default) or 0. 0 is an upper bound and fails criterion 2 ...
    execution                ... except with "intraday_1540": signal from bars complete 20 minutes
                             before the close, fill at that close, and a passed intraday probe
    warmup_days              default 0: rows before dev_start that the developer may see although
                             they belong to a replication set of the same source
    unit                     "window": one bet a year; criterion 7 then judges the windows
    alpha_t                  a higher hurdle for the alpha t than the protocol's
    max_tier                 B or C: a cap the text sets
    factor_gate              true: criterion 3 also needs the alpha t against ``factors`` (amendment
                             A6: otherwise they are only reported)
    conditions               names of further conditions for tier A and B
    side_reads               list of {name, dataset, start, end, ppy, lag}: registered reads that
                             are neither development nor replication (gates, placebos)
    mix                      diversifier only: {rule: inverse_vol | equal} or
                             {rule: fixed, weight: share of the candidate}

A replication set may add ppy, grid ({} = one series), costs, cash, lag, execution, evaluate_from
and skips_month (true: published portfolios whose sort leaves out the latest month, so that they
count at lag 0, amendment A5), where it differs from the main test; "text" for costs or cash:
stated in the text, not compared.
Files that were frozen without these keys get them from ``bench/terms.yaml``, which can only add.

:func:`freeze` pins the file's SHA-256 and the code commit in ``prereg/frozen.csv``.
"""

from __future__ import annotations

import difflib
import hashlib
import re
import subprocess
import sys
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path

import yaml

from . import registry

ROLES = ("alpha", "diversifier")
HEADLINES = ("grid_average", "walk_forward")
CASH = ("tbill", "zero")
MIX_RULES = ("inverse_vol", "equal", "fixed")
KEYS = ("id", "title", "team", "published_evidence", "role", "universe", "dataset", "dev_start",
        "dev_end", "locked_start", "locked_end", "replication", "benchmark", "factors",
        "headline", "grid", "costs", "cash", "sizing", "falsified_if")
REPLICATION_KEYS = ("name", "dataset", "start", "end", "reason")
REPLICATION_OPTIONS = ("ppy", "grid", "costs", "cash", "lag", "execution", "evaluate_from",
                       "skips_month")
OPTIONS = ("mix", "ppy", "lag", "execution", "warmup_days", "unit", "alpha_t", "max_tier",
           "factor_gate", "conditions", "side_reads")
SIDE_KEYS = ("name", "dataset", "start", "end", "ppy", "lag")
PERIODS = (252, 365, 12)
EXECUTIONS = (None, "intraday_1540")
TERMS = Path(__file__).resolve().with_name("terms.yaml")
COST_KEYS = ("bps", "borrow_bps", "financing_spread", "ticks_per_side", "fee_per_contract")
FROZEN_HEADER = ["id", "sha256", "terms_sha256", "commit", "time", "amendment"]
LOCKED_HEADER = ["timestamp", "id", "kind", "dataset", "period", "hash", "commit", "reader",
                 "earlier_reads_by_others"]
_ID = re.compile(r"^[a-z][a-z0-9_]*$")
_FRONT = re.compile(r"\A---[ \t]*\r?\n(.*?)\r?\n---[ \t]*(\r?\n|\Z)", re.S)


class PreregError(ValueError):
    """The pre-registration is missing, invalid or not in the state the action needs."""


@dataclass(frozen=True)
class Replication:
    name: str
    dataset: str
    start: date
    end: date
    reason: str
    ppy: int = 252
    grid: dict | None = None
    costs: dict | str | None = None
    cash: str = "tbill"
    lag: int = 1
    execution: str | None = None
    evaluate_from: date | None = None
    skips_month: bool = False


@dataclass(frozen=True)
class SideRead:
    name: str
    dataset: str
    start: date
    end: date
    ppy: int = 252
    lag: int = 1


@dataclass(frozen=True)
class Prereg:
    """A validated pre-registration; ``sha256`` is that of the file's bytes."""

    id: str
    title: str
    team: str
    published_evidence: list
    role: str
    universe: object
    dataset: str
    dev_start: date
    dev_end: date
    locked_start: date
    locked_end: date
    replication: list[Replication]
    benchmark: str
    factors: list
    headline: str
    grid: dict
    costs: dict
    cash: str
    sizing: object
    falsified_if: object
    mix: dict | None
    ppy: int
    lag: int
    execution: str | None
    warmup_days: int
    unit: str | None
    alpha_t: float | None
    max_tier: str | None
    factor_gate: bool
    conditions: tuple[str, ...]
    side_reads: tuple[SideRead, ...]
    terms_sha256: str
    sha256: str
    path: Path


# ------------------------------------------------------------------------------- paths
def prereg_dir() -> Path:
    return registry.research_dir() / "prereg"


def path_of(prereg_id: str) -> Path:
    if not _ID.match(prereg_id or ""):
        raise PreregError(f"id {prereg_id!r} must be lower-case snake_case")
    return prereg_dir() / f"{prereg_id}.md"


def frozen_path() -> Path:
    return prereg_dir() / "frozen.csv"


def locked_reads_path() -> Path:
    return registry.research_dir() / "locked_reads.csv"


# -------------------------------------------------------------------------- validation
class _Loader(yaml.SafeLoader):
    """SafeLoader that refuses a key written twice (yaml would silently keep the last)."""


def _mapping(loader, node, deep=False):
    seen = set()
    for key_node, _ in node.value:
        key = loader.construct_object(key_node, deep=deep)
        if key in seen:
            raise PreregError(f"key {key!r} appears twice (line {key_node.start_mark.line + 2})")
        seen.add(key)
    return loader.construct_mapping(node, deep)


_Loader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, _mapping)


def _text(v) -> bool:
    return isinstance(v, str) and bool(v.strip())


def _texts(v, allow_empty: bool) -> bool:
    return isinstance(v, list) and (allow_empty or bool(v)) and all(_text(x) for x in v)


def _number(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _date(v) -> date | None:
    if isinstance(v, datetime):
        return None
    if isinstance(v, date):
        return v
    if isinstance(v, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", v):
        try:
            return date.fromisoformat(v)
        except ValueError:
            return None
    return None


def _unknown(key: str, known) -> str:
    near = difflib.get_close_matches(str(key), known, n=1)
    return f"unknown key {key!r}" + (f" (did you mean {near[0]!r}?)" if near else "")


def _check_costs(costs, errors: list) -> None:
    if not isinstance(costs, dict) or not ({"bps", "ticks_per_side"} & set(costs)):
        errors.append("costs: need a mapping with 'bps' (or 'ticks_per_side' for futures)")
        return
    errors.extend(f"costs: {_unknown(k, COST_KEYS)}" for k in costs if k not in COST_KEYS)
    for key, value in costs.items():
        values = value.values() if isinstance(value, dict) else [value]
        if not all(_number(x) and x >= 0 for x in values):
            errors.append(f"costs.{key}: numbers of at least 0 (or instrument: number)")


def _check_grid(grid, errors: list) -> None:
    if not isinstance(grid, dict):
        errors.append("grid: a mapping parameter: [values] ({} for a single rule)")
        return
    for key, values in grid.items():
        if not isinstance(values, list) or not values:
            errors.append(f"grid.{key}: a non-empty list of values")
            continue
        if len({repr(v) for v in values}) != len(values):
            errors.append(f"grid.{key}: a value appears twice")


def _whole(v, allowed=None) -> bool:
    return isinstance(v, int) and not isinstance(v, bool) and (allowed is None or v in allowed)


def _timing(ppy, lag, execution, where: str, errors: list) -> None:
    if not _whole(ppy, PERIODS):
        errors.append(f"{where}ppy: one of {PERIODS}")
    if not _whole(lag, (0, 1)):
        errors.append(f"{where}lag: 1, or 0 for an upper bound")
    if execution not in EXECUTIONS or (execution and lag != 0):
        errors.append(f"{where}execution: 'intraday_1540', with lag 0, or leave it out")


def _options(item: dict, data: dict, where: str, errors: list) -> dict:
    """The optional keys of a replication set; what is not given is as in the main test."""
    main = {"ppy": 252, "lag": 1, "execution": None, **{k: data[k] for k in (
        "ppy", "lag", "execution", "grid", "costs", "cash") if k in data}}
    if "lag" in item and "execution" not in item:
        main["execution"] = None
    out = {k: item.get(k, main.get(k)) for k in REPLICATION_OPTIONS
           if k not in ("evaluate_from", "skips_month")}
    out["skips_month"] = item.get("skips_month", False)
    if not isinstance(out["skips_month"], bool):
        errors.append(f"{where}skips_month: true or false")
    _timing(out["ppy"], out["lag"], out["execution"], where, errors)
    if out["cash"] not in (*CASH, "text"):
        errors.append(f"{where}cash: one of {(*CASH, 'text')}")
    if "grid" in item:
        _check_grid(item["grid"], errors)
    if "costs" in item and item["costs"] != "text":
        _check_costs(item["costs"], errors)
    out["evaluate_from"] = _date(item["evaluate_from"]) if "evaluate_from" in item else None
    if "evaluate_from" in item and out["evaluate_from"] is None:
        errors.append(f"{where}evaluate_from: a date YYYY-MM-DD")
    return out


def _side_reads(items, errors: list) -> tuple[SideRead, ...]:
    out = []
    for i, item in enumerate(items or []):
        where = f"side_reads[{i}]"
        if not isinstance(item, dict) or set(item) - set(SIDE_KEYS) \
                or not {"name", "dataset", "start", "end"} <= set(item):
            errors.append(f"{where}: a mapping with {', '.join(SIDE_KEYS)}")
            continue
        one = {"ppy": 252, "lag": 1, **item, "start": _date(item["start"]),
               "end": _date(item["end"])}
        if one["start"] is None or one["end"] is None or one["start"] >= one["end"]:
            errors.append(f"{where}: start and end must be dates with start < end")
            continue
        _timing(one["ppy"], one["lag"], None, f"{where}.", errors)
        out.append(SideRead(**one))
    return tuple(out)


def _check_replication(items, data: dict, errors: list) -> list[Replication]:
    if not isinstance(items, list):
        errors.append("replication: a list (may be [])")
        return []
    out = []
    for i, item in enumerate(items):
        where = f"replication[{i}]"
        if not isinstance(item, dict):
            errors.append(f"{where}: a mapping with {', '.join(REPLICATION_KEYS)}")
            continue
        errors.extend(f"{where}: {_unknown(k, REPLICATION_KEYS + REPLICATION_OPTIONS)}"
                      for k in item if k not in REPLICATION_KEYS + REPLICATION_OPTIONS)
        missing = [k for k in REPLICATION_KEYS if k not in item]
        if missing:
            errors.append(f"{where}: missing {', '.join(missing)}")
            continue
        if not all(_text(item[k]) for k in ("name", "dataset", "reason")):
            errors.append(f"{where}: name, dataset and reason must be non-empty text")
            continue
        start, end = _date(item["start"]), _date(item["end"])
        if start is None or end is None or start >= end:
            errors.append(f"{where}: start and end must be dates YYYY-MM-DD with start < end")
            continue
        first, last = _date(data.get("dev_start")), _date(data.get("locked_end"))
        if item["dataset"] == data.get("dataset") and first and last \
                and start <= last and end >= first:
            errors.append(f"{where}: overlaps the development or locked period of the same "
                          "dataset, so it is not unused data")
        out.append(Replication(item["name"], item["dataset"], start, end, item["reason"],
                               **_options(item, data, f"{where}.", errors)))
    for attr in ("name", "dataset"):
        values = [getattr(r, attr) for r in out]
        if len(set(values)) != len(values):
            errors.append(f"replication: every set needs its own {attr} (one read per dataset)")
    return out


def validate(data: dict) -> tuple[dict, list[str]]:
    """``(cleaned values, problems)`` for a parsed front matter."""
    errors: list[str] = []
    allowed = (*KEYS, *OPTIONS)
    errors.extend(_unknown(k, allowed) for k in data if k not in allowed)
    missing = [k for k in KEYS if k not in data]
    if missing:
        errors.append("missing key(s): " + ", ".join(missing))
    have = set(data)
    for key in ("id", "title", "team", "dataset", "benchmark"):
        if key in have and not _text(data[key]):
            errors.append(f"{key}: non-empty text")
    if str(data.get("dataset", "")).lower().startswith("synthetic"):
        errors.append("dataset: 'synthetic' is reserved for made-up data")
    if "published_evidence" in have and not _texts(data["published_evidence"], True):
        errors.append("published_evidence: a list of sources as text ([] if there is none)")
    if "factors" in have and not _texts(data["factors"], True):
        errors.append("factors: a list of names ([] if none)")
    for key, options in (("role", ROLES), ("headline", HEADLINES), ("cash", CASH)):
        if key in have and data[key] not in options:
            errors.append(f"{key}: one of {' | '.join(options)}, got {data[key]!r}")
    for key in ("universe", "sizing", "falsified_if"):
        if key in have and not (_text(data[key]) or (isinstance(data[key], (list, dict))
                                                     and data[key])):
            errors.append(f"{key}: must not be empty")
    clean = dict(data)
    for key in ("dev_start", "dev_end", "locked_start", "locked_end"):
        if key in have:
            clean[key] = _date(data[key])
            if clean[key] is None:
                errors.append(f"{key}: a date YYYY-MM-DD, got {data[key]!r}")
    d0, d1, l0, l1 = (clean.get(k) for k in ("dev_start", "dev_end", "locked_start",
                                             "locked_end"))
    if d0 and d1 and d0 >= d1:
        errors.append("dev_start must be before dev_end")
    if d1 and l0 and d1 >= l0:
        errors.append("dev_end must be before locked_start (the locked period is unseen data)")
    if l0 and l1 and l0 > l1:
        errors.append("locked_start must not be after locked_end")
    if "costs" in have:
        _check_costs(data["costs"], errors)
    if "grid" in have:
        _check_grid(data["grid"], errors)
    if "replication" in have:
        clean["replication"] = _check_replication(data["replication"], data, errors)
    mix = data.get("mix")
    if data.get("role") == "diversifier":
        if not isinstance(mix, dict) or mix.get("rule") not in MIX_RULES \
                or set(mix) - {"rule", "weight"}:
            errors.append(f"mix: a diversifier needs {{rule: {' | '.join(MIX_RULES)}}}")
        elif (mix["rule"] == "fixed") != ("weight" in mix):
            errors.append("mix.weight: give it with rule 'fixed', and only then")
        elif "weight" in mix and not (_number(mix["weight"]) and 0 < mix["weight"] <= 1):
            errors.append("mix.weight: a number in (0, 1]")
    elif mix is not None:
        errors.append("mix: only for role diversifier")
    clean["mix"] = mix
    for key, default in (("ppy", 252), ("lag", 1), ("execution", None), ("warmup_days", 0),
                         ("unit", None), ("alpha_t", None), ("max_tier", None),
                         ("factor_gate", False)):
        clean[key] = data.get(key, default)
    _timing(clean["ppy"], clean["lag"], clean["execution"], "", errors)
    if not _whole(clean["warmup_days"]) or clean["warmup_days"] < 0:
        errors.append("warmup_days: a whole number of at least 0")
    if clean["unit"] not in (None, "window"):
        errors.append("unit: 'window', or leave it out")
    if clean["alpha_t"] is not None and not (_number(clean["alpha_t"]) and clean["alpha_t"] >= 2):
        errors.append("alpha_t: a number of at least 2.0 (the bar can only be raised)")
    if not isinstance(clean["factor_gate"], bool):
        errors.append("factor_gate: true or false")
    if clean["max_tier"] not in (None, "B", "C"):
        errors.append("max_tier: B or C")
    if not _texts(data.get("conditions", []), True):
        errors.append("conditions: a list of names")
    clean["conditions"] = tuple(data.get("conditions", []))
    clean["side_reads"] = _side_reads(data.get("side_reads"), errors)
    return clean, errors


def _terms_of(prereg_id: str) -> dict:
    """The entry of terms.yaml for a file that was frozen without the optional keys."""
    every = yaml.load(TERMS.read_text(), Loader=_Loader) if TERMS.exists() else {}  # noqa: S506
    return dict((every or {}).get(prereg_id) or {})


def _add_terms(data: dict, terms: dict, errors: list) -> dict:
    """``data`` plus ``terms``. A term may add a key, never replace one."""
    out = dict(data)
    known = (*OPTIONS, "replication", "add_replication", "add_costs", "why")
    errors.extend(f"terms.yaml: {_unknown(k, known)}" for k in terms if k not in known)
    for key in OPTIONS:
        if key in terms:
            if key in data:
                errors.append(f"terms.yaml: {key} is in the front matter already")
            out[key] = terms[key]
    sets = [dict(r) if isinstance(r, dict) else r for r in data.get("replication") or []]
    by_name = {r.get("name"): r for r in sets if isinstance(r, dict)}
    for name, more in (terms.get("replication") or {}).items():
        if name not in by_name:
            errors.append(f"terms.yaml: no replication set {name!r}")
        elif set(more) - set(REPLICATION_OPTIONS) or set(more) & set(by_name[name]):
            errors.append(f"terms.yaml: {name}: only {REPLICATION_OPTIONS}, and nothing twice")
        else:
            by_name[name].update(more)
    out["replication"] = sets + list(terms.get("add_replication") or [])
    extra = terms.get("add_costs")
    if extra:
        costs = dict(data["costs"])
        for key, value in extra.items():
            if not (isinstance(costs.get(key), dict) and isinstance(value, dict)) \
                    or set(value) & set(costs[key]):
                errors.append(f"terms.yaml: add_costs.{key} may only name further instruments")
                continue
            costs[key] = {**costs[key], **value}
        out["costs"] = costs
    return out


def load(prereg_id: str) -> Prereg:
    """Read and validate ``prereg/<id>.md``; raises :class:`PreregError` listing every problem."""
    path = path_of(prereg_id)
    if not path.exists():
        raise PreregError(f"no pre-registration {path}: write it before the first backtest")
    raw = path.read_bytes()
    found = _FRONT.match(raw.decode("utf-8"))
    if not found:
        raise PreregError(f"{path}: must start with a YAML front matter between two '---' lines")
    try:
        data = yaml.load(found.group(1), Loader=_Loader)  # noqa: S506 (SafeLoader subclass)
    except yaml.YAMLError as exc:
        raise PreregError(f"{path}: front matter is not valid YAML: {exc}") from exc
    if not isinstance(data, dict):
        raise PreregError(f"{path}: the front matter must be a mapping of keys")
    terms, clashes = _terms_of(prereg_id), []
    clean, errors = validate(_add_terms(data, terms, clashes) if terms else data)
    errors += clashes
    if data.get("id") != prereg_id:
        errors.append(f"id is {data.get('id')!r} but the file is named {prereg_id}.md")
    if errors:
        raise PreregError(f"{path}:\n  " + "\n  ".join(errors))
    pinned = yaml.safe_dump(terms, sort_keys=True).encode() if terms else b""
    return Prereg(sha256=hashlib.sha256(raw).hexdigest(), path=path,
                  terms_sha256=hashlib.sha256(pinned).hexdigest() if terms else "", **clean)


# ------------------------------------------------------------------------------ freezing
def _git(*args: str) -> bytes:
    done = subprocess.run(["git", "-C", str(registry.root()), *args], capture_output=True)
    if done.returncode != 0:
        raise PreregError(f"git {' '.join(args)}: {done.stderr.decode(errors='replace').strip()}")
    return done.stdout


def _frozen_rows(prereg_id: str) -> list[dict]:
    return [r for r in registry.read_csv_rows(frozen_path(), FROZEN_HEADER) if r["id"] == prereg_id]


def locked_reads(prereg_id: str | None = None) -> list[dict]:
    """Rows of ``locked_reads.csv`` (all, or those of one id)."""
    rows = registry.read_csv_rows(locked_reads_path(), LOCKED_HEADER)
    return rows if prereg_id is None else [r for r in rows if r["id"] == prereg_id]


def freeze(prereg_id: str, code_commit: str, amendment: str | None = None) -> dict:
    """Pin the committed file and the code commit; returns the row of ``prereg/frozen.csv``.

    The file must be committed and unchanged. Freezing other content than before needs
    ``amendment="reason"`` and is refused once any locked or replication read has happened.
    """
    pre = load(prereg_id)
    relative = pre.path.relative_to(registry.root()).as_posix()
    try:
        committed = _git("show", f"HEAD:./{relative}")
    except PreregError as exc:
        raise PreregError(f"{relative} is not committed: commit it, then freeze") from exc
    if hashlib.sha256(committed).hexdigest() != pre.sha256:
        raise PreregError(f"{relative} differs from the committed version: commit it first")
    try:
        commit = _git("rev-parse", "--verify", f"{code_commit}^{{commit}}").decode().strip()
    except PreregError as exc:
        raise PreregError(f"code commit {code_commit!r} does not exist") from exc
    with registry.locked_csv(frozen_path(), FROZEN_HEADER) as table:
        rows = [r for r in table.rows() if r["id"] == prereg_id]
        changed = bool(rows) and (rows[-1]["sha256"], rows[-1]["terms_sha256"]) != (
            pre.sha256, pre.terms_sha256)
        if rows and rows[-1]["commit"] != commit and locked_reads(prereg_id):
            raise PreregError(f"{prereg_id}: its locked data has been read, so neither the "
                              "pre-registration nor the code commit can be frozen anew")
        if changed:
            if locked_reads(prereg_id):
                raise PreregError(f"{prereg_id}: its locked data has been read, so the "
                                  "pre-registration cannot be amended any more")
            if not (amendment or "").strip():
                raise PreregError(f"{prereg_id} was frozen with other content: pass "
                                  'amendment="reason"')
        elif rows and rows[-1]["commit"] == commit:
            return rows[-1]  # already frozen exactly like this
        row = {"id": prereg_id, "sha256": pre.sha256, "terms_sha256": pre.terms_sha256,
               "commit": commit,
               "time": registry.utc_now(), "amendment": (amendment or "") if changed else ""}
        table.append([row])
    return row


def require_frozen(prereg_id: str) -> tuple[Prereg, dict]:
    """The pre-registration and its latest frozen row; raises if the file is not that one."""
    pre = load(prereg_id)
    rows = _frozen_rows(prereg_id)
    if not rows:
        raise PreregError(f"{prereg_id} is not frozen: commit the file, then "
                          f'prereg.freeze("{prereg_id}", <code commit>)')
    if (rows[-1]["sha256"], rows[-1]["terms_sha256"]) != (pre.sha256, pre.terms_sha256):
        raise PreregError(f"{prereg_id} (or its entry in terms.yaml) was changed after it "
                          "was frozen (freeze it again with an amendment "
                          "reason, or restore the frozen text)")
    return pre, rows[-1]


def status(prereg_id: str) -> dict:
    """What exists for this id: file, validity, hash, freezing and locked reads."""
    out = {"id": prereg_id, "exists": path_of(prereg_id).exists(), "valid": False, "error": None,
           "sha256": None, "frozen": False, "frozen_rows": _frozen_rows(prereg_id),
           "locked_reads": locked_reads(prereg_id)}
    try:
        pre = load(prereg_id)
    except PreregError as exc:
        out["error"] = str(exc)
        return out
    out.update(valid=True, sha256=pre.sha256)
    out["frozen"] = bool(out["frozen_rows"]) and out["frozen_rows"][-1]["sha256"] == pre.sha256
    return out


def every_id() -> list[str]:
    """All pre-registrations in the folder (README.md is none)."""
    return sorted(p.stem for p in prereg_dir().glob("*.md") if _ID.match(p.stem))


def main(argv: list[str]) -> None:
    """``check``: parse every file. ``freeze-all <commit>``: freeze every file at that commit."""
    if argv[:1] == ["check"]:
        for name in every_id():
            pre = load(name)
            print(f"{name}: ok, {pre.sha256[:12]}, {len(pre.replication)} replication set(s)")
    elif argv[:1] == ["freeze-all"] and len(argv) == 2:
        for name in every_id():
            load(name)  # all must parse before the first is frozen
        for name in every_id():
            print(name, freeze(name, argv[1])["sha256"])
    else:
        raise SystemExit("usage: python -m bench.prereg check | freeze-all <commit>")


if __name__ == "__main__":
    main(sys.argv[1:])
