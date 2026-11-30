"""Follow-up: form lookback window (3, 4, 5, 6 completed rounds) for the
out-of-form flags on the SOLD player and the in-form mirror on the BOUGHT
player. Prints markdown; writes out/windows.md when run as below.

Reads out/gw{N}.json (build_moves.py), out/moves.csv and out/form.csv
(realise.py) and the event-live snapshots. Writes nothing else.

Thresholds, fixed before any result was seen (the sell-side ones are the
ones the first study used, with the minutes floor scaled to the window):
- minutes floor: 45 × rounds in the window (180 for 4 rounds);
- D1 sell (out of form): MID/FWD (xG+xA)/90 < 0.6 × model (xg90+xa90);
  DEF DefCon/90 < 0.6 × model dc90; GKP never;
- D2 sell (club doing badly): club (xG for − xG against) per match ≤ −0.5;
- D1 buy (in form): the same rates ≥ 1.5 × model rate;
- D2 buy (club doing well): club xG difference per match ≥ +0.5.

Run from the repo root:
PYTHONPATH=docs/plans/transfer-bar-study uv run python \
    docs/plans/transfer-bar-study/windows.py > docs/plans/transfer-bar-study/out/windows.md
"""
from __future__ import annotations

import csv
import json
import random
from collections import defaultdict
from pathlib import Path
from statistics import mean

from realise import RAW, bootstrap_teams, club_rounds, load_actuals

HERE = Path(__file__).resolve().parent
OUT = HERE / "out"
GWS = list(range(3, 12))
COMMON = [g for g in GWS if g - 6 >= 1]          # every window full: GW7-11
WINDOWS = (3, 4, 5, 6)
MIN_PER_ROUND = 45
LOW, HIGH = 0.6, 1.5
CLUB_LOW, CLUB_HIGH = -0.5, 0.5
BOOT = 4000
SEED = 20261130
EPS = 1e-9


def features(actuals, fixtures):
    """(gw, window, id) -> dict of window stats and model rates."""
    feats = {}
    for gw in GWS:
        players = json.loads((OUT / f"gw{gw}.json").read_text())["players"]
        team = bootstrap_teams(gw)
        clubs = club_rounds(actuals, team, fixtures)
        for w in WINDOWS:
            window = [r for r in range(gw - w, gw) if r >= 1]
            for sid, p in players.items():
                pid = int(sid)
                mins = sum(actuals[r].get(pid, {}).get("minutes", 0) for r in window)
                xgi = sum(float(actuals[r].get(pid, {}).get("expected_goals") or 0)
                          + float(actuals[r].get(pid, {}).get("expected_assists") or 0)
                          for r in window)
                dc = sum(actuals[r].get(pid, {}).get("defensive_contribution", 0) for r in window)
                cells = [clubs[(p["club"], r)] for r in window if (p["club"], r) in clubs]
                matches = sum(c[2] for c in cells)
                rates = p.get("rates") or {}
                feats[(gw, w, pid)] = {
                    "pos": p["pos"], "rounds": len(window), "mins": mins, "xgi": xgi, "dc": dc,
                    "xgd": (sum(c[0] - c[1] for c in cells) / matches) if matches else None,
                    "model_xgi": (rates["xg90"] + rates["xa90"]) if rates.get("xg90") is not None
                    else None,
                    "model_dc": rates.get("dc90"),
                }
    return feats


def rate_ratio(x) -> float | None:
    if x["mins"] < MIN_PER_ROUND * x["rounds"] or x["pos"] == "GKP":
        return None
    if x["pos"] == "DEF":
        model = x["model_dc"]
        return x["dc"] * 90 / x["mins"] / model if model else None
    model = x["model_xgi"]
    return x["xgi"] * 90 / x["mins"] / model if model else None


FLAGS = {
    "D1 sell (own rate < 0.6×)": lambda x: (r := rate_ratio(x)) is not None and r < LOW,
    "D2 sell (club xGD ≤ −0.5)": lambda x: x["xgd"] is not None and x["xgd"] <= CLUB_LOW + EPS,
    "D1 buy (own rate ≥ 1.5×)": lambda x: (r := rate_ratio(x)) is not None and r >= HIGH,
    "D2 buy (club xGD ≥ +0.5)": lambda x: x["xgd"] is not None and x["xgd"] >= CLUB_HIGH - EPS,
}


def diff_boot(groups: dict[int, tuple[list[float], list[float]]]):
    """Flagged mean − unflagged mean, pooled, resampling GWs that have both."""
    keys = [k for k, (a, b) in groups.items() if a and b]
    if not keys:
        return None
    flagged = [x for k in keys for x in groups[k][0]]
    other = [x for k in keys for x in groups[k][1]]
    rng = random.Random(SEED)
    draws = []
    for _ in range(BOOT):
        pick = [rng.choice(keys) for _ in keys]
        draws.append(mean(x for k in pick for x in groups[k][0])
                     - mean(x for k in pick for x in groups[k][1]))
    draws.sort()
    return (mean(flagged) - mean(other), draws[int(.05 * BOOT)], draws[int(.95 * BOOT) - 1],
            sum(d > 0 for d in draws) / BOOT, len(flagged), len(keys))


def cell(res) -> str:
    if res is None:
        return "— | — | — | 0"
    d, lo, hi, share, n, k = res
    return f"{d:+.3f} | [{lo:+.3f}, {hi:+.3f}] | {share:.0%} | {n} ({k} GWs)"


def main() -> None:
    actuals = load_actuals()
    fixtures = json.loads((RAW / "gw12" / "fixtures.json").read_text())
    feats = features(actuals, fixtures)
    form = [r for r in csv.DictReader((OUT / "form.csv").open()) if int(r["gw"]) in GWS]
    moves = [m for m in csv.DictReader((OUT / "moves.csv").open()) if int(m["gw"]) in GWS]

    def player_groups(flag, w, gws):
        groups = defaultdict(lambda: ([], []))
        for r in form:
            gw = int(r["gw"])
            if gw not in gws or float(r["p_start0"]) < 0.5 or int(r["n_h"]) == 0:
                continue
            resid = (float(r["act_h"]) - float(r["pred_h"])) / int(r["n_h"])
            groups[gw][0 if flag(feats[(gw, w, int(r["id"]))]) else 1].append(resid)
        return groups

    def move_groups(flag, w, gws, side, wide):
        groups = defaultdict(lambda: ([], []))
        for m in moves:
            gw = int(m["gw"])
            blend, prior = float(m["blend6"]), float(m["prior6"])
            if gw not in gws:
                continue
            if wide:
                if blend < -2.0 - EPS:
                    continue
            elif blend < -EPS or prior < -EPS:
                continue
            n = int(m["n_rounds"])
            resid = (float(m["real"]) - float(m["pred"])) / n
            pid = int(m["out"] if side == "sell" else m["into"])
            groups[gw][0 if flag(feats[(gw, w, pid)]) else 1].append(resid)
        return groups

    print("### Window sweep\n")
    print("Difference = flagged mean − unflagged mean, per round. Player rows: actual − EP "
          "for every player with p_start ≥ 0.5. Move rows: realised − predicted gain of the "
          "move, the flag read on the sold player (sell flags) or the bought player (buy "
          "flags). A sell flag helps only if the player difference is below 0 and the move "
          "difference above 0; a buy flag only if both are above 0. 90% CI resamples GWs.\n")
    for label, gws in (("Common sample, GWs 7–11 (every window full)", COMMON),
                       ("All GWs 3–11 (early windows cut short)", GWS)):
        print(f"\n#### {label}\n")
        print("| Flag | Window | Test | Difference / round | 90% CI | Draws > 0 | "
              "n flagged |")
        print("|---|---|---|---|---|---|---|")
        for name, flag in FLAGS.items():
            side = "sell" if "sell" in name else "buy"
            for w in WINDOWS:
                print(f"| {name} | {w} | player: actual − EP | "
                      f"{cell(diff_boot(player_groups(flag, w, gws)))} |")
                print(f"| {name} | {w} | move, blend ≥ 0 & prior ≥ 0 | "
                      f"{cell(diff_boot(move_groups(flag, w, gws, side, False)))} |")
                print(f"| {name} | {w} | move, blend ≥ −2 (any prior) | "
                      f"{cell(diff_boot(move_groups(flag, w, gws, side, True)))} |")


if __name__ == "__main__":
    main()
