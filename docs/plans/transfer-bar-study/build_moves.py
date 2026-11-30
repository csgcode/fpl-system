"""Step 1: rebuild what `fpl objective` saw at each decision GW and list every
legal single move with its blend and prior-only marginals.

For each GW N (3..12):
- squad, bank, team value and free transfers from data/decisions/gw{N-1}/final.md
  STATE; the selling prices and free transfers the GW N proposal passed to
  `objective` (`--sell … --bank … --free-transfers …`) override them when the
  proposal states them;
- players-*.json as published at the decision: the version whose sha256 the
  predictions.lock.json names when there is a lock, else the version in the
  commit that first added data/decisions/gw{N}/final.md;
- inputs-*.json and fixtures.json from that same commit, for the prior-only view
  (rebuilt with this code at prior weight 1.0, as `objective` does).

Writes out/gw{N}.json: the market, the squad, every player's blend ep_gw,
p_start_gw and rates, and every legal single (out, in, blend, prior).

Run from the repo root: uv run python docs/plans/transfer-bar-study/build_moves.py
"""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

from fpl.objective import (Market, Row, legal_singles, objective, prior_documents,
                           rows_from_documents, team_value_market)
from fpl.season_store import DEFAULT_RAW_ROOT, History, default_store_path
from fpl.service import load_cached_bootstrap
from fpl.state import parse_state
from fpl.store import SnapshotStore

HERE = Path(__file__).resolve().parent
OUT = HERE / "out"
VIEWS = OUT / "views"
POSITIONS = ("GKP", "DEF", "MID", "FWD")
GWS = range(3, 13)


def git(*args: str, binary: bool = False):
    result = subprocess.run(["git", *args], capture_output=True, check=True)
    return result.stdout if binary else result.stdout.decode()


def decision_commit(gw: int) -> str:
    lines = [l for l in git("log", "--diff-filter=A", "--format=%H", "--",
                            f"data/decisions/gw{gw}/final.md").splitlines() if l]
    return lines[-1]


def file_at(commit: str, path: str) -> bytes:
    return git("show", f"{commit}:{path}", binary=True)


def players_file(gw: int, position: str, commit: str, lock: dict | None) -> tuple[bytes, str]:
    path = f"data/analysis/gw{gw}/players-{position}.json"
    content = file_at(commit, path)
    if lock is None:
        return content, f"decision commit {commit[:7]}"
    want = lock["files"][f"players-{position}.json"]
    if hashlib.sha256(content).hexdigest() == want:
        return content, f"lock sha matches decision commit {commit[:7]}"
    for c in git("log", "--all", "--format=%H", "--", path).split():
        try:
            content = file_at(c, path)
        except subprocess.CalledProcessError:
            continue
        if hashlib.sha256(content).hexdigest() == want:
            return content, f"lock sha matches commit {c[:7]}"
    raise SystemExit(f"gw{gw} {position}: no committed version matches the lock sha {want}")


def proposal_money(gw: int) -> tuple[dict[int, int] | None, int | None, int | None]:
    text = Path(f"data/decisions/gw{gw}/squad-proposal.md").read_text(encoding="utf-8")
    sell = re.search(r"--sell ([0-9:.,]+)", text)
    bank = re.search(r"--bank ([0-9.]+)", text)
    free = re.search(r"--free-transfers (\d)", text)
    prices = None
    if sell:
        prices = {int(a): round(float(b) * 10)
                  for a, b in (item.split(":") for item in sell.group(1).strip(",").split(","))}
    return (prices, round(float(bank.group(1)) * 10) if bank else None,
            int(free.group(1)) if free else None)


def build(gw: int) -> dict:
    commit = decision_commit(gw)
    lock_path = Path(f"data/decisions/gw{gw}/predictions.lock.json")
    lock = json.loads(lock_path.read_text()) if lock_path.is_file() else None
    view_dir = VIEWS / f"gw{gw}"
    view_dir.mkdir(parents=True, exist_ok=True)
    sources = {}
    documents = []
    for position in POSITIONS:
        content, source = players_file(gw, position, commit, lock)
        sources[position] = source
        (view_dir / f"players-{position}.json").write_bytes(content)
        documents += json.loads(content)
        (view_dir / f"inputs-{position}.json").write_bytes(
            file_at(commit, f"data/analysis/gw{gw}/inputs-{position}.json"))
    (view_dir / "fixtures.json").write_bytes(
        file_at(commit, f"data/analysis/gw{gw}/fixtures.json"))

    raw = DEFAULT_RAW_ROOT
    store = SnapshotStore(raw)
    bootstrap = load_cached_bootstrap(store, gw)
    history = History("store", raw, default_store_path(raw))
    blend = rows_from_documents(documents, bootstrap)
    prior = rows_from_documents(prior_documents(store, VIEWS, gw, bootstrap, history), bootstrap)

    state = parse_state(Path(f"data/decisions/gw{gw - 1}/final.md").read_text(encoding="utf-8"))
    squad = [p.id for p in sorted(state.picks.picks, key=lambda p: p.position)]
    # Early rounds' players files did not cover every squad player (cheap
    # bench fodder). Such a player is scored at EP 0 in both views and cannot
    # be bought; he can still be sold.
    unscored = [pid for pid in squad if pid not in blend or pid not in prior]
    by_player = bootstrap.player_by_id()
    for pid in unscored:
        player = by_player[pid]
        zero = Row(id=pid, name=player.web_name, position=player.element_type, club=player.team,
                   price=player.now_cost, status="u", ep_gw=(0.0,) * 6, p_start0=0.0,
                   uncertainty="", defcon_share=0.0)
        blend.setdefault(pid, zero)
        prior.setdefault(pid, zero)
    sell, bank, free = proposal_money(gw)
    free = free if free is not None else state.free_transfers_banked
    if sell is not None and set(sell) == set(squad):
        market = Market(sell, bank if bank is not None else round(state.bank * 10), free,
                        "proposal --sell")
    else:
        bank10 = round(state.bank * 10)
        market = team_value_market(squad, blend, team_value=round(state.team_value * 10),
                                   bank=bank10, free_transfers=free)
    singles = legal_singles(squad, market, blend, prior)
    players = {}
    by_id = {int(d["id"]): d for d in documents}
    for pid, row in blend.items():
        doc = by_id.get(pid, {})
        players[pid] = {
            "name": row.name, "pos": row.position.name, "club": row.club, "price": row.price,
            "status": row.status, "ep_gw": list(row.ep_gw),
            "p_start_gw": doc.get("p_start_gw") or [doc.get("p_start", 0.0)] * 6,
            "rates": doc.get("rates"),
            "prior_ep_gw": list(prior[pid].ep_gw) if pid in prior else None,
        }
    return {
        "gw": gw, "commit": commit, "players_source": sources,
        "squad": squad, "bank": market.bank, "free_transfers": market.free_transfers,
        "sell_basis": market.sell_basis, "sell": {str(k): v for k, v in market.sell.items()},
        "unscored_squad": unscored, "chip": state.chip, "base_blend": objective(squad, blend),
        "base_prior": objective(squad, prior),
        "players": {str(k): v for k, v in players.items()},
        "singles": [[s.move.out, s.move.into, round(s.blend, 4), round(s.prior, 4)]
                    for s in singles],
    }


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for gw in (int(a) for a in sys.argv[1:]) if len(sys.argv) > 1 else GWS:
        result = build(gw)
        (OUT / f"gw{gw}.json").write_text(json.dumps(result))
        print(f"gw{gw}: {len(result['singles'])} singles, basis {result['sell_basis']}, "
              f"bank {result['bank']}, free {result['free_transfers']}, "
              f"base {result['base_blend']:.3f}/{result['base_prior']:.3f}, "
              f"{result['players_source']['MID']}", flush=True)
