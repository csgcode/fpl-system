"""The chip window view (docs/ep-model.md §7): Triple Captain and Bench Boost
readings for every gameweek of the window that is open, or else the next to
open, with the squad held still. Read-only: it activates nothing and gives no
verdict.

Weeks inside the EP horizon use the views `objective` loaded, so they equal
its printed numbers. Later ("far") weeks apply the club ratings in
fixtures.json to the cached fixture list and score them with
`build_predictions`: ratings and rates held flat, the last judged start
probability carried forward. A match with no gameweek is scored in no week.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, replace
from pathlib import Path

from fpl.chips import _bench_ep, _used_in
from fpl.ep import (
    FixtureRow,
    FixturesDocument,
    build_predictions,
    force_prior_weight,
    load_fixtures,
)
from fpl.fixture_ratings import fixture_rows
from fpl.models import Bootstrap, Chip, Fixture
from fpl.objective import HORIZON, View, best_lineup, pool, position_inputs
from fpl.season_store import History
from fpl.service import load_cached_bootstrap
from fpl.state import MAX_GW, ChipUse
from fpl.store import SnapshotMissingError, SnapshotStore

WINDOW_CHIPS = ("3xc", "bboost")
CANDIDATES = 3
_ORDER_DP = 9


@dataclass(frozen=True)
class ChipWeek:
    """One gameweek's gain. `captain` is set for a Triple Captain: the best
    XI's captain on blend, whose own EP is the gain on both readings."""

    gw: int
    far: bool
    blend: float
    prior: float
    captain: int | None = None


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
class FixtureDrift:
    """Matches ("HOME v AWAY") of a horizon gameweek held by only one of
    fixtures.json, which the horizon EP rests on, and the fixture list."""

    gw: int
    rated_only: tuple[str, ...]
    listed_only: tuple[str, ...]


@dataclass(frozen=True)
class ChipWindowView:
    """`unscheduled` lists the matches with no gameweek. `gaps` says what
    could not be read; the weeks it leaves out have no row."""

    gw: int
    horizon_end: int
    windows: tuple[ChipWindow, ...]
    weeks: tuple[WeekContext, ...]
    unscheduled: tuple[str, ...]
    drift: tuple[FixtureDrift, ...]
    gaps: tuple[str, ...]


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
        return ChipWindowView(gw, horizon_end, (), (), (), (), ())
    names = {team.id: team.short_name for team in bootstrap.teams}
    rated = load_fixtures(analysis_root / f"gw{gw}" / "fixtures.json")
    listed, gaps = _fixture_list(store, gw)
    last = min(max(c.stop_event for c in chosen), MAX_GW)
    scored_to = horizon_end
    rows = list(rated.fixtures)
    if last > horizon_end and listed is not None:
        far_rows = _far_rows(rated, listed, names, range(horizon_end + 1, last + 1))
        document = rated.model_copy(update={"fixtures": rows + far_rows})
        try:
            blend, prior = extended_views(store, analysis_root, bootstrap, document, blend, prior,
                                          horizon=last - gw + 1, history=history)
        except ValueError as exc:
            gaps.append(f"GW{horizon_end + 1}–{last} not scored: {exc}")
        else:
            rows += far_rows
            scored_to = last
    elif last > horizon_end:
        gaps.append(f"GW{horizon_end + 1}–{last} not scored: no fixture list")

    def weeks_of(chip: Chip) -> range:
        return range(max(chip.start_event, gw), min(chip.stop_event, scored_to) + 1)

    windows = tuple(
        ChipWindow(chip, chip.start_event <= gw,
                   tuple(_chip_week(chip, squad, blend, prior, week, gw, horizon_end)
                         for week in weeks_of(chip)))
        for chip in chosen)
    counts = Counter((row.club, row.gw) for row in rows)
    clubs = sorted(names.values())
    buyable = sorted((pool(blend, prior) | set(squad)) & set(blend) & set(prior))
    weeks = tuple(
        WeekContext(week, week > horizon_end,
                    _candidates(buyable, squad, blend, prior, week - gw),
                    tuple(c for c in clubs if counts[(c, week)] > 1),
                    tuple(c for c in clubs if counts[(c, week)] == 0))
        for week in sorted({week for chip in chosen for week in weeks_of(chip)}))
    return ChipWindowView(
        gw, horizon_end, windows, weeks,
        tuple(sorted(_match(f, names) for f in listed or () if f.event is None)),
        () if listed is None else _drift(rated, listed, names, range(gw, horizon_end + 1)),
        tuple(gaps))


def extended_views(store: SnapshotStore, analysis_root: Path, bootstrap: Bootstrap,
                   fixtures: FixturesDocument, blend: View, prior: View, *, horizon: int,
                   history: History | None = None) -> tuple[View, View]:
    """The two views with each player's EP carried on to `horizon` gameweeks.
    The first HORIZON are the given views' own; the rest are scored from the
    analyst inputs on `fixtures`, rounded as `fpl ep` writes them."""
    far_blend: dict[int, tuple[float, ...]] = {}
    far_prior: dict[int, tuple[float, ...]] = {}
    for scored in position_inputs(store, analysis_root, fixtures.gw, bootstrap, history):
        for inputs, far in ((scored.inputs, far_blend),
                            (force_prior_weight(scored.inputs, 1.0), far_prior)):
            result = build_predictions(
                bootstrap, scored.summaries, fixtures, inputs, gw=fixtures.gw,
                allow_missing=scored.unjudged, history_from=scored.source, horizon=horizon)
            far.update((d["id"], tuple(d["ep_gw"][HORIZON:])) for d in result.to_documents())
    return _extend(blend, far_blend), _extend(prior, far_prior)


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


def _chip_week(chip: Chip, squad: Sequence[int], blend: View, prior: View, week: int, gw: int,
               horizon_end: int) -> ChipWeek:
    k, far = week - gw, week > horizon_end
    if chip.name == "bboost":
        return ChipWeek(week, far, _bench_ep(squad, blend, k), _bench_ep(squad, prior, k))
    captain = best_lineup(squad, blend, k).captain
    return ChipWeek(week, far, blend[captain].ep(k), prior[captain].ep(k), captain)


def _candidates(ids: Iterable[int], squad: Sequence[int], blend: View, prior: View,
                k: int) -> tuple[Candidate, ...]:
    ranked = sorted(ids, key=lambda pid: (-round(blend[pid].ep(k), _ORDER_DP), pid))
    return tuple(Candidate(pid, blend[pid].ep(k), prior[pid].ep(k), pid in squad)
                 for pid in ranked[:CANDIDATES])


def _match(fixture: Fixture, names: Mapping[int, str]) -> str:
    return f"{names[fixture.team_h]} v {names[fixture.team_a]}"


def _drift(rated: FixturesDocument, listed: Sequence[Fixture], names: Mapping[int, str],
           weeks: Iterable[int]) -> tuple[FixtureDrift, ...]:
    found = []
    for week in weeks:
        in_rated = {f"{r.club} v {r.opp}" for r in rated.fixtures
                    if r.gw == week and r.venue == "H"}
        in_list = {_match(f, names) for f in listed if f.event == week}
        if in_rated != in_list:
            found.append(FixtureDrift(week, tuple(sorted(in_rated - in_list)),
                                      tuple(sorted(in_list - in_rated))))
    return tuple(found)


# ----------------------------------------------------------- rendering

LABEL = "chip-window"


def chip_window_lines(view: ChipWindowView, blend: View) -> Iterable[str]:
    """One header line and a table row per gameweek; nothing when both chips
    are played."""
    if not view.windows:
        return
    heads = "; ".join(
        f"{w.chip.name} GW{w.chip.start_event}–{w.chip.stop_event} "
        f"({'open' if w.open else f'opens GW{w.chip.start_event}'})" for w in view.windows)
    yield (f"{LABEL}: {heads} — readings only, no verdict; squad before any move, "
           f"held still; gains blend / prior-only; top {CANDIDATES} = best blend EP that week, "
           f"* owned")
    gains = {(w.chip.name, row.gw): row for w in view.windows for row in w.rows}
    chips = [w.chip.name for w in view.windows]
    yield "  GW | " + " | ".join([*chips, f"top {CANDIDATES}", "double", "blank"])
    marked = False
    for week in view.weeks:
        if week.far and not marked:
            marked = True
            yield (f"  far weeks, past GW{view.horizon_end}: today's club ratings, player rates "
                   f"and GW{view.horizon_end} start chances held flat")
        cells = [_gain_text(gains.get((name, week.gw)), blend) for name in chips]
        top = ", ".join(f"{blend[c.id].name}{'*' if c.owned else ''} {c.blend:.1f}"
                        for c in week.candidates)
        yield "  " + " | ".join([str(week.gw), *cells, top, ", ".join(week.doubles) or "-",
                                 ", ".join(week.blanks) or "-"])
    for gap in view.gaps:
        yield f"  not read: {gap}"
    if view.unscheduled:
        yield f"  no gameweek yet, scored in no week: {', '.join(view.unscheduled)}"
    for d in view.drift:
        yield (f"  GW{d.gw} fixtures differ — scored from fixtures.json; only there: "
               f"{', '.join(d.rated_only) or 'none'}; only in the fixture list: "
               f"{', '.join(d.listed_only) or 'none'}")


def _gain_text(row: ChipWeek | None, blend: View) -> str:
    if row is None:
        return "-"
    name = f"{blend[row.captain].name} " if row.captain is not None else ""
    return f"{name}{row.blend:+.3f} / {row.prior:+.3f}"


def chip_window_dict(view: ChipWindowView, blend: View) -> dict:
    return {
        "horizon_end": view.horizon_end,
        "windows": [{
            "chip": w.chip.name, "start": w.chip.start_event, "stop": w.chip.stop_event,
            "open": w.open,
            "rows": [{"gw": r.gw, "far": r.far, "blend": round(r.blend, 3),
                      "prior": round(r.prior, 3), "captain": r.captain} for r in w.rows],
        } for w in view.windows],
        "weeks": [{
            "gw": week.gw, "far": week.far,
            "candidates": [{"id": c.id, "name": blend[c.id].name, "blend": round(c.blend, 3),
                            "prior": round(c.prior, 3), "owned": c.owned}
                           for c in week.candidates],
            "doubles": list(week.doubles), "blanks": list(week.blanks),
        } for week in view.weeks],
        "unscheduled": list(view.unscheduled),
        "fixture_drift": [{"gw": d.gw, "fixtures_json_only": list(d.rated_only),
                           "fixture_list_only": list(d.listed_only)} for d in view.drift],
        "not_read": list(view.gaps),
    }
