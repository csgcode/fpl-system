"""Building blocks for a study of past gameweeks: what was forecast, what
happened, what we owned, and what a squad would have scored.

A study starts from its written plan, and `open_study` returns the blocks as
methods. The first match result it hands out writes a line to the study log
(LOG). Rounds the model gate has not looked at yet stay closed: a gameweek
decided with a closed round in view is refused, and so are its results. The
guide is docs/studies.md.

Nothing in the weekly cycle reads this module. Money is in tenths of a
million, as FPL states it.
"""

from __future__ import annotations

import atexit
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from collections import Counter
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, replace
from functools import cached_property
from pathlib import Path
from types import MappingProxyType

from fpl import gate_rules, gates
from fpl.clock import utcnow
from fpl.decision_record import decision_commit, materialize, repo_root
from fpl.fielded import FieldedScore, score_lineup
from fpl.models import Bootstrap, EventLive, EventPicks, LiveStats, Position
from fpl.objective import (
    HORIZON,
    SHAPE,
    BandLow,
    Market,
    Row,
    best_lineup,
    captain_ranking,
    ft_next,
    load_band_low,
    prior_documents,
    rows_from_documents,
)
from fpl.payoff import FREE_HIT, TRANSFER_CHIPS, Unit, difference, estimate
from fpl.season_store import History
from fpl.service import load_cached_bootstrap
from fpl.state import MAX_GW, PlannedPicks, picks_from_ids
from fpl.store import SnapshotStore, live_final

__all__ = [
    "Account", "Fielded", "Forecast", "Study", "Unit", "Week",
    "difference", "estimate", "open_study", "selling_price",
]

FIRST_WEEK = 3
FIRST_ACCOUNT = 2
OPENING_BUDGET = 1000
UNSCORED = "unscored"
# Below the data folder. A test sets an absolute path, which replaces it.
LOG = Path("studies/opened.jsonl")
_LOG_KEYS = frozenset({"plan", "sha256", "committed", "released_through", "opened_at"})
_WRITE_IT_FIRST = ("write the question, the comparison and the reading rule "
                   "before opening a study")


@dataclass(frozen=True)
class Week:
    """A gameweek as it was decided, read from its decision commit. `blend`
    has a row for every player of that week's bootstrap; one outside `scored`
    had no forecast, so his EP is 0 and his status "unscored", which no
    transfer search buys. The rows carry the week weights `objective` reads
    from the files of that decision. A status can be newer than the forecast
    beside it."""

    gw: int
    commit: str
    blend: Mapping[int, Row]
    band: BandLow
    scored: frozenset[int]


@dataclass(frozen=True)
class Forecast:
    """What gameweek `week` forecast for `round`. `points`, `minutes` and
    `starts` are None together while the round is closed; `starts` is 2 for a
    player who started both matches of a double gameweek."""

    week: int
    round: int
    player: int
    name: str
    club: int
    position: Position
    price: int
    status: str
    ep: float
    p_start: float
    points: int | None
    minutes: int | None
    starts: int | None

    @property
    def ahead(self) -> int:
        return self.round - self.week


@dataclass(frozen=True)
class Account:
    """What the account owned before any transfer of `gw`. `paid` is each
    owned player's purchase price."""

    gw: int
    paid: Mapping[int, int]
    market: Market

    @property
    def squad(self) -> tuple[int, ...]:
        return tuple(sorted(self.paid))


@dataclass(frozen=True)
class Fielded:
    """`by_player` is what each of the eleven added after automatic
    substitutions, the armband counted; it sums to `score.points`."""

    picks: PlannedPicks
    score: FieldedScore
    by_player: Mapping[int, int]


def selling_price(paid: int, now: int) -> int:
    """FPL keeps half of a rise, rounded down to a tenth; a fall is lost whole."""
    return now if now <= paid else paid + (now - paid) // 2


def open_study(plan: Path | str, *, data: Path | str = Path("data")) -> Study:
    """Opens the study whose written plan is the file `plan`."""
    return Study(Path(plan), Path(data))


class Study:
    """Made by `open_study`."""

    def __init__(self, plan: Path, data: Path) -> None:
        self._data = data.resolve()
        self._repo = _repository(self._data)
        self._rel = self._data.relative_to(self._repo).as_posix()
        self._plan = _read_plan(plan, self._repo)
        self._last_round = gate_rules.spent_through(
            gates.last_look(self._data / "model" / "gates"))
        self._raw = SnapshotStore(self._data / "raw")
        # Kept until the process ends, not until the study is collected: a
        # History that outlived its folder would read as an empty season.
        self._folder = Path(tempfile.mkdtemp(prefix="fpl-study-"))
        atexit.register(shutil.rmtree, self._folder, ignore_errors=True)
        self._logged = False
        self._commits: dict[int, str] = {}
        self._weeks: dict[int, Week] = {}
        self._priors: dict[int, Mapping[int, Row]] = {}
        self._results: dict[int, Mapping[int, LiveStats]] = {}
        self._accounts: dict[int, Account] = {}

    @property
    def last_round(self) -> int:
        """The last round whose results may be read."""
        return self._last_round

    # -------------------------------------------------------- a past week

    def week(self, gw: int) -> Week:
        self._check_week(gw)
        if gw not in self._weeks:
            data = self._decided(gw)
            files = [f"players-{position.name}.json" for position in SHAPE]
            self._require_analysis(gw, [*files, "fixtures.json"])
            bootstrap = self._bootstrap(gw)
            documents = [
                document for name in files for document in json.loads(
                    (data / "analysis" / f"gw{gw}" / name).read_text(encoding="utf-8"))]
            band = load_band_low(SnapshotStore(data / "raw"), data / "analysis", gw)
            band = replace(band, weeks=MappingProxyType(dict(band.weeks)))
            rows = rows_from_documents(documents, bootstrap, band.week_weights)
            self._weeks[gw] = Week(
                gw=gw, commit=self._commits[gw], band=band, scored=frozenset(rows),
                blend=_with_unscored(rows, bootstrap, band.week_weights))
        return self._weeks[gw]

    def prior_only(self, gw: int) -> Mapping[int, Row]:
        """The second reading a transfer search needs, from the week's own
        inputs at prior weight 1.0. It is worked out by today's model, not the
        one in use when the gameweek was decided. The first call of a study
        builds a season store, which takes several seconds."""
        weights = self.week(gw).band.week_weights
        if gw not in self._priors:
            data = self._decided(gw)
            self._require_analysis(gw, [f"inputs-{position.name}.json" for position in SHAPE])
            bootstrap = self._bootstrap(gw)
            documents = prior_documents(SnapshotStore(data / "raw"), data / "analysis", gw,
                                        bootstrap, self._season, historical=True)
            self._priors[gw] = _with_unscored(
                rows_from_documents(documents, bootstrap, weights), bootstrap, weights)
        return self._priors[gw]

    # ------------------------------------------------------------ results

    def results(self, round_: int) -> Mapping[int, LiveStats]:
        if round_ < 1:
            raise ValueError(f"no round {round_}")
        if round_ > self._last_round:
            raise ValueError(f"round {round_} is not released: results are open "
                             f"through round {self._last_round}")
        if round_ not in self._results:
            if live_final(self._data / "raw", round_ + 1, round_) is None:
                raise ValueError(f"round {round_} has no final live stats under gw{round_ + 1}")
            live = EventLive.model_validate(
                self._raw.load(round_ + 1, f"event-live-e{round_}"))
            self._log_opening()
            self._results[round_] = MappingProxyType(live.by_id())
        return self._results[round_]

    @property
    def history(self) -> History:
        """Every match of the released rounds, for the readers that take a
        `History`. It holds results, so asking for it is logged."""
        self._log_opening()
        return self._season

    @cached_property
    def _season(self) -> History:
        """Built from links to the open gameweeks' files alone, so a closed
        round is not in the store at all."""
        raw = self._folder / "released" / "raw"
        for gw in range(1, self._last_round + 2):
            source = self._raw.dir(gw)
            names = ["bootstrap.json", "fixtures.json", "players", ".meta",
                     *(f"event-live-e{r}.json" for r in range(1, self._last_round + 1))]
            (raw / source.name).mkdir(parents=True)
            for name in names:
                if (source / name).exists():
                    (raw / source.name / name).symlink_to(source / name)
        return History("store", raw, self._folder / "season.sqlite")

    def forecasts(self, first: int = FIRST_WEEK, last: int | None = None) -> list[Forecast]:
        """One row per forecast player, decision week `first` to `last` and
        week ahead. `last` defaults to the last released round, or to `first`
        when that is later: the open week after it has forecasts and no
        results yet."""
        last = max(first, self._last_round) if last is None else last
        if first > last:
            return []
        self._check_week(first)
        self._check_week(last)
        return [row for gw in range(first, last + 1)
                for round_ in range(gw, min(gw + HORIZON - 1, MAX_GW) + 1)
                for row in self._forecast_rows(self.week(gw), round_)]

    def _forecast_rows(self, week: Week, round_: int) -> Iterable[Forecast]:
        stats = self.results(round_) if round_ <= self._last_round else None
        k = round_ - week.gw
        for pid in sorted(week.scored):
            row = week.blend[pid]
            points = minutes = starts = None
            if stats is not None:
                seen = stats.get(pid)
                points, minutes, starts = (
                    (seen.total_points, seen.minutes, seen.starts) if seen else (0, 0, 0))
            yield Forecast(
                week=week.gw, round=round_, player=pid, name=row.name, club=row.club,
                position=row.position, price=row.price, status=row.status, ep=row.ep(k),
                p_start=row.p_start_gw[k], points=points, minutes=minutes, starts=starts)

    # -------------------------------------------------------- the account

    def account(self, gw: int) -> Account:
        """Followed from the opening squad through every transfer on record,
        and refused where it disagrees with what FPL shows for a gameweek."""
        if gw < FIRST_ACCOUNT:
            raise ValueError(f"gw{gw}: the account starts at gw{FIRST_ACCOUNT}")
        self._check_open(gw)
        if gw not in self._accounts:
            paid, bank, free = self._followed(gw)
            now = self._prices(gw)
            sell = {pid: selling_price(price, now[pid]) for pid, price in paid.items()}
            self._accounts[gw] = Account(
                gw, MappingProxyType(paid),
                Market(MappingProxyType(sell), bank, free,
                       "purchase prices on record"))
        return self._accounts[gw]

    def _followed(self, gw: int) -> tuple[dict[int, int], int, int]:
        """(purchase prices, bank, free transfers) before gameweek `gw`."""
        paid = self._opening_squad()
        bank = OPENING_BUDGET - sum(paid.values())
        free = 1
        for n in range(FIRST_ACCOUNT, gw):
            fielded = self._picks(n)
            record = fielded.entry_history
            if record is None or record.bank is None or record.event_transfers is None:
                raise ValueError(f"gw{n}: the picks snapshot has no bank or transfer count")
            if fielded.active_chip != FREE_HIT:
                for transfer in self._transfers(n):
                    if transfer["element_out"] not in paid:
                        raise _squad_differs(n, {transfer["element_out"]})
                    del paid[transfer["element_out"]]
                    paid[transfer["element_in"]] = transfer["purchase_price"]
                    bank += transfer["selling_price"] - transfer["purchase_price"]
                if differs := set(paid) ^ {pick.element for pick in fielded.picks}:
                    raise _squad_differs(n, differs)
            if bank != record.bank:
                raise ValueError(f"gw{n}: the bank works out at {bank}, FPL has {record.bank}")
            if fielded.active_chip not in TRANSFER_CHIPS:
                free = ft_next(free=free, used=record.event_transfers)
        return paid, bank, free

    def _opening_squad(self) -> dict[int, int]:
        """GW1 has no picks snapshot: its squad is GW2's with the transfers of
        GW2 undone, at GW1 prices."""
        squad = {pick.element for pick in self._picks(FIRST_ACCOUNT).picks}
        for transfer in reversed(self._transfers(FIRST_ACCOUNT)):
            if transfer["element_in"] not in squad:
                raise _squad_differs(FIRST_ACCOUNT, {transfer["element_in"]})
            squad = squad - {transfer["element_in"]} | {transfer["element_out"]}
        price = self._prices(1)
        return {pid: price[pid] for pid in sorted(squad)}

    def _picks(self, gw: int) -> EventPicks:
        entry = self._data / "entry.json"
        team_id = json.loads(entry.read_text(encoding="utf-8")).get("team_id")
        if team_id is None:
            raise ValueError(f"{entry} has no team_id: there is no account to follow")
        name = f"picks-{team_id}-e{gw}"
        if not self._raw.exists(gw + 1, name):
            raise ValueError(f"gw{gw}: no picks snapshot of round {gw} under gw{gw + 1}; "
                             f"the account cannot be followed past gw{gw}")
        return EventPicks.model_validate(self._raw.load(gw + 1, name))

    def _transfers(self, gw: int) -> list[dict]:
        """The transfers FPL confirmed, in the order they were sent."""
        folder = self._data / "executor" / f"gw{gw}"
        records = [json.loads(path.read_text(encoding="utf-8"))
                   for path in sorted(folder.glob("make-transfers-*.json"))]
        return [transfer for record in records if record.get("verified") is True
                for transfer in record["payload"]["transfers"]]

    # ---------------------------------------------------- scoring a squad

    def field(self, week: Week, squad: Iterable[int], *, round: int) -> Fielded:
        """What `squad` scores in gameweek `round` with the lineup and captain
        `week` forecast as best for it. No chip and no transfer cost, and
        neither the budget nor the club limit is checked."""
        k = round - week.gw
        if not 0 <= k < HORIZON:
            raise ValueError(f"gw{week.gw} forecasts gw{week.gw} to gw{week.gw + HORIZON - 1}, "
                             f"not round {round}")
        ids = sorted(squad)
        if unknown := [pid for pid in ids if pid not in week.blend]:
            raise ValueError(f"ids not in gw{week.gw}'s bootstrap: {_listed(unknown)}")
        shape = Counter(week.blend[pid].position for pid in set(ids))
        if shape != SHAPE or len(ids) != sum(SHAPE.values()):
            raise ValueError(f"a squad is {sum(SHAPE.values())} different players, "
                             f"{_shape(SHAPE)}: this one has {_shape(shape)} from {len(ids)} ids")
        stats = self.results(round)
        lineup = best_lineup(ids, week.blend, k)
        captain, vice = (pid for pid, *_ in captain_ranking(lineup, week.blend, k, n=2))
        picks = picks_from_ids([*lineup.xi, *lineup.bench], captain=captain, vice=vice)
        score = score_lineup(picks, stats, {pid: week.blend[pid].position for pid in ids})
        return Fielded(picks, score, _by_player(picks, score, stats))

    # ----------------------------------------------------------- internals

    def _check_week(self, gw: int) -> None:
        if gw < FIRST_WEEK:
            raise ValueError(f"gw{gw} has no inputs files: weeks start at gw{FIRST_WEEK}")
        self._check_open(gw)

    def _check_open(self, gw: int) -> None:
        closed = self._last_round + 1
        if gw > closed:
            raise ValueError(f"gw{gw} was decided with results of round {closed} in view, "
                             f"which is not released; the last week open is gw{closed}")

    def _bootstrap(self, gw: int) -> Bootstrap:
        return load_cached_bootstrap(SnapshotStore(self._decided(gw) / "raw"), gw)

    def _prices(self, gw: int) -> dict[int, int]:
        return {player.id: player.now_cost for player in self._bootstrap(gw).elements}

    def _decided(self, gw: int) -> Path:
        """A data folder of gameweek `gw`'s own, holding its bootstrap and
        analysis as decided, and every week-weights file of that commit:
        `objective` falls back on an earlier gameweek's."""
        folder = self._folder / "decided" / f"gw{gw}"
        if gw not in self._commits:
            commit = decision_commit(self._repo, gw, decisions_rel=f"{self._rel}/decisions")
            if commit is None:
                raise ValueError(f"gw{gw} has no decision commit")
            raw, analysis, model = (f"{self._rel}/{name}" for name in (
                f"raw/gw{gw}/bootstrap.json", "analysis", "model"))
            held = _git(self._repo, "ls-tree", "-r", "--name-only", commit, "--",
                        raw, analysis, model)
            if held is None:
                raise ValueError(f"gw{gw}: git cannot list decision commit {commit[:12]}")
            names = held.decode().splitlines()
            if raw not in names:
                raise ValueError(f"gw{gw}: decision commit {commit[:12]} holds no {raw}")
            materialize(self._repo, commit, [
                name for name in names if name.startswith((raw, f"{analysis}/gw{gw}/"))
                or Path(name).name.startswith("week-weights")], folder)
            self._commits[gw] = commit
        return folder / self._rel

    def _require_analysis(self, gw: int, names: Iterable[str]) -> None:
        folder = f"analysis/gw{gw}"
        for name in names:
            if not (self._decided(gw) / folder / name).is_file():
                raise ValueError(f"gw{gw}: decision commit {self._commits[gw][:12]} holds no "
                                 f"{self._rel}/{folder}/{name}")

    def _log_opening(self) -> None:
        if not self._logged:
            _record_opening(self._data / LOG, self._plan, self._last_round)
            self._logged = True


def _with_unscored(rows: Mapping[int, Row], bootstrap: Bootstrap,
                   weights: tuple[float, ...]) -> Mapping[int, Row]:
    nothing = (0.0,) * HORIZON
    unscored = {
        player.id: Row(
            id=player.id, name=player.web_name, position=player.element_type, club=player.team,
            price=player.now_cost, status=UNSCORED, ep_gw=nothing, p_start0=0.0,
            uncertainty="", defcon_share=0.0, p_start_gw=nothing, week_weights=weights)
        for player in bootstrap.elements
        if player.element_type in SHAPE and player.id not in rows}
    return MappingProxyType({**rows, **unscored})


def _by_player(picks: PlannedPicks, score: FieldedScore,
               stats: Mapping[int, LiveStats]) -> Mapping[int, int]:
    came_on = {sub.out: sub.into for sub in score.auto_subs}
    eleven = [came_on.get(pick.id, pick.id) for pick in picks.in_position_order() if pick.starts]
    return MappingProxyType({
        pid: (stats[pid].total_points if pid in stats else 0) * (2 if pid == score.armband else 1)
        for pid in eleven})


def _squad_differs(gw: int, ids: Iterable[int]) -> ValueError:
    return ValueError(f"gw{gw}: the transfers on record do not give FPL's squad (differs on "
                      f"ids {_listed(sorted(ids))}); purchase prices cannot be worked out")


def _shape(counts: Mapping[Position, int]) -> str:
    return ", ".join(f"{counts.get(position, 0)} {position.name}" for position in SHAPE)


def _listed(ids: Iterable[int]) -> str:
    return ", ".join(map(str, ids))


# ------------------------------------------------------- the plan and the log


@dataclass(frozen=True)
class _Plan:
    """`committed`: HEAD holds the same bytes at that path, so the fingerprint
    can be turned back into a text."""

    name: str
    sha256: str
    committed: bool


def _git(repo: Path, *args: str) -> bytes | None:
    done = subprocess.run(["git", "-C", str(repo), *args], capture_output=True)
    return done.stdout if done.returncode == 0 else None


def _repository(data: Path) -> Path:
    try:
        repo = repo_root(data)
    except ValueError:
        raise ValueError(f"{data} is not inside a git repository: run from the repository "
                         "root, or pass data=") from None
    if (_git(repo, "rev-parse", "--is-shallow-repository") or b"").strip() == b"true":
        raise ValueError(f"{repo.name} is a shallow clone: its history does not show when each "
                         "gameweek was decided; run `git fetch --unshallow` first")
    return repo


def _read_plan(plan: Path, repo: Path) -> _Plan:
    if not plan.is_file():
        raise ValueError(f"no plan at {plan}: {_WRITE_IT_FIRST}")
    text = plan.read_bytes()
    if not text.strip():
        raise ValueError(f"{plan} is empty: {_WRITE_IT_FIRST}")
    if not plan.resolve().is_relative_to(repo):
        raise ValueError(f"{plan} is outside the repository {repo.name}: keep the plan where "
                         "git can hold it")
    name = plan.resolve().relative_to(repo).as_posix()
    return _Plan(name, hashlib.sha256(text).hexdigest(),
                 committed=_git(repo, "show", f"HEAD:{name}") == text)


def _record_opening(path: Path, plan: _Plan, released_through: int) -> None:
    """Adds a line unless the plan's latest one already says the same."""
    if not plan.committed:
        print(f"WARNING: {plan.name} is not committed as it stands: the log keeps a "
              "fingerprint of a text git does not hold", file=sys.stderr)
    text = path.read_text(encoding="utf-8") if path.is_file() else ""
    latest = next((line for line in reversed(_log_lines(path, text))
                   if line["plan"] == plan.name), None)
    if latest is not None:
        if latest["sha256"] != plan.sha256:
            print(f"WARNING: {plan.name} changed since it last opened results "
                  f"({latest['opened_at']})", file=sys.stderr)
        elif latest["released_through"] == released_through:
            return
    line = json.dumps({
        "plan": plan.name, "sha256": plan.sha256, "committed": plan.committed,
        "released_through": released_through, "opened_at": utcnow().isoformat()})
    path.parent.mkdir(parents=True, exist_ok=True)
    glue = "\n" if text and not text.endswith("\n") else ""
    with path.open("a", encoding="utf-8") as log:
        log.write(f"{glue}{line}\n")


def _log_lines(path: Path, text: str) -> list[dict]:
    lines = []
    for number, content in enumerate(text.splitlines(), start=1):
        try:
            line = json.loads(content)
        except json.JSONDecodeError:
            line = None
        if not isinstance(line, dict) or not _LOG_KEYS <= line.keys():
            raise ValueError(f"{path} line {number} is not one study opening: split or repair "
                             "it by hand")
        lines.append(line)
    return lines
