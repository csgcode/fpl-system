"""`fpl benchmark`: other managers' results, kept as a yardstick for ours.

For a completed round N, `collect` records a cohort — the top of the overall
league and a control group around a chosen overall rank — then stores each
member's entry history and the picks of every completed round. `import` loads
the one-off collection of 2026-12-18 into the same layout, and `report`
(fpl/benchmark_report.py) compares our rounds with both groups.

Monitoring and retrospectives only. Nothing in the decision pipeline reads
this data: players are judged on underlying performance, never on what
other managers own, buy or captain.

Layout under the benchmark root (data/benchmark/, git-ignored):

    cohorts/round{N}/cohort.json     who was in each group after round N
    entries/<entry id>/history.json  the entry's per-round history (refetched
                                     each collection; old copies archived)
    entries/<entry id>/picks-e{M}.json  picks of round M (final once stored)

Only allow-listed fields are written: every response is validated by a model
below and its dump, not the payload, is saved, so a manager or team name the
API sends is dropped before anything reaches disk.
"""

from __future__ import annotations

import argparse
import json
import math
import re
import subprocess
import sys
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal

import requests
from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

from fpl.api import BASE_URL, FplApi
from fpl.clock import utcnow
from fpl.http import HttpGateway, RequestsGateway
from fpl.models import Bootstrap
from fpl.replay import (
    ReplayGateway,
    ReplayMissError,
    ReplayNetworkRefusedError,
    replay_dir,
)
from fpl.store import SnapshotStore

OVERALL_LEAGUE = 314
PAGE_SIZE = 50
MIN_REQUEST_INTERVAL_S = 0.5
BACKOFF_S = (5.0, 15.0, 45.0, 120.0)
MAX_RETRY_AFTER_S = 300.0
DEFAULT_TOP = 100
DEFAULT_CONTROL_RANK = 10_000
DEFAULT_CONTROL_SIZE = 100
SCHEMA_VERSION = 1
GROUPS = ("top", "control")
Group = Literal["top", "control"]

_GW_DIR = re.compile(r"^gw(\d+)$")
_ONE_OFF_PICKS = re.compile(r"^picks-gw(\d+)\.json$")


# --- response models: the allow-list of what is stored -------------------------


class _Inbound(BaseModel):
    # Unknown fields are dropped, never stored: names travel in them.
    model_config = ConfigDict(frozen=True, extra="ignore")


class _Own(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


class StandingsRow(_Inbound):
    entry: int = Field(ge=1)
    rank: int = Field(ge=1)
    total: int


class StandingsBody(_Inbound):
    has_next: bool
    page: int = Field(ge=1)
    results: tuple[StandingsRow, ...]


class StandingsPage(_Inbound):
    standings: StandingsBody


class HistoryRound(_Inbound):
    event: int = Field(ge=1, le=38)
    points: int
    total_points: int
    rank: int | None = None
    overall_rank: int | None = None
    bank: int = Field(ge=0)
    value: int = Field(ge=0)
    event_transfers: int = Field(ge=0)
    event_transfers_cost: int = Field(ge=0)
    points_on_bench: int = Field(ge=0)


class ManagerHistory(_Inbound):
    current: tuple[HistoryRound, ...]

    @model_validator(mode="after")
    def _one_row_per_round(self) -> ManagerHistory:
        events = [r.event for r in self.current]
        if len(events) != len(set(events)):
            raise ValueError(f"history repeats a round: {sorted(events)}")
        return self

    def by_round(self) -> dict[int, HistoryRound]:
        return {r.event: r for r in self.current}


class AutoSub(_Inbound):
    element_in: int
    element_out: int
    event: int


class SquadPick(_Inbound):
    element: int = Field(ge=1)
    position: int = Field(ge=1, le=15)
    multiplier: int = Field(ge=0, le=3)
    is_captain: bool
    is_vice_captain: bool
    element_type: int = Field(ge=1, le=4)


class _RoundRef(_Inbound):
    event: int


class ManagerPicks(_Inbound):
    active_chip: str | None
    automatic_subs: tuple[AutoSub, ...]
    picks: tuple[SquadPick, ...]
    # Read to check the round, never stored.
    entry_history: _RoundRef | None = Field(default=None, exclude=True)

    @model_validator(mode="after")
    def _a_full_squad(self) -> ManagerPicks:
        if len(self.picks) != 15:
            raise ValueError(f"expected 15 picks, got {len(self.picks)}")
        if sorted(p.position for p in self.picks) != list(range(1, 16)):
            raise ValueError("pick positions are not 1-15, each once")
        if sum(p.is_captain for p in self.picks) != 1:
            raise ValueError("expected exactly one captain")
        return self


class Member(_Own):
    entry: int
    group: Group
    position: int
    rank: int
    total: int


class Cohort(_Own):
    schema_version: Literal[1]
    round: int
    league: int
    source: str
    collected_at: datetime
    windows: dict[Group, tuple[int, int]]
    members: tuple[Member, ...]

    def in_group(self, group: str) -> list[Member]:
        return [m for m in self.members if m.group == group]


def _parse(model: type[BaseModel], payload: object, where: str):
    try:
        return model.model_validate(payload)
    except ValidationError as exc:
        first = exc.errors()[0]
        loc = ".".join(str(part) for part in first.get("loc", ())) or "(top level)"
        raise ValueError(f"{where}: unexpected response shape at {loc}: {first.get('msg')}") from None


# --- polite network access ----------------------------------------------------------


@dataclass
class Network:
    """The network seam: tests pass a scripted gateway and a fake clock."""

    gateway: HttpGateway
    sleep: Callable[[float], None] = time.sleep
    monotonic: Callable[[], float] = time.monotonic
    now: Callable[[], datetime] = utcnow


class ApiRefusedError(RuntimeError):
    """The API kept refusing (403, or 429/5xx through every backoff step)."""


class NotFoundError(LookupError):
    pass


@dataclass
class RequestStats:
    requests: int = 0
    retries: int = 0
    throttled: int = 0
    server_errors: int = 0

    def line(self) -> str:
        return (f"requests {self.requests}, retries {self.retries}, "
                f"throttled (429) {self.throttled}, server errors {self.server_errors}")


class PoliteGateway:
    """An HttpGateway that starts at most one request per
    MIN_REQUEST_INTERVAL_S, waits BACKOFF_S (or a longer Retry-After) after a
    429, 5xx or connection failure, and gives up with ApiRefusedError once the
    steps run out or at the first 403. A 404 raises NotFoundError."""

    def __init__(self, network: Network) -> None:
        self._network = network
        self._last_start: float | None = None
        self.stats = RequestStats()

    def get_json(self, url: str) -> dict | list:
        failure, wait = "", 0.0
        for attempt in range(len(BACKOFF_S) + 1):
            if attempt:
                self.stats.retries += 1
                self._network.sleep(wait)
            self._pace()
            self.stats.requests += 1
            try:
                return self._network.gateway.get_json(url)
            except requests.HTTPError as exc:
                response = exc.response
                status = response.status_code if response is not None else None
                if status == 404:
                    raise NotFoundError(url) from None
                if status == 403:
                    raise ApiRefusedError(f"{url} answered HTTP 403: the API is refusing this "
                                          f"client") from None
                if status is None or (status != 429 and status < 500):
                    raise
                if status == 429:
                    self.stats.throttled += 1
                else:
                    self.stats.server_errors += 1
                failure = f"HTTP {status}"
                wait = max(_step(attempt), _retry_after(response))
            except (ReplayMissError, ReplayNetworkRefusedError) as exc:
                raise ValueError(str(exc)) from None
            except (requests.ConnectionError, requests.Timeout) as exc:
                failure = type(exc).__name__
                wait = _step(attempt)
        raise ApiRefusedError(f"{url} failed {len(BACKOFF_S) + 1} times, last with {failure}")

    def _pace(self) -> None:
        if self._last_start is not None:
            gap = self._network.monotonic() - self._last_start
            if gap < MIN_REQUEST_INTERVAL_S:
                self._network.sleep(MIN_REQUEST_INTERVAL_S - gap)
        self._last_start = self._network.monotonic()


def _step(attempt: int) -> float:
    return BACKOFF_S[min(attempt, len(BACKOFF_S) - 1)]


def _retry_after(response: requests.Response | None) -> float:
    raw = response.headers.get("Retry-After", "") if response is not None else ""
    try:
        seconds = float(raw)
    except ValueError:
        return 0.0
    return min(seconds, MAX_RETRY_AFTER_S) if math.isfinite(seconds) and seconds > 0 else 0.0


# --- cohort selection --------------------------------------------------------------


@dataclass(frozen=True)
class CohortSpec:
    top: int = DEFAULT_TOP
    control_rank: int = DEFAULT_CONTROL_RANK
    control_size: int = DEFAULT_CONTROL_SIZE

    def windows(self) -> dict[str, tuple[int, int]]:
        """Overall-league positions per group: 1..top, and control_size
        positions centred on control_rank (9951-10050 for 10000 and 100)."""
        start = self.control_rank - self.control_size // 2 + 1
        end = start + self.control_size - 1
        if start <= self.top:
            raise ValueError(f"the control group (positions {start}-{end}) overlaps the top "
                             f"{self.top}; choose a deeper --control-rank")
        return {"top": (1, self.top), "control": (start, end)}

    def pages(self) -> list[int]:
        return sorted({page for lo, hi in self.windows().values()
                       for page in range(_page_of(lo), _page_of(hi) + 1)})


def _page_of(position: int) -> int:
    return (position - 1) // PAGE_SIZE + 1


def select_members(spec: CohortSpec, pages: dict[int, StandingsBody]) -> list[Member]:
    for number, body in pages.items():
        if body.page != number:
            raise ValueError(f"standings page {number} came back as page {body.page}")
        if body.has_next and len(body.results) != PAGE_SIZE:
            raise ValueError(f"standings page {number} has {len(body.results)} rows, "
                             f"expected {PAGE_SIZE}")
    members: list[Member] = []
    for group, (lo, hi) in spec.windows().items():
        for position in range(lo, hi + 1):
            body = pages[_page_of(position)]
            index = (position - 1) % PAGE_SIZE
            if index >= len(body.results):
                raise ValueError(f"standings page {body.page} has {len(body.results)} rows: "
                                 f"there is no overall position {position}")
            row = body.results[index]
            members.append(Member(entry=row.entry, group=group, position=position,
                                  rank=row.rank, total=row.total))
    entries = [m.entry for m in members]
    repeated = sorted({e for e in entries if entries.count(e) > 1})
    if repeated:
        raise ValueError(f"entries {repeated} appear twice: the table moved while it was "
                         f"read; collect again")
    return members


# --- storage ------------------------------------------------------------------------


def default_root(raw_root: Path) -> Path:
    """Beside the raw tree: data/benchmark for data/raw."""
    return raw_root.parent / "benchmark"


class BenchmarkStore:
    def __init__(self, root: Path, now: Callable[[], datetime] = utcnow) -> None:
        self.root = root
        self.cohorts = SnapshotStore(root / "cohorts", now, dir_name=lambda r: f"round{r}")
        self.entries = SnapshotStore(root / "entries", now, dir_name=str)

    def cohort(self, gw: int) -> Cohort | None:
        if not self.cohorts.exists(gw, "cohort"):
            return None
        return Cohort.model_validate(self.cohorts.load(gw, "cohort"))

    def save_cohort(self, cohort: Cohort, source_url: str, basis: str) -> None:
        self.cohorts.save(cohort.round, "cohort", cohort.model_dump(mode="json"), source_url,
                          final=True, basis=basis)

    def history(self, entry: int) -> ManagerHistory | None:
        if not self.entries.exists(entry, "history"):
            return None
        return ManagerHistory.model_validate(self.entries.load(entry, "history"))

    def history_fetched_at(self, entry: int) -> datetime | None:
        return self.entries.fetched_at(entry, "history")

    def save_history(self, entry: int, history: ManagerHistory, source_url: str) -> None:
        self.entries.save(entry, "history", history.model_dump(mode="json"), source_url)

    def has_picks(self, entry: int, event: int) -> bool:
        return self.entries.is_final(entry, f"picks-e{event}")

    def picks(self, entry: int, event: int) -> ManagerPicks | None:
        name = f"picks-e{event}"
        if not self.entries.exists(entry, name):
            return None
        return ManagerPicks.model_validate(self.entries.load(entry, name))

    def save_picks(self, entry: int, event: int, picks: ManagerPicks, source_url: str,
                   basis: str) -> None:
        self.entries.save(entry, f"picks-e{event}", picks.model_dump(mode="json"), source_url,
                          final=True, basis=basis)


# --- the round gate ------------------------------------------------------------------


def latest_bootstrap(raw_root: Path) -> tuple[int, Bootstrap, datetime | None]:
    """The most recently fetched kept bootstrap under raw_root."""
    store = SnapshotStore(raw_root)
    found: list[tuple[datetime, int]] = []
    if raw_root.is_dir():
        for directory in raw_root.iterdir():
            m = _GW_DIR.match(directory.name)
            if m and store.exists(int(m.group(1)), "bootstrap"):
                gw = int(m.group(1))
                when = store.fetched_at(gw, "bootstrap") or datetime.min.replace(tzinfo=UTC)
                found.append((when, gw))
    if not found:
        raise ValueError(f"no cached bootstrap under {raw_root}: fetch one first "
                         f"(python -m fpl bootstrap --gw <next gw>)")
    _, gw = max(found)
    return gw, Bootstrap.model_validate(store.load(gw, "bootstrap")), store.fetched_at(gw, "bootstrap")


@dataclass(frozen=True)
class RoundGate:
    """What the latest cached bootstrap says about a completed round."""

    basis: str
    bootstrap_gw: int
    current: int | None
    next_deadline: datetime | None


def require_round_checked(raw_root: Path, round_: int) -> RoundGate:
    """Refuses unless the latest cached bootstrap shows the round finished and
    data-checked — after that its picks and points no longer change."""
    gw, bootstrap, fetched_at = latest_bootstrap(raw_root)
    event = next((e for e in bootstrap.events if e.id == round_), None)
    when = fetched_at.isoformat() if fetched_at else "at an unknown time"
    if event is None or not (event.finished and event.data_checked):
        raise ValueError(
            f"round {round_} is not finished and data-checked in the latest cached "
            f"bootstrap (gw{gw}, fetched {when}); once FPL marks it checked, refresh it: "
            f"python -m fpl bootstrap --gw {gw} --force")
    return RoundGate(
        basis=f"bootstrap gw{gw} fetched {when} shows event {round_} finished and data_checked",
        bootstrap_gw=gw, current=bootstrap.current_gw(),
        next_deadline=bootstrap.deadline_for(round_ + 1))


def require_standings_after(gate: RoundGate, round_: int, now: datetime) -> None:
    """The standings are a live table, so a new cohort for round N is recorded
    only while N is the current round and round N+1 has not started."""
    if gate.current != round_:
        raise ValueError(
            f"the latest cached bootstrap (gw{gate.bootstrap_gw}) shows round {gate.current} "
            f"as the current round: the overall standings no longer show the table after "
            f"round {round_}, so the round {round_} cohort can no longer be collected")
    if gate.next_deadline is not None and now >= gate.next_deadline:
        raise ValueError(
            f"round {round_ + 1}'s deadline ({gate.next_deadline.isoformat()}) has passed: the "
            f"standings may include its points, so the round {round_} cohort can no longer be "
            f"collected. Refresh the bootstrap (python -m fpl bootstrap --gw "
            f"{gate.bootstrap_gw} --force) and collect round {round_ + 1} once it is "
            f"data-checked")


def require_git_ignored(root: Path) -> None:
    """Other managers' data must never reach the public repository: inside a
    git work tree the benchmark root has to be ignored."""
    anchor = root.resolve()
    while not anchor.exists():
        anchor = anchor.parent
    top = subprocess.run(["git", "-C", str(anchor), "rev-parse", "--show-toplevel"],
                         capture_output=True, text=True)
    if top.returncode != 0:
        return
    probe = root.resolve() / "cohorts" / "probe.json"
    ignored = subprocess.run(["git", "-C", top.stdout.strip(), "check-ignore", "-q", "--",
                              str(probe)], capture_output=True, text=True)
    if ignored.returncode == 0:
        return
    if ignored.returncode == 1:
        raise ValueError(f"{root} is not ignored by git: add it to .gitignore before "
                         f"storing other managers' data there")
    raise ValueError(f"git check-ignore failed for {root}: {ignored.stderr.strip()}")


# --- collect -------------------------------------------------------------------------


@dataclass
class CollectResult:
    cohort: Cohort
    reused_cohort: bool
    histories_fetched: int = 0
    histories_kept: int = 0
    picks_fetched: int = 0
    picks_kept: int = 0
    missing: list[str] = field(default_factory=list)


def collect(raw_root: Path, root: Path, round_: int, spec: CohortSpec, network: Network,
            progress: Callable[[str], None] = lambda _: None) -> tuple[CollectResult, RequestStats]:
    gate = require_round_checked(raw_root, round_)
    basis = gate.basis
    windows = spec.windows()
    polite = PoliteGateway(network)
    api = FplApi(polite)
    store = BenchmarkStore(root, network.now)
    # A stored cohort means this round's collection was interrupted. It is
    # resumed even after round N+1 has started: entry histories fetched then
    # carry later rounds, but their rows up to N are final, only picks up to N
    # are fetched, and the report reads rounds up to N.
    cohort = store.cohort(round_)
    reused = cohort is not None
    if cohort is not None and dict(cohort.windows) != windows:
        raise ValueError(f"the stored round {round_} cohort was recorded with "
                         f"{_windows_text(cohort.windows)}; this run asks for "
                         f"{_windows_text(windows)}: rerun with the stored options")
    if cohort is None:
        require_standings_after(gate, round_, network.now())
    try:
        if cohort is None:
            cohort = _fetch_cohort(api, spec, round_, network.now())
            store.save_cohort(cohort, f"{BASE_URL}/leagues-classic/{OVERALL_LEAGUE}/standings/ "
                                      f"pages {','.join(map(str, spec.pages()))}", basis)
        result = CollectResult(cohort=cohort, reused_cohort=reused)
        for done, member in enumerate(cohort.members, 1):
            _collect_member(api, store, member.entry, round_, cohort.collected_at, basis, result)
            if done % 25 == 0:
                progress(f"{done}/{len(cohort.members)} managers, {polite.stats.line()}")
    except ApiRefusedError as exc:
        raise ApiRefusedError(f"{exc}. Collection stopped after {polite.stats.line()}; what "
                              f"is stored is kept — run the same command later to resume") from None
    return result, polite.stats


def _windows_text(windows: dict[str, tuple[int, int]]) -> str:
    return ", ".join(f"{g} {windows[g][0]}-{windows[g][1]}" for g in GROUPS)


def _fetch_cohort(api: FplApi, spec: CohortSpec, round_: int, now: datetime) -> Cohort:
    pages: dict[int, StandingsBody] = {}
    for number in spec.pages():
        try:
            fetched = api.league_standings(OVERALL_LEAGUE, number)
        except NotFoundError:
            raise ValueError(f"standings page {number} does not exist") from None
        pages[number] = _parse(StandingsPage, fetched.payload, fetched.url).standings
    return Cohort(schema_version=SCHEMA_VERSION, round=round_, league=OVERALL_LEAGUE,
                  source="api", collected_at=now, windows=spec.windows(),
                  members=tuple(select_members(spec, pages)))


def _collect_member(api: FplApi, store: BenchmarkStore, entry: int, round_: int,
                    collection_started: datetime, basis: str, result: CollectResult) -> None:
    fetched_at = store.history_fetched_at(entry)
    history = store.history(entry)
    if history is not None and fetched_at is not None and fetched_at >= collection_started:
        result.histories_kept += 1
    else:
        try:
            fetched = api.entry_history(entry)
        except NotFoundError:
            result.missing.append(f"entry {entry}: history not found")
            return
        history = _parse(ManagerHistory, fetched.payload, fetched.url)
        store.save_history(entry, history, fetched.url)
        result.histories_fetched += 1
    for event in sorted(r.event for r in history.current if r.event <= round_):
        if store.has_picks(entry, event):
            result.picks_kept += 1
            continue
        try:
            fetched = api.event_picks(entry, event)
        except NotFoundError:
            result.missing.append(f"entry {entry}: picks of round {event} not found")
            continue
        picks = _parse(ManagerPicks, fetched.payload, fetched.url)
        if picks.entry_history is not None and picks.entry_history.event != event:
            raise ValueError(f"{fetched.url}: picks are for round {picks.entry_history.event}")
        store.save_picks(entry, event, picks, fetched.url, basis)
        result.picks_fetched += 1


# --- import ------------------------------------------------------------------------


@dataclass
class ImportResult:
    cohort: Cohort
    managers: int
    extra_entries: list[int]
    picks_rounds: tuple[int, int]
    picks_files: int


def import_one_off(src: Path, root: Path, round_: int, spec: CohortSpec,
                   collected_at: datetime | None = None) -> ImportResult:
    """Loads the 2026-12-18 one-off layout: standings/page-N.json (reduced
    pages), entries/<id>/history.json and picks-gw{M}.json, manifest.json.
    The collection time is the `collected_at` the source recorded in
    manifest.json or fetch_stats.json, else `collected_at`; file times are
    never used, because copying a folder changes them. Everything is read and
    validated before anything is written."""
    raw = src / "raw" if (src / "raw" / "manifest.json").is_file() else src
    manifest_path = raw / "manifest.json"
    if not manifest_path.is_file():
        raise ValueError(f"no manifest.json in {src} or {src / 'raw'}")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    rounds = manifest.get("rounds") or []
    if not rounds or max(rounds) != round_:
        raise ValueError(f"the manifest covers rounds {rounds}, not up to --round {round_}")
    pages = {}
    for number in spec.pages():
        path = raw / "standings" / f"page-{number}.json"
        if not path.is_file():
            raise ValueError(f"missing {path}")
        doc = json.loads(path.read_text(encoding="utf-8"))
        body = doc["standings"] if isinstance(doc, dict) and "standings" in doc else doc
        pages[number] = _parse(StandingsBody, body, str(path))
    members = select_members(spec, pages)
    _check_manifest(manifest, members)
    collected_at = _collection_time(raw, manifest, collected_at)
    cohort = Cohort(schema_version=SCHEMA_VERSION, round=round_, league=OVERALL_LEAGUE,
                    source=f"import:{src.name}", collected_at=collected_at,
                    windows=spec.windows(), members=tuple(members))
    us = manifest.get("us")
    entries = [m.entry for m in members] + ([us] if isinstance(us, int) else [])
    loaded = {entry: _read_one_off_entry(raw / "entries" / str(entry), round_) for entry in entries}

    store = BenchmarkStore(root, lambda: collected_at)
    if store.cohort(round_) is not None:
        raise ValueError(f"a round {round_} cohort is already stored under {root}")
    origin = f"import://{src.name}"
    for entry, (history, picks) in loaded.items():
        store.save_history(entry, history, f"{origin}/entries/{entry}/history.json")
        for event, pick in picks.items():
            store.save_picks(entry, event, pick, f"{origin}/entries/{entry}/picks-gw{event}.json",
                             basis=f"imported from {src.name}, collected after round {round_}")
    store.save_cohort(cohort, f"{origin}/standings", basis=f"imported from {src.name}")
    counts = [len(loaded[m.entry][1]) for m in members]
    return ImportResult(cohort=cohort, managers=len(members),
                        extra_entries=[e for e in entries if e not in {m.entry for m in members}],
                        picks_rounds=(min(counts), max(counts)),
                        picks_files=sum(len(p) for _, p in loaded.values()))


def _collection_time(raw: Path, manifest: dict, given: datetime | None) -> datetime:
    recorded = manifest.get("collected_at")
    stats = raw / "fetch_stats.json"
    if recorded is None and stats.is_file():
        recorded = json.loads(stats.read_text(encoding="utf-8")).get("collected_at")
    if recorded is not None:
        when = _aware(str(recorded))
        if given is not None and given != when:
            raise ValueError(f"--collected-at {given.isoformat()} differs from the collection "
                             f"time the source recorded ({when.isoformat()})")
        return when
    if given is None:
        raise ValueError("the source records no collection time: pass --collected-at with "
                         "the time the standings were fetched (ISO-8601 with a UTC offset)")
    return given


def _aware(raw: str) -> datetime:
    try:
        when = datetime.fromisoformat(raw)
    except ValueError:
        raise ValueError(f"not an ISO-8601 time: {raw!r}") from None
    if when.tzinfo is None:
        raise ValueError(f"{raw!r} has no UTC offset")
    return when


def _check_manifest(manifest: dict, members: list[Member]) -> None:
    for group, key in (("top", "top100"), ("control", "control")):
        listed = [row.get("entry") for row in manifest.get(key, [])]
        selected = [m.entry for m in members if m.group == group]
        if listed != selected:
            raise ValueError(f"the manifest's {key} list does not match the {group} group "
                             f"selected from the standings pages")


def _read_one_off_entry(folder: Path, round_: int) -> tuple[ManagerHistory, dict[int, ManagerPicks]]:
    history_path = folder / "history.json"
    if not history_path.is_file():
        raise ValueError(f"missing {history_path}")
    history = _parse(ManagerHistory, json.loads(history_path.read_text(encoding="utf-8")),
                     str(history_path))
    picks: dict[int, ManagerPicks] = {}
    for path in sorted(folder.iterdir()):
        m = _ONE_OFF_PICKS.match(path.name)
        if m and int(m.group(1)) <= round_:
            event = int(m.group(1))
            pick = _parse(ManagerPicks, json.loads(path.read_text(encoding="utf-8")), str(path))
            if pick.entry_history is not None and pick.entry_history.event != event:
                raise ValueError(f"{path}: picks are for round {pick.entry_history.event}")
            picks[event] = pick
    return history, picks


# --- CLI ----------------------------------------------------------------------------------


def register(sub: argparse._SubParsersAction, *, gameweek: Callable[[str], int],
             count: Callable[[str], int]) -> None:
    p = sub.add_parser(
        "benchmark",
        help="other managers' results as a yardstick for ours (monitoring only; local, "
             "git-ignored, never read by the decision pipeline)")
    actions = p.add_subparsers(dest="benchmark_action", required=True)

    def action(name: str, help_text: str) -> argparse.ArgumentParser:
        a = actions.add_parser(name, help=help_text)
        a.add_argument("--round", dest="round", type=gameweek, required=True,
                       help="a completed round: the cohort is recorded as of it")
        a.add_argument("--benchmark-root", type=Path, default=None,
                       help="default: benchmark/ beside the --data-root folder "
                            "(data/benchmark for data/raw); must be git-ignored")
        return a

    def cohort_args(a: argparse.ArgumentParser) -> None:
        a.add_argument("--top", type=count, default=DEFAULT_TOP,
                       help=f"overall positions 1..K (default {DEFAULT_TOP})")
        a.add_argument("--control-rank", type=count, default=DEFAULT_CONTROL_RANK,
                       help=f"overall position the control group centres on "
                            f"(default {DEFAULT_CONTROL_RANK})")
        a.add_argument("--control-size", type=count, default=DEFAULT_CONTROL_SIZE,
                       help=f"control group size (default {DEFAULT_CONTROL_SIZE})")

    collect_cmd = action("collect", "fetch the round's cohort, entry histories and new picks "
                                    "(public endpoints, at most 2 requests a second; resumable)")
    cohort_args(collect_cmd)
    import_cmd = action("import", "load the 2026-12-18 one-off collection as the --round cohort")
    import_cmd.add_argument("--from", dest="source", type=Path, required=True,
                            help="the one-off directory (holding raw/manifest.json)")
    import_cmd.add_argument("--collected-at", type=_aware, default=None,
                            help="when the one-off fetched the standings (ISO-8601 with a UTC "
                                 "offset); needed when the source records no time")
    cohort_args(import_cmd)
    report_cmd = action("report", "our rounds 1..N against the top and control groups "
                                  "(read-only)")
    report_cmd.add_argument("--format", choices=("table", "json"), default="table")
    report_cmd.add_argument("--entry-file", type=Path, default=None,
                            help="file holding our team_id (default: entry.json in the folder "
                                 "above --data-root, i.e. data/entry.json for data/raw)")


def default_network() -> Network:
    recordings = replay_dir()
    gateway: HttpGateway = (ReplayGateway(recordings) if recordings is not None
                            else RequestsGateway(timeout_s=30.0, retry=False))
    return Network(gateway=gateway)


def run(raw_root: Path, args: argparse.Namespace, network: Network | None = None) -> int:
    root = args.benchmark_root or default_root(raw_root)
    try:
        if args.benchmark_action == "report":
            from fpl import benchmark_report

            return benchmark_report.run(raw_root, root, args)
        require_git_ignored(root)
        spec = CohortSpec(args.top, args.control_rank, args.control_size)
        if args.benchmark_action == "import":
            return _print_import(
                import_one_off(args.source, root, args.round, spec, args.collected_at), root)
        result, stats = collect(raw_root, root, args.round, spec, network or default_network(),
                                progress=lambda line: print(line, file=sys.stderr))
        return _print_collect(result, stats, root)
    except ApiRefusedError as exc:
        print(f"error: stopped: {exc}", file=sys.stderr)
        return 1


def _group_line(cohort: Cohort) -> str:
    parts = []
    for group in GROUPS:
        lo, hi = cohort.windows[group]
        parts.append(f"{group} positions {lo}-{hi}: {len(cohort.in_group(group))}")
    return "; ".join(parts)


def _print_collect(result: CollectResult, stats: RequestStats, root: Path) -> int:
    cohort = result.cohort
    state = "reused (resuming)" if result.reused_cohort else "recorded"
    print(f"cohort of round {cohort.round} {state}, collected {cohort.collected_at.isoformat()}: "
          f"{_group_line(cohort)}")
    print(f"collected {len(cohort.members)} managers under {root}: histories fetched "
          f"{result.histories_fetched}, kept {result.histories_kept}; picks fetched "
          f"{result.picks_fetched}, kept {result.picks_kept}")
    print(stats.line())
    for line in result.missing:
        print(f"not found: {line}")
    return 0


def _print_import(result: ImportResult, root: Path) -> int:
    lo, hi = result.picks_rounds
    print(f"imported {result.managers} managers as the round {result.cohort.round} cohort under "
          f"{root}: {_group_line(result.cohort)}")
    print(f"picks rounds per manager: {lo}-{hi}; picks files {result.picks_files}")
    if result.extra_entries:
        print(f"also stored outside the cohort: entries {', '.join(map(str, result.extra_entries))}")
    return 0

