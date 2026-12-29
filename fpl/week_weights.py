"""How much each gameweek of a six-gameweek transfer reading counts
(docs/ep-model.md §7).

`fpl week-weights --gw N` asks how well our own forecasts for 1 to 6 weeks
ahead have held up in the completed rounds and saves one weight per week
ahead. `lookup` finds the set gameweek N uses: its own, else the latest
earlier one, else the seed, else equal weights. The files sit beside the raw
data, so every reader of one data tree gets the same weights, whatever
analysis folder it scores.
"""

from __future__ import annotations

import argparse
import json
import math
import subprocess
import sys
import time
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

from pydantic import BaseModel, ConfigDict, ValidationError, model_validator

from fpl.decision_record import decided_forecasts
from fpl.ep import HORIZON
from fpl.gates import write_atomic
from fpl.models import EventLive
from fpl.state import MAX_GW, MIN_GW
from fpl.store import SnapshotStore, live_final

EQUAL_WEIGHTS = (1.0,) * HORIZON
SUM_TOLERANCE = 1e-6
SCHEMA_VERSION = 1
RULE = "fitted-1"
FILENAME = "week-weights.json"
SEED_FILENAME = "week-weights-seed.json"
MIN_MEAN_EP = 2.5
MIN_TARGET_ROUNDS = 3
MAX_STEP = 0.05
# Below the 60 s the data collector allows: a run it has given up on must not
# change the weights in the middle of a cycle.
MAX_SECONDS = 50.0
EXIT_ERROR = 1

Forecasts = Mapping[int, Mapping[int, Sequence[float]]]
Results = Mapping[int, Mapping[int, int]]


def check_weights(weights: Sequence[float]) -> None:
    if len(weights) != HORIZON or not all(math.isfinite(w) and w > 0 for w in weights) \
            or abs(math.fsum(weights) - HORIZON) > SUM_TOLERANCE:
        raise ValueError(f"week weights must be {HORIZON} positive numbers that sum to "
                         f"{HORIZON}, got {tuple(weights)}")


# ------------------------------------------------------------------- the fit


@dataclass(frozen=True)
class Fit:
    """`slopes` and `target_rounds` have one entry per week ahead: None and ()
    where too few rounds are known to fit it."""

    weights: tuple[float, ...]
    slopes: tuple[float | None, ...]
    target_rounds: tuple[tuple[int, ...], ...]


def fit(forecasts: Forecasts, results: Results, gw: int) -> Fit:
    """The weights gameweek `gw` may use, from forecasts and results of earlier
    gameweeks only. `forecasts` maps gameweek → player → EP per gameweek from
    it on; `results` maps round → player → points. For each week ahead, the
    slope of actual points on forecast EP says how much of a forecast
    difference came true; a weight goes half way from 1 to its slope's share."""
    slopes: list[float | None] = []
    targets: list[tuple[int, ...]] = []
    for ahead in range(HORIZON):
        rounds = sorted(d + ahead for d in forecasts
                        if d < gw and d + ahead < gw and d + ahead in results)
        pairs = [(ep[ahead], results[r].get(pid, 0))
                 for r in rounds for pid, ep in forecasts[r - ahead].items()
                 if ahead < len(ep) and _worth_holding(ep, r - ahead)]
        slope = _slope(pairs) if len(rounds) >= MIN_TARGET_ROUNDS else None
        slopes.append(slope)
        targets.append(tuple(rounds) if slope is not None else ())
    return Fit(_weights(slopes), tuple(slopes), tuple(targets))


def _worth_holding(ep: Sequence[float], gw: int) -> bool:
    left = min(HORIZON, MAX_GW - gw + 1)
    return math.fsum(ep[:left]) / left >= MIN_MEAN_EP


def _slope(pairs: Sequence[tuple[float, float]]) -> float | None:
    if not pairs:
        return None
    mean_x = math.fsum(x for x, _ in pairs) / len(pairs)
    mean_y = math.fsum(y for _, y in pairs) / len(pairs)
    spread = math.fsum((x - mean_x) ** 2 for x, _ in pairs)
    if not spread:
        return None
    return math.fsum((x - mean_x) * (y - mean_y) for x, y in pairs) / spread


def _weights(slopes: Sequence[float | None]) -> tuple[float, ...]:
    known = [max(slope, 0.0) for slope in slopes if slope is not None]
    mean = math.fsum(known) / len(known) if known else 0.0
    if len(known) < 2 or mean <= 0:
        return EQUAL_WEIGHTS
    raw = [1.0 if slope is None else 0.5 + 0.5 * max(slope, 0.0) / mean for slope in slopes]
    total = math.fsum(raw)
    return tuple(weight * HORIZON / total for weight in raw)


def limited(previous: Sequence[float] | None, fitted: Sequence[float]) -> tuple[float, ...]:
    """`fitted`, or the point on the way to it from `previous` at which the
    largest change is MAX_STEP. Both sets sum to HORIZON, so does the result."""
    if previous is None:
        return tuple(fitted)
    largest = max(abs(new - old) for new, old in zip(fitted, previous))
    if largest <= MAX_STEP:
        return tuple(fitted)
    share = MAX_STEP / largest
    return tuple(old + share * (new - old) for new, old in zip(fitted, previous))


# ------------------------------------------------------------ the saved file


class SavedWeights(BaseModel):
    """`fitted` is the fit before the limit; `previous` names the set the
    limit was measured from."""

    model_config = ConfigDict(frozen=True, extra="forbid", strict=True)

    schema_version: int
    rule: str
    gw: int
    weights: tuple[float, ...]
    fitted: tuple[float, ...]
    slopes: tuple[float | None, ...]
    target_rounds: tuple[tuple[int, ...], ...]
    left_out: dict[str, str]
    forecasts: dict[str, str]
    previous: str | None

    @model_validator(mode="after")
    def _consistent(self) -> SavedWeights:
        if self.schema_version != SCHEMA_VERSION:
            raise ValueError(f"schema_version {self.schema_version}, expected {SCHEMA_VERSION}")
        if not MIN_GW <= self.gw <= MAX_GW:
            raise ValueError(f"gw {self.gw} is not a gameweek")
        check_weights(self.weights)
        check_weights(self.fitted)
        if len(self.slopes) != HORIZON or len(self.target_rounds) != HORIZON:
            raise ValueError(f"slopes and target_rounds need {HORIZON} entries each")
        if not all(slope is None or math.isfinite(slope) for slope in self.slopes):
            raise ValueError("slopes must be finite")
        if not all(MIN_GW <= r < self.gw for r in self.rounds):
            raise ValueError(f"target rounds must be before gw{self.gw}")
        return self

    @property
    def rounds(self) -> tuple[int, ...]:
        return tuple(sorted({r for rounds in self.target_rounds for r in rounds}))


def read_saved(path: Path, gw: int | None = None) -> SavedWeights:
    """The set saved at `path`, which must be gameweek `gw`'s when given."""
    try:
        saved = SavedWeights.model_validate_json(path.read_text(encoding="utf-8"))
        if gw is not None and saved.gw != gw:
            raise ValueError(f"it is for gw{saved.gw}, not gw{gw}")
    except ValidationError as exc:
        first = exc.errors()[0]
        where = ".".join(map(str, first["loc"]))
        problem = f"{where}: {first['msg']}" if where else first["msg"]
        raise ValueError(_malformed(path, problem)) from None
    except (OSError, ValueError) as exc:
        raise ValueError(_malformed(path, str(exc))) from None
    return saved


def _malformed(path: Path, problem: str) -> str:
    return (f"{path} is not a valid week weights file: {problem} — restore it from git, or "
            f"remove it to use the set saved before it")


def analysis_root(raw_root: Path) -> Path:
    return raw_root.parent / "analysis"


def seed_path(raw_root: Path) -> Path:
    return raw_root.parent / "model" / SEED_FILENAME


def saved_path(root: Path, gw: int) -> Path:
    return root / f"gw{gw}" / FILENAME


@dataclass(frozen=True)
class WeekWeights:
    """The weights gameweek `gw` uses and `source`, where they come from: own,
    carried (an earlier gameweek's), seed, none (nothing saved) or setting
    (HORIZON_WEIGHTS in fpl/objective.py)."""

    gw: int
    values: tuple[float, ...]
    source: str
    fitted_for: int | None = None
    rounds: tuple[int, ...] = ()

    def text(self) -> str:
        rounds = f"rounds {span(self.rounds)}" if self.rounds else "too few rounds"
        unsaved = f"(no refit saved for GW{self.gw})"
        return {
            "own": f"fitted on {rounds} for GW{self.fitted_for}",
            "carried": f"carried from GW{self.fitted_for} {unsaved}",
            "seed": f"from the seed fitted on {rounds} {unsaved}",
            "none": "no saved weights",
            "setting": "set by HORIZON_WEIGHTS in fpl/objective.py, saved weights switched off",
        }[self.source]

    def document(self) -> dict:
        return {"source": self.source, "fitted_for": self.fitted_for,
                "rounds": list(self.rounds)}


def lookup(raw_root: Path, gw: int) -> WeekWeights:
    """Gameweek `gw`'s own set, else the latest earlier one, else the seed from
    the gameweek it is made for, else equal weights. Never a later one."""
    root = analysis_root(raw_root)
    if saved_path(root, gw).is_file():
        own = read_saved(saved_path(root, gw), gw)
        return WeekWeights(gw, own.weights, "own", gw, own.rounds)
    earlier = _earlier(root, seed_path(raw_root), gw)
    if earlier is None:
        return WeekWeights(gw, EQUAL_WEIGHTS, "none")
    source, saved = earlier
    return WeekWeights(gw, saved.weights, source, saved.gw, saved.rounds)


def _earlier(root: Path, seed: Path, gw: int) -> tuple[str, SavedWeights] | None:
    for before in range(gw - 1, MIN_GW - 1, -1):
        if saved_path(root, before).is_file():
            return "carried", read_saved(saved_path(root, before), before)
    if seed.is_file() and (saved := read_saved(seed)).gw <= gw:
        return "seed", saved
    return None


def span(rounds: Sequence[int]) -> str:
    parts: list[list[int]] = []
    for r in rounds:
        if parts and parts[-1][-1] == r - 1:
            parts[-1].append(r)
        else:
            parts.append([r])
    return ", ".join(str(p[0]) if len(p) == 1 else f"{p[0]}-{p[-1]}" for p in parts)


# --------------------------------------------------------------- the command


def load_results(raw_root: Path, gw: int) -> tuple[dict[int, dict[int, int]], dict[int, str]]:
    """Points per player of every round before `gw` whose saved live stats are
    final, and why each other round is left out."""
    store = SnapshotStore(raw_root)
    results: dict[int, dict[int, int]] = {}
    left_out: dict[int, str] = {}
    for r in range(MIN_GW, gw):
        name = f"event-live-e{r}"
        places = [place for place in range(r + 1, gw + 1) if store.exists(place, name)]
        final = next((p for p in places if live_final(raw_root, p, r) is not None), None)
        if final is None:
            left_out[r] = ("saved live stats are not final" if places
                           else "no live stats saved")
            continue
        path = store.path(final, name)
        try:
            live = EventLive.model_validate_json(path.read_text(encoding="utf-8"))
        except ValidationError as exc:
            raise ValueError(f"{path} is not valid live stats "
                             f"({exc.error_count()} problems)") from None
        results[r] = {pid: stats.total_points for pid, stats in live.by_id().items()}
    return results, left_out


def build(raw_root: Path, analysis: Path, decisions: Path, seed: Path, gw: int,
          out: Path) -> SavedWeights:
    """The document for gameweek `gw`. The limit is measured from the latest
    earlier gameweek's set, else the seed, and never from `out`: a rerun
    starts where the first run did."""
    if gw <= MIN_GW:
        raise ValueError(f"no gameweek before gw{gw} to fit week weights on")
    results, left_out = load_results(raw_root, gw)
    forecasts: dict[int, dict[int, tuple[float, ...]]] = {}
    sources: dict[int, str] = {}
    for d in range(MIN_GW, max(results, default=0) + 1):
        found = decided_forecasts(analysis, decisions, d)
        if found is None:
            sources[d] = "none: the gameweek has no decision"
            continue
        predictions, sources[d] = found
        forecasts[d] = {p.id: p.ep_gw for p in predictions}
    fitted = fit(forecasts, results, gw)
    same = seed.resolve() == out.resolve()
    earlier = None if same else _earlier(analysis, seed, gw)
    previous = None if earlier is None else earlier[1].weights
    return SavedWeights(
        schema_version=SCHEMA_VERSION, rule=RULE, gw=gw,
        weights=limited(previous, fitted.weights), fitted=fitted.weights, slopes=fitted.slopes,
        target_rounds=fitted.target_rounds,
        left_out={str(r): why for r, why in left_out.items()},
        forecasts={str(d): source for d, source in sources.items()},
        previous=None if earlier is None else
        "seed" if earlier[0] == "seed" else f"gw{earlier[1].gw}")


def register(add) -> None:
    parser = add(
        "week-weights",
        "fit how much each of the six gameweeks counts in `objective`'s transfer readings from "
        "how well past forecasts held up; writes data/analysis/gw{N}/week-weights.json",
        cached=False)
    parser.add_argument("--analysis-root", type=Path,
                        help="forecasts read and weights written here (default: analysis/ beside "
                             "--data-root, the only place `objective` reads weights from)")
    parser.add_argument("--decisions-root", type=Path,
                        help="decided gameweeks (default: decisions/ beside --data-root)")
    parser.add_argument("--out", type=Path,
                        help="write to this file instead, also after gw{N} is decided")


def run(data_root: Path, args: argparse.Namespace,
        clock: Callable[[], float] = time.monotonic) -> int:
    started = clock()
    gw = args.gw
    analysis = args.analysis_root or analysis_root(data_root)
    decisions = args.decisions_root or data_root.parent / "decisions"
    out = args.out or saved_path(analysis, gw)
    try:
        if args.out is None and (decisions / f"gw{gw}" / "final.md").is_file():
            raise ValueError(f"gw{gw} is decided (final.md exists): its week weights are part of "
                             f"the decision record; write a what-if with --out")
        saved = build(data_root, analysis, decisions, seed_path(data_root), gw, out)
        if clock() - started > MAX_SECONDS:
            raise ValueError(f"the fit took over {MAX_SECONDS:g} s; nothing was written")
        write_atomic(out, json.dumps(saved.model_dump(mode="json"), indent=1) + "\n")
    except (OSError, ValueError, KeyError, TypeError, subprocess.CalledProcessError) as exc:
        print("error: week weights: " + " ".join(str(exc).split()), file=sys.stderr)
        return EXIT_ERROR
    for line in _lines(saved, out):
        print(line)
    return 0


def _lines(saved: SavedWeights, out: Path):
    yield f"wrote {out}"
    fitted_on = f"rounds {span(saved.rounds)}" if saved.rounds else "too few rounds: equal weights"
    yield f"week weights gw{saved.gw}: {_values(saved.weights)}; fitted on {fitted_on}"
    if saved.weights != saved.fitted:
        yield (f"limited: the fit is {_values(saved.fitted)}; no weight moves more than "
               f"{MAX_STEP:g} from the {saved.previous} set")
    elif saved.previous is None:
        yield "limit: none, there is no earlier set"
    else:
        yield f"limit: not reached, measured from the {saved.previous} set"
    yield "slopes: " + ", ".join("n/a" if s is None else f"{s:.2f}" for s in saved.slopes)
    for r, why in saved.left_out.items():
        yield f"left out: round {r}, {why}"
    for d, source in saved.forecasts.items():
        if source.startswith("none"):
            yield f"left out: forecasts of gw{d}, {source.removeprefix('none: ')}"


def _values(weights: Sequence[float]) -> str:
    return ", ".join(f"{weight:.3f}" for weight in weights)
