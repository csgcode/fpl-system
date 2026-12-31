"""The headline numbers a second way: points added up straight from the match files, lineups
scored by the project's own fpl.fielded, budgets checked, ranges from resampled weeks.
uv run python -I docs/plans/floor-squad/recheck.py <data folder> <work folder>"""

import csv
import pickle
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path

from fpl.fielded import score_lineup
from fpl.models import LiveStats, Position
from fpl.state import picks_from_ids

data, work = Path(sys.argv[1]), Path(sys.argv[2])
full, thin, hold = pickle.loads((work / "squads.pkl").read_bytes())
stats, price, role = defaultdict(dict), {}, {}
for season in ("2023-24", "2024-25", "2025-26"):
    seen = set()
    with open(data / f"merged_gw_{season}.csv", encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            key = (r["element"], r["kickoff_time"], r["opponent_team"])
            if r["position"] == "AM" or key in seen:
                continue
            seen.add(key)
            week, i = (season, int(r["round"])), int(r["element"])
            old = stats[week].setdefault(i, Counter())
            for k in ("total_points", "minutes", "yellow_cards", "red_cards"):
                old[k] += int(r[k])
            role[season, i] = {"GK": 1, "GKP": 1, "DEF": 2, "MID": 3, "FWD": 4}[r["position"]]
            price.setdefault((week, i), int(r["value"]))


def live(c):
    fields = {k: 0 for k in LiveStats.model_fields}
    fields.update({k: c[k] for k in ("total_points", "minutes", "yellow_cards", "red_cards")})
    return LiveStats.model_construct(**fields)


for name, rows in (("all players", full), ("thinned", thin), ("held", hold)):
    points, differ, dear = defaultdict(lambda: defaultdict(list)), 0, 0
    for week, o in rows:
        for rule in ("mean", "fives", "steady", "spread"):
            r = o[rule]
            pos = {i: Position(role[week[0], i]) for i in r["squad"]}
            if name != "held":
                dear += sum(price[week, i] for i in r["squad"]) > 1000
            picks = picks_from_ids([*r["eleven"], *r["bench"]], captain=r["cap"], vice=r["vice"])
            s = score_lineup(picks, {i: live(stats[week][i]) for i in r["squad"] if i in stats[week]}, pos)
            differ += s.points != r["points"]
            points[rule][week].append(s.points)
    print(f"{name}: lineups scored differently {differ}, squads over budget {dear}")
    for rule, by in points.items():
        n = sum(map(len, by.values()))
        flat = [p for x in by.values() for p in x]
        rng, weeks = random.Random(3), sorted(by)
        draws = []
        share = {w: sum(p >= 70 for p in by[w]) / len(by[w]) - sum(p >= 70 for p in points["mean"][w]) /
                 len(points["mean"][w]) for w in weeks if w in points["mean"] and points["mean"][w]}
        keys = list(share)
        for _ in range(4000):
            draws.append(100 * sum(share[rng.choice(keys)] for _ in keys) / len(keys))
        draws.sort()
        print(f"  {rule:7s} n {n} mean {sum(flat)/n:.1f} 70+ {100*sum(p >= 70 for p in flat)/n:.1f}% | "
              f"less highest mean {100*sum(share.values())/len(share):+.1f} (resampled weeks {draws[100]:+.1f} to {draws[3899]:+.1f})")
