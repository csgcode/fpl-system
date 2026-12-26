"""What a named lineup scores under FPL's rules: automatic substitutions in
bench order, the vice-captain, Triple Captain and Bench Boost. The transfer
cost is not part of it: FPL's round points leave it out too."""

from __future__ import annotations

from collections import Counter
from collections.abc import Mapping
from dataclasses import dataclass

from fpl.models import LiveStats, Position
from fpl.state import PlannedPicks

TRIPLE_CAPTAIN = "3xc"
BENCH_BOOST = "bboost"
MINIMUM = {Position.GKP: 1, Position.DEF: 3, Position.MID: 2, Position.FWD: 1}


@dataclass(frozen=True)
class Substitution:
    out: int
    into: int


@dataclass(frozen=True)
class FieldedScore:
    """`armband` is who the captain's multiplier went to, None when neither
    the captain nor the vice played. `unknown_positions` are absent starters
    or bench players whose position is not known: they are never swapped."""

    points: int
    bench: int
    auto_subs: tuple[Substitution, ...]
    armband: int | None
    unknown_positions: tuple[int, ...] = ()


def _played(stats: LiveStats | None) -> bool:
    """FPL counts a player who was booked without coming on as having played."""
    return stats is not None and bool(
        stats.minutes > 0 or stats.yellow_cards or stats.red_cards)


def score_lineup(picks: PlannedPicks, stats: Mapping[int, LiveStats],
                 positions: Mapping[int, Position], *, chip: str | None = None) -> FieldedScore:
    def points(pid: int) -> int:
        found = stats.get(pid)
        return found.total_points if found is not None else 0

    ordered = picks.in_position_order()
    eleven = [pick.id for pick in ordered if pick.starts]
    bench = [pick.id for pick in ordered if not pick.starts]
    subs: tuple[Substitution, ...] = ()
    unknown: tuple[int, ...] = ()
    if chip == BENCH_BOOST:
        eleven, bench = eleven + bench, []
    else:
        subs, unknown = _substitute(eleven, bench, stats, positions)
        for sub in subs:
            eleven[eleven.index(sub.out)] = sub.into
            bench[bench.index(sub.into)] = sub.out
    armband = next((pid for pid in (picks.captain().id, picks.vice().id)
                    if _played(stats.get(pid))), None)
    extra = 2 if chip == TRIPLE_CAPTAIN else 1
    return FieldedScore(
        points=sum(map(points, eleven)) + (extra * points(armband) if armband else 0),
        bench=sum(map(points, bench)), auto_subs=subs, armband=armband,
        unknown_positions=unknown)


def _substitute(eleven: list[int], bench: list[int], stats: Mapping[int, LiveStats],
                positions: Mapping[int, Position],
                ) -> tuple[tuple[Substitution, ...], tuple[int, ...]]:
    counts = Counter(positions[pid] for pid in eleven if pid in positions)
    absent = [pid for pid in eleven if not _played(stats.get(pid))]
    waiting = [pid for pid in bench if _played(stats.get(pid))]
    unknown = tuple(pid for pid in absent + waiting if pid not in positions) if absent else ()
    subs = []
    for out in absent:
        if out not in positions:
            continue
        role = positions[out]
        for into in waiting:
            if into not in positions:
                continue
            new = positions[into]
            if (new is Position.GKP) != (role is Position.GKP):
                continue
            if new is not role and counts[role] - 1 < MINIMUM[role]:
                continue
            counts[role] -= 1
            counts[new] += 1
            waiting.remove(into)
            subs.append(Substitution(out, into))
            break
    return tuple(subs), unknown
