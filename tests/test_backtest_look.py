"""`fpl backtest` and the rounds it may read: results of rounds no look has
released never reach a changed model, whichever flag names the change, and a
look judges the manifest once — over a synthetic world of rounds 3 to 19."""

from __future__ import annotations

import json
import random
from datetime import timedelta
from pathlib import Path

import pytest

from fpl import backtest, gate_rules, gates
from fpl.__main__ import main
from fpl.ep import DEFAULT_CONFIG
from fpl.store import SnapshotStore
from tests.factories import (
    bootstrap_payload,
    element_summary_payload,
    event_live_payload,
    event_payload,
    fixture_payload,
    live_element_payload,
    match_record_payload,
    player_payload,
    priors_doc,
    team_payload,
)
from tests.test_backtest_cli import _deadline, _write_json

CLUBS = ("AAA", "BBB", "CCC", "DDD")
FIXTURES = ((1, 2), (3, 4))
MID, DEF = (1, 2, 3, 4), (5, 6, 7, 8)
ROUNDS = range(3, 20)
CANDIDATE = {"basis": "prior", "scored_from": 3, "fresh_from": 16}


def _club(pid: int) -> int:
    return (pid - 1) % 4 + 1


def _seed_round(raw: Path, analysis: Path, gw: int, points: random.Random) -> None:
    store = SnapshotStore(raw, now=lambda: _deadline(gw) - timedelta(hours=16))
    players = [player_payload(id=pid, web_name=f"P{pid}", team=_club(pid),
                              element_type=3 if pid in MID else 2) for pid in MID + DEF]
    events = [event_payload(id=r, name=f"Gameweek {r}", deadline_time=_deadline(r).isoformat(),
                            is_next=r == gw, finished=r < gw, data_checked=r < gw)
              for r in range(1, gw + 2)]
    store.save(gw, "bootstrap", bootstrap_payload(
        elements=players, events=events,
        teams=[team_payload(id=i, name=c, short_name=c) for i, c in enumerate(CLUBS, 1)]),
        "seed://test")
    store.save(gw, "fixtures", [
        fixture_payload(id=2 * r + k, event=r, finished=r < gw, team_h=home, team_a=away,
                        kickoff_time=_deadline(r).isoformat())
        for r in range(1, gw + 6) for k, (home, away) in enumerate(FIXTURES)], "seed://test")
    for pid in MID + DEF:
        pair = (_club(pid) - 1) // 2
        store.save(gw, f"players/summary-{pid}", element_summary_payload(history=[
            match_record_payload(fixture=2 * r + pair, round=r, minutes=90,
                                 was_home=_club(pid) % 2 == 1,
                                 expected_goals=f"{0.1 * (pid + r % 3):.2f}")
            for r in range(1, gw)]), "seed://test")
    _write_json(analysis / f"gw{gw}" / "fixtures.json", {
        "schema_version": 1, "gw": gw, "base_lambda": {"home": 1.54, "away": 1.33},
        "ratings": {c: {"att": 1.0, "defw": 1.0} for c in CLUBS},
        "fixtures": [{"club": CLUBS[a - 1], "gw": g, "opp": CLUBS[b - 1], "venue": venue,
                      "lambda_att": 1.5, "lambda_def": 1.0, "p_cs": 0.3}
                     for g in range(gw, gw + 6) for home, away in FIXTURES
                     for a, b, venue in ((home, away, "H"), (away, home, "A"))]})
    for position, ids in (("GKP", ()), ("DEF", DEF), ("MID", MID), ("FWD", ())):
        _write_json(analysis / f"gw{gw}" / f"inputs-{position}.json", {
            "schema_version": 1, "gw": gw, "position": position,
            "players": [{"id": pid, "name": f"P{pid}", "p_start": 0.9, "uncertainty": "LOW",
                         "notes": "starter"} for pid in ids]})
    after = SnapshotStore(raw, now=lambda: _deadline(gw) + timedelta(days=3))
    after.save(gw + 1, f"event-live-e{gw}", event_live_payload(
        [live_element_payload(pid, total_points=points.randint(0, 9)) for pid in MID + DEF]),
        "seed://test")
    meta = raw / f"gw{gw + 1}" / ".meta" / f"event-live-e{gw}.json"
    _write_json(meta, {**json.loads(meta.read_text()), "final": True})


@pytest.fixture(scope="module")
def season(tmp_path_factory) -> tuple[Path, Path]:
    root = tmp_path_factory.mktemp("season")
    raw, analysis = root / "raw", root / "analysis"
    points = random.Random(1)
    for gw in ROUNDS:
        _seed_round(raw, analysis, gw, points)
    for r in (1, 2):
        SnapshotStore(raw, now=lambda: _deadline(3) - timedelta(days=1)).save(
            r + 1, f"event-live-e{r}", event_live_payload([]), "seed://test")
    _write_json(analysis / "club-priors.json",
                priors_doc({c: (1.0, 1.0, c == "DDD") for c in CLUBS}))
    return raw, analysis


@pytest.fixture
def root(tmp_path) -> Path:
    path = tmp_path / "gates"
    path.mkdir()
    return path


def _run(season, root: Path, *extra: str, rounds: str = "3-18", gw: str = "19") -> int:
    raw, analysis = season
    return main(["--data-root", str(raw), "backtest", "--gw", gw, "--rounds", rounds,
                 "--analysis-root", str(analysis), "--retro-root", str(root / "retro"),
                 "--gates-root", str(root), "--history-from", "summaries", *extra])


def _entry(name: str, *argv: str, kind: str = "model", **plan) -> dict:
    return {"name": name, "kind": kind, "argv": list(argv), **plan}


def _manifest(root: Path, *entries: dict) -> tuple[str, ...]:
    path = root / gates.MANIFEST
    path.write_text("\n".join(
        "[[gate]]\n" + "".join(f"{key} = {json.dumps(value)}\n" for key, value in entry.items())
        for entry in (_entry("baseline"), *entries)), encoding="utf-8")
    return "--manifest", str(path), "--record-all"


def _record(root: Path, name: str) -> dict:
    return json.loads((root / f"{name}.json").read_text(encoding="utf-8"))


def _force_verdicts(monkeypatch, *verdicts: str) -> list[dict]:
    """The rules' real figures under a chosen verdict, one per call."""
    real, calls, left = gate_rules.judge, [], list(verdicts)

    def judge(panel, variant, **terms):
        calls.append(terms)
        result = real(panel, variant, **terms)
        verdict = left.pop(0)
        return gate_rules.Judgment(**{
            **vars(result), "verdict": verdict,
            "reasons": () if verdict == "PASS" else ("top 50: ΔMSE +0.1000 > 0",)})

    monkeypatch.setattr(gate_rules, "judge", judge)
    return calls


@pytest.fixture
def no_results(monkeypatch):
    """Fails the test when a round's results are opened."""
    def refuse(*args):
        raise AssertionError("results were read")
    monkeypatch.setattr(backtest, "_load_final_actuals", refuse)


# --- rounds no look has released ----------------------------------------------


@pytest.mark.parametrize("rounds", ["16-18", "3-18", "15-16"])
@pytest.mark.parametrize("argv", [
    ["--set", "blend_k=300"],
    ["--sweep", "blend_k=300,450"],
    ["--inputs-policy", "drop_promoted"],
    ["--rerate-fixtures"],
    ["--rerate-fixtures", "--set", "club_half_life_matches=2"],
    ["--no-drift-check"],
], ids=" ".join)
def test_no_change_reaches_the_results_of_an_unreleased_round(season, root, capsys, no_results,
                                                              argv, rounds):
    assert _run(season, root, *argv, "--detail", rounds=rounds) == 0
    out = capsys.readouterr().out
    assert "no results read: round(s) 16" in out
    assert "until the look after round 18" in out
    for word in ("MSE", "MAE", "bias", "PASS", "FAIL"):
        assert word not in out


def test_the_rounds_are_withheld_with_the_season_store_too(root):
    from fpl.__main__ import build_parser

    args = build_parser().parse_args([
        "backtest", "--gw", "19", "--rounds", "16-18", "--set", "blend_k=300",
        "--gates-root", str(root)])
    assert args.history_from == "store"
    assert backtest._withheld(args, [16, 17, 18], None, {"blend_k"}, DEFAULT_CONFIG)


def test_choosing_by_results_is_refused_on_unreleased_rounds(season, root, capsys, no_results):
    assert _run(season, root, "--sweep", "blend_k=300,450", "--cv") == 1
    assert "--cv picks a value by results, but round(s) 16, 17, 18" in capsys.readouterr().err


def test_the_check_without_results_says_how_much_a_change_moves(season, root, capsys, tmp_path,
                                                                no_results):
    out = tmp_path / "check.json"
    assert _run(season, root, "--set", "blend_k=300", "--out", str(out)) == 0
    [line] = [x for x in capsys.readouterr().out.splitlines() if x.startswith("blend_k=300: ")]
    document = json.loads(out.read_text())
    [change] = document["changes"]
    assert document["results_read"] is False
    assert change["lines"] == change["top_lines"] == 128
    assert 0 < change["lines_changed"] <= 128
    assert change["mean_absolute_change"] > 0
    assert f"changes {change['lines_changed']} of 128 predictions" in line


def test_the_unchanged_model_may_be_scored_on_any_round(season, root, capsys):
    assert _run(season, root, rounds="16-18") == 0
    assert "MAE" in capsys.readouterr().out


def test_a_candidate_is_not_scored_even_on_spent_rounds_before_its_verdict(season, root, capsys,
                                                                           no_results):
    _manifest(root, _entry("k", "--set", "blend_k=300", **CANDIDATE))
    for argv in (["--set", "blend_k=300"], ["--set", "blend_k=310"],
                 ["--sweep", "blend_k=300,450"], ["--set", "blend_floor=0.3", "--set",
                                                  "blend_k=300"]):
        assert _run(season, root, *argv, rounds="3-15") == 0
        assert ("no results read: blend_k (candidate k) awaits its first verdict"
                in capsys.readouterr().out)


def test_other_settings_are_free_on_spent_rounds(season, root, capsys):
    _manifest(root, _entry("k", "--set", "blend_k=300", **CANDIDATE))
    assert _run(season, root, "--set", "blend_floor=0.3", rounds="3-15") == 0
    assert "ΔMSE " in capsys.readouterr().out


# --- the look -----------------------------------------------------------------


def test_a_look_judges_the_manifest_and_releases_its_rounds(season, root, capsys, monkeypatch):
    calls = _force_verdicts(monkeypatch, "PASS", "NOT SHOWN", "PASS")
    run_all = _manifest(
        root,
        _entry("k", "--set", "blend_k=300", **CANDIDATE),
        _entry("floor", "--set", "blend_floor=0.9", **{**CANDIDATE, "basis": "grid"}),
        _entry("shown", "--set", "half_life_matches=none", kind="info", label="why"),
        _entry("p4", kind="calibration"),
        _entry("old", "--sweep", "finishing_k=none,5", retired="settled"))
    assert _run(season, root, *run_all) == 0
    capsys.readouterr()

    k, floor, combined = (_record(root, name) for name in ("k-gw18", "floor-gw18", "combined"))
    assert k["rules"] == gate_rules.identity()
    assert (k["verdict"], k["look"], k["attempt"], k["level"], k["basis"]) == (
        "PASS", 18, 1, 0.05, "prior")
    assert k["scored_rounds"] == list(range(3, 19)) and k["fresh_rounds"] == [16, 17, 18]
    assert k["ship_value"] == {"blend_k": 300.0}
    assert (floor["verdict"], floor["level"]) == ("NOT SHOWN", 0.025)
    assert floor["baseline_config"]["blend_k"] == 300.0
    assert _record(root, "shown-gw18")["verdict"] is None
    assert _record(root, "shown-gw18")["reasons"] == ["why"]
    assert set(_record(root, "p4-gw18")["comparison"]) == {"p4"}
    assert not (root / "old-gw18.json").exists()
    assert (combined["look"], combined["ship_value"]) == (18, {"blend_k": 300.0})
    assert combined["shipped_config"]["blend_floor"] == DEFAULT_CONFIG.blend_floor
    assert set(combined["entries"]) == {"k", "floor"}
    assert [c["level"] for c in calls] == [0.05, 0.025, 0.05]

    before = {path: path.read_bytes() for path in root.glob("*.json")}
    assert _run(season, root, *run_all) == 1
    assert "the look after round 18 is taken" in capsys.readouterr().err
    assert {path: path.read_bytes() for path in root.glob("*.json")} == before

    assert _run(season, root, "--set", "blend_k=450", rounds="16-18") == 0
    assert "ΔMSE " in capsys.readouterr().out
    assert _run(season, root, "--set", "blend_k=450", rounds="16-19", gw="20") == 0
    assert "round(s) 19 are not released until the look after round 26" in capsys.readouterr().out


def test_an_unchanged_setting_fails_a_look_on_the_real_rules(season, root, capsys):
    run_all = _manifest(root, _entry("same", "--set", f"blend_k={DEFAULT_CONFIG.blend_k:g}",
                                     **CANDIDATE))
    assert _run(season, root, *run_all) == 0
    record = _record(root, "same-gw18")
    assert record["verdict"] == "FAIL"
    assert record["comparison"]["reading"]["all_players"]["mean"] == 0
    assert _record(root, "combined")["ship_value"] == {}


@pytest.mark.parametrize("rounds", ["3-15", "3-17", "16-18", "3-19"])
def test_a_verdict_run_takes_the_looks_rounds_only(season, root, capsys, no_results, rounds):
    run_all = _manifest(root, _entry("k", "--set", "blend_k=300", **CANDIDATE))
    assert _run(season, root, *run_all, rounds=rounds, gw="20") == 1
    assert "the look after round 18, over --rounds 3-18" in capsys.readouterr().err
    assert list(root.glob("*.json")) == []


def test_a_look_waits_for_the_final_results_of_its_last_round(season, root, capsys, tmp_path):
    import shutil

    raw = tmp_path / "raw"
    shutil.copytree(season[0], raw)
    (raw / "gw19" / "event-live-e18.json").unlink()
    run_all = _manifest(root, _entry("k", "--set", "blend_k=300", **CANDIDATE))
    assert _run((raw, season[1]), root, *run_all) == 1
    assert list(root.glob("*.json")) == []


def test_a_look_that_stopped_halfway_goes_on_from_its_records(season, root, capsys, monkeypatch):
    run_all = _manifest(root, _entry("k", "--set", "blend_k=300", **CANDIDATE))
    _force_verdicts(monkeypatch, "PASS", "PASS", "PASS")
    assert _run(season, root, *run_all) == 0
    first = (root / "k-gw18.json").read_bytes()
    (root / "combined.json").unlink()
    assert _run(season, root, *run_all) == 0
    assert "k-gw18: record exists" in capsys.readouterr().out
    assert (root / "k-gw18.json").read_bytes() == first
    assert _record(root, "combined")["ship_value"] == {"blend_k": 300.0}

    (root / "combined.json").unlink()
    _manifest(root, _entry("k", "--set", "blend_k=301", **CANDIDATE))
    assert _run(season, root, *run_all) == 1
    assert "needs a new name" in capsys.readouterr().err


def test_a_pass_that_fails_with_the_others_is_dropped(season, root, monkeypatch):
    _force_verdicts(monkeypatch, "PASS", "PASS", "FAIL", "PASS")
    run_all = _manifest(root, _entry("k", "--set", "blend_k=300", **CANDIDATE),
                        _entry("floor", "--set", "blend_floor=0.9", **CANDIDATE))
    assert _run(season, root, *run_all) == 0
    combined = _record(root, "combined")
    assert combined["reverted"] == ["floor"]
    assert combined["ship_value"] == {"blend_k": 300.0}


def test_an_old_record_neither_blocks_nor_feeds_a_look(season, root, monkeypatch):
    """The same names under the old rules: the files stay as they are and the
    old pass ships nothing."""
    from tests.test_gates_cli import PASSING

    old = {**PASSING, "name": "k", "argv": ["--set", "blend_k=450"]}
    (root / "k.json").write_text(json.dumps(old), encoding="utf-8")
    kept = (root / "k.json").read_bytes()
    _force_verdicts(monkeypatch, "FAIL")
    run_all = _manifest(root, _entry("k", "--set", "blend_k=300", **CANDIDATE))
    assert _run(season, root, *run_all) == 0
    assert (root / "k.json").read_bytes() == kept
    assert _record(root, "combined")["ship_value"] == {}


def test_a_club_half_life_candidate_is_rated_again_on_both_sides(season, root, monkeypatch):
    _force_verdicts(monkeypatch, "PASS", "PASS")
    run_all = _manifest(root, _entry("club", "--rerate-fixtures", "--set",
                                     "club_half_life_matches=2", **CANDIDATE))
    assert _run(season, root, *run_all) == 0
    assert _record(root, "baseline-gw18")["data"]["fixtures"] == "saved"
    for name in ("club-gw18", "combined"):
        assert _record(root, name)["data"]["fixtures"] == "re-rated"


@pytest.mark.parametrize("entry, message", [
    (_entry("x", "--sweep", "blend_k=300,450", **CANDIDATE), "takes --set"),
    (_entry("x", "--inputs-policy", "drop_promoted", **CANDIDATE), "takes --set"),
    (_entry("x", **CANDIDATE), "no --set"),
    (_entry("x", "--set", "club_half_life_matches=5", **CANDIDATE), "--rerate-fixtures"),
    (_entry("x", "--set", "blend_k=300", kind="calibration"), "no arguments"),
])
def test_a_look_refuses_an_entry_it_cannot_judge(season, root, capsys, no_results, entry,
                                                 message):
    assert _run(season, root, *_manifest(root, entry)) == 1
    err = capsys.readouterr().err
    assert "manifest entry x" in err and message in err


def test_a_look_takes_its_changes_from_the_manifest_and_its_files_as_decided(season, root, capsys):
    run_all = _manifest(root)
    assert _run(season, root, *run_all, "--set", "blend_k=300", "--rerate-fixtures",
                "--no-drift-check") == 1
    assert "drop --set, --rerate-fixtures, --no-drift-check" in capsys.readouterr().err
