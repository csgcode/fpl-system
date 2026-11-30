"""Prior-only gate study: does "prior-only ≥ 0" separate moves that truly
gained from moves that did not, and does any alternative do better?

Reads out/moves.csv (realise.py), out/gw{N}.json (build_moves.py) and the
event-live snapshots (window features via windows.features, club xG summed
over every player in the bootstrap). Prints markdown.

Errors: cluster-robust (CR1) standard errors, one clustering at a time — by
decision GW, by bought player, by sold player, by bought player's club —
reported as t-values, plus the range of the estimate when each GW is left out
in turn. Pure standard library.

Run from the repo root:
PYTHONPATH=docs/plans/transfer-bar-study uv run python \
    docs/plans/transfer-bar-study/prior_gate.py > docs/plans/transfer-bar-study/out/prior-gate.md
"""
from __future__ import annotations

import csv
import json
import math
from collections import defaultdict
from pathlib import Path
from statistics import mean

from realise import RAW, load_actuals
from windows import FLAGS, features

HERE = Path(__file__).resolve().parent
OUT = HERE / "out"
GWS = list(range(3, 12))
EPS = 1e-9
W = 3  # form window picked in the follow-up


# ------------------------------------------------------------ errors

def cr_mean(rows, value, cluster) -> tuple[float, float, int]:
    """(mean, CR1 standard error, clusters)."""
    xs = [value(r) for r in rows]
    n = len(xs)
    m = sum(xs) / n
    sums = defaultdict(float)
    for r, x in zip(rows, xs):
        sums[cluster(r)] += x - m
    g = len(sums)
    if g < 2:
        return m, float("nan"), g
    var = g / (g - 1) * sum(s * s for s in sums.values()) / (n * n)
    return m, math.sqrt(var), g


def cr_diff(rows, value, flag, cluster) -> tuple[float, float, int]:
    """OLS of value on [1, flag]: (flag coefficient, CR1 SE, clusters)."""
    y = [value(r) for r in rows]
    d = [1.0 if flag(r) else 0.0 for r in rows]
    n, n1 = len(y), sum(d)
    if n1 == 0 or n1 == n:
        return float("nan"), float("nan"), 0
    m1 = sum(yi for yi, di in zip(y, d) if di) / n1
    m0 = sum(yi for yi, di in zip(y, d) if not di) / (n - n1)
    b = m1 - m0
    # (X'X)^-1 for X = [1, d]
    det = n * n1 - n1 * n1
    inv = ((n1 / det, -n1 / det), (-n1 / det, n / det))
    scores = defaultdict(lambda: [0.0, 0.0])
    for r, yi, di in zip(rows, y, d):
        u = yi - (m1 if di else m0)
        s = scores[cluster(r)]
        s[0] += u
        s[1] += di * u
    g = len(scores)
    meat = [[0.0, 0.0], [0.0, 0.0]]
    for s in scores.values():
        for i in range(2):
            for j in range(2):
                meat[i][j] += s[i] * s[j]
    # variance of b = row 2 of inv · meat · inv column 2
    v = sum(inv[1][i] * meat[i][j] * inv[j][1] for i in range(2) for j in range(2))
    v *= g / (g - 1) * (n - 1) / (n - 2)
    return b, math.sqrt(v) if v > 0 else float("nan"), g


CLUSTERS = {
    "GW": lambda r: r["gw"],
    "in": lambda r: r["into"],
    "out": lambda r: r["out"],
    "club": lambda r: r["in_club"],
}


def tvals(rows, value) -> str:
    parts = []
    for name, cl in CLUSTERS.items():
        m, se, g = cr_mean(rows, value, cl)
        parts.append(f"{m / se:+.1f}" if se == se and se > 0 else "—")
    return "/".join(parts)


def tdiff(rows, value, flag) -> tuple[float, str]:
    parts, b = [], float("nan")
    for name, cl in CLUSTERS.items():
        b, se, g = cr_diff(rows, value, flag, cl)
        parts.append(f"{b / se:+.1f}" if se == se and se > 0 else "—")
    return b, "/".join(parts)


def loo(rows, value) -> str:
    gws = sorted({r["gw"] for r in rows})
    if len(gws) < 2:
        return "—"
    vals = [mean(value(r) for r in rows if r["gw"] != g) for g in gws
            if any(r["gw"] != g for r in rows)]
    return f"[{min(vals):+.2f}, {max(vals):+.2f}]"


# ------------------------------------------------------------ data

def load():
    players = {gw: json.loads((OUT / f"gw{gw}.json").read_text())["players"]
               for gw in GWS + [12]}
    rows = []
    for m in csv.DictReader((OUT / "moves.csv").open()):
        gw = int(m["gw"])
        if gw not in GWS:
            continue
        n = int(m["n_rounds"])
        P = players[gw]
        into, out = int(m["into"]), int(m["out"])
        rows.append({
            "gw": gw, "out": out, "into": into, "pos": m["pos"],
            "out_name": m["out_name"], "in_name": m["in_name"],
            "blend": float(m["blend6"]), "prior": float(m["prior6"]),
            "real": float(m["real"]), "pred": float(m["pred"]), "n": n,
            "real_pr": float(m["real"]) / n, "pred_pr": float(m["pred"]) / n,
            "in_club": P[str(into)]["club"], "out_club": P[str(out)]["club"],
            "in_price": P[str(into)]["price"],
            "in_rates": P[str(into)].get("rates") or {},
            "out_rates": P[str(out)].get("rates") or {},
            "in_gap": sum(P[str(into)]["ep_gw"]) - sum(P[str(into)]["prior_ep_gw"] or [0] * 6),
            "out_gap": sum(P[str(out)]["ep_gw"]) - sum(P[str(out)]["prior_ep_gw"] or [0] * 6),
        })
    return rows, players


def real_pr(r):
    return r["real_pr"]


# ------------------------------------------------------------ 1. grid

def grid(rows):
    print("\n#### 1. Realised gain per round by prior-only band × blend band\n")
    print("t-values: CR1, clustered by GW / bought player / sold player / bought "
          "player's club. LOO = range of the cell mean when each GW is left out.\n")
    print("| Prior-only | Blend | Moves | GWs | Predicted / round | Realised / round | "
          "t (GW/in/out/club) | LOO-GW range | Share > 0 | Share < 0 |")
    print("|---|---|---|---|---|---|---|---|---|---|")
    pbands = [(-99, -2, "< −2"), (-2, -1, "[−2, −1)"), (-1, 0, "[−1, 0)"), (0, 99, "≥ 0")]
    bbands = [(0, 1, "[0, 1)"), (1, 1.5, "[1, 1.5)"), (1.5, 99, "≥ 1.5")]
    for blo, bhi, bl in bbands:
        for plo, phi, pl in pbands:
            cell = [r for r in rows if blo - EPS <= r["blend"] < bhi - EPS
                    and plo - EPS <= r["prior"] < phi - EPS]
            if not cell:
                print(f"| {pl} | {bl} | 0 | | | | | | | |")
                continue
            print(f"| {pl} | {bl} | {len(cell)} | {len({r['gw'] for r in cell})} | "
                  f"{mean(r['pred_pr'] for r in cell):+.2f} | "
                  f"{mean(real_pr(r) for r in cell):+.2f} | {tvals(cell, real_pr)} | "
                  f"{loo(cell, real_pr)} | {sum(r['real'] > 0 for r in cell) / len(cell):.0%} | "
                  f"{sum(r['real'] < 0 for r in cell) / len(cell):.0%} |")


# ------------------------------------------------------------ 2. gates

GATES = {
    "blend bar only (no prior condition)": lambda r, bar: r["blend"] >= bar - EPS,
    "prior ≥ 0 (current)": lambda r, bar: r["blend"] >= bar - EPS and r["prior"] >= -EPS,
    "prior ≥ −1": lambda r, bar: r["blend"] >= bar - EPS and r["prior"] >= -1 - EPS,
    "prior ≥ −0.5 × blend": lambda r, bar: r["blend"] >= bar - EPS
        and r["prior"] >= -0.5 * r["blend"] - EPS,
    "prior ≥ −1 × blend": lambda r, bar: r["blend"] >= bar - EPS
        and r["prior"] >= -r["blend"] - EPS,
    "mix ½ blend + ½ prior ≥ bar": lambda r, bar: 0.5 * r["blend"] + 0.5 * r["prior"]
        >= bar - EPS,
    "mix ¾ blend + ¼ prior ≥ bar": lambda r, bar: 0.75 * r["blend"] + 0.25 * r["prior"]
        >= bar - EPS,
}


def gates(rows):
    print("\n#### 2. Alternative gates: the moves each one admits\n")
    print("Per move. Realised gain is per round over the move's horizon. Losses = sum of "
          "realised points over the horizon of admitted moves that lost.\n")
    print("| Bar | Gate | Admitted | GWs | (GW, sold) pairs | Predicted / round | "
          "Realised / round | t (GW/in/out/club) | LOO-GW range | Share > 0 | Share < 0 | "
          "Losses (pts) |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|")
    for bar in (1.0, 1.5, 2.0):
        for name, gate in GATES.items():
            adm = [r for r in rows if gate(r, bar)]
            if not adm:
                print(f"| {bar} | {name} | 0 | | | | | | | | | |")
                continue
            print(f"| {bar} | {name} | {len(adm)} | {len({r['gw'] for r in adm})} | "
                  f"{len({(r['gw'], r['out']) for r in adm})} | "
                  f"{mean(r['pred_pr'] for r in adm):+.2f} | {mean(real_pr(r) for r in adm):+.2f} | "
                  f"{tvals(adm, real_pr)} | {loo(adm, real_pr)} | "
                  f"{sum(r['real'] > 0 for r in adm) / len(adm):.0%} | "
                  f"{sum(r['real'] < 0 for r in adm) / len(adm):.0%} | "
                  f"{sum(r['real'] for r in adm if r['real'] < 0):+.0f} |")

    print("\n#### 2b. Does the prior-only condition filter losers? Moves that pass the blend "
          "bar, split by the condition (difference = admitted − filtered out)\n")
    print("| Bar | Condition | Admitted: n, realised / round | Filtered out: n, realised / "
          "round | Difference | t (GW/in/out/club) |")
    print("|---|---|---|---|---|---|")
    conds = {
        "prior ≥ 0": lambda r: r["prior"] >= -EPS,
        "prior ≥ −1": lambda r: r["prior"] >= -1 - EPS,
        "prior ≥ −0.5 × blend": lambda r: r["prior"] >= -0.5 * r["blend"] - EPS,
        "prior ≥ −1 × blend": lambda r: r["prior"] >= -r["blend"] - EPS,
    }
    for bar in (1.0, 1.5):
        pool = [r for r in rows if r["blend"] >= bar - EPS]
        for name, cond in conds.items():
            a = [r for r in pool if cond(r)]
            f = [r for r in pool if not cond(r)]
            if not a or not f:
                continue
            b, ts = tdiff(pool, real_pr, cond)
            print(f"| {bar} | {name} | {len(a)}, {mean(real_pr(r) for r in a):+.2f} | "
                  f"{len(f)}, {mean(real_pr(r) for r in f):+.2f} | {b:+.2f} | {ts} |")

    print("\n#### 2c. What the optimizer would have taken: per GW, the admitted move with the "
          "highest blend (one free transfer)\n")
    print("| Bar | Gate | GWs with a move | Realised / round, mean over those GWs | "
          "Moves (realised total) |")
    print("|---|---|---|---|---|")
    for bar in (1.0, 1.5):
        for name, gate in GATES.items():
            picks = []
            for gw in GWS:
                adm = [r for r in rows if r["gw"] == gw and gate(r, bar)]
                if adm:
                    picks.append(max(adm, key=lambda r: (r["blend"], -r["out"], -r["into"])))
            if not picks:
                print(f"| {bar} | {name} | 0 | — | — |")
                continue
            text = "; ".join(f"GW{p['gw']} {p['out_name']}→{p['in_name']} "
                             f"{p['blend']:+.2f}/{p['prior']:+.2f} ({p['real']:+.0f})" for p in picks)
            print(f"| {bar} | {name} | {len(picks)} | "
                  f"{mean(real_pr(p) for p in picks):+.2f} | {text} |")


# ------------------------------------------------------------ 3. why

def why(rows, feats):
    print("\n#### 3. Why blend and prior-only disagree (moves with blend ≥ 1)\n")
    print("Gap = a player's blend EP6 − his prior-only EP6: positive when this season's "
          "data lifts him above his earlier seasons. Flags read on window "
          f"{W} rounds (club xG over every player).\n")
    pool = [r for r in rows if r["blend"] >= 1 - EPS]
    groups = {"prior < 0 (disagree)": [r for r in pool if r["prior"] < -EPS],
              "prior ≥ 0 (agree)": [r for r in pool if r["prior"] >= -EPS]}

    def flag(r, name, side):
        return FLAGS[name](feats[(r["gw"], W, r["into"] if side == "in" else r["out"])])

    stats = {
        "bought: gap (blend − prior EP6), mean": lambda g: f"{mean(r['in_gap'] for r in g):+.2f}",
        "sold: gap (blend − prior EP6), mean": lambda g: f"{mean(r['out_gap'] for r in g):+.2f}",
        "bought: no past PL season (league-mean prior)": lambda g:
            f"{sum(r['in_rates'].get('prior_source') == 'league_mean' for r in g) / len(g):.0%}",
        "bought: prior weight, mean": lambda g:
            f"{mean(r['in_rates'].get('prior_weight', float('nan')) for r in g):.2f}",
        "bought: in form, D1 buy": lambda g:
            f"{sum(flag(r, 'D1 buy (own rate ≥ 1.5×)', 'in') for r in g) / len(g):.0%}",
        "bought: club doing well, D2 buy": lambda g:
            f"{sum(flag(r, 'D2 buy (club xGD ≥ +0.5)', 'in') for r in g) / len(g):.0%}",
        "sold: out of form, D1 sell": lambda g:
            f"{sum(flag(r, 'D1 sell (own rate < 0.6×)', 'out') for r in g) / len(g):.0%}",
        "sold: club doing badly, D2 sell": lambda g:
            f"{sum(flag(r, 'D2 sell (club xGD ≤ −0.5)', 'out') for r in g) / len(g):.0%}",
        "position DEF": lambda g: f"{sum(r['pos'] == 'DEF' for r in g) / len(g):.0%}",
        "bought price < £5.5m": lambda g: f"{sum(r['in_price'] < 55 for r in g) / len(g):.0%}",
        "distinct bought players": lambda g: f"{len({r['into'] for r in g})}",
        "moves": lambda g: f"{len(g)}",
    }
    print("| Feature | " + " | ".join(groups) + " |")
    print("|---|---|---|")
    for name, fn in stats.items():
        print(f"| {name} | " + " | ".join(fn(g) for g in groups.values()) + " |")

    print("\nDisagreeing moves (blend ≥ 1, prior < 0) split by flag: realised / round\n")
    print("| Flag | Flagged: n, realised / round | Not flagged: n, realised / round | "
          "Difference | t (GW/in/out/club) |")
    print("|---|---|---|---|---|")
    dis = groups["prior < 0 (disagree)"]
    splits = {
        "bought gap > sold gap + 2 (this season lifts the buy)":
            lambda r: r["in_gap"] - r["out_gap"] > 2,
        "bought: no past PL season": lambda r: r["in_rates"].get("prior_source") == "league_mean",
        "bought: D1 buy": lambda r: flag(r, "D1 buy (own rate ≥ 1.5×)", "in"),
        "sold: D2 sell": lambda r: flag(r, "D2 sell (club xGD ≤ −0.5)", "out"),
        "sold: D1 sell": lambda r: flag(r, "D1 sell (own rate < 0.6×)", "out"),
    }
    for name, fn in splits.items():
        a = [r for r in dis if fn(r)]
        b_ = [r for r in dis if not fn(r)]
        if not a or not b_:
            print(f"| {name} | {len(a)} | {len(b_)} | — | — |")
            continue
        b, ts = tdiff(dis, real_pr, fn)
        print(f"| {name} | {len(a)}, {mean(real_pr(r) for r in a):+.2f} | "
              f"{len(b_)}, {mean(real_pr(r) for r in b_):+.2f} | {b:+.2f} | {ts} |")

    print("\nEvery disagreeing move with blend ≥ 1 (bought player's prior source and gaps):\n")
    print("| GW | Move | Blend / prior | Bought gap | Sold gap | Bought prior source | "
          "Realised (rounds) |")
    print("|---|---|---|---|---|---|---|")
    for r in sorted(dis, key=lambda r: (r["gw"], -r["blend"])):
        print(f"| {r['gw']} | {r['out_name']} → {r['in_name']} | {r['blend']:+.2f} / "
              f"{r['prior']:+.2f} | {r['in_gap']:+.1f} | {r['out_gap']:+.1f} | "
              f"{r['in_rates'].get('prior_source', '—')} | {r['real']:+.0f} ({r['n']}) |")


# ------------------------------------------------------------ 4. validity + GW12

def validity(rows):
    print("\n#### 4. Where the near-bar moves come from\n")
    print("| Blend ≥ 1 moves | GW3–8 (squad before the wildcard) | GW9–11 (wildcard squad) |")
    print("|---|---|---|")
    for label, cond in (("prior ≥ 0", lambda r: r["prior"] >= -EPS),
                        ("prior < 0", lambda r: r["prior"] < -EPS)):
        pool = [r for r in rows if r["blend"] >= 1 - EPS and cond(r)]
        early = [r for r in pool if r["gw"] <= 8]
        late = [r for r in pool if r["gw"] >= 9]

        def txt(g):
            return f"{len(g)} moves, realised {mean(real_pr(r) for r in g):+.2f} / round" \
                if g else "0"
        print(f"| {label} | {txt(early)} | {txt(late)} |")


def gw12(players):
    data = json.loads((OUT / "gw12.json").read_text())
    P = data["players"]
    rows = [{"blend": b, "prior": p, "label": f"{P[str(o)]['name']} → {P[str(i)]['name']}"}
            for o, i, b, p in data["singles"]]
    print("\n#### GW12: what each rule would admit\n")
    print("| Bar | Gate | Moves admitted at GW12 |")
    print("|---|---|---|")
    for bar in (1.0, 1.5, 2.0):
        for name, gate in GATES.items():
            adm = sorted((r for r in rows if gate(r, bar)), key=lambda r: -r["blend"])
            text = ", ".join(f"{r['label']} {r['blend']:+.3f}/{r['prior']:+.3f}"
                             for r in adm[:5]) or "none"
            print(f"| {bar} | {name} | {text} |")
    top = sorted(rows, key=lambda r: -r["blend"])[:5]
    print("\nGW12 top singles by blend: " + "; ".join(
        f"{r['label']} {r['blend']:+.3f}/{r['prior']:+.3f}" for r in top))
    top = sorted(rows, key=lambda r: -(0.75 * r["blend"] + 0.25 * r["prior"]))[:3]
    print("\nGW12 top singles by ¾ blend + ¼ prior: " + "; ".join(
        f"{r['label']} {0.75 * r['blend'] + 0.25 * r['prior']:+.3f}" for r in top))


def d2_honest(feats):
    print("\n#### D2 sell with club xG over every player, cluster-robust\n")
    print("Player residual (actual − EP per round, p_start ≥ 0.5), flagged − rest. "
          "t clustered by GW / player / club.\n")
    print("| Window | Flagged player-GWs | Difference / round | t (GW/player/club) | "
          "LOO-GW range |")
    print("|---|---|---|---|---|")
    rows = []
    for r in csv.DictReader((OUT / "form.csv").open()):
        gw = int(r["gw"])
        if gw in GWS and float(r["p_start0"]) >= 0.5 and int(r["n_h"]) > 0:
            rows.append({"gw": gw, "id": int(r["id"]), "club": r["club"],
                         "res": (float(r["act_h"]) - float(r["pred_h"])) / int(r["n_h"])})
    clusters = {"GW": lambda r: r["gw"], "player": lambda r: r["id"],
                "club": lambda r: r["club"]}
    for w in (3, 4, 5, 6):
        flag = FLAGS["D2 sell (club xGD ≤ −0.5)"]

        def hit(r, w=w):
            return flag(feats[(r["gw"], w, r["id"])])
        ts = []
        b = float("nan")
        for cl in clusters.values():
            b, se, g = cr_diff(rows, lambda r: r["res"], hit, cl)
            ts.append(f"{b / se:+.1f}")
        loo_vals = []
        for g in GWS:
            sub = [r for r in rows if r["gw"] != g]
            a = [r["res"] for r in sub if hit(r)]
            o = [r["res"] for r in sub if not hit(r)]
            loo_vals.append(mean(a) - mean(o))
        print(f"| {w} | {sum(hit(r) for r in rows)} | {b:+.3f} | {'/'.join(ts)} | "
              f"[{min(loo_vals):+.3f}, {max(loo_vals):+.3f}] |")


def main() -> None:
    rows, players = load()
    actuals = load_actuals()
    fixtures = json.loads((RAW / "gw12" / "fixtures.json").read_text())
    feats = features(actuals, fixtures)
    d2_honest(feats)
    grid(rows)
    gates(rows)
    why(rows, feats)
    validity(rows)
    gw12(players)


if __name__ == "__main__":
    main()
