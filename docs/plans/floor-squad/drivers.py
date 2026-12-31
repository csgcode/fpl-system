"""What makes a 70+ week, when spread helps, and the size of each possible change.
uv run python -I docs/plans/floor-squad/drivers.py <data folder> <work folder>"""

import math
import pickle
import random
import sys
from multiprocessing import Pool
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lib  # noqa: E402

WORK = Path(sys.argv[2])
FC, RES = pickle.loads((WORK / "forecasts.pkl").read_bytes())
WEEKS = [k for k in FC if k[1] >= lib.FIRST_ROUND]
VARIED = 150
NONE = (0, False)


def phi(z):
    return math.exp(-z * z / 2) / math.sqrt(2 * math.pi)


def varied(week):
    """Good but different squads: forecasts blurred, and leaning to steady or to spread."""
    pool = {i: p for i, p in FC[week].items() if p["f"][0][0] >= 0.2}
    pos = {i: p["pos"] for i, p in pool.items()}
    rng, out = random.Random(repr(week)), []
    for _ in range(VARIED):
        lean, blur = rng.uniform(-1, 1), rng.uniform(0, 1.5)
        v = {i: p["f"][0][1] + lean * math.sqrt(p["f"][0][3]) + rng.gauss(0, blur)
             for i, p in sorted(pool.items())}
        eleven, bench, cap, vice = lib.lineup(lib.best_squad(pool, v)[0], v, pos)
        f = {i: pool[i]["f"][0] for i in eleven}
        out.append((sum(x[1] for x in f.values()) + f[cap][1],
                    math.sqrt(sum(x[3] for x in f.values()) + 3 * f[cap][3]),
                    lib.score(eleven, bench, cap, vice, RES[week], pos)[0]))
    return week, out


def flip(sets):
    print("\n== when does spread help? Within a week, equal forecast mean, chance of T+ points")
    sd = [s for _, o in sets for _, s, _ in o]
    print(f"{len(sd)} squads; forecast sd from {min(sd):.1f} to {max(sd):.1f}")
    bias = lib.interval([sum(p - m for m, _, p in o) / len(o) for _, o in sets])
    print("actual less forecast mean, per week:", "%.1f (%.1f to %.1f)" % bias)
    extra = bias[0]
    xs, ys = [], []
    for _, o in sets:
        am, bs, cp = (sum(c) / len(o) for c in zip(*o))
        xs += [(m - am, s - bs) for m, s, _ in o]
        ys += [(p - cp,) for *_, p in o]
    print("within a week, points gained per point of forecast mean %.2f, per point of spread %.2f"
          % tuple(lib.least_squares(xs, ys, ridge=1e-6)[0]))
    sets = [(w, [(m + extra, s, p) for m, s, p in o]) for w, o in sets]
    print("T less expected score (forecast mean plus that difference) | squads | actual share at T+ | change in that chance, points, for "
          "1 point more spread | normal curve says")
    bands = [(-25, -15), (-15, -10), (-10, -5), (-5, 0), (0, 5), (5, 10), (10, 15), (15, 25), (25, 35)]
    for lo, hi in bands:
        hits = tot = 0
        theory, slopes = [], []
        for _, o in sets:
            xs, ys = [], []
            for t in range(30, 111, 2):
                part = [(m, s, float(p >= t)) for m, s, p in o if lo <= t - m < hi]
                if len(part) < 10:
                    continue
                am, bs, cy = (sum(c) / len(part) for c in zip(*part))
                xs += [(m - am, s - bs) for m, s, _ in part]
                ys += [(y - cy,) for *_, y in part]
                hits += sum(y for *_, y in part)
                tot += len(part)
                theory += [(t - m) / s / s * phi((t - m) / s) for m, s, _ in part[:5]]
            if len(xs) > 100:
                slopes.append((xs, ys))
        # One slope over all weeks; the range leaves out one week at a time.
        parts = [(sum(x[i] * x[j] for x in xs) , i, j, w) for w, (xs, _) in enumerate(slopes)
                 for i, j in ((0, 0), (0, 1), (1, 1))]
        a = [[[0.0, 0.0], [0.0, 0.0]] for _ in slopes]
        for val, i, j, w in parts:
            a[w][i][j] = a[w][j][i] = val
        b = [[sum(x[i] * y[0] for x, y in zip(xs, ys)) for i in (0, 1)] for xs, ys in slopes]

        def fit(skip=None):
            m = [[sum(a[w][i][j] for w in range(len(a)) if w != skip) for j in (0, 1)] for i in (0, 1)]
            r = [sum(b[w][i] for w in range(len(b)) if w != skip) for i in (0, 1)]
            return (m[0][0] * r[1] - m[0][1] * r[0]) / (m[0][0] * m[1][1] - m[0][1] ** 2)
        est, n = fit(), len(slopes)
        se = math.sqrt((n - 1) / n * sum((fit(w) - est) ** 2 for w in range(n)))
        print(f"  {lo:+3d} to {hi:+3d} | {tot:6d} | {100*hits/tot:5.1f}% | {100*est:+.2f} "
              f"({100*(est-2*se):+.2f} to {100*(est+2*se):+.2f}) | {100*sum(theory)/len(theory):+.2f}")


def raw(r, week, i):
    return RES[week].get(i, NONE)[0]


def drivers(name, rows):
    print(f"\n== what a 70+ week is made of: {name}")
    data = []
    for week, r in rows:
        pts = {i: raw(r, week, i) for i in r["by"]}
        arm = pts.get(r["arm"], 0)
        top = sorted(pts.values(), reverse=True)
        data.append(dict(points=r["points"], forecast=r["mean"], captain=2 * arm, others=r["points"] - 2 * arm,
                         best=top[0], fives=sum(p >= 5 for p in top), hauls=sum(p >= 10 for p in top),
                         blanks=sum(p <= 2 for p in top),
                         haul_pts=sum(p for p in top if p >= 10), mid_pts=sum(p for p in top if 5 <= p < 10),
                         low_pts=sum(p for p in top if p < 5), extra=arm))
    good, rest = [d for d in data if d["points"] >= 70], [d for d in data if d["points"] < 70]
    keys = ("points", "forecast", "captain", "others", "best", "fives", "hauls", "blanks",
            "haul_pts", "mid_pts", "low_pts", "extra")
    av = lambda ds, k: sum(d[k] for d in ds) / len(ds)  # noqa: E731
    print(f"n {len(data)}, at 70+ {len(good)}")
    for k in keys:
        print(f"  {k:9s} 70+ weeks {av(good, k):5.1f} | other weeks {av(rest, k):5.1f}")
    mt = av(data, "points")
    var = sum((d["points"] - mt) ** 2 for d in data)
    cov = {k: sum((d[k] - av(data, k)) * (d["points"] - mt) for d in data) / var for k in keys}
    print("  share of the week-to-week swing: captain's doubled score %.0f%%, the other ten %.0f%%" % (
        100 * cov["captain"], 100 * cov["others"]))
    print("  or: armband extra %.0f%%, hauls of 10+ %.0f%%, scores of 5-9 %.0f%%, scores under 5 %.0f%%" % (
        100 * cov["extra"], 100 * cov["haul_pts"], 100 * cov["mid_pts"], 100 * cov["low_pts"]))
    print("  forecast mean against points: corr %.2f" % lib.corr([d["forecast"] for d in data], mt_list(data)))
    n = len(good)
    print("  of the 70+ weeks: captain 10+ raw %.0f%%; at least one haul %.0f%%; two or more hauls %.0f%%; "
          "no haul %.0f%%; six or more players on 5+ %.0f%%" % tuple(100 * sum(f(d) for d in good) / n for f in (
              lambda d: d["extra"] >= 10, lambda d: d["hauls"] >= 1, lambda d: d["hauls"] >= 2,
              lambda d: d["hauls"] == 0, lambda d: d["fives"] >= 6)))
    print("  still 70+ if the captain had brought 2 points (4 doubled): %.0f%%; if the best player had brought 2: %.0f%%" % (
        100 * sum(d["points"] - d["captain"] + 4 >= 70 for d in good) / n,
        100 * sum(d["points"] - (d["best"] - 2) * (2 if d["extra"] == d["best"] else 1) >= 70 for d in good) / n))
    for label, f in (("players on 5+", "fives"), ("hauls", "hauls")):
        print(f"  chance of 70+ by {label}:", {k: f"{100*sum(d['points'] >= 70 for d in p)/len(p):.0f}% of {len(p)}"
              for k in sorted({d[f] for d in data}) for p in [[d for d in data if d[f] == k]]})
    for label, f in (("captain's raw points", "extra"),):
        for lo, hi in ((-9, 2), (3, 5), (6, 9), (10, 99)):
            p = [d for d in data if lo <= d[f] <= hi]
            if p:
                print(f"  chance of 70+ with {label} {lo} to {hi}: {100*sum(d['points'] >= 70 for d in p)/len(p):.0f}% "
                      f"of {len(p)} weeks")


def mt_list(data):
    return [d["points"] for d in data]


def size(name, rows, base):
    """Per-week averages of a changed score against the score as played."""
    print(f"\n== EXPLORATORY size of possible changes: {name}")
    def line(label, change):
        g = {}
        for week, r in rows:
            g.setdefault(week, []).append((r["points"], change(week, r)))
        out = []
        for f, scale in ((lambda p: p, 1), (lambda p: p >= 70, 100), (lambda p: p < 50, 100)):
            out.append(lib.show([sum(float(f(b)) - float(f(a)) for a, b in x) / len(x) for x in g.values()], scale))
        print(f"  {label:46s} mean {out[0]} | 70+ pp {out[1]} | <50 pp {out[2]}")
    for x in (1, 2, 3, 5):
        line(f"every week {x} points better", lambda w, r, x=x: r["points"] + x)
    line("hindsight: best captain in the eleven",
         lambda w, r: r["points"] - raw(r, w, r["arm"]) + max(raw(r, w, i) for i in r["by"]))
    line("vice-captain wears the armband",
         lambda w, r: lib.score(r["eleven"], r["bench"], r["vice"], r["cap"], RES[w], POS[w])[0])
    line("no substitutes at all",
         lambda w, r: lib.score(r["eleven"], [], r["cap"], r["vice"], RES[w], POS[w])[0])
    line("all four bench players count (bench boost)",
         lambda w, r: lib.score(r["eleven"], [], r["cap"], r["vice"], RES[w], POS[w])[0]
         + sum(raw(r, w, i) for i in r["bench"]))
    line("hindsight: best eleven, same captain",
         lambda w, r: lib.grade_actual(r["squad"], {i: raw(r, w, i) for i in r["squad"]}, POS[w]) + raw(r, w, r["arm"]))


POS = {}


def grade_actual(squad, pts, pos):
    e, *_ = lib.lineup(squad, pts, pos)
    return sum(pts[i] for i in e)


lib.grade_actual = grade_actual


def rebuilt(week):
    """Highest-mean squads with more money, or a heavier bench, on the thinned pools."""
    out = []
    for t in range(6):
        pool = {i: p for i, p in lib.thinned(FC[week], (week, t)).items() if p["f"][0][0] >= 0.2}
        pos = {i: p["pos"] for i, p in pool.items()}
        v = {i: p["f"][0][1] for i, p in pool.items()}
        row = {}
        for label, budget, bench in (("base", 1000, .1), ("+£2m", 1020, .1), ("+£5m", 1050, .1),
                                     ("bench weight 0", 1000, .0), ("bench weight 0.3", 1000, .3)):
            lib.BENCH = bench
            e = lib.lineup(lib.best_squad(pool, v, budget)[0], v, pos)
            row[label] = lib.score(*e, RES[week], pos)[0]
        lib.BENCH = .1
        out.append(row)
    return week, out


def stretched(rows):
    """The misses of real squads, made 10% wider or narrower around their average, at a chosen
    mean. The flip is at the target by arithmetic; the sizes come from the data."""
    print("\n== the same misses, 10% wider and 10% narrower: change in the chance, points")
    miss = [r["points"] - r["mean"] for _, r in rows]
    avg = sum(miss) / len(miss)
    miss = [x - avg for x in miss]
    share = lambda mean, k, t: 100 * sum(mean + k * x >= t for x in miss) / len(miss)  # noqa: E731
    for mean in (50, 55, 60, 65, 70, 75, 80):
        a, b, c = (share(mean, k, 70) for k in (1, 1.1, .9))
        d, e, f = (100 - share(mean, k, 50) for k in (1, 1.1, .9))
        print(f"  mean {mean}: 70+ {a:.0f}%, wider {b-a:+.1f}, narrower {c-a:+.1f} | "
              f"below 50 {d:.0f}%, wider {e-d:+.1f}, narrower {f-d:+.1f}")


def spread_forecast():
    print("\n== does the spread forecast add to the mean? likely starters, bands of forecast mean")
    rows = [(p["f"][0], p["pos"], RES[k].get(p["el"], NONE)[0]) for k in WEEKS
            for p in FC[k].values() if p["f"][0][0] >= 0.6]
    for lo, hi in ((2, 3), (3, 4), (4, 5), (5, 7)):
        b = sorted((r for r in rows if lo <= r[0][1] < hi), key=lambda r: r[0][3])
        n = len(b) // 3
        print(f"  mean {lo}-{hi}: " + " | ".join(
            f"{lab}: mean {sum(r[2] for r in g)/n:.2f} forecast sd {math.sqrt(sum(r[0][3] for r in g)/n):.1f} "
            f"actual {math.sqrt(sum((r[2]-r[0][1])**2 for r in g)/n):.1f} 5+ {100*sum(r[2] >= 5 for r in g)/n:.0f}% "
            f"10+ {100*sum(r[2] >= 10 for r in g)/n:.0f}%"
            for lab, g in (("steadiest third", b[:n]), ("wildest third", b[-n:]))))


for w in WEEKS:
    POS[w] = {i: p["pos"] for i, p in FC[w].items()}

if __name__ == "__main__":
    full, thin, hold = pickle.loads((WORK / "squads.pkl").read_bytes())
    base = [(w, o["mean"]) for w, o in full]
    spread_forecast()
    drivers("highest-mean squad, all players (105 weeks)", base)
    drivers("highest-mean squads, thinned", [(w, o["mean"]) for w, o in thin])
    drivers("highest-mean squads held six weeks", [(w, o["mean"]) for w, o in hold])
    size("all players", base, None)
    size("thinned", [(w, o["mean"]) for w, o in thin], None)
    for s in ("mean",):
        print("\nmiss of the squad forecast: sd %.1f, against %.1f if players were independent" % (
            math.sqrt(sum((r[s]["points"] - r[s]["mean"]) ** 2 for _, r in thin) / len(thin)),
            math.sqrt(sum(r[s]["sd"] ** 2 for _, r in thin) / len(thin))))
    stretched([(w, o["mean"]) for w, o in thin])
    with Pool(5) as p:
        money = p.map(rebuilt, WEEKS, chunksize=5)
        print("\n== EXPLORATORY rebuilt squads, six thinned pools a week, against the base")
        for label in list(money[0][1][0])[1:]:
            print(f"  {label:18s} mean {lib.show([sum(r[label]-r['base'] for r in o)/len(o) for _, o in money])}"
                  f" | 70+ pp {lib.show([100*sum((r[label]>=70)-(r['base']>=70) for r in o)/len(o) for _, o in money])}")
        sets = p.map(varied, WEEKS, chunksize=5)
    flip(sets)
