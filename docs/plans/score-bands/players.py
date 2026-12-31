"""What one starter scores in a gameweek, this season's released rounds 1 to 15.

    uv run python docs/plans/score-bands/players.py <main checkout>/data
"""

import json
import statistics as st
import sys
from collections import Counter, defaultdict
from pathlib import Path

from fpl.study import Unit, estimate, open_study

MAIN = Path(sys.argv[1])
study = open_study("docs/plans/score-bands/PLAN.md")
ROUNDS = range(1, 16)
assert study.last_round >= ROUNDS[-1]
PCTS = (10, 25, 50, 75, 90, 95)
NAMES = {1: "GKP", 2: "DEF", 3: "MID", 4: "FWD"}


def pct(values, p):
    v = sorted(values)
    k = (len(v) - 1) * p / 100
    low = int(k)
    return v[low] + (v[min(low + 1, len(v) - 1)] - v[low]) * (k - low)


def line(name, values):
    print(f"| {name} | {len(values)} | {st.mean(values):.2f} | "
          + " | ".join(f"{pct(values, p):.0f}" for p in PCTS)
          + f" | {st.mean(v <= 2 for v in values):.0%} | {st.mean(v >= 5 for v in values):.0%} | "
          f"{st.mean(v >= 10 for v in values):.0%} |")


def band(units):
    e = estimate(units)
    return f"{e.mean:.3f} [{e.low:.3f}, {e.high:.3f}]"


opening = {p["id"]: p for p in json.loads(Path("data/raw/gw1/bootstrap.json").read_text())["elements"]}
latest = {p["id"]: p for p in json.loads(Path("data/raw/gw16/bootstrap.json").read_text())["elements"]}
played = defaultdict(dict)
for gw in ROUNDS:
    for pid, stats in study.results(gw).items():
        if stats.starts and pid in latest and latest[pid]["element_type"] in NAMES:
            played[pid][gw] = stats
starts = [(pid, gw, s) for pid, rounds in played.items() for gw, s in rounds.items()]
print("player-weeks with a start", len(starts), "with two starts", sum(s.starts > 1 for *_, s in starts),
      "per round", Counter(gw for _, gw, _ in starts)[1])
print("| who | n | mean | 10 | 25 | 50 | 75 | 90 | 95 | 2 or less | 5+ | 10+ |")
line("all starters", [s.total_points for *_, s in starts])
for kind, name in NAMES.items():
    line(name, [s.total_points for pid, _, s in starts if latest[pid]["element_type"] == kind])

regular = {pid: r for pid, r in played.items() if len(r) >= 12}
print(f"\nregular starters (12 or more of 15 rounds): {len(regular)}")
print("| who | n | mean | 10 | 25 | 50 | 75 | 90 | 95 | 2 or less | 5+ | 10+ |")
line("regulars", [s.total_points for r in regular.values() for s in r.values()])
print("share of starts at 5+", band([Unit(share=float(s.total_points >= 5), player=pid, gw=gw)
                                     for pid, r in regular.items() for gw, s in r.items()]))
rates = [st.mean(s.total_points >= 5 for s in r.values()) for r in regular.values()]
means = [st.mean(s.total_points for s in r.values()) for r in regular.values()]
print("per regular, share of starts at 5+: 10/25/50/75/90/95 pct and max",
      [f"{pct(rates, p):.0%}" for p in PCTS], f"{max(rates):.0%}",
      "| at 5+ in half or more of their starts:", sum(r >= .5 for r in rates))
print("points per start: pct and max", [round(pct(means, p), 1) for p in PCTS], round(max(means), 1),
      "| averaging 5+:", sum(m >= 5 for m in means))

print("\nby price before GW1 (so not picked on results), all starts")
for low, high in ((40, 50), (50, 60), (60, 75), (75, 100), (100, 200)):
    chosen = [(pid, gw, s) for pid, gw, s in starts
              if pid in opening and low <= opening[pid]["now_cost"] < high]
    line(f"£{low / 10}m to under £{high / 10}m ({len({c[0] for c in chosen})} players)",
         [s.total_points for *_, s in chosen])

print("\nTeams: rank 10,000 group and top 100, rounds 1-15 (stored picks)")
members = json.loads((MAIN / "benchmark/cohorts/round17/cohort.json").read_text())["members"]
for group in ("control", "top"):
    captain, slots, weeks, differs, compared = [], [], [], 0, 0
    five = defaultdict(list)
    for m in (m for m in members if m["group"] == group):
        folder = MAIN / "benchmark/entries" / str(m["entry"])
        history = {r["event"]: r["points"] for r in json.loads((folder / "history.json").read_text())["current"]
                   if r["event"] in ROUNDS}
        for gw in ROUNDS:
            picks = json.loads((folder / f"picks-e{gw}.json").read_text())
            stats = study.results(gw)
            on = [(p, stats[p["element"]].total_points if p["element"] in stats else 0)
                  for p in picks["picks"] if p["multiplier"]]
            total = sum(p["multiplier"] * points for p, points in on)
            compared += 1
            differs += total != history[gw]
            arm = [(p["element"], points) for p, points in on if p["multiplier"] > 1]
            captain += [Unit(share=float(points), player=pid, gw=gw) for pid, points in arm]
            if picks["active_chip"] in ("bboost", "3xc"):
                continue
            slots += [points for _, points in on]
            weeks.append((gw, total))
            n = sum(points >= 5 for _, points in on)
            for key, test in (("all", True), ("60-69", 60 <= total < 70), ("70-89", 70 <= total < 90),
                              ("90+", total >= 90), ("under 50", total < 50)):
                if test:
                    five[key].append((n, sum(points <= 2 for _, points in on)))
    print(f"\n{group}: team-weeks {compared}, differ from the stated score {differs}")
    print("| who | n | mean | 10 | 25 | 50 | 75 | 90 | 95 | 2 or less | 5+ | 10+ |")
    line("one fielded player, armband not counted", slots)
    line("captain, before doubling", [u.share for u in captain])
    print("different captains", len({u.player for u in captain}), "| top 3 share",
          [f"{n / len(captain):.0%}" for _, n in Counter(u.player for u in captain).most_common(3)],
          "| captain at 5+", band([Unit(share=float(u.share >= 5), player=u.player, gw=u.gw) for u in captain]))
    per_week = [st.mean(t >= 60 for g, t in weeks if g == gw) for gw in ROUNDS]
    print(f"no Bench Boost or Triple Captain: weeks {len(weeks)}, 5 a slot (60+) {st.mean(t >= 60 for _, t in weeks):.0%}, "
          "95% with weeks shared", band([Unit(share=x, player=g, gw=g) for g, x in zip(ROUNDS, per_week)]))
    print("points a slot (score / 12): pct", [round(pct([t / 12 for _, t in weeks], p), 1) for p in PCTS])
    for key, values in five.items():
        print(f"  {key}: weeks {len(values)}, players at 5+ mean {st.mean(v[0] for v in values):.1f}, "
              f"players at 2 or less mean {st.mean(v[1] for v in values):.1f}, all eleven at 5+: {sum(v[0] == 11 for v in values)}")
