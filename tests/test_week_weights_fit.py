"""`fpl week-weights` and the lookup of the weights it saves. The oracle for
the fit is the replay that tested the rule: tests/data/week_weights_walkforward.json
holds the weights it froze, worked out with other code."""

from __future__ import annotations

import json
import random
import shutil
from pathlib import Path

import pytest

from fpl import objective as objective_module
from fpl import week_weights as module
from fpl.__main__ import main
from fpl.decision_record import decided_forecasts, write_lock
from fpl.objective import load_band_low, load_views
from fpl.store import SnapshotStore
from fpl.week_weights import (
    EQUAL_WEIGHTS,
    HORIZON,
    MAX_STEP,
    fit,
    limited,
    load_results,
    lookup,
)
from tests.conftest import REPO_DATA
from tests.factories import event_live_payload, live_element_payload
from tests.gitrepo import commit_files, init_repo
from tests.test_calibrate import POSITION_FILES, prediction_row
from tests.test_decision_record import DEADLINE, before_deadline
from tests.test_objective_cli import GW, repo, run  # noqa: F401

FROZEN = json.loads((Path(__file__).parent / "data" / "week_weights_walkforward.json")
                    .read_text())["fitted"]
SET_A = (1.1, 1.1, 1.0, 1.0, 0.9, 0.9)
SET_B = (1.2, 1.1, 1.0, 1.0, 0.9, 0.8)


# ------------------------------------------------------------------- the fit


@pytest.fixture(scope="module")
def real():
    """Decided forecasts and final results of rounds 1 to 14."""
    forecasts = {}
    for d in range(1, 15):
        predictions, _ = decided_forecasts(REPO_DATA / "analysis", REPO_DATA / "decisions", d)
        forecasts[d] = {p.id: p.ep_gw for p in predictions}
    results, left_out = load_results(REPO_DATA / "raw", 15)
    assert not left_out
    return forecasts, results


@pytest.mark.parametrize("gw", range(5, 16))
def test_the_fit_reproduces_the_frozen_walk_forward_weights(real, gw):
    assert fit(*real, gw).weights == pytest.approx(FROZEN[str(gw)], abs=1e-9)


def synthetic(rounds, seed=1, players=30):
    """Forecasts that lose reliability with every week ahead."""
    rng = random.Random(seed)
    results = {r: {pid: rng.randint(0, 12) for pid in range(1, players)} for r in rounds}
    forecasts = {d: {pid: tuple(
        3.0 + 0.25 * results.get(d + h, {}).get(pid, 3) / (h + 1) + rng.uniform(0, 2)
        for h in range(HORIZON)) for pid in range(1, players + 1)} for d in rounds}
    return forecasts, results


def test_results_and_forecasts_from_the_gameweek_on_change_nothing():
    forecasts, results = synthetic(range(1, 13))
    expected = fit(forecasts, results, 9)
    late = {d: {pid: (99.0,) * HORIZON for pid in rows} if d >= 9 else rows
            for d, rows in forecasts.items()}
    points = {r: {pid: 50 * pid for pid in rows} if r >= 9 else rows
              for r, rows in results.items()}
    assert fit(late, points, 9) == expected
    assert max(r for rounds in expected.target_rounds for r in rounds) == 8
    earlier = {**results, 8: {pid: 50 * pid for pid in results[8]}}
    assert fit(forecasts, earlier, 9) != expected


def test_a_week_ahead_needs_three_rounds_and_the_fit_two_weeks_ahead():
    forecasts, results = synthetic(range(1, 13))
    assert fit(forecasts, results, 4).weights == EQUAL_WEIGHTS
    five = fit(forecasts, results, 5)
    assert [s is not None for s in five.slopes] == [True, True, False, False, False, False]
    assert five.target_rounds == ((1, 2, 3, 4), (2, 3, 4), (), (), (), ())
    assert five.weights != EQUAL_WEIGHTS


def test_a_player_missing_from_the_results_scored_nothing():
    forecasts, results = synthetic(range(1, 10))
    missing = max(forecasts[1])
    assert all(missing not in rows for rows in results.values())
    assert fit(forecasts, results, 10) == fit(
        forecasts, {r: {**rows, missing: 0} for r, rows in results.items()}, 10)


def test_players_forecast_under_the_floor_are_not_used():
    forecasts, results = synthetic(range(1, 10))
    low = {d: {**rows, 999: (9.0, *(0.0,) * 5)} for d, rows in forecasts.items()}
    points = {r: {**rows, 999: 40} for r, rows in results.items()}
    assert fit(low, points, 10) == fit(forecasts, results, 10)


def test_a_negative_slope_counts_as_none_and_all_negative_is_equal():
    rows = {d: {pid: (3.0 + pid / 10,) * HORIZON for pid in range(20)} for d in range(1, 9)}
    down = {r: {pid: 20 - pid for pid in range(20)} for r in rows}
    assert fit(rows, down, 9).weights == EQUAL_WEIGHTS
    mixed = {r: down[r] if r == 1 else {pid: pid for pid in range(20)} for r in rows}
    assert min(fit(rows, mixed, 9).weights) > 0


# ----------------------------------------------------------------- the limit


def test_no_weight_moves_more_than_the_limit_and_the_sum_stays():
    rng = random.Random(3)

    def weights():
        raw = [rng.uniform(0.3, 2) for _ in range(HORIZON)]
        return tuple(w * HORIZON / sum(raw) for w in raw)
    for _ in range(500):
        old, new = weights(), weights()
        found = limited(old, new)
        moves = [b - a for a, b in zip(old, found)]
        assert sum(found) == pytest.approx(HORIZON, abs=1e-12)
        assert max(map(abs, moves)) <= MAX_STEP + 1e-12
        assert max(map(abs, moves)) == pytest.approx(
            min(MAX_STEP, max(abs(b - a) for a, b in zip(old, new))))
        assert all(m * (b - a) >= 0 for m, a, b in zip(moves, old, new))


def test_the_first_set_is_taken_as_fitted_and_a_small_step_in_full():
    assert limited(None, SET_B) == SET_B
    near = (1.12, 1.08, 1.0, 1.0, 0.9, 0.9)
    assert limited(SET_A, near) == near


# --------------------------------------------------------------- the command


def save_results(root, r, points, *, final=True):
    SnapshotStore(root / "data" / "raw").save(
        r + 1, f"event-live-e{r}", event_live_payload(
            [live_element_payload(pid, total_points=p) for pid, p in points.items()]),
        "seed://test", final=final)


@pytest.fixture
def season(tmp_path, monkeypatch):
    """A repository after 17 gameweeks, the results of round 17 not saved."""
    root = init_repo(tmp_path / "repo")
    forecasts, results = synthetic(range(1, 19))
    files = {}
    for d in range(1, 18):
        for n, position in enumerate(POSITION_FILES):
            files[f"data/analysis/gw{d}/players-{position}.json"] = json.dumps(
                [prediction_row(id=pid, ep_gw=list(ep)) for pid, ep in forecasts[d].items()
                 if pid % 4 == n])
        files[f"data/decisions/gw{d}/final.md"] = "decided"
        if d < 17:
            save_results(root, d, results[d])
    commit_files(root, files, "decisions")
    monkeypatch.chdir(root)
    return root


@pytest.fixture
def results17():
    return synthetic(range(1, 19))[1][17]


def refit(gw, *extra):
    return main(["week-weights", "--gw", str(gw), *extra])


def path_of(root, gw):
    return root / "data" / "analysis" / f"gw{gw}" / "week-weights.json"


def seed_of(root):
    return root / "data" / "model" / "week-weights-seed.json"


def document(gw, weights=SET_A, **overrides):
    return {"schema_version": 1, "rule": "fitted-1", "gw": gw, "weights": list(weights),
            "fitted": list(weights), "slopes": [1.0] * 6, "target_rounds": [list(range(1, min(gw, 4)))] * 6,
            "left_out": {}, "forecasts": {}, "previous": None, **overrides}


def put(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content if isinstance(content, str) else json.dumps(content))


def test_the_command_writes_the_fit_and_what_it_read(season, capsys):
    assert refit(18) == 0
    out = capsys.readouterr().out
    saved = json.loads(path_of(season, 18).read_text())
    assert saved["gw"] == 18 and saved["previous"] is None
    assert saved["weights"] == saved["fitted"]
    assert saved["target_rounds"][0] == list(range(1, 17))
    assert saved["target_rounds"][5] == list(range(6, 17))
    assert saved["left_out"] == {"17": "no live stats saved"}
    assert saved["forecasts"]["3"].startswith("commit ")
    assert "left out: round 17, no live stats saved" in out
    assert "fitted on rounds 1-16" in out


def test_a_round_is_used_once_its_live_stats_are_final(season, results17):
    save_results(season, 17, results17, final=False)
    assert refit(18) == 0
    saved = json.loads(path_of(season, 18).read_text())
    assert saved["left_out"] == {"17": "saved live stats are not final"}
    save_results(season, 17, results17)
    assert refit(18) == 0
    saved = json.loads(path_of(season, 18).read_text())
    assert saved["left_out"] == {} and saved["target_rounds"][0][-1] == 17


def test_live_stats_saved_in_a_later_gameweek_are_found_but_not_past_this_one(season):
    raw = season / "data" / "raw"
    for folder in ("", ".meta"):
        (raw / "gw15" / folder).mkdir(exist_ok=True)
        (raw / "gw14" / folder / "event-live-e13.json").rename(
            raw / "gw15" / folder / "event-live-e13.json")
    results, left_out = load_results(raw, 17)
    assert 13 in results and not left_out
    assert load_results(raw, 14)[1] == {13: "no live stats saved"}


def test_a_rule_of_another_version_still_reads(tmp_path):
    put(path_of(tmp_path, 18), document(18, rule="fitted-9"))
    assert lookup(tmp_path / "data" / "raw", 18).source == "own"


def test_without_git_or_a_matching_lock_the_refusal_names_no_foreign_flag(tmp_path):
    analysis, decisions = tmp_path / "analysis", tmp_path / "decisions"
    analysis.mkdir()
    with pytest.raises(ValueError, match="gw3.*git repository") as caught:
        decided_forecasts(analysis, decisions, 3)
    assert "--predictions-from" not in str(caught.value)


def test_reruns_write_the_same_bytes_and_do_not_creep(season):
    put(seed_of(season), document(18, (0.5, 0.6, 0.9, 1.1, 1.4, 1.5)))
    assert refit(18) == 0
    first = path_of(season, 18).read_bytes()
    saved = json.loads(first)
    assert saved["previous"] == "seed" and saved["weights"] != saved["fitted"]
    for _ in range(3):
        assert refit(18) == 0
        assert path_of(season, 18).read_bytes() == first
    assert not list(path_of(season, 18).parent.glob(".*"))


def test_the_limit_is_measured_from_the_latest_earlier_gameweek_before_the_seed(season, capsys):
    put(seed_of(season), document(18))
    put(path_of(season, 18), document(18, (0.5, 0.6, 0.9, 1.1, 1.4, 1.5)))
    assert refit(19) == 0
    saved = json.loads(path_of(season, 19).read_text())
    assert saved["previous"] == "gw18"
    assert max(abs(a - b) for a, b in zip(saved["weights"], (0.5, 0.6, 0.9, 1.1, 1.4, 1.5))) \
        == pytest.approx(MAX_STEP)
    assert "limited: the fit is" in capsys.readouterr().out


def test_writing_the_seed_again_gives_the_same_seed(season):
    out = str(seed_of(season))
    assert refit(18, "--out", out) == 0
    first = seed_of(season).read_bytes()
    assert json.loads(first)["previous"] is None
    assert refit(18, "--out", out) == 0
    assert seed_of(season).read_bytes() == first
    assert not path_of(season, 18).exists()


def test_the_seed_neither_blocks_nor_stands_in_for_the_refit(season):
    put(seed_of(season), document(18))
    assert lookup(season / "data" / "raw", 18).source == "seed"
    assert refit(18) == 0
    assert lookup(season / "data" / "raw", 18).source == "own"


def test_a_decided_gameweek_refuses_but_out_still_writes(season, tmp_path, capsys):
    before = json.dumps(document(17))
    put(path_of(season, 17), before)
    assert refit(17) == 1
    err = capsys.readouterr().err
    assert err.startswith("error: ") and "gw17 is decided" in err and err.count("\n") == 1
    assert path_of(season, 17).read_text() == before
    assert refit(17, "--out", str(tmp_path / "x.json")) == 0


def test_the_first_gameweek_refuses(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    assert refit(1) == 1
    assert "no gameweek before gw1" in capsys.readouterr().err


def test_a_malformed_earlier_set_fails_the_refit_and_writes_nothing(season, capsys):
    put(seed_of(season), "{")
    assert refit(18) == 1
    err = capsys.readouterr().err
    assert "week-weights-seed.json" in err and err.count("\n") == 1
    assert not path_of(season, 18).exists()


def test_unreadable_live_stats_fail_in_one_line(season, capsys):
    (season / "data" / "raw" / "gw6" / "event-live-e5.json").write_text('{"elements": [{}]}')
    assert refit(18) == 1
    err = capsys.readouterr().err
    assert "event-live-e5.json" in err and err.count("\n") == 1
    assert not path_of(season, 18).exists()


def test_a_fit_the_collector_has_given_up_on_writes_nothing(season, monkeypatch, capsys):
    monkeypatch.setattr(module, "MAX_SECONDS", -1.0)
    assert refit(18) == 1
    assert "nothing was written" in capsys.readouterr().err
    assert not path_of(season, 18).exists()


def test_forecasts_are_the_decided_ones(season):
    assert refit(18) == 0
    expected = path_of(season, 18).read_bytes()
    changed = season / "data" / "analysis" / "gw9" / "players-MID.json"
    decided = changed.read_text()
    changed.write_text(json.dumps([prediction_row(id=2, ep_gw=[9.0] * 6)]))
    assert refit(18) == 0
    assert path_of(season, 18).read_bytes() == expected

    changed.write_text(decided)
    analysis, decisions = season / "data" / "analysis", season / "data" / "decisions"
    write_lock(analysis / "gw9", decisions / "gw9" / "predictions.lock.json", 9,
               deadline=DEADLINE, now=before_deadline)
    assert decided_forecasts(analysis, decisions, 9)[1].startswith("lock ")
    changed.write_text("[]")
    assert decided_forecasts(analysis, decisions, 9)[1].startswith("commit ")


def test_a_lock_that_names_other_files_refuses(season, capsys):
    analysis, decisions = season / "data" / "analysis", season / "data" / "decisions"
    changed = analysis / "gw9" / "players-MID.json"
    decided = changed.read_text()
    changed.write_text(json.dumps([prediction_row(id=2)]))
    write_lock(analysis / "gw9", decisions / "gw9" / "predictions.lock.json", 9,
               deadline=DEADLINE, now=before_deadline)
    changed.write_text(decided)
    assert refit(18) == 1
    err = capsys.readouterr().err
    assert "gw9" in err and "neither" in err
    assert not path_of(season, 18).exists()


def test_a_gameweek_never_decided_is_left_out(season, results17, capsys):
    save_results(season, 18, results17)
    assert refit(19) == 0
    saved = json.loads(path_of(season, 19).read_text())
    assert saved["forecasts"]["18"] == "none: the gameweek has no decision"
    assert saved["target_rounds"][0] == list(range(1, 17))
    assert saved["target_rounds"][1][-1] == 18
    assert "forecasts of gw18" in capsys.readouterr().out


# ---------------------------------------------------------------- the lookup


def test_the_lookup_takes_the_own_set_then_the_latest_earlier_then_the_seed(tmp_path):
    raw = tmp_path / "data" / "raw"
    assert lookup(raw, 18).values == EQUAL_WEIGHTS
    assert lookup(raw, 18).text() == "no saved weights"

    put(seed_of(tmp_path), document(18))
    assert lookup(raw, 17).source == "none"
    assert (lookup(raw, 18).values, lookup(raw, 18).text()) == (
        SET_A, "from the seed fitted on rounds 1-3 (no refit saved for GW18)")
    assert lookup(raw, 19).source == "seed"

    put(path_of(tmp_path, 18), document(18, SET_B))
    assert (lookup(raw, 18).values, lookup(raw, 18).text()) == (
        SET_B, "fitted on rounds 1-3 for GW18")
    assert (lookup(raw, 19).values, lookup(raw, 19).text()) == (
        SET_B, "carried from GW18 (no refit saved for GW19)")
    put(path_of(tmp_path, 20), document(20))
    assert lookup(raw, 19).values == SET_B
    assert lookup(raw, 25).fitted_for == 20
    assert lookup(raw, 17).source == "none"


@pytest.mark.parametrize("content,problem", [
    ("{", "JSON"),
    ("[]", "valid"),
    (document(18, (1.2,) * 5), "sum to 6"),
    (document(18, (0.0, 2.0, 1.0, 1.0, 1.0, 1.0)), "positive"),
    (document(18, (1.2,) * 6), "sum to 6"),
    (json.dumps(document(18)).replace("1.1", "NaN"), "week weights|finite"),
    (json.dumps(document(18)).replace("1.1", "Infinity"), "week weights|finite"),
    (document(17), "gw17, not gw18"),
    (document(18, schema_version=2), "schema_version 2"),
    (document(18, extra=1), "extra"),
    (json.dumps(document(18, slopes=[0.5] * 6)).replace("0.5", "NaN", 1), "finite"),
    (json.dumps(document(18, slopes=[0.5] * 6)).replace("0.5", "Infinity", 1), "finite"),
    (document(18, target_rounds=[[16, 17, 18]] * 6), "before gw18"),
])
def test_a_malformed_file_refuses_and_names_itself(tmp_path, content, problem):
    put(path_of(tmp_path, 18), content)
    with pytest.raises(ValueError, match=problem) as caught:
        lookup(tmp_path / "data" / "raw", 18)
    assert "gw18/week-weights.json" in str(caught.value)
    with pytest.raises(ValueError, match="gw18/week-weights.json"):
        lookup(tmp_path / "data" / "raw", 19)


def test_a_malformed_seed_refuses_only_when_reached(tmp_path):
    raw = tmp_path / "data" / "raw"
    put(seed_of(tmp_path), "{")
    with pytest.raises(ValueError, match="week-weights-seed.json"):
        lookup(raw, 18)
    put(path_of(tmp_path, 18), document(18))
    assert lookup(raw, 18).source == "own"


# ------------------------------------------------------------- the readers


def lines(capsys):
    return capsys.readouterr().out.splitlines()


def test_objective_uses_the_same_set_on_the_weekly_and_the_late_folder(  # noqa: F811
        repo, capsys):
    put(path_of(repo, GW), document(GW))
    late = repo / "data" / "late" / "analysis"
    shutil.copytree(repo / "data" / "analysis" / f"gw{GW}", late / f"gw{GW}")
    (late / f"gw{GW}" / "week-weights.json").unlink()
    run()
    weekly = lines(capsys)
    run("--analysis-root", str(late))
    assert lines(capsys)[1] == weekly[1]
    assert weekly[1].startswith(f"week weights: GW{GW} 1.100, ")
    assert f"fitted on rounds 1-2 for GW{GW}" in weekly[1]
    store = SnapshotStore(repo / "data" / "raw")
    for root in (repo / "data" / "analysis", late):
        views = load_views(store, root, GW)
        assert {row.week_weights for view in views for row in view.values()} == {SET_A}
        assert load_band_low(store, root, GW).week_weights == SET_A


def test_one_gameweek_readings_and_the_kill_switch(repo, monkeypatch, capsys):  # noqa: F811
    run("--format", "json")
    before = json.loads(capsys.readouterr().out)
    run()
    assert lines(capsys)[1] == "week weights: equal (no saved weights)"
    put(path_of(repo, GW - 1), document(GW - 1, SET_B))
    run("--format", "json")
    weighed = json.loads(capsys.readouterr().out)
    assert weighed["week_weights_from"] == {"source": "carried", "fitted_for": GW - 1,
                                            "rounds": [1]}
    for reading in ("xi", "captain_band_low", "bench", "dead_bench", "chips", "chip_window"):
        assert weighed[reading] == before[reading]
    assert list(weighed["week_weights"].values()) == list(SET_B)

    monkeypatch.setattr(objective_module, "HORIZON_WEIGHTS", EQUAL_WEIGHTS)
    run("--format", "json")
    off = json.loads(capsys.readouterr().out)
    assert off.pop("week_weights_from")["source"] == "setting"
    before.pop("week_weights_from")
    assert off == before


def test_every_gameweek_before_the_first_saved_set_reads_equal():
    for gw in range(1, 18):
        assert lookup(REPO_DATA / "raw", gw).source == "none"
