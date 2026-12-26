"""Club kickoff dates over the EP window and the player analyst's dated
availability rule: "Expected back D" / "Suspended until D" rules a player out
of every gameweek whose fixtures all kick off before D. Also the days between
a club's consecutive kickoffs.

Dates are UTC calendar dates. Premier League kickoffs end by about 20:00 UTC,
so the UTC date is the London date the FPL news line uses."""

from __future__ import annotations

import re
from collections.abc import Iterable, Mapping
from datetime import date, datetime
from typing import Final

from fpl.models import Fixture

UNREADABLE: Final = "?"
"""A return phrase is present but its date cannot be read."""
STALE: Final = "stale"
"""The return date is before the gameweek deadline, yet the news still stands."""
SAME_DAY: Final = "="
"""Suffix on gameweek N: an injured player is expected back on the day of the
club's last kickoff of that gameweek, too late to start it."""

_PHRASE = re.compile(r"\b(?:Expected back|Suspended until)\b")
_INJURY = re.compile(r"\bExpected back\b")
_DATED = re.compile(
    r"\b(?:Expected back|Suspended until) (\d{1,2}) ([A-Z][a-z]{2})[a-z]*\.?"
)
_MONTHS = {name: i for i, name in enumerate(
    ("Jan", "Feb", "Mar", "Apr", "May", "Jun",
     "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"), start=1)}

ClubKickoffs = Mapping[int, tuple[date, ...]]


def club_kickoffs(
    fixtures: Iterable[Fixture], window: range
) -> dict[int, dict[int, tuple[date, ...]]]:
    """team id → gameweek → kickoff dates in order. A gameweek with no
    fixture for the club is absent; unscheduled fixtures are skipped."""
    found: dict[int, dict[int, list[date]]] = {}
    for f in fixtures:
        if f.event is None or f.event not in window or f.kickoff_time is None:
            continue
        for team in (f.team_h, f.team_a):
            found.setdefault(team, {}).setdefault(f.event, []).append(f.kickoff_time.date())
    return {team: {gw: tuple(sorted(dates)) for gw, dates in sorted(by_gw.items())}
            for team, by_gw in found.items()}


def return_date(news: str, reference: date) -> date | str | None:
    """The D of a dated return phrase, UNREADABLE when the phrase has no
    readable date, None when there is no phrase. The news omits the year: D
    is the matching date nearest `reference` (when the news was added)."""
    if not _PHRASE.search(news):
        return None
    match = _DATED.search(news)
    if match is None or match[2] not in _MONTHS:
        return UNREADABLE
    month, day = _MONTHS[match[2]], int(match[1])
    candidates = []
    for year in (reference.year - 1, reference.year, reference.year + 1):
        try:
            candidates.append(date(year, month, day))
        except ValueError:
            continue
    if not candidates:
        return UNREADABLE
    return min(candidates, key=lambda c: abs(c - reference))


def back_reading(
    news: str,
    news_added: datetime | None,
    deadline: datetime | None,
    club: ClubKickoffs,
    window: range,
) -> str | None:
    """The `back_gw` column the player analyst reads: None without a dated
    return phrase, UNREADABLE, STALE when D is before the deadline, else
    `back_gw`, with one stricter reading for gameweek N: an injured player
    ("Expected back D") does not start a match on day D, so only a gameweek-N
    kickoff after D counts as back in time (`N=` when there is none, `N*` when
    he misses the first fixture of a double). A suspension that ends on D does
    not cover a match on D. The news year is read relative to when it was
    added, or to the deadline when that is unknown."""
    added = news_added or deadline
    back = return_date(news, added.date()) if added else None
    if back is None or isinstance(back, str):
        return back
    if deadline is not None and back < deadline.date():
        return STALE
    first = window[0]
    if _INJURY.search(news) and back in club.get(first, ()):
        plays_later = any(d > back for d in club[first])
        return f"{first}{'*' if plays_later else SAME_DAY}"
    return back_gw(club, window, back)


def back_gw(club: ClubKickoffs, window: range, back: date) -> str:
    """The first window gameweek with a club kickoff on or after `back`;
    every earlier window gameweek is ruled out. `N*` marks a double gameweek
    with a fixture before `back`; `>M` rules out the whole window."""
    for gw in window:
        dates = club.get(gw, ())
        if any(d >= back for d in dates):
            return f"{gw}*" if any(d < back for d in dates) else str(gw)
    return f">{window[-1]}"


def rest_days(club: ClubKickoffs, window: range) -> dict[int, tuple[int | None, ...]]:
    """Per window gameweek, the calendar days from the club's previous kickoff
    to each of its kickoffs: empty for a blank gameweek, None for the club's
    first match of the season. `club` holds the whole season's kickoffs, so
    the count crosses blank gameweeks and follows rescheduled matches."""
    dates = sorted(d for by_gw in club.values() for d in by_gw)
    previous: dict[date, date | None] = dict(zip(dates, [None, *dates], strict=False))
    result: dict[int, tuple[int | None, ...]] = {}
    for gw in window:
        gaps: list[int | None] = []
        for day in club.get(gw, ()):
            before = previous[day]
            gaps.append(None if before is None else (day - before).days)
        result[gw] = tuple(gaps)
    return result
