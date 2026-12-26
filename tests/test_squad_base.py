"""The squad a gameweek starts from. A free hit squad lasts one week: after
it the account owns the squad it held before, so its picks, bank and team
value come from the final.md before the free hit week, while the chips and
the free transfers come from the latest final.md."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from fpl.squad_base import fielded_squad, latest_final, squad_base
from fpl.state import ChipUse
from tests.test_plan_cli import FREE_HIT_SWAPS, squad_slots, state_block, swapped


def write_final(root: Path, gw: int, text: str) -> Path:
    path = root / f"gw{gw}" / "final.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def free_hit_week(gw: int, *, chips_used: str = "chips_used: []") -> str:
    return (state_block(gw, swapped(*FREE_HIT_SWAPS), chip="freehit", free_transfers=1)
            .replace("bank: 1.0", "bank: 0.1")
            .replace("team_value: 99.9", "team_value: 100.4")
            .replace("chips_used: []", chips_used))


def ids(state) -> frozenset[int]:
    return state.picks.ids()


def test_a_week_without_a_free_hit_is_its_own_squad(tmp_path):
    path = write_final(tmp_path, 1, state_block(1, squad_slots(), free_transfers=3))
    base = squad_base(path)
    assert base.path == base.squad_path == path
    assert ids(base.state) == {pid for pid, _ in squad_slots()}
    assert (base.state.bank, base.state.free_transfers_banked) == (1.0, 3)


def test_after_a_free_hit_the_squad_and_money_come_from_the_week_before(tmp_path):
    owned = write_final(tmp_path, 1, state_block(1, squad_slots(), free_transfers=4))
    latest = write_final(tmp_path, 2, free_hit_week(
        2, chips_used="chips_used:\n  - {chip: bboost, gw: 1}"))
    base = squad_base(latest)
    assert (base.path, base.squad_path) == (latest, owned)
    assert ids(base.state) == {pid for pid, _ in squad_slots()}
    assert (base.state.bank, base.state.team_value) == (1.0, 99.9)
    assert base.state.gw == 2
    assert base.state.chip == "freehit"
    assert base.state.chips_used == (ChipUse(chip="bboost", gw=1),)
    assert base.state.free_transfers_banked == 1


def test_the_owned_squad_skips_a_gameweek_with_no_final(tmp_path):
    owned = write_final(tmp_path, 12, state_block(12, squad_slots()))
    latest = write_final(tmp_path, 14, free_hit_week(14))
    assert squad_base(latest).squad_path == owned


def test_a_wildcard_squad_is_owned_and_a_free_hit_after_it_returns_to_it(tmp_path):
    write_final(tmp_path, 1, state_block(1, squad_slots()))
    wildcard = write_final(tmp_path, 2, state_block(
        2, swapped((11, 21)), chip="wildcard",
        transfers=["- {out: E11, in: E21, cost: 0}"]))
    free_hit = write_final(tmp_path, 3, free_hit_week(3))
    normal = write_final(tmp_path, 4, state_block(4, swapped((11, 21), (10, 25))))
    assert squad_base(wildcard).squad_path == wildcard
    after_free_hit = squad_base(free_hit)
    assert after_free_hit.squad_path == wildcard
    assert ids(after_free_hit.state) == {pid for pid, _ in swapped((11, 21))}
    assert squad_base(normal).squad_path == normal


def test_a_free_hit_with_no_final_before_it_refuses_naming_the_week(tmp_path):
    latest = write_final(tmp_path, 2, free_hit_week(2))
    with pytest.raises(ValueError, match=r"gw2 played freehit.*no .*final\.md with M < 2"):
        squad_base(latest)


def test_the_expected_gameweek_is_checked_on_the_latest_final(tmp_path):
    write_final(tmp_path, 1, state_block(1, squad_slots()))
    latest = write_final(tmp_path, 2, free_hit_week(2))
    assert squad_base(latest, expected_gw=2).state.gw == 2
    with pytest.raises(ValueError, match="gw2, not the requested gw3"):
        squad_base(latest, expected_gw=3)


def test_latest_final_is_the_highest_gameweek_below_n(tmp_path):
    write_final(tmp_path, 1, state_block(1, squad_slots()))
    second = write_final(tmp_path, 2, state_block(2, squad_slots()))
    write_final(tmp_path, 3, state_block(3, squad_slots()))
    assert latest_final(3, tmp_path) == second


def test_an_owned_final_whose_state_names_another_gameweek_refuses(tmp_path):
    write_final(tmp_path, 1, state_block(5, squad_slots()))
    latest = write_final(tmp_path, 2, free_hit_week(2))
    with pytest.raises(ValueError, match="gw5, not the requested gw1"):
        squad_base(latest)


# ---------------------------------------------------------- the late swap


SWAPPED = squad_slots((12, 20))


def late_swap(data: Path, gw: int, *, outcome="applied", command="make-transfers",
              fake=False, digest=None) -> Path:
    """A swap of 12 for 20 in gameweek `gw`, and one line of the run log."""
    swap = data / "late" / "swap" / f"gw{gw}"
    swap.mkdir(parents=True)
    (swap / "final.md").write_text(
        state_block(gw, SWAPPED, chip="wildcard", free_transfers=2)
        .replace("bank: 1.0", "bank: 0.3").replace("team_value: 99.9", "team_value: 101.0"))
    (swap / "plan.json").write_text("{}")
    log = data / "executor" / f"gw{gw}" / "runs.jsonl"
    log.parent.mkdir(parents=True)
    log.write_text(json.dumps({
        "command": command, "outcome": outcome, "fake_server": fake,
        "plan_sha256": digest or hashlib.sha256(b"{}").hexdigest()}) + "\n")
    return swap / "final.md"


def wildcard_week(data: Path, gw: int = 2) -> Path:
    return write_final(data / "decisions", gw,
                       state_block(gw, squad_slots(), chip="wildcard", free_transfers=4))


@pytest.mark.parametrize("outcome", ["applied", "already-applied"])
def test_a_late_swap_in_place_is_the_squad_after_a_wildcard(tmp_path, outcome):
    final = wildcard_week(tmp_path)
    swap = late_swap(tmp_path, 2, outcome=outcome)
    base = squad_base(final)
    assert (base.path, base.squad_path, base.swapped) == (final, swap, True)
    assert ids(base.state) == {pid for pid, _ in SWAPPED}
    assert (base.state.bank, base.state.team_value) == (0.3, 101.0)
    assert (base.state.chip, base.state.free_transfers_banked) == ("wildcard", 4)


@pytest.mark.parametrize("line", [
    {"outcome": "dry-run"}, {"outcome": "refused"}, {"outcome": "verify-failed"},
    {"command": "set-lineup"}, {"fake": True}, {"digest": "0" * 64},
])
def test_a_swap_not_shown_in_place_leaves_the_decided_squad(tmp_path, line, capsys):
    final = wildcard_week(tmp_path)
    late_swap(tmp_path, 2, **line)
    base = squad_base(final)
    assert (base.squad_path, base.swapped) == (final, False)
    assert "does not show in place" in capsys.readouterr().err


def log_line(data: Path, text: str, gw: int = 2) -> Path:
    log = data / "executor" / f"gw{gw}" / "runs.jsonl"
    with log.open("a", encoding="utf-8") as file:
        file.write(text + "\n")
    return log


@pytest.mark.parametrize(("later", "swapped"), [
    ({"outcome": "already-applied", "plan_sha256": "1" * 64}, False),
    ({"outcome": "refused", "plan_sha256": "1" * 64}, True),
])
def test_only_the_last_run_that_found_transfers_in_place_counts(tmp_path, later, swapped):
    final = wildcard_week(tmp_path)
    late_swap(tmp_path, 2)
    log_line(tmp_path, json.dumps({"command": "make-transfers", **later}))
    assert squad_base(final).swapped is swapped


def test_a_corrected_record_wins_over_a_swap(tmp_path, capsys):
    final = wildcard_week(tmp_path)
    late_swap(tmp_path, 2)
    final.write_text("# GW2\n\n## CORRECTION — plan not applied\n\n" + final.read_text())
    base = squad_base(final)
    assert (base.squad_path, base.swapped) == (final, False)
    assert capsys.readouterr().err == ""


@pytest.mark.parametrize("missing", ["plan", "log"])
def test_a_swap_folder_without_its_plan_or_log_warns(tmp_path, capsys, missing):
    final = wildcard_week(tmp_path)
    swap = late_swap(tmp_path, 2)
    path = {"plan": swap.with_name("plan.json"),
            "log": tmp_path / "executor/gw2/runs.jsonl"}[missing]
    path.unlink()
    assert not squad_base(final).swapped
    assert f"WARNING: {swap.parent}" in capsys.readouterr().err


def test_a_week_without_a_swap_folder_never_reads_the_run_log(tmp_path, capsys):
    final = wildcard_week(tmp_path)
    log = tmp_path / "executor/gw2/runs.jsonl"
    log.parent.mkdir(parents=True)
    log.write_text("damaged")
    assert squad_base(final).squad_path == final
    assert capsys.readouterr().err == ""


@pytest.mark.parametrize("text", ['{"command": "make-tr', '{"at": "x"}', "7"])
def test_a_damaged_log_line_is_named(tmp_path, text):
    final = wildcard_week(tmp_path)
    late_swap(tmp_path, 2)
    log = log_line(tmp_path, text)
    with pytest.raises(ValueError, match="line 2 is damaged") as refused:
        squad_base(final)
    assert str(log) in str(refused.value)


@pytest.mark.parametrize(("old", "new"), [("gw: 2", "gw: 3"), ("picks:", "pickz:")])
def test_a_damaged_swap_file_is_named(tmp_path, old, new):
    final = wildcard_week(tmp_path)
    swap = late_swap(tmp_path, 2)
    swap.write_text(swap.read_text().replace(old, new, 1))
    with pytest.raises(ValueError) as refused:
        squad_base(final)
    assert str(swap) in str(refused.value)


def test_a_swap_in_a_free_hit_week_never_reaches_the_next_squad(tmp_path):
    owned = write_final(tmp_path / "decisions", 1, state_block(1, squad_slots()))
    latest = write_final(tmp_path / "decisions", 2, free_hit_week(2))
    late_swap(tmp_path, 2)
    assert squad_base(latest).squad_path == owned


def test_a_free_hit_after_a_swapped_wildcard_reads_through_both(tmp_path):
    wildcard_week(tmp_path, 1)
    swap = late_swap(tmp_path, 1)
    latest = write_final(tmp_path / "decisions", 2, free_hit_week(2))
    base = squad_base(latest)
    assert (base.squad_path, base.state.chip) == (swap, "freehit")
    assert ids(base.state) == {pid for pid, _ in SWAPPED}


def test_the_fielded_squad_of_a_free_hit_week_is_the_free_hit_15(tmp_path):
    final = write_final(tmp_path / "decisions", 2, free_hit_week(2))
    base = fielded_squad(final, gw=2)
    assert ids(base.state) == {pid for pid, _ in swapped(*FREE_HIT_SWAPS)}
    with pytest.raises(ValueError, match="not the requested gw3"):
        fielded_squad(final, gw=3)
