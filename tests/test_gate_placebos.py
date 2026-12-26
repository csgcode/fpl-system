"""Deliberately wrong changes must fail the gate on real rounds. These tests
use the rules that need no held-out rounds: all players, top 50 and level
control, at the ordinary 5% level."""

from __future__ import annotations

import pytest

from fpl.gate_rules import RULES, broken_rules, judge
from tests import placebos

SEEDS = 200
MOST_PASSES = 16  # 200 draws at a true 5% pass more often than this 2 times in 100


def _broken(variant) -> tuple[str, ...]:
    return broken_rules(placebos.panel().read(variant, RULES.level), "model")


def test_the_lines_stop_before_the_held_out_rounds():
    assert sorted(set(placebos.panel().rounds)) == list(range(3, 16))
    assert placebos.panel().n == 5981


@pytest.mark.parametrize("name", placebos.WRONG)
def test_a_wrong_change_fails(name):
    assert _broken(placebos.WRONG[name]())


@pytest.mark.parametrize("size", [0.02, 0.05, 0.1])
@pytest.mark.parametrize("shape", placebos.NOISE_SHAPES)
def test_noise_passes_no_more_often_than_the_level_allows(shape, size):
    passed = sum(not _broken(placebos.noise(shape, size, seed)) for seed in range(SEEDS))
    assert passed <= MOST_PASSES


def test_a_real_correction_can_pass():
    """Without this a gate that fails everything would satisfy the suite."""
    assert _broken(placebos.low_start_correction(0.2)) == ()


def test_known_limit_the_level_control_stops_a_larger_real_correction():
    broken = _broken(placebos.low_start_correction(0.4))
    assert [reason.split(":")[0] for reason in broken] == ["level control"]


def test_known_limit_a_real_gain_can_carry_a_wrong_change_through():
    """The DefCon cut fails alone, yet passes inside a larger true gain. No
    rule on squared error can see it; one setting a candidate, with values
    fixed before the look, is the defence. Should a new version of the rules
    catch it, move it into the wrong changes."""
    assert _broken(placebos.low_start_with_defcon_cut()) == ()


def test_known_limit_a_flat_rise_for_a_range_of_predictions_can_pass():
    """It corrects an average and knows nothing about any player. The level
    control removes one straight line, so it cannot see it."""
    raised = [b + 0.1 * (0.5 < b < 2) for b in placebos.panel().baseline]
    assert _broken(raised) == ()


@pytest.mark.parametrize("name", ["+0.19 where the prediction is under 2",
                                  "x1.15 where the prediction is under 2.5"])
def test_known_limit_a_wrong_change_can_read_not_shown(name):
    judgment = judge(placebos.panel(), placebos.WRONG[name](), kind="model", level=RULES.level,
                     scored_rounds=tuple(range(3, 16)), fresh_rounds=(13, 14, 15))
    assert judgment.verdict == "NOT SHOWN"
