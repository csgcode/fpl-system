"""The backtest gate's rules: when a change to the points model counts as
shown to be better.

A change is judged on squared error, because expected points are a mean and
the lowest squared error belongs to a forecast of the mean. For a line with
actual a, baseline prediction b and changed prediction v, d is
(a − v)² − (a − b)²; negative is better. The rules, the levels and the dates
of the looks are frozen: tests/test_gate_rules.py pins the version and the
digest, so a change to any of them needs a new version name. The statistics
are pure functions of the lines; which rounds may be read at all is
fpl/backtest.py's business.
"""

from __future__ import annotations

import ast
import hashlib
import math
from collections.abc import Collection, Sequence
from dataclasses import asdict, dataclass
from pathlib import Path


@dataclass(frozen=True)
class GateRules:
    version: str = "mse-1"
    level: float = 0.05
    grid_level: float = 0.025
    relook_factor: float = 0.5
    level_floor: float = 0.0125
    top_n: int = 50
    first_round: int = 3
    spent_before_first_look: int = 15
    looks: tuple[int, ...] = (18, 26, 34)
    max_candidates: int = 4
    min_fresh_rounds: int = 3
    min_developed_rounds: int = 8
    upper_below: float = -1e-9
    mean_at_most: float = 1e-12
    small_gain: float = 0.005
    bias_note: float = 0.02


RULES = GateRules()
KINDS = ("model", "level")
BASES = ("prior", "grid", "developed")
PASS, NOT_SHOWN, FAIL = "PASS", "NOT SHOWN", "FAIL"

# One-sided upper points of Student's t, by degrees of freedom from 2 to 19.
_T = {
    0.05: (2.920, 2.353, 2.132, 2.015, 1.943, 1.895, 1.860, 1.833, 1.812, 1.796, 1.782, 1.771,
           1.761, 1.753, 1.746, 1.740, 1.734, 1.729),
    0.025: (4.303, 3.182, 2.776, 2.571, 2.447, 2.365, 2.306, 2.262, 2.228, 2.201, 2.179, 2.160,
            2.145, 2.131, 2.120, 2.110, 2.101, 2.093),
    0.0125: (6.205, 4.177, 3.495, 3.163, 2.969, 2.841, 2.752, 2.685, 2.634, 2.593, 2.560, 2.533,
             2.510, 2.490, 2.473, 2.458, 2.445, 2.433),
}
_T_FIRST_DF = 2


def t_upper(df: int, level: float) -> float:
    if level not in _T:
        raise ValueError(f"no t values for level {level:g}; "
                         f"known levels: {', '.join(f'{x:g}' for x in _T)}")
    row = _T[level]
    if not _T_FIRST_DF <= df < _T_FIRST_DF + len(row):
        raise ValueError(f"no t value for {df} degrees of freedom; the table covers "
                         f"{_T_FIRST_DF} to {_T_FIRST_DF + len(row) - 1}")
    return row[df - _T_FIRST_DF]


def spent_through(last_look: int | None) -> int:
    """The last round whose outcomes may be used freely, given the last look
    taken."""
    return RULES.spent_before_first_look if last_look is None else last_look


def next_look(last_look: int | None) -> int | None:
    return next((look for look in RULES.looks if last_look is None or look > last_look), None)


def first_level(basis: str) -> float:
    """A value picked from a few by outcomes starts at the stricter level,
    which brings its false-pass rate back to that of a value fixed blind. A
    developed one is judged only on rounds after its commit, so it needs no
    such correction."""
    return RULES.grid_level if basis == "grid" else RULES.level


def level_at(basis: str, attempt: int) -> float | None:
    """The one-sided level of a candidate's `attempt`-th verdict (from 1);
    None once it would fall below the floor, which retires the candidate."""
    level = first_level(basis) * RULES.relook_factor ** (attempt - 1)
    return None if level < RULES.level_floor else level


@dataclass(frozen=True)
class Stat:
    """A mean of d with its two-way clustered standard error and the one-sided
    upper bound at the reading's level; both None below three rounds or
    clubs, where no interval is defined."""

    mean: float
    se: float | None
    upper: float | None


@dataclass(frozen=True)
class MeanOver:
    n: int
    mean: float | None


@dataclass(frozen=True)
class Reading:
    """Every statistic the rules use, plus the ones printed for information.
    `control` compares the variant with the baseline moved to the variant's
    own average and spread; `level_part` is what that move alone gains."""

    n: int
    level: float
    all_players: Stat
    top: MeanOver
    control: Stat
    level_part: float
    by_round: dict[int, float]
    baseline_bias: float
    variant_bias: float


@dataclass(frozen=True)
class Judgment:
    verdict: str
    reasons: tuple[str, ...]
    notes: tuple[str, ...]
    reading: Reading
    fresh: MeanOver
    kind: str
    scored_rounds: tuple[int, ...]
    fresh_rounds: tuple[int, ...]


def _codes(keys: Sequence) -> tuple[list[int], int]:
    index: dict = {}
    codes = [index.setdefault(key, len(index)) for key in keys]
    return codes, len(index)


class Panel:
    """The lines a change is judged on, one per (round, player), with what
    does not depend on the change worked out once: the clusters and each
    round's top players by BASELINE prediction, ties to the lower id."""

    def __init__(self, rounds: Sequence[int], ids: Sequence[int], clubs: Sequence[str],
                 actual: Sequence[float], baseline: Sequence[float]) -> None:
        self.rounds, self.ids, self.clubs = list(rounds), list(ids), list(clubs)
        self.actual, self.baseline = list(actual), list(baseline)
        self.n = len(self.rounds)
        if not self.n:
            raise ValueError("no lines to judge")
        if any(len(x) != self.n for x in (self.ids, self.clubs, self.actual, self.baseline)):
            raise ValueError("the panel's columns differ in length")
        self._round, self.n_rounds = _codes(self.rounds)
        self._club, self.n_clubs = _codes(self.clubs)
        self._cell, n_cells = _codes(list(zip(self._round, self._club)))
        cells = dict(zip(self._cell, zip(self._round, self._club)))
        self._cells = [cells[i] for i in range(n_cells)]
        self._mean_b = math.fsum(self.baseline) / self.n
        self._centred = [b - self._mean_b for b in self.baseline]
        self._var_b = math.fsum(c * c for c in self._centred)
        self._base_sq = [(a - b) ** 2 for a, b in zip(self.actual, self.baseline)]
        by_round: dict[int, list[int]] = {}
        for i, r in enumerate(self.rounds):
            by_round.setdefault(r, []).append(i)
        self.in_top = [False] * self.n
        for lines in by_round.values():
            lines.sort(key=lambda i: (-self.baseline[i], self.ids[i]))
            for i in lines[:RULES.top_n]:
                self.in_top[i] = True

    def read(self, variant: Sequence[float], level: float) -> Reading:
        if len(variant) != self.n:
            raise ValueError(f"{len(variant)} predictions for {self.n} lines")
        sq = [(a - v) ** 2 for a, v in zip(self.actual, variant)]
        d = [s - b for s, b in zip(sq, self._base_sq)]
        mean_v = math.fsum(variant) / self.n
        slope = (math.fsum(v * c for v, c in zip(variant, self._centred)) / self._var_b
                 if self._var_b else 0.0)
        moved = [(a - mean_v - slope * c) ** 2 for a, c in zip(self.actual, self._centred)]
        everyone = self._stat(d, level)
        control = self._stat([s - m for s, m in zip(sq, moved)], level)
        mean_a = math.fsum(self.actual) / self.n
        return Reading(
            n=self.n, level=level, all_players=everyone,
            top=self._over(d, self.in_top), control=control,
            level_part=everyone.mean - control.mean,
            by_round=self._by_round(d),
            baseline_bias=mean_a - self._mean_b, variant_bias=mean_a - mean_v)

    def mean_over_rounds(self, variant: Sequence[float], rounds: Collection[int]) -> MeanOver:
        d = [(a - v) ** 2 - b for a, v, b in zip(self.actual, variant, self._base_sq)]
        return self._over(d, [r in rounds for r in self.rounds])

    @staticmethod
    def _over(d: Sequence[float], chosen: Sequence[bool]) -> MeanOver:
        values = [x for x, keep in zip(d, chosen) if keep]
        return MeanOver(len(values), math.fsum(values) / len(values) if values else None)

    def _by_round(self, d: Sequence[float]) -> dict[int, float]:
        sums: dict[int, list[float]] = {}
        for r, x in zip(self.rounds, d):
            sums.setdefault(r, []).append(x)
        return {r: math.fsum(values) / len(values) for r, values in sorted(sums.items())}

    def _stat(self, d: Sequence[float], level: float) -> Stat:
        """Two-way clustering: lines share luck within a round, and a club's
        luck can last all season, which a round-only interval mistakes for a
        gain. The round part is a floor because the two-way sum can fall below
        it, even below 0."""
        mean = math.fsum(d) / self.n
        rounds, clubs = self.n_rounds, self.n_clubs
        df = min(rounds, clubs) - 1
        if df < _T_FIRST_DF:
            return Stat(mean, None, None)
        cells = [0.0] * len(self._cells)
        for cell, x in zip(self._cell, d):
            cells[cell] += x - mean
        round_sums, club_sums = [0.0] * rounds, [0.0] * clubs
        for (r, c), total in zip(self._cells, cells):
            round_sums[r] += total
            club_sums[c] += total
        by_round = sum(x * x for x in round_sums) * rounds / (rounds - 1)
        by_club = sum(x * x for x in club_sums) * clubs / (clubs - 1)
        se = math.sqrt(max(by_round + by_club - sum(x * x for x in cells), by_round)) / self.n
        return Stat(mean, se, mean + t_upper(df, level) * se)


def _number(value: float) -> str:
    return f"{value:+.4f}".replace("-", "−")


def broken_rules(reading: Reading, kind: str) -> tuple[str, ...]:
    """The rules on all scored rounds that a change does not meet, each as
    `<rule>: <figures>`. The fresh-rounds rule needs a verdict run's rounds:
    see `judge`."""
    if kind not in KINDS:
        raise ValueError(f"no rules for kind {kind!r}; expected one of {', '.join(KINDS)}")
    broken = []
    if not _below(reading.all_players):
        broken.append(f"all players: {_bound(reading.all_players)}")
    if reading.top.mean > RULES.mean_at_most:
        broken.append(f"top {RULES.top_n}: ΔMSE {_number(reading.top.mean)} > 0")
    if kind == "model" and not _below(reading.control):
        broken.append(f"level control: {_bound(reading.control)}, against the present model at "
                      "the same average and spread")
    return tuple(broken)


def _below(stat: Stat) -> bool:
    return stat.upper is not None and stat.upper < RULES.upper_below


def _bound(stat: Stat) -> str:
    if stat.upper is None:
        return f"ΔMSE {_number(stat.mean)}, too few rounds or clubs for an interval"
    return f"ΔMSE {_number(stat.mean)}, upper bound {_number(stat.upper)} not below 0"


def judge(panel: Panel, variant: Sequence[float], *, kind: str, level: float,
          scored_rounds: Sequence[int], fresh_rounds: Sequence[int]) -> Judgment:
    """The verdict on one candidate. PASS: every rule holds. NOT SHOWN: every
    estimate favours the change and only an interval fails, which a harmful
    change can do too. FAIL: the rest."""
    scored, fresh = tuple(scored_rounds), tuple(fresh_rounds)
    if sorted(set(panel.rounds)) != sorted(scored):
        raise ValueError(f"the lines cover rounds {sorted(set(panel.rounds))}, "
                         f"not the scored rounds {sorted(scored)}")
    if len(set(fresh)) < RULES.min_fresh_rounds:
        raise ValueError(f"a verdict needs at least {RULES.min_fresh_rounds} fresh rounds, "
                         f"got {sorted(fresh)}")
    if not set(fresh) <= set(scored):
        raise ValueError(f"fresh rounds {sorted(fresh)} are not among the scored rounds")
    reading = panel.read(variant, level)
    fresh_mean = panel.mean_over_rounds(variant, set(fresh))
    reasons = list(broken_rules(reading, kind))
    if fresh_mean.mean > RULES.mean_at_most:
        reasons.append(f"fresh rounds: ΔMSE {_number(fresh_mean.mean)} > 0")
    # The margin keeps rounding error from calling a pure rescaling, whose
    # true control is 0, favourable.
    favourable = (reading.all_players.mean < RULES.upper_below
                  and reading.top.mean <= RULES.mean_at_most
                  and fresh_mean.mean <= RULES.mean_at_most
                  and (kind != "model" or reading.control.mean < RULES.upper_below))
    verdict = PASS if not reasons else NOT_SHOWN if favourable else FAIL
    return Judgment(verdict, tuple(reasons), _notes(reading, verdict), reading, fresh_mean,
                    kind, scored, fresh)


def _notes(reading: Reading, verdict: str) -> tuple[str, ...]:
    notes = []
    if verdict == PASS and reading.all_players.mean > -RULES.small_gain:
        notes.append("small: under 0.1% of squared error")
    if abs(reading.variant_bias) > abs(reading.baseline_bias) + RULES.bias_note:
        notes.append(f"bias moves away from 0: {_number(reading.baseline_bias)} → "
                     f"{_number(reading.variant_bias)}")
    if verdict == NOT_SHOWN:
        notes.append("not proved either way on these rounds: neither that the change helps nor "
                     "that it does no harm")
    return tuple(notes)


def digest() -> str:
    """Identifies the frozen rules: their values and this module's code,
    comments and docstrings aside."""
    tree = ast.parse(Path(__file__).read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef)) and ast.get_docstring(
                node, clean=False) is not None:
            node.body = node.body[1:]
    text = repr(sorted(asdict(RULES).items())) + ast.dump(tree)
    return hashlib.sha256(text.encode()).hexdigest()[:12]


def identity() -> dict[str, str]:
    return {"version": RULES.version, "digest": digest()}
