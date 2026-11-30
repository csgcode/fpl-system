"""The my-team sell file: what auth-check writes and objective reads.
Synthetic my-team payloads only."""

from __future__ import annotations

import json
from datetime import UTC, datetime

import pytest

from fpl.models import MyTeam
from fpl.sell_file import SELL_FILE_NAME, from_my_team, load_sell_file, save_sell_file
from fpl.store import SnapshotStore
from tests.factories import my_team_payload, my_team_pick_payload, my_team_transfers_payload

READ_AT = datetime(2026, 11, 27, 13, 30, tzinfo=UTC)


def team(bank: int | None = 4, limit: int | None = 2) -> MyTeam:
    picks = [my_team_pick_payload(element=pid, position=pid, selling_price=50 + pid,
                                  purchase_price=48) for pid in (1, 2, 3)]
    return MyTeam.model_validate(my_team_payload(
        picks=picks, transfers=my_team_transfers_payload(bank=bank, limit=limit)))


def test_from_my_team_keeps_sell_prices_bank_and_free_transfers_in_tenths():
    sell = from_my_team(team(), gw=12, read_at=READ_AT)
    assert sell.gw == 12 and sell.read_at == READ_AT
    assert {p.element: p.selling_price for p in sell.picks} == {1: 51, 2: 52, 3: 53}
    assert sell.bank == 4 and sell.free_transfers == 2
    assert sell.sell_sum == 156 and sell.budget == 160


def test_from_my_team_without_a_bank_writes_no_file():
    assert from_my_team(team(bank=None), gw=12, read_at=READ_AT) is None


def test_save_then_load_round_trips_through_the_executor_store(tmp_path):
    store = SnapshotStore(tmp_path / "executor")
    path = save_sell_file(store, from_my_team(team(), gw=12, read_at=READ_AT),
                          source_url="https://example.invalid/my-team/42/")
    assert path == tmp_path / "executor" / "gw12" / f"{SELL_FILE_NAME}.json"
    assert load_sell_file(path) == from_my_team(team(), gw=12, read_at=READ_AT)


def test_a_second_save_archives_the_first(tmp_path):
    store = SnapshotStore(tmp_path / "executor")
    save_sell_file(store, from_my_team(team(bank=4), gw=12, read_at=READ_AT), "u")
    path = save_sell_file(store, from_my_team(team(bank=9), gw=12, read_at=READ_AT), "u")
    assert load_sell_file(path).bank == 9
    archived = list((path.parent / ".archive").glob(f"{SELL_FILE_NAME}-*.json"))
    assert len(archived) == 1
    assert json.loads(archived[0].read_text())["bank"] == 4


@pytest.mark.parametrize("change, word", [
    (lambda d: d.update(extra=1), "extra"),
    (lambda d: d.update(budget=d["budget"] + 1), "budget"),
    (lambda d: d.update(sell_sum=d["sell_sum"] - 1), "sell_sum"),
    (lambda d: d["picks"].append(dict(d["picks"][0])), "twice"),
    (lambda d: d.update(schema_version=2), "schema_version"),
])
def test_load_refuses_a_file_that_is_not_a_consistent_sell_file(tmp_path, change, word):
    path = save_sell_file(SnapshotStore(tmp_path), from_my_team(team(), gw=12,
                                                                read_at=READ_AT), "u")
    document = json.loads(path.read_text())
    change(document)
    path.write_text(json.dumps(document))
    with pytest.raises(ValueError, match=word):
        load_sell_file(path)


def test_load_names_a_missing_file(tmp_path):
    with pytest.raises(ValueError, match="no sell file"):
        load_sell_file(tmp_path / "absent.json")
