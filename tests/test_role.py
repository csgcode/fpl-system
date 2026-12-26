"""The `role` reading of `fpl players --role`: how often a player started in
his club's last three matches against the matches before them, and a flag when
last week's start chance does not agree. It is printed for the player analyst
and read by nothing that computes a number."""

from __future__ import annotations

import ast
import csv
import io
import json
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from fpl.__main__ import main
from fpl.models import Fixture, MatchRecord
from fpl.role import club_matches, role_reading
from fpl.store import SnapshotStore
from tests.factories import (
    bootstrap_payload,
    element_summary_payload,
    event_payload,
    fixture_payload,
    match_record_payload,
    player_payload,
    team_payload,
)

REPO = Path(__file__).resolve().parent.parent
CLUB, OTHER = 1, 2
OPPONENT = 9


def fixture(id: int, event: int | None, *, home: int = CLUB, away: int = OPPONENT,
            day: int | None = None, finished: bool = True) -> dict:
    kickoff = datetime(2026, 8, 1, 14, tzinfo=UTC) + timedelta(days=7 * id if day is None else day)
    return fixture_payload(id=id, event=event, team_h=home, team_a=away, finished=finished,
                           kickoff_time=kickoff.isoformat())


def club_season(count: int) -> list[dict]:
    """One match per round for CLUB, fixture id = round."""
    return [fixture(r, r) for r in range(1, count + 1)]


def played(fixture_id: int, started: bool = True, minutes: int = 90,
           opponent: int = OPPONENT) -> dict:
    return match_record_payload(fixture=fixture_id, round=fixture_id, minutes=minutes,
                                starts=int(started), was_home=True, opponent_team=opponent)


def read(fixtures: list[dict], own: list[dict], gw: int, last_chance: float | None = None):
    matches = club_matches([Fixture.model_validate(f) for f in fixtures], gw)
    return role_reading(CLUB, matches.get(CLUB, ()),
                        [MatchRecord.model_validate(m) for m in own], last_chance)


# --- the reading -------------------------------------------------------------


def test_a_player_who_took_the_place_is_a_rise():
    own = [played(3), *(played(r, started=False, minutes=20) for r in (1, 2, 4, 5, 6)),
           played(8, minutes=90), played(9, minutes=80), played(10, minutes=76)]
    got = read(club_season(10), own, 11, last_chance=0.45)
    assert got == ("3/3 · 1/7 before · 82'", "rise")


def test_a_player_who_lost_the_place_is_a_dip():
    own = [*(played(r) for r in range(1, 8)), played(9, minutes=61),
           played(10, started=False, minutes=30)]
    got = read(club_season(10), own, 11, last_chance=0.85)
    assert got == ("1/3 · 7/7 before · 61'", "dip")


def test_no_start_in_the_last_three_prints_a_dash_for_the_minutes():
    own = [*(played(r) for r in range(1, 5)), played(6, started=False, minutes=45)]
    assert read(club_season(7), own, 8, last_chance=0.9).role == "0/3 · 4/4 before · -"


@pytest.mark.parametrize("last_three, before, last_chance", [
    ((True, True, True), 4, 0.45),      # always started
    ((True, True, False), 0, 0.45),     # two of three is not a rise
    ((True, True, False), 5, 0.90),     # nor a dip
    ((True, True, True), 3, 0.45),      # 3 of 5 before is above 40%
    ((False, False, False), 3, 0.90),   # 3 of 5 before is below 80%
])
def test_neither_pattern_prints_nothing(last_three, before, last_chance):
    own = [played(r) for r in range(1, before + 1)]
    own += [played(6 + i) for i, started in enumerate(last_three) if started]
    assert read(club_season(8), own, 9, last_chance) == ("", "")


@pytest.mark.parametrize("before, started_recently, last_chance, flag", [
    (2, True, 0.69, "rise"), (2, True, 0.70, ""),    # 2 of 5 = 40% counts; 0.70 agrees
    (4, False, 0.70, "dip"), (4, False, 0.69, ""),   # 4 of 5 = 80% counts; 0.69 agrees
])
def test_the_edges_of_the_rule(before, started_recently, last_chance, flag):
    own = [played(r) for r in range(1, before + 1)]
    own += [played(r) for r in (6, 7, 8) if started_recently]
    got = read(club_season(8), own, 9, last_chance)
    assert got.flag == flag and bool(got.role) == bool(flag)


def test_fewer_than_four_matches_before_the_last_three_gives_nothing():
    own = [played(r) for r in range(1, 5)]
    assert read(club_season(6), own[:3], 7, last_chance=0.9) == ("", "")
    assert read(club_season(7), own, 8, last_chance=0.9) == ("0/3 · 4/4 before · -", "dip")


def test_a_player_without_a_row_last_week_gets_nothing():
    own = [played(r) for r in (8, 9, 10)]
    assert read(club_season(10), own, 11, last_chance=None) == ("", "")


def test_starts_for_a_former_club_do_not_count_even_in_a_match_against_the_new_one():
    fixtures = [fixture(1, 1, home=CLUB, away=OTHER), *club_season(10)[1:]]
    own = [
        played(1, opponent=CLUB),                          # for OTHER, against CLUB
        *(match_record_payload(fixture=100 + r, round=r, starts=1, opponent_team=OPPONENT)
          for r in range(2, 8)),                           # other matches of OTHER
        *(played(r) for r in (8, 9, 10)),
    ]
    assert read(fixtures, own, 11, last_chance=0.5) == ("3/3 · 0/7 before · 90'", "rise")


def test_a_double_gameweek_counts_two_matches_in_kickoff_order():
    """The postponed match keeps its low fixture id and is played last."""
    fixtures = [*club_season(7)[1:], fixture(8, 8, day=60), fixture(1, 8, day=64)]
    own = [*(played(r) for r in range(2, 7)),
           match_record_payload(fixture=1, round=8, starts=1, minutes=70,
                                opponent_team=OPPONENT)]
    matches = club_matches([Fixture.model_validate(f) for f in fixtures], 9)
    assert [m.fixture for m in matches[CLUB]] == [2, 3, 4, 5, 6, 7, 8, 1]
    assert read(fixtures, own, 9, last_chance=0.9).role == "1/3 · 5/5 before · 70'"


def test_a_blank_gameweek_adds_nothing():
    fixtures = [f for f in club_season(9) if f["event"] != 8]
    own = [played(r) for r in range(1, 6)]
    assert read(fixtures, own, 10, last_chance=0.8) == ("0/3 · 5/5 before · -", "dip")


def test_only_matches_played_in_earlier_rounds_count():
    fixtures = [*club_season(7), fixture(8, 8), fixture(20, None),
                fixture(21, 7, day=80, finished=False)]
    matches = club_matches([Fixture.model_validate(f) for f in fixtures], 8)
    assert [m.fixture for m in matches[CLUB]] == [1, 2, 3, 4, 5, 6, 7]


# --- the command -------------------------------------------------------------

GW = 11


def seed(tmp_path: Path, elements: dict[int, tuple[dict, list[dict]]],
         last_week: list[dict] | None) -> list[str]:
    """Players of CLUB with their own rows; `last_week` = the MID inputs rows
    of the gameweek before, None for no file."""
    store = SnapshotStore(tmp_path / "raw")
    store.save(GW, "bootstrap", bootstrap_payload(
        elements=[player_payload(id=pid, web_name=f"P{pid}", team=CLUB, **fields)
                  for pid, (fields, _) in elements.items()],
        teams=[team_payload(id=i, short_name=f"C{i}") for i in (CLUB, OTHER, OPPONENT)],
        events=[event_payload(id=GW)],
    ), "seed://test")
    store.save(GW, "fixtures", club_season(GW - 1), "seed://test")
    for pid, (_, history) in elements.items():
        store.save(GW, f"players/summary-{pid}", element_summary_payload(history=history),
                   "seed://test")
    if last_week is not None:
        path = tmp_path / "analysis" / f"gw{GW - 1}" / "inputs-MID.json"
        path.parent.mkdir(parents=True)
        path.write_text(json.dumps({"schema_version": 1, "gw": GW - 1, "position": "MID",
                                    "players": last_week}), encoding="utf-8")
    return ["--data-root", str(tmp_path / "raw"), "players", "--gw", str(GW), "--role",
            "--sort", "id", "--history-from", "summaries",
            "--analysis-root", str(tmp_path / "analysis")]


def row(pid: int, p_start: float, later: list[float] | None = None) -> dict:
    entry = {"id": pid, "p_start": p_start, "uncertainty": "LOW"}
    if later is not None:
        entry["p_start_gw"] = [p_start, *later]
    return entry


LOST_HIS_PLACE = [played(r) for r in range(1, 8)]


def rows_of(argv: list[str], capsys) -> tuple[list[dict[str, str]], str]:
    assert main([*argv, "--format", "csv", "--fields", "id"]) == 0
    captured = capsys.readouterr()
    return list(csv.DictReader(io.StringIO(captured.out))), captured.err


def test_the_flag_is_set_against_last_weeks_chance_for_this_gameweek(tmp_path, capsys):
    argv = seed(tmp_path, {1: ({}, LOST_HIS_PLACE), 2: ({}, LOST_HIS_PLACE),
                           3: ({}, LOST_HIS_PLACE)},
                [row(1, 0.3, [0.8, 0.1, 0.1, 0.1, 0.1]), row(2, 0.9, [0.3] * 5), row(3, 0.9)])
    rows, err = rows_of(argv, capsys)
    reading = "0/3 · 7/7 before · -"
    assert rows == [{"id": "1", "role": reading, "role_flag": "dip"},
                    {"id": "2", "role": "", "role_flag": ""},
                    {"id": "3", "role": reading, "role_flag": "dip"}]
    assert err == ""


def test_an_injured_player_is_flagged_like_any_other(tmp_path, capsys):
    injured = {"status": "i", "chance_of_playing_next_round": 0, "news": "Knee injury"}
    argv = seed(tmp_path, {1: (injured, LOST_HIS_PLACE)}, [row(1, 0.9)])
    rows, _ = rows_of(argv, capsys)
    assert rows[0]["role_flag"] == "dip"


def test_a_missing_inputs_file_says_no_flags(tmp_path, capsys):
    argv = seed(tmp_path, {1: ({}, LOST_HIS_PLACE)}, None)
    rows, err = rows_of(argv, capsys)
    assert rows == [{"id": "1", "role": "", "role_flag": ""}]
    assert "inputs-MID.json" in err and "no role_flag" in err


def test_early_in_the_season_no_inputs_file_is_asked_for(tmp_path, capsys):
    argv = seed(tmp_path, {1: ({}, LOST_HIS_PLACE)}, None)
    SnapshotStore(tmp_path / "raw").save(GW, "fixtures", club_season(6), "seed://test")
    rows, err = rows_of(argv, capsys)
    assert rows == [{"id": "1", "role": "", "role_flag": ""}]
    assert err == ""


def test_a_player_without_a_summary_gets_an_empty_reading(tmp_path, capsys):
    argv = seed(tmp_path, {1: ({}, LOST_HIS_PLACE)}, [row(1, 0.9)])
    (tmp_path / "raw" / f"gw{GW}" / "players" / "summary-1.json").unlink()
    rows, _ = rows_of(argv, capsys)
    assert rows == [{"id": "1", "role": "", "role_flag": ""}]


def test_json_and_table_carry_both_columns(tmp_path, capsys):
    argv = seed(tmp_path, {1: ({}, LOST_HIS_PLACE)}, [row(1, 0.9)])
    assert main([*argv, "--format", "json", "--fields", "id"]) == 0
    assert json.loads(capsys.readouterr().out) == [
        {"id": 1, "role": "0/3 · 7/7 before · -", "role_flag": "dip"}]
    assert main(argv) == 0
    header, line, _ = capsys.readouterr().out.splitlines()
    assert header.split()[-2:] == ["role_flag", "role"]
    assert line.endswith("dip        0/3 · 7/7 before · -")


# --- it stays a reading ------------------------------------------------------


def test_only_the_cli_imports_the_reading():
    importers = []
    for path in sorted((REPO / "fpl").glob("*.py")):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.ImportFrom) and (
                    node.module == "fpl.role"
                    or node.module == "fpl" and any(a.name == "role" for a in node.names)):
                importers.append(path.name)
    assert importers == ["__main__.py"]


def test_only_the_player_analyst_is_told_about_it():
    readers = [path.name for path in sorted((REPO / "agents").glob("*.md"))
               if "role_flag" in path.read_text(encoding="utf-8")]
    assert readers == ["player-analyst.md"]
