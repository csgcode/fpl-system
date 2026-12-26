"""Whole transfer plans: the plan rule, the ranking, the bench charge, and the
search against a brute force that shares no code with it."""

from __future__ import annotations

import random
from collections import Counter
from dataclasses import dataclass, replace
from itertools import combinations, permutations
from typing import ClassVar

import pytest

from fpl import plan_search
from fpl.models import Position
from fpl.objective import (
    HORIZON,
    SHAPE,
    BandLow,
    Market,
    Move,
    Row,
    View,
    best_lineup,
    objective,
)
from fpl.plan_search import (
    ABSENT_BY_WEEK,
    PlanReading,
    absence,
    bench_value,
    bench_weights,
    grade_plan,
    plan_document,
    plan_lines,
    read_plans,
    search_plans,
)
from fpl.transfer_bar import BarConfig, FtHeld, MoveFacts, Reading, TransferBar

G, D, M, F = Position.GKP, Position.DEF, Position.MID, Position.FWD
LAYOUT = [G, G] + [D] * 5 + [M] * 5 + [F] * 3
SQUAD = list(range(1, 16))
FLOOR = 0.0


def row(pid, position, ep, *, club=None, price=50, status="a", p=1.0) -> Row:
    eps = tuple(float(v) for v in ep) if isinstance(ep, (tuple, list)) else (float(ep),) * 6
    starts = tuple(p) if isinstance(p, (tuple, list)) else (float(p),) * 6
    return Row(id=pid, name=f"P{pid}", position=position, club=club or pid, price=price,
               status=status, ep_gw=eps, p_start0=starts[0], uncertainty="LOW",
               defcon_share=0.0, p_start_gw=starts)


def view_of(*extra: Row, eps=None) -> dict[int, Row]:
    """GK 5/1, five 4-point defenders, five 5-point midfielders, forwards
    6, 5 and a 1-point one on the bench."""
    eps = eps or [5, 1, 4, 4, 4, 4, 4, 5, 5, 5, 5, 5, 6, 5, 1]
    rows = [row(pid, pos, ep) for pid, pos, ep in zip(SQUAD, LAYOUT, eps)]
    return {r.id: r for r in (*rows, *extra)}


def market(bank=0, free=3, sell=None) -> Market:
    return Market(sell or dict.fromkeys(SQUAD, 50), bank, free, "relayed")


def search(view, prior=None, *, bank=0, free=3, **kw):
    return search_plans(SQUAD, market(bank, free), view, prior or view, **kw)


def grade(view, moves, prior=None, *, bank=0, free=3, **kw):
    return grade_plan(SQUAD, moves, market(bank, free), view, prior or view, **kw)


@dataclass(frozen=True)
class PerPlayer:
    """Holds for a fixed set of ids on one side of the move."""

    ids: frozenset[int]
    sold: bool
    adjustment: float
    code: ClassVar[str] = "fake"
    reads: ClassVar[str] = ""
    scope: ClassVar[str] = "move"

    def reading(self, facts: MoveFacts) -> Reading:
        return Reading((facts.out if self.sold else facts.into).id in self.ids, "fake")


# ----------------------------------------------------------- brute force


class Brute:
    """The rule as the definition reads: every plan scored from best_lineup,
    every part listed, every difference tested."""

    def __init__(self, squad, market_, blend, prior, bar, band):
        self.squad, self.market, self.bar, self.band = squad, market_, bar, band
        self.views = (blend, prior)
        self.weeks = [k for k in range(HORIZON)
                      if any(v[pid].ep(k) for v in self.views for pid in v)]
        self.cache = {}
        self.weights = [{k: self.owned_weights(view, k) for k in self.weeks}
                        for view in self.views]
        self.owned = self.raw(frozenset(squad))

    def owned_weights(self, view, k):
        chances = [1.0] + [0.0] * 10
        for pid in best_lineup(self.squad, view, k).xi:
            if view[pid].position == G:
                continue
            q = self.absent(view[pid], k)
            chances = [chances[n] * (1 - q) + (chances[n - 1] * q if n else 0.0)
                       for n in range(11)]
        return [sum(chances[j:]) for j in (1, 2, 3)]

    def raw(self, ids):
        found = []
        for view, weights in zip(self.views, self.weights):
            points = bench = 0.0
            for k in self.weeks:
                lineup = best_lineup(sorted(ids), view, k)
                points += lineup.points
                subs = [pid for pid in lineup.bench if view[pid].position != G]
                bench += sum(w * view[pid].ep(k) for w, pid in zip(weights[k], subs))
            found.append((points, bench))
        return found

    @staticmethod
    def absent(player, k):
        by_week = (.01, .02, .04, .06, .08, .11)[k]
        p = player.p_start_gw[k]
        if player.ep(k) == 0:
            return 1.0
        if p >= .85:
            return by_week
        return max(by_week, .10 if p >= .70 else .17 if p >= .50 else .30 if p >= .25
                   else .50 if p >= .05 else .80)

    def score(self, plan):
        """(blend gain, prior gain, bars) or None when the plan is illegal."""
        if plan not in self.cache:
            self.cache[plan] = self._score(*plan)
        return self.cache[plan]

    def _score(self, outs, ins):
        if not outs:
            return 0.0, 0.0, 0.0
        blend = self.views[0]
        after = (frozenset(self.squad) - outs) | ins
        if self.market.bank + sum(self.market.sell[o] for o in outs) \
                - sum(blend[i].price for i in ins) < 0:
            return None
        clubs = [blend[pid].club for pid in after]
        if any(clubs.count(blend[i].club) > 3 for i in ins):
            return None
        drop = sum(self.band.total(i) for i in ins) - sum(self.band.total(o) for o in outs)
        gains = [now[0] - was[0] - max(0.0, was[1] - now[1]) - drop
                 for now, was in zip(self.raw(after), self.owned)]
        pairing = next(p for p in permutations(sorted(ins)) if all(
            blend[o].position == blend[i].position for o, i in zip(sorted(outs), p)))
        bars = sum(self.bar.of(Move(o, i), blend, self.market.free_transfers).value
                   for o, i in zip(sorted(outs), pairing))
        return gains[0], gains[1], bars

    def shape(self, ids):
        return sorted(self.views[0][pid].position for pid in ids)

    def plans(self, outs, ins, size):
        return [(frozenset(o), frozenset(i)) for o in combinations(sorted(outs), size)
                for i in combinations(sorted(ins), size) if self.shape(o) == self.shape(i)]

    def passes(self, plan):
        mine = self.score(plan)
        for size in range(len(plan[0])):
            for part in self.plans(*plan, size):
                other = self.score(part)
                if other is None:
                    continue
                blend, prior = mine[0] - other[0], mine[1] - other[1]
                if blend < mine[2] - other[2] - 1e-9 or blend + prior < FLOOR - 1e-9:
                    return False
        return True

    def run(self, sizes):
        buyable = [pid for pid, r in self.views[0].items()
                   if pid not in self.squad and r.status in "ad" and pid in self.views[1]]
        passing = {n: [plan for plan in self.plans(self.squad, buyable, n)
                       if self.score(plan) is not None and self.passes(plan)] for n in sizes}

        def by_prior(plan):
            blend, prior, _ = self.score(plan)
            bench = self.raw((frozenset(self.squad) - plan[0]) | plan[1])[0][1]
            return (-round(prior, 9), -round(blend, 9), -round(bench - self.owned[0][1], 9),
                    sorted(plan[0]), sorted(plan[1]))

        def net(plan):
            blend, _, bars = self.score(plan)
            return blend - bars

        best = {n: min(plans, key=lambda p: (-round(net(p), 9), *by_prior(p)))
                for n, plans in passing.items() if plans}
        if not best:
            return best, None
        cut = max(map(net, best.values())) - 0.5 - 1e-9
        band = [p for plans in passing.values() for p in plans if net(p) >= cut]
        return best, min(band, key=lambda p: (len(p[0]), *by_prior(p)))


def sides(plan):
    return (frozenset(m.out for m in plan.moves), frozenset(m.into for m in plan.moves))


def random_case(seed):
    """A small pool: few clubs, prices close together, some weeks blank."""
    rng = random.Random(seed)
    weeks = rng.sample(range(HORIZON), rng.choice((1, 1, 2)))
    whole = rng.random() < 0.4
    scale = rng.choice((3, 6, 12))
    clubs = rng.choice((6, 9, 30))
    blend, prior = {}, {}

    def eps():
        found = [0.0] * HORIZON
        for k in weeks:
            value = rng.uniform(0, scale)
            found[k] = float(round(value)) if whole else value
            if rng.random() < 0.05:
                found[k] = 0.0
        return found

    layout = LAYOUT + [rng.choice((G, D, D, M, M, M, F, F)) for _ in range(rng.randint(4, 9))]
    for pid, position in enumerate(layout, start=1):
        starts = [rng.choice((0.02, 0.2, 0.4, 0.6, 0.8, 0.95)) for _ in range(HORIZON)]
        blend[pid] = row(pid, position, eps(), club=rng.randint(1, clubs),
                         price=rng.randint(40, 70), p=starts,
                         status="i" if pid > 15 and rng.random() < 0.05 else "a")
        near = [v + rng.uniform(-1, 1) * scale / 6 if v else 0.0 for v in blend[pid].ep_gw]
        prior[pid] = replace(blend[pid], ep_gw=tuple(
            max(0.0, float(round(v)) if whole else v) for v in near))
    owned = Market({pid: blend[pid].price - rng.randint(0, 3) for pid in SQUAD},
                   rng.choice((-12, -3, 0, 2, 10, 60)), rng.choice((1, 2, 2, 3, 3, 4)), "relayed")
    band = BandLow({pid: tuple(rng.uniform(0, 0.6) for _ in range(HORIZON))
                    for pid in blend if rng.random() < 0.2})
    ids = list(blend)
    conditions = () if rng.random() < 0.5 else (
        FtHeld(adjustment=-0.25, minimum=3),
        PerPlayer(frozenset(rng.sample(ids, 6)), True, rng.choice((-0.5, 0.75))),
        PerPlayer(frozenset(rng.sample(ids, 6)), False, rng.choice((-0.75, 0.5))))
    bar = TransferBar(BarConfig(base=rng.choice((0.25, 1.5)), conditions=conditions))
    return blend, prior, owned, bar, band


@pytest.mark.parametrize("block", range(12))
def test_the_search_finds_what_scoring_every_plan_finds(block):
    met = set()
    for seed in range(block * 25, block * 25 + 25):
        blend, prior, owned, bar, band = random_case(seed)
        found = search_plans(SQUAD, owned, blend, prior, bar=bar, band_low=band)
        best, recommended = Brute(SQUAD, owned, blend, prior, bar, band).run(found.sizes)
        assert {n: sides(p) for n, p in found.best.items()} == best, seed
        assert (sides(found.recommended) if found.recommended else None) == recommended, seed
        assert not found.truncated
        met |= set(best)
    assert met == {1, 2, 3}


@pytest.mark.parametrize("seed", range(1000, 1060))
def test_grading_one_plan_agrees_with_the_definition(seed):
    blend, prior, owned, bar, band = random_case(seed)
    owned = replace(owned, free_transfers=5)
    brute = Brute(SQUAD, owned, blend, prior, bar, band)
    buyable = [pid for pid in blend if pid > 15 and blend[pid].status == "a"]
    rng = random.Random(seed)
    for size in (1, 2, 3, 4, 5):
        plans = [p for p in brute.plans(SQUAD, rng.sample(buyable, min(5, len(buyable))), size)
                 if brute.score(p) is not None]
        for plan in rng.sample(plans, min(4, len(plans))):
            outs = sorted(plan[0], key=lambda o: (blend[o].position, o))
            ins = sorted(plan[1], key=lambda i: (blend[i].position, -i))
            graded = grade_plan(SQUAD, [Move(o, i) for o, i in zip(outs, ins)], owned, blend,
                                prior, bar=bar, band_low=band)
            assert graded.passed == brute.passes(plan)
            blend_gain, prior_gain, bars = brute.score(plan)
            assert (graded.plan.blend, graded.plan.prior, graded.plan.bars) == pytest.approx(
                (blend_gain, prior_gain, bars))


# -------------------------------------------------------------- the rule


def funding_view(star_ep=6.0, **extra):
    """P16 costs £2m more than P8 sells for; P17 frees £2m and starts nowhere."""
    return view_of(row(16, M, star_ep, price=70), row(17, F, 1, price=30), **extra)


def test_a_sale_that_only_pays_for_a_buy_passes_as_part_of_the_plan():
    result = grade(funding_view(), [Move(8, 16), Move(15, 17)])
    assert result.passed
    assert result.plan.blend == pytest.approx(6.0)
    assert result.plan.bars == pytest.approx(3.0)
    assert not grade(funding_view(), [Move(15, 17)]).passed


def test_a_funded_plan_fails_below_its_summed_bars_and_names_doing_nothing():
    result = grade(funding_view(5.4), [Move(8, 16), Move(15, 17)])
    assert not result.passed
    assert result.beaten_by.moves == ()
    assert result.gain[0] == pytest.approx(2.4) and result.bar == pytest.approx(3.0)


def test_a_part_the_bank_cannot_pay_for_is_not_compared_until_it_can_be():
    moves = [Move(8, 16), Move(15, 17)]
    assert grade(funding_view(), moves, bank=19).passed
    affordable = grade(funding_view(), moves, bank=20)
    assert not affordable.passed
    assert affordable.beaten_by.moves == (Move(8, 16),)
    assert affordable.gain[0] == pytest.approx(0.0) and affordable.bar == pytest.approx(1.5)


def test_a_plan_that_beats_nothing_but_not_its_best_affordable_part_fails():
    """Both buys pay their bars against doing nothing; the second does not
    against the first alone."""
    view = view_of(row(16, M, 7), row(17, F, 5.2))
    result = grade(view, [Move(8, 16), Move(14, 17)])
    assert result.gain[0] == pytest.approx(1.2)
    assert result.beaten_by.moves == (Move(8, 16),)


def test_the_floor_is_applied_to_each_difference_not_to_the_whole_plan():
    blend = view_of(row(16, M, 7), row(17, F, 6))
    prior = view_of(row(16, M, 7), row(17, F, 6), eps=[5, 1, 4, 4, 4, 4, 4, 5, 5, 5, 5, 5, 6, 8, 1])
    result = grade(blend, [Move(8, 16), Move(14, 17)], prior)
    assert result.plan.combined >= 0
    assert result.beaten_by.moves == (Move(8, 16),)
    assert sum(result.gain) < 0
    assert sides(search(blend, prior).best[2]) != ({8, 14}, {16, 17})


def test_three_moves_pass_together_when_the_funding_sale_loses_points_on_its_own():
    """A starter is sold at a loss to pay for the star; a third, unrelated
    upgrade pays for itself but not on earlier seasons."""
    star, hume, lead = row(16, M, 9, price=80), row(17, D, 3.8, price=30), row(18, F, 6.5)
    eps = [5, 1, 4, 4, 4, 1, 1, 5, 5, 5, 5, 5, 6, 5, 1]
    blend = view_of(star, hume, lead, eps=eps)
    prior = view_of(star, hume, row(18, F, 4.5), eps=eps)
    moves = [Move(12, 16), Move(3, 17), Move(14, 18)]
    result = grade(blend, moves, prior, bank=10)
    assert result.passed
    # MID 5 → 9 and the armband 6 → 9; DEF 4 → 3.8; FWD 5 → 6.5.
    assert result.plan.blend == pytest.approx(6 * (4 + 3 - 0.2 + 1.5))
    assert result.plan.net == pytest.approx(result.plan.blend - 4.5)
    assert result.plan.prior == pytest.approx(6 * (4 + 3 - 0.2 - 0.5))
    found = search(blend, prior, bank=10)
    assert sides(found.recommended)[1] == {16, 17, 18}


def test_doing_nothing_is_a_part_even_with_a_negative_bank():
    view = view_of(row(16, M, 5.1, price=30))
    result = grade(view, [Move(8, 16)], bank=-15)
    assert not result.passed and result.beaten_by.moves == ()


def test_the_pairing_and_the_order_of_the_moves_do_not_matter():
    view = view_of(row(16, M, 7, price=65), row(17, M, 6.5, price=35), row(18, D, 6))
    bar = TransferBar(BarConfig(conditions=(
        FtHeld(adjustment=0.5), PerPlayer(frozenset({8}), True, 0.25),
        PerPlayer(frozenset({17}), False, -0.5))))
    plans = [grade(view, moves, bar=bar) for moves in (
        [Move(8, 16), Move(9, 17), Move(3, 18)], [Move(9, 16), Move(8, 17), Move(3, 18)],
        [Move(3, 18), Move(8, 17), Move(9, 16)])]
    assert plans[0] == plans[1] == plans[2]
    assert plans[0].plan.bars == pytest.approx(3 * 2.0 + 0.25 - 0.5)


def test_the_real_conditions_add_up_the_same_however_the_moves_are_paired():
    """Every condition of the default bar reads one side of a move or the
    deadline, so bar(a→x) + bar(b→y) = bar(a→y) + bar(b→x)."""
    from fpl.models import MatchRecord
    from fpl.transfer_bar import (
        DEFAULT_BAR,
        ClubMatch,
        Form,
    )

    rng = random.Random(7)
    view = {pid: replace(row(pid, M, 5, club=pid), xgi90=0.5, dc90=5.0) for pid in range(1, 9)}
    matches = {pid: [MatchRecord.model_construct(
        round=n, minutes=90, expected_goals=rng.uniform(0, 1.2), expected_assists=0.0,
        defensive_contribution=5.0) for n in (7, 8, 9)] for pid in view}
    clubs = [ClubMatch(n, home, home + 1, rng.uniform(0, 3), rng.uniform(0, 3))
             for n in (7, 8, 9) for home in (1, 3, 5, 7)]
    errors = {n: {pid: rng.uniform(-3, 3) for pid in view} for n in (7, 8, 9)}
    config = BarConfig(conditions=tuple(
        replace(c, adjustment=0.1 * 2 ** n) for n, c in enumerate(DEFAULT_BAR.conditions)))
    bar = TransferBar(config, Form(10, matches, clubs, errors=errors))
    values = {(o, i): bar.of(Move(o, i), view, 4).value for o in range(1, 5) for i in range(5, 9)}
    assert len(set(values.values())) > 4
    for a, b in combinations(range(1, 5), 2):
        for x, y in combinations(range(5, 9), 2):
            assert values[a, x] + values[b, y] == pytest.approx(values[a, y] + values[b, x])


def test_the_result_does_not_depend_on_the_order_of_the_inputs():
    blend, prior, owned, bar, band = random_case(3)
    owned = replace(owned, free_transfers=3)
    first = search_plans(SQUAD, owned, blend, prior, bar=bar, band_low=band)
    ids = list(blend)
    random.Random(1).shuffle(ids)
    squad = [pid for pid in ids if pid <= 15]
    again = search_plans(squad, owned, {pid: blend[pid] for pid in ids},
                         {pid: prior[pid] for pid in reversed(ids)}, bar=bar, band_low=band)
    assert {n: p.moves for n, p in again.best.items()} == {
        n: p.moves for n, p in first.best.items()}
    assert again.recommended.moves == first.recommended.moves
    assert (again.space, again.scored) == (first.space, first.scored)


CHAINS = {
    "bought and sold": [Move(8, 16), Move(16, 17)],
    "sold and bought back": [Move(8, 16), Move(9, 8)],
    "sold twice": [Move(8, 16), Move(8, 17)],
    "bought twice": [Move(8, 16), Move(9, 16)],
}


@pytest.mark.parametrize("moves", CHAINS.values(), ids=CHAINS.keys())
def test_a_plan_that_uses_a_player_twice_is_refused_not_collapsed(moves):
    view = view_of(row(16, M, 8), row(17, M, 9))
    with pytest.raises(ValueError, match=r"plan rule: P(8|16) is (bought and sold|sold twice|"
                                         r"bought twice) in one plan"):
        grade(view, moves)
    reading = read_plans(SQUAD, moves, market(), view, view)
    assert reading.verdict == "FAIL" and reading.grade is None
    assert "in one plan" in reading.reasons[0]
    assert list(plan_lines(reading, view))[-1].startswith("plan rule: FAIL — P")
    assert plan_document(reading, view)["graded"]["verdict"] == "FAIL"
    stopped = read_plans(SQUAD, moves, market(), view, view, max_nodes=0)
    assert stopped.verdict == "FAIL"


def test_never_more_moves_than_free_transfers():
    view = view_of(row(16, M, 9), row(17, M, 9), row(18, D, 9), row(19, F, 9))
    assert search(view, free=2).sizes == (1, 2)
    assert search(view, free=5).sizes == (1, 2, 3)
    none = search(view, free=0)
    assert none.sizes == () and none.recommended is None and none.space == 0
    assert none.reason == "no free transfer held"
    with pytest.raises(ValueError, match="free moves only"):
        grade(view, [Move(8, 16), Move(9, 17)], free=1)


def test_no_plan_is_recommended_when_earlier_seasons_lose_more_than_this_one_gains():
    blend = view_of(row(16, M, 9))
    prior = view_of(row(16, M, 1), eps=[5, 1, 4, 4, 4, 4, 4, 20, 20, 20, 20, 20, 6, 5, 1])
    found = search(blend, prior)
    assert found.best == {} and found.recommended is None
    assert found.reason == "no plan of up to 3 moves passes"


# --------------------------------------------------------------- ranking


def test_within_the_band_the_shorter_plan_is_recommended():
    """The second buy is worth 0.3 more than its bar: inside the band."""
    view = view_of(row(16, M, 8), row(17, F, 5.3))
    view[14] = row(14, F, 5)
    found = search(view)
    assert found.best[2].net - found.best[1].net == pytest.approx(0.3)
    assert found.recommended == found.best[1]
    assert "fewer transfers (1 v 2)" in found.reason


def test_outside_the_band_the_longer_plan_is_recommended():
    found = search(view_of(row(16, M, 8), row(17, F, 5.4)))
    assert found.best[2].net - found.best[1].net == pytest.approx(0.9)
    assert found.recommended == found.best[2]
    assert found.reason == "highest net of every passing plan of up to 3 moves"


def test_in_the_band_at_one_length_the_higher_prior_only_gain_wins():
    blend = view_of(row(16, M, 8), row(17, M, 7.96))
    prior = view_of(row(16, M, 6), row(17, M, 7))
    found = search(blend, prior, free=1)
    assert sides(found.best[1]) == ({8}, {16})
    assert sides(found.recommended) == ({8}, {17})
    assert "higher prior-only gain" in found.reason


def test_a_passing_plan_far_below_the_best_one_fails_the_rules_reading():
    view = view_of(row(16, M, 8), row(17, M, 7))
    assert grade(view, [Move(8, 17)], free=1).passed
    readings = {into: read_plans(SQUAD, [Move(8, into)], market(free=1), view, view)
                for into in (16, 17)}
    assert readings[16].verdict == "PASS"
    assert readings[17].verdict == "FAIL"
    assert "more than 0.5 below the +28.500 of the best passing plan of up to 1 move" in readings[17].reasons[0]


def test_making_no_transfer_passes_only_when_no_plan_does():
    better, level = view_of(row(16, M, 8)), view_of(row(16, M, 5))
    assert read_plans(SQUAD, [], market(), better, better).verdict == "FAIL"
    assert read_plans(SQUAD, [], market(), level, level).verdict == "PASS"
    assert read_plans(SQUAD, None, market(), better, better).verdict is None


def test_an_exact_tie_goes_to_the_plan_that_keeps_the_better_bench():
    """P16 gains the same whether he replaces P11 or P12, both substitutes; the
    one sold should be the weaker P12, not P11 with the lower id."""
    view = view_of(row(16, M, 7), eps=[5, 1, 4, 4, 4, 4, 4, 5, 5, 5, 3, 1, 6, 5, 5])
    keeps, sells = (grade(view, [Move(out, 16)], free=1).plan for out in (12, 11))
    assert (keeps.net, keeps.prior) == pytest.approx((sells.net, sells.prior))
    assert keeps.bench_change[0] > sells.bench_change[0]
    found = search(view, free=1)
    assert sides(found.best[1]) == sides(found.recommended) == ({12}, {16})


# ---------------------------------------------------------- bench charge


@pytest.mark.parametrize(("p", "expected"), [
    (0.85, 0.01), (0.84, 0.10), (0.70, 0.10), (0.69, 0.17), (0.50, 0.17), (0.49, 0.30),
    (0.25, 0.30), (0.24, 0.50), (0.05, 0.50), (0.04, 0.80)])
def test_absence_follows_the_start_probability(p, expected):
    assert absence(row(1, M, 4, p=p), 0) == expected


def test_absence_is_never_below_the_weeks_figure_and_a_blank_is_certain():
    assert [absence(row(1, M, 4, p=0.95), k) for k in range(6)] == list(ABSENT_BY_WEEK)
    assert absence(row(1, M, 4, p=0.75), 5) == 0.11
    assert absence(row(1, M, (0, 4, 4, 4, 4, 4)), 0) == 1.0


def test_absence_falls_back_to_the_first_week_without_weekly_probabilities():
    short = replace(row(1, M, 4, p=0.95), p_start_gw=(0.95,), p_start0=0.3)
    assert absence(short, 0) == 0.01
    assert absence(short, 1) == 0.30


def test_bench_weights_are_the_chances_of_one_two_and_three_absent_starters():
    """Everyone nailed but P13 (0.80) and P12 (0.17)."""
    view = view_of()
    view[12] = row(12, M, 5, p=0.6)
    view[13] = row(13, F, 6, p=0.02)
    q = [0.8, 0.17] + [0.01] * 8
    none = one = 0.0
    for size in (0, 1):
        for gone in combinations(range(10), size):
            chance = 1.0
            for n, rate in enumerate(q):
                chance *= rate if n in gone else 1 - rate
            none, one = (none + chance, one) if size == 0 else (none, one + chance)
    weights = bench_weights(SQUAD, view)
    assert len(weights) == HORIZON
    assert weights[0][:2] == pytest.approx((1 - none, 1 - none - one))
    assert weights[0][0] > weights[0][1] > weights[0][2] > 0


def test_bench_value_is_each_weight_times_the_substitutes_points_in_ep_order():
    view = view_of(eps=[5, 1, 4, 4, 4, 3, 2, 5, 5, 5, 5, 5, 6, 5, 1])
    assert bench_value(SQUAD, view, [(0.5, 0.2, 0.1)] * 6) == pytest.approx(
        6 * (0.5 * 3 + 0.2 * 2 + 0.1 * 1))


def test_a_backup_goalkeeper_has_no_bench_value():
    view = view_of()
    better = {**view, 2: row(2, G, 4.9)}
    weights = bench_weights(SQUAD, view)
    assert bench_value(SQUAD, better, weights) == pytest.approx(
        bench_value(SQUAD, view, weights))


@pytest.mark.parametrize("sold", [0.95, 0.6, 0.3, 0.02])
@pytest.mark.parametrize("bought", [0.95, 0.6, 0.3, 0.02])
def test_a_change_of_starter_alone_is_never_charged(sold, bought):
    """The bench is the same before and after, so nothing was lost, however
    doubtful the player sold or bought."""
    view = view_of(row(16, M, 6, p=bought))
    view[8] = row(8, M, 5, p=sold)
    plan = grade(view, [Move(8, 16)]).plan
    assert plan.charge == (0.0, 0.0)
    assert plan.bench_change == pytest.approx((0.0, 0.0))
    # MID 5 → 6; the armband stays at 6.
    assert plan.blend == pytest.approx(6.0)


def test_a_plan_is_charged_for_bench_value_it_destroys_and_never_credited():
    view = view_of(row(16, D, 0.1, p=0.02, price=40), row(17, D, 4, price=50),
                   row(18, F, 3, price=50))
    gutted = grade(view, [Move(7, 16)]).plan
    weights = bench_weights(SQUAD, view)
    lost = (bench_value(SQUAD, view, weights)
            - bench_value([16 if p == 7 else p for p in SQUAD], view, weights))
    assert lost > 0
    assert gutted.charge == pytest.approx((lost, lost))
    assert gutted.bench_change == pytest.approx((-lost, -lost))
    assert gutted.blend == pytest.approx(-lost)
    better = grade(view, [Move(15, 18)]).plan
    assert better.bench_change[0] > 0 and better.charge == (0.0, 0.0)
    assert better.blend == pytest.approx(0.0)


def test_the_charge_makes_a_playing_substitute_the_better_funding_sale():
    """A dead £4.0m defender frees more, but a playing one is recommended
    when he frees enough."""
    view = view_of(row(16, M, 8, price=60), row(17, D, 0.1, p=0.02, price=40),
                   row(18, D, 3.9, price=40))
    found = search(view)
    assert sides(found.recommended)[1] == {16, 18}
    dead = grade(view, [Move(8, 16), Move(3, 17)]).plan
    assert dead.dead_created == 1 and found.recommended.dead_created == 0


def test_the_fast_scorer_agrees_with_the_lineup_functions_on_ties():
    for seed in range(200, 260):
        blend, prior, owned, bar, band = random_case(seed)
        scorer = plan_search._Scorer(SQUAD, owned, blend, prior, bar, band, ())
        for (points, value), view in zip(scorer._totals(SQUAD), (blend, prior)):
            assert points == pytest.approx(objective(SQUAD, view))
            assert value == pytest.approx(bench_value(SQUAD, view, bench_weights(SQUAD, view)))


# ------------------------------------------------------------- the bound


def _held_points(ids, view: View, k: int) -> float:
    """The best XI and captain of a partial squad, open places scoring zero:
    every choice of flex players tried."""
    groups = {pos: sorted((view[i].ep(k) for i in ids if view[i].position == pos), reverse=True)
              for pos in (G, D, M, F)}
    best = 0.0
    for d in range(6):
        for m in range(6):
            for f in range(4):
                flex = max(0, d - 3) + max(0, m - 2) + max(0, f - 1)
                if flex <= 4:
                    best = max(best, sum(groups[D][:d]) + sum(groups[M][:m]) + sum(groups[F][:f]))
    captain = max((view[i].ep(k) for i in ids), default=0.0)
    return best + sum(groups[G][:1]) + captain


def test_a_player_adds_no_more_to_a_larger_squad_than_to_a_smaller_one():
    """The bound of the search: a finished squad's points are at most a
    part's plus what each missing buy adds to that part alone, and what the
    search says a buy adds is what he adds."""
    rng = random.Random(11)
    for _ in range(300):
        view = {pid: row(pid, pos, rng.choice((0, 1, 2, 3, rng.uniform(0, 6))))
                for pid, pos in enumerate(LAYOUT * 2, start=1)}
        ids = list(view)
        larger = set(rng.sample(ids[:15], rng.randint(8, 14)))
        smaller = set(rng.sample(sorted(larger), rng.randint(5, len(larger))))
        counts = Counter(view[pid].position for pid in larger)
        new = rng.choice([pid for pid in ids[15:]
                          if counts[view[pid].position] < SHAPE[view[pid].position]])
        gain = [_held_points(held | {new}, view, 0) - _held_points(held, view, 0)
                for held in (smaller, larger)]
        assert gain[1] <= gain[0] + 1e-9
        places = plan_search._Places(
            [[i for i in smaller if view[i].position == pos] for pos in (G, D, M, F)],
            {i: view[i].ep_gw for i in view})
        beat = places.beat[(G, D, M, F).index(view[new].position)]
        assert plan_search._added(view[new].ep_gw, beat, places.captain) == pytest.approx(
            6 * gain[0])


def test_a_negative_ep_does_not_break_the_search():
    for seed in range(300, 315):
        blend, prior, owned, bar, band = random_case(seed)
        for view in (blend, prior):
            for pid in list(view):
                view[pid] = replace(view[pid], ep_gw=tuple(
                    v - 1.0 if v else 0.0 for v in view[pid].ep_gw))
        found = search_plans(SQUAD, owned, blend, prior, bar=bar, band_low=band)
        best, _ = Brute(SQUAD, owned, blend, prior, bar, band).run(found.sizes)
        assert {n: sides(p) for n, p in found.best.items()} == best, seed


def test_a_stopped_search_says_so():
    blend, prior, owned, bar, band = random_case(3)
    owned = replace(owned, free_transfers=3)
    kw = {"bar": bar, "band_low": band}
    full = search_plans(SQUAD, owned, blend, prior, **kw)
    assert not full.truncated
    assert search_plans(SQUAD, owned, blend, prior, max_nodes=full.nodes, **kw) == full
    assert search_plans(SQUAD, owned, blend, prior, max_nodes=2, **kw).truncated


def stopped_reading(view, moves, *, free=3, nodes=1):
    return read_plans(SQUAD, moves, market(free=free), view, view, max_nodes=nodes)


def test_a_stopped_search_recommends_nothing_and_never_says_no_plan_passes():
    view = view_of(row(16, M, 5))
    reading = stopped_reading(view, None)
    assert reading.search.truncated and reading.search.recommended is None
    text = "\n".join(plan_lines(reading, view))
    assert "STOPPED" in text and "no plan" not in text and "none -" not in text
    assert "3 transfers: none found before the search stopped" in text
    assert "recommended plan: unknown: search stopped" in text
    document = plan_document(reading, view)
    assert document["truncated"] is True and document["recommended"] is None
    assert document["reason"] == "unknown: search stopped"


def test_a_length_searched_to_the_end_before_the_stop_still_says_none_passes():
    view = view_of(row(16, M, 6, price=70), row(17, F, 1, price=30))
    full = search(view)
    assert set(full.best) == {2}
    stopped = [search(view, max_nodes=n) for n in range(1, full.nodes)]
    assert all(found.truncated and found.recommended is None for found in stopped)
    late = stopped[-1]
    assert 1 in late.finished
    lines = list(plan_lines(PlanReading(late, 3), view))
    assert lines[1] == "  1 transfer: none passes"


def test_a_best_plan_of_an_unfinished_length_says_it_may_be_beaten():
    view = view_of(row(16, M, 8), row(17, M, 7), row(18, F, 7), row(19, D, 6))
    full = search(view)
    seen = 0
    for nodes in range(1, full.nodes):
        found = search(view, max_nodes=nodes)
        lines = list(plan_lines(PlanReading(found, 3), view))
        for size, plan in found.best.items():
            assert ("best found before the search stopped" in lines[size]) \
                == (size not in found.finished)
            seen += size not in found.finished
            if size in found.finished:
                assert plan == full.best[size]
    assert seen


def test_a_stopped_search_judges_no_plan_except_one_beaten_by_its_own_part():
    view = view_of(row(16, M, 8), row(17, M, 5))
    for moves in ([], [Move(8, 16)]):
        reading = stopped_reading(view, moves)
        assert reading.reasons is None and reading.verdict is None
        last = list(plan_lines(reading, view))[-1]
        assert last == "plan rule: not judged — the search stopped before it was complete"
        assert plan_document(reading, view)["graded"]["verdict"] is None
    beaten = stopped_reading(view, [Move(8, 17)])
    assert beaten.verdict == "FAIL" and "over doing nothing" in beaten.reasons[0]


def test_a_comparison_with_the_best_plan_names_the_longest_plan_searched():
    view = view_of(row(16, M, 8), row(17, M, 7))
    for free, extent in ((1, "of up to 1 move"), (2, "of up to 2 moves"), (5, "of up to 3 moves")):
        for moves in (None, [], [Move(8, 16)], [Move(8, 17)]):
            lines = list(plan_lines(read_plans(SQUAD, moves, market(free=free), view, view), view))
            told = [line for line in lines if line.startswith(("recommended", "plan rule"))]
            assert all(extent in line for line in told), told
    level = view_of(row(16, M, 5))
    lines = list(plan_lines(read_plans(SQUAD, [], market(), level, level), level))
    assert lines[-3:] == [
        "recommended plan: none - no plan of up to 3 moves passes",
        "plan door: CLOSED — no plan passes the plan rule",
        "plan rule: PASS — no transfer made, and no plan of up to 3 moves passes"]


def test_the_space_counts_every_same_shape_choice():
    view = view_of(row(16, M, 5), row(17, M, 5), row(18, D, 5))
    # One move: 5×2 MID + 5×1 DEF. Two: C(5,2)×1 MID pairs + 10×5 mixed.
    assert search(view, free=1).space == 15
    assert search(view, free=2).space == 15 + 10 + 50


# ------------------------------------------------------------- plan door


def door_of(view, moves=None, *, free=2, **kw):
    return read_plans(SQUAD, moves, market(free=free), view, view, **kw).door


def door_line(view, moves=None, *, free=2, **kw):
    lines = list(plan_lines(read_plans(SQUAD, moves, market(free=free), view, view, **kw), view))
    found = [n for n, line in enumerate(lines) if line.startswith("plan door:")]
    assert len(found) == 1
    assert any(line.startswith("recommended plan:") for line in lines[:found[0]])
    assert not any(line.startswith("plan rule:") for line in lines[:found[0]])
    return lines[found[0]]


FUNDED = [Move(8, 16), Move(15, 17)]


def test_the_door_opens_for_a_robust_plan_only_the_per_move_verdict_refuses():
    door = door_of(funding_view(9))
    assert door.state == "OPEN"
    assert door.plan.moves == tuple(FUNDED)
    # MID 5 → 9 and the armband 6 → 9, then both buys at 90%.
    assert door.plan.net == pytest.approx(6 * (4 + 3) - 3)
    assert door.cut.net == pytest.approx(6 * (3.1 + 2.1) - 3, abs=0.05)
    assert door.default.moves == () and door.default.net == 0
    line = door_line(funding_view(9))
    assert line.startswith("plan door: OPEN — --moves 8:16,15:17; ")
    assert "FT next 1" in line and "doing nothing" in line and "FT next 3" in line


def test_the_door_reads_the_same_whatever_moves_are_given():
    view = funding_view(9)
    bare = door_of(view)
    for moves, same in ((FUNDED, True), ([Move(15, 17), Move(8, 16)], True), ([], False),
                        ([Move(9, 16), Move(15, 17)], False), (None, None)):
        found = door_of(view, moves)
        assert found.given_is_plan is same
        assert replace(found, given_is_plan=None) == bare
        assert found.admits_given is (same is True)
    assert "the moves given are this plan" in door_line(view, FUNDED)
    assert "the moves given are NOT this plan" in door_line(view, [])


def test_a_chain_or_a_longer_plan_to_the_same_squad_is_not_the_doors_plan():
    view = {**funding_view(9), 18: row(18, M, 1, price=50)}
    chain = [Move(8, 18), Move(18, 16), Move(15, 17)]
    assert door_of(view, chain, free=3).given_is_plan is False


def test_the_door_is_not_needed_when_the_plan_passes_todays_verdict():
    view = view_of(row(16, M, 9))
    assert door_line(view) == ("plan door: not needed — the recommended plan passes today's "
                               "verdict")
    assert not door_of(view, [Move(8, 16)]).admits_given


def test_the_door_is_closed_when_no_plan_passes_or_the_search_stopped():
    assert door_line(view_of(row(16, M, 5))) \
        == "plan door: CLOSED — no plan passes the plan rule"
    assert door_line(funding_view(9), free=0) \
        == "plan door: CLOSED — no plan passes the plan rule"
    assert door_line(funding_view(9), FUNDED, max_nodes=1) \
        == "plan door: CLOSED — the search stopped before it was complete"


def test_a_new_dead_bench_slot_closes_the_door():
    view = view_of(row(16, M, 9, price=70), row(17, F, 1, price=30, p=0.2))
    door = door_of(view)
    assert door.state == "CLOSED" and door.reason == "it creates a dead bench slot (0 → 1)"
    line = door_line(view)
    assert "net +" in line and "under the cut" in line and "default doing nothing" in line


def test_the_door_needs_the_margin_over_the_best_plan_todays_verdict_allows():
    """The single P8 → P18 passes the verdict; the funded plan is 0.9 better."""
    def view(ep):
        return {**funding_view(9), 18: row(18, M, ep)}
    door = door_of(view(8.8))
    assert door.state == "CLOSED" and door.default.moves == (Move(8, 18),)
    assert door.reason == "net +39.000 is less than 1.5 above the default's +38.100"
    assert door_of(view(8.7)).state == "OPEN"


def test_the_door_needs_the_plan_to_pass_its_own_parts_under_the_cut():
    door = door_of(funding_view(6))
    assert door.plan.net == pytest.approx(3.0)
    assert door.state == "CLOSED"
    assert door.reason.startswith("with bought EP cut 10% it fails the plan rule: gains +2.")


def test_the_door_needs_the_margin_under_the_cut_too():
    """At 90% the star is worth 5.6: the plan passes its bars by about 0.6."""
    door = door_of(funding_view(5.6 / 0.9))
    assert door.plan.net > 1.5 and 0 < door.cut.net < 1.5
    assert door.state == "CLOSED"
    assert "under the cut" in door.reason and "less than 1.5 above" in door.reason


def test_the_door_needs_the_plan_near_the_best_one_under_the_cut():
    """P13 → P16, paid for by P15 → P17, is 1.6 better than P12 → P19, but
    rests on more bought EP: at 90% the single is ahead by over 0.5."""
    view = view_of(row(16, F, 11.26, price=70), row(17, F, 1, price=30), row(19, M, 9),
                   eps=[5, 1, 4, 4, 4, 4, 4, 5, 5, 5, 5, 0, 8, 5, 1])
    sell = {**dict.fromkeys(SQUAD, 50), 14: 30}
    door = read_plans(SQUAD, None, market(free=2, sell=sell), view, view).door
    assert sides(door.plan) == ({13, 15}, {16, 17})
    assert door.default.moves == (Move(12, 19),)
    assert door.plan.net - door.default.net >= 1.5
    assert door.state == "CLOSED" and "more than 0.5 below" in door.reason


def test_a_search_that_stops_under_the_cut_closes_the_door(monkeypatch):
    real, calls = search_plans, []

    def second_stops(*args, **kw):
        calls.append(args)
        found = real(*args, **kw)
        return replace(found, truncated=True, recommended=None) if len(calls) > 1 else found
    monkeypatch.setattr(plan_search, "search_plans", second_stops)
    door = door_of(funding_view(9))
    assert len(calls) == 2
    assert door.state == "CLOSED" and "search under the cut stopped" in door.reason


def test_the_cut_takes_a_tenth_off_every_player_not_owned_and_nothing_else():
    view = funding_view(9)
    cut = plan_search.cut_view(view, SQUAD)
    assert all(cut[pid] is view[pid] for pid in SQUAD)
    assert cut[16].ep_gw == pytest.approx((8.1,) * 6)
    assert replace(cut[16], ep_gw=view[16].ep_gw) == view[16]


@pytest.mark.parametrize("seed", range(2000, 2040))
def test_an_open_door_meets_every_condition_as_the_definition_reads(seed):
    from fpl.objective import evaluate_plan, greedy_reference

    blend, prior, owned, bar, band = random_case(seed)
    kw = {"bar": bar, "band_low": band}
    door = read_plans(SQUAD, None, owned, blend, prior, **kw).door
    chosen = search_plans(SQUAD, owned, blend, prior, **kw).recommended
    if chosen is None:
        assert door.state == "CLOSED"
        return
    allowed = not evaluate_plan(SQUAD, chosen.moves, owned, blend, prior, **kw).verdict_reasons
    assert (door.state == "not needed") == allowed
    if allowed:
        return
    cuts = [plan_search.cut_view(view, SQUAD) for view in (blend, prior)]
    before = Brute(SQUAD, owned, blend, prior, bar, band)
    after = Brute(SQUAD, owned, *cuts, bar, band)

    def net(brute, plan):
        gain, _, bars = brute.score(plan)
        return gain - bars
    plans = [sides(p) for p in search_plans(SQUAD, owned, blend, prior, **kw).best.values()
             if not evaluate_plan(SQUAD, p.moves, owned, blend, prior, **kw).verdict_reasons]
    for tie_break in (True, False):
        squad = set(SQUAD)
        for step in greedy_reference(SQUAD, owned, blend, prior, tie_break=tie_break,
                                     **kw)[:owned.free_transfers]:
            squad = (squad - {step.move.out}) | {step.move.into}
        plans.append((frozenset(set(SQUAD) - squad), frozenset(squad - set(SQUAD))))
    mine = sides(chosen)
    best, _ = after.run(tuple(range(1, min(3, owned.free_transfers) + 1)))
    default, default_cut = (max([0.0] + [net(b, p) for p in plans]) for b in (before, after))
    assert door.default.net == pytest.approx(default)
    assert door.best_cut.net == pytest.approx(default_cut)
    opens = (chosen.dead_after <= chosen.dead_before
             and net(before, mine) >= default + 1.5 - 1e-9
             and after.passes(mine)
             and net(after, mine) >= max(net(after, p) for p in best.values()) - 0.5 - 1e-9
             and net(after, mine) >= default_cut + 1.5 - 1e-9)
    assert (door.state == "OPEN") == opens


def test_switching_the_door_off_or_the_rule_on_prints_no_door(monkeypatch):
    for name, value in (("PLAN_DOOR", False), ("PLAN_RULE_BINDING", True)):
        with monkeypatch.context() as patch:
            patch.setattr(plan_search, name, value)
            reading = read_plans(SQUAD, FUNDED, market(free=2), funding_view(9), funding_view(9))
            assert reading.door is None
            assert not any("plan door" in line for line in plan_lines(reading, funding_view(9)))
            assert plan_document(reading, funding_view(9))["door"] is None


def test_the_document_carries_the_doors_figures():
    view = funding_view(9)
    door = plan_document(read_plans(SQUAD, FUNDED, market(free=2), view, view), view)["door"]
    assert door["state"] == "OPEN" and door["given_is_plan"] is True
    assert door["moves_arg"] == "8:16,15:17" and door["ft_next"] == 1
    assert door["net"] == 39.0 and door["cut_net"] == pytest.approx(28.2, abs=0.05)
    assert door["default"] == {"moves": [], "moves_arg": "none", "net": 0.0, "cut_net": 0.0,
                               "ft_next": 3}
    assert door["best_cut"] == {"moves_arg": "none", "net": 0.0}
    closed = plan_document(read_plans(SQUAD, None, market(), view_of(), view_of()), view_of())
    assert closed["door"] == {"state": "CLOSED", "reason": "no plan passes the plan rule",
                              "given_is_plan": None, "moves_arg": None, "net": None,
                              "cut_net": None, "ft_next": None, "default": None, "best_cut": None}


def test_the_cut_is_taken_off_the_prior_only_reading_too():
    """Uncut, P16 loses less on prior-only than he gains on blend. With his EP
    cut on both he loses more; with only the blend cut he would not."""
    blend = funding_view(9)
    mids = dict.fromkeys(range(8, 13), 14.3)
    prior = {pid: replace(r, ep_gw=(mids.get(pid, r.ep(0)),) * 6) for pid, r in blend.items()}
    prior[16] = replace(blend[16], ep_gw=(10.0,) * 6)
    door = read_plans(SQUAD, None, market(free=2), blend, prior).door
    assert door.plan.moves == tuple(FUNDED) and door.plan.combined > 0 > door.cut.combined
    assert door.cut.blend + door.plan.prior > 0
    assert door.state == "CLOSED" and "it fails the plan rule" in door.reason


def test_the_default_can_be_a_plan_of_the_search_the_greedy_reference_misses():
    """The greedy reference spends the bank on P18, the best single. P19 with
    P20 is better, passes the verdict, and leaves the funded star too little
    lead. P16, P18 and P19 share a club with room for one more."""
    view = view_of(row(16, M, 9.125, price=110, club=99), row(17, F, 1, price=30),
                   row(18, M, 8.65, price=70, club=99), row(19, M, 8.6, price=60, club=99),
                   row(20, F, 5.65, price=60), row(21, D, 4, price=30))
    for keeper in (1, 2):
        view[keeper] = replace(view[keeper], club=99)
    reading = read_plans(SQUAD, None, market(bank=20), view, view)
    door = reading.door
    assert sides(door.plan)[1] == {16, 17, 21}
    assert sides(door.default)[1] == {19, 20}
    greedy = grade(view, [Move(8, 18)], bank=20).plan
    assert greedy.net + 1.5 < door.plan.net < door.default.net + 1.5
    assert door.state == "CLOSED" and "above the default's" in door.reason


def test_the_lead_under_the_cut_is_over_the_best_candidate_not_the_default():
    """P8 → P18 is the default, and worse than doing nothing once cut."""
    view = {**funding_view(5.6 / 0.9), 18: row(18, M, 5.5)}
    door = door_of(view)
    assert door.default.moves == (Move(8, 18),) and door.best_cut.moves == ()
    assert door.default_cut.net + 1.5 < door.cut.net < door.best_cut.net + 1.5
    assert door.state == "CLOSED" and "of the default's best" in door.reason


def test_the_prior_only_bench_is_weighed_by_the_prior_only_starters():
    """P15 starts only on prior-only, and is likely to play 0 minutes."""
    blend = view_of(row(16, D, 0.1, price=40))
    blend[15] = row(15, F, 1, p=0.02)
    prior = {**blend, 15: row(15, F, 7, p=0.02)}
    weights = [bench_weights(SQUAD, view)[0][0] for view in (blend, prior)]
    assert weights[0] < 0.2 and weights[1] > 0.8
    plan = grade(blend, [Move(7, 16)], prior).plan
    after = [16 if pid == 7 else pid for pid in SQUAD]
    lost = (bench_value(SQUAD, prior, bench_weights(SQUAD, prior))
            - bench_value(after, prior, bench_weights(SQUAD, prior)))
    assert plan.charge[1] == pytest.approx(lost)
