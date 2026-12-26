"""The squad a gameweek starts from, read from the decision record.

A free hit squad lasts one gameweek: afterwards the account owns the squad
it held before the chip, with that squad's bank. So when the latest final.md
played `chip: freehit`, its picks, bank and team value are replaced by those
of the latest final.md before it, and everything else (gw, chip, chips_used,
free_transfers_banked, chip_plan, transfers_made) stays the latest's.

A late swap (`fpl late-swap`) made after the decision changes the 15 of a
wildcard week for good, while that week's final.md keeps the decision. The
squad is then read from the swap's final.md, but only when the executor's run
log's last word is that this very plan's transfers are in place on the entry,
and only while that week's final.md has no CORRECTION section: a record
corrected after the deadline is the squad as it was found.
"""

from __future__ import annotations

import hashlib
import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path

from fpl.runlog import run_log_path
from fpl.state import DecisionState, parse_state

FREE_HIT = "freehit"
LATE_SWAP_ROOT = Path("data/late/swap")
_IN_PLACE = frozenset({"applied", "already-applied"})
_FINAL_DIR = re.compile(r"^gw(\d+)$")
_FINAL_FILENAME = "final.md"
_CORRECTED = re.compile(r"^## CORRECTION\b", re.MULTILINE)


@dataclass(frozen=True)
class SquadBase:
    """`state` is the STATE of `path` with picks, bank and team_value taken
    from `squad_path`, which differs from `path` only after a free hit or a
    late swap; `swapped` says the squad includes a late swap."""

    state: DecisionState
    path: Path
    squad_path: Path
    swapped: bool = False


def squad_base(path: Path, *, expected_gw: int | None = None) -> SquadBase:
    latest = parse_state(path.read_text(encoding="utf-8"), expected_gw=expected_gw)
    owned_path, owned = path, latest
    while owned.chip == FREE_HIT:
        try:
            owned_gw, owned_path = _latest(owned.gw, path.parent.parent)
        except ValueError as exc:
            raise ValueError(
                f"gw{owned.gw} played {FREE_HIT}, so the owned squad is the one before it: "
                f"{exc}") from None
        owned = parse_state(owned_path.read_text(encoding="utf-8"), expected_gw=owned_gw)
    swap = applied_late_swap(owned_path)
    if swap is not None:
        try:
            owned = parse_state(swap.read_text(encoding="utf-8"), expected_gw=owned.gw)
        except ValueError as exc:
            raise ValueError(f"{swap}: {exc}") from None
        owned_path = swap
    state = latest.model_copy(update={
        "picks": owned.picks, "bank": owned.bank, "team_value": owned.team_value})
    return SquadBase(state=state, path=path, squad_path=owned_path, swapped=swap is not None)


def fielded_squad(path: Path, *, gw: int) -> SquadBase:
    """The 15 that `path` fields in its own gameweek, a free hit 15 included."""
    state = parse_state(path.read_text(encoding="utf-8"), expected_gw=gw)
    return SquadBase(state=state, path=path, squad_path=path)


def applied_late_swap(final_path: Path) -> Path | None:
    """The final.md of the late swap made in the gameweek of `final_path`
    (…/decisions/gw{M}/final.md), or None. A proposed swap never counts: the
    last make-transfers run against the real service that found or put a
    plan's transfers in place must name the swap's plan."""
    gameweek = _FINAL_DIR.match(final_path.parent.name)
    if gameweek is None or final_path.parent.parent.name != "decisions":
        return None
    data = final_path.parent.parent.parent
    swap = data / "late" / "swap" / final_path.parent.name
    if not swap.is_dir() or _CORRECTED.search(final_path.read_text(encoding="utf-8")):
        return None
    plan = swap / "plan.json"
    digest = hashlib.sha256(plan.read_bytes()).hexdigest() if plan.is_file() else None
    in_place = _plan_in_place(run_log_path(data / "executor", int(gameweek.group(1))))
    if digest is None or in_place != digest:
        print(f"WARNING: {swap} holds a late swap that the run log does not show in place; "
              f"the squad is read from {final_path}", file=sys.stderr)
        return None
    return swap / _FINAL_FILENAME


def _plan_in_place(log: Path) -> str | None:
    """The hash of the plan the last in-place make-transfers run names."""
    last = None
    lines = log.read_text(encoding="utf-8").splitlines() if log.is_file() else []
    for number, line in enumerate(lines, start=1):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
            made = row["command"] == "make-transfers" and row["outcome"] in _IN_PLACE
        except (ValueError, KeyError, TypeError) as exc:
            raise ValueError(f"{log} line {number} is damaged ({type(exc).__name__}: {exc}): "
                             "it cannot say whether a late swap was made") from None
        if made and not row.get("fake_server"):
            last = row.get("plan_sha256")
    return last


def latest_final(gw: int, root: Path) -> Path:
    """The final.md of the highest gameweek M < gw under `root`."""
    return _latest(gw, root)[1]


def _latest(gw: int, root: Path) -> tuple[int, Path]:
    candidates = []
    for child in root.iterdir() if root.is_dir() else ():
        match = _FINAL_DIR.match(child.name)
        if match and int(match.group(1)) < gw and (child / _FINAL_FILENAME).is_file():
            candidates.append((int(match.group(1)), child / _FINAL_FILENAME))
    if not candidates:
        raise ValueError(f"no {root}/gw{{M}}/final.md with M < {gw}; pass --from-final")
    return max(candidates)
