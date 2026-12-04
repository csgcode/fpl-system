"""The transfer-bar conditions as the calibration ledger records them, and
the pooled read-only re-test `fpl conditions` (docs/ep-model.md §7)."""

from __future__ import annotations

import json
import math

import pytest

from fpl.__main__ import main
from fpl.calibrate import (
    Aggregate,
    CalibrationReport,
    ConditionReading,
    DecisionLine,
    MinutesCalibration,
    MoveLine,
    PlayerLine,
    Uncertainty,
)
from fpl.condition_check import Unit, pooled, read_conditions, read_decision, split_fit
from fpl.season_store import History, sync
from fpl.store import SnapshotStore
from tests.test_plan import bootstrap
from tests.test_plan_cli import squad_slots, state_block
from tests.test_season_store import Season

_ZERO = Aggregate(n=0, bias=0.0, mae=0.0)


# ------------------------------------------------------------ the fit


def test_the_difference_is_flagged_minus_rest_with_one_error_per_cluster_kind():
    units = [Unit(-2.0, True, "A", 1), Unit(-4.0, True, "B", 2),
             Unit(1.0, False, "A", 2), Unit(3.0, False, "B", 1)]
    fit = split_fit(units)
    assert (fit.n_flagged, fit.n_rest, fit.diff) == (2, 2, pytest.approx(-5.0))
    # Club A's scores are +0.5 and +0.5, club B's −0.5 and −0.5; each round
    # holds one of each, so they cancel.
    assert fit.se_club == pytest.approx(math.sqrt(2))
    assert fit.se_gw == pytest.approx(0.0)
    assert (fit.clubs, fit.rounds) == (2, 2)


def test_no_difference_without_both_groups_and_no_error_from_one_cluster():
    assert split_fit([Unit(1.0, False, "A", 1), Unit(2.0, False, "B", 2)]).diff is None
    one_club = split_fit([Unit(-1.0, True, "A", 1), Unit(1.0, False, "A", 2)])
    assert one_club.diff == pytest.approx(-2.0)
    assert (one_club.se_club, one_club.clubs) == (None, 1)
    assert one_club.se_gw is not None


# ---------------------------------------------------------- pooled ledgers


def line(pid, error, team, **conditions) -> PlayerLine:
    return PlayerLine(
        id=pid, name=f"P{pid}", team=team, position="MID", price=5.0,
        uncertainty=Uncertainty.MED, p_start=0.9, predicted=3.0, actual=0, error=error,
        minutes=90, started=True,
        conditions={code: ConditionReading(holds=holds) for code, holds in conditions.items()})


def ledger(rnd, players, decision=None) -> CalibrationReport:
    return CalibrationReport(
        round=rnd, players=tuple(players), unmatched_prediction_ids=(), overall=_ZERO,
        by_position={}, by_uncertainty={}, by_price_band={},
        minutes=MinutesCalibration(n=0, brier=0.0, expected_starts=0.0, actual_starts=0),
        decision=decision)


def decision(free, *moves, chip=None) -> DecisionLine:
    return DecisionLine(
        free_transfers=free, source="final.md", chip=chip,
        moves=tuple(MoveLine(out=o, into=i, into_team=t, out_error=oe, into_error=ie)
                    for o, i, t, oe, ie in moves),
        conditions={"ft_held": ConditionReading(holds=free >= 3)})


LEDGERS = [
    ledger(5, [line(1, -2.0, "A", sold_own_form=True), line(2, 1.0, "A", sold_own_form=False),
               line(3, 0.0, "B", sold_own_form=None)],
           decision(3, (1, 2, "A", -2.0, 1.0))),
    ledger(6, [line(1, -4.0, "B", sold_own_form=True), line(2, 3.0, "B", sold_own_form=False)],
           decision(1, (2, 1, "B", 3.0, -4.0))),
    ledger(7, [line(1, 9.0, "C")],
           decision(4, (5, 6, "C", 0.0, 1.0), chip="wildcard")),
]


def test_each_player_condition_pools_every_ledger_that_read_it():
    by_code = {split.code: split for split in pooled(LEDGERS)}
    own = by_code["sold_own_form"]
    assert (own.unit, own.fit.n_flagged, own.fit.n_rest, own.unread) == ("player", 2, 2, 1)
    assert own.fit.diff == pytest.approx(-5.0)
    assert own.rounds_read == (5, 6)


def test_free_transfers_held_compare_the_moves_made_with_three_or_more_against_the_rest():
    held = {split.code: split for split in pooled(LEDGERS)}["ft_held"]
    # The wildcard week's moves are left out; each move's residual is the
    # bought player's error minus the sold player's.
    assert (held.unit, held.fit.n_flagged, held.fit.n_rest) == ("move", 1, 1)
    assert held.fit.diff == pytest.approx(3.0 - (-7.0))


def write_ledgers(root, reports):
    root.mkdir(parents=True, exist_ok=True)
    for report in reports:
        (root / f"gw{report.round}-calibration.json").write_text(report.model_dump_json())


def test_the_command_prints_one_line_per_condition_and_writes_nothing(tmp_path, capsys):
    retro = tmp_path / "retro"
    write_ledgers(retro, LEDGERS)
    before = sorted(p.name for p in retro.iterdir())
    assert main(["conditions", "--gw", "8", "--retro-root", str(retro)]) == 0
    out = capsys.readouterr().out.splitlines()
    assert out[0] == f"ledgers: rounds 5-7 from {retro}; conditions read in 5, 6"
    own = next(row for row in out if row.startswith("sold_own_form "))
    assert own.startswith("sold_own_form (players): flagged n 2, err -3.00 | "
                          "rest n 2, err +2.00 | diff -5.00")
    assert "(2 clubs)" in own and "(2 GWs)" in own and own.endswith("| n/a 1")
    assert any(row.startswith("ft_held (moves): flagged n 1") for row in out)
    assert sorted(p.name for p in retro.iterdir()) == before


def test_the_command_reads_only_ledgers_before_the_gameweek(tmp_path, capsys):
    retro = tmp_path / "retro"
    write_ledgers(retro, LEDGERS)
    assert main(["conditions", "--gw", "6", "--retro-root", str(retro),
                 "--format", "json"]) == 0
    document = json.loads(capsys.readouterr().out)
    assert document["rounds"] == [5]
    own = next(s for s in document["conditions"] if s["code"] == "sold_own_form")
    assert (own["n_flagged"], own["n_rest"], own["diff"]) == (1, 1, pytest.approx(-3.0))


def test_the_command_says_so_when_no_ledger_recorded_a_condition(tmp_path, capsys):
    retro = tmp_path / "retro"
    write_ledgers(retro, [ledger(5, [line(1, 0.0, "A")])])
    assert main(["conditions", "--gw", "8", "--retro-root", str(retro)]) == 0
    assert "no ledger recorded a condition" in capsys.readouterr().out


def test_the_command_refuses_without_a_ledger(tmp_path, capsys):
    assert main(["conditions", "--gw", "8", "--retro-root", str(tmp_path / "none")]) == 1
    assert "no calibration ledgers" in capsys.readouterr().err


# ------------------------------------------------ reading a round's inputs


def test_a_rounds_conditions_are_read_on_the_season_store_and_the_model_rates(tmp_path):
    raw, db = tmp_path / "raw", tmp_path / "store" / "season.sqlite"
    Season().write(raw)
    sync(raw, db)
    analysis = tmp_path / "analysis" / "gw3"
    analysis.mkdir(parents=True)
    for name in ("GKP", "DEF", "FWD"):
        (analysis / f"players-{name}.json").write_text("[]")
    (analysis / "players-MID.json").write_text(json.dumps([
        {"id": 1, "ep_gw": [3.0] * 6, "p_start": 0.9, "rates": {"xg90": 0.5, "xa90": 0.0}}]))
    found = read_conditions(History("store", raw, db), SnapshotStore(raw), tmp_path / "analysis",
                            tmp_path / "retro", 3, [1])
    own = found[1]["sold_own_form"]
    # 0.81 xG over 180 minutes in rounds 1–2: 0.405 a 90 against a model 0.5.
    assert own.holds is False
    assert own.values["ratio"] == pytest.approx(0.81)
    assert found[1]["sold_club_form"].values["matches"] == 2
    assert found[1]["sold_points_form"].holds is None


def test_reading_a_rounds_conditions_refuses_without_its_bootstrap(tmp_path):
    with pytest.raises(FileNotFoundError):
        read_conditions(History("summaries", tmp_path / "raw"), SnapshotStore(tmp_path / "raw"),
                        tmp_path / "analysis", tmp_path / "retro", 3, [1])


def test_the_decision_is_the_free_transfers_held_and_the_moves_made(tmp_path):
    decisions = tmp_path / "decisions"
    for gw, swap, free in ((1, None, 3), (2, (12, 20), 1)):
        (decisions / f"gw{gw}").mkdir(parents=True)
        (decisions / f"gw{gw}" / "final.md").write_text(
            state_block(gw, squad_slots(swap), free_transfers=free))
    found = read_decision(decisions, bootstrap(), 2)
    assert (found.free_transfers, found.chip) == (3, None)
    assert found.source == str(decisions / "gw1" / "final.md")
    assert [(m.out, m.into, m.into_team) for m in found.moves] == [(12, 20, "T6")]
    held = found.conditions["ft_held"]
    assert (held.holds, held.values) == (True, {"free_transfers": 3})


def test_after_a_free_hit_the_moves_are_made_against_the_owned_squad(tmp_path):
    decisions = tmp_path / "decisions"
    free_hit = squad_slots((12, 20))
    for gw, text in (
        (1, state_block(1, squad_slots(), free_transfers=4)),
        (2, state_block(2, free_hit, chip="freehit", free_transfers=1)),
        (3, state_block(3, squad_slots((12, 20)))),
    ):
        (decisions / f"gw{gw}").mkdir(parents=True)
        (decisions / f"gw{gw}" / "final.md").write_text(text)
    found = read_decision(decisions, bootstrap(), 3)
    assert [(m.out, m.into) for m in found.moves] == [(12, 20)]
    assert (found.free_transfers, found.source) == (1, str(decisions / "gw2" / "final.md"))


def test_the_calibrate_table_prints_a_line_per_condition_and_the_decision(capsys):
    from fpl.__main__ import print_calibration
    from fpl.calibrate import build_report
    from tests.test_calibrate import four_players

    rows, live = four_players()
    conditions = {1: {"sold_own_form": ConditionReading(holds=True)},
                  2: {"sold_own_form": ConditionReading(holds=False)},
                  3: {"sold_own_form": ConditionReading(holds=None)}}
    report = build_report(rows, live, match_round=5, conditions=conditions,
                          decision=decision(3, (1, 2, "A", None, None)))
    print_calibration(report, "")
    out = capsys.readouterr().out.splitlines()
    assert ("condition sold_own_form: flagged n 1, err -2.00 | rest n 1, err +2.00 | "
            "diff -4.00 | n/a 1") in out
    assert ("decision: 3 free transfers held (ft_held holds); moves 1, in − out err +4.00"
            in out)


def test_calibrate_notes_the_condition_inputs_it_could_not_read(tmp_path, capsys):
    from tests.test_calibrate_cli import run, setup_round

    data_root, gateway, argv = setup_round(tmp_path)
    assert run(argv, data_root, gateway) == 0
    captured = capsys.readouterr()
    note = next(row for row in captured.out.splitlines() if row.startswith("conditions: "))
    assert "conditions not read" in note and "decision not read" in note
    assert "note: conditions not read" in captured.err
    document = json.loads((tmp_path / "retro" / "gw1-calibration.json").read_text())
    assert document["decision"] is None and document["conditions_note"] == note[12:]


def test_no_decision_without_an_earlier_final(tmp_path):
    decisions = tmp_path / "decisions"
    (decisions / "gw2").mkdir(parents=True)
    (decisions / "gw2" / "final.md").write_text(state_block(2, squad_slots()))
    with pytest.raises(ValueError, match="M < 2"):
        read_decision(decisions, bootstrap(), 2)
