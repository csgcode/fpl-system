"""Is steadiness a lasting trait of a player? Started matches only.
uv run python -I docs/plans/floor-squad/traits.py <data folder>"""

import math
import random
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lib  # noqa: E402

DRAWS = 1000
rows = {s: [m for m in lib.load(sys.argv[1], s) if m["start"]] for s in lib.SEASONS}


def stats(points):
    n = len(points)
    return dict(n=n, mean=sum(points) / n, five=sum(p >= 5 for p in points) / n,
                blank=sum(p <= 2 for p in points) / n)


def residual(units, side, what):
    """What is left of a share after the straight line and curve on the mean, by position."""
    out = [0.0] * len(units)
    for pos in lib.SHAPE:
        idx = [i for i, u in enumerate(units) if u["pos"] == pos]
        if len(idx) < 8:
            continue
        xs = [[1.0, units[i][side]["mean"], units[i][side]["mean"] ** 2] for i in idx]
        beta = lib.least_squares(xs, [(units[i][side][what],) for i in idx], ridge=1e-6)[0]
        for i, x in zip(idx, xs):
            out[i] = units[i][side][what] - lib.dot(beta, x)
    return out


def slope(units, what):
    """Later share on earlier mean and earlier share, position levels removed: the weight on
    the earlier share."""
    def centred(side, k):
        g = defaultdict(list)
        for u in units:
            g[u["pos"]].append(u[side][k])
        return [u[side][k] - sum(g[u["pos"]]) / len(g[u["pos"]]) for u in units]
    xs = list(zip(centred("early", "mean"), centred("early", what)))
    return lib.least_squares(xs, [(y,) for y in centred("late", what)], ridge=1e-6)[0][1]


def ranged(units, f):
    rng = random.Random(7)
    people = defaultdict(list)
    for u in units:
        people[u["name"]].append(u)
    names, draws = sorted(people), []
    for _ in range(DRAWS):
        s = [u for _ in names for u in people[rng.choice(names)]]
        draws.append(f(s))
    draws = sorted(d for d in draws if not math.isnan(d))
    return f"{f(units):+.2f} ({draws[int(.025*len(draws))]:+.2f} to {draws[int(.975*len(draws))]:+.2f})"


def pairs(kind):
    out = []
    for i, s in enumerate(lib.SEASONS):
        a, b = defaultdict(list), defaultdict(list)
        pos = {}
        if kind == "halves":
            for m in rows[s]:
                (a if m["round"] <= 19 else b)[m["name"]].append(m["points"])
                pos[m["name"]] = m["pos"]
            need = 10
        elif kind == "odd and even":
            for k, m in enumerate(sorted(rows[s], key=lambda m: (m["name"], m["round"], m["fixture"]))):
                (a if k % 2 else b)[m["name"]].append(m["points"])
                pos[m["name"]] = m["pos"]
            need = 10
        else:
            if i + 1 == len(lib.SEASONS):
                break
            for m in rows[s]:
                a[m["name"]].append(m["points"])
            for m in rows[lib.SEASONS[i + 1]]:
                b[m["name"]].append(m["points"])
                pos[m["name"]] = m["pos"]
            need = 15
        out += [dict(name=n, pos=pos[n], early=stats(a[n]), late=stats(b[n]))
                for n in sorted(a) if len(a[n]) >= need and len(b.get(n, ())) >= need]
    return out


for kind in ("halves", "seasons", "odd and even"):
    units = pairs(kind)
    print(f"\n== {kind}: {len(units)} player pairs")
    for label, part in [("all", units)] + [(p, [u for u in units if u["pos"] == p]) for p in lib.SHAPE]:
        line = f"{label:4s} n {len(part):4d}"
        if label != "all":
            line += " | mean carries " + ranged(part, lambda us: lib.corr(
                [u["early"]["mean"] for u in us], [u["late"]["mean"] for u in us]))
        for what in ("five", "blank"):
            line += f" | {what} given mean " + ranged(part, lambda us, what=what: lib.corr(
                residual(us, "early", what), residual(us, "late", what)))
        print(line)
    for what in ("five", "blank"):
        print(f"  a 10-point higher earlier {what} share, same mean, goes with a later share higher by "
              f"(points): {ranged(units, lambda us, what=what: 10 * slope(us, what))}")

print("\n== worst case of regular starters (20+ starts in a season), started matches only")
print("season    pos    n | 25th percentile: 2+  3+  4+  5+ | median 5+ | 5+ in half the matches | mean of 4+ group")
good = defaultdict(set)
total = defaultdict(lambda: [0] * 7)
for s in lib.SEASONS:
    people, pos = defaultdict(list), {}
    for m in rows[s]:
        people[m["name"]].append(m["points"])
        pos[m["name"]] = m["pos"]
    for p in lib.SHAPE:
        c, names = [0] * 7, []
        for n, pts in people.items():
            if pos[n] != p or len(pts) < 20:
                continue
            o = sorted(pts)
            q, half = o[math.ceil(.25 * len(o)) - 1], o[math.ceil(.5 * len(o)) - 1]
            for j, ok in enumerate((True, q >= 2, q >= 3, q >= 4, q >= 5, half >= 5,
                                    sum(x >= 5 for x in o) >= len(o) / 2)):
                c[j] += ok
            if q >= 4:
                names.append(f"{n} ({sum(pts)/len(pts):.1f})")
            if q >= 3:
                good[s].add(n)
        total[p] = [a + b for a, b in zip(total[p], c)]
        print(f"{s}   {p}  {c[0]:3d} | {c[1]:3d} {c[2]:3d} {c[3]:3d} {c[4]:3d} | {c[5]:3d} | {c[6]:3d} | {names}")
print("all", dict(total))
for a, b in zip(lib.SEASONS, lib.SEASONS[1:]):
    regular = {n for n in good[a] if sum(m["name"] == n for m in rows[b]) >= 20}
    print(f"25th percentile of 3+ in {a}: {len(good[a])}; regular again in {b}: {len(regular)}; "
          f"3+ again: {len(regular & good[b])}")
