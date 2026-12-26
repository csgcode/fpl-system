"""Reads what the transfer payoff block needs (fpl/payoff.py) from files on
disk: no network, nothing written.

| What | Where from |
|---|---|
| transfers made | id-level difference between the account's picks snapshots of consecutive events; after a free hit the squad owned before it |
| points | each round's final event-live snapshot |
| prices, status, clubs | the gameweek's own bootstrap, saved before its deadline |
| bank left, hits | the picks snapshot's event totals |
| predictions, start chances | the gameweek's decision record |
| moves weighed | the `legal single moves` list `objective` printed, pasted in squad-proposal.md; recomputed when a proposal holds none |

A missing file costs the affected gameweek a warning, never the calibration.
"""

from __future__ import annotations

import json
import re
import subprocess
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path

from fpl.calibrate import PlayerPrediction
from fpl.models import EventLive, EventPicks, Player, Position
from fpl.objective import Row, View, legal_singles, team_value_market
from fpl.payoff import (
    FREE_HIT,
    RECOMPUTED,
    RECORDED,
    TRANSFER_CHIPS,
    WEIGHED_TOP,
    WINDOW,
    MadeMoves,
    Slot,
    TransferPayoff,
    Week,
    WeighedMove,
    WeighedMoves,
    build_payoff,
    judge,
    judge_made,
    predicted_gain,
)
from fpl.service import load_cached_bootstrap
from fpl.squad_base import latest_final, squad_base
from fpl.state import MAX_GW, DecisionState, parse_state
from fpl.store import SnapshotStore

PROPOSAL_FILENAME = "squad-proposal.md"
_LIST_HEADER = "legal single moves:"
_LISTED = re.compile(r"^\s*(\d+) \| (.+?) → (.+?) \| (.+)$")
_BANK = re.compile(r"^bank (-?\d+\.\d)$")
_GAIN = re.compile(r"^(?:adj )?([+-]\d+\.\d+)(?: / [+-]\d+\.\d+)?$")
_UNREADABLE = (ValueError, OSError, KeyError, subprocess.CalledProcessError)


# --------------------------------------------- the proposal's own list


@dataclass(frozen=True)
class ListedMove:
    """One row of the printed list, by name as printed. `bank` is what the
    move would leave, in tenths; `gain` the gain it was judged on."""

    rank: int
    out: str
    into: str
    gain: float
    bank: int


def listed_moves(text: str) -> tuple[ListedMove, ...] | None:
    """The first `legal single moves` list of a proposal, None when it has
    none. Evidence lines between the rows are skipped; the first line that
    is neither ends the list."""
    lines = iter(text.splitlines())
    if not any(line.startswith(_LIST_HEADER) for line in lines):
        return None
    moves = []
    for line in lines:
        match = _LISTED.match(line)
        if match is None:
            if line.startswith("    "):
                continue
            break
        cells = [cell.strip() for cell in match.group(4).split(" | ")]
        gains = [cell for cell in cells if cell.startswith("adj ")] or cells
        gain = _GAIN.match(gains[0])
        bank = next((found for cell in cells if (found := _BANK.match(cell))), None)
        if gain is None or bank is None:
            raise ValueError(f"unreadable row in the list of single moves: {line.strip()[:80]}")
        moves.append(ListedMove(int(match.group(1)), match.group(2), match.group(3),
                                float(gain.group(1)), round(float(bank.group(1)) * 10)))
    return tuple(moves)


# -------------------------------------------------------- season files


@dataclass(frozen=True)
class Squad:
    """The 15 fielded in an event. `from_final` marks a squad read from
    final.md because the picks snapshot is missing."""

    ids: frozenset[int]
    chip: str | None
    bank: int | None
    transfers: int | None
    hit_cost: int
    from_final: bool = False


@dataclass(frozen=True)
class Candidate:
    rank: int
    out: int
    into: int
    gain: float
    bank: int


Predictions = Callable[[int], Sequence[PlayerPrediction]]


@dataclass
class PayoffReader:
    """`predictions` returns a gameweek's decision record."""

    store: SnapshotStore
    decisions_root: Path
    team_id: int
    predictions: Predictions
    warnings: list[str] = field(default_factory=list)

    def build(self, match_round: int, live: EventLive) -> TransferPayoff:
        """The block for every gameweek up to `match_round`, whose own stats
        are `live`. No later round is read."""
        points = self._points(match_round, live)
        squads = {m: squad for m in range(1, match_round + 1)
                  if (squad := self._squad(m)) is not None}
        made: list[MadeMoves] = []
        weighed: list[WeighedMoves] = []
        owned = squads.get(1)
        for gw in range(2, match_round + 1):
            before, squad = owned, squads.get(gw)
            if squad is None or squad.chip != FREE_HIT:
                owned = squad
            if before is None and squad is not None:
                before = self._undone(gw, squad)
            if before is None or squad is None:
                self._warn(f"gw{gw}: no squad on record before or after its transfers — left "
                           "out of the transfers block")
                continue
            if not self._agrees(gw, before, squad):
                continue
            try:
                self._gameweek(gw, before.ids, squad, points, made, weighed)
            except _UNREADABLE as exc:
                self._warn(f"gw{gw}: left out of the transfers block ({_first_line(exc)})")
        return build_payoff(match_round, made, weighed)

    def _warn(self, text: str) -> None:
        self.warnings.append(text)

    def _points(self, match_round: int, live: EventLive) -> dict[int, dict[int, int]]:
        found = {}
        for round_ in range(2, match_round):
            name = f"event-live-e{round_}"
            if not self.store.is_final(round_ + 1, name):
                self._warn(f"round {round_}: no final {name} under gw{round_ + 1} — its points "
                           "are missing from the transfers block")
                continue
            try:
                live_then = EventLive.model_validate(self.store.load(round_ + 1, name))
            except _UNREADABLE as exc:
                self._warn(f"round {round_}: {name} under gw{round_ + 1} is unreadable "
                           f"({_first_line(exc)}) — its points are missing from the transfers "
                           "block")
                continue
            found[round_] = _points_by_id(live_then)
        found[match_round] = _points_by_id(live)
        return found

    def _squad(self, event: int) -> Squad | None:
        snapshot = self.account(event)
        if snapshot is not None:
            totals = snapshot.entry_history
            return Squad(
                ids=frozenset(pick.element for pick in snapshot.picks),
                chip=snapshot.active_chip,
                bank=totals.bank if totals else None,
                transfers=totals.event_transfers if totals else None,
                hit_cost=(totals.event_transfers_cost or 0) if totals else 0)
        state = self._state(event)
        if state is None or state.picks is None:
            return None
        self._warn(f"event {event}: no picks snapshot — squad read from final.md")
        return Squad(ids=state.picks.ids(), chip=state.chip, bank=round(state.bank * 10),
                     transfers=None, hit_cost=0, from_final=True)

    def account(self, event: int) -> EventPicks | None:
        name = f"picks-{self.team_id}-e{event}"
        for gw in (event + 1, event):
            if gw <= MAX_GW and self.store.exists(gw, name):
                try:
                    return EventPicks.model_validate(self.store.load(gw, name))
                except ValueError as exc:
                    self._warn(f"{name} under gw{gw} is unreadable ({_first_line(exc)})")
        return None

    def _state(self, gw: int) -> DecisionState | None:
        path = self.decisions_root / f"gw{gw}" / "final.md"
        try:
            return parse_state(path.read_text(encoding="utf-8"), expected_gw=gw)
        except (OSError, ValueError):
            return None

    def _undone(self, gw: int, squad: Squad) -> Squad | None:
        """The squad before the gameweek's transfers, from undoing the ones
        in its plan.json, when they are exactly the transfers FPL counted."""
        path = self.decisions_root / f"gw{gw}" / "plan.json"
        try:
            moves = json.loads(path.read_text(encoding="utf-8"))["transfers"]
            outs = {int(move["out"]["id"]) for move in moves}
            ins = {int(move["in"]["id"]) for move in moves}
        except (OSError, ValueError, KeyError, TypeError):
            return None
        if len(moves) != squad.transfers or not ins <= squad.ids or outs & squad.ids:
            return None
        self._warn(f"gw{gw}: no squad on record for the event before — worked out from "
                   f"{path.name}")
        return Squad(ids=(squad.ids - ins) | outs, chip=None, bank=None, transfers=None,
                     hit_cost=0)

    def _agrees(self, gw: int, before: Squad, squad: Squad) -> bool:
        """FPL's own count of the transfers against the difference of the two
        squads. A chip's transfers are not counted by FPL."""
        moves = len(squad.ids - before.ids)
        if squad.chip in TRANSFER_CHIPS or squad.transfers in (None, moves):
            return True
        text = f"gw{gw}: {moves} players changed but FPL counts {squad.transfers} transfers"
        if before.from_final or squad.from_final:
            self._warn(f"{text}, and one squad comes from final.md — left out of the "
                       "transfers block")
            return False
        self._warn(text)
        return True

    # ------------------------------------------------------ one gameweek

    def _gameweek(self, gw: int, before: frozenset[int], squad: Squad,
                  points: Mapping[int, Mapping[int, int]], made: list[MadeMoves],
                  weighed: list[WeighedMoves]) -> None:
        players = load_cached_bootstrap(self.store, gw).player_by_id()
        record = self._record(gw)
        window = 1 if squad.chip == FREE_HIT else min(WINDOW, MAX_GW - gw + 1)
        rounds = tuple(r for r in range(gw, gw + window) if r in points)
        week = Week(players, {p.id: p.p_start for p in record},
                    {r: points[r] for r in rounds})
        ep = {p.id: p.ep_gw for p in record}
        # Predicted over the rounds that have results, whichever those are.
        ep = {pid: tuple(values[r - gw] if r - gw < len(values) else 0.0 for r in rounds)
              for pid, values in ep.items()}
        outs, ins = sorted(before - squad.ids), sorted(squad.ids - before)
        if ins:
            if unpredicted := [pid for pid in [*outs, *ins] if record and pid not in ep]:
                named = ", ".join(players[pid].web_name for pid in unpredicted)
                self._warn(f"gw{gw}: no prediction on record for {named} — the predicted gain "
                           "of its transfers is not known")
            if squad.bank is None:
                raise ValueError("the bank after the transfers is not on record")
            buys = judge_made(before, squad.ids, bank_after=squad.bank, week=week)
            made.append(MadeMoves(
                gw=gw, chip=squad.chip if squad.chip in TRANSFER_CHIPS else None,
                window=window, rounds=rounds, out=tuple(outs),
                out_names=tuple(players[pid].web_name for pid in outs), buys=buys,
                realised=sum(b.points for b in buys) - sum(map(week.scored, outs)),
                hit_cost=squad.hit_cost,
                predicted=predicted_gain(ins, outs, ep, len(rounds))))
        if squad.chip in TRANSFER_CHIPS:
            return
        source, candidates = self._candidates(gw, before, players, record)
        moves = []
        for found in candidates:
            if found.gain <= 0 or found.into in ins:
                continue
            slot = Slot(budget=players[found.into].now_cost + found.bank,
                        others=before - {found.out}, barred=before)
            buy = judge(found.into, slot, week)
            moves.append(WeighedMove(
                rank=found.rank, out=found.out, out_name=players[found.out].web_name, buy=buy,
                gain=found.gain, realised=buy.points - week.scored(found.out),
                predicted=predicted_gain([found.into], [found.out], ep, len(rounds))))
        weighed.append(WeighedMoves(gw=gw, source=source, window=window, rounds=rounds,
                                    moves=tuple(moves)))

    def _record(self, gw: int) -> Sequence[PlayerPrediction]:
        try:
            return self.predictions(gw)
        except _UNREADABLE as exc:
            self._warn(f"gw{gw}: no predictions on record ({_first_line(exc)}) — predicted "
                       "gain and likely starters not read")
            return ()

    def _candidates(self, gw: int, before: frozenset[int], players: Mapping[int, Player],
                    record: Sequence[PlayerPrediction]) -> tuple[str, list[Candidate]]:
        path = self.decisions_root / f"gw{gw}" / PROPOSAL_FILENAME
        listed = listed_moves(path.read_text(encoding="utf-8")) if path.is_file() else None
        if listed is not None:
            return RECORDED, self._resolve(gw, listed[:WEIGHED_TOP], before, players)
        if not record:
            return RECOMPUTED, []
        return RECOMPUTED, self._recompute(gw, before, players, record)

    def _resolve(self, gw: int, listed: Iterable[ListedMove], before: frozenset[int],
                 players: Mapping[int, Player]) -> list[Candidate]:
        found = []
        for move in listed:
            outs = [pid for pid in before if players[pid].web_name == move.out]
            ins = [p.id for p in players.values() if p.web_name == move.into
                   and p.id not in before and outs
                   and p.element_type is players[outs[0]].element_type]
            if len(outs) != 1 or len(ins) != 1:
                self._warn(f"gw{gw}: weighed move {move.out} → {move.into} names "
                           f"{len(outs)} owned and {len(ins)} other players — skipped")
                continue
            found.append(Candidate(move.rank, outs[0], ins[0], move.gain, move.bank))
        return found

    def _recompute(self, gw: int, before: frozenset[int], players: Mapping[int, Player],
                   record: Sequence[PlayerPrediction]) -> list[Candidate]:
        state = squad_base(latest_final(gw, self.decisions_root)).state
        view = _view(record, players, before)
        market = team_value_market(
            sorted(before), view, team_value=round(state.team_value * 10),
            bank=round(state.bank * 10), free_transfers=state.free_transfers_banked)
        singles = legal_singles(sorted(before), market, view, view)[:WEIGHED_TOP]
        return [Candidate(rank, s.move.out, s.move.into, s.blend, s.bank_after)
                for rank, s in enumerate(singles, start=1)]


def _view(record: Iterable[PlayerPrediction], players: Mapping[int, Player],
          squad: Iterable[int]) -> View:
    """The predictions as `objective` reads them; an owned player without one
    counts as scoring nothing."""

    def row(pid: int, ep: tuple[float, ...], p_start: float) -> Row:
        player = players[pid]
        return Row(id=pid, name=player.web_name, position=Position(player.element_type),
                   club=player.team, price=player.now_cost, status=player.status.value,
                   ep_gw=ep, p_start0=p_start, uncertainty="", defcon_share=0.0)

    rows = {pid: row(pid, (), 0.0) for pid in squad}
    rows |= {p.id: row(p.id, p.ep_gw, p.p_start) for p in record if p.id in players}
    return rows


def _points_by_id(live: EventLive) -> dict[int, int]:
    return {pid: stats.total_points for pid, stats in live.by_id().items()}


def _first_line(exc: BaseException) -> str:
    return str(exc).splitlines()[0] if str(exc) else type(exc).__name__
