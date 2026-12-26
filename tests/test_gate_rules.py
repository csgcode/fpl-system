"""The gate's rules on small hand-made panels: each rule alone, the interval
against its formula, the verdict words, the levels, and the pin on the
frozen version."""

from __future__ import annotations

import random

import pytest

from fpl import gate_rules
from fpl.gate_rules import RULES, Panel, first_level, judge, level_at, t_upper

ROUNDS = tuple(range(3, 19))
FRESH = (16, 17, 18)
CLUBS = tuple(f"C{i:02d}" for i in range(12))


def _panel(actual=None, baseline=None, *, rounds=ROUNDS, per_club=6) -> Panel:
    """Six players in each of 12 clubs every round: 72 lines a round, so 22
    lie outside the top 50. Baseline predictions fall with the player id."""
    keys = [(r, i, CLUBS[i % 12]) for r in rounds for i in range(12 * per_club)]
    base = [baseline(r, i) if baseline else 6 - i * 0.07 for r, i, _ in keys]
    rng = random.Random(1)
    act = [actual(r, i, b) if actual else b + rng.gauss(0, 1) for (r, i, _), b in zip(keys, base)]
    return Panel([r for r, _, _ in keys], [i for _, i, _ in keys], [c for _, _, c in keys],
                 act, base)


def _judge(panel, variant, **kwargs):
    args = {"kind": "model", "level": 0.05, "scored_rounds": ROUNDS, "fresh_rounds": FRESH}
    return judge(panel, variant, **{**args, **kwargs})


def _toward(panel, share=0.5):
    return [b + share * (a - b) for a, b in zip(panel.actual, panel.baseline)]


def _keys(judgment):
    return [reason.split(":", 1)[0] for reason in judgment.reasons]


def test_a_real_improvement_passes_every_rule():
    panel = _panel()
    result = _judge(panel, _toward(panel))
    assert (result.verdict, result.reasons) == ("PASS", ())
    assert result.reading.all_players.mean < 0 and result.reading.top.mean < 0


def test_an_unchanged_variant_fails():
    panel = _panel()
    result = _judge(panel, list(panel.baseline))
    assert result.verdict == "FAIL"
    assert "all players" in _keys(result)


def test_the_interval_is_two_way_by_round_and_club():
    rng = random.Random(2)
    panel = _panel()
    variant = [b + rng.gauss(0, 0.3) for b in panel.baseline]
    d = [(a - v) ** 2 - (a - b) ** 2
         for a, b, v in zip(panel.actual, panel.baseline, variant)]
    n, mean = len(d), sum(d) / len(d)

    def v(keys):
        sums = {}
        for key, value in zip(keys, d):
            sums[key] = sums.get(key, 0.0) + value - mean
        return sum(s * s for s in sums.values()) / n ** 2

    by_round = v(panel.rounds) * 16 / 15
    two_way = by_round + v(panel.clubs) * 12 / 11 - v(list(zip(panel.rounds, panel.clubs)))
    stat = panel.read(variant, 0.05).all_players
    assert stat.mean == pytest.approx(mean)
    assert stat.se == pytest.approx(max(two_way, by_round) ** 0.5)
    assert stat.upper == pytest.approx(mean + 1.796 * stat.se)  # t, 12 clubs: 11 df


def test_the_interval_is_never_narrower_than_the_round_one():
    """Every club moves alike within a round, so the club part is 0 and the
    round-by-club part would pull the two-way variance below the round one."""
    panel = _panel(actual=lambda r, i, b: b)
    variant = [b + 0.1 * (r % 2) for b, r in zip(panel.baseline, panel.rounds)]
    stat = panel.read(variant, 0.05).all_players
    sums = {}
    for r in panel.rounds:
        sums[r] = sums.get(r, 0.0) + 0.01 * (r % 2) - stat.mean
    assert stat.se == pytest.approx((sum(s * s for s in sums.values()) * 16 / 15) ** 0.5
                                    / len(panel.rounds))


def test_the_top_50_may_not_get_worse_by_any_amount():
    panel = _panel()
    good = _toward(panel)
    worse_top = [b - 0.01 * (a - b) if top else v
                 for a, b, v, top in zip(panel.actual, panel.baseline, good, panel.in_top)]
    result = _judge(panel, worse_top)
    assert (result.verdict, _keys(result)) == ("FAIL", ["top 50"])


def test_a_change_that_leaves_the_top_50_alone_meets_its_rule():
    panel = _panel()
    outside = [b if top else v
               for b, v, top in zip(panel.baseline, _toward(panel), panel.in_top)]
    assert _judge(panel, outside).verdict == "PASS"
    assert panel.read(outside, 0.05).top.mean == 0


def test_the_top_50_is_the_baselines_with_ties_to_the_lower_id():
    panel = _panel(baseline=lambda r, i: 5.0 if i < 49 else 4.0)
    top = {(r, i) for r, i, t in zip(panel.rounds, panel.ids, panel.in_top) if t}
    assert top == {(r, i) for r in ROUNDS for i in range(50)}


def test_the_fresh_rounds_may_not_get_worse():
    panel = _panel()
    variant = [b - 0.05 * (a - b) if r in FRESH else v for a, b, v, r in
               zip(panel.actual, panel.baseline, _toward(panel), panel.rounds)]
    result = _judge(panel, variant)
    assert (result.verdict, _keys(result)) == ("FAIL", ["fresh rounds"])


def test_a_change_of_level_and_spread_alone_never_passes_for_a_model_change():
    panel = _panel(actual=lambda r, i, b: 1.2 * b + 0.4 + 0.1 * ((r + i) % 3 - 1))
    shifted = [1.2 * b + 0.4 for b in panel.baseline]
    result = _judge(panel, shifted)
    assert (result.verdict, _keys(result)) == ("FAIL", ["level control"])
    assert result.reading.control.mean == pytest.approx(0, abs=1e-9)
    assert result.reading.level_part == pytest.approx(result.reading.all_players.mean)
    assert _judge(panel, shifted, kind="level").verdict == "PASS"


def test_favourable_but_uncertain_is_not_shown():
    rng = random.Random(3)
    panel = _panel(actual=lambda r, i, b: b + rng.gauss(0, 3))
    club_luck = [b + (0.4 if c == "C00" else 0.0) * (1 if a > b else -0.8)
                 for a, b, c in zip(panel.actual, panel.baseline, panel.clubs)]
    result = _judge(panel, club_luck)
    assert result.reading.all_players.mean < 0 < result.reading.all_players.upper
    assert result.verdict == "NOT SHOWN"
    assert "all players" in _keys(result)


def test_a_small_pass_and_a_grown_bias_are_noted_not_judged():
    panel = _panel(actual=lambda r, i, b: b - (0.02 if i < 60 else 0.04))
    result = _judge(panel, [b - (0.02 if i < 60 else 0.04)
                            for b, i in zip(panel.baseline, panel.ids)])
    assert result.verdict == "PASS"
    assert any(note.startswith("small: ") for note in result.notes)
    grown = _judge(panel, [b - 0.3 for b in panel.baseline])
    assert any(note.startswith("bias") for note in grown.notes)
    assert "bias" not in _keys(grown)


def test_judge_refuses_rounds_other_than_the_scored_ones_and_too_few_fresh():
    panel = _panel()
    with pytest.raises(ValueError, match="scored rounds"):
        _judge(panel, _toward(panel), scored_rounds=ROUNDS[:-1])
    with pytest.raises(ValueError, match="at least 3 fresh rounds"):
        _judge(panel, _toward(panel), fresh_rounds=(17, 18))
    with pytest.raises(ValueError, match="not among the scored"):
        _judge(panel, _toward(panel), fresh_rounds=(17, 18, 19))
    with pytest.raises(ValueError, match="kind"):
        _judge(panel, _toward(panel), kind="policy")


def test_t_values_and_their_limits():
    assert t_upper(15, 0.05) == 1.753
    assert t_upper(19, 0.0125) == 2.433
    with pytest.raises(ValueError, match="1 degrees of freedom"):
        t_upper(1, 0.05)
    with pytest.raises(ValueError, match="level"):
        t_upper(15, 0.03)


def test_the_interval_is_absent_below_three_rounds_or_clubs():
    panel = _panel(rounds=(3, 4))
    assert panel.read(_toward(panel), 0.05).all_players.upper is None


def test_the_level_halves_at_each_later_verdict_until_the_candidate_is_retired():
    assert [level_at("prior", n) for n in (1, 2, 3, 4)] == [0.05, 0.025, 0.0125, None]
    assert [level_at("grid", n) for n in (1, 2, 3)] == [0.025, 0.0125, None]
    assert first_level("developed") == 0.05


def test_rounds_are_spent_only_by_a_look():
    assert gate_rules.spent_through(None) == 15
    assert gate_rules.spent_through(18) == 18
    assert gate_rules.next_look(None) == 18
    assert gate_rules.next_look(18) == 26
    assert gate_rules.next_look(34) is None


def test_the_frozen_rules_are_pinned():
    """A changed rule, threshold, slice or formula is a new version: give it a
    new name in fpl/gate_rules.py, then pin that version's digest here. Records
    made under the old version keep the old name."""
    assert (RULES.version, gate_rules.digest()) == ("mse-1", "558013d0a741")
