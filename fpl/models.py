"""Typed models for FPL API payloads.

All validation happens here, at the boundary: a payload that parses is safe
for every downstream consumer. Models are frozen — snapshots are immutable.
"""

from __future__ import annotations

from datetime import datetime
from enum import Enum, IntEnum
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class Position(IntEnum):
    GKP = 1
    DEF = 2
    MID = 3
    FWD = 4
    # Assistant-manager element type; parsed so bootstrap validation never
    # fails on it, excluded from all analysis outputs.
    MNG = 5


PLAYING_POSITIONS = frozenset({Position.GKP, Position.DEF, Position.MID, Position.FWD})

POSITION_ALIASES = {"GK": Position.GKP}

# Where a gw N run reads this season's per-match history: the season store
# (fpl/season_store.py) or the cached element summaries of gw N.
HistorySource = Literal["summaries", "store"]
HISTORY_SOURCES: tuple[HistorySource, ...] = ("summaries", "store")
DEFAULT_HISTORY_SOURCE: HistorySource = "store"

# The API reports expected_goals 0 for every season before it recorded the
# stat; those zeros are missing data, not evidence.
XG_RECORDED_FROM = "2022/23"


def missing_past_hint(gw: int) -> str:
    """The fetch that gives every player without past seasons on file a
    summary, for readers of the season store."""
    return f"summaries --gw {gw} --missing-past (the next read syncs it into the store)"


class PlayerStatus(str, Enum):
    AVAILABLE = "a"
    DOUBTFUL = "d"
    INJURED = "i"
    NOT_ELIGIBLE = "n"
    SUSPENDED = "s"
    UNAVAILABLE = "u"


class _FrozenModel(BaseModel):
    # extra="ignore": the FPL API adds fields between seasons; unknown inbound
    # fields stay available in the raw snapshot, they are not contract here.
    model_config = ConfigDict(frozen=True, extra="ignore")


class Team(_FrozenModel):
    id: int
    name: str
    short_name: str
    strength_attack_home: int
    strength_attack_away: int
    strength_defence_home: int
    strength_defence_away: int


class Event(_FrozenModel):
    id: int
    name: str
    deadline_time: datetime
    finished: bool
    is_current: bool
    is_next: bool
    data_checked: bool


class Chip(_FrozenModel):
    name: str
    start_event: int
    stop_event: int


class Player(_FrozenModel):
    id: int
    code: int | None = None
    web_name: str
    first_name: str
    second_name: str
    team: int
    element_type: Position
    now_cost: int = Field(ge=30, le=200)
    status: PlayerStatus
    chance_of_playing_next_round: int | None = Field(default=None, ge=0, le=100)
    news: str = ""
    news_added: datetime | None = None
    minutes: int = Field(ge=0)
    starts: int = Field(ge=0)
    bonus: int = Field(ge=0)
    total_points: int
    form: float
    selected_by_percent: float = Field(ge=0, le=100)
    ict_index: float
    expected_goals: float = Field(ge=0)
    expected_assists: float = Field(ge=0)
    expected_goals_conceded: float = Field(ge=0)
    clean_sheets: int = Field(ge=0)
    goals_conceded: int = Field(ge=0)
    saves: int = Field(ge=0)
    defensive_contribution: float | None = None
    clearances_blocks_interceptions: int = Field(ge=0)
    recoveries: int = Field(ge=0)
    tackles: int = Field(ge=0)
    goals_scored: int | None = Field(default=None, ge=0)
    assists: int | None = Field(default=None, ge=0)
    bps: int | None = None
    yellow_cards: int | None = Field(default=None, ge=0)
    red_cards: int | None = Field(default=None, ge=0)
    own_goals: int | None = Field(default=None, ge=0)
    penalties_saved: int | None = Field(default=None, ge=0)
    penalties_missed: int | None = Field(default=None, ge=0)
    cost_change_start: int
    cost_change_event: int
    transfers_in_event: int | None = Field(default=None, ge=0)
    transfers_out_event: int | None = Field(default=None, ge=0)
    penalties_order: int | None = None
    direct_freekicks_order: int | None = None
    corners_and_indirect_freekicks_order: int | None = None

    @property
    def price_m(self) -> float:
        return self.now_cost / 10


class Bootstrap(_FrozenModel):
    events: tuple[Event, ...]
    teams: tuple[Team, ...]
    elements: tuple[Player, ...]
    chips: tuple[Chip, ...]
    total_players: int | None = Field(default=None, ge=0)

    @model_validator(mode="after")
    def _elements_reference_known_teams(self) -> Bootstrap:
        """Referential integrity at the boundary: every consumer joins players
        to teams by id, so a dangling reference must fail here, not as a
        KeyError deep in a report."""
        team_ids = {team.id for team in self.teams}
        dangling = sorted({p.id for p in self.elements if p.team not in team_ids})
        if dangling:
            raise ValueError(
                f"elements reference unknown team ids: {dangling[:10]}"
                f"{' ...' if len(dangling) > 10 else ''}"
            )
        return self

    def next_gw(self) -> int | None:
        return next((e.id for e in self.events if e.is_next), None)

    def current_gw(self) -> int | None:
        return next((e.id for e in self.events if e.is_current), None)

    def next_deadline(self) -> datetime | None:
        return next((e.deadline_time for e in self.events if e.is_next), None)

    def deadline_for(self, gw: int) -> datetime | None:
        return next((e.deadline_time for e in self.events if e.id == gw), None)

    def team_by_id(self) -> dict[int, Team]:
        return {t.id: t for t in self.teams}

    def player_by_id(self) -> dict[int, Player]:
        return {p.id: p for p in self.elements}


class FixtureStatEntry(_FrozenModel):
    element: int
    value: int


class FixtureStat(_FrozenModel):
    identifier: str
    h: tuple[FixtureStatEntry, ...] = ()
    a: tuple[FixtureStatEntry, ...] = ()


class Fixture(_FrozenModel):
    id: int
    event: int | None
    team_h: int
    team_a: int
    team_h_difficulty: int = Field(ge=1, le=5)
    team_a_difficulty: int = Field(ge=1, le=5)
    kickoff_time: datetime | None = None
    finished: bool
    team_h_score: int | None = Field(default=None, ge=0)
    team_a_score: int | None = Field(default=None, ge=0)
    stats: tuple[FixtureStat, ...] = ()

    def bps_side(self, element: int) -> str | None:
        """'h' or 'a' when the element is on the fixture's bps list, else None
        (a player with 0 bps may be left off it)."""
        bps = next((s for s in self.stats if s.identifier == "bps"), None)
        if bps is None:
            return None
        for side, entries in (("h", bps.h), ("a", bps.a)):
            if any(e.element == element for e in entries):
                return side
        return None


class MatchRecord(_FrozenModel):
    fixture: int
    round: int | None = None
    minutes: int = Field(ge=0)
    starts: int | None = None
    total_points: int
    goals_scored: int = Field(ge=0)
    assists: int = Field(ge=0)
    clean_sheets: int | None = None
    goals_conceded: int | None = None
    saves: int | None = None
    bonus: int | None = None
    bps: int | None = None
    expected_goals: float | None = None
    expected_assists: float | None = None
    expected_goals_conceded: float | None = None
    defensive_contribution: float | None = None
    yellow_cards: int | None = None
    was_home: bool | None = None
    opponent_team: int | None = None


class PastSeason(_FrozenModel):
    season_name: str = Field(pattern=r"^\d{4}/\d{2}$")
    start_cost: int
    end_cost: int
    minutes: int = Field(ge=0)
    total_points: int
    goals_scored: int = Field(ge=0)
    assists: int = Field(ge=0)
    clean_sheets: int = Field(ge=0)
    goals_conceded: int = Field(ge=0)
    saves: int = Field(ge=0)
    bonus: int = Field(ge=0)
    bps: int
    # starts / expected_* only exist for seasons after the API started
    # recording them; older rows for veteran players omit them.
    starts: int | None = None
    expected_goals: float | None = None
    expected_assists: float | None = None
    expected_goals_conceded: float | None = None
    defensive_contribution: float | None = None
    yellow_cards: int | None = None

    @property
    def xg_recorded(self) -> bool:
        return self.season_name >= XG_RECORDED_FROM


class ElementSummary(_FrozenModel):
    history: tuple[MatchRecord, ...]
    history_past: tuple[PastSeason, ...]


class LiveStats(_FrozenModel):
    """Per-player totals for one event from event/{id}/live/ — a double
    gameweek's fixtures arrive already summed."""

    minutes: int = Field(ge=0)
    total_points: int
    goals_scored: int = Field(ge=0)
    assists: int = Field(ge=0)
    clean_sheets: int = Field(ge=0)
    goals_conceded: int = Field(ge=0)
    saves: int = Field(ge=0)
    bonus: int = Field(ge=0)
    bps: int
    starts: int = Field(ge=0)
    defensive_contribution: float | None = None
    expected_goals: float | None = None
    expected_assists: float | None = None
    expected_goals_conceded: float | None = None
    yellow_cards: int | None = None
    red_cards: int | None = None
    own_goals: int | None = None
    penalties_saved: int | None = None
    penalties_missed: int | None = None

    @property
    def started(self) -> bool:
        return self.starts >= 1


class LiveExplainStat(_FrozenModel):
    identifier: str
    value: float
    points: int = 0


class LiveExplain(_FrozenModel):
    """One fixture's share of an element's event: a double gameweek has two."""

    fixture: int
    stats: tuple[LiveExplainStat, ...] = ()

    def stat(self, identifier: str) -> float:
        return next((s.value for s in self.stats if s.identifier == identifier), 0)


class LiveElement(_FrozenModel):
    id: int
    stats: LiveStats
    explain: tuple[LiveExplain, ...] = ()
    modified: bool = False


class EventLive(_FrozenModel):
    elements: tuple[LiveElement, ...]

    def by_id(self) -> dict[int, LiveStats]:
        return {e.id: e.stats for e in self.elements}


class EntrySummary(_FrozenModel):
    id: int
    name: str
    summary_overall_points: int | None = None
    last_deadline_bank: int | None = None
    last_deadline_value: int | None = None


class EntryHistoryEvent(_FrozenModel):
    event: int
    points: int | None = None
    total_points: int | None = None
    overall_rank: int | None = None
    bank: int | None = None
    value: int | None = None
    event_transfers: int | None = None
    points_on_bench: int | None = None


class EntryHistory(_FrozenModel):
    current: tuple[EntryHistoryEvent, ...] = ()


class Pick(_FrozenModel):
    element: int
    position: int | None = None
    multiplier: int | None = None
    is_captain: bool = False
    is_vice_captain: bool = False


class PicksHistory(_FrozenModel):
    """The account's event totals beside its picks. `points` is before
    `event_transfers_cost`; `bank` is what was left after the transfers."""

    points: int | None = None
    points_on_bench: int | None = None
    event_transfers: int | None = None
    event_transfers_cost: int | None = None
    bank: int | None = None


class EventPicks(_FrozenModel):
    active_chip: str | None = None
    picks: tuple[Pick, ...] = ()
    entry_history: PicksHistory | None = None


class MyTeamPick(_FrozenModel):
    element: int
    position: int = Field(ge=1, le=15)
    selling_price: int
    purchase_price: int
    is_captain: bool = False
    is_vice_captain: bool = False
    multiplier: int | None = None


class MyTeamChip(_FrozenModel):
    name: str
    status_for_entry: str | None = None


class MyTeamTransfersState(_FrozenModel):
    bank: int | None = None
    value: int | None = None
    limit: int | None = None
    made: int | None = None
    cost: int | None = None
    # Kept for the audit record only, so an unexpected type must not refuse a read.
    status: Any = None


class MyTeam(_FrozenModel):
    """Authenticated my-team read: the only trustworthy source of selling
    prices — bootstrap's now_cost is the buy price, not ours."""

    picks: tuple[MyTeamPick, ...]
    chips: tuple[MyTeamChip, ...] = ()
    transfers: MyTeamTransfersState = MyTeamTransfersState()

    def squad_ids(self) -> frozenset[int]:
        return frozenset(p.element for p in self.picks)

    def pick_by_element(self) -> dict[int, MyTeamPick]:
        return {p.element: p for p in self.picks}


SHORTLIST_PRICE_FLOOR_TENTHS = 45
SHORTLIST_MIN_OWNERSHIP_PCT = 2.0
SHORTLIST_MAX_PENALTY_ORDER = 2
SHORTLIST_MIN_STARTS = 1
SHORTLIST_MIN_DEFCON_PER_90 = 8.0
SHORTLIST_EXCLUDED_STATUSES = frozenset(
    {PlayerStatus.UNAVAILABLE, PlayerStatus.NOT_ELIGIBLE}
)
MINUTES_PER_MATCH = 90


def defcon_per_90(player: Player) -> float:
    """0.0 for a player with no minutes — a rate needs a denominator."""
    if player.minutes <= 0:
        return 0.0
    contribution = player.defensive_contribution or 0.0
    return contribution / player.minutes * MINUTES_PER_MATCH


def is_shortlisted(player: Player) -> bool:
    """Shortlist rule from agents/data-collector.md (element-summary fetches)."""
    if player.element_type not in PLAYING_POSITIONS:
        return False
    if player.status in SHORTLIST_EXCLUDED_STATUSES:
        return False
    return (
        player.now_cost > SHORTLIST_PRICE_FLOOR_TENTHS
        or player.selected_by_percent >= SHORTLIST_MIN_OWNERSHIP_PCT
        or (
            player.penalties_order is not None
            and player.penalties_order <= SHORTLIST_MAX_PENALTY_ORDER
        )
        # Starts, not a minutes total: any fixed minutes floor misses cheap
        # regular starters early in the season, before it can be reached.
        or player.starts >= SHORTLIST_MIN_STARTS
        or defcon_per_90(player) >= SHORTLIST_MIN_DEFCON_PER_90
    )
