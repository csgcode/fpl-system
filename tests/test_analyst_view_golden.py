"""The player analyst's Call 1, Call 2 and Call 4 outputs stay inline: Claude
Code persists Bash output above about 30,000 characters, and a persisted
output costs the agent extra calls to page through. The Call 1 and Call 2
commands are taken from agents/player-analyst.md itself; Call 4 is a single
`ep` command, written out here with `--out` because GW6 is decided. All run
on the committed GW6 data. The `role` columns of Call 1 are empty until a club has
played seven matches, so Call 1 is also measured on the committed GW16 data."""

from __future__ import annotations

import csv
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
SPEC = (REPO / "agents" / "player-analyst.md").read_text(encoding="utf-8")
LIMIT = 20_000
# GW16 midfielders with the role cell on flagged rows only; a cell on every row
# would add about 5,600 characters.
LATE_SEASON_LIMIT = 22_000
CALL_1 = ("uv run python -m fpl players --gw N --position POS --status a,d,i,s,n --minutes "
          "--minutes-last 6 --kickoffs --role --fields "
          "id,name,team,price,status,chance_of_playing,news,minutes,"
          "starts,xG,xA,penalties_order,direct_freekicks_order,"
          "corners_and_indirect_freekicks_order --format csv")
CALL_2_FIRST = "uv run python -m fpl corrections --gw N --agent A3"

pytestmark = pytest.mark.skipif(not (REPO / "data/raw/gw6/players").is_dir(),
                                reason="committed gw6 data is absent")


def spec_block(call: int) -> str:
    match = re.search(rf"\*\*Call {call} — [^\n]*\n\n```\n(.*?)\n```", SPEC, re.S)
    assert match, f"no code block under Call {call}"
    return match[1]


def concrete(block: str, pos: str) -> str:
    return (block.replace("{N-1}", "5").replace("{N}", "6").replace("gwN", "gw6")
            .replace("--gw N", "--gw 6").replace("POS", pos))


def run_block(block: str, shell: str = "bash") -> str:
    completed = subprocess.run([shell, "-c", block], cwd=REPO, capture_output=True,
                               text=True, timeout=120, check=False)
    assert completed.returncode == 0, completed.stderr[-500:]
    return completed.stdout + completed.stderr


def test_the_spec_carries_the_measured_commands():
    assert spec_block(1) == CALL_1
    assert spec_block(2).splitlines()[0] == CALL_2_FIRST


@pytest.fixture(scope="module")
def season_store(tmp_path_factory) -> Path:
    """A store built from the committed raw tree outside the repo: the
    spec's commands read a season store, and the repo's data/store is not
    the test's to write."""
    from fpl.season_store import sync

    db = tmp_path_factory.mktemp("store") / "season.sqlite"
    sync(REPO / "data/raw", db)
    return db


@pytest.mark.parametrize("pos", ["GKP", "DEF", "MID", "FWD"])
def test_call_1_fits_inline(pos, season_store):
    out = run_block(f"{concrete(spec_block(1), pos)} --store {season_store}")
    assert out.startswith("id,name,team,price,status")
    assert len(out) < LIMIT


@pytest.mark.parametrize("pos", ["GKP", "DEF", "MID", "FWD"])
def test_call_1_with_role_flags_stays_inline(pos, season_store):
    command = concrete(spec_block(1), pos).replace("--gw 6", "--gw 16")
    out = run_block(f"{command} --store {season_store}")
    assert out.splitlines()[0].endswith(",role,role_flag")
    rows = list(csv.DictReader(out.splitlines()))
    assert all(bool(r["role"]) == bool(r["role_flag"]) for r in rows)
    assert len(out) < LATE_SEASON_LIMIT


@pytest.mark.skipif(shutil.which("zsh") is None, reason="zsh is absent")
def test_call_2_succeeds_under_zsh_without_research_files():
    block = concrete(spec_block(2), "GKP").replace("gw6", "gw5")
    out = run_block(block, shell="zsh")
    assert "no matches found" not in out and "== data/analysis" not in out


@pytest.mark.parametrize("pos", ["GKP", "DEF", "MID", "FWD"])
def test_call_2_fits_inline(pos):
    out = run_block(concrete(spec_block(2), pos))
    assert out.startswith("corrections for A3 from data/retro/gw5.md")
    assert "== data/analysis/gw6/research-" in out
    assert len(out) < LIMIT


# Rows of the committed GW6 inputs that give a gw6 start chance to a player
# ruled out of gw6, which `ep` refuses; the measured run zeroes their gw6 value.
GW6_RULED_OUT = {"DEF": {34, 471}, "MID": {158, 246, 343, 557}}


def gw6_inputs(pos: str, tmp_path: Path) -> Path:
    path = REPO / "data/analysis/gw6" / f"inputs-{pos}.json"
    ruled_out = GW6_RULED_OUT.get(pos)
    if not ruled_out:
        return path
    document = json.loads(path.read_text(encoding="utf-8"))
    for row in document["players"]:
        if row["id"] in ruled_out:
            row["p_start"] = 0.0
            if row.get("p_start_gw"):
                row["p_start_gw"][0] = 0.0
    copy = tmp_path / f"inputs-{pos}.json"
    copy.write_text(json.dumps(document), encoding="utf-8")
    return copy


@pytest.mark.parametrize("pos", ["GKP", "DEF", "MID", "FWD"])
def test_call_4_fits_inline(pos, season_store, tmp_path):
    out = run_block(f"uv run python -m fpl ep --gw 6 --position {pos} --out {tmp_path}/p.json "
                    f"--inputs {gw6_inputs(pos, tmp_path)} --store {season_store}")
    assert "share check" in out
    assert len(out) < LIMIT


@pytest.mark.parametrize("pos", ["GKP", "DEF", "MID", "FWD"])
def test_call_1_from_the_store_fills_no_summary_rows_and_fits_inline(pos, season_store):
    command = concrete(spec_block(1), pos)
    from_summaries = run_block(f"{command} --history-from summaries").splitlines()
    from_store = run_block(f"{command} --store {season_store}").splitlines()

    assert from_store[0] == from_summaries[0]
    assert len(from_store) == len(from_summaries)
    changed = [(a, b) for a, b in zip(from_summaries, from_store, strict=True) if a != b]
    minutes_cell = -5  # kickoffs, back_gw, role and role_flag follow the minutes column
    assert changed and all(next(csv.reader([a]))[minutes_cell] == "no summary"
                           for a, _ in changed)
    assert not any("no summary" in line for line in from_store)
    assert len("\n".join(from_store)) < LIMIT
