"""The chip window view (docs/ep-model.md §7): Triple Captain and Bench Boost
readings for every gameweek of the window that is open, or else the next to
open, with the squad held still, and one verdict per chip. Read-only: it
activates nothing.

Weeks inside the EP horizon use the views `objective` loaded, so they equal
its printed numbers. Later ("far") weeks apply the club ratings in
fixtures.json to the cached fixture list and score them with
`build_predictions`: ratings and rates held flat, the last judged start
probability carried forward. A match with no gameweek is scored in no week.

`chip_window` builds the view; `window_verdicts` reads the verdicts off a
view alone. The verdicts judge far weeks shrunk towards an average opponent
(FAR_SHRINK) and hold a chip that is not expiring until a double gameweek
beats an ordinary week by DOUBLE_PREMIUM.
"""

from __future__ import annotations

import itertools
import math
from collections import Counter
from collections.abc import Collection, Iterable, Mapping, Sequence
from dataclasses import dataclass, field, replace
from pathlib import Path
from statistics import median

from fpl.chips import ChipRow, ChipTable, Verdict, _bench_ep, _used_in, expiry_verdict
from fpl.ep import (
    FixtureRow,
    FixturesDocument,
    build_predictions,
    force_prior_weight,
    load_fixtures,
)
from fpl.fixture_ratings import fixture_rows
from fpl.models import Bootstrap, Chip, Fixture
from fpl.objective import (
    HORIZON,
    PositionInputs,
    View,
    best_lineup,
    pool,
    position_inputs,
)
from fpl.season_store import History
from fpl.service import load_cached_bootstrap
from fpl.state import MAX_GW, ChipUse
from fpl.store import SnapshotMissingError, SnapshotStore

WINDOW_CHIPS = ("3xc", "bboost")
CANDIDATES = 3
_ORDER_DP = 9
_EPS = 1e-9

# The verdict's settings. All are judgement except FAR_SHRINK, which lies in
# the range set 1 measured (docs/ep-model.md §7).
FAR_SHRINK = 0.75  # share kept of a far week's gap to an average opponent
DOUBLE_PREMIUM = 3.0  # EP a double must read above the median ordinary week
LATER_LEAD = {"3xc": 1.0, "bboost": 2.0}  # EP a later double must lead by to be waited for

DOUBTFUL_START = 0.5
START_SHIFT = 0.1


@dataclass(frozen=True)
class Reading:
    blend: float
    prior: float
    captain: int | None = None


@dataclass(frozen=True)
class ChipWeek:
    """One gameweek's gain. `captain` is set for a Triple Captain: the best
    XI's captain on blend, whose own EP is the gain on both readings.
    `judged` is the reading the verdict uses: the same one inside the
    horizon, the shrunk one in a far week. `double`: the chip gains a second
    match (the judged captain's, or any squad player's for a Bench Boost).
    `ordinary`: every squad player has exactly one match."""

    gw: int
    far: bool
    blend: float
    prior: float
    captain: int | None
    judged: Reading
    double: bool
    ordinary: bool


@dataclass(frozen=True)
class ChipWindow:
    chip: Chip
    open: bool
    rows: tuple[ChipWeek, ...]


@dataclass(frozen=True)
class Candidate:
    id: int
    blend: float
    prior: float
    owned: bool


@dataclass(frozen=True)
class WeekContext:
    gw: int
    far: bool
    candidates: tuple[Candidate, ...]
    doubles: tuple[str, ...]
    blanks: tuple[str, ...]


@dataclass(frozen=True)
class MatchDrift:
    """A match ("HOME v AWAY") that fixtures.json, which the horizon EP rests
    on, and the fixture list place in different gameweeks. `scored` is its
    fixtures.json gameweek, the only one its points are counted in; None when
    it is counted nowhere. `listed` is the fixture list's; None when it has no
    gameweek there."""

    match: str
    scored: int | None
    listed: int | None


@dataclass(frozen=True)
class StartDoubt:
    """A squad player whose last judged start chance, the one carried into
    the far weeks, is low or has just moved. `before` is the week before's."""

    id: int
    before: float
    carried: float


@dataclass(frozen=True)
class ChipWindowView:
    """`unscheduled` lists the matches with no gameweek, scored in no week.
    `gaps` says what could not be read; the weeks it leaves out have no row.
    `dead_bench` holds (id, start chance) for GW `gw`'s doubtful bench."""

    gw: int
    horizon_end: int
    windows: tuple[ChipWindow, ...] = ()
    weeks: tuple[WeekContext, ...] = ()
    unscheduled: tuple[str, ...] = ()
    drift: tuple[MatchDrift, ...] = ()
    gaps: tuple[str, ...] = ()
    start_doubts: tuple[StartDoubt, ...] = ()
    dead_bench: tuple[tuple[int, float], ...] = ()
    names: Mapping[int, str] = field(default_factory=dict)


def current_windows(chips: Sequence[Chip], used: Sequence[ChipUse], gw: int) -> list[Chip]:
    """Per chip in WINDOW_CHIPS, its unplayed window that is open at `gw`, or
    else the next to open."""
    found = []
    for name in WINDOW_CHIPS:
        ahead = [c for c in chips if c.name == name and c.stop_event >= gw
                 and c.start_event <= MAX_GW and not _used_in(c, used)]
        if ahead:
            found.append(min(ahead, key=lambda c: c.start_event))
    return found


def chip_window(store: SnapshotStore, analysis_root: Path, gw: int, squad: Sequence[int],
                blend: View, prior: View, used: Sequence[ChipUse],
                history: History | None = None) -> ChipWindowView:
    """The view at the GW `gw` deadline. `blend` and `prior` are
    `objective.load_views`' pair; `used` the chips already played."""
    bootstrap = load_cached_bootstrap(store, gw)
    chosen = current_windows(bootstrap.chips, used, gw)
    horizon_end = min(gw + HORIZON - 1, MAX_GW)
    if not chosen:
        return ChipWindowView(gw, horizon_end)
    names = {team.id: team.short_name for team in bootstrap.teams}
    rated = load_fixtures(analysis_root / f"gw{gw}" / "fixtures.json")
    listed, gaps = _fixture_list(store, gw)
    last = min(max(c.stop_event for c in chosen), MAX_GW)
    scored_to = horizon_end
    rows = list(rated.fixtures)
    drift = () if listed is None else _drift(rated, listed, names, range(gw, horizon_end + 1))
    judged_blend, judged_prior = blend, prior
    doubts: tuple[StartDoubt, ...] = ()
    if last > horizon_end and listed is not None:
        already = {(d.match, d.listed) for d in drift if d.scored is not None}
        far_rows = _far_rows(
            rated, [f for f in listed if (_match(f, names), f.event) not in already], names,
            range(horizon_end + 1, last + 1))
        document = rated.model_copy(update={"fixtures": rows + far_rows})
        try:
            scored = list(position_inputs(store, analysis_root, gw, bootstrap, history))
            blend, prior = _extended(scored, bootstrap, document, blend, prior, last - gw + 1)
            flat = _flat_readings(scored, bootstrap, rated, horizon_end)
        except ValueError as exc:
            gaps.append(f"GW{horizon_end + 1}–{last} not scored: {exc}")
        else:
            rows += far_rows
            scored_to = last
            matches = Counter((row.club, row.gw) for row in far_rows)
            far_weeks = range(horizon_end + 1, last + 1)
            judged_blend, judged_prior = (
                _shrunk(squad, view, per_match, names, matches, gw, far_weeks)
                for view, per_match in zip((blend, prior), flat))
            doubts = _start_doubts(squad, scored)
    elif last > horizon_end:
        gaps.append(f"GW{horizon_end + 1}–{last} not scored: no fixture list")
    counts = Counter((row.club, row.gw) for row in rows)

    def weeks_of(chip: Chip) -> range:
        return range(max(chip.start_event, gw), min(chip.stop_event, scored_to) + 1)

    def chip_week(chip: Chip, week: int) -> ChipWeek:
        k = week - gw
        raw = _reading(chip, squad, blend, prior, k)
        judged = _reading(chip, squad, judged_blend, judged_prior, k)
        played = {pid: counts[(names[blend[pid].club], week)] for pid in squad}
        gainers = squad if judged.captain is None else (judged.captain,)
        return ChipWeek(week, week > horizon_end, raw.blend, raw.prior, raw.captain, judged,
                        double=any(played[pid] > 1 for pid in gainers),
                        ordinary=all(n == 1 for n in played.values()))

    windows = tuple(ChipWindow(chip, chip.start_event <= gw,
                               tuple(chip_week(chip, week) for week in weeks_of(chip)))
                    for chip in chosen)
    clubs = sorted(names.values())
    buyable = sorted((pool(blend, prior) | set(squad)) & set(blend) & set(prior))
    weeks = tuple(
        WeekContext(week, week > horizon_end,
                    _candidates(buyable, squad, blend, prior, week - gw),
                    tuple(c for c in clubs if counts[(c, week)] > 1),
                    tuple(c for c in clubs if counts[(c, week)] == 0))
        for week in sorted({week for chip in chosen for week in weeks_of(chip)}))
    drifted = {d.match for d in drift if d.scored is not None}
    undated = sorted(_match(f, names) for f in listed or () if f.event is None)
    return ChipWindowView(
        gw, horizon_end, windows, weeks,
        unscheduled=tuple(m for m in undated if m not in drifted), drift=drift, gaps=tuple(gaps),
        start_doubts=doubts,
        dead_bench=tuple((pid, blend[pid].p_start0) for pid in best_lineup(squad, blend, 0).bench
                         if blend[pid].p_start0 < DOUBTFUL_START),
        names={pid: blend[pid].name for pid in squad})


def extended_views(store: SnapshotStore, analysis_root: Path, bootstrap: Bootstrap,
                   fixtures: FixturesDocument, blend: View, prior: View, *, horizon: int,
                   history: History | None = None) -> tuple[View, View]:
    """The two views with each player's EP carried on to `horizon` gameweeks.
    The first HORIZON are the given views' own; the rest are scored from the
    analyst inputs on `fixtures`, rounded as `fpl ep` writes them."""
    scored = position_inputs(store, analysis_root, fixtures.gw, bootstrap, history)
    return _extended(scored, bootstrap, fixtures, blend, prior, horizon)


def _extended(scored: Iterable[PositionInputs], bootstrap: Bootstrap, fixtures: FixturesDocument,
              blend: View, prior: View, horizon: int) -> tuple[View, View]:
    far_blend, far_prior = _ep_both(scored, bootstrap, fixtures, horizon)
    return (_extend(blend, {pid: ep[HORIZON:] for pid, ep in far_blend.items()}),
            _extend(prior, {pid: ep[HORIZON:] for pid, ep in far_prior.items()}))


def _ep_both(scored: Iterable[PositionInputs], bootstrap: Bootstrap, fixtures: FixturesDocument,
             horizon: int = HORIZON) -> tuple[dict[int, tuple[float, ...]], ...]:
    """Every judged player's EP per gameweek, on blend and on prior-only."""
    blend: dict[int, tuple[float, ...]] = {}
    prior: dict[int, tuple[float, ...]] = {}
    for part in scored:
        for inputs, found in ((part.inputs, blend),
                              (force_prior_weight(part.inputs, 1.0), prior)):
            result = build_predictions(
                bootstrap, part.summaries, fixtures, inputs, gw=fixtures.gw,
                allow_missing=part.unjudged, history_from=part.source, horizon=horizon)
            found.update((d["id"], tuple(d["ep_gw"])) for d in result.to_documents())
    return blend, prior


def _flat_readings(scored: Iterable[PositionInputs], bootstrap: Bootstrap,
                   rated: FixturesDocument, horizon_end: int) -> tuple[dict[int, float], ...]:
    """Each player's EP for one match against an average club (both ratings
    1.00), the mean of home and away, at the start chance the far weeks carry:
    half of a home and an away match played in the last horizon week."""
    base = rated.base_lambda
    rows = []
    for club, rating in rated.ratings.items():
        opponent = next(other for other in rated.ratings if other != club)
        for venue, scores, concedes in (("H", base.home, base.away), ("A", base.away, base.home)):
            against = round(concedes * rating.defw, 2)
            rows.append(FixtureRow(club=club, gw=horizon_end, opp=opponent, venue=venue,
                                   lambda_att=round(scores * rating.att, 2), lambda_def=against,
                                   p_cs=round(math.exp(-against), 2)))
    readings = _ep_both(scored, bootstrap, rated.model_copy(update={"fixtures": rows}))
    return tuple({pid: ep[horizon_end - rated.gw] / 2 for pid, ep in found.items()}
                 for found in readings)


def _shrunk(squad: Sequence[int], view: View, flat: Mapping[int, float],
            names: Mapping[int, str], matches: Mapping[tuple[str, int], int], gw: int,
            far_weeks: Iterable[int]) -> View:
    shrunk = {}
    for pid in squad:
        eps = list(view[pid].ep_gw)
        for week in far_weeks:
            level = flat[pid] * matches[(names[view[pid].club], week)]
            eps[week - gw] = level + FAR_SHRINK * (view[pid].ep(week - gw) - level)
        shrunk[pid] = replace(view[pid], ep_gw=tuple(eps))
    return shrunk


def _start_doubts(squad: Sequence[int], scored: Iterable[PositionInputs]
                  ) -> tuple[StartDoubt, ...]:
    last_two = {entry.id: entry.start_probabilities()[-2:]
                for part in scored for entry in part.inputs.players}
    return tuple(StartDoubt(pid, *last_two[pid]) for pid in squad
                 if last_two[pid][1] < DOUBTFUL_START
                 or abs(last_two[pid][1] - last_two[pid][0]) >= START_SHIFT - _EPS)


def _extend(view: View, far: Mapping[int, tuple[float, ...]]) -> View:
    """A player with no analyst inputs has no far reading and is left out;
    the prior-only view never holds him either."""
    return {pid: replace(row, ep_gw=tuple(row.ep(k) for k in range(HORIZON)) + far[pid])
            for pid, row in view.items() if pid in far}


def _fixture_list(store: SnapshotStore, gw: int) -> tuple[list[Fixture] | None, list[str]]:
    try:
        raw = store.load(gw, "fixtures")
    except SnapshotMissingError as exc:
        return None, [f"{exc}: unscheduled and moved matches unknown"]
    return [Fixture.model_validate(f) for f in raw], []


def _far_rows(rated: FixturesDocument, listed: Iterable[Fixture], names: Mapping[int, str],
              weeks: Sequence[int]) -> list[FixtureRow]:
    # The promoted-club band is not an input to EP, so it is left unset.
    return [FixtureRow(club=r.club, gw=r.gw, opp=r.opp, venue=r.venue, fdr=r.fdr,
                       lambda_att=r.lambda_att, lambda_def=r.lambda_def, p_cs=r.p_cs)
            for r in fixture_rows(weeks, listed, names, rated.ratings, frozenset())]


def _reading(chip: Chip, squad: Sequence[int], blend: View, prior: View, k: int) -> Reading:
    if chip.name == "bboost":
        return Reading(_bench_ep(squad, blend, k), _bench_ep(squad, prior, k))
    captain = best_lineup(squad, blend, k).captain
    return Reading(blend[captain].ep(k), prior[captain].ep(k), captain)


def _candidates(ids: Iterable[int], squad: Sequence[int], blend: View, prior: View,
                k: int) -> tuple[Candidate, ...]:
    ranked = sorted(ids, key=lambda pid: (-round(blend[pid].ep(k), _ORDER_DP), pid))
    return tuple(Candidate(pid, blend[pid].ep(k), prior[pid].ep(k), pid in squad)
                 for pid in ranked[:CANDIDATES])


def _match(fixture: Fixture, names: Mapping[int, str]) -> str:
    return f"{names[fixture.team_h]} v {names[fixture.team_a]}"


def _drift(rated: FixturesDocument, listed: Sequence[Fixture], names: Mapping[int, str],
           weeks: Sequence[int]) -> tuple[MatchDrift, ...]:
    scored = {(f"{r.club} v {r.opp}", r.gw) for r in rated.fixtures
              if r.venue == "H" and r.gw in weeks}
    dated = {(_match(f, names), f.event) for f in listed}
    elsewhere = sorted(dated - scored, key=lambda place: (place[0], place[1] or 0))
    found = []
    for match, week in sorted(scored - dated):
        # A club hosts another once a season, so this is where the match went.
        new = next((place for place in elsewhere if place[0] == match), None)
        if new is not None:
            elsewhere.remove(new)
        found.append(MatchDrift(match, week, new[1] if new else None))
    found += [MatchDrift(match, None, week) for match, week in elsewhere if week in weeks]
    return tuple(sorted(found, key=lambda d: (d.match, d.scored or 0)))


# ----------------------------------------------------------- the verdict

STALE = ("no verdict — fixtures.json differs from the fixture list; "
         "rerun fpl fixtures-rate and fpl ep")


@dataclass(frozen=True)
class Gate:
    """What a double must read: DOUBLE_PREMIUM above the `median` ordinary
    week on blend, and no less than the best ordinary week on prior-only."""

    median: float
    blend: float
    prior: float


@dataclass(frozen=True)
class WindowVerdict:
    """`action` is play (this gameweek), hold or none (cannot be judged).
    `week` is the gameweek to play in, None when a held chip has no week
    worth naming; `fallback` is then the week the expiring rule would take on
    today's readings. `given_up` pairs each better week with the chip that
    has it."""

    chip: str
    action: str
    reason: str
    text: str
    week: int | None = None
    fallback: int | None = None
    expiring: bool = False
    expiring_from: int | None = None
    gate: Gate | None = None
    this_week: ChipWeek | None = None
    best_single: ChipWeek | None = None
    given_up: tuple[tuple[int, str], ...] = ()


@dataclass(frozen=True)
class _Case:
    """One chip to place: its rule and its weekly readings on blend."""

    chip: Chip
    gw: int
    rows: tuple[ChipRow, ...]
    expiring: bool
    qualifying: tuple[ChipRow, ...] = ()
    fallback_blend: float = 0.0

    def verdict_text(self, excluded: Collection[int]) -> str:
        return self._expiry(excluded).text

    def target(self, excluded: Collection[int]) -> ChipRow | None:
        """The week the chip's own rule picks once `excluded` are taken."""
        if self.expiring:
            best = self._expiry(excluded).best_gw
            return next((r for r in self.rows if r.gw == best), None)
        left = [r for r in self.qualifying if r.gw not in excluded]
        if not left:
            return None
        least = max(r.blend for r in left) - LATER_LEAD[self.chip.name]
        return min((r for r in left if r.blend >= least - _EPS), key=lambda r: r.gw)

    def _expiry(self, excluded: Collection[int]) -> Verdict:
        first = max(self.gw, self.chip.start_event)
        return expiry_verdict(self.chip, [r for r in self.rows if r.gw not in excluded],
                              gw=first, horizon_end=self.chip.stop_event)


@dataclass(frozen=True)
class _Placed:
    """`lost`: blend EP against the chip's own first choice. `moving_cost`:
    what it would lose on top by giving `week` up as well. `total`: what all
    the chips lose; `total_if_kept`: the same, per week given up, had this
    chip taken that week."""

    week: ChipRow | None
    given_up: tuple[int, ...]
    lost: float
    moving_cost: float
    total: float
    total_if_kept: Mapping[int, float]


def _place(cases: Sequence[_Case], blocked: Collection[int] = ()) -> list[_Placed]:
    """One gameweek per chip, no two the same, at the least total blend EP
    lost against each chip's own first choice. A chip moves on to its next
    choice, or to none, only when the others hold every earlier one. A tie
    favours the chip listed first, so Triple Captain."""
    blocked = tuple(blocked)
    options: list[list[ChipRow | None]] = []
    for case in cases:
        chain: list[ChipRow | None] = []
        while len(chain) < len(cases):
            found = case.target((*blocked, *(r.gw for r in chain)))
            if found is None:
                break
            chain.append(found)
        options.append([*chain, None])

    def loss(i: int, choice: int) -> float:
        first, chosen = options[i][0], options[i][choice]
        if first is None:
            return 0.0
        return max(0.0, first.blend - (cases[i].fallback_blend if chosen is None
                                       else chosen.blend))

    def allowed(choices: Sequence[int]) -> bool:
        weeks = [options[i][n].gw if options[i][n] is not None else None
                 for i, n in enumerate(choices)]
        held = [week for week in weeks if week is not None]
        return len(held) == len(set(held)) and all(
            options[i][m].gw in held for i, n in enumerate(choices) for m in range(n))

    def total(choices: Sequence[int]) -> float:
        return round(sum(loss(i, n) for i, n in enumerate(choices)), _ORDER_DP)

    found = [c for c in itertools.product(*(range(len(o)) for o in options)) if allowed(c)]
    best = min(found, key=lambda c: (total(c), c))
    return [_Placed(options[i][n], tuple(r.gw for r in options[i][:n]), loss(i, n),
                    loss(i, min(n + 1, len(options[i]) - 1)) - loss(i, n), total(best),
                    {options[i][m].gw: min(total(c) for c in found if c[i] == m)
                     for m in range(n)})
            for i, n in enumerate(best)]


def window_verdicts(view: ChipWindowView, free_hit: ChipTable | None = None
                    ) -> tuple[WindowVerdict, ...]:
    """One verdict per window of the view, plus one for `free_hit` (its
    `chip_tables` row) when that chip is expiring and so competes for the
    same weeks. No two verdicts name the same gameweek."""
    if view.drift:
        return tuple(WindowVerdict(w.chip.name, "none", "fixtures_differ", STALE)
                     for w in view.windows)
    unread = {w.chip.name: _unread(w) for w in view.windows}
    judged = [w for w in view.windows if not unread[w.chip.name]]
    gates = {w.chip.name: _gate(w) for w in judged}
    cases = [_case(view, w, gates[w.chip.name]) for w in judged]
    if free_hit is not None and free_hit.verdict.expiring:
        cases.append(_Case(free_hit.chip, view.gw, free_hit.rows, expiring=True))
    placed = _place(cases)
    taken = {p.week.gw: (case.chip.name, p.moving_cost)
             for case, p in zip(cases, placed) if p.week is not None}
    waiting = [_last_weeks(case) for case, p in zip(cases, placed)
               if p.week is None and not case.expiring]
    fallbacks = {case.chip.name: p.week.gw if p.week else None
                 for case, p in zip(waiting, _place(waiting, taken))}
    windows = {w.chip.name: w for w in judged}
    found = {case.chip.name: _verdict(view, case, windows.get(case.chip.name), p, taken,
                                      gates.get(case.chip.name),
                                      fallbacks.get(case.chip.name), len(cases))
             for case, p in zip(cases, placed)}
    for name, weeks in unread.items():
        if weeks:
            found[name] = WindowVerdict(name, "none", "weeks_not_scored",
                                        f"no verdict — {weeks} not scored")
    order = [*(w.chip.name for w in view.windows), "freehit"]
    return tuple(found[name] for name in order if name in found)


def _unread(window: ChipWindow) -> str:
    stop = min(window.chip.stop_event, MAX_GW)
    last = window.rows[-1].gw if window.rows else window.chip.start_event - 1
    return f"GW{last + 1}–{stop}" if last < stop else ""


def _gate(window: ChipWindow) -> Gate | None:
    ordinary = [r.judged for r in window.rows if r.ordinary]
    if not ordinary:
        return None
    middle = median(r.blend for r in ordinary)
    return Gate(middle, middle + DOUBLE_PREMIUM, max(r.prior for r in ordinary))


def _case(view: ChipWindowView, window: ChipWindow, gate: Gate | None) -> _Case:
    rows = tuple(ChipRow(r.gw, r.judged.blend, r.judged.prior) for r in window.rows)
    if window.chip.stop_event <= view.horizon_end or view.horizon_end == MAX_GW:
        return _Case(window.chip, view.gw, rows, expiring=True)
    doubles = {r.gw for r in window.rows if r.double}
    qualifying = tuple(r for r in rows if gate is not None and r.gw in doubles
                       and r.blend >= gate.blend - _EPS and r.prior >= gate.prior - _EPS)
    case = _Case(window.chip, view.gw, rows, expiring=False, qualifying=qualifying)
    waited = _last_weeks(case).target([r.gw for r in qualifying])
    return replace(case, fallback_blend=waited.blend if waited else 0.0)


def _expiring_from(chip: Chip) -> int:
    return max(chip.start_event, min(chip.stop_event, MAX_GW) - HORIZON + 1)


def _last_weeks(case: _Case) -> _Case:
    """The case as the expiring rule will read it, on today's readings."""
    first = _expiring_from(case.chip)
    return replace(case, rows=tuple(r for r in case.rows if r.gw >= first), expiring=True,
                   fallback_blend=0.0)


def _verdict(view: ChipWindowView, case: _Case, window: ChipWindow | None, placed: _Placed,
             taken: Mapping[int, tuple[str, float]], gate: Gate | None,
             fallback: int | None, chips: int) -> WindowVerdict:
    chip, week = case.chip, placed.week.gw if placed.week else None
    given_up = tuple((gw, taken[gw][0]) for gw in placed.given_up if gw in taken)
    play = week == view.gw
    rows = {r.gw: r for r in window.rows} if window else {}
    ordinary = [r for r in rows.values() if r.ordinary]
    base = WindowVerdict(
        chip.name, "play" if play else "hold", "expiring" if case.expiring else "double", "",
        week=week, fallback=fallback, expiring=case.expiring, gate=gate,
        expiring_from=_expiring_from(chip), this_week=rows.get(view.gw),
        best_single=max(ordinary, default=None,
                        key=lambda r: (round(r.judged.blend, _ORDER_DP), -r.gw)),
        given_up=given_up)
    if chips > 2:
        clash = [f"GW{gw} goes to {name}: the weeks of all three chips are chosen for the least "
                 f"total loss, {placed.total:.1f} EP, against {placed.total_if_kept[gw]:.1f} with "
                 f"this chip in GW{gw}" for gw, name in given_up]
    else:
        clash = [f"GW{gw} goes to {name}: moving costs it {taken[gw][1]:.1f}, this chip "
                 f"{placed.lost:.1f}" for gw, name in given_up]
    if case.expiring:
        text = _expiring_text(view, case, placed)
        parts = [text, *clash]
    elif play:
        parts = [f"play now ({_week_text(view, rows[week])})", _gate_text(gate)]
    else:
        if week is not None:
            head = f"hold for GW{week} ({_week_text(view, rows[week])})"
        else:
            reason, why = _no_double(view, chip, tuple(rows.values()), gate, bool(given_up))
            base = replace(base, reason=reason)
            head = f"hold — no double worth it ({why})"
        parts = [head, *clash, *_hold_parts(view, base)]
    opens = f"opens GW{chip.start_event}: " if chip.start_event > view.gw else ""
    return replace(base, text=opens + "; ".join(parts))


def _expiring_text(view: ChipWindowView, case: _Case, placed: _Placed) -> str:
    if placed.week is None and placed.given_up:
        return "expiring, no week left — hold" if case.chip.stop_event > view.gw \
            else "expiring, no week left — expires unused"
    if placed.week is not None and placed.week.gw != view.gw:
        row = placed.week
        return f"expiring, hold — best week GW{row.gw} {row.blend:+.3f} / {row.prior:+.3f}"
    return case.verdict_text(placed.given_up)


def _no_double(view: ChipWindowView, chip: Chip, rows: Sequence[ChipWeek], gate: Gate | None,
               given_up: bool) -> tuple[str, str]:
    if gate is None:
        return "no_ordinary_week", "no week in which every squad player has one match, so no gate"
    if given_up:
        return "week_taken", "no other double passes the gate"
    listed = [_week_text(view, r) for r in rows if r.double]
    if listed:
        return "below_gate", f"listed but below the gate: {', '.join(listed)}"
    return "no_double", ("none listed for that week's captain" if chip.name == "3xc"
                         else "none listed for the squad")


def _hold_parts(view: ChipWindowView, verdict: WindowVerdict) -> Iterable[str]:
    if verdict.gate is not None:
        yield _gate_text(verdict.gate)
    if verdict.this_week is not None:
        yield f"this week {_week_text(view, verdict.this_week)}"
    if verdict.best_single is not None:
        advice = " (far: advice only)" if verdict.best_single.far else ""
        yield f"best single-match week {_week_text(view, verdict.best_single)}{advice}"
    last = f"expiring rule from GW{verdict.expiring_from}"
    yield last if verdict.fallback is None \
        else f"{last}, fallback GW{verdict.fallback} (provisional)"
    if verdict.chip == "bboost" and verdict.this_week is not None and view.dead_bench:
        doubtful = ", ".join(f"{view.names[pid]} {p:.2f}" for pid, p in view.dead_bench)
        yield f"start chance below {DOUBTFUL_START} on this week's bench: {doubtful}"


def _gate_text(gate: Gate) -> str:
    return (f"gate {gate.blend:+.3f} / {gate.prior:+.3f} (median ordinary week "
            f"{gate.median:+.3f} plus {DOUBLE_PREMIUM} / best ordinary week)")


def _week_text(view: ChipWindowView, week: ChipWeek) -> str:
    captain = week.judged.captain
    name = f"captain {view.names[captain]} " if captain is not None else ""
    return f"GW{week.gw} {name}{_pair(week.judged, week.far)}"


def _pair(reading: Reading, far: bool) -> str:
    dp = 1 if far else 3
    return f"{reading.blend:+.{dp}f} / {reading.prior:+.{dp}f}"


# ----------------------------------------------------------- rendering

LABEL = "chip-window"
WITHOUT_FREE_HIT = f"{LABEL} if the free hit fails its gate"
BEFORE_MOVES = "squad before any move"
AFTER_MOVES = "squad after the plan's moves"
OWNED = "owned squad, because the free hit squad is gone next week"


def expiring_free_hit(tables: Iterable[ChipTable]) -> ChipTable | None:
    return next((t for t in tables if t.chip.name == "freehit" and t.verdict.expiring), None)


def _without_free_hit(view: ChipWindowView, verdicts: Sequence[WindowVerdict]
                      ) -> tuple[WindowVerdict, ...]:
    """The verdicts to follow when a free hit told to play this gameweek then
    fails its own gate; empty when none is."""
    if any(v.chip == "freehit" and v.action == "play" for v in verdicts):
        return window_verdicts(view, None)
    return ()


def _overruled(view: ChipWindowView, verdicts: Sequence[WindowVerdict],
               tables: Sequence[ChipTable], squad_label: str) -> Iterable[str]:
    """One line per `chip …` line above whose verdict this block replaces."""
    by_chip = {v.chip: v for v in verdicts}
    for table in tables:
        old, name = table.verdict, table.chip.name
        if not old.expiring:
            continue
        if view.drift:
            yield (f"{LABEL} wins over the `chip {name}` line ({old.text}): that line reads the "
                   f"same out-of-date fixtures.json")
            continue
        new = by_chip.get(name)
        if new is None or new.week == old.best_gw:
            continue
        why = ("one chip per gameweek" if new.given_up
               else f"it reads the {squad_label}, the `chip` line the squad before any move")
        yield f"{LABEL} wins over the `chip {name}` line ({old.text}): {why}"


def chip_window_lines(view: ChipWindowView, blend: View, tables: Sequence[ChipTable] = (),
                      squad_label: str = BEFORE_MOVES) -> Iterable[str]:
    """A header, one verdict line per chip and a table row per gameweek;
    nothing when both chips are played. `tables` are `chip_tables`' rows."""
    if not view.windows:
        return
    heads = "; ".join(
        f"{w.chip.name} GW{w.chip.start_event}–{w.chip.stop_event} "
        f"({'open' if w.open else f'opens GW{w.chip.start_event}'})" for w in view.windows)
    yield (f"{LABEL}: {heads} — {squad_label}, held still; gains blend / prior-only "
           f"(3xc prior-only: the blend captain's own EP; bboost prior-only: the bench left out "
           f"of the best XI picked on prior-only); top {CANDIDATES} = best blend EP that week, "
           f"* owned")
    verdicts = window_verdicts(view, expiring_free_hit(tables))
    for verdict in verdicts:
        yield f"{LABEL} {verdict.chip}: {verdict.text}"
    for verdict in _without_free_hit(view, verdicts):
        yield f"{WITHOUT_FREE_HIT}, {verdict.chip}: {verdict.text}"
    yield from _overruled(view, verdicts, tables, squad_label)
    if view.unscheduled:
        yield (f"  no gameweek yet, scored in no week: {', '.join(view.unscheduled)} "
               f"(changes no verdict)")
    gains = {(w.chip.name, row.gw): row for w in view.windows for row in w.rows}
    chips = [w.chip.name for w in view.windows]
    moved = {gw for d in view.drift for gw in (d.scored, d.listed)}
    yield "  GW | " + " | ".join([*chips, f"top {CANDIDATES}", "double", "blank"])
    marked = False
    for week in view.weeks:
        if week.far and not marked:
            marked = True
            yield (f"  far weeks, past GW{view.horizon_end}: today's club ratings, player rates "
                   f"and GW{view.horizon_end} start chances held flat; in [] the figure the "
                   f"verdict reads, {FAR_SHRINK} of the way from an average opponent's")
        cells = [_gain_text(gains.get((name, week.gw)), blend) for name in chips]
        top = ", ".join(f"{blend[c.id].name}{'*' if c.owned else ''} {c.blend:.1f}"
                        for c in week.candidates)
        yield "  " + " | ".join([f"{week.gw}{'!' if week.gw in moved else ''}", *cells, top,
                                 ", ".join(week.doubles) or "-", ", ".join(week.blanks) or "-"])
    if view.start_doubts:
        doubts = ", ".join(f"{view.names[d.id]} {d.before:.2f} → {d.carried:.2f}"
                           for d in view.start_doubts)
        yield (f"  far weeks rest on these start chances, GW{view.horizon_end - 1} → "
               f"GW{view.horizon_end}, the last carried on: {doubts}")
    for gap in view.gaps:
        yield f"  not read: {gap}"
    for d in view.drift:
        yield f"  ! {d.match}: {_drift_text(d)}"


def _drift_text(drift: MatchDrift) -> str:
    where = f"has it in GW{drift.listed}" if drift.listed else "gives it no gameweek"
    if drift.scored is None:
        return f"scored in no week; the fixture list {where}, fixtures.json does not hold it"
    return f"scored in GW{drift.scored} only, from fixtures.json; the fixture list {where}"


def _gain_text(row: ChipWeek | None, blend: View) -> str:
    if row is None:
        return "-"

    def text(reading: Reading, named: bool) -> str:
        name = f"{blend[reading.captain].name} " if named and reading.captain is not None else ""
        return name + _pair(reading, row.far)

    raw = text(Reading(row.blend, row.prior, row.captain), True)
    return f"{raw} [{text(row.judged, row.judged.captain != row.captain)}]" if row.far else raw


def chip_window_dict(view: ChipWindowView, blend: View, tables: Sequence[ChipTable] = (),
                     squad_label: str = BEFORE_MOVES) -> dict:
    verdicts = window_verdicts(view, expiring_free_hit(tables)) if view.windows else ()
    return {
        "horizon_end": view.horizon_end,
        "squad": squad_label,
        "verdicts": [_verdict_dict(v) for v in verdicts],
        "verdicts_if_free_hit_fails": [_verdict_dict(v)
                                       for v in _without_free_hit(view, verdicts)],
        "overrules": list(_overruled(view, verdicts, tables, squad_label)) if verdicts else [],
        "windows": [{
            "chip": w.chip.name, "start": w.chip.start_event, "stop": w.chip.stop_event,
            "open": w.open, "rows": [_week_dict(r) for r in w.rows],
        } for w in view.windows],
        "weeks": [{
            "gw": week.gw, "far": week.far,
            "candidates": [{"id": c.id, "name": blend[c.id].name, "blend": round(c.blend, 3),
                            "prior": round(c.prior, 3), "owned": c.owned}
                           for c in week.candidates],
            "doubles": list(week.doubles), "blanks": list(week.blanks),
        } for week in view.weeks],
        "unscheduled": list(view.unscheduled),
        "fixture_drift": [{"match": d.match, "scored_gw": d.scored, "listed_gw": d.listed}
                          for d in view.drift],
        "not_read": list(view.gaps),
        "start_doubts": [{"id": d.id, "name": view.names[d.id], "before": d.before,
                          "carried": d.carried} for d in view.start_doubts],
        "dead_bench": [{"id": pid, "name": view.names[pid], "p_start": p}
                       for pid, p in view.dead_bench],
    }


def _week_dict(row: ChipWeek) -> dict:
    return {"gw": row.gw, "far": row.far, "blend": round(row.blend, 3),
            "prior": round(row.prior, 3), "captain": row.captain,
            "verdict_blend": round(row.judged.blend, 3),
            "verdict_prior": round(row.judged.prior, 3),
            "verdict_captain": row.judged.captain, "double": row.double,
            "ordinary": row.ordinary}


def _verdict_dict(v: WindowVerdict) -> dict:
    gate = v.gate and {"median": round(v.gate.median, 3), "blend": round(v.gate.blend, 3),
                       "prior": round(v.gate.prior, 3)}
    return {"chip": v.chip, "action": v.action, "reason": v.reason, "gw": v.week,
            "fallback_gw": v.fallback, "expiring": v.expiring, "expiring_from": v.expiring_from,
            "gate": gate, "this_week": v.this_week and _week_dict(v.this_week),
            "best_single": v.best_single and _week_dict(v.best_single),
            "given_up": [{"gw": gw, "to": chip} for gw, chip in v.given_up], "text": v.text}
