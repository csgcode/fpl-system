"""The same comparison on this season's decided forecasts, and our own account's weeks.
uv run python docs/plans/floor-squad/this_season.py"""

import json
import math
import subprocess
import sys
from collections import Counter
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lib  # noqa: E402

from fpl.consistency import FixtureMeans, fixture_pmf  # noqa: E402
from fpl.study import open_study  # noqa: E402

CS = {"GKP": 4, "DEF": 4, "MID": 1, "FWD": 0}
P60 = ((50, .25), (60, .5), (70, .8), (80, .95), (88, 1.0))
study = open_study("docs/plans/floor-squad/PLAN.md")
WEEKS = range(3, study.last_round + 1)


def curve(x):
    if x <= P60[0][0]:
        return P60[0][1]
    for (a, p), (b, q) in zip(P60, P60[1:]):
        if x <= b:
            return p + (q - p) * (x - a) / (b - a)
    return 1.0


def committed(commit, name):
    return json.loads(subprocess.run(["git", "show", f"{commit}:data/analysis/{name}"],
                                     check=True, capture_output=True).stdout)


def shapes(gw, week):
    """{id: (chance of 5+, variance)} for the week itself, from the decided rates. The forecast
    files hold no spread, so this rebuilds it: bonus, cards and goals conceded are left out."""
    fixtures = committed(week.commit, f"gw{gw}/fixtures.json")
    base = sum(fixtures["base_lambda"].values()) / 2
    out = {}
    for pos in lib.SHAPE:
        for d in committed(week.commit, f"gw{gw}/players-{pos}.json"):
            r, start = d["rates"], d["p_start_gw"][0]
            share = r["minutes_per_start"] / 90
            played = sum(p * len([x for x in fx.split("+")]) for p, fx in zip(d["p_start_gw"], d["fixtures"]) if fx)
            hit = min(max(d["terms"]["defcon"] / 2 / played, 0), 1) if played else 0.0
            pmf = [1.0]
            for f in fixtures["fixtures"]:
                if f["club"] != d["team"] or f["gw"] != gw:
                    continue
                m = f["lambda_att"] / base / fixtures["ratings"][d["team"]]["att"] * r["attack_mult"]
                one = fixture_pmf(FixtureMeans(
                    goal_pts=lib.GOAL[pos], goal_mean=r["xg90"] * r.get("finishing_mult", 1) * share * m,
                    assist_mean=r["xa90"] * share * m, p60=curve(r["minutes_per_start"]),
                    p_cs=f["p_cs"], cs_pts=CS[pos], p_defcon=hit, saves_mean=r["saves90"] * share))
                new = [0.0] * (len(pmf) + len(one) - 1)
                for i, a in enumerate(pmf):
                    for j, b in enumerate(one):
                        new[i + j] += a * b
                pmf = new
            mean = start * sum(i * p for i, p in enumerate(pmf))
            square = start * sum(i * i * p for i, p in enumerate(pmf))
            out[d["id"]] = (start * sum(pmf[5:]), max(square - mean * mean, 0.0))
    return out


played, checks = [], []
for gw in WEEKS:
    week = study.week(gw)
    shape = shapes(gw, week)
    pool = {i: dict(pos=week.blend[i].position.name, price=week.blend[i].price, club=week.blend[i].club,
                    f=[(week.blend[i].p_start_gw[0], week.blend[i].ep(0), *shape[i])])
            for i in week.scored if i in shape and week.blend[i].p_start_gw[0] >= 0.2}
    checks += [(p["f"][0], study.results(gw)[i].total_points if i in study.results(gw) else 0)
               for i, p in pool.items() if p["f"][0][0] >= 0.6]
    row = {}
    for rule in (*lib.RULES, "worst"):
        v = {i: lib.value(rule, p["f"][0]) for i, p in pool.items()}
        squad, *_ = lib.best_squad(pool, v)
        mine = replace(week, blend={**week.blend, **{
            i: replace(week.blend[i], ep_gw=(v[i],) + week.blend[i].ep_gw[1:]) for i in squad}})
        row[rule] = study.field(mine, squad, round=gw).score.points
    owned = study.account(gw + 1).squad
    f = study.field(week, owned, round=gw)
    row["ours"], raw = f.score.points, {i: p // (2 if i == f.score.armband else 1) for i, p in f.by_player.items()}
    row["detail"] = (sum(p >= 5 for p in raw.values()), sum(p >= 10 for p in raw.values()),
                     f.by_player.get(f.score.armband, 0))
    played.append(row)
    print(f"gw{gw:2d}", row)
print("likely starters:", len(checks), "corr mean", round(lib.corr([c[0][1] for c in checks], [c[1] for c in checks]), 3),
      "corr(5+ chance, 5+)", round(lib.corr([c[0][2] for c in checks], [float(c[1] >= 5) for c in checks]), 3),
      "sd", round(math.sqrt(sum(c[0][3] for c in checks) / len(checks)), 2), "actual",
      round(math.sqrt(sum((c[1] - c[0][1]) ** 2 for c in checks) / len(checks)), 2))
for rule in (*lib.RULES, "worst", "ours"):
    p = [r[rule] for r in played]
    d = [r[rule] - r["mean"] for r in played]
    print(f"{rule:7s} mean {sum(p)/len(p):.1f} 70+ {sum(x >= 70 for x in p)}/{len(p)} 60+ {sum(x >= 60 for x in p)} "
          f"<50 {sum(x < 50 for x in p)}" + (f" | less highest mean {lib.show(d)}" if rule not in ("mean",) else ""))
