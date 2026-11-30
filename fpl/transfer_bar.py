"""The free-transfer bar: the blend gain over the 6-GW horizon a free move
must reach, worked out per move (docs/ep-model.md §7, Gates).

bar(move) = BASE_BAR + the adjustments of every condition that holds for the
move. A condition is a named setting (its adjustment in EP6 points, its
thresholds) plus a reading that says whether it holds, with the evidence, or
that it cannot be read ("n/a"). Every condition is read for every move and
printed, so a condition whose adjustment is 0 is tracked without moving the
bar; setting a number switches it on. Adding a condition is a new setting
class beside these and an entry in DEFAULT_BAR; the gate code reads only
`TransferBar.of`.

Form readings come from the rounds before GW N only: match rows from the
season store (or the cached summaries), and actual-minus-predicted points from
the calibration ledgers. Transfers, ownership and price never enter a
condition.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING, ClassVar, Protocol

from fpl.models import MatchRecord, Position
from fpl.persistence import RETRO_ROOT, load_ledgers
from fpl.season_store import History

if TYPE_CHECKING:
    from fpl.objective import Move, Row

BASE_BAR = 1.5
# A free move also needs blend + prior-only ≥ this: earlier seasons block it
# only when their loss is bigger than this season's gain.
FREE_COMBINED_FLOOR = 0.0
FT_HELD_MIN = 3
FT_HELD_ADJUSTMENT = 0.0
FORM_ROUNDS = 3
MIN_MINUTES_PER_ROUND = 45
SOLD_OWN_FORM_RATIO = 0.6
SOLD_OWN_FORM_ADJUSTMENT = 0.0
SOLD_CLUB_FORM_XG_DIFF = -0.5
SOLD_CLUB_FORM_ADJUSTMENT = 0.0
SOLD_POINTS_FORM_ERROR = -1.0
SOLD_POINTS_FORM_ADJUSTMENT = 0.0
BOUGHT_FORM_RATIO = 1.5
BOUGHT_FORM_ADJUSTMENT = 0.0
BOUGHT_CLUB_FORM_XG_DIFF = 0.5
BOUGHT_CLUB_FORM_ADJUSTMENT = 0.0
BOUGHT_POINTS_FORM_ERROR = 1.0
BOUGHT_POINTS_FORM_ADJUSTMENT = 0.0
PLAYER_READINGS = "players"
CLUB_READINGS = "clubs"
LEDGER_READINGS = "ledgers"
MOVE_SCOPE = "move"
DEADLINE_SCOPE = "deadline"
_EPS = 1e-9


# --------------------------------------------------------------- readings


@dataclass(frozen=True)
class ClubMatch:
    """One finished match of a completed round, with each side's xG."""

    round: int
    home: int
    away: int
    xg_home: float
    xg_away: float


@dataclass(frozen=True)
class PlayerWindow:
    """A player's sums over rounds first..last (`rounds` of them)."""

    first: int
    last: int
    rounds: int
    minutes: int
    xgi: float
    dc: float


@dataclass(frozen=True)
class ClubWindow:
    """A club's matches in rounds first..last; `diff` is xG for − xG
    against per match."""

    first: int
    last: int
    matches: int
    xg_for: float
    xg_against: float

    @property
    def diff(self) -> float:
        return (self.xg_for - self.xg_against) / self.matches


@dataclass(frozen=True)
class PointsWindow:
    """A player's actual points minus predicted EP, per round, over rounds
    first..last."""

    first: int
    last: int
    error: float


@dataclass
class Form:
    """Readings of the rounds before GW `gw`. `clubs` is None when club
    readings were not loaded (the cached summaries hold only some players,
    so they cannot give a club's xG). `errors` maps a round that has a
    calibration ledger to each predicted player's actual − predicted points."""

    gw: int
    players: Mapping[int, Sequence[MatchRecord]]
    clubs: Sequence[ClubMatch] | None
    club_names: Mapping[int, str] = field(default_factory=dict)
    errors: Mapping[int, Mapping[int, float]] = field(default_factory=dict)

    @property
    def clubs_read(self) -> bool:
        return self.clubs is not None

    def _window(self, rounds: int) -> tuple[int, int, int]:
        first = max(1, self.gw - rounds)
        return first, self.gw - 1, self.gw - first

    def player(self, pid: int, rounds: int) -> PlayerWindow:
        first, last, count = self._window(rounds)
        played = [m for m in self.players.get(pid, ())
                  if m.round is not None and first <= m.round <= last]
        return PlayerWindow(
            first, last, count, sum(m.minutes for m in played),
            sum((m.expected_goals or 0.0) + (m.expected_assists or 0.0) for m in played),
            sum(m.defensive_contribution or 0.0 for m in played))

    def club(self, club: int, rounds: int) -> ClubWindow | None:
        if self.clubs is None:
            return None
        first, last, _ = self._window(rounds)
        xg_for = xg_against = 0.0
        matches = 0
        for game in self.clubs:
            if not first <= game.round <= last or club not in (game.home, game.away):
                continue
            own, other = ((game.xg_home, game.xg_away) if game.home == club
                          else (game.xg_away, game.xg_home))
            xg_for += own
            xg_against += other
            matches += 1
        return ClubWindow(first, last, matches, xg_for, xg_against) if matches else None

    def points(self, pid: int, rounds: int) -> PointsWindow | str:
        """The window's mean error, or why it cannot be read: a round with no
        ledger, or a round whose ledger holds no prediction for the player."""
        first, last, _ = self._window(rounds)
        errors = []
        for rnd in range(first, last + 1):
            if rnd not in self.errors:
                return f"no calibration ledger for GW{rnd}"
            if pid not in self.errors[rnd]:
                return f"no GW{rnd} prediction"
            errors.append(self.errors[rnd][pid])
        if not errors:
            return "no completed round"
        return PointsWindow(first, last, sum(errors) / len(errors))

    def club_name(self, club: int) -> str:
        return self.club_names.get(club, f"club {club}")


def ledger_errors(retro_root: Path, gw: int) -> dict[int, dict[int, float]]:
    """round → id → actual − predicted, from every calibration ledger before
    `gw`; empty when there is none."""
    if not retro_root.is_dir() or not any(retro_root.glob("gw*-calibration.json")):
        return {}
    return {report.round: {line.id: line.error for line in report.players}
            for report in load_ledgers(retro_root, gw)}


def load_form(history: History, gw: int, ids: Iterable[int], *,
              retro_root: Path = RETRO_ROOT) -> Form:
    """Every id's match rows of rounds < gw, every club's finished matches of
    those rounds when `history` reads the season store, and the calibration
    ledgers' errors."""
    players = history.matches_by_player(gw, ids)
    errors = ledger_errors(retro_root, gw)
    if history.source != "store":
        return Form(gw, players, None, errors=errors)
    with history.open() as reader:
        xg = reader.club_match_xg(gw)
        fixtures = {f.id: f for f in reader.fixtures(gw)}
        names = reader.clubs()
    clubs = [ClubMatch(fixtures[fid].event, fixtures[fid].team_h, fixtures[fid].team_a, h, a)
             for fid, (h, a) in sorted(xg.items())]
    return Form(gw, players, clubs, names, errors)


# ------------------------------------------------------------- conditions


@dataclass(frozen=True)
class MoveFacts:
    out: Row
    into: Row
    free_transfers: int
    form: Form | None


@dataclass(frozen=True)
class Reading:
    """`holds` is None when the condition cannot be read (n/a); `text` is
    the evidence, or why there is none; `values` the numbers it was judged
    on, as far as they could be read (the calibration ledger keeps them)."""

    holds: bool | None
    text: str
    values: Mapping[str, float] = field(default_factory=dict)


NOT_READ = Reading(None, "no form readings loaded")


class Condition(Protocol):
    """`reads`: the readings it needs ("" for none); `scope`: DEADLINE_SCOPE
    when its reading is the same for every move at a deadline."""

    code: ClassVar[str]
    reads: ClassVar[str]
    scope: ClassVar[str]
    adjustment: float

    def reading(self, facts: MoveFacts) -> Reading: ...


def _num(value: float) -> str:
    """One decimal, or two when the second is not zero: 1.0, 1.5, 0.25."""
    text = f"{value:.2f}"
    return text.removesuffix("0")


def _signed(value: float) -> str:
    if abs(value) < _EPS:
        return "0.0"
    return f"{'+' if value > 0 else '−'}{_num(abs(value))}"


@dataclass(frozen=True)
class FtHeld:
    """The free transfers held at this deadline reach `minimum`."""

    code: ClassVar[str] = "ft_held"
    reads: ClassVar[str] = ""
    scope: ClassVar[str] = DEADLINE_SCOPE
    adjustment: float = FT_HELD_ADJUSTMENT
    minimum: int = FT_HELD_MIN

    def reading(self, facts: MoveFacts) -> Reading:
        return Reading(facts.free_transfers >= self.minimum,
                       f"{facts.free_transfers} free transfers held "
                       f"({'≥' if facts.free_transfers >= self.minimum else '<'} {self.minimum})",
                       {"free_transfers": facts.free_transfers})


def _rate_reading(row: Row, form: Form | None, rounds: int
                  ) -> tuple[float, str, dict[str, float]] | Reading:
    """(observed per-90 ÷ model per-90, text, values), or the reading when
    there is no ratio: xG+xA for MID and FWD, DefCon for DEF; a goalkeeper
    never holds; under MIN_MINUTES_PER_ROUND a round in the window is n/a."""
    if form is None:
        return NOT_READ
    if row.position == Position.GKP:
        return Reading(False, f"{row.name} is a goalkeeper: never flagged")
    window = form.player(row.id, rounds)
    span = f"GW{window.first}–GW{window.last}"
    minutes = {"minutes": window.minutes}
    if window.minutes < MIN_MINUTES_PER_ROUND * window.rounds:
        return Reading(None, f"{row.name} {window.minutes} min over {span}, below "
                             f"{MIN_MINUTES_PER_ROUND * window.rounds}", minutes)
    defender = row.position == Position.DEF
    model = row.dc90 if defender else row.xgi90
    measure = "DefCon/90" if defender else "xG+xA/90"
    if not model:
        return Reading(None, f"{row.name} has no model {measure}", minutes)
    observed = (window.dc if defender else window.xgi) * 90 / window.minutes
    ratio = observed / model
    return ratio, (f"{row.name} {measure} {observed:.2f} over {span} "
                   f"({window.minutes} min) v model {model:.2f}"), \
        {"observed": observed, "model": model, "ratio": ratio, **minutes}


@dataclass(frozen=True)
class SoldOwnForm:
    """The sold player is out of form on his own numbers."""

    code: ClassVar[str] = "sold_own_form"
    reads: ClassVar[str] = PLAYER_READINGS
    scope: ClassVar[str] = MOVE_SCOPE
    adjustment: float = SOLD_OWN_FORM_ADJUSTMENT
    rounds: int = FORM_ROUNDS
    ratio: float = SOLD_OWN_FORM_RATIO

    def reading(self, facts: MoveFacts) -> Reading:
        found = _rate_reading(facts.out, facts.form, self.rounds)
        if isinstance(found, Reading):
            return found
        ratio, text, values = found
        holds = ratio < self.ratio - _EPS
        return Reading(holds, f"{text}: ratio {ratio:.2f} {'<' if holds else '≥'} "
                              f"{_num(self.ratio)}", values)


@dataclass(frozen=True)
class BoughtForm:
    """The bought player is in form on his own numbers."""

    code: ClassVar[str] = "bought_form"
    reads: ClassVar[str] = PLAYER_READINGS
    scope: ClassVar[str] = MOVE_SCOPE
    adjustment: float = BOUGHT_FORM_ADJUSTMENT
    rounds: int = FORM_ROUNDS
    ratio: float = BOUGHT_FORM_RATIO

    def reading(self, facts: MoveFacts) -> Reading:
        found = _rate_reading(facts.into, facts.form, self.rounds)
        if isinstance(found, Reading):
            return found
        ratio, text, values = found
        holds = ratio >= self.ratio - _EPS
        return Reading(holds, f"{text}: ratio {ratio:.2f} {'≥' if holds else '<'} "
                              f"{_num(self.ratio)}", values)


def _club_reading(row: Row, form: Form | None, rounds: int, threshold: float,
                  sold: bool) -> Reading:
    if form is None:
        return NOT_READ
    if not form.clubs_read:
        return Reading(None, "no club readings (only the season store holds every club)")
    window = form.club(row.club, rounds)
    if window is None:
        return Reading(None, f"{form.club_name(row.club)} played no match in the window")
    holds = (window.diff <= threshold + _EPS) if sold else (window.diff >= threshold - _EPS)
    sign = ("≤" if holds else ">") if sold else ("≥" if holds else "<")
    return Reading(holds, f"{row.name}'s club {form.club_name(row.club)} xG for − against "
                          f"{window.diff:+.2f} per match over GW{window.first}–GW{window.last} "
                          f"({window.matches} matches) {sign} {threshold:+.2f}",
                   {"xg_diff": window.diff, "matches": window.matches})


@dataclass(frozen=True)
class SoldClubForm:
    """The sold player's club is doing badly on xG."""

    code: ClassVar[str] = "sold_club_form"
    reads: ClassVar[str] = CLUB_READINGS
    scope: ClassVar[str] = MOVE_SCOPE
    adjustment: float = SOLD_CLUB_FORM_ADJUSTMENT
    rounds: int = FORM_ROUNDS
    threshold: float = SOLD_CLUB_FORM_XG_DIFF

    def reading(self, facts: MoveFacts) -> Reading:
        return _club_reading(facts.out, facts.form, self.rounds, self.threshold, sold=True)


@dataclass(frozen=True)
class BoughtClubForm:
    """The bought player's club is doing well on xG."""

    code: ClassVar[str] = "bought_club_form"
    reads: ClassVar[str] = CLUB_READINGS
    scope: ClassVar[str] = MOVE_SCOPE
    adjustment: float = BOUGHT_CLUB_FORM_ADJUSTMENT
    rounds: int = FORM_ROUNDS
    threshold: float = BOUGHT_CLUB_FORM_XG_DIFF

    def reading(self, facts: MoveFacts) -> Reading:
        return _club_reading(facts.into, facts.form, self.rounds, self.threshold, sold=False)


def _points_reading(row: Row, form: Form | None, rounds: int, threshold: float,
                    sold: bool) -> Reading:
    if form is None:
        return NOT_READ
    window = form.points(row.id, rounds)
    if isinstance(window, str):
        return Reading(None, f"{row.name}: {window}")
    holds = (window.error <= threshold + _EPS) if sold else (window.error >= threshold - _EPS)
    sign = ("≤" if holds else ">") if sold else ("≥" if holds else "<")
    return Reading(holds, f"{row.name} actual − EP {window.error:+.2f} a round over "
                          f"GW{window.first}–GW{window.last} {sign} {threshold:+.2f}",
                   {"error": window.error})


@dataclass(frozen=True)
class SoldPointsForm:
    """The sold player has scored below his EP."""

    code: ClassVar[str] = "sold_points_form"
    reads: ClassVar[str] = LEDGER_READINGS
    scope: ClassVar[str] = MOVE_SCOPE
    adjustment: float = SOLD_POINTS_FORM_ADJUSTMENT
    rounds: int = FORM_ROUNDS
    threshold: float = SOLD_POINTS_FORM_ERROR

    def reading(self, facts: MoveFacts) -> Reading:
        return _points_reading(facts.out, facts.form, self.rounds, self.threshold, sold=True)


@dataclass(frozen=True)
class BoughtPointsForm:
    """The bought player has scored above his EP."""

    code: ClassVar[str] = "bought_points_form"
    reads: ClassVar[str] = LEDGER_READINGS
    scope: ClassVar[str] = MOVE_SCOPE
    adjustment: float = BOUGHT_POINTS_FORM_ADJUSTMENT
    rounds: int = FORM_ROUNDS
    threshold: float = BOUGHT_POINTS_FORM_ERROR

    def reading(self, facts: MoveFacts) -> Reading:
        return _points_reading(facts.into, facts.form, self.rounds, self.threshold, sold=False)


@dataclass(frozen=True)
class BarConfig:
    base: float = BASE_BAR
    conditions: tuple[Condition, ...] = (
        FtHeld(), SoldOwnForm(), SoldClubForm(), SoldPointsForm(), BoughtForm(),
        BoughtClubForm(), BoughtPointsForm())

    def reads(self, kind: str) -> bool:
        """Whether a condition needs `kind` readings."""
        return any(c.reads == kind for c in self.conditions)

    def describe(self) -> str:
        """The base and every condition with its adjustment; 0 = tracked."""
        parts = [f"{c.code} {_signed(c.adjustment)}"
                 + (" (tracked)" if abs(c.adjustment) < _EPS else "")
                 for c in self.conditions]
        return f"base {_num(self.base)}; conditions: {', '.join(parts) or 'none'}"


DEFAULT_BAR = BarConfig()


def player_readings(row: Row, form: Form | None, config: BarConfig = DEFAULT_BAR
                    ) -> dict[str, Reading]:
    """Every move condition read on one player's own numbers, as if he were
    both the sold and the bought player: the calibration ledger records these
    so a later study can test whether a condition predicts his EP error."""
    facts = MoveFacts(row, row, 0, form)
    return {c.code: c.reading(facts) for c in config.conditions if c.scope == MOVE_SCOPE}


# -------------------------------------------------------------------- bar


@dataclass(frozen=True)
class Held:
    code: str
    adjustment: float
    evidence: str
    scope: str = MOVE_SCOPE


@dataclass(frozen=True)
class Bar:
    """`held`: the conditions that hold, each with its adjustment (0 when
    tracked only); `unread`: (code, why) for each condition that could not
    be read."""

    value: float
    held: tuple[Held, ...] = ()
    unread: tuple[tuple[str, str], ...] = ()

    @property
    def codes(self) -> tuple[str, ...]:
        return tuple(h.code for h in self.held)

    def text(self) -> str:
        """The value, then each condition that holds with its adjustment."""
        held = ", ".join(f"{h.code} {_signed(h.adjustment)}" for h in self.held)
        return _num(self.value) + (f" ({held})" if held else "")

    def unread_text(self) -> str:
        return ", ".join(code for code, _ in self.unread)


@dataclass(frozen=True)
class TransferBar:
    """The bar each free move faces, from `config` and the form readings."""

    config: BarConfig = DEFAULT_BAR
    form: Form | None = None

    def of(self, move: Move, view: Mapping[int, Row], free_transfers: int) -> Bar:
        facts = MoveFacts(view[move.out], view[move.into], free_transfers, self.form)
        held, unread = [], []
        for condition in self.config.conditions:
            found = condition.reading(facts)
            if found.holds is None:
                unread.append((condition.code, found.text))
            elif found.holds:
                held.append(Held(condition.code, condition.adjustment, found.text,
                                 condition.scope))
        value = self.config.base + sum(h.adjustment for h in held)
        return Bar(value, tuple(held), tuple(unread))

    def deadline(self, free_transfers: int) -> tuple[Held, ...]:
        """The deadline-wide conditions that hold for every move at this
        deadline."""
        facts = MoveFacts(None, None, free_transfers, self.form)  # type: ignore[arg-type]
        return tuple(Held(c.code, c.adjustment, found.text, c.scope)
                     for c in self.config.conditions
                     if c.scope == DEADLINE_SCOPE and (found := c.reading(facts)).holds)
