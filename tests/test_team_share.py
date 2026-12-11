"""Unit tests for the team-xG cross-check: a player's observed share of his
club's xG."""

from __future__ import annotations

from typing import Any

import pytest

from fpl.fixture_ratings import MatchXg
from fpl.models import MatchRecord
from fpl.team_share import (
    RECENT_STARTS,
    SHARE_ABS_TOL,
    SHARE_MIN_STARTS,
    SHARE_REL_TOL,
    Shares,
    annotate,
    club_xg_map,
    details,
    implied_share,
    labels,
    observed_shares,
    share_flags,
    summary,
)


def _row(fixture: int, rnd: int, *, home: bool | None, starts: int, xg: float, xa: float) -> MatchRecord:
    overrides: dict[str, Any] = {
        "fixture": fixture, "round": rnd, "was_home": home, "starts": starts,
        "expected_goals": xg, "expected_assists": xa,
    }
    return MatchRecord.model_validate(
        {"minutes": 90 if starts else 20, "total_points": 2, "goals_scored": 0, "assists": 0} | overrides
    )


def test_observed_shares_over_started_matches() -> None:
    club_xg = {(10, "H"): 1.5, (11, "A"): 1.0, (12, "H"): 2.0}
    history = [
        _row(10, 1, home=True, starts=1, xg=0.3, xa=0.2),
        _row(11, 2, home=False, starts=1, xg=0.5, xa=0.0),
        _row(12, 3, home=True, starts=0, xg=0.4, xa=0.0),
    ]

    shares = observed_shares(history, club_xg)

    assert shares.starts == 2
    assert shares.xg_season == pytest.approx(0.8 / 2.5)
    assert shares.xa_season == pytest.approx(0.2 / 2.5)
    assert shares.xg_recent == pytest.approx(0.8 / 2.5)
    assert shares.xa_recent == pytest.approx(0.2 / 2.5)


def test_recent_uses_the_last_four_started_matches() -> None:
    club_xg = {(f, "H"): 1.0 for f in range(1, 6)}
    history = [_row(f, f, home=True, starts=1, xg=1.0 if f == 1 else 0.0, xa=0.0) for f in range(5, 0, -1)]

    shares = observed_shares(history, club_xg)

    assert RECENT_STARTS == 4
    assert shares.starts == 5
    assert shares.xg_season == pytest.approx(1.0 / 5.0)
    assert shares.xg_recent == pytest.approx(0.0)


def test_rows_outside_the_club_map_do_not_count() -> None:
    club_xg = {(10, "H"): 1.0}
    history = [
        _row(10, 1, home=True, starts=1, xg=0.5, xa=0.0),
        _row(10, 1, home=False, starts=1, xg=0.9, xa=0.0),
        _row(11, 2, home=True, starts=1, xg=0.9, xa=0.0),
        _row(12, 3, home=None, starts=1, xg=0.9, xa=0.0),
    ]

    shares = observed_shares(history, club_xg)

    assert shares.starts == 1
    assert shares.xg_season == pytest.approx(0.5)


def test_no_counted_start_gives_no_share() -> None:
    shares = observed_shares([_row(10, 1, home=True, starts=0, xg=0.4, xa=0.1)], {(10, "H"): 1.0})

    assert shares.starts == 0
    assert shares.xg_season is None
    assert shares.xa_season is None
    assert shares.xg_recent is None
    assert shares.xa_recent is None


def test_zero_club_xg_gives_no_share() -> None:
    shares = observed_shares([_row(10, 1, home=True, starts=1, xg=0.0, xa=0.0)], {(10, "H"): 0.0})

    assert shares.starts == 1
    assert shares.xg_season is None
    assert shares.xa_recent is None


def _season(xg: float | None, xa: float | None = None, *, starts: int = 4) -> Shares:
    return Shares(xg_season=xg, xa_season=xa, xg_recent=xg, xa_recent=xa, starts=starts)


def test_implied_share() -> None:
    implied = implied_share(rate90=0.45, mps=90, attack_mult=1.0, base_mean=1.435, att_club=1.2)

    assert implied == pytest.approx(0.45 / (1.435 * 1.2))
    assert implied == pytest.approx(0.2613, abs=1e-4)


def test_implied_share_caps_minutes_at_a_full_match_and_scales_by_attack_mult() -> None:
    capped = implied_share(rate90=0.45, mps=120, attack_mult=1.0, base_mean=1.435, att_club=1.2)
    partial = implied_share(rate90=0.45, mps=60, attack_mult=0.8, base_mean=1.435, att_club=1.2)

    assert capped == pytest.approx(0.45 / (1.435 * 1.2))
    assert partial == pytest.approx(0.45 * 60 / 90 * 0.8 / (1.435 * 1.2))


def test_flag_when_far_apart() -> None:
    flags = share_flags(implied_xg=0.30, implied_xa=None, shares=_season(0.18))

    assert labels(flags) == "xG EP>club"


def test_no_flag_inside_tolerance() -> None:
    assert SHARE_ABS_TOL == 0.05
    assert SHARE_REL_TOL == 0.4
    assert share_flags(implied_xg=0.22, implied_xa=None, shares=_season(0.18)) == ()
    assert labels(()) is None


def test_tolerance_floor_is_absolute_for_small_shares() -> None:
    assert share_flags(implied_xg=0.09, implied_xa=None, shares=_season(0.05)) == ()
    assert labels(share_flags(implied_xg=0.11, implied_xa=None, shares=_season(0.05))) == "xG EP>club"


def test_no_flag_under_three_starts() -> None:
    assert SHARE_MIN_STARTS == 3
    assert share_flags(implied_xg=0.30, implied_xa=0.30, shares=_season(0.18, 0.05, starts=2)) == ()
    assert labels(share_flags(implied_xg=0.30, implied_xa=None, shares=_season(0.18, starts=3))) == "xG EP>club"


def test_no_flag_without_a_season_share() -> None:
    assert share_flags(implied_xg=0.30, implied_xa=0.30, shares=_season(None, None)) == ()


def test_both_xg_and_xa_flagged() -> None:
    flags = share_flags(implied_xg=0.30, implied_xa=0.02, shares=_season(0.18, 0.12))

    assert labels(flags) == "xG EP>club; xA EP<club"
    assert details(flags) == (
        "xG EP>club (implied 0.30, season 0.18, 4 starts); "
        "xA EP<club (implied 0.02, season 0.12, 4 starts)"
    )


def test_summary_names_each_flagged_id_with_its_directions_in_id_order() -> None:
    flagged = {
        233: share_flags(implied_xg=0.30, implied_xa=0.02, shares=_season(0.18, 0.12)),
        194: share_flags(implied_xg=0.12, implied_xa=None, shares=_season(0.28)),
    }

    assert summary(flagged) == "194 xG EP<club, 233 xG EP>club; xA EP<club"
    assert summary({}) is None


def _document(*, xg90: float, xa90: float, team: str = "TST") -> dict[str, Any]:
    return {"id": 1, "name": "Alpha", "team": team, "ep_total6": 9.0,
            "rates": {"xg90": xg90, "xa90": xa90, "minutes_per_start": 90.0, "attack_mult": 1.0}}


def _three_starts() -> list[MatchRecord]:
    return [_row(f, r, home=True, starts=1, xg=0.1, xa=0.1) for f, r in ((10, 1), (11, 2), (12, 3))]


THREE_CLUB_MATCHES = {(10, "H"): 1.0, (11, "H"): 1.0, (12, "H"): 1.0}


def test_annotate_sets_the_detail_and_returns_the_flags_by_id() -> None:
    document = _document(xg90=0.4 * 1.435, xa90=0.1 * 1.435)
    flagged = annotate([document], histories={1: _three_starts()}, club_xg=THREE_CLUB_MATCHES,
                       base_mean=1.435, att_by_club={"TST": 1.0})
    assert document["share_flag"] == "xG EP>club (implied 0.40, season 0.10, 3 starts)"
    assert list(flagged) == [1] and labels(flagged[1]) == "xG EP>club"


def test_annotate_scales_by_the_club_attack_rating() -> None:
    document = _document(xg90=0.1 * 1.435 * 2, xa90=0.1 * 1.435 * 2)
    annotate([document], histories={1: _three_starts()}, club_xg=THREE_CLUB_MATCHES,
             base_mean=1.435, att_by_club={"TST": 2.0})
    assert document["share_flag"] is None


def test_annotate_leaves_a_null_flag_when_nothing_is_flagged() -> None:
    documents = [_document(xg90=0.1 * 1.435, xa90=0.1 * 1.435), _document(xg90=1.0, xa90=1.0) | {"id": 2}]
    flagged = annotate(documents, histories={1: _three_starts()}, club_xg=THREE_CLUB_MATCHES,
                       base_mean=1.435, att_by_club={"TST": 1.0})
    assert flagged == {}
    assert [d["share_flag"] for d in documents] == [None, None]


def test_annotate_judges_xg_before_the_finishing_multiplier() -> None:
    """A strong finisher's xg90 carries his finishing multiplier; his share of
    club xG is judged on the xG it was built from, so it is not flagged."""
    document = _document(xg90=0.1 * 1.435 * 2.0, xa90=0.1 * 1.435)
    document["rates"]["finishing_mult"] = 2.0
    assert annotate([document], histories={1: _three_starts()}, club_xg=THREE_CLUB_MATCHES,
                    base_mean=1.435, att_by_club={"TST": 1.0}) == {}
    assert document["share_flag"] is None


def test_annotate_without_club_xg_flags_nothing() -> None:
    document = _document(xg90=1.0, xa90=1.0)
    assert annotate([document], histories={1: _three_starts()}, club_xg={},
                    base_mean=1.435, att_by_club={"TST": 1.0}) == {}
    assert document["share_flag"] is None


def test_club_xg_map_keys_each_match_by_side() -> None:
    match = MatchXg(fixture=7, round=1, home="TST", away="OPP", xg_home=1.25, xg_away=0.5)
    assert club_xg_map([match]) == {(7, "H"): 1.25, (7, "A"): 0.5}
