"""`fpl backtest` and the rounds it may read: results of rounds no look has
released never reach a changed model, whichever flag names the change, and a
look judges the manifest once — over a synthetic world of rounds 3 to 19."""

from __future__ import annotations

import json
import random
import shutil
import signal
import subprocess
import sys
from dataclasses import asdict, replace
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
from tests.gitrepo import _git, init_repo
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
    for gw in ROUNDS:
        final = root / "decisions" / f"gw{gw}" / "final.md"
        final.parent.mkdir(parents=True)
        final.write_text("# Final\n", encoding="utf-8")
    init_repo(root)
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "decisions")
    return raw, analysis


@pytest.fixture
def own_season(season, tmp_path) -> tuple[Path, Path]:
    """The season with its repository, free to change."""
    copy = tmp_path / "season"
    shutil.copytree(season[0].parent, copy)
    return copy / "raw", copy / "analysis"


@pytest.fixture
def root(tmp_path) -> Path:
    path = tmp_path / "gates"
    path.mkdir()
    return path


def _run(season, root: Path, *extra: str, rounds: str = "3-18", gw: str = "19") -> int:
    raw, analysis = season
    return main(["--data-root", str(raw), "backtest", "--gw", gw, "--rounds", rounds,
                 "--analysis-root", str(analysis), "--retro-root", str(root / "retro"),
                 "--decisions-root", str(raw.parent / "decisions"),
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
    assert backtest._withheld(Path("data/raw"), args, [16, 17, 18], [root], {"blend_k"},
                              DEFAULT_CONFIG)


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


def test_a_setting_that_changes_nothing_fails_a_look_on_the_real_rules(season, root, capsys):
    """The season has no goalkeepers, so no saves to adjust."""
    run_all = _manifest(root, _entry("same", "--set", "opponent_adjust_saves=true",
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


def test_a_look_waits_for_the_final_results_of_its_last_round(own_season, root, capsys):
    (own_season[0] / "gw19" / "event-live-e18.json").unlink()
    run_all = _manifest(root, _entry("k", "--set", "blend_k=300", **CANDIDATE))
    assert _run(own_season, root, *run_all) == 1
    err = capsys.readouterr().err
    assert "no actuals for round 18" in err and "fpl event-live --gw 19 --round 18" in err
    assert _files(root) == {root / gates.MANIFEST}


def _files(root: Path) -> set[Path]:
    return {path for path in root.rglob("*") if path.is_file()}


def _content(root: Path) -> dict[str, dict]:
    out = {}
    for path in root.glob("*.json"):
        document = json.loads(path.read_text(encoding="utf-8"))
        for key in ("recorded_at", "code"):
            del document[key]
        del document["data"]["retro_root"]
        out[path.name] = document
    return out


# The look's own command, killed with SIGKILL while it writes: `at` counts the
# writes, and `half` stops within one rather than before its last step.
_KILLED = """
import os, signal, sys
from fpl import gates
from fpl.__main__ import main
at, half, argv = int(sys.argv[1]), sys.argv[2] == "half", sys.argv[3:]
count, replace, fsync = 0, os.replace, os.fsync
def die():
    os.kill(os.getpid(), signal.SIGKILL)
def counted_fsync(fd):
    global count
    count += 1
    if count == at and half:
        os.ftruncate(fd, 200)
        die()
    fsync(fd)
def counted_replace(a, b):
    if count == at:
        die()
    replace(a, b)
os.fsync, os.replace = counted_fsync, counted_replace
main(argv)
"""


def test_a_look_killed_at_any_write_goes_on_to_the_same_records(season, root, capsys, tmp_path):
    """Writes in order: the opening, the baseline, two candidates, the archive
    copy of the combined record before it, the new combined record."""
    raw, analysis = season
    entries = (_entry("k", "--set", "blend_k=300", **CANDIDATE),
               _entry("floor", "--set", "blend_floor=0.9", **CANDIDATE))
    before = json.dumps({**_old_combined(), "reverted": ["earlier"]})

    def prepared(name: str) -> tuple[Path, tuple[str, ...]]:
        place = tmp_path / name
        place.mkdir()
        (place / "combined.json").write_text(before, encoding="utf-8")
        return place, _manifest(place, *entries)

    clean, run_all = prepared("clean")
    assert _run(season, clean, *run_all) == 0
    wanted = _content(clean)
    for at, how in ((1, "half"), (2, "half"), (3, "whole"), (4, "half"), (5, "whole"),
                    (6, "half"), (6, "whole")):
        place, run_all = prepared(f"killed-{at}-{how}")
        argv = ["--data-root", str(raw), "backtest", "--gw", "19", "--rounds", "3-18",
                "--analysis-root", str(analysis), "--retro-root", str(place / "retro"),
                "--decisions-root", str(raw.parent / "decisions"), "--gates-root", str(place),
                "--history-from", "summaries", *run_all]
        killed = subprocess.run([sys.executable, "-c", _KILLED, str(at), how, *argv],
                                capture_output=True, cwd=Path(gates.__file__).parent.parent)
        assert killed.returncode == -signal.SIGKILL, (at, how, killed.stderr)
        assert gates.last_look(place) is None
        assert _run(season, place, *run_all) == 0, (at, how, capsys.readouterr().err)
        assert _content(place) == wanted, (at, how)
        [archived] = (place / "archive").glob("combined.*.json")
        assert archived.read_text(encoding="utf-8") == before


def _old_combined() -> dict:
    from tests.test_gates_cli import _record as old_record

    return old_record("combined", kind="combined", ship={}, reverted=[],
                      shipped_config=asdict(DEFAULT_CONFIG))


def _stopped(season, root: Path, *entries: dict) -> tuple[str, ...]:
    """A look stopped after its last candidate, with their results printed."""
    run_all = _manifest(root, *entries)
    assert _run(season, root, *run_all) == 0
    (root / "combined.json").unlink()
    return run_all


STOPPED = (_entry("k", "--set", "blend_k=300", **CANDIDATE),
           _entry("floor", "--set", "blend_floor=0.9", **CANDIDATE))


@pytest.mark.parametrize("changed", [
    [STOPPED[0], {**STOPPED[1], "retired": "looked bad"}],
    [STOPPED[0]],
    [*STOPPED, _entry("new", "--set", "blend_floor=0.6", **CANDIDATE)],
    [STOPPED[0], {**STOPPED[1], "basis": "grid"}],
    [STOPPED[0], {**STOPPED[1], "argv": ["--set", "blend_floor=0.8"]}],
], ids=["retired", "gone", "added", "basis", "value"])
def test_a_stopped_look_refuses_a_changed_manifest(season, root, capsys, changed):
    _stopped(season, root, *STOPPED)
    before = {path: path.read_bytes() for path in _files(root)}
    capsys.readouterr()
    run_all = _manifest(root, *changed)
    assert _run(season, root, *run_all) == 1
    assert "opened and stopped, and entries" in capsys.readouterr().err
    assert {p: p.read_bytes() for p in _files(root) if p.name != gates.MANIFEST} == {
        p: b for p, b in before.items() if p.name != gates.MANIFEST}


def test_a_stopped_look_refuses_other_overrides_code_or_results(own_season, root, capsys,
                                                                monkeypatch):
    run_all = _stopped(own_season, root, STOPPED[0])
    overrides = root / gates.OVERRIDES
    overrides.write_text('[[override]]\nfield = "blend_floor"\nvalue = 0.25\n'
                         'date = 2026-12-02\nreason = "r"\n', encoding="utf-8")
    assert _run(own_season, root, *run_all) == 1
    assert "baseline_config, overrides changed since" in capsys.readouterr().err
    overrides.unlink()

    with monkeypatch.context() as patch:
        patch.setattr(backtest, "_verdict_code", lambda: {"ep.py": "other"})
        assert _run(own_season, root, *run_all) == 1
    assert "and code changed since" in capsys.readouterr().err

    results = own_season[0] / "gw19" / "event-live-e18.json"
    kept = results.read_text(encoding="utf-8")
    results.write_text(kept + "\n", encoding="utf-8")
    assert _run(own_season, root, *run_all) == 1
    assert "and results changed since" in capsys.readouterr().err
    results.write_text(kept, encoding="utf-8")
    assert _run(own_season, root, *run_all) == 0
    assert "goes on from where it stopped" in capsys.readouterr().out


def test_a_stopped_look_still_hides_its_candidates_settings(season, root, capsys):
    _stopped(season, root, *STOPPED)
    _manifest(root, STOPPED[0])
    capsys.readouterr()
    for setting, name in (("blend_floor=0.8", "floor"), ("blend_k=310", "k")):
        assert _run(season, root, "--set", setting, rounds="3-15") == 0
        assert f"(candidate {name}) awaits its first verdict" in capsys.readouterr().out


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


# --- what counts as the unchanged model ---------------------------------------


def _edit_inputs(analysis: Path) -> None:
    for gw in (16, 17, 18):
        path = analysis / f"gw{gw}" / "inputs-MID.json"
        document = json.loads(path.read_text(encoding="utf-8"))
        for player in document["players"]:
            player["p_start"] = 0.4
        path.write_text(json.dumps(document), encoding="utf-8")


def _no_results(out: str) -> bool:
    return "no results read" in out and "MAE" not in out and "bias" not in out


def test_inputs_outside_git_are_not_scored_on_unreleased_rounds(season, root, tmp_path, capsys,
                                                                no_results):
    analysis = tmp_path / "other"
    shutil.copytree(season[1], analysis)
    _edit_inputs(analysis)
    assert _run((season[0], analysis), root, rounds="16-18") == 0
    out = capsys.readouterr().out
    assert _no_results(out) and "not inside a git repository" in out


def test_inputs_git_has_never_seen_are_not_scored_on_unreleased_rounds(own_season, root, capsys,
                                                                       no_results):
    """Git reports no difference for an untracked copy inside the repository."""
    raw, analysis = own_season
    copy = analysis.parent / "copy"
    shutil.copytree(analysis, copy)
    _edit_inputs(copy)
    assert _run((raw, copy), root, rounds="16-18") == 0
    out = capsys.readouterr().out
    assert _no_results(out) and "does not hold copy/gw16/inputs-GKP.json" in out


def test_a_round_with_no_decision_commit_is_not_scored_before_its_look(own_season, root, capsys,
                                                                       no_results):
    repo = own_season[0].parent
    shutil.rmtree(repo / ".git")
    init_repo(repo)
    _git(repo, "add", "raw", "analysis")
    _git(repo, "commit", "-q", "-m", "no decision")
    assert _run(own_season, root, rounds="16-18") == 0
    out = capsys.readouterr().out
    assert _no_results(out) and "gw16 has no decision commit" in out


def test_a_look_refuses_inputs_it_cannot_check(season, root, tmp_path, capsys):
    analysis = tmp_path / "other"
    shutil.copytree(season[1], analysis)
    run_all = _manifest(root, _entry("k", "--set", "blend_k=300", **CANDIDATE))
    assert _run((season[0], analysis), root, *run_all) == 1
    captured = capsys.readouterr()
    assert "a look judges the decided inputs only" in captured.err
    assert "MAE" not in captured.out and _files(root) == {root / gates.MANIFEST}


def test_a_model_the_records_do_not_name_is_not_the_unchanged_one(season, root, capsys,
                                                                  monkeypatch, no_results):
    monkeypatch.setattr(backtest, "DEFAULT_CONFIG", replace(DEFAULT_CONFIG, blend_k=300.0))
    (root / "combined.json").write_text(json.dumps({
        **_old_combined(), "shipped_config": asdict(replace(DEFAULT_CONFIG,
                                                            half_life_matches=None))}))
    (root / gates.OVERRIDES).write_text(
        '[[override]]\nfield = "half_life_matches"\nvalue = 3\ndate = 2026-12-02\n'
        'reason = "r"\n', encoding="utf-8")
    assert _run(season, root, rounds="16-18") == 0
    out = capsys.readouterr().out
    assert _no_results(out) and "is not the one the records in" in out


def test_another_gates_folder_opens_nothing(own_season, root, capsys, no_results):
    raw, _ = own_season
    own = raw.parent / "model" / "gates"
    own.mkdir(parents=True)
    _manifest(own, _entry("k", "--set", "blend_k=300", **CANDIDATE))
    assert _run(own_season, root, "--set", "blend_k=300", rounds="3-15") == 0
    assert "blend_k (candidate k) awaits its first verdict" in capsys.readouterr().out
    (root / "combined.json").write_text(json.dumps(
        {**_old_combined(), "schema_version": 3, "rules": gate_rules.identity(), "look": 18,
         "entries": {}}), encoding="utf-8")
    assert _run(own_season, root, "--set", "blend_floor=0.3", rounds="16-18") == 0
    assert "round(s) 16, 17, 18 are not released" in capsys.readouterr().out
    assert _run(own_season, root, *_manifest(root)) == 1
    assert "are recorded under" in capsys.readouterr().err


def test_a_look_judges_its_own_folders_manifest(season, root, tmp_path, capsys, no_results):
    other = tmp_path / "other"
    other.mkdir()
    _manifest(root)
    assert _run(season, root, *_manifest(other)) == 1
    assert "a look judges" in capsys.readouterr().err


# --- finding a missing file in time -------------------------------------------


def test_the_check_without_results_says_whether_each_round_would_load(own_season, root, capsys,
                                                                      no_results):
    raw, _ = own_season
    (raw / "gw19" / "event-live-e18.json").unlink()
    argv = ("--rerate-fixtures", "--set", "club_half_life_matches=2")
    assert _run(own_season, root, *argv) == 0
    lines = capsys.readouterr().out.splitlines()
    assert "round 17: loads; results final" in lines
    assert ("round 18: loads; results not saved yet, fetch with fpl event-live --gw 19 --round 18"
            in lines)

    (raw / "gw17" / "players" / "summary-1.json").unlink()
    _edit_inputs(own_season[1])
    (own_season[1] / "gw18" / "inputs-DEF.json").unlink()
    assert _run(own_season, root, *argv) == 1
    captured = capsys.readouterr()
    lines = {line.split(":")[0]: line for line in captured.out.splitlines()}
    assert "round 15: loads; results final" in captured.out
    assert "does not load: gw16 inputs differ from decision commit" in lines["round 16"]
    assert "does not load: " in lines["round 17"] and "history" in lines["round 17"]
    assert "does not load: " in lines["round 18"]
    assert "changes" not in captured.out


# --- the wiring between the rules and a verdict -------------------------------


def _sides(change):
    """Rounds 3-18, twelve clubs of six players, and a changed prediction."""
    from tests.test_backtest import _line

    rng = random.Random(4)
    base, variant = [], []
    for r in range(3, 19):
        for i in range(72):
            b = 6 - i * 0.07
            a = round(1.2 * b + 0.4 + rng.gauss(0, 0.5))
            for lines, predicted in ((base, b), (variant, change(a, b, i))):
                lines.append(_line(a - predicted, id=i, round=r, club=f"C{i % 12}", actual=a))
    return base, variant


TERMS = backtest.Terms("model", 0.05, tuple(range(3, 19)), (16, 17, 18))


def test_compare_holds_a_model_change_to_the_level_control():
    base, variant = _sides(lambda a, b, i: 1.2 * b + 0.4)
    judged = backtest.compare(base, variant, terms=TERMS)
    assert judged.judgment.verdict == "FAIL"
    assert [r.split(":")[0] for r in judged.judgment.reasons] == ["level control"]
    level = backtest.compare(base, variant, terms=replace(TERMS, kind="level"))
    assert level.judgment.verdict == "PASS"


def test_compare_clusters_by_round_and_club():
    base, variant = _sides(lambda a, b, i: b + 0.1 * (i % 12 - 5))
    panel = gate_rules.Panel([x.round for x in base], [x.id for x in base],
                             [x.club for x in base], [x.actual for x in base],
                             [x.predicted for x in base])
    by_player = gate_rules.Panel(panel.rounds, panel.ids, panel.ids, panel.actual,
                                 panel.baseline)
    predicted = [x.predicted for x in variant]
    stat = backtest.compare(base, variant, terms=TERMS).reading.all_players
    assert stat.se == pytest.approx(panel.read(predicted, 0.05).all_players.se)
    assert stat.se != pytest.approx(by_player.read(predicted, 0.05).all_players.se)


@pytest.mark.parametrize("verdict, beats", [("PASS", True), ("NOT SHOWN", False),
                                            ("FAIL", False)])
def test_only_a_pass_beats_the_present_model(monkeypatch, verdict, beats):
    _force_verdicts(monkeypatch, verdict)
    base, variant = _sides(lambda a, b, i: (a + b) / 2)
    assert backtest.compare(base, variant, terms=TERMS).beats is beats


def test_a_not_shown_combination_ships_nothing(season, root, monkeypatch):
    _force_verdicts(monkeypatch, "PASS", "NOT SHOWN")
    run_all = _manifest(root, _entry("k", "--set", "blend_k=300", **CANDIDATE))
    assert _run(season, root, *run_all) == 0
    combined = _record(root, "combined")
    assert (combined["ship_value"], combined["reverted"]) == ({}, ["k"])


def test_a_look_rates_both_sides_again_when_a_round_was_saved_at_another_half_life(
        own_season, root, capsys):
    """Every entry, not only the one that asks: here nobody asks."""
    raw, analysis = own_season
    path = analysis / "gw12" / "fixtures.json"
    path.write_text(json.dumps({**json.loads(path.read_text()), "club_half_life_matches": 5}),
                    encoding="utf-8")
    repo = raw.parent
    shutil.rmtree(repo / ".git")
    init_repo(repo)
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "decisions")
    run_all = _manifest(root, _entry("k", "--set", "blend_k=300", **CANDIDATE))
    assert _run(own_season, root, *run_all) == 0
    for name in ("baseline-gw18", "k-gw18", "combined"):
        assert _record(root, name)["data"]["fixtures"] == "re-rated"


def test_a_candidate_after_a_passed_half_life_is_rated_again_too(season, root, monkeypatch):
    _force_verdicts(monkeypatch, "PASS", "FAIL", "PASS")
    run_all = _manifest(root,
                        _entry("club", "--rerate-fixtures", "--set", "club_half_life_matches=2",
                               **CANDIDATE),
                        _entry("k", "--set", "blend_k=300", **CANDIDATE))
    assert _run(season, root, *run_all) == 0
    after = _record(root, "k-gw18")
    assert after["data"]["fixtures"] == "re-rated"
    assert after["baseline_config"]["club_half_life_matches"] == 2


def test_the_check_without_results_reports_a_wrong_entry_in_advance(season, root, capsys,
                                                                    no_results):
    good = _entry("k", "--set", "blend_k=300", **CANDIDATE)
    later = _entry("later", "--set", "blend_floor=0.9", **{**CANDIDATE, "fresh_from": 19})
    _manifest(root, good, later)
    assert _run(season, root, "--rerate-fixtures") == 0
    lines = capsys.readouterr().out.splitlines()
    assert "manifest: the look after round 18 judges k" in lines
    assert "manifest: later: waits for a later look (fresh from round 19)" in lines
    for wrong, why in (({**good, "fresh_from": 17}, "not the first round after a look"),
                       (_entry("bad", "--set", "blend_q=1", **CANDIDATE), "blend_q"),
                       (_entry("twin", "--set", "blend_k=300", **CANDIDATE),
                        "has the settings of k")):
        _manifest(root, *([good] if wrong["name"] != "k" else []), wrong)
        assert _run(season, root, "--rerate-fixtures") == 1
        out = capsys.readouterr().out
        assert "manifest: the look after round 18 would refuse it" in out and why in out


# --- faults around a look ------------------------------------------------------


def test_a_candidates_value_in_the_code_is_a_setting_under_test(season, root, capsys, monkeypatch,
                                                                no_results):
    _manifest(root, *STOPPED)
    (root / "combined.json").write_text(json.dumps(_old_combined()), encoding="utf-8")
    monkeypatch.setattr(backtest, "DEFAULT_CONFIG", replace(DEFAULT_CONFIG, blend_k=300.0))
    assert _run(season, root, rounds="3-15") == 0
    out = capsys.readouterr().out
    assert _no_results(out) and "blend_k (candidate k) awaits its first verdict" in out


def test_a_look_says_how_to_restore_a_bootstrap_refreshed_after_the_decision(own_season, root,
                                                                             capsys):
    """An applied transfer refreshes the week's bootstrap after its commit."""
    raw, _ = own_season
    repo, bootstrap = raw.parent, raw / "gw18" / "bootstrap.json"
    decided = _git(repo, "rev-parse", "HEAD").strip()
    meta = raw / "gw18" / ".meta" / "bootstrap.json"
    kept = bootstrap.read_bytes(), meta.read_bytes()
    bootstrap.write_text(bootstrap.read_text(encoding="utf-8") + " ", encoding="utf-8")
    meta.write_text(meta.read_text(encoding="utf-8") + " ", encoding="utf-8")
    extra = raw / "gw17" / "players" / "summary-99.json"
    extra.write_text("{}", encoding="utf-8")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "transfers applied")
    run_all = _manifest(root, _entry("k", "--set", "blend_k=300", **CANDIDATE))
    command = (f"git checkout {decided[:12]} -- raw/gw18/bootstrap.json "
               "raw/gw18/.meta/bootstrap.json")

    assert _run(own_season, root, "--rerate-fixtures") == 1
    checked = capsys.readouterr().out
    assert _run(own_season, root, *run_all) == 1
    refused = capsys.readouterr().err
    for text in (checked, refused):
        assert command in text and "--no-drift-check" not in text
        assert "move out raw/gw17/players/summary-99.json" in text
    assert _files(root) == {root / gates.MANIFEST}

    extra.unlink()
    subprocess.run(command.split(), cwd=repo, check=True)
    assert (bootstrap.read_bytes(), meta.read_bytes()) == kept
    assert _run(own_season, root, *run_all) == 0


def test_a_look_stopped_before_any_result_can_be_opened_again(season, root, monkeypatch, capsys):
    real = backtest._evaluate

    def fault(scorer, base, fixed, *args, **kwargs):
        if fixed:
            raise ValueError("a fault in the code")
        return real(scorer, base, fixed, *args, **kwargs)

    run_all = _manifest(root, *STOPPED)
    with monkeypatch.context() as patch:
        patch.setattr(backtest, "_evaluate", fault)
        patch.setattr(backtest, "_verdict_code", lambda: {"backtest.py": "faulty"})
        assert _run(season, root, *run_all) == 1
    assert {p.name for p in root.glob("*-gw18.json")} == {"baseline-gw18.json"}
    before = _record(root, "baseline-gw18")
    assert _run(season, root, *run_all) == 0
    opened = json.loads((root / "looks" / "gw18.json").read_text(encoding="utf-8"))
    assert "ep.py" in opened["code"]
    [archived] = (root / "archive").glob("baseline-gw18.*.json")
    assert json.loads(archived.read_text(encoding="utf-8")) == before


def test_the_opening_names_the_history_source_and_every_module_a_verdict_loads(season, root):
    run_all = _manifest(root, STOPPED[0])
    assert _run(season, root, *run_all) == 0
    opened = json.loads((root / "looks" / "gw18.json").read_text(encoding="utf-8"))
    assert opened["history_from"] == "summaries"
    loaded = subprocess.run(
        [sys.executable, "-c", "import sys, fpl.backtest; print(*(m.split('.')[1] for m in "
                               "sys.modules if m.startswith('fpl.')))"],
        capture_output=True, text=True, check=True, cwd=Path(gates.__file__).parent.parent)
    assert {f"{name}.py" for name in loaded.stdout.split()} <= opened["code"].keys()


def test_a_persistence_record_named_after_the_round_does_not_stop_the_look(season, root):
    from tests.test_gates_cli import PASSING

    (root / "persistence-gw18.json").write_text(
        json.dumps({**PASSING, "name": "persistence-gw18"}), encoding="utf-8")
    assert _run(season, root, *_manifest(root, STOPPED[0])) == 0
