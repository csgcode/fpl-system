"""The decision record of a gameweek: what we predicted when we decided.

Prediction files on disk can be rewritten after the decision. The record is
the predictions lock `fpl plan` writes next to final.md when it exists, else
the commit that first adds data/decisions/gw{M}/final.md; a `correct record`
commit only modifies final.md, so it is never chosen.
"""

from __future__ import annotations

import hashlib
import io
import json
import subprocess
import tarfile
import tempfile
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from fpl.calibrate import PREDICTION_POSITIONS, PlayerPrediction, load_predictions
from fpl.clock import utcnow
from fpl.state import parse_state_picks

_FINAL_FILENAME = "final.md"
LOCK_FILENAME = "predictions.lock.json"
LOCK_SCHEMA_VERSION = 1
_PLAYERS_FILES = tuple(f"players-{position.name}.json" for position in PREDICTION_POSITIONS)


def _git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(repo), *args], check=True,
                          capture_output=True, text=True).stdout


def repo_root(path: Path) -> Path:
    try:
        top = _git(path, "rev-parse", "--show-toplevel").strip()
    except (OSError, subprocess.CalledProcessError):
        raise ValueError(f"{path} is not inside a git repository — "
                         "pass --predictions-from worktree") from None
    return Path(top).resolve()


def decision_commit(repo: Path, gw: int, decisions_rel: str = "data/decisions") -> str | None:
    shas = _git(repo, "log", "--diff-filter=A", "--format=%H", "--",
                f"{decisions_rel}/gw{gw}/final.md").split()
    return shas[-1] if shas else None


def materialize(repo: Path, commit: str, paths: Sequence[str], dest: Path) -> None:
    """Writes `paths` as they were at `commit` under `dest`, keeping repo-relative paths."""
    archive = subprocess.run(["git", "-C", str(repo), "archive", commit, "--", *paths],
                             check=True, capture_output=True).stdout
    with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
        tar.extractall(dest, filter="data")


def drifted(repo: Path, commit: str, paths: Sequence[str]) -> list[str]:
    """Paths under `paths` whose working-tree state differs from `commit`."""
    return sorted(_git(repo, "diff", "--name-only", commit, "--", *paths).split())


@dataclass(frozen=True)
class RecordPredictions:
    predictions: tuple[PlayerPrediction, ...]
    source: str
    drifted: tuple[str, ...]


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _lock_document(analysis_dir: Path, gw: int) -> dict | None:
    names = [name for name in _PLAYERS_FILES if (analysis_dir / name).is_file()]
    if not names:
        return None
    rows: dict[str, list] = {}
    for name in names:
        for row in json.loads((analysis_dir / name).read_text(encoding="utf-8")):
            rows[str(row["id"])] = [row["ep_gw"][0], row["p_start"]]
    return {
        "schema_version": LOCK_SCHEMA_VERSION,
        "gw": gw,
        "files": {name: _sha256(analysis_dir / name) for name in sorted(names)},
        "rows": rows,
    }


def write_lock(
    analysis_dir: Path,
    lock_path: Path,
    gw: int,
    *,
    deadline: datetime,
    now: Callable[[], datetime] = utcnow,
) -> list[str]:
    """Locks the gw's prediction files: their sha256 and each row's
    [ep_gw[0], p_start]. Only before the gw's deadline, so a lock is never
    built from files rewritten after the decision. Before the deadline a lock
    whose hashes differ from the files on disk is replaced, the old one kept
    as predictions.lock.v{k}.json, so the lock follows the last decision made
    in time. Returns warnings; a lock that cannot be built is a warning, not
    an error."""
    if now() >= deadline:
        return [f"gw{gw} deadline passed — predictions lock not written"]
    try:
        document = _lock_document(analysis_dir, gw)
    except (OSError, ValueError, TypeError, KeyError, IndexError) as exc:
        return [f"players-*.json for gw{gw} unreadable ({exc!r}) — predictions lock not written"]
    if document is None:
        return [f"no players-*.json for gw{gw} — predictions lock not written"]
    warnings: list[str] = []
    if lock_path.exists():
        try:
            locked = json.loads(lock_path.read_text(encoding="utf-8")).get("files")
        except (OSError, ValueError, AttributeError):
            locked = None
        if locked == document["files"]:
            return []
        archive = _archive_path(lock_path)
        lock_path.rename(archive)
        warnings.append(f"predictions lock {lock_path} replaced — players-*.json changed "
                        f"since it was written; previous lock archived as {archive}")
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    with lock_path.open("x", encoding="utf-8") as handle:
        handle.write(json.dumps(document, indent=1) + "\n")
    return warnings


def decided_pool_starts(decision_dir: Path, gw: int) -> dict[int, float]:
    """The locked gameweek-N start probability of every predicted player
    outside the decided 15, by id. Empty without a predictions lock: the
    gameweek is not decided yet."""
    lock_path = decision_dir / LOCK_FILENAME
    if not lock_path.is_file():
        return {}
    rows = _read_lock(lock_path, gw)[1]
    final = (decision_dir / _FINAL_FILENAME).read_text(encoding="utf-8")
    owned = {pick.id for pick in parse_state_picks(final, expected_gw=gw).picks}
    return {pid: p_start for pid, (_, p_start) in rows.items() if pid not in owned}


def _archive_path(lock_path: Path) -> Path:
    stem = lock_path.name.removesuffix(".json")
    k = 1
    while (archive := lock_path.with_name(f"{stem}.v{k}.json")).exists():
        k += 1
    return archive


def _display_dir(analysis_root: Path, gw: int) -> Path:
    """The gw's analysis directory as drift reports name it: repo-relative
    inside a git repository, else relative to the analysis root's parent."""
    try:
        repo = repo_root(analysis_root.resolve())
    except ValueError:
        return Path(analysis_root.name) / f"gw{gw}"
    return (analysis_root.resolve() / f"gw{gw}").relative_to(repo)


def _read_lock(
    lock_path: Path, gw: int
) -> tuple[dict[str, str], dict[int, tuple[float, float]], bytes]:
    """The lock's file hashes, its rows as id → (ep_gw[0], p_start), and its
    bytes."""
    raw = lock_path.read_bytes()
    try:
        lock = json.loads(raw)
        files: dict[str, str] = lock["files"]
        rows = {int(key): (float(ep), float(p_start))
                for key, (ep, p_start) in lock["rows"].items()}
    except (ValueError, TypeError, KeyError, AttributeError):
        raise ValueError(f"{lock_path} is not a valid predictions lock — "
                         "pass --predictions-from worktree") from None
    if lock.get("schema_version") != LOCK_SCHEMA_VERSION:
        raise ValueError(f"{lock_path} has schema_version {lock.get('schema_version')!r}, "
                         f"expected {LOCK_SCHEMA_VERSION}")
    if lock.get("gw") != gw:
        raise ValueError(f"{lock_path} locks gw{lock.get('gw')}, not gw{gw} — "
                         "pass --predictions-from worktree")
    return files, rows, raw


def _lock_predictions(analysis_root: Path, gw: int, lock_path: Path) -> RecordPredictions:
    analysis_dir = analysis_root / f"gw{gw}"
    files, rows, raw = _read_lock(lock_path, gw)
    on_disk = load_predictions(analysis_dir)
    missing = sorted(set(rows) - {prediction.id for prediction in on_disk})
    if missing:
        ids = ", ".join(str(i) for i in missing)
        raise ValueError(
            f"{lock_path} locks player id{'s' if len(missing) > 1 else ''} {ids} "
            "absent from every players-*.json on disk — pass --predictions-from "
            "worktree to calibrate the files on disk"
        )
    changed = {name for name in _PLAYERS_FILES
               if files.get(name) != _sha256(analysis_dir / name)}
    predictions = []
    for prediction in on_disk:
        if f"players-{prediction.position.name}.json" not in changed:
            predictions.append(prediction)
        elif prediction.id in rows:
            ep, p_start = rows[prediction.id]
            predictions.append(PlayerPrediction.model_validate({
                **prediction.model_dump(),
                "ep_gw": (ep, *prediction.ep_gw[1:]),
                "p_start": p_start,
            }))
    source = f"lock {hashlib.sha256(raw).hexdigest()[:12]}"
    shown = _display_dir(analysis_root, gw) if changed else analysis_dir
    return RecordPredictions(tuple(predictions), source,
                             tuple(str(shown / name) for name in sorted(changed)))


def _repo_relative(path: Path, repo: Path, flag: str) -> str:
    try:
        return str(path.relative_to(repo))
    except ValueError:
        raise ValueError(f"{flag} {path} is outside the git repository {repo} — "
                         "pass --predictions-from worktree") from None


def record_predictions(analysis_root: Path, decisions_root: Path, gw: int) -> RecordPredictions:
    """The gw's predictions as locked by `fpl plan`, else as committed in its
    decision commit, plus the prediction files changed on disk since."""
    lock_path = decisions_root / f"gw{gw}" / LOCK_FILENAME
    if lock_path.is_file():
        return _lock_predictions(analysis_root, gw, lock_path)
    repo = repo_root(analysis_root.resolve())
    rel = str(Path(_repo_relative(analysis_root.resolve(), repo, "--analysis-root")) / f"gw{gw}")
    decisions_rel = _repo_relative(decisions_root.resolve(), repo, "--decisions-root")
    sha = decision_commit(repo, gw, decisions_rel=decisions_rel)
    if sha is None:
        raise ValueError(
            f"gw{gw} has no decision commit (no commit adds {decisions_rel}/gw{gw}/final.md) "
            "— pass --predictions-from worktree to calibrate the files on disk"
        )
    with tempfile.TemporaryDirectory() as tmp:
        materialize(repo, sha, [rel], Path(tmp))
        predictions = load_predictions(Path(tmp) / rel)
    return RecordPredictions(predictions, f"commit {sha[:12]}",
                             tuple(drifted(repo, sha, [rel])))


def decided_forecasts(analysis_root: Path, decisions_root: Path,
                      gw: int) -> tuple[tuple[PlayerPrediction, ...], str] | None:
    """Every gameweek of the gw's predictions as decided, and where they were
    read: the files on disk when they are the ones the predictions lock names,
    else those of the decision commit. None for a gameweek never decided. A
    lock keeps gameweek N's EP only, so files it does not name cannot be
    repaired from it and refuse."""
    analysis_dir = analysis_root / f"gw{gw}"
    lock_path = decisions_root / f"gw{gw}" / LOCK_FILENAME
    locked = None
    if lock_path.is_file():
        locked, _, raw = _read_lock(lock_path, gw)
        if _is_locked(analysis_dir, locked):
            return load_predictions(analysis_dir), f"lock {hashlib.sha256(raw).hexdigest()[:12]}"
    try:
        repo = repo_root(analysis_root.resolve())
        rel = str(analysis_root.resolve().relative_to(repo) / f"gw{gw}")
        decisions_rel = str(decisions_root.resolve().relative_to(repo))
    except ValueError:
        raise ValueError(f"gw{gw}: no predictions lock matches the players files on disk, and "
                         f"{analysis_root} and {decisions_root} are not in one git repository "
                         f"to read its decision commit from") from None
    sha = decision_commit(repo, gw, decisions_rel)
    if sha is None:
        if locked is None and not (decisions_root / f"gw{gw}" / _FINAL_FILENAME).is_file():
            return None
        raise ValueError(f"gw{gw}: the decided players files are not on disk and no commit "
                         f"adds its final.md")
    with tempfile.TemporaryDirectory() as tmp:
        try:
            materialize(repo, sha, [rel], Path(tmp))
        except subprocess.CalledProcessError:
            raise ValueError(f"gw{gw}: decision commit {sha[:12]} holds no {rel}") from None
        if locked is not None and not _is_locked(Path(tmp) / rel, locked):
            raise ValueError(f"gw{gw}: neither the players files on disk nor those of decision "
                             f"commit {sha[:12]} are the ones {lock_path} names")
        return load_predictions(Path(tmp) / rel), f"commit {sha[:12]}"


def _is_locked(analysis_dir: Path, files: dict[str, str]) -> bool:
    return set(files) == set(_PLAYERS_FILES) and all(
        (analysis_dir / name).is_file() and _sha256(analysis_dir / name) == digest
        for name, digest in files.items())
