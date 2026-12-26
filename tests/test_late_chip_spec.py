"""The chip-week steps of the late specs stay off without their switch, and
the command they run is the one the CLI has."""

import re
from pathlib import Path

from fpl.__main__ import build_parser

AGENTS = Path(__file__).resolve().parent.parent / "agents"
CHECK = (AGENTS / "late-check.md").read_text("utf-8")
SECTION = CHECK[CHECK.index("## Chip-week steps"):CHECK.index("## Rules")]
BEFORE = " ".join(CHECK[:CHECK.index("## Chip-week steps")].split())
FLAT = " ".join(SECTION.split())


def test_the_switch_is_one_exact_line_and_off_without_it():
    assert "Without that exact line they are off" in BEFORE
    assert SECTION.startswith("## Chip-week steps — only with `Chip-week steps: on`")


def test_without_the_switch_the_free_hit_and_lineup_chip_rules_stand():
    assert "NO CHANGE — free hit week" in BEFORE
    assert "`user: set the lineup on the website (chip week)`" in BEFORE
    assert "uv run python -m fpl late-swap" not in BEFORE
    assert "--fielded" not in BEFORE


def test_the_swap_needs_time_a_session_and_a_ruled_out_starter():
    for rule in ("60 minutes or more are left", "auth was PASS",
                 "set a decided XI player to 0", "never call it made"):
        assert rule in FLAT


def test_the_swap_command_parses():
    [command] = re.findall(r"python -m (fpl late-swap --gw) N", SECTION)
    assert build_parser().parse_args([*command.split()[1:], "20"]).command == "late-swap"


def test_a_proposal_says_what_was_not_checked_and_which_id_to_approve():
    assert "no team news was read for <player bought>" in FLAT
    assert "approve one id only: the swap plan's to make the swap" in FLAT


def test_the_record_of_a_swap_already_made_is_never_deleted():
    cases = [case for case in SECTION.split("\n- ") if "→" in case]
    [earlier] = [case for case in cases if "one late swap per gameweek" in case]
    assert "Change nothing in it" in " ".join(earlier.split())
    [deleting] = [case for case in cases if "delete data/late/swap" in case]
    assert "`late-swap` printed `wrote` in this run" in deleting
    assert "Any other error → delete nothing" in FLAT


def test_every_executor_prompt_carries_the_switch():
    assert "Chip-week steps: on in every executor prompt, the approval run included" in FLAT
    assert "a `next:` line that names the executor or a plan ends with" in FLAT


def test_the_executor_passes_the_option_only_with_the_switch():
    text = " ".join((AGENTS / "team-executor.md").read_text("utf-8").split())
    assert "With that exact line, add `--refuse-active-chip` to every" in text
    assert "without it, never" in text
    assert not re.search(r"fpl (make-transfers|set-lineup)[^`]*--refuse-active-chip", text)


def test_the_swap_is_never_applied_by_the_late_check():
    assert "--apply" not in SECTION and "make-transfers" not in SECTION
    assert "for the user to decide" in FLAT
