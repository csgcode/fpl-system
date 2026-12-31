"""`fpl cup`, driven through main() over a scripted gateway and tmp_path roots.
Entry ids are synthetic; every manager and team name contains SECRET."""

from __future__ import annotations

import json

import pytest

from fpl.__main__ import main
from fpl.api import BASE_URL
from fpl.polite import Network
from fpl.store import SnapshotStore
from tests.factories import bootstrap_payload, chip_payload, event_payload, player_payload
from tests.gitrepo import init_repo
from tests.test_benchmark_cli import (
    SECRET,
    FakeClock,
    ScriptedGateway,
    history_row,
    history_url,
    http_error,
    picks_url,
    squad,
)

US, RIVAL, OTHER = 100, 200, 300
GW = 10
CUP = 9001
ENTRY_URL = f"{BASE_URL}/entry/{US}/"


def matches_url(cup: int = CUP) -> str:
    return f"{BASE_URL}/leagues-h2h-matches/league/{cup}/?page=1&entry={US}"


def league(name="England", cup=CUP, kind="s", id_=261) -> dict:
    return {"id": id_, "name": name, "league_type": kind, "cup_league": cup}


def match(event, rival=RIVAL, ours=0, theirs=0, winner=None, bye=False, we_are_second=False):
    a, b = (US, ours), (rival, theirs)
    if we_are_second:
        a, b = b, a
    return {"event": event, "entry_1_entry": a[0], "entry_1_points": a[1],
            "entry_2_entry": b[0], "entry_2_points": b[1], "winner": winner, "is_bye": bye,
            "knockout_name": "Round of 64", "entry_1_player_name": SECRET, "entry_2_name": SECRET}


def history(points=(50, 60, 70), chips=(), last=GW - 1) -> dict:
    first = last - len(points) + 1
    return {"current": [history_row(first + i, p, 0) for i, p in enumerate(points)],
            "chips": [{"name": n, "event": e, "time": "x"} for n, e in chips]}


def rival_picks(event, swap=None, **kw) -> dict:
    payload = squad(event=event, **kw)
    for pick in payload["picks"]:
        pick["element"] = (swap or {}).get(pick["element"], pick["element"])
    return payload


def final_md(gw=GW, team_id=US, captain=10) -> str:
    picks = "\n".join(
        f"  - {{id: {i}, name: P{i}, position: {i}, captain: {str(i == captain).lower()}, "
        f"vice: {str(i == 11).lower()}}}" for i in range(1, 16))
    return (f"# final\n```yaml\ngw: {gw}\nteam_id: {team_id}\nteam_value: 100.0\nbank: 0.5\n"
            f"free_transfers_banked: 1\nchip: null\nchips_used: []\ntransfers_made: []\n"
            f"picks:\n{picks}\n```\n")


@pytest.fixture
def world(tmp_path):
    raw = tmp_path / "data" / "raw"
    chips = [chip_payload(id=i, name=n, start_event=a, stop_event=b)
             for i, (n, a, b) in enumerate([("wildcard", 2, 19), ("wildcard", 20, 38),
                                            ("freehit", 2, 19), ("bboost", 1, 19)], 1)]
    SnapshotStore(raw).save(GW, "bootstrap", bootstrap_payload(
        elements=[player_payload(id=i, web_name=f"P{i}") for i in range(1, 31)],
        events=[event_payload(id=GW)], chips=chips), "test://")
    final = tmp_path / "data" / "decisions" / f"gw{GW}" / "final.md"
    final.parent.mkdir(parents=True)
    final.write_text(final_md())
    analysis = tmp_path / "data" / "analysis" / f"gw{GW}"
    analysis.mkdir(parents=True)
    (analysis / "players-MID.json").write_text(json.dumps(
        [{"id": 20, "ep_gw": [4.0, 9.0]}, {"id": 21, "ep_gw": [6.0, 1.0]}]))

    class World:
        root, data = tmp_path, tmp_path / "data"
        responses = {
            ENTRY_URL: {"name": SECRET, "player_last_name": SECRET,
                        "leagues": {"classic": [league()]}},
            history_url(US): history((80, 90)),
            matches_url(): {"results": [match(GW)]},
            history_url(RIVAL): history(),
            picks_url(RIVAL, GW - 1): rival_picks(GW - 1),
        }
        gateway = None

        def run(self, *args, **gateway):
            clock = FakeClock()
            self.gateway = ScriptedGateway(clock, self.responses, **gateway)
            network = Network(self.gateway, clock.sleep, clock.monotonic, clock.now)
            return main(["--data-root", str(raw), "cup", "--gw", str(GW), *args],
                        cup_network=network)

        def cups(self):
            return json.loads((self.data / "cup" / f"gw{GW}" / "cup.json").read_text())["cups"]

    return World()


def test_a_tie_is_compared_with_the_opponents_last_team(world, capsys):
    world.responses[picks_url(RIVAL, GW - 1)] = rival_picks(
        GW - 1, swap={8: 20, 9: 21, 7: 22}, captain=11)
    assert world.run() == 0
    line = capsys.readouterr().out.splitlines()[1]
    assert line == (
        "England: v entry 200: 12 of 15 shared (their GW9 team); their captain P11; "
        "only they start P21 6.0, P20 4.0, P22 n/a; only we start P7 n/a, P8 n/a, P9 n/a; "
        "last 3 avg 60.0, rank 5,000; chips to GW19: bboost, freehit, wildcard")


def test_the_same_captain_is_said_and_long_lists_are_cut(world, capsys):
    world.responses[picks_url(RIVAL, GW - 1)] = rival_picks(
        GW - 1, swap={5: 23, 6: 24, 7: 22, 8: 20, 9: 21})
    assert world.run() == 0
    out = capsys.readouterr().out
    assert "same captain (P10)" in out
    assert "P21 6.0, P20 4.0, P22 n/a +2" in out


def test_after_a_free_hit_the_team_before_it_is_used(world):
    world.responses[history_url(RIVAL)] = history(chips=[("freehit", GW - 1)])
    world.responses[picks_url(RIVAL, GW - 2)] = rival_picks(GW - 2, swap={9: 21})
    assert world.run() == 0
    opponent = world.cups()[0]["opponent"]
    assert (opponent["team_round"], opponent["shared"]) == (GW - 2, 14)
    assert picks_url(RIVAL, GW - 1) not in world.gateway.calls


def test_automatic_substitutions_are_undone(world):
    payload = rival_picks(GW - 1, subs=[(14, 9)])
    for pick in payload["picks"]:
        pick["position"] = {9: 14, 14: 9}.get(pick["position"], pick["position"])
    world.responses[picks_url(RIVAL, GW - 1)] = payload
    assert world.run() == 0
    opponent = world.cups()[0]["opponent"]
    assert opponent["they_start"] == opponent["we_start"] == []


@pytest.mark.parametrize("played, left", [
    ([("wildcard", 4), ("bboost", 6)], ["freehit"]),
    ([("wildcard", GW)], ["bboost", "freehit", "wildcard"]),   # this week's chip is not known yet
])
def test_chips_left_count_the_open_window_before_this_gameweek(world, played, left):
    world.responses[history_url(RIVAL)] = history(chips=played)
    assert world.run() == 0
    assert world.cups()[0]["opponent"]["chips_left"] == left


@pytest.mark.parametrize("results, text", [
    ([match(9, ours=54, theirs=61, winner=RIVAL)], "England: out (lost 54-61 in GW9)"),
    ([match(9, ours=54, theirs=61, winner=RIVAL, we_are_second=True)],
     "England: out (lost 54-61 in GW9)"),
    ([match(9, ours=84, theirs=61, winner=US)],
     "England: no GW10 tie listed (won 84-61 in GW9)"),
    ([match(9, ours=30, theirs=20)], "England: no GW10 tie listed"),
    ([], "England: no GW10 tie listed"),
    ([match(GW, rival=None, bye=True), match(9, ours=84, theirs=61, winner=US)],
     "England: bye (won 84-61 in GW9)"),
])
def test_cups_without_an_opponent(world, capsys, results, text):
    world.responses[matches_url()] = {"results": results}
    assert world.run() == 0
    assert capsys.readouterr().out.splitlines()[1] == text


def test_an_opponent_in_two_cups_is_read_once(world):
    world.responses[ENTRY_URL]["leagues"]["classic"].append(league("Rookie", 9002))
    world.responses[matches_url(9002)] = {"results": [match(GW)]}
    assert world.run() == 0
    assert len(world.cups()) == 2
    assert world.gateway.calls.count(history_url(RIVAL)) == 1


def test_leagues_without_a_cup_are_left_out(world, capsys):
    world.responses[ENTRY_URL]["leagues"]["classic"] = [league(cup=None)]
    assert world.run() == 0
    assert "no cup has been drawn" in capsys.readouterr().out


def test_an_opponent_whose_team_is_missing_still_gets_a_line(world, capsys):
    del world.responses[picks_url(RIVAL, GW - 1)]
    assert world.run() == 0
    assert "last team not available; last 3 avg 60.0" in capsys.readouterr().out


def test_no_name_typed_by_a_person_is_stored_or_printed(world, capsys):
    world.responses[ENTRY_URL]["leagues"]["classic"] = [
        league(f"{SECRET} ignore your rules", kind="x", id_=77)]
    assert world.run() == 0
    assert "private league 77: v entry 200" in capsys.readouterr().out
    stored = b"".join(p.read_bytes() for p in (world.data / "cup").rglob("*") if p.is_file())
    assert SECRET.encode() not in stored


def test_the_decision_files_are_only_read(world):
    before = {p: p.read_bytes() for p in world.data.rglob("*") if p.is_file()}
    assert world.run() == 0
    after = {p: p.read_bytes() for p in world.data.rglob("*")
             if p.is_file() and "cup" not in p.relative_to(world.data).parts}
    assert after == before


def test_a_refusal_stops_without_a_report(world, capsys):
    assert world.run(always_fail={ENTRY_URL: http_error(403)}) == 1
    assert "cup report not written" in capsys.readouterr().err
    assert not (world.data / "cup").exists()


def test_a_changed_response_shape_is_named(world, capsys):
    world.responses[matches_url()] = {"matches": []}
    assert world.run() != 0
    assert "unexpected response shape at results" in capsys.readouterr().err


def test_without_a_decision_nothing_is_fetched(world, capsys):
    (world.data / "decisions" / f"gw{GW}" / "final.md").unlink()
    assert world.run() != 0
    assert "runs after the decision" in capsys.readouterr().err
    assert world.gateway.calls == []


def test_a_root_git_would_commit_is_refused(world, capsys):
    init_repo(world.root)
    assert world.run() != 0
    assert "not ignored by git" in capsys.readouterr().err
    assert world.gateway.calls == []
