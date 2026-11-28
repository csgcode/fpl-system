"""Per-gameweek chip table: the exact one-week Free Hit squad, Bench Boost
bench EP, chip windows from the bootstrap and the expiring-chip verdict —
over synthetic views (no real-player data)."""

from __future__ import annotations

import itertools
import random

import pytest

from fpl.chips import (
    ChipRow,
    best_free_hit,
    chip_tables,
    expiry_verdict,
    free_hit_moves,
)
from fpl.models import Chip, Position
from fpl.objective import (
    CLUB_LIMIT,
    SHAPE,
    Market,
    apply_moves,
    best_lineup,
    objective,
    squad_violations,
)
from fpl.state import ChipUse
from tests.test_objective import LAYOUT, SQUAD, row, squad_view

G, D, M, F = Position.GKP, Position.DEF, Position.MID, Position.FWD


def one_week(squad, view, k=0) -> float:
    return objective(squad, view, start=k, horizon=1)


def legal_squads(view, ids, budget, cost):
    by_position = {pos: [p for p in ids if view[p].position == pos] for pos in SHAPE}
    for gks in itertools.combinations(by_position[G], 2):
        for defs in itertools.combinations(by_position[D], 5):
            for mids in itertools.combinations(by_position[M], 5):
                for fwds in itertools.combinations(by_position[F], 3):
                    squad = gks + defs + mids + fwds
                    if sum(cost.get(p, view[p].price) for p in squad) <= budget \
                            and not squad_violations(list(squad), view):
                        yield squad


def brute_force(view, ids, k, budget, cost):
    by_position = {pos: [p for p in ids if view[p].position == pos] for pos in SHAPE}
    best = None
    for gks in itertools.combinations(by_position[G], 2):
        for defs in itertools.combinations(by_position[D], 5):
            for mids in itertools.combinations(by_position[M], 5):
                for fwds in itertools.combinations(by_position[F], 3):
                    squad = gks + defs + mids + fwds
                    if sum(cost.get(p, view[p].price) for p in squad) > budget:
                        continue
                    if squad_violations(list(squad), view):
                        continue
                    value = one_week(squad, view, k)
                    best = value if best is None else max(best, value)
    return best


def random_pool(rng: random.Random, sizes, clubs) -> dict:
    view = {}
    pid = 1
    for pos, n in sizes.items():
        for _ in range(n):
            view[pid] = row(pid, pos, round(rng.uniform(0, 8), 3),
                            club=rng.randint(1, clubs), price=rng.randint(40, 100))
            pid += 1
    return view


# ------------------------------------------------------------ the solver


@pytest.mark.parametrize("seed", range(30))
def test_the_free_hit_squad_matches_brute_force(seed):
    rng = random.Random(seed)
    view = random_pool(rng, {G: 3, D: 7, M: 7, F: 4}, clubs=9)
    ids = sorted(view)
    budget = rng.randint(1000, 1200)
    exact = brute_force(view, ids, 0, budget, {})
    if exact is None:
        pytest.skip("no legal squad within budget")
    found = best_free_hit(view, ids, 0, budget=budget, cost={})
    assert found.value == pytest.approx(exact)


@pytest.mark.parametrize("seed", range(10))
def test_an_incumbent_squad_never_changes_the_answer(seed):
    rng = random.Random(seed)
    view = random_pool(rng, {G: 3, D: 7, M: 7, F: 4}, clubs=9)
    ids = sorted(view)
    budget = rng.randint(1000, 1200)
    squads = sorted(legal_squads(view, ids, budget, {}), key=lambda sq: one_week(sq, view))
    if not squads:
        pytest.skip("no legal squad within budget")
    exact = one_week(squads[-1], view)
    for incumbent in (squads[0], squads[len(squads) // 2], squads[-1]):
        found = best_free_hit(view, ids, 0, budget=budget, cost={}, incumbent=incumbent)
        assert found.value == pytest.approx(exact)


@pytest.mark.parametrize("seed", range(30))
def test_a_crowded_pool_still_finds_the_optimum(seed):
    # Six clubs for fifteen places: most clubs are full, so the club limit
    # reaches the bench and the bench must be chosen with the XI.
    rng = random.Random(seed)
    view = random_pool(rng, {G: 3, D: 7, M: 7, F: 4}, clubs=6)
    ids = sorted(view)
    budget = rng.randint(1000, 1200)
    exact = brute_force(view, ids, 0, budget, {})
    if exact is None:
        with pytest.raises(ValueError):
            best_free_hit(view, ids, 0, budget=budget, cost={})
        return
    try:
        found = best_free_hit(view, ids, 0, budget=budget, cost={})
    except ValueError:
        pytest.fail("a legal squad exists but none was found")
    squad = list(found.xi + found.bench)
    assert squad_violations(squad, view) == []
    assert found.cost <= budget
    assert found.value == pytest.approx(exact)


def test_the_free_hit_squad_is_legal_and_within_budget():
    rng = random.Random(7)
    view = random_pool(rng, {G: 6, D: 14, M: 14, F: 9}, clubs=8)
    found = best_free_hit(view, sorted(view), 0, budget=950, cost={})
    squad = list(found.xi + found.bench)
    assert squad_violations(squad, view) == []
    assert found.cost == sum(view[p].price for p in squad) <= 950
    assert found.value == pytest.approx(one_week(squad, view))


def test_dominated_players_never_cost_the_optimum():
    # Ten clubs each hold a cheaper, better DEF than P-targets: the solver may
    # drop the targets, and the brute force over the same pool agrees.
    view = {1: row(1, G, 5, club=1, price=45), 2: row(2, G, 1, club=2, price=40)}
    for i in range(10):
        view[10 + i] = row(10 + i, D, 5.0 + i / 10, club=3 + i, price=45)
    view[30] = row(30, D, 4.9, club=20, price=60)
    view[31] = row(31, D, 4.0, club=21, price=70)
    for i in range(6):
        view[40 + i] = row(40 + i, M, 3 + i, club=30 + i, price=50 + 5 * i)
    for i in range(4):
        view[50 + i] = row(50 + i, F, 2 + i, club=40 + i, price=55 + 5 * i)
    ids = sorted(view)
    found = best_free_hit(view, ids, 0, budget=1000, cost={})
    assert found.value == pytest.approx(brute_force(view, ids, 0, 1000, {}))
    assert not {30, 31} & set(found.xi)


def test_owned_players_cost_their_selling_price():
    # The star at 120 is affordable only because we own it at 100.
    view = squad_view(price=50)
    view[20] = row(20, F, 15, club=20, price=120)
    budget = 50 * 15 + 50
    without = best_free_hit(view, sorted(view), 0, budget=budget, cost={})
    owned = best_free_hit(view, sorted(view), 0, budget=budget, cost={20: 100})
    assert 20 not in without.xi
    assert 20 in owned.xi


def test_the_club_limit_binds():
    view = {pid: row(pid, pos, 1, club=pid, price=40) for pid, pos in zip(SQUAD, LAYOUT)}
    for i in range(5):
        view[30 + i] = row(30 + i, M, 9, club=99, price=50)
    found = best_free_hit(view, sorted(view), 0, budget=1000, cost={})
    squad = found.xi + found.bench
    assert sum(1 for p in squad if view[p].club == 99) == CLUB_LIMIT


def test_free_hit_moves_turn_the_squad_into_the_free_hit_squad():
    view = squad_view(price=50)
    view[20] = row(20, M, 9, club=20, price=50)
    view[21] = row(21, F, 9, club=21, price=50)
    found = best_free_hit(view, sorted(view), 0, budget=750, cost={})
    moves = free_hit_moves(SQUAD, found, view)
    market = Market({pid: 50 for pid in SQUAD}, 0, 1, "relayed")
    after, bank = apply_moves(SQUAD, moves, market, view)
    assert sorted(after) == sorted(found.xi + found.bench)
    assert bank >= 0


# ---------------------------------------------------------- the verdict


def rows(*gains, start=13):
    return tuple(ChipRow(gw=start + i, blend=b, prior=p) for i, (b, p) in enumerate(gains))


SET1 = Chip(name="freehit", start_event=2, stop_event=19)


def test_a_window_beyond_the_horizon_is_not_expiring():
    verdict = expiry_verdict(SET1, rows((9, 9), (1, 1)), gw=12, horizon_end=17)
    assert not verdict.play and not verdict.expiring


def test_an_expiring_chip_waits_for_its_best_week():
    verdict = expiry_verdict(SET1, rows((1.5, 0.5), (2.4, 2.3), (1.1, 0.7), start=17),
                             gw=17, horizon_end=22)
    assert verdict.expiring and not verdict.play
    assert verdict.best_gw == 18


def test_an_expiring_chip_plays_on_its_best_week():
    verdict = expiry_verdict(SET1, rows((2.4, 2.3), (1.5, 0.5), start=18), gw=18,
                             horizon_end=23)
    assert verdict.play


def test_a_tie_with_a_later_week_plays_now():
    verdict = expiry_verdict(SET1, rows((2.0, 1), (2.0, 1), start=18), gw=18, horizon_end=23)
    assert verdict.play


def test_a_week_that_flips_sign_on_prior_only_never_counts_as_best():
    verdict = expiry_verdict(SET1, rows((1.0, 0.2), (3.0, -0.1), start=18), gw=18,
                             horizon_end=23)
    assert verdict.play


def test_the_last_usable_week_plays_on_any_positive_reading():
    assert expiry_verdict(SET1, rows((0.3, 0.0), start=19), gw=19, horizon_end=24).play


def test_the_last_usable_week_never_plays_a_loss():
    for gain in ((0.0, 1.0), (1.0, -0.2)):
        verdict = expiry_verdict(SET1, rows(gain, start=19), gw=19, horizon_end=24)
        assert verdict.expiring and not verdict.play


# ------------------------------------------------------------ the table


CHIPS = (
    Chip(name="wildcard", start_event=2, stop_event=19),
    Chip(name="freehit", start_event=2, stop_event=19),
    Chip(name="bboost", start_event=1, stop_event=19),
    Chip(name="3xc", start_event=1, stop_event=19),
    Chip(name="freehit", start_event=20, stop_event=38),
    Chip(name="bboost", start_event=20, stop_event=38),
)


def table_market(bank=0):
    return Market({pid: 50 for pid in SQUAD}, bank, 1, "relayed")


def test_the_table_reads_windows_from_the_bootstrap_and_skips_used_chips():
    view = squad_view(price=50)
    tables = chip_tables(SQUAD, table_market(), view, view, gw=17, chips=CHIPS,
                         used=(ChipUse(chip="bboost", gw=12),))
    spans = [(t.chip.name, t.chip.start_event, [r.gw for r in t.rows]) for t in tables]
    assert spans == [("freehit", 2, [17, 18, 19]), ("freehit", 20, [20, 21, 22]),
                     ("bboost", 20, [20, 21, 22])]


def test_a_chip_used_in_set_one_stays_available_in_set_two():
    view = squad_view(price=50)
    tables = chip_tables(SQUAD, table_market(), view, view, gw=20, chips=CHIPS,
                         used=(ChipUse(chip="freehit", gw=14), ChipUse(chip="bboost", gw=12)))
    assert {(t.chip.name, t.chip.start_event) for t in tables} == {("freehit", 20),
                                                                   ("bboost", 20)}


def test_bench_boost_reads_the_bench_ep_on_both_views():
    blend = squad_view(price=50)
    prior = squad_view([4, 2, 4, 4, 4, 1, 1, 5, 5, 5, 3, 3, 6, 4, 2], price=50)
    tables = chip_tables(SQUAD, table_market(), blend, prior, gw=20, chips=CHIPS, used=())
    boost = next(t for t in tables if t.chip.name == "bboost")
    bench = best_lineup(SQUAD, blend, 0).bench
    assert boost.rows[0].blend == pytest.approx(sum(blend[p].ep(0) for p in bench))
    prior_bench = best_lineup(SQUAD, prior, 0).bench
    assert boost.rows[0].prior == pytest.approx(sum(prior[p].ep(0) for p in prior_bench))


def test_the_free_hit_row_is_the_one_week_gain_scored_on_both_views():
    blend = squad_view(price=50)
    blend[20] = row(20, M, (1, 9, 1, 1, 1, 1), club=20, price=50)
    prior = dict(blend)
    prior[20] = row(20, M, (1, 4, 1, 1, 1, 1), club=20, price=50)
    tables = chip_tables(SQUAD, table_market(), blend, prior, gw=18, chips=CHIPS,
                         used=(ChipUse(chip="bboost", gw=12),))
    free_hit = tables[0]
    assert [r.gw for r in free_hit.rows] == [18, 19]
    second = free_hit.rows[1]
    with_star = [20 if pid == 6 else pid for pid in SQUAD]  # P20 for a 2.0 MID
    assert second.blend == pytest.approx(one_week(with_star, blend, 1) - one_week(SQUAD, blend, 1))
    assert second.prior == pytest.approx(one_week(with_star, prior, 1) - one_week(SQUAD, prior, 1))
    assert free_hit.rows[0].blend == pytest.approx(0)
    assert free_hit.verdict.expiring and not free_hit.verdict.play
    assert free_hit.verdict.best_gw == 19


def test_the_free_hit_budget_is_the_team_value():
    blend = squad_view(price=50)
    blend[20] = row(20, M, 9, club=20, price=55)
    tight = chip_tables(SQUAD, table_market(bank=0), blend, blend, gw=19, chips=CHIPS,
                        used=(ChipUse(chip="bboost", gw=12),))[0]
    roomy = chip_tables(SQUAD, table_market(bank=5), blend, blend, gw=19, chips=CHIPS,
                        used=(ChipUse(chip="bboost", gw=12),))[0]
    # Selling the 2.0 MID (id 6) for P20 needs 0.5 more than the bank of 0.
    assert 20 in roomy.free_hit_now.xi
    assert roomy.rows[0].blend > tight.rows[0].blend
