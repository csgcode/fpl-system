"""The transfers block from files on disk: picks snapshots, event-live
snapshots, proposals and the decision record, over a synthetic season."""

from __future__ import annotations

import json

import pytest

from fpl.calibrate import PlayerPrediction
from fpl.models import EventLive, Position
from fpl.payoff_inputs import PayoffReader, listed_moves
from fpl.store import SnapshotStore
from tests.factories import (
    bootstrap_payload,
    event_live_payload,
    live_element_payload,
    pick_payload,
    player_payload,
    team_payload,
)
from tests.test_calibrate import prediction_row

TEAM = 77
# Ids 1-15 are the first squad; 101-120 can be bought.
SQUAD = tuple(range(1, 16))
ROLES = {i: role for i, role in zip(SQUAD, [1, 1] + [2] * 5 + [3] * 5 + [4] * 3)}
ROLES |= {100 + i: 1 + i % 4 for i in range(1, 21)}     # 102 and 106 are MID
MID_OWNED, MID_NEW, MID_OTHER = 8, 102, 106


def points(pid, round_):
    """A bought midfielder 102 scores 9 a round, everyone else 2."""
    return 9 if pid == MID_NEW else 2


def live(round_):
    return event_live_payload(
        [live_element_payload(element_id=i, total_points=points(i, round_)) for i in ROLES])


class Season:
    def __init__(self, tmp_path):
        self.store = SnapshotStore(tmp_path / "raw")
        self.decisions = tmp_path / "decisions"
        self.missing_predictions: set[int] = set()
        self.add_gameweeks(1, 8)

    def add_gameweeks(self, first, last):
        for gw in range(first, last + 1):
            self.store.save(gw, "bootstrap", bootstrap_payload(
                elements=[player_payload(id=i, web_name=f"P{i}", element_type=role, now_cost=60,
                                         team=1 + i % 20) for i, role in ROLES.items()],
                teams=[team_payload(id=i, short_name=f"T{i}") for i in range(1, 21)]),
                "seed://test")
            self.store.save(gw + 1, f"event-live-e{gw}", live(gw), "seed://test", final=True)

    def picks(self, event, ids, *, chip=None, transfers=0, cost=0, bank=5):
        self.store.save(event + 1, f"picks-{TEAM}-e{event}", {
            "active_chip": chip, "automatic_subs": [],
            "entry_history": {"event": event, "points": 40, "points_on_bench": 4,
                              "event_transfers": transfers, "event_transfers_cost": cost,
                              "bank": bank},
            "picks": [pick_payload(element=i, position=n) for n, i in enumerate(ids, start=1)],
        }, "seed://test")

    def file(self, gw, name, text):
        path = self.decisions / f"gw{gw}" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def final(self, gw, ids, *, chip="null"):
        rows = "\n".join(
            f"  - {{id: {i}, name: P{i}, position: {n}, captain: {str(n == 1).lower()}, "
            f"vice: {str(n == 2).lower()}}}" for n, i in enumerate(ids, start=1))
        self.file(gw, "final.md", (
            f"# Final\n\n```yaml\ngw: {gw}\nteam_id: {TEAM}\nteam_value: 90.5\nbank: 0.5\n"
            f"free_transfers_banked: 1\nchip: {chip}\nchips_used: []\ntransfers_made: []\n"
            f"picks:\n{rows}\n```\n"))

    def predictions(self, gw):
        if gw in self.missing_predictions:
            raise ValueError(f"gw{gw} has no decision commit")
        return tuple(PlayerPrediction.model_validate(prediction_row(
            id=i, name=f"P{i}", position=Position(role), p_start=0.9,
            ep_gw=[4.0 if i == MID_NEW else 3.0] * 6)) for i, role in ROLES.items())

    def build(self, match_round):
        self.reader = PayoffReader(self.store, self.decisions, TEAM, self.predictions)
        return self.reader.build(match_round, EventLive.model_validate(live(match_round)))

    @property
    def warned(self):
        return "\n".join(self.reader.warnings)


def swap(ids, out, into):
    return tuple(into if i == out else i for i in ids)


NEW = swap(SQUAD, MID_OWNED, MID_NEW)
LIST = """legal single moves: 2 (pool 9); top 10 by blend:
  1 | P8 → P102 | +2.374 | +1.881 | bank 0.5 | p4₃ - | passes free gate
      sold_points_form: evidence
  2 | P9 → P106 | +1.100 | -0.300 | bank 0.5 | p4₃ - | fails (blend < 1.5)
  3 | P1 → P104 | -0.041 | -0.168 | bank 0.0 | fails (prior sign flip)
plan: P8 → P102
  4 | P9 → P110 | +9.000 | +9.000 | bank 0.5 | not in the list
"""


@pytest.fixture
def season(tmp_path):
    return Season(tmp_path)


# --------------------------------------------------- the printed list


def test_the_list_ends_at_the_first_other_line_and_skips_evidence():
    moves = listed_moves("intro\n" + LIST)
    assert [(m.rank, m.out, m.into, m.gain, m.bank) for m in moves] == [
        (1, "P8", "P102", 2.374, 5), (2, "P9", "P106", 1.1, 5), (3, "P1", "P104", -0.041, 0)]


def test_the_list_with_a_band_low_drop_is_read_on_its_adjusted_gain():
    text = ("legal single moves: 1756 (pool 447); top 10 by blend net of the band-low drop:\n"
            "  1 | A.B → Van Dijk | +2.936 | -2.886 | drop -0.128 | adj +3.063 / -2.758 | "
            "bank 0.5 | passes free gate\n")
    (move,) = listed_moves(text)
    assert (move.out, move.into, move.gain, move.bank) == ("A.B", "Van Dijk", 3.063, 5)


def test_a_proposal_without_the_list_gives_none():
    assert listed_moves("| 1 | Enzo → Tavernier (6.0) | +6.70 |") is None


def test_an_unreadable_row_refuses():
    with pytest.raises(ValueError, match="unreadable row"):
        listed_moves("legal single moves: 1\n  1 | A → B | lots | bank 0.5\n")


# ------------------------------------------------------ made transfers


def test_a_made_transfer_is_scored_over_its_window(season):
    season.picks(1, SQUAD)
    season.picks(2, NEW, transfers=1)
    for event in (3, 4):
        season.picks(event, NEW)
    (move,) = season.build(4).made
    assert (move.gw, move.out, [b.id for b in move.buys]) == (2, (MID_OWNED,), [MID_NEW])
    assert (move.rounds, move.window) == ((2, 3, 4), 6)
    assert move.realised == 3 * (9 - 2)
    assert move.predicted == pytest.approx(3 * (4.0 - 3.0))
    assert move.buys[0].likely.worse == 1.0


def test_no_round_after_the_calibrated_one_is_read(season):
    season.picks(1, SQUAD)
    season.picks(2, NEW, transfers=1)
    assert season.build(2).made[0].rounds == (2,)


def test_windows_end_with_the_season(season):
    season.add_gameweeks(35, 38)
    season.picks(35, SQUAD)
    season.picks(36, NEW, transfers=1)
    season.picks(37, swap(NEW, 9, MID_OTHER), chip="freehit")
    season.file(36, "squad-proposal.md", LIST)
    result = season.build(38)
    move, free_hit = result.made
    assert (move.rounds, move.window, move.complete) == ((36, 37, 38), 3, True)
    assert free_hit.window == 1
    assert result.weighed[0].complete


def test_hits_come_off_the_net_gain(season):
    season.picks(1, SQUAD)
    season.picks(2, NEW, transfers=1, cost=4)
    (move,) = season.build(2).made
    assert (move.realised, move.hit_cost, move.net) == (7, 4, 3)


def test_a_free_hit_counts_one_round_and_the_owned_squad_returns(season):
    season.picks(1, SQUAD)
    season.picks(2, NEW, chip="freehit")
    season.picks(3, swap(SQUAD, 9, MID_OTHER), transfers=1)
    free_hit, after = season.build(3).made
    assert (free_hit.chip, free_hit.window, free_hit.rounds) == ("freehit", 1, (2,))
    assert (after.out, [b.id for b in after.buys]) == ((9,), [MID_OTHER])


def test_a_wildcard_is_labelled_and_a_captain_chip_is_not(season):
    season.picks(1, SQUAD)
    season.picks(2, NEW, chip="wildcard")
    season.picks(3, swap(NEW, 9, MID_OTHER), chip="3xc", transfers=1)
    assert [m.chip for m in season.build(3).made] == ["wildcard", None]


# ------------------------------------------------------ missing inputs


def test_a_missing_event_is_a_warning_and_the_next_week_still_reads(season):
    season.picks(1, SQUAD)
    season.picks(3, NEW, transfers=1)
    season.picks(4, swap(NEW, 9, MID_OTHER), transfers=1)
    assert [m.gw for m in season.build(4).made] == [4]
    assert "gw2: no squad on record" in season.warned
    assert "gw3: no squad on record" in season.warned


def test_a_missing_picks_snapshot_falls_back_to_final_md(season):
    season.final(1, SQUAD)
    season.picks(2, NEW, transfers=1)
    assert [m.gw for m in season.build(2).made] == [2]
    assert "event 1: no picks snapshot — squad read from final.md" in season.warned


def test_a_final_md_squad_that_disagrees_with_fpls_count_is_not_used(season):
    season.final(1, SQUAD)
    season.picks(2, NEW, transfers=2)
    assert season.build(2).made == ()
    assert "FPL counts 2 transfers" in season.warned


def plan(out, into):
    return json.dumps({"transfers": [{"out": {"id": out}, "in": {"id": into}}]})


def test_the_squad_before_can_be_worked_out_from_the_plan(season):
    season.picks(2, NEW, transfers=1)
    season.file(2, "plan.json", plan(MID_OWNED, MID_NEW))
    assert season.build(2).made[0].out == (MID_OWNED,)
    assert "worked out from plan.json" in season.warned


def test_a_plan_that_was_not_carried_out_is_not_undone(season):
    season.picks(2, SQUAD, transfers=0)
    season.file(2, "plan.json", plan(MID_OWNED, MID_NEW))
    assert season.build(2).made == ()


def test_a_missing_live_snapshot_shortens_the_window_with_a_warning(season):
    season.picks(1, SQUAD)
    season.picks(2, NEW, transfers=1)
    for event in (3, 4):
        season.picks(event, NEW)
    season.store.path(4, "event-live-e3").unlink()
    assert season.build(4).made[0].rounds == (2, 4)
    assert "round 3: no final event-live-e3" in season.warned


@pytest.mark.parametrize("text", ["{not json", '{"elements": [{"id": 1}]}'])
def test_a_corrupt_live_snapshot_is_a_warning(season, text):
    season.picks(1, SQUAD)
    season.picks(2, NEW, transfers=1)
    for event in (3, 4):
        season.picks(event, NEW)
    season.store.path(4, "event-live-e3").write_text(text, encoding="utf-8")
    assert season.build(4).made[0].rounds == (2, 4)
    assert "round 3: event-live-e3 under gw4 is unreadable" in season.warned


def test_missing_predictions_leave_the_points_and_drop_the_prediction(season):
    season.missing_predictions = {2}
    season.picks(1, SQUAD)
    season.picks(2, NEW, transfers=1)
    (move,) = season.build(2).made
    assert (move.realised, move.predicted, move.buys[0].likely.n) == (7, None, 0)
    assert "gw2: no predictions on record" in season.warned


def test_a_missing_bootstrap_leaves_the_week_out(season):
    season.picks(1, SQUAD)
    season.picks(2, NEW, transfers=1)
    season.store.path(2, "bootstrap").unlink()
    assert season.build(2).made == ()
    assert "gw2: left out of the transfers block" in season.warned


# ------------------------------------------------------ moves not made


def test_recorded_moves_leave_out_what_was_bought_and_what_gained_nothing(season):
    season.picks(1, SQUAD)
    season.picks(2, NEW, transfers=1)
    season.file(2, "squad-proposal.md", LIST)
    (weighed,) = season.build(2).weighed
    assert weighed.source == "recorded"
    (move,) = weighed.moves
    assert (move.rank, move.out, move.buy.id, move.gain) == (2, 9, MID_OTHER, 1.1)
    assert (move.realised, move.buy.budget) == (0, 65)


def test_a_recorded_name_that_cannot_be_matched_is_skipped_with_a_warning(season):
    season.picks(1, SQUAD)
    season.picks(2, SQUAD)
    season.file(2, "squad-proposal.md", LIST.replace("P9 → P106", "P9 → Nobody"))
    assert [m.buy.id for m in season.build(2).weighed[0].moves] == [MID_NEW]
    assert "P9 → Nobody" in season.warned


def test_without_a_recorded_list_the_moves_are_recomputed_and_say_so(season):
    season.final(1, SQUAD)
    season.picks(1, SQUAD)
    season.picks(2, SQUAD)
    season.file(2, "squad-proposal.md", "prose only")
    (weighed,) = season.build(2).weighed
    assert weighed.source == "recomputed"
    assert {m.buy.id for m in weighed.moves} == {MID_NEW}
    assert all(m.gain > 0 for m in weighed.moves)


def test_a_wildcard_week_weighs_no_single_moves(season):
    season.picks(1, SQUAD)
    season.picks(2, NEW, chip="wildcard")
    season.file(2, "squad-proposal.md", LIST)
    assert season.build(2).weighed == ()
