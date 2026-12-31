"""Weekly scores of managers in gameweeks 1 to 17: percentiles, bands, the pace of the
50,000th place, and how much of the top 100,000's lead is selection.

    uv run python docs/plans/score-bands/teams.py <main checkout>/data
"""

import json
import random
import statistics as st
import sys
from pathlib import Path

MAIN = Path(sys.argv[1])
OWN = Path("data/studies/score-bands/benchmark")
LAST = 17
WEEKS = range(1, LAST + 1)
PCTS = (10, 25, 50, 75, 90, 95)
DRAWS = 2000
rng = random.Random(1)


def pct(values, p):
    """Percentile with linear interpolation between neighbours."""
    v = sorted(values)
    k = (len(v) - 1) * p / 100
    low = int(k)
    return v[low] + (v[min(low + 1, len(v) - 1)] - v[low]) * (k - low)


def row(cells, widths=None):
    print("| " + " | ".join(str(c) for c in cells) + " |")


def f(x, d=1):
    return f"{x:.{d}f}"


# ---------------------------------------------------------------- loading

EVENTS = {e["id"]: e for e in json.loads(
    (MAIN / "raw/gw18/bootstrap.json").read_text())["events"] if e["id"] <= LAST}
ALL = {gw: EVENTS[gw]["average_entry_score"] for gw in WEEKS}


def rounds_of(document):
    return {r["event"]: r for r in document["current"] if r["event"] <= LAST}


def own(entry):
    document = json.loads((OWN / "entries" / f"{entry}.json").read_text())
    return {"rounds": rounds_of(document), "past": document["past"],
            "chips": {c["event"]: c["name"] for c in document["chips"]}}


def stored(entry):
    folder = MAIN / "benchmark/entries" / str(entry)
    chips = {}
    for gw in WEEKS:
        path = folder / f"picks-e{gw}.json"
        if path.exists() and (chip := json.loads(path.read_text())["active_chip"]):
            chips[gw] = chip
    return {"rounds": rounds_of(json.loads((folder / "history.json").read_text())),
            "chips": chips}


def cohort(path, group):
    return [m["entry"] for m in json.loads(path.read_text())["members"] if m["group"] == group]


C17 = MAIN / "benchmark/cohorts/round17/cohort.json"
sample = [own(m["entry"]) for m in json.loads((OWN / "sample.json").read_text())]
joined_late = sum(len(m["rounds"]) < LAST for m in sample)
control = [stored(e) for e in cohort(C17, "control")]
top = [stored(e) for e in cohort(C17, "top")]
us_doc = json.loads(next((MAIN / "raw/gw18").glob("entry-history-*.json")).read_text())
us = {"rounds": rounds_of(us_doc), "chips": {c["event"]: c["name"] for c in us_doc["chips"]
                                            if c["event"] <= LAST}}


def scores(members, gw=None, chip=None):
    """Points before hits. chip: None all weeks, False without a chip, True with one."""
    return [m["rounds"][w]["points"] for m in members for w in (WEEKS if gw is None else [gw])
            if w in m["rounds"] and (chip is None or (w in m["chips"]) == chip)]


# ----------------------------------------------------------------- checks

print("## Checks")
bad = 0
for m in [*sample, *control, *top, us]:
    running = 0
    for gw in sorted(m["rounds"]):
        r = m["rounds"][gw]
        running += r["points"] - r["event_transfers_cost"]
        bad += running != r["total_points"]
print(f"managers {len(sample)}, missing an early round {joined_late}; "
      f"rows where running points less hits differ from the stated total: {bad}")
full = [m for m in sample if len(m["rounds"]) == LAST]
ranks = [m["rounds"][LAST]["overall_rank"] for m in sample]
print("rank after GW17 of the sample: min, 10/50/90 pct, max", min(ranks),
      *(round(pct(ranks, p)) for p in (10, 50, 90)), max(ranks),
      "| over 100,000:", sum(r > 100_000 for r in ranks))
inside = [m for m in sample if m["rounds"][LAST]["overall_rank"] <= 100_000]
first = st.mean(scores(full))
second = st.mean((m["rounds"][LAST]["total_points"]
                  + sum(r["event_transfers_cost"] for r in m["rounds"].values())) / LAST
                 for m in full)
print(f"mean weekly score of full members {first:.3f}; from season totals plus hits {second:.3f}")
print(f"only those at 100,000 or better after GW17: mean {st.mean(scores(inside)):.2f}, "
      f"median {st.median(scores(inside)):.1f} (all: {st.mean(scores(sample)):.2f}, "
      f"{st.median(scores(sample)):.1f})")
hits = st.mean(r["event_transfers_cost"] for m in sample for r in m["rounds"].values())
print(f"hit points per week {hits:.2f}")
ours_check = [(w, us["rounds"][w]["points"]) for w in WEEKS]
print("us", ours_check)


# ---------------------------------------------------------------- ranges

def bootstrap(members, statistic, weeks_too):
    """Resamples managers, and gameweeks as well when `weeks_too`."""
    out = []
    for _ in range(DRAWS):
        who = rng.choices(members, k=len(members))
        when = rng.choices(WEEKS, k=LAST) if weeks_too else WEEKS
        out.append(statistic(who, when))
    return pct(out, 2.5), pct(out, 97.5)


def flat(who, when, chip=None):
    return [m["rounds"][w]["points"] for m in who for w in when
            if w in m["rounds"] and (chip is None or (w in m["chips"]) == chip)]


print("\n## Q1 weekly table (before hits)")
row(["GW", "All", "Sample mean", "95%", "Sample median", "10k mean", "10k median", "Top 100 mean",
     "Top median", "Us", "chip share"])
for gw in WEEKS:
    s = scores(sample, gw)
    half = 1.96 * st.stdev(s) / len(s) ** 0.5
    row([gw, ALL[gw], f(st.mean(s)), f"±{half:.1f}", f(st.median(s)), f(st.mean(scores(control, gw))),
         f(st.median(scores(control, gw))), f(st.mean(scores(top, gw))), f(st.median(scores(top, gw))),
         us["rounds"][gw]["points"], f"{sum(gw in m['chips'] for m in sample) / len(sample):.0%}"])
row(["All", f(st.mean(ALL.values())), f(st.mean(scores(sample))), "", f(st.median(scores(sample))),
     f(st.mean(scores(control))), f(st.median(scores(control))), f(st.mean(scores(top))),
     f(st.median(scores(top))), f(st.mean(scores([us]))), ""])

for name, statistic in (("mean", lambda a, b: st.mean(flat(a, b))),
                        ("median", lambda a, b: st.median(flat(a, b)))):
    print(name, "95% managers only", [round(x, 1) for x in bootstrap(sample, statistic, False)],
          "managers and weeks", [round(x, 1) for x in bootstrap(sample, statistic, True)])
lead = lambda a, b: st.mean(m["rounds"][w]["points"] - ALL[w] for m in a for w in b if w in m["rounds"])
print("lead over the all-manager average", f(lead(sample, WEEKS), 2),
      [round(x, 1) for x in bootstrap(sample, lead, True)])

print("\n## Percentiles")
row(["Group", "weeks", "mean", *PCTS])
for name, group, chip in (("sample all", sample, None), ("sample no chip", sample, False),
                          ("sample chip", sample, True), ("control all", control, None),
                          ("control no chip", control, False),
                          ("top all", top, None), ("top no chip", top, False), ("us", [us], None)):
    s = scores(group, chip=chip)
    row([name, len(s), f(st.mean(s)), *(f(pct(s, p), 0) for p in PCTS)])
for chip in (None, False):
    for p in PCTS:
        g = lambda a, b, p=p: pct(flat(a, b, chip), p)
        print("chip", chip, "P", p, [round(x, 1) for x in bootstrap(sample, g, False)],
              [round(x, 1) for x in bootstrap(sample, g, True)])
for kind in ("bboost", "3xc", "wildcard", "freehit"):
    s = [m["rounds"][w]["points"] for m in sample for w, c in m["chips"].items() if c == kind]
    lift = [m["rounds"][w]["points"] - ALL[w] for m in sample for w, c in m["chips"].items() if c == kind]
    print(kind, len(s), f(st.mean(s)), "less week average", f(st.mean(lift)))

print("\n## How often")
MARKS = (50, 60, 70, 80, 90, 100)
row(["Group", *MARKS])
for name, group, chip in (("sample", sample, None), ("sample no chip", sample, False),
                          ("control", control, None), ("top", top, None), ("us", [us], None)):
    s = scores(group, chip=chip)
    row([name, *(f"{sum(x >= k for x in s) / len(s):.0%}" for k in MARKS)])
for k in (60, 70, 90):
    g = lambda a, b, k=k: st.mean(x >= k for x in flat(a, b))
    print(k, "managers only", [f"{x:.0%}" for x in bootstrap(sample, g, False)],
          "and weeks", [f"{x:.0%}" for x in bootstrap(sample, g, True)])
row(["GW", "avg", "60+", "70+", "90+"])
for gw in WEEKS:
    s = scores(sample, gw)
    row([gw, ALL[gw], *(f"{sum(x >= k for x in s) / len(s):.0%}" for k in (60, 70, 90))])
for k in (60, 70, 90):
    n = [sum(r["points"] >= k for r in m["rounds"].values()) for m in full]
    print(f"weeks at {k}+ per manager: mean {st.mean(n):.1f}, 10/25/50/75/90 pct "
          f"{[round(pct(n, p)) for p in (10, 25, 50, 75, 90)]}, min {min(n)}, max {max(n)},",
          "counts", {i: n.count(i) for i in range(min(n), max(n) + 1)},
          "control", f(st.mean([sum(r["points"] >= k for r in m["rounds"].values()) for m in control])),
          "top", f(st.mean([sum(r["points"] >= k for r in m["rounds"].values()) for m in top])),
          "us", sum(r["points"] >= k for r in us["rounds"].values()))


# ------------------------------------------------------------------ bands

print("\n## Q2 fixed or relative")
pairs = [(m["rounds"][w]["points"], m["rounds"][w]["points"] - ALL[w],
          100 * (1 - m["rounds"][w]["rank"] / EVENTS[w]["ranked_count"]), w)
         for m in sample for w in WEEKS if w in m["rounds"] and m["rounds"][w]["rank"]]


def r2(x, y):
    return st.correlation(x, y) ** 2


total = st.pvariance([p[0] for p in pairs])
between = st.mean((st.mean([p[0] for p in pairs if p[3] == w]) - st.mean(p[0] for p in pairs)) ** 2
                  for w in WEEKS)
print(f"share of the spread in weekly scores that is the week itself: {between / total:.0%}")
print("agreement with the place among all managers that week (R2, rank order):",
      "fixed score", f(st.correlation([p[0] for p in pairs], [p[2] for p in pairs], method="ranked") ** 2, 2),
      "score less average", f(st.correlation([p[1] for p in pairs], [p[2] for p in pairs], method="ranked") ** 2, 2))
relative = [p[1] for p in pairs]
print("score less week average, percentiles", {p: round(pct(relative, p), 1) for p in PCTS},
      "no chip", {p: round(pct([m["rounds"][w]["points"] - ALL[w] for m in sample for w in WEEKS
                               if w in m["rounds"] and w not in m["chips"]], p), 1) for p in PCTS})
for p in PCTS:
    g = lambda a, b, p=p: pct([m["rounds"][w]["points"] - ALL[w] for m in a for w in b if w in m["rounds"]], p)
    print("relative P", p, [round(x, 1) for x in bootstrap(sample, g, False)],
          [round(x, 1) for x in bootstrap(sample, g, True)])
for mark in (50, 60, 70, 90):
    near = {w: st.mean([p[2] for p in pairs if p[3] == w and abs(p[0] - mark) <= 2] or [float("nan")])
            for w in WEEKS}
    print(f"a score of about {mark} beat this % of all managers, by week:",
          {w: (round(v) if v == v else "-") for w, v in near.items()})
print("us less average", {w: us["rounds"][w]["points"] - ALL[w] for w in WEEKS})


def table(edges, value, group):
    n = [0] * (len(edges) + 1)
    for m in group:
        for w, r in m["rounds"].items():
            n[sum(value(r["points"], w) >= e for e in edges)] += 1
    return [f"{x / sum(n):.0%}" for x in n] + n


RELATIVE, FIXED = (3, 21, 30), (52, 78, 95)
less = lambda p, w: p - ALL[w]
as_is = lambda p, w: p
for name, edges, value in ((f"fixed {FIXED}", FIXED, as_is), (f"relative {RELATIVE}", RELATIVE, less)):
    print(name, "bad / average / good / exceptional")
    for label, group in (("sample", sample), ("control", control), ("top", top), ("us", [us])):
        cells = table(edges, value, group)
        print("  ", label, cells[:4], cells[4:] if label == "us" else "")
    for word, test in (("bad", lambda v: v < edges[0]), ("good or better", lambda v: v >= edges[1])):
        by = {w: st.mean(test(value(x, w)) for x in scores(sample, w)) for w in WEEKS}
        print("  ", word, "share by week", {w: f"{x:.0%}" for w, x in by.items()},
              "weeks under 5% or over 95%:", sum(x < .05 or x > .95 for x in by.values()))
for label, group in (("sample", full), ("top", top)):
    n = [sum(less(r["points"], w) < RELATIVE[0] for w, r in m["rounds"].items()) for m in group]
    print(label, "bad weeks per manager (relative): mean", f(st.mean(n)), {i: n.count(i) for i in range(max(n) + 1)})
big = [w for w in WEEKS if ALL[w] > 60]
for label, weeks in (("average over 60", big), ("the rest", [w for w in WEEKS if w not in big])):
    s = [x for w in weeks for x in scores(sample, w)]
    print("weeks with", label, weeks, "60+", f"{st.mean(x >= 60 for x in s):.0%}", "70+", f"{st.mean(x >= 70 for x in s):.0%}")
s = sorted(scores(sample))
for mark in (60, 70, 90):
    print(f"{mark} is above {st.mean(x < mark for x in s):.0%} of sample weeks")


# -------------------------------------------------------- the 50,000 line

print("\n## Q4 total points at an overall rank, read from (rank, total) pairs")
known = {}
for path in (OWN / "entries").glob("*.json"):
    known[path.stem] = own(path.stem)
for m in [*control, *top]:
    known[id(m)] = m


def line(rank, gw):
    """Total at `rank` after `gw`: mean of the nearest managers above and below."""
    near = sorted((r["overall_rank"], r["total_points"]) for m in known.values()
                  if (r := m["rounds"].get(gw)) and r["overall_rank"])
    above = [p for p in near if p[0] <= rank][-3:]
    below = [p for p in near if p[0] > rank][:3]
    return st.mean(p[1] for p in above + below), above[0][0], below[-1][0]


row(["after GW", "10k", "50k", "ranks read", "100k", "all-average total", "50k less average", "us", "us less 50k"])
running = 0
lines = {0: 0}
for gw in WEEKS:
    running += ALL[gw]
    ten, fifty, hundred = line(10_000, gw), line(50_000, gw), line(100_000, gw)
    lines[gw] = fifty[0]
    mine = us["rounds"][gw]
    row([gw, f(ten[0], 0), f(fifty[0], 0), f"{fifty[1]}-{fifty[2]}", f(hundred[0], 0), running,
         f(fifty[0] - running, 0), mine["total_points"], f(mine["total_points"] - fifty[0], 0)])
print("us rank after GW17", us["rounds"][LAST]["overall_rank"])
print("50k line per week, after hits", f(lines[17] / 17, 2), "100k", f(line(100_000, 17)[0] / 17, 2),
      "10k", f(line(10_000, 17)[0] / 17, 2))
for start in (0, 4, 7, 10):
    gain = [lines[w] - lines[w - 1] - ALL[w] for w in range(start + 1, 18)]
    print(f"line's weekly growth over the all-manager average since GW{start + 1}: {st.mean(gain):.2f}, "
          f"growth per week {(lines[17] - lines[start]) / (17 - start):.2f}")
own_total = us["rounds"][LAST]["total_points"]
for growth in (56, 58, 60, 62, 64, 66):
    print(f"if the line grows {growth} a week: final {lines[17] + 21 * growth:.0f}, we need "
          f"{(lines[17] + 21 * growth - own_total) / 21:.1f} a week over 21 weeks")

print("\npast seasons, final totals near a rank")
for season in sorted({p["season_name"] for m in known.values() for p in m.get("past", [])})[-8:]:
    ends = sorted((p["rank"], p["total_points"]) for m in known.values() for p in m.get("past", [])
                  if p["season_name"] == season and p["rank"])
    cells = []
    for rank in (10_000, 50_000, 100_000):
        above, below = [p for p in ends if p[0] <= rank][-3:], [p for p in ends if p[0] > rank][:3]
        cells.append(f"{st.mean(p[1] for p in above + below):.0f} = {st.mean(p[1] for p in above + below) / 38:.1f}/wk "
                     f"(ranks {above[0][0]}-{below[-1][0]})" if above and below else "-")
    row([season, len(ends), *cells])


# --------------------------------------------------------------- selection

print("\n## Selection: groups fixed first, weeks played after")


def edge(members, weeks):
    return [st.mean(m["rounds"][w]["points"] - ALL[w] for w in weeks) for m in members]


groups = (("top 100 after GW15", "benchmark/cohorts/round15/cohort.json", "top", 15),
          ("10k after GW15", "benchmark/cohorts/round15/cohort.json", "control", 15),
          ("top 100 after GW16", "benchmark/cohorts/round16/cohort.json", "top", 16),
          ("10k after GW16", "benchmark/cohorts/round16/cohort.json", "control", 16),
          ("50k after GW16", "rank50k/benchmark/cohorts/round16/cohort.json", "control", 16))
row(["group", "n", "lead before", "lead after", "95% managers only", "week by week", "chip share after"])
for name, path, group, after in groups:
    members = [own(e) for e in cohort(MAIN / path, group)]
    members = [m for m in members if len(m["rounds"]) == LAST]
    later = range(after + 1, LAST + 1)
    b, a = edge(members, range(1, after + 1)), edge(members, later)
    half = 1.96 * st.stdev(a) / len(a) ** 0.5
    row([name, len(members), f(st.mean(b)), f(st.mean(a)), f"±{half:.1f}",
         {w: round(st.mean(edge(members, [w])), 1) for w in later},
         f"{st.mean(w in m['chips'] for m in members for w in later):.0%}"])

print("\nsame rank, same weeks, picked before or after them (lead over the average)")
for label, late, path, group, after in (
        ("10k", control, "benchmark/cohorts/round15/cohort.json", "control", 15),
        ("10k", control, "benchmark/cohorts/round16/cohort.json", "control", 16),
        ("top 100", top, "benchmark/cohorts/round15/cohort.json", "top", 15),
        ("top 100", top, "benchmark/cohorts/round16/cohort.json", "top", 16)):
    later = range(after + 1, LAST + 1)
    early = edge([own(e) for e in cohort(MAIN / path, group)], later)
    hindsight = edge(late, later)
    gap = st.mean(hindsight) - st.mean(early)
    half = 1.96 * (st.variance(early) / len(early) + st.variance(hindsight) / len(hindsight)) ** 0.5
    print(f"{label} GW{after + 1}-17: picked after {st.mean(hindsight):.1f}, before {st.mean(early):.1f}, "
          f"gap {gap:.1f} ±{half:.1f} (managers only)")

print("\nlast season's finish of the sample")
last = [p["rank"] for m in sample for p in m["past"] if p["season_name"] == "2025/26" and p["rank"]]
print("played last season", len(last), "of", len(sample), "median rank", round(st.median(last)),
      "quartiles", round(pct(last, 25)), round(pct(last, 75)),
      "in top 100k", f"{st.mean(r <= 100_000 for r in last):.0%}",
      "in top 1m", f"{st.mean(r <= 1_000_000 for r in last):.0%}")
points = [p["total_points"] / 38 for m in sample for p in m["past"] if p["season_name"] == "2025/26"]
print("their points per week last season: mean", f(st.mean(points)), "median", f(st.median(points)))
since8 = range(8, LAST + 1)
print("us since GW8", f(st.mean(us["rounds"][w]["points"] for w in since8)), "average",
      f(st.mean(ALL[w] for w in since8)), "50k line",
      f((lines[17] - lines[7]) / 10), "| after hits all season", f(own_total / 17))
