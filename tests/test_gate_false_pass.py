"""How often the interval passes a change that is exactly as wrong as the
model, on the real errors of rounds 3-15. Slow: run it with
`uv run pytest -m slow tests/test_gate_false_pass.py -s`."""

from __future__ import annotations

import math
import random

import pytest

from fpl.gate_rules import _codes, t_upper
from tests import placebos

DRAWS = 2000
LEVELS = (0.05, 0.025, 0.0125)
SHAPES = ("line", "player rate", "club rate", "club flat", "club-round")


def _changes(shape: str, size: float):
    p = placebos.panel()
    keys = {"line": range(p.n), "player rate": p.ids, "club rate": p.clubs,
            "club flat": p.clubs, "club-round": list(zip(p.rounds, p.clubs))}[shape]
    weight = p.baseline if shape.endswith("rate") else [1.0] * p.n
    codes, count = _codes(list(keys))
    rng = random.Random(f"{shape}/{size}")
    for _ in range(DRAWS):
        draws = [rng.gauss(0, 1) for _ in range(count)]
        u = [draws[code] * w for code, w in zip(codes, weight)]
        scale = size / math.sqrt(math.fsum(x * x for x in u) / p.n)
        yield [scale * x for x in u]


def _rates(shape: str, size: float) -> dict[float, float]:
    p = placebos.panel()
    errors = [a - b for a, b in zip(p.actual, p.baseline)]
    df = min(p.n_rounds, p.n_clubs) - 1
    passed = dict.fromkeys(LEVELS, 0)
    for u in _changes(shape, size):
        # With v = b + u and the truth moved halfway, to a + u/2, both are
        # equally wrong and (truth - v)² - (truth - b)² is -2u(a - b).
        stat = p._stat([-2 * x * e for x, e in zip(u, errors)], LEVELS[0])
        for level in LEVELS:
            passed[level] += stat.mean + t_upper(df, level) * stat.se < 0
    return {level: count / DRAWS for level, count in passed.items()}


@pytest.mark.slow
@pytest.mark.parametrize("size", [0.02, 0.05])
@pytest.mark.parametrize("shape", SHAPES)
def test_an_equally_wrong_change_passes_the_interval_no_more_than_its_level(shape, size):
    rates = _rates(shape, size)
    print(f"\n{shape} {size}: " + ", ".join(f"{100 * r:.1f}% at {100 * level:g}%"
                                            for level, r in rates.items()))
    for level, rate in rates.items():
        assert rate <= level + 3 * math.sqrt(level * (1 - level) / DRAWS)
