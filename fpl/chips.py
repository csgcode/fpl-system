"""The per-gameweek chip table (docs/ep-model.md §7): for each Free Hit and
Bench Boost window in the bootstrap `chips` array that overlaps the EP
horizon and has not been played, one gain per gameweek with the squad held
still, read on blend and on prior-only, plus the expiring-chip verdict.

Free Hit gain: the best one-week squad within the team value (selling-price
sum + bank) minus the squad's own best XI + captain that week. The best
squad is exact. A dynamic programme over the XI first charges the bench at
the cheapest prices per position, a lower bound since the bench scores
nothing, adding the 3-per-club limit club by club while the optimum breaks
it. When that optimum cannot be completed with a real bench within budget,
a second programme chooses the bench players too. The blend optimum is also
the squad scored on prior-only, as `objective --chip freehit` grades it.

Bench Boost gain: the EP of the four players left out of the best XI.
"""

from __future__ import annotations

from collections import Counter, defaultdict
from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from fpl.models import Chip, Position
from fpl.objective import (
    CLUB_LIMIT,
    FORMATIONS,
    HORIZON,
    SHAPE,
    Market,
    Move,
    View,
    _points,
    best_lineup,
    pool,
    squad_violations,
)
from fpl.state import ChipUse

TABLE_CHIPS = ("freehit", "bboost")
_EPS = 1e-9
_FLOOR_SLACK = 1e-6
_ORDER_DP = 9
_POSITIONS = (Position.GKP, Position.DEF, Position.MID, Position.FWD)
_XI_LIMIT = (1, 5, 5, 3)
_BENCH_LIMIT = (1, 2, 3, 2)
_XI_MIN = (1, 3, 2, 1)
# A player is dropped from the XI search when this many more clubs than his
# position's squad count hold a cheaper, no-worse player at his position (from
# the bench search: a cheaper player): in any squad holding him, one of those
# is outside the squad in a club with room, and swapping it in never loses EP
# or money.
_DOMINANCE_MARGIN = 15 // CLUB_LIMIT


@dataclass(frozen=True)
class FreeHitSquad:
    xi: tuple[int, ...]
    bench: tuple[int, ...]
    captain: int
    value: float
    cost: int


@dataclass(frozen=True)
class ChipRow:
    gw: int
    blend: float
    prior: float


@dataclass(frozen=True)
class Verdict:
    expiring: bool
    play: bool
    best_gw: int | None
    text: str


@dataclass(frozen=True)
class ChipTable:
    chip: Chip
    rows: tuple[ChipRow, ...]
    verdict: Verdict
    free_hit_now: FreeHitSquad | None = None


# ------------------------------------------------------------ the solver


def _bench_need(formation: tuple[int, int, int]) -> dict[Position, int]:
    d, m, f = formation
    return {Position.GKP: 1, Position.DEF: SHAPE[Position.DEF] - d,
            Position.MID: SHAPE[Position.MID] - m, Position.FWD: SHAPE[Position.FWD] - f}


def _undominated(ids: Sequence[int], view: View, k: int, price, *, by_ep: bool) -> list[int]:
    def order(pid: int) -> tuple:
        return (price(pid), -view[pid].ep(k), pid) if by_ep else (price(pid), pid)

    kept = []
    for pid in ids:
        row = view[pid]
        clubs = {view[q].club for q in ids
                 if q != pid and view[q].position == row.position
                 and order(q) < order(pid) and price(q) <= price(pid)
                 and (not by_ep or view[q].ep(k) >= row.ep(k))}
        if len(clubs) < SHAPE[row.position] + _DOMINANCE_MARGIN:
            kept.append(pid)
    return kept


def _frontier(xi_players: Sequence[int], bench_players: Sequence[int], view: View, k: int,
              price, enforced: Sequence[int], cap: int, floor: float):
    """Every Pareto-best (value, cost, XI, bench, formation, enforced-club
    counts) under `cap` tenths that can still reach `floor`: one keeper, a
    legal formation, the captain counted twice, at most CLUB_LIMIT from each
    club in `enforced`, and either no bench (`bench_players` empty) or the
    full bench the formation leaves."""
    slot = {club: i for i, club in enumerate(enforced)}
    bench_set = set(bench_players)
    xi_set = set(xi_players)
    order = ([pid for pid in xi_players if pid not in bench_set]
             + sorted(bench_set, key=lambda pid: (-view[pid].ep(k), pid)))
    remaining = [[0, 0, 0, 0] for _ in range(len(order) + 1)]
    for i in range(len(order) - 1, -1, -1):
        remaining[i] = list(remaining[i + 1])
        remaining[i][_POSITIONS.index(view[order[i]].position)] += 1

    tops: list[list[list[float]]] = [[[], [], [], []] for _ in range(len(order) + 1)]
    for i in range(len(order) - 1, -1, -1):
        tops[i] = [list(t) for t in tops[i + 1]]
        p = _POSITIONS.index(view[order[i]].position)
        tops[i][p] = sorted(tops[i][p] + [view[order[i]].ep(k)], reverse=True)[:_XI_LIMIT[p]]
    bounds: dict = {}

    def reach(index: int, xi: tuple[int, ...], captained: bool) -> float:
        """The most EP the XI still to come can add: the best remaining
        players within each position's open slots, plus a captain."""
        key = (index, xi, captained)
        if key not in bounds:
            open_slots = 11 - sum(xi)
            best = sorted((ep for p in range(4) for ep in tops[index][p][:_XI_LIMIT[p] - xi[p]]),
                          reverse=True)[:open_slots]
            if captained:
                bounds[key] = sum(best)
            else:
                bounds[key] = sum(best) + best[0] if best else float("-inf")
        return bounds[key]

    def completable(key, left) -> bool:
        xi, bench, _, _ = key
        open_xi = [min(left[p], _XI_LIMIT[p] - xi[p]) for p in range(4)]
        if any(xi[p] + open_xi[p] < _XI_MIN[p] for p in range(4)) \
                or sum(xi) + sum(open_xi) < 11:
            return False
        if not bench_set:
            return True
        return all(xi[p] + bench[p] + left[p] >= SHAPE[_POSITIONS[p]] for p in range(4))

    start = ((0, 0, 0, 0), (0, 0, 0, 0), False, (0,) * len(enforced))
    states: dict = {start: [(0, 0.0, None)]}
    for index, pid in enumerate(order):
        row = view[pid]
        p = _POSITIONS.index(row.position)
        ep = row.ep(k)
        cost = price(pid)
        grown: dict = defaultdict(list)
        for key, entries in states.items():
            grown[key].extend(entries)
            xi, bench, captained, clubs = key
            if xi[p] + bench[p] >= SHAPE[row.position]:
                continue
            next_clubs = clubs
            if row.club in slot:
                i = slot[row.club]
                if clubs[i] >= CLUB_LIMIT:
                    continue
                next_clubs = clubs[:i] + (clubs[i] + 1,) + clubs[i + 1:]
            options = []
            if pid in xi_set and xi[p] < _XI_LIMIT[p] and sum(xi) < 11:
                grown_xi = xi[:p] + (xi[p] + 1,) + xi[p + 1:]
                options.append(((grown_xi, bench, captained, next_clubs), ep, False))
                if not captained:
                    options.append(((grown_xi, bench, True, next_clubs), 2 * ep, False))
            if pid in bench_set and bench[p] < _BENCH_LIMIT[p]:
                grown_bench = bench[:p] + (bench[p] + 1,) + bench[p + 1:]
                options.append(((xi, grown_bench, captained, next_clubs), 0.0, True))
            for next_key, add, benched in options:
                bucket = grown[next_key]
                for spent, value, chain in entries:
                    if spent + cost <= cap:
                        bucket.append((spent + cost, value + add, (pid, benched, chain)))
        states = {}
        left = remaining[index + 1]
        for key, entries in grown.items():
            if not completable(key, left):
                continue
            still = reach(index + 1, key[0], key[2])
            if still == float("-inf"):
                continue
            needed = floor - still - _FLOOR_SLACK
            entries.sort(key=lambda e: (e[0], -e[1]))
            frontier, best = [], None
            for entry in entries:
                if entry[1] >= needed and (best is None or entry[1] > best + _EPS):
                    frontier.append(entry)
                    best = entry[1]
            if frontier:
                states[key] = frontier
    finals = []
    for (xi_counts, bench_counts, captained, clubs), entries in states.items():
        g, d, m, f = xi_counts
        formation = (d, m, f)
        if not captained or g != 1 or formation not in FORMATIONS:
            continue
        if bench_set and bench_counts != tuple(_bench_need(formation)[pos] for pos in _POSITIONS):
            continue
        for spent, value, chain in entries:
            xi, bench = [], []
            while chain is not None:
                pid, benched, chain = chain
                (bench if benched else xi).append(pid)
            finals.append((value, spent, tuple(sorted(xi)), tuple(sorted(bench)), formation,
                           clubs))
    return finals


def _bench_floor(by_position: Mapping[Position, Sequence[int]], view: View, price,
                 formation: tuple[int, int, int], room: Mapping[int, int]) -> int | None:
    """A lower bound on any legal bench: the cheapest players per position,
    each club in `room` capped at its room within each position."""
    total = 0
    for position, need in _bench_need(formation).items():
        used: Counter = Counter()
        for pid in by_position[position]:
            if need == 0:
                break
            club = view[pid].club
            if club in room and used[club] >= room[club]:
                continue
            used[club] += 1
            total += price(pid)
            need -= 1
        if need:
            return None
    return total


def _cheapest_bench(xi: Sequence[int], by_position: Mapping[Position, Sequence[int]],
                    view: View, formation: tuple[int, int, int]
                    ) -> tuple[tuple[int, ...] | None, set[int]]:
    """The cheapest bench filled position by position, and the clubs whose
    limit turned a cheaper player away."""
    clubs = Counter(view[pid].club for pid in xi)
    taken = set(xi)
    bench: list[int] = []
    blockers: set[int] = set()
    for position, need in _bench_need(formation).items():
        for pid in by_position[position]:
            if need == 0:
                break
            if pid in taken:
                continue
            club = view[pid].club
            if clubs[club] >= CLUB_LIMIT:
                blockers.add(club)
                continue
            bench.append(pid)
            clubs[club] += 1
            need -= 1
        if need:
            return None, blockers
    return tuple(bench), blockers


def best_free_hit(view: View, ids: Sequence[int], k: int, *, budget: int,
                  cost: Mapping[int, int], incumbent: Sequence[int] = ()) -> FreeHitSquad:
    """The best legal 15 from `ids` for gameweek index `k` (XI + captain;
    the bench scores nothing), costing at most `budget` tenths. A player in
    `cost` costs that (an owned player's selling price), any other its
    `now_cost`. A legal `incumbent` within budget (the squad we own) only
    speeds the search: nothing scoring below it is explored."""
    ids = sorted(set(ids))

    def price(pid: int) -> int:
        return cost.get(pid, view[pid].price)

    at_least = float("-inf")
    if incumbent and set(incumbent) <= set(ids) and not squad_violations(list(incumbent), view) \
            and sum(price(pid) for pid in incumbent) <= budget:
        at_least = _points(incumbent, view, k)

    by_position = {position: sorted((pid for pid in ids if view[pid].position == position),
                                    key=lambda pid: (price(pid), pid))
                   for position in SHAPE}
    floors = {}
    for formation in FORMATIONS:
        d, m, f = formation
        xi_need = {Position.GKP: 1, Position.DEF: d, Position.MID: m, Position.FWD: f}
        need = _bench_need(formation)
        if all(len(by_position[pos]) >= need[pos] + xi_need[pos] for pos in SHAPE):
            bench_cost = _bench_floor(by_position, view, price, formation, {})
            if bench_cost is not None:
                floors[formation] = bench_cost
    if not floors:
        raise ValueError("free hit: the pool cannot fill a 2/5/5/3 squad")
    xi_players = sorted(_undominated(ids, view, k, price, by_ep=True),
                        key=lambda pid: (-view[pid].ep(k), pid))
    enforced: list[int] = []
    while True:
        finals = _frontier(xi_players, (), view, k, price, enforced,
                           budget - min(floors.values()), at_least)
        floor_of: dict = {}
        candidates = []
        for value, spent, xi, _, formation, clubs in finals:
            if formation not in floors:
                continue
            key = (formation, clubs)
            if key not in floor_of:
                room = {club: CLUB_LIMIT - n for club, n in zip(enforced, clubs)}
                floor_of[key] = _bench_floor(by_position, view, price, formation, room)
            bench_cost = floor_of[key]
            if bench_cost is not None and spent + bench_cost <= budget:
                candidates.append((value, spent, xi, formation))
        if not candidates:
            raise ValueError(f"free hit: no legal squad within {budget / 10:.1f}")
        value, spent, xi, formation = min(
            candidates, key=lambda c: (-round(c[0], _ORDER_DP), c[1], c[2]))
        over = sorted(club for club, n in Counter(view[pid].club for pid in xi).items()
                      if n > CLUB_LIMIT)
        if over:
            enforced += over
            continue
        bench, blockers = _cheapest_bench(xi, by_position, view, formation)
        if bench is not None and spent + sum(price(pid) for pid in bench) <= budget:
            return _squad(xi, bench, view, k, price)
        fresh = sorted(blockers - set(enforced))
        if not fresh:
            break
        enforced += fresh
    bench_players = _undominated(ids, view, k, price, by_ep=False)
    while True:
        finals = _frontier(xi_players, bench_players, view, k, price, enforced, budget, at_least)
        if not finals:
            raise ValueError(f"free hit: no legal squad within {budget / 10:.1f}")
        _, _, xi, bench, _, _ = min(finals, key=lambda c: (-round(c[0], _ORDER_DP), c[1], c[2]))
        over = sorted(club for club, n in Counter(view[pid].club for pid in xi + bench).items()
                      if n > CLUB_LIMIT)
        if not over:
            return _squad(xi, bench, view, k, price)
        enforced += over


def _squad(xi: tuple[int, ...], bench: tuple[int, ...], view: View, k: int,
           price) -> FreeHitSquad:
    squad = list(xi) + list(bench)
    return FreeHitSquad(xi=xi, bench=bench, captain=best_lineup(squad, view, k).captain,
                        value=_points(squad, view, k), cost=sum(price(pid) for pid in squad))


def free_hit_moves(squad: Sequence[int], free_hit: FreeHitSquad, view: View) -> list[Move]:
    """OUT:IN pairs, matched by position in id order, that turn `squad` into
    the free hit squad."""
    target = set(free_hit.xi) | set(free_hit.bench)
    moves = []
    for position in _POSITIONS:
        outs = sorted(pid for pid in squad if pid not in target
                      and view[pid].position == position)
        ins = sorted(pid for pid in target if pid not in squad
                     and view[pid].position == position)
        moves += [Move(out, into) for out, into in zip(outs, ins)]
    return moves


# ---------------------------------------------------------- the verdict


def expiry_verdict(window: Chip, rows: Sequence[ChipRow], *, gw: int,
                   horizon_end: int) -> Verdict:
    """A chip whose window ends inside the horizon (every remaining usable
    gameweek scored) is played in GW N when GW N has the largest blend gain
    among the weeks with blend > 0 and prior-only ≥ 0; a tie goes to GW N.
    In the last usable gameweek that is any such week."""
    if gw < window.start_event:
        return Verdict(False, False, None, f"opens GW{window.start_event}")
    if window.stop_event > horizon_end:
        return Verdict(False, False, None, f"not expiring (window ends after GW{horizon_end})")
    eligible = [r for r in rows if r.gw >= gw and r.blend > _EPS and r.prior >= -_EPS]
    if not eligible:
        tail = "expires unused" if gw == window.stop_event else "hold"
        return Verdict(True, False, None,
                       f"expiring, no week with blend > 0 and prior ≥ 0 — {tail}")
    best = max(eligible, key=lambda r: (round(r.blend, _ORDER_DP), -r.gw))
    reading = f"GW{best.gw} {best.blend:+.3f} / {best.prior:+.3f}"
    if best.gw == gw:
        return Verdict(True, True, best.gw, f"expiring, play now ({reading})")
    return Verdict(True, False, best.gw, f"expiring, hold — best week {reading}")


# ------------------------------------------------------------ the table


def _used_in(window: Chip, used: Sequence[ChipUse]) -> bool:
    return any(u.chip == window.name and window.start_event <= u.gw <= window.stop_event
               for u in used)


def _bench_ep(squad: Sequence[int], view: View, k: int) -> float:
    return sum(view[pid].ep(k) for pid in best_lineup(squad, view, k).bench)


def chip_tables(squad: Sequence[int], market: Market, blend: View, prior: View, *, gw: int,
                chips: Sequence[Chip], used: Sequence[ChipUse],
                horizon: int = HORIZON) -> list[ChipTable]:
    """One table per unplayed Free Hit / Bench Boost window overlapping
    GW N..N+horizon−1, in bootstrap order."""
    horizon_end = gw + horizon - 1
    budget = sum(market.sell[pid] for pid in squad) + market.bank
    ids = sorted((pool(blend, prior) | set(squad)) & set(blend) & set(prior))
    free_hits: dict[int, FreeHitSquad] = {}

    def free_hit(k: int) -> FreeHitSquad:
        if k not in free_hits:
            free_hits[k] = best_free_hit(blend, ids, k, budget=budget, cost=market.sell,
                                         incumbent=squad)
        return free_hits[k]

    tables = []
    for window in chips:
        if window.name not in TABLE_CHIPS or _used_in(window, used):
            continue
        first, last = max(window.start_event, gw), min(window.stop_event, horizon_end)
        if first > last:
            continue
        rows = []
        for week in range(first, last + 1):
            k = week - gw
            if window.name == "bboost":
                rows.append(ChipRow(week, _bench_ep(squad, blend, k), _bench_ep(squad, prior, k)))
                continue
            best = free_hit(k)
            target = list(best.xi) + list(best.bench)
            rows.append(ChipRow(
                week, best.value - _points(squad, blend, k),
                _points(target, prior, k) - _points(squad, prior, k)))
        now = free_hit(0) if window.name == "freehit" and first == gw else None
        tables.append(ChipTable(window, tuple(rows),
                                expiry_verdict(window, rows, gw=gw, horizon_end=horizon_end),
                                now))
    return tables
