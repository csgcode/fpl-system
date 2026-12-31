"""Builds the forecasts and saves them to the work folder; prints how good they are and runs
the leak test.  uv run python -I docs/plans/floor-squad/forecast.py <data folder> <work folder>"""

import pickle
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lib  # noqa: E402

data, work = Path(sys.argv[1]), Path(sys.argv[2])
work.mkdir(parents=True, exist_ok=True)
fc = lib.season_forecasts(data)
res = lib.results(data)
with open(work / "forecasts.pkl", "wb") as f:
    pickle.dump((fc, res), f)

print("players forecast per week:", round(sum(map(len, fc.values())) / len(fc)))
print("season  pos  n | corr with points: mean fives | corr(5+, fives) corr(5+, mean) | corr(|miss|, sd)")
for season in lib.TESTED:
    for pos in lib.SHAPE:
        rows = [(p["f"][0], res[k].get(p["el"], (0, False))[0]) for k, w in fc.items()
                if k[0] == season and k[1] >= lib.FIRST_ROUND for p in w.values()
                if p["pos"] == pos and p["f"][0][0] >= 0.6]
        mean, five, sd = [r[0][1] for r in rows], [r[0][2] for r in rows], [r[0][3] ** .5 for r in rows]
        y = [r[1] for r in rows]
        hit = [float(v >= 5) for v in y]
        miss = [abs(a - b) for a, b in zip(y, mean)]
        print(f"{season} {pos} {len(rows):5d} | {lib.corr(mean, y):.3f} {lib.corr(five, y):.3f} | "
              f"{lib.corr(five, hit):.3f} {lib.corr(mean, hit):.3f} | {lib.corr(sd, miss):.3f} | "
              f"mean {sum(mean)/len(y):.2f} vs {sum(y)/len(y):.2f}, 5+ {sum(five)/len(y):.3f} vs "
              f"{sum(hit)/len(y):.3f}, sd {sum(v*v for v in sd)/len(y):.2f} vs "
              f"{sum(m*m for m in miss)/len(y):.2f}")
allp = [(p["f"][0], res[k].get(p["el"], (0, False))[0]) for k, w in fc.items()
        if k[1] >= lib.FIRST_ROUND for p in w.values() if p["f"][0][0] >= 0.6]
print("all likely starters: corr(mean, 5+ chance) =", round(lib.corr([r[0][1] for r in allp], [r[0][2] for r in allp]), 3),
      " corr(mean, sd) =", round(lib.corr([r[0][1] for r in allp], [r[0][3] ** .5 for r in allp]), 3))
print("calibration by forecast mean (likely starters):")
for lo, hi in ((0, 2), (2, 3), (3, 4), (4, 5), (5, 6), (6, 8), (8, 20)):
    b = [r for r in allp if lo <= r[0][1] < hi]
    if b:
        n = len(b)
        print(f"  {lo}-{hi}: n {n:5d} forecast {sum(r[0][1] for r in b)/n:.2f} actual {sum(r[1] for r in b)/n:.2f}"
              f" | 5+ {sum(r[0][2] for r in b)/n:.2f} vs {sum(r[1] >= 5 for r in b)/n:.2f}")

for season, cut in (("2023-24", 20), ("2025-26", 12)):
    rng = random.Random(1)

    def corrupt(s, rows, season=season, cut=cut):
        late = lib.SEASONS.index(s) > lib.SEASONS.index(season)
        return [{**m, "points": rng.randint(-4, 20), "minutes": rng.choice((0, 90)),
                 "start": rng.randint(0, 1), "xg": rng.random() * 3, "xa": rng.random(),
                 "played": True, "hit": rng.randint(0, 1)}
                if late or (s == season and m["round"] >= cut) else m for m in rows]

    bad = lib.season_forecasts(data, change=corrupt)
    early = [k for k in fc if (lib.SEASONS.index(k[0]), k[1]) <= (lib.SEASONS.index(season), cut)]
    later = [k for k in fc if k not in early]
    print(f"leak test, results from {season} round {cut} on replaced: forecasts through round {cut} "
          f"identical in {sum(bad[k] == fc[k] for k in early)}/{len(early)} weeks; later weeks changed "
          f"in {sum(bad[k] != fc[k] for k in later)}/{len(later)}")
