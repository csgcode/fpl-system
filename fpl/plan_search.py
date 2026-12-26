"""Whole transfer plans: the rule one plan must pass, and an exact search for
the best plans of free moves.

A plan is a set of sales and a set of buys, as many of each per position. Its
parts are every smaller choice of its sales with a same-shape choice of its
buys, doing nothing included. Which buy replaces which sale never matters.

score(squad) = objective − bench charge − band-low drop, on the blend and on
the prior-only view, each a sum over the horizon at the week weights the views
carry (fpl/objective.py HORIZON_WEIGHTS). A plan passes when, against every
part that is itself affordable and club-legal (doing nothing always counts), it
gains at least the summed bars of the extra moves on blend, and blend +
prior-only of the difference is at least FREE_COMBINED_FLOOR.

The bars of `TransferBar` add up from one amount per sold player, one per
bought player and one per deadline, so a set of moves has one bar sum however
it is paired. With net = blend gain − summed bars, passing is the same as
"no part has a higher net or a higher blend + prior-only gain".

Ranking: among the passing plans within RANK_BAND net of the best, the fewest
transfers, then the higher prior-only gain, then blend, then the larger
change in bench value on blend, then ids.

Bench charge: the bench scores zero in the objective, so a sale of a playing
substitute looks free. Each bench place is worth the EP of the player in it
times the chance he is needed, a chance read once from the owned squad's own
starters and then held for every squad. charge(squad) is the bench value the
squad has lost against the owned one, never a credit; so only a weaker bench
is charged, never a more doubtful starter, whose EP already carries his doubt.
"""

from __future__ import annotations

import math
from collections import Counter
from collections.abc import Callable, Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass, replace
from itertools import combinations

from fpl.models import Position
from fpl.objective import (
    _EPS,
    _ORDER_DP,
    CLUB_LIMIT,
    HORIZON,
    NO_BAND,
    SHAPE,
    BandLow,
    Market,
    Move,
    Row,
    View,
    _sell_price,
    apply_moves,
    best_lineup,
    dead_bench,
    evaluate_plan,
    ft_next,
    greedy_reference,
    horizon_weights,
    pool,
)
from fpl.transfer_bar import FREE_COMBINED_FLOOR, TransferBar, _num

# True makes the plan rule the verdict of a plan without a chip or a hit.
PLAN_RULE_BINDING = False
# True lets the recommended plan be made although the per-move verdict fails
# it, when it meets every condition of `read_door`.
PLAN_DOOR = True
# Share taken off the EP of every player not owned, on both views.
DOOR_CUT = 0.10
# Least lead in net over the default, before and after the cut: one base bar.
DOOR_MARGIN = 1.5
RANK_BAND = 0.5
MAX_MOVES = 3
# Chance that a starter in week k of the horizon plays 0 minutes. Measured on
# our own fielded outfielders of GW3-16, followed for five more weeks: 1/130,
# 2/120, 4/109, 7/109, 8/100 and 10/90 had 0 minutes.
ABSENT_BY_WEEK = (0.01, 0.02, 0.04, 0.06, 0.08, 0.11)
# (start probability at least, chance of 0 minutes), never below the week's
# figure. From all players' calibration ledgers of GW3-16.
ABSENT_BY_START = ((0.85, 0.0), (0.70, 0.10), (0.50, 0.17), (0.25, 0.30), (0.05, 0.50))
ABSENT_BELOW = 0.80
# Search nodes after which the search stops and says so.
MAX_NODES = 300_000

# Slack on every bound, so rounding never prunes a plan an exact comparison
# would keep.
_SLACK = 1e-7
_NONE = -math.inf
_ORDER = (Position.GKP, Position.DEF, Position.MID, Position.FWD)
# Starting places only a position can fill; FLEX more go to any outfielder.
_RESERVED = {Position.GKP: 1, Position.DEF: 3, Position.MID: 2, Position.FWD: 1}
_FLEX = 4


# ---------------------------------------------------------- bench charge


def absence(row: Row, k: int) -> float:
    """The chance `row` plays 0 minutes in week k, given he is in the XI."""
    if row.ep(k) == 0:
        return 1.0
    p = row.p_start_gw[k] if k < len(row.p_start_gw) else row.p_start0
    floor = next((rate for least, rate in ABSENT_BY_START if p >= least), ABSENT_BELOW)
    return max(ABSENT_BY_WEEK[k], floor)


def bench_weights(owned: Sequence[int], view: View) -> list[tuple[float, float, float]]:
    """Per week, the chance that at least one, two and three of the owned
    squad's outfield starters play 0 minutes, each independently."""
    weights = []
    for k in range(HORIZON):
        none, one, two = 1.0, 0.0, 0.0
        for pid in best_lineup(owned, view, k).xi:
            if view[pid].position == Position.GKP:
                continue
            q = absence(view[pid], k)
            two = two * (1 - q) + one * q
            one = one * (1 - q) + none * q
            none *= 1 - q
        weights.append((1 - none, 1 - none - one, 1 - none - one - two))
    return weights


def bench_value(squad: Sequence[int], view: View,
                weights: Sequence[tuple[float, float, float]]) -> float:
    """The value of the outfield bench over the horizon: each week's
    substitutes in EP order, each at his EP times that week's chance (`weights`)
    that his place is needed, then the week at its week weight. The formation
    limits on a substitution are ignored."""
    total = 0.0
    for k, counts in enumerate(horizon_weights(squad, view)):
        bench = [view[pid].ep(k) for pid in best_lineup(squad, view, k).bench
                 if view[pid].position != Position.GKP]
        total += counts * sum(weight * ep for weight, ep in zip(weights[k], bench))
    return total


# ---------------------------------------------------------------- plans


@dataclass(frozen=True)
class Plan:
    """`moves` pairs sales and buys by id within a position. `blend` and
    `prior` are gains over doing nothing after the band-low `drop` and the
    view's bench `charge`; `bench_change` is the uncapped change in bench
    value; `bars` the moves' summed bars."""

    moves: tuple[Move, ...]
    blend: float
    prior: float
    drop: float
    charge: tuple[float, float]
    bench_change: tuple[float, float]
    bars: float
    bank_after: int
    squad_after: tuple[int, ...]
    dead_before: int
    dead_after: int
    ft_next: int

    @property
    def net(self) -> float:
        return self.blend - self.bars

    @property
    def combined(self) -> float:
        return self.blend + self.prior

    @property
    def size(self) -> int:
        return len(self.moves)

    @property
    def moves_arg(self) -> str:
        """The `--moves` value that names this plan."""
        return ",".join(f"{m.out}:{m.into}" for m in self.moves) or "none"

    @property
    def dead_created(self) -> int:
        return max(0, self.dead_after - self.dead_before)


@dataclass(frozen=True)
class PlanGrade:
    """`beaten_by` is the part the plan fails against by most; `gain` the
    plan's (blend, prior-only) gain over it and `bar` the summed bars of the
    extra moves."""

    plan: Plan
    beaten_by: Plan | None = None
    gain: tuple[float, float] = (0.0, 0.0)
    bar: float = 0.0

    @property
    def passed(self) -> bool:
        return self.beaten_by is None


@dataclass(frozen=True)
class PlanSearch:
    """`best` holds the highest-net passing plan per number of transfers.
    `finished` lists the sizes searched to the end: when a search is
    `truncated`, a size outside it may have a better plan than `best` holds,
    or one where `best` holds none, and nothing is recommended.
    `space` counts every same-shape choice of sales and buys, before budget
    and club limit; `scored` the squads scored with their bench charge."""

    sizes: tuple[int, ...]
    best: Mapping[int, Plan]
    recommended: Plan | None
    reason: str
    space: int
    scored: int
    finished: tuple[int, ...] = ()
    nodes: int = 0
    truncated: bool = False

    @property
    def extent(self) -> str:
        return f"of up to {_count(max(self.sizes, default=0), 'move')}"

    @property
    def top_net(self) -> float | None:
        return max((plan.net for plan in self.best.values()), default=None)


_Outs = tuple[int, ...]
_Ins = tuple[int, ...]


@dataclass(frozen=True)
class _Score:
    blend: float
    prior: float
    net: float
    bench: tuple[float, float]
    charge: tuple[float, float]

    @property
    def combined(self) -> float:
        return self.blend + self.prior


class _Scorer:
    """Scores of squads named by (sales, buys), both sorted by id."""

    def __init__(self, squad: Sequence[int], market: Market, blend: View, prior: View,
                 bar: TransferBar, band_low: BandLow, buyable: Iterable[int]) -> None:
        self.squad = tuple(squad)
        self.market = market
        self.blend, self.prior = blend, prior
        self.bar = bar
        self.band_low = band_low
        ids = {*squad, *buyable}
        self.position = {pid: blend[pid].position for pid in ids}
        self.club = {pid: blend[pid].club for pid in ids}
        self.price = {pid: blend[pid].price for pid in ids}
        self.sell = {pid: _sell_price(pid, market, blend) for pid in squad}
        self.drop = {pid: band_low.total(pid) for pid in ids}
        self.eps = tuple(self._shifted(view, ids) for view in (blend, prior))
        self.weights = tuple(self._bench_weights(squad, view) for view in (blend, prior))
        self.owned_clubs = Counter(self.club[pid] for pid in squad)
        self.sold_bar, self.bought_bar = self._bar_parts(ids)
        self._cache: dict[tuple[_Outs, _Ins], _Score] = {}
        self._owned = self._totals(self.squad)
        self._nothing = _Score(0.0, 0.0, 0.0, (0.0, 0.0), (0.0, 0.0))

    @staticmethod
    def _bench_weights(squad: Sequence[int], view: View) -> list[tuple[float, ...]]:
        """`bench_weights`, each week times its week weight."""
        return [tuple(counts * chance for chance in chances) for counts, chances in
                zip(horizon_weights(squad, view), bench_weights(squad, view))]

    @staticmethod
    def _shifted(view: View, ids: Iterable[int]) -> dict[int, tuple[float, ...]]:
        """EP per week times the week's weight, raised by one amount per week
        when any EP is negative. Every full squad fields as many players, so
        gains are unchanged, while an empty place is never better than a
        player. Every score and every bound of the search is built from these
        figures, so the bounds hold at any weights that are not negative."""
        ids = list(ids)
        counts = horizon_weights(ids, view)
        raise_by = [max(0.0, -min(view[pid].ep(k) for pid in ids)) for k in range(HORIZON)]
        return {pid: tuple(counts[k] * (view[pid].ep(k) + raise_by[k]) for k in range(HORIZON))
                for pid in ids}

    def _bar_parts(self, ids: Iterable[int]) -> tuple[dict[int, float], dict[int, float]]:
        """bar(o → i) = sold[o] + bought[i], the deadline part and the base
        counted with the sale."""
        sold: dict[int, float] = dict.fromkeys(self.squad, 0.0)
        bought: dict[int, float] = {}
        for position in _ORDER:
            outs = [pid for pid in self.squad if self.position[pid] == position]
            ins = sorted(pid for pid in ids
                         if pid not in self.squad and self.position[pid] == position)
            if not outs or not ins:
                continue
            first = {i: self._bar(outs[0], i) for i in ins}
            sold.update({o: self._bar(o, ins[0]) for o in outs})
            bought.update({i: first[i] - first[ins[0]] for i in ins})
        return sold, bought

    def _bar(self, out: int, into: int) -> float:
        return self.bar.of(Move(out, into), self.blend, self.market.free_transfers).value

    def pairing(self, outs: _Outs, ins: _Ins) -> tuple[Move, ...]:
        return tuple(Move(o, i) for position in _ORDER for o, i in zip(
            sorted(pid for pid in outs if self.position[pid] == position),
            sorted(pid for pid in ins if self.position[pid] == position)))

    def bars(self, outs: _Outs, ins: _Ins) -> float:
        return sum(self.sold_bar[o] for o in outs) + sum(self.bought_bar[i] for i in ins)

    def bank(self, outs: _Outs, ins: _Ins) -> int:
        return (self.market.bank + sum(self.sell[o] for o in outs)
                - sum(self.price[i] for i in ins))

    def legal(self, outs: _Outs, ins: _Ins) -> bool:
        """Affordable, and no bought player's club over the limit. Doing
        nothing is always open, whatever the bank."""
        if not ins:
            return True
        if self.bank(outs, ins) < 0:
            return False
        sold = [self.club[o] for o in outs]
        bought = [self.club[i] for i in ins]
        return all(self.owned_clubs[c] - sold.count(c) + bought.count(c) <= CLUB_LIMIT
                   for c in bought)

    def after(self, outs: _Outs, ins: _Ins) -> tuple[int, ...]:
        into = {move.out: move.into for move in self.pairing(outs, ins)}
        return tuple(into.get(pid, pid) for pid in self.squad)

    @property
    def scored(self) -> int:
        return len(self._cache)

    def score(self, outs: _Outs, ins: _Ins) -> _Score:
        if not outs:
            return self._nothing
        key = (outs, ins)
        found = self._cache.get(key)
        if found is None:
            kept = [pid for pid in self.squad if pid not in outs]
            totals = self._totals((*kept, *ins))
            drop = sum(self.drop[i] for i in ins) - sum(self.drop[o] for o in outs)
            points = [now[0] - was[0] - drop for now, was in zip(totals, self._owned)]
            bench = tuple(now[1] - was[1] for now, was in zip(totals, self._owned))
            charge = tuple(max(0.0, -change) for change in bench)
            blend, prior = points[0] - charge[0], points[1] - charge[1]
            found = self._cache[key] = _Score(blend, prior, blend - self.bars(outs, ins),
                                              bench, charge)
        return found

    def _totals(self, squad: Sequence[int]) -> tuple[tuple[float, float], tuple[float, float]]:
        """(objective, bench value) per view: `objective` and `bench_value`
        from one sort of each week."""
        groups = [[pid for pid in squad if self.position[pid] == position] for position in _ORDER]
        found = []
        for eps, weights, view in zip(self.eps, self.weights, (self.blend, self.prior)):
            points = value = 0.0
            for k in range(HORIZON):
                keepers, defs, mids, fwds = (
                    sorted([(-eps[pid][k], pid) for pid in group]) for group in groups)
                rest = sorted(defs[3:] + mids[2:] + fwds[1:])
                xi = defs[:3] + mids[:2] + fwds[:1] + rest[:_FLEX]
                bench = rest[_FLEX:]
                points -= (sum(ep for ep, _ in xi) + keepers[0][0]
                           + min(keepers[0][0], defs[0][0], mids[0][0], fwds[0][0]))
                value += sum(weight * view[pid].ep(k)
                             for weight, (_, pid) in zip(weights[k], bench))
            found.append((points, value))
        return found[0], found[1]

    def parts(self, outs: _Outs, ins: _Ins) -> Iterator[tuple[_Outs, _Ins]]:
        """Every smaller same-shape choice, doing nothing first; legal or not."""
        shape = {ins_: self._shape(ins_) for size in range(len(ins))
                 for ins_ in combinations(ins, size)}
        by_shape: dict[tuple[int, ...], list[_Ins]] = {}
        for chosen, key in shape.items():
            by_shape.setdefault(key, []).append(chosen)
        for size in range(len(outs)):
            for sold in combinations(outs, size):
                for bought in by_shape.get(self._shape(sold), ()):
                    yield sold, bought

    def _shape(self, ids: Iterable[int]) -> tuple[int, ...]:
        return tuple(sorted(self.position[pid] for pid in ids))

    def beaten_by(self, outs: _Outs, ins: _Ins) -> tuple[_Outs, _Ins] | None:
        """The legal part the plan fails against by most, or None."""
        plan = self.score(outs, ins)
        worst, by = None, _EPS
        for part in self.parts(outs, ins):
            if not self.legal(*part):
                continue
            other = self.score(*part)
            short = max(other.net - plan.net,
                        other.combined - plan.combined + FREE_COMBINED_FLOOR)
            if short > by:
                worst, by = part, short
        return worst

    def passes(self, outs: _Outs, ins: _Ins) -> bool:
        plan = self.score(outs, ins)
        for part in self.parts(outs, ins):
            if not self.legal(*part):
                continue
            other = self.score(*part)
            if other.net > plan.net + _EPS \
                    or other.combined + FREE_COMBINED_FLOOR > plan.combined + _EPS:
                return False
        return True

    def plan(self, outs: _Outs, ins: _Ins) -> Plan:
        found = self.score(outs, ins)
        after = self.after(outs, ins)
        moves = self.pairing(outs, ins)
        return Plan(
            moves=moves, blend=found.blend, prior=found.prior,
            drop=self.band_low.net(moves), charge=found.charge, bench_change=found.bench,
            bars=sum((self._bar(m.out, m.into) for m in moves), 0.0),
            bank_after=self.bank(outs, ins), squad_after=after,
            dead_before=self._dead(self.squad), dead_after=self._dead(after),
            ft_next=ft_next(free=self.market.free_transfers, used=len(moves)))

    def _dead(self, squad: Sequence[int]) -> int:
        return len(dead_bench(best_lineup(squad, self.blend, 0), self.blend))


def reused_player(moves: Sequence[Move], view: View) -> str | None:
    """Why the moves are not one plan of separate sales and buys: a player on
    both sides, or twice on one. Such moves are refused, not shortened."""
    sold, bought = Counter(m.out for m in moves), Counter(m.into for m in moves)
    for pid in sorted({*sold, *bought}):
        name = view[pid].name if pid in view else str(pid)
        use = ("bought and sold" if sold[pid] and bought[pid] else
               "sold twice" if sold[pid] > 1 else "bought twice" if bought[pid] > 1 else None)
        if use:
            return f"{name} is {use} in one plan"
    return None


def grade_plan(squad: Sequence[int], moves: Sequence[Move], market: Market, blend: View,
               prior: View, *, bar: TransferBar | None = None,
               band_low: BandLow = NO_BAND) -> PlanGrade:
    """The plan rule applied to one plan of free moves; an illegal move
    refuses as `apply_moves` does, and so does a player used twice. A plan
    with hits is not judged here."""
    if len(moves) > market.free_transfers:
        raise ValueError(f"{len(moves)} moves with {market.free_transfers} free transfers: the "
                         f"plan rule judges free moves only")
    reused = reused_player(moves, blend)
    if reused:
        raise ValueError(f"plan rule: {reused}")
    after, _ = apply_moves(squad, moves, market, blend, buyable=pool(blend, prior))
    outs = tuple(sorted(set(squad) - set(after)))
    ins = tuple(sorted(set(after) - set(squad)))
    scorer = _Scorer(squad, market, blend, prior, bar or TransferBar(), band_low, ins)
    plan = scorer.plan(outs, ins)
    beaten = scorer.beaten_by(outs, ins)
    if beaten is None:
        return PlanGrade(plan)
    part = scorer.plan(*beaten)
    return PlanGrade(plan, part, (plan.blend - part.blend, plan.prior - part.prior),
                     plan.bars - part.bars)


# --------------------------------------------------------------- search


@dataclass(slots=True)
class _Candidate:
    """A buy with the most it can add to net and to blend + prior-only on top
    of the players kept so far."""

    id: int
    price: int
    club: int
    net: float
    combined: float


class _Places:
    """The best XI of a partial squad, as the least a further player must beat
    to add points: `beat[position][k]` for a starting place, `captain[k]` for
    the armband."""

    __slots__ = ("beat", "captain", "points")

    def __init__(self, groups: Sequence[Sequence[int]], eps: Mapping[int, tuple[float, ...]]
                 ) -> None:
        columns = [[eps[pid] for pid in group] for group in groups]
        beat: tuple[list[float], ...] = ([], [], [], [])
        captain = []
        points = 0.0
        for k in range(HORIZON):
            keepers, defs, mids, fwds = (
                sorted([row[k] for row in column], reverse=True) for column in columns)
            rest = sorted(defs[3:] + mids[2:] + fwds[1:], reverse=True)
            flex = rest[_FLEX - 1] if len(rest) >= _FLEX else 0.0
            keeper = keepers[0] if keepers else 0.0
            beat[0].append(keeper)
            beat[1].append(min(defs[2], flex) if len(defs) > 2 else 0.0)
            beat[2].append(min(mids[1], flex) if len(mids) > 1 else 0.0)
            beat[3].append(min(fwds[0], flex) if fwds else 0.0)
            best = max(keeper, defs[0] if defs else 0.0, mids[0] if mids else 0.0,
                       fwds[0] if fwds else 0.0)
            captain.append(best)
            points += (keeper + sum(defs[:3]) + sum(mids[:2]) + sum(fwds[:1])
                       + sum(rest[:_FLEX]) + best)
        self.beat, self.captain, self.points = beat, captain, points


def _added(eps: tuple[float, ...], beat: Sequence[float], captain: Sequence[float]) -> float:
    total = 0.0
    for ep, place, armband in zip(eps, beat, captain):
        if ep > place:
            total += ep - place
            if ep > armband:
                total += ep - armband
    return total


class _Prices:
    """The best net and the best blend + prior-only among candidates costing
    at most a given price."""

    __slots__ = ("net", "combined", "top")

    def __init__(self, candidates: Iterable[_Candidate], top: int) -> None:
        net, combined = [_NONE] * (top + 1), [_NONE] * (top + 1)
        for c in candidates:
            if c.price <= top:
                if c.net > net[c.price]:
                    net[c.price] = c.net
                if c.combined > combined[c.price]:
                    combined[c.price] = c.combined
        for values in (net, combined):
            best = _NONE
            for price, value in enumerate(values):
                if value > best:
                    best = value
                values[price] = best
        self.net, self.combined, self.top = net, combined, top

    def at(self, money: int) -> tuple[float, float]:
        if money < 0:
            return _NONE, _NONE
        money = min(money, self.top)
        return self.net[money], self.combined[money]


@dataclass(slots=True)
class _Node:
    """A choice of sales and some of its buys. `net` and `combined` are the
    gains of the players held so far with the open places empty, before any
    bench charge."""

    outs: _Outs
    ins: _Ins
    kept: tuple[list[int], ...]
    clubs: Counter
    money: int
    net: float
    combined: float
    open: tuple[Position, ...]
    candidates: dict[Position, list[_Candidate]]
    bound: float = 0.0


class _NodeLimit(Exception):
    pass


class _Search:
    """Branch and bound over (sales, buys).

    With the sales fixed, the points of a week are the weight of the best XI
    drawn from the players held, plus the best single player for the armband.
    The XI has places reserved per position (1 GKP, 3 DEF, 2 MID, 1 FWD) and
    four open to any outfielder, so the sets that fit are the independent sets
    of a transversal matroid, and the weight of the best one is monotone and
    submodular in the players held: a player adds no more to a larger squad
    than to a smaller one. So is the maximum, and so are sums over weeks and
    views. Bars and band-low drops add up player by player. The points of a
    finished squad are therefore at most those of any part of it plus what
    each missing buy would add to that part alone, and the bench charge only
    lowers them. A branch is cut only when that bound, with the missing buys
    chosen freely within the money left, is below a net or a combined gain
    the finished plan must reach: the threshold of the caller, or the score
    of a legal part already fixed on the branch.
    """

    def __init__(self, scorer: _Scorer, buyable: Iterable[int], max_nodes: int) -> None:
        self.scorer = scorer
        self.max_nodes = max_nodes
        self.nodes = 0
        self.buyable = {position: sorted(pid for pid in buyable
                                         if scorer.position[pid] == position)
                        for position in _ORDER}
        s = scorer
        self.own_net = {i: -s.drop[i] - s.bought_bar[i] for ids in self.buyable.values()
                        for i in ids}
        self.own_combined = {i: -2 * s.drop[i] for i in self.own_net}
        groups = self._groups(s.squad)
        self.owned = [_Places(groups, eps).points for eps in s.eps]
        self.roots: dict[int, list[_Node]] = {}

    def _groups(self, ids: Iterable[int]) -> tuple[list[int], ...]:
        ids = list(ids)
        return tuple([pid for pid in ids if self.scorer.position[pid] == position]
                     for position in _ORDER)

    # ---- nodes

    def _roots(self, size: int) -> list[_Node]:
        """One node per set of `size` sales, highest bound first."""
        if size in self.roots:
            return self.roots[size]
        s = self.scorer
        nodes = []
        for outs in combinations(sorted(s.squad), size):
            kept = self._groups(pid for pid in s.squad if pid not in outs)
            places = [_Places(kept, eps) for eps in s.eps]
            drop = sum(s.drop[o] for o in outs)
            gains = [p.points - owned + drop for p, owned in zip(places, self.owned)]
            clubs = Counter(s.club[pid] for group in kept for pid in group)
            count = Counter(s.position[o] for o in outs)
            # Places of one position side by side, the widest choice last.
            open_ = tuple(sorted((s.position[o] for o in outs),
                                 key=lambda p: (len(self.buyable[p]) * (count[p] == 1),
                                                count[p], p)))
            node = _Node(outs, (), kept, clubs, s.bank(outs, ()),
                         gains[0] - sum(s.sold_bar[o] for o in outs), sum(gains), open_, {})
            node.candidates = {
                position: self._candidates(position, self.buyable[position], places, node)
                for position in count}
            if all(node.candidates.values()):
                node.bound = node.net + self._rest(node, node.open)(node.money)[0]
                nodes.append(node)
        nodes.sort(key=lambda n: (-n.bound, n.outs))
        self.roots[size] = nodes
        return nodes

    def _candidates(self, position: Position, ids: Iterable[int], places: Sequence[_Places],
                    node: _Node) -> list[_Candidate]:
        s = self.scorer
        blend, prior = s.eps
        index = _ORDER.index(position)
        beat_b, beat_p = places[0].beat[index], places[1].beat[index]
        captain_b, captain_p = places[0].captain, places[1].captain
        found = []
        for pid in ids:
            if s.price[pid] > node.money or node.clubs[s.club[pid]] >= CLUB_LIMIT:
                continue
            gain = _added(blend[pid], beat_b, captain_b)
            found.append(_Candidate(
                pid, s.price[pid], s.club[pid], gain + self.own_net[pid],
                gain + _added(prior[pid], beat_p, captain_p) + self.own_combined[pid]))
        found.sort(key=lambda c: (-c.net, c.id))
        return found

    def _rest(self, node: _Node, open_: Sequence[Position]
              ) -> Callable[[int], tuple[float, float]]:
        """money → the most the open places can add to net and to combined,
        each on its own, spending at most that much in all."""
        if not open_:
            return lambda money: (0.0, 0.0) if money >= 0 else (_NONE, _NONE)
        head = _Prices(node.candidates[open_[0]], max(node.money, 0))
        if len(open_) == 1:
            return head.at
        tail = self._rest(node, open_[1:])
        levels = [price for price in range(head.top + 1)
                  if head.net[price] > (head.net[price - 1] if price else _NONE)
                  or head.combined[price] > (head.combined[price - 1] if price else _NONE)]
        known: dict[int, tuple[float, float]] = {}

        def rest(money: int) -> tuple[float, float]:
            if money not in known:
                net = combined = _NONE
                for price in levels:
                    if price > money:
                        break
                    more_net, more_combined = tail(money - price)
                    net = max(net, head.net[price] + more_net)
                    combined = max(combined, head.combined[price] + more_combined)
                known[money] = net, combined
            return known[money]
        return rest

    # ---- walk

    def passing(self, size: int, threshold: Callable[[], float],
                least_prior: Callable[[], float] = lambda: _NONE) -> Iterator[tuple[_Outs, _Ins]]:
        """Every passing plan of `size` moves whose net reaches `threshold()`
        and whose prior-only gain reaches `least_prior()`, both read afresh as
        the walk goes on."""
        for node in self._roots(size):
            if node.bound < threshold() - _SLACK:
                break
            yield from self._walk(node, threshold, least_prior, 0.0, FREE_COMBINED_FLOOR)

    def _walk(self, node: _Node, threshold, least_prior, net_floor: float,
              combined_floor: float) -> Iterator[tuple[_Outs, _Ins]]:
        """`net_floor` and `combined_floor`: the best legal part fixed so far."""
        self.nodes += 1
        if self.nodes > self.max_nodes:
            raise _NodeLimit
        head, tail = node.open[0], node.open[1:]
        rest = self._rest(node, tail)
        top_rest = rest(node.money)[0]
        candidates = node.candidates[head]
        for index, c in enumerate(candidates):
            need = max(threshold(), net_floor) - _SLACK
            if node.net + c.net + top_rest < need:
                break
            money = node.money - c.price
            more_net, more_combined = rest(money)
            if node.net + c.net + more_net < need \
                    or node.combined + c.combined + more_combined < combined_floor - _SLACK:
                continue
            ins = tuple(sorted((*node.ins, c.id)))
            if not tail:
                if node.combined - node.net + c.combined - c.net \
                        - self.scorer.bars(node.outs, ins) < least_prior() - _SLACK:
                    continue
                if self._accept(node.outs, ins, threshold, least_prior):
                    yield node.outs, ins
                continue
            floors = self._floors(node.outs, ins, c.id, net_floor, combined_floor)
            if node.net + c.net + more_net < floors[0] - _SLACK \
                    or node.combined + c.combined + more_combined < floors[1] - _SLACK:
                continue
            child = self._child(node, c, index, money, max(threshold(), floors[0]), floors[1])
            if child is not None:
                yield from self._walk(child, threshold, least_prior, *floors)

    def _accept(self, outs: _Outs, ins: _Ins, threshold, least_prior) -> bool:
        found = self.scorer.score(outs, ins)
        return (found.net >= threshold() - _SLACK and found.prior >= least_prior() - _SLACK
                and self.scorer.passes(outs, ins))

    def _floors(self, outs: _Outs, ins: _Ins, new: int, net: float, combined: float
                ) -> tuple[float, float]:
        """The floors raised by every legal part that buys `new` and any of
        the buys fixed before it."""
        s = self.scorer
        earlier = tuple(i for i in ins if i != new)
        for size in range(len(earlier) + 1):
            for others in combinations(earlier, size):
                bought = tuple(sorted((*others, new)))
                shape = s._shape(bought)
                for sold in combinations(outs, len(bought)):
                    if s._shape(sold) == shape and s.legal(sold, bought):
                        part = s.score(sold, bought)
                        net = max(net, part.net)
                        combined = max(combined, part.combined + FREE_COMBINED_FLOOR)
        return net, combined

    def _child(self, node: _Node, c: _Candidate, index: int, money: int, need: float,
               combined_need: float) -> _Node | None:
        """The node with `c` bought. A further buy of his position comes from
        the candidates after him, so each set of buys is met once."""
        s = self.scorer
        position = node.open[0]
        kept = tuple([*group, c.id] if p == position else group
                     for p, group in zip(_ORDER, node.kept))
        clubs = node.clubs.copy()
        clubs[c.club] += 1
        net, combined = node.net + c.net, node.combined + c.combined
        child = _Node(node.outs, tuple(sorted((*node.ins, c.id))), kept, clubs, money, net,
                      combined, node.open[1:], {})
        places = [_Places(kept, eps) for eps in s.eps]
        for p in set(child.open):
            older = node.candidates[p][index + 1:] if p == position else node.candidates[p]
            if len(child.open) == 1:
                ids = []
                for other in older:
                    if net + other.net < need - _SLACK:
                        break
                    if combined + other.combined >= combined_need - _SLACK:
                        ids.append(other.id)
            else:
                ids = [other.id for other in older]
            child.candidates[p] = self._candidates(p, ids, places, child)
            if not child.candidates[p]:
                return None
        return child


def _space(squad: Sequence[int], buyable: Iterable[int], view: View, sizes: Iterable[int]) -> int:
    owned = Counter(view[pid].position for pid in squad)
    offered = Counter(view[pid].position for pid in buyable)
    ways = [1]
    for position in SHAPE:
        choices = [math.comb(owned[position], n) * math.comb(offered[position], n)
                   for n in range(owned[position] + 1)]
        ways = [sum(ways[a] * choices[n - a] for a in range(len(ways)) if n - a < len(choices)
                    and n >= a) for n in range(len(ways) + len(choices) - 1)]
    return sum(ways[n] for n in sizes if n < len(ways))


def search_plans(squad: Sequence[int], market: Market, blend: View, prior: View, *,
                 bar: TransferBar | None = None, band_low: BandLow = NO_BAND,
                 max_moves: int = MAX_MOVES, max_nodes: int | None = None) -> PlanSearch:
    """The best passing plan per number of free transfers and the recommended
    one, exactly as scoring every plan would find them (`_Search` has the
    argument). `truncated` is set when `max_nodes` (default MAX_NODES)
    stopped the search: the plans in `best` pass, but a better one may exist,
    so none is recommended."""
    buyable = pool(blend, prior) - set(squad)
    sizes = tuple(range(1, min(max_moves, market.free_transfers) + 1))
    scorer = _Scorer(squad, market, blend, prior, bar or TransferBar(), band_low, buyable)
    search = _Search(scorer, buyable, MAX_NODES if max_nodes is None else max_nodes)
    best: dict[int, tuple[_Outs, _Ins]] = {}
    finished: list[int] = []
    truncated = False
    recommended = None
    try:
        for size in sizes:
            best_net = 0.0
            for found in search.passing(size, lambda: best_net):
                if size not in best or _by_net(scorer, found) < _by_net(scorer, best[size]):
                    best[size] = found
                    best_net = scorer.score(*found).net
            finished.append(size)
    except _NodeLimit:
        truncated = True
    if best and not truncated:
        cut = max(scorer.score(*found).net for found in best.values()) - RANK_BAND
        size = min(n for n, found in best.items() if scorer.score(*found).net >= cut - _EPS)
        recommended = best[size]
        try:
            for found in search.passing(size, lambda: cut,
                                        lambda: scorer.score(*recommended).prior):
                if scorer.score(*found).net >= cut - _EPS \
                        and _by_prior(scorer, found) < _by_prior(scorer, recommended):
                    recommended = found
        except _NodeLimit:
            truncated = True
    plans = {size: scorer.plan(*found) for size, found in best.items()}
    chosen = scorer.plan(*recommended) if recommended and not truncated else None
    reason = "unknown: search stopped" if truncated else _reason(plans, chosen, sizes)
    return PlanSearch(sizes, plans, chosen, reason, _space(squad, buyable, blend, sizes),
                      scorer.scored, tuple(finished), search.nodes, truncated)


def _by_prior(scorer: _Scorer, found: tuple[_Outs, _Ins]) -> tuple:
    score = scorer.score(*found)
    return (-round(score.prior, _ORDER_DP), -round(score.blend, _ORDER_DP),
            -round(score.bench[0], _ORDER_DP), *found)


def _by_net(scorer: _Scorer, found: tuple[_Outs, _Ins]) -> tuple:
    return (-round(scorer.score(*found).net, _ORDER_DP), *_by_prior(scorer, found))


def _reason(best: Mapping[int, Plan], chosen: Plan | None, sizes: Sequence[int]) -> str:
    if chosen is None and not sizes:
        return "no free transfer held"
    extent = f"of up to {_count(sizes[-1], 'move')}"
    if chosen is None:
        return f"no plan {extent} passes"
    top = max(best.values(), key=lambda plan: round(plan.net, _ORDER_DP))
    if top.moves == chosen.moves:
        return f"highest net of every passing plan {extent}"
    gap = f"net within {RANK_BAND} of the best plan {extent} ({chosen.net:+.3f} v {top.net:+.3f})"
    if chosen.size < top.size:
        reason = f"{gap} for fewer transfers ({chosen.size} v {top.size})"
        own = best[chosen.size]
        return reason if own.moves == chosen.moves else (
            f"{reason}, and the higher prior-only gain of that length "
            f"({chosen.prior:+.3f} v {own.prior:+.3f})")
    return f"{gap} and the higher prior-only gain ({chosen.prior:+.3f} v {top.prior:+.3f})"


# ------------------------------------------------------------- plan door

OPEN = "OPEN"
CLOSED = "CLOSED"
NOT_NEEDED = "not needed"


@dataclass(frozen=True)
class Door:
    """Whether the recommended plan may be made although the per-move verdict
    fails it. `plan` is that plan and `cut` the same moves with bought EP
    cut; `default` and `default_cut` are the best plan the verdict allows,
    likewise; `best_cut` is the best of the default's candidates once their
    EP is cut. All five are None when there is nothing to compare.
    `given_is_plan`: the moves on the command line are `plan` (None: no moves
    given, or no plan)."""

    state: str
    reason: str
    plan: Plan | None = None
    cut: Plan | None = None
    default: Plan | None = None
    default_cut: Plan | None = None
    best_cut: Plan | None = None
    given_is_plan: bool | None = None

    @property
    def admits_given(self) -> bool:
        return self.state == OPEN and self.given_is_plan is True


def cut_view(view: View, squad: Iterable[int]) -> dict[int, Row]:
    """`view` with DOOR_CUT off the EP of every player not in `squad`."""
    owned = set(squad)
    return {pid: row if pid in owned else
            replace(row, ep_gw=tuple(ep * (1 - DOOR_CUT) for ep in row.ep_gw))
            for pid, row in view.items()}


def _sides(squad: Iterable[int], after: Iterable[int]) -> tuple[_Outs, _Ins]:
    before, now = set(squad), set(after)
    return tuple(sorted(before - now)), tuple(sorted(now - before))


def read_door(search: PlanSearch, squad: Sequence[int], moves: Sequence[Move] | None,
              market: Market, blend: View, prior: View, *, bar: TransferBar | None = None,
              band_low: BandLow = NO_BAND, max_nodes: int | None = None) -> Door:
    """OPEN when the recommended plan of a complete search fails the per-move
    verdict and
    - creates no dead bench slot;
    - has a net at least DOOR_MARGIN above the default's;
    - with DOOR_CUT off every bought player's EP, still passes the plan rule,
      within RANK_BAND of the best plan of a complete search on those EPs;
    - and there has a net at least DOOR_MARGIN above the default's best.

    The default is the best net among doing nothing, the free moves of the
    two greedy references, and the plans of the search the verdict passes.
    No search covers every plan the verdict allows, so it is a lower bound on
    the best of them."""
    if search.truncated:
        return Door(CLOSED, "the search stopped before it was complete")
    chosen = search.recommended
    if chosen is None:
        return Door(CLOSED, "no plan passes the plan rule")

    def allowed(plan: Plan) -> bool:
        return not evaluate_plan(squad, plan.moves, market, blend, prior, bar=bar,
                                 band_low=band_low).verdict_reasons

    if allowed(chosen):
        return Door(NOT_NEEDED, "the recommended plan passes today's verdict")
    candidates: list[tuple[_Outs, _Ins]] = [((), ())]
    for tie_break in (True, False):
        free = greedy_reference(squad, market, blend, prior, bar=bar, tie_break=tie_break,
                                band_low=band_low)[:market.free_transfers]
        after, _ = apply_moves(squad, [s.move for s in free], market, blend,
                               buyable=pool(blend, prior))
        candidates.append(_sides(squad, after))
    candidates += [_sides(squad, plan.squad_after) for plan in search.best.values()
                   if plan.moves != chosen.moves and allowed(plan)]
    mine = _sides(squad, chosen.squad_after)
    ids = {pid for _, ins in (*candidates, mine) for pid in ins}
    cut_blend, cut_prior = cut_view(blend, squad), cut_view(prior, squad)
    scorer, cut_scorer = (_Scorer(squad, market, *views, bar or TransferBar(), band_low, ids)
                          for views in ((blend, prior), (cut_blend, cut_prior)))
    default = max(candidates, key=lambda sides: scorer.score(*sides).net)
    best_cut = cut_scorer.plan(*max(candidates, key=lambda sides: cut_scorer.score(*sides).net))
    door = Door(CLOSED, "", chosen, cut_scorer.plan(*mine), scorer.plan(*default),
                cut_scorer.plan(*default), best_cut,
                None if moves is None else len(moves) == chosen.size
                and (tuple(sorted(m.out for m in moves)),
                     tuple(sorted(m.into for m in moves))) == mine)

    def failing() -> str | None:
        """The first condition that fails; the search under the cut runs only
        when everything before it holds."""
        plan, cut = door.plan, door.cut
        if plan.dead_created:
            return f"it creates a dead bench slot ({plan.dead_before} → {plan.dead_after})"
        if plan.net < door.default.net + DOOR_MARGIN - _EPS:
            return (f"net {plan.net:+.3f} is less than {DOOR_MARGIN} above the default's "
                    f"{door.default.net:+.3f}")
        grade = grade_plan(squad, chosen.moves, market, cut_blend, cut_prior, bar=bar,
                           band_low=band_low)
        if grade.passed:
            search_cut = search_plans(squad, market, cut_blend, cut_prior, bar=bar,
                                      band_low=band_low, max_nodes=max_nodes)
            if search_cut.truncated:
                return "the search under the cut stopped before it was complete"
        else:
            search_cut = replace(search, best={}, recommended=None)
        broken = next(_rule_reasons(search_cut, grade, blend), None)
        if broken:
            return f"with bought EP cut {DOOR_CUT:.0%} it fails the plan rule: {broken}"
        if cut.net < best_cut.net + DOOR_MARGIN - _EPS:
            return (f"under the cut, net {cut.net:+.3f} is less than {DOOR_MARGIN} above the "
                    f"{best_cut.net:+.3f} of the default's best")
        return None

    reason = failing()
    return replace(door, state=CLOSED if reason else OPEN,
                   reason=reason or "it meets every condition")


def _door_line(door: Door, view: View) -> str:
    if door.plan is None:
        return f"plan door: {door.state} — {door.reason}"
    head = f"--moves {door.plan.moves_arg}" if door.state == OPEN else door.reason
    given = "" if door.state != OPEN or door.given_is_plan is None else (
        f"; the moves given are {'' if door.given_is_plan else 'NOT '}this plan")
    return (f"plan door: {door.state} — {head}; recommended plan net {door.plan.net:+.3f}, "
            f"{door.cut.net:+.3f} under the cut (bought EP −{DOOR_CUT:.0%}), FT next "
            f"{door.plan.ft_next}; default {_moves_text(door.default, view)} net "
            f"{door.default.net:+.3f}, {door.default_cut.net:+.3f} under the cut (best there: "
            f"{_moves_text(door.best_cut, view)} {door.best_cut.net:+.3f}), FT next "
            f"{door.default.ft_next}{given}")


def _door_dict(door: Door | None, view: View) -> dict | None:
    if door is None:
        return None
    plan, default, best = door.plan, door.default, door.best_cut
    return {
        "state": door.state, "reason": door.reason, "given_is_plan": door.given_is_plan,
        "moves_arg": plan and plan.moves_arg, "net": plan and round(plan.net, 3),
        "cut_net": plan and round(door.cut.net, 3), "ft_next": plan and plan.ft_next,
        "default": default and {
            "moves": [_move_dict(m, view) for m in default.moves],
            "moves_arg": default.moves_arg, "net": round(default.net, 3),
            "cut_net": round(door.default_cut.net, 3), "ft_next": default.ft_next},
        "best_cut": best and {"moves_arg": best.moves_arg, "net": round(best.net, 3)}}


# --------------------------------------------------------------- report


@dataclass(frozen=True)
class PlanReading:
    """The search, and the plan rule's reading of the plan given on the
    command line. `reasons` is why that plan fails the rule, empty when it
    passes; None when it is not judged: no plan was given, it takes hits, or
    the search stopped and no part of the plan's own beats it."""

    search: PlanSearch
    free_transfers: int
    grade: PlanGrade | None = None
    reasons: tuple[str, ...] | None = None
    hits: int = 0
    door: Door | None = None

    @property
    def verdict(self) -> str | None:
        return None if self.reasons is None else "FAIL" if self.reasons else "PASS"


def read_plans(squad: Sequence[int], moves: Sequence[Move] | None, market: Market, blend: View,
               prior: View, *, bar: TransferBar | None = None,
               band_low: BandLow = NO_BAND, max_nodes: int | None = None) -> PlanReading:
    """The search, and the rule applied to `moves` (None: no plan given). A
    plan passes when it passes `grade_plan` and its net is within RANK_BAND
    of the best passing plan's; making no transfer passes only when no plan
    does. A stopped search knows neither, so it can only fail a plan that
    one of its own parts beats. A plan that uses a player twice fails.
    `door` is None when PLAN_DOOR is off or the plan rule is the verdict."""
    search = search_plans(squad, market, blend, prior, bar=bar, band_low=band_low,
                          max_nodes=max_nodes)
    free = market.free_transfers
    door = (read_door(search, squad, moves, market, blend, prior, bar=bar, band_low=band_low,
                      max_nodes=max_nodes) if PLAN_DOOR and not PLAN_RULE_BINDING else None)
    if moves is None:
        return PlanReading(search, free, door=door)
    hits = max(0, len(moves) - free)
    if hits:
        return PlanReading(search, free, hits=hits, door=door)
    reused = reused_player(moves, blend)
    if reused:
        return PlanReading(search, free, reasons=(reused,), door=door)
    grade = grade_plan(squad, moves, market, blend, prior, bar=bar, band_low=band_low)
    reasons = tuple(_rule_reasons(search, grade, blend))
    return PlanReading(search, free, grade,
                       None if search.truncated and not reasons else reasons, door=door)


def _rule_reasons(search: PlanSearch, grade: PlanGrade, view: View) -> Iterator[str]:
    plan, part, chosen = grade.plan, grade.beaten_by, search.recommended
    if not plan.moves:
        if chosen is not None:
            yield (f"no transfer made while a plan {search.extent} passes: "
                   f"{_moves_text(chosen, view)} (net {chosen.net:+.3f})")
        return
    if part is not None:
        name = f"its part {_moves_text(part, view)}" if part.moves else "doing nothing"
        yield (f"gains {grade.gain[0]:+.3f} / {grade.gain[1]:+.3f} over {name} (needs "
               f"blend ≥ {_num(grade.bar)}, blend + prior ≥ {FREE_COMBINED_FLOOR:g})")
    top = search.top_net
    if not search.truncated and top is not None and plan.net < top - RANK_BAND - _EPS:
        yield (f"net {plan.net:+.3f} is more than {RANK_BAND} below the {top:+.3f} of the "
               f"best passing plan {search.extent}")


def _moves_text(plan: Plan, view: View) -> str:
    return ", ".join(f"{view[m.out].name} → {view[m.into].name}" for m in plan.moves) \
        or "doing nothing"


def _count(n: int, noun: str) -> str:
    return f"{n} {noun}{'' if n == 1 else 's'}"


def plan_lines(reading: PlanReading, view: View) -> Iterator[str]:
    search = reading.search
    if search.sizes:
        extent = ("exact" if not search.truncated else
                  f"STOPPED after {search.nodes} branches: a better plan may exist")
        span = "1 free move" if len(search.sizes) == 1 else f"1–{search.sizes[-1]} free moves"
        yield (f"plan search: {span} (free "
               f"{reading.free_transfers}); {search.space} squads in the space, "
               f"{search.scored} scored; {extent}. Best passing plan per number of transfers, "
               f"blend / prior over doing nothing after the band-low drop and the bench charge:")
    else:
        yield "plan search: no free transfer held"
    for size in search.sizes:
        plan = search.best.get(size)
        if size in search.finished:
            text = "none passes" if plan is None else _plan_text(plan, view)
        else:
            text = ("none found before the search stopped" if plan is None else
                    f"{_plan_text(plan, view)} | best found before the search stopped")
        yield f"  {_count(size, 'transfer')}: {text}"
    chosen = search.recommended
    if search.truncated:
        yield f"recommended plan: {search.reason}"
    elif chosen is None:
        yield f"recommended plan: none - {search.reason}"
    else:
        yield (f"recommended plan: {_moves_text(chosen, view)} — {search.reason}; "
               f"--moves {chosen.moves_arg}")
        if chosen.moves != search.best[chosen.size].moves:
            yield f"  {_count(chosen.size, 'transfer')}: {_plan_text(chosen, view)}"
    if reading.door is not None:
        yield _door_line(reading.door, view)
    if reading.hits:
        yield (f"plan rule: not judged — the plan takes {reading.hits} hit"
               f"{'' if reading.hits == 1 else 's'}, and the plan rule judges free moves only")
    elif reading.reasons:
        yield f"plan rule: FAIL — {'; '.join(reading.reasons)}"
    elif reading.grade is not None and reading.reasons is None:
        yield "plan rule: not judged — the search stopped before it was complete"
    elif reading.grade is not None:
        plan = reading.grade.plan
        yield ("plan rule: PASS — " + (
            f"beats every affordable part of itself, doing nothing included, by the bars of the "
            f"extra moves; net {plan.net:+.3f}, best passing plan {search.extent} "
            f"{search.top_net or 0.0:+.3f}"
            if plan.moves else f"no transfer made, and {search.reason}"))


def _plan_text(plan: Plan, view: View) -> str:
    return (f"{_moves_text(plan, view)} | {plan.blend:+.3f} / {plan.prior:+.3f} | "
            f"drop {plan.drop:.3f} | bench charge {plan.charge[0]:.3f} / {plan.charge[1]:.3f} "
            f"(bench value {plan.bench_change[0]:+.3f} / {plan.bench_change[1]:+.3f}) | "
            f"bars {_num(plan.bars)} | net {plan.net:+.3f} | bank {plan.bank_after / 10:.1f} | "
            f"dead bench slots created {plan.dead_created} ({plan.dead_before} → "
            f"{plan.dead_after}) | FT next {plan.ft_next}")


def plan_document(reading: PlanReading, view: View) -> dict:
    search, grade = reading.search, reading.grade
    judged = grade is not None or reading.reasons is not None or reading.hits > 0
    return {
        "binding": PLAN_RULE_BINDING, "sizes": list(search.sizes), "space": search.space,
        "scored": search.scored, "truncated": search.truncated,
        "finished": list(search.finished),
        "best": [_plan_dict(plan, view) for _, plan in sorted(search.best.items())],
        "recommended": (None if search.recommended is None
                        else _plan_dict(search.recommended, view)),
        "reason": search.reason, "door": _door_dict(reading.door, view),
        "graded": None if not judged else {
            "verdict": reading.verdict, "hits": reading.hits,
            "reasons": list(reading.reasons or ()),
            "plan": None if grade is None else _plan_dict(grade.plan, view),
            "beaten_by": (None if grade is None or grade.beaten_by is None else {
                "moves": [_move_dict(m, view) for m in grade.beaten_by.moves],
                "gain": _pair_dict(grade.gain), "bar": round(grade.bar, 3)})},
    }


def _pair_dict(pair: tuple[float, float]) -> dict:
    return {"blend": round(pair[0], 3), "prior": round(pair[1], 3)}


def _move_dict(move: Move, view: View) -> dict:
    return {"out": move.out, "in": move.into,
            "name": f"{view[move.out].name} → {view[move.into].name}"}


def _plan_dict(plan: Plan, view: View) -> dict:
    return {"moves": [_move_dict(m, view) for m in plan.moves], "moves_arg": plan.moves_arg,
            **_pair_dict((plan.blend, plan.prior)), "drop": round(plan.drop, 3),
            "bench_charge": _pair_dict(plan.charge),
            "bench_change": _pair_dict(plan.bench_change), "bars": round(plan.bars, 3),
            "net": round(plan.net, 3), "bank_after": plan.bank_after / 10,
            "dead_bench_before": plan.dead_before, "dead_bench_after": plan.dead_after,
            "ft_next": plan.ft_next}
