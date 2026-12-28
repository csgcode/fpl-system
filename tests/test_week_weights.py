"""The weight of each gameweek in a six-gameweek transfer reading.

The oracle: weighing the gameweeks is the same as multiplying each week's EP
and band-low drop by its weight and counting the weeks equally. So every
transfer reading on a weighted view must equal the equal-weight reading on a
view scaled by hand, and the plan search must find what scoring every plan of
the scaled view finds."""

from __future__ import annotations

import json
import random
from dataclasses import replace

import pytest

from fpl import objective as objective_module
from fpl.chips import chip_tables
from fpl.models import Chip
from fpl.objective import (
    EQUAL_WEIGHTS,
    HORIZON,
    BandLow,
    Market,
    Move,
    bank_unlocks,
    best_lineup,
    boundary_pairs,
    captain_ranking,
    evaluate_plan,
    greedy_reference,
    legal_singles,
    linked_pairs,
    load_band_low,
    load_views,
    move_marginals,
    objective,
    week_weights,
)
from fpl.plan_search import bench_value, bench_weights, cut_view, grade_plan, read_plans
from fpl.store import SnapshotStore
from fpl.transfer_bar import TransferBar
from tests.test_objective_cli import GW, repo, run  # noqa: F401
from tests.test_plan_search import LAYOUT, SQUAD, Brute, D, F, M, random_case, row, sides

TILTED = (1.5, 1.3, 1.1, 0.9, 0.7, 0.5)
# Far from equal, and not falling with the week: no reading may rely on order.
UNEVEN = (0.3, 2.2, 0.9, 1.1, 0.1, 1.4)


def weigh(view, weights):
    return {pid: replace(row, week_weights=weights) for pid, row in view.items()}


def scale(view, weights):
    return {pid: replace(row, ep_gw=tuple(w * ep for w, ep in zip(weights, row.ep_gw)))
            for pid, row in view.items()}


def scale_band(band, weights):
    return BandLow({pid: tuple(w * d for w, d in zip(weights, drops))
                    for pid, drops in band.weeks.items()})


def dense_case(seed):
    """`random_case` with EP in every gameweek."""
    rng = random.Random(seed)
    blend, prior, owned, bar, band = random_case(seed)
    blend = {pid: replace(row, ep_gw=tuple(rng.uniform(0, 7) for _ in range(HORIZON)))
             for pid, row in blend.items()}
    prior = {pid: replace(row, ep_gw=tuple(max(0.0, ep + rng.uniform(-1, 1))
                                           for ep in blend[pid].ep_gw))
             for pid, row in prior.items()}
    return blend, prior, owned, bar, band


# ------------------------------------------------------------ the setting


def test_the_setting_is_one_positive_weight_per_week_summing_to_the_horizon():
    assert week_weights(20, TILTED) == TILTED


def test_the_saved_weights_are_used_unless_the_setting_overrides_them():
    assert objective_module.HORIZON_WEIGHTS is None


@pytest.mark.parametrize("bad", [
    (1.0,) * 5, (1.0,) * 7, (1.2,) * 6, (0.0, 2.0, 1.0, 1.0, 1.0, 1.0),
    (-1.0, 3.0, 1.0, 1.0, 1.0, 1.0)])
def test_a_wrong_setting_refuses(bad):
    with pytest.raises(ValueError, match="week weights"):
        week_weights(20, bad)


def test_the_last_full_horizon_is_not_rescaled():
    assert week_weights(33, TILTED) == TILTED


@pytest.mark.parametrize("gw,left", [(34, 5), (36, 3), (37, 2), (38, 1)])
def test_near_the_season_end_the_weeks_left_sum_to_their_number(gw, left):
    found = week_weights(gw, TILTED)
    assert len(found) == HORIZON
    assert sum(found) == pytest.approx(left)
    assert found[left:] == (0.0,) * (HORIZON - left)
    assert [w / found[0] for w in found[:left]] == pytest.approx(
        [w / TILTED[0] for w in TILTED[:left]])


def test_the_last_gameweek_counts_once_whatever_the_setting():
    assert week_weights(38, TILTED)[0] == pytest.approx(1.0)


@pytest.mark.parametrize("gw", [1, 33, 34, 38])
def test_equal_weights_stay_exactly_one_for_every_week_left(gw):
    left = min(HORIZON, 38 - gw + 1)
    assert week_weights(gw, EQUAL_WEIGHTS)[:left] == (1.0,) * left


# ------------------------------------------------------- the six-week sums


def test_the_objective_weighs_each_weeks_points():
    blend, *_ = dense_case(1)
    points = [best_lineup(SQUAD, blend, k).points for k in range(HORIZON)]
    assert objective(SQUAD, weigh(blend, TILTED)) == pytest.approx(
        sum(w * p for w, p in zip(TILTED, points)))
    assert objective(SQUAD, blend) == sum(points)


def test_the_band_low_drop_is_weighed_over_six_weeks_and_raw_in_one():
    drops = (0.6, 0.0, 0.2, 0.0, 0.0, 0.4)
    band = BandLow({2: drops}, TILTED)
    assert band.total(2) == pytest.approx(sum(w * d for w, d in zip(TILTED, drops)))
    assert band.net([Move(1, 2)]) == pytest.approx(band.total(2))
    assert band.week(2, 0) == 0.6
    assert band.week_net([Move(1, 2)], 0) == 0.6
    assert band.week_net([Move(2, 1)], 5) == -0.4


def test_the_bench_value_is_weighed():
    blend, *_ = dense_case(2)
    chances = bench_weights(SQUAD, blend)
    assert bench_value(SQUAD, weigh(blend, TILTED), chances) == pytest.approx(
        bench_value(SQUAD, scale(blend, TILTED), chances))


def scored(items):
    return [pytest.approx((s.move.out, s.move.into, s.blend, s.prior, s.drop, s.bank_after))
            for s in items]


def plain(items):
    return [(s.move.out, s.move.into, s.blend, s.prior, s.drop, s.bank_after) for s in items]


@pytest.mark.parametrize("weights", [TILTED, UNEVEN])
@pytest.mark.parametrize("seed", range(2000, 2030))
def test_every_transfer_reading_equals_the_reading_on_scaled_ep(seed, weights):
    blend, prior, owned, bar, band = (dense_case if seed % 2 else random_case)(seed)
    weighted = (weigh(blend, weights), weigh(prior, weights))
    by_hand = (scale(blend, weights), scale(prior, weights))
    band_w, band_h = BandLow(band.weeks, weights), scale_band(band, weights)

    singles = legal_singles(SQUAD, owned, *weighted, band_low=band_w)
    assert plain(singles) == scored(legal_singles(SQUAD, owned, *by_hand, band_low=band_h))
    for tie_break in (True, False):
        assert plain(greedy_reference(SQUAD, owned, *weighted, bar=bar, band_low=band_w,
                                      tie_break=tie_break)) == scored(
            greedy_reference(SQUAD, owned, *by_hand, bar=bar, band_low=band_h,
                             tie_break=tie_break))
    pairs = [linked_pairs(SQUAD, owned, *views, bar=bar, band_low=b)
             for views, b in ((weighted, band_w), (by_hand, band_h))]
    assert [(p.upgrade, p.funding) for p in pairs[0]] == [(p.upgrade, p.funding) for p in pairs[1]]
    assert [(p.blend, p.prior, p.drop) for p in pairs[0]] == [
        pytest.approx((p.blend, p.prior, p.drop)) for p in pairs[1]]
    unlocks = [bank_unlocks(SQUAD, owned, *views, bar=bar, band_low=b)
               for views, b in ((weighted, band_w), (by_hand, band_h))]
    assert [(u.move, u.extra) for u in unlocks[0]] == [(u.move, u.extra) for u in unlocks[1]]
    assert [(u.blend, u.prior) for u in unlocks[0]] == [
        pytest.approx((u.blend, u.prior)) for u in unlocks[1]]

    moves = [s.move for s in singles[:1]]
    assert plain(move_marginals(SQUAD, moves, owned, *weighted, band_low=band_w)) == scored(
        move_marginals(SQUAD, moves, owned, *by_hand, band_low=band_h))
    for chip in (None, "wildcard"):
        mine, theirs = (evaluate_plan(SQUAD, moves, owned, *views, chip=chip, bar=bar, band_low=b)
                        for views, b in ((weighted, band_w), (by_hand, band_h)))
        assert (*mine.baseline, *mine.gain, *mine.reference_gain,
                *mine.blend_reference_gain) == pytest.approx(
            (*theirs.baseline, *theirs.gain, *theirs.reference_gain,
             *theirs.blend_reference_gain))
        assert bool(mine.verdict_reasons) == bool(theirs.verdict_reasons)

    mine, theirs = (read_plans(SQUAD, moves, owned, *views, bar=bar, band_low=b)
                    for views, b in ((weighted, band_w), (by_hand, band_h)))
    assert {n: (p.moves, pytest.approx((p.blend, p.prior, *p.charge)))
            for n, p in theirs.search.best.items()} == {
        n: (p.moves, (p.blend, p.prior, *p.charge)) for n, p in mine.search.best.items()}
    assert mine.verdict == theirs.verdict
    assert mine.door.state == theirs.door.state
    if mine.door.plan is not None:
        assert mine.door.default.moves == theirs.door.default.moves
        assert (mine.door.plan.net, mine.door.cut.net, mine.door.best_cut.net) == pytest.approx(
            (theirs.door.plan.net, theirs.door.cut.net, theirs.door.best_cut.net))


@pytest.mark.parametrize("block", range(6))
def test_the_weighted_search_finds_what_scoring_every_plan_finds(block):
    met = set()
    for seed in range(5000 + block * 25, 5000 + block * 25 + 25):
        weights = TILTED if seed % 2 else UNEVEN
        blend, prior, owned, bar, band = random_case(seed)
        found = read_plans(SQUAD, None, owned, weigh(blend, weights), weigh(prior, weights),
                           bar=bar, band_low=BandLow(band.weeks, weights)).search
        best, recommended = Brute(SQUAD, owned, scale(blend, weights), scale(prior, weights), bar,
                                  scale_band(band, weights)).run(found.sizes)
        assert {n: sides(p) for n, p in found.best.items()} == best, seed
        assert (sides(found.recommended) if found.recommended else None) == recommended, seed
        met |= set(best)
    assert met == {1, 2, 3}


def test_a_negative_ep_does_not_break_the_weighted_search():
    """Selling all three forwards empties their place while the flexible places
    hold negative players: the first forward bought fills the place, the next
    two each push a negative player out. The bound allows for that only when
    the amount that lifts the negative EP to zero is weighed with it."""
    layout = [*LAYOUT, F, F, F, M, M, M]
    eps = [-4.0] * len(LAYOUT) + [5.0] * 3 + [4.5] * 3
    eps[LAYOUT.index(D)] = 12.0  # the captain, whatever is bought
    view = {pid: row(pid, position, [ep] + [0.0] * (HORIZON - 1), club=pid)
            for pid, (position, ep) in enumerate(zip(layout, eps), start=1)}
    owned = Market({pid: view[pid].price for pid in SQUAD}, 0, 3, "relayed")
    found = read_plans(SQUAD, None, owned, weigh(view, TILTED), weigh(view, TILTED)).search
    best, _ = Brute(SQUAD, owned, scale(view, TILTED), scale(view, TILTED), TransferBar(),
                    BandLow()).run(found.sizes)
    assert best[3][1] == {16, 17, 18}
    assert {n: sides(p) for n, p in found.best.items()} == best


def test_the_cut_view_of_the_plan_door_keeps_the_weights():
    blend, *_ = dense_case(3)
    assert {row.week_weights for row in cut_view(weigh(blend, TILTED), SQUAD).values()} == {TILTED}


# ---------------------------------------------------- single-week readings


def test_single_week_readings_do_not_change_with_the_weights():
    blend, prior, owned, _, band = dense_case(7)
    owned = replace(owned, bank=100)
    weighted, weighted_prior = weigh(blend, UNEVEN), weigh(prior, UNEVEN)
    band_w = BandLow(band.weeks, UNEVEN)
    for k in range(HORIZON):
        lineup = best_lineup(SQUAD, blend, k)
        assert best_lineup(SQUAD, weighted, k) == lineup
        assert captain_ranking(lineup, weighted, k, band_low=band_w) == captain_ranking(
            lineup, blend, k, band_low=band)
        assert boundary_pairs(SQUAD, lineup, weighted, k) == boundary_pairs(
            SQUAD, lineup, blend, k)
    chips = [Chip(name=name, start_event=2, stop_event=19)
             for name in ("freehit", "bboost")]
    assert chip_tables(SQUAD, owned, weighted, weighted_prior, gw=10, chips=chips, used=[]) == \
        chip_tables(SQUAD, owned, blend, prior, gw=10, chips=chips, used=[])


def test_a_free_hit_plan_is_scored_on_its_gameweek_alone_unweighed():
    for seed in range(20):
        blend, prior, owned, bar, band = dense_case(seed)
        singles = legal_singles(SQUAD, owned, blend, prior)
        if singles:
            break
    move = singles[0].move
    band = BandLow({move.into: (0.5,) * HORIZON}, UNEVEN)
    report = evaluate_plan(SQUAD, [move], owned, weigh(blend, UNEVEN), weigh(prior, UNEVEN),
                           chip="freehit", bar=bar, band_low=band)
    after = [move.into if pid == move.out else pid for pid in SQUAD]
    gain = best_lineup(after, blend, 0).points - best_lineup(SQUAD, blend, 0).points - 0.5
    assert report.gain[0] == pytest.approx(gain)
    assert report.drop == pytest.approx(0.5)
    assert report.baseline[0] == pytest.approx(best_lineup(SQUAD, blend, 0).points)


# ------------------------------------------------------------- the report


def test_the_report_names_the_weights_only_when_they_differ(repo, monkeypatch, capsys):  # noqa: F811
    monkeypatch.setattr(objective_module, "HORIZON_WEIGHTS", EQUAL_WEIGHTS)
    run()
    equal = capsys.readouterr().out
    run("--format", "json")
    equal_json = json.loads(capsys.readouterr().out)
    assert equal.splitlines()[1].startswith("week weights: equal (set by HORIZON_WEIGHTS")
    assert "week_weights" not in equal_json
    assert equal_json["week_weights_from"]["source"] == "setting"

    monkeypatch.setattr(objective_module, "HORIZON_WEIGHTS", TILTED)
    run()
    tilted = capsys.readouterr().out
    line = tilted.splitlines()[1]
    assert line.startswith(f"week weights: GW{GW} 1.500, GW{GW + 1} 1.300, ")
    assert "sum 6" in line
    run("--format", "json")
    document = json.loads(capsys.readouterr().out)
    assert document["week_weights"] == {str(GW + k): w for k, w in enumerate(TILTED)}

    def of(out, start):
        return [text for text in out.splitlines() if text.startswith(start)]
    assert of(tilted, f"GW{GW} XI") == of(equal, f"GW{GW} XI")
    assert document["xi"] == equal_json["xi"]
    assert document["chips"] == equal_json["chips"]


def test_both_views_and_the_band_table_load_with_the_same_weights(repo, monkeypatch):  # noqa: F811
    monkeypatch.setattr(objective_module, "HORIZON_WEIGHTS", TILTED)
    store, root = SnapshotStore(repo / "data" / "raw"), repo / "data" / "analysis"
    blend, prior = load_views(store, root, GW)
    assert blend and prior
    assert {row.week_weights for view in (blend, prior) for row in view.values()} == {TILTED}
    assert load_band_low(store, root, GW).week_weights == TILTED
