"""Step 2: realised value of every legal single move, and the out-of-form
features of every player, from the event-live snapshots.

Reads out/gw{N}.json (build_moves.py). For each decision GW N in 3..11 the
horizon is rounds N..min(N+5, LAST_ROUND). In every round the XI, captain,
vice-captain and bench order are chosen from the decision-time blend ep_gw
(fpl.objective.best_lineup), never from hindsight, then scored with actual
points:
- `real`: FPL rules — a starter with 0 minutes is replaced by the first bench
  player (bench order as best_lineup gives it) who played and keeps a legal
  formation; a captain with 0 minutes passes the armband to the vice (the
  XI's second-highest EP);
- `real_noas`: the objective's own accounting — bench scores nothing, no vice.

A move's realised gain is realised(squad after) − realised(squad before),
each held unchanged over the horizon. Writes out/moves.csv, out/form.csv.
"""
from __future__ import annotations

import csv
import json
from collections import defaultdict
from pathlib import Path

from fpl.models import Position
from fpl.objective import Row, _points, best_lineup

HERE = Path(__file__).resolve().parent
OUT = HERE / "out"
RAW = Path("data/raw")
LAST_ROUND = 11
DECISION_GWS = range(3, 13)
FORM_WINDOW = 4


def load_actuals() -> dict[int, dict[int, dict]]:
    actuals = {}
    for path in RAW.glob("gw*/event-live-e*.json"):
        rnd = int(path.stem.split("-e")[1])
        if rnd > LAST_ROUND:
            continue
        doc = json.loads(path.read_text())
        actuals[rnd] = {e["id"]: e["stats"] for e in doc["elements"]}
    return actuals


def view_from(players: dict, key: str = "ep_gw") -> dict[int, Row]:
    view = {}
    for sid, p in players.items():
        ep = p[key] if p.get(key) is not None else None
        if ep is None:
            continue
        view[int(sid)] = Row(id=int(sid), name=p["name"], position=Position[p["pos"]],
                             club=p["club"], price=p["price"], status=p["status"],
                             ep_gw=tuple(ep), p_start0=float(p["p_start_gw"][0]),
                             uncertainty="", defcon_share=0.0)
    return view


def _legal(xi: list[int], view: dict[int, Row]) -> bool:
    count = defaultdict(int)
    for pid in xi:
        count[view[pid].position] += 1
    return (count[Position.GKP] == 1 and count[Position.DEF] >= 3
            and count[Position.MID] >= 2 and count[Position.FWD] >= 1)


def realised(squad: list[int], view: dict[int, Row], k: int, live: dict[int, dict]
             ) -> tuple[float, float]:
    lineup = best_lineup(squad, view, k)

    def pts(pid: int) -> int:
        return live.get(pid, {}).get("total_points", 0)

    def played(pid: int) -> bool:
        return live.get(pid, {}).get("minutes", 0) > 0

    ranked = sorted(lineup.xi, key=lambda pid: (-view[pid].ep(k), pid))
    captain, vice = ranked[0], ranked[1]
    noas = sum(pts(pid) for pid in lineup.xi) + pts(captain)

    xi = list(lineup.xi)
    bench = list(lineup.bench)
    for i, pid in enumerate(list(xi)):
        if played(pid):
            continue
        for sub in bench:
            if not played(sub):
                continue
            if (view[pid].position == Position.GKP) != (view[sub].position == Position.GKP):
                continue
            trial = xi.copy()
            trial[i] = sub
            if _legal(trial, view):
                xi = trial
                bench.remove(sub)
                break
    armband = captain if played(captain) else (vice if played(vice) else None)
    real = sum(pts(pid) for pid in xi) + (pts(armband) if armband else 0)
    return real, noas


def bootstrap_teams(gw: int) -> dict[int, int]:
    """Every player's club in the gw N bootstrap, so club xG sums every player
    who played, not only those the players files cover."""
    bootstrap = json.loads((RAW / f"gw{gw}" / "bootstrap.json").read_text())
    return {e["id"]: e["team"] for e in bootstrap["elements"]}


def club_rounds(actuals, gw_bootstrap_team: dict[int, int], fixtures: list[dict]):
    """(club, round) -> [xg_for, xg_against, matches] from player xG sums.
    `gw_bootstrap_team` must cover every player (bootstrap_teams)."""
    xg = defaultdict(float)
    for rnd, live in actuals.items():
        for pid, stats in live.items():
            team = gw_bootstrap_team.get(pid)
            if team is not None:
                xg[(team, rnd)] += float(stats.get("expected_goals") or 0)
    out = defaultdict(lambda: [0.0, 0.0, 0])
    for f in fixtures:
        rnd = f["event"]
        if rnd is None or rnd not in actuals or not f["finished"]:
            continue
        h, a = f["team_h"], f["team_a"]
        out[(h, rnd)][2] += 1
        out[(a, rnd)][2] += 1
    for (team, rnd), cell in out.items():
        opp = [f["team_a"] if f["team_h"] == team else f["team_h"] for f in fixtures
               if f["event"] == rnd and team in (f["team_h"], f["team_a"])]
        cell[0] = xg[(team, rnd)]
        cell[1] = sum(xg[(o, rnd)] for o in opp)
    return out


def main() -> None:
    actuals = load_actuals()
    fixtures = json.loads((RAW / "gw12" / "fixtures.json").read_text())
    move_rows, form_rows = [], []
    for gw in DECISION_GWS:
        data = json.loads((OUT / f"gw{gw}.json").read_text())
        players = data["players"]
        view = view_from(players)
        squad = data["squad"]
        rounds = [r for r in range(gw, min(gw + 5, LAST_ROUND) + 1)]
        base = {r: realised(squad, view, r - gw, actuals[r]) for r in rounds}
        base_pred = {r: _points(squad, view, r - gw) for r in rounds}
        for out, into, blend6, prior6 in data["singles"]:
            after = [into if pid == out else pid for pid in squad]
            row = {"gw": gw, "out": out, "into": into, "pos": players[str(out)]["pos"],
                   "out_name": players[str(out)]["name"], "in_name": players[str(into)]["name"],
                   "blend6": blend6, "prior6": prior6, "n_rounds": len(rounds),
                   "out_ep6": sum(players[str(out)]["ep_gw"]),
                   "in_ep6": sum(players[str(into)]["ep_gw"])}
            pred = real = noas = 0.0
            for r in rounds:
                k = r - gw
                a_real, a_noas = realised(after, view, k, actuals[r])
                d_pred = _points(after, view, k) - base_pred[r]
                row[f"pred_r{k}"] = round(d_pred, 4)
                row[f"real_r{k}"] = a_real - base[r][0]
                pred += d_pred
                real += a_real - base[r][0]
                noas += a_noas - base[r][1]
            row.update(pred=round(pred, 4), real=real, real_noas=noas)
            move_rows.append(row)
        print(f"gw{gw}: {len(data['singles'])} moves over rounds {rounds}", flush=True)

        clubs = club_rounds(actuals, bootstrap_teams(gw), fixtures)
        window = [r for r in range(gw - FORM_WINDOW, gw) if r >= 1]
        for sid, p in players.items():
            pid = int(sid)
            mins = xg = xa = dc = 0.0
            starts = 0
            for r in window:
                s = actuals[r].get(pid, {})
                mins += s.get("minutes", 0)
                xg += float(s.get("expected_goals") or 0)
                xa += float(s.get("expected_assists") or 0)
                dc += s.get("defensive_contribution", 0)
                starts += s.get("starts", 0)
            matches = sum(clubs[(p["club"], r)][2] for r in window if (p["club"], r) in clubs)
            xgf = sum(clubs[(p["club"], r)][0] for r in window if (p["club"], r) in clubs)
            xga = sum(clubs[(p["club"], r)][1] for r in window if (p["club"], r) in clubs)
            rates = p.get("rates") or {}
            after_rounds = [r for r in range(gw, min(gw + 5, LAST_ROUND) + 1)]
            act = sum(actuals[r].get(pid, {}).get("total_points", 0) for r in after_rounds)
            pred = sum(p["ep_gw"][r - gw] for r in after_rounds)
            form_rows.append({
                "gw": gw, "id": pid, "name": p["name"], "pos": p["pos"], "club": p["club"],
                "price": p["price"], "status": p["status"], "in_squad": int(pid in squad),
                "window": len(window), "matches": matches, "mins": mins, "starts": starts,
                "xg": round(xg, 3), "xa": round(xa, 3), "dc": dc,
                "club_xgf": round(xgf, 3), "club_xga": round(xga, 3),
                "xg90_model": rates.get("xg90"), "xa90_model": rates.get("xa90"),
                "dc90_model": rates.get("dc90"), "p_start0": p["p_start_gw"][0],
                "ep6": round(sum(p["ep_gw"]), 3), "pred_h": round(pred, 3), "act_h": act,
                "n_h": len(after_rounds),
            })
    for name, rows in (("moves.csv", move_rows), ("form.csv", form_rows)):
        keys = list(dict.fromkeys(k for row in rows for k in row))
        with (OUT / name).open("w", newline="") as fh:
            writer = csv.DictWriter(fh, fieldnames=keys)
            writer.writeheader()
            writer.writerows(rows)


if __name__ == "__main__":
    main()
