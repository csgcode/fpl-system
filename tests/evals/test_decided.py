import json
from dataclasses import replace

from evals.harness import decided
from evals.harness.decided import at_code_half_life
from fpl.ep import DEFAULT_CONFIG

RATED = b'{"schema_version": 1, "ratings": {}}'


def _code_uses(monkeypatch, half_life):
    monkeypatch.setattr(decided, "DEFAULT_CONFIG",
                        replace(DEFAULT_CONFIG, club_half_life_matches=half_life))


def test_case_fixtures_are_left_alone_when_the_code_rates_clubs_the_same_way(monkeypatch):
    _code_uses(monkeypatch, None)
    assert at_code_half_life(RATED) is RATED


def test_case_fixtures_name_the_half_life_the_code_now_uses(monkeypatch):
    _code_uses(monkeypatch, 5.0)
    staged = at_code_half_life(RATED)
    assert json.loads(staged) == {**json.loads(RATED), "club_half_life_matches": 5.0}
    assert at_code_half_life(staged) is staged


def test_case_fixtures_drop_a_half_life_the_code_does_not_use(monkeypatch):
    _code_uses(monkeypatch, None)
    rated = json.dumps({**json.loads(RATED), "club_half_life_matches": 5}).encode()
    assert json.loads(at_code_half_life(rated)) == json.loads(RATED)
