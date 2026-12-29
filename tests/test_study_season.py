"""The study blocks on the committed season, against FPL's own figures and
against files read here straight from git.

The gate's last look is patched away, so this file always means results
through round LAST, whatever has been released since."""

from __future__ import annotations

import ast
import dataclasses
import json
import re
import subprocess
from pathlib import Path

import pytest

from fpl import gates, objective, study
from fpl.fielded import score_lineup
from fpl.season_store import History
from fpl.sell_file import load_sell_file
from fpl.service import load_cached_bootstrap
from fpl.state import parse_state
from fpl.store import SnapshotStore

REPO = Path(__file__).resolve().parent.parent
DATA = REPO / "data"
GUIDE = REPO / "docs" / "studies.md"
PLAN = "tests/data/study-plan.md"
LAST = 15
WEEKS = range(3, LAST + 2)
POSITIONS = ("GKP", "DEF", "MID", "FWD")
KUSI_ASARE_GW = 3


def git(*args: str) -> bytes:
    return subprocess.run(["git", "-C", str(REPO), *args], check=True, capture_output=True).stdout


pytestmark = pytest.mark.skipif(
    git("rev-parse", "--is-shallow-repository").strip() == b"true",
    reason="a shallow clone does not hold the decision commits")


@pytest.fixture(scope="module")
def log(tmp_path_factory) -> Path:
    return tmp_path_factory.mktemp("log") / "opened.jsonl"


@pytest.fixture(scope="module", autouse=True)
def _through_round_15_and_logged_elsewhere(log):
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(gates, "last_look", lambda root: None)
        patch.setattr(study, "LOG", log)
        yield


@pytest.fixture(scope="module")
def opened(_through_round_15_and_logged_elsewhere):
    return study.open_study(REPO / PLAN, data=DATA)


def decision_commit(gw: int) -> str:
    added = git("log", "--diff-filter=A", "--format=%H", "--", f"data/decisions/gw{gw}/final.md")
    return added.decode().split()[-1]


def decided(gw: int, path: str):
    return json.loads(git("show", f"{decision_commit(gw)}:data/{path}"))


def write_decided(gw: int, folder: Path, names) -> None:
    for name in names:
        (folder / name).parent.mkdir(parents=True, exist_ok=True)
        (folder / name).write_text(json.dumps(decided(gw, name)))


def decided_forecasts(gw: int) -> dict[int, dict]:
    return {row["id"]: row for position in POSITIONS
            for row in decided(gw, f"analysis/gw{gw}/players-{position}.json")}


def fpl_history() -> dict[int, dict]:
    team = json.loads((DATA / "entry.json").read_text())["team_id"]
    path = DATA / f"raw/gw{LAST + 1}/entry-history-{team}.json"
    return {row["event"]: row for row in json.loads(path.read_text())["current"]
            if row["event"] <= LAST}


# ------------------------------------------------------------- a past week


def test_gw6_is_read_as_decided_and_not_as_scored_again_on_disk(opened):
    week = opened.week(6)
    assert week.commit.startswith("b28927f")
    forecasts = {pid: list(week.blend[pid].ep_gw) for pid in week.scored}
    assert forecasts == {pid: row["ep_gw"] for pid, row in decided_forecasts(6).items()}
    on_disk = {row["id"]: row["ep_gw"] for position in POSITIONS for row in json.loads(
        (DATA / f"analysis/gw6/players-{position}.json").read_text())}
    assert forecasts != on_disk


@pytest.mark.parametrize("gw", WEEKS)
def test_every_open_week_has_the_prices_it_was_decided_at(opened, gw):
    week = opened.week(gw)
    assert {pid: row.price for pid, row in week.blend.items()} == {
        player["id"]: player["now_cost"]
        for player in decided(gw, f"raw/gw{gw}/bootstrap.json")["elements"]
        if player["element_type"] <= 4}


def test_an_owned_player_without_a_forecast_is_in_the_week(opened):
    week = opened.week(KUSI_ASARE_GW)
    (pid,) = set(opened.account(KUSI_ASARE_GW).squad) - week.scored
    row = week.blend[pid]
    assert row.price > 0 and not any(row.ep_gw)
    assert pid not in objective.pool(week.blend, week.blend)


def test_the_band_is_that_of_the_decision(opened, tmp_path):
    gw = 6
    write_decided(gw, tmp_path, [
        f"raw/gw{gw}/bootstrap.json", f"analysis/gw{gw}/fixtures.json",
        *(f"analysis/gw{gw}/players-{position}.json" for position in POSITIONS)])
    band = objective.load_band_low(SnapshotStore(tmp_path / "raw"), tmp_path / "analysis", gw)
    assert band.weeks and opened.week(gw).band == band


def test_the_prior_reading_equals_the_objectives_own(opened, tmp_path):
    """GW7 and GW8 are weeks whose cached summaries lack players the season
    store has, so there the two history sources differ."""
    links = tmp_path / "links"
    links.mkdir()
    for gw in range(1, LAST + 2):
        (links / f"gw{gw}").symlink_to(DATA / f"raw/gw{gw}")
    assert not (links / f"gw{LAST + 2}").exists()
    history = History("store", links, tmp_path / "season.sqlite")

    for gw in (6, 7, 8, LAST + 1):
        write_decided(gw, tmp_path, [
            f"raw/gw{gw}/bootstrap.json", f"analysis/gw{gw}/fixtures.json",
            *(f"analysis/gw{gw}/{kind}-{position}.json"
              for kind in ("players", "inputs") for position in POSITIONS)])
        _, expected = objective.load_views(
            SnapshotStore(tmp_path / "raw"), tmp_path / "analysis", gw, history,
            check_digest=False)
        prior = opened.prior_only(gw)
        assert {pid: row for pid, row in prior.items() if row.status != study.UNSCORED} == expected


def test_the_history_holds_every_released_round(opened):
    matches = opened.history.matches_by_player(LAST + 1, opened.week(LAST + 1).blend)
    assert {match.round for rows in matches.values() for match in rows} == set(range(1, LAST + 1))


# ---------------------------------------------------------- forecast table


def test_the_forecast_table_has_six_rows_per_player_and_week(opened):
    rows = opened.forecasts()
    assert len(rows) == 6 * sum(len(opened.week(gw).scored) for gw in range(3, LAST + 1))
    assert all((row.points is None) == (row.round > LAST) for row in rows)


def test_one_forecast_row_against_the_committed_files(opened):
    gw, round_, pid = 9, 11, opened.account(9).squad[5]
    (row,) = [r for r in opened.forecasts(gw, gw) if (r.round, r.player) == (round_, pid)]
    forecast = decided_forecasts(gw)[pid]
    player = next(p for p in decided(gw, f"raw/gw{gw}/bootstrap.json")["elements"]
                  if p["id"] == pid)
    live = json.loads((DATA / f"raw/gw{round_ + 1}/event-live-e{round_}.json").read_text())
    stats = next(e["stats"] for e in live["elements"] if e["id"] == pid)
    assert (row.ep, row.p_start) == (forecast["ep_gw"][2], forecast["p_start_gw"][2])
    assert (row.name, row.club, row.position, row.price, row.status) == (
        player["web_name"], player["team"], player["element_type"], player["now_cost"],
        player["status"])
    assert (row.points, row.minutes, row.starts) == (
        stats["total_points"], stats["minutes"], stats["starts"])


# ------------------------------------------------------------- the account


@pytest.mark.parametrize("gw", WEEKS)
def test_the_bank_is_fpls(opened, gw):
    assert opened.account(gw).market.bank == fpl_history()[gw - 1]["bank"]


@pytest.mark.parametrize("gw", range(13, LAST + 2))
def test_the_account_equals_what_fpl_showed_before_the_deadline(opened, gw):
    account = opened.account(gw)
    folder = DATA / f"executor/gw{gw}"
    files = [load_sell_file(path) for path in [folder / "sell-prices.json",
                                               *(folder / ".archive").glob("sell-prices-*.json")]]
    before_transfers = [f for f in files if set(f.sell_prices()) == set(account.squad)]
    assert before_transfers
    for shown in before_transfers:
        assert account.market.sell == shown.sell_prices()
        assert account.paid == {pick.element: pick.purchase_price for pick in shown.picks}
        assert (account.market.bank, account.market.free_transfers) == (
            shown.bank, shown.free_transfers)


def test_every_sale_on_record_was_at_the_accounts_selling_price(opened):
    sales = []
    for gw in range(2, LAST + 1):
        for path in (DATA / f"executor/gw{gw}").glob("make-transfers-*.json"):
            payload = json.loads(path.read_text())["payload"]
            if payload["chip"] != "freehit":
                sales += [(gw, t["element_out"], t["selling_price"]) for t in payload["transfers"]]
    assert len(sales) == 16
    assert sales == [(gw, pid, opened.account(gw).market.sell[pid]) for gw, pid, _ in sales]


# ----------------------------------------------------------------- scoring


@pytest.mark.parametrize("gw", range(2, LAST + 1))
def test_the_lineup_we_fielded_scores_what_fpl_gave_it(opened, gw):
    state = parse_state((DATA / f"decisions/gw{gw}/final.md").read_text(), expected_gw=gw)
    bootstrap = load_cached_bootstrap(SnapshotStore(DATA / "raw"), gw)
    positions = {player.id: player.element_type for player in bootstrap.elements}
    score = score_lineup(state.picks, opened.results(gw), positions, chip=state.chip)
    assert score.points == fpl_history()[gw]["points"]


def test_a_lineup_picked_to_do_badly_does_worse(opened):
    good = bad = 0
    for gw in range(3, LAST + 1):
        week, squad = opened.week(gw), opened.account(gw).squad
        upside_down = dataclasses.replace(week, blend={
            pid: dataclasses.replace(row, ep_gw=tuple(-ep for ep in row.ep_gw))
            for pid, row in week.blend.items()})
        fielded = opened.field(week, squad, round=gw)
        assert sum(fielded.by_player.values()) == fielded.score.points
        good += fielded.score.points
        bad += opened.field(upside_down, squad, round=gw).score.points
    assert bad < good


# ------------------------------------------------- the guide and the cycle


def test_the_guides_examples_run(monkeypatch, capsys):
    examples = re.findall(r"```python\n(.*?)```", GUIDE.read_text(), re.S)
    placeholder = "docs/plans/my-study/PLAN.md"
    assert placeholder in examples[0]
    monkeypatch.chdir(REPO)
    names: dict = {}
    for example in examples:
        exec(compile(example.replace(placeholder, PLAN), str(GUIDE), "exec"), names)
    first, *rest = capsys.readouterr().out.splitlines()
    assert "mean=0.0 low=0.0 high=0.0" in first
    assert len(rest) == 4 and all("mean=" in line for line in rest[:2])


def test_nothing_in_the_weekly_cycle_uses_a_study():
    importers = []
    for path in sorted((REPO / "fpl").glob("*.py")):
        for node in ast.walk(ast.parse(path.read_text())):
            named = ([f"{node.module}.{alias.name}" for alias in node.names] + [node.module]
                     if isinstance(node, ast.ImportFrom)
                     else [alias.name for alias in node.names] if isinstance(node, ast.Import)
                     else [])
            if "fpl.study" in named:
                importers.append(path.name)
    assert importers == []
    specs = [*(REPO / "agents").glob("*.md"), *(REPO / ".claude" / "agents").glob("*.md")]
    assert specs
    assert [spec.name for spec in specs
            if re.search(r"fpl\.study|docs/studies\.md|data/studies", spec.read_text())] == []


def test_no_home_folder_is_named_in_a_public_file():
    for path in (REPO / "fpl" / "study.py", GUIDE):
        assert "/Users/" not in path.read_text()
