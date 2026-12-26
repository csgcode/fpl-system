"""What a named lineup scored under FPL's own rules: automatic substitutions,
the vice-captain, and the chips that change what counts."""

from __future__ import annotations

from fpl.fielded import score_lineup
from fpl.models import LiveStats, Position
from tests.factories import live_stats_payload
from tests.test_calibrate import squad_picks

G, D, M, F = Position.GKP, Position.DEF, Position.MID, Position.FWD
# Slots 1-11 are a 3-5-2; the bench is a goalkeeper, a midfielder, a defender, a forward.
ROLES = {1: G, 2: D, 3: D, 4: D, 5: M, 6: M, 7: M, 8: M, 9: M, 10: F, 11: F,
         12: G, 13: M, 14: D, 15: F}


def stats(absent=(), cards=(), points=lambda i: i):
    return {
        i: LiveStats.model_validate(live_stats_payload(
            minutes=0 if i in absent or i in cards else 90,
            yellow_cards=1 if i in cards else 0,
            total_points=0 if i in absent else points(i)))
        for i in ROLES}


def score(live, *, captain=5, vice=6, chip=None, roles=ROLES):
    return score_lineup(squad_picks(captain=captain, vice=vice), live, roles, chip=chip)


XI = sum(range(1, 12))
BENCH = 12 + 13 + 14 + 15


def test_everyone_plays():
    result = score(stats())
    assert (result.points, result.bench) == (XI + 5, BENCH)
    assert result.auto_subs == () and result.armband == 5


def test_an_absent_starter_is_replaced_by_the_first_legal_bench_player():
    result = score(stats(absent=(7,)))
    assert [(s.out, s.into) for s in result.auto_subs] == [(7, 13)]
    assert result.points == XI - 7 + 13 + 5
    assert result.bench == BENCH - 13


def test_a_substitute_never_breaks_the_minimum_formation():
    """Three defenders start, so only the defender may replace one, although
    the midfielder is ahead of him on the bench."""
    result = score(stats(absent=(3,)))
    assert [(s.out, s.into) for s in result.auto_subs] == [(3, 14)]


def test_the_formation_is_counted_again_after_each_substitution():
    """Four defenders start and two are absent: a midfielder may replace the
    first, which leaves three, so only a defender may replace the second."""
    roles = ROLES | {5: D, 14: M, 15: D}
    result = score(stats(absent=(2, 3)), roles=roles)
    assert [(s.out, s.into) for s in result.auto_subs] == [(2, 13), (3, 15)]


def test_only_a_goalkeeper_replaces_a_goalkeeper():
    assert [(s.out, s.into) for s in score(stats(absent=(1,))).auto_subs] == [(1, 12)]
    assert score(stats(absent=(1, 12))).auto_subs == ()


def test_an_absent_substitute_is_passed_over():
    assert [(s.out, s.into) for s in score(stats(absent=(7, 13))).auto_subs] == [(7, 14)]


def test_the_vice_takes_the_armband_when_the_captain_does_not_play():
    result = score(stats(absent=(5,)))
    assert result.armband == 6
    assert result.points == XI - 5 + 13 + 6


def test_no_armband_when_neither_plays():
    result = score(stats(absent=(5, 6)))
    assert result.armband is None
    assert result.points == XI - 11 + 13 + 14


def test_a_card_without_minutes_counts_as_playing():
    assert score(stats(cards=(7,))).auto_subs == ()


def test_triple_captain_triples_and_passes_to_the_vice():
    assert score(stats(), chip="3xc").points == XI + 10
    assert score(stats(absent=(5,)), chip="3xc").points == XI - 5 + 13 + 12


def test_bench_boost_counts_all_fifteen_and_makes_no_substitution():
    result = score(stats(absent=(7,)), chip="bboost")
    assert result.auto_subs == ()
    assert (result.points, result.bench) == (XI - 7 + BENCH + 5, 0)


def test_an_unknown_position_makes_no_substitution_for_that_player():
    roles = {i: role for i, role in ROLES.items() if i != 7}
    result = score(stats(absent=(7,)), roles=roles)
    assert result.auto_subs == ()
    assert result.unknown_positions == (7,)
