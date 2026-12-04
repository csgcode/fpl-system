"""The squad a gameweek starts from, read from the decision record.

A free hit squad lasts one gameweek: afterwards the account owns the squad
it held before the chip, with that squad's bank. So when the latest final.md
played `chip: freehit`, its picks, bank and team value are replaced by those
of the latest final.md before it, and everything else (gw, chip, chips_used,
free_transfers_banked, chip_plan, transfers_made) stays the latest's.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from fpl.state import DecisionState, parse_state

FREE_HIT = "freehit"
_FINAL_DIR = re.compile(r"^gw(\d+)$")
_FINAL_FILENAME = "final.md"


@dataclass(frozen=True)
class SquadBase:
    """`state` is the STATE of `path` with picks, bank and team_value taken
    from `squad_path`, which differs from `path` only after a free hit."""

    state: DecisionState
    path: Path
    squad_path: Path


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
    state = latest.model_copy(update={
        "picks": owned.picks, "bank": owned.bank, "team_value": owned.team_value})
    return SquadBase(state=state, path=path, squad_path=owned_path)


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
