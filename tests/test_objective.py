"""Reference scorer: the spec objective, move legality, gates and the greedy
reference — over synthetic views (no real-player data)."""

from __future__ import annotations

import json
import random
from dataclasses import dataclass
from typing import ClassVar

import pytest

from fpl.ep import DEFAULT_CONFIG, force_prior_weight, load_inputs
from fpl.models import Bootstrap, Position
from fpl.objective import (
    FORMATIONS,
    TEAM_VALUE_BASIS,
    BandLow,
    Criterion,
    Market,
    Move,
    Row,
    Scored,
    TieBreak,
    apply_moves,
    bank_unlocks,
    best_lineup,
    boundary_pairs,
    captain_ranking,
    dead_bench,
    evaluate_plan,
    ft_next,
    greedy_reference,
    legal_singles,
    linked_pairs,
    load_views,
    move_marginals,
    objective,
    pool,
    rows_from_documents,
    squad_violations,
    team_value_market,
    tie_break_moves,
    tie_break_winner,
)
from fpl.objective_report import _after_plan_lines
from fpl.store import SnapshotStore
from fpl.transfer_bar import BarConfig, FtHeld, Reading, TransferBar
from tests.factories import (
    bootstrap_payload,
    element_summary_payload,
    event_payload,
    past_season_payload,
    player_payload,
    team_payload,
)

G, D, M, F = Position.GKP, Position.DEF, Position.MID, Position.FWD
LAYOUT = [G, G] + [D] * 5 + [M] * 5 + [F] * 3
SQUAD = list(range(1, 16))


def row(pid, position, ep, *, club=None, price=50, status="a", p0=1.0, unc="LOW",
        share=0.0, p4_3=None, ret5=None) -> Row:
    eps = tuple(ep) if isinstance(ep, (tuple, list)) else (float(ep),) * 6
    return Row(id=pid, name=f"P{pid}", position=position, club=club or pid, price=price,
               status=status, ep_gw=eps, p_start0=p0, uncertainty=unc, defcon_share=share,
               p4_3=p4_3, ret5=ret5)


def squad_view(eps=None, **kw) -> dict[int, Row]:
    eps = eps or [5, 1, 4, 4, 4, 2, 2, 5, 5, 5, 3, 3, 6, 4, 1]
    return {pid: row(pid, pos, ep, **kw) for pid, pos, ep in zip(SQUAD, LAYOUT, eps)}


def market(bank=0, free=1, sell=None) -> Market:
    return Market(sell=sell or {pid: 50 for pid in SQUAD}, bank=bank, free_transfers=free,
                  sell_basis="relayed")


# --------------------------------------------------------------- lineups


def test_best_lineup_picks_the_best_formation_and_benches_gk2_first():
    view = squad_view()
    lineup = best_lineup(SQUAD, view, 0)
    # GK 5; DEF 4,4,4; MID 5,5,5,3; FWD 6,4 beats 3-4-3's third FWD (1).
    assert lineup.formation == (3, 5, 2)
    assert lineup.captain == 13
    assert lineup.points == pytest.approx(5 + 12 + 21 + 10 + 6)
    assert lineup.bench[0] == 2
    assert len(lineup.xi) == 11 and len(lineup.bench) == 4


def test_tied_formations_resolve_to_the_first_in_order():
    view = squad_view([1] * 15)
    assert best_lineup(SQUAD, view, 0).formation == FORMATIONS[0] == (3, 4, 3)


def test_exactly_one_goalkeeper_even_when_the_backup_outscores_outfielders():
    view = squad_view([9, 8, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1])
    lineup = best_lineup(SQUAD, view, 0)
    assert [pid for pid in lineup.xi if view[pid].position == G] == [1]
    assert lineup.bench[0] == 2


def test_captain_doubles_the_xi_maximum():
    view = squad_view([1] * 15)
    view[13] = row(13, F, 7)
    assert best_lineup(SQUAD, view, 0).points == pytest.approx(10 + 7 * 2)


def test_objective_sums_the_horizon_from_start():
    eps = {k: float(k + 1) for k in range(6)}
    view = {pid: row(pid, pos, tuple(eps[k] for k in range(6)))
            for pid, pos in zip(SQUAD, LAYOUT)}
    per_k = [best_lineup(SQUAD, view, k).points for k in range(6)]
    assert objective(SQUAD, view) == pytest.approx(sum(per_k))
    assert objective(SQUAD, view, start=1, horizon=2) == pytest.approx(per_k[1] + per_k[2])


def test_squad_violations_names_shape_and_club_breaches():
    view = squad_view()
    assert squad_violations(SQUAD, view) == []
    view[4] = row(4, D, 1, club=3)
    view[5] = row(5, D, 1, club=3)
    view[6] = row(6, D, 1, club=3)
    assert any("club 3" in v for v in squad_violations(SQUAD, view))
    assert any("DEF" in v for v in squad_violations(SQUAD[:-1] + [4], view))


# ----------------------------------------------------------------- moves


def with_pool(view, *rows_):
    return {**view, **{r.id: r for r in rows_}}


def test_apply_moves_refuses_each_illegal_move_by_name():
    view = with_pool(squad_view(), row(20, M, 9, price=70), row(21, D, 9),
                     row(22, M, 9, status="i"), row(23, M, 9, club=8),
                     row(24, M, 9, club=8))
    for moves, word in (
        ([Move(8, 21)], "position"),
        ([Move(8, 20)], "afford"),
        ([Move(8, 22)], "pool"),
        ([Move(8, 99)], "pool"),
        ([Move(99, 21)], "not in the squad"),
        ([Move(8, 9)], "already"),
    ):
        with pytest.raises(ValueError, match=word):
            apply_moves(SQUAD, moves, market(), view)
    view[9] = row(9, M, 5, club=8)
    with pytest.raises(ValueError, match="club 8"):
        apply_moves(SQUAD, [Move(10, 23), Move(11, 24)], market(), view)


def test_apply_moves_keeps_money_in_integer_tenths():
    view = with_pool(squad_view(), row(20, M, 9, price=63))
    sell = {pid: 50 for pid in SQUAD} | {8: 62}
    squad, bank = apply_moves(SQUAD, [Move(8, 20)], market(bank=1, sell=sell), view)
    assert bank == 0 and isinstance(bank, int)
    assert 20 in squad and 8 not in squad


def test_team_value_market_cuts_the_bank_to_the_state_team_value():
    # Σ now_cost 75.0 + bank 1.0 = 76.0 exceeds team_value 75.5: the bank is
    # cut by 0.5, so the whole budget is the team value.
    tv = team_value_market(SQUAD, squad_view(), team_value=755, bank=10, free_transfers=1)
    assert tv.sell == {pid: 50 for pid in SQUAD}
    assert tv.bank == 5
    assert sum(tv.sell.values()) + tv.bank == 755
    assert tv.sell_basis == TEAM_VALUE_BASIS


def test_team_value_market_never_raises_the_bank_above_the_state_bank():
    tv = team_value_market(SQUAD, squad_view(), team_value=999, bank=10, free_transfers=1)
    assert tv.bank == 10


def test_team_value_market_caps_buys_at_team_value_minus_kept_now_cost():
    # Headroom 0.4: P8 (5.0) → P20 (5.4) fits, P8 → P21 (5.5) does not.
    view = with_pool(squad_view(), row(20, M, 9, price=54), row(21, M, 9, price=55))
    tv = team_value_market(SQUAD, view, team_value=754, bank=10, free_transfers=1)
    _, bank = apply_moves(SQUAD, [Move(8, 20)], tv, view)
    assert bank == 0
    with pytest.raises(ValueError, match="afford"):
        apply_moves(SQUAD, [Move(8, 21)], tv, view)


def test_banking_is_legal_when_the_capped_bank_is_negative():
    tv = team_value_market(SQUAD, squad_view(), team_value=740, bank=10, free_transfers=1)
    assert tv.bank == -10
    squad, bank = apply_moves(SQUAD, [], tv, squad_view())
    assert squad == SQUAD and bank == -10


def test_pool_excludes_unavailable_and_ids_missing_from_either_reading():
    blend = with_pool(squad_view(), row(20, M, 9), row(21, M, 9, status="s"),
                      row(22, M, 9, status="u"), row(23, M, 9, status="n"),
                      row(24, M, 9, status="i"), row(25, M, 9, status="d"),
                      row(26, M, 9))
    prior = {pid: r for pid, r in blend.items() if pid != 26}
    ids = pool(blend, prior)
    assert {20, 25} <= ids and not ids & {21, 22, 23, 24, 26}
    ins = {s.move.into for s in legal_singles(SQUAD, market(), blend, prior)}
    assert ins == {20, 25}


def test_legal_singles_are_sorted_by_blend_then_out_then_in():
    blend = with_pool(squad_view(), row(20, M, 9), row(21, M, 9))
    singles = legal_singles(SQUAD, market(), blend, blend)
    gains = [s.blend for s in singles]
    assert gains == sorted(gains, reverse=True)
    top = [(s.move.out, s.move.into) for s in singles[:2]]
    assert top == [(11, 20), (11, 21)]


def test_marginal_undoes_only_the_named_pair():
    blend = with_pool(squad_view(), row(20, M, 9), row(21, F, 8))
    moves = [Move(11, 20), Move(15, 21)]
    plan = apply_moves(SQUAD, moves, market(), blend)[0]
    undone = [pid for pid in SQUAD if pid != 15] + [21]
    marginals = move_marginals(SQUAD, moves, market(), blend, blend)
    assert marginals[0].move == moves[0]
    assert marginals[0].blend == pytest.approx(objective(plan, blend) - objective(undone, blend))


# ---------------------------------------------------------------- greedy


def gains_view(*extra):
    return with_pool(squad_view(), *extra)


def test_greedy_takes_a_free_move_at_or_above_the_base_bar():
    blend = gains_view(row(20, M, 3 + 1.5 / 6))  # replaces a 3-EP bench-edge MID
    assert [s.move for s in greedy_reference(SQUAD, market(), blend, blend)] == [Move(11, 20)]


def test_greedy_banks_below_the_base_bar():
    blend = gains_view(row(20, M, 3 + 1.4 / 6))
    assert greedy_reference(SQUAD, market(), blend, blend) == ()


@dataclass(frozen=True)
class Buying:
    """A test condition: buying player `into` moves the bar by `adjustment`."""

    into: int
    adjustment: float
    code: ClassVar[str] = "buying"
    reads: ClassVar[str] = ""
    scope: ClassVar[str] = "move"

    def reading(self, facts):
        return Reading(facts.into.id == self.into, f"buys P{facts.into.id}")


def bar_with(*conditions) -> TransferBar:
    return TransferBar(BarConfig(conditions=conditions))


LOWERED = bar_with(FtHeld(adjustment=-0.25))


def test_greedy_takes_a_weaker_move_whose_own_bar_it_passes():
    blend = gains_view(row(20, M, 3 + 1.4 / 6), row(21, M, 3 + 1.0 / 6))
    taken = greedy_reference(SQUAD, market(), blend, blend, bar=bar_with(Buying(21, -1.0)))
    assert [s.move for s in taken] == [Move(11, 21)]


def test_greedy_lowers_the_bar_when_three_free_transfers_are_held():
    blend = gains_view(row(20, M, 3 + 1.3 / 6))
    assert greedy_reference(SQUAD, market(free=2), blend, blend, bar=LOWERED) == ()
    taken = greedy_reference(SQUAD, market(free=3), blend, blend, bar=LOWERED)
    assert [s.move for s in taken] == [Move(11, 20)]
    assert greedy_reference(SQUAD, market(free=3), blend, blend) == ()


def test_greedy_skips_a_free_move_whose_prior_loss_exceeds_its_blend_gain():
    blend = gains_view(row(20, M, 3.5), row(21, M, 3.4))   # +3.0 and +2.4 on blend
    prior = gains_view(row(20, M, 0), row(21, M, 3.4))     # −6.0 and +2.4 on prior
    taken = greedy_reference(SQUAD, market(), blend, prior)
    assert [s.move for s in taken] == [Move(11, 21)]


def test_greedy_takes_a_free_move_whose_blend_gain_covers_its_prior_loss():
    blend = gains_view(row(20, M, 4))                      # +6.0 on blend
    prior = gains_view(row(20, M, 2.5))                    # −3.0 on prior
    taken = greedy_reference(SQUAD, market(), blend, prior)
    assert [s.move for s in taken] == [Move(11, 20)]
    assert taken[0].prior == pytest.approx(-3.0)


def test_greedy_needs_six_and_positive_prior_once_free_transfers_run_out():
    blend = gains_view(row(20, M, 4), row(21, M, 3 + 5.9 / 6))
    taken = greedy_reference(SQUAD, market(free=1), blend, blend)
    assert [s.move for s in taken] == [Move(11, 20)]
    blend = gains_view(row(20, M, 4), row(21, M, 5))
    taken = greedy_reference(SQUAD, market(free=1), blend, blend)
    assert [s.move for s in taken] == [Move(11, 21), Move(12, 20)]
    prior = gains_view(row(20, M, 3), row(21, M, 5))  # the hit's prior gain is 0, not > 0
    taken = greedy_reference(SQUAD, market(free=1), blend, prior)
    assert [s.move for s in taken] == [Move(11, 21)]


def test_ft_next():
    assert ft_next(free=1, used=0) == 2
    assert ft_next(free=2, used=1) == 2
    assert ft_next(free=5, used=0) == 5
    assert ft_next(free=1, used=1) == 1
    assert ft_next(free=1, used=3) == 1


# ------------------------------------------------------------ evaluation


def test_evaluate_plan_reports_gates_hits_and_the_next_best():
    blend = gains_view(row(20, M, 4), row(21, M, 3.2))
    report = evaluate_plan(SQUAD, [Move(11, 20)], market(free=2), blend, blend)
    assert report.used == 1 and report.hits == 0 and report.ft_next == 2
    assert report.gain[0] == pytest.approx(6.0)
    assert report.verdict_reasons == ()
    assert report.next_best is not None and report.next_best.move == Move(12, 21)
    bad = evaluate_plan(SQUAD, [Move(12, 21)], market(free=2), blend, blend)
    assert any("free gate" in r for r in bad.verdict_reasons)
    assert any("reference" in r for r in bad.verdict_reasons)
    hit = evaluate_plan(SQUAD, [Move(11, 20), Move(12, 21)], market(free=1), blend, blend)
    assert hit.hits == 4 and hit.ft_next == 1
    assert any("hit gate" in r for r in hit.verdict_reasons)


def test_a_failing_free_move_names_the_bar_it_was_judged_against():
    blend = gains_view(row(21, M, 3.2))
    report = evaluate_plan(SQUAD, [Move(12, 21)], market(), blend, blend)
    assert any("+1.200 / +1.200 fails the free gate (blend ≥ bar 1.5, blend + prior ≥ 0)"
               in r for r in report.verdict_reasons)
    lowered = evaluate_plan(SQUAD, [Move(12, 21)], market(), blend, blend,
                            bar=bar_with(Buying(21, -0.5)))
    assert lowered.verdict_reasons == ()
    assert [b.text() for b in lowered.move_bars] == ["1.0 (buying −0.5)"]


def test_every_free_move_of_a_plan_holding_three_free_transfers_faces_the_lower_bar():
    blend = gains_view(row(20, M, 3 + 1.3 / 6), row(21, M, 3 + 1.3 / 6))
    plan = [Move(11, 20), Move(12, 21)]
    held = evaluate_plan(SQUAD, plan, market(free=3), blend, blend, bar=LOWERED)
    assert held.verdict_reasons == ()
    assert [b.text() for b in held.move_bars] == ["1.25 (ft_held −0.25)"] * 2
    fewer = evaluate_plan(SQUAD, plan, market(free=2), blend, blend, bar=LOWERED)
    assert sum("fails the free gate" in r for r in fewer.verdict_reasons) == 2


def test_by_default_free_transfers_held_are_tracked_without_lowering_the_bar():
    blend = gains_view(row(20, M, 3 + 1.3 / 6))
    held = evaluate_plan(SQUAD, [Move(11, 20)], market(free=3), blend, blend)
    assert [b.text() for b in held.move_bars] == ["1.5 (ft_held 0.0)"]
    assert any("fails the free gate" in r for r in held.verdict_reasons)


def test_banking_fails_when_a_move_passes_the_lowered_bar():
    blend = gains_view(row(20, M, 3 + 1.3 / 6))
    report = evaluate_plan(SQUAD, [], market(free=3), blend, blend, bar=LOWERED)
    assert any("further free move passes" in r and "(bar 1.25 (ft_held −0.25))" in r
               for r in report.verdict_reasons)
    assert report.next_best_bar.codes == ("ft_held",)


def test_a_free_move_fails_when_blend_plus_prior_is_below_zero():
    blend = gains_view(row(20, M, 3.5))
    passing = evaluate_plan(SQUAD, [Move(11, 20)], market(), blend, gains_view(row(20, M, 2.75)))
    assert passing.verdict_reasons == ()                   # +3.0 blend, −1.5 prior
    failing = evaluate_plan(SQUAD, [Move(11, 20)], market(), blend, gains_view(row(20, M, 0)))
    assert any("+3.000 / -6.000 fails the free gate" in r for r in failing.verdict_reasons)


def test_a_hit_still_needs_a_positive_prior_gain():
    blend = gains_view(row(20, M, 4), row(21, M, 5))
    prior = gains_view(row(20, M, 3), row(21, M, 5))       # the hit's prior gain is 0
    report = evaluate_plan(SQUAD, [Move(11, 21), Move(12, 20)], market(free=1), blend, prior)
    assert any("hit gate (blend ≥ 6.0, prior > 0)" in r for r in report.verdict_reasons)


def test_hit_moves_carry_no_free_bar():
    blend = gains_view(row(20, M, 4), row(21, M, 3.2))
    hit = evaluate_plan(SQUAD, [Move(11, 20), Move(12, 21)], market(free=1), blend, blend)
    assert [b is None for b in hit.move_bars] == [False, True]


def test_the_reference_records_the_bar_of_each_step():
    blend = gains_view(row(20, M, 3 + 1.3 / 6))
    report = evaluate_plan(SQUAD, [Move(11, 20)], market(free=3), blend, blend, bar=LOWERED)
    assert [b.text() for b in report.reference_bars] == ["1.25 (ft_held −0.25)"]


def test_evaluate_plan_flags_a_free_transfer_left_unused_on_a_passing_move():
    blend = gains_view(row(20, M, 4))
    report = evaluate_plan(SQUAD, [], market(free=1), blend, blend)
    assert any("further free move" in r for r in report.verdict_reasons)


def test_free_hit_scores_gameweek_n_only():
    eps = (4.0, 0, 0, 0, 0, 0)
    blend = gains_view(row(20, M, eps))
    report = evaluate_plan(SQUAD, [Move(11, 20)], market(), blend, blend, chip="freehit")
    assert report.baseline[0] == pytest.approx(best_lineup(SQUAD, blend, 0).points)
    assert report.gain[0] == pytest.approx(1.0)
    assert report.ft_next is None and report.hits == 0


def test_an_expiring_free_hit_needs_only_a_positive_edge():
    eps = (4.0, 0, 0, 0, 0, 0)
    blend = gains_view(row(20, M, eps))
    gated = evaluate_plan(SQUAD, [Move(11, 20)], market(), blend, blend, chip="freehit")
    assert any("chip gate" in r for r in gated.verdict_reasons)
    expiring = evaluate_plan(SQUAD, [Move(11, 20)], market(), blend, blend, chip="freehit",
                             expiring=True)
    assert expiring.verdict_reasons == ()
    flat = evaluate_plan(SQUAD, [], market(), blend, blend, chip="freehit", expiring=True)
    assert any("expiring-chip gate" in r for r in flat.verdict_reasons)


def test_wildcard_needs_six_over_the_greedy_plan():
    blend = gains_view(row(20, M, 4), row(21, M, 4))
    report = evaluate_plan(SQUAD, [Move(11, 20), Move(12, 21)], market(), blend, blend,
                           chip="wildcard")
    assert report.hits == 0
    assert any("chip gate" in r for r in report.verdict_reasons)


# ------------------------------------------------------- captain / bench


def test_captain_ranking_is_raw_unless_certainty_is_given():
    view = squad_view([1] * 15)
    view[13] = row(13, F, 6.0, unc="HIGH", p0=0.7)
    view[8] = row(8, M, 5.5, unc="LOW")
    lineup = best_lineup(SQUAD, view, 0)
    raw = captain_ranking(lineup, view)
    assert [r[0] for r in raw[:2]] == [13, 8] and raw[0][2] == 0.7
    weighted = captain_ranking(lineup, view, certainty={"LOW": 1, "MED": .92, "HIGH": .80})
    assert [r[0] for r in weighted[:2]] == [8, 13]
    assert weighted[1][1] == pytest.approx(4.8)


def test_boundary_pairs_are_formation_legal_only():
    eps = [5, 1, 4, 4, 4, 3.9, 2, 5, 5, 5, 3.95, 3.9, 6, 6, 5]
    view = squad_view(eps)
    lineup = best_lineup(SQUAD, view, 0)
    assert lineup.formation == (3, 4, 3)
    pairs = {(a, b) for a, b, *_ in boundary_pairs(SQUAD, lineup, view)}
    assert (11, 6) in pairs  # MID 3.95 out, DEF 3.9 in: 4-3-3 is legal
    assert (11, 12) in pairs
    assert (3, 12) not in pairs  # DEF out, MID in: two defenders is not
    assert all(not (view[a].position == G) ^ (view[b].position == G) for a, b in pairs)
    for a, b, ea, eb, gap in boundary_pairs(SQUAD, lineup, view):
        assert gap == pytest.approx(ea - eb) and abs(gap) <= 0.25


def test_dead_bench_lists_bench_players_unlikely_to_start():
    view = squad_view()
    view[2] = row(2, G, 1, p0=0.03)
    view[15] = row(15, F, 1, p0=0.5)
    lineup = best_lineup(SQUAD, view, 0)
    assert dead_bench(lineup, view) == [2]


# ------------------------------------------------------------ tie-break

MID = frozenset({M})


def tie_view(*, a_ep=3 + 2.4 / 6, b_ep=3 + 2.1 / 6, a_p4=0.30, b_p4=0.42, a_ret=(1, 5),
             b_ret=(4, 5), eps=None):
    return with_pool(squad_view(eps), row(20, M, a_ep, p4_3=a_p4, ret5=a_ret),
                     row(21, M, b_ep, p4_3=b_p4, ret5=b_ret))


def single(out, into, gain):
    return Scored(Move(out, into), gain, gain, 0)


def test_tie_break_picks_the_steadier_incoming_player():
    a, b = single(11, 20, 2.40), single(11, 21, 2.10)
    assert tie_break_moves([a, b], tie_view(), calibrated=MID) == [
        TieBreak(a, b, b, "p4 0.42 v 0.30", Criterion.P4)]


def test_no_tie_outside_the_band():
    a, b = single(11, 20, 2.70), single(11, 21, 2.10)
    assert tie_break_moves([a, b], tie_view(), calibrated=MID) == []


def test_ties_need_the_same_out_player():
    a, b = single(11, 20, 2.40), single(12, 21, 2.10)
    assert tie_break_moves([a, b], tie_view(), calibrated=MID) == []


def test_a_challenger_must_pass_the_free_gate():
    a, b = single(11, 20, 1.90), single(11, 21, 1.45)
    assert tie_break_moves([a, b], tie_view(), calibrated=MID) == []


def test_ret5_breaks_an_equal_p4():
    a, b = single(11, 20, 2.40), single(11, 21, 2.10)
    view = tie_view(a_p4=0.40, b_p4=0.42)
    assert tie_break_moves([a, b], view, calibrated=MID) == [
        TieBreak(a, b, b, "ret5 4/5 v 1/5", Criterion.RET5)]
    view = tie_view(a_p4=0.40, b_p4=0.42, a_ret=(3, 5), b_ret=(3, 4))
    assert tie_break_moves([a, b], view, calibrated=MID) == [
        TieBreak(a, b, a, "blend", Criterion.BLEND)]


def test_uncalibrated_position_skips_p4():
    a, b = single(11, 20, 2.40), single(11, 21, 2.10)
    view = tie_view(a_p4=0.90, b_p4=0.10)
    assert tie_break_moves([a, b], view, calibrated=frozenset()) == [
        TieBreak(a, b, b, "ret5 4/5 v 1/5", Criterion.RET5)]
    view = tie_view(a_p4=0.90, b_p4=0.10, a_ret=(2, 5), b_ret=(2, 5))
    assert tie_break_moves([a, b], view, calibrated=frozenset()) == [
        TieBreak(a, b, a, "blend", Criterion.BLEND)]


def test_ret5_with_zero_rounds_is_na():
    a, b = single(11, 20, 2.40), single(11, 21, 2.10)
    for a_ret, b_ret in (((0, 0), (4, 5)), ((1, 5), (0, 0)), (None, (4, 5))):
        view = tie_view(a_p4=None, b_p4=None, a_ret=a_ret, b_ret=b_ret)
        assert tie_break_moves([a, b], view, calibrated=MID) == [
            TieBreak(a, b, a, "n/a — blend", Criterion.BLEND)]


def test_ret5_needs_three_rounds_for_each_incoming_player():
    a, b = single(11, 20, 2.40), single(11, 21, 2.10)
    few = tie_view(a_p4=None, b_p4=None, a_ret=(3, 5), b_ret=(1, 1))
    assert tie_break_winner(a, b, few, calibrated=frozenset()) == (
        a, "n/a — blend", Criterion.BLEND)
    enough = tie_view(a_p4=None, b_p4=None, a_ret=(1, 5), b_ret=(3, 3))
    assert tie_break_winner(a, b, enough, calibrated=frozenset()) == (
        b, "ret5 3/3 v 1/5", Criterion.RET5)


def test_greedy_reference_takes_the_tie_break_winner():
    view = tie_view()
    taken = greedy_reference(SQUAD, market(), view, view, calibrated=MID)
    assert [s.move for s in taken] == [Move(11, 21)]
    view = tie_view(a_ret=None, b_ret=None)
    taken = greedy_reference(SQUAD, market(), view, view, calibrated=frozenset())
    assert [s.move for s in taken] == [Move(11, 20)]


def test_plan_taking_the_tie_break_winner_passes_the_reference_check():
    view = tie_view()
    report = evaluate_plan(SQUAD, [Move(11, 21)], market(), view, view, calibrated=MID)
    assert report.verdict_reasons == ()
    assert [(t.incumbent.move, t.winner.move, t.reason) for t in report.tie_breaks] \
        == [(Move(11, 20), Move(11, 21), "p4 0.42 v 0.30")]
    report = evaluate_plan(SQUAD, [Move(11, 20)], market(), view, view, calibrated=MID)
    assert len(report.verdict_reasons) == 1
    assert "tie-break" in report.verdict_reasons[0]
    assert "P11 → P21" in report.verdict_reasons[0]


def test_a_blend_decided_tie_adds_no_reason():
    view = tie_view(a_p4=None, b_p4=None, a_ret=None, b_ret=None)
    report = evaluate_plan(SQUAD, [Move(11, 20)], market(), view, view, calibrated=MID)
    assert report.verdict_reasons == ()


def test_a_tie_the_plan_does_not_touch_leaves_the_gain_bar_alone():
    """C replaces P12 at +2.15. The blend-best single is A (P11 → P20, +2.40);
    adding B, which wins A's tie at +2.10, must not lower the bar for C."""
    def view(with_b):
        v = with_pool(squad_view(), row(20, M, 3 + 2.4 / 6, p4_3=0.30, ret5=(1, 5)),
                      row(22, M, 3 + 2.15 / 6))
        if with_b:
            v[21] = row(21, M, 3 + 2.1 / 6, p4_3=0.42, ret5=(4, 5))
        return v

    for with_b in (False, True):
        v = view(with_b)
        report = evaluate_plan(SQUAD, [Move(12, 22)], market(), v, v, calibrated=MID)
        assert any("below the blend-only greedy reference +2.400" in reason
                   for reason in report.verdict_reasons), with_b
    v = view(True)
    report = evaluate_plan(SQUAD, [Move(11, 21)], market(), v, v, calibrated=MID)
    assert report.verdict_reasons == ()


def bank_view():
    """A (P11 → P20, £5.0m, +2.4) and B (P11 → P21, £5.5m, +2.1) tie and B wins
    on ret5. The goalkeeper P22 (£5.5m, +2.2) stays affordable from a £0.5m
    bank only after the cheaper A, so the tie-break reference is [B] at +2.1
    while the blend-only reference is [A, P2 → P22] at +4.6."""
    eps = [5, 1, 4, 4, 4, 2, 2, 5, 5, 5, 3, 3.5, 6, 4, 1]
    return with_pool(squad_view(eps), row(20, M, 3 + 2.4 / 6, ret5=(1, 5)),
                     row(21, M, 3 + 2.1 / 6, price=55, ret5=(4, 5)),
                     row(22, G, 5 + 2.2 / 6, price=55))


def test_the_tie_break_reference_bars_a_plan_that_takes_its_winners():
    view, none = bank_view(), frozenset()
    report = evaluate_plan(SQUAD, [Move(11, 21)], market(bank=5, free=2), view, view,
                           calibrated=none)
    assert [s.move for s in report.reference] == [Move(11, 21)]
    assert report.blend_reference_gain[0] == pytest.approx(4.6)
    assert report.verdict_reasons == ()


def test_a_plan_off_the_tie_break_keeps_the_blend_only_bar_when_references_diverge():
    view, none = bank_view(), frozenset()
    report = evaluate_plan(SQUAD, [Move(11, 20), Move(2, 22)], market(bank=5, free=2),
                           view, view, calibrated=none)
    assert any("departs from the tie-break" in r for r in report.verdict_reasons)


def chain_view(a_ret, b_ret, c_ret):
    return with_pool(squad_view(), row(20, M, 3 + 2.4 / 6, ret5=a_ret),
                     row(21, M, 3 + 2.3 / 6, ret5=b_ret), row(22, M, 3 + 2.1 / 6, ret5=c_ret))


def test_a_tie_chain_is_judged_by_its_final_winner():
    view = chain_view((2, 5), (2, 5), (4, 5))
    none = frozenset()
    for move in (Move(11, 20), Move(11, 21)):
        report = evaluate_plan(SQUAD, [move], market(), view, view, calibrated=none)
        (tie,) = [r for r in report.verdict_reasons if "departs from the tie-break" in r]
        assert "takes P11 → P22 (ret5 4/5 v 2/5)" in tie, move
    report = evaluate_plan(SQUAD, [Move(11, 22)], market(), view, view, calibrated=none)
    assert report.verdict_reasons == ()


def test_a_group_is_decided_by_the_criterion_that_unseated_the_blend_best_move():
    view = chain_view((1, 5), (4, 5), (4, 5))
    report = evaluate_plan(SQUAD, [], market(), view, view, calibrated=frozenset())
    (group,) = report.tie_groups
    assert [t.criterion for t in group.ties] == [Criterion.RET5, Criterion.BLEND]
    assert group.winner.move == Move(11, 21) and group.decided_by is Criterion.RET5
    view = chain_view((3, 5), (3, 5), (3, 5))
    report = evaluate_plan(SQUAD, [], market(), view, view, calibrated=frozenset())
    (group,) = report.tie_groups
    assert group.winner == group.best and group.decided_by is Criterion.BLEND


def test_a_displaced_move_names_the_final_winner_not_an_intermediate_one():
    view = chain_view((1, 5), (3, 5), (5, 5))
    report = evaluate_plan(SQUAD, [Move(11, 20)], market(), view, view,
                           calibrated=frozenset())
    (reason,) = report.verdict_reasons
    assert "takes P11 → P22" in reason and "P11 → P21" not in reason


def test_the_chip_gate_measures_against_the_blend_only_reference():
    view = tie_view()
    report = evaluate_plan(SQUAD, [Move(11, 20)], market(), view, view, chip="wildcard",
                           calibrated=MID)
    assert [s.move for s in report.reference] == [Move(11, 21)]
    (reason,) = report.verdict_reasons
    assert "+0.000 / +0.000 over the greedy plan" in reason


# ------------------------------------------------ the playable reference

KEEP, BREAK, OTHER = Move(11, 20), Move(6, 21), Move(1, 22)
RIVAL = Move(6, 23)


def breaking_views(*, other=True, rival=False):
    """KEEP (P11 → P20) is the best single: +2.70 / −2.28, passing on its
    own. BREAK (P6 → P21) passes after it (+1.80 / −1.32), but on the prior
    reading P6 is the defender who covers P11's slot, so beside BREAK
    KEEP's marginal reads +2.70 / −3.60 and fails blend + prior ≥ 0. OTHER
    (P1 → P22, +1.68 / +1.68) touches neither. RIVAL (P6 → P23, +2.10 /
    +0.00 after KEEP) keeps P20 covered and near-ties BREAK, which returned
    more often. P21 and P23 join club 50 with P3, P4 and P6, so only P6 may
    make way for them."""
    clubs = {3: 50, 4: 50, 6: 50}

    def build(eps, ep20, ep21, ep23):
        view = {pid: row(pid, pos, ep, club=clubs.get(pid))
                for pid, pos, ep in zip(SQUAD, LAYOUT, eps)}
        view[20] = row(20, M, ep20)
        view[21] = row(21, D, ep21, club=50, ret5=(5, 5))
        if other:
            view[22] = row(22, G, 5.28)
        if rival:
            view[23] = row(23, D, ep23, club=50, ret5=(1, 5))
        return view

    blend = build([5, 1, 4, 4, 4, 2, 2.2, 5, 5, 5, 3, 3, 6, 4, 1], 3.45, 3.3, 3.35)
    prior = build([5, 1, 4, 4, 4, 2.62, 2, 5, 5, 5, 3, 3.3, 6, 4, 1], 0, 2.4, 2.62)
    return blend, prior


def plan_moves(reference):
    return [s.move for s in reference]


def test_the_reference_skips_a_move_that_breaks_one_already_taken():
    blend, prior = breaking_views()
    reference = greedy_reference(SQUAD, market(free=2), blend, prior)
    assert plan_moves(reference) == [KEEP, OTHER]


def test_the_reference_plan_passes_and_the_breaking_plan_fails_on_the_broken_move():
    blend, prior = breaking_views()
    playable = evaluate_plan(SQUAD, [KEEP, OTHER], market(free=2), blend, prior)
    assert playable.verdict_reasons == ()
    broken = evaluate_plan(SQUAD, [KEEP, BREAK], market(free=2), blend, prior)
    assert any(r.startswith("P11 → P20 +2.700 / -3.600") and "fails the free gate" in r
               for r in broken.verdict_reasons)


def test_a_further_free_move_that_breaks_none_still_fails_a_short_plan():
    blend, prior = breaking_views()
    report = evaluate_plan(SQUAD, [KEEP], market(free=2), blend, prior)
    assert any(r.startswith("further free move passes: P1 → P22") for r in
               report.verdict_reasons)
    assert not any("P6 → P21" in r for r in report.verdict_reasons)


def test_banking_fails_when_the_reference_moves():
    blend, prior = breaking_views()
    report = evaluate_plan(SQUAD, [], market(free=2), blend, prior)
    assert any(r.startswith("further free move passes: P11 → P20") for r in
               report.verdict_reasons)


def test_without_another_move_the_reference_stops_rather_than_break_its_first():
    blend, prior = breaking_views(other=False)
    assert plan_moves(greedy_reference(SQUAD, market(free=2), blend, prior)) == [KEEP]
    report = evaluate_plan(SQUAD, [KEEP], market(free=2), blend, prior)
    assert report.verdict_reasons == ()
    assert report.next_best.move == BREAK
    assert report.next_best_breaks == (KEEP,)


def test_the_breaking_move_alone_falls_below_the_reference_and_banking_fails():
    blend, prior = breaking_views(other=False)
    alone = evaluate_plan(SQUAD, [BREAK], market(free=2), blend, prior)
    assert alone.verdict_reasons == (
        "plan gain +1.800 below the blend-only greedy reference +2.700",)
    banked = evaluate_plan(SQUAD, [], market(free=2), blend, prior)
    assert any(r.startswith("further free move passes: P11 → P20")
               for r in banked.verdict_reasons)


def test_the_best_single_after_a_plan_names_the_move_it_breaks():
    blend, prior = breaking_views(other=False)
    report = evaluate_plan(SQUAD, [KEEP], market(free=2), blend, prior)
    (line,) = [line for line in _after_plan_lines(report, blend)
               if line.startswith("after plan")]
    assert line.startswith("after plan, best single: P6 → P21 +1.800 / -1.320")
    assert "passes alone, breaks P11 → P20" in line


def test_a_near_tie_challenger_that_breaks_a_taken_move_is_not_in_the_group():
    blend, prior = breaking_views(other=False, rival=True)
    report = evaluate_plan(SQUAD, [KEEP, RIVAL], market(free=2), blend, prior,
                           calibrated=frozenset())
    assert plan_moves(report.reference) == [KEEP, RIVAL]
    assert all(BREAK not in {m.move for m in group.members} for group in report.tie_groups)
    assert report.verdict_reasons == ()


def test_the_chip_gate_measures_against_the_playable_blend_only_reference():
    blend, prior = breaking_views()
    report = evaluate_plan(SQUAD, [KEEP, BREAK], market(free=2), blend, prior,
                           chip="wildcard")
    (reason,) = report.verdict_reasons
    assert "+0.120 / -3.000 over the greedy plan" in reason


def hit_view():
    """Two MID upgrades with one free transfer: +12.0 free, then +6.0 as a hit."""
    return gains_view(row(20, M, 4), row(21, M, 5))


REFERENCE_FIXTURES = {
    "breaking": (lambda: breaking_views(), market(free=2), {}),
    "breaking, no other move": (lambda: breaking_views(other=False), market(free=2), {}),
    "near tie on a breaking move": (lambda: breaking_views(other=False, rival=True),
                                    market(free=2), {"calibrated": frozenset()}),
    "tie-break divergence": (lambda: (bank_view(), bank_view()), market(bank=5, free=2),
                             {"calibrated": frozenset()}),
    "tie chain": (lambda: (chain_view((1, 5), (3, 5), (5, 5)),) * 2, market(),
                  {"calibrated": frozenset()}),
    "p4 tie": (lambda: (tie_view(),) * 2, market(), {"calibrated": MID}),
    "band-low": (lambda: (with_pool(squad_view(), row(20, D, 3.5), row(21, D, 3.4)),) * 2,
                 market(), {"band_low": BandLow({20: (0.2,) * 6})}),
    "hit slot": (lambda: (hit_view(),) * 2, market(free=1), {}),
    "prior sign flip": (lambda: (gains_view(row(20, M, 3.5), row(21, M, 3.4)),
                                 gains_view(row(20, M, 0), row(21, M, 3.4))), market(), {}),
}


def breaking_reasons(reasons):
    """The reasons a reference can earn only by breaking the transfer rule:
    a departure from the tie-break is the blend-only reference's by design."""
    return [r for r in reasons if "departs from the tie-break" not in r]


@pytest.mark.parametrize("name", REFERENCE_FIXTURES)
def test_each_reference_passes_its_own_verdict(name):
    views, money, options = REFERENCE_FIXTURES[name]
    blend, prior = views()
    report = evaluate_plan(SQUAD, [], money, blend, prior, **options)
    assert report.unplayable_references == ()
    reference = plan_moves(greedy_reference(SQUAD, money, blend, prior, **options))
    assert evaluate_plan(SQUAD, reference, money, blend, prior, **options).verdict_reasons \
        == ()
    blend_only = plan_moves(greedy_reference(SQUAD, money, blend, prior, tie_break=False,
                                             **options))
    graded = evaluate_plan(SQUAD, blend_only, money, blend, prior, **options)
    assert breaking_reasons(graded.verdict_reasons) == []


@pytest.mark.parametrize("seed", [0, 7, 13])
def test_a_random_market_reference_passes_its_own_verdict(seed):
    """Seeds 7 and 13 once built a reference whose hit, paid by its lowest
    marginal, failed the hit gate."""
    view, money = random_market(seed)
    blend = {pid: r if pid not in SQUAD else row(pid, r.position, r.ep_gw, club=pid % 8 + 1,
                                                  price=r.price)
             for pid, r in view.items()}  # a legal squad: at most two a club
    rng = random.Random(seed)
    prior = {pid: row(pid, r.position, tuple(e + rng.uniform(-3, 1) for e in r.ep_gw),
                      club=r.club, price=r.price) for pid, r in blend.items()}
    money = Market(money.sell, money.bank, 5, money.sell_basis)
    report = evaluate_plan(SQUAD, [], money, blend, prior)
    assert report.unplayable_references == ()
    reference = plan_moves(report.reference)
    assert evaluate_plan(SQUAD, reference, money, blend, prior).verdict_reasons == ()


def test_a_reference_with_a_hit_passes_its_own_verdict():
    blend = hit_view()
    reference = greedy_reference(SQUAD, market(free=1), blend, blend)
    assert plan_moves(reference) == [Move(11, 21), Move(12, 20)]
    report = evaluate_plan(SQUAD, plan_moves(reference), market(free=1), blend, blend)
    assert report.hits == 4 and report.verdict_reasons == ()
    assert [b is None for b in report.reference_bars] == [False, True]


def test_next_best_after_the_winner_skips_the_displaced_swap():
    view = tie_view(eps=[5, 1, 4, 4, 4, 2, 2, 5, 5, 5, 3, 3.5, 6, 4, 1])
    report = evaluate_plan(SQUAD, [Move(11, 21)], market(free=2), view, view, calibrated=MID)
    assert report.verdict_reasons == ()
    assert report.next_best is not None and report.next_best.move != Move(21, 20)


# ------------------------------------------ bank unlocks and linked pairs


def test_bank_unlock_names_the_smallest_extra_bank_that_lets_a_move_pass_the_free_gate():
    blend = gains_view(row(20, M, 4, price=63), row(21, M, 4, price=55),
                       row(22, M, 3 + 1.0 / 6, price=52), row(23, M, 9, price=50))
    unlocks = bank_unlocks(SQUAD, market(), blend, blend, n=10)
    assert [(u.move, u.extra) for u in unlocks] == [
        (Move(11, 21), 5), (Move(12, 21), 5), (Move(11, 20), 13), (Move(12, 20), 13)]
    assert unlocks[0].blend == pytest.approx(6.0) and unlocks[0].prior == pytest.approx(6.0)
    assert bank_unlocks(SQUAD, market(bank=3), blend, blend, n=1)[0].extra == 2


def test_bank_unlock_judges_each_single_against_its_own_bar():
    blend = gains_view(row(20, M, 3 + 1.3 / 6, price=55))
    assert bank_unlocks(SQUAD, market(), blend, blend, bar=LOWERED) == []
    unlock, = bank_unlocks(SQUAD, market(free=3), blend, blend, n=1, bar=LOWERED)
    assert (unlock.move, unlock.bar.text()) == (Move(11, 20), "1.25 (ft_held −0.25)")


def test_bank_unlock_needs_the_prior_reading_too_and_respects_the_club_limit():
    blend = gains_view(row(20, M, 3.5, price=63), row(21, M, 4, price=55, club=70))
    prior = gains_view(row(20, M, 0, price=63), row(21, M, 4, price=55, club=70))
    for pid in (2, 3, 4):
        blend[pid] = prior[pid] = row(pid, blend[pid].position, blend[pid].ep_gw, club=70)
    assert bank_unlocks(SQUAD, market(), blend, prior) == []


def linked_view(*extra):
    """Upgrade P11 (MID, 3 EP) to P30 (5 EP, £6.0m) needs £1.0m that only
    selling P15 (bench FWD, 1 EP) for a £4.0m forward frees."""
    return with_pool(squad_view(), row(30, M, 5, price=60), row(31, F, 1, price=40), *extra)


def test_a_linked_pair_is_an_unaffordable_upgrade_funded_by_the_other_move():
    blend = linked_view(row(32, M, 4, price=50), row(33, M, 9, price=80))
    pairs = linked_pairs(SQUAD, market(), blend, blend, n=50)
    pair = pairs[0]
    assert (pair.upgrade, pair.funding, pair.bank_after) == (Move(11, 30), Move(15, 31), 0)
    assert {p.upgrade.into for p in pairs} == {30}  # 32 is affordable, 33 never is
    assert {p.funding.into for p in pairs} == {31}
    plan = apply_moves(SQUAD, [pair.upgrade, pair.funding], market(), blend)[0]
    assert pair.blend == pytest.approx(objective(plan, blend) - objective(SQUAD, blend))
    assert pair.prior == pytest.approx(12.0)


def test_a_linked_pair_names_the_bar_each_of_its_moves_faces():
    blend = linked_view()
    pair = linked_pairs(SQUAD, market(free=5), blend, blend, bar=bar_with(Buying(31, -1.0)))[0]
    assert [b.text() for b in pair.bars] == ["1.5", "0.5 (buying −1.0)"]


def test_a_linked_pair_keeps_the_club_limit_and_one_row_per_two_sales():
    blend = linked_view(row(34, F, 1, price=40, club=70), row(35, F, 1, price=38))
    blend[30] = row(30, M, 5, price=60, club=70)
    for pid in (2, 3):
        blend[pid] = row(pid, blend[pid].position, blend[pid].ep_gw, club=70)
    pairs = linked_pairs(SQUAD, market(), blend, blend, n=50)
    assert (pairs[0].upgrade, pairs[0].funding, pairs[0].bank_after) == \
        (Move(11, 30), Move(15, 35), 2)
    assert 34 not in {p.funding.into for p in pairs}
    sales = [frozenset((p.upgrade.out, p.funding.out)) for p in pairs]
    assert len(sales) == len(set(sales))


def random_market(seed: int):
    rng = random.Random(seed)
    eps = [rng.uniform(1, 6) for _ in SQUAD]
    view = {pid: row(pid, pos, ep, club=rng.randint(1, 8), price=rng.randint(40, 80))
            for pid, pos, ep in zip(SQUAD, LAYOUT, eps)}
    for pid in range(100, 220):
        position = LAYOUT[rng.randrange(len(LAYOUT))]
        view[pid] = row(pid, position, tuple(rng.uniform(0.5, 7) for _ in range(6)),
                        club=rng.randint(1, 20), price=rng.randint(39, 100))
    sell = {pid: view[pid].price for pid in SQUAD}
    return view, Market(sell, rng.randint(0, 10), 2, "relayed")


@pytest.mark.parametrize("seed", range(8))
def test_the_pruned_linked_pair_search_matches_the_exhaustive_one(seed):
    view, money = random_market(seed)
    pruned = linked_pairs(SQUAD, money, view, view)
    exhaustive = linked_pairs(SQUAD, money, view, view, depth=None)
    assert exhaustive
    assert pruned == exhaustive


def test_rows_without_consistency_fields_load():
    bootstrap = Bootstrap.model_validate(bootstrap_payload(
        elements=[player_payload(id=1, element_type=3), player_payload(id=2, element_type=3)],
        teams=[team_payload(id=1)], events=[event_payload(id=GW, is_next=True)]))
    old = {"id": 1, "ep_gw": [1.0] * 6}
    new = {"id": 2, "ep_gw": [1.0] * 6, "p4_gw": [0.3, 0.6, 0.0, 0.9], "returns5": [2, 4]}
    rows = rows_from_documents([old, new], bootstrap)
    assert rows[1].p4_3 is None and rows[1].ret5 is None
    assert rows[2].p4_3 == pytest.approx(0.3) and rows[2].ret5 == (2, 4)


def test_rows_carry_the_model_rates_the_form_conditions_compare_against():
    bootstrap = Bootstrap.model_validate(bootstrap_payload(
        elements=[player_payload(id=1, element_type=3), player_payload(id=2, element_type=3)],
        teams=[team_payload(id=1)], events=[event_payload(id=GW, is_next=True)]))
    rated = {"id": 1, "ep_gw": [1.0] * 6,
             "rates": {"xg90": 0.3, "xa90": 0.15, "dc90": 7.5}}
    rows = rows_from_documents([rated, {"id": 2, "ep_gw": [1.0] * 6}], bootstrap)
    assert rows[1].xgi90 == pytest.approx(0.45) and rows[1].dc90 == pytest.approx(7.5)
    assert rows[2].xgi90 is None and rows[2].dc90 is None


# ----------------------------------------------------------- load_views

GW = 3


def _seed(tmp_path, *, extra_player=False):
    """`extra_player` adds an unjudged MID above £4.5m."""
    store = SnapshotStore(tmp_path / "raw")
    players = [player_payload(id=1, web_name="Alpha", team=1, element_type=3, now_cost=60),
               player_payload(id=2, web_name="Beta", team=2, element_type=3, now_cost=45)]
    if extra_player:
        players.append(player_payload(id=3, web_name="Gamma", team=2, element_type=3,
                                      now_cost=80))
    store.save(GW, "bootstrap", bootstrap_payload(
        elements=players, teams=[team_payload(id=1, short_name="TST"),
                                 team_payload(id=2, short_name="OPP")],
        events=[event_payload(id=GW, is_next=True)]), "seed://test")
    store.save(GW, "players/summary-1", element_summary_payload(
        history_past=[past_season_payload(minutes=2700, expected_goals="9.0")]), "seed://test")
    gw_dir = tmp_path / "analysis" / f"gw{GW}"
    gw_dir.mkdir(parents=True)
    (gw_dir / "fixtures.json").write_text(json.dumps({
        "schema_version": 1, "gw": GW, "base_lambda": {"home": 1.54, "away": 1.33},
        "ratings": {"TST": {"att": 1.0, "defw": 1.0}, "OPP": {"att": 1.0, "defw": 1.0}},
        "fixtures": [{"club": "TST", "gw": g, "opp": "OPP", "venue": "H", "lambda_att": 1.5,
                      "lambda_def": 1.0, "p_cs": 0.3} for g in range(GW, GW + 6)]}))
    for position in ("GKP", "DEF", "FWD"):
        (gw_dir / f"inputs-{position}.json").write_text(json.dumps(
            {"schema_version": 1, "gw": GW, "position": position, "players": []}))
        (gw_dir / f"players-{position}.json").write_text("[]")
    (gw_dir / "inputs-MID.json").write_text(json.dumps({
        "schema_version": 1, "gw": GW, "position": "MID",
        "players": [{"id": 1, "name": "Alpha", "p_start": 0.9, "uncertainty": "MED",
                     "notes": "starter"}]}))
    return store, tmp_path / "analysis"


def test_load_views_prior_equals_the_ep_cli_at_prior_weight_one(tmp_path, capsys):
    from fpl.__main__ import main

    store, analysis = _seed(tmp_path)
    gw_dir = analysis / f"gw{GW}"
    assert main(["--data-root", str(tmp_path / "raw"), "ep", "--gw", str(GW), "--history-from", "summaries",
                 "--position", "MID", "--analysis-root", str(analysis),
                 "--decisions-root", str(tmp_path / "decisions")]) == 0
    prior_out = tmp_path / "prior-MID.json"
    assert main(["--data-root", str(tmp_path / "raw"), "ep", "--gw", str(GW), "--history-from", "summaries",
                 "--position", "MID", "--analysis-root", str(analysis),
                 "--decisions-root", str(tmp_path / "decisions"),
                 "--prior-weight", "1.0", "--out", str(prior_out)]) == 0
    capsys.readouterr()
    blend, prior = load_views(store, analysis, GW)
    expected = {r["id"]: tuple(r["ep_gw"]) for r in json.loads(prior_out.read_text())}
    assert {pid: r.ep_gw for pid, r in prior.items()} == expected
    written = json.loads((gw_dir / "players-MID.json").read_text())[0]
    assert blend[1].ep_gw == tuple(written["ep_gw"])
    assert blend[1].price == 60 and blend[1].club == 1 and blend[1].uncertainty == "MED"
    assert blend[1].p_start0 == 0.9
    assert blend[1].defcon_share == pytest.approx(
        written["terms"]["defcon"] / written["ep_total6"])
    assert force_prior_weight(load_inputs(gw_dir / "inputs-MID.json"), 1.0)


def test_load_views_allows_unjudged_players_the_blend_view_lacks(tmp_path):
    from fpl.__main__ import main

    store, analysis = _seed(tmp_path, extra_player=True)
    assert main(["--data-root", str(tmp_path / "raw"), "ep", "--gw", str(GW), "--history-from", "summaries",
                 "--position", "MID", "--analysis-root", str(analysis),
                 "--decisions-root", str(tmp_path / "decisions"),
                 "--allow-missing-ids", "3"]) == 0
    blend, prior = load_views(store, analysis, GW)
    assert 3 not in blend and 3 not in prior and 1 in prior


def _write_mid_players(tmp_path, analysis):
    from fpl.__main__ import main

    assert main(["--data-root", str(tmp_path / "raw"), "ep", "--gw", str(GW),
                 "--position", "MID", "--analysis-root", str(analysis),
                 "--decisions-root", str(tmp_path / "decisions"),
                 "--history-from", "summaries"]) == 0
    return analysis / f"gw{GW}" / "players-MID.json"


def _restamp(path, digest):
    rows = json.loads(path.read_text())
    for document in rows:
        if digest is None:
            document.pop("model", None)
        else:
            document["model"] = digest
    path.write_text(json.dumps(rows))
    return rows


def test_objective_refuses_mixed_model_digests(tmp_path):
    store, analysis = _seed(tmp_path)
    mid = _write_mid_players(tmp_path, analysis)
    other = dict(json.loads(mid.read_text())[0], id=2, model="0badc0de")
    (analysis / f"gw{GW}" / "players-DEF.json").write_text(json.dumps([other]))
    with pytest.raises(ValueError, match="players files built by another model version") as exc:
        load_views(store, analysis, GW)
    message = str(exc.value)
    assert "players-DEF.json" in message and "0badc0de" in message
    assert "players-MID.json" in message and DEFAULT_CONFIG.digest() in message
    assert "rerun `fpl ep`" in message


def test_objective_refuses_a_digest_other_than_the_code(tmp_path):
    store, analysis = _seed(tmp_path)
    _restamp(_write_mid_players(tmp_path, analysis), "0badc0de")
    with pytest.raises(ValueError, match="players files built by another model version") as exc:
        load_views(store, analysis, GW)
    assert "players-MID.json" in str(exc.value) and "0badc0de" in str(exc.value)


def test_objective_refuses_a_fixtures_file_rated_at_another_half_life(tmp_path):
    """The players files match the code's model here, so only the prior-only
    rebuild can catch a fixtures.json re-rated after `fpl ep`."""
    store, analysis = _seed(tmp_path)
    _write_mid_players(tmp_path, analysis)
    path = analysis / f"gw{GW}" / "fixtures.json"
    path.write_text(json.dumps({**json.loads(path.read_text()), "club_half_life_matches": 5}))
    with pytest.raises(ValueError, match="rated with club half-life 5"):
        load_views(store, analysis, GW)


def test_load_views_skips_the_digest_check_for_historical_files(tmp_path):
    store, analysis = _seed(tmp_path)
    _restamp(_write_mid_players(tmp_path, analysis), "0badc0de")
    blend, prior = load_views(store, analysis, GW, check_digest=False)
    assert 1 in blend and 1 in prior


@pytest.mark.parametrize("half_life", [None, 5])
def test_historical_views_use_the_half_life_their_fixtures_were_rated_with(
        tmp_path, monkeypatch, half_life):
    from dataclasses import replace

    from fpl import objective

    store, analysis = _seed(tmp_path)
    _write_mid_players(tmp_path, analysis)
    expected = load_views(store, analysis, GW)
    if half_life is None:
        monkeypatch.setattr(objective, "DEFAULT_CONFIG",
                            replace(DEFAULT_CONFIG, club_half_life_matches=5.0))
    else:
        path = analysis / f"gw{GW}" / "fixtures.json"
        path.write_text(json.dumps(
            {**json.loads(path.read_text()), "club_half_life_matches": half_life}))
    assert load_views(store, analysis, GW, check_digest=False) == expected


def test_objective_accepts_rows_without_a_digest(tmp_path):
    store, analysis = _seed(tmp_path)
    _restamp(_write_mid_players(tmp_path, analysis), None)
    blend, prior = load_views(store, analysis, GW)
    assert 1 in blend and 1 in prior


def test_objective_judges_legacy_and_current_rows_on_the_current_digest(tmp_path):
    store, analysis = _seed(tmp_path)
    mid = _write_mid_players(tmp_path, analysis)
    legacy = {k: v for k, v in json.loads(mid.read_text())[0].items() if k != "model"}
    (analysis / f"gw{GW}" / "players-DEF.json").write_text(json.dumps([dict(legacy, id=2)]))
    blend, _ = load_views(store, analysis, GW)
    assert set(blend) == {1, 2}


def test_load_views_reads_the_prior_reading_through_the_history_it_is_given(tmp_path):
    from fpl.__main__ import main
    from fpl.season_store import History

    store, analysis = _seed(tmp_path)
    assert main(["--data-root", str(tmp_path / "raw"), "ep", "--gw", str(GW), "--history-from", "summaries",
                 "--position", "MID", "--analysis-root", str(analysis),
                 "--decisions-root", str(tmp_path / "decisions")]) == 0
    asked: list[tuple[int, tuple[int, ...]]] = []

    class Recording(History):
        def summaries(self, gw, ids, *, pinned=()):
            ids = tuple(ids)
            asked.append((gw, ids))
            return super().summaries(gw, ids, pinned=pinned)

    default = load_views(store, analysis, GW)
    recorded = load_views(store, analysis, GW, Recording("summaries", tmp_path / "raw"))

    assert recorded == default
    assert [gw for gw, _ in asked] == [GW] * 4 and any(1 in ids for _, ids in asked)


def test_a_club_over_the_limit_cannot_swap_one_of_its_own_for_another():
    """A player who changes clubs can leave four of one club in the squad; a
    swap inside that club keeps four, which `apply_moves` refuses."""
    view = squad_view()
    for pid in (3, 4, 5, 6):
        view[pid] = row(pid, D, 4, club=99)
    view[40] = row(40, D, 9, club=99)
    assert [s for s in legal_singles(SQUAD, market(), view, view) if s.move.into == 40] == []
    assert evaluate_plan(SQUAD, [], market(), view, view).reference == ()
    view[6] = row(6, D, 4)
    assert {s.move.out for s in legal_singles(SQUAD, market(), view, view)
            if s.move.into == 40} == {3, 4, 5}
