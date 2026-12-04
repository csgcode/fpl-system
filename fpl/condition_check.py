"""The transfer-bar conditions against what happened (docs/ep-model.md §7).

`calibrate` records, for every predicted player of round M, each move
condition read on his own numbers before the round (`read_conditions`), and
the round's decision: the free transfers held at its deadline and the moves
made (`read_decision`). `fpl conditions` pools those ledgers and asks, for
each condition, whether the players it flags missed their EP by more than the
rest: flagged-minus-unflagged mean error, with standard errors clustered by
club and by gameweek. `ft_held` is judged on moves instead: the bought
player's error minus the sold player's, moves made holding 3 or more free
transfers against the rest. Read-only: it changes no setting.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from fpl.calibrate import CalibrationReport, ConditionReading, DecisionLine, MoveLine
from fpl.models import Bootstrap
from fpl.objective import PLAYING_POSITIONS, rows_from_documents
from fpl.persistence import RETRO_ROOT, ledger_paths, load_ledgers
from fpl.plan import pair_by_position
from fpl.season_store import History
from fpl.service import load_cached_bootstrap
from fpl.squad_base import latest_final, squad_base
from fpl.state import parse_state
from fpl.store import SnapshotStore
from fpl.transfer_bar import (
    DEADLINE_SCOPE,
    DEFAULT_BAR,
    BarConfig,
    MoveFacts,
    Reading,
    load_form,
    player_readings,
)

EXIT_ERROR = 1
PLAYER_UNIT = "player"
MOVE_UNIT = "move"
# Chips whose moves are not judged by the free-transfer rule.
UNJUDGED_CHIPS = frozenset({"wildcard", "freehit"})


# ----------------------------------------------------- reading a round


def _ledger_reading(found: Reading) -> ConditionReading:
    return ConditionReading(holds=found.holds, values=dict(found.values))


def read_conditions(history: History, store: SnapshotStore, analysis_root: Path,
                    retro_root: Path, match_round: int, ids: Iterable[int],
                    config: BarConfig = DEFAULT_BAR) -> dict[int, dict[str, ConditionReading]]:
    """Each id's move conditions as they read before round `match_round`:
    match rows and club xG of the earlier rounds, the earlier ledgers, and
    the model rates in the round's players-*.json on disk. Raises when an
    input is missing."""
    bootstrap = load_cached_bootstrap(store, match_round)
    analysis_dir = analysis_root / f"gw{match_round}"
    documents: list[dict] = []
    for position in sorted(PLAYING_POSITIONS):
        path = analysis_dir / f"players-{position.name}.json"
        if not path.is_file():
            raise ValueError(f"no {path}")
        documents += json.loads(path.read_text(encoding="utf-8"))
    wanted = set(ids)
    rows = {pid: row for pid, row in rows_from_documents(documents, bootstrap).items()
            if pid in wanted}
    form = load_form(history, match_round, sorted(rows), retro_root=retro_root)
    return {pid: {code: _ledger_reading(found)
                  for code, found in player_readings(row, form, config).items()}
            for pid, row in rows.items()}


def read_decision(decisions_root: Path, bootstrap: Bootstrap, match_round: int,
                  config: BarConfig = DEFAULT_BAR) -> DecisionLine:
    """Round `match_round`'s decision: the free transfers held at its
    deadline (the latest earlier final.md's free_transfers_banked), its
    chip, and the moves its picks made against the owned squad, paired by
    position."""
    base = squad_base(latest_final(match_round, decisions_root))
    previous_path, previous = base.path, base.state
    final_path = decisions_root / f"gw{match_round}" / "final.md"
    state = parse_state(final_path.read_text(encoding="utf-8"), expected_gw=match_round)
    if state.picks is None or previous.picks is None:
        raise ValueError(f"{final_path} or {previous_path} has no picks:")
    by_id = bootstrap.player_by_id()
    teams = bootstrap.team_by_id()
    outs = sorted(previous.picks.ids() - state.picks.ids())
    ins = sorted(state.picks.ids() - previous.picks.ids())
    moves = tuple(MoveLine(out=out, into=into, into_team=teams[by_id[into].team].short_name)
                  for out, into in pair_by_position(outs, ins, by_id))
    free = previous.free_transfers_banked
    facts = MoveFacts(None, None, free, None)  # type: ignore[arg-type]
    return DecisionLine(
        free_transfers=free, source=str(previous_path), chip=state.chip, moves=moves,
        conditions={c.code: _ledger_reading(c.reading(facts))
                    for c in config.conditions if c.scope == DEADLINE_SCOPE})


# ------------------------------------------------------------ the fit


@dataclass(frozen=True)
class Unit:
    """One observation: its error, whether the condition held, and the club
    and round it is clustered on."""

    error: float
    flagged: bool
    club: str
    round: int


@dataclass(frozen=True)
class SplitFit:
    """Flagged-minus-rest mean error. `diff` is None without both groups; a
    standard error is None with fewer than two clusters of its kind."""

    n_flagged: int
    n_rest: int
    flagged_error: float | None
    rest_error: float | None
    diff: float | None
    se_club: float | None
    se_gw: float | None
    clubs: int
    rounds: int


def _mean(values: Sequence[float]) -> float | None:
    return sum(values) / len(values) if values else None


def split_fit(units: Sequence[Unit]) -> SplitFit:
    """OLS of error on the flag: the slope is the difference of the two
    means, and its standard error is clustered by club and, separately, by
    round (sum of each cluster's score, as `persistence` clusters)."""
    flagged = [u.error for u in units if u.flagged]
    rest = [u.error for u in units if not u.flagged]
    flagged_error, rest_error = _mean(flagged), _mean(rest)
    clubs = len({u.club for u in units})
    rounds = len({u.round for u in units})
    if flagged_error is None or rest_error is None:
        return SplitFit(len(flagged), len(rest), flagged_error, rest_error, None, None, None,
                        clubs, rounds)
    share = len(flagged) / len(units)
    sxx = sum((u.flagged - share) ** 2 for u in units)

    def clustered(key: Callable[[Unit], object]) -> float | None:
        scores: dict[object, float] = {}
        for u in units:
            residual = u.error - (flagged_error if u.flagged else rest_error)
            scores[key(u)] = scores.get(key(u), 0.0) + (u.flagged - share) * residual
        if len(scores) < 2:
            return None
        return math.sqrt(sum(s * s for s in scores.values())) / sxx

    return SplitFit(len(flagged), len(rest), flagged_error, rest_error,
                    flagged_error - rest_error, clustered(lambda u: u.club),
                    clustered(lambda u: u.round), clubs, rounds)


@dataclass(frozen=True)
class PooledSplit:
    code: str
    unit: str
    fit: SplitFit
    unread: int
    rounds_read: tuple[int, ...]


def pooled(reports: Iterable[CalibrationReport]) -> list[PooledSplit]:
    """One split per condition any ledger recorded: player conditions over
    every predicted player it was read on, deadline conditions over the
    moves made outside a wildcard or free hit week."""
    players: dict[str, list[Unit]] = {}
    moves: dict[str, list[Unit]] = {}
    unread: dict[str, int] = {}
    read_in: dict[str, set[int]] = {}
    for report in reports:
        for line in report.players:
            for code, found in line.conditions.items():
                read_in.setdefault(code, set()).add(report.round)
                if found.holds is None:
                    unread[code] = unread.get(code, 0) + 1
                    continue
                players.setdefault(code, []).append(
                    Unit(line.error, found.holds, line.team, report.round))
        decision = report.decision
        if decision is None or decision.chip in UNJUDGED_CHIPS:
            continue
        for code, found in decision.conditions.items():
            read_in.setdefault(code, set()).add(report.round)
            for move in decision.moves:
                if found.holds is None or move.residual is None:
                    unread[code] = unread.get(code, 0) + 1
                    continue
                moves.setdefault(code, []).append(
                    Unit(move.residual, found.holds, move.into_team, report.round))
    splits = []
    for unit, groups in ((PLAYER_UNIT, players), (MOVE_UNIT, moves)):
        for code in groups:
            splits.append(PooledSplit(code, unit, split_fit(groups[code]), unread.get(code, 0),
                                      tuple(sorted(read_in[code]))))
    return splits


# ------------------------------------------------------------ command


def register(add: Callable[..., argparse.ArgumentParser]) -> None:
    parser = add(
        "conditions",
        "do the transfer-bar conditions predict EP error: flagged minus unflagged, "
        "pooled over the calibration ledgers (read-only)",
        cached=False,
    )
    parser.add_argument("--retro-root", type=Path, default=RETRO_ROOT,
                        help="where gw{M}-calibration.json ledgers live; only M < --gw is read")
    parser.add_argument("--format", choices=("table", "json"), default="table")


def run(args: argparse.Namespace) -> int:
    try:
        ledger_paths(args.retro_root, args.gw)
        reports = load_ledgers(args.retro_root, args.gw)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return EXIT_ERROR
    rounds = [report.round for report in reports]
    splits = pooled(reports)
    if args.format == "json":
        print(json.dumps({"gw": args.gw, "rounds": rounds,
                          "conditions": [_document(split) for split in splits]}, indent=1))
        return 0
    read = sorted({r for split in splits for r in split.rounds_read})
    print(f"ledgers: rounds {_span(rounds)} from {args.retro_root}; conditions read in "
          + (", ".join(map(str, read)) if read else "none"))
    if not splits:
        print("no ledger recorded a condition: calibrate records them from this change on")
    for split in splits:
        print(_line(split))
    return 0


def _document(split: PooledSplit) -> dict[str, Any]:
    fit = split.fit
    return {"code": split.code, "unit": split.unit, "n_flagged": fit.n_flagged,
            "n_rest": fit.n_rest, "flagged_error": fit.flagged_error,
            "rest_error": fit.rest_error, "diff": fit.diff, "se_club": fit.se_club,
            "se_gw": fit.se_gw, "clubs": fit.clubs, "gws": fit.rounds, "unread": split.unread,
            "rounds_read": list(split.rounds_read)}


def _err(value: float | None) -> str:
    return "n/a" if value is None else f"{value:+.2f}"


def _se(value: float | None, count: int, noun: str) -> str:
    return (f"SE {noun} {'n/a' if value is None else f'{value:.2f}'} "
            f"({count} {noun}{'' if count == 1 else 's'})")


def _line(split: PooledSplit) -> str:
    fit = split.fit
    return (f"{split.code} ({split.unit}s): flagged n {fit.n_flagged}, err "
            f"{_err(fit.flagged_error)} | rest n {fit.n_rest}, err {_err(fit.rest_error)} | "
            f"diff {_err(fit.diff)}, {_se(fit.se_club, fit.clubs, 'club')}, "
            f"{_se(fit.se_gw, fit.rounds, 'GW')} | n/a {split.unread}")


def _span(rounds: Sequence[int]) -> str:
    if rounds == list(range(rounds[0], rounds[-1] + 1)):
        return f"{rounds[0]}-{rounds[-1]}" if len(rounds) > 1 else str(rounds[0])
    return ", ".join(map(str, rounds))
