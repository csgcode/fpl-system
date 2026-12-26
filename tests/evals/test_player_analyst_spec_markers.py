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
    "| `d`, whatever the chance | all six | the value × 0.9 |",
])
def test_each_status_has_one_limit_row(row):
    assert [line.strip() for line in SPEC.splitlines()].count(row) == 1


def test_the_written_doubtful_results_are_the_chance_cap_times_the_multiplier():
    [line] = re.findall(r"GW N ends at most ([^.]*?\..*?25%)", " ".join(SPEC.split()))
    results = {int(x): float(v) for v, x in re.findall(r"(0\.\d+) at (\d+)%", line)}
    assert results == {x: x * 9 // 10 / 100 for x in (75, 50, 25)}


def test_the_limits_are_part_of_the_availability_rules_reopen_mode_applies():
    start = SPEC.index("Availability rules —")
    assert start < SPEC.index("| `d`, whatever the chance |") < SPEC.index("\nResearch files —")
    assert "Apply the availability rules above" in " ".join(SPEC.split())
