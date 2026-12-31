"""The headline slope worked out again without common.py: other opponent
adjustment, per-match residuals, and an analytic range clustered by player.

    cd <another folder> && python3 -I <this file> <past seasons folder>
"""

import csv
import math
import sys
from collections import defaultdict

splits = {}   # (name, season) -> {period: {home: [sum, 90s, starts]}}
position = {}
for season in ("2022-23", "2023-24", "2024-25", "2025-26"):
    rows, seen = [], set()
    with open(f"{sys.argv[1]}/merged_gw_{season}.csv", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            key = r["element"], r["fixture"]
            if key in seen or r["position"] == "AM" or (season == "2022-23" and int(r["GW"]) < 17):
                continue
            seen.add(key)
            rows.append(r)
    # xG given up per match, each venue against its own league average.
    match = defaultdict(float)
    for r in rows:
        match[r["fixture"], r["was_home"], r["opponent_team"]] += float(r["expected_goals"])
    level = {v: sum(x for k, x in match.items() if k[1] == v)
             / sum(k[1] == v for k in match) for v in ("True", "False")}
    given = defaultdict(list)
    for (_, v, opponent), x in match.items():
        given[opponent].append(x / level[v])
    soft = {o: sum(x) / len(x) for o, x in given.items()}
    middle = 27 if season == "2022-23" else 19
    for r in rows:
        if r["starts"] != "1" or r["position"] not in ("MID", "FWD"):
            continue
        name = r["name"], season
        position[name] = r["position"]
        cell = splits.setdefault(name, {1: {}, 2: {}})[1 if int(r["GW"]) <= middle else 2]
        got = cell.setdefault(r["was_home"], [0.0, 0.0, 0])
        got[0] += ((float(r["expected_goals"]) + float(r["expected_assists"]))
                   / soft[r["opponent_team"]] / (level[r["was_home"]] / sum(level.values()) * 2))
        got[1] += int(float(r["minutes"])) / 90
        got[2] += 1


def gap(cells):
    if any(cells.get(v, [0, 0, 0])[2] < 4 for v in ("True", "False")):
        return None
    return cells["True"][0] / cells["True"][1] - cells["False"][0] / cells["False"][1]


def report(title, pairs):
    groups = defaultdict(list)
    for name, season, x, y in pairs:
        groups[position[name, season], season].append((name, x, y))
    data = []
    for g in groups.values():
        mx, my = sum(q[1] for q in g) / len(g), sum(q[2] for q in g) / len(g)
        data += [(n, x - mx, y - my) for n, x, y in g]
    sxx = sum(x * x for _, x, _ in data)
    b = sum(x * y for _, x, y in data) / sxx
    score = defaultdict(float)
    for n, x, y in data:
        score[n] += x * (y - b * x)
    se = math.sqrt(sum(s * s for s in score.values())) / sxx
    print(f"{title}: n={len(data)} slope {b:+.3f} ({b - 1.96 * se:+.3f} to {b + 1.96 * se:+.3f})")


order = ["2022-23", "2023-24", "2024-25", "2025-26"]
halves, seasons = [], []
for (name, season), cells in splits.items():
    a, b = gap(cells[1]), gap(cells[2])
    if a is not None and b is not None:
        halves.append((name, season, a, b))
    before = splits.get((name, order[order.index(season) - 1])) if season != order[0] else None
    if before:
        whole = [{v: [sum(c[h].get(v, [0, 0, 0])[i] for h in (1, 2)) for i in range(3)]
                  for v in ("True", "False")} for c in (before, cells)]
        a, b = map(gap, whole)
        if a is not None and b is not None:
            seasons.append((name, season, a, b))
report("MID+FWD, first half to second", halves)
report("MID+FWD, one season to the next", seasons)
