"""The chip window verdict: play now, hold for a double, hold without one, the
expiring weeks, and one chip per gameweek — on made-up weekly readings."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import pytest

from fpl.chip_window import (
    DOUBLE_PREMIUM,
    FAR_SHRINK,
    LATER_LEAD,
    WITHOUT_FREE_HIT,
    ChipWeek,
    ChipWindow,
    ChipWindowView,
    MatchDrift,
    Reading,
    window_verdicts,
)
from fpl.chips import ChipRow, ChipTable, expiry_verdict
from fpl.models import Chip

CAPTAIN = 13
NAMES = {CAPTAIN: "Striker", 7: "Benchman"}
BASE = {"3xc": (6.0, 5.5), "bboost": (15.0, 14.0)}
GATE = {"3xc": 9.0, "bboost": 18.0}


def window(chip, gw, *, start=20, stop=38, double=None, change=None) -> ChipWindow:
    """Level weeks, but for `double` (weeks with a second match for the chip)
    and `change` (ordinary weeks), both {gw: (blend, prior)}. Those are the
    judged readings; a far week's raw ones are 50 higher, on another captain."""
    double, change = double or {}, change or {}
    rows = []
    for week in range(max(start, gw), stop + 1):
        blend, prior = double.get(week) or change.get(week) or BASE[chip]
        captain = CAPTAIN if chip == "3xc" else None
        far = week > gw + 5
        raw = 50.0 if far else 0.0
        rows.append(ChipWeek(week, far, blend + raw, prior + raw, 7 if far and captain else captain,
                             Reading(blend, prior, captain),
                             double=week in double, ordinary=week not in double))
    return ChipWindow(Chip(name=chip, start_event=start, stop_event=stop), start <= gw,
                      tuple(rows))


def view(gw, *windows, **fields) -> ChipWindowView:
    return ChipWindowView(gw, min(gw + 5, 38), windows, names=NAMES, **fields)


def verdict(gw, chip="3xc", **kwargs):
    [found] = window_verdicts(view(gw, window(chip, gw, **kwargs)))
    return found


def free_hit(gw, rows, *, start=20, stop=38) -> ChipTable:
    chip = Chip(name="freehit", start_event=start, stop_event=stop)
    chip_rows = tuple(ChipRow(week, *reading) for week, reading in rows.items())
    return ChipTable(chip, chip_rows, expiry_verdict(chip, chip_rows, gw=gw, horizon_end=gw + 5))


def test_the_settings_are_the_decided_ones():
    assert (FAR_SHRINK, DOUBLE_PREMIUM, LATER_LEAD) == (0.75, 3.0, {"3xc": 1.0, "bboost": 2.0})


# ----------------------------------------------------- no double worth it


@pytest.mark.parametrize("chip", ["3xc", "bboost"])
def test_without_a_double_it_holds_however_good_a_single_match_week_is(chip):
    found = verdict(20, chip, change={20: (40.0, 40.0)})
    assert (found.action, found.reason, found.week) == ("hold", "no_double", None)
    assert found.text.startswith("hold — no double worth it (none listed")


def test_the_hold_line_gives_the_gate_this_week_the_best_single_and_the_expiring_week():
    found = verdict(20, change={32: (7.5, 6.8), 35: (7.0, 6.4)})
    assert (found.gate.blend, found.gate.prior) == (9.0, 6.8)
    for part in ("gate +9.000 / +6.800", "this week GW20 captain Striker +6.000 / +5.500",
                 "best single-match week GW32 captain Striker +7.5 / +6.8 (far: advice only)",
                 "expiring rule from GW33", "fallback GW35 (provisional)"):
        assert part in found.text
    assert (found.best_single.gw, found.fallback, found.expiring_from) == (32, 35, 33)


def test_a_near_best_single_week_is_not_marked_as_advice():
    assert "advice only" not in verdict(20, change={22: (7.0, 6.0)}).text


def test_a_double_below_the_gate_holds_and_shows_both_figures():
    found = verdict(20, double={24: (8.9, 9.0)})
    assert (found.action, found.reason) == ("hold", "below_gate")
    assert "listed but below the gate: GW24 captain Striker +8.900 / +9.000" in found.text


def test_far_weeks_count_at_their_judged_readings_only():
    # Every far raw reading here is 50 higher than the judged one.
    far_double = verdict(20, double={30: (8.9, 20.0)}, change={22: (7.0, 6.0)})
    assert far_double.reason == "below_gate"
    assert (far_double.gate.median, far_double.gate.blend, far_double.gate.prior) == (6.0, 9.0, 6.0)
    assert far_double.best_single.gw == 22
    prior_short = verdict(20, double={30: (12.0, 5.4)})
    assert prior_short.reason == "below_gate"


def test_a_double_exactly_at_the_gate_qualifies():
    assert verdict(20, double={24: (9.0, 5.5)}).week == 24


def test_a_double_whose_prior_only_is_below_the_best_ordinary_week_does_not_qualify():
    kwargs = {"change": {30: (6.0, 7.0)}}
    assert verdict(20, double={20: (12.0, 6.99)}, **kwargs).reason == "below_gate"
    assert verdict(20, double={20: (12.0, 7.0)}, **kwargs).action == "play"


def test_the_gate_reads_ordinary_weeks_only_and_their_median():
    # One freak ordinary week moves neither the median nor the gate.
    found = verdict(20, double={24: (30.0, 30.0)}, change={26: (20.0, 5.0)})
    assert (found.gate.median, found.gate.blend, found.gate.prior) == (6.0, 9.0, 5.5)


def test_with_no_ordinary_week_it_holds():
    found = verdict(30, double={w: (30.0, 30.0) for w in range(30, 39)})
    assert (found.action, found.reason, found.gate) == ("hold", "no_ordinary_week", None)


def test_a_bench_boost_names_its_doubtful_bench():
    boost = window("bboost", 20)
    [found] = window_verdicts(view(20, boost, dead_bench=((7, 0.4),)))
    assert "start chance below 0.5 on this week's bench: Benchman 0.40" in found.text
    [triple] = window_verdicts(view(20, window("3xc", 20), dead_bench=((7, 0.4),)))
    assert "Benchman" not in triple.text


# ------------------------------------------------------ a qualifying double


@pytest.mark.parametrize("chip", ["3xc", "bboost"])
def test_a_qualifying_double_now_is_played_and_a_later_one_waited_for(chip):
    double = (GATE[chip] + 1, 20.0)
    now = verdict(20, chip, double={20: double})
    assert (now.action, now.week) == ("play", 20) and now.text.startswith("play now (GW20 ")
    later = verdict(20, chip, double={30: double})
    assert (later.action, later.week) == ("hold", 30)
    assert later.text.startswith("hold for GW30 (")


@pytest.mark.parametrize("chip, lead, week", [
    ("3xc", 0.9, 20), ("3xc", 1.0, 20), ("3xc", 1.1, 30),
    ("bboost", 1.1, 20), ("bboost", 2.0, 20), ("bboost", 2.1, 30)])
def test_a_later_double_is_waited_for_only_past_its_lead(chip, lead, week):
    base = GATE[chip] + 1
    found = verdict(20, chip, double={20: (base, 20.0), 30: (base + lead, 20.0)})
    assert found.week == week
    assert found.action == ("play" if week == 20 else "hold")


def test_a_better_later_double_inside_the_lead_does_not_move_an_uncontested_chip():
    found = both(20, {}, {"double": {20: (21.0, 18.0), 24: (22.5, 18.0)}})
    assert (found["bboost"].action, found["bboost"].week) == ("play", 20)


def test_a_window_not_open_yet_never_says_play_now():
    double = {21: (12.0, 11.0)}
    found = verdict(19, start=21, stop=30, double=double)
    assert (found.action, found.week) == ("hold", 21)
    assert found.text.startswith("opens GW21: hold for GW21 (")
    assert verdict(19, start=21, stop=30).text.startswith("opens GW21: hold — no double")


def test_a_middle_window_expires_by_its_own_end():
    assert verdict(24, start=21, stop=30).expiring_from == 25
    assert not verdict(24, start=21, stop=30).expiring
    assert verdict(25, start=21, stop=30).expiring


# ------------------------------------------------------------- expiring


@pytest.mark.parametrize("chip", ["3xc", "bboost"])
def test_an_expiring_chip_follows_the_expiring_rule_without_a_double(chip):
    blend, prior = BASE[chip]
    now = verdict(33, chip, change={33: (blend + 1, prior)})
    assert (now.action, now.week, now.expiring) == ("play", 33, True)
    assert now.text == f"expiring, play now (GW33 {blend + 1:+.3f} / {prior:+.3f})"
    later = verdict(33, chip, change={36: (blend + 1, prior)})
    assert (later.action, later.week) == ("hold", 36)
    assert later.text == f"expiring, hold — best week GW36 {blend + 1:+.3f} / {prior:+.3f}"


def test_in_the_last_gameweek_it_is_played_or_lost():
    assert verdict(38).action == "play"
    lost = verdict(38, change={38: (6.0, -0.1)})
    assert (lost.action, lost.week) == ("hold", None)
    assert "expires unused" in lost.text


def test_a_window_listed_past_the_season_expires_in_its_last_six_weeks():
    late = window("3xc", 33)
    late = replace(late, chip=late.chip.model_copy(update={"stop_event": 45}))
    [found] = window_verdicts(view(33, late))
    assert found.expiring and found.action == "play"


def test_an_expiring_window_not_open_yet_waits_for_it_to_open():
    found = verdict(18, start=20, stop=22, change={20: (9.0, 9.0)})
    assert (found.action, found.week) == ("hold", 20)
    assert found.text.startswith("opens GW20: expiring, hold — best week GW20 ")


# ------------------------------------------------ one chip per gameweek


def both(gw, triple, boost, free=None):
    found = window_verdicts(view(gw, window("3xc", gw, **triple), window("bboost", gw, **boost)),
                            free)
    assert sum(v.action == "play" for v in found) <= 1
    weeks = [v.week for v in found if v.week is not None]
    assert len(weeks) == len(set(weeks))
    return {v.chip: v for v in found}


def test_in_one_shared_double_the_chip_that_loses_more_by_moving_keeps_it():
    # Bench Boost reads more, but the Triple Captain falls further without it.
    found = both(20, {"double": {20: (13.0, 12.0)}}, {"double": {20: (19.0, 18.0)}})
    assert found["3xc"].action == "play"
    assert (found["bboost"].action, found["bboost"].week) == ("hold", None)
    assert found["bboost"].given_up == ((20, "3xc"),)
    assert ("GW20 goes to 3xc: moving costs it 7.0, this chip 4.0" in found["bboost"].text)


def test_a_bench_boost_that_loses_more_keeps_the_double():
    found = both(20, {"double": {20: (10.0, 12.0)}}, {"double": {20: (30.0, 28.0)}})
    assert found["bboost"].action == "play" and found["3xc"].week is None


def test_the_loser_takes_its_next_qualifying_double():
    found = both(20, {"double": {20: (13.0, 12.0)}},
                 {"double": {20: (22.0, 18.0), 27: (19.0, 18.0)}})
    assert (found["3xc"].week, found["bboost"].week) == (20, 27)
    assert found["bboost"].text.startswith("hold for GW27")


def test_the_loser_takes_a_double_left_to_it_over_a_better_ordinary_week():
    # Its fallback, GW35, reads more than GW27; the rule still wants a double.
    found = both(20, {"double": {20: (19.0, 12.0)}},
                 {"double": {20: (22.0, 21.0), 27: (19.0, 21.0)}, "change": {35: (21.0, 20.0)}})
    assert (found["3xc"].week, found["bboost"].week) == (20, 27)
    assert found["bboost"].fallback is None


def test_a_chip_that_loses_its_only_double_is_not_told_the_other_weeks_read_low():
    # GW35 reads above the gate of 18, but it is no double.
    found = both(20, {"double": {20: (19.0, 12.0)}},
                 {"double": {20: (22.0, 21.0)}, "change": {35: (21.0, 20.0)}})
    assert (found["bboost"].reason, found["bboost"].fallback) == ("week_taken", 35)
    assert "(no other double passes the gate)" in found["bboost"].text


def test_moving_to_a_double_that_reads_more_costs_nothing_and_gains_nothing():
    # Both have a slightly better later double, so neither loses: a tie.
    found = both(20, {"double": {20: (13.0, 12.0), 24: (13.9, 12.0)}},
                 {"double": {20: (21.0, 18.0), 27: (21.5, 18.0)}})
    assert (found["3xc"].week, found["bboost"].week) == (20, 27)
    assert "moving costs it 0.0, this chip 0.0" in found["bboost"].text


def test_the_cost_of_moving_is_counted_from_the_fallback_not_from_the_double_itself():
    # The shared double lies in the last six weeks, where the fallback is found.
    found = both(20, {"double": {35: (10.0, 12.0)}}, {"double": {35: (30.0, 28.0)}})
    assert (found["bboost"].week, found["3xc"].week) == (35, None)
    assert "GW35 goes to bboost: moving costs it 15.0, this chip 4.0" in found["3xc"].text


def test_a_tie_goes_to_the_triple_captain():
    found = both(20, {"double": {20: (12.0, 12.0)}}, {"double": {20: (21.0, 18.0)}})
    assert found["3xc"].action == "play" and found["bboost"].week is None


def test_two_expiring_chips_take_different_weeks():
    found = both(37, {"change": {37: (8.0, 7.0)}}, {"change": {37: (16.0, 15.0)}})
    assert (found["3xc"].week, found["bboost"].week) == (37, 38)
    assert found["bboost"].text.startswith("expiring, hold — best week GW38")


def test_three_expiring_chips_take_three_weeks_at_the_least_total_loss():
    free = free_hit(36, {36: (9.0, 5.0), 37: (3.0, 2.0), 38: (2.0, 1.0)})
    found = both(36, {"change": {36: (8.0, 7.0)}}, {"change": {36: (16.0, 15.0)}}, free)
    assert found["freehit"].action == "play"
    assert {found["3xc"].week, found["bboost"].week} == {37, 38}


def test_three_chips_clashing_are_told_the_totals_the_choice_rests_on():
    # Alone, the Triple Captain would lose more by moving (4) than the free
    # hit (1); but the free hit's other good week, GW37, is the Bench Boost's.
    free = free_hit(36, {36: (9.0, 5.0), 37: (8.0, 5.0), 38: (1.0, 1.0)})
    found = both(36, {"change": {36: (10.0, 9.0)}}, {"change": {37: (24.0, 20.0)}}, free)
    assert [found[c].week for c in ("3xc", "bboost", "freehit")] == [38, 37, 36]
    assert ("GW36 goes to freehit: the weeks of all three chips are chosen for the least total "
            "loss, 4.0 EP, against 8.0 with this chip in GW36" in found["3xc"].text)
    assert "moving costs it" not in found["3xc"].text


def test_in_the_last_gameweek_only_one_of_three_chips_is_played():
    found = both(38, {}, {}, free_hit(38, {38: (9.0, 5.0)}))
    assert [v.chip for v in found.values() if v.action == "play"] == ["bboost"]
    for chip in ("3xc", "freehit"):
        assert found[chip].week is None
        assert "no week left" in found[chip].text and "GW38 goes to bboost" in found[chip].text


def test_a_free_hit_that_is_not_expiring_takes_no_part():
    found = both(20, {}, {}, free_hit(20, {20: (9.0, 5.0)}))
    assert set(found) == {"3xc", "bboost"}


def test_two_held_chips_get_different_fallback_weeks():
    found = both(20, {"change": {35: (7.0, 6.0)}}, {"change": {35: (16.0, 15.0)}})
    assert (found["3xc"].fallback, found["bboost"].fallback) == (35, 33)


def test_a_fallback_avoids_the_other_chips_double():
    found = both(20, {"double": {35: (13.0, 12.0)}}, {"change": {35: (17.0, 15.0)}})
    assert found["3xc"].week == 35 and found["bboost"].fallback not in (None, 35)


# ---------------------------------------------------- what cannot be judged


def test_a_fixture_difference_gives_no_verdict_for_either_chip():
    base = view(20, window("3xc", 20, double={20: (13.0, 12.0)}), window("bboost", 20))
    found = window_verdicts(replace(base, drift=(MatchDrift("AAA v BBB", 22, None),)))
    assert [v.action for v in found] == ["none", "none"]
    assert {v.text for v in found} == {
        "no verdict — fixtures.json differs from the fixture list; "
        "rerun fpl fixtures-rate and fpl ep"}


def test_unread_weeks_give_no_verdict_unless_the_chip_is_expiring():
    long = window("3xc", 20, double={20: (13.0, 12.0)})
    short = replace(long, rows=long.rows[:6])
    [found] = window_verdicts(view(20, short, gaps=("GW26–38 not scored: no fixture list",)))
    assert (found.action, found.reason) == ("none", "weeks_not_scored")
    assert found.text == "no verdict — GW26–38 not scored"


def test_an_undated_match_changes_no_verdict():
    base = view(20, window("3xc", 20), window("bboost", 20))
    assert window_verdicts(replace(base, unscheduled=("AAA v BBB",))) == window_verdicts(base)


# ------------------------------------------------ what the agents are told

ROOT = Path(__file__).resolve().parent.parent


@pytest.mark.parametrize("found", [
    verdict(20, double={20: (13.0, 12.0)}), verdict(20, double={24: (13.0, 12.0)}),
    verdict(20), verdict(33, change={33: (7.0, 6.0)}), verdict(33, change={36: (7.0, 6.0)}),
    verdict(38, change={38: (6.0, -0.1)})], ids=lambda v: v.text[:25])
def test_the_optimizer_spec_has_a_row_for_every_verdict(found):
    spec = (ROOT / "agents" / "squad-optimizer.md").read_text(encoding="utf-8")
    heads = ("play now", "hold for GW", "hold — no double worth it", "expiring, play now",
             "expiring, hold — best week GW", "expiring, no week")
    head = next(h for h in heads if found.text.startswith(h))
    assert f"`{head}" in spec


@pytest.mark.parametrize("name", ["squad-optimizer.md", "red-team-reviewer.md"])
def test_the_specs_quote_the_label_of_the_verdicts_without_the_free_hit(name):
    spec = " ".join((ROOT / "agents" / name).read_text(encoding="utf-8").split())
    assert f"`{WITHOUT_FREE_HIT}, <name>:`" in spec


def test_the_model_doc_states_the_settings_the_code_uses():
    doc = " ".join((ROOT / "docs" / "ep-model.md").read_text(encoding="utf-8").split())
    assert f"`flat + {FAR_SHRINK} × (raw − flat)` (`FAR_SHRINK`)" in doc
    assert f"plus {DOUBLE_PREMIUM} (`DOUBLE_PREMIUM`)" in doc
    assert (f"{LATER_LEAD['3xc']} for Triple Captain, {LATER_LEAD['bboost']} for Bench Boost"
            in doc)
