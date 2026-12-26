"""CLI tests for `fpl objective`: labelled report lines, the PASS / FAIL /
error exits, the selling-price basis, and that it never needs the network."""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

from fpl import objective, plan_search
from fpl.__main__ import main
from fpl.objective_report import (
    LINKED_LABEL,
    TIE_BREAK_LABEL,
    TIE_GROUP_LABEL,
    UNLOCK_LABEL,
    _gate_note,
)
from fpl.store import SnapshotStore
from fpl.transfer_bar import Bar
from tests.factories import (
    bootstrap_payload,
    event_payload,
    player_payload,
    team_payload,
)
from tests.test_auth_cli import write_auth
from tests.test_plan_cli import state_block
from tests.test_write import MY_TEAM_URL, FakeWriteGateway, current_my_team

GW = 3
LAYOUT = {**{i: 1 for i in (1, 2)}, **{i: 2 for i in range(3, 8)},
          **{i: 3 for i in range(8, 13)}, **{i: 4 for i in range(13, 16)}, 16: 3, 17: 3}
POSITION_NAMES = {1: "GKP", 2: "DEF", 3: "MID", 4: "FWD"}
CLUBS = ("AAA", "BBB", "CCC", "DDD", "EEE", "FFF")
P_START = {11: 0.3, 12: 0.3, 16: 1.0, 17: 0.35, 18: 1.0, 2: 0.03}
PRICE = {16: 55, 17: 50, 18: 55}


TWIN = 18
CHEAP = 19


def seed(root, *, twin=False, cheap=False):
    """`twin` adds P18, a MID with P16's price, start chance and fixtures;
    `cheap` adds P19, a £4.5m forward."""
    store = SnapshotStore(root / "data" / "raw")
    layout = {**LAYOUT, TWIN: 3} if twin else dict(LAYOUT)
    if cheap:
        layout[CHEAP] = 4
    players = [player_payload(id=pid, web_name=f"P{pid}", team=pid % 6 + 1, element_type=pos,
                              now_cost=45 if pid == CHEAP else PRICE.get(pid, 50))
               for pid, pos in layout.items()]
    teams = [team_payload(id=i + 1, short_name=name) for i, name in enumerate(CLUBS)]
    store.save(GW, "bootstrap", bootstrap_payload(
        elements=players, teams=teams, events=[event_payload(id=GW, is_next=True)]),
        "seed://test")
    gw_dir = root / "data" / "analysis" / f"gw{GW}"
    gw_dir.mkdir(parents=True)
    pairs = [("AAA", "BBB"), ("CCC", "DDD"), ("EEE", "FFF")]
    rows = []
    for g in range(GW, GW + 6):
        for home, away in pairs:
            for club, opp, venue in ((home, away, "H"), (away, home, "A")):
                rows.append({"club": club, "gw": g, "opp": opp, "venue": venue,
                             "lambda_att": 1.4, "lambda_def": 1.2, "p_cs": 0.3})
    (gw_dir / "fixtures.json").write_text(json.dumps({
        "schema_version": 1, "gw": GW, "base_lambda": {"home": 1.54, "away": 1.33},
        "ratings": {c: {"att": 1.0, "defw": 1.0} for c in CLUBS}, "fixtures": rows}))
    for pos, name in POSITION_NAMES.items():
        inputs = [{"id": pid, "name": f"P{pid}", "p_start": P_START.get(pid, 0.9),
                   "uncertainty": "LOW", "notes": ""}
                  for pid, p in layout.items() if p == pos]
        (gw_dir / f"inputs-{name}.json").write_text(json.dumps(
            {"schema_version": 1, "gw": GW, "position": name, "players": inputs}))
        assert main(["--data-root", str(root / "data" / "raw"), "ep", "--gw", str(GW), "--history-from", "summaries",
                     "--position", name, "--analysis-root", str(root / "data" / "analysis"),
                     "--decisions-root", str(root / "data" / "decisions")]) == 0
    final = root / "data" / "decisions" / f"gw{GW - 1}" / "final.md"
    final.parent.mkdir(parents=True)
    # state_block captains id 14 and vices id 13: both must start.
    order = [1, 3, 4, 5, 8, 9, 10, 11, 13, 14, 15, 2, 6, 7, 12]
    picks = [(pid, slot) for slot, pid in enumerate(order, start=1)]
    final.write_text(state_block(GW - 1, picks), encoding="utf-8")
    return final


@pytest.fixture
def repo(tmp_path, monkeypatch, capsys):
    seed(tmp_path)
    capsys.readouterr()
    monkeypatch.chdir(tmp_path)
    return tmp_path


@pytest.fixture
def cheap(tmp_path, monkeypatch, capsys):
    seed(tmp_path, cheap=True)
    capsys.readouterr()
    monkeypatch.chdir(tmp_path)
    return tmp_path


def seed_tie(root, returns):
    seed(root, twin=True)
    path = root / "data" / "analysis" / f"gw{GW}" / "players-MID.json"
    rows = json.loads(path.read_text())
    for row in rows:
        if row["id"] in returns:
            row["returns5"] = returns[row["id"]]
    path.write_text(json.dumps(rows))


@pytest.fixture
def blend_tied(tmp_path, monkeypatch, capsys):
    """P16 and P18 tie on blend for P8's slot and returned equally often."""
    seed_tie(tmp_path, {16: [3, 5], TWIN: [3, 5]})
    capsys.readouterr()
    monkeypatch.chdir(tmp_path)
    return tmp_path


@pytest.fixture
def tied(tmp_path, monkeypatch, capsys):
    """P16 and P18 tie on blend for P8's slot; P18 returned more often."""
    seed(tmp_path, twin=True)
    capsys.readouterr()
    path = tmp_path / "data" / "analysis" / f"gw{GW}" / "players-MID.json"
    rows = json.loads(path.read_text())
    returns = {16: [1, 5], TWIN: [4, 5]}
    for row in rows:
        if row["id"] in returns:
            row["returns5"] = returns[row["id"]]
    path.write_text(json.dumps(rows))
    monkeypatch.chdir(tmp_path)
    return tmp_path


def run(*extra):
    return main(["objective", "--gw", str(GW), "--history-from", "summaries", *extra])


def lines_of(out: str) -> dict[str, str]:
    found = {}
    for line in out.splitlines():
        key = line.split(":", 1)[0].strip()
        found.setdefault(key, line)
    return found


def test_prints_every_labelled_line_from_the_previous_final(repo, capsys):
    assert run() == 0
    out = capsys.readouterr().out
    first = out.splitlines()[0]
    assert first == (f"objective gw{GW} — horizon GW{GW}–GW{GW + 5}; "
                     f"squad from data/decisions/gw{GW - 1}/final.md")
    keys = lines_of(out)
    for key in ("sell basis", "baseline", "plan", "after plan, best single",
                "reference (greedy)", "verdict", "boundary pairs within 0.25", "bench"):
        assert key in keys, key
    assert keys["sell basis"].startswith("sell basis: STATE team_value — unverified")
    assert keys["baseline"].startswith("baseline: blend ")
    assert " prior " in keys["baseline"]
    assert "legal single moves: " in out and "top 10 by blend" in out
    assert keys["plan"].startswith("plan: none")
    assert f"GW{GW} XI " in out and "captain top 5:" in out
    assert "P2 " in keys["bench"] and "dead" in keys["bench"]


def test_a_passing_plan_exits_0_and_a_failing_one_exits_1(repo, capsys):
    assert run("--moves", "11:16") == 0
    out = capsys.readouterr().out
    assert "verdict: PASS" in out
    assert "  move P11 → P16: +" in out and "passes free gate" in out
    assert "transfers 1 (free 1, hits 0); FT next 1" in out
    assert run("--moves", "11:17") == 1
    out = capsys.readouterr().out
    assert "verdict: FAIL" in out


def test_moves_none_grades_banking(repo, capsys):
    assert run("--moves", "none") == 1
    assert "further free move passes" in capsys.readouterr().out


SELLS = ",".join(f"{pid}:5.0" for pid in range(1, 16))


def test_relayed_sells_must_cover_the_whole_squad(repo, capsys):
    assert run("--sell", SELLS, "--sell-basis", "relayed", "--bank", "0.5",
               "--free-transfers", "2") == 0
    out = capsys.readouterr().out
    assert "sell basis: relayed (Σ sell 75.0 + bank 0.5 = 75.5)" in out
    assert run("--sell", "1:5.0,2:5.0", "--sell-basis", "relayed") == 1
    assert "error:" in capsys.readouterr().err


def test_a_reconstructed_sell_list_prints_as_reconstructed(repo, capsys):
    assert run("--sell", SELLS, "--sell-basis", "reconstructed", "--bank", "0.5") == 0
    assert "sell basis: reconstructed (Σ sell 75.0 + bank 0.5 = 75.5)" \
        in capsys.readouterr().out
    assert run("--sell", SELLS, "--sell-basis", "reconstructed", "--format", "json") == 0
    assert json.loads(capsys.readouterr().out)["sell_basis"] == "reconstructed"


def test_a_sell_list_must_state_its_basis(repo, capsys):
    assert run("--sell", SELLS) == 1
    err = capsys.readouterr().err
    assert err.startswith("error:") and "--sell-basis relayed|reconstructed" in err


def test_a_sell_basis_without_a_sell_list_is_an_error(repo, capsys):
    assert run("--sell-basis", "relayed") == 1
    assert "--sell-basis" in capsys.readouterr().err


def set_team_value(root, value: str) -> None:
    final = root / "data" / "decisions" / f"gw{GW - 1}" / "final.md"
    final.write_text(re.sub(r"(?m)^team_value: .*$", f"team_value: {value}",
                            final.read_text()))


def test_without_a_sell_list_the_budget_is_the_state_team_value(repo, capsys):
    # Σ now_cost 75.0 + STATE bank 1.0 = 76.0 > team_value 75.5: bank cut to 0.5.
    set_team_value(repo, "75.5")
    assert run() == 0
    assert ("sell basis: STATE team_value — unverified (Σ sell 75.0 at now_cost + bank 0.5 "
            "= 75.5 = min(team_value 75.5, Σ now_cost + bank 1.0 = 76.0))"
            ) in capsys.readouterr().out
    assert run("--format", "json") == 0
    document = json.loads(capsys.readouterr().out)
    assert document["sell_basis"] == "STATE team_value — unverified"
    assert document["budget"] == 75.5


def test_the_team_value_caps_what_a_move_may_spend(repo, capsys):
    # P8 (5.0) → P16 (5.5) needs 0.5 of headroom.
    set_team_value(repo, "75.4")
    assert run("--moves", "8:16") == 1
    assert "cannot afford" in capsys.readouterr().err
    set_team_value(repo, "75.5")
    run("--moves", "8:16")
    assert "cannot afford" not in capsys.readouterr().err


def test_banking_grades_when_the_team_value_leaves_a_negative_bank(repo, capsys):
    set_team_value(repo, "74.0")
    assert run() == 0
    out = capsys.readouterr().out
    assert "+ bank -1.0 = 74.0" in out
    run("--moves", "none")
    assert "cannot afford" not in capsys.readouterr().err


def test_a_bank_override_replaces_the_state_bank_inside_the_team_value(repo, capsys):
    # Σ sell at the STATE = 75.5 − 1.0 = 74.5; with bank 0.3 the cap is 74.8.
    set_team_value(repo, "75.5")
    assert run("--bank", "0.3") == 0
    assert "= 74.8 = min(team_value 74.8, Σ now_cost + bank 0.3 = 75.3))" \
        in capsys.readouterr().out


def write_sell_file(root, *, gw=GW, ids=range(1, 16), price=48, bank=7, free=2):
    picks = [{"element": pid, "selling_price": price, "purchase_price": 45} for pid in ids]
    total = price * len(picks)
    path = root / "data" / "executor" / f"gw{gw}" / "sell-prices.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({
        "schema_version": 1, "gw": gw, "read_at": "2026-11-27T13:30:00Z", "bank": bank,
        "sell_sum": total, "budget": total + bank, "free_transfers": free, "picks": picks}))
    return path


SELL_FILE = f"data/executor/gw{GW}/sell-prices.json"


def test_a_sell_file_grades_on_its_relayed_prices_bank_and_free_transfers(repo, capsys):
    write_sell_file(repo)
    assert run("--sell-file", SELL_FILE, "--moves", "11:16") == 0
    out = capsys.readouterr().out
    assert (f"sell basis: relayed (Σ sell 72.0 + bank 0.7 = 72.7); sell file {SELL_FILE} "
            f"(my-team read 2026-11-27 13:30 UTC, free transfers 2)") in out
    assert "transfers 1 (free 2, hits 0)" in out
    assert run("--sell-file", SELL_FILE, "--format", "json") == 0
    document = json.loads(capsys.readouterr().out)
    assert document["sell_basis"] == "relayed" and document["sell_file"] == SELL_FILE


def test_free_transfers_given_on_the_command_line_beat_the_sell_file(repo, capsys):
    write_sell_file(repo)
    assert run("--sell-file", SELL_FILE, "--free-transfers", "1", "--moves", "11:16") == 0
    assert "transfers 1 (free 1, hits 0)" in capsys.readouterr().out


@pytest.mark.parametrize("extra", [("--sell", SELLS), ("--sell-basis", "relayed"),
                                   ("--bank", "0.5")])
def test_a_sell_file_refuses_a_second_money_source(repo, capsys, extra):
    write_sell_file(repo)
    assert run("--sell-file", SELL_FILE, *extra) == 1
    assert "--sell-file" in capsys.readouterr().err


def test_a_sell_file_for_another_gameweek_is_refused(repo, capsys):
    path = write_sell_file(repo, gw=GW - 1)
    assert run("--sell-file", str(path)) == 1
    assert f"gw{GW - 1}, not gw{GW}" in capsys.readouterr().err


def test_a_sell_file_for_another_squad_is_refused(repo, capsys):
    write_sell_file(repo, ids=[*range(1, 15), 16])
    assert run("--sell-file", SELL_FILE) == 1
    err = capsys.readouterr().err
    assert "must cover all 15 squad ids" in err and "[15]" in err


def test_the_sell_file_auth_check_writes_is_what_objective_reads(repo, capsys):
    auth = write_auth(repo)
    gateway = FakeWriteGateway({MY_TEAM_URL: [current_my_team()]})
    assert main(["auth-check", "--gw", str(GW), "--team-id", "42", "--auth", str(auth)],
                write_gateway_factory=lambda credentials: gateway) == 0
    capsys.readouterr()
    assert run("--sell-file", SELL_FILE) == 0
    assert "sell basis: relayed (Σ sell 72.0 + bank 0.5 = 72.5)" in capsys.readouterr().out


def test_optimizer_spec_states_the_sell_basis():
    spec = Path(__file__).resolve().parents[1] / "agents" / "squad-optimizer.md"
    text = " ".join(spec.read_text(encoding="utf-8").split())
    assert "--sell-basis relayed" in text and "--sell-basis reconstructed" in text


def test_an_illegal_move_is_an_error_naming_it(repo, capsys):
    assert run("--moves", "1:16") == 1
    err = capsys.readouterr().err
    assert err.startswith("error:") and "P1 → P16" in err and "position" in err


def test_json_format(repo, capsys):
    assert run("--moves", "11:16", "--format", "json") == 0
    document = json.loads(capsys.readouterr().out)
    assert document["verdict"] == "PASS"
    assert document["plan"]["moves"][0]["out"] == 11
    assert len(document["top"]) <= 10


def test_never_builds_a_gateway(repo, capsys):
    def refuse(store):
        raise AssertionError("objective must not build a data service")

    assert main(["objective", "--gw", str(GW), "--history-from", "summaries"],
                service_factory=refuse) == 0


def test_singles_table_carries_p4_and_ret5_columns(tied, capsys, monkeypatch):
    monkeypatch.setattr(objective, "P4_CALIBRATED", frozenset())
    assert run() == 0
    out = capsys.readouterr().out
    rows = [line for line in out.splitlines() if line.startswith("  ") and " | " in line]
    twin = next(line for line in rows if "P11 → P18" in line)
    assert "| p4₃ - |" in twin and "| ret5 4/5 |" in twin


def test_tie_break_line_names_the_winner(tied, capsys):
    assert run() == 0
    out = capsys.readouterr().out
    line = next(line for line in out.splitlines() if line.startswith(TIE_BREAK_LABEL))
    assert "P8 → P16" in line and "winner P8 → P18" in line and "ret5 4/5 v 1/5" in line
    assert "reference (greedy): P8 → P18" in out


def test_tie_group_line_names_a_steadiness_decided_winner(tied, capsys):
    assert run() == 0
    out = capsys.readouterr().out
    (line,) = [line for line in out.splitlines() if line.startswith(TIE_GROUP_LABEL)]
    assert line == f"{TIE_GROUP_LABEL} P8 winner P18 (decided by ret5)"


def test_tie_group_line_says_blend_when_the_blend_best_move_wins(blend_tied, capsys):
    assert run() == 0
    out = capsys.readouterr().out
    (line,) = [line for line in out.splitlines() if line.startswith(TIE_GROUP_LABEL)]
    assert line == f"{TIE_GROUP_LABEL} P8 winner P16 (decided by blend)"
    assert run("--moves", "8:18") == 0
    assert "verdict: PASS" in capsys.readouterr().out


def test_json_carries_tie_groups(tied, capsys):
    assert run("--format", "json") == 0
    (group,) = json.loads(capsys.readouterr().out)["tie_groups"]
    assert (group["best"]["in"], group["winner"]["in"], group["decided_by"]) \
        == (16, TWIN, "ret5")


def test_plan_taking_the_winner_passes_and_says_so(tied, capsys):
    assert run("--moves", "8:18") == 0
    out = capsys.readouterr().out
    assert "verdict: PASS" in out
    assert "tie-break: plan takes P8 → P18" in out


def test_plan_taking_the_displaced_move_fails(tied, capsys):
    assert run("--moves", "8:16") == 1
    out = capsys.readouterr().out
    assert "departs from the tie-break" in out
    assert "tie-break: plan takes P8 → P16, not the winner P8 → P18" in out


def test_no_tie_in_band(repo, capsys):
    assert run("--moves", "11:16") == 0
    out = capsys.readouterr().out
    assert f"{TIE_BREAK_LABEL} none within 0.5" in out
    assert "tie-break: none in band" in out


def test_json_carries_tie_breaks(tied, capsys):
    assert run("--format", "json") == 0
    document = json.loads(capsys.readouterr().out)
    (tie,) = document["tie_breaks"]
    assert (tie["incumbent"]["in"], tie["challenger"]["in"], tie["winner"]["in"]) \
        == (16, TWIN, TWIN)
    assert tie["reason"] == "ret5 4/5 v 1/5"


def test_a_chip_plan_prints_no_tie_break_lines(tied, capsys):
    run("--chip", "wildcard", "--moves", "8:18")
    out = capsys.readouterr().out
    assert "wildcard" in out
    assert not [line for line in out.splitlines() if line.startswith("tie-break")]


def test_optimizer_spec_quotes_the_tie_break_label():
    spec = Path(__file__).resolve().parents[1] / "agents" / "squad-optimizer.md"
    text = spec.read_text(encoding="utf-8")
    assert TIE_BREAK_LABEL in text
    assert TIE_GROUP_LABEL in text


def test_optimizer_spec_stops_on_the_model_version_refusal():
    spec = Path(__file__).resolve().parents[1] / "agents" / "squad-optimizer.md"
    text = " ".join(spec.read_text(encoding="utf-8").split())
    assert "players files built by another model version" in text
    assert "rerun `fpl ep` for every position" in text


def test_red_team_spec_quotes_the_tie_group_label():
    spec = Path(__file__).resolve().parents[1] / "agents" / "red-team-reviewer.md"
    assert TIE_GROUP_LABEL in spec.read_text(encoding="utf-8")


def test_bank_unlock_names_the_extra_bank_a_blocked_move_needs(repo, capsys):
    assert run("--bank", "0") == 0
    out = capsys.readouterr().out
    lines = out.splitlines()
    head = next(i for i, line in enumerate(lines) if line.startswith(f"{UNLOCK_LABEL}:"))
    assert lines[head + 1].startswith("  1 | +£0.5m | P8 → P16 | +")
    assert head < next(i for i, line in enumerate(lines) if line.startswith("verdict:"))


def test_linked_pairs_print_an_upgrade_and_the_sale_that_pays_for_it(cheap, capsys):
    assert run("--bank", "0") == 0
    lines = capsys.readouterr().out.splitlines()
    head = next(i for i, line in enumerate(lines) if line.startswith(f"{LINKED_LABEL}:"))
    row = lines[head + 1]
    assert row.startswith(f"  1 | P8 → P16 + P13 → P{CHEAP} | +")
    assert row.endswith("| bank 0.0 | bars 1.5 / 1.5")


def test_a_bank_unlock_row_names_the_bar_it_passes(repo, capsys):
    assert run("--bank", "0") == 0
    lines = capsys.readouterr().out.splitlines()
    head = next(i for i, line in enumerate(lines) if line.startswith(f"{UNLOCK_LABEL}:"))
    assert "pass its bar" in lines[head]
    assert "| bar 1.5 |" in lines[head + 1] or lines[head + 1].endswith("| bar 1.5")


# ------------------------------------------------------- transfer bar


def single_rows(out: str) -> list[str]:
    return [line for line in out.splitlines() if re.match(r"  \d+ \| ", line)]


def test_the_bar_line_names_the_base_and_each_conditions_adjustment(repo, capsys):
    assert run() == 0
    line = lines_of(capsys.readouterr().out)["transfer bar"]
    assert line.startswith("transfer bar: base 1.5; conditions: ft_held 0.0 (tracked), "
                           "sold_own_form 0.0 (tracked)")
    assert "club readings: none" in line


def test_each_single_row_shows_the_bar_it_faces_and_the_unread_conditions(repo, capsys):
    assert run() == 0
    rows = single_rows(capsys.readouterr().out)
    assert rows and all("| bar 1.5 | " in row for row in rows)
    assert all(row.split(" | n/a: ")[1].count("sold_club_form") == 1 for row in rows)


def test_three_free_transfers_held_are_listed_on_every_bar_and_explained_once(repo, capsys):
    assert run("--free-transfers", "3") == 0
    out = capsys.readouterr().out
    rows = single_rows(out)
    assert rows and all("| bar 1.5 (ft_held 0.0) | " in row for row in rows)
    assert out.count("ft_held: 3 free transfers held (≥ 3)") == 1


def test_the_verdict_names_the_bar_each_free_move_was_judged_against(repo, capsys):
    assert run("--moves", "11:16") == 0
    out = capsys.readouterr().out
    assert "verdict: PASS — P11 → P16 against bar 1.5" in out
    assert run("--moves", "11:17") == 1
    assert "fails the free gate (blend ≥ bar 1.5, blend + prior ≥ 0)" in capsys.readouterr().out


def test_a_free_move_that_fails_on_earlier_seasons_names_the_combined_sum():
    bar = Bar(1.5)
    move = objective.Move(11, 16)
    assert _gate_note(objective.Scored(move, 2.0, -3.01, 0), bar) == \
        "fails (blend + prior −1.01 < 0)"
    assert _gate_note(objective.Scored(move, 2.0, -1.5, 0), bar) == "passes free gate"
    assert _gate_note(objective.Scored(move, 7.0, -0.5, 0), None) == "fails (prior sign flip)"


def test_a_plan_move_line_names_its_bar(repo, capsys):
    assert run("--moves", "11:16") == 0
    out = capsys.readouterr().out
    line = next(line for line in out.splitlines() if line.startswith("  move P11 → P16"))
    assert "— bar 1.5: passes free gate" in line


def test_json_carries_each_moves_bar(repo, capsys):
    assert run("--moves", "11:16", "--format", "json") == 0
    document = json.loads(capsys.readouterr().out)
    bar = document["top"][0]["bar"]
    assert (bar["value"], bar["held"]) == (1.5, [])
    assert "sold_club_form" in {u["code"] for u in bar["unread"]}
    assert document["plan"]["moves"][0]["bar"]["value"] == 1.5
    assert document["transfer_bar"]["base"] == 1.5
    assert document["transfer_bar"]["club_readings"] is False


def test_json_carries_the_evidence_of_each_condition_that_holds(repo, capsys):
    assert run("--free-transfers", "3", "--format", "json") == 0
    bar = json.loads(capsys.readouterr().out)["top"][0]["bar"]
    assert bar["value"] == 1.5
    assert bar["held"] == [{"code": "ft_held", "adjustment": 0.0,
                            "evidence": "3 free transfers held (≥ 3)"}]


def test_no_linked_pair_says_none(repo, capsys):
    assert run("--bank", "0") == 0
    assert f"{LINKED_LABEL}: none" in capsys.readouterr().out


def test_json_carries_linked_pairs_and_bank_unlocks(cheap, capsys):
    assert run("--bank", "0", "--format", "json") == 0
    document = json.loads(capsys.readouterr().out)
    pair = document["linked_pairs"][0]
    assert (pair["upgrade"]["out"], pair["upgrade"]["in"], pair["funding"]["in"]) \
        == (8, 16, CHEAP)
    assert pair["bank_after"] == 0.0 and isinstance(pair["blend"], float)
    unlock = document["bank_unlock"][0]
    assert (unlock["out"], unlock["in"], unlock["extra"]) == (8, 16, 0.5)


def test_a_chip_plan_prints_no_linked_pairs_or_bank_unlocks(repo, capsys):
    run("--bank", "0", "--chip", "wildcard", "--moves", "11:17")
    out = capsys.readouterr().out
    assert LINKED_LABEL not in out and UNLOCK_LABEL not in out


# ------------------------------------------------------------ chip table


def with_chips(root, *windows):
    """Rewrites the cached bootstrap with these (name, start, stop) chips."""
    from tests.factories import chip_payload
    store = SnapshotStore(root / "data" / "raw")
    path = store.path(GW, "bootstrap")
    payload = json.loads(path.read_text())
    payload["chips"] = [chip_payload(id=i + 1, name=name, start_event=start, stop_event=stop)
                        for i, (name, start, stop) in enumerate(windows)]
    path.write_text(json.dumps(payload))


def chip_lines(out: str) -> list[str]:
    return [line for line in out.splitlines() if line.startswith(("chip ", "  freehit squad"))]


def test_prints_a_chip_line_per_open_window_with_its_verdict(repo, capsys):
    with_chips(repo, ("wildcard", 2, 19), ("freehit", 2, 19), ("bboost", 2, 19),
               ("freehit", 20, 38))
    assert run() == 0
    lines = chip_lines(capsys.readouterr().out)
    assert [line.split(":")[0] for line in lines] == [
        "chip freehit GW2–19", "  freehit squad GW3", "chip bboost GW2–19"]
    assert lines[0].count(" / ") == 6
    assert lines[0].endswith("verdict: not expiring (window ends after GW8)")
    assert "--moves " in lines[1]


def test_the_previous_finals_chip_counts_as_played(repo, capsys):
    with_chips(repo, ("freehit", 2, 19), ("bboost", 2, 19))
    final = repo / "data" / "decisions" / f"gw{GW - 1}" / "final.md"
    final.write_text(final.read_text().replace("chips_used: []", "chips_used: []\nchip: bboost"))
    assert run() == 0
    lines = chip_lines(capsys.readouterr().out)
    assert lines[0].startswith("chip freehit GW2–19")
    assert not any(line.startswith("chip bboost") for line in lines)


def test_an_expiring_free_hit_is_graded_on_the_expiring_gate(repo, capsys):
    with_chips(repo, ("freehit", 2, GW))
    assert run() == 0
    out = capsys.readouterr().out
    lines = chip_lines(out)
    assert "verdict: expiring, play now" in lines[0]
    moves = lines[1].split("--moves ")[1].split()[0]
    # With no free transfer the greedy plan banks, so the free hit gains.
    code = run("--chip", "freehit", "--moves", moves, "--free-transfers", "0")
    graded = capsys.readouterr().out
    assert "expiring-chip gate: > 0 over the greedy plan" in graded
    assert code == 0, graded


def test_an_expiring_free_hit_that_only_matches_the_free_move_fails(repo, capsys):
    with_chips(repo, ("freehit", 2, GW))
    run()
    moves = chip_lines(capsys.readouterr().out)[1].split("--moves ")[1].split()[0]
    assert run("--chip", "freehit", "--moves", moves) == 1
    assert "fails the expiring-chip gate: +0.000" in capsys.readouterr().out


def test_the_json_document_carries_the_chip_table(repo, capsys):
    with_chips(repo, ("freehit", 2, GW))
    assert run("--format", "json") == 0
    document = json.loads(capsys.readouterr().out)
    [table] = document["chips"]
    assert (table["chip"], table["start"], table["stop"]) == ("freehit", 2, GW)
    assert [row["gw"] for row in table["rows"]] == [GW]
    assert table["verdict"]["play"] is True
    assert table["free_hit_moves"]


OWNED = frozenset(range(1, 16))
LATEST_FINAL = f"data/decisions/gw{GW - 1}/final.md"
OWNED_FINAL = f"data/decisions/gw{GW - 2}/final.md"


def free_hit_last_week(root):
    """gw{GW-2} holds the owned squad (bank 1.0); gw{GW-1} played a free hit
    with P16 and P17 in for P8 and P11, leaving bank 0.1."""
    decisions = root / "data" / "decisions"
    owned = (decisions / f"gw{GW - 1}" / "final.md").read_text()
    (decisions / f"gw{GW - 2}").mkdir()
    (decisions / f"gw{GW - 2}" / "final.md").write_text(
        owned.replace(f"gw: {GW - 1}", f"gw: {GW - 2}").replace(
            "free_transfers_banked: 1", "free_transfers_banked: 4"))
    free_hit = (owned.replace("id: 8, name: E8,", "id: 16, name: E16,")
                .replace("id: 11, name: E11,", "id: 17, name: E17,")
                .replace("chips_used: []", "chips_used: []\nchip: freehit")
                .replace("bank: 1.0", "bank: 0.1"))
    (decisions / f"gw{GW - 1}" / "final.md").write_text(free_hit)


def test_fielded_scores_the_free_hit_15_in_its_own_gameweek(repo, capsys):
    free_hit_last_week(repo)
    last = repo / "data" / "decisions" / f"gw{GW - 1}" / "final.md"
    own = repo / "data" / "decisions" / f"gw{GW}" / "final.md"
    own.parent.mkdir()
    own.write_text(last.read_text().replace(f"gw: {GW - 1}\n", f"gw: {GW}\n", 1))
    path = str(own.relative_to(repo))

    def xi(*extra) -> str:
        run("--from-final", path, "--moves", "none", "--top", "0", *extra)
        return next(line for line in capsys.readouterr().out.splitlines()
                    if line.startswith(f"GW{GW} XI"))

    assert "P16" in xi("--fielded") and "P8," not in xi("--fielded")
    assert "P16" not in xi()
    assert run("--fielded") == 1
    assert "--fielded needs --from-final" in capsys.readouterr().err


def test_after_a_free_hit_the_baseline_is_the_owned_squad_and_its_bank(repo, capsys):
    free_hit_last_week(repo)
    assert run("--format", "json") == 0
    document = json.loads(capsys.readouterr().out)
    assert set(document["xi"]["ids"]) | set(document["bench"]) == OWNED
    assert (document["squad_from"], document["state_from"]) == (OWNED_FINAL, LATEST_FINAL)
    assert document["budget"] == 76.0
    assert run() == 0
    out = capsys.readouterr().out
    assert out.splitlines()[0] == (
        f"objective gw{GW} — horizon GW{GW}–GW{GW + 5}; squad from {OWNED_FINAL} "
        f"(gw{GW - 1} played freehit; chips and free transfers from {LATEST_FINAL})")
    assert "bank 1.0" in lines_of(out)["sell basis"]


def test_after_a_free_hit_the_free_transfers_and_chips_are_that_weeks(repo, capsys):
    free_hit_last_week(repo)
    with_chips(repo, ("freehit", 2, 19), ("bboost", 2, 19))
    assert run("--moves", "11:16") == 0
    out = capsys.readouterr().out
    assert "transfers 1 (free 1, hits 0)" in out
    lines = chip_lines(out)
    assert lines and not any(line.startswith("chip freehit") for line in lines)


def test_after_a_free_hit_a_sell_file_for_the_owned_squad_is_accepted(repo, capsys):
    free_hit_last_week(repo)
    write_sell_file(repo, ids=sorted(OWNED))
    assert run("--sell-file", SELL_FILE, "--moves", "11:16") == 0
    assert "verdict: PASS" in capsys.readouterr().out


def test_without_a_free_hit_the_state_and_squad_come_from_one_final(repo, capsys):
    assert run("--format", "json") == 0
    document = json.loads(capsys.readouterr().out)
    assert document["squad_from"] == document["state_from"] == LATEST_FINAL


# ------------------------------------------------------------ band-low drop

BANDED_CLUB = "EEE"  # P16's club (16 % 6 + 1 = 5); also P4 and P10


def band(root, club=BANDED_CLUB):
    path = root / "data" / "analysis" / f"gw{GW}" / "fixtures.json"
    document = json.loads(path.read_text())
    for fixture in document["fixtures"]:
        fixture["band"] = fixture["club"] == club
    path.write_text(json.dumps(document))


@pytest.fixture
def banded(repo):
    """EEE's six weeks are banded at p_cs 0.3: P16 (MID, starts every week)
    drops 1 × 0.15 × 1.0 a week, P10 (MID, starts 0.9) 0.135."""
    band(repo)
    return repo


def test_every_move_row_prints_the_raw_gains_the_drop_and_the_adjusted_gains(banded, capsys):
    assert run("--moves", "11:16") == 1
    out = capsys.readouterr().out
    row = next(r for r in single_rows(out) if "| P11 → P16 |" in r)
    cells = row.split(" | ")
    raw_blend, raw_prior = float(cells[2]), float(cells[3])
    assert cells[4] == "drop 0.900"
    assert cells[5] == f"adj {raw_blend - 0.9:+.3f} / {raw_prior - 0.9:+.3f}"
    move = next(line for line in out.splitlines() if line.startswith("  move P11 → P16"))
    assert f"+{raw_blend:.3f} / {raw_prior:+.3f}, drop 0.900, adj {raw_blend - 0.9:+.3f}" in move
    plan = lines_of(out)["plan"]
    assert f"blend {raw_blend:+.3f} prior {raw_prior:+.3f}; drop 0.900, adj blend " in plan
    # P10 → P16 sells a banded player too: its net drop is 0.09, so the
    # greedy reference takes it and the plan falls short of it.
    reference = lines_of(out)["reference (greedy)"]
    assert reference.startswith("reference (greedy): P10 → P16 ")
    assert "drop 0.090" in reference
    assert "below the blend-only greedy reference" in lines_of(out)["verdict"]


def test_rows_print_a_zero_drop_when_no_week_is_banded(repo, capsys):
    assert run() == 0
    rows = single_rows(capsys.readouterr().out)
    assert rows and all(" | drop 0.000 | adj " in row for row in rows)


def test_json_carries_the_raw_gains_the_drop_and_the_adjusted_gains(banded, capsys):
    assert run("--moves", "11:16", "--format", "json") == 1
    document = json.loads(capsys.readouterr().out)
    move = document["plan"]["moves"][0]
    assert move["drop"] == 0.9
    assert move["adjusted"] == {"blend": round(move["blend"] - 0.9, 3),
                                "prior": round(move["prior"] - 0.9, 3)}
    plan = document["plan"]
    assert plan["drop"] == 0.9
    assert plan["adjusted"]["blend"] == round(plan["gain"]["blend"] - 0.9, 3)
    assert all({"drop", "adjusted"} <= set(row) for row in document["top"])
    assert document["reference_drop"] == 0.09
    assert document["reference_adjusted"]["blend"] == round(
        document["reference_gain"]["blend"] - 0.09, 3)


def test_the_drop_of_the_player_sold_is_netted(repo, capsys):
    path = repo / "data" / "analysis" / f"gw{GW}" / "fixtures.json"
    document = json.loads(path.read_text())
    for fixture in document["fixtures"]:
        fixture["band"] = True
    path.write_text(json.dumps(document))
    run("--moves", "11:16", "--format", "json")
    move = json.loads(capsys.readouterr().out)["plan"]["moves"][0]
    # Both MIDs are banded at p_cs 0.3; P16 starts every week, P11 0.3 of them.
    assert move["drop"] == pytest.approx(6 * 0.15 * (1.0 - 0.3), abs=1e-3)


def test_the_band_low_captain_ranking_prints_only_when_it_differs(repo, capsys):
    assert run("--format", "json") == 0
    document = json.loads(capsys.readouterr().out)
    assert document["captain_band_low"]["differs"] is False
    assert run() == 0
    assert "captain band-low top 5" not in capsys.readouterr().out


def test_the_band_low_captain_ranking_prints_when_a_banded_defender_drops_down_it(repo, capsys):
    band(repo, "DDD")  # P3, a starting DEF: 4 × 0.15 × 0.9 = 0.54 off his GW EP
    assert run() == 0
    out = capsys.readouterr().out
    plain = next(line for line in out.splitlines() if line.startswith(f"GW{GW} XI "))
    line = next(line for line in out.splitlines() if line.startswith("captain band-low top 5"))
    assert "captain top 5: P3 3.791" in plain
    assert ": P4 3.791 (drop 0.000)" in line and "P3 " not in line
    assert run("--format", "json") == 0
    captains = json.loads(capsys.readouterr().out)["captain_band_low"]
    assert captains["differs"] is True
    top = captains["ranking"][0]
    assert (top["id"], top["drop"], top["score"]) == (4, 0.0, top["ep"])
    assert 3 not in {c["id"] for c in captains["ranking"]}


# ------------------------------------------------------- whole-plan search


def plan_lines_of(out: str) -> list[str]:
    lines = out.splitlines()
    start = next(n for n, line in enumerate(lines) if line.startswith("plan search:"))
    end = next(n for n, line in enumerate(lines) if line.startswith("verdict:"))
    return lines[start:end]


def test_the_plan_search_prints_one_line_per_number_of_transfers_and_a_plan(repo, capsys):
    assert run("--free-transfers", "2") == 0
    lines = plan_lines_of(capsys.readouterr().out)
    assert lines[0].startswith("plan search: 1–2 free moves (free 2); ")
    assert "squads in the space" in lines[0] and "exact" in lines[0]
    assert lines[1].startswith("  1 transfer: ") and "→ P16 | +" in lines[1]
    for cell in ("bench charge ", "bars 1.5", "net +", "bank ", "dead bench slots created ",
                 "FT next 2"):
        assert cell in lines[1], cell
    assert lines[2].startswith("  2 transfers: ")
    assert re.match(r"recommended plan: .* → P16 .* of up to 2 moves; --moves \d+:16$", lines[3])
    assert lines[4] == "plan door: not needed — the recommended plan passes today's verdict"
    assert len(lines) == 5


def test_the_recommended_moves_string_passes_the_plan_rule(repo, capsys):
    run("--moves", recommended_moves(capsys))
    assert plan_lines_of(capsys.readouterr().out)[-1].startswith("plan rule: PASS")


def test_the_plan_rule_names_the_part_that_beats_a_plan(repo, capsys):
    run("--moves", "11:17")
    rule = plan_lines_of(capsys.readouterr().out)[-1]
    assert rule.startswith("plan rule: FAIL — gains ") and "over doing nothing (needs" in rule
    run("--moves", "none")
    rule = plan_lines_of(capsys.readouterr().out)[-1]
    assert rule.startswith("plan rule: FAIL — no transfer made while a plan of up to 1 move passes: ")


def test_a_player_bought_and_sold_in_one_plan_fails_the_plan_rule_only(repo, capsys, monkeypatch):
    extra = ("--moves", "11:16,16:17", "--free-transfers", "2")
    code = run(*extra)
    out = capsys.readouterr().out
    assert plan_lines_of(out)[-1] == "plan rule: FAIL — P16 is bought and sold in one plan"
    monkeypatch.setattr(plan_search, "PLAN_RULE_BINDING", True)
    assert run(*extra) == 1
    assert "verdict: FAIL: P16 is bought and sold in one plan" in capsys.readouterr().out
    assert code in (0, 1) and "verdict: " in out


def test_no_free_transfer_recommends_nothing_and_a_hit_is_not_judged(repo, capsys):
    run("--free-transfers", "0", "--moves", "11:16")
    lines = plan_lines_of(capsys.readouterr().out)
    assert lines == ["plan search: no free transfer held",
                     "recommended plan: none - no free transfer held",
                     "plan door: CLOSED — no plan passes the plan rule",
                     "plan rule: not judged — the plan takes 1 hit, and the plan rule judges "
                     "free moves only"]


@pytest.mark.parametrize("extra", [(), ("--moves", "11:16"), ("--moves", "11:17"),
                                   ("--moves", "none"), ("--free-transfers", "2")])
def test_the_plan_search_only_adds_lines(repo, capsys, monkeypatch, extra):
    code = run(*extra)
    out = capsys.readouterr().out
    added = plan_lines_of(out)
    monkeypatch.setattr(plan_search, "plan_lines", lambda *_: iter(()))
    assert run(*extra) == code
    assert [line for line in out.splitlines() if line not in added] \
        == capsys.readouterr().out.splitlines()


def test_a_chip_plan_has_no_plan_search(repo, capsys):
    run("--chip", "wildcard", "--moves", "11:16")
    assert "plan search:" not in capsys.readouterr().out
    run("--chip", "wildcard", "--moves", "11:16", "--format", "json")
    assert json.loads(capsys.readouterr().out)["plan_search"] is None


def test_json_carries_the_plan_search(repo, capsys):
    run("--moves", "11:17", "--format", "json")
    found = json.loads(capsys.readouterr().out)["plan_search"]
    assert found["binding"] is False and found["truncated"] is False
    assert found["sizes"] == [1] and found["best"] == [found["recommended"]]
    assert found["recommended"]["moves"][0]["in"] == 16
    assert found["graded"]["verdict"] == "FAIL"
    assert found["graded"]["beaten_by"]["moves"] == []
    assert found["graded"]["beaten_by"]["bar"] == 1.5


def recommended_moves(capsys, *extra) -> str:
    run(*extra)
    line = next(line for line in plan_lines_of(capsys.readouterr().out)
                if line.startswith("recommended plan:"))
    return line.rpartition("--moves ")[2]


FUNDED = ("--bank", "0", "--free-transfers", "2")


@pytest.fixture
def star(cheap):
    """P16 is worth 9 a week, and only a forward's sale for P19 pays for him."""
    path = cheap / "data" / "analysis" / f"gw{GW}" / "players-MID.json"
    rows = json.loads(path.read_text())
    for player in rows:
        if player["id"] == 16:
            player["ep_gw"] = [9.0] * 6
    path.write_text(json.dumps(rows))
    return cheap


def test_the_open_door_turns_the_exit_code_not_the_verdict(star, capsys, monkeypatch):
    moves = recommended_moves(capsys, *FUNDED)
    assert run(*FUNDED, "--moves", moves) == 0
    out = capsys.readouterr().out
    lines = plan_lines_of(out)
    door = next(line for line in lines if line.startswith("plan door:"))
    assert door.startswith(f"plan door: OPEN — --moves {moves}; ")
    assert door.endswith("; the moves given are this plan")
    assert lines[-1].startswith("plan rule: PASS")
    verdict = lines_of(out)["verdict"]
    assert verdict.startswith("verdict: FAIL: ")
    swapped = ",".join(reversed(moves.split(",")))
    assert run(*FUNDED, "--moves", swapped) == 0
    capsys.readouterr()
    assert run(*FUNDED, "--moves", moves, "--format", "json") == 0
    document = json.loads(capsys.readouterr().out)
    assert document["verdict"] == "FAIL"
    assert document["plan_search"]["door"]["state"] == "OPEN"
    monkeypatch.setattr(plan_search, "PLAN_DOOR", False)
    assert run(*FUNDED, "--moves", moves) == 1
    shut = capsys.readouterr().out
    assert "plan door" not in shut and lines_of(shut)["verdict"] == verdict


def test_the_open_door_admits_no_other_plan(star, capsys):
    moves = recommended_moves(capsys, *FUNDED)
    sold = next(pair for pair in moves.split(",") if pair.endswith(":16"))
    other = moves.replace(sold, "10:16" if sold != "10:16" else "9:16")
    assert run(*FUNDED, "--moves", other) == 1
    out = capsys.readouterr().out
    assert "plan door: OPEN" in out and "the moves given are NOT this plan" in out


def test_when_binding_the_plan_rule_is_the_verdict(repo, capsys, monkeypatch):
    monkeypatch.setattr(plan_search, "PLAN_RULE_BINDING", True)
    moves = recommended_moves(capsys)
    assert run("--moves", moves) == 0
    assert "verdict: PASS — judged as one plan by the plan rule" in capsys.readouterr().out
    assert run("--moves", "11:17") == 1
    assert "verdict: FAIL: gains " in capsys.readouterr().out
    assert run("--moves", "none") == 1
    assert "verdict: FAIL: no transfer made while a plan of up to 1 move passes" in capsys.readouterr().out


def test_when_binding_banking_passes_only_when_no_plan_does(repo, capsys, monkeypatch):
    monkeypatch.setattr(plan_search, "PLAN_RULE_BINDING", True)
    assert run("--moves", "none", "--free-transfers", "0") == 0
    assert "verdict: PASS" in capsys.readouterr().out


@pytest.mark.parametrize(("moves", "plan_rule_fails"),
                         [("11:16", False), ("11:17", True), ("none", False)])
def test_when_binding_a_stopped_search_leaves_the_verdict_unless_a_part_beats_the_plan(
        repo, capsys, monkeypatch, moves, plan_rule_fails):
    code = run("--moves", moves)
    verdict = lines_of(capsys.readouterr().out)["verdict"]
    monkeypatch.setattr(plan_search, "PLAN_RULE_BINDING", True)
    monkeypatch.setattr(plan_search, "MAX_NODES", 0)
    assert run("--moves", moves) == (1 if plan_rule_fails else code)
    out = capsys.readouterr().out
    assert "STOPPED" in out
    if plan_rule_fails:
        assert "verdict: FAIL: gains " in out
    else:
        assert lines_of(out)["verdict"] == verdict


@pytest.mark.parametrize("extra", [("--moves", "11:16", "--free-transfers", "0"),
                                   ("--moves", "11:16", "--chip", "wildcard")])
def test_binding_leaves_hits_and_chips_to_their_own_gates(repo, capsys, monkeypatch, extra):
    monkeypatch.setattr(plan_search, "PLAN_DOOR", False)
    code = run(*extra)
    before = capsys.readouterr().out
    monkeypatch.setattr(plan_search, "PLAN_RULE_BINDING", True)
    assert run(*extra) == code
    assert capsys.readouterr().out == before
