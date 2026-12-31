"""The same player marks from four past seasons (third-party files, read as data only).

    uv run python -I docs/plans/score-bands/past_players.py <folder with merged_gw_*.csv>

A row is one match; a double gameweek is added up. Rows that repeat a player and match
are dropped, and so are assistant managers. Points for defensive work began in 2025-26.
The 2022-23 file records starts for only part of the season. A regular started at least
80% of the weeks of the player who started most.
"""

import csv
import statistics as st
import sys
from collections import defaultdict
from pathlib import Path

NAMES = {"GK": "GKP", "DEF": "DEF", "MID": "MID", "FWD": "FWD"}
PCTS = (10, 25, 50, 75, 90, 95)


def pct(values, p):
    v = sorted(values)
    k = (len(v) - 1) * p / 100
    low = int(k)
    return v[low] + (v[min(low + 1, len(v) - 1)] - v[low]) * (k - low)


print("| season | who | n | mean | 10 | 25 | 50 | 75 | 90 | 95 | 2 or less | 5+ | 10+ |")
for season in ("2022-23", "2023-24", "2024-25", "2025-26"):
    points, starts, place, seen, dropped = defaultdict(int), defaultdict(int), {}, set(), 0
    with (Path(sys.argv[1]) / f"merged_gw_{season}.csv").open(encoding="utf-8", newline="") as file:
        for r in csv.DictReader(file):
            key = (r["element"], r["fixture"])
            if key in seen or r["position"] not in NAMES:
                dropped += 1
                continue
            seen.add(key)
            week = (r["element"], int(r["GW"]))
            points[week] += int(r["total_points"])
            starts[week] += int(r["starts"])
            place[r["element"]] = NAMES[r["position"]]
    begun = {k: v for k, v in points.items() if starts[k]}
    for who in ("all", *NAMES.values()):
        v = [x for (e, _), x in begun.items() if who in ("all", place[e])]
        print(f"| {season} | {who} | {len(v)} | {st.mean(v):.2f} | "
              + " | ".join(f"{pct(v, p):.0f}" for p in PCTS)
              + f" | {st.mean(x <= 2 for x in v):.0%} | {st.mean(x >= 5 for x in v):.0%} | {st.mean(x >= 10 for x in v):.0%} |")
    of = defaultdict(list)
    for (e, _), x in begun.items():
        of[e].append(x)
    regular = {e: v for e, v in of.items() if len(v) >= .8 * max(map(len, of.values()))}
    print(f"{season}: rows dropped {dropped}; weeks with starts {len({w for _, w in begun})}; regulars {len(regular)}, share at 5+ "
          f"{st.mean(x >= 5 for v in regular.values() for x in v):.0%}, averaging 5+ a week started "
          f"{sum(st.mean(v) >= 5 for v in regular.values())}, best {max(st.mean(v) for v in regular.values()):.1f}, "
          f"5+ in half their starts {sum(st.mean(x >= 5 for x in v) >= .5 for v in regular.values())}")
