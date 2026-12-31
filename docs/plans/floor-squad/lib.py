"""Shared parts: past-season files, forecasts from earlier matches only, squad search, scoring."""

import csv
import math
import random
from collections import defaultdict
from pathlib import Path

SEASONS = ("2022-23", "2023-24", "2024-25", "2025-26")
TESTED = SEASONS[1:]
FIRST_ROUND = 4
DEFCON_FROM = "2025-26"  # the first season with points for defensive actions
POS = {"GK": "GKP", "GKP": "GKP", "DEF": "DEF", "MID": "MID", "FWD": "FWD"}
SHAPE = {"GKP": 2, "DEF": 5, "MID": 5, "FWD": 3}
MINIMUM = {"GKP": 1, "DEF": 3, "MID": 2, "FWD": 1}
GOAL = {"GKP": 10, "DEF": 6, "MID": 5, "FWD": 4}
BENCH, BENCH_GK = 0.10, 0.02
SPREAD_WEIGHT = 0.25
RULES = ("mean", "fives", "steady", "spread")


# ---------------------------------------------------------------- the files

def load(folder, season):
    """One dict per player and match, duplicates and assistant managers dropped, the club
    worked out from the fixture (the `team` column holds a later club after a transfer)."""
    folder = Path(folder)
    rows, seen = [], set()
    with open(folder / f"merged_gw_{season}.csv", encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            key = (r["element"], r["fixture"])
            if r["position"] not in POS or key in seen:
                continue
            seen.add(key)
            rows.append(r)
    with open(folder / f"teams_{season}.csv", encoding="utf-8", newline="") as f:
        clubs = {int(r["id"]): r["name"] for r in csv.DictReader(f)}
    sides = {}
    for r in rows:
        sides[r["fixture"], r["was_home"] == "True"] = clubs[int(r["opponent_team"])]
    no_xg = {rd for rd in {int(r["round"]) for r in rows}
             if sum(float(r["expected_goals"] or 0) for r in rows if int(r["round"]) == rd) == 0}
    out = []
    for r in rows:
        home, rd, minutes = r["was_home"] == "True", int(r["round"]), int(r["minutes"])
        pos, stand_in = POS[r["position"]], rd in no_xg
        need = 10 if pos == "DEF" else 12
        hit = pos != "GKP" and int(r.get("defensive_contribution") or 0) >= need
        out.append(dict(
            season=season, round=rd, fixture=int(r["fixture"]), el=int(r["element"]),
            name=r["name"], pos=pos, price=int(r["value"]), home=home,
            club=sides[r["fixture"], not home], opp=sides[r["fixture"], home],
            minutes=minutes, points=int(r["total_points"]),
            start=int(minutes >= 60) if stand_in else int(r["starts"]),
            xg=float(r["goals_scored"] if stand_in else r["expected_goals"]),
            xa=float(r["assists"] if stand_in else r["expected_assists"]),
            hit=int(hit), goals=int(r["goals_scored"]),
            played=minutes > 0 or int(r["yellow_cards"]) > 0 or int(r["red_cards"]) > 0))
    return out


# ------------------------------------------------------------- the forecast

FAST, SLOW, MATCH, CLUB = 0.6, 0.9, 0.95, 0.93
TARGETS = ("pts", "five", "three", "square")


class Player:
    __slots__ = ("fast", "slow", "last", "mins", "xg", "xa", "w", "p", "five", "sq", "dw", "dh")

    def __init__(self):
        self.fast = self.slow = self.last = 0.0
        self.mins = self.xg = self.xa = self.w = self.p = self.five = self.sq = 0.0
        self.dw = self.dh = 0.0


class State:
    """Everything known before a round. `update` adds a finished round."""

    def __init__(self):
        self.players = defaultdict(Player)
        self.club = {}
        self.avg = {p: dict(mins=9000.0, xg=x * 100, xa=a * 100, w=100.0, p=300.0, five=25.0,
                            sq=1600.0, dw=20.0, dh=20 * d)
                    for p, x, a, d in (("GKP", 0, 0, 0), ("DEF", .04, .05, .2),
                                       ("MID", .15, .13, .1), ("FWD", .35, .1, 0))}
        self.clubs_now = set()

    def new_season(self, clubs):
        for c in clubs:
            if c not in self.clubs_now:
                self.club[c] = [0.8, 1.2]
        self.clubs_now = set(clubs)

    def features(self, m, has_defcon):
        s, a = self.players[m["name"]], self.avg[m["pos"]]
        att, _ = self.club[m["club"]]
        lam_for = 1.4 * att * self.club[m["opp"]][1] * (1.1 if m["home"] else 0.9)
        lam_ag = 1.4 * self.club[m["club"]][1] * self.club[m["opp"]][0] * (0.9 if m["home"] else 1.1)
        k = 500.0
        xg = (s.xg + k * a["xg"] / a["mins"]) / (s.mins + k)
        xa = (s.xa + k * a["xa"] / a["mins"]) / (s.mins + k)
        attack = 90 * (GOAL[m["pos"]] * xg + 3 * xa) * lam_for / (1.4 * att)
        own = [(getattr(s, f) + 6 * a[f] / a["w"]) / (s.w + 6) for f in ("p", "five", "sq")]
        spread = math.sqrt(max(own[2] - own[0] ** 2, 0.1))
        dc = (s.dh + 6 * a["dh"] / a["dw"]) / (s.dw + 6) if has_defcon else 0.0
        return ([1.0, s.fast, s.slow, s.last, s.fast * s.slow],
                [attack, math.exp(-lam_ag), lam_ag, own[0], own[1], spread], dc)

    def update(self, rows, has_defcon):
        goals, sides = defaultdict(float), {}
        for m in rows:
            s, a = self.players[m["name"]], self.avg[m["pos"]]
            s.fast = FAST * s.fast + (1 - FAST) * m["start"]
            s.slow = SLOW * s.slow + (1 - SLOW) * m["start"]
            s.last = float(m["start"])
            goals[m["fixture"], m["club"]] += m["xg"]
            sides[m["fixture"], m["club"]] = (m["opp"], m["home"])
            if not m["minutes"]:
                continue
            for f, v in (("mins", m["minutes"]), ("xg", m["xg"]), ("xa", m["xa"])):
                setattr(s, f, MATCH * getattr(s, f) + v)
                a[f] += v
            if m["start"]:
                y = m["points"] - 2 * m["hit"]
                for f, v in (("w", 1), ("p", y), ("five", y >= 5), ("sq", y * y)):
                    setattr(s, f, MATCH * getattr(s, f) + v)
                    a[f] += v
                if has_defcon:
                    s.dw, s.dh = MATCH * s.dw + 1, MATCH * s.dh + m["hit"]
                    a["dw"] += 1
                    a["dh"] += m["hit"]
        old = {c: tuple(v) for c, v in self.club.items()}
        for (fx, c), (opp, home) in sides.items():
            edge = 1.1 if home else 0.9
            got = goals[fx, c] / 1.4 / edge
            self.club[c][0] = CLUB * self.club[c][0] + (1 - CLUB) * got / old[opp][1]
            self.club[opp][1] = CLUB * self.club[opp][1] + (1 - CLUB) * got / old[c][0]


def solve(a, b):
    """Linear equations a x = b_j for several right-hand sides, with pivoting."""
    n = len(a)
    m = [row[:] + [col[i] for col in b] for i, row in enumerate(a)]
    for i in range(n):
        p = max(range(i, n), key=lambda r: abs(m[r][i]))
        m[i], m[p] = m[p], m[i]
        for r in range(n):
            if r != i:
                f = m[r][i] / m[i][i]
                if f:
                    m[r] = [x - f * y for x, y in zip(m[r], m[i])]
    return [[m[i][n + j] / m[i][i] for i in range(n)] for j in range(len(b))]


def least_squares(xs, ys, ridge=1.0):
    n = len(xs[0])
    a = [[0.0] * n for _ in range(n)]
    b = [[0.0] * n for _ in ys[0]]
    for x, y in zip(xs, ys):
        for i, xi in enumerate(x):
            if xi:
                row = a[i]
                for j in range(i, n):
                    row[j] += xi * x[j]
                for t, yt in enumerate(y):
                    b[t][i] += xi * yt
    for i in range(n):
        a[i][i] += ridge
        for j in range(i):
            a[i][j] = a[j][i]
    return solve(a, b)


def dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def by_round(rows):
    out = defaultdict(list)
    for m in rows:
        out[m["round"]].append(m)
    return dict(sorted(out.items()))


def design(q, z):
    return [1.0, q] + [q * v for v in z]


class Model:
    """Coefficients fitted on whole earlier seasons only."""

    def __init__(self, sample):
        self.start = least_squares([x for x, *_ in sample], [(m["start"],) for *_, m in sample])[0]
        self.coef = {}
        for pos in SHAPE:
            part = [(x, z, m) for x, z, _, m in sample if m["pos"] == pos]
            xs = [design(self.q(x), z) for x, z, _ in part]
            ys = []
            for *_, m in part:
                y = m["points"] - 2 * m["hit"]
                ys.append((y, y >= 5, y >= 3, y * y))
            self.coef[pos] = least_squares(xs, ys)

    def q(self, x):
        return min(max(dot(self.start, x), 0.0), 0.97)

    def predict(self, pos, x, z, dc):
        q = self.q(x)
        d = design(q, z)
        pts, five, three, square = (dot(c, d) for c in self.coef[pos])
        five = min(max(five, 0.0), 1.0)
        three = min(max(three, five), 1.0)
        var = max(square - pts * pts, 0.3)
        h = q * dc
        return (q, pts + 2 * h, five + dc * (three - five), var + 4 * h * (1 - h))


def season_forecasts(folder, horizon=6, change=None, seasons=SEASONS):
    """{(season, round): {el: player}} for the tested seasons. A player's `f[k]` is
    (start chance, mean, chance of 5+, variance) for round + k. `change(season, rows)` may
    alter the rows first; the leak test uses it."""
    state, sample, out = State(), [], {}
    for season in seasons:
        rows = load(folder, season)
        if change:
            rows = change(season, rows)
        rounds = by_round(rows)
        has_defcon = season >= DEFCON_FROM
        state.new_season(sorted({m["club"] for m in rows}))
        model = Model(sample) if sample else None
        # Fixtures are published ahead: club and opponent by round, nothing else.
        plan = {(rd, m["club"], m["fixture"]): (m["opp"], m["home"])
                for rd, ms in rounds.items() for m in ms}
        games = defaultdict(list)
        for (rd, club, _), v in sorted(plan.items(), key=lambda i: i[0]):
            games[rd, club].append(v)
        fresh = []
        for rd, ms in rounds.items():
            people = {}
            for m in ms:
                x, z, dc = state.features(m, has_defcon)
                if state.players[m["name"]].slow > 0.02:
                    fresh.append((x, z, dc, m))
                people.setdefault(m["el"], m)
            if model:
                week = {}
                for el, m in people.items():
                    f = []
                    for k in range(horizon):
                        parts = []
                        for opp, home in games.get((rd + k, m["club"]), ()):
                            x, z, dc = state.features({**m, "opp": opp, "home": home}, has_defcon)
                            parts.append(model.predict(m["pos"], x, z, dc))
                        f.append((max((p[0] for p in parts), default=0.0),
                                  *(sum(p[i] for p in parts) for i in (1, 2, 3))))
                    if any(v[0] >= 0.2 for v in f):
                        week[el] = dict(el=el, name=m["name"], pos=m["pos"], club=m["club"],
                                        price=m["price"], f=f)
                out[season, rd] = week
            state.update(ms, has_defcon)
        sample += fresh
    return out


def results(folder, seasons=TESTED):
    """{(season, round): {el: (points, played)}}, a double gameweek added up."""
    out = {}
    for season in seasons:
        for rd, ms in by_round(load(folder, season)).items():
            r = {}
            for m in ms:
                p, a = r.get(m["el"], (0, False))
                r[m["el"]] = (p + m["points"], a or m["played"])
            out[season, rd] = r
    return out


def value(rule, f, weight=SPREAD_WEIGHT):
    _, mean, five, var = f
    if rule == "mean":
        return mean
    if rule == "fives":
        return five
    if rule == "steady":
        return mean - weight * math.sqrt(var)
    if rule == "spread":
        return mean + weight * math.sqrt(var)
    if rule == "worst":
        return -mean
    raise ValueError(rule)


# ----------------------------------------------------------------- the search

def grade(squad, v, pos):
    """Best eleven plus the captain again plus a small weight for the bench."""
    g = {p: [] for p in SHAPE}
    for i in squad:
        g[pos[i]].append(v[i])
    for x in g.values():
        x.sort(reverse=True)
    d, m, f, k = g["DEF"], g["MID"], g["FWD"], g["GKP"]
    rest = sorted(d[3:] + m[2:] + f[1:], reverse=True)
    return (k[0] + sum(d[:3]) + sum(m[:2]) + f[0] + sum(rest[:4]) + max(k[0], d[0], m[0], f[0])
            + BENCH * sum(rest[4:]) + BENCH_GK * k[1])


def lineup(squad, v, pos):
    """(eleven, bench in order, captain, vice)."""
    g = {p: sorted((i for i in squad if pos[i] == p), key=lambda i: (-v[i], i)) for p in SHAPE}
    eleven = g["GKP"][:1] + g["DEF"][:3] + g["MID"][:2] + g["FWD"][:1]
    rest = sorted(g["DEF"][3:] + g["MID"][2:] + g["FWD"][1:], key=lambda i: (-v[i], i))
    eleven += rest[:4]
    captain, vice = sorted(eleven, key=lambda i: (-v[i], i))[:2]
    return eleven, g["GKP"][1:] + rest[4:], captain, vice


def _relaxed(cands, v, price, mu, forms):
    """Best squad at a price of `mu` per tenth, club limit ignored: (value, squad)."""
    table = {}
    for p, ids in cands.items():
        w = BENCH_GK if p == "GKP" else BENCH
        n = SHAPE[p]
        best = {(0, 0, 0): (0.0, ())}
        for i in ids:
            cost, val = mu * price[i], v[i]
            new = dict(best)
            for (s, b, c), (t, sq) in best.items():
                if s + b == n:
                    continue
                steps = [((s + 1, b, c), val - cost), ((s, b + 1, c), w * val - cost)]
                if c == 0:
                    steps.append(((s + 1, b, 1), 2 * val - cost))
                for key, gain in steps:
                    if key[1] > n - MINIMUM[p]:
                        continue
                    if key not in new or t + gain > new[key][0]:
                        new[key] = (t + gain, sq + (i,))
            best = new
        table[p] = {(s, c): x for (s, b, c), x in best.items() if s + b == n}
    top = None
    for form in forms:
        for who in SHAPE:
            t, sq = 0.0, ()
            for p, s in form.items():
                x = table[p].get((s, 1 if p == who else 0))
                if x is None:
                    break
                t, sq = t + x[0], sq + x[1]
            else:
                if top is None or t > top[0]:
                    top = (t, sq)
    return top


FORMS = [dict(GKP=1, DEF=d, MID=m, FWD=10 - d - m) for d in (3, 4, 5) for m in (2, 3, 4, 5)
         if 1 <= 10 - d - m <= 3]


def best_squad(pool, v, budget=1000):
    """(squad, value, upper bound). The bound ignores the club limit and prices the budget, so
    value / bound shows how far from perfect the search can be at worst."""
    pos = {i: p["pos"] for i, p in pool.items()}
    price = {i: p["price"] for i, p in pool.items()}
    club = {i: p["club"] for i, p in pool.items()}
    cands, slim = {}, {}
    for p, n in SHAPE.items():
        ids = sorted((i for i in pool if pos[i] == p), key=lambda i: (price[i], -v[i], i))
        for keep, target in ((n, slim), (n + 4, cands)):
            kept = []
            for i in ids:
                if sum(v[j] >= v[i] for j in kept) < keep:
                    kept.append(i)
            target[p] = kept
    lo, hi, bound, starts = 0.0, 0.2, math.inf, []
    scale = max(v.values()) or 1.0
    hi *= abs(scale) / 6
    for _ in range(12):
        mu = (lo + hi) / 2
        t, sq = _relaxed(slim, v, price, mu, FORMS)
        cost = sum(price[i] for i in sq)
        bound = min(bound, t + mu * budget)
        starts.append((abs(cost - budget), sq))
        lo, hi = (mu, hi) if cost > budget else (lo, mu)
    starts.sort(key=lambda s: s[0])
    top = None
    for sq in list(dict.fromkeys(tuple(sorted(s)) for _, s in starts))[:5]:
        squad = _legal(list(sq), cands, v, pos, price, club, budget)
        if squad is None:
            continue
        squad, val = _climb(squad, cands, v, pos, price, club, budget)
        if top is None or val > top[1]:
            top = (squad, val)
    return top[0], top[1], bound


def _counts(squad, club):
    c = defaultdict(int)
    for i in squad:
        c[club[i]] += 1
    return c


def _legal(squad, cands, v, pos, price, club, budget):
    """Swap players until the club limit and the budget hold, losing least value."""
    for _ in range(40):
        c = _counts(squad, club)
        over = [t for t, n in c.items() if n > 3]
        cost = sum(price[i] for i in squad)
        if not over and cost <= budget:
            return squad
        best = None
        for i in squad:
            if over and club[i] not in over:
                continue
            for j in cands[pos[i]]:
                same = club[j] == club[i]
                if j in squad or (same and over) or (not same and c[club[j]] >= 3):
                    continue
                if not over and price[j] >= price[i]:
                    continue
                loss = v[i] - v[j]
                if not over:
                    loss = max(loss, 1e-6) / (price[i] - price[j])
                if best is None or loss < best[0]:
                    best = (loss, i, j)
        if best is None:
            return None
        squad = [best[2] if i == best[1] else i for i in squad]
    return None


def _climb(squad, cands, v, pos, price, club, budget):
    now = grade(squad, v, pos)
    while True:
        cost, c = sum(price[i] for i in squad), _counts(squad, club)
        best = None
        for i in squad:
            rest = [k for k in squad if k != i]
            for j in cands[pos[i]]:
                if (j in squad or cost - price[i] + price[j] > budget
                        or c[club[j]] - (club[i] == club[j]) >= 3):
                    continue
                t = grade(rest + [j], v, pos)
                if t > now + 1e-9 and (best is None or t > best[0]):
                    best = (t, rest + [j])
        if best is None:
            best = _pairs(squad, now, cost, c, cands, v, pos, price, club, budget)
        if best is None:
            return squad, now
        now, squad = best


def _pairs(squad, now, cost, c, cands, v, pos, price, club, budget):
    """The best legal double swap among those whose summed player gain could pay."""
    eleven, *_ = lineup(squad, v, pos)
    weight = {i: 1.0 if i in eleven else BENCH for i in squad}
    ups, downs = [], []
    for i in squad:
        for j in cands[pos[i]]:
            if j in squad:
                continue
            gain = weight[i] * (v[j] - v[i])
            (ups if price[j] > price[i] else downs).append((gain, price[j] - price[i], i, j))
    ups.sort(reverse=True)
    downs.sort(reverse=True)
    tries = []
    for g1, p1, i, j in ups[:60]:
        for g2, p2, a, b in downs[:60]:
            if g1 + g2 > -0.15 * abs(g1) and a != i and b != j and cost + p1 + p2 <= budget:
                tries.append((g1 + g2, i, j, a, b))
    tries.sort(reverse=True)
    best = None
    for _, i, j, a, b in tries[:250]:
        new = [k for k in squad if k not in (i, a)] + [j, b]
        if max(_counts(new, club).values()) > 3:
            continue
        t = grade(new, v, pos)
        if t > now + 1e-9 and (best is None or t > best[0]):
            best = (t, new)
    return best


# ---------------------------------------------------------------- the scoring

def score(eleven, bench, captain, vice, res, pos):
    """(points, by player with the armband counted). FPL's substitutions, no chip."""
    none = (0, False)
    final, waiting = list(eleven), [i for i in bench if res.get(i, none)[1]]
    n = defaultdict(int)
    for i in eleven:
        n[pos[i]] += 1
    for k, out in enumerate(eleven):
        if res.get(out, none)[1]:
            continue
        for into in waiting:
            a, b = pos[out], pos[into]
            if (a == "GKP") != (b == "GKP") or (a != b and n[a] - 1 < MINIMUM[a]):
                continue
            n[a] -= 1
            n[b] += 1
            final[k] = into
            waiting.remove(into)
            break
    arm = next((i for i in (captain, vice) if res.get(i, none)[1]), None)
    by = {i: res.get(i, none)[0] * (2 if i == arm else 1) for i in final}
    return sum(by.values()), by, arm


def thinned(pool, key, share=0.3):
    """The pool without a random `share` of its players: the same loss for every rule."""
    rng = random.Random(repr(key))
    return {i: p for i, p in sorted(pool.items()) if rng.random() >= share}


# ----------------------------------------------------------------- the ranges

T95 = {10: 2.228, 12: 2.179, 20: 2.086, 30: 2.042, 60: 2.0, 100: 1.984}


def interval(xs):
    """(mean, low, high) from one value per week."""
    n = len(xs)
    m = sum(xs) / n
    se = math.sqrt(sum((x - m) ** 2 for x in xs) / (n - 1) / n)
    t = T95[max((k for k in T95 if k <= n - 1), default=10)]
    return m, m - t * se, m + t * se


def show(xs, scale=1, dp=1):
    m, lo, hi = interval(xs)
    return f"{scale * m:+.{dp}f} ({scale * lo:+.{dp}f} to {scale * hi:+.{dp}f})"


def ranks(xs):
    order = sorted(range(len(xs)), key=lambda i: xs[i])
    out = [0.0] * len(xs)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and xs[order[j + 1]] == xs[order[i]]:
            j += 1
        for k in range(i, j + 1):
            out[order[k]] = (i + j) / 2
        i = j + 1
    return out


def corr(a, b):
    n = len(a)
    ma, mb = sum(a) / n, sum(b) / n
    sab = sum((x - ma) * (y - mb) for x, y in zip(a, b))
    saa, sbb = sum((x - ma) ** 2 for x in a), sum((y - mb) ** 2 for y in b)
    return sab / math.sqrt(saa * sbb) if saa and sbb else float("nan")
