"""The squad a gameweek starts from. A free hit squad lasts one week: after
it the account owns the squad it held before, so its picks, bank and team
value come from the final.md before the free hit week, while the chips and
the free transfers come from the latest final.md."""

from __future__ import annotations

from pathlib import Path

import pytest

from fpl.squad_base import latest_final, squad_base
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
