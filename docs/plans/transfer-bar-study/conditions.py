"""Follow-up: conditions under which a HIGHER bar would have helped, and how
the transfers actually made this season turned out. Prints markdown.

Condition list, fixed before any result was seen (six conditions; C5 and
C6 have levels, so eleven comparisons in all):
- C1 bought player's decision-time p_start (p_start_gw[0]) < 0.8;
- C2 bought player plays for a promoted club, or has no past PL season
  (his model prior is the league mean);
- C3 bought player started fewer than half his club's completed matches
  this season (rounds before GW N);
- C4 sold player is a nailed starter: decision-time p_start ≥ 0.9;
- C5 position of the move (GKP, DEF, MID, FWD; each against the rest);
- C6 bought player's price band (< £5.5m, £5.5m-7.9m, ≥ £8.0m; each
  against the rest).

Move residual = (realised − predicted gain) per round over the move's
horizon. A raising condition is supported only if its moves realise clearly
less than predicted compared with the other moves.

Run from the repo root:
PYTHONPATH=docs/plans/transfer-bar-study uv run python \
    docs/plans/transfer-bar-study/conditions.py > docs/plans/transfer-bar-study/out/conditions.md
"""
from __future__ import annotations

import csv
import json
from collections import defaultdict
from pathlib import Path
from statistics import mean

from fpl.objective import _points
from fpl.state import parse_state
from realise import LAST_ROUND, RAW, load_actuals, realised, view_from
from windows import cell, diff_boot

HERE = Path(__file__).resolve().parent
OUT = HERE / "out"
GWS = list(range(3, 12))
EPS = 1e-9


def context():
    actuals = load_actuals()
    fixtures = json.loads((RAW / "gw12" / "fixtures.json").read_text())
    teams = {t["id"]: t["short_name"]
             for t in json.loads((RAW / "gw12" / "bootstrap.json").read_text())["teams"]}
    promoted = {name for name, prior in
                json.loads(Path("data/analysis/club-priors.json").read_text())["clubs"].items()
                if prior["promoted"]}
    club_matches = defaultdict(int)  # (club, gw) -> completed matches in rounds < gw
    for gw in GWS:
        for fx in fixtures:
            if fx["event"] and fx["event"] < gw and fx["finished"]:
                club_matches[(fx["team_h"], gw)] += 1
                club_matches[(fx["team_a"], gw)] += 1
    return actuals, teams, promoted, club_matches


def conditions(actuals, teams, promoted, club_matches):
    def starts(pid, gw):
        return sum(actuals[r].get(pid, {}).get("starts", 0) for r in range(1, gw))

    def bought(m, P):
        return P[str(m["into"])]

    conds = {
        "C1 bought p_start < 0.8": lambda m, P, gw: bought(m, P)["p_start_gw"][0] < 0.8 - EPS,
        "C2 bought promoted club or no past PL season": lambda m, P, gw:
            teams[bought(m, P)["club"]] in promoted
            or (bought(m, P).get("rates") or {}).get("prior_source") == "league_mean",
        "C3 bought started < half his club's matches": lambda m, P, gw:
            club_matches[(bought(m, P)["club"], gw)] > 0
            and starts(int(m["into"]), gw) < 0.5 * club_matches[(bought(m, P)["club"], gw)],
        "C4 sold p_start ≥ 0.9": lambda m, P, gw: P[str(m["out"])]["p_start_gw"][0] >= 0.9 - EPS,
    }
    for pos in ("GKP", "DEF", "MID", "FWD"):
        conds[f"C5 position {pos}"] = lambda m, P, gw, pos=pos: m["pos"] == pos
    bands = (("< £5.5m", 0, 55), ("£5.5m–7.9m", 55, 80), ("≥ £8.0m", 80, 10_000))
    for label, lo, hi in bands:
        conds[f"C6 bought {label}"] = lambda m, P, gw, lo=lo, hi=hi: \
            lo <= bought(m, P)["price"] < hi
    return conds


def condition_table(moves, players, conds):
    print("\n#### Conditions where a higher bar might help (move residual = realised − "
          "predicted per round; difference = flagged − rest)\n")
    print("A raising condition needs a difference clearly below 0. Draws > 0 is the share "
          "of bootstrap draws above 0, so a low share supports raising the bar.\n")
    print("| Condition | Sample | Difference / round | 90% CI | Draws > 0 | n flagged | "
          "Flagged: predicted / round | Flagged: realised / round |")
    print("|---|---|---|---|---|---|---|---|")
    for name, cond in conds.items():
        for label, keep in (("blend ≥ 0 & prior ≥ 0", lambda b, p: b >= -EPS and p >= -EPS),
                            ("blend ≥ 0.5 & prior ≥ 0", lambda b, p: b >= 0.5 - EPS
                             and p >= -EPS),
                            ("blend ≥ −2 (any prior)", lambda b, p: b >= -2 - EPS)):
            groups = defaultdict(lambda: ([], []))
            pred, real = [], []
            for m in moves:
                gw = int(m["gw"])
                if not keep(float(m["blend6"]), float(m["prior6"])):
                    continue
                n = int(m["n_rounds"])
                resid = (float(m["real"]) - float(m["pred"])) / n
                hit = cond(m, players[gw], gw)
                groups[gw][0 if hit else 1].append(resid)
                if hit:
                    pred.append(float(m["pred"]) / n)
                    real.append(float(m["real"]) / n)
            extra = (f"{mean(pred):+.2f} | {mean(real):+.2f}" if pred else "— | —")
            print(f"| {name} | {label} | {cell(diff_boot(groups))} | {extra} |")


def picks(gw):
    state = parse_state(Path(f"data/decisions/gw{gw}/final.md").read_text(encoding="utf-8"))
    return [p.id for p in sorted(state.picks.picks, key=lambda p: p.position)], state


def made_transfers(actuals, moves):
    print("\n#### Transfers actually made (decision-time view, squads held over the horizon)\n")
    print("| GW | Transfers | Rounds | Predicted gain (EP over those rounds) | Realised gain "
          "(points) | Each move's single marginal EP6 (blend / prior-only), realised |")
    print("|---|---|---|---|---|---|")
    single = {(int(m["gw"]), int(m["out"]), int(m["into"])): m for m in moves}
    totals = []
    for gw in GWS:
        before, _ = picks(gw - 1)
        after, state = picks(gw)
        outs = [p for p in before if p not in after]
        ins = [p for p in after if p not in before]
        if not outs:
            continue
        data = json.loads((OUT / f"gw{gw}.json").read_text())
        view = view_from(data["players"])
        P = data["players"]
        # Pair each sale with a purchase of the same position, in STATE order.
        pairs = []
        remaining = list(ins)
        for o in outs:
            match = next(i for i in remaining if P[str(i)]["pos"] == P[str(o)]["pos"])
            remaining.remove(match)
            pairs.append((o, match))
        rounds = list(range(gw, min(gw + 5, LAST_ROUND) + 1))
        squad_after = list(before)
        for o, i in pairs:
            squad_after[squad_after.index(o)] = i
        pred = sum(_points(squad_after, view, r - gw) - _points(before, view, r - gw)
                   for r in rounds)
        real = sum(realised(squad_after, view, r - gw, actuals[r])[0]
                   - realised(before, view, r - gw, actuals[r])[0] for r in rounds)
        totals.append((gw, len(pairs), pred, real, len(rounds)))
        names = ", ".join(f"{P[str(o)]['name']} → {P[str(i)]['name']}" for o, i in pairs)
        each = "; ".join(
            (f"{s['blend6']} / {s['prior6']}, {float(s['real']):+.0f}"
             if (s := single.get((gw, o, i))) else "not a legal single")
            for o, i in pairs)
        chip = f" ({state.chip})" if state.chip == "wildcard" else ""
        print(f"| {gw}{chip} | {names} | {len(rounds)} | {pred:+.2f} | {real:+.0f} | {each} |")
    plain = [t for t in totals if t[0] != 8]
    print(f"\nWithout the wildcard: {sum(t[1] for t in plain)} transfers in {len(plain)} GWs, "
          f"predicted {sum(t[2] for t in plain):+.2f}, realised {sum(t[3] for t in plain):+.0f}.")
    print(f"With the wildcard: predicted {sum(t[2] for t in totals):+.2f}, "
          f"realised {sum(t[3] for t in totals):+.0f}.")


def main() -> None:
    actuals, teams, promoted, club_matches = context()
    moves = [m for m in csv.DictReader((OUT / "moves.csv").open()) if int(m["gw"]) in GWS]
    players = {gw: json.loads((OUT / f"gw{gw}.json").read_text())["players"] for gw in GWS}
    condition_table(moves, players, conditions(actuals, teams, promoted, club_matches))
    made_transfers(actuals, moves)


if __name__ == "__main__":
    main()
