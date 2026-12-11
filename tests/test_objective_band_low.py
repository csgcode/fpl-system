"""The band-low drop of promoted-club weeks (docs/ep-model.md §7): the table
built from fixtures.json and p_start_gw, its symmetric netting on every
move, and the captain ranking — over synthetic views and fixtures."""

from __future__ import annotations

import pytest

from fpl.ep import parse_fixtures
from fpl.models import Bootstrap
from fpl.objective import (
    NO_BAND,
    BandLow,
    Move,
    bank_unlocks,
    best_lineup,
    captain_ranking,
    evaluate_plan,
    greedy_reference,
    legal_singles,
    linked_pairs,
    move_marginals,
)
from tests.factories import bootstrap_payload, event_payload, player_payload, team_payload
from tests.test_objective import SQUAD, D, F, M, market, row, squad_view, with_pool

GW = 10
WEEKLY = 0.6  # a DEF with p_cs ≥ 0.15 and p_start 1.0: 4 × 0.15 × 1.0


def banded(*pids: int, weeks: int = 6, drop: float = WEEKLY) -> BandLow:
    return BandLow({pid: (drop,) * weeks + (0.0,) * (6 - weeks) for pid in pids})


# ------------------------------------------------------------ the table


def fixtures(rows):
    return parse_fixtures({
        "schema_version": 1, "gw": GW, "base_lambda": {"home": 1.54, "away": 1.33},
        "ratings": {c: {"att": 1.0, "defw": 1.0} for c in ("PRO", "OLD", "OTH")},
        "fixtures": [{"club": club, "gw": gw, "opp": "OTH", "venue": "H", "lambda_att": 1.2,
                      "lambda_def": 1.2, "p_cs": p_cs, "band": band}
                     for club, gw, p_cs, band in rows]})


def bootstrap():
    players = [player_payload(id=pid, team=team, element_type=position)
               for pid, team, position in ((1, 1, 1), (2, 1, 2), (3, 1, 3), (4, 1, 4), (5, 2, 2))]
    teams = [team_payload(id=1, short_name="PRO"), team_payload(id=2, short_name="OLD")]
    return Bootstrap.model_validate(bootstrap_payload(
        elements=players, teams=teams, events=[event_payload(id=GW, is_next=True)]))


def documents(p_start=(1.0, 0.5, 1.0, 1.0, 1.0, 1.0)):
    return [{"id": pid, "ep_gw": [3.0] * 6, "p_start_gw": list(p_start)} for pid in range(1, 6)]


def test_the_drop_is_cs_points_times_the_capped_p_cs_times_the_start_chance():
    table = BandLow.from_fixtures(documents(), fixtures(
        [("PRO", GW, 0.30, True), ("PRO", GW + 1, 0.10, True), ("PRO", GW + 2, 0.40, False),
         ("OLD", GW, 0.30, False)]), bootstrap(), GW)
    # GKP and DEF: 4 × min(0.15, p_cs) × p_start_gw[k]; p_cs 0.10 is below the cap.
    assert table.week(1, 0) == pytest.approx(0.6)
    assert table.week(2, 1) == pytest.approx(4 * 0.10 * 0.5)
    assert table.week(2, 2) == 0.0  # not banded
    assert table.week(3, 0) == pytest.approx(0.15)  # MID: one point a clean sheet
    assert table.week(5, 0) == 0.0  # his club is not banded


def test_a_forward_never_drops():
    table = BandLow.from_fixtures(documents(), fixtures([("PRO", GW, 0.30, True)]),
                                  bootstrap(), GW)
    assert table.week(4, 0) == 0.0 and table.total(4) == 0.0


def test_a_double_gameweek_drops_on_both_banded_rows_and_a_blank_on_none():
    table = BandLow.from_fixtures(documents(), fixtures(
        [("PRO", GW, 0.30, True), ("PRO", GW, 0.12, True), ("PRO", GW + 2, 0.30, True)]),
        bootstrap(), GW)
    assert table.week(2, 0) == pytest.approx(4 * 0.15 + 4 * 0.12)
    assert table.week(2, 1) == 0.0  # blank
    assert table.total(2) == pytest.approx(4 * 0.15 + 4 * 0.12 + 4 * 0.15)


def test_rows_outside_the_horizon_are_ignored():
    table = BandLow.from_fixtures(documents(), fixtures([("PRO", GW + 6, 0.30, True)]),
                                  bootstrap(), GW)
    assert table.total(2) == 0.0


def test_the_empty_table_drops_nothing():
    assert NO_BAND.week(1, 0) == 0.0
    assert NO_BAND.net([Move(1, 2)]) == 0.0


# ------------------------------------------------------------- moves


def bench_upgrade(ep_in=3.5):
    """DEF 6 (EP 2, benched) out, DEF 20 in: 3-5-2 becomes 4-4-2, the new
    DEF replacing a MID on EP 3, so ep_in − 3 a week on both readings (+3.0
    over six weeks at the default)."""
    view = with_pool(squad_view(), row(20, D, ep_in))
    return view, Move(6, 20)


def test_a_defender_bought_into_banded_weeks_fails_after_the_drop():
    view, move = bench_upgrade()
    band = banded(20)
    single = next(s for s in legal_singles(SQUAD, market(), view, view, band_low=band)
                  if s.move == move)
    assert single.drop == pytest.approx(3.6)
    assert (single.raw_blend, single.raw_prior) == (pytest.approx(3.0), pytest.approx(3.0))
    assert (single.blend, single.prior) == (pytest.approx(-0.6), pytest.approx(-0.6))
    assert not evaluate_plan(SQUAD, [move], market(), view, view).verdict_reasons
    report = evaluate_plan(SQUAD, [move], market(), view, view, band_low=band)
    assert any("fails the free gate" in reason for reason in report.verdict_reasons)
    assert report.drop == pytest.approx(3.6)
    assert report.gain == (pytest.approx(-0.6), pytest.approx(-0.6))


def test_the_drop_of_the_player_sold_is_netted_so_a_banded_swap_passes():
    view = with_pool(squad_view([5, 1, 4, 4, 4, 4, 4, 5, 5, 5, 3, 3, 6, 4, 1]),
                     row(20, D, 4.5))
    move = Move(3, 20)  # a starting DEF on EP 4 for one on EP 4.5: +3.0
    band = banded(3, 20)
    [marginal] = move_marginals(SQUAD, [move], market(), view, view, band_low=band)
    assert marginal.drop == pytest.approx(0.0)
    assert marginal.blend == pytest.approx(3.0)
    assert not evaluate_plan(SQUAD, [move], market(), view, view, band_low=band).verdict_reasons
    sold_only = banded(3)
    [selling] = move_marginals(SQUAD, [move], market(), view, view, band_low=sold_only)
    assert selling.drop == pytest.approx(-3.6) and selling.blend == pytest.approx(6.6)


def test_banking_passes_when_only_the_drop_makes_the_free_move_fail():
    view, _ = bench_upgrade()
    assert "further free move passes" in " ".join(
        evaluate_plan(SQUAD, [], market(), view, view).verdict_reasons)
    assert not evaluate_plan(SQUAD, [], market(), view, view, band_low=banded(20)).verdict_reasons


def test_the_greedy_reference_takes_the_move_that_wins_after_the_drop():
    view = with_pool(squad_view(), row(20, D, 3.5), row(21, D, 3.4))
    assert greedy_reference(SQUAD, market(), view, view)[0].move == Move(6, 20)
    [taken] = greedy_reference(SQUAD, market(), view, view, band_low=banded(20, drop=0.2))
    assert taken.move == Move(6, 21)


def test_a_freehit_drops_over_gw_n_only():
    view, move = bench_upgrade(ep_in=6.0)
    report = evaluate_plan(SQUAD, [move], market(), view, view, chip="freehit",
                           band_low=banded(20))
    assert report.drop == pytest.approx(WEEKLY)
    assert report.gain[0] == pytest.approx(3.0 - WEEKLY)


def test_a_bank_unlock_is_judged_after_the_drop():
    view = with_pool(squad_view(), row(20, D, 3.5, price=60))
    assert [u.move for u in bank_unlocks(SQUAD, market(), view, view)] \
        == [Move(6, 20), Move(7, 20)]
    assert bank_unlocks(SQUAD, market(), view, view, band_low=banded(20)) == []


def test_a_linked_pair_nets_the_drop_of_both_moves():
    view = with_pool(squad_view(), row(20, D, 6.0, price=60), row(21, M, 3.0, price=40))
    plain = linked_pairs(SQUAD, market(), view, view)
    dropped = linked_pairs(SQUAD, market(), view, view, band_low=banded(20, weeks=1))
    pair = next(p for p in dropped if (p.upgrade, p.funding) == (plain[0].upgrade,
                                                                 plain[0].funding))
    assert pair.drop == pytest.approx(WEEKLY)
    assert pair.blend == pytest.approx(plain[0].blend - WEEKLY)


# ------------------------------------------------------------- captain


def test_the_captain_ranking_nets_the_gw_n_drop():
    view = squad_view([1] * 15)
    view[13] = row(13, F, 6.0)
    view[3] = row(3, D, 6.3)
    lineup = best_lineup(SQUAD, view, 0)
    assert [r[0] for r in captain_ranking(lineup, view)[:2]] == [3, 13]
    ranked = captain_ranking(lineup, view, band_low=BandLow({3: (0.6, 0.6)}))
    assert [r[0] for r in ranked[:2]] == [13, 3]
    assert ranked[1][1] == pytest.approx(5.7)
    later = captain_ranking(lineup, view, k=2, band_low=BandLow({3: (0.6, 0.6)}))
    assert [r[0] for r in later[:2]] == [3, 13]
