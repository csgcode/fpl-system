"""The roster script in agents/late-prep.md, run as written on a decided
gameweek, and the lines agents/late-check.md reads from it."""

import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

from fpl.store import SnapshotStore
from tests.factories import (
    bootstrap_payload,
    event_payload,
    fixture_payload,
    player_payload,
    team_payload,
)

REPO = Path(__file__).resolve().parent.parent
PREP = (REPO / "agents" / "late-prep.md").read_text("utf-8")
CHECK = " ".join((REPO / "agents" / "late-check.md").read_text("utf-8").split())
GW = 3
OWNED = range(1, 16)


def run_roster(tmp_path, monkeypatch, *, fixtures=True, **flags):
    """Runs the script; `flags` maps p<id> to that player's bootstrap fields."""
    store = SnapshotStore(tmp_path / "data" / "raw")
    store.save(GW, "bootstrap", bootstrap_payload(
        elements=[
            player_payload(id=i, web_name=f"P{i}", team=1, element_type=3, **flags.get(f"p{i}", {}))
            for i in (*OWNED, 16)
        ],
        teams=[team_payload(id=1, short_name="TST"), team_payload(id=2, short_name="OPP")],
        events=[event_payload(id=GW, is_next=True)],
    ), "seed://test")
    if fixtures:
        store.save(GW, "fixtures", [
            fixture_payload(id=g, event=g, team_h=1, team_a=2, kickoff_time=f"2099-08-{day}T14:00:00Z")
            for g, day in ((3, 15), (4, 22), (5, 29))
        ], "seed://test")
    decision = tmp_path / "data" / "decisions" / f"gw{GW}"
    decision.mkdir(parents=True)
    (decision / "plan.json").write_text(json.dumps({"transfers": [], "picks": [
        {"element": i, "position": "MID", "starts": i < 12, "is_captain": i == 1,
         "is_vice_captain": i == 2} for i in OWNED]}), encoding="utf-8")
    uv = tmp_path / "bin" / "uv"
    uv.parent.mkdir()
    uv.write_text(f'#!/bin/sh\nshift 2\nexec "{sys.executable}" "$@"\n', encoding="utf-8")
    uv.chmod(0o755)
    monkeypatch.setenv("PATH", f"{uv.parent}:/usr/bin:/bin")
    monkeypatch.setenv("PYTHONPATH", str(REPO))
    [script] = re.findall(r"^python3 - <<'EOF'\n(.*?)^EOF$", PREP, re.S | re.M)
    done = subprocess.run([sys.executable, "-"], input=script.replace("<N>", str(GW)),
                          cwd=tmp_path, text=True, capture_output=True, check=True)
    assert done.stdout.count("roster:") == len(OWNED)
    return [line for line in done.stdout.splitlines() if line.startswith("standing flag")]


def test_the_prep_prints_the_standing_flags_of_the_decided_15_only(tmp_path, monkeypatch):
    flags = run_roster(
        tmp_path, monkeypatch,
        p2={"status": "i", "chance_of_playing_next_round": 0, "news": "Knee - Expected back 15 Aug"},
        p3={"status": "d", "chance_of_playing_next_round": 25, "news": "Knock - 25% chance of playing"},
        p4={"status": "a", "chance_of_playing_next_round": 0, "news": "Not in squad"},
        p5={"status": "a", "chance_of_playing_next_round": 100, "news": ""},
        p16={"status": "i", "chance_of_playing_next_round": 0, "news": "Knee - Unknown return date"},
    )
    assert flags == [
        "standing flag: 2 | P2 | i | 0% | back_gw 3= | Knee - Expected back 15 Aug",
        "standing flag: 3 | P3 | d | 25% | back_gw none | Knock - 25% chance of playing",
        "standing flag: 4 | P4 | a | 0% | back_gw none | Not in squad",
    ]


def test_the_prep_says_when_no_one_is_flagged(tmp_path, monkeypatch):
    assert run_roster(tmp_path, monkeypatch) == ["standing flag: none"]


def test_a_failed_read_is_never_reported_as_no_flags(tmp_path, monkeypatch):
    [line] = run_roster(tmp_path, monkeypatch, fixtures=False)
    assert line.startswith("standing flag: not read — ")


def test_the_prep_returns_the_standing_flag_lines():
    assert "standing flag:" in PREP[PREP.index("## Return"):]


@pytest.mark.parametrize("rule", [
    "A `standing flag:` line is tier A too, unless a `gate:` line changes the same player's "
    "status or chance: then use the `gate:` line alone.",
    "`back_gw` is not N, N* or `?` → OUT",
    "`d` X% → DOUBT, min(current, X/100)",
    "A standing flag only lowers a value",
])
def test_the_late_check_applies_the_standing_flags(rule):
    assert rule in CHECK
