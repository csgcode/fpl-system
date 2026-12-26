"""The chip window view: which window and weeks it reads, that horizon weeks
repeat `objective`'s own numbers and far weeks what `build_predictions` would
give, doubles, blanks and unscheduled matches, and the printed block — over
synthetic players and clubs."""

from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path

import pytest

from fpl.__main__ import main
from fpl.chip_window import chip_window, chip_window_dict, chip_window_lines, current_windows
from fpl.chips import chip_tables
from fpl.ep import (
    DEFAULT_CONFIG,
    HORIZON,
    ClubRating,
    build_predictions,
    parse_fixtures,
    parse_inputs,
)
from fpl.fixture_ratings import fixture_rows
from fpl.models import Bootstrap, Chip, Fixture, Position
from fpl.objective import Market, best_lineup, load_views
from fpl.state import ChipUse
from fpl.store import SnapshotStore
from tests.factories import (
    bootstrap_payload,
    chip_payload,
    event_payload,
    fixture_payload,
    player_payload,
    team_payload,
)
from tests.test_plan_cli import state_block

CLUBS = {1: "AAA", 2: "BBB", 3: "CCC", 4: "DDD", 5: "EEE", 6: "FFF"}
RATINGS = {"AAA": (1.6, 0.7), "BBB": (0.7, 1.3), "CCC": (1.1, 0.9), "DDD": (0.9, 1.1),
           "EEE": (1.3, 0.8), "FFF": (0.6, 1.4)}
POSITIONS = {**{i: 1 for i in (1, 2)}, **{i: 2 for i in range(3, 8)},
             **{i: 3 for i in range(8, 13)}, **{i: 4 for i in range(13, 16)},
             16: 3, 17: 3, 18: 4}
SQUAD = [1, 3, 4, 5, 8, 9, 10, 11, 13, 14, 15, 2, 6, 7, 12]
SETS = (("bboost", 1, 19), ("3xc", 1, 19), ("freehit", 20, 38), ("bboost", 20, 38),
        ("3xc", 20, 38))
ROUNDS = (((1, 2), (3, 4), (5, 6)), ((2, 3), (4, 5), (6, 1)), ((1, 3), (2, 5), (4, 6)))


def schedule() -> dict[int, list[tuple[int, int]]]:
    return {gw: list(ROUNDS[gw % 3]) for gw in range(1, 39)}


class Season:
    """One gameweek's raw snapshots and analysis files under `root`."""

    def __init__(self, root: Path, gw: int, *, chips=SETS, starts=None):
        self.root, self.gw = root, gw
        self.raw, self.analysis = root / "data" / "raw", root / "data" / "analysis"
        self.store = SnapshotStore(self.raw)
        self.starts = starts or {}
        self.store.save(gw, "bootstrap", bootstrap_payload(
            elements=[player_payload(id=pid, web_name=f"P{pid}", team=pid % 6 + 1,
                                     element_type=pos, now_cost=50)
                      for pid, pos in POSITIONS.items()],
            teams=[team_payload(id=i, short_name=name) for i, name in CLUBS.items()],
            events=[event_payload(id=gw, is_next=True)],
            chips=[chip_payload(id=i, name=n, start_event=a, stop_event=b)
                   for i, (n, a, b) in enumerate(chips, start=1)]), "seed://test")

    @property
    def dir(self) -> Path:
        return self.analysis / f"gw{self.gw}"

    def fixtures(self, weeks, unscheduled=()) -> list[dict]:
        matches = [(gw, h, a) for gw, pairs in weeks.items() for h, a in pairs]
        matches += [(None, h, a) for h, a in unscheduled]
        return [fixture_payload(id=i, event=gw, team_h=h, team_a=a)
                for i, (gw, h, a) in enumerate(matches, start=1)]

    def list_fixtures(self, weeks, unscheduled=()):
        self.store.save(self.gw, "fixtures", self.fixtures(weeks, unscheduled), "seed://test")
        return self

    def rate(self, weeks):
        """fixtures.json for GW N..N+5, inputs, and the players files `ep` writes."""
        window = [g for g in range(self.gw, self.gw + HORIZON) if g <= 38]
        self.dir.mkdir(parents=True, exist_ok=True)
        ratings = {c: ClubRating(att=a, defw=d) for c, (a, d) in RATINGS.items()}
        rows = fixture_rows(window, [Fixture.model_validate(f) for f in self.fixtures(weeks)],
                            CLUBS, ratings, frozenset())
        (self.dir / "fixtures.json").write_text(json.dumps({
            "schema_version": 1, "gw": self.gw, "base_lambda": {"home": 1.54, "away": 1.33},
            "ratings": {c: r.model_dump() for c, r in ratings.items()},
            "fixtures": [{"club": r.club, "gw": r.gw, "opp": r.opp, "venue": r.venue,
                          "lambda_att": r.lambda_att, "lambda_def": r.lambda_def,
                          "p_cs": r.p_cs} for r in rows]}))
        for pos in (1, 2, 3, 4):
            name = Position(pos).name
            (self.dir / f"inputs-{name}.json").write_text(json.dumps({
                "schema_version": 1, "gw": self.gw, "position": name, "players": [
                    self.judged(pid) for pid, p in POSITIONS.items() if p == pos]}))
            assert main(["--data-root", str(self.raw), "ep", "--gw", str(self.gw),
                         "--history-from", "summaries", "--position", name,
                         "--analysis-root", str(self.analysis), "--decisions-root",
                         str(self.root / "none")]) == 0
        return self

    def judged(self, pid: int) -> dict:
        starts = self.starts.get(pid, [round(0.95 - pid / 100, 2)] * HORIZON)
        entry = {"id": pid, "p_start": starts[0], "p_start_gw": starts,
                 "uncertainty": "LOW", "notes": ""}
        if pid in (14, 18):
            entry |= {"overrides": {"xg90": 0.8 if pid == 18 else 0.6}, "reason": "test"}
        return entry

    def views(self):
        return load_views(self.store, self.analysis, self.gw)

    def view(self, used=()):
        blend, prior = self.views()
        return chip_window(self.store, self.analysis, self.gw, SQUAD, blend, prior, used)


def season(root, gw, *, listed=None, rated=None, unscheduled=(), **kwargs) -> Season:
    weeks = listed or schedule()
    return Season(root, gw, **kwargs).list_fixtures(weeks, unscheduled).rate(rated or weeks)


def window(view, chip):
    return next(w for w in view.windows if w.chip.name == chip)


def week(view, gw):
    return next(w for w in view.weeks if w.gw == gw)


def gains(view, chip) -> dict[int, tuple[float, float]]:
    return {r.gw: (r.blend, r.prior) for r in window(view, chip).rows}


# ------------------------------------------------------------ the windows


def test_the_next_window_is_read_once_the_open_one_is_played(tmp_path):
    used = (ChipUse(chip="bboost", gw=12), ChipUse(chip="3xc", gw=9))
    view = season(tmp_path, 17).view(used)
    assert [(w.chip.name, w.chip.start_event, w.open) for w in view.windows] == [
        ("3xc", 20, False), ("bboost", 20, False)]
    rows = window(view, "3xc").rows
    assert [r.gw for r in rows] == list(range(20, 39))
    assert [r.gw for r in rows if not r.far] == [20, 21, 22]


def test_an_open_unplayed_window_is_read_before_the_next_one(tmp_path):
    view = season(tmp_path, 17).view((ChipUse(chip="bboost", gw=12),))
    triple, boost = window(view, "3xc"), window(view, "bboost")
    assert (triple.open, [r.gw for r in triple.rows]) == (True, [17, 18, 19])
    assert (boost.open, boost.rows[0].gw, boost.rows[-1].gw) == (False, 20, 38)


def test_the_weeks_come_from_the_bootstrap_window(tmp_path):
    view = season(tmp_path, 19, chips=(("3xc", 21, 30),)).view()
    assert [w.chip.name for w in view.windows] == ["3xc"]
    assert [r.gw for r in window(view, "3xc").rows] == list(range(21, 31))
    assert [w.gw for w in view.weeks] == list(range(21, 31))


def test_a_window_past_the_season_is_clipped():
    chips = [Chip(name="3xc", start_event=39, stop_event=45)]
    assert current_windows(chips, (), 33) == []


@pytest.mark.parametrize("gw, far", [(20, True), (33, False), (36, False), (38, False)])
def test_weeks_run_from_this_gameweek_to_the_last_of_the_season(tmp_path, gw, far):
    view = season(tmp_path, gw).view()
    for chip in ("3xc", "bboost"):
        rows = window(view, chip).rows
        assert [r.gw for r in rows] == list(range(gw, 39))
        assert any(r.far for r in rows) is far
    assert view.gaps == () and view.drift == ()


def test_a_played_chip_has_no_row_and_two_played_chips_print_nothing(tmp_path):
    data = season(tmp_path, 25)
    one = data.view((ChipUse(chip="bboost", gw=22),))
    assert [w.chip.name for w in one.windows] == ["3xc"]
    both = data.view((ChipUse(chip="bboost", gw=22), ChipUse(chip="3xc", gw=23)))
    assert both.windows == ()
    assert list(chip_window_lines(both, data.views()[0])) == []


# ------------------------------------------------------- the horizon weeks


def test_horizon_weeks_equal_the_chip_table_and_the_captains_ep(tmp_path):
    data = season(tmp_path, 20)
    blend, prior = data.views()
    view = data.view()
    market = Market({pid: 50 for pid in SQUAD}, 0, 1, "relayed")
    chips = [Chip(name="bboost", start_event=20, stop_event=38)]
    [table] = chip_tables(SQUAD, market, blend, prior, gw=20, chips=chips, used=())
    near = [r for r in window(view, "bboost").rows if not r.far]
    assert [(r.gw, r.blend, r.prior) for r in near] == [(r.gw, r.blend, r.prior)
                                                       for r in table.rows]
    for k, row in enumerate(window(view, "3xc").rows[:HORIZON]):
        captain = best_lineup(SQUAD, blend, k).captain
        assert (row.captain, row.blend, row.prior) == (captain, blend[captain].ep(k),
                                                       prior[captain].ep(k))


def test_the_prior_only_reading_scores_the_blend_captain(tmp_path):
    data = season(tmp_path, 20)
    blend, prior = data.views()
    other = next(pid for pid in SQUAD if pid != best_lineup(SQUAD, blend, 0).captain)
    prior = {**prior, other: replace(prior[other], ep_gw=(99.0,) * HORIZON)}
    view = chip_window(data.store, data.analysis, 20, SQUAD, blend, prior, ())
    row = window(view, "3xc").rows[0]
    assert row.captain != other and row.prior == prior[row.captain].ep(0)


# ----------------------------------------------------------- the far weeks


def test_a_far_week_scores_as_it_would_inside_the_horizon(tmp_path):
    # GW31's matches, a double and a blank among them, are also played in
    # GW25, the last horizon week, in a second copy of the same season.
    starts = {14: [0.9, 0.9, 0.9, 0.9, 0.9, 0.4], 9: [0.0, 0.0, 0.5, 0.5, 0.8, 0.8]}
    far_weeks = schedule()
    far_weeks[31] = [(1, 5), (4, 1), (3, 2)]
    near_weeks = {**far_weeks, 25: far_weeks[31]}
    far = season(tmp_path / "far", 20, listed=far_weeks, starts=starts).view()
    near = season(tmp_path / "near", 20, listed=near_weeks, starts=starts).view()
    for chip in ("3xc", "bboost"):
        assert gains(far, chip)[31] == gains(near, chip)[25]
    assert week(far, 31).far and not week(near, 25).far
    assert week(far, 31).candidates == week(near, 25).candidates


def test_far_weeks_follow_the_fixtures_not_a_flat_repeat(tmp_path):
    view = season(tmp_path, 20).view()
    assert len({r.blend for r in window(view, "3xc").rows if r.far}) > 1


def test_the_leading_candidates_may_be_outside_the_squad(tmp_path):
    view = season(tmp_path, 20).view()
    for context in view.weeks:
        eps = [c.blend for c in context.candidates]
        assert len(eps) == 3 and eps == sorted(eps, reverse=True)
        assert all(c.owned == (c.id in SQUAD) for c in context.candidates)
    assert any(c.id == 18 and not c.owned for w in view.weeks for c in w.candidates)


# -------------------------------------------- doubles, blanks, unscheduled


def test_a_double_sums_both_matches_and_a_blank_scores_nothing(tmp_path):
    plain = season(tmp_path / "plain", 20)
    weeks = schedule()
    weeks[30] = [(1, 2), (1, 4), (5, 6)]
    view = season(tmp_path / "double", 20, listed=weeks).view()
    assert week(view, 30).doubles == ("AAA",)
    assert week(view, 30).blanks == ("CCC",)
    only = {gw: list(pairs) for gw, pairs in schedule().items()}
    totals = {}
    for name, pairs in (("first", [(1, 2)]), ("second", [(1, 4)]), ("both", [(1, 2), (1, 4)])):
        only[30] = pairs
        document = plain_document(plain, only, range(20, 31))
        totals[name] = scored_week(plain, document, 30 - 20)
    aaa = next(pid for pid in SQUAD if pid % 6 + 1 == 1)
    ccc = next(pid for pid in SQUAD if pid % 6 + 1 == 3)
    assert totals["both"][aaa] == pytest.approx(totals["first"][aaa] + totals["second"][aaa])
    assert totals["both"][ccc] == 0


def plain_document(data, weeks, window_weeks):
    base = json.loads((data.dir / "fixtures.json").read_text())
    ratings = {c: ClubRating(att=a, defw=d) for c, (a, d) in RATINGS.items()}
    rows = fixture_rows(window_weeks, [Fixture.model_validate(f) for f in data.fixtures(weeks)],
                        CLUBS, ratings, frozenset())
    base["fixtures"] = [{"club": r.club, "gw": r.gw, "opp": r.opp, "venue": r.venue,
                         "lambda_att": r.lambda_att, "lambda_def": r.lambda_def,
                         "p_cs": r.p_cs} for r in rows]
    return parse_fixtures(base)


def scored_week(data, document, k) -> dict[int, float]:
    boot = Bootstrap.model_validate(data.store.load(data.gw, "bootstrap"))
    eps = {}
    for name in ("GKP", "DEF", "MID", "FWD"):
        inputs = parse_inputs(json.loads((data.dir / f"inputs-{name}.json").read_text()))
        result = build_predictions(boot, {}, document, inputs, gw=data.gw, horizon=k + 1)
        eps |= {row.id: row.ep_gw[k] for row in result.rows}
    return eps


def test_an_unscheduled_match_is_named_and_scored_in_no_week(tmp_path):
    weeks = schedule()
    weeks[30] = [p for p in weeks[30] if p != weeks[30][0]]
    home, away = schedule()[30][0]
    data = season(tmp_path, 20, listed=weeks, unscheduled=[(home, away)])
    view = data.view()
    assert view.unscheduled == (f"{CLUBS[home]} v {CLUBS[away]}",)
    assert week(view, 30).blanks == tuple(sorted((CLUBS[home], CLUBS[away])))
    assert not any(w.doubles for w in view.weeks)
    out = "\n".join(chip_window_lines(view, data.views()[0]))
    assert f"no gameweek yet, scored in no week: {CLUBS[home]} v {CLUBS[away]}" in out


def test_a_match_moved_since_the_ratings_ran_is_reported(tmp_path):
    rated, listed = schedule(), schedule()
    moved = listed[22].pop(0)
    listed[24].append(moved)
    data = season(tmp_path, 20, listed=listed, rated=rated)
    view = data.view()
    name = f"{CLUBS[moved[0]]} v {CLUBS[moved[1]]}"
    assert [(d.gw, d.rated_only, d.listed_only) for d in view.drift] == [
        (22, (name,), ()), (24, (), (name,))]
    # The horizon readings rest on fixtures.json, and so do its doubles.
    assert week(view, 24).doubles == ()
    out = "\n".join(chip_window_lines(view, data.views()[0]))
    assert f"GW22 fixtures differ — scored from fixtures.json; only there: {name}" in out


def test_without_a_fixture_list_only_the_horizon_is_read_and_the_gap_is_named(tmp_path):
    data = Season(tmp_path, 20).rate(schedule())
    view = data.view()
    assert [r.gw for r in window(view, "3xc").rows] == list(range(20, 26))
    assert any("GW26–38 not scored" in gap for gap in view.gaps)


def test_far_weeks_ep_refuses_leave_the_horizon_readings_standing(tmp_path):
    weeks = schedule()
    weeks[30] = [(1, 2), (1, 3), (1, 4)]
    view = season(tmp_path, 20, listed=weeks).view()
    assert [r.gw for r in window(view, "3xc").rows] == list(range(20, 26))
    assert any("GW26–38 not scored" in gap and "AAA 3 fixtures in gw30" in gap
               for gap in view.gaps)


# ---------------------------------------------------- unchanged predictions


def test_a_longer_horizon_leaves_the_first_weeks_totals_and_terms_alone(tmp_path):
    data = season(tmp_path, 20)
    boot = Bootstrap.model_validate(data.store.load(20, "bootstrap"))
    document = plain_document(data, schedule(), range(20, 39))
    inputs = parse_inputs(json.loads((data.dir / "inputs-FWD.json").read_text()))
    short = build_predictions(boot, {}, document, inputs, gw=20)
    long = build_predictions(boot, {}, document, inputs, gw=20, horizon=19)
    for a, b in zip(short.rows, long.rows, strict=True):
        assert (len(a.ep_gw), len(b.ep_gw)) == (6, 19)
        assert b.ep_gw[:6] == a.ep_gw and b.p_start_gw[6:] == [a.p_start_gw[-1]] * 13
        assert (a.id, a.ep_total6, a.terms) == (b.id, b.ep_total6, b.terms)


def test_reading_the_window_changes_no_file_and_no_digest(tmp_path):
    data = season(tmp_path, 20)
    digest = DEFAULT_CONFIG.digest()
    before = {p: p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()}
    data.view()
    assert {p: p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()} == before
    assert DEFAULT_CONFIG.digest() == digest == json.loads(
        (data.dir / "players-FWD.json").read_text())[0]["model"]


# ------------------------------------------------------------ `objective`


@pytest.fixture
def repo(tmp_path, monkeypatch, capsys):
    season(tmp_path, 20)
    final = tmp_path / "data" / "decisions" / "gw19" / "final.md"
    final.parent.mkdir(parents=True)
    final.write_text(state_block(19, [(pid, i) for i, pid in enumerate(SQUAD, start=1)]))
    monkeypatch.chdir(tmp_path)
    capsys.readouterr()
    return tmp_path


def objective(*extra) -> int:
    return main(["objective", "--gw", "20", "--history-from", "summaries", *extra])


def test_objective_prints_the_block_last_with_far_weeks_marked(repo, capsys):
    assert objective() == 0
    lines = capsys.readouterr().out.splitlines()
    start = next(i for i, line in enumerate(lines) if line.startswith("chip-window: "))
    assert start > max(i for i, line in enumerate(lines) if line.startswith("chip "))
    block = lines[start:]
    assert "3xc GW20–38 (open); bboost GW20–38 (open)" in block[0]
    weeks = [line.split(" | ")[0].strip() for line in block if line[2:4].isdigit()]
    assert weeks == [str(g) for g in range(20, 39)]
    marker = next(i for i, line in enumerate(block) if line.startswith("  far weeks"))
    assert "held flat" in block[marker]
    assert block[marker - 1].startswith("  25 |") and block[marker + 1].startswith("  26 |")


def test_the_printed_bench_boost_equals_the_chip_line(repo, capsys):
    assert objective() == 0
    lines = capsys.readouterr().out.splitlines()
    chip = next(line for line in lines if line.startswith("chip bboost"))
    row = next(line for line in lines if line.startswith("  20 | "))
    assert f"GW20 {row.split(' | ')[2]}" in chip


def test_the_json_adds_one_key(repo, capsys):
    assert objective("--format", "json") == 0
    document = json.loads(capsys.readouterr().out)
    block = document["chip_window"]
    data_view = block["windows"]
    assert [w["chip"] for w in data_view] == ["3xc", "bboost"]
    boost = next(t for t in document["chips"] if t["chip"] == "bboost")
    near = [{k: r[k] for k in ("gw", "blend", "prior")} for r in data_view[1]["rows"]
            if not r["far"]]
    assert near == boost["rows"]


def test_the_json_document_carries_the_gaps(tmp_path):
    data = Season(tmp_path, 20).rate(schedule())
    assert chip_window_dict(data.view(), data.views()[0])["not_read"]
