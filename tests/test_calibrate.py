"""Calibration: joining analyst EP predictions against a completed round's
actuals. Pure logic over already-validated inputs — no network, no clock."""

from __future__ import annotations

import json

import pytest

from fpl.calibrate import load_predictions
from fpl.models import Position

POSITION_FILES = ("GKP", "DEF", "MID", "FWD")


def prediction_row(**overrides):
    row = {
        "id": 1,
        "name": "Alpha",
        "team": "TST",
        "price": 6.0,
        "p_start": 0.9,
        "ep_gw": [3.5, 3.2, 4.0, 3.6, 3.8, 3.7],
        "ep_total6": 21.8,
        "uncertainty": "LOW",
        "notes": "some analyst prose",
        "extra_diagnostic_field": {"nested": True},
    }
    row.update(overrides)
    return row


def write_analysis(tmp_path, rows_by_position):
    analysis_dir = tmp_path / "analysis" / "gw1"
    analysis_dir.mkdir(parents=True)
    for position in POSITION_FILES:
        rows = rows_by_position.get(position, [])
        (analysis_dir / f"players-{position}.json").write_text(
            json.dumps(rows), encoding="utf-8"
        )
    return analysis_dir


def test_load_predictions_tags_position_and_tolerates_extra_fields(tmp_path):
    analysis_dir = write_analysis(
        tmp_path,
        {
            "GKP": [prediction_row(id=1, name="Keeper")],
            "MID": [prediction_row(id=2, name="Mid", ep_gw=[5.0] * 6)],
        },
    )
    predictions = load_predictions(analysis_dir)
    by_id = {p.id: p for p in predictions}
    assert by_id[1].position is Position.GKP
    assert by_id[2].position is Position.MID
    assert by_id[2].predicted == 5.0
    assert by_id[1].p_start == 0.9


def test_load_predictions_refuses_missing_directory(tmp_path):
    with pytest.raises(ValueError, match="no analysis directory"):
        load_predictions(tmp_path / "analysis" / "gw9")


def test_load_predictions_refuses_missing_position_file(tmp_path):
    analysis_dir = write_analysis(tmp_path, {})
    (analysis_dir / "players-FWD.json").unlink()
    with pytest.raises(ValueError, match="players-FWD.json"):
        load_predictions(analysis_dir)


def test_load_predictions_refuses_duplicate_id_across_positions(tmp_path):
    analysis_dir = write_analysis(
        tmp_path,
        {"MID": [prediction_row(id=7)], "FWD": [prediction_row(id=7)]},
    )
    with pytest.raises(ValueError, match="7"):
        load_predictions(analysis_dir)


def test_load_predictions_refuses_row_with_empty_ep_gw(tmp_path):
    analysis_dir = write_analysis(tmp_path, {"MID": [prediction_row(ep_gw=[])]})
    with pytest.raises(ValueError, match="players-MID.json"):
        load_predictions(analysis_dir)


def test_load_predictions_refuses_unknown_uncertainty(tmp_path):
    analysis_dir = write_analysis(
        tmp_path, {"MID": [prediction_row(uncertainty="MEDIUM")]}
    )
    with pytest.raises(ValueError, match="players-MID.json"):
        load_predictions(analysis_dir)


# --- build_report: join --------------------------------------------------


def predictions(*rows):
    from fpl.calibrate import PlayerPrediction

    return tuple(PlayerPrediction.model_validate(row) for row in rows)


def live_of(*elements):
    from fpl.models import EventLive
    from tests.factories import event_live_payload

    return EventLive.model_validate(event_live_payload(list(elements)))


def test_report_joins_predictions_to_actuals_with_signed_error():
    from fpl.calibrate import build_report
    from tests.factories import live_element_payload

    report = build_report(
        predictions(
            prediction_row(id=1, position=3, ep_gw=[4.0] * 6),
            prediction_row(id=2, position=4, ep_gw=[6.5] * 6),
        ),
        live_of(
            live_element_payload(element_id=1, total_points=9),
            live_element_payload(element_id=2, total_points=2),
        ),
        match_round=1,
    )
    by_id = {line.id: line for line in report.players}
    assert by_id[1].error == pytest.approx(5.0)   # actual - predicted
    assert by_id[2].error == pytest.approx(-4.5)
    assert report.round == 1
    assert report.unmatched_prediction_ids == ()


def test_report_lists_unmatched_predictions_and_excludes_them_from_stats():
    from fpl.calibrate import build_report
    from tests.factories import live_element_payload

    report = build_report(
        predictions(
            prediction_row(id=1, position=3, ep_gw=[4.0] * 6),
            prediction_row(id=99, position=3),
        ),
        live_of(live_element_payload(element_id=1, total_points=4)),
        match_round=1,
    )
    assert report.unmatched_prediction_ids == (99,)
    assert [line.id for line in report.players] == [1]
    assert report.overall.n == 1


def test_report_refuses_when_nothing_matches():
    from fpl.calibrate import build_report
    from tests.factories import live_element_payload

    with pytest.raises(ValueError, match="no prediction matched"):
        build_report(
            predictions(prediction_row(id=99, position=3)),
            live_of(live_element_payload(element_id=1)),
            match_round=1,
        )


# --- build_report: aggregates ---------------------------------------------


def test_report_aggregates_by_position_uncertainty_and_price_band():
    from fpl.calibrate import build_report
    from tests.factories import live_element_payload

    report = build_report(
        predictions(
            prediction_row(id=1, position=3, price=4.9, uncertainty="LOW", ep_gw=[4.0] * 6),
            prediction_row(id=2, position=3, price=7.9, uncertainty="LOW", ep_gw=[2.0] * 6),
            prediction_row(id=3, position=4, price=8.0, uncertainty="HIGH", ep_gw=[6.0] * 6),
        ),
        live_of(
            live_element_payload(element_id=1, total_points=6),   # error +2
            live_element_payload(element_id=2, total_points=2),   # error  0
            live_element_payload(element_id=3, total_points=2),   # error -4
        ),
        match_round=1,
    )
    assert report.overall.n == 3
    assert report.overall.bias == pytest.approx(-2 / 3, abs=1e-3)
    assert report.overall.mae == pytest.approx(2.0)
    assert report.by_position["MID"].n == 2
    assert report.by_position["MID"].bias == pytest.approx(1.0)
    assert report.by_position["FWD"].mae == pytest.approx(4.0)
    assert "GKP" not in report.by_position          # empty groups omitted
    assert report.by_uncertainty["LOW"].n == 2
    assert report.by_uncertainty["HIGH"].n == 1
    assert report.by_price_band["<5.5"].n == 1
    assert report.by_price_band["5.5-7.9"].n == 1
    assert report.by_price_band[">=8.0"].n == 1


def test_report_scores_minutes_model_with_brier():
    from fpl.calibrate import build_report
    from tests.factories import live_element_payload

    report = build_report(
        predictions(
            prediction_row(id=1, position=3, p_start=0.9),
            prediction_row(id=2, position=3, p_start=0.4),
        ),
        live_of(
            live_element_payload(element_id=1, starts=1),
            live_element_payload(element_id=2, starts=0, minutes=0),
        ),
        match_round=1,
    )
    minutes = report.minutes
    assert minutes.n == 2
    assert minutes.expected_starts == pytest.approx(1.3)
    assert minutes.actual_starts == 1
    assert minutes.brier == pytest.approx(((0.9 - 1) ** 2 + (0.4 - 0) ** 2) / 2, abs=1e-4)


# --- build_report: squad section -------------------------------------------


def squad_picks(captain=1, vice=2):
    from fpl.state import picks_from_ids

    return picks_from_ids(list(range(1, 16)), captain=captain, vice=vice)


def full_squad_inputs():
    """15 predicted players at 3.0 EP each; actuals are 2 everywhere except
    id 5 (XI-best, 9), id 1 the captain (4), and id 12 (bench-best, 11)."""
    from tests.factories import live_element_payload

    rows = predictions(
        *[prediction_row(id=i, name=f"P{i}", position=3, ep_gw=[3.0] * 6) for i in range(1, 16)]
    )
    actual = {i: 2 for i in range(1, 16)} | {5: 9, 1: 4, 12: 11}
    live = live_of(
        *[live_element_payload(element_id=i, total_points=actual[i]) for i in range(1, 16)]
    )
    return rows, live


def test_report_squad_totals_double_captain_and_find_hindsight_captain():
    from fpl.calibrate import build_report

    rows, live = full_squad_inputs()
    report = build_report(rows, live, match_round=1, picks=squad_picks())
    squad = report.squad
    assert squad is not None
    # XI predicted: 11 x 3.0 + captain 3.0 again = 36.0
    assert squad.predicted_xi_total == pytest.approx(36.0)
    # XI actual: 9 x 2 + 9 + 4, + captain's 4 again = 35
    assert squad.actual_xi_total == 35
    assert squad.captain.chosen_id == 1
    assert squad.captain.chosen_actual == 4
    assert squad.captain.hindsight_best_id == 5      # bench 11-pointer excluded
    assert squad.captain.forgone == 5
    assert squad.bench_points_stranded == 11 + 2 + 2 + 2


def absent_starter_inputs():
    """The squad of `full_squad_inputs` in real positions (3-5-2), with the
    defender in slot 3 absent: only the defender on the bench may replace him."""
    from tests.factories import live_element_payload

    roles = [1, 2, 2, 2, 3, 3, 3, 3, 3, 4, 4, 1, 3, 2, 4]
    rows = predictions(*[prediction_row(id=i, name=f"P{i}", position=role, ep_gw=[3.0] * 6)
                         for i, role in enumerate(roles, start=1)])
    live = live_of(*[live_element_payload(
        element_id=i, total_points=0 if i == 3 else i, minutes=0 if i == 3 else 90)
        for i in range(1, 16)])
    return rows, live


def test_report_squad_actual_counts_automatic_substitutions():
    from fpl.calibrate import build_report

    rows, live = absent_starter_inputs()
    squad = build_report(rows, live, match_round=1, picks=squad_picks()).squad
    # 1-11 less slot 3, plus the captain's 1 again, plus defender 14
    assert squad.actual_xi_total == 66 - 3 + 1 + 14
    assert squad.bench_points_stranded == 12 + 13 + 15
    assert [(s.out, s.into) for s in squad.auto_subs] == [(3, 14)]
    assert squad.players[13].role == "bench"        # the rows stay as named


def test_report_squad_actual_follows_the_chip_and_the_prediction_does_not():
    from fpl.calibrate import build_report

    rows, live = full_squad_inputs()
    triple = build_report(rows, live, match_round=1, picks=squad_picks(), chip="3xc").squad
    boost = build_report(rows, live, match_round=1, picks=squad_picks(), chip="bboost").squad
    assert (triple.actual_xi_total, triple.bench_points_stranded) == (39, 17)
    assert (boost.actual_xi_total, boost.bench_points_stranded) == (52, 0)
    assert triple.predicted_xi_total == boost.predicted_xi_total == pytest.approx(36.0)


def test_a_ledger_without_the_newer_fields_still_loads(tmp_path):
    from fpl.calibrate import build_report, load_report

    rows, live = full_squad_inputs()
    document = json.loads(
        build_report(rows, live, match_round=1, picks=squad_picks()).model_dump_json())
    del document["transfers"]
    for key in ("chip", "auto_subs", "armband_id", "account"):
        del document["squad"][key]
    path = tmp_path / "gw1-calibration.json"
    path.write_text(json.dumps(document), encoding="utf-8")
    report = load_report(path)
    assert report.transfers is None and report.squad.account is None
    assert report.squad.actual_xi_total == 35


def test_report_without_picks_has_no_squad_section():
    from fpl.calibrate import build_report

    rows, live = full_squad_inputs()
    report = build_report(rows, live, match_round=1)
    assert report.squad is None


def test_report_warns_on_squad_pick_without_prediction():
    from fpl.calibrate import build_report

    rows, live = full_squad_inputs()
    rows = tuple(row for row in rows if row.id != 3)
    report = build_report(rows, live, match_round=1, picks=squad_picks())
    assert any("3" in warning for warning in report.warnings)
    assert report.squad.predicted_xi_total == pytest.approx(33.0)
    assert report.squad.actual_xi_total == 35       # actuals unaffected


# --- build_report: defcon sample -------------------------------------------


def test_report_defcon_sample_uses_position_thresholds_and_minutes_floor():
    from fpl.calibrate import build_report
    from tests.factories import live_element_payload

    report = build_report(
        predictions(
            prediction_row(id=1, position=2),   # DEF, dc 10 -> hit at threshold
            prediction_row(id=2, position=3),   # MID, dc 11 -> miss (needs 12)
            prediction_row(id=3, position=1),   # GKP -> not eligible
            prediction_row(id=4, position=4),   # FWD, 59 minutes -> excluded
        ),
        live_of(
            live_element_payload(element_id=1, defensive_contribution=10),
            live_element_payload(element_id=2, defensive_contribution=11),
            live_element_payload(element_id=3, defensive_contribution=14),
            live_element_payload(element_id=4, defensive_contribution=14, minutes=59),
        ),
        match_round=1,
    )
    by_id = {line.id: line for line in report.defcon}
    assert set(by_id) == {1, 2}
    assert by_id[1].threshold == 10 and by_id[1].hit is True
    assert by_id[2].threshold == 12 and by_id[2].hit is False


# --- cumulative -------------------------------------------------------------


def small_report(match_round, points):
    from fpl.calibrate import build_report
    from tests.factories import live_element_payload

    return build_report(
        predictions(prediction_row(id=1, position=3, ep_gw=[4.0] * 6, p_start=1.0)),
        live_of(live_element_payload(element_id=1, total_points=points)),
        match_round=match_round,
    )


def test_report_pools_cumulative_stats_across_rounds():
    from fpl.calibrate import build_report
    from tests.factories import live_element_payload

    prior = small_report(1, points=6)                       # error +2
    report = build_report(
        predictions(prediction_row(id=1, position=3, ep_gw=[4.0] * 6, p_start=1.0)),
        live_of(live_element_payload(element_id=1, total_points=0)),   # error -4
        match_round=2,
        prior_reports=(prior,),
    )
    cumulative = report.cumulative
    assert cumulative.rounds == (1, 2)
    assert cumulative.overall.n == 2
    assert cumulative.overall.bias == pytest.approx(-1.0)
    assert cumulative.overall.mae == pytest.approx(3.0)
    assert cumulative.by_position["MID"].n == 2


def test_report_refuses_duplicate_round_in_priors():
    from fpl.calibrate import build_report
    from tests.factories import live_element_payload

    prior = small_report(2, points=6)
    with pytest.raises(ValueError, match="round 2"):
        build_report(
            predictions(prediction_row(id=1, position=3)),
            live_of(live_element_payload(element_id=1)),
            match_round=2,
            prior_reports=(prior,),
        )


def test_load_report_round_trips_and_gates_schema_version(tmp_path):
    from fpl.calibrate import load_report

    report = small_report(1, points=6)
    path = tmp_path / "gw1-calibration.json"
    path.write_text(report.model_dump_json(), encoding="utf-8")
    assert load_report(path).round == 1

    stale = json.loads(report.model_dump_json())
    stale["schema_version"] = 99
    path.write_text(json.dumps(stale), encoding="utf-8")
    with pytest.raises(ValueError, match="schema_version"):
        load_report(path)


def test_report_carries_predictions_source_and_drift():
    from fpl.calibrate import build_report
    from tests.factories import live_element_payload

    report = build_report(
        predictions(prediction_row(id=1, position=3, ep_gw=[4.0] * 6)),
        live_of(live_element_payload(element_id=1, total_points=9)),
        match_round=1,
        predictions_source="commit b28927f1a2b3",
        drifted=("data/analysis/gw6/players-MID.json",),
    )
    assert report.predictions_source == "commit b28927f1a2b3"
    assert report.drifted == ("data/analysis/gw6/players-MID.json",)


def test_old_ledger_without_source_still_loads(tmp_path):
    from fpl.calibrate import load_report

    document = json.loads(small_report(1, points=6).model_dump_json())
    document.pop("predictions_source", None)
    document.pop("drifted", None)
    path = tmp_path / "gw1-calibration.json"
    path.write_text(json.dumps(document), encoding="utf-8")

    report = load_report(path)
    assert report.predictions_source == "worktree"
    assert report.drifted == ()


# --- squad misses ---------------------------------------------------------


def test_squad_misses_use_the_unrounded_error():
    from fpl.calibrate import build_report, squad_misses
    from tests.factories import live_element_payload

    ep = {i: 3.0 for i in range(1, 16)} | {1: 5.998, 2: 5.0}
    actual = {i: 3 for i in range(1, 16)} | {1: 9, 2: 8}
    rows = predictions(*[prediction_row(id=i, name=f"P{i}", position=3, ep_gw=[ep[i]] * 6)
                         for i in range(1, 16)])
    live = live_of(*[live_element_payload(element_id=i, total_points=actual[i])
                     for i in range(1, 16)])
    misses = squad_misses(build_report(rows, live, match_round=1, picks=squad_picks()))
    assert [(m.id, m.slot, m.error) for m in misses] == [(1, 1, pytest.approx(3.002))]


def test_squad_misses_skip_rows_without_prediction():
    from fpl.calibrate import build_report, squad_misses
    from tests.factories import live_element_payload

    rows = predictions(*[prediction_row(id=i, name=f"P{i}", position=3, ep_gw=[3.0] * 6)
                         for i in range(2, 16)])
    live = live_of(*[live_element_payload(element_id=i, total_points=12 if i < 3 else 3)
                     for i in range(1, 16)])
    misses = squad_misses(build_report(rows, live, match_round=1, picks=squad_picks()))
    assert [m.id for m in misses] == [2]


def test_squad_misses_without_squad_is_empty():
    from fpl.calibrate import build_report, squad_misses

    rows, live = full_squad_inputs()
    assert squad_misses(build_report(rows, live, match_round=1)) == ()


def test_aggregate_and_brier_are_public():
    from fpl.calibrate import Aggregate, PlayerLine, Uncertainty, aggregate, brier, grouped

    def line(id, error, p_start, started, position):
        return PlayerLine(
            id=id, name=f"P{id}", team="ARS", position=position, price=5.0,
            uncertainty=Uncertainty.LOW, p_start=p_start, predicted=4.0,
            actual=round(4.0 + error), error=error, minutes=90 if started else 0,
            started=started,
        )

    lines = [line(1, 1.0, 0.8, True, "MID"), line(2, -3.0, 0.3, False, "DEF")]
    assert aggregate(lines) == Aggregate(n=2, bias=-1.0, mae=2.0)
    assert brier(lines) == round((0.04 + 0.09) / 2, 4) == 0.065
    assert grouped(lines, lambda l: l.position) == {
        "MID": Aggregate(n=1, bias=1.0, mae=1.0),
        "DEF": Aggregate(n=1, bias=-3.0, mae=3.0),
    }


# --- heavy selling (monitoring only) ---------------------------------------

TOTAL_PLAYERS = 1_000_000


def decision_bootstrap(*elements, total_players=TOTAL_PLAYERS):
    from fpl.models import Bootstrap
    from tests.factories import bootstrap_payload

    return Bootstrap.model_validate(
        {**bootstrap_payload(elements=list(elements)), "total_players": total_players}
    )


def owned(id, *, pct=10.0, net_share=0.0):
    """A player owned by `pct`% of TOTAL_PLAYERS whose net transfers this
    event are `net_share` of his owners."""
    from tests.factories import player_payload

    owners = pct / 100 * TOTAL_PLAYERS
    net = round(net_share * owners)
    return player_payload(
        id=id, selected_by_percent=str(pct),
        transfers_in_event=max(net, 0), transfers_out_event=max(-net, 0),
    )


def heavy_selling_report(bootstrap, *rows):
    """rows: (id, p_start, predicted, actual, started)."""
    from fpl.calibrate import build_report
    from tests.factories import live_element_payload

    return build_report(
        predictions(*[
            prediction_row(id=i, position=3, p_start=p, ep_gw=[pred] * 6)
            for i, p, pred, _, _ in rows
        ]),
        live_of(*[
            live_element_payload(
                element_id=i, total_points=act, starts=int(started),
                minutes=90 if started else 0,
            )
            for i, _, _, act, started in rows
        ]),
        match_round=1,
        decision_bootstrap=bootstrap,
    )


def test_heavy_selling_splits_heavily_sold_from_the_rest_of_the_owned():
    bootstrap = decision_bootstrap(
        owned(1, net_share=-0.13),
        owned(2, net_share=-0.25),
        owned(3, net_share=-0.02),
        owned(4, net_share=+0.30),
    )
    check = heavy_selling_report(
        bootstrap,
        (1, 0.8, 4.0, 1, False),
        (2, 0.6, 3.0, 2, True),
        (3, 0.9, 5.0, 6, True),
        (4, 0.7, 2.0, 2, False),
    ).heavy_selling
    assert check.heavy_ids == (1, 2)
    assert (check.heavy.n, check.heavy.actual_starts) == (2, 1)
    assert check.heavy.expected_starts == pytest.approx(1.4)
    assert check.heavy.error == pytest.approx(-2.0)  # (-3 + -1) / 2
    assert (check.rest.n, check.rest.actual_starts) == (2, 1)
    assert check.rest.expected_starts == pytest.approx(1.6)
    assert check.rest.error == pytest.approx(0.5)  # (+1 + 0) / 2


def test_heavy_selling_boundary_at_exactly_minus_ten_percent_counts():
    check = heavy_selling_report(
        decision_bootstrap(owned(1, net_share=-0.10), owned(2, net_share=-0.099)),
        (1, 0.8, 4.0, 4, True),
        (2, 0.8, 4.0, 4, True),
    ).heavy_selling
    assert check.heavy_ids == (1,)
    assert check.rest.n == 1


def test_heavy_selling_leaves_out_players_owned_below_one_percent():
    check = heavy_selling_report(
        decision_bootstrap(owned(1, pct=0.9, net_share=-0.40), owned(2, pct=1.0)),
        (1, 0.8, 4.0, 4, True),
        (2, 0.8, 4.0, 4, True),
    ).heavy_selling
    assert check.heavy.n == 0
    assert check.rest.n == 1


def test_heavy_selling_ignores_predictions_missing_from_the_bootstrap():
    check = heavy_selling_report(
        decision_bootstrap(owned(1, net_share=-0.13)),
        (1, 0.8, 4.0, 4, True),
        (2, 0.8, 4.0, 4, True),
    ).heavy_selling
    assert (check.heavy.n, check.rest.n) == (1, 0)


def test_heavy_selling_is_empty_when_no_transfers_have_been_made():
    check = heavy_selling_report(
        decision_bootstrap(owned(1), owned(2)),
        (1, 0.8, 4.0, 4, True),
        (2, 0.8, 4.0, 4, True),
    ).heavy_selling
    assert check.heavy_ids == ()
    assert check.heavy.n == 0
    assert check.heavy.expected_starts == 0
    assert check.heavy.error is None
    assert check.rest.n == 2


def test_heavy_selling_skipped_without_a_decision_bootstrap():
    report = heavy_selling_report(None, (1, 0.8, 4.0, 4, True))
    assert report.heavy_selling is None
    assert report.warnings == ()


def test_heavy_selling_skipped_with_a_warning_without_total_players():
    report = heavy_selling_report(
        decision_bootstrap(owned(1, net_share=-0.13), total_players=None),
        (1, 0.8, 4.0, 4, True),
    )
    assert report.heavy_selling is None
    assert any("total_players" in warning for warning in report.warnings)


def test_heavy_selling_skipped_with_a_warning_without_transfer_counts():
    from tests.factories import player_payload

    report = heavy_selling_report(
        decision_bootstrap(player_payload(id=1, selected_by_percent="10.0")),
        (1, 0.8, 4.0, 4, True),
    )
    assert report.heavy_selling is None
    assert any("transfer counts" in warning for warning in report.warnings)


def test_old_ledger_without_heavy_selling_still_loads(tmp_path):
    from fpl.calibrate import load_report

    document = json.loads(small_report(1, points=6).model_dump_json())
    document.pop("heavy_selling", None)
    path = tmp_path / "gw1-calibration.json"
    path.write_text(json.dumps(document), encoding="utf-8")
    assert load_report(path).heavy_selling is None


# --- condition tracking ---------------------------------------------------


def four_players(points=(1, 5, 4, 3)):
    """Four MIDs predicted 3.0: errors −2, +2, +1, 0 by default."""
    from tests.factories import live_element_payload

    rows = predictions(*[prediction_row(id=i, name=f"P{i}", position=3, ep_gw=[3.0] * 6)
                         for i in (1, 2, 3, 4)])
    live = live_of(*[live_element_payload(element_id=i, total_points=p)
                     for i, p in zip((1, 2, 3, 4), points, strict=True)])
    return rows, live


def test_report_records_each_players_condition_readings_and_splits_the_error():
    from fpl.calibrate import ConditionReading, build_report

    rows, live = four_players()
    conditions = {
        1: {"sold_own_form": ConditionReading(holds=True, values={"ratio": 0.4})},
        2: {"sold_own_form": ConditionReading(holds=False, values={"ratio": 1.0})},
        3: {"sold_own_form": ConditionReading(holds=False)},
        4: {"sold_own_form": ConditionReading(holds=None, values={"minutes": 30})},
    }
    report = build_report(rows, live, match_round=5, conditions=conditions)
    by_id = {line.id: line for line in report.players}
    assert by_id[1].conditions["sold_own_form"].values == {"ratio": 0.4}
    split, = report.condition_splits
    assert (split.code, split.flagged.n, split.rest.n, split.unread) == ("sold_own_form", 1, 2, 1)
    assert (split.flagged.error, split.rest.error) == (pytest.approx(-2.0), pytest.approx(1.5))
    assert split.diff == pytest.approx(-3.5)


def test_a_condition_nobody_holds_has_no_difference():
    from fpl.calibrate import ConditionReading, build_report

    rows, live = four_players()
    conditions = {i: {"bought_form": ConditionReading(holds=False)} for i in (1, 2, 3, 4)}
    split, = build_report(rows, live, match_round=5, conditions=conditions).condition_splits
    assert (split.flagged.n, split.flagged.error, split.diff) == (0, None, None)


def test_report_records_the_decision_moves_with_each_sides_error():
    from fpl.calibrate import ConditionReading, DecisionLine, MoveLine, build_report

    rows, live = four_players()
    decision = DecisionLine(
        free_transfers=3, source="gw4/final.md", chip=None,
        moves=(MoveLine(out=1, into=2, into_team="BBB"), MoveLine(out=9, into=3, into_team="CCC")),
        conditions={"ft_held": ConditionReading(holds=True, values={"free_transfers": 3})})
    report = build_report(rows, live, match_round=5, decision=decision)
    first, unpredicted = report.decision.moves
    assert (first.out_error, first.into_error, first.residual) == (
        pytest.approx(-2.0), pytest.approx(2.0), pytest.approx(4.0))
    assert (unpredicted.out_error, unpredicted.residual) == (None, None)
    assert report.decision.conditions["ft_held"].holds is True


def test_old_ledger_without_conditions_still_loads(tmp_path):
    from fpl.calibrate import load_report

    document = json.loads(small_report(1, points=6).model_dump_json())
    for key in ("condition_splits", "decision", "conditions_note"):
        document.pop(key, None)
    for line in document["players"]:
        line.pop("conditions", None)
    path = tmp_path / "gw1-calibration.json"
    path.write_text(json.dumps(document), encoding="utf-8")
    report = load_report(path)
    assert (report.decision, report.condition_splits) == (None, ())
    assert all(line.conditions == {} for line in report.players)
