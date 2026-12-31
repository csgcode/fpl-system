"""Loading, cleaning and opponent adjustment shared by the study's scripts.
Standard library only. The match files are read as data and never changed."""

import csv
import random
import statistics
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path
from typing import NamedTuple

PAST = ["2022-23", "2023-24", "2024-25", "2025-26"]
NOW = "2026-27"
POSITIONS = ("GK", "DEF", "MID", "FWD")
FIRST_XG_ROUND = {"2022-23": 17}  # xG and starts are blank zeros before


class Match(NamedTuple):
    season: str
    player: str
    position: str
    gw: int
    fixture: str
    home: bool
    club: str
    opponent: str
    minutes: int
    started: bool
    xg: float
    xa: float
    goals: int
    points: int
    has_xg: bool

    @property
    def xgi(self):
        return self.xg + self.xa


def plain(name):
    text = unicodedata.normalize("NFKD", name)
    text = "".join(c for c in text if not unicodedata.combining(c))
    return text.replace("ø", "o").replace("ı", "i").replace("ł", "l").lower().strip()


def load(folder, seasons=PAST):
    """Every appearance (minutes above 0), duplicates and managers dropped."""
    matches = []
    for season in seasons:
        folder_ = Path(folder)
        with open(folder_ / f"teams_{season}.csv", encoding="utf-8") as f:
            clubs = {row["id"]: row["name"] for row in csv.DictReader(f)}
        with open(folder_ / f"merged_gw_{season}.csv", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        elements = defaultdict(set)
        opponent = {}
        for r in rows:
            elements[plain(r["name"])].add(r["element"])
            opponent[r["fixture"], r["was_home"] == "True"] = clubs[r["opponent_team"]]
        shared = {name for name, ids in elements.items() if len(ids) > 1}
        seen = set()
        for r in rows:
            key = (r["element"], r["fixture"])
            minutes = int(float(r["minutes"]))
            if key in seen or minutes == 0 or r["position"] not in POSITIONS:
                continue
            seen.add(key)
            name, home, gw = plain(r["name"]), r["was_home"] == "True", int(r["GW"])
            if name in shared:
                name += "#" + r["element"] + season
            matches.append(Match(
                season, name, r["position"], gw, r["fixture"], home,
                opponent[r["fixture"], not home], opponent[r["fixture"], home], minutes,
                int(r["starts"]) > 0, float(r["expected_goals"] or 0),
                float(r["expected_assists"] or 0), int(r["goals_scored"]),
                int(r["total_points"]), gw >= FIRST_XG_ROUND.get(season, 1)))
    return join_names(matches)


def join_names(matches):
    """One name per player across seasons. Full names change between seasons
    ("Rodrigo Hernandez" gains or loses surnames): two names are joined when
    all words of one are in the other, the position agrees, they never share a
    season, and neither has a second candidate."""
    seasons, position = defaultdict(set), {}
    for m in matches:
        seasons[m.player].add(m.season)
        position[m.player] = m.position
    words = {n: frozenset(n.replace("-", " ").split()) for n in seasons}
    by_word = defaultdict(set)
    for n, w in words.items():
        for x in w:
            by_word[x].add(n)
    candidates = defaultdict(set)
    for n, w in words.items():
        if len(w) < 2:
            continue
        for other in set.intersection(*(by_word[x] for x in w)) - {n}:
            if position[other] == position[n]:
                candidates[n].add(other)
                candidates[other].add(n)
    rename = {}
    for n, others in candidates.items():
        if len(others) == 1:
            other = next(iter(others))
            if len(candidates[other]) == 1 and not seasons[n] & seasons[other]:
                short, full = sorted((n, other), key=lambda x: (len(x), x))
                rename[full] = short
    load.joined = rename
    return [m._replace(player=rename.get(m.player, m.player)) for m in matches]


class Ratings(NamedTuple):
    home: float      # league home level over the mean of home and away
    away: float
    attack: dict
    concede: dict    # above 1: gives up more xG than average


def club_xg(matches):
    """(season, fixture, home) -> (gw, club, opponent, xG)."""
    out = {}
    for m in matches:
        if m.has_xg:
            key = (m.season, m.fixture, m.home)
            gw, club, opp, xg = out.get(key, (m.gw, m.club, m.opponent, 0.0))
            out[key] = (gw, club, opp, xg + m.xg)
    return out


def rate_clubs(sides, k=0.0, rounds=30):
    """Fits club xG = level(venue) x attack(club) x concede(opponent). `k`
    pulls each club toward 1 with the weight of k average matches."""
    level = {v: statistics.fmean(x for h, _, _, x in sides if h == v) for v in (True, False)}
    clubs = {c for _, c, _, _ in sides} | {o for _, _, o, _ in sides}
    attack, concede = dict.fromkeys(clubs, 1.0), dict.fromkeys(clubs, 1.0)
    middle = (level[True] + level[False]) / 2
    for _ in range(rounds):
        for table, own in ((attack, 1), (concede, 2)):
            got, due = Counter(), Counter()
            for side in sides:
                h, c, o, x = side
                other = concede[o] if own == 1 else attack[c]
                got[side[own]] += x
                due[side[own]] += level[h] * other
            for c in clubs:
                table[c] = (got[c] + k * middle) / (due[c] + k * middle)
            mean = statistics.fmean(table.values())
            for c in clubs:
                table[c] /= mean
        for v in level:
            level[v] = (sum(x for h, _, _, x in sides if h == v)
                        / sum(attack[c] * concede[o] for h, c, o, _ in sides if h == v))
    middle = (level[True] + level[False]) / 2
    return Ratings(level[True] / middle, level[False] / middle, attack, concede)


def season_ratings(matches):
    by = defaultdict(list)
    for (season, _, home), (_, club, opp, xg) in club_xg(matches).items():
        by[season].append((home, club, opp, xg))
    return {s: rate_clubs(sides) for s, sides in by.items()}


def exposure(m, r):
    """90s played, scaled by what venue and opponent alone would give."""
    return m.minutes / 90 * (r.home if m.home else r.away) * r.concede[m.opponent]


def slope(pairs):
    """OLS slope of y on x with an intercept; pairs of (x, y, weight)."""
    w = sum(p[2] for p in pairs)
    mx, my = sum(p[0] * p[2] for p in pairs) / w, sum(p[1] * p[2] for p in pairs) / w
    sxx = sum(p[2] * (p[0] - mx) ** 2 for p in pairs)
    return sum(p[2] * (p[0] - mx) * (p[1] - my) for p in pairs) / sxx


def resample(groups, figure, times=2000, seed=1):
    """95% range of figure(rows) when whole groups are drawn again."""
    rng = random.Random(seed)
    groups = list(groups)
    values = sorted(figure([row for g in rng.choices(groups, k=len(groups)) for row in g])
                    for _ in range(times))
    return values[int(times * 0.025)], values[int(times * 0.975) - 1]


def group(rows, key):
    out = defaultdict(list)
    for row in rows:
        out[key(row)].append(row)
    return out


def ols(rows, y):
    """Least squares by the normal equations."""
    n = len(rows[0])
    a = [[sum(r[i] * r[j] for r in rows) for j in range(n)]
         + [sum(r[i] * v for r, v in zip(rows, y))] for i in range(n)]
    for i in range(n):
        p = max(range(i, n), key=lambda q: abs(a[q][i]))
        a[i], a[p] = a[p], a[i]
        for q in range(n):
            if q != i:
                f = a[q][i] / a[i][i]
                a[q] = [u - f * v for u, v in zip(a[q], a[i])]
    return [a[i][n] / a[i][i] for i in range(n)]
