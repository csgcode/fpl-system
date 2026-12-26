"""Every marker that gates a player-analyst check must be in the current
spec. Losing one would silently turn its check into NA."""

from __future__ import annotations

import re

import pytest

from evals.player_analyst.cases import REPO_ROOT, SPEC_PATH
from evals.player_analyst.checks import CHECKS, MARKERS

SPEC = (REPO_ROOT / SPEC_PATH).read_text(encoding="utf-8")


@pytest.mark.parametrize("marker", MARKERS)
def test_marker_is_in_the_current_spec(marker):
    assert marker in SPEC


def test_every_gating_marker_is_listed():
    assert {c.requires for c in CHECKS if c.requires} <= set(MARKERS)


def test_the_recorded_spec_lacks_the_new_markers():
    recorded = (REPO_ROOT / "evals/fixtures/player-analyst/spec-0ff0db4.md").read_text("utf-8")
    assert [m for m in MARKERS if m in recorded] == []


@pytest.mark.parametrize("line", [
    "Return plain lines, no tables or headings, ≤ 15 lines in all",
    "Return plain lines, no tables or headings, ≤ 10 lines in all",
])
def test_the_return_limits_rule_out_formatted_reports(line):
    assert line in " ".join(SPEC.split())


# --- limits for injured and doubtful players --------------------------------


@pytest.mark.parametrize("row", [
    "| `i`, no date (`back_gw` empty or `stale`) | N+1 / N+2 / N+3 / N+4 / N+5 "
    "| at most 0.10 / 0.20 / 0.30 / 0.40 / 0.50 |",
    "| `i`, dated (`back_gw` K, K* or `N=`, where K is N) | K / K+1 / K+2 "
    "| at most 0.40 / 0.50 / 0.65; no ceiling from K+3 |",
    "| `d`, whatever the chance | N+1 to N+5 | the value × 0.9 |",
])
def test_each_status_has_one_limit_row(row):
    assert [line.strip() for line in SPEC.splitlines()].count(row) == 1


def test_the_multiplier_leaves_gameweek_n_alone():
    text = " ".join(SPEC.split())
    assert "GW N keeps the X/100 ceiling and no multiplier" in text
    assert "0.67" not in SPEC


def test_the_saved_values_carry_their_gameweek_and_move_on_by_one():
    text = " ".join(SPEC.split())
    assert "`d x0.9 from GW18: 0.75/0.85/0.90/0.90/0.90/0.90`" in text
    assert "drop the first value, which was last gameweek's, and add a sixth" in text


def test_the_limits_are_part_of_the_availability_rules_reopen_mode_applies():
    start = SPEC.index("Availability rules —")
    assert start < SPEC.index("| `d`, whatever the chance |") < SPEC.index("\nResearch files —")
    assert "Apply the availability rules above" in " ".join(SPEC.split())


def test_reopen_reads_status_and_back_gw_from_its_own_view():
    reopen = SPEC[SPEC.index("## REOPEN mode"):]
    assert ("uv run python -m fpl players --gw N --position POS --status d,i,s,u,n --kickoffs "
            "--fields id,name,status,chance_of_playing,news --format csv") in reopen
    assert "in REOPEN mode, in the view of step 1" in " ".join(SPEC.split())


def test_the_limits_stay_with_the_analyst():
    late, retro = (" ".join((REPO_ROOT / "agents" / name).read_text("utf-8").split())
                   for name in ("late-check.md", "retro-analyst.md"))
    assert "never its × 0.9 or its ceilings for injured players" in late
    assert "Judge a shortfall of expected starts against actual starts, and C21, on unflagged" in retro


# --- the role flag ----------------------------------------------------------


def role_paragraph() -> str:
    start = SPEC.index("- `role_flag` marks a player")
    return " ".join(SPEC[start:SPEC.index("\n- ", start)].split())


def test_the_role_flag_neither_lifts_nor_repeats_a_rule_or_a_correction():
    minutes_model, availability = SPEC.split("\nAvailability rules —")
    assert "role_flag" in minutes_model and "role_flag" not in availability
    text = role_paragraph()
    assert "gives no number" in text and "may keep" not in text
    assert ("It changes nothing in the availability rules below or in the corrections "
            "Call 2 prints: a flagged player who is injured, suspended or doubtful gets the "
            "values those rules give, applied once, with or without the flag.") in text


def test_a_role_clause_states_only_a_reason_the_evidence_shows():
    text = role_paragraph()
    assert ("look at the news, his minutes by round, last week's notes and any research "
            "verdict") in text
    assert "When they show none, write `role: no reason found`. Never guess one." in text


def test_reopen_mode_leaves_role_clauses_alone():
    assert "In REOPEN mode leave `role:` clauses as they are." in role_paragraph()
