"""The squad optimizer's objective, scored in code (docs/ep-model.md §7).

Objective: Σ over the horizon of the gameweek's weight × (the best XI's EP
plus the captain's EP, the XI maximum, so the captain is counted twice). The
best XI is exact: it is the best of every legal formation, each filled by the
top players per position, and the squad's maximum is always in it, so the
captain term never changes which XI wins.

How much each gameweek counts comes from the saved week weights
(fpl/week_weights.py), or from HORIZON_WEIGHTS when that is set. `load_views`
and `load_band_low` stamp it on the rows and the band-low table, and every sum
over the horizon reads it from there. `Row.ep` and `BandLow.week` stay
unweighed: the XI, captain, bench order and chip readings of one gameweek
never see a weight.

Two singles with the same outgoing player whose blend gains are within
NEAR_TIE_MOVE are a near tie: the reference takes the steadier incoming
player (P(≥4) over the next three gameweeks where that reading is calibrated,
then observed returns over the last five rounds, read only when both incoming
players have RET5_MIN_ROUNDS of them), else the higher blend. The gain bar
stays the blend-only greedy reference; a plan earns the tie's shortfall only
by taking that tie's winner, and a plan that takes every steadiness-decided
winner is held at most to the tie-break greedy reference.

Every figure is read twice: on the blend view (players-*.json, what the
analysts published) and on the prior-only view (the same inputs at prior
weight 1.0). A move must gain on blend and must not flip sign on prior-only.
Money is integer tenths throughout, as the API states it.

A promoted club's P(CS) carries a ±15pp band. Every move is judged after its
band-low drop (`BandLow`): the clean-sheet points the bought player loses at
the bottom of the band, less those the sold player loses, over the window
the gain is scored on. The same figure comes off both readings.
"""

from __future__ import annotations

import bisect
import json
from collections import Counter
from collections.abc import Callable, Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass, field, replace
from enum import Enum
from pathlib import Path
from typing import NamedTuple

from fpl.ep import (
    DEFAULT_CONFIG,
    HORIZON,
    MAX_GW,
    POINTS,
    FixturesDocument,
    InputsDocument,
    build_predictions,
    force_prior_weight,
    load_fixtures,
    load_inputs,
)
from fpl.models import (
    PLAYING_POSITIONS,
    Bootstrap,
    ElementSummary,
    HistorySource,
    PlayerStatus,
    Position,
)
from fpl.season_store import History
from fpl.service import load_cached_bootstrap, load_cached_summaries
from fpl.store import SnapshotStore
from fpl.transfer_bar import BASE_BAR, FREE_COMBINED_FLOOR, Bar, TransferBar
from fpl.week_weights import EQUAL_WEIGHTS, WeekWeights, check_weights, lookup

# What GW N, N+1, … N+5 count in a transfer reading. None: the saved week
# weights. Set to EQUAL_WEIGHTS to switch the saved weights off for every
# reader. A set sums to HORIZON, so the bars and gates, set in points over six
# gameweeks, keep their meaning.
HORIZON_WEIGHTS: tuple[float, ...] | None = None
HIT_GATE = 6.0
CHIP_GATE = 6.0
HIT_COST = 4
NEAR_TIE = 0.25
NEAR_TIE_MOVE = 0.5
# Positions whose p4 beats a base rate among likely starters (combined.json
# comparison.p4[pos].starters.skill > 0): only there may p4 decide a tie-break.
P4_CALIBRATED: frozenset[Position] = frozenset({Position.GKP, Position.FWD})
P4_TIE_GAP = 0.03
RET5_TIE_GAP = 0.2
RET5_MIN_ROUNDS = 3
P4_WINDOW = 3
BLEND_DECIDED = "blend"
DEAD_BENCH = 0.5
MAX_FREE_TRANSFERS = 5
REFERENCE_TOLERANCE = 0.05
LINKED_TOP = 5
UNLOCK_TOP = 3
# Linked-pair pruning (docs/ep-model.md §7): a single is not paired when
# LINK_DEPTH others with its outgoing player cost no more and gain at least
# LINK_SLACK more.
LINK_SLACK = 0.5
LINK_DEPTH = 3
TRANSFER_CHIPS = ("wildcard", "freehit")
TEAM_VALUE_BASIS = "STATE team_value — unverified"
SHAPE = {Position.GKP: 2, Position.DEF: 5, Position.MID: 5, Position.FWD: 3}
CLUB_LIMIT = 3
FORMATIONS = ((3, 4, 3), (3, 5, 2), (4, 3, 3), (4, 4, 2), (4, 5, 1), (5, 2, 3), (5, 3, 2),
              (5, 4, 1))
POOL_STATUSES = frozenset({PlayerStatus.AVAILABLE.value, PlayerStatus.DOUBTFUL.value})
COVERAGE_PRICE_FLOOR_TENTHS = 45
# A promoted club's P(CS) band is ±15 percentage points: at its low end a clean
# sheet is this much less likely, never below 0.
BAND_LOW_CAP = 0.15
# Gains are sums of rounded floats: compare and sort on a rounded value so a
# tie in exact arithmetic stays a tie.
_EPS = 1e-9
_ORDER_DP = 9


def chosen_weights(raw_root: Path, gw: int) -> WeekWeights:
    """The week weights every reading of `gw` uses, and where they come from."""
    if HORIZON_WEIGHTS is not None:
        return WeekWeights(gw, tuple(HORIZON_WEIGHTS), "setting")
    return lookup(raw_root, gw)


def week_weights(gw: int, weights: Sequence[float]) -> tuple[float, ...]:
    """The weights of GW `gw`..`gw`+5. When the season ends inside the
    horizon, the gameweeks left keep their proportions and sum to their
    number, and the rest weigh 0: the last gameweek alone counts once,
    whatever the weights."""
    chosen = tuple(weights)
    check_weights(chosen)
    left = MAX_GW - gw + 1
    if left >= HORIZON:
        return chosen
    total = sum(chosen[:left])
    return (*(weight * left / total for weight in chosen[:left]), *(0.0,) * (HORIZON - left))


@dataclass(frozen=True)
class Row:
    """`ep_gw` is unweighed; `week_weights` is what each gameweek counts in a
    sum over the horizon."""

    id: int
    name: str
    position: Position
    club: int
    price: int
    status: str
    ep_gw: tuple[float, ...]
    p_start0: float
    uncertainty: str
    defcon_share: float
    p4_3: float | None = None
    ret5: tuple[int, int] | None = None
    xgi90: float | None = None
    dc90: float | None = None
    p_start_gw: tuple[float, ...] = ()
    week_weights: tuple[float, ...] = EQUAL_WEIGHTS

    def ep(self, k: int) -> float:
        return self.ep_gw[k] if k < len(self.ep_gw) else 0.0


View = Mapping[int, Row]


@dataclass(frozen=True)
class BandLow:
    """Each player's band-low drop per gameweek offset k (GW N+k): over his
    club's banded fixture rows that gameweek, clean-sheet points ×
    min(BAND_LOW_CAP, p_cs) × p_start_gw[k]. A player with no banded week is
    absent and drops nothing. `total` and `net` weigh the gameweeks by
    `week_weights`, as the objective does; `week` and `week_net` do not."""

    weeks: Mapping[int, tuple[float, ...]] = field(default_factory=dict)
    week_weights: tuple[float, ...] = EQUAL_WEIGHTS

    @classmethod
    def from_fixtures(cls, documents: Iterable[Mapping], fixtures: FixturesDocument,
                      bootstrap: Bootstrap, gw: int,
                      weights: tuple[float, ...] = EQUAL_WEIGHTS) -> BandLow:
        """`documents` are players-*.json rows (their `p_start_gw`)."""
        clubs = {team.id: team.short_name for team in bootstrap.teams}
        by_id = bootstrap.player_by_id()
        banded: dict[tuple[str, int], list[float]] = {}
        for fixture in fixtures.fixtures:
            if fixture.band:
                banded.setdefault((fixture.club, fixture.gw), []).append(
                    min(BAND_LOW_CAP, fixture.p_cs))
        weeks = {}
        for document in documents:
            player = by_id.get(int(document["id"]))
            if player is None:
                continue
            cs_points = POINTS[player.element_type].clean_sheet
            p_start = document.get("p_start_gw") or []
            drops = tuple(
                cs_points * sum(banded.get((clubs.get(player.team, ""), gw + k), ()))
                * (float(p_start[k]) if k < len(p_start) else 0.0)
                for k in range(HORIZON))
            if any(drops):
                weeks[player.id] = drops
        return cls(weeks, weights)

    def week(self, pid: int, k: int) -> float:
        drops = self.weeks.get(pid, ())
        return drops[k] if k < len(drops) else 0.0

    def total(self, pid: int) -> float:
        return sum(weight * self.week(pid, k) for k, weight in enumerate(self.week_weights))

    def net(self, moves: Iterable[Move]) -> float:
        """Σ over the moves of the bought player's drop less the sold
        player's, over the horizon."""
        return sum(self.total(m.into) - self.total(m.out) for m in moves)

    def week_net(self, moves: Iterable[Move], k: int) -> float:
        """`net` in gameweek N+k alone, unweighed."""
        return sum(self.week(m.into, k) - self.week(m.out, k) for m in moves)


NO_BAND = BandLow()


@dataclass(frozen=True)
class Market:
    """`sell` is the selling price of each owned player; a player bought
    inside a plan sells at its purchase price (now_cost). `bank` may be
    negative on the team-value basis (`team_value_market`)."""

    sell: Mapping[int, int]
    bank: int
    free_transfers: int
    sell_basis: str


def team_value_market(squad: Sequence[int], view: View, *, team_value: int, bank: int,
                      free_transfers: int) -> Market:
    """The market when no selling prices are known: each owned player sells
    at now_cost, which is never below his selling price, so the bank is cut
    until the whole budget is min(team_value, Σ now_cost + bank). Every plan
    then spends at most team_value − Σ now_cost of the players it keeps."""
    sell = {pid: view[pid].price for pid in squad}
    cut = max(0, sum(sell.values()) + bank - team_value)
    return Market(sell, bank - cut, free_transfers, TEAM_VALUE_BASIS)


@dataclass(frozen=True)
class Move:
    out: int
    into: int


@dataclass(frozen=True)
class Scored:
    """`blend` and `prior` are the gains every gate judges: the raw gains
    less `drop`, the move's net band-low drop."""

    move: Move
    blend: float
    prior: float
    bank_after: int
    drop: float = 0.0

    @property
    def raw_blend(self) -> float:
        return self.blend + self.drop

    @property
    def raw_prior(self) -> float:
        return self.prior + self.drop


class Criterion(Enum):
    P4 = "p4"
    RET5 = "ret5"
    BLEND = "blend"


class TieBreak(NamedTuple):
    incumbent: Scored
    challenger: Scored
    winner: Scored
    reason: str
    criterion: Criterion


@dataclass(frozen=True)
class TieGroup:
    """One greedy step's near tie: the blend-best single and its challengers,
    met in blend order."""

    ties: tuple[TieBreak, ...]

    @property
    def best(self) -> Scored:
        return self.ties[0].incumbent

    @property
    def winner(self) -> Scored:
        return self.ties[-1].winner

    @property
    def members(self) -> tuple[Scored, ...]:
        return (self.best, *(tie.challenger for tie in self.ties))

    @property
    def decided_by(self) -> Criterion:
        """The criterion that put the final winner ahead of the blend-best
        move; blend when the blend-best move won."""
        return Criterion.BLEND if self.winner == self.best else self.deciding.criterion

    @property
    def deciding(self) -> TieBreak:
        """The tie in which the final winner took over."""
        return next(tie for tie in self.ties if tie.challenger == self.winner)


@dataclass(frozen=True)
class Unlock:
    """A single the bank alone blocks: `extra` tenths more would make it
    affordable, and it passes its free-transfer bar. Gains are the
    single's, net of its band-low `drop`."""

    move: Move
    extra: int
    blend: float
    prior: float
    bar: Bar | None = None
    drop: float = 0.0


@dataclass(frozen=True)
class LinkedPair:
    """`upgrade` is unaffordable on its own; `funding` frees the money it
    needs. Gains are the two moves scored as one plan, net of their summed
    band-low `drop`."""

    upgrade: Move
    funding: Move
    blend: float
    prior: float
    bank_after: int
    bars: tuple[Bar, ...] = ()
    drop: float = 0.0


@dataclass(frozen=True)
class Lineup:
    xi: tuple[int, ...]
    bench: tuple[int, ...]
    formation: tuple[int, int, int]
    captain: int
    points: float


@dataclass(frozen=True)
class PlanReport:
    """`gain` and `reference_gain` are net of the band-low drop of their
    moves (`drop`, `reference_drop`) over the plan's horizon.
    `next_best_breaks` names the plan's moves the best single after the plan
    would make fail, when it passes alone but breaks one.
    `unplayable_references` describes each greedy reference that fails its
    own gate; the verdict then compares no plan with it."""

    baseline: tuple[float, float]
    gain: tuple[float, float]
    marginals: tuple[Scored, ...]
    bank_after: int
    used: int
    hits: int
    ft_next: int | None
    next_best: Scored | None
    reference: tuple[Scored, ...]
    reference_gain: tuple[float, float]
    verdict_reasons: tuple[str, ...]
    chip: str | None = None
    expiring: bool = False
    squad_after: tuple[int, ...] = ()
    tie_groups: tuple[TieGroup, ...] = ()
    blend_reference_gain: tuple[float, float] = (0.0, 0.0)
    move_bars: tuple[Bar | None, ...] = ()
    reference_bars: tuple[Bar | None, ...] = ()
    next_best_bar: Bar | None = None
    drop: float = 0.0
    reference_drop: float = 0.0
    next_best_breaks: tuple[Move, ...] = ()
    unplayable_references: tuple[str, ...] = ()

    @property
    def tie_breaks(self) -> tuple[TieBreak, ...]:
        return tuple(tie for group in self.tie_groups for tie in group.ties)


# ------------------------------------------------------------- objective


def _ranked(squad: Iterable[int], view: View, position: Position, k: int) -> list[int]:
    return sorted((pid for pid in squad if view[pid].position == position),
                  key=lambda pid: (-view[pid].ep(k), pid))


def best_lineup(squad: Sequence[int], view: View, k: int) -> Lineup:
    """Bench: the second goalkeeper first, then outfielders by EP desc."""
    ranked = {position: _ranked(squad, view, position, k) for position in SHAPE}
    best: tuple[float, tuple[int, ...], tuple[int, int, int]] | None = None
    for formation in FORMATIONS:
        d, m, f = formation
        if len(ranked[Position.DEF]) < d or len(ranked[Position.MID]) < m \
                or len(ranked[Position.FWD]) < f or not ranked[Position.GKP]:
            continue
        xi = (ranked[Position.GKP][:1] + ranked[Position.DEF][:d]
              + ranked[Position.MID][:m] + ranked[Position.FWD][:f])
        total = sum(view[pid].ep(k) for pid in xi) + max(view[pid].ep(k) for pid in xi)
        if best is None or total > best[0] + _EPS:
            best = (total, tuple(xi), formation)
    if best is None:
        raise ValueError("no legal formation: the squad lacks a goalkeeper or outfielders")
    total, xi, formation = best
    captain = min(xi, key=lambda pid: (-view[pid].ep(k), pid))
    outfield_bench = sorted((pid for pid in squad if pid not in xi
                             and view[pid].position != Position.GKP),
                            key=lambda pid: (-view[pid].ep(k), pid))
    keepers = [pid for pid in ranked[Position.GKP] if pid not in xi]
    return Lineup(xi, tuple(keepers + outfield_bench), formation, captain, total)


def horizon_weights(squad: Sequence[int], view: View) -> tuple[float, ...]:
    """The week weights `view` was loaded with; every row carries the same."""
    return view[squad[0]].week_weights


def objective(squad: Sequence[int], view: View) -> float:
    return sum(weight * _points(squad, view, k)
               for k, weight in enumerate(horizon_weights(squad, view)))


def _points(squad: Sequence[int], view: View, k: int) -> float:
    """best_lineup(...).points without building the lineup: the hot path of
    every move search. The captain is the squad maximum in any formation."""
    eps: dict[Position, list[float]] = {position: [] for position in SHAPE}
    for pid in squad:
        row = view[pid]
        eps[row.position].append(row.ep(k))
    for values in eps.values():
        values.sort(reverse=True)
    prefix = {position: [0.0] for position in SHAPE}
    for position, values in eps.items():
        for value in values:
            prefix[position].append(prefix[position][-1] + value)
    best = None
    for d, m, f in FORMATIONS:
        if d > len(eps[Position.DEF]) or m > len(eps[Position.MID]) \
                or f > len(eps[Position.FWD]) or not eps[Position.GKP]:
            continue
        total = (prefix[Position.DEF][d] + prefix[Position.MID][m]
                 + prefix[Position.FWD][f])
        best = total if best is None else max(best, total)
    if best is None:
        raise ValueError("no legal formation: the squad lacks a goalkeeper or outfielders")
    keeper = eps[Position.GKP][0]
    captain = max(values[0] for values in eps.values() if values)
    return keeper + best + captain


def squad_violations(squad: Sequence[int], view: View) -> list[str]:
    problems = []
    unknown = [pid for pid in squad if pid not in view]
    if unknown:
        return [f"ids not in the view: {', '.join(map(str, unknown))}"]
    duplicates = sorted(pid for pid, n in Counter(squad).items() if n > 1)
    if duplicates:
        problems.append(f"duplicate ids: {', '.join(map(str, duplicates))}")
    if len(squad) != sum(SHAPE.values()):
        problems.append(f"{len(squad)} players, not {sum(SHAPE.values())}")
    counts = Counter(view[pid].position for pid in squad)
    for position, need in SHAPE.items():
        if counts[position] != need:
            problems.append(f"{counts[position]} {position.name}, not {need}")
    clubs = Counter(view[pid].club for pid in squad)
    for club, n in sorted(clubs.items()):
        if n > CLUB_LIMIT:
            problems.append(f"{n} players from club {club} (max {CLUB_LIMIT})")
    return problems


# ----------------------------------------------------------------- moves


def pool(blend: View, prior: View) -> set[int]:
    """Buyable ids: present in both readings, status a or d."""
    return {pid for pid, row in blend.items() if pid in prior and row.status in POOL_STATUSES}


def _sell_price(pid: int, market: Market, view: View) -> int:
    return market.sell[pid] if pid in market.sell else view[pid].price


def _label(move: Move, view: View) -> str:
    def name(pid: int) -> str:
        return view[pid].name if pid in view else str(pid)
    return f"{name(move.out)} → {name(move.into)}"


def apply_moves(squad: Sequence[int], moves: Sequence[Move], market: Market,
                view: View, *, buyable: set[int] | None = None) -> tuple[list[int], int]:
    """The squad after every move, and the bank left. `buyable` defaults to
    the ids of `view` with status a or d."""
    buyable = buyable if buyable is not None else {
        pid for pid, row in view.items() if row.status in POOL_STATUSES}
    current = list(squad)
    bank = market.bank
    for move in moves:
        label = _label(move, view)
        if move.out not in current:
            raise ValueError(f"{label}: {move.out} is not in the squad")
        if move.into in current:
            raise ValueError(f"{label}: {move.into} is already in the squad")
        if move.into not in buyable:
            raise ValueError(f"{label}: {move.into} is not in the pool (unknown, or status "
                             f"not a/d)")
        if view[move.into].position != view[move.out].position:
            raise ValueError(f"{label}: wrong position ({view[move.out].position.name} out, "
                             f"{view[move.into].position.name} in)")
        bank += _sell_price(move.out, market, view) - view[move.into].price
        current[current.index(move.out)] = move.into
    if moves and bank < 0:
        raise ValueError(f"{', '.join(_label(m, view) for m in moves)}: cannot afford — "
                         f"bank after {bank / 10:.1f}")
    clubs = Counter(view[pid].club for pid in current)
    for move in moves:
        club = view[move.into].club
        if clubs[club] > CLUB_LIMIT:
            raise ValueError(f"{_label(move, view)}: {clubs[club]} players from club {club} "
                             f"(max {CLUB_LIMIT})")
    return current, bank


def _swap(squad: Sequence[int], out: int, into: int) -> list[int]:
    return [into if pid == out else pid for pid in squad]


def legal_singles(squad: Sequence[int], market: Market, blend: View,
                  prior: View, *, band_low: BandLow = NO_BAND) -> list[Scored]:
    """Every affordable, club-legal single swap into the pool, sorted by blend
    gain (net of the band-low drop) desc, then out id, then in id."""
    buyable = pool(blend, prior)
    base_blend, base_prior = objective(squad, blend), objective(squad, prior)
    clubs = Counter(blend[pid].club for pid in squad)
    scored = []
    for out in squad:
        budget = market.bank + _sell_price(out, market, blend)
        for into in buyable:
            row = blend[into]
            if into in squad or row.position != blend[out].position or row.price > budget:
                continue
            if clubs[row.club] - (row.club == blend[out].club) >= CLUB_LIMIT:
                continue
            after = _swap(squad, out, into)
            drop = band_low.net([Move(out, into)])
            scored.append(Scored(Move(out, into), objective(after, blend) - base_blend - drop,
                                 objective(after, prior) - base_prior - drop,
                                 budget - row.price, drop))
    scored.sort(key=lambda s: (-round(s.blend, _ORDER_DP), s.move.out, s.move.into))
    return scored


def move_marginals(squad: Sequence[int], moves: Sequence[Move], market: Market,
                   blend: View, prior: View, *, band_low: BandLow = NO_BAND) -> list[Scored]:
    """Each move's marginal: the plan minus the plan with that pair undone,
    less the move's band-low drop."""
    plan, bank = apply_moves(squad, moves, market, blend, buyable=pool(blend, prior))
    marginals = []
    for move in moves:
        undone = _swap(plan, move.into, move.out)
        drop = band_low.net([move])
        marginals.append(Scored(
            move,
            objective(plan, blend) - objective(undone, blend) - drop,
            objective(plan, prior) - objective(undone, prior) - drop,
            bank,
            drop,
        ))
    return marginals


def _after(market: Market, move: Move, view: View, bank: int) -> Market:
    sell = {pid: price for pid, price in market.sell.items() if pid != move.out}
    sell[move.into] = view[move.into].price
    return Market(sell, bank, market.free_transfers, market.sell_basis)


def _passes(scored: Scored, *, free: bool, bar: float = BASE_BAR) -> bool:
    """A free move needs blend ≥ its bar and blend + prior-only ≥
    FREE_COMBINED_FLOOR; a hit needs blend ≥ HIT_GATE and prior-only > 0."""
    if free:
        return scored.blend >= bar - _EPS and _combined_ok(scored)
    return scored.blend >= HIT_GATE - _EPS and scored.prior > _EPS


def _combined_ok(scored: Scored) -> bool:
    return scored.blend + scored.prior >= FREE_COMBINED_FLOOR - _EPS


def _bar_lookup(bar: TransferBar, view: View, free_transfers: int) -> Callable[[Move], Bar]:
    """Each move's free-transfer bar, worked out once per move."""
    bars: dict[Move, Bar] = {}

    def of(move: Move) -> Bar:
        if move not in bars:
            bars[move] = bar.of(move, view, free_transfers)
        return bars[move]
    return of


@dataclass(frozen=True)
class Grade:
    """A plan's moves under the transfer rule: each move's marginal, the bar
    it faces (None for a paid move: the hits go to the lowest blend
    marginals), and the marginals that fail their gate."""

    marginals: tuple[Scored, ...]
    bars: tuple[Bar | None, ...]
    failing: frozenset[Move]


def grade_moves(squad: Sequence[int], moves: Sequence[Move], market: Market, blend: View,
                prior: View, *, bar_of: Callable[[Move], Bar],
                band_low: BandLow = NO_BAND) -> Grade:
    """The per-move gate of the transfer rule, the one test both the verdict
    and the greedy reference apply: a free move needs blend ≥ its own bar
    and blend + prior-only ≥ FREE_COMBINED_FLOOR; a paid move needs blend ≥
    HIT_GATE and prior-only > 0. Every gain is the move's marginal, net of
    its band-low drop."""
    marginals = (tuple(move_marginals(squad, moves, market, blend, prior, band_low=band_low))
                 if moves else ())
    hits = max(0, len(moves) - market.free_transfers)
    paid = {s.move for s in sorted(marginals, key=lambda s: (s.blend, s.move.out))[:hits]}
    bars = tuple(None if s.move in paid else bar_of(s.move) for s in marginals)
    failing = frozenset(s.move for s, b in zip(marginals, bars)
                        if not _passes(s, free=b is not None,
                                       bar=b.value if b is not None else BASE_BAR))
    return Grade(marginals, bars, failing)


def _gate_reason(scored: Scored, move_bar: Bar | None, view: View) -> str:
    gate = (f"free gate (blend ≥ bar {move_bar.text()}, blend + prior ≥ "
            f"{FREE_COMBINED_FLOOR:g})" if move_bar is not None
            else f"hit gate (blend ≥ {HIT_GATE}, prior > 0)")
    return f"{_label(scored.move, view)} {gains_text(scored)} fails the {gate}"


def _broken_by(squad: Sequence[int], moves: Sequence[Move], candidate: Move, market: Market,
               blend: View, prior: View, *, before: Grade, bar_of: Callable[[Move], Bar],
               band_low: BandLow) -> tuple[Move, ...] | None:
    """None when `candidate` fails its own gate beside `moves`; otherwise the
    moves of the plan that pass without it and fail beside it."""
    after = grade_moves(squad, [*moves, candidate], market, blend, prior, bar_of=bar_of,
                        band_low=band_low)
    if candidate in after.failing:
        return None
    return tuple(m for m in moves if m in after.failing and m not in before.failing)


def _ratio(ret5: tuple[int, int] | None) -> float | None:
    return ret5[0] / ret5[1] if ret5 and ret5[1] >= RET5_MIN_ROUNDS else None


def ret5_text(ret5: tuple[int, int] | None) -> str:
    return f"{ret5[0]}/{ret5[1]}" if ret5 else "-"


def tie_break_winner(a: Scored, b: Scored, view: View, *, calibrated: frozenset[Position]
                     ) -> tuple[Scored, str, Criterion]:
    """The winner of a near tie, why, and which criterion decided it. A is the
    move ahead on blend; B wins only on a clearly steadier incoming player:
    P(≥4) first where that position is calibrated, then the observed return
    rate when both players have RET5_MIN_ROUNDS rounds."""
    row_a, row_b = view[a.move.into], view[b.move.into]
    if row_a.position in calibrated and row_a.p4_3 is not None and row_b.p4_3 is not None \
            and abs(row_b.p4_3 - row_a.p4_3) >= P4_TIE_GAP - _EPS:
        win, lose = (b, a) if row_b.p4_3 > row_a.p4_3 else (a, b)
        return win, (f"p4 {view[win.move.into].p4_3:.2f} v "
                     f"{view[lose.move.into].p4_3:.2f}"), Criterion.P4
    rate_a, rate_b = _ratio(row_a.ret5), _ratio(row_b.ret5)
    if rate_a is None or rate_b is None:
        return a, f"n/a — {BLEND_DECIDED}", Criterion.BLEND
    if abs(rate_b - rate_a) >= RET5_TIE_GAP - _EPS:
        win, lose = (b, a) if rate_b > rate_a else (a, b)
        return win, (f"ret5 {ret5_text(view[win.move.into].ret5)} v "
                     f"{ret5_text(view[lose.move.into].ret5)}"), Criterion.RET5
    return a, BLEND_DECIDED, Criterion.BLEND


def tie_break_moves(singles: Sequence[Scored], view: View, *,
                    calibrated: frozenset[Position], free: bool = True,
                    bar_of: Callable[[Scored], float] | None = None) -> list[TieBreak]:
    """(incumbent, challenger, winner, reason) for each passing single with
    the best passing single's outgoing player and a blend gain within
    NEAR_TIE_MOVE of it. Challengers meet the incumbent in blend order, so
    the last winner is the move the reference takes. A free single passes at
    its own bar (`bar_of`, default BASE_BAR)."""
    threshold = bar_of or (lambda _: BASE_BAR)
    passing = sorted((s for s in singles if _passes(s, free=free, bar=threshold(s))),
                     key=lambda s: (-round(s.blend, _ORDER_DP), s.move.out, s.move.into))
    if not passing:
        return []
    best = incumbent = passing[0]
    ties = []
    for challenger in passing[1:]:
        if challenger.move.out != best.move.out \
                or best.blend - challenger.blend > NEAR_TIE_MOVE + _EPS:
            continue
        winner, reason, criterion = tie_break_winner(incumbent, challenger, view,
                                                     calibrated=calibrated)
        ties.append(TieBreak(incumbent, challenger, winner, reason, criterion))
        incumbent = winner
    return ties


def _greedy(squad: Sequence[int], market: Market, blend: View, prior: View,
            calibrated: frozenset[Position] | None, bar_of: Callable[[Move], Bar], *,
            tie_break: bool = True, band_low: BandLow = NO_BAND
            ) -> tuple[tuple[Scored, ...], tuple[TieGroup, ...], Grade]:
    """(moves taken, tie groups, the taken plan's grade). A single counts
    only when it passes the gate for its slot and, added to the moves already
    taken, leaves every move of the plan passing `grade_moves`. Moves are
    only ever added, so the plan the verdict grades is the plan built."""
    calibrated = P4_CALIBRATED if calibrated is None else calibrated
    current, state, taken, groups = list(squad), market, [], []
    grade = grade_moves(squad, [], market, blend, prior, bar_of=bar_of, band_low=band_low)
    for _ in range(sum(SHAPE.values())):
        free = len(taken) < market.free_transfers
        moves = [s.move for s in taken]
        admissible = [
            s for s in legal_singles(current, state, blend, prior, band_low=band_low)
            if _passes(s, free=free, bar=bar_of(s.move).value if free else BASE_BAR)
            and _broken_by(squad, moves, s.move, market, blend, prior, before=grade,
                           bar_of=bar_of, band_low=band_low) == ()]
        if not admissible:
            break
        step = (tie_break_moves(admissible, blend, calibrated=calibrated, free=free,
                                bar_of=lambda s: bar_of(s.move).value) if tie_break else [])
        group = TieGroup(tuple(step)) if step else None
        chosen = group.winner if group else admissible[0]
        if group:
            groups.append(group)
        taken.append(chosen)
        current = _swap(current, chosen.move.out, chosen.move.into)
        state = _after(state, chosen.move, blend, chosen.bank_after)
        grade = grade_moves(squad, [*moves, chosen.move], market, blend, prior, bar_of=bar_of,
                            band_low=band_low)
    return tuple(taken), tuple(groups), grade


def greedy_reference(squad: Sequence[int], market: Market, blend: View, prior: View, *,
                     calibrated: frozenset[Position] | None = None,
                     bar: TransferBar | None = None, tie_break: bool = True,
                     band_low: BandLow = NO_BAND) -> tuple[Scored, ...]:
    """The rule-compliant reference plan: repeatedly the best legal single
    that passes the gate for its slot (its own bar and blend + prior-only ≥
    FREE_COMBINED_FLOOR while free transfers last, then the hit gate) and
    leaves every move already taken passing beside it. A near tie on the same
    outgoing player goes to the tie-break winner unless `tie_break` is
    False (the blend-only reference)."""
    bar_of = _bar_lookup(bar or TransferBar(), blend, market.free_transfers)
    return _greedy(squad, market, blend, prior, calibrated, bar_of, tie_break=tie_break,
                   band_low=band_low)[0]


def gains_text(scored: Scored) -> str:
    """Raw gains, the net band-low drop, and the adjusted gains the gates judge."""
    return (f"{scored.raw_blend:+.3f} / {scored.raw_prior:+.3f}, drop {scored.drop:.3f}, "
            f"adj {scored.blend:+.3f} / {scored.prior:+.3f}")


def ft_next(*, free: int, used: int) -> int:
    if used <= free:
        return min(MAX_FREE_TRANSFERS, free - used + 1)
    return 1


def _market_after(market: Market, moves: Sequence[Move], view: View, bank: int) -> Market:
    state = market
    for move in moves:
        state = _after(state, move, view, bank)
    return state


def evaluate_plan(squad: Sequence[int], moves: Sequence[Move], market: Market,
                  blend: View, prior: View, *, chip: str | None = None,
                  expiring: bool = False,
                  calibrated: frozenset[Position] | None = None,
                  bar: TransferBar | None = None,
                  band_low: BandLow = NO_BAND) -> PlanReport:
    """The plan against the transfer rule. Each move passes `grade_moves`:
    each free move faces its own bar (fpl/transfer_bar.py); the hit moves
    are the lowest-gain ones. With free transfers left, no further single
    may pass its bar while leaving every move of the plan passing. A free
    hit scores GW N only, unweighed; a wildcard scores the weighed horizon
    like the greedy plan it must beat. A transfer chip must beat the greedy
    no-chip plan, net of its hits, by CHIP_GATE on blend without losing on
    prior-only; an `expiring` chip (fpl/chips.py says play it now) needs only a
    positive blend edge. Both bars are the blend-only greedy reference. Without a
    chip, a plan that takes any other move of a near tie whose final winner
    is not its blend-best move fails; a plan that takes that winner may fall
    short of the bar by the winner's gap to the blend-best move. A plan that
    takes every such winner is held at most to the tie-break greedy
    reference's gain. A reference whose own moves fail `grade_moves` is
    named in `unplayable_references` and no plan is compared with it. Every
    gain is net of its moves' band-low drop over the plan's horizon."""
    if chip is not None and chip not in TRANSFER_CHIPS:
        raise ValueError(f"unknown transfer chip {chip!r}; use {' or '.join(TRANSFER_CHIPS)}")
    bar_of = _bar_lookup(bar or TransferBar(), blend, market.free_transfers)
    one_week = chip == "freehit"

    def score(ids: Sequence[int]) -> tuple[float, float]:
        if one_week:
            return _points(ids, blend, 0), _points(ids, prior, 0)
        return objective(ids, blend), objective(ids, prior)

    def dropped(made: Sequence[Move]) -> float:
        return band_low.week_net(made, 0) if one_week else band_low.net(made)

    baseline = score(squad)
    plan, bank = apply_moves(squad, moves, market, blend, buyable=pool(blend, prior))
    after = score(plan)
    drop = dropped(moves)
    gain = (after[0] - baseline[0] - drop, after[1] - baseline[1] - drop)
    used = len(moves)

    def reference_gain_of(taken: Sequence[Scored]) -> tuple[float, float]:
        ids = list(squad)
        for scored in taken:
            ids = _swap(ids, scored.move.out, scored.move.into)
        ref_after = score(ids)
        ref_drop = dropped([s.move for s in taken])
        return ref_after[0] - baseline[0] - ref_drop, ref_after[1] - baseline[1] - ref_drop

    reference, groups, reference_grade = _greedy(squad, market, blend, prior, calibrated,
                                                 bar_of, band_low=band_low)
    reference_gain = reference_gain_of(reference)
    blend_reference, _, blend_reference_grade = _greedy(
        squad, market, blend, prior, calibrated, bar_of, tie_break=False, band_low=band_low)
    blend_reference_gain = reference_gain_of(blend_reference)
    blend_reference_hits = HIT_COST * max(0, len(blend_reference) - market.free_transfers)
    unplayable = tuple(
        f"the {name} greedy reference fails its own gate: "
        + "; ".join(_gate_reason(s, b, blend) for s, b in zip(grade.marginals, grade.bars)
                    if s.move in grade.failing)
        for name, grade in (("tie-break", reference_grade), ("blend-only", blend_reference_grade))
        if grade.failing)

    reasons: list[str] = []
    next_best = None
    next_best_bar = None
    next_best_breaks: tuple[Move, ...] = ()
    move_bars: tuple[Bar | None, ...] = ()
    if chip is None:
        hits = HIT_COST * max(0, used - market.free_transfers)
        plan_grade = grade_moves(squad, moves, market, blend, prior, bar_of=bar_of,
                                 band_low=band_low)
        marginals, move_bars = plan_grade.marginals, plan_grade.bars
        reasons.extend(_gate_reason(s, b, blend) for s, b in zip(marginals, move_bars)
                       if s.move in plan_grade.failing)
        taken = set(moves)
        displaced = set()
        allowance = 0.0
        for group in groups:
            winner = group.winner
            others = [m for m in group.members if m != winner]
            if winner.move in taken:
                displaced.update(Move(winner.move.into, m.move.into) for m in others)
                allowance += group.best.blend - winner.blend
            elif winner != group.best:
                for loser in others:
                    if loser.move in taken:
                        reasons.append(
                            f"{_label(loser.move, blend)} departs from the tie-break: the "
                            f"greedy reference takes {_label(winner.move, blend)} "
                            f"({group.deciding.reason})")
        singles = [s for s in legal_singles(plan, _market_after(market, moves, blend, bank),
                                            blend, prior, band_low=band_low)
                   if s.move not in displaced]
        passing = [s for s in singles if _passes(s, free=True, bar=bar_of(s.move).value)]
        further, breaking = None, None
        if used < market.free_transfers:
            for scored in passing:
                broken = _broken_by(squad, moves, scored.move, market, blend, prior,
                                    before=plan_grade, bar_of=bar_of, band_low=band_low)
                if broken == ():
                    further = scored
                    break
                if breaking is None and broken:
                    breaking = (scored, broken)
            if further is not None:
                reasons.append(f"further free move passes: {_label(further.move, blend)} "
                               f"{gains_text(further)} (bar {bar_of(further.move).text()})")
        if further is not None:
            next_best = further
        elif breaking is not None:
            next_best, next_best_breaks = breaking
        else:
            next_best = passing[0] if passing else (singles[0] if singles else None)
        if next_best is not None:
            next_best_bar = bar_of(next_best.move)
        gain_bar = blend_reference_gain[0] - allowance
        takes_winners = all(group.winner.move in taken for group in groups
                            if group.winner != group.best)
        compared = not unplayable
        if compared and takes_winners and reference_gain[0] < gain_bar:
            # A taken winner can change later greedy steps (bank, club limit),
            # so the tie-break reference may fall below the blend-only bar.
            if gain[0] < reference_gain[0] - REFERENCE_TOLERANCE:
                reasons.append(f"plan gain {gain[0]:+.3f} below the tie-break greedy "
                               f"reference {reference_gain[0]:+.3f}")
        elif compared and gain[0] < gain_bar - REFERENCE_TOLERANCE:
            shortfall = f" less the tie-break gap {allowance:.3f}" if allowance > _EPS else ""
            reasons.append(f"plan gain {gain[0]:+.3f} below the blend-only greedy reference "
                           f"{blend_reference_gain[0]:+.3f}{shortfall}")
        next_ft: int | None = ft_next(free=market.free_transfers, used=used)
    else:
        marginals = (tuple(move_marginals(squad, moves, market, blend, prior,
                                          band_low=band_low)) if moves else ())
        hits = 0
        next_ft = None
        edge = (gain[0] - (blend_reference_gain[0] - blend_reference_hits),
                gain[1] - blend_reference_gain[1])
        compared = not blend_reference_grade.failing
        if compared and expiring:
            if edge[0] <= _EPS or edge[1] < -_EPS:
                reasons.append(f"{chip} fails the expiring-chip gate: {edge[0]:+.3f} / "
                               f"{edge[1]:+.3f} over the greedy plan (need blend > 0, "
                               f"prior ≥ 0)")
        elif compared and (edge[0] < CHIP_GATE - _EPS or edge[1] < -_EPS):
            reasons.append(f"{chip} fails the chip gate: {edge[0]:+.3f} / {edge[1]:+.3f} over "
                           f"the greedy plan (need blend ≥ {CHIP_GATE}, prior ≥ 0)")
    return PlanReport(
        baseline=baseline, gain=gain, marginals=marginals, bank_after=bank, used=used,
        hits=hits, ft_next=next_ft, next_best=next_best, reference=reference,
        reference_gain=reference_gain, verdict_reasons=tuple(reasons), chip=chip,
        expiring=expiring,
        squad_after=tuple(plan), tie_groups=groups,
        blend_reference_gain=blend_reference_gain, move_bars=move_bars,
        reference_bars=reference_grade.bars, next_best_bar=next_best_bar,
        drop=drop, reference_drop=dropped([s.move for s in reference]),
        next_best_breaks=next_best_breaks, unplayable_references=unplayable,
    )


# --------------------------------------------------- money-blocked moves


def _club_legal(clubs: Counter, view: View, moves: Sequence[Move]) -> bool:
    after = clubs.copy()
    for move in moves:
        after[view[move.out].club] -= 1
        after[view[move.into].club] += 1
    return all(after[view[move.into].club] <= CLUB_LIMIT for move in moves)


def _same_position_moves(squad: Sequence[int], blend: View, prior: View) -> list[Move]:
    buyable = sorted(pool(blend, prior))
    return [Move(out, into) for out in squad for into in buyable
            if into not in squad and blend[into].position == blend[out].position]


def _freed(move: Move, market: Market, view: View) -> int:
    return _sell_price(move.out, market, view) - view[move.into].price


def bank_unlocks(squad: Sequence[int], market: Market, blend: View, prior: View, *,
                 n: int = UNLOCK_TOP, bar: TransferBar | None = None,
                 band_low: BandLow = NO_BAND) -> list[Unlock]:
    """The `n` club-legal singles that only the bank blocks and that would
    pass their bar after their band-low drop, fewest extra tenths first, then
    blend gain desc, out id, in id."""
    bar = bar or TransferBar()
    clubs = Counter(blend[pid].club for pid in squad)
    base_blend, base_prior = objective(squad, blend), objective(squad, prior)
    found = []
    for move in _same_position_moves(squad, blend, prior):
        extra = -(market.bank + _freed(move, market, blend))
        if extra <= 0 or not _club_legal(clubs, blend, [move]):
            continue
        after = _swap(squad, move.out, move.into)
        drop = band_low.net([move])
        gain = objective(after, blend) - base_blend - drop
        move_bar = bar.of(move, blend, market.free_transfers)
        if gain < move_bar.value - _EPS:
            continue
        scored = Scored(move, gain, objective(after, prior) - base_prior - drop, -extra, drop)
        if _passes(scored, free=True, bar=move_bar.value):
            found.append(Unlock(move, extra, scored.blend, scored.prior, move_bar, drop))
    found.sort(key=lambda u: (u.extra, -round(u.blend, _ORDER_DP), u.move.out, u.move.into))
    return found[:n]


def _frontier(moves: Iterable[Move], gains: Mapping[Move, float], view: View, slack: float,
              depth: int | None) -> list[Move]:
    """The singles worth pairing: per outgoing player, a move is dropped when
    `depth` others cost no more and gain at least `slack` more on their own.
    A partner blocks one of those others by buying the same player or filling
    its club, so with `depth` > 1 a cheaper, better single usually remains."""
    by_out: dict[int, list[Move]] = {}
    for move in moves:
        by_out.setdefault(move.out, []).append(move)
    kept = []
    for group in by_out.values():
        group.sort(key=lambda m: (view[m.into].price, -round(gains[m], _ORDER_DP), m.into))
        seen: list[float] = []
        for move in group:
            gain = gains[move]
            better = len(seen) - bisect.bisect_left(seen, gain + slack - _EPS)
            if depth is None or better < depth:
                kept.append(move)
            bisect.insort(seen, gain)
    return kept


def linked_pairs(squad: Sequence[int], market: Market, blend: View, prior: View, *,
                 n: int = LINKED_TOP, slack: float = LINK_SLACK,
                 depth: int | None = LINK_DEPTH,
                 bar: TransferBar | None = None,
                 band_low: BandLow = NO_BAND) -> list[LinkedPair]:
    """The `n` best linked pairs by combined blend gain, then bank left;
    every gain is net of its band-low drop.

    An upgrade is a single the bank cannot pay for on its own and that gains
    on blend on its own; its funding is another single that frees at least
    the shortfall. The two must be legal together (bank ≥ 0, club limit).
    One row per two players sold: the buys with the best combined gain, then
    the most bank left. Only singles `_frontier` keeps are paired;
    depth=None pairs every single. `bars` holds each move's bar; the pair
    itself is never graded."""
    bar = bar or TransferBar()
    clubs = Counter(blend[pid].club for pid in squad)
    base_blend = objective(squad, blend)
    freed: dict[Move, int] = {}
    gains: dict[Move, float] = {}
    upgrades, funding = [], []
    for move in _same_position_moves(squad, blend, prior):
        money = _freed(move, market, blend)
        if money + market.bank >= 0 and money <= 0:
            continue
        freed[move] = money
        gains[move] = (objective(_swap(squad, move.out, move.into), blend) - base_blend
                       - band_low.net([move]))
        (upgrades if money + market.bank < 0 else funding).append(move)
    upgrades = _frontier((m for m in upgrades if gains[m] > _EPS), gains, blend, slack, depth)
    funding = sorted(_frontier(funding, gains, blend, slack, depth),
                     key=lambda m: (-freed[m], m.out, m.into))

    def plan(up: Move, fund: Move) -> list[int]:
        return [up.into if pid == up.out else fund.into if pid == fund.out else pid
                for pid in squad]

    best: dict[frozenset[int], tuple[float, int, tuple[int, ...], Move, Move]] = {}
    for up in upgrades:
        shortfall = -(market.bank + freed[up])
        for fund in funding:
            if freed[fund] < shortfall:
                break
            if fund.out == up.out or fund.into == up.into \
                    or not _club_legal(clubs, blend, (up, fund)):
                continue
            gain = round(objective(plan(up, fund), blend) - base_blend
                         - band_low.net((up, fund)), _ORDER_DP)
            order = (-up.out, -up.into, -fund.out, -fund.into)
            candidate = (gain, market.bank + freed[up] + freed[fund], order, up, fund)
            key = frozenset((up.out, fund.out))
            if key not in best or candidate[:3] > best[key][:3]:
                best[key] = candidate
    ranked = sorted(best.values(), key=lambda c: c[:3], reverse=True)[:n]
    base_prior = objective(squad, prior)
    return [LinkedPair(up, fund, gain,
                       objective(plan(up, fund), prior) - base_prior - band_low.net((up, fund)),
                       bank,
                       (bar.of(up, blend, market.free_transfers),
                        bar.of(fund, blend, market.free_transfers)),
                       band_low.net((up, fund)))
            for gain, bank, _, up, fund in ranked]


# ------------------------------------------------------- captain / bench


def captain_ranking(lineup: Lineup, view: View, k: int = 0, n: int = 5,
                    certainty: Mapping[str, float] | None = None,
                    band_low: BandLow = NO_BAND) -> list[tuple[int, float, float]]:
    """(id, score, p_start0) for the top `n` of the XI. The score is raw
    GW-k EP, or EP × the uncertainty factor when `certainty` maps tags to
    factors, less the player's GW-k band-low drop."""
    def score(pid: int) -> float:
        factor = certainty.get(view[pid].uncertainty, 1.0) if certainty else 1.0
        return view[pid].ep(k) * factor - band_low.week(pid, k)
    ranked = sorted(lineup.xi, key=lambda pid: (-round(score(pid), _ORDER_DP), pid))
    return [(pid, score(pid), view[pid].p_start0) for pid in ranked[:n]]


def _legal_xi(xi: Iterable[int], view: View) -> bool:
    counts = Counter(view[pid].position for pid in xi)
    return (counts[Position.GKP] == 1 and counts[Position.DEF] >= 3
            and counts[Position.MID] >= 2 and counts[Position.FWD] >= 1)


def boundary_pairs(squad: Sequence[int], lineup: Lineup, view: View, k: int = 0
                   ) -> list[tuple[int, int, float, float, float]]:
    """(xi id, bench id, xi ep, bench ep, gap) for every formation-legal
    XI↔bench swap whose GW-k EP gap is within NEAR_TIE."""
    pairs = []
    for starter in lineup.xi:
        for sub in lineup.bench:
            gap = view[starter].ep(k) - view[sub].ep(k)
            if abs(gap) > NEAR_TIE + _EPS:
                continue
            swapped = [sub if pid == starter else pid for pid in lineup.xi]
            if _legal_xi(swapped, view):
                pairs.append((starter, sub, view[starter].ep(k), view[sub].ep(k), gap))
    return pairs


def dead_bench(lineup: Lineup, view: View) -> list[int]:
    """Bench players with p_start_gw[0] below DEAD_BENCH. The objective scores
    the bench at zero, so a dead slot is reported, never priced."""
    return [pid for pid in lineup.bench if view[pid].p_start0 < DEAD_BENCH - _EPS]


# ------------------------------------------------------------- loading


def _row(player_id: int, document: Mapping, bootstrap_rows: Mapping,
         weights: tuple[float, ...]) -> Row:
    player = bootstrap_rows[player_id]
    p_start_gw = document.get("p_start_gw") or []
    total = float(document.get("ep_total6") or 0.0)
    defcon = float((document.get("terms") or {}).get("defcon", 0.0))
    rates = document.get("rates") or {}
    return Row(
        id=player_id, name=player.web_name, position=player.element_type, club=player.team,
        price=player.now_cost, status=player.status.value,
        ep_gw=tuple(float(v) for v in document["ep_gw"]),
        p_start0=float(p_start_gw[0] if p_start_gw else document.get("p_start", 0.0)),
        uncertainty=str(document.get("uncertainty", "")),
        defcon_share=defcon / total if total else 0.0,
        p4_3=_mean(document["p4_gw"][:P4_WINDOW]) if document.get("p4_gw") else None,
        ret5=(int(returns[0]), int(returns[1])) if (returns := document.get("returns5"))
        else None,
        xgi90=(float(rates["xg90"]) + float(rates.get("xa90") or 0.0)
               if rates.get("xg90") is not None else None),
        dc90=float(rates["dc90"]) if rates.get("dc90") is not None else None,
        p_start_gw=tuple(float(p) for p in p_start_gw),
        week_weights=weights,
    )


def _mean(values: Sequence[float]) -> float:
    return sum(float(v) for v in values) / len(values)


def rows_from_documents(documents: Iterable[Mapping], bootstrap: Bootstrap,
                        weights: tuple[float, ...] = EQUAL_WEIGHTS) -> dict[int, Row]:
    by_id = bootstrap.player_by_id()
    rows = {}
    for document in documents:
        player_id = int(document["id"])
        if player_id not in by_id:
            raise ValueError(f"id {player_id} is not in the bootstrap")
        rows[player_id] = _row(player_id, document, by_id, weights)
    return rows


@dataclass(frozen=True)
class PositionInputs:
    """One position's analyst inputs with the history that scores them."""

    inputs: InputsDocument
    summaries: Mapping[int, ElementSummary]
    unjudged: frozenset[int]
    source: HistorySource


def position_inputs(store: SnapshotStore, analysis_root: Path, gw: int, bootstrap: Bootstrap,
                    history: History | None = None) -> Iterator[PositionInputs]:
    for position in sorted(PLAYING_POSITIONS):
        inputs = load_inputs(analysis_root / f"gw{gw}" / f"inputs-{position.name}.json")
        judged = {entry.id for entry in inputs.players}
        members = [p for p in bootstrap.elements if p.element_type == position]
        unjudged = frozenset(p.id for p in members if p.id not in judged
                             and p.now_cost > COVERAGE_PRICE_FLOOR_TENTHS
                             and p.status.value in POOL_STATUSES)
        wanted = [p.id for p in members] + sorted(judged)
        summaries = (history.summaries(gw, wanted, pinned=judged) if history is not None
                     else load_cached_summaries(store, gw, wanted))
        yield PositionInputs(inputs, summaries, unjudged,
                             history.source if history is not None else "summaries")


def prior_documents(store: SnapshotStore, analysis_root: Path, gw: int,
                    bootstrap: Bootstrap, history: History | None = None, *,
                    historical: bool = False) -> list[dict]:
    """The prior-only reading: every inputs-*.json at prior weight 1.0, scored
    and rounded exactly as `fpl ep` writes players-*.json. `historical` takes
    the club half-life fixtures.json was rated with instead of refusing one
    that differs from this code's."""
    fixtures = load_fixtures(analysis_root / f"gw{gw}" / "fixtures.json")
    config = DEFAULT_CONFIG
    if historical:
        config = replace(config, club_half_life_matches=fixtures.club_half_life_matches)
    documents: list[dict] = []
    for scored in position_inputs(store, analysis_root, gw, bootstrap, history):
        result = build_predictions(bootstrap, scored.summaries, fixtures,
                                   force_prior_weight(scored.inputs, 1.0), gw=gw,
                                   allow_missing=scored.unjudged, config=config,
                                   history_from=scored.source)
        documents += result.to_documents()
    return documents


def _check_model_digests(digests: Mapping[Path, set[str]]) -> None:
    # Rows written before the digest existed carry no `model` key; they are
    # legacy, not a mismatch, so only stamped rows are judged. The prior view
    # is rebuilt by this code, so the stamps must also match the code.
    code = DEFAULT_CONFIG.digest()
    found = set().union(*digests.values())
    if not found or found == {code}:
        return
    stamped = "; ".join(f"{path} {', '.join(sorted(seen))}"
                        for path, seen in digests.items() if seen)
    raise ValueError(
        f"players files built by another model version — rerun `fpl ep` for every "
        f"position, or check out the code they were built with. This code is model "
        f"{code}; the files carry {stamped}")


def load_views(store: SnapshotStore, analysis_root: Path, gw: int,
               history: History | None = None, *,
               check_digest: bool = True) -> tuple[dict[int, Row], dict[int, Row]]:
    """(blend, prior): players-*.json as published, and the prior-only
    reading rebuilt in memory from the same inputs. `check_digest=False`
    is for reading historical files, whose stamps may predate this code's
    model; the prior view is then rebuilt with this code regardless, at the
    club half-life the files were rated with. The rows carry the week weights of `gw`."""
    bootstrap = load_cached_bootstrap(store, gw)
    weights = week_weights(gw, chosen_weights(store.root, gw).values)
    blend_documents, digests = _players_documents(analysis_root / f"gw{gw}")
    if check_digest:
        _check_model_digests(digests)
    blend = rows_from_documents(blend_documents, bootstrap, weights)
    prior = rows_from_documents(
        prior_documents(store, analysis_root, gw, bootstrap, history,
                        historical=not check_digest), bootstrap, weights)
    return blend, prior


def load_band_low(store: SnapshotStore, analysis_root: Path, gw: int) -> BandLow:
    """The band-low table of gw{N}: fixtures.json's banded rows and each
    players-*.json row's p_start_gw, weighed as `load_views` weighs the EP."""
    analysis_dir = analysis_root / f"gw{gw}"
    documents, _ = _players_documents(analysis_dir)
    return BandLow.from_fixtures(documents, load_fixtures(analysis_dir / "fixtures.json"),
                                 load_cached_bootstrap(store, gw), gw,
                                 week_weights(gw, chosen_weights(store.root, gw).values))


def _players_documents(analysis_dir: Path) -> tuple[list[dict], dict[Path, set[str]]]:
    """Every players-*.json row, and the model digests each file carries."""
    rows: list[dict] = []
    digests: dict[Path, set[str]] = {}
    for position in sorted(PLAYING_POSITIONS):
        path = analysis_dir / f"players-{position.name}.json"
        if not path.is_file():
            raise ValueError(f"no {path} — run `fpl ep --position {position.name}` first")
        documents = json.loads(path.read_text(encoding="utf-8"))
        digests[path] = {d["model"] for d in documents if "model" in d}
        rows += documents
    return rows, digests
