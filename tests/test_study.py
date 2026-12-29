"""The study blocks on a small made-up season, in a throwaway repository.

It has no gate records, so results are open through round 15. Everything of
round 16 and gameweek 17 is there but unreadable: a test that passes has not
opened it. The committed season is in test_study_season.py."""

from __future__ import annotations

import inspect
import json
import os
import shutil
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path

import pytest

from fpl import gates, objective, study
from fpl.models import Position
from fpl.study import Unit, estimate, open_study, selling_price
from fpl.store import SnapshotStore
from tests.factories import bootstrap_payload, fixture_payload, player_payload, team_payload
from tests.gitrepo import commit_files, init_repo

PLAN = "docs/plans/bench/PLAN.md"
TEAM_ID = 77
FETCHED = datetime(2026, 12, 1, tzinfo=UTC)

POSITIONS = {**dict.fromkeys((1, 2), Position.GKP), **dict.fromkeys((3, 4, 5, 6, 7, 19), Position.DEF),
             **dict.fromkeys((8, 9, 10, 11, 12, 16, 17, 18), Position.MID),
             **dict.fromkeys((13, 14, 15), Position.FWD)}
OPENING = tuple(range(1, 16))
# The forecast fields 1, 3-5, 8-12, 13-14 with 13 as captain and 8 as vice;
# the bench is 2, 15, 6, 7.
EP = {1: 4.0, 2: 3.0, 3: 5.0, 4: 4.8, 5: 4.6, 6: 1.0, 7: 0.9, 8: 6.0, 9: 5.5, 10: 5.2, 11: 5.1,
      12: 1.2, 13: 7.0, 14: 4.5, 15: 1.1, 16: 0.7, 17: 0.6, 18: 0.5}
UNSCORED_ID = 19
DOUBTFUL = 10
POINTS = {**dict.fromkeys(range(1, 20), 2), 13: 10, 8: 8, 15: 5, 6: 3}
WEEKS = (3, 15, 16)
# Saved for gameweek 15; gameweek 16 has none of its own and carries them.
SAVED_WEIGHTS = (1.2, 1.1, 1.0, 1.0, 0.9, 0.8)

# Prices that differ from 50, from the gameweek they start to hold.
PRICES = {2: {16: 60}, 4: {16: 63, 17: 55, 3: 47, 18: 40}, 5: {8: 52}, 7: {8: 53},
          8: {1: 52, 8: 56, 18: 43, 19: 47}}
# Audit files by gameweek: (sold, for, bought, for).
AUDITS = {
    2: [[(8, 50, 16, 60)]],
    4: [[(16, 61, 17, 55), (3, 47, 19, 50), (9, 50, 18, 40)]],
    5: [[(17, 55, 8, 52)]],
    6: [[(1, 50, 2, 50)]],
    7: [[(8, 52, 9, 50)], [(9, 50, 8, 53)]],
}
AFTER_GW2 = (1, 2, 3, 4, 5, 6, 7, 9, 10, 11, 12, 13, 14, 15, 16)
AFTER_GW4 = (1, 2, 4, 5, 6, 7, 10, 11, 12, 13, 14, 15, 17, 18, 19)
AFTER_GW5 = (1, 2, 4, 5, 6, 7, 8, 10, 11, 12, 13, 14, 15, 18, 19)
FREE_HIT_15 = (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 16, 17, 13, 14, 15)
# FPL's record of each gameweek: squad, chip, bank, transfers counted.
FPL_RECORD = {
    2: (AFTER_GW2, None, 240, 1), 3: (AFTER_GW2, None, 240, 0), 4: (AFTER_GW4, None, 253, 3),
    5: (AFTER_GW5, "wildcard", 256, 0), 6: (FREE_HIT_15, "freehit", 256, 0),
    7: (AFTER_GW5, None, 255, 2),
    **{gw: (AFTER_GW5, None, 255, 0) for gw in range(8, 16)},
}


def price(player: int, gw: int) -> int:
    return next((PRICES[n][player] for n in sorted(PRICES, reverse=True)
                 if n <= gw and player in PRICES[n]), 50)


def ep_gw(player: int) -> list[float]:
    """The same six gameweeks from any week, but two ahead player 14 leads and
    15 starts instead of 12."""
    return [{14: 20.0, 15: 9.0}.get(player, EP[player]) if k == 2 else EP[player]
            for k in range(6)]


def p_start_gw() -> list[float]:
    return [0.9, 0.8, 0.7, 0.6, 0.5, 0.4]


class MadeUp:
    def __init__(self, repo: Path) -> None:
        self.repo = repo
        self.data = repo / "data"
        self.plan = repo / PLAN
        self.log = self.data / study.LOG
        self.raw = SnapshotStore(self.data / "raw", now=lambda: FETCHED)

    def open(self):
        return open_study(self.plan, data=self.data)

    def saved_weights(self, gw: int) -> Path:
        return self.data / f"analysis/gw{gw}/week-weights.json"

    def change_on_disk(self, path: str, old: str, new: str) -> None:
        target = self.data / path
        text = target.read_text()
        assert old in text
        target.write_text(text.replace(old, new))

    def lines(self) -> list[dict]:
        return [json.loads(line) for line in self.log.read_text().splitlines()]

    def live(self, round_: int, *, absent=(), missing=(), final=True, **starts: int) -> None:
        """Writes the round's results; `starts` maps "p<id>" to a start count."""
        elements = [
            {"id": player, "explain": [{"fixture": round_, "stats": []}],
             "stats": {"minutes": 0 if player in absent else 90,
                       "total_points": 0 if player in absent else points,
                       "starts": starts.get(f"p{player}", 0 if player in absent else 1),
                       "expected_goals": "0.0", "expected_assists": "0.0",
                       "expected_goals_conceded": "0.0", "defensive_contribution": 0,
                       "yellow_cards": 0, "red_cards": 0, "own_goals": 0,
                       "penalties_saved": 0, "penalties_missed": 0,
                       **dict.fromkeys(("goals_scored", "assists", "clean_sheets",
                                        "goals_conceded", "saves", "bonus", "bps"), 0)}}
            for player, points in POINTS.items() if player not in missing]
        self._replace(round_ + 1, f"event-live-e{round_}", {"elements": elements}, final=final)

    def picks(self, gw: int, **history: int) -> None:
        squad, chip, bank, transfers = FPL_RECORD[gw]
        self._replace(gw + 1, f"picks-{TEAM_ID}-e{gw}", {
            "active_chip": chip,
            "picks": [{"element": e, "position": i} for i, e in enumerate(squad, start=1)],
            "entry_history": {"bank": bank, "event_transfers": transfers, **history}})

    def audit(self, gw: int, number: int, moves, *, verified: bool = True) -> None:
        path = self.data / f"executor/gw{gw}/make-transfers-2026010{number}T000000_000000Z.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"verified": verified, "payload": {"transfers": [
            {"element_out": out, "selling_price": sold, "element_in": into, "purchase_price": paid}
            for out, sold, into, paid in moves]}}))

    def _replace(self, gw: int, name: str, payload: dict, *, final: bool = True) -> None:
        self.raw.path(gw, name).unlink(missing_ok=True)
        self.raw.save(gw, name, payload, "made-up", final=final)


def _bootstrap(gw: int) -> dict:
    return bootstrap_payload(
        elements=[player_payload(id=p, code=p, web_name=f"P{p}", element_type=int(position),
                                 now_cost=price(p, gw), team=1,
                                 status="d" if p == DOUBTFUL else "a")
                  for p, position in POSITIONS.items()],
        teams=[team_payload(), team_payload(id=2, name="Other", short_name="OTH")])


def _analysis(gw: int) -> dict[str, str]:
    files = {f"data/analysis/gw{gw}/players-{position.name}.json": json.dumps(
        [{"id": p, "ep_gw": ep_gw(p), "p_start_gw": p_start_gw(), "uncertainty": "low"}
         for p in EP if POSITIONS[p] is position])
        for position in (Position.GKP, Position.DEF, Position.MID, Position.FWD)}
    for position in (Position.GKP, Position.DEF, Position.MID, Position.FWD):
        files[f"data/analysis/gw{gw}/inputs-{position.name}.json"] = json.dumps({
            "schema_version": 1, "gw": gw, "position": position.name, "players": [
                {"id": p, "p_start": 0.9, "uncertainty": "LOW"}
                for p in EP if POSITIONS[p] is position]})
    # Rated with a club half-life the code no longer has as its default.
    files[f"data/analysis/gw{gw}/fixtures.json"] = json.dumps({
        "schema_version": 1, "gw": gw, "base_lambda": {"home": 1.5, "away": 1.2},
        "club_half_life_matches": 7.0,
        "ratings": {club: {"att": 1.0, "defw": 1.0} for club in ("TST", "OTH")},
        "fixtures": [{"club": "TST", "gw": n, "opp": "OTH", "venue": "H", "lambda_att": 1.5,
                      "lambda_def": 1.2, "p_cs": 0.3, "band": True} for n in range(gw, gw + 6)]})
    return files


@pytest.fixture(scope="session")
def template(tmp_path_factory) -> Path:
    season = MadeUp(init_repo(tmp_path_factory.mktemp("study") / "repo"))
    unreadable = "not json: this round is closed"
    files: dict[str, str] = {
        PLAN: "Question, comparison, reading rule.\n",
        "data/entry.json": json.dumps({"team_id": TEAM_ID}),
        "data/raw/gw17/bootstrap.json": unreadable,
        **{f"data/decisions/gw{gw}/final.md": f"gw{gw}\n" for gw in range(1, 18)},
        **{f"data/raw/gw{gw}/bootstrap.json": json.dumps(_bootstrap(gw)) for gw in range(1, 17)},
    }
    for gw in WEEKS:
        files |= _analysis(gw)
    files["data/analysis/gw15/week-weights.json"] = json.dumps({
        "schema_version": 1, "rule": "fitted-1", "gw": 15, "weights": SAVED_WEIGHTS,
        "fitted": SAVED_WEIGHTS, "slopes": [None] * 6, "target_rounds": [[]] * 6,
        "left_out": {}, "forecasts": {}, "previous": None})
    commit_files(season.repo, files, "every decision")
    for round_ in range(1, 16):
        season.live(round_)
        season.raw.save(round_ + 1, "fixtures",
                        [fixture_payload(id=r, event=r) for r in range(1, 16)], "made-up")
    for player in EP:
        season.raw.save(2, f"players/summary-{player}", {"history": [], "history_past": []},
                        "made-up")
    for gw in FPL_RECORD:
        season.picks(gw)
    for gw, files_of_gw in AUDITS.items():
        for number, moves in enumerate(files_of_gw, start=1):
            season.audit(gw, number, moves)
    for name in ("gw16/event-live-e16", "gw17/event-live-e16", f"gw17/picks-{TEAM_ID}-e16"):
        (season.data / f"raw/{name}.json").write_text(unreadable)
    return season.repo


@pytest.fixture
def season(template, tmp_path) -> MadeUp:
    return MadeUp(Path(shutil.copytree(template, tmp_path / "repo")))


@pytest.fixture
def after_the_first_look(monkeypatch):
    monkeypatch.setattr(gates, "last_look", lambda root: 18)


# ------------------------------------------------------------ opening a study


def test_a_study_needs_a_written_plan(season):
    with pytest.raises(ValueError, match="no plan at .*: write the question"):
        open_study(season.repo / "nothing.md", data=season.data)


def test_an_empty_plan_is_refused(season):
    season.plan.write_text(" \n")
    with pytest.raises(ValueError, match="is empty: write the question"):
        season.open()


def test_a_plan_outside_the_repository_is_refused(season, tmp_path):
    outside = tmp_path / "PLAN.md"
    outside.write_text("a question")
    with pytest.raises(ValueError, match="is outside the repository repo"):
        open_study(outside, data=season.data)


def test_data_outside_a_repository_is_refused_without_naming_another_commands_flag(
        season, tmp_path):
    (tmp_path / "loose").mkdir()
    with pytest.raises(ValueError, match="run from the repository root, or pass data=") as refusal:
        open_study(season.plan, data=tmp_path / "loose")
    assert "predictions-from" not in str(refusal.value)


def test_a_shallow_clone_is_refused(season, tmp_path):
    shallow = tmp_path / "shallow"
    subprocess.run(["git", "clone", "-q", "--depth", "1", season.repo.as_uri(), str(shallow)],
                   check=True, capture_output=True)
    with pytest.raises(ValueError, match="shallow clone"):
        open_study(shallow / PLAN, data=shallow / "data")


def test_nothing_in_the_interface_raises_the_round_limit(season):
    assert list(inspect.signature(open_study).parameters) == ["plan", "data"]
    opened = season.open()
    assert opened.last_round == 15
    with pytest.raises(AttributeError):
        opened.last_round = 16


def test_a_study_leaves_no_folder_behind(season, tmp_path):
    left = tmp_path / "temporary"
    left.mkdir()
    script = ("import sys; from pathlib import Path; from fpl.study import open_study; "
              "open_study(sys.argv[1], data=sys.argv[2]).week(3); "
              "assert list(Path(sys.argv[3]).iterdir())")
    subprocess.run([sys.executable, "-c", script, str(season.plan), str(season.data), str(left)],
                   check=True, env={**os.environ, "TMPDIR": str(left)})
    assert list(left.iterdir()) == []


# -------------------------------------------------- results and closed rounds


@pytest.mark.parametrize("round_", [16, 17, 38])
def test_results_of_a_closed_round_are_refused(season, round_):
    with pytest.raises(ValueError, match=f"round {round_} is not released: "
                                         "results are open through round 15"):
        season.open().results(round_)


def test_there_is_no_round_zero(season):
    with pytest.raises(ValueError, match="no round 0"):
        season.open().results(0)


def test_results_give_each_players_stats(season):
    assert season.open().results(15)[13].total_points == 10


def test_results_cannot_be_edited(season):
    with pytest.raises(TypeError):
        season.open().results(3)[13] = None


def test_live_stats_that_may_still_change_are_refused(season):
    season.live(9, final=False)
    with pytest.raises(ValueError, match="round 9 has no final live stats under gw10"):
        season.open().results(9)


def test_every_block_refuses_a_week_decided_after_a_closed_round(season):
    opened = season.open()
    refusal = "gw17 was decided with results of round 16 in view.*last week open is gw16"
    for read in (lambda: opened.week(17), lambda: opened.prior_only(17),
                 lambda: opened.account(17), lambda: opened.forecasts(17, 17),
                 lambda: opened.forecasts(3, 17)):
        with pytest.raises(ValueError, match=refusal):
            read()


def test_the_last_open_week_cannot_be_scored(season):
    opened = season.open()
    with pytest.raises(ValueError, match="round 16 is not released"):
        opened.field(opened.week(16), OPENING, round=16)


def test_the_limit_moves_with_the_look(season, after_the_first_look):
    opened = season.open()
    assert opened.last_round == 18
    with pytest.raises(ValueError, match="round 19 is not released"):
        opened.results(19)
    with pytest.raises(ValueError, match="gw20 was decided with results of round 19"):
        opened.week(20)


def test_history_holds_released_rounds_only(season):
    matches = season.open().history.matches_by_player(16, [13])[13]
    assert [(match.round, match.total_points) for match in matches] == [
        (r, 10) for r in range(1, 16)]


def test_history_refuses_a_week_after_a_closed_round(season):
    with pytest.raises(ValueError):
        season.open().history.matches_by_player(17, [13])


# -------------------------------------------------------------------- the log


def test_the_log_is_written_when_results_are_first_read(season):
    opened = season.open()
    opened.week(3)
    opened.account(5)
    opened.forecasts(16, 16)
    assert not season.log.exists()
    opened.results(3)
    (line,) = season.lines()
    assert list(line) == ["plan", "sha256", "committed", "released_through", "opened_at"]
    assert (line["plan"], line["committed"], line["released_through"]) == (PLAN, True, 15)


def test_one_opening_is_one_line(season):
    for _ in range(2):
        opened = season.open()
        opened.results(3)
        opened.results(4)
        opened.forecasts(3, 3)
    assert len(season.lines()) == 1


@pytest.mark.parametrize("read", [
    lambda opened: opened.history,
    lambda opened: opened.forecasts(15, 15),
    lambda opened: opened.field(opened.week(3), OPENING, round=3),
], ids=["history", "forecasts", "field"])
def test_every_way_to_results_is_logged(season, read):
    read(season.open())
    assert len(season.lines()) == 1


def test_a_changed_plan_is_logged_with_a_warning_and_so_is_its_return(season, capsys):
    first = season.plan.read_text()
    season.open().results(3)
    assert capsys.readouterr().err == ""
    season.plan.write_text("another question")
    season.open().results(3)
    assert f"WARNING: {PLAN} changed since it last opened results" in capsys.readouterr().err
    season.plan.write_text(first)
    season.open().results(3)
    hashes = [line["sha256"] for line in season.lines()]
    assert len(hashes) == 3 and hashes[0] == hashes[2] != hashes[1]


def test_a_plan_git_does_not_hold_is_logged_as_such_with_one_warning(season, capsys):
    season.plan.write_text("edited, not committed")
    opened = season.open()
    opened.results(3)
    opened.results(4)
    assert season.lines()[0]["committed"] is False
    assert capsys.readouterr().err.count("is not committed as it stands") == 1


def test_a_plan_staged_but_not_committed_is_not_committed(season):
    season.plan.write_text("edited, only staged")
    subprocess.run(["git", "-C", str(season.repo), "add", PLAN], check=True)
    season.open().results(3)
    assert season.lines()[0]["committed"] is False


def test_newly_released_rounds_are_logged_without_a_warning(season, monkeypatch, capsys):
    season.open().results(3)
    monkeypatch.setattr(gates, "last_look", lambda root: 18)
    season.open().results(3)
    assert [line["released_through"] for line in season.lines()] == [15, 18]
    assert capsys.readouterr().err == ""


def test_two_plans_do_not_hide_each_other(season):
    other = "docs/plans/other/PLAN.md"
    commit_files(season.repo, {other: "another study"}, "plan")
    for plan in (PLAN, other, PLAN):
        open_study(season.repo / plan, data=season.data).results(3)
    assert [line["plan"] for line in season.lines()] == [PLAN, other]


def test_without_a_log_there_are_no_results(season):
    season.log.parent.write_text("a file where the folder should be")
    opened = season.open()
    for _ in range(2):
        with pytest.raises(OSError):
            opened.results(3)


def test_a_damaged_log_names_the_line_and_is_left_alone(season):
    season.open().results(3)
    damaged = season.log.read_text() + '{"plan": \n'
    season.log.write_text(damaged)
    with pytest.raises(ValueError, match=r"opened\.jsonl line 2 .*by hand"):
        season.open().results(3)
    assert season.log.read_text() == damaged


def test_a_lost_final_newline_does_not_glue_two_lines_together(season):
    season.open().results(3)
    season.log.write_text(season.log.read_text().rstrip("\n"))
    season.plan.write_text("another question")
    season.open().results(3)
    assert len(season.lines()) == 2


# ------------------------------------------------- a past week and its forecast


@pytest.mark.parametrize("gw", [1, 2])
def test_a_week_without_inputs_files_is_refused(season, gw):
    opened = season.open()
    for read in (lambda: opened.week(gw), lambda: opened.prior_only(gw),
                 lambda: opened.forecasts(gw, 3)):
        with pytest.raises(ValueError, match=f"gw{gw} has no inputs files: weeks start at gw3"):
            read()


def test_a_week_nobody_decided_is_refused(season, after_the_first_look):
    with pytest.raises(ValueError, match="gw18 has no decision commit"):
        season.open().week(18)


def test_a_player_without_a_forecast_can_be_owned_but_not_bought(season):
    week = season.open().week(3)
    row = week.blend[UNSCORED_ID]
    assert (row.status, row.price, row.ep_gw, row.p_start_gw) == (
        "unscored", 50, (0.0,) * 6, (0.0,) * 6)
    assert UNSCORED_ID not in week.scored
    buyable = objective.pool(week.blend, week.blend)
    assert UNSCORED_ID not in buyable and 16 in buyable


def test_every_row_carries_the_weeks_weights(season, monkeypatch):
    weights = (1.5, 1.3, 1.1, 0.9, 0.7, 0.5)
    monkeypatch.setattr(objective, "HORIZON_WEIGHTS", weights)
    week = season.open().week(3)
    assert {row.week_weights for row in week.blend.values()} == {weights}
    assert week.band.week_weights == weights


def test_a_week_uses_the_week_weights_saved_by_its_decision(season):
    season.saved_weights(15).write_text("changed after the decision")
    opened = season.open()
    weights = {gw: opened.week(gw).blend[13].week_weights for gw in (16, 15, 3)}
    assert weights == {16: SAVED_WEIGHTS, 15: SAVED_WEIGHTS, 3: (1.0,) * 6}


def test_a_cached_week_cannot_be_edited(season):
    week = season.open().week(3)
    with pytest.raises(TypeError):
        week.blend[13] = None
    with pytest.raises(TypeError):
        week.band.weeks[13] = (9.0,) * 6


def test_a_bootstrap_changed_after_the_decision_is_not_read(season):
    season.change_on_disk("raw/gw3/bootstrap.json", '"now_cost": 50', '"now_cost": 90')
    opened = season.open()
    assert opened.week(3).blend[1].price == 50
    assert opened.account(3).market.sell[1] == 50


def test_a_decision_commit_without_the_weeks_analysis_is_refused(season):
    opened = season.open()
    with pytest.raises(ValueError, match="gw5: decision commit [0-9a-f]{12} holds no "
                                         "data/analysis/gw5/players-GKP.json"):
        opened.week(5)


def test_a_decision_commit_without_inputs_has_no_prior_reading(season):
    commit_files(season.repo, {"data/analysis/gw3/inputs-GKP.json": None}, "without inputs")
    # A new history of one commit, which is then the decision commit.
    subprocess.run(["git", "-C", str(season.repo), "checkout", "-q", "--orphan", "again"],
                   check=True)
    commit_files(season.repo, {}, "every decision")
    opened = season.open()
    assert opened.week(3).scored == set(EP)
    with pytest.raises(ValueError, match="gw3: decision commit [0-9a-f]{12} holds no "
                                         "data/analysis/gw3/inputs-GKP.json"):
        opened.prior_only(3)


def test_a_decision_commit_without_a_bootstrap_is_refused(season, after_the_first_look):
    commit_files(season.repo, {"data/decisions/gw18/final.md": "gw18"}, "decide")
    with pytest.raises(ValueError, match="gw18: decision commit [0-9a-f]{12} holds no "
                                         "data/raw/gw18/bootstrap.json"):
        season.open().week(18)


def test_a_commit_git_cannot_list_is_refused(season, monkeypatch):
    run = subprocess.run

    def without_ls_tree(command, **kwargs):
        if "ls-tree" in command:
            return subprocess.CompletedProcess(command, 128, stdout=b"", stderr=b"fatal")
        return run(command, **kwargs)

    opened = season.open()
    monkeypatch.setattr(subprocess, "run", without_ls_tree)
    with pytest.raises(ValueError, match="gw3: git cannot list decision commit [0-9a-f]{12}"):
        opened.week(3)


def test_the_prior_reading_covers_the_same_players_with_the_same_weights(season):
    opened = season.open()
    week, prior = opened.week(15), opened.prior_only(15)
    assert prior.keys() == week.blend.keys()
    assert prior[UNSCORED_ID] == week.blend[UNSCORED_ID]
    assert {row.week_weights for row in prior.values()} == {SAVED_WEIGHTS}
    assert prior[13].ep(0) > 0
    assert opened.prior_only(15) is prior
    assert not season.log.exists()


def test_inputs_changed_after_the_decision_are_not_read(season):
    decided = season.open().prior_only(3)
    season.change_on_disk("analysis/gw3/inputs-FWD.json", '"p_start": 0.9', '"p_start": 0.2')
    season.change_on_disk("analysis/gw3/fixtures.json", '"lambda_att": 1.5', '"lambda_att": 3.0')
    assert season.open().prior_only(3) == decided


def test_forecasts_leave_closed_rounds_blank(season):
    rows = season.open().forecasts(15, 16)
    assert {(row.week, row.round) for row in rows} == {
        (week, week + k) for week in (15, 16) for k in range(6)}
    for row in rows:
        seen = (row.points, row.minutes, row.starts)
        assert (None not in seen) if row.round <= 15 else (seen == (None, None, None))


def test_forecasts_put_what_happened_beside_what_was_forecast(season):
    season.live(4, missing=(9,), p10=2)
    rows = {row.player: row for row in season.open().forecasts(3, 3) if row.round == 4}
    assert set(rows) == set(EP)
    double = rows[10]
    assert (double.ahead, double.ep, double.p_start) == (1, 5.2, 0.8)
    assert (double.status, rows[9].status) == ("d", "a")
    assert (double.points, double.minutes, double.starts) == (2, 90, 2)
    assert (rows[9].points, rows[9].minutes, rows[9].starts) == (0, 0, 0)


def test_forecasts_come_in_order_of_week_round_and_player(season):
    keys = [(row.week, row.round, row.player) for row in season.open().forecasts(15, 16)]
    assert keys == sorted(keys)


def test_the_open_week_after_the_last_result_has_forecasts_and_no_results(season):
    rows = season.open().forecasts(16)
    assert {row.week for row in rows} == {16} and {row.points for row in rows} == {None}
    with pytest.raises(ValueError, match="gw17 was decided with results of round 16"):
        season.open().forecasts(17)


def test_an_empty_range_of_weeks_has_no_forecasts(season):
    assert season.open().forecasts(5, 4) == []


# --------------------------------------------------------------- the account


@pytest.mark.parametrize("paid, now, sells", [
    (50, 51, 50), (50, 52, 51), (50, 53, 51), (50, 50, 50), (50, 47, 47)])
def test_half_of_a_rise_is_kept_and_a_fall_is_lost(paid, now, sells):
    assert selling_price(paid, now) == sells


# Owned before each gameweek, with the money and free transfers at that moment.
ACCOUNTS = {
    2: (OPENING, 250, 1), 3: (AFTER_GW2, 240, 1), 4: (AFTER_GW2, 240, 2),
    5: (AFTER_GW4, 253, 1), 6: (AFTER_GW5, 256, 1), 7: (AFTER_GW5, 256, 1),
    8: (AFTER_GW5, 255, 1),
}


@pytest.mark.parametrize("gw", ACCOUNTS)
def test_the_account_is_followed_through_hits_and_transfer_chips(season, gw):
    account = season.open().account(gw)
    assert (account.squad, account.market.bank, account.market.free_transfers) == ACCOUNTS[gw]


def test_purchase_and_selling_prices_after_rises_falls_and_a_buy_back(season):
    account = season.open().account(8)
    bought = {18: 40, 19: 50, 8: 53}
    assert account.paid == {pid: bought.get(pid, 50) for pid in AFTER_GW5}
    changed = {1: 51, 8: 54, 18: 41, 19: 47}
    assert account.market.sell == {pid: changed.get(pid, 50) for pid in AFTER_GW5}


def test_free_transfers_stop_at_five(season):
    assert season.open().account(16).market.free_transfers == 5


def test_the_account_starts_at_gw2(season):
    with pytest.raises(ValueError, match="gw1: the account starts at gw2"):
        season.open().account(1)


def test_a_missing_transfer_is_refused_naming_the_players(season):
    season.audit(4, 1, AUDITS[4][0][:2])
    with pytest.raises(ValueError, match=r"gw4: the transfers on record do not give FPL's squad "
                                         r"\(differs on ids 9, 18\)"):
        season.open().account(5)


def test_a_transfer_that_was_not_verified_does_not_count(season):
    season.audit(4, 1, AUDITS[4][0], verified=False)
    with pytest.raises(ValueError, match="gw4: the transfers on record"):
        season.open().account(5)


def test_chained_transfers_of_gw2_are_undone_last_to_first(season):
    season.audit(2, 1, [(8, 50, 17, 50)])
    season.audit(2, 2, [(17, 50, 16, 60)])
    assert season.open().account(2).squad == OPENING


def test_an_opening_squad_that_cannot_be_worked_out_is_refused(season):
    season.audit(2, 1, [(8, 50, 17, 50)])
    with pytest.raises(ValueError, match=r"gw2: the transfers on record .*ids 17\b"):
        season.open().account(2)


def test_selling_a_player_who_is_not_owned_is_refused(season):
    season.audit(4, 1, [(8, 50, 17, 55)])
    with pytest.raises(ValueError, match=r"gw4: the transfers on record .*ids 8\b"):
        season.open().account(5)


def test_a_bank_that_differs_from_fpls_is_refused(season):
    season.picks(4, bank=250)
    with pytest.raises(ValueError, match="gw4: the bank works out at 253, FPL has 250"):
        season.open().account(5)


def test_a_missing_picks_snapshot_is_refused(season):
    season.raw.path(6, f"picks-{TEAM_ID}-e5").unlink()
    opened = season.open()
    assert opened.account(5).squad == AFTER_GW4
    with pytest.raises(ValueError, match="gw5: no picks snapshot of round 5 under gw6; "
                                         "the account cannot be followed past gw5"):
        opened.account(6)


def test_without_a_team_there_is_no_account(season):
    (season.data / "entry.json").write_text('{"team_id": null}')
    with pytest.raises(ValueError, match="entry.json has no team_id"):
        season.open().account(3)


# --------------------------------------------------------- scoring a squad


def field(season, *, absent=()):
    """The opening squad in round 3, picked from week 3's forecast."""
    season.live(3, absent=absent)
    opened = season.open()
    return opened.field(opened.week(3), OPENING, round=3)


@pytest.mark.parametrize("absent, points, subs, armband", [
    ((), 46, [], 13),
    ((12,), 49, [(12, 15)], 13),
    ((5,), 47, [(5, 6)], 13),
    ((13,), 39, [(13, 15)], 8),
    ((13, 8), 26, [(8, 15), (13, 6)], None),
], ids=["all play", "first on the bench comes on", "a third defender must come on",
        "vice captain", "no armband"])
def test_a_squad_scores_as_fpl_would_score_it(season, absent, points, subs, armband):
    fielded = field(season, absent=absent)
    assert fielded.score.points == points
    assert [(sub.out, sub.into) for sub in fielded.score.auto_subs] == subs
    assert fielded.score.armband == armband
    assert sum(fielded.by_player.values()) == points
    assert len(fielded.by_player) == 11


def test_the_captains_points_count_twice_for_him(season):
    fielded = field(season, absent=(12,))
    assert (fielded.by_player[13], fielded.by_player[15]) == (20, 5)
    assert 12 not in fielded.by_player


def test_a_later_round_is_picked_from_that_rounds_forecast(season):
    opened = season.open()
    fielded = [opened.field(opened.week(3), OPENING, round=r) for r in (3, 4, 5)]
    assert [f.picks.captain().id for f in fielded] == [13, 13, 14]
    assert [set(OPENING) - f.by_player.keys() for f in fielded] == [
        {2, 6, 7, 15}, {2, 6, 7, 15}, {2, 6, 7, 12}]


@pytest.mark.parametrize("round_", [2, 9])
def test_a_round_outside_the_forecast_is_refused(season, round_):
    opened = season.open()
    with pytest.raises(ValueError, match=f"gw3 forecasts gw3 to gw8, not round {round_}"):
        opened.field(opened.week(3), OPENING, round=round_)


def test_an_unknown_player_is_refused(season):
    opened = season.open()
    with pytest.raises(ValueError, match="ids not in gw3's bootstrap: 98, 99"):
        opened.field(opened.week(3), [*OPENING[:13], 99, 98], round=3)


@pytest.mark.parametrize("squad, has", [
    ([*range(1, 15), 16], "2 GKP, 5 DEF, 6 MID, 2 FWD from 15 ids"),
    ([*range(1, 15)], "2 GKP, 5 DEF, 5 MID, 2 FWD from 14 ids"),
    ([*OPENING, 16], "2 GKP, 5 DEF, 6 MID, 3 FWD from 16 ids"),
    ([*OPENING, 1], "2 GKP, 5 DEF, 5 MID, 3 FWD from 16 ids"),
    ([*range(1, 15), 1], "2 GKP, 5 DEF, 5 MID, 2 FWD from 15 ids"),
], ids=["wrong shape", "one short", "one too many", "one named twice", "twice for another"])
def test_a_squad_that_is_not_fifteen_players_of_fpls_shape_is_refused(season, squad, has):
    opened = season.open()
    with pytest.raises(ValueError, match="a squad is 15 different players, 2 GKP, 5 DEF, 5 MID, "
                                         f"3 FWD: this one has {has}"):
        opened.field(opened.week(3), squad, round=3)


# ---------------------------------------------------------------- intervals


def test_a_change_that_does_nothing_reads_exactly_zero(season):
    opened = season.open()
    week = opened.week(3)
    same = [Unit(share=opened.field(week, OPENING, round=r).score.points
                 - opened.field(week, list(reversed(OPENING)), round=r).score.points,
                 player=r, gw=r) for r in range(3, 9)]
    reading = estimate(same)
    assert (reading.mean, reading.low, reading.high) == (0, 0, 0)


def test_luck_shared_by_a_round_widens_the_range():
    values = [4, 4, -2, -2, 1, 1]
    shared = estimate([Unit(v, player=i, gw=i // 2) for i, v in enumerate(values)])
    separate = estimate([Unit(v, player=i, gw=i) for i, v in enumerate(values)])
    assert shared.mean == separate.mean == 1
    # Round sums of the influence are 1, -1 and 0, so the variance is 3/2 * 2
    # = 3, and t at two degrees of freedom is 4.303.
    assert shared.high - 1 == pytest.approx(4.303 * 3 ** 0.5)
    assert shared.high > separate.high
