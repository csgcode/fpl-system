"""CLI-level tests: they drive main() exactly as a shell would, over a fake
gateway and a tmp_path data root, so argument wiring, exit codes and printed
output are all under test."""

from __future__ import annotations

import argparse
import csv
import io
import json
from datetime import UTC, datetime, timedelta

import pytest
import requests

from fpl.__main__ import (
    MAX_GW,
    MINUTES_COLUMN,
    _id_list,
    _position_set,
    _status_set,
    _upper_set,
    main,
)
from fpl.api import BASE_URL, FplApi
from fpl.models import PlayerStatus, Position
from fpl.repository import PLAYERS_SLIM_COLUMNS
from fpl.service import FplDataService
from fpl.store import ARCHIVE_STAMP_FORMAT, SnapshotStore
from tests.factories import (
    bootstrap_payload,
    element_summary_payload,
    entry_history_event_payload,
    entry_history_payload,
    event_payload,
    event_picks_payload,
    fixture_payload,
    match_record_payload,
    pick_payload,
    player_payload,
    team_payload,
)
from tests.test_service import FakeGateway

BOOTSTRAP_URL = f"{BASE_URL}/bootstrap-static/"
FIXTURES_URL = f"{BASE_URL}/fixtures/"


class ExplodingGateway:
    def __init__(self, error: Exception) -> None:
        self.error = error
        self.calls: list[str] = []

    def get_json(self, url: str):
        self.calls.append(url)
        raise self.error


def run(argv, tmp_path, gateway):
    """Runs main() with the real store (real clock) over a fake gateway."""

    def factory(store: SnapshotStore) -> FplDataService:
        return FplDataService(
            FplApi(gateway), store, throttle_s=0.0, sleep=lambda _: None
        )

    return main(["--data-root", str(tmp_path), *argv], service_factory=factory)


def seed(tmp_path, name, payload):
    SnapshotStore(tmp_path).save(1, name, payload, "seed://test")


# --- argument converters -------------------------------------------------


def test_id_list_parses_and_ignores_blanks():
    assert _id_list("1,2, 3,") == [1, 2, 3]


def test_id_list_rejects_non_numeric():
    with pytest.raises(argparse.ArgumentTypeError, match="invalid id list"):
        _id_list("1,x")


def test_position_set_parses_names_case_insensitively():
    assert _position_set("mid,FWD") == frozenset({Position.MID, Position.FWD})


def test_position_set_accepts_gk_alias():
    assert _position_set("GK") == frozenset({Position.GKP})
    assert _position_set("gk,def") == frozenset({Position.GKP, Position.DEF})


def test_position_set_rejects_unknown_position():
    with pytest.raises(argparse.ArgumentTypeError, match="invalid position"):
        _position_set("MID,SWEEPER")


def test_status_set_parses_letters():
    assert _status_set("a, I") == frozenset(
        {PlayerStatus.AVAILABLE, PlayerStatus.INJURED}
    )


def test_status_set_rejects_unknown_letter():
    with pytest.raises(argparse.ArgumentTypeError, match="invalid status"):
        _status_set("a,z")


def test_upper_set_normalises_team_names():
    assert _upper_set("ars, liv") == frozenset({"ARS", "LIV"})


@pytest.mark.parametrize("gw", ["0", "39", "99", "-1", "abc"])
def test_gameweek_outside_the_season_is_rejected(tmp_path, gw, capsys):
    with pytest.raises(SystemExit) as exc_info:
        run(["players", "--gw", gw], tmp_path, FakeGateway({}))
    assert exc_info.value.code == 2
    assert "gameweek" in capsys.readouterr().err.lower()


def test_last_gameweek_of_the_season_is_accepted(tmp_path):
    SnapshotStore(tmp_path).save(MAX_GW, "bootstrap", bootstrap_payload(), "seed://test")
    assert run(["players", "--gw", str(MAX_GW)], tmp_path, FakeGateway({})) == 0


# --- bootstrap caching wiring -------------------------------------------


def test_bootstrap_fetches_then_reports_cache_hit(tmp_path, capsys):
    gateway = FakeGateway({BOOTSTRAP_URL: bootstrap_payload()})

    assert run(["bootstrap", "--gw", "1"], tmp_path, gateway) == 0
    first = capsys.readouterr().out
    assert "(fetched)" in first
    assert "fetched at 20" in first
    assert "players: 1, teams: 1, chips: 1" in first
    assert "next GW: 1" in first

    assert run(["bootstrap", "--gw", "1"], tmp_path, gateway) == 0
    second = capsys.readouterr().out
    assert "(cached, age 0.0h)" in second
    assert gateway.calls == [BOOTSTRAP_URL]


def test_bootstrap_force_refetches(tmp_path, capsys):
    gateway = FakeGateway({BOOTSTRAP_URL: bootstrap_payload()})
    run(["bootstrap", "--gw", "1"], tmp_path, gateway)
    capsys.readouterr()

    assert run(["bootstrap", "--gw", "1", "--force"], tmp_path, gateway) == 0
    assert "(fetched)" in capsys.readouterr().out
    assert gateway.calls == [BOOTSTRAP_URL, BOOTSTRAP_URL]


def test_bootstrap_max_age_zero_refetches(tmp_path, capsys):
    gateway = FakeGateway({BOOTSTRAP_URL: bootstrap_payload()})
    run(["bootstrap", "--gw", "1"], tmp_path, gateway)
    capsys.readouterr()

    assert run(["bootstrap", "--gw", "1", "--max-age", "0"], tmp_path, gateway) == 0
    assert "(fetched)" in capsys.readouterr().out
    assert gateway.calls == [BOOTSTRAP_URL, BOOTSTRAP_URL]


def test_bootstrap_max_age_inf_uses_cache_without_meta(tmp_path, capsys):
    gateway = FakeGateway({BOOTSTRAP_URL: bootstrap_payload()})
    run(["bootstrap", "--gw", "1"], tmp_path, gateway)
    (tmp_path / "gw1" / ".meta" / "bootstrap.json").unlink()
    capsys.readouterr()

    assert run(["bootstrap", "--gw", "1", "--max-age", "inf"], tmp_path, gateway) == 0
    assert "(cached, age unknown)" in capsys.readouterr().out
    assert gateway.calls == [BOOTSTRAP_URL]


def test_bootstrap_refuses_gameweek_mismatch(tmp_path, capsys):
    payload = bootstrap_payload(events=[event_payload(id=1, is_next=True)])
    gateway = FakeGateway({BOOTSTRAP_URL: payload})

    assert run(["bootstrap", "--gw", "2"], tmp_path, gateway) == 1
    captured = capsys.readouterr()
    assert "next gameweek 1" in captured.err
    assert captured.out == ""
    assert not (tmp_path / "gw2" / "bootstrap.json").exists()


def test_bootstrap_gameweek_mismatch_can_be_allowed(tmp_path):
    payload = bootstrap_payload(events=[event_payload(id=1, is_next=True)])
    gateway = FakeGateway({BOOTSTRAP_URL: payload})

    assert run(
        ["bootstrap", "--gw", "2", "--allow-gw-mismatch"], tmp_path, gateway
    ) == 0
    assert (tmp_path / "gw2" / "bootstrap.json").is_file()


def test_fixtures_reports_count_and_cache_state(tmp_path, capsys):
    gateway = FakeGateway({FIXTURES_URL: [fixture_payload(), fixture_payload(id=2)]})
    assert run(["fixtures", "--gw", "1"], tmp_path, gateway) == 0
    assert "(2 fixtures) (fetched)" in capsys.readouterr().out
    assert run(["fixtures", "--gw", "1"], tmp_path, gateway) == 0
    assert "(cached, age 0.0h)" in capsys.readouterr().out


# --- summaries / entry / picks / entry-history ---------------------------


def test_summaries_by_ids_reports_fetched_then_cached(tmp_path, capsys):
    gateway = FakeGateway(
        {
            f"{BASE_URL}/element-summary/1/": element_summary_payload(),
            f"{BASE_URL}/element-summary/2/": element_summary_payload(),
        }
    )
    assert run(["summaries", "--gw", "1", "--ids", "1,2"], tmp_path, gateway) == 0
    assert "(2 fetched, 0 cached)" in capsys.readouterr().out

    assert run(["summaries", "--gw", "1", "--ids", "1,2"], tmp_path, gateway) == 0
    assert "(0 fetched, 2 cached)" in capsys.readouterr().out


def test_summaries_shortlist_reads_cached_bootstrap(tmp_path, capsys):
    elements = [
        player_payload(id=1, now_cost=100),
        player_payload(
            id=2, now_cost=40, selected_by_percent="0.1", penalties_order=None
        ),
    ]
    seed(tmp_path, "bootstrap", bootstrap_payload(elements=elements))
    gateway = FakeGateway({f"{BASE_URL}/element-summary/1/": element_summary_payload()})

    assert run(["summaries", "--gw", "1", "--shortlist"], tmp_path, gateway) == 0
    assert "1 summaries" in capsys.readouterr().out
    assert gateway.calls == [f"{BASE_URL}/element-summary/1/"]


def test_summaries_missing_past_fetches_only_ids_without_history_past(tmp_path, capsys):
    """history_past comes from any kept summary of any gameweek; an archived
    copy does not count, since the store never reads .archive/."""
    elements = [player_payload(id=i) for i in (1, 2, 3, 4)]
    store = SnapshotStore(tmp_path)
    store.save(2, "bootstrap", bootstrap_payload(elements=elements), "seed://test")
    store.save(1, "players/summary-1", element_summary_payload(), "seed://test")
    store.save(2, "players/summary-2", element_summary_payload(), "seed://test")
    store.save(1, "players/summary-3", element_summary_payload(), "seed://test")
    store.save(1, "players/summary-3", element_summary_payload(), "seed://test")
    store.path(1, "players/summary-3").unlink()
    assert store.archive_path(1, "players/summary-3") is not None
    gateway = FakeGateway({f"{BASE_URL}/element-summary/{i}/": element_summary_payload()
                           for i in (3, 4)})

    assert run(["summaries", "--gw", "2", "--missing-past"], tmp_path, gateway) == 0

    assert sorted(gateway.calls) == [f"{BASE_URL}/element-summary/{i}/" for i in (3, 4)]
    assert "2 summaries under" in capsys.readouterr().out
    assert run(["summaries", "--gw", "2", "--missing-past"], tmp_path, gateway) == 0
    assert len(gateway.calls) == 2
    assert "0 summaries under" in capsys.readouterr().out


def test_summaries_missing_past_needs_the_cached_bootstrap(tmp_path, capsys):
    assert run(["summaries", "--gw", "2", "--missing-past"], tmp_path, FakeGateway({})) == 1
    assert "bootstrap --gw 2" in capsys.readouterr().err


def test_entry_prints_bank_and_value(tmp_path, capsys):
    gateway = FakeGateway(
        {
            f"{BASE_URL}/entry/42/": {
                "id": 42, "name": "Test XI", "last_deadline_bank": 5,
                "last_deadline_value": 1003,
            }
        }
    )
    assert run(["entry", "--gw", "1", "--team-id", "42"], tmp_path, gateway) == 0
    out = capsys.readouterr().out
    assert "entry 42 ('Test XI')" in out
    assert "bank: 5" in out and "value: 1003" in out
    assert "(fetched)" in out


def test_entry_history_prints_one_row_per_event(tmp_path, capsys):
    payload = entry_history_payload(
        current=[
            entry_history_event_payload(event=1),
            entry_history_event_payload(
                event=2, points=48, total_points=109, overall_rank=250000,
                bank=2, value=1005, event_transfers=1, points_on_bench=7,
            ),
        ]
    )
    gateway = FakeGateway({f"{BASE_URL}/entry/42/history/": payload})

    assert run(["entry-history", "--gw", "1", "--team-id", "42"], tmp_path, gateway) == 0
    out = capsys.readouterr().out
    assert "history (2 events) (fetched)" in out
    assert "event" in out and "ovr rank" in out
    rows = [line.split() for line in out.splitlines()[2:]]
    assert rows[0][:4] == ["1", "61", "61", "412345"]
    assert rows[1] == ["2", "48", "109", "250000", "2", "1005", "1", "7"]
    assert (tmp_path / "gw1" / "entry-history-42.json").is_file()


def test_picks_prints_chip_and_captain_markers(tmp_path, capsys):
    payload = event_picks_payload(
        active_chip="3xc",
        picks=[
            pick_payload(element=10, position=1, multiplier=1),
            pick_payload(element=11, position=2, multiplier=3, is_captain=True),
            pick_payload(element=12, position=3, multiplier=1, is_vice_captain=True),
            pick_payload(element=13, position=12, multiplier=0),
        ],
    )
    gateway = FakeGateway({f"{BASE_URL}/entry/42/event/5/picks/": payload})

    assert run(
        ["picks", "--gw", "1", "--team-id", "42", "--event", "5"], tmp_path, gateway
    ) == 0
    out = capsys.readouterr().out
    assert "active chip: 3xc" in out
    rows = [line.split() for line in out.splitlines()[2:]]
    assert rows[0] == ["1", "10", "1"]
    assert rows[1] == ["2", "11", "3", "C"]
    assert rows[2] == ["3", "12", "1", "VC"]
    assert rows[3] == ["12", "13", "0"]
    assert (tmp_path / "gw1" / "picks-42-e5.json").is_file()


def test_picks_without_chip_prints_none(tmp_path, capsys):
    gateway = FakeGateway(
        {f"{BASE_URL}/entry/42/event/5/picks/": event_picks_payload()}
    )
    run(["picks", "--gw", "1", "--team-id", "42", "--event", "5"], tmp_path, gateway)
    assert "active chip: none" in capsys.readouterr().out


# --- actuals -------------------------------------------------------------


def seed_final_live(tmp_path, gw, event, elements):
    from tests.factories import event_live_payload

    SnapshotStore(tmp_path).save(
        gw, f"event-live-e{event}", event_live_payload(elements), "seed://test",
        final=True, basis="seed",
    )


def test_actuals_prints_the_round_from_the_final_snapshot(tmp_path, capsys):
    from tests.factories import live_element

    played = live_element(1, "0.88", {41: 90, 52: 62})
    played["stats"].update(total_points=13, goals_scored=1, assists=2, bonus=3,
                           bps=52, expected_assists="0.20", defensive_contribution=6)
    seed_final_live(tmp_path, 6, 5, [played])
    gateway = FakeGateway({})

    assert run(
        ["actuals", "--gw", "6", "--round", "5", "--ids", "1,2"], tmp_path, gateway
    ) == 0
    out = capsys.readouterr().out
    assert out.splitlines()[0] == "round 5 actuals (2 players)"
    rows = [line.split() for line in out.splitlines()[2:]]
    assert rows[0] == ["1", "152", "13", "1", "2", "3", "52", "0.88", "0.20", "6"]
    assert rows[1] == ["2", "0", "0", "0", "0", "0", "0", "0.00", "0.00", "0", "no", "match"]
    assert gateway.calls == []


def test_actuals_without_a_final_snapshot_names_event_live(tmp_path, capsys):
    gateway = FakeGateway({})
    assert run(
        ["actuals", "--gw", "6", "--round", "5", "--ids", "1"], tmp_path, gateway
    ) == 1
    err = capsys.readouterr().err
    assert "fpl event-live --gw 6 --round 5\n" in err
    assert gateway.calls == []


def test_actuals_round_must_be_before_gw(tmp_path, capsys):
    from tests.factories import live_element_payload

    seed_final_live(tmp_path, 6, 5, [live_element_payload(element_id=1)])
    assert run(
        ["actuals", "--gw", "5", "--round", "5", "--ids", "1"], tmp_path, FakeGateway({})
    ) == 1
    assert "--round 5 must be before --gw 5" in capsys.readouterr().err


def test_actuals_dedupes_repeated_ids(tmp_path, capsys):
    from tests.factories import live_element_payload

    seed_final_live(tmp_path, 6, 5, [live_element_payload(element_id=1)])
    run(["actuals", "--gw", "6", "--round", "5", "--ids", "1,1,1"], tmp_path,
        FakeGateway({}))
    assert "1 players" in capsys.readouterr().out


# --- players view --------------------------------------------------------


def players_fixture(tmp_path):
    teams = [
        {"id": 1, "name": "Test Town", "short_name": "TST",
         "strength_attack_home": 1200, "strength_attack_away": 1200,
         "strength_defence_home": 1200, "strength_defence_away": 1200},
        {"id": 2, "name": "Other City", "short_name": "OTH",
         "strength_attack_home": 1100, "strength_attack_away": 1100,
         "strength_defence_home": 1100, "strength_defence_away": 1100},
    ]
    elements = [
        player_payload(id=1, web_name="Keeper", element_type=1, now_cost=45,
                       team=1, selected_by_percent="1.0", penalties_order=None),
        player_payload(id=2, web_name="Backup", element_type=1, now_cost=40,
                       team=2, selected_by_percent="0.5", penalties_order=None,
                       status="i"),
        player_payload(id=3, web_name="Winger", element_type=3, now_cost=95,
                       team=1, selected_by_percent="30.0"),
        player_payload(id=4, web_name="Striker", element_type=4, now_cost=120,
                       team=2, selected_by_percent="40.0"),
        player_payload(id=5, web_name="Gaffer", element_type=5, now_cost=50, team=1),
    ]
    seed(tmp_path, "bootstrap", bootstrap_payload(elements=elements, teams=teams))


def test_players_position_and_price_filter(tmp_path, capsys):
    players_fixture(tmp_path)
    assert run(
        ["players", "--gw", "1", "--position", "GK",
         "--min-price", "4.1", "--max-price", "4.9"],
        tmp_path, FakeGateway({}),
    ) == 0
    out = capsys.readouterr().out
    assert "Keeper" in out
    assert "Backup" not in out
    assert "(1 players)" in out


def test_players_team_status_and_ownership_filters(tmp_path, capsys):
    players_fixture(tmp_path)
    run(["players", "--gw", "1", "--team", "OTH", "--status", "a",
         "--min-ownership", "10"], tmp_path, FakeGateway({}))
    out = capsys.readouterr().out
    assert "Striker" in out and "Backup" not in out


def test_players_shortlist_and_sort_and_limit(tmp_path, capsys):
    players_fixture(tmp_path)
    run(["players", "--gw", "1", "--shortlist", "--sort", "ownership", "--limit", "1"],
        tmp_path, FakeGateway({}))
    out = capsys.readouterr().out
    assert "Striker" in out and "Winger" not in out


def test_players_json_format_carries_every_slim_column(tmp_path, capsys):
    players_fixture(tmp_path)
    run(["players", "--gw", "1", "--position", "FWD", "--format", "json"],
        tmp_path, FakeGateway({}))
    records = json.loads(capsys.readouterr().out)
    assert len(records) == 1
    assert tuple(records[0]) == PLAYERS_SLIM_COLUMNS
    assert records[0]["name"] == "Striker"


def test_players_csv_format_matches_header(tmp_path, capsys):
    players_fixture(tmp_path)
    run(["players", "--gw", "1", "--position", "MID", "--format", "csv"],
        tmp_path, FakeGateway({}))
    rows = list(csv.reader(io.StringIO(capsys.readouterr().out)))
    assert rows[0] == list(PLAYERS_SLIM_COLUMNS)
    assert len(rows[1]) == len(PLAYERS_SLIM_COLUMNS)
    assert rows[1][1] == "Winger"


def test_players_excludes_managers(tmp_path, capsys):
    players_fixture(tmp_path)
    run(["players", "--gw", "1"], tmp_path, FakeGateway({}))
    assert "Gaffer" not in capsys.readouterr().out


def test_players_negative_limit_fails_with_a_message(tmp_path, capsys):
    players_fixture(tmp_path)
    assert run(["players", "--gw", "1", "--limit", "-1"], tmp_path, FakeGateway({})) == 1
    captured = capsys.readouterr()
    assert "must not be negative" in captured.err
    assert captured.out == ""


# --- derived artefacts ---------------------------------------------------


def test_slim_csv_writes_all_columns(tmp_path, capsys):
    players_fixture(tmp_path)
    assert run(["slim-csv", "--gw", "1"], tmp_path, FakeGateway({})) == 0
    assert "players-slim.csv" in capsys.readouterr().out

    rows = list(csv.reader((tmp_path / "gw1" / "players-slim.csv").open(encoding="utf-8")))
    assert rows[0] == list(PLAYERS_SLIM_COLUMNS)
    assert len(rows) == 5  # header + 4 players, manager excluded
    assert (tmp_path / "gw1" / ".meta" / "players-slim.csv").is_file()


def test_prior_season_prints_counts(tmp_path, capsys):
    elements = [
        player_payload(id=1, now_cost=100),
        player_payload(id=2, now_cost=100, web_name="Newboy"),
        player_payload(id=3, now_cost=100, web_name="Unfetched"),
    ]
    seed(tmp_path, "bootstrap", bootstrap_payload(elements=elements))
    seed(tmp_path, "players/summary-1", element_summary_payload())
    seed(tmp_path, "players/summary-2", element_summary_payload(history_past=[]))

    assert run(["prior-season", "--gw", "1"], tmp_path, FakeGateway({})) == 0
    out = capsys.readouterr().out
    assert "players: 1, no_pl_history: 1, missing_summaries: 1" in out


def test_prior_season_exits_2_when_empty(tmp_path, capsys):
    cheap = player_payload(
        id=1, now_cost=40, selected_by_percent="0.1", penalties_order=None
    )
    seed(tmp_path, "bootstrap", bootstrap_payload(elements=[cheap]))

    assert run(["prior-season", "--gw", "1"], tmp_path, FakeGateway({})) == 2
    captured = capsys.readouterr()
    assert "players: 0" in captured.out
    assert "WARNING" in captured.err


def test_flags_prints_header_and_refresh_time(tmp_path, capsys):
    flagged = player_payload(
        id=7, web_name="Crocked", status="i", chance_of_playing_next_round=25,
        news="Knee injury - 50% chance of playing",
        news_added="2026-08-20T09:00:00Z",
    )
    seed(tmp_path, "bootstrap", bootstrap_payload(elements=[flagged]))
    gateway = FakeGateway({BOOTSTRAP_URL: bootstrap_payload(elements=[flagged])})

    assert run(["flags", "--gw", "1", "--ids", "7"], tmp_path, gateway) == 0
    lines = capsys.readouterr().out.splitlines()
    assert lines[0].startswith("refreshed at 20")
    assert lines[1].split() == ["id", "name", "st", "chance", "news_added", "news"]
    assert "Crocked" in lines[2] and "25%" in lines[2]
    assert "Knee injury" in lines[2]


def test_flags_exits_3_when_a_gate_id_changed_and_writes_the_delta(tmp_path, capsys):
    seed(tmp_path, "bootstrap", bootstrap_payload(elements=[
        player_payload(id=7, web_name="Crocked", status="d", chance_of_playing_next_round=75),
        player_payload(id=8, web_name="Bench"),
    ]))
    gateway = FakeGateway({BOOTSTRAP_URL: bootstrap_payload(elements=[
        player_payload(id=7, web_name="Crocked", status="d", chance_of_playing_next_round=25),
        player_payload(id=8, web_name="Bench"),
    ])})

    assert run(["flags", "--gw", "1", "--ids", "7,8"], tmp_path, gateway) == 3
    out = capsys.readouterr().out
    assert "gate: 1 of 2 ids changed" in out
    assert "chance_of_playing_next_round 75 -> 25" in out
    [delta_path] = (tmp_path / "gw1").glob("flags-delta-*.json")
    delta = json.loads(delta_path.read_text())
    assert delta["gate_ids"] == [7, 8]
    assert delta["gate_changed"] is True
    assert [c["id"] for c in delta["gate"]] == [7]
    assert delta["baseline"]["fetched_at"] is not None


def test_flags_exits_0_when_only_players_outside_the_gate_changed(tmp_path, capsys):
    seed(tmp_path, "bootstrap", bootstrap_payload(elements=[
        player_payload(id=7, web_name="Starter"),
        player_payload(id=8, web_name="Elsewhere", element_type=2),
    ]))
    gateway = FakeGateway({BOOTSTRAP_URL: bootstrap_payload(elements=[
        player_payload(id=7, web_name="Starter"),
        player_payload(id=8, web_name="Elsewhere", element_type=2, status="i"),
    ])})

    assert run(["flags", "--gw", "1", "--ids", "7"], tmp_path, gateway) == 0
    out = capsys.readouterr().out
    assert "gate: 0 of 1 ids changed" in out
    pool = out[out.index("pool"):]
    assert "DEF" in pool and "Elsewhere" in pool and "status a -> i" in pool


def test_flags_baseline_option_reads_the_given_snapshot(tmp_path, capsys):
    seed(tmp_path, "bootstrap", bootstrap_payload(elements=[player_payload(id=7, news="new")]))
    old = tmp_path / "old-bootstrap.json"
    old.write_text(json.dumps(bootstrap_payload(elements=[player_payload(id=7, news="")])))
    gateway = FakeGateway({BOOTSTRAP_URL: bootstrap_payload(elements=[
        player_payload(id=7, news="new"),
    ])})

    argv = ["flags", "--gw", "1", "--ids", "7", "--baseline", str(old)]
    assert run(argv, tmp_path, gateway) == 3
    assert str(old) in capsys.readouterr().out


def test_flags_without_any_baseline_exits_4_after_reporting(tmp_path, capsys):
    gateway = FakeGateway({BOOTSTRAP_URL: bootstrap_payload(elements=[player_payload(id=7)])})
    assert run(["flags", "--gw", "1", "--ids", "7"], tmp_path, gateway) == 4
    captured = capsys.readouterr()
    assert "Alpha" in captured.out
    assert "no baseline" in captured.err


def seed_aged(tmp_path, payload, hours):
    """A cached gw1 bootstrap whose sidecar says it was fetched `hours` ago."""
    then = datetime.now(UTC) - timedelta(hours=hours)
    SnapshotStore(tmp_path, now=lambda: then).save(1, "bootstrap", payload, "seed://test")


def test_flags_prints_baseline_age(tmp_path, capsys):
    seed_aged(tmp_path, bootstrap_payload(elements=[player_payload(id=7)]), hours=2)
    gateway = FakeGateway({BOOTSTRAP_URL: bootstrap_payload(elements=[player_payload(id=7)])})

    assert run(["flags", "--gw", "1", "--ids", "7"], tmp_path, gateway) == 0
    assert "baseline age: 2.0h" in capsys.readouterr().out


def test_flags_exits_5_when_the_baseline_is_over_24h_old(tmp_path, capsys):
    seed_aged(tmp_path, bootstrap_payload(elements=[player_payload(id=7)]), hours=25)
    gateway = FakeGateway({BOOTSTRAP_URL: bootstrap_payload(elements=[player_payload(id=7)])})

    assert run(["flags", "--gw", "1", "--ids", "7"], tmp_path, gateway) == 5
    captured = capsys.readouterr()
    assert "baseline age: 25.0h" in captured.out
    assert ("error: baseline is 25.0h old (> 24h) — rerun the data collector "
            "before finalizing") in captured.err
    assert list((tmp_path / "gw1").glob("flags-delta-*.json"))


def test_flags_stale_beats_a_gate_change(tmp_path, capsys):
    seed_aged(tmp_path, bootstrap_payload(elements=[player_payload(id=7, news="")]), hours=30)
    gateway = FakeGateway({BOOTSTRAP_URL: bootstrap_payload(elements=[
        player_payload(id=7, news="Knock"),
    ])})

    assert run(["flags", "--gw", "1", "--ids", "7"], tmp_path, gateway) == 5
    out = capsys.readouterr().out
    assert "gate: 1 of 1 ids changed" in out
    assert "news '' -> 'Knock'" in out


def test_flags_explicit_baseline_has_unknown_age_and_never_exits_5(tmp_path, capsys):
    seed_aged(tmp_path, bootstrap_payload(elements=[player_payload(id=7)]), hours=48)
    old = tmp_path / "old-bootstrap.json"
    old.write_text(json.dumps(bootstrap_payload(elements=[player_payload(id=7)])))
    gateway = FakeGateway({BOOTSTRAP_URL: bootstrap_payload(elements=[player_payload(id=7)])})

    argv = ["flags", "--gw", "1", "--ids", "7", "--baseline", str(old)]
    assert run(argv, tmp_path, gateway) == 0
    assert "baseline age: unknown" in capsys.readouterr().out


def test_flags_rejects_unknown_ids(tmp_path, capsys):
    gateway = FakeGateway({BOOTSTRAP_URL: bootstrap_payload()})
    assert run(["flags", "--gw", "1", "--ids", "999"], tmp_path, gateway) == 1
    assert "unknown player ids" in capsys.readouterr().err


# --- error surfaces ------------------------------------------------------


def test_missing_snapshot_prints_hint_with_data_root(tmp_path, capsys):
    assert run(["players", "--gw", "1"], tmp_path, FakeGateway({})) == 1
    captured = capsys.readouterr()
    assert "no snapshot 'bootstrap' for gw1" in captured.err
    assert f"python -m fpl --data-root {tmp_path} bootstrap --gw 1" in captured.err
    assert captured.out == ""


def test_missing_nested_snapshot_hint_names_the_right_command(tmp_path, capsys):
    """A nested snapshot name must not be mistaken for a command name."""
    assert run(["prior-season", "--gw", "1"], tmp_path, FakeGateway({})) == 1
    assert "bootstrap --gw 1" in capsys.readouterr().err


def test_network_failure_is_reported_without_a_traceback(tmp_path, capsys):
    gateway = ExplodingGateway(requests.ConnectionError("connection refused"))
    assert run(["bootstrap", "--gw", "1"], tmp_path, gateway) == 1
    captured = capsys.readouterr()
    assert "network request failed" in captured.err
    assert captured.out == ""


def test_http_error_is_reported_without_a_traceback(tmp_path, capsys):
    gateway = ExplodingGateway(requests.HTTPError("503 Server Error"))
    assert run(["fixtures", "--gw", "1"], tmp_path, gateway) == 1
    assert "503" in capsys.readouterr().err


def test_invalid_payload_is_reported_without_a_traceback(tmp_path, capsys):
    gateway = FakeGateway({BOOTSTRAP_URL: {"events": "nope"}})
    assert run(["bootstrap", "--gw", "1"], tmp_path, gateway) == 1
    captured = capsys.readouterr()
    assert "failed validation" in captured.err
    assert captured.out == ""


def test_archive_collision_is_reported_and_keeps_the_snapshot(tmp_path, capsys):
    gateway = FakeGateway({BOOTSTRAP_URL: bootstrap_payload()})
    run(["bootstrap", "--gw", "1"], tmp_path, gateway)
    store = SnapshotStore(tmp_path)
    stamp = store.fetched_at(1, "bootstrap").strftime(ARCHIVE_STAMP_FORMAT)
    archive_dir = tmp_path / "gw1" / ".archive"
    archive_dir.mkdir(parents=True, exist_ok=True)
    (archive_dir / f"bootstrap-{stamp}.json").write_text('{"earlier": true}')
    capsys.readouterr()

    assert run(["bootstrap", "--gw", "1", "--force"], tmp_path, gateway) == 1
    assert "refusing to overwrite" in capsys.readouterr().err
    assert (archive_dir / f"bootstrap-{stamp}.json").read_text() == '{"earlier": true}'


def test_non_json_payload_is_reported_without_a_traceback(tmp_path, capsys):
    class ScalarGateway:
        calls: list[str] = []

        def get_json(self, url):
            raise ValueError(f"expected a JSON object or array from {url}, got int")

    assert run(["bootstrap", "--gw", "1"], tmp_path, ScalarGateway()) == 1
    assert "expected a JSON object or array" in capsys.readouterr().err


def test_players_minutes_appends_this_seasons_minutes_per_round(tmp_path, capsys):
    store = SnapshotStore(tmp_path)
    store.save(
        1, "bootstrap",
        bootstrap_payload(elements=[
            player_payload(id=1, web_name="Alpha", element_type=3),
            player_payload(id=2, web_name="Beta", element_type=3),
        ]),
        "seed://test",
    )
    store.save(
        1, "players/summary-1",
        element_summary_payload(history=[
            match_record_payload(round=2, minutes=0, fixture=12),
            match_record_payload(round=1, minutes=90, fixture=3),
        ]),
        "seed://test",
    )
    assert run(["players", "--gw", "1", "--position", "MID", "--minutes", "--format", "csv",
                "--history-from", "summaries"],
               tmp_path, FakeGateway({})) == 0
    rows = list(csv.reader(io.StringIO(capsys.readouterr().out)))
    assert rows[0][-1] == "minutes_by_round"
    by_name = {row[1]: row[-1] for row in rows[1:]}
    assert by_name["Alpha"] == ""
    assert by_name["Beta"] == "no summary"


def seed_minutes(tmp_path, gw, history):
    store = SnapshotStore(tmp_path)
    store.save(
        gw, "bootstrap",
        bootstrap_payload(elements=[
            player_payload(id=1, web_name="Alpha", element_type=3),
            player_payload(id=2, web_name="Beta", element_type=3),
        ]),
        "seed://test",
    )
    store.save(gw, "players/summary-1", element_summary_payload(history=history),
               "seed://test")


def players_csv(tmp_path, capsys, *argv):
    """Summary worlds: `--minutes` reads the summaries."""
    assert run(["players", *argv, "--history-from", "summaries"], tmp_path,
               FakeGateway({})) == 0
    return list(csv.reader(io.StringIO(capsys.readouterr().out)))


def test_players_minutes_label_names_the_completed_rounds(tmp_path, capsys):
    seed_minutes(tmp_path, 3, [
        match_record_payload(round=2, minutes=0, fixture=12),
        match_record_payload(round=1, minutes=90, fixture=3),
    ])
    rows = players_csv(tmp_path, capsys, "--gw", "3", "--position", "MID", "--minutes",
                       "--format", "csv")
    assert rows[0][-1] == "minutes_r1-r2"
    assert {row[1]: row[-1] for row in rows[1:]}["Alpha"] == "90,0"


def test_players_minutes_pads_rounds_without_a_fixture_row(tmp_path, capsys):
    seed_minutes(tmp_path, 5, [
        match_record_payload(round=3, minutes=90, fixture=30),
        match_record_payload(round=4, minutes=12, fixture=40),
    ])
    rows = players_csv(tmp_path, capsys, "--gw", "5", "--position", "MID", "--minutes",
                       "--format", "csv")
    assert rows[0][-1] == "minutes_r1-r4"
    assert {row[1]: row[-1] for row in rows[1:]}["Alpha"] == "-,-,90,12"


def test_players_minutes_sums_a_double_gameweek(tmp_path, capsys):
    seed_minutes(tmp_path, 3, [
        match_record_payload(round=1, minutes=90, fixture=1),
        match_record_payload(round=2, minutes=90, fixture=2),
        match_record_payload(round=2, minutes=30, fixture=3),
    ])
    rows = players_csv(tmp_path, capsys, "--gw", "3", "--position", "MID", "--minutes",
                       "--format", "csv")
    assert {row[1]: row[-1] for row in rows[1:]}["Alpha"] == "90,120"


def test_players_minutes_ignores_rounds_after_the_last_completed_one(tmp_path, capsys):
    seed_minutes(tmp_path, 2, [
        match_record_payload(round=1, minutes=90, fixture=1),
        match_record_payload(round=2, minutes=45, fixture=2),
    ])
    rows = players_csv(tmp_path, capsys, "--gw", "2", "--position", "MID", "--minutes",
                       "--format", "csv")
    assert rows[0][-1] == "minutes_r1"
    assert {row[1]: row[-1] for row in rows[1:]}["Alpha"] == "90"


def test_players_minutes_last_keeps_the_latest_rounds(tmp_path, capsys):
    seed_minutes(tmp_path, 6, [match_record_payload(round=r, minutes=10 * r, fixture=r)
                               for r in range(1, 6)])
    rows = players_csv(tmp_path, capsys, "--gw", "6", "--position", "MID", "--minutes",
                       "--minutes-last", "2", "--format", "csv")
    assert rows[0][-1] == "minutes_r4-r5"
    assert {row[1]: row[-1] for row in rows[1:]}["Alpha"] == "40,50"


def test_players_minutes_last_beyond_the_season_keeps_every_round(tmp_path, capsys):
    seed_minutes(tmp_path, 3, [match_record_payload(round=1, minutes=90, fixture=1)])
    rows = players_csv(tmp_path, capsys, "--gw", "3", "--position", "MID", "--minutes",
                       "--minutes-last", "6", "--format", "csv")
    assert rows[0][-1] == "minutes_r1-r2"


def test_players_minutes_last_must_be_positive(tmp_path, capsys):
    seed_minutes(tmp_path, 3, [])
    with pytest.raises(SystemExit):
        run(["players", "--gw", "3", "--minutes", "--minutes-last", "0"], tmp_path,
            FakeGateway({}))


def test_players_minutes_json_maps_round_to_minutes(tmp_path, capsys):
    seed_minutes(tmp_path, 4, [
        match_record_payload(round=1, minutes=90, fixture=1),
        match_record_payload(round=3, minutes=5, fixture=3),
    ])
    assert run(["players", "--gw", "4", "--position", "MID", "--minutes", "--format", "json",
                "--history-from", "summaries"],
               tmp_path, FakeGateway({})) == 0
    records = {r["name"]: r for r in json.loads(capsys.readouterr().out)}
    assert records["Alpha"]["minutes_by_round"] == {"1": 90, "2": "-", "3": 5}
    assert records["Beta"]["minutes_by_round"] == "no summary"


def test_players_fields_choose_and_order_the_columns(tmp_path, capsys):
    seed_minutes(tmp_path, 3, [match_record_payload(round=1, minutes=90, fixture=1)])
    rows = players_csv(tmp_path, capsys, "--gw", "3", "--position", "MID",
                       "--fields", "name,id,status", "--minutes", "--format", "csv")
    assert rows[0] == ["name", "id", "status", "minutes_r1-r2"]
    assert rows[1][:3] == ["Alpha", "1", "a"]


def test_players_fields_apply_to_json(tmp_path, capsys):
    seed_minutes(tmp_path, 3, [])
    assert run(["players", "--gw", "3", "--fields", "id,price", "--format", "json"],
               tmp_path, FakeGateway({})) == 0
    records = json.loads(capsys.readouterr().out)
    assert all(list(r) == ["id", "price"] for r in records)


def test_players_unknown_field_refuses_and_lists_the_valid_names(tmp_path, capsys):
    seed_minutes(tmp_path, 3, [])
    assert run(["players", "--gw", "3", "--fields", "id,goals", "--format", "csv"],
               tmp_path, FakeGateway({})) == 1
    err = capsys.readouterr().err
    assert "unknown field 'goals'" in err
    assert "penalties_order" in err


def test_players_fields_need_csv_or_json(tmp_path, capsys):
    seed_minutes(tmp_path, 3, [])
    assert run(["players", "--gw", "3", "--fields", "id"], tmp_path, FakeGateway({})) == 1
    assert "--format csv or json" in capsys.readouterr().err


# --- bootstrap: current GW status line ------------------------------------


def test_bootstrap_prints_the_current_gameweek_status(tmp_path, capsys):
    payload = bootstrap_payload(events=[
        event_payload(id=5, is_current=True, is_next=False,
                      finished=True, data_checked=True),
        event_payload(id=6, is_next=True),
    ])
    assert run(["bootstrap", "--gw", "6"], tmp_path, FakeGateway({BOOTSTRAP_URL: payload})) == 0
    lines = capsys.readouterr().out.splitlines()
    assert lines[3].startswith("current GW: 5, next GW: 6")
    assert lines[4] == "current GW 5 status: finished=true data_checked=true"


def test_bootstrap_status_line_reports_an_unfinished_round(tmp_path, capsys):
    payload = bootstrap_payload(events=[
        event_payload(id=3, is_current=True, is_next=False,
                      finished=False, data_checked=False),
        event_payload(id=4, is_next=True),
    ])
    run(["bootstrap", "--gw", "4"], tmp_path, FakeGateway({BOOTSTRAP_URL: payload}))
    assert "current GW 3 status: finished=false data_checked=false" in (
        capsys.readouterr().out
    )


def test_bootstrap_status_line_before_the_season_starts(tmp_path, capsys):
    run(["bootstrap", "--gw", "1"], tmp_path, FakeGateway({BOOTSTRAP_URL: bootstrap_payload()}))
    assert "current GW status: none" in capsys.readouterr().out.splitlines()


# --- replay mode (FPL_REPLAY_DIR) -------------------------------------------


@pytest.fixture
def replay(tmp_path, monkeypatch):
    """A recordings dir selected through the environment, with the network
    made unreachable so a fall-through would fail the test."""
    from fpl.replay import REPLAY_ENV

    root = tmp_path / "replay"
    root.mkdir()
    monkeypatch.setenv(REPLAY_ENV, str(root))

    def no_network(*args, **kwargs):
        raise AssertionError("replay mode reached the network")

    monkeypatch.setattr(requests.Session, "get", no_network)
    monkeypatch.setattr(requests.Session, "post", no_network)
    return root


def write_recording(root, key, payload):
    path = root / f"{key}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload), encoding="utf-8")


def replay_main(tmp_path, argv):
    return main(["--data-root", str(tmp_path / "raw"), *argv])


def test_replay_bootstrap_serves_the_recording_and_saves_the_snapshot(
    tmp_path, replay, capsys
):
    write_recording(replay, "bootstrap-static", bootstrap_payload())

    assert replay_main(tmp_path, ["bootstrap", "--gw", "1"]) == 0
    assert "(fetched)" in capsys.readouterr().out
    assert (tmp_path / "raw" / "gw1" / "bootstrap.json").is_file()
    assert (replay / "served.jsonl").read_text().count('"hit"') == 1


def test_replay_missing_recording_fails_like_a_network_error(tmp_path, replay, capsys):
    assert replay_main(tmp_path, ["fixtures", "--gw", "1"]) == 1
    err = capsys.readouterr().err
    assert "network request failed" in err
    assert "fixtures" in err


def test_replay_service_does_not_throttle(replay, tmp_path):
    from fpl.__main__ import _default_service

    service = _default_service(SnapshotStore(tmp_path))
    assert service._throttle_s == 0.0


def test_replay_summaries_serve_each_recording(tmp_path, replay, capsys):
    write_recording(replay, "bootstrap-static", bootstrap_payload())
    for pid in (1, 2):
        write_recording(replay, f"element-summary/{pid}", element_summary_payload())
    replay_main(tmp_path, ["bootstrap", "--gw", "1"])
    capsys.readouterr()

    assert replay_main(tmp_path, ["summaries", "--gw", "1", "--ids", "1,2"]) == 0
    assert "(2 fetched, 0 cached)" in capsys.readouterr().out


def _replay_auth_argv(tmp_path):
    auth = tmp_path / "auth.json"
    auth.write_text(json.dumps({
        "headers": {"x-api-authorization": "Bearer synthetic-replay-token"},
        "cookies": {},
    }), encoding="utf-8")
    return ["auth-check", "--gw", "2", "--team-id", "42", "--auth", str(auth),
            "--executor-root", str(tmp_path / "executor")]


def test_replay_auth_check_passes_through_the_replay_write_gateway(
    tmp_path, replay, capsys
):
    from tests.factories import my_team_payload

    write_recording(replay, "my-team/42", my_team_payload())

    assert replay_main(tmp_path, _replay_auth_argv(tmp_path)) == 0
    assert "PASS" in capsys.readouterr().out


def test_replay_auth_check_reports_an_injected_401_as_fail(tmp_path, replay, capsys):
    (replay / "errors.json").write_text(json.dumps({"my-team/42": 401}))

    assert replay_main(tmp_path, _replay_auth_argv(tmp_path)) == 1
    assert "FAIL —" in capsys.readouterr().err


def test_replay_auth_refresh_refuses(tmp_path, replay, capsys):
    assert replay_main(tmp_path, ["auth-refresh", "--auth", str(tmp_path / "a.json")]) == 1
    assert "auth-refresh is unavailable in replay mode" in capsys.readouterr().err


def _seed_final_check(root, *, proposal: str, previous: str | None = None,
                      final: str | None = None, suggestions: bool = True):
    decisions = root / "data" / "decisions"
    (decisions / "gw5").mkdir(parents=True)
    (decisions / "gw5" / "squad-proposal.md").write_text(proposal, encoding="utf-8")
    if final is not None:
        (decisions / "gw5" / "final.md").write_text(final, encoding="utf-8")
    if previous is not None:
        (decisions / "gw4").mkdir(parents=True)
        (decisions / "gw4" / "final.md").write_text(previous, encoding="utf-8")
    if suggestions:
        (root / "data" / "suggestions.md").write_text("| S# |\n", encoding="utf-8")


def test_final_check_proposal_only_exit_0(tmp_path, monkeypatch, capsys):
    from tests.test_final_check import proposal

    _seed_final_check(tmp_path, proposal=proposal())
    monkeypatch.chdir(tmp_path)
    assert main(["final-check", "--gw", "5"]) == 0
    out = capsys.readouterr().out
    assert "PASS P1" in out and "PASS P2" in out and "PASS P3" in out
    assert "final.md: not written — proposal checks only" in out


def test_final_check_prints_fail_lines_and_exits_1(tmp_path, monkeypatch, capsys):
    from tests.test_final_check import proposal

    _seed_final_check(tmp_path, proposal=proposal(),
                      final=proposal().replace("bank: 1.0", "bank: 0.9"))
    monkeypatch.chdir(tmp_path)
    assert main(["final-check", "--gw", "5"]) == 1
    out = capsys.readouterr().out
    assert "FAIL F3: STATE differs from the proposal's in: bank" in out
    assert "PASS F1" in out


def test_final_check_defaults_to_previous_gw_final(tmp_path, monkeypatch, capsys):
    from tests.test_final_check import S1, S2, S3, previous, proposal

    _seed_final_check(tmp_path, proposal=proposal([S1, S2]), previous=previous([S1, S2, S3]))
    monkeypatch.chdir(tmp_path)
    assert main(["final-check", "--gw", "5"]) == 1
    assert "FAIL P3: S3 is in the previous ledger" in capsys.readouterr().out


def test_final_check_explicit_paths_and_missing_proposal(tmp_path, capsys):
    from tests.test_final_check import proposal

    source = tmp_path / "p.md"
    source.write_text(proposal(), encoding="utf-8")
    argv = ["final-check", "--gw", "5", "--proposal", str(source),
            "--final", str(source), "--suggestions", str(tmp_path / "none.md")]
    assert main(argv) == 1
    assert "FAIL P2" in capsys.readouterr().out
    assert main(["final-check", "--gw", "5", "--proposal", str(tmp_path / "nope.md")]) == 1
    assert "no squad proposal at" in capsys.readouterr().err


def test_plan_from_proposal_diffs_against_previous_final_not_previous_proposal(
    tmp_path, capsys
):
    """The previous gameweek's committed decision is its final.md, whatever
    file this gameweek's plan is built from."""
    from tests.test_plan_cli import run as run_plan_cli
    from tests.test_plan_cli import seed, squad_slots, state_block

    seed(tmp_path, previous=state_block(1, squad_slots()))
    decisions = tmp_path / "decisions"
    (decisions / "gw1" / "squad-proposal.md").write_text(
        state_block(1, squad_slots(swap=(12, 20))), encoding="utf-8"
    )
    proposal = decisions / "gw2" / "squad-proposal.md"
    proposal.write_text(
        state_block(2, squad_slots(swap=(12, 20)),
                    transfers=["- {out: E12, in: E20, cost: 0}"]),
        encoding="utf-8",
    )
    assert run_plan_cli(["plan", "--gw", "2", "--from-final", str(proposal)], tmp_path) == 0
    assert "transfers: 1 (picks-diff)" in capsys.readouterr().out.splitlines()


def test_cache_note_spells_final():
    from evals.harness.fpl_output import CacheNote, note_from_text
    from fpl.__main__ import _format_fetch_log
    from fpl.service import FetchEvent

    note = _format_fetch_log(
        [FetchEvent("event-live-e7", fetched=False, age_hours=100.0, final=True)]
    )

    assert note == "(cached, age 100.0h, final)"
    assert note_from_text(note) == CacheNote("cached")


def test_cache_note_of_a_final_snapshot_with_unknown_age():
    from fpl.__main__ import _format_fetch_log
    from fpl.service import FetchEvent

    assert _format_fetch_log(
        [FetchEvent("event-live-e7", fetched=False, final=True)]
    ) == "(cached, age unknown, final)"


# --- event-live ------------------------------------------------------------

EVENT_LIVE_E7_URL = f"{BASE_URL}/event/7/live/"


def event_live_setup(tmp_path, *, checked=True):
    from tests.factories import event_live_payload, live_element_payload
    from tests.test_service import seed_checked_bootstrap
    from tests.test_store import FakeClock

    clock = FakeClock()
    store = SnapshotStore(tmp_path, now=clock)
    seed_checked_bootstrap(
        store, 8, checked=(7,) if checked else (), unchecked=() if checked else (7,)
    )
    bootstrap_time = clock.now
    clock.advance(hours=2)
    gateway = FakeGateway(
        {EVENT_LIVE_E7_URL: event_live_payload([live_element_payload(element_id=7)])}
    )

    def run_at_clock(argv):
        def factory(_: SnapshotStore) -> FplDataService:
            return FplDataService(
                FplApi(gateway), SnapshotStore(tmp_path, now=clock), now=clock,
                throttle_s=0.0, sleep=lambda _: None,
            )

        return main(["--data-root", str(tmp_path), *argv], service_factory=factory)

    return run_at_clock, gateway, store, clock, bootstrap_time


def test_event_live_refuses_before_data_checked(tmp_path, capsys):
    run_at_clock, gateway, store, _, _ = event_live_setup(tmp_path, checked=False)

    assert run_at_clock(["event-live", "--gw", "8", "--round", "7"]) == 1

    err = capsys.readouterr().err
    assert "data-checked" in err
    assert "bootstrap --gw 8 --force" in err
    assert gateway.calls == []
    assert not store.exists(8, "event-live-e7")


def test_event_live_saves_final_with_basis(tmp_path, capsys):
    run_at_clock, gateway, store, _, bootstrap_time = event_live_setup(tmp_path)

    assert run_at_clock(["event-live", "--gw", "8", "--round", "7"]) == 0

    assert gateway.calls == [EVENT_LIVE_E7_URL]
    assert (tmp_path / "gw8" / "event-live-e7.json").is_file()
    meta = store.meta(8, "event-live-e7")
    assert meta["final"] is True
    assert bootstrap_time.isoformat() in meta["basis"]
    out = capsys.readouterr().out
    assert out.splitlines()[0] == (
        f"{tmp_path / 'gw8' / 'event-live-e7.json'} (1 players) (fetched)"
    )


def test_event_live_second_run_is_a_final_cache_hit_at_any_age(tmp_path, capsys):
    run_at_clock, gateway, _, clock, _ = event_live_setup(tmp_path)
    assert run_at_clock(["event-live", "--gw", "8", "--round", "7"]) == 0
    capsys.readouterr()
    clock.advance(hours=72)

    assert run_at_clock(["event-live", "--gw", "8", "--round", "7"]) == 0

    assert gateway.calls == [EVENT_LIVE_E7_URL]
    assert capsys.readouterr().out.splitlines()[0].endswith(
        "(cached, age 72.0h, final)"
    )


def test_event_live_round_must_be_before_gw(tmp_path, capsys):
    run_at_clock, gateway, _, _, _ = event_live_setup(tmp_path)

    assert run_at_clock(["event-live", "--gw", "8", "--round", "8"]) == 1

    assert "--round 8 must be before --gw 8" in capsys.readouterr().err
    assert gateway.calls == []


# --- post-deadline write guard ---------------------------------------------

def post_deadline_setup(tmp_path, *, gw=6, fresh_deadline=None):
    from tests.test_service import (
        PASSED_DEADLINE, deadline_bootstrap_payload, seed_deadline_bootstrap,
    )
    from tests.test_store import FakeClock

    clock = FakeClock()
    store = SnapshotStore(tmp_path, now=clock)
    seed_deadline_bootstrap(store, gw, {gw: PASSED_DEADLINE})
    gateway = FakeGateway({
        f"{BASE_URL}/element-summary/1/": element_summary_payload(),
        BOOTSTRAP_URL: deadline_bootstrap_payload(gw, fresh_deadline or PASSED_DEADLINE),
        FIXTURES_URL: [fixture_payload()],
    })

    def run_at_clock(argv):
        def factory(_: SnapshotStore) -> FplDataService:
            return FplDataService(
                FplApi(gateway), SnapshotStore(tmp_path, now=clock), now=clock,
                throttle_s=0.0, sleep=lambda _: None,
            )

        return main(["--data-root", str(tmp_path), *argv], service_factory=factory)

    return run_at_clock, gateway, store


@pytest.mark.parametrize("argv", [
    ["summaries", "--gw", "6", "--ids", "1", "--force"],
    ["fixtures", "--gw", "6"],
])
def test_fetch_into_a_past_gw_refuses_after_its_deadline(tmp_path, capsys, argv):
    run_at_clock, gateway, _ = post_deadline_setup(tmp_path)

    assert run_at_clock(argv) == 1

    err = capsys.readouterr().err
    assert "gw6 deadline" in err
    assert "--allow-post-deadline" in err
    assert gateway.calls == []


def test_allow_post_deadline_fetches_into_a_past_gw(tmp_path, capsys):
    run_at_clock, gateway, store = post_deadline_setup(tmp_path)

    assert run_at_clock(
        ["summaries", "--gw", "6", "--ids", "1", "--force", "--allow-post-deadline"]
    ) == 0

    assert gateway.calls == [f"{BASE_URL}/element-summary/1/"]
    assert store.exists(6, "players/summary-1")


def test_bootstrap_refresh_refuses_when_the_fresh_deadline_has_passed(tmp_path, capsys):
    run_at_clock, gateway, store = post_deadline_setup(tmp_path)
    before = store.path(6, "bootstrap").read_bytes()

    assert run_at_clock(["bootstrap", "--gw", "6", "--force"]) == 1

    err = capsys.readouterr().err
    assert "gw6 deadline" in err
    assert "--allow-post-deadline" in err
    assert gateway.calls == [BOOTSTRAP_URL]
    assert store.path(6, "bootstrap").read_bytes() == before


def test_bootstrap_refresh_saves_a_postponed_deadline(tmp_path, capsys):
    from tests.test_service import OPEN_DEADLINE

    run_at_clock, gateway, store = post_deadline_setup(
        tmp_path, gw=8, fresh_deadline=OPEN_DEADLINE
    )

    assert run_at_clock(["bootstrap", "--gw", "8", "--force"]) == 0

    assert gateway.calls == [BOOTSTRAP_URL]
    assert store.load(8, "bootstrap")["events"][0]["deadline_time"] == OPEN_DEADLINE


def test_flags_refreshes_a_postponed_deadline(tmp_path, capsys):
    from tests.test_service import OPEN_DEADLINE

    run_at_clock, gateway, store = post_deadline_setup(
        tmp_path, gw=8, fresh_deadline=OPEN_DEADLINE
    )

    assert run_at_clock(["flags", "--gw", "8", "--ids", "1"]) == 0

    assert gateway.calls == [BOOTSTRAP_URL]
    assert store.load(8, "bootstrap")["events"][0]["deadline_time"] == OPEN_DEADLINE


def test_flags_refusal_after_the_deadline_offers_no_override(tmp_path, capsys):
    run_at_clock, gateway, _ = post_deadline_setup(tmp_path)

    assert run_at_clock(["flags", "--gw", "6", "--ids", "1"]) == 1

    err = capsys.readouterr().err
    assert "gw6 deadline" in err
    assert "--allow-post-deadline" not in err
    assert gateway.calls == [BOOTSTRAP_URL]


def test_players_minutes_from_store_fills_summary_less_players(tmp_path, capsys):
    from fpl.season_store import sync
    from tests.test_season_store import Season

    raw, db = tmp_path / "raw", tmp_path / "s.sqlite"
    Season(summary_ids={1}).write(raw)
    sync(raw, db)
    by_source = {}
    for source in ("summaries", "store"):
        store = ["--store", str(db)] if source == "store" else []
        assert main(["--data-root", str(raw), "players", "--gw", "3", "--minutes",
                     "--format", "csv", "--history-from", source, *store]) == 0
        rows = list(csv.reader(io.StringIO(capsys.readouterr().out)))
        assert rows[0][-1] == "minutes_r1-r2"
        by_source[source] = {row[0]: row[-1] for row in rows[1:]}

    assert by_source["summaries"] == {"1": "90,90", "2": "no summary", "3": "no summary"}
    assert by_source["store"] == {"1": "90,90", "2": "90,75", "3": "0,0"}


def test_players_minutes_from_store_pads_a_player_with_no_match_rows(tmp_path, capsys):
    from fpl.season_store import sync
    from tests.test_season_store import Season

    raw, db = tmp_path / "raw", tmp_path / "s.sqlite"
    season = Season()
    season.clubs[8] = {1: 1, 2: 1, 3: 1}
    season.write(raw)
    sync(raw, db)

    assert main(["--data-root", str(raw), "players", "--gw", "3", "--minutes", "--format",
                 "json", "--history-from", "store", "--store", str(db)]) == 0
    by_id = {row["id"]: row for row in json.loads(capsys.readouterr().out)}
    assert by_id[8][MINUTES_COLUMN] == {"1": "-", "2": "-"}


def test_players_without_minutes_never_opens_the_store(tmp_path, capsys):
    from tests.test_season_store import Season

    raw = tmp_path / "raw"
    Season().write(raw)

    assert main(["--data-root", str(raw), "players", "--gw", "3", "--format", "csv",
                 "--history-from", "store", "--store", str(tmp_path / "absent.sqlite")]) == 0


@pytest.mark.parametrize("command", [
    ["ep", "--position", "MID"], ["objective"], ["players", "--minutes"], ["fixtures-rate"],
])
@pytest.mark.parametrize("source", [["--history-from", "summaries"]])
def test_store_without_history_from_store_refuses(tmp_path, capsys, command, source):
    assert main(["--data-root", str(tmp_path / "raw"), command[0], "--gw", "3",
                 *command[1:], *source, "--store", str(tmp_path / "s.sqlite")]) == 1
    err = capsys.readouterr().err
    assert "--store" in err and "--history-from store" in err


# --- players --kickoffs --------------------------------------------------


def seed_kickoffs(tmp_path, gw=37):
    store = SnapshotStore(tmp_path)
    store.save(
        gw, "bootstrap",
        bootstrap_payload(
            elements=[
                player_payload(id=1, web_name="Alpha", team=1, news="",
                               status="a"),
                player_payload(id=2, web_name="Beta", team=1, status="i",
                               news="Hamstring injury - Expected back 14 May",
                               news_added="2027-04-30T10:00:00Z"),
                player_payload(id=3, web_name="Gamma", team=2, status="s",
                               news="Suspended until 1 Jun",
                               news_added="2027-05-01T10:00:00Z"),
                player_payload(id=4, web_name="Delta", team=2, status="i",
                               news="Suspended until further notice"),
                player_payload(id=5, web_name="Eps", team=1, status="i",
                               news="Knee injury - Expected back 12 May",
                               news_added="2027-04-30T10:00:00Z"),
                player_payload(id=6, web_name="Zeta", team=1, status="i",
                               news="Knee injury - Expected back 2 May",
                               news_added="2027-04-20T10:00:00Z"),
            ],
            teams=[team_payload(id=1, short_name="ONE"), team_payload(id=2, short_name="TWO")],
            events=[event_payload(id=gw, deadline_time="2027-05-08T10:00:00Z")],
        ),
        "seed://test",
    )
    store.save(gw, "fixtures", [
        fixture_payload(id=1, event=37, team_h=1, team_a=2,
                        kickoff_time="2027-05-09T14:00:00Z"),
        fixture_payload(id=2, event=37, team_h=2, team_a=1,
                        kickoff_time="2027-05-13T19:00:00Z"),
        fixture_payload(id=3, event=38, team_h=1, team_a=2,
                        kickoff_time="2027-05-23T15:00:00Z"),
    ], "seed://test")


def kickoff_rows(tmp_path, capsys, *argv):
    assert run(["players", "--gw", "37", "--kickoffs", "--sort", "id", *argv],
               tmp_path, FakeGateway({})) == 0
    return capsys.readouterr().out


def test_players_kickoffs_appends_window_kickoffs_and_back_gw(tmp_path, capsys):
    seed_kickoffs(tmp_path)
    rows = list(csv.reader(io.StringIO(kickoff_rows(
        tmp_path, capsys, "--format", "csv", "--fields", "id,name"))))
    assert rows[0] == ["id", "name", "kickoffs_gw37-gw38", "back_gw"]
    by_name = {row[1]: row[2:] for row in rows[1:]}
    assert by_name["Alpha"] == ["", ""]
    assert by_name["Beta"] == ["2027-05-09+2027-05-13,2027-05-23", "38"]
    assert by_name["Gamma"] == ["2027-05-09+2027-05-13,2027-05-23", ">38"]
    assert by_name["Delta"] == ["2027-05-09+2027-05-13,2027-05-23", "?"]
    assert by_name["Eps"] == ["2027-05-09+2027-05-13,2027-05-23", "37*"]
    assert by_name["Zeta"] == ["2027-05-09+2027-05-13,2027-05-23", "stale"]


def test_players_kickoffs_marks_a_blank_gameweek(tmp_path, capsys):
    seed_kickoffs(tmp_path)
    store = SnapshotStore(tmp_path)
    store.save(37, "fixtures", [
        fixture_payload(id=3, event=38, team_h=1, team_a=2,
                        kickoff_time="2027-05-23T15:00:00Z"),
    ], "seed://test")
    rows = list(csv.reader(io.StringIO(kickoff_rows(
        tmp_path, capsys, "--format", "csv", "--fields", "name"))))
    assert {row[0]: row[1:] for row in rows[1:]}["Beta"] == ["-,2027-05-23", "38"]


def test_players_kickoffs_json_keys_the_window(tmp_path, capsys):
    seed_kickoffs(tmp_path)
    records = {r["name"]: r for r in json.loads(kickoff_rows(
        tmp_path, capsys, "--format", "json", "--fields", "name"))}
    assert records["Alpha"]["kickoffs"] is None
    assert records["Alpha"]["back_gw"] is None
    assert records["Beta"]["kickoffs"] == {"37": ["2027-05-09", "2027-05-13"],
                                           "38": ["2027-05-23"]}
    assert records["Beta"]["back_gw"] == "38"
    assert records["Gamma"]["back_gw"] == ">38"
    assert records["Delta"]["back_gw"] == "?"
    assert records["Eps"]["back_gw"] == "37*"


def test_players_kickoffs_follow_the_minutes_column(tmp_path, capsys):
    seed_kickoffs(tmp_path)
    rows = list(csv.reader(io.StringIO(kickoff_rows(
        tmp_path, capsys, "--format", "csv", "--fields", "name", "--minutes",
        "--minutes-last", "1", "--history-from", "summaries"))))
    assert rows[0] == ["name", "minutes_r36", "kickoffs_gw37-gw38", "back_gw"]


def test_players_kickoffs_table_shows_back_gw(tmp_path, capsys):
    seed_kickoffs(tmp_path)
    out = kickoff_rows(tmp_path, capsys)
    assert "back_gw" in out.splitlines()[0]
    assert ">38" in next(line for line in out.splitlines() if "Gamma" in line)


# --- players --rest-days ---------------------------------------------------


def rest_rows(tmp_path, capsys, *argv):
    seed_kickoffs(tmp_path)
    store = SnapshotStore(tmp_path)
    store.save(37, "fixtures", [
        *store.load(37, "fixtures"),
        fixture_payload(id=4, event=36, team_h=2, team_a=3, finished=True,
                        kickoff_time="2027-05-05T19:00:00Z"),
    ], "seed://test")
    assert run(["players", "--gw", "37", "--rest-days", "--sort", "id", *argv],
               tmp_path, FakeGateway({})) == 0
    return capsys.readouterr().out


def test_players_rest_days_gives_every_player_his_clubs_days_between_kickoffs(tmp_path, capsys):
    rows = list(csv.reader(io.StringIO(rest_rows(
        tmp_path, capsys, "--format", "csv", "--fields", "name"))))
    assert rows[0] == ["name", "rest_days_gw37-gw38"]
    assert rows[1] == ["Alpha", "first+4,10"]
    assert rows[3] == ["Gamma", "4+4,10"]
    assert len(rows) == 7 and all(row[1] for row in rows)


def test_players_rest_days_marks_a_club_without_fixtures_as_blank(tmp_path, capsys):
    seed_kickoffs(tmp_path)
    SnapshotStore(tmp_path).save(37, "fixtures", [], "seed://test")
    assert run(["players", "--gw", "37", "--rest-days", "--format", "csv", "--fields", "name"],
               tmp_path, FakeGateway({})) == 0
    assert '"-,-"' in capsys.readouterr().out


def test_players_rest_days_json_keys_the_window(tmp_path, capsys):
    records = json.loads(rest_rows(tmp_path, capsys, "--format", "json", "--fields", "name"))
    assert records[0]["rest_days"] == {"37": [None, 4], "38": [10]}


def test_players_rest_days_follow_the_kickoffs_columns(tmp_path, capsys):
    header = next(csv.reader(io.StringIO(rest_rows(
        tmp_path, capsys, "--kickoffs", "--format", "csv", "--fields", "name"))))
    assert header == ["name", "kickoffs_gw37-gw38", "back_gw", "rest_days_gw37-gw38"]


def test_players_rest_days_table_shows_the_column(tmp_path, capsys):
    lines = rest_rows(tmp_path, capsys).splitlines()
    assert lines[0].endswith("rest_days_gw37-gw38")
    assert next(line for line in lines if "Gamma" in line).endswith("4+4,10")


def test_players_kickoffs_without_a_fixtures_snapshot_names_the_fetch(tmp_path, capsys):
    seed_kickoffs(tmp_path)
    (tmp_path / "gw37" / "fixtures.json").unlink()
    assert run(["players", "--gw", "37", "--kickoffs"], tmp_path, FakeGateway({})) == 1
    assert "fixtures --gw 37" in capsys.readouterr().err
