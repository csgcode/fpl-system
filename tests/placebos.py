"""Deliberately wrong changes to the model's predictions for rounds 3-15, for
testing the gate. The lines are the unchanged model's, scored on final
points; rounds a gate has still to judge are not in the file."""

from __future__ import annotations

import gzip
import json
import math
import random
from collections.abc import Callable
from functools import cache
from pathlib import Path

from fpl.gate_rules import Panel

LINES = Path(__file__).parent / "data" / "gate_lines_gw3_15.json.gz"
NOISE_SHAPES = ("line", "player rate", "club rate")


@cache
def lines() -> dict:
    return json.loads(gzip.decompress(LINES.read_bytes()))


@cache
def panel() -> Panel:
    doc = lines()
    return Panel(doc["round"], doc["id"], doc["club"], doc["actual"], doc["baseline"])


def recorded(name: str) -> list[float]:
    return lines()["variants"][name]


def _low_start(add: float, base: list[float] | None = None) -> list[float]:
    return [b + (add if 0.05 < p < 0.6 else 0.0)
            for b, p in zip(base or panel().baseline, lines()["p_start"])]


def _outside_top(changed: list[float]) -> list[float]:
    return [b if top else v for b, v, top in zip(panel().baseline, changed, panel().in_top)]


def _only_top(changed: list[float]) -> list[float]:
    return [v if top else b for b, v, top in zip(panel().baseline, changed, panel().in_top)]


def _each(change: Callable[[float], float]) -> list[float]:
    return [change(b) for b in panel().baseline]


def _best_line() -> list[float]:
    p = panel()
    mean_a, mean_b = sum(p.actual) / p.n, sum(p.baseline) / p.n
    slope = (sum((a - mean_a) * (b - mean_b) for a, b in zip(p.actual, p.baseline))
             / sum((b - mean_b) ** 2 for b in p.baseline))
    return _each(lambda b: mean_a + slope * (b - mean_b))


def _shuffled_top() -> list[float]:
    p, rng = panel(), random.Random(7)
    by_round: dict[int, list[int]] = {}
    for i, top in enumerate(p.in_top):
        if top:
            by_round.setdefault(p.rounds[i], []).append(i)
    out = list(p.baseline)
    for places in by_round.values():
        drawn = [p.baseline[i] for i in places]
        rng.shuffle(drawn)
        for i, value in zip(places, drawn):
            out[i] = value
    return out


def _mean() -> float:
    return sum(panel().baseline) / panel().n


WRONG: dict[str, Callable[[], list[float]]] = {
    "every prediction x0.9": lambda: _each(lambda b: 0.9 * b),
    "every prediction x0.975": lambda: _each(lambda b: 0.975 * b),
    "every prediction x1.1": lambda: _each(lambda b: 1.1 * b),
    "every prediction x1.029": lambda: _each(lambda b: 1.029 * b),
    "every prediction +0.19": lambda: _each(lambda b: b + 0.19),
    "+0.19 outside the top 50": lambda: _outside_top(_each(lambda b: b + 0.19)),
    "+0.19 where the prediction is under 2": lambda: _each(lambda b: b + 0.19 * (b < 2)),
    "x1.15 where the prediction is under 2.5": lambda: _each(lambda b: b * (1.15 if b < 2.5 else 1)),
    "the best straight line": _best_line,
    "shrunk 10% to the mean": lambda: _each(lambda b, m=_mean(): 0.9 * b + 0.1 * m),
    "stretched 10%": lambda: _each(lambda b, m=_mean(): 1.1 * b - 0.1 * m),
    "capped at 4": lambda: _each(lambda b: min(b, 4.0)),
    "top 50 x0.9": lambda: _only_top(_each(lambda b: 0.9 * b)),
    "top 50 x1.1": lambda: _only_top(_each(lambda b: 1.1 * b)),
    "top 50 shuffled": _shuffled_top,
    "DefCon hit chance x0.6": lambda: recorded("defcon_x0.6"),
    "DefCon prior curve x0.6": lambda: recorded("defcon_prior_x0.6"),
    "DefCon removed": lambda: recorded("defcon_x0"),
    "clean sheets x0.5": lambda: recorded("clean_sheet_x0.5"),
    "clean sheets x1.5": lambda: recorded("clean_sheet_x1.5"),
    "bonus removed": lambda: recorded("bonus_x0"),
    "bonus x2": lambda: recorded("bonus_x2"),
    "attack x0.8": lambda: recorded("attack_x0.8"),
    "attack x1.2": lambda: recorded("attack_x1.2"),
    "opponent and venue ignored": lambda: recorded("opponent_ignored"),
}


def low_start_correction(add: float) -> list[float]:
    """Raises the players with a start chance between 0.05 and 0.6, whom the
    model under-predicts: a real improvement, not a wrong change."""
    return _low_start(add)


def low_start_with_defcon_cut() -> list[float]:
    """A real improvement carrying a wrong change: the correction above, with
    the DefCon hit chance x0.6 for everyone outside the top 50."""
    return _low_start(0.2, _outside_top(recorded("defcon_x0.6")))


def noise(shape: str, size: float, seed: int) -> list[float]:
    """Random changes with root mean square `size`: one draw a line, or one a
    player or club for the season, scaled by the prediction as a changed rate
    would be."""
    p, rng = panel(), random.Random(f"{shape}/{size}/{seed}")
    if shape == "line":
        u = [rng.gauss(0, 1) for _ in range(p.n)]
    else:
        keys = p.ids if shape == "player rate" else p.clubs
        draws = {key: rng.gauss(0, 1) for key in sorted(set(keys))}
        u = [draws[key] * b for key, b in zip(keys, p.baseline)]
    scale = size / math.sqrt(math.fsum(x * x for x in u) / p.n)
    return [b + scale * x for b, x in zip(p.baseline, u)]
