"""`fpl benchmark`: collect, import and report, driven through main() over a
scripted gateway, a fake clock and tmp_path roots. Entry ids are synthetic;
every manager and team name in these payloads contains SECRET so a test can
search the stored bytes for it."""

from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
import requests

from fpl.__main__ import main
from fpl.api import BASE_URL
from fpl.benchmark import Network
from fpl.replay import ReplayGateway
from fpl.store import SnapshotStore
from tests.gitrepo import init_repo
from tests.factories import (
    bootstrap_payload,
    event_payload,
    live_element_payload,
    event_live_payload,
    player_payload,
)

SECRET = "SECRET"
PAGE = 50


# --- scripted network -------------------------------------------------------


class FakeClock:
    def __init__(self) -> None:
        self.mono = 1000.0
        self.wall = datetime(2026, 12, 20, 9, 0, tzinfo=UTC)
        self.sleeps: list[float] = []

    def monotonic(self) -> float:
        return self.mono

    def now(self) -> datetime:
        return self.wall

    def sleep(self, seconds: float) -> None:
        self.sleeps.append(seconds)
        self.advance(seconds)

    def advance(self, seconds: float) -> None:
        self.mono += seconds
        self.wall += timedelta(seconds=seconds)


def http_error(status: int, retry_after: int | None = None) -> requests.HTTPError:
    response = requests.Response()
    response.status_code = status
    if retry_after is not None:
        response.headers["Retry-After"] = str(retry_after)
    return requests.HTTPError(f"{status} error", response=response)


class ScriptedGateway:
    """Serves `responses` by URL. `failures[url]` is a list of errors raised,
    one per call, before the URL succeeds; `always_fail` keeps failing. An
    unknown URL answers 404."""

    def __init__(self, clock: FakeClock, responses: dict, failures: dict | None = None,
                 always_fail: dict | None = None) -> None:
        self.clock = clock
        self.responses = responses
        self.failures = {k: list(v) for k, v in (failures or {}).items()}
        self.always_fail = always_fail or {}
        self.calls: list[str] = []
        self.call_times: list[float] = []

    def get_json(self, url: str):
        self.calls.append(url)
        self.call_times.append(self.clock.mono)
        if url in self.always_fail:
            raise self.always_fail[url]
        if self.failures.get(url):
            raise self.failures[url].pop(0)
        if url not in self.responses:
            raise http_error(404)
        return json.loads(json.dumps(self.responses[url]))


# --- synthetic world ----------------------------------------------------------


def standings_url(page: int) -> str:
    return f"{BASE_URL}/leagues-classic/314/standings/?page_standings={page}"


def history_url(entry: int) -> str:
    return f"{BASE_URL}/entry/{entry}/history/"


def picks_url(entry: int, event: int) -> str:
    return f"{BASE_URL}/entry/{entry}/event/{event}/picks/"


def element_type(element: int) -> int:
    if element in (1, 12):
        return 1
    if element in (2, 3, 4, 5, 13):
        return 2
    if element in (6, 7, 8, 9, 14):
        return 3
    return 4


def squad(captain: int = 10, vice: int = 11, chip: str | None = None,
          event: int = 1, subs: list[tuple[int, int]] | None = None) -> dict:
    triple = chip == "3xc"
    picks = []
    for element in range(1, 16):
        multiplier = 0 if element >= 12 and chip != "bboost" else 1
        if element == captain:
            multiplier = 3 if triple else 2
        picks.append({
            "element": element, "position": element, "multiplier": multiplier,
            "is_captain": element == captain, "is_vice_captain": element == vice,
            "element_type": element_type(element),
        })
    return {
        "active_chip": chip,
        "automatic_subs": [
            {"entry": 1, "element_in": i, "element_out": o, "event": event}
            for i, o in (subs or [])
        ],
        "entry_history": {"event": event, "points": 50, "player_name": f"{SECRET} person"},
        "picks": picks,
    }


def history_row(event: int, points: int, total: int, **overrides) -> dict:
    row = {
        "event": event, "points": points, "total_points": total, "rank": 1000,
        "rank_sort": 1000, "overall_rank": 5000, "percentile_rank": 1, "bank": 5,
        "value": 1012, "event_transfers": 1, "event_transfers_cost": 0,
        "points_on_bench": 3,
    }
    row.update(overrides)
    return row


def history(rounds: int, points: int = 50) -> dict:
    return {
        "current": [history_row(m, points, points * m) for m in range(1, rounds + 1)],
        "past": [{"season_name": "2025/26", "total_points": 2100, "rank": 7}],
        "chips": [{"name": "wildcard", "time": "2026-09-01T10:00:00Z", "event": 1}],
        "player_name": f"{SECRET} manager",
    }


def standings_page(page: int, entry_base: int, has_next: bool = True) -> dict:
    rows = []
    for index in range(PAGE):
        position = (page - 1) * PAGE + index + 1
        rows.append({
            "id": 90_000 + position, "event_total": 50,
            "player_name": f"{SECRET} Manager {position}",
            "entry_name": f"{SECRET} Team {position}",
            "rank": position, "last_rank": position, "rank_sort": position,
            "total": 3000 - position, "entry": entry_base + position,
            "has_played": True,
        })
    return {
        "league": {"id": 314, "name": f"{SECRET} Overall", "admin_entry": None},
        "standings": {"has_next": has_next, "page": page, "results": rows},
        "new_entries": {"has_next": False, "page": 1, "results": []},
        "last_updated_data": "2026-12-20T08:00:00Z",
    }


# Top 3 come from page 1; control positions 99-102 span pages 2 and 3.
COHORT_ARGS = ["--top", "3", "--control-rank", "100", "--control-size", "4"]
COLLECTED_AT = ["--collected-at", "2026-12-18T12:18:33+00:00"]
TOP_POSITIONS = (1, 2, 3)
CONTROL_POSITIONS = (99, 100, 101, 102)


def world(rounds: int, entry_base: int = 10_000) -> dict:
    responses = {standings_url(p): standings_page(p, entry_base) for p in (1, 2, 3)}
    for position in TOP_POSITIONS + CONTROL_POSITIONS:
        entry = entry_base + position
        responses[history_url(entry)] = history(rounds)
        for event in range(1, rounds + 1):
            responses[picks_url(entry, event)] = squad(event=event)
    return responses


FAR_FUTURE = "2099-01-01T10:00:00Z"


def seed_raw(raw: Path, finished_through: int, checked: bool = True,
             next_deadline: str = FAR_FUTURE) -> None:
    """A gw{N+1} bootstrap whose rounds up to `finished_through` are finished
    (and data-checked unless `checked` is False for the last one); round N+1's
    deadline is `next_deadline`."""
    nxt = finished_through + 1
    events = [
        event_payload(
            id=m, name=f"Gameweek {m}",
            deadline_time=next_deadline if m == nxt else f"2026-0{min(m, 9)}-01T10:00:00Z",
            finished=m <= finished_through, is_next=m == nxt, is_current=m == finished_through,
            data_checked=m < finished_through or (m == finished_through and checked),
        )
        for m in range(1, nxt + 1)
    ]
    SnapshotStore(raw).save(nxt, "bootstrap", bootstrap_payload(events=events), "seed://test")


def run(argv: list[str], root: Path, network: Network | None = None) -> int:
    return main(["--data-root", str(root / "raw"), *argv], benchmark_network=network)


def network(clock: FakeClock, gateway: ScriptedGateway) -> Network:
    return Network(gateway=gateway, sleep=clock.sleep, monotonic=clock.monotonic, now=clock.now)


def stored_files(root: Path) -> list[Path]:
    return sorted(p for p in (root / "benchmark").rglob("*") if p.is_file())


# --- collect --------------------------------------------------------------------


def test_collect_stores_cohort_history_and_picks_without_any_name(tmp_path, capsys):
    seed_raw(tmp_path / "raw", 2)
    clock = FakeClock()
    gateway = ScriptedGateway(clock, world(2))

    assert run(["benchmark", "collect", "--round", "2", *COHORT_ARGS], tmp_path,
               network(clock, gateway)) == 0

    files = stored_files(tmp_path)
    assert files, "nothing stored"
    for path in files:
        assert SECRET.encode() not in path.read_bytes(), path
        assert SECRET not in str(path)
    cohort = json.loads((tmp_path / "benchmark/cohorts/round2/cohort.json").read_text())
    assert [(m["group"], m["position"], m["entry"]) for m in cohort["members"]] == [
        ("top", p, 10_000 + p) for p in TOP_POSITIONS
    ] + [("control", p, 10_000 + p) for p in CONTROL_POSITIONS]
    assert set(cohort["members"][0]) == {"entry", "group", "position", "rank", "total"}
    entry_dir = tmp_path / "benchmark/entries/10001"
    assert sorted(p.name for p in entry_dir.glob("*.json")) == [
        "history.json", "picks-e1.json", "picks-e2.json"]
    stored = json.loads((entry_dir / "picks-e2.json").read_text())
    assert set(stored) == {"active_chip", "automatic_subs", "picks"}
    assert "collected 7 managers" in capsys.readouterr().out


def test_collect_sends_at_most_two_requests_per_second(tmp_path):
    seed_raw(tmp_path / "raw", 2)
    clock = FakeClock()
    gateway = ScriptedGateway(clock, world(2))

    assert run(["benchmark", "collect", "--round", "2", *COHORT_ARGS], tmp_path,
               network(clock, gateway)) == 0

    gaps = [b - a for a, b in zip(gateway.call_times, gateway.call_times[1:])]
    assert len(gateway.calls) == 3 + 7 * 3
    assert min(gaps) >= 0.5


def test_collect_backs_off_on_throttling_and_server_errors(tmp_path, capsys):
    seed_raw(tmp_path / "raw", 1)
    clock = FakeClock()
    url = history_url(10_002)
    gateway = ScriptedGateway(clock, world(1),
                              failures={url: [http_error(429, retry_after=30), http_error(503)]})

    assert run(["benchmark", "collect", "--round", "1", *COHORT_ARGS], tmp_path,
               network(clock, gateway)) == 0

    assert gateway.calls.count(url) == 3
    assert 30 in clock.sleeps and 15 in clock.sleeps
    assert (tmp_path / "benchmark/entries/10002/history.json").is_file()
    out = capsys.readouterr().out
    assert "retries 2" in out and "throttled (429) 1" in out


def test_collect_stops_with_a_message_when_the_api_keeps_refusing(tmp_path, capsys):
    seed_raw(tmp_path / "raw", 1)
    clock = FakeClock()
    blocked = history_url(10_099)
    gateway = ScriptedGateway(clock, world(1), always_fail={blocked: http_error(429)})

    assert run(["benchmark", "collect", "--round", "1", *COHORT_ARGS], tmp_path,
               network(clock, gateway)) == 1

    err = capsys.readouterr().err
    assert "stopped" in err and "HTTP 429" in err and "resume" in err
    assert gateway.calls.count(blocked) == 5
    assert (tmp_path / "benchmark/entries/10003/picks-e1.json").is_file()
    assert not (tmp_path / "benchmark/entries/10100").exists()


def test_collect_stops_at_once_on_forbidden(tmp_path, capsys):
    seed_raw(tmp_path / "raw", 1)
    clock = FakeClock()
    gateway = ScriptedGateway(clock, world(1), always_fail={standings_url(1): http_error(403)})

    assert run(["benchmark", "collect", "--round", "1", *COHORT_ARGS], tmp_path,
               network(clock, gateway)) == 1

    assert gateway.calls == [standings_url(1)]
    assert "403" in capsys.readouterr().err
    assert not (tmp_path / "benchmark/cohorts").exists()


def test_collect_resumes_without_refetching_what_this_collection_stored(tmp_path):
    seed_raw(tmp_path / "raw", 2)
    clock = FakeClock()
    blocked = history_url(10_100)
    first = ScriptedGateway(clock, world(2), always_fail={blocked: http_error(503)})
    assert run(["benchmark", "collect", "--round", "2", *COHORT_ARGS], tmp_path,
               network(clock, first)) == 1

    clock.advance(3600)
    second = ScriptedGateway(clock, world(2))
    assert run(["benchmark", "collect", "--round", "2", *COHORT_ARGS], tmp_path,
               network(clock, second)) == 0

    done_before = [10_001, 10_002, 10_003, 10_099]
    assert not any("standings" in url for url in second.calls)
    for entry in done_before:
        assert history_url(entry) not in second.calls
        assert picks_url(entry, 1) not in second.calls
    assert second.calls == [
        history_url(e) if k == 0 else picks_url(e, k)
        for e in (10_100, 10_101, 10_102) for k in range(3)
    ]


def test_collect_refuses_a_round_that_is_not_data_checked(tmp_path, capsys):
    seed_raw(tmp_path / "raw", 2, checked=False)
    clock = FakeClock()
    gateway = ScriptedGateway(clock, world(2))

    assert run(["benchmark", "collect", "--round", "2", *COHORT_ARGS], tmp_path,
               network(clock, gateway)) == 1

    assert gateway.calls == []
    err = capsys.readouterr().err
    assert "round 2 is not finished and data-checked" in err
    assert "bootstrap --gw 3 --force" in err


def test_collect_records_the_latest_round_before_the_next_deadline(tmp_path):
    clock = FakeClock()
    seed_raw(tmp_path / "raw", 2, next_deadline=(clock.wall + timedelta(hours=1)).isoformat())
    assert run(["benchmark", "collect", "--round", "2", *COHORT_ARGS], tmp_path,
               network(clock, ScriptedGateway(clock, world(2)))) == 0
    assert (tmp_path / "benchmark/cohorts/round2/cohort.json").is_file()


def test_collect_refuses_a_round_older_than_the_current_one(tmp_path, capsys):
    seed_raw(tmp_path / "raw", 2)
    clock = FakeClock()
    gateway = ScriptedGateway(clock, world(1))

    assert run(["benchmark", "collect", "--round", "1", *COHORT_ARGS], tmp_path,
               network(clock, gateway)) == 1

    assert gateway.calls == []
    err = capsys.readouterr().err
    assert "shows round 2 as the current round" in err
    assert "round 1 cohort can no longer be collected" in err


def test_collect_refuses_once_the_next_rounds_deadline_has_passed(tmp_path, capsys):
    # The cached bootstrap still shows round 2 current, but it is stale: round
    # 3's deadline is behind the clock, so the table may include round 3.
    clock = FakeClock()
    seed_raw(tmp_path / "raw", 2, next_deadline=(clock.wall - timedelta(minutes=1)).isoformat())
    gateway = ScriptedGateway(clock, world(2))

    assert run(["benchmark", "collect", "--round", "2", *COHORT_ARGS], tmp_path,
               network(clock, gateway)) == 1

    assert gateway.calls == []
    err = capsys.readouterr().err
    assert "round 3's deadline" in err and "can no longer be collected" in err
    assert "bootstrap --gw 3 --force" in err


def test_collect_resumes_a_recorded_cohort_after_the_next_deadline(tmp_path):
    """Histories fetched late carry rounds after N. That is accepted: their
    rows up to N are final once N is data-checked, only picks up to N are
    fetched, and the report reads rounds up to N."""
    clock = FakeClock()
    raw = tmp_path / "raw"
    seed_raw(raw, 2, next_deadline=(clock.wall + timedelta(hours=1)).isoformat())
    blocked = history_url(10_100)
    first = ScriptedGateway(clock, world(2), always_fail={blocked: http_error(503)})
    assert run(["benchmark", "collect", "--round", "2", *COHORT_ARGS], tmp_path,
               network(clock, first)) == 1

    clock.advance(2 * 3600)
    later = world(2)
    for entry in (10_100, 10_101, 10_102):
        later[history_url(entry)] = history(3)
        later[picks_url(entry, 3)] = squad(event=3)
    second = ScriptedGateway(clock, later)
    assert run(["benchmark", "collect", "--round", "2", *COHORT_ARGS], tmp_path,
               network(clock, second)) == 0

    assert picks_url(10_100, 2) in second.calls
    assert not any(url.endswith("/event/3/picks/") for url in second.calls)
    stored = json.loads((tmp_path / "benchmark/entries/10100/history.json").read_text())
    assert [row["event"] for row in stored["current"]] == [1, 2, 3]


def test_collect_refuses_to_resume_with_different_group_options(tmp_path, capsys):
    seed_raw(tmp_path / "raw", 1)
    clock = FakeClock()
    blocked = history_url(10_099)
    assert run(["benchmark", "collect", "--round", "1", *COHORT_ARGS], tmp_path,
               network(clock, ScriptedGateway(clock, world(1),
                                              always_fail={blocked: http_error(503)}))) == 1
    capsys.readouterr()
    gateway = ScriptedGateway(clock, world(1))

    assert run(["benchmark", "collect", "--round", "1", "--top", "2", "--control-rank", "100",
                "--control-size", "4"], tmp_path, network(clock, gateway)) == 1

    assert gateway.calls == []
    err = capsys.readouterr().err
    assert "top 1-3, control 99-102" in err and "top 1-2, control 99-102" in err


def test_collect_fails_at_once_on_a_missing_replay_recording(tmp_path, capsys):
    seed_raw(tmp_path / "raw", 1)
    clock = FakeClock()
    recordings = tmp_path / "recordings"
    recordings.mkdir()
    replay = Network(gateway=ReplayGateway(recordings), sleep=clock.sleep,
                     monotonic=clock.monotonic, now=clock.now)

    assert run(["benchmark", "collect", "--round", "1", *COHORT_ARGS], tmp_path, replay) == 1

    assert clock.sleeps == []
    assert "no replay recording" in capsys.readouterr().err


def test_benchmark_root_is_accepted_after_the_action(tmp_path):
    seed_raw(tmp_path / "raw", 1)
    clock = FakeClock()
    elsewhere = tmp_path / "elsewhere"
    assert run(["benchmark", "collect", "--round", "1", *COHORT_ARGS,
                "--benchmark-root", str(elsewhere)], tmp_path,
               network(clock, ScriptedGateway(clock, world(1)))) == 0
    assert (elsewhere / "cohorts/round1/cohort.json").is_file()
    assert not (tmp_path / "benchmark").exists()


def test_collect_and_import_refuse_a_root_git_would_commit(tmp_path, capsys):
    repo = init_repo(tmp_path / "repo")
    seed_raw(repo / "data/raw", 1)
    src = tmp_path / "one-off"
    write_one_off(src, world(1), rounds=1)
    clock = FakeClock()
    gateway = ScriptedGateway(clock, world(1))

    assert run(["benchmark", "collect", "--round", "1", *COHORT_ARGS], repo / "data",
               network(clock, gateway)) == 1
    assert run(["benchmark", "import", "--round", "1", "--from", str(src), *COHORT_ARGS,
                *COLLECTED_AT], repo / "data") == 1

    assert gateway.calls == []
    assert not (repo / "data/benchmark").exists()
    assert "is not ignored by git" in capsys.readouterr().err


def test_collect_writes_into_a_root_git_ignores(tmp_path):
    repo = init_repo(tmp_path / "repo")
    (repo / ".gitignore").write_text("data/**/benchmark/\n")
    seed_raw(repo / "data/raw", 1)
    clock = FakeClock()
    assert run(["benchmark", "collect", "--round", "1", *COHORT_ARGS], repo / "data",
               network(clock, ScriptedGateway(clock, world(1)))) == 0
    assert (repo / "data/benchmark/cohorts/round1/cohort.json").is_file()


def test_collect_refuses_without_a_cached_bootstrap(tmp_path, capsys):
    clock = FakeClock()
    gateway = ScriptedGateway(clock, world(1))
    assert run(["benchmark", "collect", "--round", "1", *COHORT_ARGS], tmp_path,
               network(clock, gateway)) == 1
    assert gateway.calls == []
    assert "no cached bootstrap" in capsys.readouterr().err


def test_collect_rejects_a_malformed_response_naming_it(tmp_path, capsys):
    seed_raw(tmp_path / "raw", 1)
    clock = FakeClock()
    responses = world(1)
    broken = squad()
    broken["picks"] = broken["picks"][:14]
    responses[picks_url(10_001, 1)] = broken
    gateway = ScriptedGateway(clock, responses)

    assert run(["benchmark", "collect", "--round", "1", *COHORT_ARGS], tmp_path,
               network(clock, gateway)) == 1

    err = capsys.readouterr().err
    assert picks_url(10_001, 1) in err and "15 picks" in err
    assert not (tmp_path / "benchmark/entries/10001/picks-e1.json").exists()


def test_collect_keeps_each_gameweeks_cohort(tmp_path):
    raw = tmp_path / "raw"
    seed_raw(raw, 1)
    clock = FakeClock()
    assert run(["benchmark", "collect", "--round", "1", *COHORT_ARGS], tmp_path,
               network(clock, ScriptedGateway(clock, world(1)))) == 0

    # A week later the table has moved: positions now hold entries offset by
    # one, so 10002 and 10003 stay in the top group and 10004 joins it.
    seed_raw(raw, 2)
    clock.advance(7 * 24 * 3600)
    moved = world(2, entry_base=10_001)
    for entry in (10_001, 10_002, 10_003):
        moved.setdefault(history_url(entry), history(2))
    gateway = ScriptedGateway(clock, moved)
    assert run(["benchmark", "collect", "--round", "2", *COHORT_ARGS], tmp_path,
               network(clock, gateway)) == 0

    def members(gw: int) -> list[int]:
        doc = json.loads((tmp_path / f"benchmark/cohorts/round{gw}/cohort.json").read_text())
        return [m["entry"] for m in doc["members"] if m["group"] == "top"]

    assert members(1) == [10_001, 10_002, 10_003]
    assert members(2) == [10_002, 10_003, 10_004]
    # A kept member's history is refetched each collection; its round-1
    # picks are final and never refetched.
    assert history_url(10_002) in gateway.calls
    assert picks_url(10_002, 1) not in gateway.calls
    assert picks_url(10_002, 2) in gateway.calls
    assert picks_url(10_004, 1) in gateway.calls
    archived = list((tmp_path / "benchmark/entries/10002/.archive").glob("history-*.json"))
    assert len(archived) == 1


# --- import ---------------------------------------------------------------------


def write_one_off(src: Path, responses: dict, rounds: int, us: int | None = None) -> None:
    """The layout of the 2026-12-18 one-off script: reduced standings pages,
    name-stripped histories and picks, and a manifest."""
    name_keys = {"player_name", "entry_name", "name"}

    def strip(obj):
        if isinstance(obj, dict):
            return {k: strip(v) for k, v in obj.items() if k not in name_keys}
        if isinstance(obj, list):
            return [strip(v) for v in obj]
        return obj

    raw = src / "raw"
    pages = {}
    for page in (1, 2, 3):
        body = responses[standings_url(page)]["standings"]
        # The one-off kept names on some copies; the import must drop them.
        pages[page] = {"page": page, "has_next": body["has_next"], "results": body["results"]}
        (raw / "standings").mkdir(parents=True, exist_ok=True)
        (raw / "standings" / f"page-{page}.json").write_text(json.dumps(pages[page]))

    def entry_at(position: int) -> dict:
        row = pages[(position - 1) // PAGE + 1]["results"][(position - 1) % PAGE]
        return {"entry": row["entry"], "rank": row["rank"], "total": row["total"]}

    top = [entry_at(p) for p in TOP_POSITIONS]
    control = [entry_at(p) for p in CONTROL_POSITIONS]
    ids = [m["entry"] for m in top + control] + ([us] if us else [])
    for entry in ids:
        folder = raw / "entries" / str(entry)
        folder.mkdir(parents=True)
        (folder / "history.json").write_text(json.dumps(strip(responses[history_url(entry)])))
        for event in range(1, rounds + 1):
            (folder / f"picks-gw{event}.json").write_text(
                json.dumps(strip(responses[picks_url(entry, event)])))
    (raw / "manifest.json").write_text(json.dumps(
        {"top100": top, "control": control, "us": us, "rounds": list(range(1, rounds + 1))}))


def test_import_stores_what_collect_would_have_stored(tmp_path):
    responses = world(2)
    collected, imported = tmp_path / "collected", tmp_path / "imported"
    seed_raw(collected / "raw", 2)
    clock = FakeClock()
    assert run(["benchmark", "collect", "--round", "2", *COHORT_ARGS], collected,
               network(clock, ScriptedGateway(clock, responses))) == 0
    src = tmp_path / "one-off"
    write_one_off(src, responses, rounds=2)

    assert run(["benchmark", "import", "--round", "2", "--from", str(src), *COHORT_ARGS,
                *COLLECTED_AT],
               imported) == 0

    def entry_files(root: Path) -> dict[str, bytes]:
        base = root / "benchmark/entries"
        return {p.relative_to(base).as_posix(): p.read_bytes()
                for p in base.glob("*/*.json")}

    assert entry_files(imported) == entry_files(collected)

    def cohort(root: Path) -> dict:
        return json.loads((root / "benchmark/cohorts/round2/cohort.json").read_text())

    assert cohort(imported)["members"] == cohort(collected)["members"]
    assert cohort(imported)["source"].startswith("import:")
    assert cohort(imported)["collected_at"] == "2026-12-18T12:18:33Z"
    for path in stored_files(imported):
        assert SECRET.encode() not in path.read_bytes(), path


def test_import_stores_our_entry_outside_the_cohort(tmp_path, capsys):
    responses = world(1)
    responses[history_url(77)] = history(1)
    responses[picks_url(77, 1)] = squad()
    src = tmp_path / "one-off"
    write_one_off(src, responses, rounds=1, us=77)

    assert run(["benchmark", "import", "--round", "1", "--from", str(src), *COHORT_ARGS,
                *COLLECTED_AT],
               tmp_path) == 0

    assert (tmp_path / "benchmark/entries/77/picks-e1.json").is_file()
    doc = json.loads((tmp_path / "benchmark/cohorts/round1/cohort.json").read_text())
    assert 77 not in [m["entry"] for m in doc["members"]]
    out = capsys.readouterr().out
    assert "imported 7 managers" in out and "picks rounds per manager: 1-1" in out


def test_import_needs_the_original_collection_time(tmp_path, capsys):
    src = tmp_path / "one-off"
    write_one_off(src, world(1), rounds=1)

    assert run(["benchmark", "import", "--round", "1", "--from", str(src), *COHORT_ARGS],
               tmp_path) == 1

    assert "--collected-at" in capsys.readouterr().err
    assert not (tmp_path / "benchmark").exists()


def test_import_reads_a_collection_time_the_source_recorded(tmp_path):
    src = tmp_path / "one-off"
    write_one_off(src, world(1), rounds=1)
    (src / "raw/fetch_stats.json").write_text(
        json.dumps({"requests": 30, "collected_at": "2026-12-18T12:18:33+00:00"}))

    assert run(["benchmark", "import", "--round", "1", "--from", str(src), *COHORT_ARGS],
               tmp_path) == 0

    doc = json.loads((tmp_path / "benchmark/cohorts/round1/cohort.json").read_text())
    assert doc["collected_at"] == "2026-12-18T12:18:33Z"
    meta = json.loads((tmp_path / "benchmark/entries/10001/.meta/history.json").read_text())
    assert meta["fetched_at"] == "2026-12-18T12:18:33+00:00"


def test_import_refuses_when_the_manifest_disagrees_with_the_standings(tmp_path, capsys):
    responses = world(1)
    src = tmp_path / "one-off"
    write_one_off(src, responses, rounds=1)
    manifest = json.loads((src / "raw/manifest.json").read_text())
    manifest["top100"][0]["entry"] = 1
    (src / "raw/manifest.json").write_text(json.dumps(manifest))

    assert run(["benchmark", "import", "--round", "1", "--from", str(src), *COHORT_ARGS,
                *COLLECTED_AT],
               tmp_path) == 1
    assert "manifest" in capsys.readouterr().err
    assert not (tmp_path / "benchmark").exists()


# --- report ---------------------------------------------------------------------


def seed_report(root: Path) -> None:
    """Two rounds; top = 101, 102; control = 201, 202; us = 77.

    Live points: element e scores e points in round 1 and 2e in round 2, so
    a default squad (captain 10) scores 1+..+11 + 10 = 76 in round 1 and 152
    in round 2. Histories say the same, which the reconciliation checks.
    """
    raw = root / "raw"
    seed_raw(raw, 2)
    store = SnapshotStore(raw)
    names = [player_payload(id=e, web_name=f"P{e}", element_type=element_type(e),
                            now_cost=100 if e == 10 else 50) for e in range(1, 16)]
    store.save(2, "bootstrap", bootstrap_payload(elements=names), "seed://test")
    for event, factor in ((1, 1), (2, 2)):
        live = event_live_payload([live_element_payload(e, total_points=e * factor)
                                   for e in range(1, 16)])
        store.save(event + 1, f"event-live-e{event}", live, "seed://test", final=True)
    (root / "entry.json").write_text(json.dumps({"team_id": 77}))

    def picks_for(entry: int, event: int) -> dict:
        if entry == 102 and event == 2:
            return squad(captain=9, chip="3xc", event=2)  # 9 * 2 * 3 = 54
        if entry == 201 and event == 1:
            return squad(chip="bboost", event=1)  # + 12+13+14+15
        if entry == 202 and event == 1:
            return squad(event=1, subs=[(12, 1)])
        return squad(event=event)

    gross = {
        (101, 1): 76, (101, 2): 152, (102, 1): 76, (102, 2): 132 + 2 * 18,
        (201, 1): 76 + 54, (201, 2): 152, (202, 1): 76, (202, 2): 152,
        (77, 1): 76, (77, 2): 152,
    }
    hits = {(202, 2): 8, (77, 2): 4}
    bench = {(101, 1): 9, (201, 1): 0}
    bench_root = root / "benchmark"
    entries = SnapshotStore(bench_root / "entries", dir_name=str)
    for entry in (101, 102, 201, 202, 77):
        total = 0
        rows = []
        for event in (1, 2):
            total += gross[(entry, event)] - hits.get((entry, event), 0)
            rows.append(history_row(event, gross[(entry, event)], total,
                                    event_transfers_cost=hits.get((entry, event), 0),
                                    points_on_bench=bench.get((entry, event), 2),
                                    value=1000 + entry, bank=entry % 10))
        if entry == 101:
            # Fetched after round 3 started: the report must ignore this row.
            rows.append(history_row(3, 500, total + 500))
        entries.save(entry, "history", {"current": rows}, "seed://test")
        for event in (1, 2):
            entries.save(entry, f"picks-e{event}", picks_for(entry, event), "seed://test",
                         final=True)
    members = [
        {"entry": e, "group": g, "position": p, "rank": p, "total": 999}
        for e, g, p in ((101, "top", 1), (102, "top", 2), (201, "control", 99),
                        (202, "control", 100))
    ]
    SnapshotStore(bench_root / "cohorts", dir_name=lambda r: f"round{r}").save(2, "cohort", {
        "schema_version": 1, "round": 2, "league": 314, "source": "api",
        "collected_at": "2026-12-20T09:00:00+00:00",
        "windows": {"top": [1, 2], "control": [99, 100]},
        "members": members,
    }, "seed://test", final=True)


def report_json(root: Path, capsys) -> dict:
    assert run(["benchmark", "report", "--round", "2", "--format", "json"], root) == 0
    return json.loads(capsys.readouterr().out)


def test_report_points_and_thresholds(tmp_path, capsys):
    seed_report(tmp_path)
    doc = report_json(tmp_path, capsys)

    assert doc["groups"]["top"]["size"] == 2 and doc["groups"]["control"]["size"] == 2
    r2 = doc["points"]["rounds"][1]
    assert r2["round"] == 2 and r2["us"] == 152
    assert r2["top"] == {"mean": 160.0, "median": 160.0, "n": 2}
    assert doc["points"]["gross"]["us"] == 228
    assert doc["points"]["gross"]["top"]["mean"] == 236.0
    assert doc["points"]["net"]["us"] == 224
    assert doc["points"]["net"]["control"] == {"mean": 251.0, "median": 251.0, "n": 2}
    assert doc["thresholds"]["us"] == {"60+": 2, "90+": 1}
    assert doc["thresholds"]["control"]["90+"] == {"mean": 1.5, "median": 1.5, "n": 2}


def test_report_captaincy_chips_hits_bench(tmp_path, capsys):
    seed_report(tmp_path)
    doc = report_json(tmp_path, capsys)

    cap2 = doc["captaincy"]["rounds"][1]
    assert cap2["us"] == {"captain": "P10", "points": 40}
    assert cap2["top"]["mean_points"] == 47.0
    assert cap2["top"]["most_captained"] == {"name": "P9", "share": 0.5}
    assert doc["captaincy"]["season"]["us"] == 60
    chips = doc["chips"]["rounds"]
    assert chips[0]["control"] == {"bboost": 1} and chips[1]["top"] == {"3xc": 1}
    assert chips[0]["us"] is None
    assert doc["hits"]["us"] == {"cost": 4, "rounds": 1, "transfers": 2}
    assert doc["hits"]["top"]["transfers"] == {"mean": 2.0, "median": 2.0, "n": 2}
    assert doc["hits"]["control"]["cost"] == {"mean": 4.0, "median": 4.0, "n": 2}
    assert doc["bench"]["us"] == {"points_on_bench": 4, "autosubs": 0}
    assert doc["bench"]["control"]["autosubs"] == {"mean": 0.5, "median": 0.5, "n": 2}
    assert doc["bench"]["top"]["points_on_bench"] == {"mean": 7.5, "median": 7.5, "n": 2}


def test_report_spend_value_and_reconciliation(tmp_path, capsys):
    seed_report(tmp_path)
    doc = report_json(tmp_path, capsys)

    # Element 10 costs £10.0m, the other 14 £5.0m: FWD = 10 + 5 + 5.
    assert doc["spend"]["us"] == {"GKP": 10.0, "DEF": 25.0, "MID": 25.0, "FWD": 20.0,
                                  "total": 80.0, "10m_plus": 1}
    assert doc["spend"]["top"]["FWD"] == {"mean": 20.0, "median": 20.0, "n": 2}
    assert doc["value"]["us"] == {"value": 107.7, "bank": 0.7}
    assert doc["value"]["top"]["value"]["mean"] == 110.15
    assert doc["reconciliation"] == {"checked": 10, "matched": 10, "mismatches": []}


def test_report_table_labels_the_top_group_as_luck_selected(tmp_path, capsys):
    seed_report(tmp_path)
    assert run(["benchmark", "report", "--round", "2"], tmp_path) == 0
    out = capsys.readouterr().out
    assert "luck-selected" in out
    assert "top: overall positions 1-2 after round 2, n=2" in out
    assert "control: overall positions 99-100, n=2" in out
    assert "monitoring only" in out
    assert "rebuilt points equal history points for 10/10 manager-rounds" in out


def test_report_refuses_without_a_cohort(tmp_path, capsys):
    seed_raw(tmp_path / "raw", 2)
    assert run(["benchmark", "report", "--round", "2"], tmp_path) == 1
    assert "no benchmark cohort for round 2" in capsys.readouterr().err
