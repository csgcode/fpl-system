"""Which rounds are released to a changed model, and which candidates a look
judges on what terms: decided from the manifest and the records alone."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from fpl import gate_rules, gates
from fpl.gate_protocol import (
    Terms,
    blind_settings,
    combined_terms,
    due,
    look_for,
    open_look,
    opening,
    opening_path,
    snapshot,
    waiting_entries,
    unspent,
)
from fpl.gates import ManifestEntry
from tests.test_gates_cli import COMBINED_NEW, NEW_RECORD


def _entry(name: str = "x", **changes) -> ManifestEntry:
    return ManifestEntry(**{"name": name, "kind": "model",
                            "argv": ("--set", f"blend_k={_value(name):g}"),
                            "basis": "prior", "scored_from": 3, "fresh_from": 16, **changes})


def _value(name: str) -> float:
    """Each name's own value of one setting, so names never share settings."""
    return 1000.0 + sum(ord(c) * 7 ** i for i, c in enumerate(name)) % 9973


def _due(entries, root, look, **baseline):
    """`due` with the settings read off each entry's --set arguments."""
    settings = {entry.name: _settings(entry) for entry in entries if entry.is_candidate}
    return due(entries, root, look, settings=settings,
               baseline={"blend_k": 600.0, "blend_floor": 0.2, **baseline})


def _settings(entry: ManifestEntry) -> dict[str, float]:
    pairs = [text.split("=") for text in entry.argv[1::2]]
    return {key: float(value) for key, value in pairs}


def _look(root: Path, look: int, entries, verdicts: dict[str, str], reverted=()) -> None:
    """The records a finished look leaves."""
    root.mkdir(exist_ok=True)
    by_name = {entry.name: entry for entry in entries}
    for name, verdict in verdicts.items():
        entry = by_name[name]
        record = {**NEW_RECORD, "name": gates.look_name(name, look), "entry": name,
                  "look": look, "verdict": verdict, "kind": entry.kind, "basis": entry.basis,
                  "argv": list(entry.argv), "ship_value": _settings(entry),
                  "baseline_config": {"blend_k": 600.0, "blend_floor": 0.2}}
        gates.write_record(root, record, force=False)
    gates.write_record(root, {**COMBINED_NEW, "look": look, "entries": snapshot(entries),
                              "reverted": list(reverted)}, force=True)


def test_the_first_look_takes_rounds_3_to_18_and_nothing_else():
    assert look_for(range(3, 19), None) == 18
    for rounds in (range(3, 18), range(4, 19), range(3, 20), range(16, 19)):
        with pytest.raises(ValueError, match="look after round 18, over --rounds 3-18"):
            look_for(list(rounds), None)


def test_a_look_is_taken_once_and_the_dates_are_fixed():
    with pytest.raises(ValueError, match="look after round 18 is taken; .*round 26"):
        look_for(range(3, 19), 18)
    assert look_for(range(3, 27), 18) == 26
    with pytest.raises(ValueError, match="no more verdicts this season"):
        look_for(range(3, 35), 34)


def test_rounds_past_the_last_look_are_unspent():
    assert unspent(range(3, 19), None) == [16, 17, 18]
    assert unspent(range(3, 20), 18) == [19]
    assert unspent(range(3, 16), None) == []


def test_first_verdicts_take_their_basis_level_and_rounds(tmp_path):
    entries = [_entry("p"), _entry("g", basis="grid"),
               _entry("d", basis="developed", scored_from=16), _entry("late", fresh_from=19)]
    judged, notes = _due(entries, tmp_path, 18)
    assert [(d.entry.name, d.terms, d.attempt) for d in judged] == [
        ("p", Terms("model", 0.05, tuple(range(3, 19)), (16, 17, 18)), 1),
        ("g", Terms("model", 0.025, tuple(range(3, 19)), (16, 17, 18)), 1)]
    assert notes == ["d: waits for 8 scored rounds, has 3",
                     "late: waits for a later look (fresh from round 19)"]


def test_a_later_verdict_halves_the_level_and_is_fresh_since_the_last(tmp_path):
    entries = [_entry("p"), _entry("d", basis="developed", scored_from=16)]
    _look(tmp_path, 18, entries, {"p": "NOT SHOWN"})
    [p, d], _ = _due([*entries], tmp_path, 26)
    assert (p.attempt, p.terms) == (
        2, Terms("model", 0.025, tuple(range(3, 27)), tuple(range(19, 27))))
    assert (d.attempt, d.terms.scored_rounds, d.terms.fresh_rounds) == (
        1, tuple(range(16, 27)), tuple(range(16, 27)))


def test_what_is_shipped_is_read_from_the_model_production_runs(tmp_path):
    entries = [_entry("g", basis="grid"), _entry("won", argv=("--set", "blend_floor=0.5")),
               _entry("dropped")]
    _look(tmp_path, 18, entries, {"g": "FAIL", "won": "PASS", "dropped": "PASS"}, ["dropped"])
    _look(tmp_path, 26, entries, {"g": "FAIL", "dropped": "NOT SHOWN"})
    judged, notes = _due(entries, tmp_path, 34, blend_floor=0.5)
    assert [(d.entry.name, d.attempt, d.terms.level) for d in judged] == [("dropped", 3, 0.0125)]
    assert notes == ["g: no verdict left this season",
                     "won: already part of the model production runs"]


@pytest.mark.parametrize("old", ["kept", "retired", "gone"])
def test_a_judged_setting_gets_no_new_first_verdict_under_another_name(tmp_path, old):
    first = _entry("x")
    _look(tmp_path, 18, [first], {"x": "NOT SHOWN"})
    again = _entry("again", argv=first.argv, fresh_from=19)
    others = {"kept": [first], "gone": [],
              "retired": [ManifestEntry(name="x", kind="model", argv=first.argv, retired="r")]}
    with pytest.raises(ValueError, match="again has the settings of x"):
        _due([*others[old], again], tmp_path, 26)


@pytest.mark.parametrize("judged, again", [
    (("--set", "blend_k=300"), ("--set", "blend_k=300", "--set", "blend_floor=0.2")),
    (("--set", "blend_k=300", "--set", "blend_floor=0.2"), ("--set", "blend_k=300")),
])
def test_a_setting_the_baseline_already_has_does_not_make_a_new_candidate(tmp_path, judged, again):
    _look(tmp_path, 18, [_entry("x", argv=judged)], {"x": "NOT SHOWN"})
    with pytest.raises(ValueError, match="again has the settings of x"):
        _due([_entry("again", argv=again, fresh_from=19)], tmp_path, 26)
    with pytest.raises(ValueError, match="twin has the settings of x"):
        _due([_entry("x", argv=judged), _entry("twin", argv=again)], tmp_path / "new", 18)


def test_a_setting_judged_on_top_of_another_that_passed_is_still_taken(tmp_path):
    """Its record's baseline holds the other's value; production's does not."""
    argv = ("--set", "blend_k=300", "--set", "blend_floor=0.9")
    _look(tmp_path, 18, [_entry("x", argv=argv)], {"x": "FAIL"})
    path = tmp_path / "x-gw18.json"
    path.write_text(json.dumps({**json.loads(path.read_text()),
                                "baseline_config": {"blend_k": 600.0, "blend_floor": 0.9}}))
    with pytest.raises(ValueError, match="again has the settings of x"):
        _due([_entry("again", argv=argv, fresh_from=19)], tmp_path, 26)


def test_entries_judged_before_go_on_when_the_new_baseline_makes_them_equal(tmp_path):
    """Each keeps its own level, already halved."""
    both = _entry("both", argv=("--set", "blend_k=300", "--set", "blend_floor=0.9"))
    entries = [_entry("k", argv=("--set", "blend_k=300")), both]
    _look(tmp_path, 18, entries, {"k": "NOT SHOWN", "both": "NOT SHOWN"})
    judged, _ = _due(entries, tmp_path, 26, blend_floor=0.9)
    assert [(d.entry.name, d.terms.level) for d in judged] == [("k", 0.025), ("both", 0.025)]


def test_an_entry_is_switched_on_only_when_all_its_settings_are(tmp_path):
    entry = _entry("two", argv=("--set", "blend_k=300", "--set", "blend_floor=0.9"))
    judged, notes = _due([entry], tmp_path, 18, blend_floor=0.9)
    assert [d.entry.name for d in judged] == ["two"] and notes == []
    judged, notes = _due([entry], tmp_path, 18, blend_floor=0.9, blend_k=300.0)
    assert judged == [] and notes == ["two: already part of the model production runs"]


def test_one_look_never_judges_the_same_settings_twice(tmp_path):
    with pytest.raises(ValueError, match="twin has the settings of x"):
        _due([_entry("x"), _entry("twin", argv=_entry("x").argv)], tmp_path, 18)


def test_a_returning_entry_keeps_its_basis_and_its_attempts(tmp_path):
    entry = _entry("x", basis="grid")
    _look(tmp_path, 18, [entry], {"x": "FAIL"})
    _look(tmp_path, 26, [], {})
    with pytest.raises(ValueError, match="x changed since"):
        _due([_entry("x", basis="prior", fresh_from=19)], tmp_path, 34)
    [judged], _ = _due([entry], tmp_path, 34)
    assert (judged.attempt, judged.terms.level) == (2, 0.0125)


def test_an_entry_added_after_a_look_cannot_claim_the_rounds_it_saw(tmp_path):
    _look(tmp_path, 18, [_entry("x")], {"x": "FAIL"})
    with pytest.raises(ValueError, match="new was added after .* must be 19, not 16"):
        _due([_entry("x"), _entry("new")], tmp_path, 26)
    judged, _ = _due([_entry("x"), _entry("new", fresh_from=19)], tmp_path, 26)
    assert judged[1].terms.fresh_rounds == tuple(range(19, 27))


@pytest.mark.parametrize("changed", [{"argv": ("--set", "blend_k=301")}, {"basis": "grid"}])
def test_a_changed_entry_is_a_new_candidate(tmp_path, changed):
    _look(tmp_path, 18, [_entry("x")], {"x": "FAIL"})
    with pytest.raises(ValueError, match="x changed since a look judged it"):
        _due([_entry("x", **changed)], tmp_path, 26)


def test_a_look_judges_at_most_four(tmp_path):
    with pytest.raises(ValueError, match="at most 4"):
        _due([_entry(f"x{i}") for i in range(5)], tmp_path, 18)


def test_retired_and_information_entries_are_never_judged(tmp_path):
    entries = [ManifestEntry(name="old", kind="policy", argv=("--anything",), retired="settled"),
               ManifestEntry(name="i", kind="info", argv=("--set", "blend_k=300"))]
    assert _due(entries, tmp_path, 18) == ([], [])


def test_old_records_count_as_no_look_and_no_verdict(tmp_path):
    from tests.test_gates_cli import _record

    for name in ("x", "x-gw11", "combined"):
        old = _record(name, kind="combined" if name == "combined" else "model",
                      verdict=None if name == "combined" else "PASS")
        (tmp_path / f"{name}.json").write_text(json.dumps(old), encoding="utf-8")
    assert gates.last_look(tmp_path) is None
    [judged], _ = _due([_entry("x")], tmp_path, 18)
    assert judged.attempt == 1


def test_passing_candidates_are_judged_together_on_the_rounds_they_share(tmp_path):
    entries = [_entry("p"), _entry("d", basis="developed", scored_from=16)]
    _look(tmp_path, 18, entries, {"p": "FAIL"})
    judged, _ = _due(entries, tmp_path, 26)
    together = combined_terms(judged)
    assert together == Terms("model", 0.05, tuple(range(16, 27)), tuple(range(16, 27)))
    [alone] = [d for d in judged if d.entry.name == "d"]
    assert combined_terms([alone]) == alone.terms


def test_a_combination_with_a_level_candidate_is_judged_as_one(tmp_path):
    """Its level part moves the average, which the level control forbids."""
    entries = [_entry("m", basis="developed", scored_from=16),
               _entry("l", kind="level", basis="developed", scored_from=16)]
    judged, _ = _due(entries, tmp_path, 26)
    assert combined_terms(judged).kind == "level"


def test_a_blind_setting_stays_hidden_until_its_first_verdict(tmp_path):
    entries = [_entry("p"), _entry("d", basis="developed", scored_from=16)]
    settings = {"p": {"blend_k"}, "d": {"blend_floor"}}
    assert blind_settings(entries, tmp_path, settings) == {"blend_k": "p"}
    _look(tmp_path, 18, entries, {"p": "FAIL"})
    assert blind_settings(entries, tmp_path, settings) == {}


def test_a_grid_setting_is_hidden_too(tmp_path):
    entry = _entry("g", basis="grid")
    assert blind_settings([entry], tmp_path, {"g": {"blend_k"}}) == {"blend_k": "g"}


def test_a_first_verdict_at_a_later_look_ends_the_wait_too(tmp_path):
    """The verdict counts once its look is closed, not when it is written."""
    late, settings = _entry("late", fresh_from=19), {"late": {"blend_k"}}
    _look(tmp_path, 18, [], {})
    assert blind_settings([late], tmp_path, settings) == {"blend_k": "late"}
    _look(tmp_path, 26, [late], {"late": "FAIL"})
    assert blind_settings([late], tmp_path, settings) == {}
    combined = json.loads((tmp_path / "combined.json").read_text())
    (tmp_path / "combined.json").write_text(json.dumps({**combined, "look": 18}))
    assert blind_settings([late], tmp_path, settings) == {"blend_k": "late"}


def _open(root, entries, look=18, **fixed):
    judged, _ = _due(entries, root, look)
    return open_look(root, opening(entries, judged, look, **{"code": {"ep.py": "a"}, **fixed}))


def _verdict(root, entry, look=18):
    _look(root, look, [entry], {entry.name: "FAIL"})
    (root / "combined.json").unlink()


def test_a_record_of_something_else_is_not_a_record_of_the_look(tmp_path):
    entry = _entry("x")
    _look(tmp_path, 18, [entry], {"x": "FAIL"})
    path = tmp_path / "x-gw18.json"
    path.write_text(json.dumps({**json.loads(path.read_text()), "look": 26}))
    (tmp_path / "combined.json").unlink()
    assert _open(tmp_path, [entry]) is False


def test_a_look_stopped_before_any_verdict_may_change(tmp_path):
    assert _open(tmp_path, [_entry("x")]) is False
    assert _open(tmp_path, [_entry("y")], code={"ep.py": "b"}) is False
    assert [e.name for e in waiting_entries(tmp_path, None)] == ["y"]


def test_a_stopped_look_goes_on_only_as_it_was_opened(tmp_path):
    entries = [_entry("x"), _entry("y", basis="grid")]
    assert _open(tmp_path, entries) is False
    _verdict(tmp_path, entries[0])
    kept = opening_path(tmp_path, 18).read_bytes()
    assert _open(tmp_path, entries) is True
    retired = ManifestEntry(name="y", kind="model", argv=entries[1].argv, retired="looked bad")
    for changed in ([entries[0]], [entries[0], retired], [entries[1], entries[0]],
                    [*entries, _entry("z")], [entries[0], _entry("y")]):
        with pytest.raises(ValueError, match="opened and stopped, and entries.* changed since"):
            _open(tmp_path, changed)
    with pytest.raises(ValueError, match="and code changed since"):
        _open(tmp_path, entries, code={"ep.py": "b"})
    assert opening_path(tmp_path, 18).read_bytes() == kept
    assert gates.last_look(tmp_path) is None
    assert [e.name for e in waiting_entries(tmp_path, None)] == ["x", "y"]
    assert waiting_entries(tmp_path, 18) == []


def test_records_of_a_look_without_its_opening_are_refused(tmp_path):
    _verdict(tmp_path, _entry("x"))
    with pytest.raises(ValueError, match="restore that file"):
        _open(tmp_path, [_entry("x")])


@pytest.mark.parametrize("changes, message", [
    ({"basis": None}, "needs basis"),
    ({"fresh_from": 17}, "not the first round after a look"),
    ({"scored_from": 5}, "scored from round 3"),
    ({"basis": "developed"}, "scored from round 16"),
    ({"kind": "level"}, "basis is developed"),
    ({"kind": "info"}, "only a candidate"),
    ({"kind": "policy", "basis": None, "scored_from": None, "fresh_from": None}, "retired"),
    ({"retired": " "}, "needs a reason"),
])
def test_an_entry_that_breaks_the_protocol_is_refused(changes, message):
    with pytest.raises(ValueError, match=message):
        _entry(**changes)


def test_every_look_has_a_level_and_enough_fresh_rounds():
    starts = (gate_rules.RULES.spent_before_first_look, *gate_rules.RULES.looks)
    for before, look in zip(starts, gate_rules.RULES.looks):
        assert look - before >= gate_rules.RULES.min_fresh_rounds
    assert gate_rules.t_upper(19, 0.0125)
