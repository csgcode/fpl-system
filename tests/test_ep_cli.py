"""CLI tests for `fpl ep`: argument wiring, default paths, the written
prediction file, printed output and refusals — over cached snapshots only."""

from __future__ import annotations

import json
import re
import shutil
from datetime import UTC, datetime
from pathlib import Path

import pytest

from fpl.__main__ import main
from fpl.decision_record import LOCK_FILENAME, write_lock
from fpl.ep import DEFAULT_CONFIG
from fpl.models import Position
from fpl.store import SnapshotStore
from tests.factories import (
    bootstrap_payload,
    element_summary_payload,
    event_live_payload,
    event_payload,
    fixture_payload,
    match_record_payload,
    past_season_payload,
    player_payload,
    priors_doc,
    team_payload,
)

GW = 3


def seed(tmp_path, *, with_summary=True):
    data_root = tmp_path / "raw"
    store = SnapshotStore(data_root)
    players = [
        player_payload(id=1, web_name="Alpha", team=1, element_type=3, now_cost=60),
        player_payload(id=2, web_name="Beta", team=2, element_type=3, now_cost=45),
    ]
    teams = [team_payload(id=1, short_name="TST"), team_payload(id=2, short_name="OPP")]
    store.save(
        GW, "bootstrap",
        bootstrap_payload(elements=players, teams=teams, events=[event_payload(id=GW, is_next=True)]),
        "seed://test",
    )
    if with_summary:
        store.save(
            GW, "players/summary-1",
            element_summary_payload(history_past=[past_season_payload(minutes=2700, expected_goals="9.0")]),
            "seed://test",
        )
    analysis_root = tmp_path / "analysis"
    analysis_dir = analysis_root / f"gw{GW}"
    analysis_dir.mkdir(parents=True)
    (analysis_dir / "fixtures.json").write_text(json.dumps(fixtures_document()), encoding="utf-8")
    return data_root, analysis_root


def fixtures_document():
    return {
        "schema_version": 1,
        "gw": GW,
        "base_lambda": {"home": 1.54, "away": 1.33},
        "ratings": {"TST": {"att": 1.0, "defw": 1.0}, "OPP": {"att": 1.0, "defw": 1.0}},
        "fixtures": [
            {"club": "TST", "gw": g, "opp": "OPP", "venue": "H", "lambda_att": 1.5,
             "lambda_def": 1.0, "p_cs": 0.3}
            for g in range(GW, GW + 6)
        ],
    }


def inputs_document(players=None, position="MID"):
    return {
        "schema_version": 1,
        "gw": GW,
        "position": position,
        "players": players if players is not None else [
            {"id": 1, "name": "Alpha", "p_start": 0.9, "uncertainty": "LOW", "notes": "starter"}
        ],
    }


def write_inputs(analysis_root, document, position="MID"):
    path = analysis_root / f"gw{GW}" / f"inputs-{position}.json"
    path.write_text(json.dumps(document), encoding="utf-8")
    return path


def run(data_root, analysis_root, *extra):
    """The summaries worlds here have no event-live: they read summaries
    unless a test names its source."""
    source = [] if "--history-from" in extra else ["--history-from", "summaries"]
    return main([
        "--data-root", str(data_root), "ep", "--gw", str(GW), "--position", "MID",
        "--analysis-root", str(analysis_root),
        "--decisions-root", str(analysis_root.parent / "decisions"), *source, *extra,
    ])


def decide(analysis_root):
    final = analysis_root.parent / "decisions" / f"gw{GW}" / "final.md"
    final.parent.mkdir(parents=True)
    final.write_text("# Final\n", encoding="utf-8")


def test_ep_writes_predictions_to_the_default_path_and_prints_a_table(tmp_path, capsys):
    data_root, analysis_root = seed(tmp_path)
    write_inputs(analysis_root, inputs_document())
    assert run(data_root, analysis_root) == 0
    out = capsys.readouterr().out
    written = json.loads((analysis_root / f"gw{GW}" / "players-MID.json").read_text())
    assert [row["id"] for row in written] == [1]
    assert written[0]["p_start"] == 0.9
    assert len(written[0]["ep_gw"]) == 6
    assert written[0]["rates"]["prior_source"] == "history_past"
    assert set(written[0]["terms"]) >= {"attack", "defcon", "clean_sheet"}
    text = (analysis_root / f"gw{GW}" / "players-MID.json").read_text()
    assert text.splitlines()[0] == "[" and text.count("\n") == len(written) + 2
    assert '"name": "Alpha"' in text.splitlines()[1]
    assert "gw3 MID: 1 scored, 1 not scored" in out
    assert "Alpha" in out
    assert "wrote" in out and "players-MID.json" in out
    assert "missing summaries" not in out


def test_documents_and_table_carry_the_model_digest(tmp_path, capsys):
    data_root, analysis_root = seed(tmp_path)
    write_inputs(analysis_root, inputs_document())
    assert run(data_root, analysis_root) == 0
    out = capsys.readouterr().out
    written = json.loads((analysis_root / f"gw{GW}" / "players-MID.json").read_text())
    assert written and all(row["model"] == DEFAULT_CONFIG.digest() for row in written)
    assert out.splitlines()[1] == f"model {DEFAULT_CONFIG.digest()}"


def test_ep_lists_missing_summaries_with_the_fetch_command(tmp_path, capsys):
    data_root, analysis_root = seed(tmp_path, with_summary=False)
    write_inputs(analysis_root, inputs_document())
    assert run(data_root, analysis_root) == 0
    captured = capsys.readouterr()
    assert "missing summaries (1)" in captured.err
    assert "summaries --gw 3 --ids 1" in captured.err
    assert "1 without cached summary" in captured.out


def test_ep_json_format_prints_the_document_and_honours_out(tmp_path, capsys):
    data_root, analysis_root = seed(tmp_path)
    write_inputs(analysis_root, inputs_document())
    target = tmp_path / "elsewhere" / "mid.json"
    assert run(data_root, analysis_root, "--format", "json", "--out", str(target)) == 0
    out = capsys.readouterr().out
    printed = json.loads(out[: out.rindex("]") + 1])
    assert printed[0]["name"] == "Alpha"
    assert target.is_file()
    assert not (analysis_root / f"gw{GW}" / "players-MID.json").exists()


def test_ep_refuses_an_unknown_key_with_the_row_id(tmp_path, capsys):
    data_root, analysis_root = seed(tmp_path)
    document = inputs_document()
    document["players"][0]["p_strat"] = 0.5
    write_inputs(analysis_root, document)
    assert run(data_root, analysis_root) == 1
    err = capsys.readouterr().err
    assert "row 0 (id 1)" in err and "p_strat" in err
    assert not (analysis_root / f"gw{GW}" / "players-MID.json").exists()


def test_ep_refuses_a_document_for_another_position(tmp_path, capsys):
    data_root, analysis_root = seed(tmp_path)
    write_inputs(analysis_root, inputs_document(position="FWD"))
    assert run(data_root, analysis_root) == 1
    assert "FWD, not --position MID" in capsys.readouterr().err


def test_ep_refuses_when_inputs_or_fixtures_are_missing(tmp_path, capsys):
    data_root, analysis_root = seed(tmp_path)
    assert run(data_root, analysis_root) == 1
    assert "inputs-MID.json" in capsys.readouterr().err
    write_inputs(analysis_root, inputs_document())
    (analysis_root / f"gw{GW}" / "fixtures.json").unlink()
    assert run(data_root, analysis_root) == 1
    assert "fixtures.json" in capsys.readouterr().err


def test_ep_refuses_the_coverage_gap_by_name(tmp_path, capsys):
    data_root, analysis_root = seed(tmp_path)
    write_inputs(analysis_root, inputs_document(players=[
        {"id": 2, "name": "Beta", "p_start": 0.5, "uncertainty": "MED"}
    ]))
    assert run(data_root, analysis_root) == 1
    err = capsys.readouterr().err
    assert "Alpha" in err and "£6.0" in err


def test_ep_check_validates_fixtures_without_inputs_and_writes_nothing(tmp_path, capsys):
    data_root, analysis_root = seed(tmp_path)
    assert main([
        "--data-root", str(data_root), "ep", "--gw", str(GW), "--check",
        "--analysis-root", str(analysis_root),
    ]) == 0
    out = capsys.readouterr().out
    assert "fixtures.json OK: 2 clubs rated, 6 rows in gw3–8" in out
    assert "blanks: OPP gw3" in out
    assert not (analysis_root / f"gw{GW}" / "players-MID.json").exists()


def test_ep_check_refuses_an_unknown_club(tmp_path, capsys):
    data_root, analysis_root = seed(tmp_path)
    document = fixtures_document()
    document["fixtures"][0]["opp"] = "XYZ"
    (analysis_root / f"gw{GW}" / "fixtures.json").write_text(json.dumps(document), encoding="utf-8")
    assert main([
        "--data-root", str(data_root), "ep", "--gw", str(GW), "--check",
        "--analysis-root", str(analysis_root),
    ]) == 1
    assert "XYZ" in capsys.readouterr().err


def test_ep_check_with_position_validates_inputs_too(tmp_path, capsys):
    data_root, analysis_root = seed(tmp_path)
    write_inputs(analysis_root, inputs_document())
    assert run(data_root, analysis_root, "--check") == 0
    out = capsys.readouterr().out
    assert "inputs-MID.json OK: 1 players scored" in out
    assert not (analysis_root / f"gw{GW}" / "players-MID.json").exists()


@pytest.mark.parametrize("extra", [(), ("--check",)])
def test_ep_refuses_a_fixtures_file_rated_at_another_half_life(tmp_path, capsys, extra):
    data_root, analysis_root = seed(tmp_path)
    write_inputs(analysis_root, inputs_document())
    document = {**fixtures_document(), "club_half_life_matches": 5}
    (analysis_root / f"gw{GW}" / "fixtures.json").write_text(json.dumps(document), encoding="utf-8")
    assert run(data_root, analysis_root, *extra) == 1
    assert f"fixtures-rate --gw {GW}" in capsys.readouterr().err
    assert not (analysis_root / f"gw{GW}" / "players-MID.json").exists()


def test_ep_without_position_or_check_is_refused(tmp_path, capsys):
    data_root, analysis_root = seed(tmp_path)
    assert main([
        "--data-root", str(data_root), "ep", "--gw", str(GW), "--analysis-root", str(analysis_root),
    ]) == 1
    assert "--position is required" in capsys.readouterr().err


def test_ep_allow_missing_ids_scores_the_rest_and_warns(tmp_path, capsys):
    data_root, analysis_root = seed(tmp_path)
    write_inputs(analysis_root, inputs_document(players=[
        {"id": 2, "name": "Beta", "p_start": 0.5, "uncertainty": "MED"}
    ]))
    assert run(data_root, analysis_root, "--allow-missing-ids", "1") == 0
    err = capsys.readouterr().err
    written = json.loads((analysis_root / f"gw{GW}" / "players-MID.json").read_text())
    assert [row["id"] for row in written] == [2]
    assert "WARNING" in err and "Alpha" in err


def seed_with_current_minutes(tmp_path):
    data_root, analysis_root = seed(tmp_path)
    SnapshotStore(data_root).save(
        GW, "players/summary-1",
        element_summary_payload(
            history_past=[past_season_payload(minutes=2700, expected_goals="9.0")],
            history=[match_record_payload(round=1, minutes=90, expected_goals="0.9")],
        ),
        "seed://test",
    )
    return data_root, analysis_root


def test_ep_prior_weight_forces_every_row_and_writes_only_to_out(tmp_path, capsys):
    data_root, analysis_root = seed_with_current_minutes(tmp_path)
    write_inputs(analysis_root, inputs_document(players=[
        {"id": 1, "name": "Alpha", "p_start": 0.9, "uncertainty": "LOW",
         "overrides": {"prior_weight": 0.2}, "reason": "analyst blend"},
        {"id": 2, "name": "Beta", "p_start": 0.5, "uncertainty": "MED"},
    ]))
    target = tmp_path / "scratch" / "players-MID-prior.json"
    assert run(data_root, analysis_root, "--prior-weight", "1.0", "--out", str(target)) == 0
    written = json.loads(target.read_text())
    assert {row["id"] for row in written} == {1, 2}
    assert all(row["rates"]["prior_weight"] == 1.0 for row in written)
    assert not (analysis_root / f"gw{GW}" / "players-MID.json").exists()
    assert "players-MID-prior.json" in capsys.readouterr().out


def test_ep_without_prior_weight_keeps_the_computed_blend(tmp_path):
    data_root, analysis_root = seed_with_current_minutes(tmp_path)
    write_inputs(analysis_root, inputs_document())
    assert run(data_root, analysis_root) == 0
    written = json.loads((analysis_root / f"gw{GW}" / "players-MID.json").read_text())
    assert written[0]["rates"]["prior_weight"] < 1.0


@pytest.mark.parametrize("weight", ["1.5", "-0.1", "nan", "abc"])
def test_ep_prior_weight_outside_zero_to_one_is_refused(tmp_path, weight, capsys):
    data_root, analysis_root = seed(tmp_path)
    write_inputs(analysis_root, inputs_document())
    with pytest.raises(SystemExit) as exc_info:
        run(data_root, analysis_root, "--prior-weight", weight, "--out", str(tmp_path / "x.json"))
    assert exc_info.value.code == 2
    assert "prior weight" in capsys.readouterr().err
    assert not (tmp_path / "x.json").exists()


def test_ep_prior_weight_without_out_is_refused(tmp_path, capsys):
    data_root, analysis_root = seed(tmp_path)
    write_inputs(analysis_root, inputs_document())
    assert run(data_root, analysis_root, "--prior-weight", "1.0") == 1
    assert "--prior-weight requires --out" in capsys.readouterr().err
    assert not (analysis_root / f"gw{GW}" / "players-MID.json").exists()


def test_ep_prior_weight_with_check_is_refused(tmp_path, capsys):
    data_root, analysis_root = seed(tmp_path)
    write_inputs(analysis_root, inputs_document())
    assert run(
        data_root, analysis_root, "--check", "--prior-weight", "1.0",
        "--out", str(tmp_path / "x.json"),
    ) == 1
    assert "--prior-weight cannot be combined with --check" in capsys.readouterr().err
    assert not (tmp_path / "x.json").exists()


# --- a decided gameweek -----------------------------------------------------

def test_ep_refuses_the_canonical_file_once_final_md_exists(tmp_path, capsys):
    data_root, analysis_root = seed(tmp_path)
    write_inputs(analysis_root, inputs_document())
    decide(analysis_root)

    assert run(data_root, analysis_root) == 1

    err = capsys.readouterr().err
    assert "final.md" in err and "--out" in err
    assert not (analysis_root / f"gw{GW}" / "players-MID.json").exists()


def test_ep_out_still_works_on_a_decided_gameweek(tmp_path):
    data_root, analysis_root = seed(tmp_path)
    write_inputs(analysis_root, inputs_document())
    decide(analysis_root)

    assert run(data_root, analysis_root, "--out", str(tmp_path / "x.json")) == 0
    assert run(data_root, analysis_root, "--prior-weight", "1.0",
               "--out", str(tmp_path / "p.json")) == 0
    assert not (analysis_root / f"gw{GW}" / "players-MID.json").exists()


def test_ep_writes_before_final_md_exists(tmp_path):
    data_root, analysis_root = seed(tmp_path)
    write_inputs(analysis_root, inputs_document())

    assert run(data_root, analysis_root) == 0
    assert (analysis_root / f"gw{GW}" / "players-MID.json").is_file()


def seed_with_returns(tmp_path):
    data_root, analysis_root = seed(tmp_path)
    SnapshotStore(data_root).save(
        GW, "players/summary-1",
        element_summary_payload(
            history_past=[past_season_payload(minutes=2700, expected_goals="9.0")],
            history=[
                match_record_payload(round=1, minutes=90, total_points=6),
                match_record_payload(round=2, minutes=90, total_points=2),
            ],
        ),
        "seed://test",
    )
    return data_root, analysis_root


def alpha_line(out):
    return next(line for line in out.splitlines() if " Alpha " in line)


def header_line(out):
    return next(line for line in out.splitlines() if line.lstrip().startswith("id "))


@pytest.mark.parametrize("calibrated", [True, False])
def test_ep_table_and_file_carry_p4_and_ret5(tmp_path, capsys, monkeypatch, calibrated):
    monkeypatch.setattr(
        "fpl.objective.P4_CALIBRATED", frozenset({Position.MID}) if calibrated else frozenset()
    )
    data_root, analysis_root = seed_with_returns(tmp_path)
    write_inputs(analysis_root, inputs_document(players=[
        {"id": 1, "name": "Alpha", "p_start": 0.9, "uncertainty": "LOW"},
        {"id": 2, "name": "Beta", "p_start": 0.5, "uncertainty": "MED"},
    ]))
    assert run(data_root, analysis_root) == 0
    out = capsys.readouterr().out
    written = {row["id"]: row for row in json.loads(
        (analysis_root / f"gw{GW}" / "players-MID.json").read_text()
    )}
    assert written[1]["returns5"] == [1, 2]
    assert written[2]["returns5"] == [0, 0]
    header = header_line(out)
    assert " p4 " in header and "ret5" in header
    assert header.index("ep/£m") < header.index(" p4 ") < header.index("ret5")
    p4_text = f"{written[1]['p4_gw'][0]:.2f}" if calibrated else "-"
    fields = alpha_line(out).split()
    ep_m = fields.index(f"{written[1]['ep_per_million']:.2f}")
    assert fields[ep_m + 1 : ep_m + 3] == [p4_text, "1/2"]


ALPHA_SHARE_DETAIL = "xG EP>club (implied 0.40, season 0.10, 3 starts)"


def seed_share_check(tmp_path):
    """Rounds 1–2 played (round 2 a double): TST took 1.0 xG a match, Alpha
    0.1 of it over 3 starts. His overrides put the EP at 0.40 of club xG for
    xG and 0.10 for xA, so only xG is flagged."""
    data_root, analysis_root = seed(tmp_path)
    store = SnapshotStore(data_root)
    bootstrap = store.load(GW, "bootstrap")
    bootstrap["elements"].append(
        player_payload(id=3, web_name="Gamma", team=1, element_type=4, now_cost=70)
    )
    store.save(GW, "bootstrap", bootstrap, "seed://test")
    played = [(101, 1, True), (102, 2, False), (103, 2, True)]
    store.save(GW, "fixtures", [
        fixture_payload(id=fid, event=rnd, team_h=1 if home else 2, team_a=2 if home else 1,
                        finished=True)
        for fid, rnd, home in played
    ], "seed://test")

    def history(xg):
        return [match_record_payload(fixture=fid, round=rnd, was_home=home, starts=1,
                                     expected_goals=xg, expected_assists="0.10")
                for fid, rnd, home in played]

    store.save(GW, "players/summary-1", element_summary_payload(
        history_past=[past_season_payload(minutes=2700, expected_goals="9.0")],
        history=history("0.10")), "seed://test")
    store.save(GW, "players/summary-3", element_summary_payload(history=history("0.90")),
               "seed://test")
    store.save(2, "event-live-e1", event_live_payload([]), "seed://test")
    store.save(3, "event-live-e2", event_live_payload([]), "seed://test")
    (analysis_root / "club-priors.json").write_text(
        json.dumps(priors_doc({"TST": (1.0, 1.0, False), "OPP": (1.0, 1.0, False)})),
        encoding="utf-8",
    )
    write_inputs(analysis_root, inputs_document(players=[{
        "id": 1, "name": "Alpha", "p_start": 0.9, "uncertainty": "LOW",
        "overrides": {"xg90": 0.574, "xa90": 0.1435, "minutes_per_start": 90},
        "reason": "synthetic share test",
    }]))
    return data_root, analysis_root


def share_lines(err):
    return [line for line in err.splitlines() if "share check" in line]


def test_ep_flags_a_share_disagreement(tmp_path, capsys):
    data_root, analysis_root = seed_share_check(tmp_path)
    assert run(data_root, analysis_root) == 0
    captured = capsys.readouterr()
    written = json.loads((analysis_root / f"gw{GW}" / "players-MID.json").read_text())
    assert written[0]["share_flag"] == ALPHA_SHARE_DETAIL
    header = header_line(captured.out)
    assert header.index("crd") < header.index("share") < header.index("fixtures")
    assert "xG EP>club" in alpha_line(captured.out)
    assert share_lines(captured.err) == ["share check: 1 flagged (1 xG EP>club)"]


def test_ep_share_detail_names_each_flagged_row(tmp_path, capsys):
    data_root, analysis_root = seed_share_check(tmp_path)
    assert run(data_root, analysis_root, "--share-detail") == 0
    assert share_lines(capsys.readouterr().err) == [
        "share check: 1 flagged (1 xG EP>club)",
        f"share check: id 1 Alpha {ALPHA_SHARE_DETAIL}",
    ]


def test_ep_json_format_prints_the_share_flag(tmp_path, capsys):
    data_root, analysis_root = seed_share_check(tmp_path)
    assert run(data_root, analysis_root, "--format", "json") == 0
    out = capsys.readouterr().out
    assert json.loads(out[: out.rindex("]") + 1])[0]["share_flag"] == ALPHA_SHARE_DETAIL


def test_ep_unflagged_rows_carry_a_null_share_flag(tmp_path, capsys):
    data_root, analysis_root = seed_share_check(tmp_path)
    write_inputs(analysis_root, inputs_document())
    assert run(data_root, analysis_root) == 0
    captured = capsys.readouterr()
    written = json.loads((analysis_root / f"gw{GW}" / "players-MID.json").read_text())
    assert [row["share_flag"] for row in written] == [None]
    assert share_lines(captured.err) == ["share check: 0 flagged"]


def test_ep_share_check_leaves_the_ep_fields_unchanged(tmp_path):
    data_root, analysis_root = seed_share_check(tmp_path)
    assert run(data_root, analysis_root) == 0
    flagged = json.loads((analysis_root / f"gw{GW}" / "players-MID.json").read_text())
    (analysis_root / "club-priors.json").unlink()
    assert run(data_root, analysis_root) == 0
    skipped = json.loads((analysis_root / f"gw{GW}" / "players-MID.json").read_text())
    assert flagged[0]["share_flag"] and skipped[0]["share_flag"] is None
    assert [{k: v for k, v in row.items() if k != "share_flag"} for row in flagged] == [
        {k: v for k, v in row.items() if k != "share_flag"} for row in skipped
    ]


def test_ep_runs_without_rating_inputs(tmp_path, capsys):
    data_root, analysis_root = seed(tmp_path)
    write_inputs(analysis_root, inputs_document())
    assert run(data_root, analysis_root) == 0
    captured = capsys.readouterr()
    written = json.loads((analysis_root / f"gw{GW}" / "players-MID.json").read_text())
    assert all(row["share_flag"] is None for row in written)
    lines = share_lines(captured.err)
    assert len(lines) == 1 and lines[0].startswith("WARNING: share check skipped: ")
    assert "club-priors.json" in lines[0]


def test_ep_share_check_skips_a_summary_row_without_a_venue(tmp_path, capsys):
    data_root, analysis_root = seed_share_check(tmp_path)
    store = SnapshotStore(data_root)
    store.save(GW, "players/summary-3", element_summary_payload(history=[
        match_record_payload(fixture=101, round=1, starts=1, expected_goals="0.90")
    ]), "seed://test")
    assert run(data_root, analysis_root) == 0
    captured = capsys.readouterr()
    written = json.loads((analysis_root / f"gw{GW}" / "players-MID.json").read_text())
    assert written[0]["share_flag"] is None
    lines = share_lines(captured.err)
    assert len(lines) == 1 and lines[0].startswith("WARNING: share check skipped: ")
    assert "was_home" in lines[0]


# --- --history-from store ------------------------------------------------------


def store_world(tmp_path, season=None, after_write=None):
    """A synced season (rounds 1–2, gw3 open) with gw3 inputs and fixtures for
    its three clubs; element 1 is the MID judged. `after_write(raw)` edits
    the raw tree before the sync."""
    from fpl.season_store import sync
    from tests.test_season_store import Season

    raw, db = tmp_path / "raw", tmp_path / "store" / "s.sqlite"
    (season or Season()).write(raw)
    if after_write is not None:
        after_write(raw)
    sync(raw, db)
    analysis_root = tmp_path / "analysis"
    (analysis_root / f"gw{GW}").mkdir(parents=True)
    clubs = ("C1", "C2", "C3")
    document = {
        "schema_version": 1, "gw": GW, "base_lambda": {"home": 1.54, "away": 1.33},
        "ratings": {c: {"att": 1.0, "defw": 1.0} for c in clubs},
        "fixtures": [
            {"club": c, "gw": g, "opp": "C2" if c != "C2" else "C1", "venue": "H",
             "lambda_att": 1.5, "lambda_def": 1.0, "p_cs": 0.3}
            for c in clubs for g in range(GW, GW + 6)
        ],
    }
    (analysis_root / f"gw{GW}" / "fixtures.json").write_text(json.dumps(document))
    write_inputs(analysis_root, inputs_document(
        [{"id": 1, "name": "P1", "p_start": 0.9, "uncertainty": "LOW", "notes": "starter"}]))
    return raw, db, analysis_root


def test_ep_from_store_equals_ep_from_summaries(tmp_path):
    raw, db, analysis_root = store_world(tmp_path)
    outputs = {}
    for source in ("store", "summaries"):
        out = tmp_path / f"{source}.json"
        store = ["--store", str(db)] if source == "store" else []
        assert run(raw, analysis_root, "--history-from", source, *store,
                   "--out", str(out)) == 0
        outputs[source] = out.read_bytes()

    assert outputs["store"] == outputs["summaries"]
    (row,) = json.loads(outputs["store"])
    assert row["id"] == 1 and row["rates"]["prior_weight"] < 1


def test_ep_check_reads_the_store_too(tmp_path, capsys):
    raw, db, analysis_root = store_world(tmp_path)
    assert run(raw, analysis_root, "--check", "--history-from", "store", "--store",
               str(db)) == 0
    assert "1 players scored, 0 without cached summary" in capsys.readouterr().out


def test_ep_syncs_a_store_behind_the_raw_and_says_so(tmp_path, capsys):
    raw, db, analysis_root = store_world(tmp_path)
    SnapshotStore(raw).save(GW, "players/summary-9", element_summary_payload(), "seed://test")

    assert run(raw, analysis_root, "--history-from", "store", "--store", str(db),
               "--out", str(tmp_path / "x.json")) == 0
    err = capsys.readouterr().err
    assert f"season store {db} synced (gw{GW}/players/summary-9.json not ingested)" in err
    assert (tmp_path / "x.json").exists()


def test_ep_reads_the_store_beside_the_raw_root_by_default(tmp_path, capsys):
    raw, _, analysis_root = store_world(tmp_path)
    default, summaries = tmp_path / "default.json", tmp_path / "summaries.json"

    assert main(["--data-root", str(raw), "ep", "--gw", str(GW), "--position", "MID",
                 "--analysis-root", str(analysis_root), "--out", str(default)]) == 0
    assert run(raw, analysis_root, "--out", str(summaries)) == 0

    assert default.read_bytes() == summaries.read_bytes()
    assert "synced (no store yet)" in capsys.readouterr().err
    assert (tmp_path / "store" / "season-2026-27.sqlite").is_file()


def test_ep_share_check_reads_the_store_with_history_from_store(tmp_path, capsys):
    """Element 1 starts three times (round 2 a double) and takes all of C1's
    event-live xG. The cached summary of his teammate, element 3, claims 1.50
    xG in round 1 that event-live does not, so the summaries halve element 1's
    share while the store keeps it whole. His xg90 override implies about all
    of C1's xG: flagged against the summaries, not against the store."""
    from datetime import timedelta

    from tests.test_season_store import double_gameweek, fetch_time, save_raw

    season = double_gameweek()

    def inflate_teammate_summary(raw):
        rows = season.summary_rows(3, before_gw=GW)
        for row in rows:
            if row["round"] == 1:
                row["expected_goals"] = "1.50"
        save_raw(raw, fetch_time(GW) + timedelta(hours=4), GW, "players/summary-3",
                 {"fixtures": [], "history": rows, "history_past": []})

    raw, db, analysis_root = store_world(tmp_path, season, inflate_teammate_summary)
    (analysis_root / "club-priors.json").write_text(json.dumps(priors_doc(
        {c: (1.0, 1.0, False) for c in ("C1", "C2", "C3")})), encoding="utf-8")
    write_inputs(analysis_root, inputs_document([{
        "id": 1, "name": "P1", "p_start": 0.9, "uncertainty": "LOW",
        "overrides": {"xg90": 1.4, "xa90": 0.0, "minutes_per_start": 90},
        "reason": "synthetic share test",
    }]))
    flags = {}
    for source in ("summaries", "store"):
        out = tmp_path / f"{source}.json"
        store = ["--store", str(db)] if source == "store" else []
        assert run(raw, analysis_root, "--history-from", source, *store,
                   "--out", str(out)) == 0
        assert "share check skipped" not in capsys.readouterr().err
        (row,) = json.loads(out.read_text())
        flags[source] = row["share_flag"]

    assert flags["summaries"] is not None and flags["summaries"].startswith("xG EP>club")
    assert flags["store"] is None


def test_ep_from_the_store_names_missing_past_for_an_id_never_summarised(tmp_path, capsys):
    from tests.test_season_store import Season

    raw = tmp_path / "raw"
    Season(summary_ids={2, 3}).write(raw)
    _, _, analysis_root = store_world(tmp_path / "other")
    analysis_root = analysis_root.rename(tmp_path / "analysis")

    assert run(raw, analysis_root, "--history-from", "store", "--out",
               str(tmp_path / "x.json")) == 0

    err = capsys.readouterr().err
    assert "missing summaries (1)" in err
    assert f"summaries --gw {GW} --missing-past" in err
    assert "--ids" not in err


# --- availability: a start probability for a player ruled out of gw N ------

# GW3's deadline is 2099-08-14; club 1 kicks off on these dates in GW3..GW5.
KICKOFFS = {3: "2099-08-16T14:00:00Z", 4: "2099-08-23T14:00:00Z", 5: "2099-08-30T14:00:00Z"}


def seed_unavailable(tmp_path, *, status="i", chance=0, news="", news_added="2099-08-10T09:00:00Z"):
    """seed() plus Gamma (id 3, club 1), flagged in the gw N bootstrap, and
    the gw N fixtures snapshot the analyst's back_gw column reads."""
    data_root, analysis_root = seed(tmp_path)
    store = SnapshotStore(data_root)
    players = [
        player_payload(id=1, web_name="Alpha", team=1, element_type=3, now_cost=60),
        player_payload(id=2, web_name="Beta", team=2, element_type=3, now_cost=45),
        player_payload(id=3, web_name="Gamma", team=1, element_type=3, now_cost=55,
                       status=status, chance_of_playing_next_round=chance,
                       news=news, news_added=news_added),
    ]
    teams = [team_payload(id=1, short_name="TST"), team_payload(id=2, short_name="OPP")]
    store.save(
        GW, "bootstrap",
        bootstrap_payload(elements=players, teams=teams, events=[event_payload(id=GW, is_next=True)]),
        "seed://test",
    )
    store.save(GW, "fixtures", [
        fixture_payload(id=g, event=g, team_h=1, team_a=2, kickoff_time=kickoff)
        for g, kickoff in KICKOFFS.items()
    ], "seed://test")
    return data_root, analysis_root


def gamma(**row):
    return {"id": 3, "name": "Gamma", "uncertainty": "MED", **row}


def write_gamma(analysis_root, **row):
    write_inputs(analysis_root, inputs_document(players=[
        {"id": 1, "name": "Alpha", "p_start": 0.9, "uncertainty": "LOW"}, gamma(**row),
    ]))


@pytest.mark.parametrize("status", ["i", "s", "u", "n"])
def test_ep_refuses_a_start_chance_for_a_player_ruled_out_with_no_return_date(
    tmp_path, capsys, status
):
    data_root, analysis_root = seed_unavailable(
        tmp_path, status=status, news="Knee injury - Unknown return date")
    write_gamma(analysis_root, p_start=0.3, p_start_gw=[0.3, 0.5, 0.7, 0.9, 0.9, 0.9])
    assert run(data_root, analysis_root) == 1
    err = capsys.readouterr().err
    assert "id 3 Gamma" in err
    assert f"status {status}" in err and "chance 0" in err
    assert "back_gw none" in err and "0.30" in err
    assert not (analysis_root / f"gw{GW}" / "players-MID.json").exists()


def test_ep_reads_a_flat_p_start_as_the_gameweek_n_value(tmp_path, capsys):
    data_root, analysis_root = seed_unavailable(tmp_path, news="Knee injury - Unknown return date")
    write_gamma(analysis_root, p_start=0.2)
    assert run(data_root, analysis_root) == 1
    assert "id 3 Gamma" in capsys.readouterr().err


def test_ep_accepts_a_start_chance_in_later_gameweeks_only(tmp_path):
    data_root, analysis_root = seed_unavailable(tmp_path, news="Knee injury - Unknown return date")
    write_gamma(analysis_root, p_start=0.0, p_start_gw=[0.0, 0.5, 0.7, 0.9, 0.9, 0.9])
    assert run(data_root, analysis_root) == 0


@pytest.mark.parametrize("news", [
    "Hamstring injury - Expected back 15 Aug", "Suspended until 16 Aug",
])
def test_ep_accepts_a_start_chance_when_the_player_is_back_for_gameweek_n(tmp_path, news):
    data_root, analysis_root = seed_unavailable(tmp_path, news=news)
    write_gamma(analysis_root, p_start=0.3, p_start_gw=[0.3, 0.6, 0.9, 0.9, 0.9, 0.9])
    assert run(data_root, analysis_root) == 0


def test_ep_refuses_an_injured_player_expected_back_on_the_kickoff_day(tmp_path, capsys):
    data_root, analysis_root = seed_unavailable(
        tmp_path, news="Hamstring injury - Expected back 16 Aug")
    write_gamma(analysis_root, p_start=0.3, p_start_gw=[0.3, 0.6, 0.9, 0.9, 0.9, 0.9])
    assert run(data_root, analysis_root) == 1
    assert "back_gw 3=" in capsys.readouterr().err


def test_ep_refuses_when_the_return_date_falls_in_a_later_gameweek(tmp_path, capsys):
    data_root, analysis_root = seed_unavailable(
        tmp_path, news="Hamstring injury - Expected back 25 Aug")
    write_gamma(analysis_root, p_start=0.1, p_start_gw=[0.1, 0.1, 0.9, 0.9, 0.9, 0.9])
    assert run(data_root, analysis_root) == 1
    assert "back_gw 5" in capsys.readouterr().err


def test_ep_refuses_a_stale_return_date(tmp_path, capsys):
    data_root, analysis_root = seed_unavailable(
        tmp_path, news="Hamstring injury - Expected back 1 Aug", news_added="2099-07-25T09:00:00Z")
    write_gamma(analysis_root, p_start=0.1, p_start_gw=[0.1, 0.5, 0.9, 0.9, 0.9, 0.9])
    assert run(data_root, analysis_root) == 1
    assert "back_gw stale" in capsys.readouterr().err


def test_ep_leaves_an_unreadable_return_date_to_the_analyst(tmp_path):
    data_root, analysis_root = seed_unavailable(
        tmp_path, news="Hamstring injury - Expected back late Aug")
    write_gamma(analysis_root, p_start=0.1, p_start_gw=[0.1, 0.5, 0.9, 0.9, 0.9, 0.9])
    assert run(data_root, analysis_root) == 0


@pytest.mark.parametrize("status, chance, shown", [
    ("d", 0, "0"), ("i", None, "none"), ("i", 25, "25"), ("s", 75, "75"),
])
def test_ep_refuses_on_either_the_status_or_a_zero_chance(tmp_path, capsys, status, chance, shown):
    data_root, analysis_root = seed_unavailable(
        tmp_path, status=status, chance=chance, news="Knock - Unknown return date")
    write_gamma(analysis_root, p_start=0.3)
    assert run(data_root, analysis_root) == 1
    assert f"status {status}, chance {shown}, back_gw none" in capsys.readouterr().err


@pytest.mark.parametrize("status, chance", [("d", 25), ("d", None), ("a", None), ("a", 100)])
def test_ep_accepts_a_start_chance_for_a_player_not_ruled_out(tmp_path, status, chance):
    data_root, analysis_root = seed_unavailable(
        tmp_path, status=status, chance=chance, news="Knock - Unknown return date")
    write_gamma(analysis_root, p_start=0.3)
    assert run(data_root, analysis_root) == 0


def test_ep_check_refuses_the_same_row(tmp_path, capsys):
    data_root, analysis_root = seed_unavailable(tmp_path, news="Knee injury - Unknown return date")
    write_gamma(analysis_root, p_start=0.3)
    assert run(data_root, analysis_root, "--check") == 1
    assert "id 3 Gamma" in capsys.readouterr().err


def test_ep_allow_ruled_out_ids_keeps_the_listed_rows_and_warns(tmp_path, capsys):
    data_root, analysis_root = seed_unavailable(tmp_path, news="Knee injury - Unknown return date")
    write_gamma(analysis_root, p_start=0.3)
    assert run(data_root, analysis_root, "--allow-ruled-out-ids", "3") == 0
    err = capsys.readouterr().err
    assert "WARNING: --allow-ruled-out-ids" in err and "id 3 Gamma" in err
    written = json.loads((analysis_root / f"gw{GW}" / "players-MID.json").read_text(encoding="utf-8"))
    assert next(row for row in written if row["id"] == 3)["p_start"] == 0.3


def test_ep_allow_ruled_out_ids_does_not_cover_other_rows(tmp_path, capsys):
    data_root, analysis_root = seed_unavailable(tmp_path, news="Knee injury - Unknown return date")
    write_gamma(analysis_root, p_start=0.3)
    assert run(data_root, analysis_root, "--allow-ruled-out-ids", "1") == 1
    assert "id 3 Gamma" in capsys.readouterr().err


def replace_fixtures(data_root, kickoffs):
    """Replaces the gw N fixtures snapshot: (gameweek, kickoff) pairs for club 1."""
    SnapshotStore(data_root).save(GW, "fixtures", [
        fixture_payload(id=i, event=g, team_h=1, team_a=2, kickoff_time=kickoff)
        for i, (g, kickoff) in enumerate(kickoffs, start=1)
    ], "seed://test")


def test_ep_accepts_a_start_chance_when_a_gameweek_n_double_has_a_match_after_the_return(tmp_path):
    data_root, analysis_root = seed_unavailable(
        tmp_path, news="Hamstring injury - Expected back 17 Aug")
    replace_fixtures(data_root, [
        (3, "2099-08-15T14:00:00Z"), (3, "2099-08-18T19:00:00Z"), (4, "2099-08-23T14:00:00Z"),
    ])
    write_gamma(analysis_root, p_start=0.3, p_start_gw=[0.3, 0.6, 0.9, 0.9, 0.9, 0.9])
    assert run(data_root, analysis_root) == 0


def test_ep_refuses_when_the_club_has_no_gameweek_n_match(tmp_path, capsys):
    data_root, analysis_root = seed_unavailable(
        tmp_path, news="Hamstring injury - Expected back 16 Aug")
    replace_fixtures(data_root, [(4, "2099-08-23T14:00:00Z"), (5, "2099-08-30T14:00:00Z")])
    write_gamma(analysis_root, p_start=0.3, p_start_gw=[0.3, 0.6, 0.9, 0.9, 0.9, 0.9])
    assert run(data_root, analysis_root) == 1
    assert "back_gw 4" in capsys.readouterr().err


def test_ep_leaves_an_id_missing_from_the_bootstrap_to_the_unknown_id_refusal(tmp_path, capsys):
    data_root, analysis_root = seed_unavailable(tmp_path, news="Knee injury - Unknown return date")
    write_inputs(analysis_root, inputs_document(players=[
        {"id": 1, "name": "Alpha", "p_start": 0.9, "uncertainty": "LOW"},
        {"id": 99, "name": "Nobody", "p_start": 0.9, "uncertainty": "LOW"},
    ]))
    assert run(data_root, analysis_root) == 1
    err = capsys.readouterr().err
    assert "unknown player id 99" in err
    assert "ruled out" not in err


# --- the late pass: agents/late-check.md Call 2 ----------------------------

LATE_SPEC = (Path(__file__).resolve().parent.parent / "agents" / "late-check.md").read_text("utf-8")
KNEE = "Knee injury - Unknown return date"


def late_final(owned):
    slots = "\n".join(
        f"  - {{id: {pid}, name: P{pid}, position: {slot}, "
        f"captain: {str(slot == 1).lower()}, vice: {str(slot == 2).lower()}}}"
        for slot, pid in enumerate(owned, start=1))
    return ("# Final\n\n```yaml\n" f"gw: {GW}\n"
            "team_id: 1\nteam_value: 100.0\nbank: 0.0\nfree_transfers_banked: 1\n"
            f"chips_used: []\ntransfers_made: []\npicks:\n{slots}\n```\n")


def late_pass(tmp_path, monkeypatch, *, owned=(1, *range(101, 115)), pool_start=0.3, lock=True):
    """A decided gameweek whose weekly inputs passed `ep`; then the refreshed
    weekly bootstrap rules Gamma out. Returns the exit code of the spec's late
    `ep` command after the late pass has set Alpha to 0.5 and Gamma to
    `pool_start`."""
    data_root, analysis_root = seed_unavailable(tmp_path / "data", status="a", chance=None)
    write_gamma(analysis_root, p_start=0.3)
    assert run(data_root, analysis_root) == 0
    decision = tmp_path / "data" / "decisions" / f"gw{GW}"
    decision.mkdir(parents=True)
    (decision / "final.md").write_text(late_final(owned), encoding="utf-8")
    if lock:
        write_lock(analysis_root / f"gw{GW}", decision / LOCK_FILENAME, GW,
                   deadline=datetime(2099, 8, 14, tzinfo=UTC))
    store = SnapshotStore(data_root)
    refreshed = store.load(GW, "bootstrap")
    for element in refreshed["elements"]:
        if element["id"] == 3:
            element.update(status="i", chance_of_playing_next_round=0, news=KNEE)
    store.save(GW, "bootstrap", refreshed, "seed://test")
    late = tmp_path / "data" / "late" / "analysis" / f"gw{GW}"
    shutil.copytree(analysis_root / f"gw{GW}", late)
    document = json.loads((late / "inputs-MID.json").read_text(encoding="utf-8"))
    for row, value in zip(document["players"], (0.5, pool_start), strict=True):
        row["p_start"], row["p_start_gw"] = value, [value, *[row["p_start"]] * 5]
    (late / "inputs-MID.json").write_text(json.dumps(document), encoding="utf-8")
    [command] = re.findall(r"^uv run python -m fpl (ep --gw N .*?) +#", LATE_SPEC, re.M)
    argv = command.replace("--gw N", f"--gw {GW}").replace("gwN", f"gw{GW}").replace("POS", "MID")
    monkeypatch.chdir(tmp_path)
    return main([*argv.split(), "--history-from", "summaries"])


def test_the_late_pass_keeps_a_pool_player_ruled_out_after_the_decision_as_decided(
    tmp_path, capsys, monkeypatch
):
    assert late_pass(tmp_path, monkeypatch) == 0
    err = capsys.readouterr().err
    assert "WARNING: kept as decided: id 3 Gamma" in err and "back_gw none" in err
    written = json.loads((tmp_path / f"data/late/analysis/gw{GW}/players-MID.json").read_text("utf-8"))
    assert {row["id"]: row["p_start"] for row in written} == {1: 0.5, 3: 0.3}


def test_the_late_pass_refuses_a_ruled_out_player_whose_start_chance_it_changed(
    tmp_path, capsys, monkeypatch
):
    assert late_pass(tmp_path, monkeypatch, pool_start=0.4) == 1
    assert "id 3 Gamma" in capsys.readouterr().err


def test_the_late_pass_refuses_a_ruled_out_player_we_own(tmp_path, capsys, monkeypatch):
    assert late_pass(tmp_path, monkeypatch, owned=(3, *range(101, 115))) == 1
    assert "id 3 Gamma" in capsys.readouterr().err


def test_without_a_predictions_lock_nothing_is_kept_as_decided(tmp_path, capsys, monkeypatch):
    assert late_pass(tmp_path, monkeypatch, lock=False) == 1
    assert "id 3 Gamma" in capsys.readouterr().err
