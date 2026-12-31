"""`fpl cup`: a report on our cup opponents for gameweek N, for the user only.

For each cup we are in it names the tie of gameweek N and compares the team
decided in final.md with the opponent's last known team. The API hides an
opponent's gameweek N picks until the deadline, so the comparison uses their
picks of round N-1, or of round N-2 when they played a free hit in N-1: the
squad goes back to what it was before that chip.

Nothing in the decision pipeline reads this: players are judged on underlying
performance, and the objective is expected points, whoever the opponent is.

Written to <cup root>/gw{N}/cup.json (data/cup/, git-ignored). Opponents
appear as entry ids; no manager or team name is stored or printed.
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from fpl.api import BASE_URL, FplApi
from fpl.models import Bootstrap
from fpl.polite import (
    ApiRefusedError,
    Network,
    NotFoundError,
    PoliteGateway,
    default_network,
    parse_response,
    require_git_ignored,
)
from fpl.state import XI_SIZE, DecisionState, parse_state
from fpl.store import SnapshotStore

FORM_ROUNDS = 5
NAMED_PLAYERS = 3
SYSTEM_LEAGUE = "s"
FREE_HIT = "freehit"


# --- responses: only the fields used -------------------------------------------


class _Inbound(BaseModel):
    # Unknown fields are dropped: manager and team names travel in them.
    model_config = ConfigDict(frozen=True, extra="ignore")


class _League(_Inbound):
    id: int
    name: str
    league_type: str
    cup_league: int | None = None

    def label(self) -> str:
        """Private league names are free text typed by other people."""
        return self.name if self.league_type == SYSTEM_LEAGUE else f"private league {self.id}"


class _Leagues(_Inbound):
    classic: tuple[_League, ...]


class _Entry(_Inbound):
    leagues: _Leagues


class _Match(_Inbound):
    event: int
    entry_1_entry: int | None
    entry_2_entry: int | None
    entry_1_points: int
    entry_2_points: int
    winner: int | None
    is_bye: bool
    knockout_name: str = ""


class _MatchPage(_Inbound):
    results: tuple[_Match, ...]


class _Round(_Inbound):
    event: int
    points: int
    overall_rank: int | None = None


class _ChipPlayed(_Inbound):
    name: str
    event: int


class _History(_Inbound):
    current: tuple[_Round, ...]
    chips: tuple[_ChipPlayed, ...]


class _Pick(_Inbound):
    element: int
    position: int = Field(ge=1, le=15)
    is_captain: bool


class _AutoSub(_Inbound):
    element_in: int
    element_out: int


class _Picks(_Inbound):
    picks: tuple[_Pick, ...] = Field(min_length=15, max_length=15)
    automatic_subs: tuple[_AutoSub, ...] = ()

    def squad(self) -> frozenset[int]:
        return frozenset(p.element for p in self.picks)

    def chosen_xi(self) -> frozenset[int]:
        """The XI before automatic substitutions, which the API folds into
        the positions."""
        xi = {p.element for p in self.picks if p.position <= XI_SIZE}
        for sub in self.automatic_subs:
            if sub.element_in in xi and sub.element_out not in xi:
                xi.remove(sub.element_in)
                xi.add(sub.element_out)
        return frozenset(xi)

    def captain(self) -> int | None:
        return next((p.element for p in self.picks if p.is_captain), None)


# --- the report --------------------------------------------------------------------


class _Own(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


class NamedPlayer(_Own):
    id: int
    name: str
    ep: float | None


class Form(_Own):
    """Rounds before the gameweek only."""

    average: float | None
    rounds: int
    overall_rank: int | None


class Opponent(_Own):
    entry: int
    form: Form
    chips_left: tuple[str, ...]
    chips_until: int | None
    team_round: int | None
    shared: int | None = None
    captain: NamedPlayer | None = None
    same_captain: bool | None = None
    they_start: tuple[NamedPlayer, ...] = ()
    we_start: tuple[NamedPlayer, ...] = ()


Status = Literal["tie", "bye", "out", "no tie listed"]


class CupLine(_Own):
    cup: str
    status: Status
    round_name: str = ""
    opponent: Opponent | None = None
    last_event: int | None = None
    last_score: tuple[int, int] | None = None


class CupReport(_Own):
    schema_version: Literal[1] = 1
    gw: int
    team_id: int
    captain: str
    form: Form
    cups: tuple[CupLine, ...]


@dataclass(frozen=True)
class OurTeam:
    team_id: int
    squad: frozenset[int]
    xi: frozenset[int]
    captain: int
    captain_name: str

    @classmethod
    def from_state(cls, state: DecisionState) -> OurTeam:
        if state.team_id is None:
            raise ValueError("final.md has no team_id: there is no account to look up cups for")
        if state.picks is None:
            raise ValueError("final.md has no picks: list to compare with")
        captain = state.picks.captain()
        return cls(state.team_id, state.picks.ids(),
                   frozenset(p.id for p in state.picks.picks if p.starts),
                   captain.id, captain.name)


class _Reader:
    """One report's API reads; an opponent met in two cups is read once."""

    def __init__(self, api: FplApi, gw: int, bootstrap: Bootstrap, ours: OurTeam,
                 ep: dict[int, float]) -> None:
        self._api, self._gw, self._ours, self._ep = api, gw, ours, ep
        self._names = {p.id: p.web_name for p in bootstrap.elements}
        self._chips = [c for c in bootstrap.chips if c.start_event <= gw <= c.stop_event]
        self._opponents: dict[int, Opponent] = {}

    def leagues(self) -> tuple[_League, ...]:
        fetched = self._api.entry(self._ours.team_id)
        return parse_response(_Entry, fetched.payload, fetched.url).leagues.classic

    def form(self, history: _History) -> Form:
        rounds = sorted((r for r in history.current if r.event < self._gw), key=lambda r: r.event)
        recent = [r.points for r in rounds[-FORM_ROUNDS:]]
        return Form(average=round(sum(recent) / len(recent), 1) if recent else None,
                    rounds=len(recent), overall_rank=rounds[-1].overall_rank if rounds else None)

    def history(self, entry: int) -> _History:
        fetched = self._api.entry_history(entry)
        return parse_response(_History, fetched.payload, fetched.url)

    def cup_line(self, league: _League) -> CupLine:
        us = self._ours.team_id
        fetched = self._api.cup_matches(league.cup_league, us)
        page = parse_response(_MatchPage, fetched.payload, fetched.url)
        matches = sorted((m for m in page.results
                          if m.event <= self._gw and us in (m.entry_1_entry, m.entry_2_entry)),
                         key=lambda m: m.event)
        label = league.label()
        played = [m for m in matches if m.event < self._gw and not m.is_bye and m.winner is not None]
        last = {"last_event": played[-1].event, "last_score": _score(played[-1], us)} if played else {}
        if not matches or matches[-1].event < self._gw:
            lost = bool(matches) and matches[-1].winner not in (None, us)
            return CupLine(cup=label, status="out" if lost else "no tie listed", **last)
        tie = matches[-1]
        rival = tie.entry_2_entry if tie.entry_1_entry == us else tie.entry_1_entry
        if tie.is_bye or rival is None:
            return CupLine(cup=label, status="bye", round_name=tie.knockout_name, **last)
        return CupLine(cup=label, status="tie", round_name=tie.knockout_name,
                       opponent=self.opponent(rival), **last)

    def opponent(self, entry: int) -> Opponent:
        if entry not in self._opponents:
            self._opponents[entry] = self._read_opponent(entry)
        return self._opponents[entry]

    def _read_opponent(self, entry: int) -> Opponent:
        history = self.history(entry)
        used = [c for c in history.chips if c.event < self._gw]
        left = [c for c in self._chips
                if not any(u.name == c.name and c.start_event <= u.event <= c.stop_event
                           for u in used)]
        base = {
            "entry": entry, "form": self.form(history),
            "chips_left": tuple(sorted(c.name for c in left)),
            "chips_until": min((c.stop_event for c in left), default=None),
        }
        free_hit = any(u.name == FREE_HIT and u.event == self._gw - 1 for u in used)
        team_round = self._gw - (2 if free_hit else 1)
        picks = self._picks(entry, team_round)
        if picks is None:
            return Opponent(**base, team_round=None)
        ours, theirs = self._ours, picks.chosen_xi()
        captain = picks.captain()
        return Opponent(
            **base, team_round=team_round, shared=len(picks.squad() & ours.squad),
            captain=None if captain is None else self._player(captain),
            same_captain=None if captain is None else captain == ours.captain,
            they_start=self._ranked(theirs - ours.xi), we_start=self._ranked(ours.xi - theirs))

    def _picks(self, entry: int, event: int) -> _Picks | None:
        if event < 1:
            return None
        try:
            fetched = self._api.event_picks(entry, event)
        except NotFoundError:
            return None
        return parse_response(_Picks, fetched.payload, fetched.url)

    def _player(self, element: int) -> NamedPlayer:
        return NamedPlayer(id=element, name=self._names.get(element, f"player {element}"),
                           ep=self._ep.get(element))

    def _ranked(self, elements: frozenset[int]) -> tuple[NamedPlayer, ...]:
        """Highest gameweek EP first; players our analysts did not score last."""
        return tuple(sorted((self._player(e) for e in elements),
                            key=lambda p: (p.ep is None, -(p.ep or 0.0), p.id)))


def _score(match: _Match, us: int) -> tuple[int, int]:
    points = (match.entry_1_points, match.entry_2_points)
    return points if match.entry_1_entry == us else (points[1], points[0])


def build(api: FplApi, gw: int, bootstrap: Bootstrap, ours: OurTeam,
          ep: dict[int, float]) -> CupReport:
    reader = _Reader(api, gw, bootstrap, ours, ep)
    leagues = [league for league in reader.leagues() if league.cup_league is not None]
    return CupReport(gw=gw, team_id=ours.team_id, captain=ours.captain_name,
                     form=reader.form(reader.history(ours.team_id)),
                     cups=tuple(reader.cup_line(league) for league in leagues))


def read_gameweek_ep(folder: Path) -> dict[int, float]:
    found: dict[int, float] = {}
    for path in sorted(folder.glob("players-*.json")):
        for row in json.loads(path.read_text(encoding="utf-8")):
            found[int(row["id"])] = float(row["ep_gw"][0])
    return found


# --- text -------------------------------------------------------------------------


def lines(report: CupReport) -> list[str]:
    ties = sum(c.status == "tie" for c in report.cups)
    out = [f"cup gw{report.gw}: {ties} {'tie' if ties == 1 else 'ties'}; we captain "
           f"{report.captain}, {_form_text(report.form)}; players with GW{report.gw} EP"]
    out += [f"{c.cup}: {_cup_text(c, report)}" for c in report.cups]
    if not report.cups:
        out.append("no cup has been drawn for any of our leagues")
    return out


def _cup_text(cup: CupLine, report: CupReport) -> str:
    last = (f" ({'lost' if cup.status == 'out' else 'won'} {cup.last_score[0]}-{cup.last_score[1]} "
            f"in GW{cup.last_event})" if cup.last_score else "")
    if cup.status == "out":
        return f"out{last}"
    if cup.status == "bye":
        return f"bye{last}"
    if cup.opponent is None:
        return f"no GW{report.gw} tie listed{last}"
    return f"v entry {cup.opponent.entry}: {_opponent_text(cup.opponent)}"


def _opponent_text(o: Opponent) -> str:
    chips = (f"chips to GW{o.chips_until}: {', '.join(o.chips_left)}" if o.chips_left
             else "no chips left")
    if o.team_round is None:
        return f"last team not available; {_form_text(o.form)}; {chips}"
    captain = "no captain" if o.captain is None else (
        f"same captain ({o.captain.name})" if o.same_captain else f"their captain {o.captain.name}")
    return "; ".join([
        f"{o.shared} of 15 shared (their GW{o.team_round} team)", captain,
        f"only they start {_names(o.they_start)}",
        f"only we start {_names(o.we_start)}",
        _form_text(o.form), chips])


def _names(players: tuple[NamedPlayer, ...]) -> str:
    if not players:
        return "nobody"
    shown = ", ".join(f"{p.name} {'n/a' if p.ep is None else format(p.ep, '.1f')}"
                      for p in players[:NAMED_PLAYERS])
    more = len(players) - NAMED_PLAYERS
    return f"{shown} +{more}" if more > 0 else shown


def _form_text(form: Form) -> str:
    if form.average is None:
        return "no rounds played"
    rank = f", rank {form.overall_rank:,}" if form.overall_rank is not None else ""
    return f"last {form.rounds} avg {form.average:.1f}{rank}"


# --- CLI ----------------------------------------------------------------------------


def add_arguments(p: argparse.ArgumentParser) -> None:
    p.add_argument("--from-final", type=Path,
                   help="default: decisions/gw{N}/final.md beside the --data-root folder")
    p.add_argument("--analysis-root", type=Path,
                   help="default: analysis/ beside the --data-root folder")
    p.add_argument("--cup-root", type=Path,
                   help="default: cup/ beside the --data-root folder; must be git-ignored")
    p.add_argument("--format", choices=("table", "json"), default="table")


def run(raw_root: Path, args: argparse.Namespace, network: Network | None = None) -> int:
    gw, base = args.gw, raw_root.parent
    root = args.cup_root or base / "cup"
    final = args.from_final or base / "decisions" / f"gw{gw}" / "final.md"
    if not final.is_file():
        raise ValueError(f"no final.md at {final}: the cup report runs after the decision")
    require_git_ignored(root)
    ours = OurTeam.from_state(parse_state(final.read_text(encoding="utf-8"), expected_gw=gw))
    bootstrap = Bootstrap.model_validate(SnapshotStore(raw_root).load(gw, "bootstrap"))
    ep = read_gameweek_ep((args.analysis_root or base / "analysis") / f"gw{gw}")
    network = network or default_network()
    polite = PoliteGateway(network)
    try:
        report = build(FplApi(polite), gw, bootstrap, ours, ep)
    except (ApiRefusedError, NotFoundError) as exc:
        print(f"error: cup report not written: {exc}", file=sys.stderr)
        return 1
    path = SnapshotStore(root, network.now).save(
        gw, "cup", report.model_dump(mode="json"), f"{BASE_URL}/entry/{ours.team_id}/")
    if args.format == "json":
        print(report.model_dump_json(indent=1))
    else:
        print("\n".join(lines(report)))
    print(f"{polite.stats.line()}; wrote {path}", file=sys.stderr)
    return 0
