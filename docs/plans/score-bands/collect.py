"""Collects the managers this study needs through the benchmark's paced public client.

Three sets of managers, all kept under data/studies/score-bands/benchmark/ (git-ignored):
  sample   200 managers, one at a random place in each of 200 equal slices of overall
           positions 1 to 100,000, from the live overall table
  forward  the groups fixed after rounds 15 and 16 (stored benchmark cohorts): their
           histories again, to read the rounds played after they were picked

Nothing from gameweek 18 on is stored: those rows and chips are dropped on arrival, and so
is the live table's total, which counts gameweek 18. Re-running resumes.

    uv run python docs/plans/score-bands/collect.py <main checkout>/data
"""

import json
import random
import sys
from pathlib import Path

from pydantic import Field

from fpl.api import FplApi
from fpl.benchmark import (
    OVERALL_LEAGUE,
    PAGE_SIZE,
    HistoryRound,
    Network,
    NotFoundError,
    PoliteGateway,
    StandingsPage,
    _Inbound,
    require_git_ignored,
)
from fpl.http import RequestsGateway

LAST = 17
SLICES, DEPTH, SEED = 200, 100_000, 20261231
ROOT = Path("data/studies/score-bands/benchmark")


class Chip(_Inbound):
    name: str
    event: int


class PastSeason(_Inbound):
    season_name: str
    total_points: int
    rank: int | None = None


class Round(HistoryRound):
    points_on_bench: int  # a bench can score below zero


class History(_Inbound):
    current: tuple[Round, ...]
    chips: tuple[Chip, ...]
    past: tuple[PastSeason, ...] = Field(default=())


def save(path: Path, payload: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_suffix(".part")
    part.write_text(json.dumps(payload), encoding="utf-8")
    part.replace(path)


def fetch_history(api: FplApi, entry: int) -> None:
    path = ROOT / "entries" / f"{entry}.json"
    if path.exists():
        return
    try:
        history = History.model_validate(api.entry_history(entry).payload)
    except NotFoundError:
        print("a history was not found")
        return
    document = history.model_dump(mode="json")
    document["current"] = [row for row in document["current"] if row["event"] <= LAST]
    document["chips"] = [chip for chip in document["chips"] if chip["event"] <= LAST]
    save(path, document)


def sample(api: FplApi) -> list[int]:
    path = ROOT / "sample.json"
    if path.exists():
        return [member["entry"] for member in json.loads(path.read_text())]
    rng = random.Random(SEED)
    width = DEPTH // SLICES
    members, seen = [], set()
    for number in range(SLICES):
        position = number * width + rng.randint(1, width)
        page = (position - 1) // PAGE_SIZE + 1
        body = StandingsPage.model_validate(
            api.league_standings(OVERALL_LEAGUE, page).payload).standings
        if body.page != page or len(body.results) != PAGE_SIZE:
            raise ValueError(f"page {page} is not a full page")
        entry = body.results[(position - 1) % PAGE_SIZE].entry
        if entry in seen:
            print(f"slice {number}: a manager came up twice, slice left out")
            continue
        seen.add(entry)
        members.append({"entry": entry, "position": position})
    save(path, members)
    return [member["entry"] for member in members]


def cohorts(main_data: Path) -> list[int]:
    found = {}
    for path in (main_data / "benchmark/cohorts/round15/cohort.json",
                 main_data / "benchmark/cohorts/round16/cohort.json",
                 main_data / "rank50k/benchmark/cohorts/round16/cohort.json"):
        for member in json.loads(path.read_text())["members"]:
            found[member["entry"]] = None
    return list(found)


def main() -> None:
    require_git_ignored(ROOT)
    with RequestsGateway(retry=False) as gateway:
        polite = PoliteGateway(Network(gateway))
        api = FplApi(polite)
        try:
            wanted = sample(api) + cohorts(Path(sys.argv[1]))
            for done, entry in enumerate(wanted, 1):
                fetch_history(api, entry)
                if done % 50 == 0:
                    print(f"{done}/{len(wanted)} {polite.stats.line()}", flush=True)
        finally:
            print(polite.stats.line())


if __name__ == "__main__":
    main()
