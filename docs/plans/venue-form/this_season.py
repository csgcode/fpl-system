"""Writes the released rounds of this season to <out>/merged_gw_2026-27.csv and
teams_2026-27.csv, in the columns the other scripts read.

    uv run python docs/plans/venue-form/this_season.py <out folder>
"""

import csv
import sys
from pathlib import Path

from fpl.study import SHAPE, open_study

COLUMNS = ["name", "position", "element", "fixture", "GW", "minutes", "starts", "was_home",
           "opponent_team", "expected_goals", "expected_assists", "goals_scored", "assists",
           "bonus", "total_points"]

out = Path(sys.argv[1])
study = open_study("docs/plans/venue-form/PLAN.md")
bootstrap = study._bootstrap(study.last_round + 1)
players = {p.id: p for p in bootstrap.elements if p.element_type in SHAPE}
history = study.history.matches_by_player(study.last_round + 1, players)

rows = []
for pid, matches in history.items():
    p = players[pid]
    for m in matches:
        rows.append(dict(
            name=f"{p.first_name} {p.second_name}",
            position="GK" if p.element_type.name == "GKP" else p.element_type.name,
            element=pid, fixture=m.fixture, GW=m.round, minutes=m.minutes, starts=m.starts,
            was_home=m.was_home, opponent_team=m.opponent_team, expected_goals=m.expected_goals,
            expected_assists=m.expected_assists, goals_scored=m.goals_scored, assists=m.assists,
            bonus=m.bonus, total_points=m.total_points))

# Cross-check against the released round results, which come by another route.
for r in range(1, study.last_round + 1):
    live = study.results(r)
    mine = {}
    for row in rows:
        if row["GW"] == r:
            mine[row["element"]] = mine.get(row["element"], 0) + row["total_points"]
    bad = [e for e, points in mine.items() if e in live and live[e].total_points != points]
    if bad:
        print(f"round {r}: {len(bad)} players differ from the round results", bad[:5])

with open(out / "merged_gw_2026-27.csv", "w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, COLUMNS)
    writer.writeheader()
    writer.writerows(rows)
with open(out / "teams_2026-27.csv", "w", newline="", encoding="utf-8") as f:
    writer = csv.writer(f)
    writer.writerow(["id", "name"])
    writer.writerows((t.id, t.name) for t in bootstrap.teams)
print(f"{len(rows)} rows, rounds {min(r['GW'] for r in rows)}-{max(r['GW'] for r in rows)}, "
      f"{len({r['fixture'] for r in rows})} fixtures")
