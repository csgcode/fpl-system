"""Facts about decided gameweeks that replays of their inputs need."""

from __future__ import annotations

# Rows of a decided gameweek's inputs that give a gw N start chance to a
# player ruled out of gw N. `fpl ep` refuses them now; a replay keeps them as
# decided. An id that is not a breach in a given case's bootstrap is ignored.
DECIDED_RULED_OUT: dict[int, tuple[int, ...]] = {
    4: (152, 578),
    5: (29, 246, 256, 260, 471, 586, 593),
    6: (158, 343, 557),
}


def allow_ruled_out_args(gw: int) -> list[str]:
    """The `fpl ep` arguments that replay gw `gw`'s decided inputs."""
    ids = DECIDED_RULED_OUT.get(gw)
    return ["--allow-ruled-out-ids", ",".join(map(str, ids))] if ids else []
