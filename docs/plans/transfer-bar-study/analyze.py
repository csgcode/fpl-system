"""Step 3-6: bucket tables, out-of-form flags, greedy policy at lower bars,
option value of a banked free transfer, Mbeumo case. Prints markdown.

Reads out/moves.csv, out/form.csv (realise.py) and out/gw{N}.json
(build_moves.py). Pure standard library; bootstrap seeded.
"""
from __future__ import annotations

import csv
import json
import random
from collections import defaultdict
from pathlib import Path
from statistics import mean

import fpl.objective as objective_module
from fpl.objective import Market, greedy_reference

from realise import LAST_ROUND, bootstrap_teams, load_actuals, realised, view_from

HERE = Path(__file__).resolve().parent
OUT = HERE / "out"
GWS = list(range(3, 12))
FULL = [g for g in GWS if g + 5 <= LAST_ROUND]
BOOT = 4000
SEED = 20261130
BUCKETS = [(-99, 0.0, "< 0"), (0.0, 0.5, "[0, 0.5)"), (0.5, 1.0, "[0.5, 1.0)"),
           (1.0, 1.5, "[1.0, 1.5)"), (1.5, 2.0, "[1.5, 2.0)"), (2.0, 99, "≥ 2.0")]
EPS = 1e-9

# Out-of-form definitions (D1-D3). Window: the last 4 completed rounds before
# the GW N deadline (fewer at GW3-4). All thresholds fixed before looking.
RATE_SHARE = 0.6
MIN_MINUTES = 180
CLUB_XGD = -0.5


def f(x) -> float:
    return float(x) if x not in ("", None) else float("nan")


def player_flag(r: dict) -> bool:
    mins = f(r["mins"])
    if mins < MIN_MINUTES or r["pos"] == "GKP":
        return False
    if r["pos"] == "DEF":
        model = f(r["dc90_model"])
        return model == model and f(r["dc"]) * 90 / mins < RATE_SHARE * model
    model = f(r["xg90_model"]) + f(r["xa90_model"])
    return model == model and model > 0 and \
        (f(r["xg"]) + f(r["xa"])) * 90 / mins < RATE_SHARE * model


def club_flag(r: dict) -> bool:
    m = f(r["matches"])
    return m > 0 and (f(r["club_xgf"]) - f(r["club_xga"])) / m <= CLUB_XGD


DEFINITIONS = {
    "D1 player rate": player_flag,
    "D2 club xGD": club_flag,
    "D3 D1 or D2": lambda r: player_flag(r) or club_flag(r),
}


def cluster_boot(groups: dict[int, list[float]], stat=None, n=BOOT, seed=SEED):
    """Pooled mean over items, resampling GWs. Returns (mean, lo90, hi90, share>0)."""
    keys = [k for k, v in groups.items() if v]
    if not keys:
        return None
    rng = random.Random(seed)
    point = mean(x for k in keys for x in groups[k])
    draws = []
    for _ in range(n):
        pick = [rng.choice(keys) for _ in keys]
        values = [x for k in pick for x in groups[k]]
        draws.append(mean(values))
    draws.sort()
    return point, draws[int(0.05 * n)], draws[int(0.95 * n) - 1], sum(d > 0 for d in draws) / n


def fmt(res) -> str:
    if res is None:
        return "— | — | —"
    p, lo, hi, share = res
    return f"{p:+.2f} | [{lo:+.2f}, {hi:+.2f}] | {share:.0%}"


def load_moves():
    rows = list(csv.DictReader((OUT / "moves.csv").open()))
    for r in rows:
        for key in ("gw", "out", "into", "n_rounds"):
            r[key] = int(r[key])
        for key in ("blend6", "prior6", "pred", "real", "real_noas"):
            r[key] = float(r[key])
        r["real_pr"] = r["real"] / r["n_rounds"] if r["n_rounds"] else None
        r["noas_pr"] = r["real_noas"] / r["n_rounds"] if r["n_rounds"] else None
        r["pred_pr"] = r["pred"] / r["n_rounds"] if r["n_rounds"] else None
    return [r for r in rows if r["gw"] in GWS]


def bucket_table(moves, title, gws=GWS, prior_ok=True, key="real_pr"):
    print(f"\n#### {title}\n")
    print("| Blend marginal (EP6) | Moves | GWs | Predicted / round | Realised / round | "
          "90% CI (GW bootstrap) | Draws > 0 |")
    print("|---|---|---|---|---|---|---|")
    for lo, hi, label in BUCKETS:
        sel = [m for m in moves if m["gw"] in gws and lo - EPS <= m["blend6"] < hi - EPS
               and ((m["prior6"] >= -EPS) if prior_ok else (m["prior6"] < -EPS))]
        groups = defaultdict(list)
        for m in sel:
            groups[m["gw"]].append(m[key])
        pred = mean(m["pred_pr"] for m in sel) if sel else float("nan")
        print(f"| {label} | {len(sel)} | {len(groups)} | {pred:+.2f} | {fmt(cluster_boot(groups))} |")


def truncated_by_round(moves):
    print("\n#### Truncated horizons: realised gain per move by round offset "
          "(prior-only ≥ 0, GWs 7-11)\n")
    print("| Blend marginal | k=0 | k=1 | k=2 | k=3 | k=4 | moves at k=0 |")
    print("|---|---|---|---|---|---|---|")
    for lo, hi, label in BUCKETS[1:]:
        sel = [m for m in moves if m["gw"] >= 7 and lo - EPS <= m["blend6"] < hi - EPS
               and m["prior6"] >= -EPS]
        cells = []
        for k in range(5):
            vals = [(float(m[f"real_r{k}"]), float(m[f"pred_r{k}"])) for m in sel
                    if m.get(f"real_r{k}") not in ("", None)]
            cells.append(f"{mean(v[0] for v in vals):+.2f} (pred {mean(v[1] for v in vals):+.2f}, "
                         f"n {len(vals)})" if vals else "—")
        print(f"| {label} | " + " | ".join(cells) + f" | {len(sel)} |")


# ------------------------------------------------------------ policy

def views(gw):
    data = json.loads((OUT / f"gw{gw}.json").read_text())
    blend = view_from(data["players"])
    prior = view_from(data["players"], "prior_ep_gw")
    for pid in data["squad"]:  # unscored squad players: EP 0 in both views
        prior.setdefault(pid, blend[pid])
    market = Market({int(k): v for k, v in data["sell"].items()}, data["bank"],
                    data["free_transfers"], data["sell_basis"])
    return data, blend, prior, market


def greedy(gw, bar, free, cache={}):
    key = (gw, bar, free)
    if key not in cache:
        data, blend, prior, market = views(gw)
        objective_module.FREE_GATE = bar
        objective_module.HIT_GATE = 1e9
        market = Market(market.sell, market.bank, free, market.sell_basis)
        taken = greedy_reference(data["squad"], market, blend, prior,
                                 calibrated=frozenset())
        objective_module.FREE_GATE, objective_module.HIT_GATE = 2.0, 6.0
        cache[key] = taken
    return cache[key]


def plan_value(gw, taken, actuals):
    data, blend, _prior, _m = views(gw)
    squad = list(data["squad"])
    after = list(squad)
    for s in taken:
        after = [s.move.into if p == s.move.out else p for p in after]
    rounds = list(range(gw, min(gw + 5, LAST_ROUND) + 1))
    real = sum(realised(after, blend, r - gw, actuals[r])[0]
               - realised(squad, blend, r - gw, actuals[r])[0] for r in rounds)
    pred = sum(objective_module._points(after, blend, r - gw)
               - objective_module._points(squad, blend, r - gw) for r in rounds)
    return real / len(rounds), pred / len(rounds)


def policy(actuals):
    print("\n#### Greedy plan at each bar (free moves only, prior-only ≥ 0, actual free "
          "transfers of that GW)\n")
    bars = [2.0, 1.5, 1.0, 0.5, 0.0]
    print("| GW | Free | " + " | ".join(f"bar {b}: moves" for b in bars) + " |")
    print("|---|---|" + "---|" * len(bars))
    per = {b: {} for b in bars}
    for gw in GWS:
        data = views(gw)[0]
        cells = []
        for b in bars:
            taken = greedy(gw, b, data["free_transfers"])
            real, pred = plan_value(gw, taken, actuals)
            per[b][gw] = (real, pred, taken)
            names = ", ".join(f"{data['players'][str(s.move.out)]['name']}→"
                              f"{data['players'][str(s.move.into)]['name']} {s.blend:+.2f}"
                              for s in taken) or "none"
            cells.append(f"{names} (real {real:+.2f}, pred {pred:+.2f})")
        print(f"| {gw} | {data['free_transfers']} | " + " | ".join(cells) + " |")
    print("\n#### Lowering the bar: extra realised gain per round over the 2.0 plan\n")
    print("| Bar | GWs where the plan differs | Extra predicted / round | "
          "Extra realised / round | 90% CI | Draws > 0 |")
    print("|---|---|---|---|---|---|")
    for b in bars[1:]:
        groups = {g: [per[b][g][0] - per[2.0][g][0]] for g in GWS}
        diff = [g for g in GWS if [s.move for s in per[b][g][2]] != [s.move for s in per[2.0][g][2]]]
        pred = mean(per[b][g][1] - per[2.0][g][1] for g in GWS)
        print(f"| {b} | {len(diff)} ({', '.join(map(str, diff))}) | {pred:+.2f} | "
              f"{fmt(cluster_boot(groups))} |")
    return per


def option_value(actuals):
    print("\n#### Value of one more free transfer at the 2.0 bar (option-value proxy)\n")
    print("| GW | Free | Moves with free | Moves with free + 1 | Extra realised / round | "
          "Extra predicted / round |")
    print("|---|---|---|---|---|---|")
    groups, preds = {}, []
    for gw in GWS:
        data = views(gw)[0]
        ft = data["free_transfers"]
        a, b = greedy(gw, 2.0, ft), greedy(gw, 2.0, ft + 1)
        ra, pa = plan_value(gw, a, actuals)
        rb, pb = plan_value(gw, b, actuals)
        groups[gw] = [rb - ra]
        preds.append(pb - pa)
        print(f"| {gw} | {ft} | {len(a)} | {len(b)} | {rb - ra:+.2f} | {pb - pa:+.2f} |")
    print(f"\nMean extra realised / round {fmt(cluster_boot(groups))}; "
          f"mean extra predicted / round {mean(preds):+.2f}")


# ------------------------------------------------------------ form

def load_form():
    rows = [r for r in csv.DictReader((OUT / "form.csv").open()) if int(r["gw"]) in GWS]
    for r in rows:
        r["gw"] = int(r["gw"])
        r["id"] = int(r["id"])
    return rows


def form_separation(form, moves):
    print("\n#### Does the flag predict that a player scores below his EP? "
          "(every player with p_start ≥ 0.5, residual = actual − EP per round)\n")
    print("| Definition | Flagged player-GWs | Flagged: residual / round | Not flagged | "
          "Difference [90% CI] | Draws < 0 |")
    print("|---|---|---|---|---|---|")
    for name, rule in DEFINITIONS.items():
        diffs = {}
        fl_all, un_all = [], []
        for gw in GWS:
            rows = [r for r in form if r["gw"] == gw and f(r["p_start0"]) >= 0.5
                    and int(r["n_h"]) > 0]
            fl = [(f(r["act_h"]) - f(r["pred_h"])) / int(r["n_h"]) for r in rows if rule(r)]
            un = [(f(r["act_h"]) - f(r["pred_h"])) / int(r["n_h"]) for r in rows if not rule(r)]
            fl_all += fl
            un_all += un
            if fl and un:
                diffs[gw] = (fl, un)
        rng = random.Random(SEED)
        keys = list(diffs)
        point = mean(fl_all) - mean(un_all)
        draws = []
        for _ in range(BOOT):
            pick = [rng.choice(keys) for _ in keys]
            a = [x for k in pick for x in diffs[k][0]]
            b = [x for k in pick for x in diffs[k][1]]
            draws.append(mean(a) - mean(b))
        draws.sort()
        print(f"| {name} | {len(fl_all)} | {mean(fl_all):+.3f} | {mean(un_all):+.3f} | "
              f"{point:+.3f} [{draws[int(.05 * BOOT)]:+.3f}, {draws[int(.95 * BOOT) - 1]:+.3f}] | "
              f"{sum(d < 0 for d in draws) / BOOT:.0%} |")

    print("\n#### Squad players only (the players a move can sell)\n")
    print("| Definition | Flagged squad player-GWs | Flagged: residual / round | Not flagged |")
    print("|---|---|---|---|")
    for name, rule in DEFINITIONS.items():
        rows = [r for r in form if r["in_squad"] == "1" and int(r["n_h"]) > 0]
        fl = [(f(r["act_h"]) - f(r["pred_h"])) / int(r["n_h"]) for r in rows if rule(r)]
        un = [(f(r["act_h"]) - f(r["pred_h"])) / int(r["n_h"]) for r in rows if not rule(r)]
        print(f"| {name} | {len(fl)} | {mean(fl):+.3f} | {mean(un):+.3f} |" if fl else
              f"| {name} | 0 | — | {mean(un):+.3f} |")

    print("\n#### Moves selling a flagged player: realised minus predicted per round "
          "(blend ≥ 0, prior-only ≥ 0)\n")
    print("| Definition | Flagged-sale moves | GWs | Realised − predicted, flagged | "
          "Same, unflagged sales | Difference [90% CI] |")
    print("|---|---|---|---|---|---|")
    index = {(r["gw"], r["id"]): r for r in form}
    for name, rule in DEFINITIONS.items():
        diffs = {}
        fl_all, un_all = [], []
        for gw in GWS:
            sel = [m for m in moves if m["gw"] == gw and m["blend6"] >= -EPS
                   and m["prior6"] >= -EPS]
            fl = [m["real_pr"] - m["pred_pr"] for m in sel if rule(index[(gw, m["out"])])]
            un = [m["real_pr"] - m["pred_pr"] for m in sel if not rule(index[(gw, m["out"])])]
            fl_all += fl
            un_all += un
            if fl and un:
                diffs[gw] = (fl, un)
        if not diffs:
            print(f"| {name} | {len(fl_all)} | 0 | — | — | — |")
            continue
        rng = random.Random(SEED)
        keys = list(diffs)
        draws = []
        for _ in range(BOOT):
            pick = [rng.choice(keys) for _ in keys]
            draws.append(mean(x for k in pick for x in diffs[k][0])
                         - mean(x for k in pick for x in diffs[k][1]))
        draws.sort()
        print(f"| {name} | {len(fl_all)} | {len(diffs)} | {mean(fl_all):+.2f} | "
              f"{mean(un_all):+.2f} | {mean(fl_all) - mean(un_all):+.2f} "
              f"[{draws[int(.05 * BOOT)]:+.2f}, {draws[int(.95 * BOOT) - 1]:+.2f}] |")
    return index


def flagged_buckets(moves, index, rule_name):
    rule = DEFINITIONS[rule_name]
    sel = [m for m in moves if rule(index[(m["gw"], m["out"])])]
    bucket_table(sel, f"Moves selling a player flagged by {rule_name} (prior-only ≥ 0)")
    unflagged = [m for m in moves if not rule(index[(m["gw"], m["out"])])]
    bucket_table(unflagged, f"Moves selling an unflagged player, {rule_name} (prior-only ≥ 0)")
    print("\nFlagged squad players by GW: " + "; ".join(
        f"GW{gw}: " + (", ".join(sorted({m['out_name'] for m in moves if m['gw'] == gw
                                         and rule(index[(gw, m['out'])])})) or "none")
        for gw in GWS))


# ------------------------------------------------------------ Mbeumo

def mbeumo(moves, actuals):
    print("\n#### Mbeumo (427)\n")
    data12 = json.loads((OUT / "gw12.json").read_text())
    p = data12["players"]["427"]
    rates = p["rates"]
    print(f"GW12 model rates: xg90 {rates['xg90']}, xa90 {rates['xa90']}, dc90 {rates['dc90']}; "
          f"EP6 {sum(p['ep_gw']):.2f}")
    fixtures = json.loads(Path("data/raw/gw12/fixtures.json").read_text())
    teams12 = bootstrap_teams(12)
    for label, window in (("GW12 (rounds 8-11)", range(8, 12)),
                          ("GW13 (rounds 9-11; round 12 not yet data-checked)", range(9, 12))):
        mins = sum(actuals[r].get(427, {}).get("minutes", 0) for r in window)
        xg = sum(float(actuals[r].get(427, {}).get("expected_goals") or 0) for r in window)
        xa = sum(float(actuals[r].get(427, {}).get("expected_assists") or 0) for r in window)
        pts = [actuals[r].get(427, {}).get("total_points", 0) for r in window]
        club = p["club"]
        xgf = xga = 0.0
        matches = 0
        for r in window:
            for fx in fixtures:
                if fx["event"] != r or club not in (fx["team_h"], fx["team_a"]):
                    continue
                matches += 1
                opp = fx["team_a"] if fx["team_h"] == club else fx["team_h"]
                for pid, s in actuals[r].items():
                    team = teams12.get(pid)
                    if team == club:
                        xgf += float(s.get("expected_goals") or 0)
                    elif team == opp:
                        xga += float(s.get("expected_goals") or 0)
        model = rates["xg90"] + rates["xa90"]
        recent = (xg + xa) * 90 / mins if mins else float("nan")
        print(f"- {label}: minutes {mins}, xG {xg:.2f}, xA {xa:.2f}, xGI/90 {recent:.3f} vs "
              f"model {model:.3f} (ratio {recent / model:.2f}; D1 flags below {RATE_SHARE}); "
              f"points {pts}; club xGD/match {(xgf - xga) / matches:+.2f} (D2 flags ≤ {CLUB_XGD})")
    print("\n| GW | Move | Blend EP6 | Prior-only | Rounds | Predicted | Realised |")
    print("|---|---|---|---|---|---|---|")
    for gw in GWS:
        sel = [m for m in moves if m["gw"] == gw and m["out"] == 427]
        if not sel:
            continue
        top = sorted(sel, key=lambda m: -m["blend6"])[:3]
        wirtz = [m for m in sel if m["into"] == 366]
        for m in top + [w for w in wirtz if w not in top]:
            print(f"| {gw} | Mbeumo → {m['in_name']} | {m['blend6']:+.2f} | {m['prior6']:+.2f} | "
                  f"{m['n_rounds']} | {m['pred']:+.2f} | {m['real']:+.0f} |")
    all_sales = [m for m in moves if m["out"] == 427 and m["blend6"] >= -EPS]
    if all_sales:
        print(f"\nEvery Mbeumo sale with blend ≥ 0: {len(all_sales)} moves, mean predicted "
              f"{mean(m['pred'] for m in all_sales):+.2f}, mean realised "
              f"{mean(m['real'] for m in all_sales):+.2f} over their horizons")
    w12 = [s for s in data12["singles"] if s[0] == 427 and s[1] == 366]
    print(f"GW12 table, Mbeumo → Wirtz: {w12 or 'not a legal single (price or club limit)'}")


def main():
    moves = load_moves()
    actuals = load_actuals()
    print("### Buckets, all decision GWs 3-11")
    bucket_table(moves, "All GWs, prior-only ≥ 0, FPL scoring with auto-subs")
    bucket_table(moves, "All GWs, prior-only < 0", prior_ok=False)
    bucket_table(moves, "All GWs, prior-only ≥ 0, objective accounting (no auto-subs)",
                 key="noas_pr")
    bucket_table(moves, "Full horizon only (GWs 3-6, six rounds each), prior-only ≥ 0", gws=FULL)
    bucket_table(moves, "Truncated horizons only (GWs 7-11), prior-only ≥ 0",
                 gws=[g for g in GWS if g not in FULL])
    bucket_table(moves, "Excluding the wildcard week GW8, prior-only ≥ 0",
                 gws=[g for g in GWS if g != 8])
    truncated_by_round(moves)
    pooled_bands(moves)
    slope(moves)
    per = policy(actuals)
    leave_one_out(per)
    option_value(actuals)
    form = load_form()
    index = form_separation(form, moves)
    for name in DEFINITIONS:
        flagged_buckets(moves, index, name)
    mbeumo(moves, actuals)
    mbeumo_flags()


# ------------------------------------------------------------ extras

def pooled_bands(moves):
    print("\n#### Pooled bands (prior-only ≥ 0)\n")
    print("| Band | Moves | GWs | Predicted / round | Realised / round | 90% CI | Draws > 0 | "
          "Realised ÷ predicted |")
    print("|---|---|---|---|---|---|---|---|")
    for lo, hi, label in ((0.5, 2.0, "[0.5, 2.0)"), (1.0, 2.0, "[1.0, 2.0)"),
                          (0.5, 99, "≥ 0.5"), (2.0, 99, "≥ 2.0")):
        sel = [m for m in moves if lo - EPS <= m["blend6"] < hi - EPS and m["prior6"] >= -EPS]
        groups = defaultdict(list)
        for m in sel:
            groups[m["gw"]].append(m["real_pr"])
        pred = mean(m["pred_pr"] for m in sel)
        real = mean(m["real_pr"] for m in sel)
        print(f"| {label} | {len(sel)} | {len(groups)} | {pred:+.2f} | {fmt(cluster_boot(groups))} "
              f"| {real / pred:.1f} |")


def slope(moves):
    print("\n#### Calibration slope: realised gain on predicted gain over the same rounds "
          "(least squares through the origin, GW bootstrap)\n")
    print("| Moves | n | GWs | Slope | 90% CI |")
    print("|---|---|---|---|---|")
    best = {}
    for m in moves:
        key = (m["gw"], m["out"])
        if m["blend6"] >= -EPS and (key not in best or m["blend6"] > best[key]["blend6"]):
            best[key] = m
    subsets = {
        "all legal singles": [m for m in moves],
        "blend ≥ 0, prior-only ≥ 0": [m for m in moves
                                      if m["blend6"] >= -EPS and m["prior6"] >= -EPS],
        "blend ≥ 0.5, prior-only ≥ 0": [m for m in moves
                                        if m["blend6"] >= 0.5 - EPS and m["prior6"] >= -EPS],
        "best single per sold player per GW, blend ≥ 0": list(best.values()),
    }

    def fit(items):
        sxx = sum(p * p for p, _ in items)
        return sum(p * r for p, r in items) / sxx if sxx else float("nan")

    for name, sel in subsets.items():
        groups = defaultdict(list)
        for m in sel:
            groups[m["gw"]].append((m["pred"], m["real"]))
        keys = list(groups)
        rng = random.Random(SEED)
        draws = sorted(fit([x for k in [rng.choice(keys) for _ in keys] for x in groups[k]])
                       for _ in range(BOOT))
        print(f"| {name} | {len(sel)} | {len(keys)} | "
              f"{fit([x for v in groups.values() for x in v]):.2f} | "
              f"[{draws[int(.05 * BOOT)]:.2f}, {draws[int(.95 * BOOT) - 1]:.2f}] |")


def leave_one_out(per):
    print("\n#### Lowering the bar, leaving one GW out (extra realised / round over the "
          "2.0 plan)\n")
    print("| Bar | All GWs | " + " | ".join(f"without GW{g}" for g in GWS) + " |")
    print("|---|---|" + "---|" * len(GWS))
    for b in (1.5, 1.0, 0.5):
        diffs = {g: per[b][g][0] - per[2.0][g][0] for g in GWS}
        cells = [f"{mean(v for k, v in diffs.items() if k != g):+.2f}" for g in GWS]
        print(f"| {b} | {mean(diffs.values()):+.2f} | " + " | ".join(cells) + " |")


def mbeumo_flags():
    print("\n#### Mbeumo's flags by decision GW (GW12 window: rounds 8-11)\n")
    print("| GW | Window minutes | xGI/90 last 4 | Model xGI/90 | Ratio | D1 | Club xGD/match "
          "| D2 |")
    print("|---|---|---|---|---|---|---|---|")
    for r in csv.DictReader((OUT / "form.csv").open()):
        if r["id"] != "427":
            continue
        mins = f(r["mins"])
        recent = (f(r["xg"]) + f(r["xa"])) * 90 / mins if mins else float("nan")
        model = f(r["xg90_model"]) + f(r["xa90_model"])
        xgd = (f(r["club_xgf"]) - f(r["club_xga"])) / f(r["matches"])
        print(f"| {r['gw']} | {mins:.0f} | {recent:.3f} | {model:.3f} | {recent / model:.2f} | "
              f"{'yes' if player_flag(r) else 'no'} | {xgd:+.2f} | "
              f"{'yes' if club_flag(r) else 'no'} |")


if __name__ == "__main__":
    main()
