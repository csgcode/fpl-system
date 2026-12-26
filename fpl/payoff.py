"""Do our transfers pay off, and is that more than chance?

Every bought player is set against the other players the same money could
have bought for the same squad place (`Slot`): his points over the scored
window beside theirs. The share of them that did worse is 50% for a pick
made at random. Two sets of alternatives are read, because most players on
FPL's list do not play, so any regular beats a swap drawn from all of them:

- `everyone`: status a or d in the gameweek's own bootstrap;
- `likely`: also predicted, at decision time, to start that gameweek with a
  probability of at least LIKELY_START.

Everything here is a reading. Nothing in the decision pipeline uses it.
"""

from __future__ import annotations

import math
import statistics
from collections import Counter
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass
from typing import Literal

from pydantic import BaseModel, ConfigDict

from fpl.models import Player, PlayerStatus

WINDOW = 6
FREE_HIT = "freehit"
WILDCARD = "wildcard"
TRANSFER_CHIPS = frozenset({FREE_HIT, WILDCARD})
LIKELY_START = 0.5
CLUB_LIMIT = 3
WEIGHED_TOP = 10
# Fewer bought players or gameweeks than this and the interval itself is not
# to be trusted, whatever it says.
MIN_CLUSTERS = 10
CHANCE = 0.5
BETTER = "better"
WORSE = "worse"
CANNOT_TELL = "cannot tell"

RECORDED = "recorded"
RECOMPUTED = "recomputed"
_BUYABLE = frozenset({PlayerStatus.AVAILABLE, PlayerStatus.DOUBTFUL})
# Two-sided 95% quantiles of Student's t for 1 to 30 degrees of freedom.
_T95 = (12.706, 4.303, 3.182, 2.776, 2.571, 2.447, 2.365, 2.306, 2.262, 2.228, 2.201, 2.179,
        2.160, 2.145, 2.131, 2.120, 2.110, 2.101, 2.093, 2.086, 2.080, 2.074, 2.069, 2.064,
        2.060, 2.056, 2.052, 2.048, 2.045, 2.042)
_Z95 = 1.960


class _Frozen(BaseModel):
    model_config = ConfigDict(frozen=True)


class Chance(_Frozen):
    """`n` alternatives for one bought player: the share that scored less
    than him (a tie counts half) and their mean points. Both are None when
    there was no alternative."""

    n: int
    worse: float | None = None
    mean: float | None = None


class Buy(_Frozen):
    id: int
    name: str
    points: int
    budget: int
    everyone: Chance
    likely: Chance


class MadeMoves(_Frozen):
    """The transfers of one gameweek as a set: which sale paid for which buy
    is not recorded by FPL, so no pairing is claimed. `rounds` are the
    rounds of the window with results; `realised` is bought less sold points
    over them, before `hit_cost`; `predicted` the same from the decision
    record, None when a player had no prediction."""

    gw: int
    chip: str | None
    window: int
    rounds: tuple[int, ...]
    out: tuple[int, ...]
    out_names: tuple[str, ...]
    buys: tuple[Buy, ...]
    realised: int
    hit_cost: int
    predicted: float | None

    @property
    def net(self) -> int:
        return self.realised - self.hit_cost

    @property
    def complete(self) -> bool:
        return len(self.rounds) == self.window


class WeighedMove(_Frozen):
    """A single transfer from the week's list that was not made. In a
    `recorded` list the decision saw it, and `gain` is the squad gain it was
    judged on. In a `recomputed` list `gain` is worked out afterwards, and
    the decision may never have seen the move."""

    rank: int
    out: int
    out_name: str
    buy: Buy
    gain: float
    realised: int
    predicted: float | None


class WeighedMoves(_Frozen):
    """`source` is `recorded` (read from the squad proposal's list of single
    moves) or `recomputed` (the proposal holds no such list: the same list
    worked out again from the predictions, prices and money on record at the
    decision)."""

    gw: int
    source: str
    window: int
    rounds: tuple[int, ...]
    moves: tuple[WeighedMove, ...]

    @property
    def complete(self) -> bool:
        return len(self.rounds) == self.window


class ShareEstimate(_Frozen):
    """A mean share, or a difference of two, with its 95% interval. The
    interval is None with fewer than two players or two gameweeks."""

    n: int
    players: int
    gameweeks: int
    mean: float
    low: float | None = None
    high: float | None = None


class SeasonShares(_Frozen):
    """One set of alternatives over one choice of windows. `recomputed` is
    how many of the `not_made` moves come from a recomputed list."""

    alternatives: str
    complete_only: bool
    made: ShareEstimate | None
    not_made: ShareEstimate | None
    difference: ShareEstimate | None
    recomputed: int = 0


class WithinWeek(_Frozen):
    """The likely-starter share of a week's buys less that of the highest
    ranked move not made the same week, averaged over the weeks that have
    both. Same week, so the same rounds on both sides. The 95% interval is
    None for a single week."""

    complete_only: bool
    gameweeks: int
    mean: float
    low: float | None = None
    high: float | None = None


class TransferPayoff(_Frozen):
    round: int
    made: tuple[MadeMoves, ...] = ()
    weighed: tuple[WeighedMoves, ...] = ()
    shares: tuple[SeasonShares, ...] = ()
    within_week: tuple[WithinWeek, ...] = ()
    verdict: Literal["better", "worse", "cannot tell"] = CANNOT_TELL


# ------------------------------------------------------- alternatives


@dataclass(frozen=True)
class Week:
    """One gameweek as the decision saw it: the players on FPL's list, each
    one's start probability on record, and the points of the window's rounds
    with results."""

    players: Mapping[int, Player]
    p_start: Mapping[int, float]
    points: Mapping[int, Mapping[int, int]]

    def scored(self, pid: int) -> int:
        return sum(by_id.get(pid, 0) for by_id in self.points.values())


@dataclass(frozen=True)
class Slot:
    """The place a bought player took: the money it could cost (tenths), the
    players already in the squad around it, and those that cannot be bought
    for it."""

    budget: int
    others: frozenset[int]
    barred: frozenset[int]


def judge(pid: int, slot: Slot, week: Week) -> Buy:
    bought = week.players[pid]
    clubs = Counter(week.players[i].team for i in slot.others if i in week.players)
    pool = [
        player for player in week.players.values()
        if player.element_type is bought.element_type and player.status in _BUYABLE
        and player.now_cost <= slot.budget and player.id != pid
        and player.id not in slot.barred and player.id not in slot.others
        and clubs[player.team] < CLUB_LIMIT
    ]
    points = week.scored(pid)
    return Buy(
        id=pid, name=bought.web_name, points=points, budget=slot.budget,
        everyone=_chance(points, pool, week),
        likely=_chance(points, [p for p in pool
                                if week.p_start.get(p.id, 0.0) >= LIKELY_START], week))


def _chance(points: int, pool: Sequence[Player], week: Week) -> Chance:
    if not pool or not week.points:
        return Chance(n=len(pool))
    theirs = [week.scored(player.id) for player in pool]
    worse = sum(1.0 if t < points else 0.5 if t == points else 0.0 for t in theirs)
    return Chance(n=len(theirs), worse=worse / len(theirs), mean=sum(theirs) / len(theirs))


def judge_made(before: frozenset[int], after: frozenset[int], *, bank_after: int,
               week: Week) -> tuple[Buy, ...]:
    """Each bought player's money is his price plus the bank left after all
    the week's moves: what his place could have cost with the others made."""
    return tuple(
        judge(pid, Slot(budget=week.players[pid].now_cost + bank_after,
                        others=after - {pid}, barred=before), week)
        for pid in sorted(after - before))


def predicted_gain(ins: Iterable[int], outs: Iterable[int], ep: Mapping[int, Sequence[float]],
                   rounds: int) -> float | None:
    """Predicted points of `ins` less `outs` over the first `rounds` of the
    window, None when one of them has no prediction."""
    ins, outs = list(ins), list(outs)
    if any(pid not in ep for pid in [*ins, *outs]):
        return None
    return round(sum(sum(ep[pid][:rounds]) for pid in ins)
                 - sum(sum(ep[pid][:rounds]) for pid in outs), 3)


# ------------------------------------------------------------- shares


@dataclass(frozen=True)
class Unit:
    share: float
    player: int
    gw: int


def estimate(units: Sequence[Unit]) -> ShareEstimate | None:
    if not units:
        return None
    mean = _mean(units)
    return _interval(mean, units, [(u.share - mean) / len(units) for u in units])


def difference(made: Sequence[Unit], rest: Sequence[Unit]) -> ShareEstimate | None:
    if not made or not rest:
        return None
    first, second = _mean(made), _mean(rest)
    influence = [(u.share - first) / len(made) for u in made]
    influence += [-(u.share - second) / len(rest) for u in rest]
    return _interval(first - second, [*made, *rest], influence)


def _mean(units: Sequence[Unit]) -> float:
    return sum(u.share for u in units) / len(units)


def _interval(value: float, units: Sequence[Unit], influence: Sequence[float]) -> ShareEstimate:
    """Variance clustered by bought player and by gameweek at once: the same
    player bought or weighed in two weeks is scored on overlapping rounds,
    and moves of one week share theirs. Never below either clustering alone."""

    def variance(key: Callable[[Unit], object]) -> tuple[float, int]:
        sums: dict[object, float] = {}
        for unit, part in zip(units, influence):
            sums[key(unit)] = sums.get(key(unit), 0.0) + part
        groups = len(sums)
        scale = groups / (groups - 1) if groups > 1 else 0.0
        return scale * sum(s * s for s in sums.values()), groups

    by_player, players = variance(lambda u: u.player)
    by_week, weeks = variance(lambda u: u.gw)
    both, _ = variance(lambda u: (u.player, u.gw))
    low = high = None
    if min(players, weeks) > 1:
        spread = max(by_player, by_week, by_player + by_week - both)
        margin = _t95(min(players, weeks) - 1) * math.sqrt(spread)
        low, high = value - margin, value + margin
    return ShareEstimate(n=len(units), players=players, gameweeks=weeks, mean=value,
                         low=low, high=high)


def _t95(df: int) -> float:
    return _T95[df - 1] if df <= len(_T95) else _Z95


def season_shares(made: Sequence[MadeMoves],
                  weighed: Sequence[WeighedMoves]) -> tuple[SeasonShares, ...]:
    """Mean shares over the weeks outside a wildcard or free hit. A player
    weighed for several sales in one week counts once, at his best rank."""

    def units(blocks: Iterable[tuple[int, Iterable[Buy]]], name: str) -> list[Unit]:
        found = []
        for gw, buys in blocks:
            seen: set[int] = set()
            for buy in buys:
                worse = getattr(buy, name).worse
                if buy.id in seen or worse is None:
                    continue
                seen.add(buy.id)
                found.append(Unit(worse, buy.id, gw))
        return found

    ordinary = [m for m in made if m.chip not in TRANSFER_CHIPS]
    rows = []
    for name in ("everyone", "likely"):
        for complete_only in (True, False):
            ours = units(((m.gw, m.buys) for m in ordinary
                          if m.complete or not complete_only), name)
            lists = [w for w in weighed if w.complete or not complete_only]
            rest = units(((w.gw, [m.buy for m in w.moves]) for w in lists), name)
            again = {w.gw for w in lists if w.source == RECOMPUTED}
            rows.append(SeasonShares(
                alternatives=name, complete_only=complete_only, made=estimate(ours),
                not_made=estimate(rest), difference=difference(ours, rest),
                recomputed=sum(1 for unit in rest if unit.gw in again)))
    return tuple(rows)


def within_week(made: Sequence[MadeMoves],
                weighed: Sequence[WeighedMoves]) -> tuple[WithinWeek, ...]:
    best = {w.gw: w.moves[0].buy.likely.worse for w in weighed if w.moves}
    rows = []
    for complete_only in (True, False):
        gaps = []
        for moves in made:
            if moves.chip in TRANSFER_CHIPS or (complete_only and not moves.complete):
                continue
            ours, other = _mean_worse(moves.buys, "likely"), best.get(moves.gw)
            if ours is not None and other is not None:
                gaps.append(ours - other)
        if not gaps:
            continue
        mean, low, high = sum(gaps) / len(gaps), None, None
        if len(gaps) > 1:
            margin = _t95(len(gaps) - 1) * statistics.stdev(gaps) / math.sqrt(len(gaps))
            low, high = mean - margin, mean + margin
        rows.append(WithinWeek(complete_only=complete_only, gameweeks=len(gaps), mean=mean,
                               low=low, high=high))
    return tuple(rows)


def verdict(shares: Sequence[SeasonShares]) -> str:
    """How the players bought compare with a random likely starter: complete
    windows only, an interval that excludes 50%, and enough players and
    gameweeks for the interval to mean anything."""
    found = next((s.made for s in shares if s.complete_only and s.alternatives == "likely"),
                 None)
    if (found is None or found.low is None or found.high is None
            or min(found.players, found.gameweeks) < MIN_CLUSTERS):
        return CANNOT_TELL
    if found.low > CHANCE:
        return BETTER
    return WORSE if found.high < CHANCE else CANNOT_TELL


def build_payoff(match_round: int, made: Sequence[MadeMoves],
                 weighed: Sequence[WeighedMoves]) -> TransferPayoff:
    shares = season_shares(made, weighed)
    return TransferPayoff(round=match_round, made=tuple(made), weighed=tuple(weighed),
                          shares=shares, within_week=within_week(made, weighed),
                          verdict=verdict(shares))


# -------------------------------------------------------------- table


def payoff_lines(payoff: TransferPayoff) -> list[str]:
    lines = [
        "transfers (bought less sold points over the window; worse = share of affordable "
        "random swaps that did worse, all players / likely starters; 50% is chance):"]
    weighed = {w.gw: w for w in payoff.weighed}
    made = {m.gw: m for m in payoff.made}
    for gw in sorted(weighed.keys() | made.keys()):
        if gw in made:
            lines.append(_made_line(made[gw]))
        if gw in weighed and weighed[gw].moves:
            lines.append(_weighed_line(weighed[gw]))
    lines += _total_lines(payoff.made)
    lines += [_share_line(s) for s in payoff.shares if s.made or s.not_made]
    if payoff.within_week:
        lines.append(_within_week_line(payoff.within_week))
    lines.append(_verdict_line(payoff.verdict))
    return lines


def _verdict_line(found: str) -> str:
    if found == CANNOT_TELL:
        return ("verdict: the moves made are NOT told apart from chance (needs "
                f"{MIN_CLUSTERS}+ bought players, {MIN_CLUSTERS}+ gameweeks and an interval "
                "without 50% on complete windows against likely starters); a few moves prove "
                "nothing")
    return (f"verdict: the players bought did {found} than a random likely starter (complete "
            "windows, 95% interval without 50%); this does not say we choose well among the "
            "model's moves")


def _signed(value: float | None, digits: int = 1) -> str:
    return "n/a" if value is None else f"{value:+.{digits}f}"


def _percent(value: float | None) -> str:
    return "n/a" if value is None else f"{100 * value:.0f}%"


def _mean_worse(buys: Sequence[Buy], name: str) -> float | None:
    found = [getattr(buy, name).worse for buy in buys]
    known = [value for value in found if value is not None]
    return sum(known) / len(known) if known else None


def _worse(buys: Sequence[Buy]) -> str:
    return f"worse {_percent(_mean_worse(buys, 'everyone'))} / {_percent(_mean_worse(buys, 'likely'))}"


def _made_line(moves: MadeMoves) -> str:
    chip = f" [{moves.chip}]" if moves.chip else ""
    hit = f" less hit {moves.hit_cost} = {moves.net:+d}" if moves.hit_cost else ""
    return (f"  GW{moves.gw} made{chip} {len(moves.rounds)}/{moves.window}: "
            f"{', '.join(moves.out_names)} → {', '.join(buy.name for buy in moves.buys)} | "
            f"pred {_signed(moves.predicted)}, real {moves.realised:+d}{hit} | "
            f"{_worse(moves.buys)}")


def _weighed_line(weighed: WeighedMoves) -> str:
    moves = weighed.moves
    known = [m.predicted for m in moves if m.predicted is not None]
    best = moves[0]
    return (f"  GW{weighed.gw} not made [{weighed.source}] {len(weighed.rounds)}/"
            f"{weighed.window}: {len(moves)} moves | mean pred "
            f"{_signed(sum(known) / len(known) if known else None)}, real "
            f"{_signed(sum(m.realised for m in moves) / len(moves))} | "
            f"{_worse([m.buy for m in moves])} | top: {best.out_name} → {best.buy.name} "
            f"real {best.realised:+d}")


def _total_lines(made: Sequence[MadeMoves]) -> list[str]:
    groups = (
        ("season, without wildcard and free hit",
         [m for m in made if m.chip not in TRANSFER_CHIPS]),
        ("season, wildcard and free hit", [m for m in made if m.chip in TRANSFER_CHIPS]),
    )
    lines = []
    for label, moves in groups:
        if not moves:
            continue
        known = [m for m in moves if m.predicted is not None]
        against = "pred n/a" if not known else (
            f"pred {_signed(sum(m.predicted for m in known))} against real "
            f"{sum(m.realised for m in known):+d}"
            + (f" in the {len(known)} with a prediction" if len(known) < len(moves) else ""))
        still_open = sum(1 for m in moves if not m.complete)
        lines.append(
            f"  {label}: {sum(len(m.buys) for m in moves)} buys in {len(moves)} gameweeks "
            f"({still_open} still open) | real {sum(m.net for m in moves):+d} after hits of "
            f"{sum(m.hit_cost for m in moves)} | {against}")
    return lines


def _share_line(shares: SeasonShares) -> str:
    against = "likely starters" if shares.alternatives == "likely" else "all players"
    windows = ("complete windows" if shares.complete_only
               else "all windows so far (not used for the verdict)")

    def cell(found: ShareEstimate | None, recomputed: int = 0) -> str:
        if found is None:
            return "none"
        text = f"{100 * found.mean:.0f}%"
        if found.low is not None and found.high is not None:
            # A share cannot leave 0-100%, though its symmetric interval can.
            text += f" [{100 * max(0.0, found.low):.0f} to {100 * min(1.0, found.high):.0f}]"
        again = f"{recomputed} recomputed, " if recomputed else ""
        return f"{text} (n {found.n}, {again}{found.players} players, {found.gameweeks} gameweeks)"

    apart = "none" if shares.difference is None else _points(shares.difference)
    return (f"  worse, {against}, {windows}: made {cell(shares.made)} | not made "
            f"{cell(shares.not_made, shares.recomputed)} | difference, weeks mixed {apart}")


def _points(found: ShareEstimate | WithinWeek) -> str:
    text = f"{100 * found.mean:+.0f} points"
    if found.low is None or found.high is None:
        return text
    return f"{text} [{100 * found.low:+.0f} to {100 * found.high:+.0f}]"


def _within_week_line(rows: Sequence[WithinWeek]) -> str:
    cells = [f"{'complete windows' if row.complete_only else 'all windows so far'} "
             f"{_points(row)} ({row.gameweeks} gameweeks)" for row in rows]
    return ("  same week, worse of the buys less worse of the best move not made, likely "
            f"starters (not used for the verdict): {' | '.join(cells)}")
