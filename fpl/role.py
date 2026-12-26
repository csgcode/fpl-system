"""The `role` reading: how often a player started in his club's last three
matches against the matches before them, and a flag when last week's start
chance does not agree with that change (docs/ep-model.md §10).

It is a question put to the player analyst. The flag carries no number, and
nothing that computes or ranks expected points may import this module."""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from typing import Final, NamedTuple

from fpl.ep import PlayerInput
from fpl.models import Fixture, MatchRecord

RECENT_MATCHES: Final = 3
MIN_EARLIER_MATCHES: Final = 4
RISE_MAX_EARLIER_PCT: Final = 40
DIP_MIN_EARLIER_PCT: Final = 80
DIP_MAX_RECENT_STARTS: Final = 1
AGREES_FROM: Final = 0.70
"""A start chance below this disagrees with a rise; one at or above it with a dip."""

RISE: Final = "rise"
DIP: Final = "dip"


class ClubMatch(NamedTuple):
    fixture: int
    opponent: int


class RoleReading(NamedTuple):
    role: str
    flag: str


NO_READING: Final = RoleReading("", "")


def club_matches(fixtures: Iterable[Fixture], gw: int) -> dict[int, tuple[ClubMatch, ...]]:
    """team id → its played matches of rounds before `gw`, in kickoff order. A
    postponed match keeps a low fixture id, so the id only breaks ties."""
    played = sorted(
        (f for f in fixtures if f.finished and f.kickoff_time is not None
         and f.event is not None and f.event < gw),
        key=lambda f: (f.kickoff_time, f.id),
    )
    found: dict[int, list[ClubMatch]] = {}
    for f in played:
        found.setdefault(f.team_h, []).append(ClubMatch(f.id, f.team_a))
        found.setdefault(f.team_a, []).append(ClubMatch(f.id, f.team_h))
    return {team: tuple(matches) for team, matches in found.items()}


def has_reading(matches: Sequence[ClubMatch]) -> bool:
    return len(matches) >= RECENT_MATCHES + MIN_EARLIER_MATCHES


def role_reading(
    club: int, matches: Sequence[ClubMatch], history: Iterable[MatchRecord],
    last_chance: float | None,
) -> RoleReading:
    """`matches` are the player's present club's; `last_chance` is the start
    chance last week's inputs gave him for this gameweek, None without a row.
    A match he started for another club is not a start here, so a signing's
    earlier matches read as not started. Without a flag the reading is empty:
    the text is evidence for the flag, and a cell per player would crowd the
    analyst's view."""
    if not has_reading(matches):
        return NO_READING
    recent, earlier = matches[-RECENT_MATCHES:], matches[:-RECENT_MATCHES]
    minutes = {row.fixture: row.minutes for row in history
               if row.starts and row.opponent_team != club}
    recent_minutes = [minutes[m.fixture] for m in recent if m.fixture in minutes]
    starts, before = len(recent_minutes), sum(m.fixture in minutes for m in earlier)
    flag = _flag(starts, 100 * before / len(earlier), last_chance)
    if not flag:
        return NO_READING
    mean = f"{sum(recent_minutes) / starts:.0f}'" if starts else "-"
    return RoleReading(
        f"{starts}/{RECENT_MATCHES} · {before}/{len(earlier)} before · {mean}", flag)


def _flag(recent_starts: int, earlier_pct: float, last_chance: float | None) -> str:
    if last_chance is None:
        return ""
    if (recent_starts == RECENT_MATCHES and earlier_pct <= RISE_MAX_EARLIER_PCT
            and last_chance < AGREES_FROM):
        return RISE
    if (recent_starts <= DIP_MAX_RECENT_STARTS and earlier_pct >= DIP_MIN_EARLIER_PCT
            and last_chance >= AGREES_FROM):
        return DIP
    return ""


def chances_for_next(players: Iterable[PlayerInput]) -> Mapping[int, float]:
    """id → the start chance a gameweek's inputs give for the gameweek after."""
    return {row.id: row.p_start if row.p_start_gw is None else row.p_start_gw[1]
            for row in players}
