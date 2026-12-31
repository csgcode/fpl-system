"""The four rules, week by week. Needs the forecasts saved by forecast.py.
uv run python -I docs/plans/floor-squad/squads.py <work folder>"""

import pickle
import random
import sys
from multiprocessing import Pool
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lib  # noqa: E402

THIN = 20
DOSES = (0.1, 0.25, 0.5, 1.0)
CAPTAINS = lib.RULES
WORK = Path(sys.argv[1])
FC, RES = pickle.loads((WORK / "forecasts.pkl").read_bytes())
WEEKS = [k for k in FC if k[1] >= lib.FIRST_ROUND]
HOLD = 6


def values(rule, pool, k=0, key=None):
    if rule == "random":
        rng = random.Random(repr(("random", key)))
        return {i: rng.random() * 6 for i in sorted(pool)}
    if rule == "same":  # the first rule under another name: the no-change control
        rule = "mean"
    name, _, dose = rule.partition(":")
    w = float(dose) if dose else lib.SPREAD_WEIGHT
    return {i: lib.value(name, p["f"][k], w) for i, p in pool.items()}


def play(squad, v, week, pos, captain_by=None):
    eleven, bench, cap, vice = lib.lineup(squad, v, pos)
    if captain_by:
        cap, vice = sorted(eleven, key=lambda i: (-captain_by[i], i))[:2]
    pts, by, arm = lib.score(eleven, bench, cap, vice, RES[week], pos)
    f = {i: FC[week][i]["f"][0] if i in FC[week] else (0, 0, 0, .3) for i in squad}
    mean = sum(f[i][1] for i in eleven) + f[cap][1]
    var = sum(f[i][3] for i in eleven) + 3 * f[cap][3]
    return dict(points=pts, by=by, arm=arm, eleven=eleven, bench=bench, cap=cap, vice=vice,
                mean=mean, sd=var ** .5, squad=squad)


def one(job):
    week, thin = job
    pool = FC[week] if thin is None else lib.thinned(FC[week], (week, thin))
    pool = {i: p for i, p in pool.items() if p["f"][0][0] >= 0.2}
    pos = {i: p["pos"] for i, p in pool.items()}
    out, gaps = {}, {}
    rules = [*lib.RULES, "same", "worst", "random",
             *(f"{r}:{d}" for r in ("steady", "spread") for d in DOSES if d != lib.SPREAD_WEIGHT)]
    for rule in rules:
        v = values(rule, pool, key=job)
        squad, val, bound = lib.best_squad(pool, v)
        assert sum(pool[i]["price"] for i in squad) <= 1000 and len(set(squad)) == 15
        assert max(lib._counts(squad, {i: p["club"] for i, p in pool.items()}).values()) <= 3
        out[rule] = play(squad, v, week, pos)
        gaps[rule] = (bound - val) / abs(bound)
        if rule in lib.RULES:
            for c in CAPTAINS:
                out[rule, c] = play(squad, v, week, pos, values(c, pool))
    return job, out, gaps


def held(start):
    """Squads chosen on six weeks together and kept; lineup picked anew each week."""
    season, rd = start
    pool, out = FC[start], []
    for rule in (*lib.RULES, "worst"):
        v = {i: sum(values(rule, {i: p}, k)[i] for k in range(HOLD) if p["f"][k][0] > 0)
             for i, p in pool.items()}
        squad, *_ = lib.best_squad(pool, v)
        for k in range(HOLD):
            week = (season, rd + k)
            if week not in FC:
                continue
            now = {i: FC[week][i] if i in FC[week] else
                   {**pool[i], "f": [(0.0, 0.0, 0.0, 0.3)]} for i in squad}
            out.append((week, start, rule, play(squad, values(rule, now), week,
                                                {i: pool[i]["pos"] for i in squad})))
    return out


def summary(points):
    n = len(points)
    share = lambda f: 100 * sum(map(f, points)) / n  # noqa: E731
    m = sum(points) / n
    sd = (sum((p - m) ** 2 for p in points) / n) ** .5
    return (f"mean {m:5.1f} sd {sd:4.1f} | 70+ {share(lambda p: p >= 70):5.1f}% "
            f"60+ {share(lambda p: p >= 60):5.1f}% <50 {share(lambda p: p < 50):5.1f}%")


def per_week(rows, rule, f):
    """One value per week: the average over that week's squads."""
    g = {}
    for week, r in rows:
        g.setdefault(week, []).append(float(f(r[rule]["points"])))
    return {w: sum(x) / len(x) for w, x in g.items()}


MEASURES = (("mean points", lambda p: p, 1), ("70+ pp", lambda p: p >= 70, 100),
            ("60+ pp", lambda p: p >= 60, 100), ("<50 pp", lambda p: p < 50, 100))


def compare(rows, rule, base="mean"):
    parts = []
    for name, f, scale in MEASURES:
        a, b = per_week(rows, rule, f), per_week(rows, base, f)
        parts.append(f"{name} {lib.show([a[w] - b[w] for w in a], scale)}")
    return " | ".join(parts)


def table(title, rows, rules):
    print(f"\n== {title}: {len({w for w, _ in rows})} weeks, {len(rows)} squads per rule")
    for r in rules:
        print(f"{str(r):22s} {summary([x[r]['points'] for _, x in rows])} | forecast mean "
              f"{sum(x[r]['mean'] for _, x in rows)/len(rows):.1f} sd {sum(x[r]['sd'] for _, x in rows)/len(rows):.1f}")
    for r in rules[1:]:
        print(f"  {str(r):20s} less {rules[0]}: {compare(rows, r, rules[0])}")


def search_check():
    """Restarts from random squads: does a longer search find anything better?"""
    better, n, worst = 0, 0, 0.0
    for week in WEEKS[::7]:
        pool = {i: p for i, p in FC[week].items() if p["f"][0][0] >= 0.2}
        pos, price, club = ({i: p[k] for i, p in pool.items()} for k in ("pos", "price", "club"))
        for rule in lib.RULES:
            v = values(rule, pool)
            _, val, _ = lib.best_squad(pool, v)
            cands = {p: sorted((i for i in pool if pos[i] == p), key=lambda i: -v[i])[:60]
                     + sorted((i for i in pool if pos[i] == p), key=lambda i: price[i])[:8]
                     for p in lib.SHAPE}
            cands = {p: list(dict.fromkeys(c)) for p, c in cands.items()}
            rng = random.Random(repr((week, rule)))
            top = val
            for _ in range(6):
                sq = [i for p, k in lib.SHAPE.items() for i in rng.sample(cands[p], k)]
                sq = lib._legal(sq, cands, v, pos, price, club, 1000)
                if sq:
                    top = max(top, lib._climb(sq, cands, v, pos, price, club, 1000)[1])
            n += 1
            better += top > val + 1e-6
            worst = max(worst, (top - val) / val)
    print(f"search check: {n} cases, a longer search was better in {better}, at most by {100*worst:.2f}%")


if __name__ == "__main__":
    jobs = [(w, t) for t in (None, *range(THIN)) for w in WEEKS]
    with Pool(5) as p:
        done = p.map(one, jobs, chunksize=20)
        kept = [x for part in p.map(held, WEEKS, chunksize=5) for x in part]
    full = [(w, o) for (w, t), o, _ in done if t is None]
    thin = [(w, o) for (w, t), o, _ in done if t is not None]
    hold = {}
    for week, start, rule, r in kept:
        hold.setdefault((week, start), {})[rule] = r
    hold = [(w, o) for (w, _), o in sorted(hold.items())]
    (WORK / "squads.pkl").write_bytes(pickle.dumps((full, thin, hold)))

    for r in lib.RULES:
        g = sorted(x[r] for *_, x in done)
        print(f"search gap to the upper bound, {r}: median {100*g[len(g)//2]:.2f}%, 90th {100*g[int(.9*len(g))]:.2f}%")
    search_check()
    table("PLANNED one squad a week, all players", full, [*lib.RULES, "same", "random", "worst"])
    table("20 squads a week, a random 30% of players removed", thin, [*lib.RULES, "same", "random", "worst"])
    table("squads held six weeks, lineup picked weekly", hold, [*lib.RULES, "worst"])
    for s in lib.TESTED:
        table(f"season {s}, thinned", [x for x in thin if x[0][0] == s], list(lib.RULES))
    table("EXPLORATORY strength of the spread weight, thinned", thin,
          ["mean", *(f"steady:{d}" if d != .25 else "steady" for d in reversed(DOSES)),
           *(f"spread:{d}" if d != .25 else "spread" for d in DOSES)])
    table("EXPLORATORY captain rule on the highest-mean squad, thinned", thin,
          [("mean", c) for c in CAPTAINS])
    table("EXPLORATORY captain rule on the highest-mean squad, all players", full,
          [("mean", c) for c in CAPTAINS])
    table("EXPLORATORY squad rule with the captain by mean, thinned", thin,
          [(r, "mean") for r in lib.RULES])
    same = sum(set(o["mean"]["squad"]) == set(o["steady"]["squad"]) for _, o in full)
    print("\nplayers in common with the highest-mean squad (of 15):",
          {r: round(sum(len(set(o["mean"]["squad"]) & set(o[r]["squad"])) for _, o in full) / len(full), 1)
           for r in lib.RULES}, "identical steady:", same,
          "same captain:", {r: round(sum(o["mean"]["cap"] == o[r]["cap"] for _, o in full) / len(full), 2)
                            for r in lib.RULES})
