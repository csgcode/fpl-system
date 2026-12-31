"""Question 3: Haaland, described, beside three other premium attackers.

    cd <another folder> && uv run --project <repo> python -I <this file> \
        <past seasons folder> <this season's folder>
"""

import random
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import NOW, PAST, club_xg, exposure, join_names, load, season_ratings  # noqa: E402

HIM = "erling haaland"
past = load(sys.argv[1])
now = load(sys.argv[2], [NOW])
matches = join_names([*past, *now])
points = Counter()
for m in past:
    if m.position in ("MID", "FWD"):
        points[m.player] += m.points
others = [p for p, _ in points.most_common(8) if p != HIM][:3]
print("most points 2022/23-2025/26:", points.most_common(8))
SEASONS = [*PAST, NOW]
mine = {p: sorted((m for m in matches if m.player == p), key=lambda m: (m.season, m.gw, m.fixture))
        for p in [HIM, *others]}
ratings = season_ratings(matches)

print("\n== Haaland this season")
for m in mine[HIM]:
    if m.season == NOW:
        print(f"{m.gw:2} {'H' if m.home else 'A'} {m.opponent:15} {m.minutes:2} "
              f"g{m.goals} xG+xA {m.xgi:.2f} pts {m.points}")


def line(rows):
    pts = sorted((m.points for m in rows), reverse=True)
    n, xg = len(pts), [m for m in rows if m.has_xg]
    per90 = 90 * sum(m.xgi for m in xg) / sum(m.minutes for m in xg)
    return (f"n={n:3} (starts {sum(m.started or not m.has_xg for m in rows)}) "
            f"mean {statistics.fmean(pts):.2f} median {statistics.median(pts):g} "
            f"5+ {sum(p >= 5 for p in pts)} ({sum(p >= 5 for p in pts) / n:.0%}) "
            f"10+ {sum(p >= 10 for p in pts)} ({sum(p >= 10 for p in pts) / n:.0%}) "
            f"blanks {sum(p <= 2 for p in pts)} ({sum(p <= 2 for p in pts) / n:.0%}) "
            f"xGI/90 {per90:.2f} | total {sum(pts)}, best {pts[0]} = {pts[0] / sum(pts):.0%}, "
            f"best two {sum(pts[:2]) / sum(pts):.0%}, mean without best "
            f"{statistics.fmean(pts[1:]):.2f}, without two {statistics.fmean(pts[2:]):.2f}")


for p, rows in mine.items():
    print(f"\n== {p}")
    for title, use in [*((s, [m for m in rows if m.season == s]) for s in SEASONS),
                       ("four past seasons", [m for m in rows if m.season != NOW]),
                       ("all", rows)]:
        for home in (True, False):
            part = [m for m in use if m.home == home]
            if len(part) > 2:
                print(f"{title:18} {'home' if home else 'away'} {line(part)}")

print("\n== Best matches of a season, home and away together")
for p, rows in mine.items():
    for s in SEASONS:
        pts = sorted((m.points for m in rows if m.season == s), reverse=True)
        if pts:
            print(f"{p:22} {s} n={len(pts)} total {sum(pts)} mean {statistics.fmean(pts):.2f} "
                  f"median {statistics.median(pts):g} best {pts[0]} ({pts[0] / sum(pts):.0%}) "
                  f"best two {sum(pts[:2]) / sum(pts):.0%} mean without best "
                  f"{statistics.fmean(pts[1:]):.2f}, without two {statistics.fmean(pts[2:]):.2f}")

print("\n== Home less away with a 95% range, venue labels shuffled within season for chance")
for p, rows in mine.items():
    for title, value in (("points", lambda m: m.points), ("goals", lambda m: m.goals)):
        for name, use in (("past", [m for m in rows if m.season != NOW]), ("all", rows)):
            def gap(use, labels):
                a = [value(m) for m, h in zip(use, labels) if h]
                b = [value(m) for m, h in zip(use, labels) if not h]
                return statistics.fmean(a) - statistics.fmean(b)
            rng = random.Random(3)
            real = gap(use, [m.home for m in use])
            draws = []
            for _ in range(2000):
                again = rng.choices(use, k=len(use))
                draws.append(gap(again, [m.home for m in again]))
            draws.sort()
            hits = 0
            for _ in range(2000):
                labels = []
                for s in SEASONS:
                    part = [m.home for m in use if m.season == s]
                    rng.shuffle(part)
                    labels += part
                hits += abs(gap(use, labels)) >= abs(real) - 1e-12
            print(f"{p:16} {title:6} {name:4} {real:+.2f} ({draws[50]:+.2f} to {draws[1949]:+.2f}), "
                  f"as large by chance {hits / 2000:.0%}")

print("\n== Own split after the league home effect and the opponent, xG+xA per 90, starts")
for p, rows in mine.items():
    for name, use in [*((s, [m for m in rows if m.season == s]) for s in SEASONS), ("all", rows)]:
        part = {h: [m for m in use if m.started and m.has_xg and m.home == h]
                for h in (True, False)}
        if min(map(len, part.values())) > 2:
            r = {h: sum(m.xgi for m in v) / sum(exposure(m, ratings[m.season]) for m in v)
                 for h, v in part.items()}
            print(f"{p:16} {name:8} home {r[True]:.2f} away {r[False]:.2f} "
                  f"gap {r[True] - r[False]:+.2f} (n {len(part[True])}+{len(part[False])})")

print("\n== Do one or two opponents make his total?")
conceded = defaultdict(lambda: defaultdict(list))   # season -> club -> (goals, scorer club)
scored = Counter()
for m in matches:
    scored[m.season, m.fixture, m.club, m.opponent] += m.goals
for (season, _, club, opponent), g in scored.items():
    conceded[season][opponent].append((g, club))
rng = random.Random(5)
for p, rows in mine.items():
    rows = [m for m in rows if m.season != NOW]
    def by_opponent(values):
        total = Counter()
        for m, v in zip(rows, values):
            total[m.opponent] += v
        return total
    pts = [m.points for m in rows]
    total, count = by_opponent(pts), Counter(m.opponent for m in rows)
    two = [o for o, _ in total.most_common(2)]
    share = sum(total[o] for o in two) / sum(pts)
    rest = [m.points for m in rows if m.opponent not in two]
    chance = []
    for _ in range(2000):
        q = pts[:]
        rng.shuffle(q)
        chance.append(sum(v for _, v in by_opponent(q).most_common(2)) / sum(pts))
    print(f"{p}: mean {statistics.fmean(pts):.2f}; top opponents "
          + ", ".join(f"{o} {total[o]} in {count[o]}" for o, _ in total.most_common(4))
          + f"; top two {share:.0%} of points from {sum(count[o] for o in two) / len(rows):.0%} of "
          f"matches (by chance {statistics.fmean(chance):.0%}, as large "
          f"{sum(c >= share - 1e-12 for c in chance) / 2000:.0%}); mean without them "
          f"{statistics.fmean(rest):.2f}")

print("\n== Points by how many goals the opponent gives up (his own club's matches left out)")
for p, rows in mine.items():
    cells = defaultdict(list)
    for m in rows:
        if m.season == NOW:
            continue
        club = conceded[m.season]
        mean = {o: statistics.fmean(g for g, by in v if by != m.club) for o, v in club.items()}
        order = sorted((o for o in mean if o != m.club), key=lambda o: -mean[o])
        rank = order.index(m.opponent)
        band = "weakest 6" if rank < 6 else "middle 7" if rank < 13 else "best 6"
        cells[band].append(m)
        cells[band, m.home].append(m)
    total = sum(m.points for m in rows if m.season != NOW)
    for band in ("weakest 6", "middle 7", "best 6"):
        v = [m.points for m in cells[band]]
        print(f"{p:16} {band:9} n={len(v):3} mean {statistics.fmean(v):.2f} "
              f"5+ {sum(x >= 5 for x in v) / len(v):.0%} share of points {sum(v) / total:.0%}; "
              f"home {statistics.fmean(m.points for m in cells[band, True]):.2f} "
              f"away {statistics.fmean(m.points for m in cells[band, False]):.2f}")

print("\n== League home effect this season, rounds 1-15 (club xG per match)")
sides = [v for k, v in club_xg(matches).items() if k[0] == NOW]
keys = [k for k in club_xg(matches) if k[0] == NOW]
for h in (True, False):
    print("home" if h else "away",
          round(statistics.fmean(v[3] for k, v in zip(keys, sides) if k[2] == h), 3))
