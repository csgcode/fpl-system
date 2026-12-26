"""Facts about decided gameweeks that replays of their inputs need."""

from __future__ import annotations

import json

from fpl.ep import DEFAULT_CONFIG

# Rows of a decided gameweek's inputs that give a gw N start chance to a
# player ruled out of gw N. `fpl ep` refuses them now; a replay keeps them as
# decided. An id that is not a breach in a given case's bootstrap is ignored.
DECIDED_RULED_OUT: dict[int, tuple[int, ...]] = {
    4: (152, 448, 578),
    5: (29, 246, 256, 260, 448, 471, 586, 593),
    6: (34, 158, 246, 343, 471, 557),
}


def allow_ruled_out_args(gw: int) -> list[str]:
    """The `fpl ep` arguments that replay gw `gw`'s decided inputs."""
    ids = DECIDED_RULED_OUT.get(gw)
    return ["--allow-ruled-out-ids", ",".join(map(str, ids))] if ids else []


def at_code_half_life(fixtures: bytes) -> bytes:
    """A case's fixtures.json naming the club half-life this code uses. The
    ratings are fixed case data and stay as decided: without the change
    `fpl ep` and `objective` would refuse the case after a model change."""
    document = json.loads(fixtures)
    wanted = DEFAULT_CONFIG.club_half_life_matches
    if document.get("club_half_life_matches") == wanted:
        return fixtures
    document.pop("club_half_life_matches", None)
    if wanted is not None:
        document["club_half_life_matches"] = wanted
    return json.dumps(document, indent=1, ensure_ascii=False).encode()
