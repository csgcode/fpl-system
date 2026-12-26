"""Backtest harness: re-scores past rounds from exactly what production read
before each deadline.

A round loads only when nothing in it could carry the outcome and nothing
is guessed: every model input was fetched before the deadline, this
season's history holds only earlier rounds, every judged player has
history, the actuals are final, and the inputs on disk still match the
round's decision commit. A loaded round is then scored under a model
variant, one line per (player, round), exactly as the calibration ledger
scores what `fpl ep` would have written. Its club ratings are the saved
fixtures.json, or, on request, rated afresh from what the round knew, so a
change to the ratings themselves can be judged.

Which rounds a changed model may be scored on is limited, because a round
looked at while a change was being shaped can no longer test it. Rounds up to
the last look are spent and free to develop on. Later ones are read for a
changed model only by the verdict run of the next look (`--record-all`),
which judges the manifest's candidates by fpl/gate_rules.py and writes each
record once (fpl/gates.py); any other run on them compares predictions alone.
The unchanged model may be scored on any round.
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
import math
import re
import shlex
import subprocess
import sys
from collections.abc import Callable, Hashable, Mapping, Sequence, Set
from dataclasses import asdict, dataclass, field, fields, replace
from datetime import datetime, timezone
from itertools import product
from pathlib import Path
from types import NoneType
from typing import Any, TypeVar, get_args, get_type_hints

from fpl import calibrate, ep, fixture_ratings, gate_protocol, gate_rules, gates
from fpl.calibrate import Aggregate, PlayerLine, PlayerPrediction
from fpl.consistency import RETURN_POINTS
from fpl.decision_record import decision_commit, drifted, record_predictions, repo_root
from fpl.ep import (
    DEFAULT_CONFIG,
    FixturesDocument,
    InputsDocument,
    ModelConfig,
    build_predictions,
    load_fixtures,
    load_inputs,
    prior_minutes,
)
from fpl.gate_protocol import Due, Terms
from fpl.gate_rules import Panel, Reading
from fpl.gates import GateRecord, ManifestEntry, signed, value_text
from fpl.models import (
    PLAYING_POSITIONS,
    Bootstrap,
    ElementSummary,
    EventLive,
    HistorySource,
    Position,
)
from fpl.season_store import History, add_history_arguments
from fpl.service import load_cached_bootstrap
from fpl.state import MAX_GW, MIN_GW
from fpl.store import SnapshotStore, live_final

POSITIONS = (Position.GKP, Position.DEF, Position.MID, Position.FWD)
INPUTS_POLICIES = ("keep", "drop_promoted", "drop_no_history")

P4_BINS = 5
P4_BASE_RATE = "leave-one-round-out"
P4_STARTER_P_START = 0.5

ANALYSIS_ROOT = Path("data/analysis")
DECISIONS_ROOT = Path("data/decisions")
RETRO_ROOT = Path("data/retro")
MAX_SWEEP_KEYS = 2
ERROR_TOLERANCE = 1e-9
CLUB_HALF_LIFE = "club_half_life_matches"

GridValue = TypeVar("GridValue", bound=Hashable)


@dataclass(frozen=True)
class RoundData:
    gw: int
    commit: str | None
    deadline: datetime
    bootstrap: Bootstrap
    summaries: dict[int, ElementSummary]
    fixtures: FixturesDocument
    inputs: dict[Position, InputsDocument]
    live: EventLive | None
    promoted: frozenset[str]
    final_basis: str | None
    history_from: HistorySource
    warnings: tuple[str, ...] = ()
    rating_inputs: fixture_ratings.RatingInputs | None = None
    undecided: str | None = None


class DriftedInputs(ValueError):
    """A round's files differ from its decision commit. `restore` says how to
    get the decided ones back."""

    def __init__(self, gw: int, commit: str, changed: Sequence[str], restore: str) -> None:
        self.what = f"gw{gw} inputs differ from decision commit {commit[:12]}: {', '.join(changed)}"
        self.restore = restore
        super().__init__(f"{self.what} — restore them, or pass --no-drift-check to score the "
                         "files on disk")

    @property
    def for_a_look(self) -> str:
        return f"{self.what}. A look needs the decided files: {self.restore}"


def load_round(
    *,
    data_root: Path,
    analysis_root: Path,
    actuals_root: Path,
    gw: int,
    decisions_root: Path | None = None,
    drift_check: bool = True,
    history: History | None = None,
    rerate: bool = False,
    outcomes: bool = True,
) -> RoundData:
    """Round `gw` as production saw it before its deadline, with its final
    actuals. Raises ValueError naming the file on any leak, missing or
    non-final actuals, drift from the decision commit, or an inputs id with
    no history in `history` (default: the gw `gw` cached summaries).

    From the season store, the summaries are what `fpl ep` reads: the gw
    `gw` shortlist plus the round's inputs ids, with match rows of rounds
    before `gw` only. With `rerate`, the round also carries what
    `fixtures-rate` read for it, so its fixtures can be rated again. Without
    `outcomes` the round's results are neither read nor required, and it can
    be predicted but not scored."""
    history = history or History("summaries", data_root)
    store = SnapshotStore(data_root)
    bootstrap = load_cached_bootstrap(store, gw)
    deadline = bootstrap.deadline_for(gw)
    if deadline is None:
        raise ValueError(f"gw{gw} bootstrap has no event {gw} deadline")
    round_dir = analysis_root / f"gw{gw}"
    inputs = {pos: load_inputs(round_dir / f"inputs-{pos.name}.json") for pos in POSITIONS}
    fixtures = load_fixtures(round_dir / fixture_ratings.JSON_FILENAME)
    judged = [entry.id for doc in inputs.values() for entry in doc.players]
    wanted = [p.id for p in bootstrap.elements if p.element_type in PLAYING_POSITIONS] + judged
    summaries = history.summaries(gw, wanted, pinned=judged)
    _check_history(summaries, judged, gw, history.source)
    priors_path = analysis_root / fixture_ratings.PRIORS_FILENAME
    promoted = fixture_ratings.load_priors(priors_path).promoted

    names = ["bootstrap", *(["fixtures"] if store.exists(gw, "fixtures") else [])]
    if history.source == "summaries":
        _check_summaries_predate(summaries, gw, store)
        names += [f"players/summary-{pid}" for pid in summaries]
    _check_fetched_before(store, gw, names, deadline)
    rating_inputs = (_load_rating_inputs(store, gw, priors_path, analysis_root, history)
                     if rerate else None)
    live, final_basis = _load_final_actuals(actuals_root, gw) if outcomes else (None, None)

    warnings: list[str] = []
    commit, undecided = None, f"gw{gw} inputs were not checked against a decision commit"
    if drift_check:
        commit, undecided = _check_drift(
            data_root, analysis_root, decisions_root or analysis_root.parent / "decisions", gw,
            warnings, with_priors=rerate)
    return RoundData(gw=gw, commit=commit, deadline=deadline, bootstrap=bootstrap,
                     summaries=summaries, fixtures=fixtures, inputs=inputs, live=live,
                     promoted=promoted, final_basis=final_basis,
                     history_from=history.source, warnings=tuple(warnings),
                     rating_inputs=rating_inputs, undecided=undecided)


def _load_rating_inputs(store: SnapshotStore, gw: int, priors_path: Path, analysis_root: Path,
                        history: History) -> fixture_ratings.RatingInputs:
    try:
        return fixture_ratings.load_inputs(store, gw, priors_path=priors_path,
                                           analysis_root=analysis_root, history=history)
    except fixture_ratings.RatingRefusal as exc:
        raise ValueError(f"{exc}; {exc.hint}" if exc.hint else str(exc)) from None


def _needs_rerating(saved: Sequence[FixturesDocument], *configs: ModelConfig) -> bool:
    """Whether some saved fixtures.json was rated at another club half-life
    than one of `configs`. A comparison then re-rates every round for both of
    its sides, so that only the setting differs between them."""
    return any(document.club_half_life_matches != config.club_half_life_matches
               for document in saved for config in configs)


def round_fixtures(data: RoundData, config: ModelConfig, *,
                   rerate: bool = False) -> FixturesDocument:
    """The fixtures.json the round is scored on: the saved one, or, with
    `rerate`, the one `fixtures-rate` would have written for it at the
    config's club half-life."""
    if rerate:
        if data.rating_inputs is None:
            raise ValueError(f"gw{data.gw} was loaded without its rating inputs")
        run = fixture_ratings.rate(data.rating_inputs, half_life=config.club_half_life_matches)
        return ep.parse_fixtures(fixture_ratings.fixtures_document(run),
                                 label=f"gw{data.gw} re-rated fixtures")
    if data.fixtures.club_half_life_matches != config.club_half_life_matches:
        raise ValueError(
            f"gw{data.gw}'s saved fixtures.json has club half-life "
            f"{value_text(data.fixtures.club_half_life_matches)}, not "
            f"{value_text(config.club_half_life_matches)} — pass --rerate-fixtures to rate every "
            "round again")
    return data.fixtures


class BacktestLine(PlayerLine):
    round: int
    club: str
    promoted: bool
    no_history: bool
    p4: float | None = None


@dataclass(frozen=True)
class RoundScore:
    lines: tuple[BacktestLine, ...]
    warnings: tuple[str, ...]


def strip_attack_mult(inputs: InputsDocument, ids: Set[int]) -> InputsDocument:
    """`inputs` with the analyst's `attack_mult` removed from the rows of
    `ids`, their other overrides kept. A row left with no override loses its
    reason too, as an analyst row without overrides carries none."""
    players = []
    for row in inputs.players:
        if row.id in ids and row.overrides is not None and row.overrides.attack_mult is not None:
            overrides = row.overrides.model_copy(update={"attack_mult": None})
            row = row.model_copy(update=(
                {"overrides": None, "reason": None} if overrides.is_empty()
                else {"overrides": overrides}))
        players.append(row)
    return inputs.model_copy(update={"players": players})


@dataclass(frozen=True)
class RoundPredictions:
    predictions: tuple[PlayerPrediction, ...]
    no_history: dict[int, bool]
    p4: dict[int, float]
    warnings: tuple[str, ...]


def predict_round(data: RoundData, config: ModelConfig = DEFAULT_CONFIG, *,
                  inputs_policy: str = "keep", rerate: bool = False) -> RoundPredictions:
    """Every judged player of the round predicted under `config`, with no
    result read. An a/d player above the coverage floor with no inputs row is
    left out and named in the warnings rather than refused: the round's
    inputs are fixed history.

    `inputs_policy` edits the analyst's inputs before scoring: `keep` leaves
    them; `drop_promoted` strips `attack_mult` from players of promoted clubs
    and `drop_no_history` from players whose prior is the league mean.
    `rerate`: see `round_fixtures`."""
    fixtures = round_fixtures(data, config, rerate=rerate)
    stripped = _policy_ids(data, inputs_policy)
    warnings = list(data.warnings)
    predictions: list[PlayerPrediction] = []
    no_history: dict[int, bool] = {}
    p4: dict[int, float] = {}
    for position in POSITIONS:
        inputs = data.inputs[position]
        if not inputs.players:
            continue
        if stripped:
            inputs = strip_attack_mult(inputs, stripped)
        result = build_predictions(
            data.bootstrap, data.summaries, fixtures, inputs, gw=data.gw,
            allow_missing=_uncovered(data.bootstrap, position, inputs), config=config,
            history_from=data.history_from,
        )
        warnings += result.warnings
        for doc in result.to_documents():
            predictions.append(PlayerPrediction.model_validate({**doc, "position": position}))
            no_history[doc["id"]] = doc["rates"]["prior_source"] == "league_mean"
            p4[doc["id"]] = doc["p4_gw"][0]
    if not predictions:
        raise ValueError(f"gw{data.gw} has no inputs rows to score")
    return RoundPredictions(tuple(predictions), no_history, p4, tuple(warnings))


def score_round(data: RoundData, config: ModelConfig = DEFAULT_CONFIG, *,
                inputs_policy: str = "keep", rerate: bool = False) -> RoundScore:
    """The round's predictions (`predict_round`) against its final points."""
    if data.live is None:
        raise ValueError(f"gw{data.gw} was loaded without its results and cannot be scored")
    made = predict_round(data, config, inputs_policy=inputs_policy, rerate=rerate)
    warnings = list(made.warnings)
    report = calibrate.build_report(made.predictions, data.live, match_round=data.gw)
    if report.unmatched_prediction_ids:
        warnings.append(f"gw{data.gw}: no actuals row for id(s) "
                        + ", ".join(map(str, report.unmatched_prediction_ids))
                        + " — not scored")
    lines = tuple(
        BacktestLine(**line.model_dump(), round=data.gw, club=line.team,
                     promoted=line.team in data.promoted, no_history=made.no_history[line.id],
                     p4=made.p4[line.id])
        for line in report.players
    )
    return RoundScore(lines=lines, warnings=tuple(warnings))


@dataclass(frozen=True)
class GroupComparison:
    n: int
    baseline: Aggregate
    variant: Aggregate
    delta_mae: float
    delta_mse: float


@dataclass(frozen=True)
class Comparison:
    """A variant against the baseline on the same (round, id) lines. The
    rules read `reading` only; the absolute-error figures, positions and
    slices are for information. The deltas come from the unrounded per-line
    differences, the aggregates are rounded for display. A slice with no
    lines is None. `judgment` is set only at a look."""

    n: int
    baseline: Aggregate
    variant: Aggregate
    delta_mae: float
    round_deltas: dict[int, float]
    round_wins: tuple[int, int]
    by_position: dict[str, GroupComparison]
    slices: dict[str, GroupComparison | None]
    reading: Reading
    judgment: gate_rules.Judgment | None = None
    p4: dict[str, P4Calibration] = field(default_factory=dict)

    @property
    def beats(self) -> bool:
        return self.judgment is not None and self.judgment.verdict == gate_rules.PASS


@dataclass(frozen=True)
class ReliabilityBin:
    lower: float
    upper: float
    n: int
    mean_p4: float | None
    observed: float | None


@dataclass(frozen=True)
class P4Calibration:
    """How well one position's P(≥4 points) forecast the rounds it
    returned. `base_rate_brier` scores a forecast of the position's return
    rate in the other rounds (leave-one-round-out, so a round never
    forecasts itself); `skill` = 1 − p4_brier / base_rate_brier, positive
    when p4 beats it. Both are None for a position seen in one round only.

    Over all lines, skill mostly rewards p4 for knowing who plays. `starters`
    repeats the scoring on the lines with p_start ≥ P4_STARTER_P_START, base
    rate taken from those lines only, so its skill measures whether p4 ranks
    likely starters by how often they return. None when no line qualifies."""

    n: int
    p4_brier: float
    base_rate_brier: float | None
    skill: float | None
    reliability: tuple[ReliabilityBin, ...]
    base_rate: str = P4_BASE_RATE
    starters: P4Calibration | None = None


def p4_calibration(lines: Sequence[BacktestLine]) -> dict[str, P4Calibration]:
    """Per position, the lines carrying a p4 judged against the outcome
    actual ≥ RETURN_POINTS: Brier score, the leave-one-round-out base-rate
    Brier, skill, and P4_BINS equal-width reliability bins; the same for the
    likely-starter subset under `starters`."""
    groups: dict[str, list[BacktestLine]] = {}
    for line in lines:
        if line.p4 is not None:
            groups.setdefault(line.position, []).append(line)
    calibration = {}
    for pos in _positions(groups):
        starters = [line for line in groups[pos] if line.p_start >= P4_STARTER_P_START]
        calibration[pos] = replace(_p4_position(groups[pos]),
                                   starters=_p4_position(starters) if starters else None)
    return calibration


def _p4_position(lines: list[BacktestLine]) -> P4Calibration:
    def hit(line: BacktestLine) -> int:
        return int(line.actual >= RETURN_POINTS)

    n = len(lines)
    brier = sum((line.p4 - hit(line)) ** 2 for line in lines) / n
    by_round = _by_round(lines)
    base_brier = skill = None
    if len(by_round) > 1:
        squared = 0.0
        for r, held_out in by_round.items():
            others = [line for line in lines if line.round != r]
            rate = sum(map(hit, others)) / len(others)
            squared += sum((rate - hit(line)) ** 2 for line in held_out)
        base_brier = squared / n
        skill = None if base_brier == 0 else 1 - brier / base_brier
    bins: list[list[BacktestLine]] = [[] for _ in range(P4_BINS)]
    for line in lines:
        bins[min(int(line.p4 * P4_BINS), P4_BINS - 1)].append(line)
    reliability = tuple(
        ReliabilityBin(
            lower=i / P4_BINS, upper=(i + 1) / P4_BINS, n=len(members),
            mean_p4=sum(line.p4 for line in members) / len(members) if members else None,
            observed=sum(map(hit, members)) / len(members) if members else None,
        )
        for i, members in enumerate(bins)
    )
    return P4Calibration(n=n, p4_brier=brier, base_rate_brier=base_brier, skill=skill,
                         reliability=reliability)


def p4_document(calibration: Mapping[str, P4Calibration]) -> dict[str, Any]:
    return {pos: asdict(c) for pos, c in calibration.items()}


SLICES: dict[str, Callable[[BacktestLine], bool]] = {
    "promoted": lambda line: line.promoted,
    "no_history": lambda line: line.no_history,
}

Pair = tuple[BacktestLine, BacktestLine]


def compare(baseline: Sequence[BacktestLine], variant: Sequence[BacktestLine], *,
            terms: Terms | None = None) -> Comparison:
    """Pairs the two sides on (round, id) and reads the squared-error
    statistics. With `terms`, only the scored rounds count and the
    comparison carries a verdict; without, the figures are at the ordinary
    level and there is none. Raises ValueError on unpaired or duplicate
    lines."""
    if terms is not None:
        baseline, variant = ([line for line in side if line.round in terms.scored_rounds]
                             for side in (baseline, variant))
    base_by_key = _keyed(baseline, "baseline")
    variant_by_key = _keyed(variant, "variant")
    if base_by_key.keys() != variant_by_key.keys():
        only_base = sorted(base_by_key.keys() - variant_by_key.keys())
        only_variant = sorted(variant_by_key.keys() - base_by_key.keys())
        raise ValueError("unpaired lines (round, id): baseline only "
                         f"{only_base or 'none'}, variant only {only_variant or 'none'}")
    if not base_by_key:
        raise ValueError("no lines to compare")
    pairs = [(base_by_key[k], variant_by_key[k]) for k in sorted(base_by_key)]
    panel = Panel([b.round for b, _ in pairs], [b.id for b, _ in pairs],
                  [b.club for b, _ in pairs], [b.actual for b, _ in pairs],
                  [b.predicted for b, _ in pairs])
    predicted = [v.predicted for _, v in pairs]
    judgment = None if terms is None else gate_rules.judge(
        panel, predicted, kind=terms.kind, level=terms.level,
        scored_rounds=terms.scored_rounds, fresh_rounds=terms.fresh_rounds)
    everyone = _group(pairs, lambda line: True)
    round_deltas = {r: _group(pairs, lambda line, r=r: line.round == r).delta_mae
                    for r in sorted({b.round for b, _ in pairs})}
    return Comparison(
        n=len(pairs),
        baseline=everyone.baseline,
        variant=everyone.variant,
        delta_mae=everyone.delta_mae,
        round_deltas=round_deltas,
        round_wins=(sum(value < 0 for value in round_deltas.values()), len(round_deltas)),
        by_position={
            position: _group(pairs, lambda line, position=position: line.position == position)
            for position in _positions(b.position for b, _ in pairs)},
        slices={name: _group(pairs, member) for name, member in SLICES.items()},
        reading=(panel.read(predicted, gate_rules.RULES.level) if judgment is None
                 else judgment.reading),
        judgment=judgment,
        p4=p4_calibration([v for _, v in pairs]),
    )


def cross_validate(
    lines_by_value: Mapping[GridValue, Sequence[BacktestLine]],
) -> tuple[list[BacktestLine], dict[int, GridValue]]:
    """Leave-one-round-out selection over a grid, in grid order (the
    mapping's order). For each held-out round, the value with the lowest
    mean squared error over the other rounds is picked, ties (within ERROR_TOLERANCE,
    so float noise never decides) to the earlier grid entry, and its lines
    for the held-out round become that round's CV lines. Returns the CV
    lines and the pick per round.

    A fold trains on later rounds for an earlier held-out round. That is
    acceptable for a hyper-parameter: LORO measures the selection
    procedure, not the exact constant shipped."""
    if not lines_by_value:
        raise ValueError("no grid values to cross-validate")
    by_value = {value: _by_round(lines) for value, lines in lines_by_value.items()}
    rounds = sorted(next(iter(by_value.values())))
    for value, per_round in by_value.items():
        if sorted(per_round) != rounds:
            raise ValueError(f"grid value {value!r} covers rounds {sorted(per_round)}, "
                             f"expected {rounds}")
    if len(rounds) < 2:
        raise ValueError(f"leave-one-round-out needs at least two rounds, got {rounds}")

    cv_lines: list[BacktestLine] = []
    picks: dict[int, GridValue] = {}
    for held_out in rounds:
        best, least = None, math.inf
        for value, per_round in by_value.items():
            training = [line for r in rounds if r != held_out for line in per_round[r]]
            error = sum(line.error ** 2 for line in training) / len(training)
            if error < least - ERROR_TOLERANCE:
                best, least = value, error
        picks[held_out] = best
        cv_lines += by_value[best][held_out]
    return cv_lines, picks


def ship_value(picks: Mapping[int, GridValue], grid: Sequence[GridValue]) -> GridValue:
    """The value a sweep suggests: the most frequent LORO pick, ties to the
    earlier grid entry."""
    if not picks:
        raise ValueError("no picks to choose a ship value from")
    outside = [value for value in picks.values() if value not in grid]
    if outside:
        raise ValueError(f"pick(s) {outside!r} not in the grid {list(grid)!r}")
    counts = {value: 0 for value in grid}
    for value in picks.values():
        counts[value] += 1
    return max(grid, key=counts.__getitem__)


def _by_round(lines: Sequence[BacktestLine]) -> dict[int, list[BacktestLine]]:
    per_round: dict[int, list[BacktestLine]] = {}
    for line in lines:
        per_round.setdefault(line.round, []).append(line)
    return per_round


def _keyed(lines: Sequence[BacktestLine], side: str) -> dict[tuple[int, int], BacktestLine]:
    keyed: dict[tuple[int, int], BacktestLine] = {}
    for line in lines:
        key = (line.round, line.id)
        if key in keyed:
            raise ValueError(f"duplicate {side} line (round, id) {key}")
        keyed[key] = line
    return keyed


def _positions(seen) -> list[str]:
    present = set(seen)
    ordered = [p.name for p in POSITIONS if p.name in present]
    return ordered + sorted(present - set(ordered))


def _group(pairs: list[Pair],
           member: Callable[[BacktestLine], bool]) -> GroupComparison | None:
    chosen = [(b, v) for b, v in pairs if member(b)]
    if not chosen:
        return None
    n = len(chosen)
    return GroupComparison(
        n=n,
        baseline=calibrate.aggregate([b for b, _ in chosen]),
        variant=calibrate.aggregate([v for _, v in chosen]),
        delta_mae=sum(abs(v.error) - abs(b.error) for b, v in chosen) / n,
        delta_mse=sum(v.error ** 2 - b.error ** 2 for b, v in chosen) / n,
    )


def _policy_ids(data: RoundData, policy: str) -> frozenset[int]:
    if policy == "keep":
        return frozenset()
    if policy == "drop_promoted":
        teams = data.bootstrap.team_by_id()
        return frozenset(p.id for p in data.bootstrap.elements
                         if teams[p.team].short_name in data.promoted)
    if policy == "drop_no_history":
        # The same test as a line's `no_history` (prior_source == "league_mean"),
        # so the stripped players and the no_history slice are the same set.
        ids = {entry.id for doc in data.inputs.values() for entry in doc.players}
        return frozenset(pid for pid in ids
                         if prior_minutes(data.summaries[pid].history_past) == 0)
    raise ValueError(f"unknown inputs policy {policy!r}; "
                     f"expected one of {', '.join(INPUTS_POLICIES)}")


def _uncovered(bootstrap: Bootstrap, position: Position,
               inputs: InputsDocument) -> frozenset[int]:
    judged = {entry.id for entry in inputs.players}
    return frozenset(
        p.id for p in bootstrap.elements
        if p.element_type == position and p.id not in judged
        and p.now_cost > ep.COVERAGE_PRICE_FLOOR_TENTHS and p.status in ep.COVERAGE_STATUSES
    )


def _check_history(summaries: Mapping[int, ElementSummary], judged: Sequence[int], gw: int,
                   source: HistorySource) -> None:
    """Refuses a round where an inputs id has no history: build_predictions
    would score him on league-mean priors and say so only in a warning."""
    missing = sorted(set(judged) - set(summaries))
    if not missing:
        return
    if source == "store":
        where = "the season store"
        remedy = ("fetch their past seasons in the current gameweek with "
                  "'summaries --gw <current gw> --missing-past' (the next read syncs it "
                  "into the store)")
    else:
        where = f"the gw{gw} cached summaries"
        remedy = "read the season store instead (--history-from store)"
    raise ValueError(
        f"gw{gw}: {len(missing)} inputs id(s) have no history in {where} "
        f"({', '.join(map(str, missing))}) — they would be scored on league-mean priors; "
        f"{remedy}")


def _check_summaries_predate(summaries: dict[int, ElementSummary], gw: int,
                             store: SnapshotStore) -> None:
    for pid, summary in summaries.items():
        rounds = [row.round for row in summary.history if row.round is not None]
        if rounds and max(rounds) >= gw:
            path = store.path(gw, f"players/summary-{pid}")
            raise ValueError(f"leak: {path} holds round {max(rounds)}, "
                             f"not only rounds before gw{gw}")


def _check_fetched_before(store: SnapshotStore, gw: int, names: list[str],
                          deadline: datetime) -> None:
    for name in names:
        fetched = store.fetched_at(gw, name)
        if fetched is None:
            raise ValueError(f"leak check: {store.path(gw, name)} has no recorded fetch time, "
                             f"so it cannot be shown to predate the gw{gw} deadline "
                             f"{deadline.isoformat()}")
        if fetched >= deadline:
            raise ValueError(f"leak: {store.path(gw, name)} was fetched {fetched.isoformat()}, "
                             f"after the gw{gw} deadline {deadline.isoformat()}")


def _load_final_actuals(actuals_root: Path, gw: int) -> tuple[EventLive, str]:
    """Round `gw`'s event-live snapshot and the basis of its proof of
    finality, by the one rule every reader shares (store.live_final)."""
    store = SnapshotStore(actuals_root)
    name = f"event-live-e{gw}"
    path = store.path(gw + 1, name)
    if not path.is_file():
        raise ValueError(f"no actuals for round {gw}: {path} is missing — fetch it with "
                         f"{_fetch_results(gw)}")
    proof = live_final(actuals_root, gw + 1, gw)
    if proof is None:
        raise ValueError(
            f"{path} is not final: its sidecar has no `final` key and no kept bootstrap of "
            f"gw{gw + 1} or later, fetched at or before it, shows event {gw} data_checked "
            f"— refetch with {_fetch_results(gw)} --force"
        )
    return EventLive.model_validate(store.load(gw + 1, name)), proof.basis


def _fetch_results(gw: int) -> str:
    return f"fpl event-live --gw {gw + 1} --round {gw}"


def _check_drift(data_root: Path, analysis_root: Path, decisions_root: Path, gw: int,
                 warnings: list[str], *,
                 with_priors: bool = False) -> tuple[str | None, str | None]:
    """The round's decision commit, and why its inputs cannot be vouched for
    against it (None when they can): a round no look has released is scored
    only on inputs known to be the decided ones. Raises ValueError when a
    file differs from the commit."""
    try:
        repo = repo_root(analysis_root.resolve())
    except ValueError:
        why = (f"{analysis_root} is not inside a git repository — "
               f"gw{gw} inputs not checked for drift from the decision commit")
        warnings.append(why)
        return None, why
    decisions = _relative(decisions_root, repo)
    if decisions is None:
        raise ValueError(f"{decisions_root} is outside the repository {repo}, so gw{gw} inputs "
                         f"cannot be checked against its decision commit — pass "
                         f"--no-drift-check to score the files on disk")
    sha = decision_commit(repo, gw, decisions)
    if sha is None:
        why = f"gw{gw} has no decision commit — inputs not checked for drift"
        warnings.append(why)
        return None, why
    raw = _relative(data_root / f"gw{gw}", repo)
    analysis = _relative(analysis_root / f"gw{gw}", repo)
    paths = [f"{analysis}/inputs-*.json", f"{analysis}/{fixture_ratings.JSON_FILENAME}"]
    if raw is not None:
        paths += [f"{raw}/bootstrap.json", f"{raw}/fixtures.json", f"{raw}/players"]
    if with_priors:
        # The first rounds were decided before the priors had a file, so
        # their commits hold nothing to compare it with.
        priors = f"{_relative(analysis_root, repo)}/{fixture_ratings.PRIORS_FILENAME}"
        if _git(repo, "ls-tree", "--name-only", sha, "--", priors):
            paths.append(priors)
    changed = drifted(repo, sha, paths)
    if changed:
        raise DriftedInputs(gw, sha, changed, _restore_step(repo, sha, changed, raw))
    return sha, _missing_from(repo, sha, gw, analysis, raw)


def _restore_step(repo: Path, sha: str, changed: Sequence[str], raw: str | None) -> str:
    """The command that puts the decided files back, each snapshot with the
    sidecar that dates it, and the files the commit never held."""
    sidecars = [f"{raw}/.meta/{name.removeprefix(raw + '/')}" for name in changed
                if raw is not None and name.startswith(raw + "/")]
    held = set(_git(repo, "ls-tree", "-r", "--name-only", sha, "--", *changed,
                    *sidecars).splitlines())
    back = [name for name in [*changed, *sidecars] if name in held]
    added = [name for name in changed if name not in held]
    steps = []
    if back:
        steps.append(f"git checkout {sha[:12]} -- {' '.join(map(shlex.quote, back))}")
    if added:
        steps.append(f"move out {', '.join(added)}, which the commit does not hold")
    return "; ".join(steps)


def _missing_from(repo: Path, sha: str, gw: int, analysis: str, raw: str | None) -> str | None:
    """Names the inputs the decision commit does not hold: git reports no
    difference for a file it has never seen."""
    if raw is None:
        return f"gw{gw}'s raw snapshots are outside the repository, so not in its decision commit"
    needed = [*(f"{analysis}/inputs-{pos.name}.json" for pos in POSITIONS),
              f"{analysis}/{fixture_ratings.JSON_FILENAME}", f"{raw}/bootstrap.json",
              f"{raw}/fixtures.json"]
    held = set(_git(repo, "ls-tree", "--name-only", sha, "--", *needed).splitlines())
    missing = [name for name in needed if name not in held]
    return (f"decision commit {sha[:12]} of gw{gw} does not hold {', '.join(missing)}"
            if missing else None)


def _relative(path: Path, repo: Path) -> str | None:
    try:
        return str(path.resolve().relative_to(repo))
    except ValueError:
        return None


@dataclass(frozen=True)
class RoundCheck:
    """A round's backtest n against its calibration ledger's, and how far
    today's code moves the baseline from the decision record."""

    n: int
    ledger_n: int | None
    code_drift: float | None

    @property
    def delta_n(self) -> int | None:
        return None if self.ledger_n is None else self.n - self.ledger_n


def code_drift(lines: Sequence[BacktestLine], analysis_root: Path, decisions_root: Path,
               gw: int) -> float | None:
    """Mean |predicted − the decision record's ep_gw[0]| over the ids both
    hold, or None when the round has no readable decision record."""
    try:
        record = record_predictions(analysis_root, decisions_root, gw)
    except (ValueError, OSError, subprocess.CalledProcessError):
        return None
    recorded = {p.id: p.predicted for p in record.predictions}
    gaps = [abs(line.predicted - recorded[line.id]) for line in lines if line.id in recorded]
    return sum(gaps) / len(gaps) if gaps else None


def round_checks(lines: Sequence[BacktestLine], rounds: Sequence[int], *, retro_root: Path,
                 analysis_root: Path, decisions_root: Path,
                 warnings: list[str]) -> dict[int, RoundCheck]:
    per_round = _by_round(lines)
    checks: dict[int, RoundCheck] = {}
    for r in rounds:
        round_lines = per_round.get(r, [])
        checks[r] = RoundCheck(
            n=len(round_lines),
            ledger_n=_ledger_n(retro_root / f"gw{r}-calibration.json", warnings),
            code_drift=code_drift(round_lines, analysis_root, decisions_root, r),
        )
    return checks


def _ledger_n(path: Path, warnings: list[str]) -> int | None:
    if not path.is_file():
        return None
    try:
        return calibrate.load_report(path).overall.n
    except ValueError as exc:
        warnings.append(f"ledger {path} unreadable, ledger_n not compared: {exc}")
        return None


def check_ledger_gap(checks: Mapping[int, RoundCheck], limit: int | None) -> None:
    if limit is None:
        return
    over = [(r, c.delta_n) for r, c in checks.items()
            if c.delta_n is not None and abs(c.delta_n) > limit]
    if over:
        raise ValueError("ledger n gap: " + ", ".join(f"round {r} Δn {signed(dn, 0)}"
                                                     for r, dn in over)
                         + f" exceeds --max-ledger-n-gap {limit} — the backtest does not "
                           "score the players the calibration ledger scored")


@dataclass(frozen=True)
class Combined:
    overrides: dict[str, Any]
    config: ModelConfig
    reverted: tuple[str, ...]
    comparison: Comparison | None


def combine(base: ModelConfig, passes: Sequence[tuple[str, Mapping[str, Any]]],
            judge: Callable[[ModelConfig], Comparison]) -> Combined:
    """Every passing entry's ship value overlaid on `base` and judged
    together. While the combination fails, the last remaining entry is
    dropped and named in `reverted`; with nothing left, `base` ships."""
    kept = list(passes)
    reverted: list[str] = []
    while kept:
        overrides: dict[str, Any] = {}
        for _, ship in kept:
            overrides.update(ship)
        config = _overlay(base, overrides)
        comparison = judge(config)
        if comparison.beats:
            return Combined(overrides, config, tuple(reverted), comparison)
        reverted.append(kept.pop()[0])
    return Combined({}, base, tuple(reverted), None)


def _overlay(config: ModelConfig, overrides: Mapping[str, Any]) -> ModelConfig:
    try:
        return replace(config, **overrides)
    except TypeError:
        valid = ", ".join(f.name for f in fields(config))
        raise ValueError(f"overrides {dict(overrides)!r} are not all ModelConfig fields "
                         f"({valid})") from None


ConfigValue = float | bool | None


def register(add: Callable[..., argparse.ArgumentParser]) -> None:
    p = add("backtest", "re-score past rounds under a model variant against actuals",
            cached=False)
    p.add_argument("--rounds", required=True, metavar="A-B",
                   help="past rounds to score, each before --gw")
    p.add_argument("--analysis-root", type=Path, default=ANALYSIS_ROOT,
                   help="root holding gw{M}/inputs-*.json, gw{M}/fixtures.json and "
                        "club-priors.json")
    p.add_argument("--decisions-root", type=Path, default=DECISIONS_ROOT,
                   help="root holding gw{M}/final.md, whose adding commit is the drift reference")
    p.add_argument("--retro-root", type=Path, default=RETRO_ROOT,
                   help="where gw{M}-calibration.json ledgers live")
    p.add_argument("--no-drift-check", action="store_true",
                   help="score the files on disk even when they differ from the decision commit")
    p.add_argument("--set", action="append", default=[], metavar="KEY=VALUE",
                   help="variant: a ModelConfig field to change (repeatable)")
    p.add_argument("--sweep", action="append", default=[], metavar="KEY=V1,V2,...",
                   help=f"grid over a ModelConfig field, production value first "
                        f"(repeatable, up to {MAX_SWEEP_KEYS} keys, cartesian)")
    p.add_argument("--cv", action="store_true",
                   help="pick the sweep value leave-one-round-out and compare the held-out lines")
    p.add_argument("--inputs-policy", choices=INPUTS_POLICIES, default="keep",
                   help="variant: edit the analyst inputs before scoring (the baseline keeps "
                        "them)")
    p.add_argument("--rerate-fixtures", action="store_true",
                   help="rate each round's fixtures again from what was known before it, for "
                        "the baseline and the variant alike, each at its own club half-life "
                        "(default: the saved fixtures.json); needed by club_half_life_matches")
    p.add_argument("--detail", action="store_true",
                   help="add the baseline tables to a sweep and per-position and slice deltas")
    p.add_argument("--format", choices=("table", "json"), default="table")
    p.add_argument("--out", type=Path, help="also write the JSON document here")
    p.add_argument("--max-ledger-n-gap", type=int, metavar="N",
                   help="exit 1 when a round's n differs from its calibration ledger's by more "
                        "than N")
    p.add_argument("--manifest", type=Path, help="gate manifest run by --record-all")
    p.add_argument("--record-all", action="store_true",
                   help="the verdict run of the next look: judge the manifest's candidates, "
                        "write each record once, then combined.json")
    p.add_argument("--gates-root", type=Path, default=gates.GATES_ROOT,
                   help="where gate records live")
    add_history_arguments(p)


def run(data_root: Path, args: argparse.Namespace) -> int:
    rounds = parse_rounds(args.rounds, args.gw)
    _check_record_args(args)
    roots = _guard_roots(data_root, args.gates_root)
    if args.record_all:
        _check_look_root(roots, args)
        look = gate_protocol.look_for(rounds, gates.last_look(args.gates_root))
        baseline = _look_baseline(args.gates_root)
        entries, specs, judged, notes = _plan_look(args.gates_root, look, baseline)
        saved = [load_fixtures(args.analysis_root / f"gw{r}" / fixture_ratings.JSON_FILENAME)
                 for r in rounds]
        rerate = _needs_rerating(saved, baseline)
        load_ratings = rerate or any(spec.rerate for spec in specs.values())
    else:
        baseline = DEFAULT_CONFIG
        load_ratings = rerate = args.rerate_fixtures
        fixed = _parse_sets(args.set, baseline)
        sweep = parse_sweep(args.sweep, baseline)
        _check_variant(fixed, sweep, args.cv, inputs_policy=args.inputs_policy, rerate=rerate)
        withheld = _withheld(data_root, args, rounds, roots, fixed.keys() | sweep.keys(),
                             baseline)
        if withheld is not None:
            return _run_unscored(data_root, args, rounds, fixed, sweep, withheld)

    drift_check = not args.no_drift_check
    history = History.from_args(data_root, args)
    data, drifts = [], []
    for r in rounds:
        try:
            data.append(load_round(data_root=data_root, analysis_root=args.analysis_root,
                                   actuals_root=data_root, gw=r,
                                   decisions_root=args.decisions_root, drift_check=drift_check,
                                   history=history, rerate=load_ratings))
        except DriftedInputs as exc:
            if not args.record_all:
                raise
            drifts.append(exc.for_a_look)
    if drifts:
        raise ValueError("\n".join(drifts))
    if args.record_all and (undecided := [d.undecided for d in data if d.undecided]):
        raise ValueError("a look judges the decided inputs only: " + "; ".join(undecided))
    scorer = _Scorer(data)
    baseline_lines = scorer.lines(baseline, rerate=rerate)
    checks = round_checks(baseline_lines, rounds, retro_root=args.retro_root,
                          analysis_root=args.analysis_root,
                          decisions_root=args.decisions_root, warnings=scorer.warnings)
    context = _RecordContext(args, data_root, data, checks)

    if args.record_all:
        for line in [_header(rounds, drift_check, rerate),
                     *_baseline_table(baseline_lines, checks)]:
            print(line)
        _print_warnings(scorer.warnings)
        check_ledger_gap(checks, args.max_ledger_n_gap)
        for note in notes:
            print(note)
        return _record_all(scorer, entries, judged, baseline, look, context)

    report = _evaluate(scorer, baseline, fixed, sweep, cv=args.cv,
                       inputs_policy=args.inputs_policy, rerate=rerate)
    document = _document(args.gw, rounds, drift_check, data, report, checks)
    _emit(args, document, _table(rounds, drift_check, report, checks, detail=args.detail))
    _print_warnings(report.warnings)
    check_ledger_gap(checks, args.max_ledger_n_gap)
    return 0


def _plan_look(root: Path, look: int, baseline: ModelConfig) -> tuple[
        list[ManifestEntry], dict[str, _EntryVariant], list[Due], list[str]]:
    """The manifest's entries, the live ones' settings, the candidates `look`
    judges and a note on each other one. Raises ValueError on a wrong entry."""
    entries = gates.load_manifest(root / gates.MANIFEST)
    specs = {entry.name: _entry_variant(entry, baseline) for entry in entries
             if entry.retired is None}
    judged, notes = gate_protocol.due(entries, root, look, baseline=asdict(baseline),
                                      settings={name: s.fixed for name, s in specs.items()})
    return entries, specs, judged, notes


def _emit(args: argparse.Namespace, document: Mapping[str, Any], table: Sequence[str]) -> None:
    text = json.dumps(document, indent=1, ensure_ascii=False)
    print(text if args.format == "json" else "\n".join(table))
    if args.out is not None:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(text + "\n", encoding="utf-8")
        if args.format == "table":
            print(f"wrote {args.out}")


def _guard_roots(data_root: Path, gates_root: Path) -> list[Path]:
    """The gate folders that decide what may be seen: the one given and the
    data's own, so that naming another folder never opens a round or a
    candidate's setting."""
    own = data_root.parent / "model" / "gates"
    roots = [gates_root]
    if own.is_dir() and own.resolve() != gates_root.resolve():
        roots.append(own)
    return roots


def _check_look_root(roots: Sequence[Path], args: argparse.Namespace) -> None:
    if len(roots) > 1:
        raise ValueError(f"the looks at this data are recorded under {roots[1]}, not "
                         f"{args.gates_root}")
    own = args.gates_root / gates.MANIFEST
    if args.manifest.resolve() != own.resolve():
        raise ValueError(f"a look judges {own}, not {args.manifest}")


def _withheld(data_root: Path, args: argparse.Namespace, rounds: Sequence[int],
              roots: Sequence[Path], settings: Set[str], baseline: ModelConfig) -> str | None:
    """Why this run may not see results, or None when it may. The unchanged
    model on the decided inputs always may: that is the weekly calibration.
    Fixtures rated again and files that differ from the decided ones count as
    changes, since both change what is scored. So does a constant in the code
    that is not production's."""
    for root in roots:
        last_look = gates.last_look(root)
        production = asdict(_look_baseline(root))
        edited = {key for key, value in asdict(baseline).items() if production[key] != value}
        if closed := gate_protocol.unspent(rounds, last_look):
            changed = (settings or args.inputs_policy != "keep" or args.rerate_fixtures
                       or args.no_drift_check)
            look = gate_rules.next_look(last_look)
            until = f"until the look after round {look}" if look else "this season"
            released = f"round(s) {', '.join(map(str, closed))} are not released {until}"
            if changed:
                return released
            if edited:
                return (f"{released}, and the code's model is not the one the records in {root} "
                        "say production runs")
            if why := _undecided(data_root, args, closed):
                return f"{released}, and the inputs may not be the decided ones: {why}"
        tested = settings | edited
        if tested and (waiting := _waiting(root, last_look, tested, baseline)):
            return f"{waiting} awaits its first verdict"
    return None


def _undecided(data_root: Path, args: argparse.Namespace, rounds: Sequence[int]) -> str | None:
    for gw in rounds:
        _, why = _check_drift(data_root, args.analysis_root, args.decisions_root, gw, [])
        if why:
            return why
    return None


def _waiting(root: Path, last_look: int | None, settings: Set[str],
             baseline: ModelConfig) -> str:
    manifest = root / gates.MANIFEST
    entries = [*(gates.load_manifest(manifest) if manifest.is_file() else []),
               *gate_protocol.waiting_entries(root, last_look)]
    own = [_entry_variant(entry, baseline).fixed.keys() if entry.is_candidate else ()
           for entry in entries]
    blind: dict[str, str] = {}
    for entry, keys in zip(entries, own):
        blind.update(gate_protocol.blind_settings([entry], root, {entry.name: keys}))
    return ", ".join(sorted(f"{setting} (candidate {blind[setting]})"
                            for setting in settings & blind.keys()))


def _run_unscored(data_root: Path, args: argparse.Namespace, rounds: Sequence[int],
                  fixed: dict[str, ConfigValue], sweep: dict[str, list[ConfigValue]],
                  why: str) -> int:
    """The check allowed at any time: whether the manifest and each round
    would do for the next look, that the variant runs, and how much it changes the predictions. The
    rounds' results are never loaded. Exit 1 when the
    manifest is wrong or a round does not load."""
    if args.cv:
        raise ValueError(f"--cv picks a value by results, but {why}")
    if args.max_ledger_n_gap is not None:
        raise ValueError(f"--max-ledger-n-gap compares scored lines, but {why}")
    rerate = args.rerate_fixtures
    history = History.from_args(data_root, args)
    data, readiness = [], {}
    for r in rounds:
        try:
            loaded = load_round(data_root=data_root, analysis_root=args.analysis_root,
                                actuals_root=data_root, gw=r, decisions_root=args.decisions_root,
                                drift_check=not args.no_drift_check, history=history,
                                rerate=rerate, outcomes=False)
        except (ValueError, OSError) as exc:
            shown = exc.for_a_look if isinstance(exc, DriftedInputs) else exc
            readiness[r] = f"does not load: {shown}"
            continue
        data.append(loaded)
        readiness[r] = ((f"loads, but a look would refuse it: {loaded.undecided}"
                         if loaded.undecided else "loads")
                        + f"; results {_results_state(data_root, r)}")
    warnings: list[str] = []

    def predicted(config: ModelConfig, policy: str = "keep") -> dict[tuple[int, int], float]:
        out = {}
        for d in data:
            made = predict_round(d, config, inputs_policy=policy, rerate=rerate)
            warnings.extend(w for w in made.warnings if w not in warnings)
            out.update({(d.gw, p.id): p.predicted for p in made.predictions})
        return out

    planned, wrong = _next_look_plan(_guard_roots(data_root, args.gates_root)[-1])
    head = [_header(list(rounds), not args.no_drift_check, rerate), f"no results read: {why}",
            *planned,
            *(f"round {r}: {state}" for r, state in readiness.items())]
    document = {"gw": args.gw, "rounds": list(rounds), "results_read": False, "why": why,
                "manifest": planned,
                "readiness": {str(r): state for r, state in readiness.items()}}
    if len(data) < len(rounds):
        _emit(args, document, head)
        return 1

    base = predicted(DEFAULT_CONFIG)
    top = _top_keys(base)
    combos = ([dict(zip(sweep, combo)) for combo in product(*sweep.values())] if sweep else [{}])
    changes = []
    for combo in combos:
        overrides = {**fixed, **combo}
        variant = predicted(replace(DEFAULT_CONFIG, **overrides), args.inputs_policy)
        moved = {key: variant[key] - base[key] for key in base}
        changed = {key for key, by in moved.items() if abs(by) > ERROR_TOLERANCE}
        changes.append({
            "label": _variant_label(overrides, args.inputs_policy),
            "lines": len(base),
            "lines_changed": len(changed),
            "top_lines": len(top),
            "top_lines_changed": len(changed & top),
            "mean_change": sum(moved.values()) / len(moved),
            "mean_absolute_change": sum(map(abs, moved.values())) / len(moved),
        })
    _emit(args, {**document, "changes": changes, "warnings": warnings},
          [*head,
           *(f"{c['label']}: changes {c['lines_changed']} of {c['lines']} predictions, "
             f"{c['top_lines_changed']} of {c['top_lines']} in the top "
             f"{gate_rules.RULES.top_n} · mean change {signed(c['mean_change'], 4)} · mean "
             f"absolute change {c['mean_absolute_change']:.4f}" for c in changes)])
    _print_warnings(warnings)
    return int(wrong)


def _next_look_plan(root: Path) -> tuple[list[str], bool]:
    """What the next look would judge by today's manifest, and whether it
    would refuse the manifest."""
    look = gate_rules.next_look(gates.last_look(root))
    if look is None or not (root / gates.MANIFEST).is_file():
        return [], False
    try:
        _, _, judged, notes = _plan_look(root, look, _look_baseline(root))
    except (ValueError, OSError) as exc:
        return [f"manifest: the look after round {look} would refuse it: {exc}"], True
    names = ", ".join(d.entry.name for d in judged) or "nothing"
    return [f"manifest: the look after round {look} judges {names}",
            *(f"manifest: {note}" for note in notes)], False


def _results_state(data_root: Path, gw: int) -> str:
    """Whether the round's results are there and final, by the snapshot's
    sidecar and the kept bootstraps; the snapshot itself is not opened."""
    if not SnapshotStore(data_root).path(gw + 1, f"event-live-e{gw}").is_file():
        return f"not saved yet, fetch with {_fetch_results(gw)}"
    return ("final" if live_final(data_root, gw + 1, gw)
            else f"not final yet, refetch with {_fetch_results(gw)} --force")


def _top_keys(predictions: Mapping[tuple[int, int], float]) -> set[tuple[int, int]]:
    keys = list(predictions)
    panel = Panel([r for r, _ in keys], [i for _, i in keys], [""] * len(keys),
                  [0.0] * len(keys), [predictions[k] for k in keys])
    return {key for key, top in zip(keys, panel.in_top) if top}


def _print_warnings(warnings: Sequence[str]) -> None:
    for warning in warnings:
        print(f"WARNING: {warning}", file=sys.stderr)


def _check_record_args(args: argparse.Namespace) -> None:
    if args.record_all != (args.manifest is not None):
        raise ValueError("--record-all runs a --manifest; give both")
    if args.record_all:
        given = [flag for flag, value in (("--set", args.set), ("--sweep", args.sweep),
                                          ("--cv", args.cv), ("--out", args.out),
                                          ("--inputs-policy", args.inputs_policy != "keep"),
                                          ("--rerate-fixtures", args.rerate_fixtures),
                                          ("--no-drift-check", args.no_drift_check))
                 if value]
        if args.format == "json":
            given.append("--format json")
        if given:
            raise ValueError("--record-all judges the manifest's entries on the decided files; "
                             f"drop {', '.join(given)}")


def _check_variant(fixed: Mapping[str, ConfigValue], sweep: Mapping[str, list[ConfigValue]],
                   cv: bool, *, inputs_policy: str = "keep", rerate: bool = False) -> None:
    both = sorted(fixed.keys() & sweep.keys())
    if both:
        raise ValueError(f"{', '.join(both)} given to both --set and --sweep")
    if not rerate and CLUB_HALF_LIFE in {
            key for key, values in [*((k, [v]) for k, v in fixed.items()), *sweep.items()]
            if any(value is not None for value in values)}:
        raise ValueError(f"{CLUB_HALF_LIFE} changes the club ratings, which the saved "
                         "fixtures.json files already hold; add --rerate-fixtures")
    if cv and not sweep:
        raise ValueError("--cv selects a --sweep value; give --sweep")
    if inputs_policy != "keep" and (fixed or sweep):
        raise ValueError("--inputs-policy tests a change of inputs alone; drop --set and "
                         "--sweep")


def _verdict_code() -> dict[str, str]:
    """The hash of every module of this package a verdict can depend on: this
    one and all it imports, directly or not."""
    package = Path(__file__).resolve().parent
    found: dict[str, str] = {}
    waiting = [Path(__file__).stem]
    while waiting:
        path = package / f"{waiting.pop()}.py"
        if path.name in found or not path.is_file():
            continue
        source = path.read_bytes()
        found[path.name] = hashlib.sha256(source).hexdigest()
        for node in ast.walk(ast.parse(source)):
            if isinstance(node, ast.ImportFrom) and node.module == package.name:
                waiting += [alias.name for alias in node.names]
            elif isinstance(node, ast.ImportFrom) and node.module:
                waiting += _own_module(node.module)
            elif isinstance(node, ast.Import):
                waiting += [name for alias in node.names for name in _own_module(alias.name)]
    return dict(sorted(found.items()))


def _own_module(dotted: str) -> list[str]:
    package, _, name = dotted.partition(".")
    return [name] if package == Path(__file__).resolve().parent.name and name else []


def _open_look(entries: Sequence[ManifestEntry], judged: Sequence[Due], base: ModelConfig,
               look: int, context: _RecordContext) -> None:
    """Fixes everything this look's verdicts depend on, before the first."""
    document = gate_protocol.opening(
        entries, judged, look,
        baseline_config=asdict(base),
        overrides=[o.model_dump(mode="json")
                   for o in gates.load_overrides(context.args.gates_root)],
        code=_verdict_code(),
        history_from=context.args.history_from,
        decision_commits={str(d.gw): d.commit for d in context.data},
        results={r: actual["sha256"] for r, actual in _actuals_document(context).items()})
    if gate_protocol.open_look(context.args.gates_root, document):
        print(f"the look after round {look} goes on from where it stopped")


def _look_baseline(root: Path) -> ModelConfig:
    """The model production runs, by the records: what earlier looks shipped
    and the user overrides. Without a combined record, the code's own."""
    overrides = gates.load_overrides(root)
    combined = gates.read_record(root, gates.COMBINED)
    if combined is None:
        return gates.apply_overrides(DEFAULT_CONFIG, overrides)
    return gates.production_config(combined, overrides)


def _entry_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="manifest entry", add_help=False, allow_abbrev=False,
                                exit_on_error=False)
    p.add_argument("--set", action="append", default=[])
    p.add_argument("--rerate-fixtures", action="store_true")
    return p


@dataclass(frozen=True)
class _EntryVariant:
    fixed: dict[str, ConfigValue]
    rerate: bool


def _entry_variant(entry: ManifestEntry, config: ModelConfig) -> _EntryVariant:
    """The entry's arguments parsed against `config`: settings at one value
    each. A sweep is a development tool, and edited inputs are not what
    production reads, so neither can be judged."""
    try:
        parsed, unknown = _entry_parser().parse_known_args(list(entry.argv))
        if unknown:
            raise ValueError(f"unknown argument(s) {' '.join(unknown)}; an entry takes --set and "
                             "--rerate-fixtures")
        fixed = _parse_sets(parsed.set, config)
        _check_variant(fixed, {}, False, rerate=parsed.rerate_fixtures)
        if entry.kind == "calibration" and entry.argv:
            raise ValueError("a calibration entry judges the baseline it is given and takes "
                             "no arguments")
        if entry.kind != "calibration" and entry.name != gates.BASELINE:
            if not fixed:
                raise ValueError("no --set: there is nothing to compare")
    except (argparse.ArgumentError, ValueError) as exc:
        raise ValueError(f"manifest entry {entry.name}: {exc}") from None
    return _EntryVariant(fixed, parsed.rerate_fixtures)


@dataclass(frozen=True)
class _RecordContext:
    args: argparse.Namespace
    data_root: Path
    data: Sequence[RoundData]
    checks: Mapping[int, RoundCheck]


def _record_all(scorer: _Scorer, entries: Sequence[ManifestEntry], judged: Sequence[Due],
                base: ModelConfig, look: int, context: _RecordContext) -> int:
    """One look: every entry that is due, in manifest order, against `base`
    overlaid with the settings of the candidates that passed before it, so a
    candidate must add to them; then combined.json, whose presence with this
    look's number closes the look. A comparison re-rates the fixtures when
    its entry asks for it or the saved files were rated at another club
    half-life than either config's."""
    _open_look(entries, judged, base, look, context)
    root = context.args.gates_root
    saved = [d.fixtures for d in context.data]
    by_name = {d.entry.name: d for d in judged}
    passes: list[Due] = []
    ships: dict[str, Mapping[str, Any]] = {}
    for entry in entries:
        if entry.retired is not None or (entry.is_candidate and entry.name not in by_name):
            continue
        name = gates.look_name(entry.name, look)
        due = by_name.get(entry.name)
        record = gates.read_record(root, name)
        if record is not None:
            print(f"{name}: record exists — skipped")
        else:
            entry_base = _overlay(base, {k: v for ship in ships.values()
                                         for k, v in ship.items()})
            spec = _entry_variant(entry, entry_base)
            report = _evaluate(scorer, entry_base, spec.fixed, {}, cv=False,
                               rerate=spec.rerate or _needs_rerating(saved, entry_base),
                               terms=None if due is None else due.terms)
            document = _record(context, name, entry, look, due, report)
            gates.write_record(root, document, force=False)
            record = GateRecord.model_validate(document)
            for line in gates.summary_lines([record]):
                print(line)
        if due is not None and record.verdict == gate_rules.PASS:
            passes.append(due)
            ships[entry.name] = record.ship_value or {}

    def judge(config: ModelConfig) -> Comparison:
        rerate = _needs_rerating(saved, base, config)
        kept = [d for d in passes
                if all(getattr(config, k) == v for k, v in ships[d.entry.name].items())]
        return compare(scorer.lines(base, rerate=rerate), scorer.lines(config, rerate=rerate),
                       terms=gate_protocol.combined_terms(kept))

    result = combine(base, [(d.entry.name, ships[d.entry.name]) for d in passes], judge)
    rerate = _needs_rerating(saved, base, result.config)
    document = _combined_record(
        context, Scored("baseline", {}, base, scorer.lines(base, rerate=rerate)), result, rerate,
        look, gate_protocol.snapshot(entries))
    gates.write_record(root, document, force=True, archive_unchanged=False)
    for line in gates.summary_lines([GateRecord.model_validate(document)]):
        print(line)
    _print_warnings(scorer.warnings)
    return 0


def _record(context: _RecordContext, name: str, entry: ManifestEntry, look: int,
            due: Due | None, report: Report) -> dict[str, Any]:
    c = report.comparison
    judgment = None if c is None else c.judgment
    if entry.kind == "calibration":
        comparison = {"p4": p4_document(p4_calibration(report.baseline.lines))}
    else:
        comparison = None if c is None else comparison_document(c)
    record = {
        **_record_base(context, name, entry.kind, entry.argv, report.baseline, report.rerated,
                       look),
        "entry": entry.name,
        "grid": None,
        "picks": None,
        "ship_value": report.variants[0].overrides if report.variants else None,
        "comparison": comparison,
        "verdict": None if judgment is None else judgment.verdict,
        "reasons": ([entry.label] if entry.label else []) if judgment is None
        else list(judgment.reasons),
    }
    if due is not None:
        record.update(level=due.terms.level, attempt=due.attempt, basis=entry.basis,
                      scored_rounds=list(due.terms.scored_rounds),
                      fresh_rounds=list(due.terms.fresh_rounds))
    return record


def _combined_record(context: _RecordContext, baseline: Scored,
                     result: Combined, rerated: bool, look: int,
                     entries: dict[str, dict[str, Any]]) -> dict[str, Any]:
    """`comparison.p4` always judges the shipped config: the combination's
    lines when it passed, the baseline's when it ships the baseline."""
    c = result.comparison
    return {
        **_record_base(context, gates.COMBINED, "combined", (), baseline, rerated, look),
        "entries": entries,
        "grid": None,
        "picks": None,
        "ship_value": result.overrides,
        "comparison": ({"p4": p4_document(p4_calibration(baseline.lines))} if c is None
                       else comparison_document(c)),
        "verdict": None if c is None else gate_rules.PASS,
        "reasons": [],
        "shipped_config": asdict(result.config),
        "reverted": list(result.reverted),
    }


def _record_base(context: _RecordContext, name: str, kind: str, argv: Sequence[str],
                 baseline: Scored, rerated: bool, look: int) -> dict[str, Any]:
    args = context.args
    return {
        "schema_version": gates.SCHEMA_VERSION,
        "rules": gate_rules.identity(),
        "look": look,
        "name": name,
        "kind": kind,
        "argv": list(argv),
        "rounds": [d.gw for d in context.data],
        "data": {
            "data_root": str(context.data_root),
            "analysis_root": str(args.analysis_root),
            "decisions_root": str(args.decisions_root),
            "retro_root": str(args.retro_root),
            "drift_check": not args.no_drift_check,
            "history_from": args.history_from,
            "fixtures": "re-rated" if rerated else "saved",
            "actuals": _actuals_document(context),
        },
        "decision_commits": {str(d.gw): d.commit for d in context.data},
        "code": code_state(),
        "baseline_config": asdict(baseline.config),
        "baseline": _scored_document(baseline),
        "round_checks": _checks_document(context.checks),
        "recorded_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }


def _actuals_document(context: _RecordContext) -> dict[str, dict[str, Any]]:
    store = SnapshotStore(context.data_root)
    out = {}
    for d in context.data:
        path = store.path(d.gw + 1, f"event-live-e{d.gw}")
        out[str(d.gw)] = {"path": str(path),
                          "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                          "basis": d.final_basis}
    return out


def code_state() -> dict[str, Any]:
    package = Path(__file__).resolve().parent
    try:
        head = _git(package, "rev-parse", "HEAD").strip()
        dirty = bool(_git(package, "status", "--porcelain", "--", ".").strip())
    except (OSError, subprocess.CalledProcessError):
        return {"head": None, "dirty": None}
    return {"head": head, "dirty": dirty}


def _git(cwd: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(cwd), *args], check=True, capture_output=True,
                          text=True).stdout


def parse_rounds(text: str, gw: int) -> list[int]:
    match = re.fullmatch(r"(\d+)(?:-(\d+))?", text.strip())
    if match is None:
        raise ValueError(f"--rounds {text!r}: expected A-B, e.g. 3-6")
    first = int(match.group(1))
    last = int(match.group(2) or first)
    if not MIN_GW <= first <= last <= MAX_GW:
        raise ValueError(f"--rounds {text!r}: need {MIN_GW} ≤ A ≤ B ≤ {MAX_GW}")
    if last >= gw:
        raise ValueError(f"round {last} is not before --gw {gw}")
    return list(range(first, last + 1))


def parse_assignment(text: str, config: ModelConfig) -> tuple[str, ConfigValue]:
    """`key=value` for a field of `config`'s class, the value parsed by the
    field's type: `none` for an optional field, `true`/`false` for a bool,
    else a float."""
    key, sep, raw = text.partition("=")
    if not sep:
        raise ValueError(f"{text!r}: expected KEY=VALUE")
    return key, _parse_value(key, raw, _field_types(config))


def parse_sweep(texts: Sequence[str], config: ModelConfig) -> dict[str, list[ConfigValue]]:
    """Each `key=v1,v2,...` as the key's grid, `config`'s value first (added
    when absent), duplicates dropped, keys in the order given. Refuses two
    values whose labels print alike: rows and LORO picks are keyed by label."""
    types = _field_types(config)
    grid: dict[str, list[ConfigValue]] = {}
    for text in texts:
        key, sep, raw = text.partition("=")
        if not sep or not raw:
            raise ValueError(f"--sweep {text!r}: expected KEY=V1,V2,...")
        if key in grid:
            raise ValueError(f"--sweep {key} given twice")
        values = [getattr(config, key) if key in types else None]
        for item in raw.split(","):
            value = _parse_value(key, item, types)
            if value not in values:
                values.append(value)
        texts_seen: dict[str, ConfigValue] = {}
        for value in values:
            text = value_text(value)
            if text in texts_seen:
                raise ValueError(f"--sweep {key}: {texts_seen[text]!r} and {value!r} both "
                                 f"label as {key}={text}; space the values further apart")
            texts_seen[text] = value
        grid[key] = values
    if len(grid) > MAX_SWEEP_KEYS:
        raise ValueError(f"--sweep takes up to {MAX_SWEEP_KEYS} keys, got {', '.join(grid)}")
    return grid


@dataclass(frozen=True)
class Scored:
    label: str
    overrides: dict[str, ConfigValue]
    config: ModelConfig
    lines: tuple[BacktestLine, ...]
    inputs_policy: str = "keep"


@dataclass(frozen=True)
class Report:
    baseline: Scored
    variants: tuple[Scored, ...]
    sweep_keys: tuple[str, ...]
    grid: dict[str, list[ConfigValue]]
    picks: dict[int, Scored] | None
    ship: Scored | None
    comparison: Comparison | None
    warnings: tuple[str, ...]
    rerated: bool = False


class _Scorer:
    """Scores every loaded round under a config once; later requests for
    the same config reuse the lines."""

    def __init__(self, data: Sequence[RoundData]) -> None:
        self._data = data
        self._cache: dict[tuple[ModelConfig, str, bool], tuple[BacktestLine, ...]] = {}
        self.warnings: list[str] = [w for d in data for w in d.warnings]

    def lines(self, config: ModelConfig, inputs_policy: str = "keep", *,
              rerate: bool = False) -> tuple[BacktestLine, ...]:
        key = (config, inputs_policy, rerate)
        if key not in self._cache:
            lines: list[BacktestLine] = []
            for round_data in self._data:
                result = score_round(round_data, config, inputs_policy=inputs_policy,
                                     rerate=rerate)
                lines += result.lines
                self.warnings.extend(w for w in result.warnings if w not in self.warnings)
            self._cache[key] = tuple(lines)
        return self._cache[key]


def _evaluate(scorer: _Scorer, baseline: ModelConfig, fixed: dict[str, ConfigValue],
              sweep: dict[str, list[ConfigValue]], *, cv: bool, inputs_policy: str = "keep",
              rerate: bool = False, terms: Terms | None = None) -> Report:
    def score(overrides: dict[str, ConfigValue], policy: str = "keep") -> Scored:
        config = replace(baseline, **overrides)
        return Scored(_variant_label(overrides, policy), overrides, config, scorer.lines(config, policy, rerate=rerate),
                      policy)

    base = score({})
    if sweep:
        keys = tuple(sweep)
        variants = tuple(score({**fixed, **dict(zip(keys, combo))}, inputs_policy)
                         for combo in product(*sweep.values()))
    elif fixed or inputs_policy != "keep":
        keys, variants = (), (score(fixed, inputs_policy),)
    else:
        keys, variants = (), ()

    picks = ship = comparison = None
    if sweep and cv:
        by_label = {v.label: v for v in variants}
        cv_lines, label_picks = cross_validate({v.label: v.lines for v in variants})
        picks = {r: by_label[label] for r, label in label_picks.items()}
        ship = by_label[ship_value(label_picks, list(by_label))]
        comparison = compare(base.lines, cv_lines)
    elif not sweep and variants:
        comparison = compare(base.lines, variants[0].lines, terms=terms)
    return Report(base, variants, keys, dict(sweep), picks, ship, comparison,
                  tuple(scorer.warnings), rerated=rerate)


def _variant_label(overrides: Mapping[str, Any], policy: str) -> str:
    return ",".join(filter(None, (
        gates.overrides_text(overrides),
        f"inputs_policy={policy}" if policy != "keep" else ""))) or "baseline"


def _header(rounds: list[int], drift_check: bool, rerated: bool) -> str:
    return (f"rounds {_span(rounds)} · drift check: {'on' if drift_check else 'off'}"
            + (" · fixtures re-rated" if rerated else ""))


def _table(rounds: list[int], drift_check: bool, report: Report,
           checks: Mapping[int, RoundCheck], *, detail: bool) -> list[str]:
    out = [_header(rounds, drift_check, report.rerated)]
    if not report.sweep_keys or detail:
        out += _baseline_table(report.baseline.lines, checks)
    if report.sweep_keys:
        base_mse = _mse(report.baseline.lines)
        for variant in report.variants:
            note = ("  (production)" if variant.config == report.baseline.config
                    and variant.inputs_policy == "keep" else "")
            out.append(f"{variant.label}  {_aggregate_text(variant.lines)}  "
                       f"ΔMSE(in-sample) {signed(_mse(variant.lines) - base_mse, 4)}{note}")
        if report.picks is None:
            return out
        out.append("LORO picks: " + ", ".join(
            f"{r}→{_pick_text(report.picks[r], report.sweep_keys)}" for r in sorted(report.picks)))
        out.append(f"suggests: {report.ship.label} (a `grid` candidate, not a verdict)")
    elif report.variants:
        variant = report.variants[0]
        out.append(f"variant {variant.label}  {_aggregate_text(variant.lines)}")
    if report.comparison is not None:
        out += _comparison_text(report.comparison, detail=detail)
    return out


def _baseline_table(lines: Sequence[BacktestLine],
                    checks: Mapping[int, RoundCheck]) -> list[str]:
    rows = [("round", "n", "bias", "MAE", "ledger_n", "Δn", "code_drift")]
    for r, per_round in sorted(_by_round(lines).items()):
        rows.append(_aggregate_row(str(r), calibrate.aggregate(per_round))
                    + _check_cells(checks.get(r)))
    rows.append(_aggregate_row("baseline", calibrate.aggregate(lines)) + ("", "", ""))
    groups = calibrate.grouped(lines, lambda line: line.position)
    rows += [_aggregate_row(pos, groups[pos]) + ("", "", "") for pos in _positions(groups)]
    return [f"{label:<9} {n:>4} {bias:>7} {mae:>6} {ledger:>8} {dn:>4} {drift:>10}".rstrip()
            for label, n, bias, mae, ledger, dn, drift in rows]


def _check_cells(check: RoundCheck | None) -> tuple[str, str, str]:
    if check is None:
        return "-", "-", "-"
    return ("-" if check.ledger_n is None else str(check.ledger_n),
            "-" if check.delta_n is None else signed(check.delta_n, 0),
            "-" if check.code_drift is None else f"{check.code_drift:.3f}")


def _checks_document(checks: Mapping[int, RoundCheck]) -> dict[str, Any]:
    return {str(r): {"n": c.n, "ledger_n": c.ledger_n, "delta_n": c.delta_n,
                     "code_drift": c.code_drift} for r, c in sorted(checks.items())}


def _aggregate_row(label: str, agg: Aggregate) -> tuple[str, str, str, str]:
    return label, str(agg.n), signed(agg.bias, 3), f"{agg.mae:.3f}"


def _aggregate_text(lines: Sequence[BacktestLine]) -> str:
    agg = calibrate.aggregate(lines)
    return f"n {agg.n}  bias {signed(agg.bias, 3)}  MAE {agg.mae:.3f}"


def _comparison_text(c: Comparison, *, detail: bool) -> list[str]:
    wins, rounds = c.round_wins
    out = [
        gates.reading_text(comparison_document(c)),
        f"bias {signed(c.reading.baseline_bias, 3)}→{signed(c.reading.variant_bias, 3)} · "
        f"ΔMAE {signed(c.delta_mae, 4)}, wins {wins}/{rounds} (absolute error, not judged)",
        "per-round ΔMSE: " + ", ".join(f"{r} {signed(v, 4)}"
                                       for r, v in c.reading.by_round.items()),
        "per-position ΔMSE: " + ", ".join(
            f"{pos} {signed(g.delta_mse, 4)} (n {g.n})" for pos, g in c.by_position.items()),
    ]
    if detail:
        out.append("slices ΔMSE: " + ", ".join(
            f"{name} -" if g is None else f"{name} {signed(g.delta_mse, 4)} (n {g.n})"
            for name, g in c.slices.items()))
    out.append("no verdict: spent rounds are for development; a look judges the manifest's "
               "candidates (--record-all)")
    return out


def _document(gw: int, rounds: list[int], drift_check: bool, data: Sequence[RoundData],
              report: Report, checks: Mapping[int, RoundCheck]) -> dict[str, Any]:
    return {
        "gw": gw,
        "rounds": rounds,
        "drift_check": drift_check,
        "fixtures": "re-rated" if report.rerated else "saved",
        "decision_commits": {str(d.gw): d.commit for d in data},
        "round_checks": _checks_document(checks),
        "baseline": _scored_document(report.baseline),
        "variants": [_scored_document(v) for v in report.variants],
        "sweep_keys": list(report.sweep_keys),
        "picks": None if report.picks is None
        else {str(r): s.overrides for r, s in sorted(report.picks.items())},
        "ship_value": None if report.ship is None else report.ship.overrides,
        "comparison": None if report.comparison is None
        else comparison_document(report.comparison),
        "warnings": list(report.warnings),
    }


def _scored_document(scored: Scored) -> dict[str, Any]:
    groups = calibrate.grouped(scored.lines, lambda line: line.position)
    return {
        "label": scored.label,
        "overrides": scored.overrides,
        "inputs_policy": scored.inputs_policy,
        "config": asdict(scored.config),
        "digest": scored.config.digest(),
        "aggregate": calibrate.aggregate(scored.lines).model_dump(),
        "per_round": {str(r): calibrate.aggregate(lines).model_dump()
                      for r, lines in sorted(_by_round(scored.lines).items())},
        "by_position": {pos: groups[pos].model_dump() for pos in _positions(groups)},
    }


def comparison_document(c: Comparison) -> dict[str, Any]:
    judgment = c.judgment
    return {
        "n": c.n,
        "baseline": c.baseline.model_dump(),
        "variant": c.variant.model_dump(),
        "reading": asdict(c.reading),
        "fresh": None if judgment is None else asdict(judgment.fresh),
        "notes": [] if judgment is None else list(judgment.notes),
        "delta_mae": c.delta_mae,
        "round_deltas": {str(r): v for r, v in c.round_deltas.items()},
        "round_wins": list(c.round_wins),
        "by_position": {pos: _group_document(g) for pos, g in c.by_position.items()},
        "slices": {name: _group_document(g) for name, g in c.slices.items()},
        "p4": p4_document(c.p4),
    }


def _group_document(group: GroupComparison | None) -> dict[str, Any] | None:
    if group is None:
        return None
    return {"n": group.n, "baseline": group.baseline.model_dump(),
            "variant": group.variant.model_dump(), "delta_mae": group.delta_mae,
            "delta_mse": group.delta_mse}


def _parse_sets(texts: Sequence[str], config: ModelConfig) -> dict[str, ConfigValue]:
    fixed: dict[str, ConfigValue] = {}
    for text in texts:
        key, value = parse_assignment(text, config)
        if key in fixed:
            raise ValueError(f"--set {key} given twice")
        fixed[key] = value
    return fixed


def _field_types(config: ModelConfig) -> dict[str, Any]:
    hints = get_type_hints(type(config))
    return {f.name: hints[f.name] for f in fields(config)}


def _parse_value(key: str, raw: str, types: dict[str, Any]) -> ConfigValue:
    if key not in types:
        raise ValueError(f"unknown ModelConfig key {key!r}; valid keys: {', '.join(types)}")
    hint = types[key]
    text = raw.strip().lower()
    if text == "none":
        if NoneType in get_args(hint):
            return None
        raise ValueError(f"{key} is not optional: 'none' is not a value for it")
    if hint is bool:
        if text in ("true", "false"):
            return text == "true"
        raise ValueError(f"{key} is a bool: expected true or false, got {raw!r}")
    try:
        return float(text)
    except ValueError:
        raise ValueError(f"{key}: expected a number, got {raw!r}") from None


def _pick_text(scored: Scored, keys: Sequence[str]) -> str:
    return "/".join(value_text(scored.overrides[key]) for key in keys)


def _span(rounds: list[int]) -> str:
    return str(rounds[0]) if len(rounds) == 1 else f"{rounds[0]}-{rounds[-1]}"


def _mse(lines: Sequence[BacktestLine]) -> float:
    return sum(line.error ** 2 for line in lines) / len(lines)
