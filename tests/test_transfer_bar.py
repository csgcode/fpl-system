"""The per-move free-transfer bar: the base, the conditions that lower or
raise it, and their evidence — over synthetic rows and match data (no
real-player data)."""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import ClassVar

import pytest

from fpl.models import MatchRecord, Position
from fpl.objective import Move, Row
from fpl.season_store import History, sync
from fpl.transfer_bar import (
    BASE_BAR,
    DEFAULT_BAR,
    BarConfig,
    BoughtClubForm,
    BoughtForm,
    BoughtPointsForm,
    ClubMatch,
    Form,
    FtHeld,
    MoveFacts,
    Reading,
    SoldClubForm,
    SoldOwnForm,
    SoldPointsForm,
    TransferBar,
    ledger_errors,
    load_form,
    player_readings,
)
from tests.test_persistence import _reports
from tests.test_season_store import Season

G, D, M, F = Position.GKP, Position.DEF, Position.MID, Position.FWD
GW = 12
OUT, IN = 1, 2
OUT_CLUB, IN_CLUB = 10, 20


def player(pid, position=M, *, club=None, xgi90=0.5, dc90=8.0) -> Row:
    return Row(id=pid, name=f"P{pid}", position=position, club=club or pid * 10, price=50,
               status="a", ep_gw=(3.0,) * 6, p_start0=1.0, uncertainty="LOW",
               defcon_share=0.0, xgi90=xgi90, dc90=dc90)


def match(rnd, *, minutes=90, xg=0.0, xa=0.0, dc=0.0) -> MatchRecord:
    return MatchRecord(fixture=rnd, round=rnd, minutes=minutes, total_points=2, goals_scored=0,
                       assists=0, expected_goals=xg, expected_assists=xa,
                       defensive_contribution=dc)


def rounds_of(*per_round, **kw):
    """One match per round GW-len … GW-1."""
    first = GW - len(per_round)
    return [match(first + i, **{**kw, **stats}) for i, stats in enumerate(per_round)]


def club_games(club, *diffs):
    """One home match per round GW-len … GW-1 with xG for − against = diff."""
    first = GW - len(diffs)
    return [ClubMatch(round=first + i, home=club, away=99, xg_home=1.0 + diff, xg_away=1.0)
            for i, diff in enumerate(diffs)]


def ledgers(pid, *errors):
    """Calibration-ledger errors for rounds GW-len … GW-1."""
    first = GW - len(errors)
    return {first + i: {pid: error} for i, error in enumerate(errors)}


def form(players=None, clubs=None, errors=None) -> Form:
    return Form(GW, players or {}, clubs, club_names={OUT_CLUB: "OUT", IN_CLUB: "INN"},
                errors=errors or {})


def view(out=None, into=None):
    return {OUT: out or player(OUT, club=OUT_CLUB), IN: into or player(IN, club=IN_CLUB)}


def bar_of(config=DEFAULT_BAR, data=None, *, free=1, out=None, into=None):
    return TransferBar(config, data).of(Move(OUT, IN), view(out, into), free)


def only(*conditions) -> BarConfig:
    return BarConfig(conditions=conditions)


def adjusted(condition, adjustment=-0.3):
    return replace(condition, adjustment=adjustment)


# ------------------------------------------------------------------ base


def test_with_no_condition_holding_the_bar_is_the_base():
    bar = bar_of(data=form(clubs=[]))
    assert (bar.value, bar.held) == (BASE_BAR, ())
    assert BASE_BAR == 1.5


def test_the_defaults_track_every_condition_without_moving_the_bar():
    by_code = {c.code: c for c in DEFAULT_BAR.conditions}
    assert set(by_code) == {"ft_held", "sold_own_form", "sold_club_form", "sold_points_form",
                            "bought_form", "bought_club_form", "bought_points_form"}
    assert by_code["ft_held"].minimum == 3
    assert all(c.adjustment == 0.0 for c in by_code.values())
    club = by_code["sold_club_form"]
    assert (club.rounds, club.threshold) == (3, -0.5)
    own = by_code["sold_own_form"]
    assert (own.rounds, own.ratio) == (3, 0.6)
    assert by_code["bought_form"].ratio == 1.5
    assert by_code["bought_club_form"].threshold == 0.5
    assert (by_code["sold_points_form"].threshold,
            by_code["bought_points_form"].threshold) == (-1.0, 1.0)


# --------------------------------------------------------------- ft_held


def test_three_or_more_free_transfers_held_are_listed_and_move_the_bar_by_its_adjustment():
    bar = bar_of(free=3)
    assert (bar.value, bar.codes) == (BASE_BAR, ("ft_held",))
    assert bar.held[0].evidence == "3 free transfers held (≥ 3)"
    assert bar_of(free=2).codes == ()
    assert bar_of(only(adjusted(FtHeld(), -0.25)), free=3).value == 1.25


def test_the_deadline_reading_names_the_conditions_that_hold_for_every_move():
    assert [h.code for h in TransferBar().deadline(3)] == ["ft_held"]
    assert TransferBar().deadline(2) == ()


# ------------------------------------------------------- tracked conditions


def test_a_tracked_condition_that_holds_is_listed_without_moving_the_bar():
    bar = bar_of(data=form(clubs=club_games(OUT_CLUB, -1.0, -1.0, -1.0)))
    assert (bar.value, bar.codes) == (BASE_BAR, ("sold_club_form",))
    assert bar.text() == "1.5 (sold_club_form 0.0)"


def test_held_adjustments_add_up():
    config = only(adjusted(FtHeld(), -0.25), adjusted(SoldClubForm(), -0.5))
    bar = bar_of(config, form(clubs=club_games(OUT_CLUB, -1.0, -1.0, -1.0)), free=4)
    assert bar.value == pytest.approx(0.75)
    assert bar.text() == "0.75 (ft_held −0.25, sold_club_form −0.5)"


def test_a_condition_that_cannot_be_read_is_listed_as_not_available():
    bar = bar_of(data=form(clubs=None))
    assert "sold_club_form" in dict(bar.unread)
    assert "season store" in dict(bar.unread)["sold_club_form"]
    assert "sold_club_form" in bar.unread_text()
    assert set(dict(bar_of(data=None).unread)) == {
        c.code for c in DEFAULT_BAR.conditions if c.reads}


# ------------------------------------------------------- sold club form


SOLD_CLUB = only(adjusted(SoldClubForm()))


def test_a_sold_players_club_at_or_below_the_xg_difference_holds():
    bar = bar_of(SOLD_CLUB, form(clubs=club_games(OUT_CLUB, -0.4, -0.5, -0.6)))
    assert (bar.value, bar.codes) == (pytest.approx(1.2), ("sold_club_form",))
    assert "OUT" in bar.held[0].evidence and "-0.50" in bar.held[0].evidence


def test_a_sold_players_club_above_the_threshold_does_not_hold():
    bar = bar_of(SOLD_CLUB, form(clubs=club_games(OUT_CLUB, -0.4, -0.5, -0.5)))
    assert (bar.value, bar.held, bar.unread) == (BASE_BAR, (), ())


def test_the_club_window_is_the_last_three_completed_rounds_per_match():
    # Round GW-4 is outside the window; GW-1 is a double (two matches).
    clubs = club_games(OUT_CLUB, -3.0, 0.0, -1.0, -1.0) + [
        ClubMatch(round=GW - 1, home=98, away=OUT_CLUB, xg_home=1.0, xg_away=2.0)]
    reading = form(clubs=clubs).club(OUT_CLUB, 3)
    assert (reading.matches, reading.first, reading.last) == (4, GW - 3, GW - 1)
    assert reading.diff == pytest.approx((0.0 - 1.0 - 1.0 + 1.0) / 4)


# -------------------------------------------------------- sold own form


SOLD_OWN = only(adjusted(SoldOwnForm()))


def test_a_sold_attacker_below_point_six_of_his_model_rate_holds():
    # 3 × 90 minutes, xG+xA 0.2 a match → 0.2/90 against a model 0.5: ratio 0.4.
    bar = bar_of(SOLD_OWN, form({OUT: rounds_of(*[{}] * 3, xg=0.1, xa=0.1)}))
    assert (bar.value, bar.codes) == (pytest.approx(1.2), ("sold_own_form",))
    assert all(s in bar.held[0].evidence for s in ("P1", "0.20", "0.50", "0.40"))


def test_a_sold_defender_is_read_on_defcon_per_90():
    out = player(OUT, D, xgi90=0.5, dc90=10.0)
    low = form({OUT: rounds_of(*[{}] * 3, dc=5.0)})
    high = form({OUT: rounds_of(*[{}] * 3, dc=7.0)})
    assert bar_of(SOLD_OWN, low, out=out).codes == ("sold_own_form",)
    assert bar_of(SOLD_OWN, high, out=out).codes == ()


def test_a_goalkeeper_is_never_flagged_on_form():
    out = player(OUT, G, xgi90=0.0, dc90=0.0)
    bar = bar_of(SOLD_OWN, form({OUT: rounds_of(*[{}] * 3)}), out=out)
    assert (bar.held, bar.unread) == ((), ())


def test_form_needs_45_minutes_a_round_in_the_window():
    short = form({OUT: rounds_of({"minutes": 90}, {"minutes": 44}, {"minutes": 0})})
    assert dict(bar_of(SOLD_OWN, short).unread)["sold_own_form"].endswith("below 135")
    enough = form({OUT: rounds_of({"minutes": 90}, {"minutes": 45}, {"minutes": 0})})
    assert bar_of(SOLD_OWN, enough).codes == ("sold_own_form",)


def test_form_reads_only_the_window_rounds():
    data = form({OUT: [match(GW - 4, xg=5.0)] + rounds_of(*[{}] * 3)})
    assert bar_of(SOLD_OWN, data).codes == ("sold_own_form",)


# ---------------------------------------------------------- bought form


def test_a_bought_player_at_or_above_one_and_a_half_times_his_rate_holds():
    config = only(adjusted(BoughtForm(), -0.2))
    hot = form({IN: rounds_of(*[{}] * 3, xg=0.5, xa=0.25)})   # 0.75 v 0.5: ratio 1.5
    cold = form({IN: rounds_of(*[{}] * 3, xg=0.5, xa=0.24)})
    bar = bar_of(config, hot)
    assert (bar.value, bar.codes) == (pytest.approx(1.3), ("bought_form",))
    assert "P2" in bar.held[0].evidence
    assert bar_of(config, cold).codes == ()


def test_a_bought_players_club_at_or_above_the_xg_difference_holds():
    config = only(adjusted(BoughtClubForm(), 0.4))
    bar = bar_of(config, form(clubs=club_games(IN_CLUB, 0.5, 0.5, 0.5)))
    assert (bar.value, bar.codes) == (pytest.approx(1.9), ("bought_club_form",))
    assert "INN" in bar.held[0].evidence


# ---------------------------------------------------------- points form


def test_a_sold_player_a_point_a_round_below_his_ep_holds():
    config = only(adjusted(SoldPointsForm()))
    bar = bar_of(config, form(errors=ledgers(OUT, -2.0, -1.0, 0.0)))
    assert bar.codes == ("sold_points_form",)
    assert "-1.00" in bar.held[0].evidence
    assert bar_of(config, form(errors=ledgers(OUT, -2.0, -1.0, 0.1))).codes == ()


def test_a_bought_player_a_point_a_round_above_his_ep_holds():
    config = only(adjusted(BoughtPointsForm(), 0.5))
    bar = bar_of(config, form(errors=ledgers(IN, 3.0, 0.0, 0.0)))
    assert (bar.value, bar.codes) == (2.0, ("bought_points_form",))


def test_points_form_is_not_available_without_a_ledger_for_every_window_round():
    config = only(SoldPointsForm())
    missing_round = ledgers(OUT, -3.0, -3.0, -3.0)
    del missing_round[GW - 2]
    unread = dict(bar_of(config, form(errors=missing_round)).unread)
    assert unread["sold_points_form"] == f"P1: no calibration ledger for GW{GW - 2}"
    unpredicted = {**ledgers(OUT, -3.0, -3.0, -3.0), GW - 1: {}}
    unread = dict(bar_of(config, form(errors=unpredicted)).unread)
    assert unread["sold_points_form"] == f"P1: no GW{GW - 1} prediction"


# ----------------------------------------------------------- extensions


@dataclass(frozen=True)
class CheapBuy:
    """A condition added the way a new study finding would be: a setting
    plus its reading."""

    code: ClassVar[str] = "cheap_buy"
    reads: ClassVar[str] = ""
    scope: ClassVar[str] = "move"
    adjustment: float = 1.0

    def reading(self, facts: MoveFacts) -> Reading:
        price = facts.into.price
        return Reading(price < 60, f"{facts.into.name} costs {price}")


def test_a_new_condition_needs_only_its_setting_and_reading():
    config = replace(DEFAULT_BAR, conditions=(*DEFAULT_BAR.conditions, CheapBuy()))
    bar = bar_of(config, form(clubs=[]))
    assert (bar.value, bar.codes) == (2.5, ("cheap_buy",))
    assert bar.held[0].evidence == "P2 costs 50"


def test_the_description_names_each_conditions_adjustment():
    text = DEFAULT_BAR.describe()
    assert text.startswith("base 1.5; conditions: ft_held 0.0 (tracked), "
                           "sold_own_form 0.0 (tracked)")


# ---------------------------------------------------------------- store


def test_load_form_reads_players_and_clubs_from_the_season_store(tmp_path):
    raw, db = tmp_path / "raw", tmp_path / "store" / "season.sqlite"
    Season().write(raw)
    sync(raw, db)
    data = load_form(History("store", raw, db), 3, [1, 2], retro_root=tmp_path / "retro")
    reading = data.player(1, 3)
    assert (reading.rounds, reading.minutes) == (2, 180)
    assert reading.xgi == pytest.approx(0.81)
    club = data.club(1, 3)
    assert (club.matches, club.diff) == (2, pytest.approx(0.405))
    assert data.club_names[1] == "C1"


def test_load_form_from_summaries_reads_players_but_no_clubs(tmp_path):
    raw = tmp_path / "raw"
    Season().write(raw)
    data = load_form(History("summaries", raw), 3, [1], retro_root=tmp_path / "retro")
    assert data.player(1, 3).minutes == 180
    assert data.club(1, 3) is None and not data.clubs_read


def test_ledger_errors_read_each_rounds_actual_minus_predicted(tmp_path):
    retro = tmp_path / "retro"
    retro.mkdir()
    for report in _reports({7: {1: -2.5, 2: 1.0, 3: 9.0}}, rounds=range(1, 4)):
        (retro / f"gw{report.round}-calibration.json").write_text(report.model_dump_json())
    assert ledger_errors(retro, 3) == {1: {7: -2.5}, 2: {7: 1.0}}
    assert ledger_errors(tmp_path / "none", 3) == {}


# ------------------------------------------------------- numeric values


def reading_of(condition, data, *, free=1, out=None, into=None):
    v = view(out, into)
    return condition.reading(MoveFacts(v[OUT], v[IN], free, data))


def test_each_reading_carries_the_numbers_it_was_judged_on():
    own = reading_of(SoldOwnForm(), form({OUT: rounds_of(*[{}] * 3, xg=0.1, xa=0.1)}))
    assert own.values == pytest.approx(
        {"observed": 0.2, "model": 0.5, "ratio": 0.4, "minutes": 270})
    club = reading_of(SoldClubForm(), form(clubs=club_games(OUT_CLUB, -1.0, 0.0, 0.0)))
    assert club.values == pytest.approx({"xg_diff": -1.0 / 3, "matches": 3})
    points = reading_of(BoughtPointsForm(), form(errors=ledgers(IN, 3.0, 0.0, 0.0)))
    assert points.values == pytest.approx({"error": 1.0})
    assert reading_of(FtHeld(), None, free=4).values == {"free_transfers": 4}


def test_a_reading_too_short_to_judge_still_records_its_minutes():
    short = form({OUT: rounds_of({"minutes": 90}, {"minutes": 0}, {"minutes": 0})})
    found = reading_of(SoldOwnForm(), short)
    assert (found.holds, found.values) == (None, {"minutes": 90})
    assert reading_of(SoldClubForm(), form(clubs=None)).values == {}


def test_a_players_readings_cover_every_move_condition_on_his_own_numbers():
    hot = form({IN: rounds_of(*[{}] * 3, xg=0.5, xa=0.25)},
               clubs=club_games(IN_CLUB, 0.5, 0.5, 0.5))
    found = player_readings(player(IN, club=IN_CLUB), hot)
    assert set(found) == {"sold_own_form", "sold_club_form", "sold_points_form",
                          "bought_form", "bought_club_form", "bought_points_form"}
    assert (found["bought_form"].holds, found["sold_own_form"].holds) == (True, False)
    assert (found["bought_club_form"].holds, found["sold_club_form"].holds) == (True, False)
    assert found["bought_points_form"].holds is None
