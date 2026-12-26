"""Transfers against chance: the alternatives a bought player is set
against, the season's shares and their interval, and the printed block."""

from __future__ import annotations

import pytest

from fpl.models import Bootstrap, Position
from fpl.payoff import (
    Buy,
    Chance,
    MadeMoves,
    SeasonShares,
    ShareEstimate,
    Slot,
    TransferPayoff,
    Unit,
    Week,
    WeighedMove,
    WeighedMoves,
    build_payoff,
    difference,
    estimate,
    judge,
    judge_made,
    payoff_lines,
    predicted_gain,
    season_shares,
    verdict,
    within_week,
)
from tests.factories import bootstrap_payload, player_payload, team_payload


def player(pid, *, club=None, price=60, role=Position.MID, status="a"):
    return player_payload(id=pid, web_name=f"P{pid}", team=club or pid,
                          element_type=int(role), now_cost=price, status=status)


def week(rows, points, p_start=None):
    players = Bootstrap.model_validate(bootstrap_payload(
        elements=rows, teams=[team_payload(id=i) for i in range(1, 21)])).player_by_id()
    return Week(players, p_start or {}, points)


def slot(budget=60, others=(), barred=()):
    return Slot(budget, frozenset(others), frozenset(barred))


def test_the_share_counts_who_did_worse_and_halves_ties():
    rows = [player(i) for i in range(1, 6)]
    found = judge(1, slot(), week(rows, {3: {1: 5, 2: 2, 3: 5, 4: 9, 5: 0}}))
    assert found.points == 5
    assert found.everyone == Chance(n=4, worse=2.5 / 4, mean=4.0)


def test_points_add_up_over_the_rounds_of_the_window():
    found = judge(1, slot(), week([player(1), player(2)], {3: {1: 5, 2: 2}, 4: {1: 1, 2: 9}}))
    assert (found.points, found.everyone.mean, found.everyone.worse) == (6, 11.0, 0.0)


@pytest.mark.parametrize("other, budget, others, barred", [
    (player(2, price=61), 60, (), ()),
    (player(2, role=Position.DEF), 60, (), ()),
    (player(2, status="i"), 60, (), ()),
    (player(2), 60, (2,), ()),
    (player(2), 60, (), (2,)),
    (player(2, club=9), 60, (11, 12, 13), ()),
], ids=["too dear", "other position", "injured", "in the squad", "barred", "fourth of a club"])
def test_only_legal_affordable_players_are_alternatives(other, budget, others, barred):
    rows = [player(1), other] + [player(i, club=9, role=Position.DEF) for i in (11, 12, 13)]
    found = judge(1, slot(budget, others, barred), week(rows, {3: {1: 5}}))
    assert found.everyone == Chance(n=0)


def test_likely_starters_are_chosen_on_the_recorded_start_chance():
    rows = [player(i) for i in range(1, 5)]
    found = judge(1, slot(), week(rows, {3: {1: 5, 2: 8, 3: 0, 4: 0}},
                                  p_start={2: 0.5, 3: 0.49}))
    assert found.everyone.n == 3
    assert found.likely == Chance(n=1, worse=0.0, mean=8.0)


def test_a_made_moves_money_is_its_price_and_the_bank_left():
    """The dearer alternative costs exactly the price paid plus the bank;
    the player sold is not an alternative to himself."""
    rows = [player(1, price=50), player(2, price=55), player(3, price=56), player(4, price=40),
            player(9)]
    (found,) = judge_made(frozenset({4, 9}), frozenset({1, 9}), bank_after=5,
                          week=week(rows, {3: {1: 1, 2: 0}}))
    assert (found.id, found.budget, found.everyone.n) == (1, 55, 1)


def test_predicted_gain_covers_the_rounds_with_results():
    ep = {1: (4.0, 5.0), 2: (1.0, 1.5)}
    assert predicted_gain([1], [2], ep, 1) == pytest.approx(3.0)
    assert predicted_gain([1], [2], ep, 2) == pytest.approx(6.5)
    assert predicted_gain([1], [3], ep, 1) is None


# ------------------------------------------------------------ interval


def test_estimate_of_independent_units_is_the_t_interval():
    units = [Unit(share, player=i, gw=i) for i, share in enumerate((0.4, 0.6, 0.8))]
    found = estimate(units)
    assert (found.n, found.players, found.gameweeks) == (3, 3, 3)
    assert found.mean == pytest.approx(0.6)
    # sd 0.2, standard error 0.2 / sqrt(3), t(2 df) = 4.303
    assert found.high - found.mean == pytest.approx(4.303 * 0.2 / 3 ** 0.5)


def test_repeating_a_player_does_not_narrow_the_interval():
    """The same player weighed again in later weeks adds rows, not evidence."""
    shares = [0.2, 0.5, 0.9]
    once = estimate([Unit(s, player=i, gw=i) for i, s in enumerate(shares)])
    again = estimate([Unit(s, player=i, gw=i + 10 * k)
                      for k in range(4) for i, s in enumerate(shares)])
    assert again.n == 12
    assert again.high - again.low >= once.high - once.low - 1e-9


def test_moves_of_one_gameweek_do_not_narrow_the_interval():
    """Three buys a week with the same share are one reading a week."""
    shares = (0.2, 0.4, 0.6, 0.8)
    found = estimate([Unit(s, player=10 * gw + i, gw=gw)
                      for gw, s in enumerate(shares) for i in range(3)])
    sd = (sum((s - 0.5) ** 2 for s in shares) / 3) ** 0.5
    assert found.high - found.mean == pytest.approx(3.182 * sd / 4 ** 0.5)


def test_no_interval_from_one_gameweek_or_one_player():
    assert estimate([Unit(0.5, 1, 3), Unit(0.9, 2, 3)]).low is None
    assert estimate([Unit(0.5, 1, 3), Unit(0.9, 1, 4)]).low is None
    assert estimate([]) is None


def test_difference_of_two_groups():
    made = [Unit(0.8, 1, 2), Unit(0.6, 2, 3)]
    rest = [Unit(0.5, 3, 2), Unit(0.3, 4, 3)]
    found = difference(made, rest)
    assert found.mean == pytest.approx(0.3)
    assert found.low < 0.3 < found.high
    assert difference(made, []) is None


# -------------------------------------------------------------- season


def buy(pid, worse, points=5):
    chance = Chance(n=10, worse=worse, mean=3.0)
    return Buy(id=pid, name=f"P{pid}", points=points, budget=60, everyone=chance, likely=chance)


def made(gw, buys, *, chip=None, k=6, realised=4, hit=0, predicted=2.0):
    return MadeMoves(gw=gw, chip=chip, window=6, rounds=tuple(range(gw, gw + k)),
                     out=(99,), out_names=("Sold",), buys=tuple(buys), realised=realised,
                     hit_cost=hit, predicted=predicted)


def weighed(gw, buys, *, k=6, source="recorded"):
    return WeighedMoves(gw=gw, source=source, window=6, rounds=tuple(range(gw, gw + k)),
                        moves=tuple(WeighedMove(rank=i, out=99, out_name="Kept", buy=b, gain=1.0,
                                                realised=2, predicted=1.0)
                                    for i, b in enumerate(buys, start=1)))


def rows(made_moves, weighed_moves=()):
    return {(s.alternatives, s.complete_only): s
            for s in season_shares(made_moves, weighed_moves)}


def test_chip_weeks_are_left_out_of_the_season_share():
    found = rows([made(2, [buy(1, 0.9)]), made(3, [buy(2, 0.1)], chip="wildcard")])
    assert found["everyone", True].made.mean == pytest.approx(0.9)


def test_open_windows_count_only_in_the_second_line():
    found = rows([made(2, [buy(1, 0.9)]), made(9, [buy(2, 0.5)], k=1)])
    assert found["likely", True].made.n == 1
    assert found["likely", False].made.mean == pytest.approx(0.7)


def test_a_player_weighed_for_two_sales_in_a_week_counts_once():
    found = rows([], [weighed(2, [buy(1, 0.9), buy(1, 0.9), buy(2, 0.3)])])
    assert found["likely", True].not_made.n == 2


def shares(**changes):
    values = dict(n=12, players=12, gameweeks=12, mean=0.7, low=0.6, high=0.8) | changes
    return [SeasonShares(alternatives="likely", complete_only=True,
                         made=ShareEstimate(**values), not_made=None, difference=None)]


BELOW = {"mean": 0.3, "low": 0.2, "high": 0.4}


@pytest.mark.parametrize("changes, expected", [
    ({}, "better"), (BELOW, "worse"), ({"low": 0.45}, "cannot tell"),
    ({"players": 9}, "cannot tell"), (BELOW | {"gameweeks": 9}, "cannot tell"),
    ({"low": None, "high": None}, "cannot tell")])
def test_the_verdict_needs_a_clear_interval_and_enough_moves(changes, expected):
    assert verdict(shares(**changes)) == expected


@pytest.mark.parametrize("found, text", [
    ("better", "better than a random likely starter"),
    ("worse", "worse than a random likely starter")])
def test_a_settled_verdict_names_its_direction_and_drops_the_caution(found, text):
    line = payoff_lines(TransferPayoff(round=30, verdict=found))[-1]
    assert text in line
    assert "prove nothing" not in line and "NOT" not in line


def test_the_unsettled_verdict_keeps_the_caution():
    line = payoff_lines(TransferPayoff(round=3))[-1]
    assert "NOT told apart from chance" in line and "a few moves prove nothing" in line


def test_the_within_week_reading_sets_the_buys_against_the_best_move_not_made():
    found = {w.complete_only: w for w in within_week(
        [made(2, [buy(1, 0.9), buy(2, 0.5)]), made(3, [buy(3, 0.8)]),
         made(4, [buy(4, 0.1)], chip="wildcard"), made(5, [buy(5, 0.6)]),
         made(9, [buy(6, 1.0)], k=1)],
        [weighed(2, [buy(7, 0.4), buy(8, 0.0)]), weighed(3, [buy(9, 0.7)]),
         weighed(6, [buy(10, 0.9)]), weighed(9, [buy(11, 0.0)], k=1)])}
    # GW2 0.7 - 0.4, GW3 0.8 - 0.7; GW5 weighed nothing, GW6 bought nobody.
    assert (found[True].gameweeks, found[True].mean) == (2, pytest.approx(0.2))
    assert found[True].high - found[True].mean == pytest.approx(12.706 * 0.1)
    assert (found[False].gameweeks, found[False].mean) == (3, pytest.approx(1.4 / 3))


def test_the_season_line_says_how_many_moves_not_made_are_recomputed():
    found = rows([], [weighed(2, [buy(1, 0.9), buy(2, 0.3)], source="recomputed"),
                      weighed(3, [buy(3, 0.5)])])
    assert found["likely", True].recomputed == 2
    text = "\n".join(payoff_lines(build_payoff(9, [], [
        weighed(2, [buy(1, 0.9), buy(2, 0.3)], source="recomputed"), weighed(3, [buy(3, 0.5)])])))
    assert "(n 3, 2 recomputed, 3 players, 2 gameweeks)" in text
    assert "all windows so far (not used for the verdict)" in text


# --------------------------------------------------------------- table


def test_the_block_shows_window_hits_and_season_total():
    payoff = build_payoff(9, [
        made(2, [buy(1, 0.9)], realised=12, hit=4),
        made(4, [buy(3, 0.6)], chip="freehit", realised=-3),
        made(8, [buy(2, 0.5)], k=2, realised=1, predicted=None),
    ], [weighed(8, [buy(5, 0.4)], k=2, source="recomputed")])
    text = "\n".join(payoff_lines(payoff))
    assert "GW2 made 6/6: Sold → P1 | pred +2.0, real +12 less hit 4 = +8 | worse 90% / 90%" \
        in text
    assert "GW4 made [freehit]" in text
    assert "GW8 made 2/6: Sold → P2 | pred n/a, real +1" in text
    assert "GW8 not made [recomputed] 2/6: 1 moves" in text
    assert ("season, without wildcard and free hit: 2 buys in 2 gameweeks (1 still open) | "
            "real +9 after hits of 4 | pred +2.0 against real +12 in the 1 with a prediction") \
        in text
    assert "season, wildcard and free hit: 1 buys in 1 gameweeks" in text
    assert "NOT told apart from chance" in text


def test_an_empty_season_prints_a_verdict_and_no_shares():
    lines = payoff_lines(build_payoff(1, [], []))
    assert len(lines) == 2


def test_the_block_survives_the_ledger():
    payoff = build_payoff(3, [made(2, [buy(1, 0.9)], k=2)], [])
    assert TransferPayoff.model_validate_json(payoff.model_dump_json()) == payoff
