"""Question 1: does a player's own home/away split carry on?

    cd <another folder> && uv run --project <repo> python -I <this file> <past seasons folder>
"""

import random
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import (PAST, POSITIONS, club_xg, exposure, group, load, ols, resample,  # noqa: E402
                    season_ratings, slope)

MIN_STARTS = 4   # at each venue, in each of the two periods compared
ATTACK = ("MID", "FWD")
GROUPS = [("DEF", ("DEF",)), ("MID", ("MID",)), ("FWD", ("FWD",)), ("MID+FWD", ATTACK),
          ("DEF+MID+FWD", ("DEF", "MID", "FWD"))]


def r2(x):
    return f"{x:+.3f}"


def show(rng):
    return f"{rng[0]:+.3f} to {rng[1]:+.3f}"


matches = load(sys.argv[1])
print(f"{len(matches)} appearances; names joined across seasons: {len(load.joined)}")
ratings = season_ratings(matches)
starts = [m for m in matches if m.started and m.has_xg]

# ------------------------------------------------------------ league home effect
print("\n== League home effect (club xG and goals per match)")
goal_sides = {}
for m in matches:
    key = (m.season, m.fixture, m.home)
    goal_sides[key] = goal_sides.get(key, 0) + m.goals
sides = club_xg(matches)
for season in [*PAST, "all"]:
    use = {k: v[3] for k, v in sides.items() if season in (k[0], "all")}
    fixtures = {(k[0], k[1]) for k in use}
    pair = [[(use[s, f, True], use[s, f, False])] for s, f in fixtures]
    ratio = lambda rows: sum(a for a, _ in rows) / sum(b for _, b in rows)  # noqa: E731
    flat = [g[0] for g in pair]
    goals = [(goal_sides[s, f, True], goal_sides[s, f, False])
             for s, f, h in goal_sides if h and season in (s, "all")]
    print(f"{season}: xG {statistics.fmean(a for a, _ in flat):.2f} v "
          f"{statistics.fmean(b for _, b in flat):.2f}, ratio {ratio(flat):.3f} "
          f"({show(resample(pair, ratio, 1000))[1:]}), matches {len(flat)}; goals without own "
          f"goals {statistics.fmean(a for a, _ in goals):.2f} v "
          f"{statistics.fmean(b for _, b in goals):.2f}, ratio {ratio(goals):.3f}")
print("model: 1.54 v 1.33, ratio 1.158")

print("\n== Home over away, xG+xA per 90 of starters, opponents removed, by position")
fixture_rows = {}
for m in starts:
    e = m.minutes / 90 * ratings[m.season].concede[m.opponent]
    row = fixture_rows.setdefault((m.season, m.fixture),
                                  {p: [0.0] * 4 for p in ("DEF", "MID", "FWD", "ALL", "GK")})
    for p in (m.position, "ALL"):
        row[p][0 if m.home else 2] += m.xgi
        row[p][1 if m.home else 3] += e


def venue_ratio(p):
    def figure(rows):
        a, b, c, d = (sum(r[p][i] for r in rows) for i in range(4))
        return (a / b) / (c / d)
    return figure


blocks = [[r] for r in fixture_rows.values()]
flat = [b[0] for b in blocks]
for p in ("DEF", "MID", "FWD", "ALL"):
    gap = lambda rows, p=p: venue_ratio(p)(rows) - venue_ratio("ALL")(rows)  # noqa: E731
    print(f"{p}: {venue_ratio(p)(flat):.3f} ({show(resample(blocks, venue_ratio(p), 500))[1:]})"
          f"; less all: {gap(flat):+.3f} ({show(resample(blocks, gap, 500))})")
print("points per start, home and away, and clean-sheet weight included:")
for p in POSITIONS:
    h = [m.points for m in starts if m.position == p and m.home]
    a = [m.points for m in starts if m.position == p and not m.home]
    print(f"  {p}: {statistics.fmean(h):.2f} v {statistics.fmean(a):.2f}, "
          f"gap {statistics.fmean(h) - statistics.fmean(a):+.2f}")

# ------------------------------------------------ points with venue and opponent out
# Points left after position-by-venue-by-season means and the opponent's ratings.
points_left = {}
for (season, p), rows in group(starts, lambda m: (m.season, m.position)).items():
    r = ratings[season]
    x = [(1.0, float(m.home), r.concede[m.opponent] - 1, r.attack[m.opponent] - 1) for m in rows]
    b = ols(x, [m.points for m in rows])
    for m, xs in zip(rows, x):
        points_left[m] = m.points - sum(u * v for u, v in zip(b, xs))

# ----------------------------------------------------------------- the main test


def split(rows, measure, label=None):
    """Home less away. `label` replaces the venue used for sorting matches into
    the two groups; the league home effect always follows the true venue."""
    got = {True: 0.0, False: 0.0}
    due = {True: 0.0, False: 0.0}
    n = {True: 0, False: 0}
    for i, m in enumerate(rows):
        v = m.home if label is None else label[i]
        if measure == "xgi":
            got[v] += m.xgi
            due[v] += exposure(m, ratings[m.season])
        else:
            got[v] += points_left[m]
            due[v] += 1
        n[v] += 1
    if min(n.values()) < MIN_STARTS:
        return None
    return got[True] / due[True] - got[False] / due[False], 1 / n[True] + 1 / n[False]


def make_pairs(cut, measure, rng=None):
    """Rows (early split, late split, 1, player, position, early 1/n, late 1/n,
    club), centred by position and season so that no position's own home effect
    counts as persistence."""
    out = []
    for (player, *_), (early, late, position, club) in cut.items():
        both = []
        for rows in (early, late):
            label = None
            if rng is not None:
                label = [m.home for m in rows]
                rng.shuffle(label)
            both.append(split(rows, measure, label))
        if None not in both:
            season = late[0].season
            out.append([both[0][0], both[1][0], 1.0, player, position, both[0][1], both[1][1],
                        club, season])
    for rows in group(out, lambda r: (r[4], r[8])).values():
        for i in (0, 1):
            mean = statistics.fmean(r[i] for r in rows)
            for r in rows:
                r[i] -= mean
    return out


within, across, career = {}, {}, {}
by_player = group(starts, lambda m: m.player)
for player, rows in by_player.items():
    seasons = group(sorted(rows, key=lambda m: (m.season, m.gw)), lambda m: m.season)
    for s, ms in seasons.items():
        middle = 27 if s == "2022-23" else 19
        within[player, s] = ([m for m in ms if m.gw <= middle], [m for m in ms if m.gw > middle],
                             ms[-1].position, ms[-1].club)
        before = PAST[PAST.index(s) - 1] if s != PAST[0] else None
        if before in seasons:
            across[player, s] = (seasons[before], ms, ms[-1].position, ms[-1].club)
        earlier = [m for q in seasons if q < s for m in seasons[q]]
        if len({m.season for m in earlier}) >= 2:
            career[player, s] = (earlier, ms, ms[-1].position, ms[-1].club)

CUTS = [("within a season, first half to second", within), ("one season to the next", across),
        ("two or three earlier seasons to the next", career)]
kept = {}
for measure in ("xgi", "points"):
    for name, cut in CUTS:
        print(f"\n== {'xG+xA per 90' if measure == 'xgi' else 'Points per start'}: {name}")
        pairs = make_pairs(cut, measure)
        kept[measure, name] = pairs
        for label, positions in GROUPS + ([("GK", ("GK",))] if measure == "points" else []):
            rows = [r for r in pairs if r[4] in positions]
            s = slope(rows)
            by = resample(group(rows, lambda r: r[3]).values(), slope, 1000)
            club = resample(group(rows, lambda r: (r[7], r[8])).values(), slope, 1000)
            print(f"{label:12} n={len(rows):4} players={len({r[3] for r in rows}):4} "
                  f"slope {s:+.3f} (by player {show(by)}; by club-season {show(club)}) "
                  f"SD early {statistics.pstdev(r[0] for r in rows):.3f}")

# ------------------------------------------------------------- how much to believe
print("\n== How much of an observed split to believe (MID+FWD, xG+xA per 90)")


def parts(rows):
    """(variance of the lasting split, noise variance per match)."""
    true = statistics.fmean(r[0] * r[1] for r in rows)
    noise = [((r[i] ** 2) - true) / r[5 + j] for r in rows for j, i in enumerate((0, 1))]
    return true, statistics.fmean(noise)


def believed(true, noise, n):
    true = max(true, 0.0)
    return true / (true + noise * 4 / n)


for name, _ in CUTS:
    rows = [r for r in kept["xgi", name] if r[4] in ATTACK]
    true, noise = parts(rows)
    low, high = resample(group(rows, lambda r: r[3]).values(), lambda q: parts(q)[0], 1000)
    print(f"{name}: lasting variance {true:+.5f} ({low:+.5f} to {high:+.5f}), "
          f"noise per match {noise:.4f}")
    for n in (10, 15, 20, 38, 76, 125, 150):
        print(f"   {n:3} matches: believe {believed(true, noise, n):.0%} "
              f"(up to {believed(high, noise, n):.0%})")

print("\n== Points per unit of xG+xA (starts, by position)")
worth = {}
for p in ("DEF", "MID", "FWD"):
    worth[p] = slope([(m.xgi, m.points, 1.0) for m in starts if m.position == p])
    print(f"{p}: {worth[p]:.2f}")

print("\n== In points a match")
for name, _ in CUTS[:2]:
    rows = [r for r in kept["xgi", name] if r[4] in ATTACK]
    s = slope(rows)
    low, high = resample(group(rows, lambda r: r[3]).values(), slope, 1000)
    sd = statistics.pstdev(r[0] for r in rows)
    value = statistics.fmean(worth[p] for p in ATTACK)
    print(f"{name}: a split one SD from average ({sd:.3f}) is worth, home less away, "
          f"{s * sd * value:+.2f} points ({low * sd * value:+.2f} to {high * sd * value:+.2f}); "
          f"per match against his mean, half: {s * sd * value / 2:+.2f} "
          f"({low * sd * value / 2:+.2f} to {high * sd * value / 2:+.2f})")

# ------------------------------------------------------------------------ checks
print("\n== Check: venue labels shuffled within each player and period (200 times)")
for name, cut in CUTS[:2]:
    rng = random.Random(7)
    values = sorted(slope([r for r in make_pairs(cut, "xgi", rng) if r[4] in ATTACK])
                    for _ in range(200))
    print(f"{name}: mean slope {statistics.fmean(values):+.4f}, middle 95% "
          f"{values[4]:+.3f} to {values[195]:+.3f}")

print("\n== Check: a planted lasting split must be found")
real = {name: cut for name, cut in CUTS[:2]}
original_split = split
for gap_points in (0.5, 1.0):
    rng = random.Random(11)
    lean = {p: rng.choice((-1, 1)) for p in by_player}
    size = gap_points / statistics.fmean(worth[p] for p in ATTACK) / 2

    def split(rows, measure, label=None):  # noqa: F811
        value = original_split(rows, measure, label)
        if value is None:
            return None
        return value[0] + 2 * size * lean[rows[0].player], value[1]

    for name, cut in real.items():
        rows = [r for r in make_pairs(cut, "xgi") if r[4] in ATTACK]
        rng_ = resample(group(rows, lambda r: r[3]).values(), slope, 500)
        print(f"home less away {gap_points} points ({gap_points / 2} a match either way), {name}: "
              f"slope {slope(rows):+.3f} ({show(rng_)})")
split = original_split

print("\n== Sensitivity (MID+FWD, xG+xA, slope)")
for minimum in (3, 6, 8):
    MIN_STARTS = minimum
    for name, cut in CUTS[:2]:
        rows = [r for r in make_pairs(cut, "xgi") if r[4] in ATTACK]
        rng_ = resample(group(rows, lambda r: r[3]).values(), slope, 500)
        print(f"at least {minimum} starts a venue, {name}: n={len(rows)} {slope(rows):+.3f} "
              f"({show(rng_)})")
MIN_STARTS = 4
for name, cut in CUTS[:2]:
    for season in PAST:
        rows = [r for r in make_pairs(cut, "xgi") if r[4] in ATTACK and r[8] == season]
        if rows:
            print(f"{name}, into {season}: n={len(rows)} {slope(rows):+.3f}")
