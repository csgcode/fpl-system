"""`--refuse-active-chip`: a second POST in a week whose chip is already active
is not sent; the owner is told what to change on the website instead."""

from __future__ import annotations

import re

import pytest

from fpl.fake_server import FakeFplServer, seed_fake_server
from tests.factories import my_team_chip_payload, my_team_transfers_payload
from tests.test_fake_server import posts
from tests.test_write import (
    FreshBootstrap,
    changed_picks,
    current_my_team,
    make_write_service,
    planned_squad,
)
from tests.test_write_cli import final_md, run, run_rows, seed_bootstrap, transfer_argv

REFUSE = "--refuse-active-chip"


def team(**chips: str | None) -> dict:
    return current_my_team(
        chips=[my_team_chip_payload(name=name, status_for_entry=status)
               for name, status in {"bboost": "available", "wildcard": "available",
                                    "3xc": "available", "freehit": "available", **chips}.items()],
        transfers=my_team_transfers_payload(bank=500))


def lineup(tmp_path, chip, picks=None, **chips):
    service, *_ = make_write_service(tmp_path, [team(**chips)])
    return service.plan_lineup(team_id=42, picks=picks or changed_picks(), chip=chip,
                               refuse_active_chip=True)


def transfer(service, chip):
    return service.plan_transfers(gw=2, team_id=42, chip=chip, out_ids=[12], in_ids=[20],
                                  refuse_active_chip=True)


@pytest.mark.parametrize("chip", ["bboost", "3xc"])
def test_a_changed_lineup_refuses_while_the_chip_is_active(tmp_path, chip):
    with pytest.raises(ValueError, match=f"{chip} is already active.*Nothing was sent"):
        lineup(tmp_path, chip, **{chip: "active"})


def test_the_first_lineup_post_still_plays_the_chip(tmp_path):
    assert lineup(tmp_path, "bboost").payload["chip"] == "bboost"


def test_an_unchanged_lineup_with_the_chip_active_is_already_applied(tmp_path):
    assert lineup(tmp_path, "bboost", planned_squad(), bboost="active").already_applied


@pytest.mark.parametrize("chip", [None, "3xc"])
def test_a_lineup_chip_the_plan_does_not_play_refuses(tmp_path, chip):
    with pytest.raises(ValueError, match="bboost is already active"):
        lineup(tmp_path, chip, bboost="active")


@pytest.mark.parametrize("chip", ["wildcard", "freehit"])
def test_an_active_transfer_chip_does_not_block_the_lineup(tmp_path, chip):
    assert lineup(tmp_path, None, **{chip: "active"}).payload["chip"] is None


def test_a_chip_with_no_stated_status_refuses(tmp_path):
    with pytest.raises(ValueError, match="does not say whether bboost"):
        lineup(tmp_path, "bboost", bboost=None)


@pytest.mark.parametrize("planned", ["wildcard", None])
def test_a_second_transfer_refuses_before_any_bootstrap_fetch(tmp_path, planned):
    fresh = FreshBootstrap(error=AssertionError("fetched"))
    service, *_ = make_write_service(tmp_path, [team(wildcard="active")], fresh=fresh)
    with pytest.raises(ValueError, match="wildcard is already active.*cost points"):
        transfer(service, planned)
    assert fresh.calls == []


# ------------------------------------------------------- through the CLI


def served(tmp_path, **chips):
    seed_bootstrap(tmp_path)
    root = tmp_path / "fake"
    seed_fake_server(root, team_id=42, my_team=team(**chips))
    return root


@pytest.mark.parametrize("apply", [(), ("--apply",)])
def test_the_lineup_refusal_names_the_captain_vice_and_slots_to_change(tmp_path, capsys, apply):
    root = served(tmp_path, bboost="active")
    final = final_md(tmp_path, captain=13, vice=14)
    slots = {13: 14, 14: 13}
    final.write_text(re.sub(r"position: (1[34]),", lambda m: f"position: {slots[int(m[1])]},",
                            final.read_text()))
    argv = ["set-lineup", "--gw", "2", "--team-id", "42", "--from-final", str(final),
            "--chip", "bboost", REFUSE, *apply]
    assert run(argv, tmp_path, FakeFplServer(root)) == 1
    err = capsys.readouterr().err
    assert "captain: E13 (13), now E14 (14); vice: E14 (14), now E13 (13)" in err
    assert "bench slot 13: " in err and "bench slot 14: " in err and "; slot " not in err
    assert posts(root) == []
    assert run_rows(tmp_path)[-1]["outcome"] == "refused"


def test_the_transfer_refusal_names_the_outs_and_ins(tmp_path, capsys):
    root = served(tmp_path, wildcard="active")
    argv = ["make-transfers", "--gw", "2", "--team-id", "42", "--out", "12", "--in", "20",
            "--chip", "wildcard", REFUSE]
    assert run(argv, tmp_path, FakeFplServer(root)) == 1
    assert "out: E12 (12); in: E20 (20)" in capsys.readouterr().err
    assert posts(root) == []


def test_a_swap_made_by_hand_reads_as_already_applied(tmp_path, capsys):
    root = served(tmp_path, wildcard="active")
    assert run([*transfer_argv(tmp_path, chip="wildcard"), REFUSE], tmp_path,
               FakeFplServer(root)) == 0
    assert "already applied" in capsys.readouterr().out
    assert posts(root) == []
