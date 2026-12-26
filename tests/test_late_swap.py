"""`fpl late-swap`: the free replacement of a ruled-out starter in a wildcard
or free hit week, from the decision to the squad the next gameweek reads."""

from __future__ import annotations

import json
import re
import shutil
from datetime import timedelta
from pathlib import Path

import pytest

from fpl.__main__ import main
from fpl.fake_server import FakeFplServer, seed_fake_server
from fpl.late_swap import Market, Reading, Wallet, options, propose, swapped_picks
from fpl.models import Position
from fpl.objective import NO_BAND, BandLow, Move, Row
from fpl.plan import parse_plan
from fpl.sell_file import SellFile, save_sell_file
from fpl.squad_base import squad_base
from fpl.state import PlannedPick, PlannedPicks, parse_state
from fpl.store import SnapshotStore, utcnow
from tests.factories import my_team_chip_payload, my_team_transfers_payload
from tests.test_objective_cli import GW, LAYOUT, TWIN, seed
from tests.test_plan_cli import state_block

HISTORY = ("--history-from", "summaries")
OUT = 8
FINAL = Path(f"data/decisions/gw{GW}/final.md")
REFUSE = "--refuse-active-chip"
SWAP = Path(f"data/late/swap/gw{GW}")
# gw2 owned 1..15; the chip week sold 11 for 16.
DECIDED = [1, 3, 4, 5, 8, 9, 10, 16, 13, 14, 15, 2, 6, 7, 12]


def write_state(gw: int, order: list[int], chip: str | None, **extra) -> Path:
    path = Path(f"data/decisions/gw{gw}/final.md")
    path.parent.mkdir(parents=True, exist_ok=True)
    text = state_block(gw, [(pid, slot) for slot, pid in enumerate(order, start=1)],
                       chip=chip, chip_plan=[], **extra)
    path.write_text(re.sub(r"name: E(\d+)", r"name: P\1", text), encoding="utf-8")
    return path


def rule_out(*ids: int) -> None:
    """The late check's copy of the week's analysis with `ids` at 0."""
    late = Path(f"data/late/analysis/gw{GW}")
    shutil.copytree(f"data/analysis/gw{GW}", late, dirs_exist_ok=True)
    for path in late.glob("inputs-*.json"):
        document = json.loads(path.read_text())
        if not any(row["id"] in ids for row in document["players"]):
            continue
        for row in document["players"]:
            if row["id"] in ids:
                row["p_start"] = 0.0
                row["p_start_gw"] = [0.0, *[0.9] * 5]
        path.write_text(json.dumps(document))
        position = path.stem.removeprefix("inputs-")
        assert main(["ep", "--gw", str(GW), *HISTORY, "--position", position, "--analysis-root",
                     "data/late/analysis", "--out", str(late / f"players-{position}.json")]) == 0


def sell_file(owned, *, bank=10, gw=GW, age_hours=0.0, price=50) -> None:
    sells = [{"element": pid, "selling_price": price, "purchase_price": price} for pid in owned]
    total = price * len(sells)
    save_sell_file(SnapshotStore(Path("data/executor")), SellFile.model_validate({
        "schema_version": 1, "gw": gw, "read_at": utcnow() - timedelta(hours=age_hours),
        "bank": bank, "sell_sum": total, "budget": total + bank, "free_transfers": 1,
        "picks": sells}), "seed://test")


def fresh_bootstrap(*, age_hours=0.0, **players) -> None:
    payload = SnapshotStore(Path("data/raw")).load(GW, "bootstrap")
    for row in payload["elements"]:
        row.update(players.get(f"p{row['id']}", {}))
    at = utcnow() - timedelta(hours=age_hours)
    SnapshotStore(Path("data/late/raw"), now=lambda: at).save(GW, "bootstrap", payload, "seed://t")


@pytest.fixture
def week(tmp_path, monkeypatch, capsys):
    seed(tmp_path, twin=True)
    monkeypatch.chdir(tmp_path)
    write_state(GW, DECIDED, "wildcard", transfers=["- {out: P11, in: P16, cost: 0}"])
    rule_out(OUT)
    sell_file(DECIDED)
    fresh_bootstrap()
    capsys.readouterr()
    return tmp_path


def late_swap() -> int:
    return main(["late-swap", "--gw", str(GW), *HISTORY])


def swapped_state():
    return parse_state((SWAP / "final.md").read_text(encoding="utf-8"), expected_gw=GW)


def compile_plan() -> int:
    return main(["plan", "--gw", str(GW), "--from-final", str(SWAP / "final.md"),
                 "--prev-final", f"data/decisions/gw{GW - 1}/final.md",
                 "--analysis-root", "data/late/analysis", "--out", str(SWAP / "plan.json")])


def test_the_ruled_out_starter_is_replaced_one_for_one(week, capsys):
    weekly = FINAL.read_bytes()
    assert late_swap() == 0
    out = capsys.readouterr().out
    assert f"proposed: --moves {OUT}:{TWIN} — wrote {SWAP}/final.md" in out
    assert "the chip's transfers are applied" in out
    assert "sell £5.0m, buy £5.5m" in out
    state = swapped_state()
    assert state.picks.ids() == {*DECIDED, TWIN} - {OUT}
    assert next(p for p in state.picks.picks if p.id == TWIN).starts
    assert (state.chip, state.bank, state.team_value) == ("wildcard", 0.5, 76.0)
    assert [(t.out, t.into) for t in state.transfers_made] == [("P8", "P16"), ("P11", "P18")]
    assert FINAL.read_bytes() == weekly


def test_the_written_squad_compiles_to_a_plan_with_the_same_chip(week, capsys):
    assert late_swap() == 0
    assert compile_plan() == 0
    plan = parse_plan(json.loads((SWAP / "plan.json").read_text()), gw=GW)
    assert plan.chip == "wildcard"
    assert {t.into.id for t in plan.transfers} == {16, TWIN}
    assert not [w for w in plan.warnings if "pairs" in w]
    assert (SWAP / "predictions.lock.json").is_file() or "deadline" in capsys.readouterr().err


def test_the_bank_is_the_same_before_and_after_the_chips_transfers(week, capsys):
    """Selling 11 at 5.0 for 16 at 5.5 costs 0.5 more than the applied squad's bank."""
    sell_file(range(1, 16), bank=15)
    assert late_swap() == 0
    assert "not applied yet, so the swap goes out with them" in capsys.readouterr().out
    assert swapped_state().bank == 0.5


def test_an_unaffordable_replacement_is_not_proposed(week, capsys):
    sell_file(DECIDED, bank=4)
    assert late_swap() == 0
    out = capsys.readouterr().out
    assert "P18 (18)" not in out
    assert "proposed: none" in out
    assert not SWAP.exists()


def test_the_price_is_the_late_bootstraps(week, capsys):
    fresh_bootstrap(p18={"now_cost": 61})
    assert late_swap() == 0
    assert "P18 (18)" not in capsys.readouterr().out


@pytest.mark.parametrize("flag", [
    {"status": "i", "chance_of_playing_next_round": 0},
    {"status": "d", "chance_of_playing_next_round": 75},
    {"status": "a", "chance_of_playing_next_round": 50},
    {"status": "u", "chance_of_playing_next_round": None},
    {"status": "n", "chance_of_playing_next_round": None},
])
def test_a_flagged_replacement_is_not_bought(week, capsys, flag):
    fresh_bootstrap(p18=flag)
    assert late_swap() == 0
    assert "P18 (18)" not in capsys.readouterr().out


def test_a_replacement_over_the_club_limit_is_not_bought(week, capsys):
    """P18 plays for the club of P6, P12; moving P13 there makes three."""
    payload = SnapshotStore(Path("data/raw")).load(GW, "bootstrap")
    for row in payload["elements"]:
        if row["id"] == 13:
            row["team"] = 18 % 6 + 1
    SnapshotStore(Path("data/raw")).save(GW, "bootstrap", payload, "seed://test")
    assert late_swap() == 0
    assert "P18 (18)" not in capsys.readouterr().out


def test_a_doubtful_starter_is_not_swapped(week, capsys):
    shutil.rmtree("data/late/analysis")
    shutil.copytree("data/analysis", "data/late/analysis")
    assert late_swap() == 0
    assert "no decided starter has a late start chance of 0" in capsys.readouterr().out


def test_a_ruled_out_bench_player_is_not_swapped(week, capsys):
    shutil.rmtree("data/late/analysis")
    rule_out(12)
    capsys.readouterr()
    assert late_swap() == 0
    assert "no decided starter" in capsys.readouterr().out


def test_a_free_hit_squad_is_scored_on_its_one_week(week, capsys):
    write_state(GW, DECIDED, "freehit", transfers=["- {out: P11, in: P16, cost: 0}"])
    assert late_swap() == 0
    out = capsys.readouterr().out
    assert "gain over GW3 only" in out
    one_week = float(re.search(r"option: .*P18.*blend ([+-][\d.]+)", out)[1])
    assert ("passes" in out) == (one_week >= 0.5)
    shutil.rmtree(SWAP, ignore_errors=True)
    write_state(GW, DECIDED, "wildcard", transfers=["- {out: P11, in: P16, cost: 0}"])
    assert late_swap() == 0
    horizon = float(re.search(r"option: .*P18.*blend ([+-][\d.]+)", capsys.readouterr().out)[1])
    assert 0 < one_week < horizon


def test_the_captaincy_leaves_a_captain_who_is_swapped_out(week):
    order = list(DECIDED)
    order[order.index(14)], order[order.index(8)] = 8, 14
    path = write_state(GW, order, "wildcard", transfers=["- {out: P11, in: P16, cost: 0}"])
    text = path.read_text()
    text = re.sub(r"(id: 14, .*captain: )true", r"\1false", text)
    path.write_text(re.sub(r"(id: 8, .*captain: )false", r"\1true", text))
    assert late_swap() == 0
    picks = swapped_state().picks
    assert picks.captain().id in picks.ids() and picks.captain().starts
    assert picks.captain().id != picks.vice().id


def test_the_armbands_come_from_the_late_lineup_when_there_is_one(week):
    late = Path(f"data/late/decisions/gw{GW}/final.md")
    late.parent.mkdir(parents=True)
    text = FINAL.read_text()
    for pid, old, new in ((14, "captain: true, vice: false", "captain: false, vice: true"),
                          (13, "captain: false, vice: true", "captain: true, vice: false")):
        text = re.sub(rf"(id: {pid}, name: P{pid}, position: \d+, ){old}", rf"\1{new}", text)
    late.write_text(text)
    assert late_swap() == 0
    picks = swapped_state().picks
    assert (picks.captain().id, picks.vice().id) == (13, 14)


@pytest.mark.parametrize("chip", [None, "bboost", "3xc"])
def test_a_week_whose_transfers_are_not_free_refuses(week, capsys, chip):
    write_state(GW, DECIDED, chip)
    assert late_swap() == 1
    assert "a swap is free only in a" in capsys.readouterr().err


def test_a_squad_that_is_neither_decided_nor_before_refuses(week, capsys):
    sell_file([*range(1, 13), 17, 14, 15])
    assert late_swap() == 1
    assert "neither the decided 15" in capsys.readouterr().err


@pytest.mark.parametrize("stale", ["sell", "bootstrap"])
def test_old_prices_refuse(week, capsys, stale):
    if stale == "sell":
        sell_file(DECIDED, age_hours=7)
    else:
        fresh_bootstrap(age_hours=7)
    assert late_swap() == 1
    assert "over 6h" in capsys.readouterr().err


def test_a_second_swap_in_the_gameweek_refuses(week, capsys):
    assert late_swap() == 0
    assert late_swap() == 1
    assert "one late swap per gameweek" in capsys.readouterr().err


def test_two_ruled_out_starters_are_priced_together(week, capsys):
    shutil.rmtree("data/late/analysis")
    rule_out(OUT, 9)
    sell_file(DECIDED, bank=5)
    capsys.readouterr()
    assert late_swap() == 0
    out = capsys.readouterr().out
    moves = re.search(r"--moves (\S+)", out)[1].split(",")
    assert len({m.split(":")[1] for m in moves}) == len(moves)
    assert swapped_state().bank >= 0


# --------------------------------------------- the choice, on small squads


def player(pid, position, week=3.0, start=0.95):
    return Row(id=pid, name=f"P{pid}", club=pid, position=position, price=50, status="a",
               ep_gw=(week,) * 6, p_start0=start, uncertainty="LOW", defcon_share=0.0)


def reading(changes=None, *, prior=None, band=NO_BAND):
    """1–15 is the squad: 8 is a ruled-out midfielder; 21 is a midfielder to
    buy, 31 a defender."""
    layout = {1: "GKP", 2: "GKP", **{n: "DEF" for n in range(3, 8)},
              **{n: "MID" for n in range(8, 13)}, **{n: "FWD" for n in range(13, 16)},
              21: "MID", 22: "MID", 31: "DEF"}
    view = {pid: player(pid, Position[name]) for pid, name in layout.items()}
    view[8] = player(8, Position.MID, 0.0, 0.0)
    view |= {pid: player(pid, view[pid].position, *values)
             for pid, values in (changes or {}).items()}
    lower = {pid: player(pid, view[pid].position, *values)
             for pid, values in (prior or {}).items()}
    return Reading(view, {**view, **lower}, band, one_week=True)


def market(*buyable):
    return Market(Wallet({pid: 50 for pid in range(1, 16)}, 0, {pid: 50 for pid in range(1, 40)}),
                  frozenset(buyable))


SQUAD = tuple(range(1, 16))


def moves(found):
    return [(scored.move.out, scored.move.into) for scored in found.taken]


def test_the_replacement_plays_in_the_same_position():
    score = reading({21: (6.0,), 31: (9.0,)})
    assert moves(propose(SQUAD, [8], market(21, 31), score)) == [(8, 21)]
    assert moves(propose(SQUAD, [8], market(31), score)) == []


@pytest.mark.parametrize(("prior", "taken"), [(3.0, []), (3.4, [(8, 21)])])
def test_the_prior_only_reading_must_gain_too(prior, taken):
    """The best bench player scores 3.0, so 3.0 gains nothing."""
    score = reading({21: (6.0,)}, prior={21: (prior,)})
    assert moves(propose(SQUAD, [8], market(21), score)) == taken


def test_a_promoted_clubs_low_reading_is_taken_off_the_gain():
    band = BandLow({21: (1.0,) * 6})
    score = reading({13: (9.0,), 21: (4.2,)}, band=band)
    [option] = options(SQUAD, 8, market(21), score)
    assert (round(option.blend, 6), round(option.prior, 6), option.drop) == (0.2, 0.2, 1.0)
    assert moves(propose(SQUAD, [8], market(21), score)) == []


def test_a_wildcard_takes_off_every_week_of_the_low_reading():
    band = BandLow({21: (1.0,) * 6})
    one, all_weeks = (Reading({}, {}, band, one_week=week) for week in (True, False))
    assert (one.drop(Move(8, 21)), all_weeks.drop(Move(8, 21))) == (1.0, 6.0)


def test_two_ruled_out_starters_get_two_players():
    score = reading({9: (0.0, 0.0), 21: (6.0,), 22: (5.0,)})
    found = propose(SQUAD, [8, 9], market(21, 22), score)
    assert sorted(into for _, into in moves(found)) == [21, 22]
    assert sorted(out for out, _ in moves(found)) == [8, 9]
    into = dict(moves(found))
    assert found.squad == tuple(into.get(pid, pid) for pid in SQUAD)


def armbands(captain, vice, decided_captain, changes):
    layout = [1, 3, 4, 5, 6, 8, 9, 10, 11, 13, 14, 2, 7, 12, 15]
    late = PlannedPicks(picks=tuple(
        PlannedPick(id=pid, name=f"P{pid}", position=slot, captain=pid == captain,
                    vice=pid == vice) for slot, pid in enumerate(layout, start=1)))
    picks = swapped_picks(late, decided_captain, [Move(8, 21)],
                          reading({21: (3.5,), **changes}), {pid: f"P{pid}" for pid in range(1, 40)})
    return picks.captain().id, picks.vice().id


def test_the_captaincy_is_ranked_afresh_when_the_decided_captain_goes():
    """The late lineup gave the armband to 9; the new best is 13."""
    strongest = {13: (8.0,), 9: (5.0,)}
    assert armbands(9, 10, decided_captain=8, changes=strongest)[0] == 13
    assert armbands(9, 10, decided_captain=9, changes=strongest)[0] == 9


@pytest.mark.parametrize(("second", "captain"), [(7.6, 9), (7.4, 13)])
def test_the_surer_starter_leads_within_half_a_point(second, captain):
    close = {13: (8.0, 0.84), 9: (second, 0.85)}
    assert armbands(8, 10, decided_captain=8, changes=close)[0] == captain


def test_a_sell_file_of_another_gameweek_refuses(week, capsys):
    sell_file(DECIDED)
    path = Path(f"data/executor/gw{GW}/sell-prices.json")
    document = json.loads(path.read_text())
    path.write_text(json.dumps({**document, "gw": GW - 1}))
    assert late_swap() == 1
    assert f"the sell file is for gw{GW - 1}, not gw{GW}" in capsys.readouterr().err


def test_a_late_lineup_of_another_15_refuses(week, capsys):
    late = Path(f"data/late/decisions/gw{GW}/final.md")
    late.parent.mkdir(parents=True)
    late.write_text(FINAL.read_text().replace("id: 12, name: P12", "id: 11, name: P11"))
    assert late_swap() == 1
    assert "names another 15" in capsys.readouterr().err


# ------------------------------------------- sent, recorded, read next week


def my_team(owned: list[int], *, bank: int, wildcard: str) -> dict:
    roles = {**LAYOUT, TWIN: 3}
    return {
        "picks": [{"element": pid, "position": slot, "selling_price": 50, "purchase_price": 50,
                   "is_captain": pid == 14, "is_vice_captain": pid == 13, "multiplier": 1,
                   "element_type": roles[pid]} for slot, pid in enumerate(owned, start=1)],
        "chips": [my_team_chip_payload(name="wildcard", status_for_entry=wildcard)],
        "transfers": my_team_transfers_payload(bank=bank),
    }


def write_command(command: str, server: Path, *extra: str) -> int:
    from fpl.api import FplApi
    from fpl.service import FplDataService

    class Public:
        def get_json(self, url: str):
            return SnapshotStore(Path("data/raw")).load(GW, "bootstrap")

    Path("auth.json").write_text(json.dumps({"headers": {"X-Api-Authorization": "Bearer x"}}))
    return main([command, "--gw", str(GW), "--team-id", "8455344", "--auth", "auth.json",
                 "--from-plan", str(SWAP / "plan.json"), *extra],
                service_factory=lambda store: FplDataService(FplApi(Public()), store),
                write_gateway_factory=lambda credentials: FakeFplServer(server))


@pytest.fixture
def open_week(week):
    """The same week with its deadline two hours away."""
    store = SnapshotStore(Path("data/raw"))
    payload = store.load(GW, "bootstrap")
    for event in payload["events"]:
        if event["id"] == GW:
            event["deadline_time"] = (utcnow() + timedelta(hours=2)).strftime("%Y-%m-%dT%H:%M:%SZ")
    store.save(GW, "bootstrap", payload, "seed://test")
    fresh_bootstrap()
    return week


def test_pending_transfers_go_out_with_the_swap_on_the_owners_id(open_week, capsys):
    sell_file(range(1, 16), bank=15)
    assert late_swap() == 0 and compile_plan() == 0
    server = Path("fake")
    seed_fake_server(server, team_id=8455344,
                     my_team=my_team([*range(1, 16)], bank=15, wildcard="available"))
    capsys.readouterr()
    assert write_command("make-transfers", server) == 0
    out = capsys.readouterr().out
    approved = re.search(r"transfer id: (\w+)", out)[1]
    assert out.count("transfer: ") == 2
    assert write_command("make-transfers", server, "--apply") == 1
    assert squad_base(FINAL).state.picks.ids() == set(DECIDED)
    assert write_command("make-transfers", server, "--apply", "--approve", approved) == 0
    assert write_command("set-lineup", server, "--apply") == 0
    base = squad_base(FINAL)
    assert (base.swapped, base.squad_path) == (True, SWAP / "final.md")
    assert base.state.picks.ids() == {*DECIDED, TWIN} - {OUT}


def test_after_the_chip_the_owner_swaps_by_hand_and_the_lineup_follows(open_week, capsys):
    assert late_swap() == 0 and compile_plan() == 0
    server = Path("fake")
    seed_fake_server(server, team_id=8455344,
                     my_team=my_team(DECIDED, bank=10, wildcard="active"))
    capsys.readouterr()
    assert write_command("make-transfers", server, REFUSE) == 1
    assert "out: P8 (8); in: P18 (18)" in capsys.readouterr().err
    assert write_command("set-lineup", server, "--apply") == 1
    assert "not in the squad: P18" in capsys.readouterr().err
    assert not (server / "posts.jsonl").exists()
    assert not squad_base(FINAL).swapped

    by_hand = [TWIN if pid == OUT else pid for pid in DECIDED]
    seed_fake_server(server, team_id=8455344,
                     my_team=my_team(by_hand, bank=5, wildcard="active"))
    assert write_command("make-transfers", server) == 0
    assert "already applied" in capsys.readouterr().out
    assert write_command("set-lineup", server, "--apply") == 0
    assert squad_base(FINAL).swapped
