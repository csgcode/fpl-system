"""Prediction-vs-actual calibration for a completed round.

Joins the player analysts' EP predictions (data/analysis/gw{M}/players-*.json)
against the round's finalized actuals and reduces them to the stats the
retro-analyst needs. All arithmetic lives here, in code — the analyst agents
interpret the numbers, they never recompute them.

Prediction files are LLM-written, so they are validated at this boundary the
same way API payloads are: a row that parses is safe everywhere downstream.
Analysts enrich rows with diagnostic fields beyond the documented schema;
unknown fields are ignored, not contract.
"""

from __future__ import annotations

import json
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from enum import Enum
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from fpl.fielded import score_lineup
from fpl.models import Bootstrap, EventLive, LiveStats, Position
from fpl.payoff import TransferPayoff
from fpl.state import PlannedPicks

PREDICTION_POSITIONS = (Position.GKP, Position.DEF, Position.MID, Position.FWD)
SCHEMA_VERSION = 1


class Uncertainty(str, Enum):
    LOW = "LOW"
    MED = "MED"
    HIGH = "HIGH"


class PlayerPrediction(BaseModel):
    model_config = ConfigDict(frozen=True, extra="ignore")

    id: int
    name: str
    team: str
    position: Position
    price: float
    p_start: float = Field(ge=0, le=1)
    ep_gw: tuple[float, ...] = Field(min_length=1)
    uncertainty: Uncertainty

    @property
    def predicted(self) -> float:
        return self.ep_gw[0]


class ConditionReading(BaseModel):
    """One transfer-bar condition read on a player before the round
    (docs/ep-model.md §7): `holds` is None when it could not be read;
    `values` are the numbers it was judged on."""

    model_config = ConfigDict(frozen=True)

    holds: bool | None
    values: dict[str, float] = Field(default_factory=dict)


class PlayerLine(BaseModel):
    """One matched prediction: what we said, what happened. `error` is
    actual − predicted, so positive means we under-predicted. `conditions`
    are the move conditions read on his own numbers before the round, as if
    he were both sold and bought."""

    model_config = ConfigDict(frozen=True)

    id: int
    name: str
    team: str
    position: str
    price: float
    uncertainty: Uncertainty
    p_start: float
    predicted: float
    actual: int
    error: float
    minutes: int
    started: bool
    conditions: dict[str, ConditionReading] = Field(default_factory=dict)


class Aggregate(BaseModel):
    model_config = ConfigDict(frozen=True)

    n: int
    bias: float
    mae: float


DEFCON_THRESHOLDS = {"DEF": 10, "MID": 12, "FWD": 12}
DEFCON_MINUTES_FLOOR = 60


class DefconLine(BaseModel):
    """One DefCon observation for the retro-analyst's pooled recalibration
    sample. Only near-full matches count — a sub's rate says nothing about
    the per-match step function."""

    model_config = ConfigDict(frozen=True)

    id: int
    name: str
    position: str
    minutes: int
    value: float
    threshold: int
    hit: bool


class SquadPlayerLine(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: int
    name: str
    slot: int
    role: str
    captain: bool
    vice: bool
    predicted: float | None
    actual: int | None
    minutes: int | None


class CaptainReport(BaseModel):
    """Chosen captain vs the hindsight-best captain among the XI we fielded —
    the bench is excluded because captaining it was never available."""

    model_config = ConfigDict(frozen=True)

    chosen_id: int
    chosen_name: str
    chosen_predicted: float | None
    chosen_actual: int
    hindsight_best_id: int
    hindsight_best_name: str
    hindsight_best_actual: int
    forgone: int


class AutoSub(BaseModel):
    """`into` came off the bench for `out`, who did not play."""

    model_config = ConfigDict(frozen=True)

    out: int
    out_name: str
    into: int
    into_name: str


class AccountScore(BaseModel):
    """What FPL recorded for the account that round. `points` is before the
    cost of extra transfers, as FPL states it."""

    model_config = ConfigDict(frozen=True)

    points: int
    bench: int
    transfer_cost: int


class SquadSection(BaseModel):
    """`actual_xi_total` and `bench_points_stranded` score the lineup named in
    final.md under FPL's rules: automatic substitutions, the vice-captain,
    Triple Captain and Bench Boost; the transfer cost is left out, as in FPL's
    round points. `predicted_xi_total` is the named XI with the captain
    doubled, whatever the chip. `armband_id` is who the captain's extra points
    came from, None when neither captain nor vice played or in a ledger that
    does not record it."""

    model_config = ConfigDict(frozen=True)

    predicted_xi_total: float
    actual_xi_total: int
    players: tuple[SquadPlayerLine, ...]
    captain: CaptainReport
    bench_points_stranded: int
    chip: str | None = None
    auto_subs: tuple[AutoSub, ...] = ()
    armband_id: int | None = None
    account: AccountScore | None = None


class MinutesCalibration(BaseModel):
    model_config = ConfigDict(frozen=True)

    n: int
    brier: float
    expected_starts: float
    actual_starts: int


HEAVY_SELLING_MIN_OWNERSHIP_PCT = 1.0
HEAVY_SELLING_NET_SHARE = -0.10


class StartsSlice(BaseModel):
    """Starts and points error for one group of players. `error` is the mean
    of actual − predicted, None for an empty group."""

    model_config = ConfigDict(frozen=True)

    n: int
    expected_starts: float
    actual_starts: int
    error: float | None


class HeavySellingCheck(BaseModel):
    """Monitoring only: players owned by at least 1% of managers whose net
    transfers before the round's deadline were at or below −10% of their
    owners, against every other player owned by at least 1%. The groups come
    from the gw{M} bootstrap, the snapshot the decision was made on. Nothing
    reads this to change a prediction."""

    model_config = ConfigDict(frozen=True)

    heavy_ids: tuple[int, ...]
    heavy: StartsSlice
    rest: StartsSlice


class ErrorSlice(BaseModel):
    """`n` players and their mean error, None when n is 0."""

    model_config = ConfigDict(frozen=True)

    n: int
    error: float | None


class ConditionSplit(BaseModel):
    """One condition's players split by whether it held; `unread` counts the
    players it could not be read on. `diff` is flagged minus rest."""

    model_config = ConfigDict(frozen=True)

    code: str
    flagged: ErrorSlice
    rest: ErrorSlice
    unread: int

    @property
    def diff(self) -> float | None:
        if self.flagged.error is None or self.rest.error is None:
            return None
        return self.flagged.error - self.rest.error


class MoveLine(BaseModel):
    """One transfer the round's decision made, paired by position. An error
    is None when that player had no prediction in the round."""

    model_config = ConfigDict(frozen=True)

    out: int
    into: int
    into_team: str
    out_error: float | None = None
    into_error: float | None = None

    @property
    def residual(self) -> float | None:
        """How far the move's realised gain beat its predicted gain this round."""
        if self.out_error is None or self.into_error is None:
            return None
        return self.into_error - self.out_error


class DecisionLine(BaseModel):
    """The round's decision: the free transfers held at its deadline (from
    `source`, the latest final.md before it), the chip played, the moves
    made, and the deadline conditions (`ft_held`) read on it."""

    model_config = ConfigDict(frozen=True)

    free_transfers: int
    source: str
    chip: str | None
    moves: tuple[MoveLine, ...]
    conditions: dict[str, ConditionReading] = Field(default_factory=dict)


class CumulativeStats(BaseModel):
    """Pooled per-player rows across every calibrated round so far — the
    6-GW calibration horizon reads from here, not from any single retro."""

    model_config = ConfigDict(frozen=True)

    rounds: tuple[int, ...]
    overall: Aggregate
    by_position: dict[str, Aggregate]
    minutes_brier: float
    minutes_n: int


class CalibrationReport(BaseModel):
    model_config = ConfigDict(frozen=True)

    schema_version: int = SCHEMA_VERSION
    round: int
    players: tuple[PlayerLine, ...]
    unmatched_prediction_ids: tuple[int, ...]
    overall: Aggregate
    by_position: dict[str, Aggregate]
    by_uncertainty: dict[str, Aggregate]
    by_price_band: dict[str, Aggregate]
    minutes: MinutesCalibration
    defcon: tuple[DefconLine, ...] = ()
    squad: SquadSection | None = None
    cumulative: CumulativeStats | None = None
    heavy_selling: HeavySellingCheck | None = None
    warnings: tuple[str, ...] = ()
    predictions_source: str = "worktree"
    drifted: tuple[str, ...] = ()
    condition_splits: tuple[ConditionSplit, ...] = ()
    decision: DecisionLine | None = None
    conditions_note: str | None = None
    transfers: TransferPayoff | None = None


def build_report(
    predictions: tuple[PlayerPrediction, ...],
    live: EventLive,
    *,
    match_round: int,
    picks: PlannedPicks | None = None,
    prior_reports: Sequence[CalibrationReport] = (),
    predictions_source: str = "worktree",
    drifted: Sequence[str] = (),
    decision_bootstrap: Bootstrap | None = None,
    conditions: Mapping[int, Mapping[str, ConditionReading]] | None = None,
    decision: DecisionLine | None = None,
    conditions_note: str | None = None,
    chip: str | None = None,
    account: AccountScore | None = None,
    transfers: TransferPayoff | None = None,
) -> CalibrationReport:
    """`conditions` maps a player id to his condition readings; `decision`
    is the round's decision with its moves' errors still unset;
    `conditions_note` says why the conditions were not read; `chip` is the one the round's
    decision played; `account` what FPL recorded for the round."""
    stats_by_id = live.by_id()
    conditions = conditions or {}
    players = []
    unmatched = []
    for prediction in predictions:
        stats = stats_by_id.get(prediction.id)
        if stats is None:
            unmatched.append(prediction.id)
            continue
        players.append(
            PlayerLine(
                id=prediction.id,
                name=prediction.name,
                team=prediction.team,
                position=prediction.position.name,
                price=prediction.price,
                uncertainty=prediction.uncertainty,
                p_start=prediction.p_start,
                predicted=prediction.predicted,
                actual=stats.total_points,
                error=round(stats.total_points - prediction.predicted, 3),
                minutes=stats.minutes,
                started=stats.started,
                conditions=dict(conditions.get(prediction.id, {})),
            )
        )
    if not players:
        raise ValueError(
            "no prediction matched the live payload — are the analysis files "
            "and the round from the same gameweek?"
        )
    warnings: list[str] = []
    squad = None
    if picks is not None:
        prediction_by_id = {p.id: p for p in predictions}
        positions = {p.id: p.position for p in predictions}
        if decision_bootstrap is not None:
            positions |= {p.id: p.element_type for p in decision_bootstrap.elements}
        squad = _squad_section(picks, prediction_by_id, stats_by_id, warnings,
                               positions=positions, chip=chip, account=account)
    heavy_selling = None
    if decision_bootstrap is not None:
        heavy_selling = _heavy_selling(players, decision_bootstrap, warnings)
    return CalibrationReport(
        round=match_round,
        cumulative=_cumulative(match_round, players, prior_reports),
        players=tuple(players),
        unmatched_prediction_ids=tuple(unmatched),
        overall=aggregate(players),
        by_position=grouped(players, lambda line: line.position),
        by_uncertainty=grouped(players, lambda line: line.uncertainty.value),
        by_price_band=grouped(players, lambda line: _price_band(line.price)),
        minutes=_minutes_calibration(players),
        defcon=_defcon_sample(predictions, stats_by_id),
        squad=squad,
        heavy_selling=heavy_selling,
        warnings=tuple(warnings),
        predictions_source=predictions_source,
        drifted=tuple(drifted),
        condition_splits=condition_splits(players),
        decision=_with_errors(decision, players) if decision is not None else None,
        conditions_note=conditions_note,
        transfers=transfers,
    )


def condition_splits(players: Sequence[PlayerLine]) -> tuple[ConditionSplit, ...]:
    """Each condition read on any player, in first-read order."""
    codes = list(dict.fromkeys(code for line in players for code in line.conditions))
    splits = []
    for code in codes:
        read = [(line.conditions[code].holds, line.error)
                for line in players if code in line.conditions]
        flagged = [error for holds, error in read if holds is True]
        rest = [error for holds, error in read if holds is False]
        splits.append(ConditionSplit(
            code=code, flagged=_error_slice(flagged), rest=_error_slice(rest),
            unread=sum(1 for holds, _ in read if holds is None)))
    return tuple(splits)


def _error_slice(errors: Sequence[float]) -> ErrorSlice:
    return ErrorSlice(n=len(errors), error=sum(errors) / len(errors) if errors else None)


def _with_errors(decision: DecisionLine, players: Sequence[PlayerLine]) -> DecisionLine:
    error = {line.id: line.error for line in players}
    moves = tuple(move.model_copy(update={"out_error": error.get(move.out),
                                          "into_error": error.get(move.into)})
                  for move in decision.moves)
    return decision.model_copy(update={"moves": moves})


def _heavy_selling(
    players: Sequence[PlayerLine], bootstrap: Bootstrap, warnings: list[str]
) -> HeavySellingCheck | None:
    total_players = bootstrap.total_players
    if total_players is None:
        warnings.append(
            "decision bootstrap has no total_players — heavy-selling line skipped"
        )
        return None
    owned = {
        player.id: player
        for player in bootstrap.elements
        if player.selected_by_percent >= HEAVY_SELLING_MIN_OWNERSHIP_PCT
    }
    if any(
        player.transfers_in_event is None or player.transfers_out_event is None
        for player in owned.values()
    ):
        warnings.append(
            "decision bootstrap lacks event transfer counts — heavy-selling "
            "line skipped"
        )
        return None
    heavy_ids = set()
    for player in owned.values():
        owners = player.selected_by_percent / 100 * total_players
        net = player.transfers_in_event - player.transfers_out_event
        if owners > 0 and net / owners <= HEAVY_SELLING_NET_SHARE:
            heavy_ids.add(player.id)
    heavy = [line for line in players if line.id in heavy_ids]
    rest = [line for line in players if line.id in owned and line.id not in heavy_ids]
    return HeavySellingCheck(
        heavy_ids=tuple(sorted(line.id for line in heavy)),
        heavy=_starts_slice(heavy),
        rest=_starts_slice(rest),
    )


def _starts_slice(players: Sequence[PlayerLine]) -> StartsSlice:
    return StartsSlice(
        n=len(players),
        expected_starts=round(sum(line.p_start for line in players), 2),
        actual_starts=sum(1 for line in players if line.started),
        error=(
            round(sum(line.error for line in players) / len(players), 3)
            if players else None
        ),
    )


def _cumulative(
    match_round: int,
    players: Sequence[PlayerLine],
    prior_reports: Sequence[CalibrationReport],
) -> CumulativeStats:
    rounds = sorted([report.round for report in prior_reports] + [match_round])
    duplicates = {r for r in rounds if rounds.count(r) > 1}
    if duplicates:
        raise ValueError(
            f"round {min(duplicates)} appears more than once in the pooled "
            "reports — a recalibrated round replaces its file, it is never "
            "passed as a prior"
        )
    pooled = [line for report in prior_reports for line in report.players]
    pooled.extend(players)
    return CumulativeStats(
        rounds=tuple(rounds),
        overall=aggregate(pooled),
        by_position=grouped(pooled, lambda line: line.position),
        minutes_brier=brier(pooled),
        minutes_n=len(pooled),
    )


def load_report(path: Path) -> CalibrationReport:
    document = json.loads(path.read_text(encoding="utf-8"))
    version = document.get("schema_version") if isinstance(document, dict) else None
    if version != SCHEMA_VERSION:
        raise ValueError(
            f"{path} has schema_version {version!r}, expected {SCHEMA_VERSION} — "
            "regenerate it with `fpl calibrate` (calibration files are derived)"
        )
    return CalibrationReport.model_validate(document)


def _defcon_sample(
    predictions: tuple[PlayerPrediction, ...],
    stats_by_id: dict[int, LiveStats],
) -> tuple[DefconLine, ...]:
    lines = []
    for prediction in predictions:
        threshold = DEFCON_THRESHOLDS.get(prediction.position.name)
        stats = stats_by_id.get(prediction.id)
        if threshold is None or stats is None:
            continue
        if stats.minutes < DEFCON_MINUTES_FLOOR:
            continue
        value = stats.defensive_contribution or 0.0
        lines.append(
            DefconLine(
                id=prediction.id,
                name=prediction.name,
                position=prediction.position.name,
                minutes=stats.minutes,
                value=value,
                threshold=threshold,
                hit=value >= threshold,
            )
        )
    return tuple(lines)


def _squad_section(
    picks: PlannedPicks,
    prediction_by_id: dict[int, PlayerPrediction],
    stats_by_id: dict[int, LiveStats],
    warnings: list[str],
    *,
    positions: Mapping[int, Position],
    chip: str | None = None,
    account: AccountScore | None = None,
) -> SquadSection:
    lines = []
    for pick in picks.in_position_order():
        prediction = prediction_by_id.get(pick.id)
        stats = stats_by_id.get(pick.id)
        if prediction is None:
            warnings.append(
                f"squad pick {pick.name or pick.id} (id {pick.id}) has no "
                "prediction row — excluded from the predicted total"
            )
        if stats is None:
            warnings.append(
                f"squad pick {pick.name or pick.id} (id {pick.id}) is missing "
                "from the live payload — excluded from the actual total"
            )
        lines.append(
            SquadPlayerLine(
                id=pick.id,
                name=pick.name,
                slot=pick.position,
                role="XI" if pick.starts else "bench",
                captain=pick.captain,
                vice=pick.vice,
                predicted=None if prediction is None else prediction.predicted,
                actual=None if stats is None else stats.total_points,
                minutes=None if stats is None else stats.minutes,
            )
        )
    xi = [line for line in lines if line.role == "XI"]
    captain_line = next(line for line in lines if line.captain)
    hindsight = max(
        (line for line in xi if line.actual is not None),
        key=lambda line: line.actual,
    )
    chosen_actual = captain_line.actual or 0
    fielded = score_lineup(picks, stats_by_id, positions, chip=chip)
    names = {line.id: line.name for line in lines}
    if fielded.unknown_positions:
        listed = ", ".join(names[pid] or str(pid) for pid in fielded.unknown_positions)
        warnings.append(f"position unknown for {listed} — left out of the automatic "
                        "substitutions, so the squad total may differ from FPL's")
    return SquadSection(
        predicted_xi_total=round(
            sum(line.predicted or 0.0 for line in xi) + (captain_line.predicted or 0.0),
            2,
        ),
        actual_xi_total=fielded.points,
        players=tuple(lines),
        captain=CaptainReport(
            chosen_id=captain_line.id,
            chosen_name=captain_line.name,
            chosen_predicted=captain_line.predicted,
            chosen_actual=chosen_actual,
            hindsight_best_id=hindsight.id,
            hindsight_best_name=hindsight.name,
            hindsight_best_actual=hindsight.actual or 0,
            forgone=(hindsight.actual or 0) - chosen_actual,
        ),
        bench_points_stranded=fielded.bench,
        chip=chip,
        auto_subs=tuple(AutoSub(out=sub.out, out_name=names[sub.out], into=sub.into,
                                into_name=names[sub.into]) for sub in fielded.auto_subs),
        armband_id=fielded.armband,
        account=account,
    )


SQUAD_MISS_THRESHOLD = 3.0


@dataclass(frozen=True)
class SquadMiss:
    id: int
    name: str
    slot: int
    error: float


def squad_misses(report: CalibrationReport) -> tuple[SquadMiss, ...]:
    """Squad rows, in slot order, whose ledger error exceeds the threshold in
    absolute value. The ledger keeps three decimals, so 5.998 → 9 (+3.002)
    is a miss although it prints as +3.00."""
    if report.squad is None:
        return ()
    errors = {line.id: line.error for line in report.players}
    return tuple(
        SquadMiss(line.id, line.name, line.slot, errors[line.id])
        for line in report.squad.players
        if line.predicted is not None and line.id in errors
        and abs(errors[line.id]) > SQUAD_MISS_THRESHOLD
    )


def aggregate(players: Sequence[PlayerLine]) -> Aggregate:
    errors = [line.error for line in players]
    return Aggregate(
        n=len(errors),
        bias=round(sum(errors) / len(errors), 3),
        mae=round(sum(abs(e) for e in errors) / len(errors), 3),
    )


def grouped(
    players: Sequence[PlayerLine], key: Callable[[PlayerLine], str]
) -> dict[str, Aggregate]:
    groups: dict[str, list[PlayerLine]] = {}
    for line in players:
        groups.setdefault(key(line), []).append(line)
    return {name: aggregate(lines) for name, lines in groups.items()}


def _price_band(price: float) -> str:
    if price < 5.5:
        return "<5.5"
    if price < 8.0:
        return "5.5-7.9"
    return ">=8.0"


def _minutes_calibration(players: Sequence[PlayerLine]) -> MinutesCalibration:
    return MinutesCalibration(
        n=len(players),
        brier=brier(players),
        expected_starts=round(sum(line.p_start for line in players), 2),
        actual_starts=sum(1 for line in players if line.started),
    )


def brier(players: Sequence[PlayerLine]) -> float:
    squared = [(line.p_start - (1 if line.started else 0)) ** 2 for line in players]
    return round(sum(squared) / len(squared), 4)


def _prediction_filename(position: Position) -> str:
    return f"players-{position.name}.json"


def load_predictions(analysis_dir: Path) -> tuple[PlayerPrediction, ...]:
    if not analysis_dir.is_dir():
        raise ValueError(f"no analysis directory at {analysis_dir}")
    missing = [
        _prediction_filename(position)
        for position in PREDICTION_POSITIONS
        if not (analysis_dir / _prediction_filename(position)).is_file()
    ]
    if missing:
        raise ValueError(
            f"analysis at {analysis_dir} is incomplete — missing "
            f"{', '.join(missing)}"
        )
    predictions: dict[int, PlayerPrediction] = {}
    for position in PREDICTION_POSITIONS:
        path = analysis_dir / _prediction_filename(position)
        for prediction in _load_position_file(path, position):
            existing = predictions.get(prediction.id)
            if existing is not None:
                raise ValueError(
                    f"player id {prediction.id} appears in both "
                    f"{_prediction_filename(existing.position)} and "
                    f"{_prediction_filename(position)}"
                )
            predictions[prediction.id] = prediction
    return tuple(predictions.values())


def _load_position_file(path: Path, position: Position) -> list[PlayerPrediction]:
    try:
        rows = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"{path.name} is not valid JSON: {exc}") from None
    if not isinstance(rows, list):
        raise ValueError(f"{path.name} must be a JSON list of prediction rows")
    parsed = []
    for index, row in enumerate(rows):
        try:
            parsed.append(
                PlayerPrediction.model_validate({**row, "position": position})
            )
        except ValidationError as exc:
            first = exc.errors()[0]
            raise ValueError(
                f"{path.name} row {index} (id {row.get('id', '?')}): "
                f"{first.get('loc')} {first.get('msg')}"
            ) from None
    return parsed
