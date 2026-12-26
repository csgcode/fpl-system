"""CLI tests for `fpl backtest`: argument wiring, the printed report for a
baseline run, a `--set` variant and a `--sweep`, value parsing by
ModelConfig field type, and refusals — over a two-round tmp_path world."""

from __future__ import annotations

import json
from dataclasses import dataclass, replace
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from fpl import gates
from fpl.__main__ import main
from fpl.backtest import combine, parse_assignment, parse_sweep
from fpl.calibrate import Aggregate, CalibrationReport, MinutesCalibration
from fpl.ep import DEFAULT_CONFIG, ModelConfig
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

ROUNDS = (3, 4)
FIRST_DEADLINE = datetime(2026, 9, 12, 10, 0, tzinfo=timezone.utc)
POINTS = {3: {1: 7, 3: 2}, 4: {1: 2, 3: 6}}


def _deadline(gw: int) -> datetime:
    return FIRST_DEADLINE + timedelta(days=7 * (gw - ROUNDS[0]))


def _write_json(path: Path, payload) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload), encoding="utf-8")


def _fixtures_document(gw: int) -> dict:
    return {
        "schema_version": 1,
        "gw": gw,
        "base_lambda": {"home": 1.54, "away": 1.33},
        "ratings": {"TST": {"att": 1.0, "defw": 1.0}, "OPP": {"att": 1.0, "defw": 1.0}},
        "fixtures": [
            {"club": club, "gw": g, "opp": opp, "venue": venue, "lambda_att": 1.5,
             "lambda_def": 1.0, "p_cs": 0.3}
            for g in range(gw, gw + 6)
            for club, opp, venue in (("TST", "OPP", "H"), ("OPP", "TST", "A"))
        ],
    }


def _inputs(gw: int, position: str) -> dict:
    rows = {
        "MID": [{"id": 1, "name": "Alpha", "p_start": 0.9, "uncertainty": "LOW",
                 "notes": "starter"}],
        "DEF": [{"id": 3, "name": "Gamma", "p_start": 0.8, "uncertainty": "MED",
                 "notes": "starter"}],
    }
    return {"schema_version": 1, "gw": gw, "position": position,
            "players": rows.get(position, [])}


def _seed_round(raw: Path, analysis: Path, gw: int, *, points=POINTS,
                match: dict | None = None) -> None:
    deadline = _deadline(gw)
    store = SnapshotStore(raw, now=lambda: deadline - timedelta(hours=16))
    players = [
        player_payload(id=1, web_name="Alpha", team=1, element_type=3, now_cost=60),
        player_payload(id=3, web_name="Gamma", team=2, element_type=2, now_cost=45),
    ]
    teams = [team_payload(id=1, short_name="TST"), team_payload(id=2, name="Opp", short_name="OPP")]
    events = [event_payload(id=r, name=f"Gameweek {r}", deadline_time=_deadline(r).isoformat(),
                            is_next=r == gw, finished=r < gw, data_checked=r < gw)
              for r in range(1, gw + 2)]
    store.save(gw, "bootstrap",
               bootstrap_payload(elements=players, teams=teams, events=events), "seed://test")
    store.save(gw, "fixtures", [fixture_payload(id=1, event=gw)], "seed://test")
    for pid, minutes in ((1, 90), (3, 70)):
        store.save(gw, f"players/summary-{pid}", element_summary_payload(history=[
            match_record_payload(fixture=r, round=r, minutes=minutes, **(match or {}))
            for r in range(1, gw)
        ]), "seed://test")
    _write_json(analysis / f"gw{gw}" / "fixtures.json", _fixtures_document(gw))
    for position in ("GKP", "DEF", "MID", "FWD"):
        _write_json(analysis / f"gw{gw}" / f"inputs-{position}.json", _inputs(gw, position))

    live_store = SnapshotStore(raw, now=lambda: deadline + timedelta(days=3))
    live_store.save(gw + 1, f"event-live-e{gw}", event_live_payload([
        live_element_payload(pid, total_points=points) for pid, points in points[gw].items()
    ]), "seed://test")
    meta = raw / f"gw{gw + 1}" / ".meta" / f"event-live-e{gw}.json"
    _write_json(meta, {**json.loads(meta.read_text()), "final": True})


def _seed_world(tmp_path: Path, **seed) -> tuple[Path, Path, Path]:
    raw, analysis = tmp_path / "raw", tmp_path / "analysis"
    for gw in ROUNDS:
        _seed_round(raw, analysis, gw, **seed)
    _write_json(analysis / "club-priors.json",
                priors_doc({"TST": (1.0, 1.0, False), "OPP": (0.8, 1.2, True)}))
    return tmp_path, raw, analysis


@pytest.fixture
def world(tmp_path):
    return _seed_world(tmp_path)


def _run(world, *extra: str, gw: str = "5", rounds: str = "3-4") -> int:
    """The seeded world holds summaries, not the per-round event-live
    snapshots the season store is built from, so it reads the summaries."""
    root, raw, analysis = world
    return main(["--data-root", str(raw), "backtest", "--gw", gw, "--rounds", rounds,
                 "--analysis-root", str(analysis), "--retro-root", str(root / "retro"),
                 "--gates-root", str(root / "gates"),
                 "--no-drift-check", "--history-from", "summaries", *extra])


def test_backtest_reads_the_season_store_by_default(tmp_path, capsys):
    from tests.test_backtest import _store_world

    raw, analysis, _ = _store_world(tmp_path)
    assert main(["--data-root", str(raw), "backtest", "--gw", "4", "--rounds", "3-3",
                 "--analysis-root", str(analysis), "--retro-root", str(tmp_path / "retro"),
                 "--no-drift-check"]) == 0
    db = tmp_path / "store" / "season-2026-27.sqlite"
    assert f"season store {db} synced (no store yet)" in capsys.readouterr().err
    assert db.is_file()


def test_backtest_refuses_a_store_path_with_summaries(world, capsys, tmp_path):
    assert _run(world, "--store", str(tmp_path / "s.sqlite")) == 1
    assert "--store is read only with --history-from store" in capsys.readouterr().err


def _files(root: Path) -> set[Path]:
    return {path for path in root.rglob("*") if path.is_file()}


def test_baseline_run_prints_per_round_and_position_tables(world, capsys):
    assert _run(world) == 0
    out = capsys.readouterr().out
    lines = out.splitlines()
    assert "rounds 3-4 · drift check: off" in lines
    header = next(line for line in lines if line.split()[:4] == ["round", "n", "bias", "MAE"])
    table = lines[lines.index(header) + 1:]
    assert [row.split()[0] for row in table[:2]] == ["3", "4"]
    assert [row.split()[1] for row in table[:2]] == ["2", "2"]
    baseline = next(row for row in table if row.split()[0] == "baseline")
    assert baseline.split()[1] == "4"
    assert {row.split()[0] for row in table} >= {"DEF", "MID"}
    assert "gate:" not in out


def test_a_variant_on_spent_rounds_is_read_on_squared_error_without_a_verdict(world, capsys):
    assert _run(world, "--set", "blend_k=300") == 0
    out = capsys.readouterr().out
    lines = out.splitlines()
    assert any(line.startswith("variant blend_k=300") for line in lines)
    assert any(line.startswith("ΔMSE ") and "top 50 " in line and "level control " in line
               for line in lines)
    [by_round] = [line for line in lines if line.startswith("per-round ΔMSE: ")]
    assert by_round.startswith("per-round ΔMSE: 3 ") and ", 4 " in by_round
    assert "(absolute error, not judged)" in out
    assert lines[-1].startswith("no verdict: spent rounds are for development")
    assert "PASS" not in out and "FAIL" not in out


def test_a_sweep_suggests_a_value_and_records_nothing(world, capsys):
    assert _run(world, "--sweep", "blend_k=300,450", "--cv") == 0
    lines = capsys.readouterr().out.splitlines()
    [picks] = [line for line in lines if line.startswith("LORO picks: ")]
    assert picks.startswith("LORO picks: 3→") and ", 4→" in picks
    [suggests] = [line for line in lines if line.startswith("suggests: blend_k=")]
    assert suggests.endswith("(a `grid` candidate, not a verdict)")
    rows = [line for line in lines if line.startswith("blend_k=")]
    assert [row.split()[0] for row in rows] == ["blend_k=600", "blend_k=300", "blend_k=450"]
    assert rows[0].endswith("(production)")
    assert not any(row.endswith("(production)") for row in rows[1:])
    assert all("ΔMSE(in-sample) " in row for row in rows)
    assert lines[-1].startswith("no verdict: ")


def test_sweep_with_set_labels_no_row_production(world, capsys):
    assert _run(world, "--set", "blend_floor=0.3", "--sweep", "blend_k=300", "--cv") == 0
    rows = [line for line in capsys.readouterr().out.splitlines()
            if line.startswith("blend_floor=")]
    assert [row.split()[0] for row in rows] == ["blend_floor=0.3,blend_k=600",
                                                "blend_floor=0.3,blend_k=300"]
    assert not any("(production)" in row for row in rows)


def test_sweep_values_printing_alike_exit_1(world, capsys):
    assert _run(world, "--sweep", "blend_k=300,300.0000001", "--cv") == 1
    err = capsys.readouterr().err
    assert "blend_k" in err and "300" in err


def test_sweep_refuses_values_printing_alike():
    with pytest.raises(ValueError, match="blend_k=300"):
        parse_sweep(["blend_k=300,300.0000001"], DEFAULT_CONFIG)


def test_set_key_given_twice_exits_1(world, capsys):
    assert _run(world, "--set", "blend_k=300", "--set", "blend_k=450") == 1
    assert "--set blend_k given twice" in capsys.readouterr().err


def test_key_in_both_set_and_sweep_exits_1(world, capsys):
    assert _run(world, "--set", "blend_k=300", "--sweep", "blend_k=450", "--cv") == 1
    assert "blend_k given to both --set and --sweep" in capsys.readouterr().err


def test_sweep_refuses_more_than_two_keys():
    with pytest.raises(ValueError, match="up to 2 keys"):
        parse_sweep(["blend_k=300", "blend_floor=0.3", "opponent_adjust=true"],
                    _WiderConfig())


@dataclass(frozen=True)
class _WiderConfig(ModelConfig):
    half_life_matches: float | None = None
    opponent_adjust: bool = False


def test_sweep_parses_none_and_bool():
    base = _WiderConfig()
    assert parse_sweep(["half_life_matches=none,2"], base) == {
        "half_life_matches": [None, 2.0]}
    assert parse_sweep(["opponent_adjust=false,true"], base) == {
        "opponent_adjust": [False, True]}
    assert parse_sweep(["half_life_matches=2"], replace(base, half_life_matches=4.0)) == {
        "half_life_matches": [4.0, 2.0]}
    assert parse_sweep(["blend_k=300,600"], base) == {"blend_k": [600.0, 300.0]}
    assert parse_assignment("half_life_matches=none", base) == ("half_life_matches", None)
    assert parse_assignment("opponent_adjust=true", base) == ("opponent_adjust", True)
    with pytest.raises(ValueError, match="blend_k"):
        parse_assignment("blend_k=none", base)
    with pytest.raises(ValueError, match="opponent_adjust"):
        parse_assignment("opponent_adjust=2", base)


def test_history_blend_k_takes_set_and_sweep_values_including_none():
    assert parse_assignment("blend_k_history_low=100", DEFAULT_CONFIG) == (
        "blend_k_history_low", 100.0)
    assert parse_assignment("blend_k_history_low=none", DEFAULT_CONFIG) == (
        "blend_k_history_low", None)
    assert parse_sweep(["blend_k_history_low=none,100,200,300"], DEFAULT_CONFIG) == {
        "blend_k_history_low": [None, 100.0, 200.0, 300.0]}


def test_backtest_scores_a_history_blend_k_variant(world, capsys):
    assert _run(world, "--set", "blend_k_history_low=100") == 0
    assert "blend_k_history_low=100" in capsys.readouterr().out


def test_two_key_sweep_is_a_cartesian_grid(world, capsys):
    assert _run(world, "--sweep", "blend_k=300", "--sweep", "blend_floor=0.3", "--cv") == 0
    lines = capsys.readouterr().out.splitlines()
    grid = [line.split()[0] for line in lines if line.startswith("blend_k=")]
    floor = f"{DEFAULT_CONFIG.blend_floor:g}"
    assert grid == [f"blend_k=600,blend_floor={floor}", "blend_k=600,blend_floor=0.3",
                    f"blend_k=300,blend_floor={floor}", "blend_k=300,blend_floor=0.3"]
    [picks] = [line for line in lines if line.startswith("LORO picks: ")]
    assert picks.count("/") == 2


def test_unknown_key_exits_1_listing_the_valid_keys(world, capsys):
    assert _run(world, "--set", "nope=1") == 1
    err = capsys.readouterr().err
    assert "nope" in err
    assert "blend_k" in err and "blend_floor" in err


def test_round_not_before_gw_exits_1(world, capsys):
    assert _run(world, rounds="3-5", gw="5") == 1
    assert "round 5 is not before --gw 5" in capsys.readouterr().err


def test_json_format_is_one_document(world, capsys):
    assert _run(world, "--set", "blend_k=300", "--format", "json") == 0
    document = json.loads(capsys.readouterr().out)
    assert document["rounds"] == [3, 4]
    assert document["drift_check"] is False
    assert set(document["baseline"]["per_round"]) == {"3", "4"}
    comparison = document["comparison"]
    assert set(comparison["round_deltas"]) == {"3", "4"}
    assert {"all_players", "top", "control", "level_part"} <= set(comparison["reading"])
    assert comparison["fresh"] is None
    assert document["variants"][0]["config"]["blend_k"] == 300.0


def test_nothing_is_written_without_out(world, capsys):
    root = world[0]
    before = {path: path.read_bytes() for path in _files(root)}
    assert _run(world, "--sweep", "blend_k=300", "--cv") == 0
    assert {path: path.read_bytes() for path in _files(root)} == before


def test_out_writes_the_json_document(world, capsys, tmp_path):
    out = tmp_path / "scratch" / "backtest.json"
    assert _run(world, "--set", "blend_k=300", "--out", str(out)) == 0
    assert json.loads(out.read_text())["comparison"]["n"] == 4
    assert f"wrote {out}" in capsys.readouterr().out


def test_cv_needs_a_sweep(world, capsys):
    assert _run(world, "--cv") == 1
    assert "--cv" in capsys.readouterr().err


def _write_ledger(retro: Path, gw: int, n: int) -> None:
    report = CalibrationReport(
        round=gw, players=(), unmatched_prediction_ids=(),
        overall=Aggregate(n=n, bias=0.0, mae=1.0), by_position={}, by_uncertainty={},
        by_price_band={},
        minutes=MinutesCalibration(n=0, brier=0.0, expected_starts=0.0, actual_starts=0),
    )
    retro.mkdir(parents=True, exist_ok=True)
    (retro / f"gw{gw}-calibration.json").write_text(report.model_dump_json(), encoding="utf-8")


def _rows(out: str) -> dict[str, list[str]]:
    lines = out.splitlines()
    header = next(line for line in lines if line.split()[:1] == ["round"])
    table = lines[lines.index(header):]
    return {row.split()[0]: row.split() for row in table if row.split()}


def test_ledger_n_gap_refuses(world, capsys):
    root = world[0]
    _write_ledger(root / "retro", 3, n=12)
    assert _run(world, "--max-ledger-n-gap", "5") == 1
    captured = capsys.readouterr()
    rows = _rows(captured.out)
    assert rows["round"] == ["round", "n", "bias", "MAE", "ledger_n", "Δn", "code_drift"]
    assert rows["3"][1] == "2"
    assert rows["3"][4:] == ["12", "\u221210", "-"]
    assert rows["4"][4:] == ["-", "-", "-"]
    assert "ledger" in captured.err and "--max-ledger-n-gap 5" in captured.err

    assert _run(world, "--max-ledger-n-gap", "10") == 0


def test_combined_failure_reverts_the_last_pass():
    def judge(config):
        return type("Judged", (), {"beats": config.blend_floor == DEFAULT_CONFIG.blend_floor})()

    result = combine(DEFAULT_CONFIG,
                     [("x", {"blend_k": 300.0}), ("y", {"blend_floor": 0.3})], judge)
    assert result.reverted == ("y",)
    assert result.overrides == {"blend_k": 300.0}
    assert result.config == replace(DEFAULT_CONFIG, blend_k=300.0)


def test_combined_with_nothing_passing_ships_the_baseline():
    result = combine(DEFAULT_CONFIG, [("x", {"blend_k": 300.0})],
                     lambda config: type("Judged", (), {"beats": False})())
    assert result.reverted == ("x",)
    assert result.config == DEFAULT_CONFIG
    assert result.comparison is None


def _discount_gamma(analysis: Path) -> None:
    """Gamma (OPP, promoted) carries an analyst `attack_mult` in every round."""
    for gw in ROUNDS:
        path = analysis / f"gw{gw}" / "inputs-DEF.json"
        document = json.loads(path.read_text())
        document["players"][0].update(overrides={"attack_mult": 0.5}, reason="promoted club")
        path.write_text(json.dumps(document), encoding="utf-8")


def test_an_inputs_policy_is_a_variant(world, capsys):
    _discount_gamma(world[2])
    assert _run(world, "--inputs-policy", "drop_promoted", "--detail") == 0
    lines = capsys.readouterr().out.splitlines()
    assert any(line.startswith("variant inputs_policy=drop_promoted  n 4") for line in lines)
    [positions] = [line for line in lines if line.startswith("per-position ΔMSE: ")]
    assert "MID +0.0000 (n 2)" in positions
    [slices] = [line for line in lines if line.startswith("slices ΔMSE: ")]
    assert "promoted +0.0000" not in slices


@pytest.mark.parametrize("argv", [
    ["--inputs-policy", "drop_promoted", "--set", "blend_k=300"],
    ["--inputs-policy", "drop_promoted", "--sweep", "blend_k=300,450", "--cv"],
])
def test_a_policy_run_refuses_model_values(world, capsys, argv):
    assert _run(world, *argv) == 1
    assert "drop --set and --sweep" in capsys.readouterr().err


def test_json_comparison_carries_p4(world, capsys):
    assert _run(world, "--set", "blend_k=300", "--format", "json") == 0
    document = json.loads(capsys.readouterr().out)
    assert set(document["comparison"]["p4"]) == {"DEF", "MID"}
    assert all("starters" in v for v in document["comparison"]["p4"].values())


def test_a_zero_no_history_blend_k_refuses(world, capsys):
    assert _run(world, "--set", "blend_k_no_history=0") == 1
    assert "blend_k_no_history must be > 0" in capsys.readouterr().err


# --- fixtures rated again ----------------------------------------------------


def _form_world(world):
    """Adds what `fixtures-rate` reads for each round: the played fixtures,
    each player's side in them, and the event-live snapshots of the rounds
    before it. TST's xG fades, so a club half-life lowers its attack rating."""
    _, raw, _ = world
    for gw in ROUNDS:
        store = SnapshotStore(raw, now=lambda gw=gw: _deadline(gw) - timedelta(hours=16))
        store.save(gw, "fixtures", [
            fixture_payload(id=r, event=r, finished=r < gw,
                            kickoff_time=_deadline(r).isoformat())
            for r in range(1, gw + 6)], "seed://test")
        for pid, home, minutes in ((1, True, 90), (3, False, 70)):
            store.save(gw, f"players/summary-{pid}", element_summary_payload(history=[
                match_record_payload(fixture=r, round=r, minutes=minutes, was_home=home,
                                     expected_goals=f"{3.0 - r if home else 1.0:.2f}")
                for r in range(1, gw)]), "seed://test")
    for r in (1, 2):
        SnapshotStore(raw, now=lambda: _deadline(3) - timedelta(days=1)).save(
            r + 1, f"event-live-e{r}", event_live_payload([]), "seed://test")
    return world


CLUB_ENTRY = ["--rerate-fixtures", "--set", "club_half_life_matches=1"]


@pytest.mark.parametrize("variant", [("--set", "club_half_life_matches=5"),
                                     ("--sweep", "club_half_life_matches=none,5", "--cv")])
def test_a_club_half_life_needs_rerated_fixtures(world, capsys, variant):
    assert _run(world, *variant) == 1
    assert "add --rerate-fixtures" in capsys.readouterr().err


def test_rerating_without_a_club_half_life_changes_nothing_between_the_sides(world, capsys):
    _form_world(world)
    assert _run(world, "--rerate-fixtures", "--set", "club_half_life_matches=none",
                "--format", "json") == 0
    document = json.loads(capsys.readouterr().out)
    assert document["fixtures"] == "re-rated"
    assert document["comparison"]["delta_mae"] == 0
    assert set(document["comparison"]["round_deltas"].values()) == {0}


def test_both_sides_are_rerated_each_at_its_own_half_life(world, capsys):
    _form_world(world)
    assert _run(world) == 0
    saved = _rows(capsys.readouterr().out)
    assert _run(world, *CLUB_ENTRY) == 0
    out = capsys.readouterr().out
    assert "rounds 3-4 · drift check: off · fixtures re-rated" in out
    assert _rows(out)["baseline"] != saved["baseline"]
    [delta] = [line for line in out.splitlines() if line.startswith("ΔMSE ")]
    assert not delta.startswith("ΔMSE +0.0000 ")
