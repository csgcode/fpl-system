"""Question 2: does adding a player's own earlier split make forecasts of his
later matches better?

    cd <another folder> && uv run --project <repo> python -I <this file> <past seasons folder>

Each start is forecast from earlier rounds only. The plain forecast has his
rate, the league home effect and the opponent. The other adds a share of his
own earlier home/away split. Coefficients are fitted on the other seasons.
"""

import statistics
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import PAST, club_xg, group, load, ols, rate_clubs  # noqa: E402

from fpl.study import Unit, estimate  # noqa: E402

RATE_K = 5.0        # average matches mixed into a player's rate
CLUB_K = 5.0        # average matches mixed into a club's rating
RECENT = 38         # starts used for his rate; the split uses all of them
MIN_VENUE = 4       # earlier starts needed at each venue
FIRST_ROUND = 6     # club ratings need some matches
ATTACK = ("MID", "FWD")

matches = load(sys.argv[1])
starts = [m for m in matches if m.started and m.has_xg]
home_share = {}     # league home level, from the other seasons
for s in PAST:
    totals = defaultdict(list)
    for (season, _, home), side in club_xg(matches).items():
        if season != s:
            totals[home].append(side[3])
    h, a = statistics.fmean(totals[True]), statistics.fmean(totals[False])
    home_share[s] = {True: 2 * h / (h + a), False: 2 * a / (h + a)}

# Opponent ratings as they stood before each round.
concede = {}
for season in PAST:
    sides = [(gw, home, club, opp, xg)
             for (s, _, home), (gw, club, opp, xg) in club_xg(matches).items() if s == season]
    for gw in range(1, 39):
        past = [side[1:] for side in sides if side[0] < gw]
        concede[season, gw] = (rate_clubs(past, CLUB_K, 8).concede
                               if len({s[1] for s in past}) == 20 else {})

due, position_rate = {}, {}
final = {s: concede[s, 38] for s in PAST}
for m in starts:   # exposure of an EARLIER match: its season's ratings are known later on
    due[m] = m.minutes / 90 * home_share[m.season][m.home]
for p in ("DEF", "MID", "FWD"):
    rows = [m for m in starts if m.position == p]
    position_rate[p] = sum(m.xgi for m in rows) / sum(due[m] for m in rows)

rows = []
for player, mine in group(starts, lambda m: m.player).items():
    mine.sort(key=lambda m: (PAST.index(m.season), m.gw))
    for m in mine:
        if m.position == "GK" or m.gw < FIRST_ROUND or not concede[m.season, m.gw]:
            continue
        if m.season == PAST[0] and m.gw < 17 + FIRST_ROUND:
            continue
        ratings = concede[m.season, m.gw]
        before = [q for q in mine if (q.season, q.gw) < (m.season, m.gw)]
        got, base, n = {True: 0.0, False: 0.0}, {True: 0.0, False: 0.0}, {True: 0, False: 0}
        this = [0.0, 0.0, 0, 0.0, 0.0, 0]
        for q in before:
            table = ratings if q.season == m.season else final[q.season]
            e = due[q] * table[q.opponent]
            got[q.home] += q.xgi
            base[q.home] += e
            n[q.home] += 1
            if q.season == m.season:
                i = 0 if q.home else 3
                this[i] += q.xgi
                this[i + 1] += e
                this[i + 2] += 1
        if min(n.values()) < MIN_VENUE:
            continue
        last = before[-RECENT:]
        e = sum(due[q] * (ratings if q.season == m.season else final[q.season])[q.opponent]
                for q in last)
        k = position_rate[m.position]
        rate = (sum(q.xgi for q in last) + RATE_K * k) / (e + RATE_K)
        usual = statistics.fmean(q.minutes for q in last) / 90
        fixture = home_share[m.season][m.home] * ratings[m.opponent] * usual
        sign = 0.5 if m.home else -0.5
        split = got[True] / base[True] - got[False] / base[False]
        season_split = (this[0] / this[1] - this[3] / this[4]
                        if min(this[2], this[5]) >= MIN_VENUE else None)
        rows.append(dict(m=m, x=rate * fixture, swing=sign * split * fixture,
                         n=4 / (1 / n[True] + 1 / n[False]),
                         swing_now=None if season_split is None else sign * season_split * fixture))
print(f"{len(rows)} starts forecast, {len({r['m'].player for r in rows})} players")


def features(r):
    p, m = r["m"].position, r["m"]
    return [r["x"] * (p == q) for q in ("DEF", "MID", "FWD")] + [
        float(p == q and m.home == h) for q in ("DEF", "MID", "FWD") for h in (True, False)]


for season in PAST:
    train = [r for r in rows if r["m"].season != season]
    b = ols([features(r) for r in train], [r["m"].points for r in train])
    for r in rows:
        if r["m"].season == season:
            r["worth"] = b[("DEF", "MID", "FWD").index(r["m"].position)]
            r["plain"] = sum(u * v for u, v in zip(b, features(r)))

# The share of the split that suited the other seasons best (may be below 0).
for season in PAST:
    train = [r for r in rows if r["m"].season != season and r["m"].position in ATTACK]
    # `plain` of those seasons was fitted with this one in; it holds no split.
    num = sum((r["m"].points - r["plain"]) * r["worth"] * r["swing"] for r in train)
    den = sum((r["worth"] * r["swing"]) ** 2 for r in train)
    for r in rows:
        if r["m"].season == season:
            r["learned"] = num / den
print("share learned on the other seasons:",
      {s: round(next(r["learned"] for r in rows if r["m"].season == s), 3) for s in PAST})

number = {name: i for i, name in enumerate(sorted({r["m"].player for r in rows}))}


def believe(at38):
    """A share that grows with matches and reaches `at38` at 38 of them."""
    if at38 in (0.0, 1.0):
        return lambda r: at38
    k = 38 * (1 - at38) / at38
    return lambda r: r["n"] / (r["n"] + k)


WAYS = [("nothing (must be 0)", believe(0.0)), ("10% at 38 matches", believe(0.10)),
        ("25% at 38 matches", believe(0.25)), ("50% at 38 matches", believe(0.50)),
        ("all of it", believe(1.0)), ("share learned", lambda r: r["learned"])]


def compare(chosen, title, key="swing", target="points"):
    print(f"\n== {title}: n={len(chosen)}")
    if target == "points":
        plain = statistics.fmean((r["m"].points - r["plain"]) ** 2 for r in chosen)
    else:
        plain = statistics.fmean((r["m"].xgi - r["x"]) ** 2 for r in chosen)
    print(f"squared error of the plain forecast {plain:.4f}; change, below 0 is better")
    for name, share in WAYS:
        units = []
        for r in chosen:
            m = r["m"]
            if target == "points":
                error, step = m.points - r["plain"], share(r) * r[key] * r["worth"]
            else:
                error, step = m.xgi - r["x"], share(r) * r[key]
            units.append(Unit(share=(error - step) ** 2 - error ** 2, player=number[m.player],
                              gw=PAST.index(m.season) * 100 + m.gw))
        e = estimate(units)
        print(f"  {name:20} {e.mean:+.5f} ({e.low:+.5f} to {e.high:+.5f}) "
              f"{100 * e.mean / plain:+.2f}%")


attack = [r for r in rows if r["m"].position in ATTACK]
rounds = group(attack, lambda r: (r["m"].season, r["m"].gw))
top = {k: [r for v in rounds.values()
           for r in sorted(v, key=lambda r: -r["plain"])[:k]] for k in (5, 10)}
compare(attack, "All MID and FWD, points")
compare(rows, "All DEF, MID and FWD, points")
compare(attack, "All MID and FWD, xG+xA", target="xgi")
compare(top[10], "Captain candidates (ten best plain forecasts of each round), points")
compare(top[5], "Captain candidates (five best), points")
compare(top[10], "Captain candidates (ten best), xG+xA", target="xgi")
now = [r for r in attack if r["swing_now"] is not None]
compare(now, "MID and FWD, split from this season's matches only, points", key="swing_now")

print("\n== Captain picked each round, points of the pick with the split less without")
for name, share in WAYS:
    units, moved = [], 0
    for (season, gw), v in rounds.items():
        a = max(v, key=lambda r: r["plain"])
        b = max(v, key=lambda r: r["plain"] + share(r) * r["swing"] * r["worth"])
        moved += a is not b
        i = PAST.index(season) * 100 + gw
        units.append(Unit(share=b["m"].points - a["m"].points, player=i, gw=i))
    e = estimate(units)
    print(f"  {name:20} {e.mean:+.3f} ({e.low:+.3f} to {e.high:+.3f}), "
          f"{moved} of {len(units)} rounds changed")
